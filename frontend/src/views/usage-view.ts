import { LitElement, css, html, nothing, svg } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { ApiError, api, type Range, type Use, type UseOver, type Uses } from "../api";
import { base, tokens } from "../styles";

const RANGES: [Range, string][] = [
  ["day", "Day"],
  ["week", "Week"],
  ["months", "Two months"],
  ["years", "Two years"],
];

export function percent(value: number | null | undefined): string {
  if (value === null || value === undefined) return "–";
  return `${value < 9.95 ? value.toFixed(1) : Math.round(value)}%`;
}

export function bytes(value: number | null | undefined): string {
  if (value === null || value === undefined) return "–";
  const mb = value / 1048576;
  if (mb >= 999.5) return `${(mb / 1024).toFixed(1)} GB`;
  return `${mb < 9.95 ? mb.toFixed(1) : Math.round(mb)} MB`;
}

function when(at: number, span: number): string {
  const date = new Date(at * 1000);
  return span >= 86400
    ? date.toLocaleDateString(undefined, { dateStyle: "medium" })
    : date.toLocaleString(undefined, { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

/** A number that is easy to read, and not below this one. */
function round(value: number, unit: number): number {
  const steps = [1, 2, 2.5, 5, 10];
  const size = 10 ** Math.floor(Math.log10(Math.max(value / unit, 1e-9)));
  return steps.map((s) => s * size * unit).find((s) => s >= value * 0.9999) ?? value;
}

/** One measure over time. Three of these are below each other and share what the pointer is at. */
@customElement("psm-trend")
export class Trend extends LitElement {
  static styles = [
    tokens,
    base,
    css`
      :host {
        display: block;
        margin: 0 0 18px;
      }
      .head {
        display: flex;
        flex-wrap: wrap;
        gap: 2px 12px;
        align-items: baseline;
        margin-bottom: 4px;
      }
      .head b {
        font-size: 18px;
        font-variant-numeric: tabular-nums;
      }
      svg {
        display: block;
        width: 100%;
        touch-action: pan-y;
        border-radius: 6px;
      }
      text {
        font: 11px system-ui, sans-serif;
        fill: var(--psm-muted);
      }
      .grid {
        stroke: var(--psm-line);
        stroke-width: 1;
      }
      .line {
        fill: none;
        stroke: var(--psm-accent);
        stroke-width: 2;
        stroke-linejoin: round;
        stroke-linecap: round;
      }
      .area {
        fill: var(--psm-accent);
        opacity: 0.1;
      }
      .usual {
        stroke: var(--psm-muted);
        stroke-width: 1.5;
        stroke-dasharray: 6 4;
      }
      .at {
        stroke: var(--psm-fg);
        stroke-width: 1;
        opacity: 0.5;
      }
      circle {
        fill: var(--psm-accent);
        stroke: var(--psm-card);
        stroke-width: 2;
      }
    `,
  ];

  @property() name = "";
  @property({ attribute: false }) over!: UseOver;
  /** Which of the numbers of a point it is. */
  @property({ type: Number }) which = 1;
  @property({ attribute: false }) format: (value: number | null | undefined) => string = percent;
  /** The steps of the axis are round numbers of these. */
  @property({ type: Number }) unit = 1;
  @property({ attribute: false }) usual: number | null = null;
  @property({ attribute: false }) at: number | null = null;
  @state() private width = 600;
  private watching?: ResizeObserver;

  connectedCallback() {
    super.connectedCallback();
    this.watching = new ResizeObserver(([e]) => (this.width = Math.max(260, e!.contentRect.width)));
    this.watching.observe(this);
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    this.watching?.disconnect();
  }

  private get points() {
    return this.over.points.filter((p) => p[this.which] !== null) as [number, ...number[]][];
  }

  render() {
    const { over, width, which } = this;
    const [left, right, top, height, bottom] = [54, 8, 8, 104, 20];
    const points = this.points;
    if (!points.length) {
      return html`<div class="head"><span class="hint">${this.name}</span></div>
        <p class="hint" style="margin:0">Nothing has been measured in this time.</p>`;
    }
    const most = round(Math.max(...points.map((p) => p[which]!), this.usual ?? 0, this.unit), this.unit);
    const x = (at: number) => left + ((at - over.from) / (over.to - over.from)) * (width - left - right);
    const y = (value: number) => top + height - (value / most) * height;
    const here = this.at === null ? undefined : nearest(points, this.at);
    const last = points[points.length - 1]!;
    const shown = here ?? last;

    // Where nothing was measured there is no line.
    const parts: [number, ...number[]][][] = [];
    for (const p of points) {
      const part = parts[parts.length - 1];
      if (part && p[0] - part[part.length - 1]![0] < over.span * 2.5) part.push(p);
      else parts.push([p]);
    }
    const path = (part: [number, ...number[]][]) =>
      part.map((p, i) => `${i ? "L" : "M"}${x(p[0]).toFixed(1)} ${y(p[which]!).toFixed(1)}`).join("");
    return html`
      <div class="head">
        <span class="hint">${this.name}</span>
        <b>${this.format(shown[which])}</b>
        <span class="hint">${here ? when(here[0], over.span) : over.span < 3600 ? "now" : "the last of these"}</span>
        ${this.usual === null ? nothing : html`<span class="hint">usually below ${this.format(this.usual)}</span>`}
      </div>
      <svg
        viewBox="0 0 ${width} ${top + height + bottom}" height=${top + height + bottom} role="img" tabindex="0"
        aria-label="${this.name}: ${this.format(last[which])}, at most ${this.format(Math.max(...points.map((p) => p[which]!)))} in this time"
        @pointermove=${(e: PointerEvent) => {
          const box = (e.currentTarget as SVGElement).getBoundingClientRect();
          this.tell(over.from + ((e.clientX - box.left - left) / (width - left - right)) * (over.to - over.from));
        }}
        @pointerleave=${() => this.tell(null)}
        @blur=${() => this.tell(null)}
        @keydown=${(e: KeyboardEvent) => {
          const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
          if (!step) return;
          e.preventDefault();
          const next = points[Math.min(Math.max(points.indexOf(shown) + step, 0), points.length - 1)]!;
          this.tell(next[0]);
        }}
      >
        ${[0, 0.5, 1].map(
          (n) => svg`<line class="grid" x1=${left} x2=${width - right} y1=${y(most * n)} y2=${y(most * n)}></line>
            <text x=${left - 8} y=${y(most * n) + 4} text-anchor="end">${this.format(most * n).replace(".0", "")}</text>`,
        )}
        ${times(over, width < 480 ? 3 : 6).map(
          ([at, text]) => svg`<text x=${x(at)} y=${top + height + 15} text-anchor="middle">${text}</text>`,
        )}
        ${this.usual === null
          ? nothing
          : svg`<line class="usual" x1=${left} x2=${width - right} y1=${y(this.usual)} y2=${y(this.usual)}></line>`}
        ${parts.map(
          (part) => svg`<path class="area" d="${path(part)}L${x(part[part.length - 1]![0]).toFixed(1)} ${y(0)}L${x(part[0]![0]).toFixed(1)} ${y(0)}Z"></path>
            <path class="line" d=${path(part)}></path>`,
        )}
        ${here ? svg`<line class="at" x1=${x(here[0])} x2=${x(here[0])} y1=${top} y2=${top + height}></line>` : nothing}
        <circle cx=${x(shown[0])} cy=${y(shown[which]!)} r="5"></circle>
      </svg>
    `;
  }

  private tell(at: number | null) {
    this.dispatchEvent(new CustomEvent("at", { detail: at }));
  }
}

function nearest(points: [number, ...number[]][], at: number) {
  return points.reduce((a, b) => (Math.abs(b[0] - at) < Math.abs(a[0] - at) ? b : a));
}

/** Hours, days or months to go by, at round times. */
function times(over: UseOver, most: number): [number, string][] {
  const length = over.to - over.from;
  const months = length > 200 * 86400;
  const found: [number, string][] = [];
  const date = new Date(over.from * 1000);
  date.setMinutes(0, 0, 0);
  if (length > 2 * 86400) date.setHours(0);
  if (months) date.setDate(1);
  while (date.getTime() / 1000 < over.to) {
    const at = date.getTime() / 1000;
    if (at > over.from + length * 0.02 && at < over.to - length * 0.02) {
      const text = months
        ? date.toLocaleDateString(undefined, { month: "short", year: "2-digit" })
        : length > 2 * 86400
          ? date.toLocaleDateString(undefined, { day: "numeric", month: "short" })
          : date.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
      found.push([at, text]);
    }
    if (months) date.setMonth(date.getMonth() + 1);
    else if (length > 2 * 86400) date.setDate(date.getDate() + 1);
    else date.setHours(date.getHours() + 1);
  }
  const every = Math.ceil(found.length / most);
  return found.filter((_, i) => i % every === 0);
}

/** What one extension takes, and has taken. */
@customElement("psm-usage")
export class UsageView extends LitElement {
  static styles = [tokens, base];

  @property({ attribute: false }) domains: string[] = [];
  @state() private uses?: Uses;
  @state() private over = new Map<string, UseOver>();
  @state() private range: Range = "week";
  @state() private at: number | null = null;
  @state() private error = "";
  private timer?: number;

  connectedCallback() {
    super.connectedCallback();
    void this.load();
    this.timer = window.setInterval(() => void this.load(), 60_000);
  }

  disconnectedCallback() {
    super.disconnectedCallback();
    window.clearInterval(this.timer);
  }

  private async load() {
    try {
      this.uses = await api.usage.about();
      const here = this.domains.filter((d) => this.uses!.extensions[d]);
      const range = this.range;
      const all = await Promise.all(here.map((d) => api.usage.over(d, range)));
      if (range !== this.range) return; // somebody was faster
      this.over = new Map(here.map((d, i) => [d, all[i]!]));
      this.error = "";
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
  }

  render() {
    const here = this.domains.filter((d) => this.uses?.extensions[d]);
    return html`
      ${this.error ? html`<div class="banner bad">${this.error}</div>` : nothing}
      ${this.uses && !here.length
        ? html`<div class="card empty">
            Nothing has been measured yet. That begins a few minutes after it is started, and takes the current
            helper (Settings tab).
          </div>`
        : here.map((d) => this.renderOne(d, this.uses!.extensions[d]!, here.length > 1))}
    `;
  }

  private renderOne(domain: string, use: Use, several: boolean) {
    const over = this.over.get(domain);
    const machine = this.uses!.machine;
    const trend = (name: string, which: number, format: typeof percent, unit: number, usual: number | null) =>
      html`<psm-trend
        .name=${name} .over=${over!} .which=${which} .format=${format} .unit=${unit} .usual=${usual} .at=${this.at}
        @at=${(e: CustomEvent<number | null>) => (this.at = e.detail)}
      ></psm-trend>`;
    return html`<section class="card">
      <div class="row" style="margin-bottom:10px">
        <h2 class="grow">${several ? use.name : "What it uses"}</h2>
        <div class="row" role="group" aria-label="Time" style="gap:4px">
          ${RANGES.map(
            ([id, name]) => html`<button
              class="small" aria-pressed=${this.range === id}
              style=${this.range === id ? "border-color:var(--psm-accent); color:var(--psm-accent)" : ""}
              @click=${() => {
                this.range = id;
                this.at = null;
                void this.load();
              }}
            >${name}</button>`,
          )}
        </div>
      </div>
      ${use.unusual.map((u) => html`<div class="banner warn"><b>More than usual.</b> ${u.text}.</div>`)}
      ${over
        ? html`
            ${trend(`Processor, of one${machine.processors ? ` out of ${machine.processors}` : ""}`, 1, percent, 1, use.usual.cpu)}
            ${trend("Memory", 2, bytes, 1048576, use.usual.memory)} ${trend("Disk", 3, bytes, 1048576, null)}
            <p class="hint" style="margin:0">
              With all programs that it starts. The disk is its own folder, its Python packages, what it keeps in
              Home Assistant's storage and its temporary files${use.whole ? "" : ", and there is more than was counted"}.
              Not counted is what it writes into folders that you share with it, and what its entities take in Home
              Assistant's database.
            </p>
            ${this.renderTable(over)}
          `
        : nothing}
    </section>`;
  }

  private renderTable(over: UseOver) {
    const rows = [...over.points].reverse().slice(0, 100);
    return html`<details style="margin-top:10px">
      <summary>As a table${over.points.length > rows.length ? ", the last 100" : ""}</summary>
      <div class="scroll">
        <table class="list">
          <thead><tr><th>Time</th><th>Processor</th><th>Memory</th><th>Disk</th></tr></thead>
          <tbody>
            ${rows.map(
              (p) => html`<tr>
                <td>${when(p[0], over.span)}</td><td>${percent(p[1])}</td><td>${bytes(p[2])}</td><td>${bytes(p[3])}</td>
              </tr>`,
            )}
          </tbody>
        </table>
      </div>
    </details>`;
  }
}

/** All of them next to each other, so that one that stands out does. */
@customElement("psm-usage-table")
export class UsageTable extends LitElement {
  static styles = [
    tokens,
    base,
    css`
      .wide {
        overflow-x: auto;
      }
      td.n,
      th.n {
        text-align: right;
        font-variant-numeric: tabular-nums;
        white-space: nowrap;
      }
      polyline {
        fill: none;
        stroke: var(--psm-accent);
        stroke-width: 1.5;
        stroke-linejoin: round;
      }
      .now {
        fill: var(--psm-accent);
      }
      @media (max-width: 600px) {
        .week {
          display: none;
        }
      }
    `,
  ];

  @property({ attribute: false }) uses?: Uses;

  render() {
    const all = Object.entries(this.uses?.extensions ?? {});
    if (!all.length) return nothing;
    const { machine } = this.uses!;
    const sum = (of: (u: Use) => number | null) => {
      const known = all.map(([, u]) => of(u)).filter((n) => n !== null);
      return known.length ? known.reduce((a, b) => a + b, 0) : null;
    };
    const strange = (u: Use) => (u.unusual.length ? 1 : 0);
    all.sort(([, a], [, b]) => strange(b) - strange(a) || (b.cpu ?? 0) - (a.cpu ?? 0));
    return html`<div class="card">
      <h2>What they use</h2>
      <p class="hint">
        Together ${percent(sum((u) => u.cpu))} of one processor${machine.processors ? ` (there are ${machine.processors})` : ""},
        ${bytes(sum((u) => u.memory))} of memory${machine.memory ? ` out of ${bytes(machine.memory)}` : ""} and
        ${bytes(sum((u) => u.disk))} on the disk${machine.free ? `, which has ${bytes(machine.free)} free` : ""}.
        Only of those that run in a process of their own.
      </p>
      <div class="wide">
        <table class="list">
          <thead>
            <tr>
              <th>Extension</th><th class="n">Processor</th><th class="n">Memory</th><th class="n">Disk</th>
              <th class="week">Processor, last 7 days</th>
            </tr>
          </thead>
          <tbody>
            ${all.map(
              ([domain, u]) => html`<tr>
                <td>
                  <button class="link" @click=${() => this.open(domain)}>${u.name}</button>
                  ${u.running ? nothing : html`<span class="hint">not running</span>`}
                  ${u.unusual.map(
                    (one) => html`<div style="margin-top:2px"><span class="pill warn">More than usual</span>
                      <span class="hint">${one.text}</span></div>`,
                  )}
                </td>
                <td class="n">${percent(u.cpu)}</td><td class="n">${bytes(u.memory)}</td><td class="n">${bytes(u.disk)}</td>
                <td class="week">${spark(u)}</td>
              </tr>`,
            )}
          </tbody>
        </table>
      </div>
    </div>`;
  }

  private open(domain: string) {
    this.dispatchEvent(new CustomEvent("open-usage", { detail: domain }));
  }
}

/** Its own scale: this is about whether it is as it was, and the numbers are next to it. */
function spark(use: Use) {
  const points = use.week.filter((p) => p[1] !== null) as [number, number, number | null][];
  if (points.length < 2) return html`<span class="hint">not known yet</span>`;
  const [first, last] = [points[0]![0], points[points.length - 1]![0]];
  const most = Math.max(...points.map((p) => p[1]), 1);
  const x = (at: number) => 3 + ((at - first) / (last - first)) * 134;
  const y = (value: number) => 25 - (value / most) * 21;
  return html`<svg width="140" height="28" role="img" aria-label="At most ${percent(most)} in the last 7 days">
    <title>At most ${percent(most)}</title>
    ${svg`<polyline points=${points.map((p) => `${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join(" ")}></polyline>
      <circle class="now" cx=${x(last)} cy=${y(points[points.length - 1]![1])} r="2.5"></circle>`}
  </svg>`;
}

declare global {
  interface HTMLElementTagNameMap {
    "psm-trend": Trend;
    "psm-usage": UsageView;
    "psm-usage-table": UsageTable;
  }
}
