import { LitElement, css, html, nothing } from "lit";
import { customElement, property, query, state } from "lit/decorators.js";
import { ApiError, api, type Diagnostic, type Flag, type Place } from "../api";
import { base, permission, tokens } from "../styles";

/** The lines that are drawn of a file, around the one in question. */
const AROUND = 400;
/** Of a line that is longer than this, only a part is drawn: small scripts are one line. */
const LONG = 1600;

export function placeText(place: Place): string {
  const at = place.line ? `:${place.line}${place.column && place.column > 1 ? `:${place.column}` : ""}` : "";
  return `${place.package ? `${place.package}, ` : ""}${place.file}${at}`;
}

/** Whether there is a line to go to. */
/** Of compiled files there is what could be read off them. Those are known by why they are named. */
const canShow = (place: Place) =>
  /\.(py|m?js|html?|json|ya?ml|css|svg|toml|txt|ts)$/i.test(place.file) ||
  place.file.startsWith("source/") ||
  /^(compiled|starts programs|opens connections|loads more code|runs Python|looks into)/.test(place.why ?? "");

/** Where it is, each a way to the code. */
export function renderPlaces(places: Place[] | undefined, show: (place: Place) => void) {
  if (!places?.length) return nothing;
  return html`<div class="row" style="gap:4px 12px; margin-top:4px">
    ${[...new Map(places.map((p) => [placeText(p), p])).values()].map((p) =>
      canShow(p)
        ? html`<button class="link mono" title=${p.why ?? "Show this line"} @click=${() => show(p)}>
            ${placeText(p)}
          </button>`
        : html`<span class="mono hint">${placeText(p)}</span>`,
    )}
  </div>`;
}

/** Shows a file at a line, and gives what was found to somebody else to look into. */
@customElement("psm-code")
export class CodeDialog extends LitElement {
  static styles = [
    tokens,
    base,
    permission,
    css`
      dialog {
        width: min(1100px, calc(100vw - 24px));
      }
      pre {
        margin: 0;
        font: 12px/1.6 ui-monospace, "Cascadia Code", Consolas, monospace;
        tab-size: 4;
      }
      .code {
        overflow: auto;
        flex: 1;
        min-height: 200px;
        border-top: 1px solid var(--psm-line);
      }
      .line {
        display: flex;
        padding-right: 16px;
      }
      .line > b {
        flex: 0 0 64px;
        padding-right: 14px;
        text-align: right;
        font-weight: 400;
        color: var(--psm-muted);
        user-select: none;
      }
      .line > span {
        flex: 1;
        min-width: 0;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      .line.here {
        background: color-mix(in srgb, var(--psm-warn) 18%, transparent);
      }
      .said {
        margin: 2px 0 6px;
        padding: 4px 10px;
        border-left: 3px solid var(--psm-warn);
        background: color-mix(in srgb, var(--psm-warn) 10%, transparent);
        font: 13px/1.5 inherit;
        font-family: var(--psm-font, system-ui, sans-serif);
        white-space: normal;
      }
      .said.of-ai {
        border-color: var(--psm-accent);
        background: color-mix(in srgb, var(--psm-accent) 10%, transparent);
      }
      mark {
        background: var(--psm-warn);
        color: #000;
      }
      textarea {
        min-height: 46vh;
      }
    `,
  ];

  @state() private heading = "";
  @state() private place?: Place;
  @state() private lines: string[] = [];
  @state() private report = "";
  @state() private isPrivate = false;
  @state() private error = "";
  @state() private said = "";
  @state() private whole = false;
  /** What is said about its lines, by the line. */
  @state() private notes = new Map<number, Diagnostic[]>();
  private file = "";
  @query("dialog") private dialog!: HTMLDialogElement;

  /** Open a file at the line in question. */
  async show(repo: string, place: Place, ref?: string) {
    this.begin(placeText(place));
    this.place = place;
    try {
      this.lines = (await api.repos.source(repo, place, ref)).text.split(/\r?\n/);
      void this.annotate(repo, place, ref);
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
    await this.updateComplete;
    this.renderRoot.querySelector(".here mark, .here")?.scrollIntoView({ block: "center" });
  }

  private async annotate(repo: string, place: Place, ref?: string) {
    const all = await api.repos.diagnostics(repo, ref).catch(() => undefined);
    const notes = new Map<number, Diagnostic[]>();
    for (const one of all?.diagnostics ?? []) {
      if (one.data.file !== place.file || (one.data.package ?? null) !== (place.package ?? null)) continue;
      const line = one.range.start.line + 1;
      notes.set(line, [...(notes.get(line) ?? []), one]);
    }
    this.notes = notes;
  }

  /** What was found, as a text for a person or a language model. One thing, or all of it. */
  async ask(repo: string, ref?: string, finding?: string) {
    this.begin(`${finding ? "One finding" : "The whole report"}, for somebody else to look into`);
    try {
      const { text, private: isPrivate } = await api.repos.report(repo, ref, finding);
      this.report = text;
      this.isPrivate = isPrivate;
      await this.updateComplete;
      await this.copy();
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
  }

  /** Any other text, to be copied or saved. */
  async give(heading: string, file: string, text: Promise<{ text: string }>) {
    this.begin(heading);
    this.file = file;
    try {
      this.report = (await text).text;
      await this.updateComplete;
      await this.copy();
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
  }

  private begin(title: string) {
    this.heading = title;
    this.file = "extension-review.md";
    this.isPrivate = false;
    this.place = undefined;
    this.lines = [];
    this.report = this.error = this.said = "";
    this.whole = false;
    this.notes = new Map();
    this.dialog.showModal();
  }

  private async copy() {
    const area = this.renderRoot.querySelector("textarea");
    try {
      await navigator.clipboard.writeText(this.report);
      this.said = "Copied. Paste it into any AI, or send it to somebody.";
    } catch {
      // Without https a browser does not give this away, and the old way still works.
      area?.select();
      this.said = document.execCommand("copy")
        ? "Copied. Paste it into any AI, or send it to somebody."
        : "Your browser did not allow copying. The text is selected: press Ctrl+C.";
    }
  }

  private download() {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([this.report], { type: "text/markdown" }));
    link.download = this.file;
    link.click();
    URL.revokeObjectURL(link.href);
  }

  render() {
    return html`<dialog aria-label=${this.heading}>
      <div class="in" style=${this.report ? "" : "height:calc(100vh - 26px)"}>
        <div class="body" style="flex:none; padding-bottom:12px">
          <h2 style="overflow-wrap:anywhere">${this.heading}</h2>
          ${this.place?.why ? html`<p class="hint" style="margin:0">${this.place.why}</p>` : nothing}
          ${this.error ? html`<div class="banner bad" style="margin:8px 0 0">${this.error}</div>` : nothing}
          ${this.report ? this.renderReport() : nothing}
        </div>
        ${this.lines.length ? html`<pre class="code" tabindex="0">${this.renderLines()}</pre>` : nothing}
        <footer>
          ${this.report
            ? html`<button class="primary" @click=${this.copy}>Copy</button>
                <button @click=${this.download}>Download</button>`
            : nothing}
          <span class="grow"></span>
          <button @click=${() => this.dialog.close()}>Close</button>
        </footer>
      </div>
    </dialog>`;
  }

  private renderReport() {
    return html`
      ${this.said ? html`<div class="banner ok" style="margin:8px 0 0">${this.said}</div>` : nothing}
      ${this.isPrivate
        ? html`<div class="note">
            This has lines of a private repository in it. Whoever you give it to can read them.
          </div>`
        : nothing}
      <textarea readonly aria-label="Report" style="margin-top:10px" .value=${this.report}></textarea>
    `;
  }

  private renderLines() {
    const here = this.place?.line ?? 1;
    const first = this.whole ? 1 : Math.max(here - AROUND, 1);
    const last = this.whole ? this.lines.length : Math.min(here + AROUND, this.lines.length);
    const more =
      first > 1 || last < this.lines.length
        ? html`<div class="line"><b></b><span>
            <button class="small" @click=${() => (this.whole = true)}>Show all ${this.lines.length} lines</button>
          </span></div>`
        : nothing;
    return html`${more}${this.lines.slice(first - 1, last).map((text, i) => {
      const number = first + i;
      const isHere = number === this.place?.line;
      return html`<div class="line ${isHere ? "here" : ""}"><b>${number}</b><span>${
        isHere ? this.renderHere(text) : text.length > LONG ? `${text.slice(0, 300)}…` : text
      }${this.notes.get(number)?.map(
        (d) => html`<div class="said of-${d.source}">
          ${d.source === "ai" ? html`<b>An AI:</b> ` : nothing}${d.message}${d.data.details
            ? html`<span class="hint"> ${d.data.details}</span>`
            : nothing}
        </div>`,
      )}</span></div>`;
    })}`;
  }

  /** With the very place marked, if it is known where in the line that is. */
  private renderHere(text: string) {
    const at = (this.place?.column ?? 0) - 1;
    if (at < 0) return text.length > LONG ? `${text.slice(0, LONG)}…` : text;
    const word = /^[\w$]+|^[^\w\s]/.exec(text.slice(at))?.[0] ?? text.slice(at, at + 1);
    const from = text.length > LONG ? Math.max(at - LONG / 2, 0) : 0;
    const to = text.length > LONG ? at + LONG / 2 : text.length;
    return html`${from ? "…" : ""}${text.slice(from, at)}<mark>${word}</mark>${text.slice(at + word.length, to)}${
      to < text.length ? "…" : ""
    }`;
  }
}

const RISKY = new Set([
  "sign-in", "psm", "hidden-text", "talks-to-ai", "obfuscated", "starts-with-python",
  "past-its-permissions", "changes-code", "runs-text", "loads-code", "opens-doors", "listens-in",
  "tried-protected", "talks-aside", "hidden-code", "packed-code", "native-no-source", "native-reaches", "loads-objects",
]);

/** What stands out in its code, and in what it has tried. */
@customElement("psm-flags")
export class Flags extends LitElement {
  static styles = [tokens, base, permission];

  @property({ attribute: false }) flags: Flag[] = [];
  @property({ attribute: false }) fresh = false;

  private tell(name: string, detail: unknown) {
    this.dispatchEvent(new CustomEvent(name, { detail, bubbles: true, composed: true }));
  }

  render() {
    const own = this.flags
      .map((flag) => ({ ...flag, places: flag.places.filter((p) => !p.package) }))
      .filter((flag) => flag.places.length || flag.tried);
    const packages = new Map<string, Flag[]>();
    for (const flag of this.flags) {
      for (const place of flag.places) {
        if (!place.package) continue;
        const there = packages.get(place.package) ?? [];
        const same = there.find((f) => f.name === flag.name);
        if (same) same.places.push(place);
        else there.push({ ...flag, places: [place] });
        packages.set(place.package, there);
      }
    }
    return html`
      ${own.map((flag) => this.renderFlag(flag))}
      ${packages.size
        ? html`<details style="margin-top:10px">
            <summary>
              <b>In the Python packages that come along: ${packages.size === 1 ? "1 package" : `${packages.size} packages`}</b>
            </summary>
            <p class="hint">
              Libraries do more of this for good reasons. They run with the same rights as the extension.
            </p>
            ${[...packages].map(
              ([name, flags]) => html`<details class="part">
                <summary>
                  ${name}
                  <span class="hint">
                    ${flags.length === 1 ? "1 thing" : `${flags.length} things`}${flags.some((f) => RISKY.has(f.name))
                      ? ", look at this"
                      : ""}
                  </span>
                </summary>
                ${flags.map((flag) => this.renderFlag(flag))}
              </details>`,
            )}
          </details>`
        : nothing}
    `;
  }

  private renderFlag(flag: Flag) {
    return html`<div class="perm">
      <div>
        <h3>${flag.means}</h3>
        ${flag.tried
          ? html`<details>
              <summary class="hint">${flag.count === 1 ? "Once" : `${flag.count} times`}</summary>
              ${flag.examples?.map((e) => html`<div class="mono hint">${e}</div>`)}
            </details>`
          : renderPlaces(flag.places, (place) => this.tell("show-code", place))}
      </div>
      <div class="act">
        ${flag.tried
          ? html`<span class="mark tried">Tried while running</span>`
          : html`<span class="mark guessed">Guessed from the code</span>`}
        ${this.fresh ? html`<span class="pill ask">New</span>` : nothing}
        <span class="pill ${RISKY.has(flag.name) ? "bad" : "plain"}">
          ${RISKY.has(flag.name) ? "Look at this" : "Worth knowing"}
        </span>
        ${flag.tried
          ? nothing
          : html`<button class="small" @click=${() => this.tell("ask-somebody", `flag:${flag.name}`)}>
              Copy for an AI
            </button>`}
      </div>
    </div>`;
  }
}

declare global {
  interface HTMLElementTagNameMap {
    "psm-code": CodeDialog;
    "psm-flags": Flags;
  }
}
