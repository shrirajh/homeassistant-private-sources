import { html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { ApiError, api, type Credential, type Entries, type GitRef, type Repo } from "../api";
import { Acting, said } from "./acting";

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

/** Where an extension comes from, which version of it is there, and how it is updated. */
@customElement("psm-source-view")
export class SourceView extends Acting {
  @property({ attribute: false }) repo!: Repo;
  @property({ attribute: false }) credentials: Credential[] = [];

  @state() private refs: GitRef[] = [];
  /** A commit hash that is filled into the form for exceptions. */
  @state() private exceptionDraft = "";
  /** What is set up for it, while somebody is about to uninstall it. */
  @state() private leaving?: { forget: boolean; found: Entries };

  protected async load() {
    this.refs = await api.repos.refs(this.repo.id);
    this.dispatchEvent(new CustomEvent("changed", { bubbles: true, composed: true }));
  }

  render() {
    const repo = this.repo;
    const busy = this.busy !== "";
    return html`
      ${this.renderSaid()} ${this.leaving ? this.renderLeaving(repo, this.leaving) : nothing}
      ${this.renderDetails(repo)}
      <div class="card">
        <div class="row">
          <span class="hint grow">Last checked ${when(repo.last_checked)}</span>
          <button ?disabled=${busy} @click=${() => this.refresh(repo)}>Check for an update</button>
          ${repo.installed
            ? html`<button ?disabled=${busy} @click=${() => this.leave(repo, false)}>Uninstall</button>`
            : nothing}
          <button class="danger" ?disabled=${busy} @click=${() => this.leave(repo, true)}>Remove</button>
        </div>
      </div>
    `;
  }

  private renderDetails(repo: Repo) {
    const refs = this.refs;
    const branches = refs.filter((r) => r.kind === "branch");
    const rolling = repo.ref_kind === "branch";

    return html`
      <div class="card">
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
            <select @change=${(e: Event) => {
                const ref = (e.target as HTMLSelectElement).value;
                if (ref) this.go({ page: "review", id: repo.id, ref });
              }}>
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
              Apply updates without restarting Home
              Assistant${repo.isolation_active ? "" : ", if the repository supports it"}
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
        including pins and refs installed by hand, and to the Python packages an integration
        brings along.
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
          .value=${this.exceptionDraft}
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
                                (this.exceptionDraft = r.sha)}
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

  private refresh(repo: Repo) {
    void this.act(repo.id, () => api.repos.refresh(repo.id), `Checked ${repo.slug}`);
  }

  /** With `forget` the repository goes as well. Asks first if something is set up for it. */
  private async leave(repo: Repo, forget: boolean) {
    if (repo.category === "integration" && repo.installed) {
      this.busy = repo.id;
      this.error = this.notice = "";
      try {
        const found = await api.repos.entries(repo.id);
        if (found.entries.length) {
          this.leaving = { forget, found };
          return;
        }
      } catch (err) {
        this.error = `What is set up for ${repo.slug} could not be found out, and nothing was removed: ${
          said(err)
        }`;
        return;
      } finally {
        this.busy = "";
      }
    }
    this.leaveNow(repo, forget, false);
  }

  private leaveNow(repo: Repo, forget: boolean, entries: boolean) {
    void this.act(
      repo.id,
      async () => {
        const { modified } = forget
          ? await api.repos.remove(repo.id, entries)
          : await api.repos.uninstall(repo.id, entries);
        if (modified.length) {
          throw new ApiError(409, "Modified", `Locally modified files were left alone: ${modified.join(", ")}`);
        }
        this.leaving = undefined;
        if (forget) this.go({ page: "list" });
      },
      `${forget ? "Removed" : "Uninstalled"} ${repo.slug}`,
    );
  }

  private renderLeaving(repo: Repo, { forget, found }: { forget: boolean; found: Entries }) {
    const busy = this.busy !== "";
    const what = found.entries.map(
      (e) => `${e.title}${e.entities ? ` (${e.entities} ${e.entities === 1 ? "entity" : "entities"})` : ""}`,
    );
    return html`
      <div class="card">
        <h3>${forget ? "Remove" : "Uninstall"} ${repo.slug}</h3>
        <p class="hint" style="margin:4px 0 0">It is set up in Home Assistant as ${what.join(", ")}.</p>
        <div class="grid2" style="margin-top:12px; gap:16px">
          <div>
            <h4 style="margin-top:0">Remove the code only</h4>
            <p class="hint" style="margin:0 0 10px">
              Settings, keys and passwords stay in Home Assistant, and so do its entities, which
              show as unavailable until it is installed again. It then goes on where it was.
            </p>
            <button class="primary" ?disabled=${busy} @click=${() => this.leaveNow(repo, forget, false)}>
              Remove the code
            </button>
          </div>
          <div>
            <h4 style="margin-top:0">Remove what is set up as well</h4>
            <p class="hint" style="margin:0 0 10px">
              <b>Its settings, keys and passwords are gone after that</b>, and its devices and
              entities disappear.
              ${found.cleans_up
                ? "It has a clean-up of its own, which runs then. What that deletes besides cannot be told from here."
                : "It has no clean-up of its own, so files that it has written stay."}
              What Home Assistant has recorded of them stays for as long as it keeps history, and
              their names and areas for 30 days, in case it is set up again.
            </p>
            <button class="danger" ?disabled=${busy} @click=${() => this.leaveNow(repo, forget, true)}>
              Remove everything
            </button>
          </div>
        </div>
        <div class="actions">
          <button ?disabled=${busy} @click=${() => (this.leaving = undefined)}>Cancel</button>
        </div>
      </div>
    `;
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
      this.exceptionDraft = "";
    }, `Exception added: ${sha.slice(0, 12)} can be installed now`);
  }

  private removeException(repo: Repo, sha: string) {
    void this.act(
      repo.id,
      () => api.repos.removeException(repo.id, sha),
      `Exception for ${sha.slice(0, 12)} removed`,
    );
  }
}

declare global {
  interface HTMLElementTagNameMap {
    "psm-source-view": SourceView;
  }
}
