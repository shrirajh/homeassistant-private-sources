import { css, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { api, type Credential, type HacsRepository, type HelperStatus, type Overview, type Repo, type Uses } from "../api";
import { summary, undecided } from "../permissions";
import { base, permission, tokens } from "../styles";
import { Acting, said } from "./acting";
import "./usage-view";

const CATEGORIES = [
  ["", "detect automatically"],
  ["integration", "integration"],
  ["plugin", "Lovelace card"],
  ["theme", "theme"],
  ["python_script", "python script"],
  ["appdaemon", "AppDaemon app"],
  ["addon", "Home Assistant add-on"],
];

/** All extensions, each in one line that says what matters about it. */
@customElement("psm-repos-view")
export class ReposView extends Acting {
  static styles = [
    tokens,
    base,
    permission,
    css`
      button.ext {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 14px;
        align-items: center;
        width: 100%;
        margin-bottom: 8px;
        padding: 13px 18px;
        border-radius: var(--psm-radius);
        background: var(--psm-card);
        text-align: left;
        font-size: 14px;
      }
    `,
  ];

  @property({ attribute: false }) credentials: Credential[] = [];

  @state() private items: Repo[] = [];
  @state() private all: Overview[] = [];
  @state() private adding = false;
  @state() private hacs: HacsRepository[] = [];
  @state() private helper?: HelperStatus;
  @state() private uses?: Uses;
  @state() private loaded = false;

  protected async load() {
    this.items = await api.repos.list();
    this.loaded = true;
    this.helper = await api.helper.status();
    this.uses = await api.usage.about().catch(() => undefined);
    this.all = await api.permissions();
    this.hacs = (await api.hacs.list()).repositories.filter((r) => r.supported && !r.ours);
  }

  render() {
    const updates = this.items.filter((r) => r.update_available).length;
    const asking = this.all.filter(undecided).length;
    const free = this.all.filter((o) => this.isFree(o)).length;
    const facts = [
      `${this.items.length} here`,
      updates ? `${updates} with an update` : "",
      asking ? `${asking} asking for something` : "",
      free ? `${free} without limits` : "",
    ];
    return html`
      ${this.renderSaid()} ${this.renderUntried()}
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Extensions</h2>
            <p class="hint" style="margin:0">${facts.filter(Boolean).join(", ")}</p>
          </div>
          <button ?disabled=${this.busy !== ""} @click=${this.checkAll}>Check for updates</button>
          <button class="primary" @click=${() => (this.adding = !this.adding)}>
            ${this.adding ? "Cancel" : "Add extension"}
          </button>
        </div>
      </div>

      ${this.adding ? this.renderAdd() : nothing}
      ${this.items.length === 0 && !this.adding && this.loaded
        ? html`<div class="card"><div class="empty">Nothing here yet.</div></div>`
        : [...this.items].sort((a, b) => this.weight(b) - this.weight(a)).map((repo) => this.renderRow(repo))}
      <psm-usage-table .uses=${this.uses} @open-usage=${(e: CustomEvent<string>) => this.openUsage(e.detail)}></psm-usage-table>
      ${this.hacs.length ? this.renderHacs() : nothing}
    `;
  }

  private openUsage(domain: string) {
    const id = this.all.find((o) => o.domains.includes(domain))?.id;
    if (id) this.go({ page: "extension", id, tab: "usage" });
  }

  private isFree(one?: Overview) {
    return one?.how === "none" && ["integration", "plugin", "python_script", "appdaemon"].includes(one.category);
  }

  /** What wants something of somebody comes first. */
  private weight(repo: Repo) {
    const one = this.all.find((o) => o.id === repo.id);
    return (one ? undecided(one) * 10 : 0) + (repo.update_available ? 5 : 0) + (this.isFree(one) ? 1 : 0);
  }

  private renderRow(repo: Repo) {
    const one = this.all.find((o) => o.id === repo.id);
    const open = one ? undecided(one) : 0;
    const risky = one?.flags.some((f) => ["sign-in", "psm", "obfuscated"].includes(f.name));
    return html`<button class="ext" @click=${() => this.go({ page: "extension", id: repo.id })}>
      <span class="grow" style="flex-basis:320px">
        <b>${one?.name ?? repo.name}</b> <span class="hint">${repo.installed_version ?? ""}</span><br />
        <span class="hint">${one ? summary(one) : repo.installed ? repo.slug : `${repo.slug}, not installed`}</span>
        ${repo.last_error ? html`<br /><span style="color:var(--psm-bad); font-size:13px">${repo.last_error}</span>` : nothing}
      </span>
      ${this.isFree(one)
        ? html`<span class="pill bad">
            ${one!.category === "plugin" ? "No limits: a card" : "No limits: runs inside Home Assistant"}
          </span>`
        : nothing}
      ${risky ? html`<span class="pill warn">Suspicious code</span>` : nothing}
      ${one?.domains.some((d) => this.uses?.extensions[d]?.unusual.length)
        ? html`<span class="pill warn">Uses more than usual</span>`
        : nothing}
      ${open ? html`<span class="pill ask">${open} to decide</span>` : nothing}
      ${repo.update_available
        ? html`<span class="pill ok">${repo.pinned ? "Pinned, " : ""}Update ${repo.available_version}</span>`
        : nothing}
      ${repo.held_back
        ? html`<span class="pill ${repo.held_back.stands_out?.length ? "warn" : "plain"}">
            ${repo.held_back.version} held back${repo.held_back.stands_out?.length ? ", something stands out" : ""}
          </span>`
        : nothing}
      ${repo.category === "addon" ? html`<span class="pill plain">Add-on</span>` : nothing}
      ${repo.installed ? nothing : html`<span class="pill plain">Not installed</span>`}
    </button>`;
  }

  /** Before somebody updates Home Assistant, for afterwards it is too late to wait. */
  private renderUntried() {
    const version = this.helper?.untried;
    const apart = this.items.filter((r) => r.isolation_active).length;
    if (!version || !apart) return nothing;
    return html`<div class="banner warn">
      Home Assistant ${version} is on offer, and this version of the Private Source Manager was not
      made for it yet.
      ${apart === 1
        ? "One integration here runs in a process of its own"
        : `${apart} integrations here run in processes of their own`},
      and may be refused something that is new in it. If you can wait, look for an update of this
      add-on first.
    </div>`;
  }

  private renderAdd() {
    return html`
      <div class="card">
        <h3>Add an extension</h3>
        <p class="hint">
          Any git URL. Use an ssh URL with a deploy key, or an https URL with a token.
        </p>
        <form @submit=${this.onAdd}>
          <label>
            <span>Repository URL</span>
            <input name="url" required placeholder="git@github.com:me/my-private-card.git" />
          </label>
          <div class="grid2">
            <label>
              <span>Credential</span>
              <select name="credential_id">
                <option value="">none, public repository</option>
                ${this.credentials.map(
                  (c) => html`<option value=${c.id}>${c.label} (${c.kind}, ${c.tier})</option>`,
                )}
              </select>
            </label>
            <label>
              <span>Category</span>
              <select name="category">
                ${CATEGORIES.map(([value, text]) => html`<option value=${value}>${text}</option>`)}
              </select>
            </label>
            <label>
              <span>Release channel</span>
              <select name="ref_kind">
                <option value="tag">newest tag</option>
                <option value="branch">rolling, follow a branch</option>
              </select>
            </label>
            <label>
              <span>Branch or tag, optional</span>
              <input name="pinned_ref" placeholder="leave empty for newest tag or default branch" />
            </label>
          </div>
          <label class="inline" style="margin-bottom:12px">
            <input type="checkbox" name="auto_update" />
            Install updates automatically
          </label>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy !== ""} type="submit">
              ${this.busy === "add" ? "Cloning…" : "Add"}
            </button>
          </div>
        </form>
      </div>
    `;
  }

  private renderHacs() {
    return html`
      <div class="card">
        <h3>Installed by HACS</h3>
        <p class="hint">
          Taking one over changes nothing about it: the same files at the same version stay where
          they are. From then on its updates come from here, with everything that goes with that,
          and HACS lets go of it.
        </p>
        <div class="scroll">
          <table class="list">
            ${this.hacs.map(
              (r) => html`<tr>
                <td>${r.full_name} <span class="hint">${r.category}</span></td>
                <td>${r.version ?? ""}</td>
                <td style="text-align:right">
                  <button class="small" ?disabled=${this.busy !== ""} @click=${() => this.takeOver([r])}>
                    Take over
                  </button>
                </td>
              </tr>`,
            )}
          </table>
        </div>
        ${this.hacs.length > 1
          ? html`<div class="actions">
              <button ?disabled=${this.busy !== ""} @click=${() => this.takeOver(this.hacs)}>
                Take over all ${this.hacs.length}
              </button>
            </div>`
          : nothing}
      </div>
    `;
  }

  private onAdd(event: SubmitEvent) {
    event.preventDefault();
    const data = new FormData(event.target as HTMLFormElement);
    const payload: Record<string, unknown> = {
      url: String(data.get("url") ?? "").trim(),
      credential_id: String(data.get("credential_id") ?? "") || null,
      category: String(data.get("category") ?? "") || null,
      ref_kind: String(data.get("ref_kind") ?? "tag"),
      pinned_ref: String(data.get("pinned_ref") ?? "").trim() || null,
      auto_update: data.get("auto_update") === "on",
    };
    void this.act("add", async () => {
      const { id } = await api.repos.add(payload);
      this.adding = false;
      this.go({ page: "review", id });
    }, "Added");
  }

  private takeOver(some: HacsRepository[]) {
    void this.act(
      "hacs",
      async () => {
        const notes: string[] = [];
        for (const one of some) {
          try {
            const { modified, note } = await api.hacs.takeOver(one.id);
            if (modified.length) {
              notes.push(`${one.full_name} has files that were changed by hand, and the next update replaces them: ${modified.join(", ")}`);
            }
            if (note) notes.push(note);
          } catch (err) {
            notes.push(`${one.full_name}: ${said(err)}`);
          }
        }
        return notes;
      },
      (notes) => notes.join(". ") || `Took over ${some.map((r) => r.full_name).join(", ")}`,
    );
  }

  private checkAll() {
    void this.act("all", () => api.updates.check(), (summary) => {
      const held = summary.held_back?.length ?? 0;
      return `Checked ${summary.checked}, ${summary.updates.length} with updates${
        held ? `, ${held} held back by minimum age` : ""
      }${summary.reading?.length ? `, ${summary.reading.length} being read by an AI before they are installed` : ""}${Object.keys(summary.asking ?? {}).length ? `, ${Object.keys(summary.asking ?? {}).length} asking for more` : ""}${summary.skipped_locked ? `, ${summary.skipped_locked} skipped while locked` : ""}`;
    });
  }
}

declare global {
  interface HTMLElementTagNameMap {
    "psm-repos-view": ReposView;
  }
}
