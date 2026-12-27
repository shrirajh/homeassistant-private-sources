import { LitElement, css, html, nothing } from "lit";
import { customElement, property, query, state } from "lit/decorators.js";
import { ApiError, api, type Ahead, type AheadSettings, type Change, type Diagnostic } from "../api";
import { base, permission, tokens } from "../styles";
import type { CodeDialog } from "./findings-view";
import "./findings-view";

const EVERY = 2000;
/** While it is being read: what was said so far is fetched again after this many polls. */
const AGAIN = 8;
const SEVERITY: Record<number, [string, string]> = {
  1: ["bad", "Serious, it says"],
  2: ["warn", "Look at this"],
  3: ["plain", "Worth knowing"],
};
const HOURS = Array.from({ length: 24 }, (_, n) => n);
const hour = (n: number) => `${String(n).padStart(2, "0")}:00`;

const bar = css`
  .bar {
    height: 8px;
    border-radius: 4px;
    background: var(--psm-line);
    overflow: hidden;
  }
  .bar > div {
    height: 100%;
    background: var(--psm-accent);
    transition: width 0.4s;
  }
`;

/** New versions of Home Assistant and its operating system, looked through before they are installed. */
@customElement("psm-ahead-view")
export class AheadView extends LitElement {
  static styles = [tokens, base];

  @state() private versions?: Ahead[];
  @state() private settings?: AheadSettings;
  @state() private error = "";
  private timer?: number;

  connectedCallback() {
    super.connectedCallback();
    void this.load();
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    window.clearTimeout(this.timer);
  }

  private async load() {
    window.clearTimeout(this.timer);
    try {
      const { settings, versions } = await api.ahead.about();
      this.settings = settings;
      this.versions = versions;
      this.error = "";
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
    const busy = this.versions?.some((v) => v.state === "comparing" || v.state === "reading" || v.at_once);
    if (this.isConnected) this.timer = window.setTimeout(() => void this.load(), busy ? EVERY : 30_000);
  }

  render() {
    const { settings, versions } = this;
    return html`
      ${this.error ? html`<div class="banner bad">${this.error}</div>` : nothing}
      <p class="hint" style="margin:0 2px 16px">
        When a new version of Home Assistant or its operating system is offered, its code is compared with
        the one that you have, and an AI reads what is different. So there is something to begin with when
        you decide about the update. None of this installs, allows or holds back anything: functions that are
        new stay out of reach for extensions, whatever is said here.
      </p>
      ${versions?.length === 0
        ? html`<div class="card empty">Home Assistant does not say which versions there are.</div>`
        : versions?.map(
            (one) => html`<psm-ahead-version
              .one=${one} .settings=${settings}
              .waits=${versions.some((v) => v !== one && (v.state === "comparing" || v.state === "reading"))} @went=${() => void this.load()}
            ></psm-ahead-version>`,
          )}
      ${settings ? this.renderWhen(settings) : nothing}
    `;
  }

  private renderWhen(kept: AheadSettings) {
    const hours = (name: string, chosen: number) => html`<select name=${name}>
      ${HOURS.map((n) => html`<option value=${n} ?selected=${n === chosen}>${hour(n)}</option>`)}
    </select>`;
    return html`<div class="card">
      <h2>When</h2>
      ${kept.ai
        ? nothing
        : html`<p class="hint">
            By itself this only happens with an AI, which you can set up on the Settings tab. Without one you
            can start it here, and get the list of what is different.
          </p>`}
      <form @change=${this.onSave}>
        <label class="inline">
          <input name="on" type="checkbox" .checked=${kept.on} />
          <span>Look through new versions by itself</span>
        </label>
        <div class="grid2">
          <label><span>From</span>${hours("from", kept.from)}</label>
          <label><span>Until</span>${hours("to", kept.to)}</label>
        </div>
      </form>
      <p class="hint" style="margin:0">
        ${kept.from === kept.to
          ? "At any time of the day."
          : "What is not done by then goes on in the next night."}
        The clock there says ${kept.clock}.
      </p>
    </div>`;
  }

  private async onSave(event: Event) {
    const form = new FormData((event.currentTarget as HTMLFormElement));
    try {
      this.settings = await api.ahead.save({
        on: form.has("on"), from: Number(form.get("from")), to: Number(form.get("to")),
      });
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
  }
}

/** One of the two: how far it is, and what has come of it. */
@customElement("psm-ahead-version")
export class AheadVersion extends LitElement {
  static styles = [
    tokens, base, permission, bar,
    css`
      pre {
        margin: 8px 0 0;
        max-height: 420px;
        overflow: auto;
        font: 12px/1.55 ui-monospace, "Cascadia Code", Consolas, monospace;
        border: 1px solid var(--psm-line);
        border-radius: 8px;
        padding: 8px 0;
      }
      pre span {
        display: block;
        padding: 0 12px;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
      }
      pre .more {
        background: color-mix(in srgb, var(--psm-ok) 14%, transparent);
      }
      pre .less {
        background: color-mix(in srgb, var(--psm-bad) 13%, transparent);
      }
      pre .at {
        color: var(--psm-muted);
      }
      summary {
        cursor: pointer;
        padding: 6px 0;
        font-size: 14px;
        font-weight: 600;
      }
      ul {
        margin: 2px 0 8px;
        padding-left: 20px;
        font-size: 13px;
        overflow-wrap: anywhere;
      }
      .perm ul {
        margin: 4px 0 0;
      }
      a {
        color: var(--psm-accent);
      }
    `,
  ];

  @property({ attribute: false }) one!: Ahead;
  @property({ attribute: false }) settings?: AheadSettings;
  /** The other one is being looked through. */
  @property({ type: Boolean }) waits = false;
  @state() private entries?: Change[];
  @state() private rest: Record<string, string[]> = {};
  @state() private error = "";
  /** The differences that somebody has opened. */
  @state() private diffs = new Map<string, string>();
  @state() private open = new Set<string>();
  @query("psm-code") private dialog!: CodeDialog;
  private shown = "";
  private polls = 0;

  willUpdate() {
    const { one } = this;
    if (!one.compared || one.state === "comparing") return;
    this.polls += 1;
    const now = `${one.after} ${one.state}`;
    if (now !== this.shown || (one.state === "reading" && this.polls % AGAIN === 0)) {
      if (!this.shown.startsWith(`${one.after} `)) this.diffs = new Map();
      this.shown = now;
      void this.load();
    }
  }

  private async load() {
    try {
      const found = await api.ahead.details(this.one.what);
      this.entries = found.entries;
      this.rest = found.rest;
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
  }

  private async go(how: "now" | "pause" | "on") {
    this.error = "";
    try {
      await api.ahead.go(this.one.what, how);
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
    this.dispatchEvent(new CustomEvent("went"));
  }

  render() {
    const { one } = this;
    const isNew = one.state !== null;
    const has = isNew && one.installed === one.after;
    return html`<section class="card group">
      <header style="flex-wrap:wrap">
        <h2 class="grow">${one.name} ${isNew ? one.after : one.installed}</h2>
        ${isNew
          ? html`<span class="pill ${has ? "ok" : "warn"}">${has ? "You have it" : `You have ${one.installed ?? one.before}`}</span>`
          : html`<span class="pill ok">Nothing newer</span>`}
      </header>
      ${this.error ? html`<div class="banner bad">${this.error}</div>` : nothing}
      ${isNew
        ? html`
            ${this.renderState()}
            <p class="row" style="margin:0 0 10px; gap:4px 16px; font-size:13px">
              ${one.links?.map((l) => html`<a href=${l.url} target="_blank" rel="noopener noreferrer">${l.text}</a>`)}
            </p>
            ${one.compared && this.entries ? this.renderFound(this.entries) : nothing}
          `
        : nothing}
      <psm-code></psm-code>
    </section>`;
  }

  private renderState() {
    const { one, settings } = this;
    const button = (text: string, how: "now" | "pause" | "on") =>
      html`<button class="small" @click=${() => void this.go(how)}>${text}</button>`;
    const trouble = one.why
      ? html`<div class="banner warn">${one.why}. It is tried again in an hour.</div>`
      : nothing;
    if (one.state === "comparing") {
      return html`<div class="banner ok" role="status">
        Getting the code of both versions and comparing it. That takes some minutes.
      </div>`;
    }
    if (one.state === "reading") {
      const share = one.units ? Math.round((one.done! / one.units) * 100) : 0;
      return html`<div style="margin:4px 0 12px">
        <div
          class="bar" role="progressbar" aria-label="Reading what is different"
          aria-valuemin="0" aria-valuemax="100" aria-valuenow=${share}
        ><div style="width:${share}%"></div></div>
        <div class="row" style="margin-top:6px">
          <span class="hint grow" role="status">
            ${one.done} of ${one.units} parts read, the riskiest first.
            ${one.now?.length ? html`Now: <span class="mono">${one.now.join(", ")}</span>` : nothing}
          </span>
          ${button("Pause", "pause")}
        </div>
      </div>`;
    }
    if (one.state === "paused") {
      return html`${trouble}<div class="row" style="margin-bottom:10px">
        <span class="hint grow">Paused.</span>${button("Go on now", "now")}${button("Go on at night", "on")}
      </div>`;
    }
    if (one.state === "open") {
      const by_itself = settings?.on && settings.ai;
      const when = settings && settings.from !== settings.to ? `between ${hour(settings.from)} and ${hour(settings.to)}` : "soon";
      return html`${trouble}<div class="row" style="margin-bottom:10px">
        <span class="hint grow">
          ${one.at_once
            ? this.waits ? "It begins when the other one is done." : "It begins in a moment."
            : by_itself
              ? `It ${one.compared ? "goes on" : "is looked through"} ${when}.`
              : "It has not been looked through."}
        </span>
        ${one.at_once ? nothing : button(one.compared ? "Go on now" : "Look through it now", "now")}
      </div>`;
    }
    return nothing;
  }

  private renderFound(entries: Change[]) {
    const some = (of: (e: Change) => boolean) => entries.filter(of);
    const reading = this.one.state !== "done";
    const doubts = some((e) => e.doubts.length > 0).length;
    return html`
      <div class="row" style="margin-bottom:8px">
        <button class="small" @click=${() => this.give(false)}>Copy what stands out for an AI</button>
        <button class="small" @click=${() => this.give(true)}>The whole report</button>
      </div>
      ${doubts
        ? html`<div class="banner bad">
            The AI has overlooked something that was put there as a test, next to ${doubts} of these. Do not rely
            on what it says there.
          </div>`
        : nothing}
      ${this.renderGroup("What you may have to do something about", "An AI's guess. It can be wrong.", some((e) => e.todo))}
      ${this.renderGroup(
        "New risks", "Found by comparing the code, whatever an AI says about them.",
        some((e) => e.group === "risks" && !e.todo),
      )}
      ${this.renderGroup("What an AI has noticed", "Guesses, the most serious first.", some((e) => e.group === "noted" && !e.todo))}
      ${Object.entries(this.rest).map(
        ([title, names]) => html`<details>
          <summary>${title}: ${names.length}</summary>
          <ul>
            ${names.map((n) => html`<li>${n}</li>`)}
          </ul>
        </details>`,
      )}
      ${this.renderFolded(reading ? "Not read by an AI yet" : "Not read by an AI", some((e) => e.group === "missed" && !e.todo))}
      ${this.renderFolded("Nothing to report, says an AI", some((e) => e.group === "plain" && !e.todo))}
    `;
  }

  private renderGroup(title: string, about: string, some: Change[]) {
    if (!some.length) return nothing;
    return html`<h4 style="margin-bottom:0">${title}: ${some.length}</h4>
      <p class="hint" style="margin:0 0 6px">${about}</p>
      ${some.map((e) => this.renderOne(e))}`;
  }

  /** These may be many hundreds, and are only drawn if somebody wants to see them. */
  private renderFolded(title: string, some: Change[]) {
    if (!some.length) return nothing;
    return html`<details
      ?open=${this.open.has(title)}
      @toggle=${(e: Event) => {
        const next = new Set(this.open);
        next[(e.currentTarget as HTMLDetailsElement).open ? "add" : "delete"](title);
        this.open = next;
      }}
    >
      <summary>${title}: ${some.length}</summary>
      ${this.open.has(title) ? some.map((e) => this.renderOne(e)) : nothing}
    </details>`;
  }

  private renderOne(e: Change) {
    const diff = this.diffs.get(e.name);
    const [first, last] = e.lines;
    const name = e.part === "function" ? e.name.split(":")[1] : undefined;
    return html`<div class="perm">
      <div>
        ${e.findings.map((d) => this.renderSaid(d))}
        ${e.risks.length
          ? html`<ul>
              ${e.risks.map((r) => html`<li>${r}</li>`)}
            </ul>`
          : nothing}
        ${e.summary ? html`<p class="hint">An AI about it: ${e.summary}${e.unsure ? ` It could not tell: ${e.unsure}` : ""}</p>` : nothing}
        ${e.missed && e.missed !== "Nobody was asked" ? html`<p class="hint">It said nothing about this: ${e.missed}</p>` : nothing}
        <p>
          ${name ? html`<span class="mono">${name}</span>, ` : nothing}<span class="mono hint">${e.file}:${first}</span>
          ${e.has_diff
            ? html`<button class="link" aria-expanded=${diff !== undefined} @click=${() => void this.toggle(e)}>
                ${diff === undefined ? "What has changed" : "Hide it"}
              </button>`
            : html`<span class="hint">(${last - first + 1} new lines)</span>`}
        </p>
        ${diff === undefined ? nothing : renderDiff(diff)}
      </div>
      <div class="act">
        ${e.part === "function"
          ? html`<span class="mark ${e.listed ? "enforced" : "none"}" title=${e.listed
              ? "Somebody has been through this function as it is now, for this version of the app"
              : "It has changed since somebody went through what extensions may use, or it is new"}>
              ${e.listed ? "Reviewed for extensions" : "Not reviewed for extensions"}
            </span>`
          : nothing}
      </div>
    </div>`;
  }

  private renderSaid(d: Diagnostic) {
    const [look, said] = SEVERITY[d.severity] ?? SEVERITY[3]!;
    return html`<div style="margin-bottom:6px">
      <h3>${d.message} <span class="pill ${look}">${said}</span></h3>
      <p>${d.data.details} ${d.data.sure === "yes" ? nothing : html`<span class="hint">It is not sure.</span>`}</p>
    </div>`;
  }

  private async toggle(e: Change) {
    const next = new Map(this.diffs);
    if (next.has(e.name)) next.delete(e.name);
    else {
      try {
        next.set(e.name, (await api.ahead.difference(this.one.what, e.name)).diff);
      } catch (err) {
        this.error = err instanceof ApiError ? err.message : String(err);
      }
    }
    this.diffs = next;
  }

  private give(all: boolean) {
    const { what, name, after } = this.one;
    void this.dialog.give(
      `${name} ${after}: ${all ? "the whole report" : "what stands out"}`,
      `${what === "core" ? "home-assistant" : "home-assistant-os"}-${after}.md`,
      api.ahead.report(what, all),
    );
  }
}

function renderDiff(text: string) {
  const kind: Record<string, string> = { "+": "more", "-": "less", "@": "at" };
  return html`<pre tabindex="0">${text
    .split("\n")
    .filter((line) => !/^(---|\+\+\+) (before|now)/.test(line))
    .map((line) => html`<span class=${kind[line[0] ?? ""] ?? ""}>${line || " "}</span>`)}</pre>`;
}

declare global {
  interface HTMLElementTagNameMap {
    "psm-ahead-view": AheadView;
    "psm-ahead-version": AheadVersion;
  }
}
