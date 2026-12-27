import { LitElement, css, html, nothing } from "lit";
import { customElement, query, state } from "lit/decorators.js";
import { live } from "lit/directives/live.js";
import type {
  Access,
  AccessOptions,
  Choices,
  NamedShare,
  PermissionInfo,
  Rule,
  RuleBy,
  Scope,
  Side,
} from "../api";
import { type Draft, draftOf, isWide, reached } from "../permissions";
import { base, permission, tokens } from "../styles";

const SIDES: [Side, string][] = [
  ["none", "None"],
  ["list", "Chosen"],
  ["all", "Everything"],
];
const BY: [RuleBy, string][] = [
  ["entity", "entity"],
  ["area", "area"],
  ["label", "label"],
  ["type", "kind"],
];
/** The lists behind a permission: what is in them, and an example. */
const LISTS: Record<string, [NamedShare, string, string][]> = {
  scripts: [["starts", "Only these scripts, scenes, automations and events", "script.good_night or event:doorbell"]],
  secrets: [
    ["secrets", "Secrets, by their names in secrets.yaml", "wifi_password"],
    ["storage", "What others have stored, by its name in .storage", "core.area_registry"],
  ],
  others: [["integrations", "All of these extensions and integrations", "mqtt"]],
  unreviewed: [
    ["actions", "Actions", "camera.snapshot"],
    ["calls", "Functions", "homeassistant.core:StateMachine.something_new"],
  ],
  mqtt: [["topics", "Only these topics, with + and # as MQTT has them", "beeper/#"]],
  native: [["native", "Packages, or “its own files” for those of the extension, or “in memory”", "numpy"]],
  loads: [["loads", "What stored data may call, by its place in Python", "statistics.NormalDist"]],
};
const ALL: Record<string, string> = {
  scripts: "All scripts, scenes and automations, also those that you add later",
  secrets: "All of them, also those that you add later",
  mqtt: "All topics",
  internet: "The whole internet",
  lan: "All of your home network",
};
const TAKES_NO_ORDERS = /\.(bin|bmp|csv|db|flac|gif|gz|ico|jpe?g|log|mkv|mp[34]|ogg|pdf|pem|png|sqlite|tsv|txt|wav|webp|zip)$/i;

/** Changing one permission of one extension. Answers with the access record, or with nothing. */
@customElement("psm-access-dialog")
export class AccessDialog extends LitElement {
  static styles = [
    tokens,
    base,
    permission,
    css`
      .ents {
        max-height: 210px;
        overflow: auto;
        margin-top: 8px;
        border: 1px solid var(--psm-line);
        border-radius: 8px;
      }
      .ents > div {
        display: flex;
        gap: 10px;
        align-items: center;
        padding: 4px 10px;
        font-size: 13px;
      }
      .ents > div.off {
        opacity: 0.55;
      }
      .who {
        display: flex;
        flex-wrap: wrap;
        gap: 8px 16px;
        align-items: center;
        justify-content: space-between;
      }
    `,
  ];

  @state() private info?: PermissionInfo;
  @state() private who = "";
  @state() private draft: Draft = draftOf(null);
  @state() private by: RuleBy = "area";
  @state() private search = "";
  @state() private sure = false;
  @state() private wrong = "";
  @query("dialog") private dialog!: HTMLDialogElement;

  private options!: AccessOptions;
  private choices?: Choices;
  private own: string[] = [];
  private answer?: (access: Access | null) => void;

  open(about: {
    info: PermissionInfo;
    who: string;
    own: string[];
    access: Access | null;
    options: AccessOptions;
    choices?: Choices;
  }): Promise<Access | null> {
    this.info = about.info;
    this.who = about.who;
    this.own = about.own;
    this.options = about.options;
    this.choices = about.choices;
    this.draft = draftOf(about.access);
    this.search = this.wrong = "";
    this.sure = false;
    this.dialog.showModal();
    return new Promise((resolve) => (this.answer = resolve));
  }

  private finish(access: Access | null) {
    this.dialog.close();
    this.answer?.(access);
    this.answer = undefined;
  }

  private get strong() {
    return this.info?.group === "all";
  }

  render() {
    const info = this.info;
    return html`<dialog
      aria-label=${info ? `${info.name}: ${this.who}` : "Permission"}
      @cancel=${(e: Event) => {
        e.preventDefault();
        this.finish(null);
      }}
    >
      ${info
        ? html`<div class="in">
            <div class="body">
              <h2>${info.name}: ${this.who}</h2>
              <p class="hint" style="margin:0 0 10px">
                ${info.what}.
                ${info.id === "see"
                  ? "What it may not see does not exist for it: no name, no history and no error."
                  : info.id === "control"
                    ? "What it may control it can also see."
                    : ""}
              </p>
              ${info.warns
                ? this.strong
                  ? html`<div class="danger-box"><p>${info.warns}</p></div>`
                  : html`<div class="note">${info.warns}</div>`
                : nothing}
              ${this.renderChoice(info)}
              ${this.strong
                ? html`<label class="inline" style="margin:14px 0 0">
                    <input
                      type="checkbox"
                      .checked=${live(this.sure)}
                      @change=${(e: Event) => (this.sure = (e.target as HTMLInputElement).checked)}
                    />
                    I trust this extension as much as Home Assistant itself
                  </label>`
                : nothing}
              ${this.wrong ? html`<div class="banner bad" style="margin:12px 0 0">${this.wrong}</div>` : nothing}
            </div>
            <footer>
              <button class="danger" @click=${() => this.save(false)}>Allow none of it</button>
              <span class="grow"></span>
              <button @click=${() => this.finish(null)}>Cancel</button>
              <button class="primary" ?disabled=${this.strong && !this.sure} @click=${() => this.save(true)}>
                ${info.kind ? "Save" : "Allow"}
              </button>
            </footer>
          </div>`
        : nothing}
    </dialog>`;
  }

  private renderChoice(info: PermissionInfo) {
    switch (info.kind) {
      case "entities":
        return this.renderScope(info.id as "see" | "control");
      case "hosts":
        return this.renderHosts(info.id as "internet" | "lan");
      case "files":
        return this.renderFiles();
      case "devices":
        return html`<div class="checks" style="margin-top:12px">
          ${Object.entries(this.options.devices).map(([id, name]) =>
            this.check(name, this.draft.devices.includes(id), (on) => {
              this.draft.devices = toggled(this.draft.devices, id, on);
            }),
          )}
        </div>`;
      case "names":
      case "topics":
        return this.renderLists(info.id);
      default:
        return nothing;
    }
  }

  private check(name: unknown, on: boolean, change: (on: boolean) => void) {
    return html`<label>
      <input
        type="checkbox"
        .checked=${live(on)}
        @change=${(e: Event) => {
          change((e.target as HTMLInputElement).checked);
          this.requestUpdate();
        }}
      />
      <span>${name}</span>
    </label>`;
  }

  // --- everything, or a list of names -----------------------------------------------------

  private renderLists(id: string) {
    const isAll = this.draft.permissions.includes(id);
    const lists = LISTS[id].map(([kind, title, example]) =>
      this.renderList(title, this.draft.shares[kind], example, this.known(kind), (names) => {
        this.draft.shares = { ...this.draft.shares, [kind]: names };
      }),
    );
    if (!ALL[id]) return lists;
    return html`<fieldset style="border:0; padding:0; margin:12px 0 0">
      <label class="inline">
        <input type="radio" name="all" .checked=${live(!isAll)} @change=${() => this.setAll(id, false)} />
        Only what is listed
      </label>
      ${isAll ? nothing : lists}
      <label class="inline">
        <input type="radio" name="all" .checked=${live(isAll)} @change=${() => this.setAll(id, true)} />
        ${ALL[id]}
      </label>
    </fieldset>`;
  }

  private setAll(id: string, all: boolean) {
    this.draft.permissions = toggled(this.draft.permissions, id, all);
    this.requestUpdate();
  }

  private known(kind: NamedShare): string[] {
    if (kind === "starts") {
      return (this.choices?.entities ?? [])
        .filter((e) => ["script", "scene", "automation"].includes(e.type))
        .map((e) => e.id);
    }
    if (kind === "integrations") {
      const custom = this.choices?.extensions.map((e) => e.id) ?? [];
      return [...new Set([...custom, ...(this.options.names.integrations ?? [])])];
    }
    return this.options.names[kind] ?? [];
  }

  private renderList(
    title: string,
    names: string[],
    example: string,
    known: string[],
    change: (names: string[]) => void,
  ) {
    const id = `known-${title.length}-${example.length}`;
    const add = (event: Event) => {
      event.preventDefault();
      const input = (event.currentTarget as HTMLFormElement).elements.namedItem("name") as HTMLInputElement;
      const added = input.value.split(",").map((n) => n.trim()).filter(Boolean);
      change([...new Set([...names, ...added])]);
      input.value = "";
      this.requestUpdate();
    };
    return html`<div style="margin:12px 0">
      <h3 style="font-size:13px; margin-bottom:6px">${title}</h3>
      <div class="chips">
        ${names.map(
          (name) => html`<span class="chip">${name}
            <button class="cross" aria-label="Remove ${name}" @click=${() => {
              change(names.filter((n) => n !== name));
              this.requestUpdate();
            }}>×</button></span>`,
        )}
      </div>
      <form class="row" @submit=${add}>
        <input class="grow" name="name" list=${id} autocomplete="off" aria-label="Add to: ${title}" placeholder="for example ${example}" />
        <datalist id=${id}>${known.filter((n) => !names.includes(n)).map((n) => html`<option value=${n}></option>`)}</datalist>
        <button type="submit">Add</button>
      </form>
    </div>`;
  }

  // --- the network ------------------------------------------------------------------------

  private renderHosts(side: "internet" | "lan") {
    const network = this.draft.network;
    const now = network[side];
    const pick = (to: "all" | "listed" | "none") => {
      this.draft.network = { ...network, [side]: to };
      this.requestUpdate();
    };
    return html`<fieldset style="border:0; padding:0; margin:12px 0 0">
      <label class="inline">
        <input type="radio" name="all" .checked=${live(now !== "all")} @change=${() => pick("listed")} />
        Only these addresses
      </label>
      ${now === "all"
        ? nothing
        : this.renderList(
            "Names and addresses. This list is for the internet and for your home network",
            network.hosts,
            side === "internet" ? "api.vendor.test or *.vendor.test" : "192.0.2.10 or nas.local",
            [],
            (hosts) => {
              this.draft.network = { ...this.draft.network, hosts, [side]: "listed" };
            },
          )}
      <label class="inline">
        <input type="radio" name="all" .checked=${live(now === "all")} @change=${() => pick("all")} />
        ${ALL[side]}
      </label>
    </fieldset>`;
  }

  // --- files ------------------------------------------------------------------------------

  private renderFiles() {
    const files = this.draft.shares.files;
    const change = (next: typeof files) => {
      this.draft.shares = { ...this.draft.shares, files: next };
      this.requestUpdate();
    };
    const add = (event: SubmitEvent) => {
      event.preventDefault();
      const form = event.currentTarget as HTMLFormElement;
      const data = new FormData(form);
      const path = String(data.get("path") ?? "").trim();
      if (!path) return;
      change([...files.filter((f) => f.path !== path), { path, write: data.get("write") === "on" }]);
      form.reset();
    };
    return html`
      <p class="hint" style="margin:12px 0 6px">
        It has a folder of its own for its files, always. This is about yours: from the folder of the
        configuration, such as <code>letters</code>, or whole, such as <code>/media/clips</code>.
      </p>
      ${files.map(
        (f) => html`<div class="row part" style="padding:8px 0">
          <code class="grow">${f.path}</code>
          <select
            style="width:auto"
            aria-label="What it may do with ${f.path}"
            @change=${(e: Event) =>
              change(files.map((o) => (o === f ? { ...f, write: (e.target as HTMLSelectElement).value === "w" } : o)))}
          >
            <option value="r" ?selected=${!f.write}>read</option>
            <option value="w" ?selected=${f.write}>read and change</option>
          </select>
          <button class="small" @click=${() => change(files.filter((o) => o !== f))}>Remove</button>
          ${f.write && !f.path.startsWith("/media") && !f.path.startsWith("/share") && !TAKES_NO_ORDERS.test(f.path)
            ? html`<div class="note" style="flex:1 0 100%; margin:0">
                Home Assistant or an add-on may do what is in there. Whoever can change it
                <b>can do anything that Home Assistant can</b>.
              </div>`
            : nothing}
        </div>`,
      )}
      <form class="row part" @submit=${add}>
        <input class="grow" name="path" aria-label="Path" placeholder="letters or /media/clips" autocomplete="off" />
        <label class="inline" style="margin:0"><input type="checkbox" name="write" /> to change as well</label>
        <button type="submit">Add</button>
      </form>
    `;
  }

  // --- entities ---------------------------------------------------------------------------

  private renderScope(does: "see" | "control") {
    const scope = this.draft[does];
    const choices = this.choices;
    if (!choices) return html`<div class="banner warn">Home Assistant did not say which entities there are.</div>`;
    const wide = isWide(scope);
    const got = reached(choices, scope, this.own);
    const others = choices.entities.filter((e) => !e.whose || !this.own.includes(e.whose));
    const count = others.filter((e) => got.has(e.id)).length;
    const needle = this.search.toLowerCase();
    const shown = others
      .filter((e) => !needle || `${e.id} ${e.name ?? ""}`.toLowerCase().includes(needle))
      .sort((a, b) => Number(got.has(b.id)) - Number(got.has(a.id)))
      .slice(0, 200);
    return html`
      <div class="part who" style="border:0">
        <div><b>Its own</b><div class="hint">What it brings along itself</div></div>
        <span class="pill ok">Always</span>
      </div>
      <div class="part who">
        <div>
          <b>Home Assistant's</b>
          <div class="hint">From built-in integrations, and your helpers</div>
        </div>
        ${this.sides(does, "ha")}
      </div>
      <div class="part">
        <div class="who">
          <div>
            <b>Other extensions'</b>
            <div class="hint">From everything else that was installed</div>
          </div>
          ${this.sides(does, "ext")}
        </div>
        ${scope.ext === "list" ? this.renderExtensions(does, scope, choices) : nothing}
      </div>
      ${wide
        ? html`<div class="part">
            “Everything” includes entities that you add later. These kinds stay out unless you tick
            them:
            <div class="checks">
              ${Object.entries(this.options.kinds).map(([kind, name]) =>
                this.check(name, scope.sens.includes(kind), (on) =>
                  this.setScope(does, { sens: toggled(scope.sens, kind, on) }),
                ),
              )}
            </div>
          </div>`
        : nothing}
      <div class="part">
        <b>${wide ? "Exceptions and additions" : "By area, label, kind or entity"}</b>
        <div class="chips" style="margin:8px 0">
          ${scope.rules
            .filter((r) => r[1] !== "integration")
            .map(
              (rule) => html`<span class="chip" style=${rule[0] === "deny" ? "border-color:var(--psm-bad)" : ""}>
                ${rule[0] === "deny" ? "never " : ""}${rule[1] === "entity" ? "" : `${rule[1] === "type" ? "kind" : rule[1]} `}${this.nameOf(rule)}
                <button class="cross" aria-label="Remove" @click=${() =>
                  this.setScope(does, { rules: scope.rules.filter((r) => r !== rule) })}>×</button>
              </span>`,
            )}
        </div>
        ${this.renderAddRule(does, scope, choices)}
        <p class="hint" style="margin:6px 0 0">
          These go for both sides, unless one is set to “None”. “Never” always wins, also over
          “Everything”. A group counts only if all that are in it do.
        </p>
      </div>
      <div class="part">
        <div class="row">
          <b class="grow">That comes to ${count} of ${others.length} entities, besides its own</b>
          <input
            type="search"
            style="width:200px"
            placeholder="Search"
            aria-label="Search entities"
            .value=${this.search}
            @input=${(e: Event) => (this.search = (e.target as HTMLInputElement).value)}
          />
        </div>
        <div class="ents" tabindex="0">
          ${shown.map(
            (e) => html`<div class=${got.has(e.id) ? "" : "off"}>
              <span class="pill ${got.has(e.id) ? "ok" : "plain"}">
                ${got.has(e.id) ? (does === "see" ? "sees" : "controls") : does === "see" ? "hidden" : "no"}
              </span>
              <code class="grow">${e.id}</code>
              <span class="hint">${e.name ?? ""}</span>
            </div>`,
          )}
        </div>
      </div>
    `;
  }

  private setScope(does: "see" | "control", some: Partial<Scope>) {
    this.draft = { ...this.draft, [does]: { ...this.draft[does], ...some } };
  }

  private sides(does: "see" | "control", side: "ha" | "ext") {
    const now = this.draft[does][side];
    return html`<span class="seg" role="group" aria-label=${side === "ha" ? "Home Assistant's" : "Other extensions'"}>
      ${SIDES.map(
        ([value, name]) => html`<button
          aria-pressed=${now === value ? "true" : "false"}
          @click=${() => {
            const scope = this.draft[does];
            const drop = side === "ext" && value === "none";
            this.setScope(does, {
              [side]: value,
              rules: drop ? scope.rules.filter((r) => r[1] !== "integration" || r[0] === "deny") : scope.rules,
            });
          }}
        >${name}</button>`,
      )}
    </span>`;
  }

  /** Each of the others that are installed, to be ticked one by one. */
  private renderExtensions(does: "see" | "control", scope: Scope, choices: Choices) {
    const count = (id: string) => choices.entities.filter((e) => e.whose === id).length;
    const others = choices.extensions.filter((x) => !this.own.includes(x.id) && x.id !== "psm_reloader");
    if (!others.length) return html`<p class="hint" style="margin:8px 0 0">There are no others.</p>`;
    return html`<div class="checks" style="margin-top:8px">
      ${others.map((x) => {
        const has = scope.rules.some((r) => r[0] === "allow" && r[1] === "integration" && r[2] === x.id);
        const n = count(x.id);
        return this.check(html`${x.name} <span class="hint">${n} ${n === 1 ? "entity" : "entities"}</span>`, has, (on) => {
          const rest = scope.rules.filter((r) => !(r[1] === "integration" && r[2] === x.id));
          this.setScope(does, { rules: on ? [...rest, ["allow", "integration", x.id]] : rest });
        });
      })}
    </div>`;
  }

  private nameOf([, by, value]: Rule): string {
    const list = by === "area" ? this.choices?.areas : by === "label" ? this.choices?.labels : undefined;
    return list?.find((one) => one.id === value)?.name ?? value;
  }

  private renderAddRule(does: "see" | "control", scope: Scope, choices: Choices) {
    const values: { id: string; name: string }[] =
      this.by === "area"
        ? choices.areas
        : this.by === "label"
          ? choices.labels
          : [...new Set(choices.entities.map((e) => (this.by === "entity" ? e.id : e.type)))]
              .sort()
              .map((id) => ({ id, name: id }));
    const add = (how: "allow" | "deny") => {
      const field = this.renderRoot.querySelector<HTMLInputElement | HTMLSelectElement>("#value")!;
      const typed = field.value.trim();
      const value = values.find((v) => v.id === typed || v.name === typed)?.id;
      if (!value) {
        this.wrong = typed ? `There is no ${typed}` : "Choose one first";
        return;
      }
      this.wrong = "";
      const rest = scope.rules.filter((r) => !(r[1] === this.by && r[2] === value));
      // An area has entities of both sides, so one of them has to be open for it.
      const opens = how === "allow" && this.by !== "entity" && scope.ha === "none" && scope.ext === "none";
      this.setScope(does, { rules: [...rest, [how, this.by, value]], ...(opens ? { ha: "list" as Side } : {}) });
      field.value = "";
    };
    return html`<div class="row">
      <select style="width:auto" aria-label="By" @change=${(e: Event) => (this.by = (e.target as HTMLSelectElement).value as RuleBy)}>
        ${BY.map(([id, name]) => html`<option value=${id} ?selected=${id === this.by}>${name}</option>`)}
      </select>
      <input id="value" class="grow" list="values" autocomplete="off" aria-label="Which" placeholder="Choose or type" />
      <datalist id="values">${values.map((v) => html`<option value=${v.name}></option>`)}</datalist>
      <button @click=${() => add("allow")}>Allow</button>
      <button @click=${() => add("deny")}>Never</button>
    </div>`;
  }

  // --- the end ----------------------------------------------------------------------------

  private save(allow: boolean) {
    const id = this.info!.id;
    const draft = this.draft;
    if (!allow) {
      draft.permissions = draft.permissions.filter((p) => p !== id);
      if (id === "see" || id === "control") draft[id] = { ha: "none", ext: "none", rules: [], sens: [] };
      if (id === "see") draft.shares.hears = [];
      if (id === "internet" || id === "lan") draft.network[id] = "none";
      if (id === "devices") draft.devices = [];
      if (id === "files") draft.shares.files = [];
      for (const [kind] of LISTS[id] ?? []) draft.shares[kind] = [];
    } else if (!this.info!.kind) {
      draft.permissions = toggled(draft.permissions, id, true);
    }
    this.finish(draft);
  }
}

function toggled(names: string[], name: string, on: boolean): string[] {
  const rest = names.filter((n) => n !== name);
  return on ? [...rest, name] : rest;
}

declare global {
  interface HTMLElementTagNameMap {
    "psm-access-dialog": AccessDialog;
  }
}
