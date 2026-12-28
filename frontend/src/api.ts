export interface VaultStatus {
  passphrase_set: boolean;
  unlocked: boolean;
  failed_attempts: number;
  retry_after: number;
  kdf_n: number | null;
  auto_lock_minutes: number;
  recovery_made_at: string | null;
  lost: number;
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
  lost: boolean;
  repos: {
    id: string;
    host: string;
    owner: string;
    name: string;
    last_checked: string | null;
    last_error: string | null;
    /** Where its deploy keys are, if the host is a known one. */
    keys_url: string | null;
  }[];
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
  /** What is odd in its code and new, as far as that was read. */
  stands_out?: string[];
}

/** What people call a commit. */
export interface Names {
  /** The newest first. */
  tags: string[];
  /** Those that end there, the one that is followed first. */
  branches: string[];
  /** That the branch that is followed has gone on from it, and by how many commits. */
  behind: { branch: string; by: number } | null;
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
  /** Whether that is all about other parts of the repository. */
  changes_nothing: boolean;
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
  /** Whether it is somebody's own, and trusted like themselves. Null if nobody has said so. */
  own: boolean | null;
  /** The branch that it follows, if it does. */
  follows: string | null;
  /** Of the commits that are installed, on offer and held back. */
  names: Record<string, Names>;
}

/** How far the reading of some code is. */
export interface Reading {
  doing: string;
  /** Of the packages that come along, or of the bytes of its own code. */
  done: number;
  of: number;
  what: "packages" | "code";
}

export type Reach = "all" | "listed" | "none";

/** What an integration may do in its process. */
export interface Access {
  permissions: string[];
  devices: string[];
  network: { internet: Reach; lan: Reach; hosts: string[] };
  /** Some of what is kept from everybody otherwise. */
  shares?: Partial<Shares>;
  see?: Scope;
  control?: Scope;
  /** What somebody has said no to, by name. */
  refused?: string[];
}

export type Side = "none" | "list" | "all";
export type RuleBy = "entity" | "area" | "label" | "type" | "integration";
export type Rule = ["allow" | "deny", RuleBy, string];

/** Which entities: those of Home Assistant's own integrations, and those of other extensions. */
export interface Scope {
  ha: Side;
  ext: Side;
  rules: Rule[];
  /** Kinds that "all" does not mean unless they are named. */
  sens: string[];
}

export type AllowedBy = Record<string, string | boolean>;
/** What holds an extension to its permissions, or says that it wants one. */
export type How = "enforced" | "tried" | "guessed" | "declared" | "none";

/** One of the permissions, as the add-on describes it. */
export interface PermissionInfo {
  id: string;
  group: string;
  name: string;
  what: string;
  warns: string;
  /** What there is to choose. */
  kind: "" | "entities" | "names" | "hosts" | "topics" | "files" | "devices";
  share: string;
}

/** Where something was found in the code. */
export interface Place {
  file: string;
  line: number | null;
  column: number | null;
  why: string | null;
  package: string | null;
}

export interface Item {
  text: string;
  by?: RuleBy;
  never?: boolean;
  write?: boolean;
  /** Home Assistant does what is in there. */
  orders?: boolean;
  allowed_by?: AllowedBy;
}

/** Something that it wants and that nobody has decided on. */
export interface Ask {
  id?: string;
  name: string;
  allowed_by: AllowedBy;
  opens: string | null;
  how: How;
  wanted?: string[];
  times?: number;
  what?: string;
  places?: Place[];
  suggested?: "allow" | "deny" | "choose";
}

/** One permission of one extension. */
export interface Entry {
  id: string;
  kind: PermissionInfo["kind"];
  state: "allowed" | "asking" | "denied" | "never";
  wide: boolean;
  items: Item[];
  how: How;
  asking: Ask[];
  denied: string[];
  used: number | null;
  /** Of those about entities. */
  scope: Scope | null;
}

export interface Flag {
  name: string;
  means: string;
  places: Place[];
  /** It has tried this while it was running, and was refused. */
  tried?: boolean;
  count?: number;
  examples?: string[];
}

/** Something about some lines, as language servers say it to editors. */
export interface Diagnostic {
  range: { start: { line: number; character: number }; end: { line: number; character: number } };
  /** 1 is the worst. */
  severity: 1 | 2 | 3 | 4;
  /** `code` for what was found by reading the code, `ai` for what a language model says. */
  source: "code" | "ai";
  code: string;
  message: string;
  data: {
    file: string;
    package: string | null;
    details: string | null;
    means?: string;
    quote?: string;
    sure?: "yes" | "partly" | "no";
    about?: string | null;
    about_means?: string | null;
    doubts?: string[];
  };
}

export interface AiReview {
  progress: {
    sha: string;
    state: "waiting" | "running" | "paused" | "done" | "failed";
    why: string | null;
    units: number;
    done: number;
    now: string[];
    findings: number;
    missed: { file: string; why: string }[];
  } | null;
  findings: Diagnostic[];
  files: { file: string; summary: string; unsure: string; doubts: string[] }[];
  doubts: string[];
  model: string | null;
  /** Of the code that it was to read, and has. */
  lines: number;
  seen: number;
  unread: string[];
  units: number;
  looked_at: number;
}

/** What an extension takes of the machine: a share of one processor in percent, and bytes. */
export interface Use {
  name: string;
  running: boolean;
  machine: string | null;
  processes: number | null;
  cpu: number | null;
  memory: number | null;
  disk: number | null;
  /** Whether all of its files were counted. */
  whole: boolean;
  unusual: { kind: "cpu" | "memory" | "disk"; text: string }[];
  /** What it hardly ever was above, once it has been there for some days. */
  usual: { cpu: number | null; memory: number | null; disk: number | null };
  /** By the hour: when, processor, memory. */
  week: [number, number | null, number | null][];
}

export interface Uses {
  machine: { processors?: number; free?: number; disk?: number; memory?: number };
  extensions: Record<string, Use>;
}

/** What an extension logs as an error since something was changed, and did not before. */
export interface NewErrors {
  name: string;
  why: string;
  errors: {
    key: string;
    logger: string;
    place: string;
    message: string;
    trouble: string;
    first: number;
    last: number;
    times: number;
    why: string;
  }[];
}

export type Range = "day" | "week" | "months" | "years";

export interface UseOver {
  from: number;
  to: number;
  /** Seconds that one point is about. */
  span: number;
  /** When, processor, memory, disk. */
  points: [number, number | null, number | null, number | null][];
}

/** A version of Home Assistant or its system, and how far it is with looking through the next one. */
export interface Ahead {
  what: "core" | "os";
  name: string;
  installed: string | null;
  newest: string | null;
  /** None if there is nothing new. */
  state: "open" | "comparing" | "reading" | "paused" | "done" | null;
  before?: string;
  after?: string;
  /** What went wrong the last time. */
  why?: string | null;
  compared?: boolean;
  at_once?: boolean;
  links?: { text: string; url: string }[];
  units?: number;
  done?: number;
  now?: string[];
}

export interface AheadSettings {
  on: boolean;
  from: number;
  to: number;
  /** Whether a server is set up, and what time it is there. */
  ai: boolean;
  clock: string;
}

/** Something that is different in a new version. */
export interface Change {
  name: string;
  kind: "new" | "changed" | "new file";
  part: "function" | "file";
  file: string;
  lines: [number, number];
  items: string[];
  risks: string[];
  findings: Diagnostic[];
  summary: string;
  unsure: string;
  doubts: string[];
  missed: string | null;
  listed: boolean;
  group: "risks" | "noted" | "missed" | "plain";
  todo: boolean;
  has_diff: boolean;
}

export interface AiSettings {
  url: string | null;
  model: string | null;
  room: number | null;
  thinking: boolean | null;
  always: boolean;
  has_key: boolean;
  /** Whether what it runs with is there. */
  can: boolean;
}

/** One extension with all permissions, as they are for it. */
export interface Overview {
  id: string;
  slug: string;
  name: string;
  category: string;
  version: string | null;
  how: How;
  note: string | null;
  /** What Home Assistant calls it. */
  domains: string[];
  permissions: Entry[];
  blocked: Question[];
  flags: Flag[];
  inside: string[];
  /** Whether its code has been read. */
  read: boolean;
  own: boolean;
  /** It is being read, and this is what is known so far. */
  reading: Reading | null;
}

export interface Entity {
  id: string;
  name: string | null;
  whose: string | null;
  /** Of an extension, and not of Home Assistant's own integrations. */
  ext: boolean;
  areas: string[];
  labels: string[];
  type: string;
  of: string;
  sens: string | null;
  members: string[];
}

/** By what entities can be chosen. */
export interface Choices {
  entities: Entity[];
  areas: { id: string; name: string }[];
  labels: { id: string; name: string }[];
  extensions: { id: string; name: string }[];
}

export interface HistoryEvent {
  at: number;
  domain: string;
  name?: string;
  gained?: string[];
  lost?: string[];
  by?: string | null;
  new?: boolean;
  removed?: boolean;
}

/** The shares that are lists of names. */
export type NamedShare =
  | "secrets"
  | "storage"
  | "integrations"
  | "calls"
  | "actions"
  | "starts"
  | "hears"
  | "topics"
  | "native"
  | "loads";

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
  /** Scripts, scenes and automations, and `event:` or `tag:` with a name. */
  starts: string[];
  /** Events of others. */
  hears: string[];
  /** MQTT topics, with + and #. */
  topics: string[];
  /** Packages whose compiled code runs, "its own files" for that of the extension itself, and "in
   * memory" for what is put together there. */
  native: string[];
  /** What stored data may call while it is loaded, by its place in Python. */
  loads: string[];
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
  /** Of this commit and the one that is installed. */
  names: Record<string, Names>;
  /** A declaration that is held to, as add-ons have, and not a reading. */
  exact: boolean;
  /** Read before it is old enough to be installed. */
  early: boolean;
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
    /** Who asks for it, unless it is the extension itself. */
    by?: string[];
    /** Home Assistant has it already, so it is not installed. */
    there: boolean;
  }[];
  suggested: Access;
  asks_for_more: string[];
  /** What is in its pages and cards that most do not have. */
  flags: Flag[];
  /** The version that is installed, if this is another one. */
  installed: string | null;
  /** What nobody has said yes or no to. */
  decisions: Ask[];
  /** Since the version that is installed. */
  changed: {
    packages: { name: string; from: string | null; to: string | null }[];
    gone: string[];
    flags: Flag[];
  } | null;
  changed_files: { path: string; how: "added" | "changed" | "removed" }[];
  source_files: string[];
}

export interface AccessOptions {
  groups: { id: string; title: string }[];
  permissions: PermissionInfo[];
  /** Kinds of entities that are only included if they are named. */
  kinds: Record<string, string>;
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
  state: "not_installed" | "restart_needed" | "active" | "outdated" | "ready";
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
  /** All of it was there already. */
  unchanged: boolean;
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
  reading?: string[];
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

let away = false;

/** Tells the page that Home Assistant does not answer, or does so again. */
function setAway(now: boolean) {
  if (now === away) return;
  away = now;
  window.dispatchEvent(new CustomEvent("psm-away", { detail: now }));
}

/** All of this comes by way of Home Assistant, which is not there while it starts. Whoever only
 * wants to see something waits for that. */
async function reach(path: string, method: string, body?: unknown): Promise<[Response, string]> {
  for (let tries = 0; ; tries++) {
    let trouble = "";
    try {
      const response = await fetch(path, {
        method,
        headers: { "Content-Type": "application/json" },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
      const text = await response.text();
      // From the way here, and not from the add-on, which says it in its own words.
      if (![502, 503, 504].includes(response.status) || text.startsWith("{")) {
        setAway(false);
        return [response, text];
      }
      trouble = response.statusText;
    } catch (err) {
      trouble = String(err);
    }
    setAway(true);
    if (method !== "GET" || tries > 60) {
      throw new ApiError(
        0,
        "Away",
        method === "GET"
          ? "Home Assistant does not answer"
          : "Home Assistant did not answer, so it is not known whether this was done. Look again in a minute",
        tries > 60 ? trouble : undefined,
      );
    }
    await new Promise((done) => setTimeout(done, Math.min(500 * (tries + 1), 3000)));
  }
}

async function request<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const [response, text] = await reach(path, method, body);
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

function query(values: Record<string, string | null | undefined>): string {
  const found = Object.entries(values).filter((pair): pair is [string, string] => !!pair[1]);
  return new URLSearchParams(found).toString();
}

export interface Theme {
  name: string | null;
  dark: boolean;
  variables: Record<string, string>;
}

async function readUp<T extends object>(
  id: string,
  ref?: string,
  tell?: (reading: Reading) => void,
  quick = false,
): Promise<T> {
  const asked = new URLSearchParams({ ...(ref ? { ref } : {}), ...(quick ? { quick: "1" } : {}) });
  for (;;) {
    const found = await request<T | { reading: Reading }>(`api/repos/${id}/review?${asked}`);
    if (!("reading" in found)) return found;
    tell?.(found.reading);
    await new Promise((done) => setTimeout(done, 300));
  }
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
    recoveryCode: () => request<VaultStatus & { code: string }>("api/vault/recovery-code", "POST"),
    recover: (code: string) =>
      request<VaultStatus & { recovered: number }>("api/vault/recover", "POST", { code }),
  },

  credentials: {
    list: () => request<Credential[]>("api/credentials"),
    create: (payload: Record<string, unknown>) =>
      request<Credential>("api/credentials", "POST", payload),
    remove: (id: string) => request<{ deleted: boolean }>(`api/credentials/${id}`, "DELETE"),
    rotate: (id: string) => request<Credential>(`api/credentials/${id}/rotate`, "POST"),
    rename: (id: string, label: string) =>
      request<Credential>(`api/credentials/${id}/label`, "PUT", { label }),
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
    /** ``quick`` is for one's own: nobody has looked at it. */
    install: (id: string, ref?: string, access?: Access, quick = false) =>
      request<InstallResult>(`api/repos/${id}/install`, "POST", { ref, access, quick }),
    /** Says how far it is for as long as the code is being read. */
    review: (id: string, ref?: string, tell?: (reading: Reading) => void) => readUp<Review>(id, ref, tell),
    /** As much of it as has to be read before one's own is installed. */
    prepare: (id: string, ref?: string, tell?: (reading: Reading) => void) =>
      readUp<{ version: string }>(id, ref, tell, true),
    setOwn: (id: string, own: boolean) =>
      request<{ repo: Repo; note: string | null }>(`api/repos/${id}/own`, "PUT", { own }),
    process: (id: string) => request<Record<string, Process>>(`api/repos/${id}/process`),
    processes: () => request<Record<string, Record<string, Process>>>("api/processes"),
    allow: (id: string, allowed_by: AllowedBy[]) =>
      request<{ repo: Repo; note: string | null }>(`api/repos/${id}/allow`, "POST", { allowed_by }),
    refuse: (id: string, names: string[], refused = true) =>
      request<Repo>(`api/repos/${id}/refuse`, "POST", { names, refused }),
    permissions: (id: string) => request<Overview>(`api/repos/${id}/permissions`),
    source: (id: string, place: Pick<Place, "file" | "package">, ref?: string) =>
      request<{ sha: string; file: string; text: string }>(
        `api/repos/${id}/source?${query({ file: place.file, package: place.package, ref })}`,
      ),
    report: (id: string, ref?: string, finding?: string) =>
      request<{ text: string; findings: string[]; private: boolean }>(
        `api/repos/${id}/report?${query({ ref, finding })}`,
      ),
    ai: (id: string, ref?: string) => request<AiReview>(`api/repos/${id}/ai?${query({ ref })}`),
    beginAi: (id: string, ref?: string) => request<unknown>(`api/repos/${id}/ai?${query({ ref })}`, "POST"),
    pauseAi: (id: string, ref?: string) => request<unknown>(`api/repos/${id}/ai/pause?${query({ ref })}`, "POST"),
    diagnostics: (id: string, ref?: string) =>
      request<{ sha: string; diagnostics: Diagnostic[] }>(`api/repos/${id}/diagnostics?${query({ ref })}`),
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
  choices: () => request<Choices>("api/access/choices"),
  history: () => request<HistoryEvent[]>("api/access/history"),
  permissions: () => request<Overview[]>("api/permissions"),

  ai: {
    settings: () => request<AiSettings>("api/ai"),
    save: (payload: Record<string, unknown>) => request<AiSettings>("api/ai", "PUT", payload),
    models: (url: string, key: string) =>
      request<{ url: string; models: string[] }>("api/ai/models", "POST", { url, key }),
  },

  usage: {
    about: () => request<Uses>("api/usage"),
    over: (domain: string, range: Range) =>
      request<UseOver>(`api/usage/${encodeURIComponent(domain)}?${query({ range })}`),
  },

  errors: {
    about: () => request<Record<string, NewErrors>>("api/errors"),
    known: (domain: string) =>
      request<Record<string, NewErrors>>(`api/errors/${encodeURIComponent(domain)}/known`, "POST", {}),
  },

  ahead: {
    about: () => request<{ settings: AheadSettings; versions: Ahead[] }>("api/ahead"),
    save: (payload: Pick<AheadSettings, "on" | "from" | "to">) =>
      request<AheadSettings>("api/ahead", "PUT", payload),
    go: (what: string, how: "now" | "pause" | "on") =>
      request<Ahead[]>(`api/ahead/${what}`, "POST", { do: how }),
    details: (what: string) =>
      request<{ entries: Change[]; rest: Record<string, string[]> }>(`api/ahead/${what}`),
    difference: (what: string, name: string) =>
      request<{ diff: string }>(`api/ahead/${what}/difference?${query({ name })}`),
    report: (what: string, all = false) =>
      request<{ text: string }>(`api/ahead/${what}/report?${query({ all: all ? "1" : undefined })}`),
  },

  machines: {
    list: () => request<Machines>("api/machines"),
    pair: (payload: { name: string; address: string; port: number; code: string }) =>
      request<Machines>("api/machines", "POST", payload),
    forget: (name: string) =>
      request<Machines>(`api/machines/${encodeURIComponent(name)}`, "DELETE"),
  },

  hacs: {
    list: () => request<{ present: boolean; name?: string; repositories: HacsRepository[] }>("api/hacs"),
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
