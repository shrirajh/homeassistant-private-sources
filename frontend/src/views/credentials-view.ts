import { LitElement, css, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import { ApiError, api, type Credential, type Tier, type VaultStatus } from "../api";
import { base, tokens } from "../styles";
import { type Going, when } from "./acting";

type Only = "all" | "trouble" | "unused";

/** The database has it in UTC, and does not say so. */
const at = (stamp: string | null) => (stamp ? when(`${stamp.replace(" ", "T")}Z`) : "never");

@customElement("psm-credentials-view")
export class CredentialsView extends LitElement {
  static styles = [
    tokens,
    base,
    css`
      .list {
        padding: 0;
        overflow: hidden;
      }
      .tools {
        padding: 12px 20px;
        border-bottom: 1px solid var(--psm-line);
      }
      .tools input {
        max-width: 340px;
      }
      .one {
        border-bottom: 1px solid var(--psm-line);
      }
      .one:last-child {
        border-bottom: 0;
      }
      button.head {
        display: flex;
        flex-wrap: wrap;
        gap: 4px 12px;
        align-items: center;
        width: 100%;
        padding: 10px 20px;
        border: 0;
        border-radius: 0;
        text-align: left;
        font-size: 14px;
      }
      button.head:hover,
      .one.open > button.head {
        background: color-mix(in srgb, var(--psm-accent) 6%, transparent);
      }
      .arrow {
        color: var(--psm-muted);
        transition: transform 120ms ease;
      }
      .open .arrow {
        transform: rotate(90deg);
      }
      .more {
        padding: 4px 20px 16px 20px;
      }
      .key {
        display: flex;
        gap: 8px;
        align-items: center;
      }
      .key input {
        font-family: ui-monospace, "Cascadia Code", Consolas, monospace;
        font-size: 12px;
      }
      .key button {
        white-space: nowrap;
      }
      .fresh {
        margin: 6px 0 14px;
        padding: 10px 14px;
        border-left: 3px solid var(--psm-warn);
        background: color-mix(in srgb, var(--psm-warn) 10%, transparent);
        font-size: 13px;
      }
      ol {
        margin: 6px 0 0;
        padding-left: 20px;
      }
      a {
        color: var(--psm-accent);
      }
      dl {
        margin: 12px 0 0;
      }
    `,
  ];

  @property({ attribute: false }) status!: VaultStatus;

  @state() private items: Credential[] = [];
  @state() private busy = false;
  @state() private error = "";
  @state() private notice = "";
  @state() private adding = false;
  @state() private kind: "ssh" | "token" = "ssh";
  @state() private importing = false;
  @state() private copied = "";
  @state() private code = "";
  @state() private search = "";
  @state() private only: Only = "all";
  @state() private open = "";
  /** A key that was just made, so that its repository does not know it yet. */
  @state() private fresh = "";
  /** What was clicked and needs another word. */
  @state() private asking: "" | "rotate" | "rename" | "delete" = "";

  connectedCallback() {
    super.connectedCallback();
    void this.load();
  }

  async load() {
    try {
      this.items = await api.credentials.list();
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    }
  }

  render() {
    const trouble = this.items.filter((item) => this.trouble(item)).length;
    const unused = this.items.filter((item) => !item.repos.length).length;
    const facts = [
      `${this.items.length} here`,
      trouble ? `${trouble} with a problem` : "",
      unused ? `${unused} not used` : "",
    ];
    return html`
      ${this.error ? html`<div class="banner bad">${this.error}</div>` : nothing}
      ${this.notice ? html`<div class="banner ok">${this.notice}</div>` : nothing}

      <div class="card">
        <div class="row">
          <div class="grow">
            <h2>Credentials</h2>
            <p class="hint" style="margin:0">
              ${this.items.length
                ? facts.filter(Boolean).join(", ")
                : "One for each private repository, so that one that leaks opens nothing else."}
            </p>
          </div>
          ${this.items.some((item) => item.repos.length)
            ? html`<button ?disabled=${this.busy} @click=${() => this.check(this.items)}>Check all</button>`
            : nothing}
          <button class="primary" @click=${() => (this.adding = !this.adding)}>
            ${this.adding ? "Cancel" : "Add credential"}
          </button>
        </div>
      </div>

      ${this.renderRecovery()} ${this.adding ? this.renderForm() : nothing}
      ${this.items.length ? this.renderList(trouble, unused) : nothing}
    `;
  }

  /** The first thing that is wrong with it, for a word or two. */
  private trouble(item: Credential): string {
    if (item.lost) return "Cannot be read";
    if (item.repos.some((repo) => repo.last_error)) return "Last fetch failed";
    return "";
  }

  private locked(item: Credential): boolean {
    return item.tier === "protected" && !this.status.unlocked;
  }

  /** What it is for says more than what somebody has called it. */
  private name(item: Credential): string {
    return item.repos.length === 1 ? item.repos[0].name : item.label;
  }

  /** Finds a key from the page of a git host as well, by its text or its fingerprint. */
  private found(item: Credential): boolean {
    const has = [
      item.label, item.kind, item.tier, item.username, item.fingerprint, item.public_key,
      ...item.repos.map((repo) => `${repo.host}/${repo.owner}/${repo.name}`),
    ].join("\n").toLowerCase();
    return this.search.toLowerCase().split(/\s+/).every((word) => has.includes(word));
  }

  private renderList(trouble: number, unused: number) {
    const shown = this.items
      .filter((item) => this.only === "all" || (this.only === "trouble" ? this.trouble(item) : !item.repos.length))
      .filter((item) => this.found(item))
      .sort((a, b) =>
        Number(!!this.trouble(b)) - Number(!!this.trouble(a)) ||
        this.name(a).localeCompare(this.name(b), undefined, { sensitivity: "base" }));
    const choice = (only: Only, text: string) => html`<button
      class=${this.only === only ? "primary" : ""}
      aria-pressed=${this.only === only}
      @click=${() => (this.only = only)}
    >
      ${text}
    </button>`;
    return html`<div class="card list">
      ${this.items.length > 3 || this.search
        ? html`<div class="tools row">
            <input
              type="search"
              placeholder="Name, repository, key or fingerprint"
              aria-label="Search credentials"
              .value=${this.search}
              @input=${(e: Event) => (this.search = (e.target as HTMLInputElement).value.trim())}
            />
            ${trouble || unused
              ? html`${choice("all", "All")}
                ${trouble ? choice("trouble", `With a problem (${trouble})`) : nothing}
                ${unused ? choice("unused", `Not used (${unused})`) : nothing}`
              : nothing}
          </div>`
        : nothing}
      ${shown.length
        ? shown.map((item) => this.renderCredential(item))
        : html`<div class="empty">Nothing like that.</div>`}
    </div>`;
  }

  private renderCredential(item: Credential) {
    const open = this.open === item.id;
    const trouble = this.trouble(item);
    const name = this.name(item);
    const under = [
      item.repos.length === 1 ? `${item.repos[0].owner} on ${item.repos[0].host}` : "",
      item.repos.length > 1 ? `${item.repos.length} repositories` : "",
      item.label.includes(name) ? "" : item.label,
    ];
    return html`<div class="one ${open ? "open" : ""}">
      <button class="head" aria-expanded=${open} @click=${() => this.toggle(item)}>
        <span class="arrow" aria-hidden="true">›</span>
        <span class="grow">
          <b>${name}</b>
          <span class="hint">${under.filter(Boolean).join(", ")}</span>
        </span>
        ${trouble ? html`<span class="pill bad">${trouble}</span>` : nothing}
        ${this.locked(item) ? html`<span class="pill warn">Locked</span>` : nothing}
        ${item.repos.length ? nothing : html`<span class="pill plain">Not used</span>`}
        ${item.tier === "protected" ? html`<span class="pill plain">Protected</span>` : nothing}
        ${item.kind === "token" ? html`<span class="pill plain">Token</span>` : nothing}
      </button>
      ${open ? this.renderMore(item) : nothing}
    </div>`;
  }

  private toggle(item: Credential) {
    this.open = this.open === item.id ? "" : item.id;
    this.asking = "";
  }

  private renderMore(item: Credential) {
    const locked = this.locked(item);
    return html`<div class="more">
      ${item.lost ? this.renderLost(item) : nothing} ${this.fresh === item.id ? this.renderFresh(item) : nothing}
      ${item.public_key
        ? html`<label style="margin:0">
            <span>Public key</span>
            <span class="key">
              <input readonly .value=${item.public_key} @focus=${(e: Event) => (e.target as HTMLInputElement).select()} />
              <button @click=${() => this.copyText(item.id, item.public_key ?? "")}>
                ${this.copied === item.id ? "Copied" : "Copy"}
              </button>
            </span>
          </label>`
        : nothing}
      <dl>
        ${item.repos.map(
          (repo) => html`<dt>Used by</dt>
            <dd>
              <button class="link" @click=${() => this.go({ page: "extension", id: repo.id })}>${repo.owner}/${repo.name}</button>
              <span class="hint">, last fetched ${at(repo.last_checked)}</span>
              ${repo.keys_url && item.kind === "ssh"
                ? html`<span class="hint">, </span><a href=${repo.keys_url} target="_blank" rel="noreferrer">its deploy keys</a>`
                : nothing}
              ${repo.last_error ? html`<div style="color:var(--psm-bad)">${repo.last_error}</div>` : nothing}
            </dd>`,
        )}
        ${item.fingerprint ? html`<dt>Fingerprint</dt><dd class="mono">${item.fingerprint}</dd>` : nothing}
        ${item.username ? html`<dt>Username</dt><dd>${item.username}</dd>` : nothing}
        <dt>Label</dt><dd>${item.label}</dd>
        <dt>Encrypted with</dt>
        <dd>${item.tier === "protected" ? "your passphrase" : "the key file, so that updates need nobody"}</dd>
        <dt>Made</dt><dd>${at(item.created_at)}</dd>
      </dl>
      ${this.asking ? this.renderAsking(item) : html`<div class="actions">
        ${item.repos.length
          ? html`<button ?disabled=${this.busy || locked} @click=${() => this.check([item])}>Check</button>`
          : nothing}
        ${item.kind === "ssh"
          ? html`<button ?disabled=${this.busy || locked} @click=${() => (this.asking = "rotate")}>Rotate key</button>`
          : nothing}
        <button ?disabled=${this.busy} @click=${() => (this.asking = "rename")}>Rename</button>
        <button
          ?disabled=${this.busy || item.lost || !this.status.passphrase_set || !this.status.unlocked}
          title=${this.status.passphrase_set ? "" : "Set a passphrase on the Vault tab first"}
          @click=${() => this.move(item)}
        >
          Move to ${item.tier === "protected" ? "unattended" : "protected"}
        </button>
        <button
          class="danger"
          ?disabled=${this.busy || item.repos.length > 0}
          title=${item.repos.length ? "A repository uses it" : ""}
          @click=${() => (this.asking = "delete")}
        >
          Delete
        </button>
      </div>`}
    </div>`;
  }

  private renderLost(item: Credential) {
    return html`<p>
      ${this.status.recovery_made_at ? "Enter your recovery code above. If you have none: " : ""}
      ${item.kind === "ssh"
        ? "Rotate the key, and put the new one in place of the old one in the deploy keys of the repository."
        : "Add the token once more, choose it for the repositories that use this one, and delete this one."}
    </p>`;
  }

  /** From a key that is made to one that works. */
  private renderFresh(item: Credential) {
    const repo = item.repos[0];
    return html`<div class="fresh">
      <b>This key is new</b>, and the git host does not know it yet.
      <ol>
        <li>Copy the public key.</li>
        <li>
          Add it to
          ${repo?.keys_url
            ? html`<a href=${repo.keys_url} target="_blank" rel="noreferrer">the deploy keys of ${repo.name}</a>`
            : "the deploy keys of its repository"}. It needs no write access.
        </li>
        <li>${repo ? "Check it here. Then remove the old one there." : "Add the extension, and choose this credential."}</li>
      </ol>
    </div>`;
  }

  private renderAsking(item: Credential) {
    if (this.asking === "rename") {
      return html`<form class="key" style="margin-top:12px" @submit=${(e: SubmitEvent) => this.rename(e, item)}>
        <input name="label" required maxlength="120" aria-label="Label" .value=${item.label} />
        <button type="button" @click=${() => (this.asking = "")}>Cancel</button>
        <button class="primary" type="submit" ?disabled=${this.busy}>Rename</button>
      </form>`;
    }
    const rotate = this.asking === "rotate";
    return html`<div class="question" style="margin-top:12px; border:0">
      <div>
        ${rotate
          ? item.lost
            ? "Make a new key in place of the one that cannot be read?"
            : "Make a new key? The present one is gone at once, and nothing can be fetched until the git host has the new one."
          : `Delete ${item.label}? Nobody can bring it back.`}
      </div>
      <div class="row">
        <button @click=${() => (this.asking = "")}>Cancel</button>
        <button
          class=${rotate ? "primary" : "danger"}
          ?disabled=${this.busy}
          @click=${() => (rotate ? this.rotate(item) : this.deleteCredential(item))}
        >
          ${rotate ? "Make a new key" : "Delete"}
        </button>
      </div>
    </div>`;
  }

  /** What the key file is for, and the backup has not got. */
  private renderRecovery() {
    const { recovery_made_at: made, lost } = this.status;
    const count = this.items.filter((item) => item.tier === "unattended").length;
    if (this.code) {
      return html`<div class="card">
        <h3>Your recovery code</h3>
        <p>
          Keep it where you keep your passwords, and not only on this device. It is not shown again,
          and one that was made before does not work any more.
        </p>
        <p class="mono" style="font-size:1.1em;user-select:all">${this.code}</p>
        <div class="actions">
          <button @click=${() => this.copyText("code", this.code)}>${this.copied === "code" ? "Copied" : "Copy"}</button>
          <button class="primary" @click=${() => (this.code = "")}>I have saved it</button>
        </div>
      </div>`;
    }
    if (lost) {
      return html`<div class="card">
        <h3>${lost} ${lost === 1 ? "credential cannot" : "credentials cannot"} be read</h3>
        <p>
          This add-on was restored from a backup, and what it encrypts with is no part of one.
          ${made ? `Enter the recovery code that was made on ${made}.` : "There is no recovery code, so each of them has to be renewed below."}
        </p>
        ${made
          ? html`<form @submit=${this.onRecover}>
              <label><span>Recovery code</span><input name="code" required autocomplete="off" spellcheck="false" class="mono" /></label>
              <div class="actions"><button class="primary" type="submit" ?disabled=${this.busy}>Recover</button></div>
            </form>`
          : nothing}
      </div>`;
    }
    if (!count) return nothing;
    return html`<div class="card">
      <div class="row">
        <div class="grow">
          <h3>Recovery code</h3>
          <p class="hint" style="margin:0">
            ${made
              ? `Made on ${made}. After a backup is restored, your credentials can be read again with it.`
              : "A backup does not contain what your credentials are encrypted with. With a recovery code they can be read again after one is restored. Without it, each of them has to be renewed."}
          </p>
        </div>
        ${made ? nothing : html`<span class="pill warn">none yet</span>`}
        <button class=${made ? "" : "primary"} ?disabled=${this.busy} @click=${this.makeCode}>
          ${made ? "Make a new one" : "Make a recovery code"}
        </button>
      </div>
    </div>`;
  }

  private makeCode() {
    void this.act(async () => {
      this.code = (await api.vault.recoveryCode()).code;
    }, "");
  }

  private onRecover(event: SubmitEvent) {
    event.preventDefault();
    const code = String(new FormData(event.target as HTMLFormElement).get("code") ?? "");
    void this.act(() => api.vault.recover(code), "Your credentials can be read again");
  }

  private renderForm() {
    return html`
      <div class="card">
        <h3>New credential</h3>
        <div class="actions" style="margin:12px 0">
          <button class=${this.kind === "ssh" ? "primary" : ""} @click=${() => (this.kind = "ssh")}>
            SSH deploy key
          </button>
          <button
            class=${this.kind === "token" ? "primary" : ""}
            @click=${() => (this.kind = "token")}
          >
            Access token
          </button>
        </div>

        <form @submit=${this.onCreate}>
          <div class="grid2">
            <label>
              <span>Label</span>
              <input name="label" required placeholder="my-private-card" />
            </label>
            <label>
              <span>Tier</span>
              <select name="tier">
                <option value="unattended">unattended, updates without you</option>
                <option value="protected" ?disabled=${!this.status.passphrase_set}>
                  protected, needs the passphrase
                </option>
              </select>
            </label>
          </div>

          ${this.kind === "ssh" ? this.renderSshFields() : this.renderTokenFields()}

          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">
              ${this.busy ? "Working…" : this.kind === "ssh" && !this.importing ? "Generate key" : "Save"}
            </button>
          </div>
        </form>
      </div>
    `;
  }

  private renderSshFields() {
    return html`
      <label class="inline" style="margin-bottom:12px">
        <input
          type="checkbox"
          .checked=${this.importing}
          @change=${(e: Event) => (this.importing = (e.target as HTMLInputElement).checked)}
        />
        Paste an existing private key instead of generating one
      </label>
      ${this.importing
        ? html`<label>
            <span>Private key, unencrypted OpenSSH or PEM</span>
            <textarea name="private_key" required placeholder="-----BEGIN OPENSSH PRIVATE KEY-----"></textarea>
          </label>`
        : html`<p class="hint">
            A fresh Ed25519 key is generated. Copy the public half into the repository's deploy keys.
          </p>`}
    `;
  }

  private renderTokenFields() {
    return html`
      <div class="grid2">
        <label>
          <span>Token</span>
          <input name="token" type="password" required placeholder="github_pat_… or glpat-…" />
        </label>
        <label>
          <span>Username, optional</span>
          <input name="username" placeholder="x-access-token" />
        </label>
      </div>
    `;
  }

  private go(to: Going) {
    this.dispatchEvent(new CustomEvent("go", { detail: to, bubbles: true, composed: true }));
  }

  private async copyText(what: string, text: string) {
    try {
      await navigator.clipboard.writeText(text);
      this.copied = what;
      setTimeout(() => (this.copied = ""), 2000);
    } catch {
      this.error = "Clipboard access was refused, select the text manually";
    }
  }

  private async act(action: () => Promise<unknown>, notice: string) {
    this.busy = true;
    this.error = "";
    this.notice = "";
    this.asking = "";
    try {
      await action();
      this.notice = notice;
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    } finally {
      await this.load();
      this.busy = false;
      this.dispatchEvent(new CustomEvent("credentials-changed", { bubbles: true, composed: true }));
    }
  }

  /** Fetch with it. What goes wrong is kept with the repository, and shown there and here. */
  private check(items: Credential[]) {
    const those = items.filter((item) => !this.locked(item) && !item.lost);
    const repos = those.flatMap((item) => item.repos);
    void this.act(async () => {
      const done = await Promise.allSettled(repos.map((repo) => api.repos.refresh(repo.id)));
      const failed = done.filter((one) => one.status === "rejected").length;
      if (failed) throw new Error(`${failed} of ${repos.length} could not be fetched`);
      if (those.some((item) => item.id === this.fresh)) this.fresh = "";
    }, repos.length === 1 ? `${repos[0].name} can be fetched` : `All ${repos.length} can be fetched`);
  }

  private onCreate(event: SubmitEvent) {
    event.preventDefault();
    const data = new FormData(event.target as HTMLFormElement);
    const payload: Record<string, unknown> = {
      kind: this.kind,
      label: String(data.get("label") ?? ""),
      tier: String(data.get("tier") ?? "unattended"),
    };
    if (this.kind === "ssh" && this.importing) {
      payload.private_key = String(data.get("private_key") ?? "");
    }
    if (this.kind === "token") {
      payload.token = String(data.get("token") ?? "");
      const username = String(data.get("username") ?? "").trim();
      if (username) payload.username = username;
    }
    void this.act(async () => {
      const made = await api.credentials.create(payload);
      this.adding = false;
      this.search = "";
      this.only = "all";
      this.open = made.id;
      if (made.kind === "ssh" && !payload.private_key) this.fresh = made.id;
    }, "Credential created");
  }

  private rotate(item: Credential) {
    void this.act(async () => {
      await api.credentials.rotate(item.id);
      this.fresh = item.id;
    }, "");
  }

  private rename(event: SubmitEvent, item: Credential) {
    event.preventDefault();
    const label = String(new FormData(event.target as HTMLFormElement).get("label") ?? "").trim();
    void this.act(() => api.credentials.rename(item.id, label), "Renamed");
  }

  private move(item: Credential) {
    const tier: Tier = item.tier === "protected" ? "unattended" : "protected";
    void this.act(() => api.credentials.setTier(item.id, tier), `Moved to the ${tier} tier`);
  }

  private deleteCredential(item: Credential) {
    void this.act(() => api.credentials.remove(item.id), "Credential deleted");
  }
}
