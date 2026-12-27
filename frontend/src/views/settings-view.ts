import { LitElement, html, nothing } from "lit";
import { customElement, property, state } from "lit/decorators.js";
import {
  ApiError,
  api,
  type Certificate,
  type HelperStatus,
  type HostKey,
  type Info,
  type Machine,
  type Machines,
} from "../api";
import { base, tokens } from "../styles";
import "./ai-view";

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
  @state() private machines?: Machines;

  connectedCallback() {
    super.connectedCallback();
    void this.loadHelper();
    void this.loadCertificates();
    void this.loadMachines();
  }

  private async loadMachines() {
    try {
      this.machines = await api.machines.list();
    } catch {
      this.machines = undefined;
    }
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

      <psm-ai-settings></psm-ai-settings>
      ${this.machines ? this.renderMachines(this.machines) : nothing}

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
        <h2>Helper</h2>
        <p class="hint">
          A small integration that does in Home Assistant what an add-on cannot. It runs integrations
          in processes of their own, so that one that hangs or crashes takes only itself down, and
          loads their updates without a restart. Installing the helper itself needs one.
        </p>
        <p>${this.helperText()}</p>
        ${this.renderHelperNews()}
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

  private renderMachines(all: Machines) {
    return html`
      <div class="card">
        <h2>Other machines</h2>
        <p class="hint">
          An integration can run on another machine, next to the device it is for: a Bluetooth or
          serial adapter in the garage, say. Home Assistant shows it as if it were here.
        </p>
        ${all.machines.map((m) => this.machine(m, all.home_assistant))}
        <h4>Add one</h4>
        <p class="hint" style="margin:0 0 8px">
          It needs Docker. Start this there, and it shows a code (with
          <code>docker logs psm-agent</code>):
        </p>
        ${all.command
          ? html`<textarea readonly rows="5" @focus=${(e: Event) => (e.target as HTMLTextAreaElement).select()}>
${all.command}</textarea
            >`
          : html`<div class="banner warn">
              Home Assistant does not know its own address in the home network. Set it under
              Settings, System, Network.
            </div>`}
        <form @submit=${this.onPair} style="margin-top:12px">
          <div class="grid2">
            <label><span>Name</span><input name="name" required placeholder="Garage" /></label>
            <label><span>Address</span><input name="address" required placeholder="192.168.1.20" /></label>
            <label>
              <span>Port</span>
              <input name="port" type="number" min="1" max="65535" value=${String(all.port)} />
            </label>
            <label>
              <span>Code</span>
              <input name="code" class="mono" required autocomplete="off" spellcheck="false" />
            </label>
          </div>
          <div class="actions">
            <button class="primary" ?disabled=${this.busy} type="submit">Add</button>
          </div>
        </form>
      </div>
    `;
  }

  private machine(one: Machine, version: string) {
    const other = one.home_assistant && one.home_assistant !== version;
    return html`
      <div style="margin:14px 0">
        <div class="row">
          <h3 class="grow">${one.name}</h3>
          <span class="pill ${one.problem ? "bad" : other ? "warn" : "ok"}">
            ${one.problem ? "does not answer" : other ? "other version" : "ready"}
          </span>
          <button
            class="small"
            ?disabled=${this.busy || one.used_by.length > 0}
            title=${one.used_by.length ? `${one.used_by.join(", ")} runs there` : ""}
            @click=${() => this.onForget(one)}
          >
            Remove
          </button>
        </div>
        <p class="hint" style="margin:2px 0 0">
          ${one.address}:${one.port}${one.used_by.length ? `, runs ${one.used_by.join(", ")}` : ""}
          ${one.problem ? html`<br />${one.problem}` : nothing}
          ${other
            ? html`<br />It has Home Assistant ${one.home_assistant} and needs ${version}, the same
                as here. Remove the container there and start it again with the command below. It
                stays paired.`
            : nothing}
        </p>
      </div>
    `;
  }

  private onPair(event: SubmitEvent) {
    event.preventDefault();
    const form = event.target as HTMLFormElement;
    const data = new FormData(form);
    const text = (name: string) => String(data.get(name) ?? "").trim();
    void this.run(async () => {
      const name = text("name");
      this.machines = await api.machines.pair({
        name,
        address: text("address"),
        port: Number(text("port")),
        code: text("code"),
      });
      this.notice = `${name} is paired. Choose it in the details of an integration.`;
      form.reset();
    });
  }

  private onForget(one: Machine) {
    void this.run(async () => {
      this.machines = await api.machines.forget(one.name);
      this.notice = `Removed ${one.name}`;
    });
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
      case "ready":
        return `Active (helper ${h.running_version}); version ${h.bundled_version} starts with Home Assistant's next restart.`;
      default:
        return "Not installed: integrations run inside Home Assistant, and their updates need a restart.";
    }
  }

  /** What there is to know beyond whether it runs. */
  private renderHelperNews() {
    const h = this.helper;
    if (!h) return nothing;
    const review = h.review && !h.review.known ? h.review : null;
    return html`
      ${h.missing.length
        ? html`<div class="banner bad">
            Does not work with this version of Home Assistant:
            <ul style="margin:4px 0 0; padding-left:18px">
              ${h.missing.map((m) => html`<li>${m}</li>`)}
            </ul>
          </div>`
        : nothing}
      ${h.inside.length
        ? html`<div class="banner warn">
            ${h.inside.join(", ")}: inside Home Assistant until the next version of it or of the
            helper, where nothing limits what they do.
          </div>`
        : nothing}
      ${review
        ? html`<div class="banner warn">
            What integrations may use of Home Assistant was reviewed for
            ${review.made_for.join(" and ")}, and this is ${review.home_assistant}.
            ${review.changed
              ? html`The code behind ${review.changed} of the reviewed functions and actions has
                  changed since. They go on working.`
              : nothing}
            What is new in it stays refused until an update of this add-on, or until you allow it.
          </div>`
        : nothing}
    `;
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
