import { css, html, nothing } from "lit";
import { customElement, property, query, state } from "lit/decorators.js";
import { api, type AccessOptions, type Entry, type HistoryEvent, type Overview, type Repo } from "../api";
import { askText, infoOf, itemText, mark, scopeChip, stateChip } from "../permissions";
import { base, permission, tokens } from "../styles";
import "./access-dialog";
import type { AccessDialog } from "./access-dialog";
import { Acting } from "./acting";

type Row = { one: Overview; entry: Entry };

/** One permission, and which extensions have it, were refused it, or never asked. */
@customElement("psm-permissions-view")
export class PermissionsView extends Acting {
  static styles = [
    tokens,
    base,
    permission,
    css`
      .split {
        display: grid;
        grid-template-columns: 270px minmax(0, 1fr);
        gap: 12px;
        align-items: start;
      }
      .side {
        padding: 8px;
        position: sticky;
        top: 8px;
        max-height: calc(100vh - 16px);
        overflow: auto;
      }
      .side h3 {
        padding: 10px 8px 4px;
        font-size: 12px;
        color: var(--psm-muted);
      }
      .side button {
        display: flex;
        width: 100%;
        gap: 6px;
        align-items: center;
        justify-content: space-between;
        padding: 6px 8px;
        border: 0;
        text-align: left;
      }
      .side button[aria-current="true"] {
        background: color-mix(in srgb, var(--psm-accent) 16%, transparent);
        font-weight: 600;
      }
      select.narrow {
        display: none;
      }
      @media (max-width: 720px) {
        .split {
          grid-template-columns: 1fr;
        }
        .side {
          display: none;
        }
        select.narrow {
          display: block;
          margin-bottom: 10px;
        }
      }
    `,
  ];

  @property() permission = "see";

  @state() private all: Overview[] = [];
  @state() private repos: Repo[] = [];
  @state() private options?: AccessOptions;
  @state() private events: HistoryEvent[] = [];
  @state() private search = "";
  @state() private wanted = "any";
  @state() private wide = "any";
  @query("psm-access-dialog") private editor!: AccessDialog;

  protected async load() {
    [this.options, this.all, this.repos, this.events] = await Promise.all([
      this.options ?? api.access(),
      api.permissions(),
      api.repos.list(),
      api.history().catch(() => []),
    ]);
  }

  private rows(id: string): Row[] {
    return this.all
      .filter((one) => one.category !== "theme")
      .map((one) => ({ one, entry: one.permissions.find((e) => e.id === id)! }));
  }

  /** Whether nothing holds it back, so that it has all of these without anybody having said so. */
  private free(one: Overview) {
    return one.how === "none";
  }

  render() {
    if (!this.options) {
      return html`${this.renderSaid()}<div class="card"><div class="empty">Loading…</div></div>`;
    }
    const info = infoOf(this.options.permissions, this.permission);
    return html`
      ${this.renderSaid()}
      <select
        class="narrow"
        aria-label="Permission"
        @change=${(e: Event) => (this.permission = (e.target as HTMLSelectElement).value)}
      >
        ${this.options.permissions.map(
          (p) => html`<option value=${p.id} ?selected=${p.id === this.permission}>${p.name}</option>`,
        )}
      </select>
      <div class="split">
        <aside class="card side">
          ${this.options.groups.map(
            (group) => html`<h3>${group.title}</h3>
              ${this.options!.permissions.filter((p) => p.group === group.id).map((p) => this.renderChoice(p.id, p.name))}`,
          )}
        </aside>
        <div>
          <div class="card">
            <h2>${info.name}</h2>
            <p class="hint" style="margin:0">${info.what}</p>
            ${info.warns ? html`<div class="note">${info.warns}</div>` : nothing}
            ${this.renderFilters()}
          </div>
          ${this.renderRows(info.id)}
        </div>
      </div>
      ${this.renderHistory()} <psm-access-dialog></psm-access-dialog>
    `;
  }

  private renderChoice(id: string, name: string) {
    const rows = this.rows(id);
    const asking = rows.filter((r) => r.one.how === "enforced" && r.entry.asking.length).length;
    const have = rows.filter((r) => this.free(r.one) || r.entry.state === "allowed").length;
    return html`<button
      aria-current=${id === this.permission ? "true" : "false"}
      @click=${() => (this.permission = id)}
    >
      <span>${name}</span>
      <span class="row" style="gap:4px; flex-wrap:nowrap">
        ${asking ? html`<span class="pill ask" title="${asking} asking">${asking}</span>` : nothing}
        <span class="pill plain" title="${have} have it">${have}</span>
      </span>
    </button>`;
  }

  private renderFilters() {
    const option = (now: string, value: string, name: string) =>
      html`<option value=${value} ?selected=${now === value}>${name}</option>`;
    return html`<div class="row" style="margin-top:12px">
      <input
        class="grow"
        type="search"
        placeholder="Search extensions, addresses, entities"
        aria-label="Search"
        .value=${this.search}
        @input=${(e: Event) => (this.search = (e.target as HTMLInputElement).value)}
      />
      <select style="width:auto" aria-label="State" @change=${(e: Event) => (this.wanted = (e.target as HTMLSelectElement).value)}>
        ${option(this.wanted, "any", "Any state")} ${option(this.wanted, "allowed", "Allowed")}
        ${option(this.wanted, "asking", "Asking")} ${option(this.wanted, "denied", "Denied")}
        ${option(this.wanted, "never", "Never asked")}
      </select>
      <select style="width:auto" aria-label="How much" @change=${(e: Event) => (this.wide = (e.target as HTMLSelectElement).value)}>
        ${option(this.wide, "any", "Everything or a list")} ${option(this.wide, "wide", "Everything")}
        ${option(this.wide, "list", "A list")}
      </select>
    </div>`;
  }

  private fits({ one, entry }: Row): boolean {
    const text = [one.name, one.slug, ...entry.items.map((i) => i.text), ...entry.asking.map(askText)];
    if (this.search && !text.join(" ").toLowerCase().includes(this.search.toLowerCase())) return false;
    const free = this.free(one);
    const wide = free || entry.wide;
    if (this.wide === "wide" && !wide) return false;
    if (this.wide === "list" && (wide || !entry.items.length)) return false;
    if (this.wanted === "any") return true;
    if (this.wanted === "asking") return one.how === "enforced" && entry.asking.length > 0;
    return this.wanted === (free ? "allowed" : entry.state);
  }

  private renderRows(id: string) {
    const rows = this.rows(id).filter((r) => this.fits(r));
    const isFree = (r: Row) => this.free(r.one);
    const asks = (r: Row) => !isFree(r) && r.one.how === "enforced" && r.entry.asking.length > 0;
    const parts: [string, (r: Row) => boolean][] = [
      ["No limits", isFree],
      ["Asking", asks],
      ["Allowed", (r) => !isFree(r) && !asks(r) && r.entry.state === "allowed"],
      ["Denied", (r) => !isFree(r) && !asks(r) && r.entry.state === "denied"],
      ["Never asked", (r) => !isFree(r) && !asks(r) && r.entry.state === "never"],
    ];
    if (!rows.length) return html`<div class="card"><div class="empty">Nothing fits this search.</div></div>`;
    return parts.map(([title, test]) => {
      const some = rows.filter(test);
      if (!some.length) return nothing;
      return html`<section class="card group">
        <header><h2 class="grow">${title}</h2><span class="hint">${some.length}</span></header>
        ${some.map((r) => this.renderRow(r, id))}
      </section>`;
    });
  }

  private renderRow({ one, entry }: Row, id: string) {
    const free = this.free(one);
    const asks = entry.asking.slice(0, 4).map(askText).join("; ");
    return html`<div class="perm">
      <div>
        <button class="link" @click=${() => this.go({ page: "extension", id: one.id })}><b>${one.name}</b></button>
        <p class="hint" style="overflow-wrap:anywhere">
          ${free
            ? one.category === "plugin"
              ? "A card, so it can do what whoever looks at it can"
              : "Runs inside Home Assistant, so it can do this without being asked"
            : entry.asking.length && one.how === "enforced"
              ? `Wants: ${asks}`
              : entry.items.length
                ? entry.items.map(itemText).join(", ")
                : one.slug}
        </p>
      </div>
      <div class="act">
        ${mark(free ? "none" : entry.how)} ${free ? html`<span class="pill wild">Everything</span>` : scopeChip(entry)}
        ${free
          ? html`<span class="pill bad">Cannot be denied</span>`
          : entry.asking.length && one.how === "enforced" && entry.state !== "allowed"
            ? html`<span class="pill ask">Asking</span>`
            : stateChip(entry)}
        ${one.how === "enforced"
          ? html`<button class="small" ?disabled=${this.busy !== ""} @click=${() => this.edit(one, id)}>
              ${entry.state === "allowed" ? "Change…" : "Allow…"}
            </button>`
          : nothing}
      </div>
    </div>`;
  }

  private renderHistory() {
    const events = this.events.filter((e) => e.gained?.length).slice(-30).reverse();
    if (!events.length) return nothing;
    return html`<details class="card">
      <summary><b>When extensions were allowed more</b></summary>
      ${events.map(
        (e) => html`<div class="part">
          <b>${e.name ?? e.domain}</b>
          <span class="hint">
            ${new Date(e.at * 1000).toLocaleString()}${e.by ? ` by ${e.by}` : ""}${e.new ? ", new" : ""}
          </span>
          ${e.gained!.map((g) => html`<div>+ ${g}</div>`)}
        </div>`,
      )}
    </details>`;
  }

  private async edit(one: Overview, id: string) {
    const info = infoOf(this.options!.permissions, id);
    const choices = ["entities", "names"].includes(info.kind) ? await api.choices().catch(() => undefined) : undefined;
    const access = await this.editor.open({
      info,
      who: one.name,
      own: one.domains,
      access: this.repos.find((r) => r.id === one.id)?.access ?? null,
      options: this.options!,
      choices,
    });
    if (!access) return;
    const asked = one.permissions.find((e) => e.id === id)!.asking.map((a) => a.name);
    await this.act(
      one.id,
      async () => {
        const { note } = await api.repos.setAccess(one.id, access);
        if (asked.length) await api.repos.refuse(one.id, asked);
        return note;
      },
      (note) => (note ? `Saved, but ${note}` : `Saved, and ${one.name} has started again with that`),
    );
  }
}

declare global {
  interface HTMLElementTagNameMap {
    "psm-permissions-view": PermissionsView;
  }
}
