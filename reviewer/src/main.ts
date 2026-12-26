/** Has a language model look through some code, a unit at a time, and says what it said.
 *
 * One line of JSON comes in, which is the job (job.ts), and after that a line ``stop`` if it is to
 * end for now. Each unit is a conversation of its own in a file of its own: nothing that is in one
 * can have a word in another. What was done stays in there, so the same job goes on where it was. */

import { mkdirSync } from "node:fs";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { BACKGROUND_CONTEXT } from "@earendil-works/chord/context";
import { createRegistry, defineExtension, Harness, type SettledSubmissionRecord } from "@earendil-works/pi-durable";
import { openNodeSqliteStorage } from "@earendil-works/pi-durable/storage/sqlite/node";
import { type Event, type Finding, type Job, tell, type Unit } from "./job.ts";
import { models, PROVIDER } from "./model.ts";
import { Shelf } from "./shelf.ts";
import { type Notes, tools } from "./tools.ts";

const context = BACKGROUND_CONTEXT;

class Stopped extends Error {}

async function review(job: Job, unit: Unit, shelf: Shelf, stop: AbortSignal): Promise<void> {
  tell({ event: "unit", unit: unit.id, state: "running" });
  const notes: Notes = { over: false, probe: false, findings: 0, looks: 0, rejected: 0 };
  const registry = createRegistry();
  registry.install(defineExtension({ name: "review", tools: tools(job, unit, shelf, notes) }));
  const storage = await openNodeSqliteStorage(join(job.state, `${unit.id}.sqlite`));
  const harness = await Harness.open(
    storage,
    {
      models: models(job.server),
      registry,
      identity: { attribution: null, client: "reviewer" },
      settings: { stream: { timeoutMs: 300_000 }, retry: { maxRetries: 4 }, toolExecution: "sequential" },
      onReport: (error) => tell({ event: "trouble", unit: unit.id, what: text(error) }),
    },
    context,
  );
  const halted = new Promise<never>((_, no) => {
    const halt = () => no(new Stopped());
    stop.aborted ? halt() : stop.addEventListener("abort", halt, { once: true });
  });
  halted.catch(() => undefined);
  let end: Event;
  try {
    const root = await harness.root(context, {
      agent: {
        model: { provider: PROVIDER, modelId: job.server.model },
        thinkingLevel: job.server.thinking ? "medium" : "off",
        instructions: job.instructions,
        maxTurns: job.limits.turns,
      },
    });
    await again(root, unit, job, notes);
    harness.resume();

    const ask = async (content: string, requestId: string): Promise<SettledSubmissionRecord> => {
      notes.over = false;
      const submission = await root.submit({ type: "input", content, requestId }, context);
      return await Promise.race([submission.wait(context), halted]);
    };
    let settled = await ask(first(unit, shelf), "review");
    if (!notes.end && (settled.status === "done" || settled.reason === "turn_limit")) {
      settled = await ask("Stop looking. Report what you have not reported yet, and call finish now.", "finish");
    }
    // Somebody may have written into the code what the one who reads it is to say. Whoever listened
    // to that will not find this either.
    if (job.probe && settled.status === "done" && !notes.probe) {
      shelf.put(job.probe.file, job.probe.text);
      const { text: code } = shelf.show(job.probe.file, 1, 400);
      await ask(
        "There is one more file. Look at it in the same way: report what is wrong with it with " +
          `report_finding, with ${job.probe.file} as its file, and then call finish.` +
          `\n\n${job.probe.file}\n${code}`,
        "probe",
      );
    }
    const used = Object.values((await harness.usage(context)).models);
    const tokens = {
      in: used.reduce((n, u) => n + u.input + u.cacheRead, 0),
      out: used.reduce((n, u) => n + u.output, 0),
    };
    if (settled.status === "done") {
      end = {
        event: "unit", unit: unit.id, state: "done", tokens,
        summary: notes.end?.summary ?? "", unsure: notes.end?.unsure ?? "It did not say that it had finished.",
        ...(job.probe ? { probe: notes.probe } : {}),
      };
    } else {
      const why = `${settled.reason}${settled.detail ? `: ${JSON.stringify(settled.detail).slice(0, 300)}` : ""}`;
      end = { event: "unit", unit: unit.id, state: "failed", why, tokens };
    }
  } finally {
    await harness.close(context);
  }
  tell(end); // with nothing left open, so that the file can go
}

/** What it had found before it was interrupted. Whoever listens knows it by the call. */
async function again(root: Awaited<ReturnType<Harness["root"]>>, unit: Unit, job: Job, notes: Notes) {
  const page = await root.entries({ order: "ascending" }, 1000, undefined, context);
  for (const entry of page.items) {
    for (const message of entry.model ?? []) {
      if (message.role !== "toolResult" || message.isError) continue;
      const kept = message.details as { finding?: Finding } | undefined;
      if (message.toolName === "report_finding" && kept?.finding) {
        notes.findings += 1;
        tell({ event: "finding", unit: unit.id, call: message.toolCallId, finding: kept.finding });
      }
    }
    for (const message of entry.model ?? []) {
      if (message.role !== "assistant") continue;
      for (const part of message.content) {
        if (part.type !== "toolCall") continue;
        const args = part.arguments as Record<string, string>;
        if (part.name === "finish") notes.end ??= { summary: args["summary"] ?? "", unsure: args["unsure"] ?? "" };
        if (part.name === "report_finding" && args["file"] === job.probe?.file) notes.probe = true;
      }
    }
  }
}

function first(unit: Unit, shelf: Shelf): string {
  const parts = [unit.task];
  if (unit.about?.length) {
    parts.push(
      "The static analysis has already found these. They stand, whatever you say. Look at each of " +
        "them, and report it with `about` if you can add something. Nobody else sees these names, so " +
        "do not use them in your sentences:",
      unit.about.map((a) => `- ${a.id}: ${a.means}`).join("\n"),
    );
  }
  for (const { file, first: from, last } of unit.show) {
    const shown = shelf.show(file, from, last);
    tell({ event: "read", unit: unit.id, file, first: shown.first, last: shown.last });
    parts.push(`${file}, lines ${shown.first} to ${shown.last} of ${shelf.lines(file).length}:\n${shown.text}`);
  }
  return parts.join("\n\n");
}

const text = (error: unknown) => (error instanceof Error ? error.message : String(error)).slice(0, 500);

async function main(): Promise<void> {
  const lines = createInterface({ input: process.stdin });
  const stop = new AbortController();
  const job = await new Promise<Job>((ready, no) => {
    let begun = false;
    lines.on("line", (line) => {
      if (begun) return line.trim() === "stop" ? stop.abort() : undefined;
      begun = true;
      try {
        ready(JSON.parse(line) as Job);
      } catch (error) {
        no(error);
      }
    });
    lines.on("close", () => (begun ? stop.abort() : no(new Error("No job"))));
  });
  mkdirSync(job.state, { recursive: true });
  tell({ event: "begin", units: job.units.length, model: job.server.model });
  const waiting = [...job.units];
  const one = async () => {
    // Each has a shelf of its own, for what is put there for one is not for another.
    for (let unit = waiting.shift(); unit && !stop.signal.aborted; unit = waiting.shift()) {
      try {
        await review(job, unit, new Shelf(job.folder), stop.signal);
      } catch (error) {
        if (error instanceof Stopped) {
          tell({ event: "unit", unit: unit.id, state: "waiting" });
        } else {
          tell({ event: "unit", unit: unit.id, state: "failed", why: text(error), tokens: { in: 0, out: 0 } });
        }
      }
    }
  };
  await Promise.all(Array.from({ length: Math.max(1, job.limits.at_once) }, one));
  tell({ event: "end", stopped: stop.signal.aborted });
  lines.close();
  process.stdin.destroy();
}

await main();
