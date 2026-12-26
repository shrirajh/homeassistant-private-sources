export interface VaultStatus {
  passphrase_set: boolean;
  unlocked: boolean;
  failed_attempts: number;
  retry_after: number;
  kdf_n: number | null;
  auto_lock_minutes: number;
}

export type Tier = "unattended" | "protected";

export interface Credential {
  id: string;
  label: string;
  kind: "ssh" | "token";
  tier: Tier;
  username: string | null;
  public_key: string | null;
  fingerprint: string | null;
  created_at: string;
  repo_count: number;
}

export interface AgeException {
  sha: string;
  note: string | null;
  added_at: string;
}

export interface HeldBack {
  version: string;
  sha: string | null;
  eligible_at: string | null;
}

export interface Repo {
  id: string;
  url: string;
  host: string;
  owner: string;
  name: string;
  slug: string;
  category: string;
  credential_id: string | null;
  ref_kind: string;
  pinned_ref: string | null;
  /** Held at one tag or commit; automatic updates never move it. */
  pinned: boolean;
  /** The pin as shown, e.g. "v1.2.3 (3f1469c)" for a commit. */
  pinned_label: string | null;
  installed_ref: string | null;
  installed_version: string | null;
  available_version: string | null;
  available_ref: string | null;
  auto_update: boolean;
  hot_reload: boolean;
  installed: boolean;
  update_available: boolean;
  /** Minimum release age in days, null when off. */
  min_age_days: number | null;
  age_exceptions: AgeException[];
  /** The newest release the minimum age is holding back, if any. */
  held_back: HeldBack | null;
  last_checked: string | null;
  last_error: string | null;
  /** Whether it is to run in a process of its own, whether it does, and if not, why. */
  isolated: boolean;
  isolation_active: boolean;
  isolation_note: string | null;
  access: Access | null;
  /** The other machine that it runs on, if any. */
  machine: string | null;
}

export type Reach = "all" | "listed" | "none";

/** What an integration may do in its process. */
export interface Access {
  permissions: string[];
  devices: string[];
  network: { internet: Reach; lan: Reach; hosts: string[] };
  /** Some of what is kept from everybody otherwise. */
  shares?: Partial<Shares>;
}

/** The shares that are lists of names. */
export type NamedShare = "secrets" | "storage" | "integrations" | "calls" | "actions";

export interface Shares {
  /** From the configuration folder, or whole for others. */
  files: { path: string; write: boolean }[];
  /** Of secrets.yaml, by name. */
  secrets: string[];
  /** What others have stored, by the name of the file in .storage. */
  storage: string[];
  /** Whose settings and objects. */
  integrations: string[];
  /** Functions of Home Assistant's that nobody has reviewed yet, by their place. */
  calls: string[];
  /** Actions that are not among those that every integration may call. */
  actions: string[];
  /** In place of the configuration folder that everybody shares. */
  own_folder: boolean;
}

/** What it wanted and was not given, by what would allow it. */
export interface Question {
  name: string;
  /** Empty if nothing allows it. */
  allowed_by: Record<string, string | boolean>;
  opens: string | null;
  wanted: string[];
  times: number;
  /** Somebody has said no to it. */
  settled: boolean;
}

/** What Home Assistant has set up for an integration. */
export interface Entries {
  entries: { entry_id: string; domain: string; title: string; entities: number }[];
  /** Whether it has something to do of its own when one of these is removed. */
  cleans_up: boolean;
}

export interface Finding {
  name: string;
  places: string[];
  /** For permissions and devices: what they open. */
  opens?: string;
}

/** What was found in the code of a release, by reading it. */
export interface Review {
  version: string;
  sha: string;
  /** A declaration that is held to, as add-ons have, and not a reading. */
  exact: boolean;
  permissions: Finding[];
  devices: Finding[];
  /** Libraries that Home Assistant may use as well, and that it changes while it runs. */
  changes: Finding[];
  hosts: Finding[];
  /** Files that are kept from everybody otherwise. */
  files: Finding[];
  /** Others whose settings or objects it goes for. */
  integrations: Finding[];
  network: Finding[];
  programs: Finding[];
  /** What it does that works in Home Assistant's own process only. */
  inside: Finding[];
  unclear: Finding[];
  uses: Finding[];
  rights: Finding[];
  packages: {
    name: string;
    version: string | null;
    pinned: boolean;
    problem: string | null;
    uploaded: string | null;
  }[];
  suggested: Access;
  asks_for_more: string[];
}

export interface AccessOptions {
  permissions: Record<string, string>;
  devices: Record<string, string>;
  /** What there is to share, by its name. */
  names: Partial<Record<NamedShare, string[]>>;
}

export interface Process {
  running: boolean;
  machine: string | null;
  pid: number | null;
  memory: number | null;
  not_confined: string[];
  ended: { why: string; at: number } | null;
  asked: Question[];
}

export interface Machine {
  name: string;
  address: string;
  port: number;
  home_assistant?: string;
  problem: string | null;
  used_by: string[];
}

export interface Machines {
  machines: Machine[];
  home_assistant: string;
  port: number;
  command: string | null;
}

export interface HacsRepository {
  id: string;
  full_name: string;
  category: string;
  version: string | null;
  supported: boolean;
  ours: boolean;
}

export interface HelperStatus {
  state: "not_installed" | "restart_needed" | "active" | "outdated";
  bundled_version: string | null;
  installed_version: string | null;
  running_version: string | null;
  /** Whether it is recent enough to run integrations in processes of their own. */
  isolates: boolean;
  /** What does not work with this Home Assistant, in words. */
  missing: string[];
  /** Integrations that run inside Home Assistant for now, for they cannot run apart. */
  inside: string[];
  /** How the list of what extensions may use fits the Home Assistant that is running. */
  review: {
    home_assistant: string;
    made_for: string[];
    known: boolean;
    gone: number;
    /** Null until that has been found out. */
    changed: number | null;
  } | null;
  /** A version of Home Assistant that is on offer, and that this add-on was not made for. */
  untried: string | null;
}

export interface Certificate {
  fingerprint: string;
  title: string;
  subject: string;
  issuer: string;
  not_after: string;
  /** Whether the running Home Assistant trusts it; null when that is not known. */
  trusted: boolean | null;
}

export interface InstallResult {
  files: number;
  domain: string | null;
  reloaded: boolean;
  reload_note: string | null;
  repo: Repo;
}

export interface GitRef {
  name: string;
  kind: string;
  sha: string;
  /** When the add-on first saw this ref at this commit. */
  first_seen?: string | null;
  /** The host's publication date of a release of this tag. */
  published_at?: string | null;
  /** When the commit's age clock starts, and on what evidence. */
  since?: string | null;
  source?: "release" | "observed" | null;
  age_days?: number | null;
  eligible?: boolean;
  eligible_at?: string | null;
  exempt?: boolean;
}

export interface Release {
  tag: string;
  name: string | null;
  body: string | null;
  prerelease: boolean;
  published_at: string | null;
}

export interface UpdateSummary {
  checked: number;
  skipped_locked: number;
  updates: string[];
  upgraded: string[];
  held_back?: string[];
  /** Updates that were not installed because they want more than they were given. */
  asking?: Record<string, string[]>;
  failed: Record<string, string>;
}

export interface HostKey {
  line: string;
  type: string;
  fingerprint: string;
}

export interface Info {
  version: string;
  dev_mode: boolean;
  supervisor: boolean;
  ingress_base: string;
}

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
    readonly detail?: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const response = await fetch(path, {
    method,
    headers: { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  const text = await response.text();
  let payload: Record<string, unknown> = {};
  if (text) {
    try {
      payload = JSON.parse(text);
    } catch {
      payload = { error: text.slice(0, 200) };
    }
  }

  if (!response.ok) {
    throw new ApiError(
      response.status,
      String(payload.code ?? "Error"),
      String(payload.error ?? response.statusText),
      payload.detail ? String(payload.detail) : undefined,
    );
  }
  return payload as T;
}

export interface Theme {
  name: string | null;
  dark: boolean;
  variables: Record<string, string>;
}

export const api = {
  info: () => request<Info>("api/info"),
  theme: (dark: boolean) => request<Theme>(`api/theme?dark=${dark ? 1 : 0}`),

  vault: {
    status: () => request<VaultStatus>("api/vault"),
    setPassphrase: (passphrase: string) =>
      request<VaultStatus>("api/vault/passphrase", "POST", { passphrase }),
    change: (current: string, next: string) =>
      request<VaultStatus>("api/vault/passphrase", "PUT", { current, new: next }),
    remove: (passphrase: string) =>
      request<VaultStatus & { migrated: number }>("api/vault/passphrase", "DELETE", { passphrase }),
    unlock: (passphrase: string) => request<VaultStatus>("api/vault/unlock", "POST", { passphrase }),
    lock: () => request<VaultStatus>("api/vault/lock", "POST"),
  },

  credentials: {
    list: () => request<Credential[]>("api/credentials"),
    create: (payload: Record<string, unknown>) =>
      request<Credential>("api/credentials", "POST", payload),
    remove: (id: string) => request<{ deleted: boolean }>(`api/credentials/${id}`, "DELETE"),
    rotate: (id: string) => request<Credential>(`api/credentials/${id}/rotate`, "POST"),
    setTier: (id: string, tier: Tier) =>
      request<Credential>(`api/credentials/${id}/tier`, "PUT", { tier }),
    test: (id: string, url: string) =>
      request<{ ok: boolean; tags: string[]; branches: string[] }>(
        `api/credentials/${id}/test`,
        "POST",
        { url },
      ),
  },

  repos: {
    list: () => request<Repo[]>("api/repos"),
    add: (payload: Record<string, unknown>) => request<Repo>("api/repos", "POST", payload),
    patch: (id: string, payload: Record<string, unknown>) =>
      request<Repo>(`api/repos/${id}`, "PATCH", payload),
    remove: (id: string, entries = false) =>
      request<{ deleted: boolean; modified: string[] }>(
        `api/repos/${id}?entries=${entries ? 1 : 0}`,
        "DELETE",
      ),
    refs: (id: string) => request<GitRef[]>(`api/repos/${id}/refs`),
    releases: (id: string) => request<Release[]>(`api/repos/${id}/releases`),
    refresh: (id: string) => request<Repo>(`api/repos/${id}/refresh`, "POST"),
    install: (id: string, ref?: string, access?: Access) =>
      request<InstallResult>(`api/repos/${id}/install`, "POST", { ref, access }),
    review: (id: string, ref?: string) =>
      request<Review>(`api/repos/${id}/review${ref ? `?ref=${encodeURIComponent(ref)}` : ""}`),
    process: (id: string) => request<Record<string, Process>>(`api/repos/${id}/process`),
    processes: () => request<Record<string, Record<string, Process>>>("api/processes"),
    allow: (id: string, allowed_by: Question["allowed_by"]) =>
      request<{ repo: Repo; note: string | null }>(`api/repos/${id}/allow`, "POST", { allowed_by }),
    refuse: (id: string, name: string, refused: boolean) =>
      request<Repo>(`api/repos/${id}/refuse`, "POST", { name, refused }),
    entries: (id: string) => request<Entries>(`api/repos/${id}/entries`),
    setAccess: (id: string, access: Access) =>
      request<{ repo: Repo; note: string | null }>(`api/repos/${id}/access`, "PUT", access),
    setMachine: (id: string, machine: string | null) =>
      request<{ repo: Repo; note: string | null }>(`api/repos/${id}/machine`, "PUT", { machine }),
    uninstall: (id: string, entries = false) =>
      request<{ removed: number; missing: number; modified: string[] }>(
        `api/repos/${id}/uninstall`,
        "POST",
        { entries },
      ),
    addException: (id: string, sha: string, note: string) =>
      request<Repo>(`api/repos/${id}/age-exceptions`, "POST", { sha, note }),
    removeException: (id: string, sha: string) =>
      request<Repo>(`api/repos/${id}/age-exceptions/${sha}`, "DELETE"),
  },

  access: () => request<AccessOptions>("api/access"),

  machines: {
    list: () => request<Machines>("api/machines"),
    pair: (payload: { name: string; address: string; port: number; code: string }) =>
      request<Machines>("api/machines", "POST", payload),
    forget: (name: string) =>
      request<Machines>(`api/machines/${encodeURIComponent(name)}`, "DELETE"),
  },

  hacs: {
    list: () => request<{ present: boolean; repositories: HacsRepository[] }>("api/hacs"),
    takeOver: (id: string) =>
      request<{ repo: Repo; modified: string[]; note: string | null }>(
        `api/hacs/${encodeURIComponent(id)}/take-over`,
        "POST",
      ),
  },

  certificates: {
    list: () => request<Certificate[]>("api/certificates"),
    add: (pem: string) => request<Certificate[]>("api/certificates", "POST", { pem }),
    remove: (fingerprint: string) =>
      request<Certificate[]>(`api/certificates/${fingerprint}`, "DELETE"),
  },

  hosts: {
    scan: (host: string, port = 22) =>
      request<{ host: string; port: number; keys: HostKey[] }>("api/hosts/scan", "POST", {
        host,
        port,
      }),
    trust: (lines: string[]) => request<{ added: number }>("api/hosts/trust", "POST", { lines }),
  },

  updates: {
    check: () => request<UpdateSummary>("api/updates/check", "POST"),
  },

  core: {
    restart: () => request<{ restarting: boolean }>("api/core/restart", "POST"),
  },

  helper: {
    status: () => request<HelperStatus>("api/helper"),
    install: () => request<HelperStatus>("api/helper/install", "POST"),
  },
};
