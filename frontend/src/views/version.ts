import { html, nothing, svg } from "lit";
import type { Names, Repo } from "../api";

const TAG = svg`<path d="M2 2h5.5l6.5 6.5-5.5 5.5L2 7.5z"/><circle cx="5.2" cy="5.2" r="0.9"/>`;
const BRANCH = svg`<circle cx="4.5" cy="3.5" r="1.8"/><circle cx="4.5" cy="12.5" r="1.8"/><circle cx="11.5" cy="5" r="1.8"/><path d="M4.5 5.3v5.4M11.5 6.8c0 2.6-3 2.4-7 3.9"/>`;

interface Named {
  kind: "tag" | "branch";
  name: string;
  /** How many commits it is behind that branch. */
  behind?: number;
}

type Known = Pick<Repo, "follows" | "names">;

/** What a commit goes by: its tag, and its branch if that is what is followed or all there is. */
function called(repo: Known, sha: string | null): Named[] {
  const names = sha ? repo.names[sha] : undefined;
  if (!names) return [];
  const found: Named[] = names.tags.slice(0, 1).map((name) => ({ kind: "tag", name }));
  if (names.behind) found.push({ kind: "branch", name: names.behind.branch, behind: names.behind.by });
  else if (names.branches.length && (repo.follows || !found.length)) {
    found.push({ kind: "branch", name: names.branches[0] });
  }
  return found;
}

const inWords = (one: Named) => (one.behind ? `${one.name}, ${one.behind} behind` : one.name);

/** All that is known about it, for whoever points at it. */
function about(sha: string, names: Names): string {
  const some = [`Commit ${sha}`];
  if (names.tags.length) some.push(`Tagged ${names.tags.join(", ")}`);
  if (names.branches.length) some.push(`Newest commit of ${names.branches.join(", ")}`);
  if (names.behind) {
    const { branch, by } = names.behind;
    some.push(`${branch} has ${by === 1 ? "one newer commit" : `${by} newer commits`}`);
  }
  return some.join("\n");
}

/** A version by its tag or branch first and then the commit. The label is for one of which no more
 * is known. */
export function renderVersion(repo: Known, sha: string | null, label: string | null) {
  const names = sha ? repo.names[sha] : undefined;
  if (!sha || !names) return html`<span class="version">${label ?? ""}</span>`;
  return html`<span class="version" title=${about(sha, names)}>${called(repo, sha).map(
    (one) => html`<span class="one"
        ><svg viewBox="0 0 16 16" role="img" aria-label=${one.kind}>${one.kind === "tag" ? TAG : BRANCH}</svg
        ><span class="name">${one.name}</span>${one.behind ? ` ${one.behind} behind` : nothing}</span
      > `,
  )}<span class="sha">${sha.slice(0, 7)}</span></span>`;
}

/** The same in a sentence. */
export function version(repo: Known, sha: string | null, label: string | null): string {
  const names = called(repo, sha).map(inWords);
  if (!sha || !names.length) return label ?? "";
  return `${names.join(", ")} (${sha.slice(0, 7)})`;
}

/** Whether it stays where somebody has put it, or what it goes along with. */
export function tracking(repo: Repo): string {
  if (repo.ref_kind === "branch") return `Follows ${repo.pinned_ref ?? repo.follows ?? "the default branch"}`;
  if (!repo.pinned) return "Follows releases";
  const there = repo.installed_ref ? repo.names[repo.installed_ref] : undefined;
  const isThere = repo.pinned_ref === repo.installed_ref || there?.tags.includes(repo.pinned_ref ?? "");
  return isThere ? "Pinned" : `Pinned to ${repo.pinned_label ?? repo.pinned_ref}`;
}

export function renderTracking(repo: Repo) {
  if (!repo.installed) return nothing;
  const why = repo.pinned
    ? "It stays at this version until you say otherwise. Newer ones are only reported."
    : `${repo.ref_kind === "branch" ? "Each new commit of the branch" : "Each new release"} is ${
        repo.auto_update ? "installed by itself" : "offered as an update"
      }.`;
  return html`<span class="pill plain" title=${why}>${tracking(repo)}</span>`;
}
