import { html, nothing } from "lit";
import { customElement, property, query, state } from "lit/decorators.js";
import { live } from "lit/directives/live.js";
import {
  api,
  type AccessOptions,
  type Ask,
  type Diagnostic,
  type Credential,
  type Entry,
  type HelperStatus,
  type HistoryEvent,
  type Machine,
  type NewErrors,
  type Overview,
  type Place,
  type Process,
  type Repo,
} from "../api";
import {
  HOW,
  ago,
  askText,
  draftOf,
  infoOf,
  mark,
  scopeChip,
  stateChip,
  summary,
  OWN,
  undecided,
  withThese,
} from "../permissions";
import "./access-dialog";
import type { AccessDialog } from "./access-dialog";
import { SAME, Acting, checked, installed, renderReading, when } from "./acting";
import { renderAiAbout } from "./ai-view";
import "./findings-view";
import { type CodeDialog, renderPlaces } from "./findings-view";
import "./source-view";
import "./usage-view";
import { renderTracking, renderVersion, version } from "./version";

const ORDER = { asking: 0, allowed: 1, denied: 2, never: 3 };

/** One extension: what it may do, and where it comes from. */
@customElement("psm-extension-view")
export class ExtensionView extends Acting {
  @property() rid = "";
  @state() private ai: Diagnostic[] = [];
  @property() tab: "permissions" | "source" | "usage" = "permissions";
  @property() said = "";
  @property({ attribute: false }) credentials: Credential[] = [];

  @state() private repo?: Repo;
  @state() private one?: Overview;
  @state() private options?: AccessOptions;
  @state() private processes: Record<string, Process> = {};
  @state() private machines: Machine[] = [];
  @state() private helper?: HelperStatus;
  @state() private events: HistoryEvent[] = [];
  @state() private errors: Record<string, NewErrors> = {};
  @query("psm-access-dialog") private editor!: AccessDialog;
  /** What somebody has just said about whose it is. */
  @state() private claim?: boolean;
  @query("psm-code") private code!: CodeDialog;

  protected async load() {
    const repos = await api.repos.list();
    this.repo = repos.find((r) => r.id === this.rid);
    if (!this.repo) return this.go({ page: "list" }, true);
    this.options ??= await api.access();
    if (!this.repo.installed) return;
    // Each is shown as soon as it is there. Without the helper there are none of some.
    await Promise.all([
      this.loadPermissions(),
      api.helper.status().then((h) => (this.helper = h)),
      api.repos.process(this.rid).then((p) => (this.processes = p), () => (this.processes = {})),
      api.machines.list().then((m) => (this.machines = m.machines), () => (this.machines = [])),
      api.history().then((e) => (this.events = e), () => (this.events = [])),
      api.errors.about().then((e) => (this.errors = e), () => (this.errors = {})),
    ]);
  }

  private async loadPermissions() {
    this.one = await api.repos.permissions(this.rid);
    // It goes on by itself, and this looks how far it is for as long as somebody is here.
    if (this.one.reading) {
      setTimeout(() => {
        if (this.isConnected) this.loadPermissions().catch(() => undefined);
      }, 1000);
    }
  }

  connectedCallback() {
    super.connectedCallback();
    this.notice = this.said;
    this.addEventListener("show-code", (e) => void this.show((e as CustomEvent<Place>).detail));
    this.addEventListener("ask-somebody", (e) => void this.askSomebody((e as CustomEvent<string>).detail));
    this.addEventListener("changed", () => void this.begin());
  }

  private show(place: Place) {
    return this.code.show(this.rid, place, this.repo?.installed_ref ?? undefined);
  }

  private askSomebody(finding?: string) {
    return this.code.ask(this.rid, this.repo?.installed_ref ?? undefined, finding);
  }

  render() {
    const repo = this.repo;
    if (!repo || !this.options) {
      return html`${this.renderSaid()}<div class="card"><div class="empty">Loading…</div></div>`;
    }
    const tabs = [
      ["permissions", "Permissions"],
      ["source", "Source and versions"],
      ...(repo.isolation_active ? ([["usage", "What it uses"]] as const) : []),
    ] as const;
    return html`
      <p style="margin:0 0 10px">
        <button class="link" @click=${() => this.go({ page: "list" })}>‹ All extensions</button>
      </p>
      ${this.renderSaid()} ${this.renderTop(repo)} ${this.renderErrors()}
      ${repo.installed
        ? html`<div class="row" role="tablist" style="margin:0 0 12px; border-bottom:1px solid var(--psm-line)">
            ${tabs.map(
              ([id, name]) => html`<button
                role="tab"
                aria-selected=${this.tab === id ? "true" : "false"}
                style="border:0; border-radius:0; border-bottom:2px solid ${this.tab === id ? "var(--psm-accent)" : "transparent"}"
                @click=${() => this.go({ page: "extension", id: this.rid, tab: id })}
              >${name}</button>`,
            )}
          </div>`
        : nothing}
      ${this.tab === "source" || !repo.installed
        ? html`<psm-source-view .repo=${repo} .credentials=${this.credentials}></psm-source-view>`
        : this.tab === "usage" && this.one
          ? html`<psm-usage .domains=${this.one.domains}></psm-usage>`
          : this.renderPermissions(repo)}
      <psm-access-dialog></psm-access-dialog><psm-code></psm-code>
    `;
  }

  /** What it logs since something was changed, and did not before. */
  private renderErrors() {
    return (this.one?.domains ?? []).map((domain) => {
      const found = this.errors[domain];
      if (!found) return nothing;
      const many = found.errors.length > 1;
      return html`<section class="card group">
        <header>
          <h2 class="grow">${many ? "New errors" : "A new error"} since ${found.why}</h2>
          <button class="small" @click=${() => this.knowErrors(domain)}>
            ${many ? "I know about these" : "I know about this"}
          </button>
        </header>
        <p class="hint">
          ${many
            ? "These are from Home Assistant's log, and were not there before. Not each of them means that something does not work."
            : "This is from Home Assistant's log, and was not there before. It need not mean that something does not work."}
        </p>
        ${found.errors.map(
          (e) => html`<div style="margin-top:10px; overflow-wrap:anywhere">
            <b>${e.message}</b>${e.trouble && !e.message.includes(e.trouble) ? html`<br />${e.trouble}` : nothing}<br />
            <span class="hint"
              ><code>${e.place}</code>, ${e.times === 1 ? "once" : `${e.times} times`},
              ${e.times === 1 ? "" : "last "}${new Date(e.last * 1000).toLocaleString(undefined, {
                dateStyle: "medium",
                timeStyle: "short",
              })}${e.why === found.why ? "" : `, since ${e.why}`}</span
            >
          </div>`,
        )}
      </section>`;
    });
  }

  private knowErrors(domain: string) {
    return this.act("errors", async () => {
      this.errors = await api.errors.known(domain);
    }, "");
  }

  private renderTop(repo: Repo) {
    const one = this.one;
    const busy = this.busy !== "";
    const where =
      one?.how === "enforced"
        ? Object.values(this.processes)
            .map((p) => {
              const memory = p.memory ? `, ${Math.round(p.memory / 1048576)} MB` : "";
              return `${p.running ? "running" : "not running"} in its own process${p.machine ? ` on ${p.machine}` : ""}${memory}`;
            })
            .join("; ")
        : one?.how === "declared"
          ? "add-on"
          : repo.category === "integration"
            ? "inside Home Assistant"
            : repo.category;
    return html`
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>${one?.name ?? repo.name}</h2>
            <p class="hint" style="margin:0">
              ${repo.slug} ·
              ${repo.installed
                ? html`${renderVersion(repo, repo.installed_ref, repo.installed_version)} ${renderTracking(repo)}`
                : "not installed"}${where ? ` · ${where}` : ""}
            </p>
          </div>
          ${repo.installed
            ? html`<span class="hint">
                  ${repo.update_available ? nothing : html`<b>Up to date</b>, `}${checked(repo)}
                </span>
                <button ?disabled=${busy} @click=${this.checkAgain}>
                  ${this.busy === "check" ? "Checking…" : "Check again"}
                </button>`
            : this.renderDo(repo)}
        </div>
        ${this.busy === repo.id && this.reading
          ? html`<div style="margin-top:12px">${renderReading(this.reading)}</div>`
          : repo.installed && repo.update_available
            ? html`<div class="banner ${repo.changes_nothing ? "" : "ok"} row" style="margin:12px 0 0">
                <span class="grow">
                  <b>${repo.changes_nothing ? "Nothing here changes with" : "Update available:"}
                    ${renderVersion(repo, repo.available_ref, repo.available_version)}</b>${repo.pinned
                    ? `, and it is pinned to ${repo.pinned_label ?? repo.pinned_ref}`
                    : ""}${repo.changes_nothing ? html`<br />${SAME}` : nothing}
                  ${this.renderChangesLink(repo)}
                </span>
                ${this.renderDo(repo)}
              </div>`
            : nothing}
        ${one ? html`<p style="margin:10px 0 0">${summary(one)}</p>` : nothing}
        ${repo.held_back
          ? html`<p class="hint" style="margin:8px 0 0">
              ${renderVersion(repo, repo.held_back.sha, repo.held_back.version)} is held back by the minimum release age until
              ${repo.held_back.eligible_at ? when(repo.held_back.eligible_at) : "it is old enough"}.
              <button
                class="link"
                @click=${() => this.go({ page: "review", id: repo.id, ref: repo.held_back!.sha ?? undefined })}
              >
                Look at it already
              </button>
              ${repo.held_back.stands_out?.map((one) => html`<br /><span class="pill warn">!</span> ${one}`)}
            </p>`
          : nothing}
        ${repo.last_error ? html`<div class="banner bad" style="margin:10px 0 0">${repo.last_error}</div>` : nothing}
        <label class="inline" style="margin:12px 0 0" title=${OWN}>
          <input
            type="checkbox"
            ?disabled=${busy}
            .checked=${live(this.claim ?? !!repo.own)}
            @change=${(e: Event) => this.setOwn(repo, (e.target as HTMLInputElement).checked)}
          />
          This is my own extension
        </label>
        <p class="hint" style="margin:2px 0 0 26px">
          ${repo.own
            ? "Its updates install with one click. Nothing is asked, and it may do everything. The packages it brings along are still looked at."
            : "Then its updates install with one click, nothing is asked, and it may do everything."}
        </p>
      </div>
    `;
  }

  private renderDo(repo: Repo) {
    const busy = this.busy !== "";
    if (repo.own) {
      return html`<button class="primary" ?disabled=${busy} @click=${() => this.updateNow(repo)}>
        ${repo.installed ? "Update" : "Install"}
      </button>`;
    }
    return html`<button
      class="primary"
      ?disabled=${busy}
      @click=${() => this.go({ page: "review", id: repo.id, ref: repo.available_ref ?? undefined })}
    >
      ${repo.installed ? "Review update" : "Review and install"}
    </button>`;
  }

  /** What has changed, where the code is kept, if that has a page for it. */
  private renderChangesLink(repo: Repo) {
    if (repo.host !== "github.com" || !repo.installed_ref || !repo.available_ref) return nothing;
    const url = `https://github.com/${repo.owner}/${repo.name}/compare/${repo.installed_ref}...${repo.available_ref}`;
    return html`<a href=${url} target="_blank" rel="noreferrer noopener">What has changed</a>`;
  }

  private checkAgain() {
    void this.act("check", () => api.repos.refresh(this.rid), (repo) =>
      repo.update_available ? `There is an update: ${version(repo, repo.available_ref, repo.available_version)}` : "There is nothing newer",
    );
  }

  private async setOwn(repo: Repo, own: boolean) {
    this.claim = own;
    await this.act(
      "own",
      () => api.repos.setOwn(repo.id, own),
      ({ note }) =>
        note ??
        (own ? "It is yours: updates install with one click" : "It is treated like one of somebody else's again"),
    );
    this.claim = undefined;
  }

  // --- permissions ------------------------------------------------------------------------

  private renderPermissions(repo: Repo) {
    const one = this.one;
    if (!one) return html`<div class="card"><div class="empty">Loading…</div></div>`;
    if (one.own) return this.renderOwn(repo, one);
    const known = one.permissions.filter((e) => e.state !== "never" || e.asking.length);
    const rest = one.permissions.filter((e) => !known.includes(e));
    const open = undecided(one);
    return html`
      ${one.reading
        ? html`<div class="card">
            ${renderReading(one.reading)}
            <p class="hint" style="margin:6px 0 0">
              ${one.read ? "Below is what is known so far." : "Nothing is known yet."} This is done once for each version.
            </p>
          </div>`
        : nothing}
      ${one.how === "none" ? this.renderInside(repo, one) : nothing}
      ${open
        ? html`<div class="banner" style="background:color-mix(in srgb, var(--psm-accent) 12%, transparent)">
            ${open === 1
              ? "One permission is waiting for you to decide. Until then it does not have it."
              : `${open} permissions are waiting for you to decide. Until then it does not have them.`}
          </div>`
        : nothing}
      ${this.options!.groups.map(({ id, title }) => {
        const here = known
          .filter((e) => infoOf(this.options!.permissions, e.id).group === id)
          .sort((a, b) => rank(a) - rank(b));
        if (!here.length) return nothing;
        return html`<section class="card group">
          <header><h2>${title}</h2></header>
          ${here.map((e) => this.renderEntry(one, e))}
        </section>`;
      })}
      ${one.flags.length
        ? html`<section class="card group">
            <header>
              <h2 class="grow">What stands out</h2>
              <button class="small" @click=${() => this.askSomebody()}>Copy the whole report for an AI</button>
            </header>
            <p class="hint">
              This is about what no permission can hold: what it does with what it may have, over
              connections of its own, and in pages and cards. It is a guess, and code that wants to hide
              something can.
            </p>
            <psm-flags .flags=${one.flags}></psm-flags>
          </section>`
        : nothing}
      <psm-ai
        .rid=${this.rid}
        .ref=${repo.installed_ref ?? ""}
        @ai-said=${(e: CustomEvent<Diagnostic[]>) => (this.ai = e.detail)}
      ></psm-ai>
      ${this.renderBlocked(one)}
      ${one.how === "enforced" && rest.length
        ? html`<details class="card">
            <summary>
              <b>Off, and never asked for: ${rest.length === 1 ? "1 permission" : `${rest.length} permissions`}</b>
            </summary>
            ${rest.map((e) => this.renderEntry(one, e))}
          </details>`
        : nothing}
      ${repo.category === "integration" ? this.renderProcess(repo) : nothing} ${this.renderHistory(one)}
      <div class="card">
        <div class="row">
          <b class="grow">What the marks mean</b>
          ${one.flags.length
            ? nothing
            : html`<button class="small" @click=${() => this.askSomebody()}>Copy a report for an AI</button>`}
        </div>
        <dl style="margin-top:8px">
          ${(["enforced", "tried", "guessed", "declared", "none"] as const).map(
            (how) => html`<dt>${mark(how)}</dt><dd>${HOW[how][1]}</dd>`,
          )}
        </dl>
      </div>
    `;
  }

  /** There is nothing to decide, and what others have made is all there is to look at. */
  private renderOwn(repo: Repo, one: Overview) {
    const from = (theirs: boolean) =>
      one.flags
        .map((f) => ({ ...f, places: f.places.filter((p) => !!p.package === theirs) }))
        .filter((f) => f.places.length);
    const [others, mine] = [from(true), from(false)];
    return html`
      <div class="card">
        <h3>It is yours</h3>
        <p>
          It may do everything that Home Assistant can${one.how === "enforced"
            ? ", in a process of its own: it can neither hold up nor bring down Home Assistant, and other extensions in processes of their own cannot get at it"
            : ", and runs inside it"}.
        </p>
        ${one.reading
          ? html`<p class="hint">It is installed. Its code is being read to show here what stands out in it.</p>
              ${renderReading(one.reading)}`
          : nothing}
      </div>
      ${others.length
        ? html`<section class="card group">
            <header><h2>What stands out in the packages that it brings along</h2></header>
            <psm-flags .flags=${others}></psm-flags>
          </section>`
        : nothing}
      ${mine.length
        ? html`<details class="card">
            <summary><b>What stands out in your own code: ${mine.length === 1 ? "1 thing" : `${mine.length} things`}</b></summary>
            <p class="hint">
              Nothing has to be done about it. The same is looked for in every extension, and much of it is
              ordinary. Libraries that are part of your files count as yours.
            </p>
            <psm-flags .flags=${mine}></psm-flags>
          </details>`
        : nothing}
      ${undecided(one)
        ? html`<section class="card group">
            <header><h2>It has tried this, which is the machine's and not Home Assistant's</h2></header>
            ${one.permissions.filter((e) => e.asking.length).map((e) => this.renderEntry(one, e))}
          </section>`
        : nothing}
      ${this.renderBlocked(one)} ${repo.category === "integration" ? this.renderProcess(repo) : nothing}
      ${this.renderHistory(one)}
    `;
  }

  private renderInside(repo: Repo, one: Overview) {
    if (repo.category === "plugin") {
      return html`<div class="danger-box">
        <h3>Nothing limits this card</h3>
        <p>
          It runs in the browser of whoever looks at it, and can do everything that they can: see and
          control all entities, change settings, and change the permissions here. What you see below is
          only what stands out in its code.
        </p>
      </div>`;
    }
    if (repo.category !== "integration" && repo.category !== "python_script" && repo.category !== "appdaemon") {
      return nothing;
    }
    const stuck = one.inside.length || one.note;
    return html`<div class="danger-box">
      <h3>Nothing limits this extension</h3>
      <p>
        It runs inside Home Assistant. It can read every password, control everything and run commands,
        whatever is set here.
        ${one.note ? html`It does because ${one.note}. ` : nothing}
        ${one.inside.length ? html`It is made for that: ${one.inside.join(", ")}. ` : nothing}
        What you see below is only what was read from its code.
      </p>
      ${repo.category === "integration" && this.helper?.isolates
        ? html`<div class="actions">
            <button ?disabled=${this.busy !== ""} @click=${() => this.isolate(repo, true)}>
              ${stuck ? "Try it in a process of its own…" : "Move it to a process of its own…"}
            </button>
          </div>`
        : nothing}
    </div>`;
  }

  private renderEntry(one: Overview, entry: Entry) {
    const info = infoOf(this.options!.permissions, entry.id);
    const enforced = one.how === "enforced";
    const busy = this.busy !== "";
    return html`<div class="perm">
      <div>
        <h3>${info.name}</h3>
        <p class="hint">${info.what}</p>
        ${info.warns && (entry.state === "allowed" || entry.asking.length) && one.category !== "plugin"
          ? html`<div class="note">${info.warns}</div>`
          : nothing}
        ${one.how === "declared" && entry.items.length
          ? html`<p class="hint">${entry.items.map((i) => i.text).join("; ")}</p>`
          : nothing}
        ${enforced && entry.state === "allowed"
          ? html`<p class="hint">
              ${["see", "control", "scripts", "mqtt", "notify", "assistant"].includes(entry.id)
                ? `Last used ${ago(entry.used)}`
                : nothing}
              ${entry.items.some((i) => i.orders)
                ? "It may change a file that Home Assistant takes orders from, and with that do anything that Home Assistant can."
                : nothing}
            </p>`
          : nothing}
        ${entry.asking.length ? this.renderAsking(one, entry) : nothing}
        ${renderAiAbout(this.ai, entry.id, entry.asking.flatMap((a) => a.places ?? []), (p) => void this.show(p))}
      </div>
      <div class="act">
        ${mark(entry.how)} ${scopeChip(entry)}
        ${one.how === "none"
          ? one.category === "plugin"
            ? html`<span class="pill bad">Cannot be denied</span>`
            : html`<span class="pill bad">Cannot be denied</span>`
          : entry.asking.length && entry.state !== "allowed"
            ? html`<span class="pill ask">Asking</span>`
            : stateChip(entry)}
        ${enforced
          ? html`<button class="small" ?disabled=${busy} @click=${() => this.edit(entry)}>
              ${entry.state === "allowed" ? "Change…" : "Allow…"}
            </button>`
          : nothing}
      </div>
    </div>`;
  }

  /** What it wants of this and does not have. */
  private renderAsking(one: Overview, entry: Entry) {
    const busy = this.busy !== "";
    const tried = entry.asking.filter((a) => a.how === "tried");
    const guessed = entry.asking.filter((a) => a.how === "guessed");
    const part = (asks: Ask[], how: "tried" | "guessed") => {
      if (!asks.length) return nothing;
      const shown = asks.slice(0, 8);
      return html`<div class="want">
        ${mark(how)}
        ${shown.map(
          (a) => html`<div style="margin-top:4px">
            ${askText(a)}
            ${this.renderWanted(a)}
            ${renderPlaces(a.places, (place) => void this.show(place))}
          </div>`,
        )}
        ${asks.length > shown.length ? html`<div class="hint">and ${asks.length - shown.length} more</div>` : nothing}
        ${one.how === "enforced"
          ? html`<div class="row">
              ${this.canAllow(asks)
                ? html`<button class="small primary" ?disabled=${busy} @click=${() => this.allow(entry, asks)}>
                    ${asks.length === 1 ? "Allow this" : `Allow these ${asks.length}`}
                  </button>`
                : nothing}
              <button class="small" ?disabled=${busy} @click=${() => this.edit(entry)}>Choose…</button>
              <button class="small" ?disabled=${busy} @click=${() => this.refuse(asks)}>Keep denied</button>
              ${how === "guessed"
                ? html`<button class="small" @click=${() => this.askSomebody(`want:${asks[0].name}`)}>
                    Copy for an AI
                  </button>`
                : nothing}
            </div>`
          : nothing}
      </div>`;
    };
    return html`${part(tried, "tried")}${part(guessed, "guessed")}`;
  }

  /** How it was tried, unless that says the same again. */
  private renderWanted(ask: Ask) {
    const said = (ask.opens ?? "").toLowerCase();
    const more = (ask.wanted ?? []).filter((w) => !said.includes(w.toLowerCase()));
    return more.length ? html`<div class="hint mono">${more.slice(0, 4).join(", ")}</div>` : nothing;
  }

  /** One of the secrets has to be chosen, for it does not say which. */
  private canAllow(asks: Ask[]) {
    return asks.every((a) => a.allowed_by.secret !== "*");
  }

  private renderBlocked(one: Overview) {
    if (!one.blocked.length) return nothing;
    return html`<details class="card">
      <summary><b>Refused, and nothing allows it: ${one.blocked.length}</b></summary>
      <p class="hint" style="margin:8px 0">
        It reached for parts of Home Assistant that are no extension's business. If something of it does
        not work, this may be why, and it is something for whoever wrote it.
      </p>
      ${one.blocked.map((b) => html`<div class="mono hint">${b.wanted.join(", ")}</div>`)}
    </details>`;
  }

  // --- where it runs ----------------------------------------------------------------------

  private renderProcess(repo: Repo) {
    const busy = this.busy !== "";
    return html`<section class="card group">
      <header><h2>Where it runs</h2></header>
      <label class="inline" style="margin:6px 0 0">
        <input
          type="checkbox"
          ?disabled=${busy}
          .checked=${live(repo.isolated)}
          @change=${(e: Event) => this.isolate(repo, (e.target as HTMLInputElement).checked)}
        />
        In a process of its own (Airlock), which can neither hold up nor bring down Home Assistant
      </label>
      ${Object.values(this.processes).map(
        (p) => html`
          ${p.ended
            ? html`<p class="hint">Last ended ${ago(p.ended.at)}: ${p.ended.why}</p>`
            : nothing}
          ${p.not_confined.length
            ? html`<div class="banner warn" style="margin:8px 0 0">
                Not everything holds it here: ${p.not_confined.join("; ")}
              </div>`
            : nothing}
        `,
      )}
      ${repo.isolation_active && this.machines.length
        ? html`<label style="margin:12px 0 0">
            <span>On this machine</span>
            <select
              ?disabled=${busy}
              @change=${(e: Event) => this.move(repo, (e.target as HTMLSelectElement).value || null)}
            >
              <option value="" ?selected=${!repo.machine}>the one that Home Assistant is on</option>
              ${this.machines.map(
                (m) => html`<option value=${m.name} ?selected=${m.name === repo.machine}>
                  ${m.name}${m.problem ? " (does not answer)" : ""}
                </option>`,
              )}
            </select>
          </label>`
        : nothing}
    </section>`;
  }

  private renderHistory(one: Overview) {
    const events = this.events.filter((e) => one.domains.includes(e.domain)).reverse();
    if (!events.length) return nothing;
    return html`<details class="card">
      <summary><b>History of its permissions: ${events.length}</b></summary>
      ${events.map(
        (e) => html`<div class="part">
          <span class="hint">
            ${new Date(e.at * 1000).toLocaleString()}${e.by ? ` by ${e.by}` : ""}${e.new ? ", new" : ""}
          </span>
          ${e.removed ? html`<div>Removed</div>` : nothing}
          ${e.gained?.map((g) => html`<div>+ ${g}</div>`)}
          ${e.lost?.map((l) => html`<div class="hint">− ${l}</div>`)}
        </div>`,
      )}
    </details>`;
  }

  // --- doing something ----------------------------------------------------------------------

  /** `asks` are in there already when it opens. */
  private async edit(entry: Entry, asks: Ask[] = []) {
    const info = infoOf(this.options!.permissions, entry.id);
    const choices = ["entities", "names"].includes(info.kind)
      ? await api.choices().catch(() => undefined)
      : undefined;
    const access = await this.editor.open({
      info,
      who: this.one!.name,
      own: this.one!.domains,
      access: asks.length ? withThese(draftOf(this.repo!.access), asks) : this.repo!.access,
      options: this.options!,
      choices,
    });
    if (!access) return;
    await this.act(
      this.rid,
      async () => {
        const { note } = await api.repos.setAccess(this.rid, access);
        // This was the answer to all that was open about it.
        if (entry.asking.length) await api.repos.refuse(this.rid, entry.asking.map((a) => a.name));
        return note;
      },
      (note) => (note ? `Saved, but ${note}` : "Saved, and it has started again with that"),
    );
  }

  private allow(entry: Entry, asks: Ask[]) {
    // Some of these say plainly what they mean, and some that is everything.
    const info = infoOf(this.options!.permissions, entry.id);
    const risky = asks.some((a) => a.allowed_by.write && a.opens?.includes("anything"));
    if (info.group === "all" || risky || asks.some((a) => Object.values(a.allowed_by).includes("*"))) {
      return void this.edit(entry, asks);
    }
    void this.act(
      this.rid,
      () => api.repos.allow(this.rid, asks.map((a) => a.allowed_by)),
      ({ note }) => (note ? `Saved, but ${note}` : "Allowed, and it has started again with that"),
    );
  }

  private refuse(asks: Ask[]) {
    void this.act(
      this.rid,
      () => api.repos.refuse(this.rid, asks.map((a) => a.name)),
      "It stays denied, and you are not asked again",
    );
  }

  /** In or out, which takes the version that is there to be installed again. */
  private async isolate(repo: Repo, isolated: boolean) {
    if (isolated && !repo.access && !repo.own) {
      await this.act(repo.id, () => api.repos.patch(repo.id, { isolated }), "");
      return this.go({ page: "review", id: repo.id, ref: repo.installed_ref ?? undefined });
    }
    if (!isolated && !repo.own) {
      return this.go({ page: "review", id: repo.id, ref: repo.installed_ref ?? undefined, inside: true });
    }
    await this.act(
      repo.id,
      async () => {
        await api.repos.patch(repo.id, { isolated });
        return await api.repos.install(repo.id, repo.installed_ref ?? undefined);
      },
      (result) => installed(repo, result),
    );
  }

  private move(repo: Repo, machine: string | null) {
    void this.act(
      repo.id,
      () => api.repos.setMachine(repo.id, machine),
      ({ note }) => (note ? `Saved, but ${note}` : `It runs on ${machine ?? "this machine"} now`),
    );
  }
}

const rank = (e: Entry) => (e.asking.length ? 0 : ORDER[e.state]);

declare global {
  interface HTMLElementTagNameMap {
    "psm-extension-view": ExtensionView;
  }
}
