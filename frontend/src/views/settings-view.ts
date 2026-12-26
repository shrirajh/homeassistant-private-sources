import { LitElement, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import {
  ApiError,
  api,
  type Certificate,
  type HelperStatus,
  type HostKey,
  type Info,
} from "../api";
import { base, tokens } from "../styles";

@customElement("psm-settings-view")
export class SettingsView extends LitElement {
  static styles = [tokens, base];

  @property({ attribute: false }) info?: Info;

  @state() private busy = false;
  @state() private error = "";
  @state() private notice = "";
  @state() private scanned: HostKey[] = [];
  @state() private scannedHost = "";
  @state() private helper?: HelperStatus;
  @state() private certificates?: Certificate[];
  @state() private removing = "";

  connectedCallback() {
    super.connectedCallback();
    void this.loadHelper();
    void this.loadCertificates();
  }

  private async loadCertificates() {
    try {
      this.certificates = await api.certificates.list();
    } catch {
      this.certificates = undefined;
    }
  }

  private async loadHelper() {
    try {
      this.helper = await api.helper.status();
    } catch {
      this.helper = undefined;
    }
  }

  render() {
    return html`
      ${this.error ? html`<div class="banner bad">${this.error}</div>` : nothing}
      ${this.notice ? html`<div class="banner ok">${this.notice}</div>` : nothing}

      <div class="card">
        <h2>Trust a git host</h2>
        <p class="hint">
          GitHub and GitLab are trusted out of the box. Any other ssh host has to be confirmed
          once. Check the fingerprint against what the server operator publishes before accepting.
        </p>
        <form @submit=${this.onScan}>
          <div class="grid2">
            <label><span>Host</span><input name="host" required placeholder="gitea.lan" /></label>
            <label><span>Port</span><input name="port" type="number" value="22" /></label>
          </div>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Scan</button>
          </div>
        </form>

        ${this.scanned.length
          ? html`
              <div style="margin-top:16px">
                <h3>${this.scannedHost} offered these keys</h3>
                <dl style="margin-top:10px">
                  ${this.scanned.map(
                    (key) => html`<dt>${key.type}</dt>
                      <dd class="mono">${key.fingerprint}</dd>`,
                  )}
                </dl>
                <div class="actions">
                  <button class="primary" ?disabled=${this.busy} @click=${this.onTrust}>
                    Trust these keys
                  </button>
                  <button @click=${() => (this.scanned = [])}>Discard</button>
                </div>
              </div>
            `
          : nothing}
      </div>

      <div class="card">
        <h2>Trusted certificates</h2>
        <p class="hint">
          For servers of your own whose certificates come from an authority of your own. Home
          Assistant trusts it at once, and at every start, also after an update. Whoever holds the
          key of an authority can pass for any server, so add only one you know.
        </p>
        ${this.certificates?.map((one) => this.certificate(one))}
        <form @submit=${this.onCertificate}>
          <label>
            <span>Certificate of the authority (PEM)</span>
            <textarea
              name="pem"
              rows="5"
              required
              spellcheck="false"
              placeholder="-----BEGIN CERTIFICATE-----"
            ></textarea>
          </label>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Trust it</button>
          </div>
        </form>
      </div>

      <div class="card">
        <h2>Home Assistant</h2>
        <p class="hint">
          Newly installed integrations only load after a restart. Lovelace cards and themes do not
          need one.
        </p>
        <div class="actions">
          <button
            class="danger"
            ?disabled=${this.busy || !this.info?.supervisor}
            @click=${this.onRestart}
          >
            Restart Home Assistant
          </button>
        </div>
        ${!this.info?.supervisor
          ? html`<div class="banner warn" style="margin-top:12px">
              No Supervisor connection, so Core actions are unavailable. This is expected when
              running outside Home Assistant.
            </div>`
          : nothing}
      </div>

      <div class="card">
        <h2>Restart-free updates</h2>
        <p class="hint">
          A small helper integration lets integrations that support it (their repository has a
          <code>psm.json</code> with <code>"hot_reload": true</code>) load updates without restarting
          Home Assistant. Installing the helper itself needs one restart.
        </p>
        <p>${this.helperText()}</p>
        <div class="actions">
          ${this.helper?.state === "not_installed" || this.helper?.state === "outdated"
            ? html`<button
                class="primary"
                ?disabled=${this.busy || !this.info?.supervisor}
                @click=${this.onInstallHelper}
              >
                ${this.helper?.state === "outdated" ? "Update the helper" : "Install the helper"}
              </button>`
            : nothing}
          <button ?disabled=${this.busy} @click=${() => void this.loadHelper()}>Check again</button>
        </div>
      </div>

      <div class="card">
        <h2>About</h2>
        <dl style="margin-top:10px">
          <dt>Version</dt>
          <dd>${this.info?.version ?? "unknown"}</dd>
          <dt>Supervisor</dt>
          <dd>${this.info?.supervisor ? "connected" : "not available"}</dd>
          ${this.info?.dev_mode ? html`<dt>Mode</dt><dd>development</dd>` : nothing}
        </dl>
      </div>
    `;
  }

  private certificate(one: Certificate) {
    const until = new Date(one.not_after);
    const soon = until.getTime() - Date.now() < 60 * 86_400_000;
    return html`
      <div style="margin:14px 0">
        <h3>${one.title}</h3>
        <dl style="margin-top:8px">
          <dt>Fingerprint</dt>
          <dd class="mono" style="overflow-wrap:anywhere">${one.fingerprint}</dd>
          <dt>Valid until</dt>
          <dd>${until.toLocaleDateString()}${soon ? " (soon)" : nothing}</dd>
          <dt>Home Assistant</dt>
          <dd>
            ${one.trusted === null
              ? "will trust it once the helper is up to date and has started"
              : one.trusted
                ? "trusts it"
                : "does not trust it, see its log"}
          </dd>
        </dl>
        <div class="actions">
          ${this.removing === one.fingerprint
            ? html`<button
                  class="danger"
                  ?disabled=${this.busy}
                  @click=${() => this.onRemoveCertificate(one)}
                >
                  Remove ${one.title}
                </button>
                <button @click=${() => (this.removing = "")}>Keep it</button>`
            : html`<button ?disabled=${this.busy} @click=${() => (this.removing = one.fingerprint)}>
                Remove
              </button>`}
        </div>
      </div>
    `;
  }

  private onCertificate(event: SubmitEvent) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const pem = String(new FormData(form).get("pem") ?? "");
    void this.run(async () => {
      const before = new Set(this.certificates?.map((c) => c.fingerprint));
      this.certificates = await api.certificates.add(pem);
      const added = this.certificates.filter((c) => !before.has(c.fingerprint));
      this.notice = added.length
        ? `Added ${added.map((c) => c.title).join(", ")}`
        : "That one was here already";
      form.reset();
    });
  }

  private onRemoveCertificate(one: Certificate) {
    void this.run(async () => {
      this.certificates = await api.certificates.remove(one.fingerprint);
      this.removing = "";
      this.notice = `Removed ${one.title}. Home Assistant stops trusting it at its next start.`;
    });
  }

  private async run(action: () => Promise<void>) {
    this.busy = true;
    this.error = "";
    this.notice = "";
    try {
      await action();
    } catch (err) {
      this.error = err instanceof ApiError ? err.message : String(err);
    } finally {
      this.busy = false;
    }
  }

  private onScan(event: SubmitEvent) {
    event.preventDefault();
    const data = new FormData(event.target as HTMLFormElement);
    const host = String(data.get("host") ?? "").trim();
    const port = Number(data.get("port") ?? 22);
    void this.run(async () => {
      const result = await api.hosts.scan(host, port);
      this.scanned = result.keys;
      this.scannedHost = `${result.host}:${result.port}`;
    });
  }

  private onTrust() {
    void this.run(async () => {
      const result = await api.hosts.trust(this.scanned.map((k) => k.line));
      this.notice = `Added ${result.added} host ${result.added === 1 ? "key" : "keys"}`;
      this.scanned = [];
    });
  }

  private helperText() {
    const h = this.helper;
    if (!h) return "Checking…";
    switch (h.state) {
      case "active":
        return `Active (helper ${h.running_version}).`;
      case "restart_needed":
        return "Installed. Restart Home Assistant once to start it.";
      case "outdated":
        return `Active (helper ${h.running_version}); version ${h.bundled_version} is available.`;
      default:
        return "Not installed: integration updates need a restart.";
    }
  }

  private onInstallHelper() {
    void this.run(async () => {
      this.helper = await api.helper.install();
      this.notice = "Helper installed. Restart Home Assistant once to start it.";
    });
  }

  private onRestart() {
    void this.run(async () => {
      await api.core.restart();
      this.notice = "Restart requested. Home Assistant will be unreachable for a moment.";
    });
  }
}
