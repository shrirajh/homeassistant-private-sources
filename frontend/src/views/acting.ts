import { LitElement, html, nothing } from "lit";
import { state } from "lit/decorators.js";
import { ApiError, type InstallResult, type Repo } from "../api";
import { base, permission, tokens } from "../styles";

export function said(err: unknown): string {
  if (!(err instanceof ApiError)) return String(err);
  return `${err.message}${err.detail ? ` (${err.detail})` : ""}`;
}

export function installed(repo: Repo, result: InstallResult): string {
  if (result.reloaded) {
    return `Installed ${repo.slug} and loaded it, no restart needed${result.reload_note ? `. ${result.reload_note}` : ""}`;
  }
  if (repo.category !== "integration") return `Installed ${repo.slug}`;
  return `Installed ${repo.slug}. ${result.reload_note ?? "Restart Home Assistant to load it."}`;
}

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
  | { page: "review"; id: string; ref?: string; inside?: boolean };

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

  protected go(to: Going) {
    this.dispatchEvent(new CustomEvent("go", { detail: to, bubbles: true, composed: true }));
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

  protected renderSaid() {
    return html`
      ${this.error ? html`<div class="banner bad" role="alert">${this.error}</div>` : nothing}
      ${this.notice ? html`<div class="banner ok" role="status">${this.notice}</div>` : nothing}
    `;
  }
}
