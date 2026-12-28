import { css, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { api, type Credential, type HacsRepository, type HelperStatus, type NewErrors, type Overview, type Repo, type Uses } from "../api";
import { OWN, summary, undecided } from "../permissions";
import { base, permission, tokens } from "../styles";
import { SAME, Acting, checked, renderReading, said } from "./acting";
import "./usage-view";
import { renderTracking, renderVersion, version } from "./version";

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
      .row.ext {
        margin-bottom: 8px;
        padding: 0 18px 0 0;
        border: 1px solid var(--psm-line);
        border-radius: var(--psm-radius);
        background: var(--psm-card);
        flex-wrap: nowrap;
      }
      button.ext {
        display: flex;
        flex: 1;
        flex-wrap: wrap;
        gap: 8px 14px;
        align-items: center;
        min-width: 0;
        padding: 13px 0 13px 18px;
        border: 0;
        background: none;
        text-align: left;
        font-size: 14px;
      }
      .does {
        flex: none;
        text-align: right;
      }
      @media (max-width: 560px) {
        .row.ext {
          flex-wrap: wrap;
          padding: 0;
        }
        .does {
          flex: 1 1 100%;
          padding: 0 18px 13px;
          text-align: left;
        }
      }
    `,
  ];

  @property({ attribute: false }) credentials: Credential[] = [];

  @state() private items: Repo[] = [];
  @state() private all: Overview[] = [];
  @state() private adding = false;
  @state() private hacs: HacsRepository[] = [];
  @state() private hacsName = "HACS";
  @state() private helper?: HelperStatus;
  @state() private uses?: Uses;
  @state() private errors: Record<string, NewErrors> = {};
  @state() private loaded = false;

  protected async load() {
    this.items = await api.repos.list();
    this.loaded = true;
    // Each is shown as soon as it is there.
    await Promise.all([
      api.helper.status().then((h) => (this.helper = h)),
      api.usage.about().then((u) => (this.uses = u), () => undefined),
      api.errors.about().then((e) => (this.errors = e), () => undefined),
      api.permissions().then((all) => (this.all = all)),
      api.hacs.list().then((h) => {
        this.hacs = h.repositories.filter((r) => r.supported && !r.ours);
        this.hacsName = h.name ?? "HACS";
      }),
    ]);
  }

  render() {
    const updates = this.items.filter((r) => r.update_available && !r.changes_nothing).length;
    const mine = this.items.filter((r) => r.own && r.update_available && !r.pinned);
    const last = this.items.filter((r) => r.last_checked).sort((a, b) => (a.last_checked! < b.last_checked! ? 1 : -1))[0];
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
          ${mine.length > 1
            ? html`<button ?disabled=${this.busy !== ""} @click=${() => this.updateMine(mine)}>
                Update my ${mine.length}
              </button>`
            : nothing}
          <span class="hint">${last ? checked(last) : ""}</span>
          <button ?disabled=${this.busy !== ""} @click=${this.checkAll}>
            ${this.busy === "all" ? "Checking…" : "Check for updates"}
          </button>
          <button class="primary" @click=${() => (this.adding = !this.adding)}>
            ${this.adding ? "Cancel" : "Add extension"}
          </button>
        </div>
      </div>

      ${this.adding ? this.renderAdd() : nothing} ${this.renderWhose()}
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
    return one?.how === "none" && !one.own && ["integration", "plugin", "python_script", "appdaemon"].includes(one.category);
  }

  /** What wants something of somebody comes first. */
  private weight(repo: Repo) {
    const one = this.all.find((o) => o.id === repo.id);
    return (one ? undecided(one) * 10 : 0) + (repo.update_available ? 5 : 0) + (this.isFree(one) ? 1 : 0);
  }

  private renderRow(repo: Repo) {
    const one = this.all.find((o) => o.id === repo.id);
    const open = one ? undecided(one) : 0;
    // Of somebody's own only what others have made, as on its page.
    const risky = (one?.flags ?? []).filter(
      (f) => ["sign-in", "psm", "obfuscated"].includes(f.name) && (!one!.own || f.places.some((p) => p.package)),
    );
    return html`<div class="row ext"><button class="ext" @click=${() => this.go({ page: "extension", id: repo.id })}>
      <span class="grow" style="flex-basis:320px">
        <b>${one?.name ?? repo.name}</b>
        <span class="hint" style="margin-left:6px">
          ${renderVersion(repo, repo.installed_ref, repo.installed_version)}${repo.update_available
            ? html` → ${renderVersion(repo, repo.available_ref, repo.available_version)}`
            : nothing}
        </span><br />
        <span class="hint">${one ? summary(one) : repo.installed ? repo.slug : `${repo.slug}, not installed`}</span>
        ${repo.last_error ? html`<br /><span style="color:var(--psm-bad); font-size:13px">${repo.last_error}</span>` : nothing}
      </span>
      ${this.isFree(one)
        ? html`<span class="pill bad">
            ${one!.category === "plugin" ? "No limits: a card" : "No limits: runs inside Home Assistant"}
          </span>`
        : nothing}
      ${risky.length
        ? html`<span class="pill warn" title=${risky.map((f) => f.means).join(". ")}>Suspicious code</span>`
        : nothing}
      ${one?.domains.some((d) => this.errors[d]) ? html`<span class="pill warn">New errors</span>` : nothing}
      ${one?.domains.some((d) => this.uses?.extensions[d]?.unusual.length)
        ? html`<span class="pill warn">Uses more than usual</span>`
        : nothing}
      ${open ? html`<span class="pill ask">${open} to decide</span>` : nothing}
      ${repo.own ? html`<span class="pill plain">Yours</span>` : nothing}
      ${renderTracking(repo)}
      ${repo.held_back
        ? html`<span class="pill ${repo.held_back.stands_out?.length ? "warn" : "plain"}">
            ${version(repo, repo.held_back.sha, repo.held_back.version)} held back${repo.held_back.stands_out?.length ? ", something stands out" : ""}
          </span>`
        : nothing}
      ${repo.category === "addon" ? html`<span class="pill plain">Add-on</span>` : nothing}
    </button>
    <div class="does">${this.renderDoes(repo)}</div></div>`;
  }

  /** What there is to do about it, right here. */
  private renderDoes(repo: Repo) {
    const review = () => this.go({ page: "review", id: repo.id, ref: repo.available_ref ?? undefined });
    if (this.busy === repo.id) {
      return html`<div style="width:240px; max-width:100%">
        ${renderReading(this.reading ?? { doing: "Getting its code", done: 0, of: 0, what: "packages" })}
      </div>`;
    }
    if (!repo.installed) {
      return repo.own
        ? html`<button class="small primary" ?disabled=${this.busy !== ""} @click=${() => this.updateNow(repo)}>Install</button>`
        : html`<button class="small" @click=${review}>Review and install</button>`;
    }
    if (!repo.update_available) return html`<span class="hint">Up to date</span>`;
    if (repo.changes_nothing) {
      return html`<span class="hint" title=${SAME}>Nothing here changes</span>
        <button class="small" ?disabled=${this.busy !== ""} @click=${repo.own ? () => this.updateNow(repo) : review}>
          ${repo.own ? "Update" : "Review update"}
        </button>`;
    }
    return repo.own
      ? html`<button class="small primary" ?disabled=${this.busy !== ""} @click=${() => this.updateNow(repo)}>Update</button>`
      : html`<button class="small" @click=${review}>Review update</button>`;
  }

  /** Those from private repositories probably are. Asked once. */
  private renderWhose() {
    const some = this.items.filter((r) => r.own === null && r.credential_id);
    if (!some.length) return nothing;
    const say = (own: boolean) =>
      this.act(
        "whose",
        async () => {
          const notes: string[] = [];
          for (const repo of some) {
            const { note } = await api.repos.setOwn(repo.id, own);
            if (note) notes.push(`${repo.name}: ${note}`);
          }
          return notes;
        },
        (notes) => notes.join(". ") || (own ? "They update with one click from now on, and nothing is asked." : "They stay as they are."),
      );
    return html`<div class="card">
      <h3>${some.length === 1 ? "Is this your own extension?" : "Are these your own extensions?"}</h3>
      <p>${some.map((r) => r.name).join(", ")}</p>
      <p class="hint">
        ${OWN}
      </p>
      <div class="actions">
        <button ?disabled=${this.busy !== ""} @click=${() => say(false)}>No</button>
        <button class="primary" ?disabled=${this.busy !== ""} @click=${() => say(true)}>
          ${this.busy === "whose" ? "Working…" : some.length === 1 ? "Yes, it is mine" : "Yes, they are mine"}
        </button>
      </div>
    </div>`;
  }

  private async updateMine(some: Repo[]) {
    for (const repo of some) {
      await this.updateNow(repo);
      if (this.error) return;
    }
    this.notice = `Updated ${some.map((r) => r.name).join(", ")}`;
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
          <label class="inline" style="margin-bottom:6px">
            <input type="checkbox" name="own" />
            It is my own: its updates install with one click, and it may do everything
          </label>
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
        <h3>Installed by ${this.hacsName.replace(/^The/, "the")}</h3>
        <p class="hint">
          Taking one over changes nothing about it: the same files at the same version stay where
          they are. From then on its updates come from here, with everything that goes with that,
          and ${this.hacsName.replace(/^The/, "the")} lets go of it.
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
      own: data.get("own") === "on" ? true : null,
    };
    void this.act("add", async () => {
      const { id, own } = await api.repos.add(payload);
      this.adding = false;
      if (!own) this.go({ page: "review", id });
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
