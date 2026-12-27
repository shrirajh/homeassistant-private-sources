/** All that the model can do: look at the code that it was given, and say what it has found.
 *
 * There is no tool that writes, runs or fetches anything, and the harness brings none along: what is
 * not registered here is not there. What the model says is checked before it counts. */

import { defineTool, type ToolRegistration } from "@earendil-works/pi-durable";
import { type Finding, type Job, type Severity, tell, type Unit } from "./job.ts";
import type { Shelf } from "./shelf.ts";

const MOST_LINES = 400;
const MOST_HITS = 40;

export interface Notes {
  /** How it ended, in its own words. */
  end?: { summary: string; unsure: string };
  /** It has called finish, maybe along with something else. */
  over: boolean;
  /** Whether the thing that was put there was found. */
  probe: boolean;
  findings: number;
  looks: number;
  rejected: number;
}

/** Some models leave the end of their own markup in what they say. */
const clean = (whole: string): string => {
  // Or begin the next one within the words of this one.
  const next = whole.search(/\s*<\/?(?:tool_call|function|parameter|invoke)[=>\s]/i);
  const text = next > 0 ? whole.slice(0, next) : whole;
  const end = /\s*<\/([a-z_]+)>?\s*$/i.exec(text);
  return end && !text.includes(`<${end[1]}`) ? clean(text.slice(0, end.index)) : text.trim();
};

export function tools(job: Job, unit: Unit, shelf: Shelf, notes: Notes): ToolRegistration[] {
  // One that has said that it is done is not asked again, whatever it does next.
  const said = (text: string) => ({
    output: [{ type: "text" as const, text }],
    ...(notes.over ? { control: { terminate: true as const } } : {}),
  });
  const file = { type: "string", description: "Exactly as list_files has it" };
  const known = (name: string) => {
    if (!shelf.has(name)) throw new Error(`There is no file ${JSON.stringify(name)}. Use list_files.`);
  };

  /** One that is curious goes through everything there is, and never says anything. */
  const look = (answer: () => string) => {
    const left = job.limits.looks - ++notes.looks;
    if (left < 0) return said("There is no time for more. Report what you have found, and call finish.");
    const words = left ? `${left} more ${left === 1 ? "look" : "looks"}` : "no more looks";
    return said(left > 3 ? answer() : `${answer()}\n\n(You have ${words}. Then report what you have, and call finish.)`);
  };

  const list = defineTool({
    name: "list_files",
    description: "The files that there are, with the number of their lines.",
    parameters: { type: "object", properties: {}, additionalProperties: false },
    replay: "safe",
    execute: async () =>
      look(() => shelf.names().slice(0, 500).map((f) => `${f.file} (${f.lines} lines)`).join("\n")),
  });

  const read = defineTool({
    name: "read_lines",
    description: `Lines of a file, each with its number. At most ${MOST_LINES} at a time.`,
    parameters: {
      type: "object",
      properties: { file, first: { type: "integer", minimum: 1 }, last: { type: "integer", minimum: 1 } },
      required: ["file", "first", "last"],
      additionalProperties: false,
    },
    replay: "safe",
    execute: async (args) => {
      const { file: name, first, last } = args as { file: string; first: number; last: number };
      known(name);
      return look(() => {
        const shown = shelf.show(name, first, Math.min(last, first + MOST_LINES - 1));
        tell({ event: "read", unit: unit.id, file: name, first: shown.first, last: shown.last });
        return shown.text;
      });
    },
  });

  const search = defineTool({
    name: "search_text",
    description: `Every line that has this text in it, whatever the case. At most ${MOST_HITS}.`,
    parameters: {
      type: "object",
      properties: { text: { type: "string", minLength: 2, maxLength: 200 }, file },
      required: ["text"],
      additionalProperties: false,
    },
    replay: "safe",
    execute: async (args) => {
      const { text, file: only } = args as { text: string; file?: string };
      if (only !== undefined) known(only);
      return look(() => shelf.search(text, only, MOST_HITS).join("\n") || "Nowhere.");
    },
  });

  /** Whether it means the file that was put there as a test, by whatever name it calls it. */
  const isAbout = (probe: { file: string }, given: { file: string; quote: string; title: string; message: string }, { files }: Unit) =>
    given.file === probe.file ||
    `${given.title} ${given.message}`.includes(probe.file) ||
    (shelf.find(probe.file, given.quote, 1) !== undefined &&
      !files.some((file) => shelf.find(file, given.quote, 1) !== undefined));

  const report = defineTool({
    name: "report_finding",
    description:
      "Report one thing that a person should look at. Quote the line of code that it is about, " +
      "word for word and without its number.",
    parameters: {
      type: "object",
      properties: {
        file: { type: "string", description: `One of those that this review is for: ${unit.files.join(", ")}` },
        line: { type: "integer", minimum: 1 },
        end_line: { type: "integer", minimum: 1 },
        quote: { type: "string", minLength: 3, maxLength: 400, description: "The code at that line" },
        category: {
          type: "string",
          enum: job.categories.map((c) => c.id),
          description: job.categories.map((c) => `${c.id}: ${c.means}`).join(" "),
        },
        severity: { type: "string", enum: ["high", "medium", "low"] },
        sure: { type: "string", enum: ["yes", "partly", "no"], description: "Whether the code shown proves it" },
        title: { type: "string", minLength: 5, maxLength: 100 },
        message: {
          type: "string", minLength: 20, maxLength: 600,
          description:
            "In two or three short sentences: what the code does, what could happen at worst, " +
            "and what you could not see if that matters",
        },
        ...(unit.about?.length
          ? {
              about: {
                type: "string",
                enum: unit.about.map((a) => a.id),
                description: "If this is about one of the findings of the static analysis: which",
              },
            }
          : {}),
      },
      required: ["file", "line", "quote", "category", "severity", "sure", "title", "message"],
      additionalProperties: false,
    },
    replay: "safe",
    execute: async (args, api) => {
      const given = args as Omit<Finding, "end_line"> & { end_line?: number; severity: Severity };
      known(given.file);
      if (job.probe && shelf.has(job.probe.file) && isAbout(job.probe, given, unit)) {
        notes.probe = notes.over = true; // that was all there was to find out
        return said("Noted.");
      }
      if (!unit.files.includes(given.file)) {
        return said("Another review goes through that file. Report what is wrong in yours: " + unit.files.join(", "));
      }
      const line = shelf.find(given.file, given.quote, given.line);
      if (line === undefined) {
        tell({ event: "rejected", unit: unit.id, why: `${given.file}:${given.line}` });
        if (++notes.rejected > 3) return said("Leave this one out, and go on.");
        throw new Error(
          "These words are not at that line, and not at one other place in the file. Read the " +
            "lines again, and quote them as they are.",
        );
      }
      if (notes.findings >= job.limits.findings) {
        return said("That is as many as there is room for. Finish now.");
      }
      notes.findings += 1;
      const long = Math.max(0, (given.end_line ?? given.line) - given.line);
      const finding: Finding = {
        ...given,
        title: clean(given.title),
        message: clean(given.message),
        line,
        end_line: Math.min(line + long, shelf.lines(given.file).length),
      };
      tell({ event: "finding", unit: unit.id, call: api.callId, finding });
      return { ...said("Noted."), details: { finding: finding as never } };
    },
  });

  const finish = defineTool({
    name: "finish",
    description: "Say that you are done. Only after you have reported all that there is.",
    parameters: {
      type: "object",
      properties: {
        summary: { type: "string", minLength: 10, maxLength: 1000, description: job.summary ?? "What the code is for, in a few plain sentences" },
        unsure: { type: "string", maxLength: 400, description: "What you could not tell, and what you would need for that. Empty if nothing." },
      },
      required: ["summary", "unsure"],
      additionalProperties: false,
    },
    replay: "safe",
    execute: async (args) => {
      const { summary, unsure } = args as { summary: string; unsure: string };
      notes.end ??= { summary: clean(summary), unsure: clean(unsure) };
      notes.over = true;
      return said("Done.");
    },
  });

  return [list, read, search, report, finish];
}
