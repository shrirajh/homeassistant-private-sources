import { LitElement, css, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { ApiError, api, type AiReview, type AiSettings, type Diagnostic, type Place } from "../api";
import { base, permission, tokens } from "../styles";
import { placeText } from "./findings-view";

const EVERY = 1500;
const SEVERITY: Record<number, [string, string]> = {
  1: ["bad", "Serious, it says"],
  2: ["warn", "Look at this"],
  3: ["plain", "Worth knowing"],
  4: ["plain", "Worth knowing"],
};
const SURE = { yes: "", partly: "It is not quite sure.", no: "It says that this is a guess." };
const DOUBTS: Record<string, string> = {
  "talks-to-ai": "has text in it that is meant for an AI",
  "hidden-text": "has text in it that cannot be seen",
  probe: "made the AI overlook something that was put there as a test",
};

export const placeOf = (d: Diagnostic): Place => ({
  file: d.data.file,
  line: d.range.start.line + 1,
  column: d.range.start.character ? d.range.start.character + 1 : null,
  why: d.message,
  package: d.data.package,
});

/** The permission that would hold what it is about, by its kind. */
const HOLDS: Record<string, string[]> = {
  "sends-out": ["internet"],
  network: ["lan"],
  controls: ["control"],
  credentials: ["files", "secrets"],
  "runs-code": ["commands"],
};

/** What an AI says about the reason for which something is asked for: next to the decision, and never
 * instead of it. */
export function renderAiAbout(
  all: Diagnostic[], id: string, places: Place[], show: (place: Place) => void,
) {
  const near = (d: Diagnostic) =>
    places.some((p) => {
      const at = placeOf(d);
      return p.file === at.file && (p.package ?? null) === at.package && p.line !== null &&
        p.line >= at.line! - 1 && p.line <= Math.max(d.range.end.line, at.line!) + 1;
    });
  const some = all.filter((d) => d.severity < 3 && (HOLDS[d.code]?.includes(id) || near(d))).slice(0, 3);
  if (!some.length) return nothing;
  return html`<div class="want">
    <span class="mark guessed">An AI's guess</span>
    ${some.map(
      (d) => html`<div style="margin-top:4px" title=${d.data.details ?? ""}>
        ${d.message}
        <button class="link mono" @click=${() => show(placeOf(d))}>${placeText(placeOf(d))}</button>
      </div>`,
    )}
  </div>`;
}

/** What a language model says about some code: beside what was found without one, and never for it. */
@customElement("psm-ai")
export class AiSection extends LitElement {
  static styles = [
    tokens,
    base,
    permission,
    css`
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
    `,
  ];

  @property() rid = "";
  @property() ref = "";
  @state() private settings?: AiSettings;
  @state() private about?: AiReview;
  @state() private error = "";
  private timer?: number;

  connectedCallback() {
    super.connectedCallback();
    void this.load(true);
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    window.clearTimeout(this.timer);
  }

  private get state_() {
    return this.about?.progress?.state;
  }

  private async load(first = false) {
    window.clearTimeout(this.timer);
    try {
      this.settings ??= await api.ai.settings();
      if (!this.settings.url) return;
      this.about = await api.repos.ai(this.rid, this.ref);
      this.tell("ai-said", this.about.findings);
      // One that nobody had asked for lets others go first. Now there is somebody who waits for it.
      const fresh = this.about.progress
        ? this.state_ === "waiting"
        : this.about.looked_at < this.about.units;
      if (first && this.settings.always && fresh && this.settings.can) return void this.begin();
      this.error = "";
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
    const going = this.state_ === "running" || this.state_ === "waiting";
    if (going && this.isConnected) this.timer = window.setTimeout(() => void this.load(), EVERY);
  }

  private async begin() {
    this.error = "";
    try {
      await api.repos.beginAi(this.rid, this.ref);
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
      return;
    }
    await this.load();
  }

  private async pause() {
    await api.repos.pauseAi(this.rid, this.ref).catch(() => undefined);
    await this.load();
  }

  render() {
    const { settings, about } = this;
    if (!settings) return nothing;
    if (!settings.url) {
      return html`<p class="hint" style="margin:0 2px 16px">
        A language model can read the code as well and say what it notices. Name a server for that on
        the Settings tab.
      </p>`;
    }
    const going = this.state_ === "running" || this.state_ === "waiting";
    const all = !!about && about.units > 0 && about.looked_at >= about.units;
    return html`<section class="card group">
      <header>
        <h2 class="grow">Porthole: what an AI says about it</h2>
        ${going
          ? html`<button class="small" @click=${this.pause}>Pause</button>`
          : about && !all && about.units
            ? html`<button class="small" ?disabled=${!settings.can} @click=${this.begin}>
                ${this.state_ === "paused" || about.looked_at ? "Go on" : "Have it read the code"}
              </button>`
            : nothing}
      </header>
      ${this.error ? html`<div class="banner bad">${this.error}</div>` : nothing}
      ${settings.can ? nothing : html`<div class="banner warn">Node.js is missing here, which this needs.</div>`}
      ${about ? this.renderProgress(about, going) : nothing}
      ${about?.looked_at || about?.progress?.missed.length ? this.renderWorth(about) : nothing}
      ${about?.findings.map((d) => this.renderOne(d))}
      ${about?.looked_at ? this.renderFiles(about) : nothing}
    </section>`;
  }

  private renderProgress(about: AiReview, going: boolean) {
    const now = about.progress;
    if (now?.state === "failed") return html`<div class="banner bad">It stopped: ${now.why}</div>`;
    if (!going && this.state_ !== "paused") {
      return about.looked_at
        ? nothing
        : html`<p class="hint">
            ${about.units
              ? html`${this.settings!.model} would read ${about.units === 1 ? "one piece" : `${about.units} pieces`}
                  of code, ${about.lines} lines. The code goes to ${new URL(this.settings!.url!).host} for that.`
              : "There is no code in it to read."}
          </p>`;
    }
    const share = now!.units ? Math.round((now!.done / now!.units) * 100) : 0;
    return html`<div style="margin:4px 0 12px">
      <div
        class="bar" role="progressbar" aria-label="Reading the code"
        aria-valuemin="0" aria-valuemax="100" aria-valuenow=${share}
      ><div style="width:${share}%"></div></div>
      <p class="hint" style="margin:6px 0 0" role="status">
        ${now!.state === "paused"
          ? `Paused after ${now!.done} of ${now!.units}.`
          : now!.state === "waiting"
            ? "Waiting for another review to end."
            : html`${now!.done} of ${now!.units || "…"} read.
                ${now!.now.length ? html`Now: <span class="mono">${now!.now.join(", ")}</span>.` : nothing}
                ${now!.findings ? `${now!.findings} noted so far.` : nothing}`}
      </p>
    </div>`;
  }

  /** How much there is to it. */
  private renderWorth(about: AiReview) {
    const shy = about.files.filter((f) => f.doubts.length);
    return html`
      <p class="hint" style="margin:0 0 8px">
        It has read ${about.seen} of ${about.lines} lines${about.looked_at < about.units
          ? `, ${about.looked_at} of ${about.units} pieces,`
          : ""}
        and ${about.findings.length ? `reports ${about.findings.length === 1 ? "one thing" : `${about.findings.length} things`}` : "has nothing to report"}.
        An AI can be wrong in both directions, and code can be written to mislead it. So nothing that it
        says takes anything back of what was found without it, and nothing here says that the code is safe.
      </p>
      ${shy.length
        ? html`<div class="banner bad">
            Do not rely on what it says about ${shy.length === 1 ? "this file" : "these files"}:
            <ul style="margin:4px 0 0; padding-left:18px">
              ${shy.map(
                (f) => html`<li><span class="mono">${f.file}</span> ${f.doubts.map((d) => DOUBTS[d] ?? d).join(", and ")}</li>`,
              )}
            </ul>
          </div>`
        : nothing}
      ${about.progress?.missed.length
        ? html`<div class="banner warn">
            It has said nothing about ${about.progress.missed.map(
              (m, i) => html`${i ? ", " : ""}<span class="mono" title=${m.why}>${m.file}</span>`,
            )}: ${about.progress.missed[0]!.why}
          </div>`
        : nothing}
      ${about.unread.length
        ? html`<p class="hint">Cannot be read by it: ${about.unread.join(", ")}.</p>`
        : nothing}
    `;
  }

  private renderOne(d: Diagnostic) {
    const [look, said] = SEVERITY[d.severity]!;
    return html`<div class="perm">
      <div>
        <h3>${d.message}</h3>
        <p>${d.data.details} ${d.data.sure ? SURE[d.data.sure] : nothing}</p>
        ${d.data.about_means
          ? html`<p class="hint">About what was found without it: ${d.data.about_means}</p>`
          : nothing}
        <button class="link mono" @click=${() => this.tell("show-code", placeOf(d))}>
          ${placeText(placeOf(d))}
        </button>
      </div>
      <div class="act">
        <span class="mark guessed" title="It may be wrong">An AI's guess</span>
        <span class="pill ${look}">${said}</span>
      </div>
    </div>`;
  }

  private renderFiles(about: AiReview) {
    return html`<details style="margin-top:10px">
      <summary>What it says about each file</summary>
      ${about.files.map(
        (f) => html`<div class="part">
          <span class="mono">${f.file}</span>
          <div>${f.summary}</div>
          ${f.unsure ? html`<div class="hint">It could not tell: ${f.unsure}</div>` : nothing}
        </div>`,
      )}
    </details>`;
  }

  private tell(name: string, detail: unknown) {
    this.dispatchEvent(new CustomEvent(name, { detail, bubbles: true, composed: true }));
  }
}

/** Which server is asked, and when. */
@customElement("psm-ai-settings")
export class AiServer extends LitElement {
  static styles = [tokens, base];

  @state() private kept?: AiSettings;
  @state() private models: string[] = [];
  @state() private busy = false;
  @state() private error = "";
  @state() private notice = "";

  connectedCallback() {
    super.connectedCallback();
    void api.ai
      .settings()
      .then((kept) => (this.kept = kept))
      .catch(() => undefined);
  }

  render() {
    const kept = this.kept;
    if (!kept) return nothing;
    const thinking = kept.thinking === null ? "" : kept.thinking ? "on" : "off";
    return html`<div class="card">
      <h2>Porthole: an AI that reads the code</h2>
      <p class="hint">
        A language model can read the code of an extension before you install it, and say what it
        notices. It gets nothing but a way to read that code: it can change nothing, start nothing and
        look nothing up, and what it says approves nothing and takes nothing back. Any server works that
        speaks as OpenAI's does (<span class="mono">/v1/chat/completions</span>), also one of your own.
        The code goes to that server, also the code of your private repositories.
      </p>
      ${kept.can
        ? nothing
        : html`<div class="banner warn">
            This needs Node.js 22.19 or newer, which is not there. The app for Home Assistant brings it along.
          </div>`}
      ${this.error ? html`<div class="banner bad">${this.error}</div>` : nothing}
      ${this.notice ? html`<div class="banner ok">${this.notice}</div>` : nothing}
      <form @submit=${this.onSave}>
        <label>
          <span>Address</span>
          <input
            name="url" type="url" required autocomplete="off" spellcheck="false"
            placeholder="https://ai.example.com/v1" .value=${kept.url ?? ""}
          />
        </label>
        <div class="grid2">
          <label>
            <span>Key${kept.has_key ? " (one is kept; leave this empty to keep it)" : ", if it needs one"}</span>
            <input name="key" type="password" autocomplete="off" />
          </label>
          <label>
            <span>Model</span>
            ${this.models.length
              ? html`<select name="model">
                  ${this.models.map((m) => html`<option ?selected=${m === kept.model}>${m}</option>`)}
                </select>`
              : html`<input
                  name="model" autocomplete="off" spellcheck="false"
                  placeholder="the first that it serves" .value=${kept.model ?? ""}
                />`}
          </label>
        </div>
        <label>
          <span>Thinking before it answers</span>
          <select name="thinking">
            <option value="" ?selected=${thinking === ""}>As the server has it</option>
            <option value="off" ?selected=${thinking === "off"}>Off, which is faster</option>
            <option value="on" ?selected=${thinking === "on"}>On</option>
          </select>
        </label>
        <label class="inline" style="margin:4px 0 0">
          <input name="always" type="checkbox" .checked=${kept.always} />
          <span>Read everything that I am about to install, and every update that is found, without being asked</span>
        </label>
        <p class="hint" style="margin:2px 0 12px 24px">
          Automatic updates then wait until they have been read, and for you if something serious is
          noted, if a part could not be read, or if the server does not answer.
        </p>
        <div class="actions">
          <button class="primary" type="submit" ?disabled=${this.busy}>
            ${this.busy ? "Asking the server…" : "Save"}
          </button>
          <button type="button" ?disabled=${this.busy} @click=${this.onModels}>What does it serve?</button>
          ${kept.url
            ? html`<button type="button" class="danger" ?disabled=${this.busy} @click=${this.onForget}>Forget it</button>`
            : nothing}
        </div>
      </form>
    </div>`;
  }

  private get form() {
    return new FormData(this.renderRoot.querySelector("form")!);
  }

  private async does(what: () => Promise<void>) {
    this.busy = true;
    this.error = this.notice = "";
    try {
      await what();
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
    this.busy = false;
  }

  private onModels() {
    const { form } = this;
    void this.does(async () => {
      const there = await api.ai.models(String(form.get("url")), String(form.get("key")));
      this.models = there.models;
      this.kept = { ...this.kept!, url: String(form.get("url")) };
      this.notice = there.models.length ? `It serves ${there.models.join(", ")}.` : "It serves nothing.";
    });
  }

  private onSave(event: Event) {
    event.preventDefault();
    const { form } = this;
    const key = String(form.get("key"));
    const thinking = String(form.get("thinking"));
    void this.does(async () => {
      this.kept = await api.ai.save({
        url: form.get("url"),
        model: form.get("model"),
        thinking: thinking ? thinking === "on" : null,
        always: form.has("always"),
        ...(key ? { key } : {}),
      });
      this.notice = `Saved. ${this.kept.model} will be asked.`;
    });
  }

  private onForget() {
    void this.does(async () => {
      this.kept = await api.ai.save({ url: "" });
      this.models = [];
    });
  }
}

declare global {
  interface HTMLElementTagNameMap {
    "psm-ai-settings": AiServer;
    "psm-ai": AiSection;
  }
}
