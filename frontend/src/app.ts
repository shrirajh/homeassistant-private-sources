import { LitElement, css, html, nothing } from "lit";
import { customElement, state } from "lit/decorators.js";
import { keyed } from "lit/directives/keyed.js";
import { ApiError, api, type Credential, type HelperStatus, type Info, type VaultStatus } from "./api";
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

/** One of the tabs, or an extension or the review of one in place of the list. */
interface Where {
  tab: Tab;
  at?: Going;
}

/** What is behind the # of the address, for the browser's history. */
function addressOf({ tab, at }: Where): string {
  const parts: string[] =
    at?.page === "extension"
      ? ["extension", at.id, at.tab ?? "permissions"]
      : at?.page === "review"
        ? ["review", at.id, at.ref ?? "", at.inside ? "inside" : ""]
        : [tab];
  return `#${parts.map(encodeURIComponent).join("/")}`;
}

function whereIs(address: string): Where {
  let parts: string[] = [];
  try {
    parts = address.replace(/^#/, "").split("/").map(decodeURIComponent);
  } catch {
    /* somebody has typed it */
  }
  const [page, id, more, inside] = parts;
  if (page === "extension" && id) {
    const tab = (["permissions", "source", "usage"] as const).find((t) => t === more);
    return { tab: "repos", at: { page, id, tab } };
  }
  if (page === "review" && id) {
    return { tab: "repos", at: { page, id, ref: more || undefined, inside: inside === "inside" } };
  }
  return { tab: TABS.find(([tab]) => tab === page)?.[0] ?? "repos" };
}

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
  @state() private helper?: HelperStatus;
  /** Of what to do about the helper: asked for, on its way, or put off until the page is opened again. */
  @state() private trouble = "";
  /** Home Assistant does not answer, and this page is served by it. */
  @state() private away = false;
  @state() private renewal: "" | "asking" | "restarting" | "later" = "";

  connectedCallback() {
    super.connectedCallback();
    void this.bootstrap();
    window.addEventListener("psm-away", (event) => (this.away = (event as CustomEvent<boolean>).detail));
    this.addEventListener("vault-changed", (event) => {
      this.status = (event as CustomEvent<VaultStatus>).detail;
      void this.loadCredentials();
    });
    this.addEventListener("go", (event) => {
      const { replace, ...to } = (event as CustomEvent<Going & { replace?: boolean }>).detail;
      this.move(
        {
          tab: to.page === "permissions" ? "permissions" : "repos",
          at: to.page === "extension" || to.page === "review" ? to : undefined,
        },
        replace,
      );
    });
    // Each page is a step in the browser's history, so that it can go back.
    history.scrollRestoration = "manual";
    this.show(whereIs(location.hash));
    window.addEventListener("popstate", (event) => {
      this.show(whereIs(location.hash));
      void this.scrollBack(Number(event.state?.y) || 0);
    });
    this.addEventListener("vault-refresh", () => void this.loadStatus());
    this.addEventListener("credentials-changed", () => {
      void this.loadCredentials();
      void this.loadStatus();
    });
  }

  private get address() {
    return addressOf({ tab: this.tab, at: this.at });
  }

  private show({ tab, at }: Where) {
    this.tab = tab;
    this.at = at;
  }

  private move(to: Where, replace = false) {
    // The <base> of this page is not where it is, so the address is written out.
    const [from, address] = [this.address, addressOf(to)];
    const whole = location.pathname + location.search + address;
    if (replace || address === from) {
      history.replaceState(null, "", whole);
    } else {
      history.replaceState({ y: window.scrollY }, "");
      history.pushState(null, "", whole);
    }
    const same = to.at?.page === "extension" && this.at?.page === "extension" && to.at.id === this.at.id;
    this.show(to);
    if (!same) window.scrollTo(0, 0); // between the tabs of one it stays where it is
  }

  /** To where somebody was on that page, once enough of it is there again. */
  private async scrollBack(y: number) {
    const here = location.hash;
    window.scrollTo(0, 0);
    for (let tries = 0; y && tries < 40 && location.hash === here && window.scrollY < 1; tries++) {
      if (document.documentElement.scrollHeight - window.innerHeight >= y || tries === 39) window.scrollTo(0, y);
      await new Promise((done) => setTimeout(done, 50));
    }
  }

  render() {
    if (this.fatal) {
      return html`<div class="page"><div class="banner bad">${this.fatal}</div></div>`;
    }
    if (!this.status) {
      return html`<div class="page"><div class="empty">
        ${this.away ? "Home Assistant does not answer at the moment. It may be starting…" : "Loading…"}
      </div></div>`;
    }

    const locked = this.status.passphrase_set && !this.status.unlocked;
    return html`
      <div class="page">
        <h1>Private Sources</h1>
        <nav>
          ${TABS.map(
            ([id, label]) => html`
              <button class="tab ${this.tab === id ? "active" : ""}" @click=${() => this.move({ tab: id })}>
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

        ${this.away && this.renewal !== "restarting"
          ? html`<div class="banner warn" role="status">
              Home Assistant does not answer at the moment. It may be starting. This page goes on by itself
              as soon as it does.
            </div>`
          : nothing}
        ${this.renderHelper()}
        <main>${this.renderTab()}</main>
      </div>
    `;
  }

  /** On each tab, for whoever has no reason to open the settings would not know. */
  private renderHelper() {
    const { state, bundled_version: version } = this.helper ?? {};
    if (this.renewal === "restarting") {
      return html`<div class="banner ok">Home Assistant is restarting. This page works again in a minute.</div>`;
    }
    if (this.renewal === "later" || !["outdated", "restart_needed", "ready"].includes(state ?? "")) return nothing;
    const text = {
      outdated: `The helper in Home Assistant is an older one. Version ${version} needs one restart.`,
      restart_needed: "The new helper is installed. Restart Home Assistant to start it. Until then, integrations in processes of their own cannot be started anew.",
      ready: `Version ${version} of the helper is ready, and starts with the next restart of Home Assistant.`,
    }[state as "outdated" | "restart_needed" | "ready"];
    return html`${this.trouble ? html`<div class="banner bad">${this.trouble}</div>` : nothing}
    <div class="banner ${state === "ready" ? "ok" : "warn"} row">
      <span class="grow">${this.renewal === "asking" ? "Restart Home Assistant now? Nothing in the house can be controlled for a minute." : text}</span>
      <button @click=${() => (this.renewal = this.renewal ? "" : "later")}>${this.renewal ? "Cancel" : "Later"}</button>
      <button class="primary" @click=${this.onRenew}>
        ${this.renewal ? "Restart" : state === "outdated" ? "Update and restart" : "Restart"}
      </button>
    </div>`;
  }

  private async onRenew() {
    if (!this.renewal) {
      this.renewal = "asking";
      return;
    }
    this.renewal = "restarting";
    this.trouble = "";
    try {
      if (this.helper?.state === "outdated") await api.helper.install();
      await api.core.restart();
    } catch (err) {
      this.trouble = err instanceof ApiError ? err.message : String(err);
      this.renewal = "";
      await this.loadHelper();
      return;
    }
    // This page is served by Home Assistant, so there are no answers at all for a while.
    while (this.renewal === "restarting") {
      await new Promise((done) => setTimeout(done, 5000));
      await this.loadHelper();
      if (this.helper?.state === "active") this.renewal = "";
    }
  }

  private async loadHelper() {
    try {
      this.helper = await api.helper.status();
    } catch {
      /* the settings say what is wrong */
    }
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
      return keyed(
        at.id,
        html`<psm-extension-view
          .rid=${at.id}
          .tab=${at.tab ?? "permissions"}
          .said=${at.notice ?? ""}
          .credentials=${this.credentials}
        ></psm-extension-view>`,
      );
    }
    if (at?.page === "review") {
      return keyed(
        this.address,
        html`<psm-review-view .rid=${at.id} .ref=${at.ref} .inside=${at.inside ?? false} .said=${at.notice ?? ""}></psm-review-view>`,
      );
    }
    return html`<psm-repos-view .credentials=${this.credentials}></psm-repos-view>`;
  }

  private async bootstrap() {
    void this.applyTheme();
    try {
      const [info, status] = await Promise.all([api.info(), api.vault.status()]);
      this.info = info;
      this.status = status;
      void this.loadHelper();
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
