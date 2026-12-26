import { LitElement, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { live } from "lit/directives/live.js";
import type { Access, AccessOptions, Finding, NamedShare, Reach, Review, Shares } from "../api";
import { base, tokens } from "../styles";

const REACH: [Reach, string][] = [
  ["all", "everything"],
  ["listed", "only what is listed"],
  ["none", "nothing"],
];

const NOTHING: Shares = {
  files: [],
  secrets: [],
  storage: [],
  integrations: [],
  calls: [],
  actions: [],
  own_folder: false,
};

type Draft = Access & { shares: Shares };

const OPEN: Draft = {
  permissions: [],
  devices: [],
  network: { internet: "all", lan: "all", hosts: [] },
  shares: NOTHING,
};

/** The shares that are lists of names: what they are called, and what that opens. */
const NAMED: [NamedShare, string, string][] = [
  ["secrets", "Secrets, by their names in secrets.yaml", "wifi_password"],
  ["storage", "What others have stored, by the name of the file in .storage", "core.area_registry"],
  ["integrations", "Other integrations: their settings and what they keep, passwords included", "mqtt"],
  ["actions", "Actions that not every integration may call", "camera.snapshot"],
  [
    "calls",
    "Functions of Home Assistant that nobody has reviewed yet. They run with its own rights",
    "homeassistant.core:StateMachine.something_new",
  ],
];

function age(iso: string | null): string {
  if (!iso) return "age unknown";
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000);
  if (days < 1) return "uploaded today";
  if (days < 60) return days === 1 ? "uploaded yesterday" : `${days} days old`;
  return days < 730 ? `${Math.round(days / 30.4)} months old` : `${Math.floor(days / 365)} years old`;
}

/** What a release was found to do. Only for reading, and with `wants` also what it would need
 * to be allowed, for where that is not asked. */
export function renderFindings(review: Review, wants = false) {
  const list = (title: string, some: Finding[], text = (f: Finding) => f.name) =>
    some.length
      ? html`<dt>${title}</dt>
          <dd>
            ${some.map(
              (f) => html`<div title=${f.places.join("\n")}>
                ${text(f)} <span class="hint">${f.places[0] ?? ""}</span>
              </div>`,
            )}
          </dd>`
      : nothing;
  const network: Record<string, string> = {
    web: "talks to web servers",
    other: "opens connections of its own",
    lan: "looks around in the home network",
    given: "an address that you enter",
    listens: "waits for connections from others",
  };
  const nothingFound = !(
    review.changes.length +
    review.files.length +
    review.integrations.length +
    review.hosts.length +
    review.inside.length +
    review.network.length +
    review.programs.length +
    review.unclear.length +
    review.uses.length +
    review.rights.length +
    review.packages.length +
    review.permissions.length +
    review.devices.length
  );
  return html`
    <dl>
      ${list(review.exact ? "May" : "Rights", review.rights)}
      ${wants
        ? list("Opens", [...review.permissions, ...review.devices], (f) => f.opens ?? f.name)
        : nothing}
      ${list("Works only inside Home Assistant", review.inside)}
      ${list("Changes", review.changes)} ${list("Opens files", review.files)}
      ${list("Goes for what is of", review.integrations)} ${list("Contacts", review.hosts)}
      ${list("Network", review.network, (f) => network[f.name] ?? f.name)}
      ${list("Runs programs", review.programs, (f) => (f.name === "?" ? "one named elsewhere" : f.name))}
      ${list("Uses Home Assistant's", review.uses)}
      ${list("Could not be followed", review.unclear, (f) => `it ${f.name}`)}
      ${review.packages.length
        ? html`<dt>Brings along</dt>
            <dd>
              ${review.packages.map(
                (p) => html`<div>
                  ${p.name} ${p.version ?? ""}
                  <span class="hint">
                    ${p.problem ?? age(p.uploaded)}${p.pinned ? "" : ", version not pinned"}
                  </span>
                </div>`,
              )}
            </dd>`
        : nothing}
    </dl>
    ${nothingFound ? html`<p class="hint" style="margin:0">Nothing worth mentioning.</p>` : nothing}
  `;
}

/** What an integration may do in its process: what the code wants, and what it gets. */
@customElement("psm-access")
export class AccessEditor extends LitElement {
  static styles = [tokens, base];

  @property({ attribute: false }) options!: AccessOptions;
  @property({ attribute: false }) review?: Review;
  @property({ attribute: false }) access?: Access | null;
  /** On the button. */
  @property() action = "Save";
  @property({ type: Boolean }) busy = false;

  @state() private draft: Draft = OPEN;
  @state() private more = false;

  willUpdate(changed: Map<string, unknown>) {
    // The list is loaded again after everything, also after an error, and what somebody has
    // entered stays unless there is something else now.
    const before = changed.get("access");
    const other = changed.has("access") && JSON.stringify(before) !== JSON.stringify(this.access);
    if (other || (changed.has("review") && !this.access)) {
      const from = this.access ?? this.review?.suggested ?? OPEN;
      this.draft = {
        permissions: [...(from.permissions ?? [])],
        devices: [...(from.devices ?? [])],
        network: { ...OPEN.network, ...from.network },
        shares: { ...NOTHING, ...from.shares },
      };
    }
  }

  render() {
    const { network } = this.draft;
    const listed = network.internet === "listed" || network.lan === "listed";
    return html`
      ${this.renderGroup("permissions", "Beyond Home Assistant's ordinary functions")}
      ${this.renderGroup("devices", "Devices on this machine")}
      ${this.renderShares()}
      <button type="button" class="small" @click=${() => (this.more = !this.more)}>
        ${this.more ? "Show less" : "Show everything that can be allowed"}
      </button>

      <h4>Network</h4>
      <div class="grid2">
        ${this.renderReach("internet", "On the internet it may reach")}
        ${this.renderReach("lan", "In the home network it may reach")}
      </div>
      ${listed
        ? html`<label>
            <span>
              Hosts and address ranges, one per line: api.example.com, *.example.com, 192.168.1.0/24
            </span>
            <textarea
              rows="4"
              spellcheck="false"
              .value=${network.hosts.join("\n")}
              @change=${(e: Event) => this.setHosts((e.target as HTMLTextAreaElement).value)}
            ></textarea>
          </label>`
        : nothing}
      <div class="actions">
        <button class="primary" ?disabled=${this.busy} @click=${this.done}>${this.action}</button>
        <slot></slot>
      </div>
    `;
  }

  private renderGroup(kind: "permissions" | "devices", title: string) {
    const wanted = new Map((this.review?.[kind] ?? []).map((f) => [f.name, f.places]));
    const names = Object.keys(this.options[kind]).filter(
      (n) => this.more || wanted.has(n) || this.draft[kind].includes(n),
    );
    if (!names.length) return nothing;
    return html`
      <h4>${title}</h4>
      ${names.map(
        (name) => html`<label class="inline" title=${(wanted.get(name) ?? []).join("\n")}>
          <input
            type="checkbox"
            .checked=${live(this.draft[kind].includes(name))}
            @change=${(e: Event) => this.set(kind, name, (e.target as HTMLInputElement).checked)}
          />
          <span style="margin:0">
            ${this.options[kind][name]}
            ${wanted.has(name)
              ? html`<span class="pill warn">wanted</span>
                  <span class="hint">${wanted.get(name)?.[0] ?? ""}</span>`
              : nothing}
          </span>
        </label>`,
      )}
    `;
  }

  /** Open it where these are, for somebody who has come for one of them. */
  showShares() {
    this.more = true;
    void this.updateComplete.then(() =>
      this.renderRoot.querySelector("#shares")?.scrollIntoView({ block: "center" }),
    );
  }

  private renderShares() {
    const { shares } = this.draft;
    const some =
      shares.files.length ||
      shares.own_folder ||
      this.wantsSecrets ||
      NAMED.some(([k]) => shares[k].length);
    if (!this.more && !some) return nothing;
    return html`
      <h4 id="shares">Some of what is kept from it</h4>
      ${this.more || shares.own_folder
        ? html`<label class="inline" style="align-items:flex-start">
            <input
              type="checkbox"
              .checked=${live(shares.own_folder)}
              @change=${(e: Event) =>
                this.share({ own_folder: (e.target as HTMLInputElement).checked })}
            />
            <span style="margin:0">
              A folder of its own, in place of the configuration folder that everybody shares
              <span class="hint" style="display:block">
                Files that are named after it move there, and back if this is switched off. Of the
                rest it sees what is listed here.
              </span>
            </span>
          </label>`
        : nothing}
      ${this.more || shares.files.length ? this.renderFiles() : nothing}
      ${NAMED.map(([kind, title, example]) =>
        this.more || shares[kind].length || (kind === "secrets" && this.wantsSecrets)
          ? this.renderNames(kind, title, example)
          : nothing,
      )}
    `;
  }

  private get wantsSecrets(): boolean {
    return !!this.review?.files.some((f) => f.name === "secrets.yaml");
  }

  private renderFiles() {
    const { files } = this.draft.shares;
    const change = (at: number, to: Partial<Shares["files"][number]>) =>
      this.share({ files: files.map((f, i) => (i === at ? { ...f, ...to } : f)) });
    return html`
      <label style="margin-bottom:4px"><span>Files and folders</span></label>
      ${files.map(
        (file, at) => html`<div class="row" style="margin-bottom:6px">
          <input
            class="grow mono"
            aria-label="File or folder"
            .value=${live(file.path)}
            @change=${(e: Event) => change(at, { path: (e.target as HTMLInputElement).value })}
          />
          <label class="inline" style="margin:0">
            <input
              type="checkbox"
              .checked=${live(file.write)}
              @change=${(e: Event) => change(at, { write: (e.target as HTMLInputElement).checked })}
            />
            may change it
          </label>
          <button
            type="button"
            class="cross"
            aria-label="Remove ${file.path}"
            @click=${() => this.share({ files: files.filter((_, i) => i !== at) })}
          >
            ×
          </button>
        </div>`,
      )}
      <input
        style="margin-bottom:12px"
        class="mono"
        aria-label="Another file or folder"
        placeholder="Add one, such as www/pictures or /media/letters"
        @change=${(e: Event) => {
          const field = e.target as HTMLInputElement;
          const path = field.value.trim();
          field.value = "";
          if (path) this.share({ files: [...files, { path, write: false }] });
        }}
      />
    `;
  }

  private renderNames(kind: NamedShare, title: string, example: string) {
    const chosen = this.draft.shares[kind];
    const known = (this.options.names?.[kind] ?? []).filter((n) => !chosen.includes(n));
    return html`
      <label style="margin-bottom:4px">
        <span>
          ${title}
          ${kind === "secrets" && this.wantsSecrets
            ? html`<span class="pill warn">wanted</span> Which ones, it does not say.`
            : nothing}
        </span>
      </label>
      <div class="chips">${chosen.map(
        (name) => html`<span class="chip">
          ${name}
          <button
            type="button"
            class="cross"
            aria-label="Remove ${name}"
            @click=${() => this.share({ [kind]: chosen.filter((n) => n !== name) })}
          >
            ×
          </button>
        </span>`,
      )}</div>
      <input
        style="margin-bottom:12px"
        list="known-${kind}"
        aria-label=${title}
        placeholder="Add one, such as ${example}"
        @change=${(e: Event) => {
          const field = e.target as HTMLInputElement;
          const names = field.value.split(",").map((n) => n.trim()).filter(Boolean);
          field.value = "";
          this.share({ [kind]: [...new Set([...chosen, ...names])] });
        }}
      />
      <datalist id="known-${kind}">${known.map((n) => html`<option value=${n}></option>`)}</datalist>
    `;
  }

  private share(some: Partial<Shares>) {
    this.draft = { ...this.draft, shares: { ...this.draft.shares, ...some } };
  }

  private renderReach(side: "internet" | "lan", title: string) {
    return html`<label>
      <span>${title}</span>
      <select
        @change=${(e: Event) => {
          const value = (e.target as HTMLSelectElement).value as Reach;
          this.draft = { ...this.draft, network: { ...this.draft.network, [side]: value } };
        }}
      >
        ${REACH.map(
          ([value, text]) => html`<option value=${value} ?selected=${this.draft.network[side] === value}>
            ${text}
          </option>`,
        )}
      </select>
    </label>`;
  }

  private set(kind: "permissions" | "devices", name: string, on: boolean) {
    const rest = this.draft[kind].filter((n) => n !== name);
    this.draft = { ...this.draft, [kind]: on ? [...rest, name] : rest };
  }

  private setHosts(text: string) {
    const hosts = text.split(/[\s,]+/).filter(Boolean);
    this.draft = { ...this.draft, network: { ...this.draft.network, hosts } };
  }

  private done() {
    this.dispatchEvent(new CustomEvent("access", { detail: this.draft }));
  }
}
