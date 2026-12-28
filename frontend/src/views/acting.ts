import { LitElement, html, nothing } from "lit";
import { state } from "lit/decorators.js";
import { ApiError, api, type InstallResult, type Reading, type Repo } from "../api";
import { ago } from "../permissions";
import { base, permission, tokens } from "../styles";

export function said(err: unknown): string {
  if (!(err instanceof ApiError)) return String(err);
  return `${err.message}${err.detail ? ` (${err.detail})` : ""}`;
}

export function installed(repo: Repo, result: InstallResult): string {
  if (result.reloaded) {
    return `Installed ${repo.slug} and loaded it, no restart needed${result.reload_note ? `. ${result.reload_note}` : ""}`;
  }
  if (result.unchanged) return `Installed ${repo.slug}. Nothing that runs here has changed, so it needs no restart.`;
  if (repo.category !== "integration") return `Installed ${repo.slug}`;
  return `Installed ${repo.slug}. ${result.reload_note ?? "Restart Home Assistant to load it."}`;
}

/** Of an update that is all about other parts of its repository. */
export const SAME =
  "The newer version is the same in everything that is installed here. What has changed is in other parts of the repository.";

export function when(iso: string | null | undefined): string {
  if (!iso) return "unknown";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}

/** Where to go: one of the pages, and what it is about. */
export type Going =
  | { page: "list" | "permissions"; permission?: string }
  | { page: "extension"; id: string; tab?: "permissions" | "source" | "usage"; notice?: string }
  | { page: "review"; id: string; ref?: string; inside?: boolean; notice?: string };

/** When it was last looked whether there is something newer. The add-on's clock has no zone. */
export function checked(repo: Repo): string {
  if (!repo.last_checked) return "never checked";
  return `checked ${ago(new Date(`${repo.last_checked.replace(" ", "T")}Z`).getTime() / 1000)}`;
}

/** How far the reading of some code is. */
export function renderReading(reading: Reading) {
  const part = reading.of ? Math.round((100 * reading.done) / reading.of) : 0;
  return html`<div role="progressbar" aria-valuenow=${part} aria-valuemin="0" aria-valuemax="100" aria-label="Reading its code">
    <div style="height:4px; border-radius:2px; overflow:hidden; background:color-mix(in srgb, var(--psm-accent) 18%, transparent)">
      <div style="height:100%; width:${Math.max(part, 4)}%; background:var(--psm-accent); transition:width 0.3s"></div>
    </div>
    <p class="hint" style="margin:6px 0 0">
      ${reading.doing}${!reading.of
        ? ""
        : reading.what === "code"
          ? `. ${part} % is done`
          : `. ${reading.done} of ${reading.of} packages are done`}
    </p>
  </div>`;
}

/** A page that does something and says how that went. */
export abstract class Acting extends LitElement {
  static styles = [tokens, base, permission];

  @state() protected busy = "";
  @state() protected error = "";
  @state() protected notice = "";

  /** Get everything again, for whatever was done may have changed it. */
  protected abstract load(): Promise<void>;

  connectedCallback() {
    super.connectedCallback();
    void this.begin();
  }

  protected async begin() {
    try {
      await this.load();
    } catch (err) {
      this.error = said(err);
    }
  }

  /** ``replace``: there is no use in coming back to this page. */
  protected go(to: Going, replace = false) {
    this.dispatchEvent(new CustomEvent("go", { detail: { ...to, replace }, bubbles: true, composed: true }));
  }

  protected async act<T>(
    id: string,
    action: () => Promise<T>,
    notice: string | ((result: T) => string),
  ): Promise<T | undefined> {
    this.busy = id;
    this.error = this.notice = "";
    try {
      const result = await action();
      this.notice = typeof notice === "function" ? notice(result) : notice;
      await this.load();
      return result;
    } catch (err) {
      const why = said(err);
      // Some of it may have happened.
      await this.load().catch(() => undefined);
      this.error = why;
      return undefined;
    } finally {
      this.busy = "";
    }
  }

  /** Of the extension that is being updated. */
  @state() protected reading?: Reading;

  /** One's own, without another word. If something that others have made is odd in it, somebody has
   * to look after all. */
  protected async updateNow(repo: Repo): Promise<void> {
    const ref = repo.available_ref ?? undefined;
    this.reading = undefined;
    await this.act(
      repo.id,
      async () => {
        try {
          await api.repos.prepare(repo.id, ref, (reading) => (this.reading = reading));
          this.reading = { doing: "Installing it", done: 0, of: 0, what: "packages" };
          return await api.repos.install(repo.id, ref, undefined, true);
        } catch (err) {
          if (!(err instanceof ApiError) || err.code !== "AsksForMore") throw err;
          this.go({ page: "review", id: repo.id, ref, notice: err.message });
          return undefined;
        }
      },
      (result) => (result ? installed(repo, result) : ""),
    );
    this.reading = undefined;
  }

  protected renderSaid() {
    return html`
      ${this.error ? html`<div class="banner bad" role="alert">${this.error}</div>` : nothing}
      ${this.notice ? html`<div class="banner ok" role="status">${this.notice}</div>` : nothing}
    `;
  }
}
