import { LitElement, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { live } from "lit/directives/live.js";
import {
  ApiError,
  api,
  type Access,
  type AccessOptions,
  type Credential,
  type Entries,
  type GitRef,
  type HacsRepository,
  type HelperStatus,
  type InstallResult,
  type Machine,
  type Process,
  type Question,
  type Repo,
  type Review,
  type VaultStatus,
} from "../api";
import { base, tokens } from "../styles";
import "./access-view";
import { type AccessEditor, renderFindings } from "./access-view";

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
  @state() private options?: AccessOptions;
  /** What was found in the code, by repository. */
  @state() private reviews: Record<string, Review> = {};
  /** The repository whose installation waits for somebody to look at that. */
  @state() private asking?: { id: string; ref?: string };
  @state() private processes: Record<string, Record<string, Process>> = {};
  @state() private machines: Machine[] = [];
  /** The repository that somebody is about to uninstall, and what is set up for it. */
  @state() private leaving?: { id: string; forget: boolean; found: Entries };
  /** The repository whose settled questions are shown. */
  @state() private settled = "";
  @state() private hacs: HacsRepository[] = [];
  @state() private helper?: HelperStatus;

  connectedCallback() {
    super.connectedCallback();
    void this.load();
  }

  async load() {
    try {
      this.items = await api.repos.list();
      this.options ??= await api.access();
      this.helper = await api.helper.status();
      this.processes = await api.repos.processes().catch(() => ({}));
      this.hacs = (await api.hacs.list()).repositories.filter((r) => r.supported && !r.ours);
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
  }

  render() {
    const updates = this.items.filter((r) => r.update_available).length;
    return html`
      ${this.error ? html`<div class="banner bad">${this.error}</div>` : nothing}
      ${this.notice ? html`<div class="banner ok">${this.notice}</div>` : nothing}
      ${this.renderUntried()}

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

      ${this.adding ? this.renderAdd() : nothing} ${this.hacs.length ? this.renderHacs() : nothing}
      ${this.items.length === 0 && !this.adding
        ? html`<div class="card"><div class="empty">Nothing tracked yet.</div></div>`
        : this.items.map((repo) => this.renderRepo(repo))}
    `;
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

  /** What it wants, before it is installed. */
  private renderAsking(repo: Repo, ref?: string) {
    const review = this.reviews[repo.id];
    if (!review || !this.options) {
      return html`<p class="hint" style="margin:14px 0 0">Reading its code…</p>`;
    }
    const more = review.asks_for_more;
    // It is there already, and only moves.
    const moves = review.sha === repo.installed_ref;
    const does = moves ? "Move it" : repo.installed ? "Update" : "Install";
    const held = this.helper?.isolates;
    const cancel = html`<button @click=${() => (this.asking = undefined)}>Cancel</button>`;
    return html`
      <div style="margin-top:16px; border-top:1px solid var(--psm-line); padding-top:14px">
        <h3>
          ${moves ? "A process of its own for" : repo.installed ? "Update to" : "Install"}
          ${review.version}
        </h3>
        <p class="hint" style="margin:4px 0 10px">
          ${more.length
            ? html`It asks for more than it has now: ${more.join("; ")}.`
            : "This is what its code was found to do."}
          ${held ? "It runs in a process of its own, and gets only what is allowed here." : nothing}
        </p>
        ${held
          ? nothing
          : html`<div class="banner warn">
              Nothing would hold it to this yet. It takes the current helper to run it in a process
              of its own, and without that it runs inside Home Assistant, where it can do anything.
              Install or update the helper on the Settings tab first.
            </div>`}
        ${held && review.changes.length ? this.renderChanges(repo, review, ref) : nothing}
        ${renderFindings(review, !held)}
        ${held
          ? html`<psm-access
              .options=${this.options}
              .review=${review}
              .access=${this.wanted(repo, review)}
              ?busy=${this.busy !== ""}
              action=${does}
              @access=${(e: CustomEvent<Access>) => this.installNow(repo, ref, e.detail)}
            >
              ${cancel}
            </psm-access>`
          : html`<div class="actions">
              <button ?disabled=${this.busy !== ""} @click=${() => this.installNow(repo, ref)}>
                ${does} all the same
              </button>
              ${cancel}
            </div>`}
      </div>
    `;
  }

  /** Something that is only of use inside Home Assistant, or meant for itself. */
  private renderChanges(repo: Repo, review: Review, ref?: string) {
    return html`
      <div class="banner warn">
        It changes ${review.changes.map((c) => c.name).join(", ")} while it runs, which Home
        Assistant may use as well. In a process of its own it changes only its own copy. If it is
        there to guard or to alter Home Assistant, <b>it does nothing there</b>, even if it says that
        it is running. Inside Home Assistant it works, and nothing limits what it can do.
        <div class="actions">
          <button ?disabled=${this.busy !== ""} @click=${() => this.installInside(repo, ref)}>
            Run it inside Home Assistant
          </button>
        </div>
      </div>
    `;
  }

  private installInside(repo: Repo, ref?: string) {
    void this.act(
      repo.id,
      async () => {
        await api.repos.patch(repo.id, { isolated: false });
        const result = await api.repos.install(repo.id, ref);
        this.asking = undefined;
        return result;
      },
      (result) => this.installed(repo, result),
    );
  }

  /** What it has, and what is new on top of that. */
  private wanted(repo: Repo, review: Review): Access {
    const now = repo.access;
    if (!now) return review.suggested;
    const both = (a: string[] = [], b: string[] = []) => [...new Set([...a, ...b])];
    return {
      permissions: both(now.permissions, review.suggested.permissions),
      devices: both(now.devices, review.suggested.devices),
      network: { ...now.network, hosts: both(now.network?.hosts, review.suggested.network.hosts) },
      shares: {
        ...now.shares,
        integrations: both(now.shares?.integrations, review.suggested.shares?.integrations),
        files: [
          ...(now.shares?.files ?? []),
          ...(review.suggested.shares?.files ?? []).filter(
            (f) => !now.shares?.files?.some((has) => has.path === f.path),
          ),
        ],
      },
    };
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
          ${this.questions(repo).length
            ? html`<button
                class="pill warn"
                style="border:0"
                title="It wanted something that it was not given"
                @click=${() => open || this.toggle(repo)}
              >
                ${this.questions(repo).length} refused
              </button>`
            : nothing}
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
            ?disabled=${working || this.asking?.id === repo.id}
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
            ? html`<button ?disabled=${working} @click=${() => this.leave(repo, false)}>Uninstall</button>`
            : nothing}
          <button class="danger" ?disabled=${working} @click=${() => this.leave(repo, true)}>Remove</button>
        </div>

        ${this.leaving?.id === repo.id ? this.renderLeaving(repo, this.leaving) : nothing}
        ${this.asking?.id === repo.id ? this.renderAsking(repo, this.asking.ref) : nothing}
        ${open ? this.renderDetails(repo) : nothing}
      </div>
    `;
  }

  private renderProcess(repo: Repo) {
    const running = Object.entries(this.processes[repo.id] ?? {});
    return html`
      <h4>Process</h4>
      <label class="inline">
        <input
          type="checkbox"
          .checked=${live(repo.isolated)}
          @change=${(e: Event) => this.isolate(repo, (e.target as HTMLInputElement).checked)}
        />
        Run it in a process of its own, where it cannot hold up or bring down Home Assistant
      </label>
      ${repo.isolated && !repo.isolation_active && repo.installed
        ? html`<p class="hint" style="margin:0 0 8px">
              It runs inside Home Assistant${repo.isolation_note ? `: ${repo.isolation_note}` : ""}.
            </p>
            ${this.helper?.isolates
              ? html`<button
                  class="small"
                  ?disabled=${this.busy !== ""}
                  @click=${() => this.isolate(repo, true)}
                >
                  Move it to a process of its own
                </button>`
              : nothing}`
        : nothing}
      ${running.map(
        ([domain, p]) => html`
          <dl>
            <dt>${domain}</dt>
            <dd>
              ${p.running ? "running" : "not running"}${p.machine ? ` on ${p.machine}` : ""}${p.memory
                ? `, ${Math.round(p.memory / 1048576)} MB`
                : ""}
            </dd>
            ${p.ended
              ? html`<dt>Last ended</dt>
                  <dd>${when(new Date(p.ended.at * 1000).toISOString())}: ${p.ended.why}</dd>`
              : nothing}
            ${p.not_confined.length
              ? html`<dt>Not confined</dt><dd>${p.not_confined.join("; ")}</dd>`
              : nothing}
          </dl>
        `,
      )}
      ${this.renderQuestions(repo)}
      ${repo.isolation_active && this.machines.length
        ? html`<label style="margin-top:14px">
            <span>Runs on</span>
            <select
              @change=${(e: Event) => this.move(repo, (e.target as HTMLSelectElement).value || null)}
            >
              <option value="" ?selected=${!repo.machine}>the machine that Home Assistant is on</option>
              ${this.machines.map(
                (m) => html`<option value=${m.name} ?selected=${m.name === repo.machine}>
                  ${m.name}${m.problem ? " (does not answer)" : ""}
                </option>`,
              )}
            </select>
          </label>`
        : nothing}
      ${repo.isolation_active && this.options
        ? html`<psm-access
            .options=${this.options}
            .review=${this.reviews[repo.id]}
            .access=${repo.access}
            ?busy=${this.busy !== ""}
            action="Save what it may do"
            @access=${(e: CustomEvent<Access>) => this.allow(repo, e.detail)}
          ></psm-access>`
        : nothing}
    `;
  }

  /** What it wanted and was not given, that nobody has said no to. */
  private questions(repo: Repo): Question[] {
    const all = Object.values(this.processes[repo.id] ?? {}).flatMap((p) => p.asked ?? []);
    return all.filter((q) => !q.settled);
  }

  private renderQuestions(repo: Repo) {
    const all = Object.values(this.processes[repo.id] ?? {}).flatMap((p) => p.asked ?? []);
    const open = all.filter((q) => !q.settled);
    const settled = all.filter((q) => q.settled);
    if (!all.length) return nothing;
    const shown = this.settled === repo.id;
    return html`
      ${open.length
        ? html`<h4>It wanted this, and was not given it</h4>
            ${open.map((q) => this.renderQuestion(repo, q))}`
        : nothing}
      ${settled.length
        ? html`<div class="row" style="margin-top:10px">
              <span class="hint grow">
                ${settled.length} more ${settled.length === 1 ? "stays" : "stay"} refused, as you said.
              </span>
              <button class="small" @click=${() => (this.settled = shown ? "" : repo.id)}>
                ${shown ? "Hide" : "Show"}
              </button>
            </div>
            ${shown ? settled.map((q) => this.renderQuestion(repo, q)) : nothing}`
        : nothing}
    `;
  }

  private renderQuestion(repo: Repo, q: Question) {
    const busy = this.busy !== "";
    // One of these is not enough to know: somebody has to say which.
    const choose = q.allowed_by.secret === "*";
    return html`<div class="question">
      <div>
        ${q.opens ?? html`Nothing allows this, for an integration has no business there`}
        ${q.opens && q.wanted.length === 1 && q.allowed_by.host
          ? nothing
          : html`<div class="hint mono">${q.wanted.join(", ")}</div>`}
      </div>
      <div class="row">
        ${choose
          ? html`<button class="small" ?disabled=${busy} @click=${this.chooseShares}>Choose…</button>`
          : q.opens
            ? html`<button class="small" ?disabled=${busy} @click=${() => this.allowOne(repo, q)}>
                Allow
              </button>`
            : nothing}
        ${q.settled
          ? nothing
          : html`<button class="small" ?disabled=${busy} @click=${() => this.refuseOne(repo, q)}>
              ${q.opens ? "Keep refusing" : "Dismiss"}
            </button>`}
      </div>
    </div>`;
  }

  private renderReview(repo: Repo) {
    const review = this.reviews[repo.id];
    return html`
      <h4>${review?.exact ? "What it may do" : "What its code does"}</h4>
      ${review
        ? html`<p class="hint" style="margin:0 0 8px">
              ${review.version}.
              ${review.exact
                ? "An add-on declares its rights, and Home Assistant holds it to them."
                : "Found by reading it, without running any of it. What is put together while it runs does not show."}
            </p>
            ${renderFindings(review, !repo.isolation_active)}`
        : html`<button class="small" ?disabled=${this.busy !== ""} @click=${() => this.read(repo)}>
            Read it now
          </button>`}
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
              Apply updates without restarting Home
              Assistant${repo.isolation_active ? "" : ", if the repository supports it"}
            </label>`
          : nothing}

        ${repo.category === "integration" ? this.renderProcess(repo) : nothing}
        ${repo.category === "theme" ? nothing : this.renderReview(repo)}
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
      // Some of it may have happened.
      await this.load();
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
    // The first time, somebody looks at what it wants. After that only if it wants more.
    if (repo.category === "integration" && repo.isolated && !repo.access) {
      void this.ask(repo, ref);
    } else {
      void this.installNow(repo, ref);
    }
  }

  private async ask(repo: Repo, ref?: string) {
    this.error = this.notice = "";
    const { [repo.id]: _, ...rest } = this.reviews;
    this.reviews = rest;
    this.asking = { id: repo.id, ref };
    await this.read(repo, ref);
    if (!this.reviews[repo.id]) this.asking = undefined;
  }

  private async read(repo: Repo, ref?: string) {
    this.busy = repo.id;
    try {
      this.reviews = { ...this.reviews, [repo.id]: await api.repos.review(repo.id, ref) };
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    } finally {
      this.busy = "";
    }
  }

  private async installNow(repo: Repo, ref?: string, access?: Access) {
    let wantsMore = false;
    await this.act(
      repo.id,
      async () => {
        try {
          const result = await api.repos.install(repo.id, ref, access);
          this.asking = undefined;
          return result;
        } catch (err) {
          if (!(err instanceof ApiError) || err.code !== "AsksForMore") throw err;
          wantsMore = true;
          return undefined;
        }
      },
      (result) => (result ? this.installed(repo, result) : ""),
    );
    if (wantsMore) await this.ask(this.items.find((r) => r.id === repo.id) ?? repo, ref);
  }

  private installed(repo: Repo, result: InstallResult): string {
    if (result.reloaded) return `Installed ${repo.slug} and loaded it, no restart needed`;
    if (repo.category !== "integration") return `Installed ${repo.slug}`;
    return `Installed ${repo.slug}. ${result.reload_note ?? "Restart Home Assistant to load it."}`;
  }

  /** Moves it in or out, which takes the version that is there to be installed again. */
  private async isolate(repo: Repo, isolated: boolean) {
    const unasked = isolated && !!this.helper?.isolates && !repo.access;
    await this.act(
      repo.id,
      async () => {
        await api.repos.patch(repo.id, { isolated });
        if (!repo.installed_ref || unasked) return undefined;
        return await api.repos.install(repo.id, repo.installed_ref);
      },
      (result) => (result ? this.installed(repo, result) : "Saved"),
    );
    if (unasked && repo.installed_ref) await this.ask(repo, repo.installed_ref);
  }

  private allow(repo: Repo, access: Access) {
    void this.act(
      repo.id,
      () => api.repos.setAccess(repo.id, access),
      ({ note }) => (note ? `Saved, but ${note}` : "Saved, and it has started again with that"),
    );
  }

  private allowOne(repo: Repo, q: Question) {
    void this.act(
      repo.id,
      () => api.repos.allow(repo.id, q.allowed_by),
      ({ note }) => (note ? `Saved, but ${note}` : "Allowed, and it has started again with that"),
    );
  }

  private refuseOne(repo: Repo, q: Question) {
    void this.act(repo.id, () => api.repos.refuse(repo.id, q.name, true), "It stays refused");
  }

  private chooseShares() {
    this.renderRoot.querySelector<AccessEditor>("psm-access")?.showShares();
  }

  private move(repo: Repo, machine: string | null) {
    void this.act(
      repo.id,
      () => api.repos.setMachine(repo.id, machine),
      ({ note }) => (note ? `Saved, but ${note}` : `It runs on ${machine ?? "this machine"} now`),
    );
  }

  private takeOver(some: HacsRepository[]) {
    void this.act(
      "hacs",
      async () => {
        const said: string[] = [];
        for (const one of some) {
          try {
            const { modified, note } = await api.hacs.takeOver(one.id);
            if (modified.length) {
              said.push(`${one.full_name} has files that were changed by hand, and the next update replaces them: ${modified.join(", ")}`);
            }
            if (note) said.push(note);
          } catch (err) {
            said.push(`${one.full_name}: ${err instanceof ApiError ? err.message : String(err)}`);
          }
        }
        return said;
      },
      (said) => said.join(". ") || `Took over ${some.map((r) => r.full_name).join(", ")}`,
    );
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
          this.leaving = { id: repo.id, forget, found };
          return;
        }
      } catch (err) {
        this.error = `What is set up for ${repo.slug} could not be found out, and nothing was removed: ${
          err instanceof ApiError ? err.message : String(err)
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
      <div style="margin-top:16px; border-top:1px solid var(--psm-line); padding-top:14px">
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

  private async loadProcess(repo: Repo) {
    if (repo.category !== "integration") return;
    try {
      this.processes = { ...this.processes, [repo.id]: await api.repos.process(repo.id) };
      this.machines = (await api.machines.list()).machines;
    } catch {
      // Without the helper there are none.
    }
  }

  private async loadRefs(id: string) {
    const repo = this.items.find((r) => r.id === id);
    if (repo) void this.loadProcess(repo);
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
      }${Object.keys(summary.asking ?? {}).length ? `, ${Object.keys(summary.asking ?? {}).length} asking for more` : ""}${summary.skipped_locked ? `, ${summary.skipped_locked} skipped while locked` : ""}`;
    }, "");
  }
}
