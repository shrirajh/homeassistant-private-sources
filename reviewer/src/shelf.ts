/** The code that is to be looked at, and nothing else.
 *
 * All of it is read once, at the start, into memory. What a tool is asked for is looked up in that,
 * by its exact name: there is no path that could lead anywhere. */

import { lstatSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

const LARGEST = 4 << 20;
const MOST = 60 << 20;
const WIDEST = 400;

export interface Shown {
  file: string;
  first: number;
  last: number;
  text: string;
}

export class Shelf {
  readonly #files = new Map<string, string[]>();

  constructor(folder: string) {
    let total = 0;
    const look = (inside: string) => {
      for (const name of readdirSync(join(folder, inside)).sort()) {
        const path = inside ? `${inside}/${name}` : name;
        const about = lstatSync(join(folder, path));
        if (about.isDirectory()) look(path);
        if (!about.isFile() || about.size > LARGEST || (total += about.size) > MOST) continue;
        this.put(path, readFileSync(join(folder, path), "utf8"));
      }
    };
    look("");
  }

  put(name: string, text: string): void {
    this.#files.set(name, text.split(/\r\n|\r|\n/));
  }

  take(name: string): void {
    this.#files.delete(name);
  }

  has(name: string): boolean {
    return this.#files.has(name);
  }

  names(): { file: string; lines: number }[] {
    return [...this.#files].map(([file, lines]) => ({ file, lines: lines.length }));
  }

  lines(name: string): readonly string[] {
    return this.#files.get(name) ?? [];
  }

  /** With the number before each line. One that is very long is cut, and says so. */
  show(name: string, from: number, to: number): Shown {
    const lines = this.lines(name);
    const first = Math.max(1, Math.min(from, lines.length));
    const last = Math.max(first, Math.min(to, lines.length));
    const text = lines
      .slice(first - 1, last)
      .map((line, at) => `${String(first + at).padStart(5)} | ${cut(line)}`)
      .join("\n");
    return { file: name, first, last, text };
  }

  search(what: string, only: string | undefined, most: number): string[] {
    const found: string[] = [];
    const wanted = what.toLowerCase();
    for (const [name, lines] of this.#files) {
      if (only !== undefined && only !== name) continue;
      for (const [at, line] of lines.entries()) {
        const where = line.toLowerCase().indexOf(wanted);
        if (where < 0) continue;
        found.push(`${name}:${at + 1}: ${cut(line, Math.max(0, where - 100), 240).trim()}`);
        if (found.length >= most) return found;
      }
    }
    return found;
  }

  /** Where these words are, near the line that was named or in the only other place that has them.
   * Whoever reports something has to have read it. */
  find(name: string, quote: string, line: number): number | undefined {
    const wanted = squeeze(quote);
    if (wanted.length < 3) return undefined;
    const lines = this.lines(name).map(squeeze);
    const parts = Math.max(1, quote.trim().split("\n").length);
    const isAt = (at: number) =>
      lines.slice(at, at + parts).join("").includes(wanted) ||
      (lines[at] ?? "").includes(wanted);
    for (let off = 0; off <= 5; off++) {
      for (const at of off ? [line - 1 - off, line - 1 + off] : [line - 1]) {
        if (at >= 0 && at < lines.length && isAt(at)) return at + 1;
      }
    }
    const others = lines.flatMap((_, at) => (isAt(at) ? [at + 1] : []));
    return others.length === 1 ? others[0] : undefined;
  }
}

function cut(line: string, from = 0, size = WIDEST): string {
  const piece = line.slice(from, from + size);
  const left = line.length - from - piece.length;
  return `${from ? "…" : ""}${piece}${left > 0 ? `… (${left} more characters)` : ""}`;
}

function squeeze(text: string): string {
  return text.replace(/\s+/g, "").replace(/…$/, "");
}
