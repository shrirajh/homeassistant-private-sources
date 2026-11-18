import { LitElement, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { ApiError, api, type Credential, type GitRef, type Repo, type VaultStatus } from "../api";
import { base, tokens } from "../styles";

const CATEGORIES = [
  ["", "detect automatically"],
  ["integration", "integration"],
  ["plugin", "Lovelace card"],
  ["theme", "theme"],
  ["python_script", "python script"],
  ["appdaemon", "AppDaemon app"],
  ["addon", "Home Assistant add-on"],
];

const DEFAULT_MIN_AGE_DAYS = 7;

function describeTracking(repo: Repo): string {
  if (repo.ref_kind === "branch") {
    return `rolling, branch ${repo.pinned_ref ?? "default"}`;
  }
  return repo.pinned ? `pinned to ${repo.pinned_label ?? repo.pinned_ref}` : "newest tag";
}

function when(iso: string | null | undefined): string {
  if (!iso) return "unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

function describeAge(days: number | null | undefined): string {
  if (days === null || days === undefined) return "not seen";
  if (days < 1 / 24) return "under an hour";
  if (days < 2) return `${Math.floor(days * 24)} hours`;
  return `${days.toFixed(1)} days`;
}

/** Whether the minimum release age holds this ref back right now. */
function heldBack(repo: Repo, ref: GitRef): boolean {
  return !!repo.min_age_days && ref.eligible === false && !ref.exempt;
}

/** Sort key for a tag, as the add-on ranks them: version tags above anything else (such as the
 *  "untagged-<hex>" tags draft releases leave), then by number, a prerelease below its release. */
function tagKey(name: string): number[] {
  const numbers = (name.replace(/^[vV]+/, "").match(/\d+/g) ?? []).slice(0, 4).map(Number);
  while (numbers.length < 4) numbers.push(0);
  const pre = /[-+._](alpha|beta|rc|dev|pre|snapshot)/i.test(name) ? 0 : 1;
  return [/^[vV]?\d/.test(name) ? 1 : 0, ...numbers, pre];
}

/** Tags first, newest version on top (they are what gets installed), then branches, most recent first. */
function refOrder(a: GitRef, b: GitRef): number {
  if (a.kind !== b.kind) return a.kind === "tag" ? -1 : 1;
  if (a.kind === "tag") {
    const ka = tagKey(a.name);
    const kb = tagKey(b.name);
    for (let i = 0; i < ka.length; i++) if (ka[i] !== kb[i]) return kb[i] - ka[i];
    return b.name.localeCompare(a.name);
  }
  return (b.since ?? b.first_seen ?? "").localeCompare(a.since ?? a.first_seen ?? "");
}

@customElement("psm-repos-view")
export class ReposView extends LitElement {
  static styles = [tokens, base];

  @property({ attribute: false }) status!: VaultStatus;
  @property({ attribute: false }) credentials: Credential[] = [];

  @state() private items: Repo[] = [];
  @state() private busy = "";
  @state() private error = "";
  @state() private notice = "";
  @state() private adding = false;
  @state() private expanded = "";
  @state() private refs: Record<string, GitRef[]> = {};
  /** A commit hash prefilled into a repository's exception form. */
  @state() private exceptionDraft: Record<string, string> = {};

  connectedCallback() {
    super.connectedCallback();
    void this.load();
  }

  async load() {
    try {
      this.items = await api.repos.list();
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
  }

  render() {
    const updates = this.items.filter((r) => r.update_available).length;
    return html`
      ${this.error ? html`<div class="banner bad">${this.error}</div>` : nothing}
      ${this.notice ? html`<div class="banner ok">${this.notice}</div>` : nothing}

      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Repositories</h2>
            <p class="hint" style="margin:0">
              ${this.items.length} tracked${updates ? `, ${updates} with updates available` : ""}
            </p>
          </div>
          <button ?disabled=${this.busy !== ""} @click=${this.checkAll}>Check for updates</button>
          <button class="primary" @click=${() => (this.adding = !this.adding)}>
            ${this.adding ? "Cancel" : "Add repository"}
          </button>
        </div>
      </div>

      ${this.adding ? this.renderAdd() : nothing}
      ${this.items.length === 0 && !this.adding
        ? html`<div class="card"><div class="empty">Nothing tracked yet.</div></div>`
        : this.items.map((repo) => this.renderRepo(repo))}
    `;
  }

  private renderAdd() {
    return html`
      <div class="card">
        <h3>Add repository</h3>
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

  private renderRepo(repo: Repo) {
    const open = this.expanded === repo.id;
    const working = this.busy === repo.id;
    return html`
      <div class="card">
        <div class="row">
          <div class="grow">
            <h3>${repo.slug}</h3>
              <div class="hint" style="margin:2px 0 0">
              ${repo.host} · ${repo.category}
              ${repo.ref_kind === "branch" ? html`· <span class="pill plain">rolling</span>` : nothing}
              ${repo.pinned ? html`· <span class="pill plain">pinned</span>` : nothing}
              ${repo.min_age_days
                ? html`· <span class="pill plain">${repo.min_age_days}-day minimum age</span>`
                : nothing}
            </div>
          </div>
          ${repo.update_available
            ? html`<span class="pill warn">
                ${repo.pinned
                  ? `${repo.available_version} available, pinned`
                  : `update ${repo.available_version}`}
              </span>`
            : nothing}
          <span class="pill ${repo.installed ? "ok" : "plain"}">
            ${repo.installed ? (repo.installed_version ?? "installed") : "not installed"}
          </span>
        </div>

        ${repo.held_back
          ? html`<p class="hint" style="margin:8px 0 0">
              ${repo.held_back.version} is held back by the minimum release age until
              ${when(repo.held_back.eligible_at)}.
            </p>`
          : nothing}
        ${repo.last_error ? html`<div class="banner bad" style="margin-top:10px">${repo.last_error}</div>` : nothing}

        <div class="actions">
          <button
            class=${(repo.update_available && !repo.pinned) || !repo.installed ? "primary" : ""}
            ?disabled=${working}
            title=${repo.pinned ? `Installs the pin, ${repo.pinned_label ?? repo.pinned_ref}` : ""}
            @click=${() => this.install(repo)}
          >
            ${working
              ? "Working…"
              : !repo.installed
                ? "Install"
                : repo.pinned
                  ? "Reinstall pin"
                  : "Update"}
          </button>
          <button ?disabled=${working} @click=${() => this.refresh(repo)}>Check</button>
          <button ?disabled=${working} @click=${() => this.toggle(repo)}>
            ${open ? "Hide" : "Details"}
          </button>
          ${repo.installed
            ? html`<button ?disabled=${working} @click=${() => this.uninstall(repo)}>Uninstall</button>`
            : nothing}
          <button class="danger" ?disabled=${working} @click=${() => this.deleteRepo(repo)}>Remove</button>
        </div>

        ${open ? this.renderDetails(repo) : nothing}
      </div>
    `;
  }

  private renderDetails(repo: Repo) {
    const refs = this.refs[repo.id] ?? [];
    const branches = refs.filter((r) => r.kind === "branch");
    const rolling = repo.ref_kind === "branch";

    return html`
      <div style="margin-top:16px; border-top:1px solid var(--psm-line); padding-top:14px">
        <dl>
          <dt>URL</dt><dd class="mono">${repo.url}</dd>
          <dt>Tracking</dt><dd>${describeTracking(repo)}</dd>
          <dt>Installed ref</dt><dd class="mono">${repo.installed_ref?.slice(0, 12) ?? "none"}</dd>
          <dt>Last checked</dt><dd>${repo.last_checked ?? "never"}</dd>
        </dl>

        <h4>Source</h4>
        <div class="grid2">
          <label>
            <span>Credential</span>
            <select @change=${(e: Event) => this.patch(repo, { credential_id: (e.target as HTMLSelectElement).value })}>
              <option value="" ?selected=${!repo.credential_id}>none</option>
              ${this.credentials.map(
                (c) => html`<option value=${c.id} ?selected=${c.id === repo.credential_id}>
                  ${c.label}
                </option>`,
              )}
            </select>
          </label>

          <label>
            <span>Release channel</span>
            <select
              @change=${(e: Event) =>
                this.patch(repo, {
                  ref_kind: (e.target as HTMLSelectElement).value,
                  clear_pin: true,
                })}
            >
              <option value="tag" ?selected=${!rolling}>newest tag</option>
              <option value="branch" ?selected=${rolling}>rolling, follow a branch</option>
            </select>
          </label>
        </div>

        <h4>Version</h4>
        <div class="grid2">
          ${rolling
            ? html`<label>
                <span>Branch to follow</span>
                <select
                  @change=${(e: Event) =>
                    this.patch(repo, { pinned_ref: (e.target as HTMLSelectElement).value })}
                >
                  <option value="">default branch</option>
                  ${branches.map(
                    (r) => html`<option value=${r.name} ?selected=${r.name === repo.pinned_ref}>
                      ${r.name}
                    </option>`,
                  )}
                </select>
              </label>`
            : html`<label>
                <span>Pin to a tag</span>
                <select
                  @change=${(e: Event) => {
                    const value = (e.target as HTMLSelectElement).value;
                    this.patch(repo, value ? { pinned_ref: value } : { clear_pin: true });
                  }}
                >
                  <option value="" ?selected=${!repo.pinned_ref}>track the newest</option>
                  ${repo.pinned_ref && !refs.some((r) => r.kind === "tag" && r.name === repo.pinned_ref)
                    ? html`<option value=${repo.pinned_ref} selected>
                        ${repo.pinned_label ?? repo.pinned_ref}
                      </option>`
                    : nothing}
                  ${[...refs]
                    .filter((r) => r.kind === "tag")
                    .sort(refOrder)
                    .map(
                      (r) => html`<option value=${r.name} ?selected=${r.name === repo.pinned_ref}>
                        ${r.name}${heldBack(repo, r) ? ` (held until ${when(r.eligible_at)})` : ""}
                      </option>`,
                    )}
                </select>
              </label>`}

          <label>
            <span>Install a specific ref now</span>
            <select @change=${(e: Event) => this.install(repo, (e.target as HTMLSelectElement).value)}>
              <option value="">choose a ref…</option>
              ${[...refs].sort(refOrder).map(
                (r) => html`<option value=${r.name}>
                  ${r.name} (${r.kind}${heldBack(repo, r) ? `, held until ${when(r.eligible_at)}` : ""})
                </option>`,
              )}
            </select>
          </label>
        </div>

        ${rolling
          ? html`<p class="hint" style="margin:0">
              A rolling repository updates whenever the branch moves, so the version shown is
              the branch and its head commit.
            </p>`
          : html`<form @submit=${(e: SubmitEvent) => this.pinCommit(e, repo)}>
              <label>
                <span>Or pin an exact commit</span>
                <div class="row" style="flex-wrap:nowrap">
                  <input class="grow mono" name="sha" placeholder="commit hash" autocomplete="off" />
                  <button type="submit" ?disabled=${this.busy !== ""}>Pin</button>
                </div>
              </label>
            </form>`}
        ${repo.pinned
          ? html`<p class="hint" style="margin:0">
              Pinned to ${repo.pinned_label ?? repo.pinned_ref}. Automatic updates leave a pin
              alone; newer releases are still reported. Choose "track the newest" to move on.
            </p>`
          : nothing}

        <h4>Updates</h4>
        <label class="inline">
          <input
            type="checkbox"
            .checked=${repo.auto_update}
            @change=${(e: Event) =>
              this.patch(repo, { auto_update: (e.target as HTMLInputElement).checked })}
          />
          Install updates automatically${repo.pinned ? " (not while pinned)" : ""}
        </label>
        ${repo.category === "integration"
          ? html`<label class="inline">
              <input
                type="checkbox"
                .checked=${repo.hot_reload}
                @change=${(e: Event) =>
                  this.patch(repo, { hot_reload: (e.target as HTMLInputElement).checked })}
              />
              Apply updates without restarting Home Assistant, if the repository supports it
            </label>`
          : nothing}

        ${this.renderMinAge(repo)} ${this.renderRefs(repo, refs)}
      </div>
    `;
  }

  private renderMinAge(repo: Repo) {
    const on = !!repo.min_age_days;
    return html`
      <h4>Minimum release age</h4>
      <label class="inline">
        <input
          type="checkbox"
          .checked=${on}
          @change=${(e: Event) =>
            this.patch(repo, {
              min_age_days: (e.target as HTMLInputElement).checked ? DEFAULT_MIN_AGE_DAYS : null,
            })}
        />
        Only install releases public for at least
        <input
          type="number"
          min="1"
          max="3650"
          style="width:5em; padding:4px 8px"
          .value=${String(repo.min_age_days ?? DEFAULT_MIN_AGE_DAYS)}
          ?disabled=${!on}
          @change=${(e: Event) => {
            const days = Number.parseInt((e.target as HTMLInputElement).value, 10);
            if (days > 0) this.patch(repo, { min_age_days: days });
          }}
        />
        days
      </label>
      <p class="hint" style="margin:0">
        A compromised release is usually caught within days. Age counts from the host's release
        date, or from when this add-on first saw the commit, never from dates inside git, which
        anyone can write. Moving a tag starts its clock again. Applies to every install,
        including pins and refs installed by hand.
      </p>
      ${on || repo.age_exceptions.length ? this.renderExceptions(repo) : nothing}
    `;
  }

  private renderExceptions(repo: Repo) {
    return html`
      <h4>Exceptions</h4>
      ${repo.age_exceptions.length
        ? html`<div class="scroll"><table class="list">
            <tr><th>Commit</th><th>Note</th><th>Added</th><th></th></tr>
            ${repo.age_exceptions.map(
              (e) => html`<tr>
                <td class="mono" title=${e.sha}>${e.sha.slice(0, 12)}</td>
                <td>${e.note ?? ""}</td>
                <td>${when(e.added_at)}</td>
                <td style="text-align:right">
                  <button class="small" @click=${() => this.removeException(repo, e.sha)}>
                    Remove
                  </button>
                </td>
              </tr>`,
            )}
          </table></div>`
        : html`<p class="hint" style="margin:0 0 6px">
            None. An exception lets one exact commit in early, for an urgent fix.
          </p>`}
      <form class="row" style="margin-top:8px" @submit=${(e: SubmitEvent) => this.addException(e, repo)}>
        <input
          class="grow mono"
          name="sha"
          placeholder="full 40 character commit hash"
          autocomplete="off"
          .value=${this.exceptionDraft[repo.id] ?? ""}
        />
        <input class="grow" name="note" placeholder="why, e.g. urgent security fix" />
        <button type="submit" ?disabled=${this.busy !== ""}>Add exception</button>
      </form>
    `;
  }

  private renderRefs(repo: Repo, refs: GitRef[]) {
    if (!refs.length) return nothing;
    const ageing = !!repo.min_age_days;
    return html`
      <h4>Branches and tags</h4>
      <div class="scroll">
        <table class="list">
          <tr>
            <th>Ref</th><th>Commit</th><th>Public for</th>${ageing ? html`<th>Minimum age</th>` : nothing}
          </tr>
          ${[...refs].sort(refOrder).map(
            (r) => html`<tr>
              <td>${r.name} <span class="hint">${r.kind}</span></td>
              <td class="mono" style="white-space:nowrap" title=${r.sha}>${r.sha.slice(0, 7)}</td>
              <td
                title=${r.source === "release"
                  ? `released ${when(r.published_at)}`
                  : `first seen ${when(r.first_seen)}`}
              >
                ${describeAge(r.age_days)}${r.source === "release" ? " (release)" : ""}
              </td>
              ${ageing
                ? html`<td>
                    ${r.exempt
                      ? html`<span class="pill ok">exception</span>`
                      : r.eligible
                        ? html`<span class="pill ok">old enough</span>`
                        : html`<div class="row" style="gap:6px">
                            <span class="pill warn">until ${when(r.eligible_at)}</span>
                            <button
                              class="small"
                              title="Fill in the exception form with this commit"
                              @click=${() =>
                                (this.exceptionDraft = { ...this.exceptionDraft, [repo.id]: r.sha })}
                            >
                              Allow early…
                            </button>
                          </div>`}
                  </td>`
                : nothing}
            </tr>`,
          )}
        </table>
      </div>
    `;
  }

  private async act<T>(
    id: string,
    action: () => Promise<T>,
    notice: string | ((result: T) => string),
  ) {
    this.busy = id;
    this.error = "";
    this.notice = "";
    try {
      const result = await action();
      this.notice = typeof notice === "function" ? notice(result) : notice;
      await this.load();
      if (this.expanded) await this.loadRefs(this.expanded);
    } catch (err) {
      this.error = err instanceof ApiError ? `${err.message}${err.detail ? ` — ${err.detail}` : ""}` : String(err);
    } finally {
      this.busy = "";
    }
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
      await api.repos.add(payload);
      this.adding = false;
    }, "Repository added");
  }

  private install(repo: Repo, ref?: string) {
    if (ref === "") return;
    void this.act(repo.id, () => api.repos.install(repo.id, ref), (result) => {
      if (result.reloaded) return `Installed ${repo.slug} and loaded it, no restart needed`;
      if (repo.category !== "integration") return `Installed ${repo.slug}`;
      return `Installed ${repo.slug}. ${result.reload_note ?? "Restart Home Assistant to load it."}`;
    });
  }

  private refresh(repo: Repo) {
    void this.act(repo.id, () => api.repos.refresh(repo.id), `Checked ${repo.slug}`);
  }

  private uninstall(repo: Repo) {
    void this.act(repo.id, async () => {
      const result = await api.repos.uninstall(repo.id);
      if (result.modified.length) {
        throw new ApiError(409, "Modified", `Locally modified files were left alone: ${result.modified.join(", ")}`);
      }
    }, `Uninstalled ${repo.slug}`);
  }

  private deleteRepo(repo: Repo) {
    void this.act(repo.id, () => api.repos.remove(repo.id), `Removed ${repo.slug}`);
  }

  private patch(repo: Repo, payload: Record<string, unknown>) {
    void this.act(repo.id, () => api.repos.patch(repo.id, payload), "Saved");
  }

  private pinCommit(event: SubmitEvent, repo: Repo) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const sha = String(new FormData(form).get("sha") ?? "").trim();
    if (!sha) return;
    void this.act(repo.id, async () => {
      const updated = await api.repos.patch(repo.id, { pinned_ref: sha });
      form.reset();
      return updated;
    }, (updated) => `Pinned ${repo.slug} to ${updated.pinned_label ?? updated.pinned_ref}`);
  }

  private addException(event: SubmitEvent, repo: Repo) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const data = new FormData(form);
    const sha = String(data.get("sha") ?? "").trim();
    const note = String(data.get("note") ?? "").trim();
    if (!sha) return;
    void this.act(repo.id, async () => {
      await api.repos.addException(repo.id, sha, note);
      form.reset();
      const { [repo.id]: _, ...rest } = this.exceptionDraft;
      this.exceptionDraft = rest;
    }, `Exception added: ${sha.slice(0, 12)} can be installed now`);
  }

  private removeException(repo: Repo, sha: string) {
    void this.act(
      repo.id,
      () => api.repos.removeException(repo.id, sha),
      `Exception for ${sha.slice(0, 12)} removed`,
    );
  }

  private async loadRefs(id: string) {
    try {
      this.refs = { ...this.refs, [id]: await api.repos.refs(id) };
    } catch {
      this.refs = { ...this.refs, [id]: [] };
    }
  }

  private async toggle(repo: Repo) {
    if (this.expanded === repo.id) {
      this.expanded = "";
      return;
    }
    this.expanded = repo.id;
    if (!this.refs[repo.id]) await this.loadRefs(repo.id);
  }

  private checkAll() {
    void this.act("all", async () => {
      const summary = await api.updates.check();
      const held = summary.held_back?.length ?? 0;
      this.notice = `Checked ${summary.checked}, ${summary.updates.length} with updates${
        held ? `, ${held} held back by minimum age` : ""
      }${summary.skipped_locked ? `, ${summary.skipped_locked} skipped while locked` : ""}`;
    }, "");
  }
}
