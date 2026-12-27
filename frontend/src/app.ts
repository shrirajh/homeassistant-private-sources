import { LitElement, css, html, nothing } from "lit";
import { customElement, state } from "lit/decorators.js";
import { ApiError, api, type Credential, type Info, type VaultStatus } from "./api";
import { base, tokens } from "./styles";
import type { Going } from "./views/acting";
import "./views/ahead-view";
import "./views/credentials-view";
import "./views/extension-view";
import "./views/permissions-view";
import "./views/repos-view";
import "./views/review-view";
import "./views/settings-view";
import "./views/vault-view";

type Tab = "repos" | "permissions" | "ahead" | "credentials" | "vault" | "settings";

const TABS: [Tab, string][] = [
  ["repos", "Extensions"],
  ["permissions", "Permissions"],
  ["ahead", "Home Assistant"],
  ["credentials", "Credentials"],
  ["vault", "Vault"],
  ["settings", "Settings"],
];

const shell = css`
  :host {
    display: block;
    min-height: 100vh;
    background: var(--psm-bg);
    color: var(--psm-fg);
    font: 14px/1.5 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  }
  .page {
    max-width: 1080px;
    margin: 0 auto;
    padding: 20px 16px 48px;
  }
  h1 {
    margin: 0 0 14px;
    font-size: 22px;
    font-weight: 600;
  }
  nav {
    display: flex;
    gap: 4px;
    flex-wrap: wrap;
    border-bottom: 1px solid var(--psm-line);
    margin-bottom: 16px;
  }
  button.tab {
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
    padding: 9px 14px;
    color: var(--psm-muted);
    display: inline-flex;
    align-items: center;
    gap: 7px;
  }
  button.tab:hover {
    color: var(--psm-fg);
  }
  button.tab.active {
    color: var(--psm-accent);
    border-bottom-color: var(--psm-accent);
  }
  .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    display: inline-block;
  }
  .dot.ok {
    background: var(--psm-ok);
  }
  .dot.warn {
    background: var(--psm-warn);
  }
`;

@customElement("psm-app")
export class App extends LitElement {
  static styles = [tokens, base, shell];

  @state() private tab: Tab = "repos";
  /** An extension, or the review of one, in place of the list. */
  @state() private at?: Going;
  @state() private status?: VaultStatus;
  @state() private info?: Info;
  @state() private credentials: Credential[] = [];
  @state() private fatal = "";

  connectedCallback() {
    super.connectedCallback();
    void this.bootstrap();
    this.addEventListener("vault-changed", (event) => {
      this.status = (event as CustomEvent<VaultStatus>).detail;
      void this.loadCredentials();
    });
    this.addEventListener("go", (event) => {
      const to = (event as CustomEvent<Going>).detail;
      this.tab = to.page === "permissions" ? "permissions" : "repos";
      this.at = to.page === "extension" || to.page === "review" ? to : undefined;
      window.scrollTo(0, 0);
    });
    this.addEventListener("vault-refresh", () => void this.loadStatus());
    this.addEventListener("credentials-changed", () => {
      void this.loadCredentials();
      void this.loadStatus();
    });
  }

  render() {
    if (this.fatal) {
      return html`<div class="page"><div class="banner bad">${this.fatal}</div></div>`;
    }
    if (!this.status) {
      return html`<div class="page"><div class="empty">Loading…</div></div>`;
    }

    const locked = this.status.passphrase_set && !this.status.unlocked;
    return html`
      <div class="page">
        <h1>Private Sources</h1>
        <nav>
          ${TABS.map(
            ([id, label]) => html`
              <button class="tab ${this.tab === id ? "active" : ""}" @click=${() => {
                this.tab = id;
                this.at = undefined;
              }}>
                ${label}
                ${id === "vault" && this.status?.passphrase_set
                  ? html`<span class="dot ${this.status.unlocked ? "ok" : "warn"}"></span>`
                  : nothing}
                ${id === "credentials" && this.wantsRecovery()
                  ? html`<span class="dot warn"></span>`
                  : nothing}
              </button>
            `,
          )}
        </nav>

        ${locked && this.tab !== "vault"
          ? html`<div class="banner warn">
              The vault is locked. Protected repositories cannot be reached until you unlock it on
              the Vault tab.
            </div>`
          : nothing}

        <main>${this.renderTab()}</main>
      </div>
    `;
  }

  private renderTab() {
    const status = this.status!;
    switch (this.tab) {
      case "vault":
        return html`<psm-vault-view .status=${status}></psm-vault-view>`;
      case "credentials":
        return html`<psm-credentials-view .status=${status}></psm-credentials-view>`;
      case "permissions":
        return html`<psm-permissions-view></psm-permissions-view>`;
      case "ahead":
        return html`<psm-ahead-view></psm-ahead-view>`;
      case "settings":
        return html`<psm-settings-view .info=${this.info}></psm-settings-view>`;
      default:
        return this.renderExtensions();
    }
  }

  private renderExtensions() {
    const at = this.at;
    if (at?.page === "extension") {
      return html`<psm-extension-view
        .rid=${at.id}
        .tab=${at.tab ?? "permissions"}
        .said=${at.notice ?? ""}
        .credentials=${this.credentials}
      ></psm-extension-view>`;
    }
    if (at?.page === "review") {
      return html`<psm-review-view .rid=${at.id} .ref=${at.ref} .inside=${at.inside ?? false}></psm-review-view>`;
    }
    return html`<psm-repos-view .credentials=${this.credentials}></psm-repos-view>`;
  }

  private async bootstrap() {
    void this.applyTheme();
    try {
      const [info, status] = await Promise.all([api.info(), api.vault.status()]);
      this.info = info;
      this.status = status;
      await this.loadCredentials();
    } catch (err) {
      this.fatal = err instanceof ApiError ? err.message : String(err);
    }
  }

  /**
   * Ingress serves this panel in its own document, so Home Assistant's theme does not
   * cascade in. Fetch the active theme and set it on the root element instead: custom
   * properties inherit through shadow DOM, so every component picks it up unchanged.
   */
  private async applyTheme() {
    const dark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    try {
      const theme = await api.theme(dark);
      const root = document.documentElement;
      for (const [name, value] of Object.entries(theme.variables)) {
        root.style.setProperty(`--${name}`, value);
      }
    } catch {
      /* the built in palette already matches Home Assistant's defaults */
    }
  }

  /** Something cannot be read, or could not be after a backup is restored. */
  private wantsRecovery(): boolean {
    const status = this.status!;
    return status.lost > 0 ||
      (!status.recovery_made_at && this.credentials.some((c) => c.tier === "unattended"));
  }

  private async loadStatus() {
    try {
      this.status = await api.vault.status();
    } catch {
      /* the active view surfaces its own failure */
    }
  }

  private async loadCredentials() {
    try {
      this.credentials = await api.credentials.list();
    } catch {
      this.credentials = [];
    }
  }
}
