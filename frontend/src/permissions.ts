/** What the pages about permissions have in common: how one is shown, and what comes to what. */

import { html, nothing, type TemplateResult } from "lit";
import type {
  Access,
  Ask,
  Choices,
  Entity,
  Entry,
  How,
  Item,
  Overview,
  PermissionInfo,
  Rule,
  Scope,
  Shares,
} from "./api";

export const HOW: Record<How, [string, string]> = {
  enforced: ["Enforced", "The sandbox holds it to this, whatever its code says"],
  tried: ["Tried while running", "It did this, and was refused"],
  guessed: [
    "Guessed from the code",
    "Read from its text without running it. It may be wrong, and something may be missing",
  ],
  declared: ["Declared by the add-on", "The Supervisor holds an add-on to what it declares"],
  none: ["Not enforced", "Nothing holds it to this"],
};

export const mark = (how: How) =>
  html`<span class="mark ${how}" title=${HOW[how][1]}>${HOW[how][0]}</span>`;

const STATES = {
  allowed: ["ok", "Allowed"],
  denied: ["plain", "Denied"],
  asking: ["ask", "Asking"],
  never: ["plain", "Never asked"],
} as const;

export const stateChip = (entry: Entry) =>
  html`<span class="pill ${STATES[entry.state][0]}">${STATES[entry.state][1]}</span>`;

const BY: Record<string, string> = {
  area: "area ",
  label: "label ",
  type: "all of the kind ",
  integration: "all of ",
};

export function itemText(item: Item): string {
  const what = `${item.by ? (BY[item.by] ?? "") : ""}${item.text}`;
  if (item.never) return `never ${what}`;
  return item.write === undefined ? what : `${what} (${item.write ? "change" : "read"})`;
}

/** Whether it has all there is, or a list, and what is in that. */
export function scopeChip(entry: Entry): TemplateResult | typeof nothing {
  // Of some there is nothing to choose: it has them or not.
  if (entry.state !== "allowed" || entry.how === "none" || (entry.wide && !entry.kind)) return nothing;
  const some = entry.items.map(itemText);
  if (entry.wide) {
    const scope = entry.scope;
    const whose = !scope
      ? ""
      : scope.ha === "all" && scope.ext === "all"
        ? ": all entities"
        : scope.ha === "all"
          ? ": all of Home Assistant's"
          : ": all of other extensions'";
    // Locks, cameras and the like have to be ticked, and are not many.
    const except = entry.items.some((i) => i.never) || (scope && scope.sens.length < 5);
    return html`<span class="pill wild" title=${some.join(", ")}>
      Everything${whose}${except ? ", with exceptions" : ""}
    </span>`;
  }
  if (!some.length) return nothing;
  const shown = some.slice(0, 3).join(", ") + (some.length > 3 ? ` and ${some.length - 3} more` : "");
  return html`<span class="pill list" title=${some.join(", ")}>List: ${shown}</span>`;
}

export function ago(at: number | null | undefined): string {
  if (!at) return "never so far";
  const minutes = (Date.now() / 1000 - at) / 60;
  if (minutes < 2) return "just now";
  if (minutes < 90) return `${Math.round(minutes)} minutes ago`;
  if (minutes < 36 * 60) return `${Math.round(minutes / 60)} hours ago`;
  return `${Math.round(minutes / 1440)} days ago`;
}

export const entryOf = (one: Overview, id: string) => one.permissions.find((e) => e.id === id)!;

/** How many things wait for somebody to say yes or no. */
export const undecided = (one: Overview) =>
  one.how === "enforced" ? one.permissions.filter((e) => e.asking.length).length : 0;

const words = (n: number, one: string, many: string) => (n === 1 ? `1 ${one}` : `${n} ${many}`);

/** What it means that an extension is somebody's own. */
export const OWN =
  "Updates of your own extensions install with one click. Nothing about their code is asked, and they may do everything that Home Assistant can. The Python packages that they bring along are still looked at, for those are not yours.";

/** One sentence about an extension. */
export function summary(one: Overview): string {
  if (one.category === "plugin") {
    return "A card. It runs in the browser of whoever looks at it, and can do all that they can.";
  }
  if (one.category === "theme") return "Colours and the like. It does nothing by itself.";
  if (one.own) {
    return one.how === "enforced"
      ? "Your own. It may do everything, in a process of its own."
      : "Your own. It runs inside Home Assistant and may do everything.";
  }
  const has = one.permissions.filter((e) => e.state === "allowed");
  if (one.how === "declared") {
    return has.length ? "An add-on, held to the rights that it declares." : "An add-on without special rights.";
  }
  if (one.how === "none") {
    return "Runs inside Home Assistant and can do everything that Home Assistant can.";
  }
  const strong = has.filter((e) => ["configuration", "commands", "supervisor", "core"].includes(e.id));
  if (strong.length) return "It has been allowed something that lets it do anything Home Assistant can.";
  const reach = (id: string, does: string) => {
    const e = entryOf(one, id);
    if (e.state !== "allowed") return `${does} only its own entities`;
    if (e.scope && e.wide && e.scope.ha !== e.scope.ext) {
      return `${does} all entities of ${e.scope.ha === "all" ? "Home Assistant" : "other extensions"}`;
    }
    if (e.wide) return `${does} ${e.items.some((i) => i.never) ? "all entities but some" : "all entities"}`;
    return `${does} its own entities and those on a list`;
  };
  const net = entryOf(one, "internet");
  const online =
    net.state !== "allowed"
      ? "has no internet access"
      : net.wide
        ? "reaches the whole internet"
        : `reaches ${words(net.items.length, "address", "addresses")} on the internet`;
  return `It ${reach("see", "sees")}, ${reach("control", "controls")} and ${online}.`;
}

export const NOBODY: Scope = { ha: "none", ext: "none", rules: [], sens: [] };
export const NO_SHARES: Shares = {
  files: [],
  secrets: [],
  storage: [],
  integrations: [],
  calls: [],
  actions: [],
  starts: [],
  hears: [],
  topics: [],
  native: [],
  loads: [],
};

export type Draft = Access & { shares: Shares; see: Scope; control: Scope };

/** With everything in it that can be in there, and nobody else's to change. */
export function draftOf(access: Access | null): Draft {
  const copy = structuredClone(access ?? ({} as Access));
  return {
    ...copy,
    permissions: copy.permissions ?? [],
    devices: copy.devices ?? [],
    network: {
      internet: copy.network?.internet ?? "none",
      lan: copy.network?.lan ?? "none",
      hosts: copy.network?.hosts ?? [],
    },
    shares: { ...structuredClone(NO_SHARES), ...copy.shares },
    see: { ...structuredClone(NOBODY), ...copy.see },
    control: { ...structuredClone(NOBODY), ...copy.control },
  };
}

function fits(e: Entity, [, by, value]: Rule): boolean {
  if (by === "entity") return e.id === value;
  if (by === "area") return e.areas.includes(value);
  if (by === "label") return e.labels.includes(value);
  if (by === "type") return value === e.type || value === `${e.type}:${e.of}`;
  return e.whose === value;
}

/** The same as the helper goes by, in isolation/sight.py, but for groups. */
export function within(e: Entity, scope: Scope): boolean {
  const side = e.ext ? scope.ext : scope.ha;
  if (scope.rules.some((r) => r[0] === "deny" && fits(e, r))) return false;
  const allowed = scope.rules.filter((r) => r[0] === "allow" && fits(e, r));
  if (allowed.some((r) => r[1] === "entity" || r[1] === "integration")) return true;
  if (allowed.length && side !== "none") return true;
  return side === "all" && (!e.sens || scope.sens.includes(e.sens));
}

/** Of a group all that are in it have to be allowed. */
export function reached(choices: Choices, scope: Scope, own: string[] = []): Set<string> {
  const by = new Map(choices.entities.map((e) => [e.id, e]));
  const may = (id: string, seen: string[] = []): boolean => {
    const e = by.get(id);
    if (!e || seen.includes(id)) return !e;
    if (e.whose && own.includes(e.whose)) return true;
    return within(e, scope) && e.members.every((m) => may(m, [...seen, id]));
  };
  return new Set(choices.entities.filter((e) => may(e.id)).map((e) => e.id));
}

export const isWide = (scope: Scope) => scope.ha === "all" || scope.ext === "all";

/** What is asked for, in words. */
export function askText(ask: Ask): string {
  if (ask.how === "guessed") return ask.opens ?? ask.name;
  const times = ask.times && ask.times > 1 ? `, ${ask.times} times` : "";
  return `${ask.opens ?? ask.name}${times}`;
}

export const infoOf = (all: PermissionInfo[], id: string) => all.find((p) => p.id === id)!;

/** What one thing that is asked for is called, and the list that it goes into. */
export const ONE = {
  secret: "secrets",
  storage: "storage",
  integration: "integrations",
  call: "calls",
  action: "actions",
  start: "starts",
  hear: "hears",
  topic: "topics",
  native: "native",
  load: "loads",
} as const;

/** The same with these allowed. As app/psm/access.py has it. */
export function withThese(draft: Draft, asks: Ask[]): Draft {
  const d = draftOf(draft);
  const plus = (names: string[], name: string) => (names.includes(name) ? names : [...names, name]);
  for (const { allowed_by: by } of asks) {
    if (by.permission) d.permissions = plus(d.permissions, String(by.permission));
    if (by.device) d.devices = plus(d.devices, String(by.device));
    if (by.network) d.network[by.network as "internet" | "lan"] = "all";
    if (by.host) {
      d.network.hosts = plus(d.network.hosts, String(by.host));
      const side = /^(10|127|169\.254|172\.(1[6-9]|2\d|3[01])|192\.168)\.|^f[cde]|\.(local|lan|home|internal)$/i.test(String(by.host))
        ? "lan"
        : "internet";
      if (d.network[side] === "none") d.network[side] = "listed";
    }
    if (by.file) {
      const path = String(by.file);
      const write = !!by.write || d.shares.files.some((f) => f.path === path && f.write);
      d.shares.files = [...d.shares.files.filter((f) => f.path !== path), { path, write }];
    }
    for (const does of ["see", "control"] as const) {
      if (!by[does]) continue;
      const [group, ...rest] = String(by[does]).split(":");
      const rule: ["allow", "type" | "entity", string] = rest.length
        ? ["allow", group as "type", rest.join(":")]
        : ["allow", "entity", group];
      if (!d[does].rules.some((r) => r[1] === rule[1] && r[2] === rule[2])) d[does].rules.push(rule);
      if (rest.length && d[does].ha === "none") d[does].ha = "list";
    }
    for (const [one, kind] of Object.entries(ONE) as [keyof typeof ONE, (typeof ONE)[keyof typeof ONE]][]) {
      if (by[one] && by[one] !== "*") d.shares[kind] = plus(d.shares[kind], String(by[one]));
    }
  }
  return d;
}
