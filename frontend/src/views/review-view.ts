import { html, nothing } from "lit";
import { customElement, property, query, state } from "lit/decorators.js";
import {
  ApiError,
  api,
  type Access,
  type AccessOptions,
  type Ask,
  type Diagnostic,
  type HelperStatus,
  type Place,
  type Repo,
  type Review,
} from "../api";
import { type Draft, ONE, draftOf, infoOf, itemText, mark, withThese } from "../permissions";
import "./access-dialog";
import type { AccessDialog } from "./access-dialog";
import { Acting, installed, renderReading, said, when } from "./acting";
import { renderAiAbout } from "./ai-view";
import "./findings-view";
import { type CodeDialog, renderPlaces } from "./findings-view";
import { renderVersion } from "./version";

/** Several that belong to one permission are one question. */
interface Group {
  id: string;
  asks: Ask[];
}

/** Before something is installed, or an update that wants more: only what is to be decided. */
@customElement("psm-review-view")
export class ReviewView extends Acting {
  @property() rid = "";
  @property() ref?: string;
  @state() private ai: Diagnostic[] = [];
  /** To run it inside Home Assistant, where nothing would hold it to any of this. */
  @property({ type: Boolean }) inside = false;
  /** Why somebody has come here, if they did not mean to. */
  @property() said = "";

  @state() private repo?: Repo;
  @state() private review?: Review;
  @state() private options?: AccessOptions;
  @state() private helper?: HelperStatus;
  /** By permission, what somebody has said. */
  @state() private choice: Record<string, "allow" | "deny" | "chosen"> = {};
  @state() private draft: Draft = draftOf(null);
  @state() private sure = false;
  @query("psm-access-dialog") private editor!: AccessDialog;
  @query("psm-code") private code!: CodeDialog;

  protected async load() {
    this.repo = (await api.repos.list()).find((r) => r.id === this.rid);
    if (!this.repo) return this.go({ page: "list" }, true);
    this.options ??= await api.access();
    this.helper = await api.helper.status();
    if (this.review) return;
    this.review = await api.repos.review(this.rid, this.ref, (reading) => (this.reading = reading));
    this.draft = draftOf(this.repo.access);
  }

  connectedCallback() {
    super.connectedCallback();
    this.addEventListener("show-code", (e) => void this.show((e as CustomEvent<Place>).detail));
    this.addEventListener("ask-somebody", (e) => void this.askSomebody((e as CustomEvent<string>).detail));
  }

  private show(place: Place) {
    return this.code.show(this.rid, place, this.review?.sha);
  }

  private askSomebody(finding?: string) {
    return this.code.ask(this.rid, this.review?.sha, finding);
  }

  /** Whether the sandbox would hold it. */
  private get held() {
    return this.repo?.category === "integration" && !!this.helper?.isolates && this.repo.isolated && !this.inside;
  }

  private groups(): Group[] {
    const found: Group[] = [];
    for (const ask of this.review?.decisions ?? []) {
      const there = found.find((g) => g.id === ask.id);
      if (there) there.asks.push(ask);
      else found.push({ id: ask.id!, asks: [ask] });
    }
    return found;
  }

  render() {
    const { repo, review, options } = this;
    const back = html`<p style="margin:0 0 10px">
      <button class="link" @click=${() => this.leave()}>‹ Back</button>
    </p>`;
    if (!repo || !review || !options) {
      return html`${back}${this.renderSaid()}
        ${this.error
          ? nothing
          : html`<div class="card">
              <p>Reading its code, without running any of it. This is done once for each version.</p>
              ${renderReading(this.reading ?? { doing: "Getting its code", done: 0, of: 0, what: "packages" })}
            </div>`}`;
    }
    const groups = this.held ? this.groups() : [];
    const open = groups.filter((g) => !this.choice[g.id]).length;
    const denied = groups.filter((g) => this.choice[g.id] === "deny").length;
    const moves = repo.installed_ref === review.sha;
    const known = { follows: repo.follows, names: review.names };
    const at = repo.held_back?.sha === review.sha ? repo.held_back.eligible_at : null;
    const does = moves ? (this.inside ? "Run it inside" : "Move it") : repo.installed ? "Update" : "Install";
    return html`
      ${back} ${this.renderSaid()}
      ${this.said ? html`<div class="banner warn">${this.said}</div>` : nothing}
      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>
              ${review.early
                ? "Held back:"
                : moves
                  ? this.inside ? "Run inside Home Assistant:" : "A process of its own:"
                  : does}
              ${repo.name}
            </h2>
            <p class="hint" style="margin:0">
              ${repo.slug} ·
              ${review.installed ? html`${renderVersion(known, repo.installed_ref, review.installed)} → ` : nothing}${renderVersion(
                known,
                review.sha,
                review.version,
              )}
            </p>
          </div>
          <button @click=${() => this.askSomebody()}>Copy the whole report for an AI</button>
        </div>
        ${review.early
          ? html`<p style="margin:10px 0 0">
              The minimum release age holds it back until ${at ? when(at) : "it is old enough"}. This is what
              was found in it so far. It is read once more before it is installed, for a package that it brings
              along may have been withdrawn by then.
            </p>`
          : this.held
          ? html`<p style="margin:10px 0 0">
              ${repo.own
                ? "It is your own, so there is nothing to decide."
                : groups.length
                ? repo.access
                  ? `${groups.length === 1 ? "One thing is new and needs" : `${groups.length} things are new and need`} a decision. The rest stays as you have it.`
                  : "It gets a process of its own. It always has its own entities, and has nothing else until you allow it."
                : repo.access
                  ? "It wants nothing that you have not decided on already."
                  : "Nothing in its code points to anything that would have to be allowed."}
            </p>`
          : nothing}
      </div>
      ${this.held || review.early ? nothing : this.renderNoLimits(repo, review)}
      ${this.held && review.changes.length ? this.renderChanges(review) : nothing}
      ${this.held && review.inside.length
        ? html`<div class="banner warn">
            It uses something that only works inside Home Assistant (${review.inside.map((i) => i.name).join(", ")}).
            In a process of its own some of it will not work.
          </div>`
        : nothing}
      ${groups.length
        ? html`<section class="card group">
            <header><h2>${review.early ? "What there will be to decide" : "To decide"}</h2></header>
            ${groups.map((g) => this.renderGroup(g))}
          </section>`
        : nothing}
      ${this.renderFlags(review)}
      ${this.needsTrust(repo) ? html`<psm-ai
            .rid=${this.rid}
            .ref=${this.ref}
            @ai-said=${(e: CustomEvent<Diagnostic[]>) => (this.ai = e.detail)}
          ></psm-ai>` : nothing}
      ${this.renderWhatElse(review)} ${this.renderRights(review)}
      ${review.early ? nothing : html`<div class="card">
        <div class="row">
          <p class="grow hint" style="margin:0">
            ${open
              ? `${open} still to decide.`
              : denied
                ? `${denied} denied. Some of it may not work, and you can change that at any time.`
                : groups.length
                  ? "All decided."
                  : nothing}
          </p>
          <button ?disabled=${this.busy !== ""} @click=${() => this.leave()}>Not now</button>
          <button
            class="primary"
            ?disabled=${this.busy !== "" || open > 0 || (!this.held && this.needsTrust(repo) && !this.sure && !repo.own)}
            @click=${() => this.install(repo)}
          >
            ${this.busy ? "Working…" : does}
          </button>
        </div>
      </div>`}
      <psm-access-dialog></psm-access-dialog><psm-code></psm-code>
    `;
  }

  private leave() {
    this.go(this.repo?.installed ? { page: "extension", id: this.rid } : { page: "list" }, true);
  }

  private needsTrust(repo: Repo) {
    return ["integration", "plugin", "python_script", "appdaemon"].includes(repo.category);
  }

  private renderNoLimits(repo: Repo, review: Review) {
    if (!this.needsTrust(repo) || repo.own) return nothing;
    const isCard = repo.category === "plugin";
    const could = repo.category === "integration" && !this.helper?.isolates;
    return html`<div class="danger-box">
      <h3>Nothing will limit ${isCard ? "this card" : "this extension"}</h3>
      <p>
        ${isCard
          ? "It runs in the browser of whoever looks at it, and can do everything that they can: see and control all entities, change settings, and change the permissions here."
          : "It will run inside Home Assistant. It can read every password, control everything and run commands."}
        ${could
          ? html`<br />To run it in a process of its own takes the current helper. Install or update that on the
              Settings tab first.`
          : nothing}
        ${review.flags.length ? "Look at what stands out in its code below." : "What was read from its code is below."}
      </p>
      <label class="inline" style="margin:12px 0 0">
        <input type="checkbox" @change=${(e: Event) => (this.sure = (e.target as HTMLInputElement).checked)} />
        I trust it as much as Home Assistant itself
      </label>
    </div>`;
  }

  private renderChanges(review: Review) {
    return html`<div class="banner warn">
      It changes ${review.changes.map((c) => c.name).join(", ")} while it runs, which Home Assistant may use as
      well. In a process of its own it changes only its own copy. If it is there to guard or to alter Home
      Assistant, <b>it does nothing there</b>, even if it says that it is running.
      ${review.early
        ? nothing
        : html`<div class="actions">
            <button @click=${() => (this.inside = true)}>Run it inside Home Assistant, without any limits…</button>
          </div>`}
    </div>`;
  }

  private renderGroup(group: Group) {
    const info = infoOf(this.options!.permissions, group.id);
    const chosen = this.choice[group.id];
    const isChoice = info.kind === "entities";
    const wide = group.asks.some((a) => "network" in a.allowed_by || "permission" in a.allowed_by) && !!info.kind;
    const some = this.chosenText(group.id);
    return html`<div class="perm">
      <div>
        <h3>${info.name}</h3>
        <p class="hint">${info.what}</p>
        ${group.asks.map(
          (a) => html`<div style="margin-top:4px">
            ${a.opens}${a.what && a.what !== a.opens ? html` <span class="hint">${a.what}</span>` : nothing}
            ${renderPlaces(a.places, (place) => void this.show(place))}
          </div>`,
        )}
        ${info.warns ? html`<div class="note">${info.warns}</div>` : nothing}
        ${renderAiAbout(this.ai, group.id, group.asks.flatMap((a) => a.places ?? []), (p) => void this.show(p))}
        ${chosen === "chosen" || chosen === "allow"
          ? html`<p style="margin-top:6px"><span class="pill ${wide && chosen === "allow" ? "wild" : "list"}">${some}</span></p>`
          : nothing}
      </div>
      <div class="act">
        ${mark("guessed")}
        <button class="small" @click=${() => this.askSomebody(`want:${group.asks[0].name}`)}>Copy for an AI</button>
        ${this.review!.early ? nothing : html`<span class="seg" role="group" aria-label=${info.name}>
          <button aria-pressed=${chosen === "deny" ? "true" : "false"} @click=${() => this.deny(group)}>Deny</button>
          ${isChoice || group.asks.some((a) => a.allowed_by.secret === "*")
            ? nothing
            : html`<button
                aria-pressed=${chosen === "allow" ? "true" : "false"}
                @click=${() => this.allow(group)}
              >
                ${wide ? "Allow all" : group.asks.length === 1 ? "Allow" : "Allow these"}
              </button>`}
          ${info.kind
            ? html`<button aria-pressed=${chosen === "chosen" ? "true" : "false"} @click=${() => this.choose(group)}>
                Choose…
              </button>`
            : nothing}
        </span>`}
      </div>
    </div>`;
  }

  /** What it would have of this, as it is now. */
  private chosenText(id: string): string {
    const d = this.draft;
    if (id === "see" || id === "control") {
      const s = d[id];
      const sides = [s.ha === "all" ? "all of Home Assistant's" : "", s.ext === "all" ? "all of other extensions'" : ""];
      const rules = s.rules.map(([how, by, text]) => itemText({ text, by, never: how === "deny" }));
      return [...sides, ...rules].filter(Boolean).join(", ") || "only its own";
    }
    if (id === "internet" || id === "lan") {
      return d.network[id] === "all" ? "Everything" : d.network.hosts.join(", ") || "nothing";
    }
    if (d.permissions.includes(id)) return "Allowed";
    const shares: Record<string, string[]> = {
      scripts: d.shares.starts,
      mqtt: d.shares.topics,
      native: d.shares.native,
      loads: d.shares.loads,
      secrets: [...d.shares.secrets, ...d.shares.storage],
      others: d.shares.integrations,
      unreviewed: [...d.shares.actions, ...d.shares.calls],
      files: d.shares.files.map((f) => `${f.path} (${f.write ? "change" : "read"})`),
      devices: d.devices.map((n) => this.options!.devices[n] ?? n),
    };
    return shares[id]?.join(", ") || "nothing";
  }

  private set(id: string, how: "allow" | "deny" | "chosen") {
    this.choice = { ...this.choice, [id]: how };
  }

  private deny(group: Group) {
    this.draft = asBefore(this.draft, draftOf(this.repo!.access), group);
    this.set(group.id, "deny");
  }

  private async allow(group: Group) {
    const info = infoOf(this.options!.permissions, group.id);
    // These take somebody to say that they mean it.
    if (info.group === "all" && !info.kind) return this.choose(group);
    this.draft = withThese(this.draft, group.asks);
    this.set(group.id, "allow");
  }

  private async choose(group: Group) {
    const info = infoOf(this.options!.permissions, group.id);
    const choices = ["entities", "names"].includes(info.kind) ? await api.choices().catch(() => undefined) : undefined;
    // It begins with what its code points to.
    const start = withThese(this.draft, group.asks.filter((a) => !Object.values(a.allowed_by).includes("*")));
    const access = await this.editor.open({
      info,
      who: this.repo!.name,
      own: [],
      access: this.choice[group.id] === "chosen" ? this.draft : start,
      options: this.options!,
      choices,
    });
    if (!access) return;
    this.draft = draftOf(access);
    this.set(group.id, this.chosenText(group.id) === "nothing" || this.chosenText(group.id) === "only its own" ? "deny" : "chosen");
  }

  private renderFlags(review: Review) {
    const fresh = review.changed?.flags ?? [];
    const flags = review.changed ? fresh : review.flags;
    const old = review.changed ? review.flags.length : 0;
    if (!flags.length && !old) return nothing;
    return html`<section class="card group">
      <header><h2>What stands out in its code</h2></header>
      <p class="hint" style="margin:0 0 6px">
        ${review.changed
          ? flags.length
            ? "This is new in this version."
            : "Nothing new stands out in this version."
          : "This is about what no permission can hold. Most of it can be harmless."}
      </p>
      <psm-flags .flags=${flags} .fresh=${!!review.changed}></psm-flags>
    </section>`;
  }

  private renderWhatElse(review: Review) {
    const changed = review.changed;
    const files = review.changed_files;
    const packages = review.packages;
    const problems = packages.filter((p) => p.problem);
    const list = changed
      ? [
          ...changed.packages.map((p) =>
            !p.from ? `New Python package ${p.name} ${p.to ?? ""}` : !p.to ? `No longer needs ${p.name}` : `Python package ${p.name} ${p.from} is now ${p.to}`,
          ),
          ...changed.gone.map((g) => `No longer: ${g}`),
        ]
      : [];
    return html`
      ${list.length || files.length
        ? html`<section class="card">
            <h2 style="font-size:16px">What else changed</h2>
            <ul style="margin:6px 0 0; padding-left:20px">${list.map((t) => html`<li>${t}</li>`)}</ul>
            ${files.length
              ? html`<details style="margin-top:8px">
                  <summary>${files.length === 1 ? "1 file" : `${files.length} files`} changed</summary>
                  ${files.map((f) => html`<div class="mono hint">${f.how} ${f.path}</div>`)}
                </details>`
              : nothing}
          </section>`
        : nothing}
      ${!changed && packages.length
        ? html`<details class="card">
            <summary><b>Python packages that come along: ${packages.length}</b></summary>
            ${packages.map(
              (p) => html`<div class="part">
                ${p.name} ${p.version ?? "(any version)"}
                <span class="hint">
                  ${p.there ? "Home Assistant has it already;" : ""}
                  ${p.by?.length ? `for ${p.by.join(", ")};` : ""} ${p.uploaded ? `uploaded ${new Date(p.uploaded).toLocaleDateString()}` : ""} ${p.problem ?? ""}
                </span>
              </div>`,
            )}
          </details>`
        : nothing}
      ${problems.length
        ? html`<div class="banner warn">
            ${problems.map((p) => p.name).join(", ")} could not be read, so there may be more to it.
          </div>`
        : nothing}
      ${review.unclear.length || review.programs.length
        ? html`<details class="card">
            <summary><b>Also worth knowing: ${review.unclear.length + review.programs.length}</b></summary>
            ${review.programs.map((p) => html`<div class="part">Starts the program <code>${p.name}</code>
              <div class="hint mono">${p.places.join(", ")}</div></div>`)}
            ${review.unclear.map((u) => html`<div class="part">It ${u.name}
              <div class="hint mono">${u.places.join(", ")}</div></div>`)}
          </details>`
        : nothing}
    `;
  }

  private renderRights(review: Review) {
    if (!review.rights.length) return nothing;
    return html`<section class="card group">
      <header><h2>What it declares</h2></header>
      ${review.rights.map(
        (r) => html`<div class="perm"><div>${r.name}</div><div class="act">${mark("declared")}</div></div>`,
      )}
    </section>`;
  }

  private async install(repo: Repo) {
    this.busy = repo.id;
    this.error = "";
    try {
      const access: Access | undefined = this.held ? this.draft : undefined;
      if (this.inside && repo.isolated) await api.repos.patch(repo.id, { isolated: false });
      const result = await api.repos.install(repo.id, this.ref, access);
      this.go({ page: "extension", id: repo.id, notice: installed(repo, result) }, true);
    } catch (err) {
      this.error = said(err);
      if (err instanceof ApiError && err.code === "AsksForMore") {
        // It has moved on since it was read.
        this.review = undefined;
        this.choice = {};
        await this.begin();
      }
    } finally {
      this.busy = "";
    }
  }
}

/** This permission as it was before, for what an update wants is no reason to take anything away. */
function asBefore(draft: Draft, before: Draft, group: Group): Draft {
  const d = draftOf(draft);
  const { id, asks } = group;
  const back = (now: string[], then: string[], ours: (name: string) => boolean) => [
    ...now.filter((n) => !ours(n)),
    ...then.filter(ours),
  ];
  d.permissions = back(d.permissions, before.permissions, (p) => p === id);
  if (id === "see" || id === "control") d[id] = structuredClone(before[id]);
  if (id === "devices") d.devices = [...before.devices];
  if (id === "internet" || id === "lan") {
    const hosts = asks.map((a) => a.allowed_by.host);
    d.network[id] = before.network[id];
    d.network.hosts = back(d.network.hosts, before.network.hosts, (h) => hosts.includes(h));
  }
  if (id === "files") d.shares.files = structuredClone(before.shares.files);
  for (const { allowed_by: by } of asks) {
    for (const [one, kind] of Object.entries(ONE) as [keyof typeof ONE, (typeof ONE)[keyof typeof ONE]][]) {
      if (by[one]) d.shares[kind] = [...before.shares[kind]];
    }
  }
  return d;
}

declare global {
  interface HTMLElementTagNameMap {
    "psm-review-view": ReviewView;
  }
}
