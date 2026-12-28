"""Repository records and the add, install, update and remove flow."""

from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import json
import logging
import re
import tempfile
from collections.abc import Awaitable, Callable, Collection
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final
from urllib.parse import urlsplit
from uuid import uuid4

from . import isolate
from .access import whole
from .age import (
    ASSET,
    MAX_DAYS,
    AgeBook,
    Sighting,
    Verdict,
    describe_days,
    describe_duration,
    describe_moment,
    parse,
    stamp,
    utcnow,
)
from .content import Category, ContentError, HacsManifest, Plan, PsmManifest, Targets, detect, plan
from .credentials import CredentialStore
from .db import Database
from .gitops import Auth, Git, GitError, Ref
from .hass import HomeAssistant, HomeAssistantError
from .hosts import HostError, Hosts, Release, extract_zip
from .ingress import WHO
from .installer import Installer, InstallResult, RemovalResult, sha256_file
from .permissions import alarms, asks_for_more, decided, open_ones, wants
from .permissions import refuse as refuse_in
from .reading import Reading
from .review import Review, Reviewer, suggest
from .sources import Sources, content_of
from .vault import VaultError

if TYPE_CHECKING:
    from .helper import Helper

_LOGGER = logging.getLogger(__name__)

#: Seconds after which nobody comes back for what was read.
_FORGET: Final = 600.0
#: Of an integration in a process of its own that was installed and does not start.
_WHAT_THEN: Final = (
    "What it was refused is on its page, under Permissions, and it can be moved back into Home "
    "Assistant there."
)

_SCP_LIKE = re.compile(r"^(?:(?P<user>[^@/]+)@)?(?P<host>[^:/]+):(?P<path>.+)$")
_NUMBERS = re.compile(r"\d+")
# A tag that names a version (v1.2.3, 2024.11.0) rather than something else that happens to hold
# digits, such as the "untagged-<hex>" tags draft releases leave behind.
_RELEASE = re.compile(r"[vV]?(\d+(?:\.\d+)*)")
# With something in between (v1.2.0-beta.3) or right after the numbers, as Python's own versions
# have it (v1.2.0b3).
_PRERELEASE = re.compile(
    r"[-+._](?:alpha|beta|rc|dev|pre|snapshot)"
    r"|^[vV]?\d+(?:\.\d+)+(?:alpha|beta|rc|dev|pre|snapshot|[-._]?[abc]\d{1,3}(?!\w))",
    re.IGNORECASE,
)
# What comes first on the way to a release. Anything else is as good as the last of them.
_STAGE = re.compile(r"(dev|snapshot)|(a)|(b)", re.IGNORECASE)
_HEX = re.compile(r"[0-9a-fA-F]{4,40}")
_FULL_SHA = re.compile(r"[0-9a-f]{40}")
_TRY_AGAIN = 600  # seconds, for a package that could not be read
_REPLACED = "Its release archive has been replaced since somebody has looked at it"


#: Distinguishes "this field was not supplied" from "set this field to nothing".
UNSET: object = object()


class RepositoryError(Exception):
    """Something is wrong with a repository record or its contents."""


class UnknownRepository(RepositoryError):
    """No repository with that identifier."""


class TooYoung(RepositoryError):
    """The commit has not been public for the repository's minimum release age."""

    def __init__(self, slug: str, label: str, verdict: Verdict) -> None:
        self.verdict = verdict
        required = describe_days(verdict.min_age_days or 0)
        if verdict.since is None or verdict.age is None or verdict.eligible_at is None:
            message = (
                f"{label} is not on any branch or tag this add-on has seen in {slug}, so how "
                f"long it has been public is unknown, and {slug} requires {required}. Add an "
                f"exception for commit {verdict.sha} to install it anyway."
            )
        else:
            message = (
                f"{label} has been public for {describe_duration(verdict.age)} and {slug} "
                f"requires {required}, so it can be installed from "
                f"{describe_moment(verdict.eligible_at)}. Add an exception for commit "
                f"{verdict.sha} to install it sooner."
            )
        super().__init__(message)

    def as_dict(self) -> dict[str, object]:
        return {
            "sha": self.verdict.sha,
            "min_age_days": self.verdict.min_age_days,
            **self.verdict.as_dict(),
        }


class AsksForMore(RepositoryError):
    """An update wants something that nobody has said it may, or has something odd in it."""

    def __init__(self, slug: str, version: str, more: list[str]) -> None:
        self.slug, self.version, self.more = slug, version, more
        super().__init__(f"{slug} {version} waits for somebody to look at it: {'; '.join(more)}")


class BeingRead(RepositoryError):
    """An update that nobody watches, and that a language model has not been through yet."""


#: Says what speaks against a commit of a repository, or that it is ``BeingRead``.
Ask = Callable[[str, str, Review], Awaitable[list[str]]]


def parse_url(url: str) -> tuple[str, str, str]:
    """Return host, owner and name for https, ssh and scp style git URLs."""
    raw = url.strip().rstrip("/")
    raw = raw.removesuffix(".git")
    if not raw:
        raise RepositoryError("repository URL is empty")

    if raw.startswith("file://"):
        # Local or mounted checkouts have no host, so name them after their path.
        parts = [p for p in urlsplit(raw).path.replace("\\", "/").split("/") if p]
        if not parts:
            raise RepositoryError(f"could not parse {url}")
        return "local", parts[-2] if len(parts) > 1 else "local", parts[-1]

    if "://" in raw:
        parsed = urlsplit(raw)
        host = parsed.hostname or ""
        parts = [p for p in parsed.path.split("/") if p]
    else:
        match = _SCP_LIKE.match(raw)
        if match is None:
            raise RepositoryError(f"could not parse {url}")
        host = match.group("host")
        parts = [p for p in match.group("path").split("/") if p]

    if not host or len(parts) < 2:
        raise RepositoryError(f"could not work out owner and repository from {url}")
    # GitLab allows nested groups, so everything before the last segment is the owner.
    return host, "/".join(parts[:-1]), parts[-1]


def version_key(tag: str) -> tuple:
    """Sort key for tags, newest last. Tags that name a version always sort above tags that do
    not, so the digits in a hash never outrank a real release. A prerelease comes before the
    release of the same numbers."""
    prerelease = _PRERELEASE.search(tag)
    release = _RELEASE.match(tag)
    if release is None:
        return (False, _numbers(tag), 0 if prerelease else 1, 0, [], tag)
    rest = tag[release.end() :]
    stage = 0
    if prerelease:
        found = _STAGE.match(rest.lstrip("-+._"))
        stage = (found and found.lastindex) or 4
    return (True, _numbers(release[1]), 0 if prerelease else 1, stage, _numbers(rest), tag)


def _numbers(text: str) -> list[int]:
    """The numbers in it, where 1.2 is as good as 1.2.0."""
    numbers = [int(n) for n in _NUMBERS.findall(text)]
    while numbers and not numbers[-1]:
        numbers.pop()
    return numbers


def latest_tag(refs: list[Ref], *, allow_prerelease: bool = False) -> str | None:
    tags = [r.name for r in refs if r.kind == "tag"]
    if not allow_prerelease:
        stable = [t for t in tags if not _PRERELEASE.search(t)]
        tags = stable or tags
    return max(tags, key=version_key) if tags else None


def branch_version(branch: str, sha: str) -> str:
    """Identify a branch checkout by its head, so a moving branch changes version."""
    return f"{branch}@{sha[:7]}"


def version_label(ref: str, sha: str, refs: list[Ref]) -> str:
    """How an install of ref, which resolved to sha, is shown.

    A tag stays a tag and a branch gets its head. Anything else, usually a commit, is named
    after the tags that point at it, so a pin reads "v1.2.3 (3f1469c)" rather than a bare hash.
    """
    for r in refs:
        if r.name == ref and r.kind == "tag":
            return ref
    for r in refs:
        if r.name == ref and r.kind == "branch":
            return branch_version(ref, sha)
    tags = sorted(
        {r.name for r in refs if r.kind == "tag" and r.sha == sha}, key=version_key, reverse=True
    )
    return f"{', '.join(tags)} ({sha[:7]})" if tags else sha[:7]


@dataclass(frozen=True)
class Target:
    """What an install puts on disk: the ref as named, the commit it resolved to, and the
    version recorded for it."""

    ref: str
    sha: str
    version: str


@dataclass(frozen=True)
class Availability:
    """What an update would install, and what the minimum release age is holding back."""

    available: Target | None
    held: Target | None = None
    held_until: datetime | None = None


@dataclass(frozen=True)
class AgeException:
    """A commit allowed in before it reaches the repository's minimum release age."""

    sha: str
    note: str | None
    added_at: str

    def as_dict(self) -> dict[str, object]:
        return {"sha": self.sha, "note": self.note, "added_at": self.added_at}


def may(repo: Repo, review: Review | None) -> dict[str, Any]:
    """What it is given in its process."""
    if repo.own:
        return whole((w.by for w in wants(review)) if review is not None else (), repo.access)
    return repo.access or {}


def _compare_versions(left: str, right: str) -> int:
    a, b = version_key(left)[:2], version_key(right)[:2]
    return (a > b) - (a < b)


@dataclass(frozen=True)
class Repo:
    id: str
    url: str
    host: str
    owner: str
    name: str
    category: str
    credential_id: str | None
    ref_kind: str
    pinned_ref: str | None
    installed_ref: str | None
    installed_version: str | None
    available_version: str | None
    available_ref: str | None
    pinned_label: str | None
    auto_update: bool
    hot_reload: bool
    min_age_days: int | None
    held_back_version: str | None
    held_back_ref: str | None
    held_back_until: str | None
    last_observed: str | None
    hacs_json: str | None
    last_checked: str | None
    last_error: str | None
    #: Whether it is to run in a process of its own, whether it does, and if not, why.
    isolated: bool = True
    isolation_active: bool = False
    isolation_note: str | None = None
    #: What it may do there, as the user has it. See access.py.
    access: dict[str, Any] | None = None
    #: The machine that its process runs on, if that is another one.
    machine: str | None = None
    #: Whether it is somebody's own, and trusted like themselves. None if nobody has said so.
    own: bool | None = None
    #: The branch that it follows, if it does, by name also where that is the default one.
    follows: str | None = None
    #: What its commits are called: installed, on offer and held back. See RepositoryStore.called.
    names: dict[str, Any] = field(default_factory=dict)
    #: Two commits, ``installed..available``, that are the same in all that is installed here.
    same: str | None = None
    age_exceptions: tuple[AgeException, ...] = ()

    @property
    def slug(self) -> str:
        return f"{self.owner}/{self.name}"

    @property
    def installed(self) -> bool:
        return self.installed_ref is not None

    @property
    def pinned(self) -> bool:
        """Held at one tag or commit. A branch name in pinned_ref is the branch a rolling
        repository follows, which moves, so that is not a pin."""
        return self.ref_kind == "tag" and bool(self.pinned_ref)

    @property
    def changes_nothing(self) -> bool:
        """Whether the update is all about other parts of the repository."""
        return self.update_available and self.same == f"{self.installed_ref}..{self.available_ref}"

    @property
    def update_available(self) -> bool:
        if not self.installed or not self.available_version:
            return False
        if self.available_ref and self.installed_ref:
            return self.available_ref != self.installed_ref
        return self.available_version != self.installed_version

    def as_dict(self) -> dict[str, object]:
        return {
            "id": self.id,
            "url": self.url,
            "host": self.host,
            "owner": self.owner,
            "name": self.name,
            "slug": self.slug,
            "category": self.category,
            "credential_id": self.credential_id,
            "ref_kind": self.ref_kind,
            "pinned_ref": self.pinned_ref,
            "pinned": self.pinned,
            "pinned_label": self.pinned_label,
            "installed_ref": self.installed_ref,
            "installed_version": self.installed_version,
            "available_version": self.available_version,
            "available_ref": self.available_ref,
            "auto_update": self.auto_update,
            "hot_reload": self.hot_reload,
            "installed": self.installed,
            "update_available": self.update_available,
            "changes_nothing": self.changes_nothing,
            "min_age_days": self.min_age_days,
            "age_exceptions": [e.as_dict() for e in self.age_exceptions],
            "held_back": (
                {
                    "version": self.held_back_version,
                    "sha": self.held_back_ref,
                    "eligible_at": self.held_back_until,
                }
                if self.held_back_version
                else None
            ),
            "last_checked": self.last_checked,
            "last_error": self.last_error,
            "isolated": self.isolated,
            "isolation_active": self.isolation_active,
            "isolation_note": self.isolation_note,
            "access": self.access,
            "machine": self.machine,
            "own": self.own,
            "follows": self.follows,
            "names": self.names,
        }


_SELECT = """
SELECT id, url, host, owner, name, category, credential_id, ref_kind, pinned_ref,
       installed_ref, installed_version, available_version, available_ref, pinned_label,
       auto_update, hot_reload, min_age_days, held_back_version, held_back_ref,
       held_back_until, last_observed, hacs_json, last_checked, last_error, isolated,
       isolation_active, isolation_note, access, machine, own, follows, names, same
  FROM repos
"""


def _to_repo(row, exceptions: tuple[AgeException, ...] = ()) -> Repo:
    return Repo(
        id=row["id"],
        url=row["url"],
        host=row["host"],
        owner=row["owner"],
        name=row["name"],
        category=row["category"],
        credential_id=row["credential_id"],
        ref_kind=row["ref_kind"],
        pinned_ref=row["pinned_ref"],
        installed_ref=row["installed_ref"],
        installed_version=row["installed_version"],
        available_version=row["available_version"],
        available_ref=row["available_ref"],
        pinned_label=row["pinned_label"],
        auto_update=bool(row["auto_update"]),
        hot_reload=bool(row["hot_reload"]),
        min_age_days=row["min_age_days"] or None,
        held_back_version=row["held_back_version"],
        held_back_ref=row["held_back_ref"],
        held_back_until=row["held_back_until"],
        last_observed=row["last_observed"],
        hacs_json=row["hacs_json"],
        last_checked=row["last_checked"],
        last_error=row["last_error"],
        isolated=bool(row["isolated"]),
        isolation_active=bool(row["isolation_active"]),
        isolation_note=row["isolation_note"],
        access=json.loads(row["access"]) if row["access"] else None,
        machine=row["machine"],
        own=None if row["own"] is None else bool(row["own"]),
        follows=row["follows"],
        names=json.loads(row["names"]) if row["names"] else {},
        same=row["same"],
        age_exceptions=exceptions,
    )


def _age_exception(row) -> AgeException:
    return AgeException(sha=row["sha"], note=row["note"], added_at=row["added_at"])


def check_min_age(value: object) -> int | None:
    """min_age_days as stored: None (off) or a whole number of days."""
    if value is None or value is False:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise RepositoryError("min_age_days must be a whole number of days")
    if not 0 <= value <= MAX_DAYS:
        raise RepositoryError(f"min_age_days must be between 0 and {MAX_DAYS}")
    return value or None


class RepositoryStore:
    def __init__(
        self,
        db: Database,
        credentials: CredentialStore,
        git: Git,
        installer: Installer,
        hass: HomeAssistant,
        targets: Targets,
        hosts: Hosts | None = None,
        clock: Callable[[], datetime] = utcnow,
        helper: Helper | None = None,
        reviewer: Reviewer | None = None,
    ) -> None:
        self._db = db
        self._credentials = credentials
        self._git = git
        self._installer = installer
        self._hass = hass
        self._targets = targets
        self._hosts = hosts or Hosts()
        self._clock = clock
        self._helper = helper
        self._reviewer = reviewer
        #: What is being read, by what that is.
        self._readings: dict[str, Reading] = {}

    def list(self) -> list[Repo]:
        exceptions: dict[str, list[AgeException]] = {}
        for row in self._db.all("SELECT * FROM age_exceptions ORDER BY added_at"):
            exceptions.setdefault(row["repo_id"], []).append(_age_exception(row))
        return [
            _to_repo(row, tuple(exceptions.get(row["id"], ())))
            for row in self._db.all(f"{_SELECT} ORDER BY owner, name")
        ]

    def get(self, repo_id: str) -> Repo:
        row = self._db.one(f"{_SELECT} WHERE id = ?", (repo_id,))
        if row is None:
            raise UnknownRepository(f"no repository {repo_id}")
        exceptions = self._db.all(
            "SELECT * FROM age_exceptions WHERE repo_id = ? ORDER BY added_at", (repo_id,)
        )
        return _to_repo(row, tuple(_age_exception(e) for e in exceptions))

    async def add(
        self,
        url: str,
        *,
        credential_id: str | None = None,
        category: Category | None = None,
        ref_kind: str = "tag",
        pinned_ref: str | None = None,
        auto_update: bool = False,
        min_age_days: int | None = None,
        own: bool | None = None,
    ) -> Repo:
        host, owner, name = parse_url(url)
        min_age_days = check_min_age(min_age_days)
        if self._db.one("SELECT 1 FROM repos WHERE url = ?", (url,)):
            raise RepositoryError("that repository is already tracked")

        repo_id = uuid4().hex
        auth = self._auth_for(credential_id)
        await self._git.mirror(repo_id, url, auth)

        if pinned_ref:
            try:
                pinned_ref = await self._normalise_ref(
                    repo_id, f"{owner}/{name}", pinned_ref, ref_kind
                )
            except RepositoryError:
                self._git.forget_mirror(repo_id)
                raise
        ref = pinned_ref or await self._pick_ref(repo_id, ref_kind)
        manifest = await self._manifest(repo_id, ref)
        resolved = category or detect(await self._git.ls_tree(repo_id, ref), manifest)
        if resolved is None:
            self._git.forget_mirror(repo_id)
            raise ContentError(
                "could not work out what this repository contains, choose a category explicitly"
            )

        self._db.execute(
            """INSERT INTO repos
                   (id, url, host, owner, name, category, credential_id, ref_kind, pinned_ref,
                    auto_update, min_age_days, hacs_json, own)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                repo_id,
                url,
                host,
                owner,
                name,
                resolved.value,
                credential_id,
                ref_kind,
                pinned_ref,
                int(auto_update),
                min_age_days,
                json.dumps(manifest.__dict__, default=str),
                None if own is None else int(own),
            ),
        )
        await self._observe(repo_id)
        await self.refresh_available(repo_id)
        _LOGGER.info("Tracking %s/%s as %s", owner, name, resolved.value)
        return self.get(repo_id)

    async def refresh(self, repo_id: str) -> Repo:
        repo = self.get(repo_id)
        try:
            await self._git.mirror(repo_id, repo.url, self._auth_for(repo.credential_id))
            await self._observe(repo_id)
            await self.refresh_available(repo_id)
        except (GitError, RepositoryError) as err:
            self._db.execute(
                "UPDATE repos SET last_checked = datetime('now'), last_error = ? WHERE id = ?",
                (str(err), repo_id),
            )
            raise
        return self.get(repo_id)

    async def available_refs(self, repo_id: str) -> list[Ref]:
        return await self._git.local_refs(repo_id)

    async def ref_ages(self, repo_id: str) -> list[dict[str, object]]:
        """Every tag, the newest version first, and every branch, with how long its commit has
        been public and whether the repository's minimum release age lets it in."""
        repo = self.get(repo_id)
        refs = await self._git.local_refs(repo_id)
        book = self._book(repo, refs)
        tags = sorted(
            (r for r in refs if r.kind == "tag"), key=lambda r: version_key(r.name), reverse=True
        )
        rows = []
        for ref in (*tags, *(r for r in refs if r.kind != "tag")):
            first_seen = book.first_seen(ref.kind, ref.name, ref.sha)
            published = book.published.get(ref.name) if ref.kind == "tag" else None
            rows.append(
                {
                    **ref.as_dict(),
                    "first_seen": stamp(first_seen) if first_seen else None,
                    "published_at": stamp(published) if published else None,
                    **book.verdict(ref.sha).as_dict(),
                }
            )
        return rows

    async def releases(self, repo_id: str) -> list[Release]:
        """Release metadata where the host offers an API, otherwise an empty list."""
        repo = self.get(repo_id)
        if not self._hosts.supports_api(repo.host):
            return []
        try:
            return await self._hosts.releases(
                repo.host, repo.owner, repo.name, self._auth_for(repo.credential_id)
            )
        except HostError as err:
            _LOGGER.info("Release metadata unavailable for %s: %s", repo.slug, err)
            return []

    async def _fetch_zip_release(
        self,
        repo: Repo,
        target: Target,
        manifest: HacsManifest,
        staging: Path,
        workdir: Path,
        book: AgeBook,
    ) -> None:
        """Prefer the published archive, falling back to the git tree when unavailable.

        Releases are looked up by tag name, so a commit pin always installs the git tree."""
        tag = target.ref
        auth = self._auth_for(repo.credential_id)
        try:
            releases = await self._hosts.releases(repo.host, repo.owner, repo.name, auth)
        except HostError as err:
            _LOGGER.info("Could not read releases for %s: %s", repo.slug, err)
            releases = []

        release = next((r for r in releases if r.tag == tag), None)
        asset = None
        if release is not None:
            if manifest.filename:
                asset = next((a for a in release.assets if a.name == manifest.filename), None)
            if asset is None:
                archives = [a for a in release.assets if a.name.endswith(".zip")]
                asset = archives[0] if len(archives) == 1 else None

        if asset is None:
            _LOGGER.info("No release archive for %s at %s, using the git tree", repo.slug, tag)
            await self._git.export(repo.id, target.sha, staging)
            return

        # An archive can be replaced at any time without touching git, so under a minimum
        # release age it has to be old enough too. The host records when it was uploaded.
        uploaded = parse(asset.updated_at)
        if book.enforced and uploaded is not None:
            verdict = book.judge(target.sha, uploaded, ASSET)
            if not verdict.eligible:
                raise TooYoung(repo.slug, f"The release archive {asset.name} of {tag}", verdict)

        archive = workdir / asset.name
        await self._hosts.download(repo.host, asset.url, archive, auth)
        extract_zip(archive, staging)
        _LOGGER.info("Installed %s from release archive %s", repo.slug, asset.name)

    async def look(
        self, repo_id: str, installed: dict[str, str], wait: float
    ) -> tuple[Review | None, Reading | None]:
        """What is installed, as it was read. If that takes longer than ``wait`` seconds, it goes on
        by itself, and this answers with what there is until then."""
        repo = self.get(repo_id)
        if repo.installed_ref is None:
            return None, None
        known = self._reviewed(repo_id, repo.installed_ref)
        if known is not None and (self._reviewer is None or not known.differs(installed)):
            return known, None

        async def work(reading: Reading) -> None:
            if await self.reviewed_now(repo_id, reading) is not None:
                reading.doing = "Reading the packages as they were installed"
                await self.read_installed(repo_id, installed)

        reading = await self._read(f"{repo_id} installed", work, wait)
        if reading.is_done:
            return self.known_review(repo_id), None
        old = self._last_review(repo_id, repo.installed_ref, old=True)
        return known or reading.so_far or old, reading

    async def look_at(
        self, repo_id: str, ref: str | None, wait: float, *, quick: bool = False
    ) -> tuple[Target, Review] | Reading:
        """The same of any version, for somebody to decide on. That takes all of it. ``quick``: to
        install it, where it is decided already, and that takes what an install needs."""
        bare = quick and self._is_trusted_inside(self.get(repo_id))

        async def work(reading: Reading) -> tuple[Target, Review]:
            return await self.review(repo_id, ref, reading, bare=bare)

        reading = await self._read(f"{repo_id} {ref}{' bare' if bare else ''}", work, wait)
        return reading.task.result() if reading.is_done else reading

    async def _read(
        self, what: str, work: Callable[[Reading], Awaitable[Any]], wait: float
    ) -> Reading:
        """In the background, and once at a time. What came of it is there for whoever asks next,
        so that this comes to an end however little they wait."""
        now = self._clock().timestamp()
        for name, one in list(self._readings.items()):
            if one.is_done and now - one.began > _FORGET:
                del self._readings[name]
        if (reading := self._readings.get(what)) is None:
            reading = self._readings[what] = Reading(began=now)
            reading.task = asyncio.create_task(work(reading))
        await asyncio.wait({reading.task}, timeout=wait)
        if reading.is_done:
            self._readings.pop(what, None)
            reading.task.result()  # which says what went wrong
        return reading

    async def close(self) -> None:
        tasks = [r.task for r in self._readings.values() if r.task is not None]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    def _is_trusted_inside(self, repo: Repo) -> bool:
        """One's own, inside Home Assistant: nothing is asked about its code, and nothing that it is
        given depends on it. So an install waits for what comes along with it, and its own code is
        read once somebody looks at what is in it."""
        return (
            bool(repo.own) and repo.category == Category.INTEGRATION
            and not self._runs_apart(repo)[0]
        )  # fmt: skip

    async def review(
        self, repo_id: str, ref: str | None = None, reading: Reading | None = None, *,
        bare: bool = False,
    ) -> tuple[Target, Review]:  # fmt: skip
        """What would be installed now, or what ``ref`` is, and what that wants to do. ``bare``:
        only by what comes along with it."""
        repo = self.get(repo_id)
        refs = await self._git.local_refs(repo_id)
        book = self._book(repo, refs)
        target = await self._install_target(repo, _by_name(repo, ref, refs), refs, book)
        young = await self._too_young(repo, target, book)
        there = bare or self._reviewer is None or self._reviewer.sources.has(repo_id, target.sha)
        early = young is not None
        if there and (known := self._reviewed(repo_id, target.sha, early=early, bare=bare)):
            return target, known
        manifest = await self._manifest(repo_id, target.sha)
        with tempfile.TemporaryDirectory(prefix="psm-review-") as tmp:
            staging = Path(tmp) / "tree"
            if manifest.zip_release:
                if young is not None:  # to be read, which is no danger at any age
                    book = dataclasses.replace(book, min_age_days=None)
                await self._fetch_zip_release(repo, target, manifest, staging, Path(tmp), book)
            else:
                await self._git.export(repo_id, target.sha, staging)
            layout = plan(Category(repo.category), staging, repo.name, manifest, self._targets)
            content = await self._content(manifest, layout, staging)
            return target, await self._review(
                repo, target.sha, layout, staging, content, young, reading, bare=bare
            )

    def _reviewed(
        self, repo_id: str, sha: str, *, early: bool = False, bare: bool = False
    ) -> Review | None:
        """What was found in it, if that still counts. One that was read ``early`` is good for
        nothing but to be looked at, and one that is only of what comes along for a ``bare`` one."""
        review = self._last_review(repo_id, sha)
        if review is None or (review.early and not early) or (review.unread and not bare):
            return None
        # Where something could not be read it is worth another try, but not at every look at it.
        again = not review.whole and self._clock().timestamp() - review.at > _TRY_AGAIN
        return None if again else review

    def _last_review(self, repo_id: str, sha: str, *, old: bool = False) -> Review | None:
        row = self._db.one(
            "SELECT found FROM reviews WHERE repo_id = ? AND sha = ?", (repo_id, sha)
        )
        return Review.load(row["found"], old=old) if row else None

    async def _content(self, manifest: HacsManifest, layout: Plan, staging: Path) -> str | None:
        """A commit says itself what is in it. A release archive can be replaced at any time."""
        if not manifest.zip_release:
            return None
        return await asyncio.to_thread(content_of, _folders(layout, staging))

    async def _review(
        self, repo: Repo, sha: str, layout: Plan, staging: Path, content: str | None,
        young: Verdict | None = None, reading: Reading | None = None, *, bare: bool = False,
    ) -> Review:  # fmt: skip
        """``young``: it is not to be installed yet."""
        if self._reviewer is None:
            return self._reviewed(repo.id, sha) or Review()
        known = self._reviewed(repo.id, sha, early=young is not None, bare=bare)
        if known and known.content == content and (
            bare or self._reviewer.sources.has(repo.id, sha)
        ):  # fmt: skip
            return known
        # What is read is what gets installed. So where a package can be had in several versions,
        # this is where one is taken that has been public for long enough. Of one that is too young
        # itself, it is those that will have been by the time that it is old enough.
        days, before = repo.min_age_days, None
        if days:
            before = self._clock() - timedelta(days=days)
            if young is not None and young.since is not None:
                before = young.since
        folders = _folders(layout, staging)

        async def everything() -> Path:
            if content is None:
                return staging  # that is all of it already
            await self._git.export(repo.id, sha, tree := staging.with_name("all"))
            return tree

        there = await self._hass.packages() if repo.category == Category.INTEGRATION else {}
        review = await self._reviewer.review(
            Category(repo.category),
            folders,
            before,
            there=there,
            made_of=everything,
            reading=reading,
            keep=repo.id,
            bare=bare,
        )
        review.early, review.content = young is not None, content
        review.at = self._clock().timestamp()
        if not bare:
            await asyncio.to_thread(
                self._reviewer.sources.keep, repo.id, sha, folders, self._wanted(repo.id),
                review.facts, review.made_of,
            )  # fmt: skip
        self._keep_review(repo, sha, review)
        return review

    def _wanted(self, repo_id: str) -> set[str]:
        """The versions to be kept, of what was read: what is installed, for the next one to be
        compared with, what could be or will be, and what a model has not finished."""
        repo = self.get(repo_id)
        reading = self._db.all(
            "SELECT sha FROM ai_reviews WHERE repo_id = ? AND state = 'open'", (repo_id,)
        )
        some = (repo.installed_ref, repo.available_ref, repo.held_back_ref)
        return {sha for sha in (*some, *(row["sha"] for row in reading)) if sha}

    def _keep_review(self, repo: Repo, sha: str, review: Review) -> None:
        wanted = self._wanted(repo.id)
        with self._db.transaction() as conn:
            kept = conn.execute("SELECT sha FROM reviews WHERE repo_id = ?", (repo.id,)).fetchall()
            conn.executemany(
                "DELETE FROM reviews WHERE repo_id = ? AND sha = ?",
                [(repo.id, row["sha"]) for row in kept if row["sha"] not in wanted],
            )
            conn.execute(
                "INSERT OR REPLACE INTO reviews (repo_id, sha, found) VALUES (?, ?, ?)",
                (repo.id, sha, review.dump()),
            )

    async def read_installed(self, repo_id: str, installed: dict[str, str]) -> list[str]:
        """The packages that there are really, if they are not the ones that were read before."""
        repo, review = self.get(repo_id), self.known_review(repo_id)
        if review is None or self._reviewer is None or repo.installed_ref is None:
            return []
        if others := await self._reviewer.read_installed(review, installed):
            self._keep_review(repo, repo.installed_ref, review)
        return others

    async def reviewed_now(
        self, repo_id: str, reading: Reading | None = None, *, bare: bool = False
    ) -> Review | None:
        """Of what is installed. None if nothing is, or if it cannot be read any more."""
        repo = self.get(repo_id)
        if repo.installed_ref is None:
            return None
        if (known := self._reviewed(repo_id, repo.installed_ref, bare=bare)) is not None:
            return known
        try:
            return (await self.review(repo_id, repo.installed_ref, reading, bare=bare))[1]
        except (GitError, HostError, RepositoryError, ContentError) as err:
            _LOGGER.info("Could not read what is installed of %s: %s", repo.slug, err)
            return None

    def known_review(self, repo_id: str) -> Review | None:
        """The same, if it has been read already."""
        repo = self.get(repo_id)
        return self._last_review(repo_id, repo.installed_ref) if repo.installed_ref else None

    def stands_out(self, repo: Repo) -> list[str]:
        """What is odd in the version that is too young to be installed, as far as it was read."""
        if repo.held_back_ref is None:
            return []
        review = self._last_review(repo.id, repo.held_back_ref)
        return alarms(self.known_review(repo.id), review, own=bool(repo.own)) if review else []

    @property
    def sources(self) -> Sources | None:
        return self._reviewer.sources if self._reviewer is not None else None

    async def changed_files(self, repo_id: str, sha: str) -> list[dict[str, str]]:
        """Between what is installed and another commit."""
        repo = self.get(repo_id)
        if repo.installed_ref in (None, sha):
            return []
        with contextlib.suppress(GitError):
            return await self._git.changed_files(repo_id, repo.installed_ref, sha)
        return []

    async def install(
        self, repo_id: str, ref: str | None = None, *, access: dict[str, Any] | None = None,
        unattended: bool = False, ask: Ask | None = None, quick: bool = False,
    ) -> InstallResult:  # fmt: skip
        """``access`` is what it may do, by somebody who has seen what it wants. Without that, the
        first install gives it what is no danger to others, and an update that wants more waits.
        ``unattended``: nobody is there, so one with something odd in it waits as well, and ``ask``
        is asked about the very commit that would be installed. ``quick``: somebody is, and has not
        looked at it. That is for one's own, of which only what others have made can be odd."""
        repo = self.get(repo_id)
        auth = self._auth_for(repo.credential_id)
        await self._git.mirror(repo_id, repo.url, auth)
        await self._observe(repo_id)
        repo = self.get(repo_id)

        refs = await self._git.local_refs(repo_id)
        if repo.min_age_days:
            await self._update_release_dates(repo)
        book = self._book(repo, refs)
        target = await self._install_target(repo, _by_name(repo, ref, refs), refs, book)
        await self._admit(repo, target, book)
        # Everything below reads the resolved commit, so a ref that moves mid-install cannot
        # change what is installed.
        sha, version = target.sha, target.version
        manifest = await self._manifest(repo_id, sha)
        await self._check_core_version(manifest)

        category = Category(repo.category)
        with tempfile.TemporaryDirectory(prefix="psm-install-") as tmp:
            staging = Path(tmp) / "tree"
            if manifest.zip_release:
                await self._fetch_zip_release(repo, target, manifest, staging, Path(tmp), book)
            else:
                await self._git.export(repo_id, sha, staging)
            layout = plan(category, staging, repo.name, manifest, self._targets)
            content = await self._content(manifest, layout, staging)
            seen = self._last_review(repo_id, sha)
            apart, why_not, review = False, None, None
            bare = self._is_trusted_inside(repo)
            if category is Category.INTEGRATION or unattended:
                review = await self._review(repo, sha, layout, staging, content, bare=bare)
            if not unattended and seen is not None and seen.content != content:
                # Whoever said yes to it has seen something else.
                if review is None:
                    await self._review(repo, sha, layout, staging, content)
                raise AsksForMore(repo.slug, target.version, [_REPLACED])
            if quick and not repo.own:
                raise AsksForMore(repo.slug, target.version, ["Nobody has looked at it"])
            if unattended or (quick and review is not None):
                before = await self.reviewed_now(repo_id, bare=bare)
                odd = alarms(before, review, own=bool(repo.own))
                ask = None if repo.own else ask
                if odd or (ask is not None and (odd := await ask(repo_id, sha, review))):
                    raise AsksForMore(repo.slug, target.version, odd)
            if category is Category.INTEGRATION:
                apart, why_not = self._runs_apart(repo)
                self._check_packages(repo, target, review, book)
                if apart:
                    repo = self._allow(repo, target, review, access)
                    layout = isolate.apart(layout, self._targets, Path(tmp) / "stand-ins")
                else:
                    layout = isolate.together(layout, self._targets)
            unchanged = (
                category is Category.INTEGRATION and not apart and not repo.isolation_active
                and self._installer.is_whole(repo_id) and await self._changes_nothing(repo, sha)
            )  # fmt: skip
            if unchanged:
                result = InstallResult(len(layout.files), domain=layout.domain, unchanged=True)
            else:
                result = self._installer.apply(repo_id, layout)
                self._settle(repo, layout, apart, review)

        await self._after_install(layout.resource_url, layout.addon_slug, version)
        if category is Category.INTEGRATION and not unchanged:
            reloaded, note = await self._hot_reload(repo, layout, sha, apart=apart)
            result = dataclasses.replace(result, reloaded=reloaded, reload_note=note)

        self._db.execute(
            """UPDATE repos
                  SET installed_ref = ?, installed_version = ?, available_version = ?,
                      available_ref = ?, isolation_active = ?, isolation_note = ?,
                      last_error = NULL, updated_at = datetime('now')
                WHERE id = ?""",
            (sha, version, version, sha, int(apart), why_not, repo_id),
        )
        await self.refresh_available(repo_id, fetch_releases=False)
        _LOGGER.info("Installed %s at %s", repo.slug, version)
        return result

    async def _changes_nothing(self, repo: Repo, sha: str | None) -> bool:
        """Whether all that would be installed of this commit is installed already. So it is if the
        changes are about something else that is in the same repository."""
        if sha is None or repo.installed_ref in (None, sha):
            return False
        try:
            others = await self._git.changed_files(repo.id, repo.installed_ref, sha)
            now = await self._would_install(repo, sha, {one["path"] for one in others})
            return now is not None and now == await self._would_install(repo, repo.installed_ref)
        except (GitError, HostError, RepositoryError, ContentError, OSError) as err:
            _LOGGER.info("Could not compare %s with what is installed: %s", repo.slug, err)
            return False

    async def _would_install(
        self, repo: Repo, sha: str, others: Collection[str] = ()
    ) -> dict[str, str] | None:
        """Each file by where it goes, with its hash. None if what is in it is not in the commit, or
        if one of ``others`` is among them, for those are known to be different."""
        manifest = await self._manifest(repo.id, sha)
        if manifest.zip_release:
            return None
        with tempfile.TemporaryDirectory(prefix="psm-compare-") as tmp:
            await self._git.export(repo.id, sha, staging := Path(tmp) / "tree")
            layout = plan(Category(repo.category), staging, repo.name, manifest, self._targets)
            if any(source.relative_to(staging).as_posix() in others for source, _ in layout.files):
                return None

            def look() -> dict[str, str]:
                return {str(dest): sha256_file(source) for source, dest in layout.files}

            return await asyncio.to_thread(look)

    async def adopt(
        self, repo_id: str, versions: list[str], *, follow: str | None = None
    ) -> list[str]:
        """Record what somebody else has installed as installed from here, and change no file.

        ``versions`` says what it is, best first: tags, branches or commits. One that was
        installed from a branch goes on following it. Answers with the files that are not as they
        were released."""
        repo = self.get(repo_id)
        refs = await self._git.local_refs(repo_id)
        for ref in versions:
            try:
                sha = await self._git.resolve(repo_id, ref)
                break
            except GitError:
                continue
        else:
            raise RepositoryError(
                f"{' or '.join(versions) or 'the version that is installed'} is not known in "
                f"{repo.slug}, so it cannot be told what is installed"
            )
        tagged = any(r.kind == "tag" and r.name == ref for r in refs)
        target = Target(ref, sha, version_label(ref, sha, refs))
        manifest = await self._manifest(repo_id, sha)
        with tempfile.TemporaryDirectory(prefix="psm-adopt-") as tmp:
            staging = Path(tmp) / "tree"
            if manifest.zip_release:
                book = dataclasses.replace(self._book(repo, refs), min_age_days=None)
                await self._fetch_zip_release(repo, target, manifest, staging, Path(tmp), book)
            else:
                await self._git.export(repo_id, sha, staging)
            layout = plan(Category(repo.category), staging, repo.name, manifest, self._targets)
            there = [(source, dest) for source, dest in layout.files if dest.is_file()]
            if not there:
                raise RepositoryError(
                    f"none of its files are where {repo.slug} would have them, such as "
                    f"{layout.files[0][1]}"
                )
            modified = sorted(
                [str(dest) for source, dest in there if sha256_file(source) != sha256_file(dest)]
                + [str(dest) for _, dest in layout.files if not dest.is_file()]
            )
            self._installer.record(repo_id, [dest for _, dest in there])

        branches = {r.name for r in refs if r.kind == "branch"}
        self._db.execute(
            """UPDATE repos
                  SET installed_ref = ?, installed_version = ?, ref_kind = ?, pinned_ref = ?,
                      isolation_active = 0, isolation_note = ?, updated_at = datetime('now')
                WHERE id = ?""",
            (
                sha, target.version, "tag" if tagged else "branch",
                None if tagged or follow not in branches else follow,
                "it was there before. Install it again to move it into a process of its own"
                if repo.category == Category.INTEGRATION.value else None,
                repo_id,
            ),
        )  # fmt: skip
        if layout.resource_url:
            await self._after_install(layout.resource_url, None, target.version)
            await self._drop_resource(repo, "/hacsfiles")
        await self.refresh_available(repo_id)
        return modified

    async def entries(self, repo_id: str) -> dict[str, Any]:
        """What Home Assistant has set up for an integration, and whether that has something to do
        of its own once it is removed."""
        repo, found, cleans_up = self.get(repo_id), [], False
        if repo.category == Category.INTEGRATION.value and repo.installed_ref:
            for domain in self.domains(repo_id):
                found += await self._hass.config_entries(domain)
                code = isolate.code_of(self._targets, domain) / "__init__.py"
                with contextlib.suppress(OSError):
                    cleans_up |= "def async_remove_entry" in code.read_text("utf-8", "replace")
        return {"entries": found, "cleans_up": cleans_up}

    async def uninstall(
        self, repo_id: str, *, force: bool = False, entries: bool = False
    ) -> RemovalResult:
        """``entries`` is to remove what is set up for it as well, and with that its settings and
        what it signs in with. That comes first: Home Assistant has the integration clean up after
        itself, and that takes its code."""
        repo = self.get(repo_id)
        domains = self.domains(repo_id) if repo.isolation_active else []
        if entries and (changed := self._installer.modified(repo_id)) and not force:
            return RemovalResult(removed=0, missing=0, modified=changed)
        if entries:
            for entry in (await self.entries(repo_id))["entries"]:
                await self._hass.remove_config_entry(entry["entry_id"])
        result = self._installer.remove(repo_id, force=force)
        if not result.clean:
            return result
        for domain in domains:
            isolate.clear(self._targets, domain)
            await self._safe(self._hass.stop_integration(domain))

        if repo.category == Category.PLUGIN.value:
            await self._drop_resource(repo)
        if repo.category == Category.ADDON.value:
            await self._safe(self._hass.reload_store())

        self._db.execute(
            """UPDATE repos
                  SET installed_ref = NULL, installed_version = NULL, isolation_active = 0,
                      isolation_note = NULL, updated_at = datetime('now')
                WHERE id = ?""",
            (repo_id,),
        )
        return result

    async def delete(
        self, repo_id: str, *, force: bool = False, entries: bool = False
    ) -> RemovalResult:
        result = await self.uninstall(repo_id, force=force, entries=entries)
        if result.clean:
            self._git.forget_mirror(repo_id)
            if self.sources is not None:
                self.sources.forget(repo_id)
            self._db.execute("DELETE FROM repos WHERE id = ?", (repo_id,))
        return result

    def update_settings(
        self,
        repo_id: str,
        *,
        credential_id: str | None | object = UNSET,
        ref_kind: str | None = None,
        pinned_ref: str | None | object = UNSET,
        auto_update: bool | None = None,
        category: Category | None = None,
        clear_pin: bool = False,
        hot_reload: bool | None = None,
        isolated: bool | None = None,
        min_age_days: int | None | object = UNSET,
    ) -> Repo:
        repo = self.get(repo_id)
        new_min_age = repo.min_age_days if min_age_days is UNSET else check_min_age(min_age_days)

        # An empty string means "no credential". Storing it would break the foreign
        # key onto credentials, so it has to become NULL.
        if credential_id is UNSET:
            new_credential = repo.credential_id
        else:
            new_credential = str(credential_id) if credential_id else None

        if clear_pin:
            new_pin = None
        elif pinned_ref is UNSET:
            new_pin = repo.pinned_ref
        else:
            new_pin = str(pinned_ref) if pinned_ref else None

        self._db.execute(
            """UPDATE repos
                  SET credential_id = ?, ref_kind = ?, pinned_ref = ?, auto_update = ?,
                      category = ?, hot_reload = ?, isolated = ?, min_age_days = ?,
                      updated_at = datetime('now')
                WHERE id = ?""",
            (
                new_credential,
                ref_kind or repo.ref_kind,
                new_pin,
                int(repo.auto_update if auto_update is None else auto_update),
                (category.value if category else repo.category),
                int(repo.hot_reload if hot_reload is None else hot_reload),
                int(repo.isolated if isolated is None else isolated),
                new_min_age,
                repo_id,
            ),
        )
        if new_min_age != repo.min_age_days:
            # Other versions of its packages may be the ones to take now.
            self._db.execute("DELETE FROM reviews WHERE repo_id = ? AND sha IS NOT ?",
                             (repo_id, repo.installed_ref))  # fmt: skip
        return self.get(repo_id)

    def refuse(self, repo_id: str, name: str, refused: bool) -> Repo:
        """Whether somebody has said no to one thing that an integration wanted. It does not have
        it either way."""
        access = refuse_in(self.get(repo_id).access or {}, name, refused=refused)
        self._db.execute("UPDATE repos SET access = ? WHERE id = ?", (json.dumps(access), repo_id))
        return self.get(repo_id)

    async def set_access(self, repo_id: str, access: dict[str, Any] | None) -> str | None:
        """What an integration may do in its process. At once, if it runs in one. Answers with why
        that took no effect yet."""
        self._db.execute(
            "UPDATE repos SET access = ?, updated_at = datetime('now') WHERE id = ?",
            (json.dumps(access) if access is not None else None, repo_id),
        )
        return await self._apply(repo_id)

    async def set_machine(self, repo_id: str, machine: str | None) -> str | None:
        """Which machine an integration runs on. None is the one that Home Assistant is on."""
        self._db.execute(
            "UPDATE repos SET machine = ?, updated_at = datetime('now') WHERE id = ?",
            (machine or None, repo_id),
        )
        return await self._apply(repo_id)

    async def set_own(self, repo_id: str, own: bool) -> str | None:
        """Whether it is somebody's own. What it was allowed one by one is kept for when it is not
        any more."""
        self._db.execute(
            "UPDATE repos SET own = ?, updated_at = datetime('now') WHERE id = ?",
            (int(own), repo_id),
        )
        return await self._apply(repo_id)

    async def _apply(self, repo_id: str) -> str | None:
        """What has been set for the process of an integration."""
        repo = self.get(repo_id)
        if not repo.isolation_active:
            return None
        review = self.known_review(repo_id)
        for domain in self.domains(repo_id):
            isolate.write_settings(
                self._targets, domain, may(repo, review), repo.machine, WHO.get(),
                review.versions() if review is not None else None,
                self._installer.compiled(repo_id, isolate.code_of(self._targets, domain)),
            )  # fmt: skip
            try:
                await self._hass.reload_integration(domain)
            except HomeAssistantError as err:
                if err.code == "not_set_up":
                    return f"it does not work with that: {err}"
                return f"it applies after a restart of Home Assistant ({err})"
        return None

    def _check_packages(self, repo: Repo, target: Target, review: Review, book: AgeBook) -> None:
        """The minimum release age is there because something bad is found out after some days. The
        packages that come along are no different."""
        book = dataclasses.replace(book, min_age_days=repo.min_age_days)
        if not book.enforced or target.sha == repo.installed_ref:
            return
        for package in review.packages:
            if package.there:
                continue  # and is not installed
            what = f"{package.name} {package.version or ''}".strip()
            verdict = book.judge(target.sha, package.uploaded, "its upload to the package index")
            if verdict.eligible:
                continue
            if package.uploaded is None:
                raise RepositoryError(
                    f"{target.version} needs {what}, and how long that has been public is unknown "
                    f"({package.problem}). Try again later, or add an exception for commit "
                    f"{target.sha}"
                )
            raise TooYoung(repo.slug, f"{what}, which {target.version} needs,", verdict)

    def _allow(
        self, repo: Repo, target: Target, review: Review, access: dict[str, Any] | None
    ) -> Repo:
        if repo.own or (self._reviewer is None and access is None):
            return repo  # it may do everything, or nobody has looked and there is nothing to go by
        ordinary = suggest(review)
        if access is not None:
            # What was there to be seen and was not given has been refused, and is not asked again.
            before = {k: (repo.access or {}).get(k) or () for k in ("refused", "seen")}
            access = decided(review, {**before, **access})
        elif repo.access is None and review.of("changes"):
            # Where that is to run is not for us to decide: something that guards Home Assistant
            # would do nothing in a process of its own, and inside there is nothing it may not do.
            only = Review({"changes": review.of("changes")})
            raise AsksForMore(repo.slug, target.version, asks_for_more(only, {}))
        elif repo.access is None:
            # Nobody is there to be asked. What is ordinary it gets, and the rest shows once it is
            # refused, for somebody to allow it then.
            access = {**ordinary, "permissions": [], "shares": {}, "refused": []}
            access["seen"] = [w.name for w in open_ones(review, access)]
        elif more := asks_for_more(review, repo.access, self.known_review(repo.id)):
            raise AsksForMore(repo.slug, target.version, more)
        else:
            return repo
        self._db.execute("UPDATE repos SET access = ? WHERE id = ?", (json.dumps(access), repo.id))
        return self.get(repo.id)

    def title(self, repo: Repo) -> str:
        """What somebody has called it, as Home Assistant shows it, or else its repository."""
        domains = self.domains(repo.id)
        if len(domains) == 1:
            path = isolate.code_of(self._targets, domains[0]) / "manifest.json"
            with contextlib.suppress(OSError, ValueError, AttributeError):
                name = json.loads(path.read_text(encoding="utf-8")).get("name")
                if isinstance(name, str) and name.strip():
                    return name.strip()[:80]
        return repo.name

    def names(self) -> dict[str, str]:
        """Of all integrations that are here, by what Home Assistant calls each."""
        return {d: self.title(repo) for repo in self.list() for d in self.domains(repo.id)}

    def domains(self, repo_id: str) -> list[str]:
        """The integrations of an installed repository."""
        there = self._targets.ha_config_dir / "custom_components"
        found = {Path(p).relative_to(there).parts[0] for p in self._installer.tracked(repo_id)
                 if Path(p).is_relative_to(there)}  # fmt: skip
        return sorted(found)

    def _runs_apart(self, repo: Repo) -> tuple[bool, str | None]:
        """Whether an integration can run in a process of its own, and if not, why."""
        if not repo.isolated:
            return False, None
        if self._helper is None or not self._helper.isolates:
            return False, "it needs the current helper: install or update it on the Settings tab"
        return True, None

    def _settle(self, repo: Repo, layout: Plan, apart: bool, review: Review | None) -> None:
        for domain in layout.domains:
            if apart:
                isolate.write_settings(
                    self._targets, domain, may(repo, review), repo.machine, WHO.get(),
                    review.versions() if review is not None else None,
                    self._installer.compiled(repo.id, isolate.code_of(self._targets, domain)),
                )  # fmt: skip
            else:
                isolate.clear(self._targets, domain, moved=True)

    def add_exception(self, repo_id: str, sha: str, note: str | None = None) -> Repo:
        """Let one exact commit in before it reaches the minimum release age."""
        self.get(repo_id)
        sha = sha.strip().lower()
        if not _FULL_SHA.fullmatch(sha):
            raise RepositoryError("an exception needs the commit's full 40 character hash")
        note = (note or "").strip()[:500] or None
        self._db.execute(
            """INSERT INTO age_exceptions (repo_id, sha, note, added_at) VALUES (?, ?, ?, ?)
               ON CONFLICT (repo_id, sha) DO UPDATE SET note = excluded.note""",
            (repo_id, sha, note, stamp(self._clock())),
        )
        _LOGGER.info("Minimum release age exception for %s at %s", self.get(repo_id).slug, sha)
        return self.get(repo_id)

    def remove_exception(self, repo_id: str, sha: str) -> Repo:
        self.get(repo_id)
        cursor = self._db.execute(
            "DELETE FROM age_exceptions WHERE repo_id = ? AND sha = ?",
            (repo_id, sha.strip().lower()),
        )
        if cursor.rowcount == 0:
            raise UnknownRepository(f"no exception for {sha}")
        return self.get(repo_id)

    def _auth_for(self, credential_id: str | None) -> Auth | None:
        if not credential_id:
            return None
        credential = self._credentials.get(credential_id)
        return Auth(
            kind=credential.kind,
            secret=self._credentials.secret(credential_id),
            username=credential.username,
        )

    def auth_for_repo(self, repo: Repo) -> Auth | None:
        return self._auth_for(repo.credential_id)

    async def _pick_ref(self, repo_id: str, ref_kind: str) -> str:
        """The ref a new repository is inspected at, to detect what it contains."""
        refs = await self._git.local_refs(repo_id)
        if ref_kind == "tag":
            newest = latest_tag(refs)
            if newest:
                return newest
            _LOGGER.info("No tags found, falling back to the default branch")
        return await self._git.default_branch(repo_id)

    async def _install_target(
        self, repo: Repo, ref: str | None, refs: list[Ref], book: AgeBook
    ) -> Target:
        """What an install puts on disk: an explicit ref, the pin, or the tracked channel."""
        explicit = ref or (repo.pinned_ref if repo.pinned else None)
        if explicit:
            sha = await self._resolve(repo, explicit)
            if ref == sha == repo.available_ref and repo.available_version:
                return Target(explicit, sha, repo.available_version)  # as it was offered
            return Target(explicit, sha, version_label(explicit, sha, refs))

        availability = await self._availability(repo, refs, book)
        if availability.available is not None:
            return availability.available
        if availability.held is not None:
            held = availability.held
            raise TooYoung(
                repo.slug, held.version, await self._commit_verdict(repo, book, held.sha)
            )

        if repo.ref_kind == "tag":
            _LOGGER.info("No tags found, falling back to the default branch")
            branch = await self._git.default_branch(repo.id)
        else:
            branch = repo.pinned_ref or await self._git.default_branch(repo.id)
        sha = await self._resolve(repo, branch)
        return Target(branch, sha, branch_version(branch, sha))

    async def _availability(self, repo: Repo, refs: list[Ref], book: AgeBook) -> Availability:
        """The newest release the minimum release age lets in, and what it holds back.

        Never older than what is installed: an install that was let in early (or a prerelease
        installed by hand) is not offered a downgrade."""
        if repo.ref_kind == "tag":
            tags = [r for r in refs if r.kind == "tag"]
            stable = [r for r in tags if not _PRERELEASE.search(r.name)]
            pool = sorted(stable or tags, key=lambda r: version_key(r.name), reverse=True)
            if not pool:
                return Availability(None)
            newest = pool[0]
            chosen = next((r for r in pool if book.verdict(r.sha).eligible), None)
            available = Target(chosen.name, chosen.sha, chosen.name) if chosen else None
            if repo.installed_ref and _installed_is_newer(
                repo, refs, chosen.name if chosen else None
            ):
                available = self._installed_target(repo)
            if chosen is not None and chosen.sha == newest.sha:
                return Availability(available)
            if _installed_is_newer(repo, refs, newest.name, or_same=True):
                return Availability(available)
            return Availability(
                available,
                Target(newest.name, newest.sha, newest.name),
                book.verdict(newest.sha).eligible_at,
            )

        branch = repo.pinned_ref or await self._git.default_branch(repo.id)
        head = next((r for r in refs if r.kind == "branch" and r.name == branch), None)
        if head is None:
            return Availability(None)
        tip = Target(branch, head.sha, branch_version(branch, head.sha))
        verdict = book.verdict(head.sha)
        if verdict.eligible:
            return Availability(tip)

        # The head is too new: fall back to the newest earlier head that is old enough and
        # still on the branch, so a rolling repository rolls with a delay.
        available = None
        for sha in book.branch_history(branch):
            if sha == head.sha or not book.verdict(sha).eligible:
                continue
            if await self._git.is_ancestor(repo.id, sha, head.sha):
                available = Target(sha, sha, branch_version(branch, sha))
                break
        installed = repo.installed_ref
        if installed and (available is None or available.sha != installed):
            if installed == head.sha:
                return Availability(self._installed_target(repo))
            later = available is None or await self._git.is_ancestor(
                repo.id, available.sha, installed
            )
            if later and await self._git.is_ancestor(repo.id, installed, head.sha):
                available = self._installed_target(repo)
        return Availability(available, tip, verdict.eligible_at)

    @staticmethod
    def _installed_target(repo: Repo) -> Target:
        sha = repo.installed_ref or ""
        return Target(sha, sha, repo.installed_version or sha[:7])

    def _book(self, repo: Repo, refs: list[Ref]) -> AgeBook:
        sightings = [
            Sighting(
                kind=row["kind"],
                name=row["name"],
                sha=row["sha"],
                first_seen=parse(row["first_seen"]) or self._clock(),
                absent_at=parse(row["absent_at"]),
            )
            for row in self._db.all("SELECT * FROM ref_sightings WHERE repo_id = ?", (repo.id,))
        ]
        published = {
            row["tag"]: moment
            for row in self._db.all(
                "SELECT tag, published_at FROM release_dates WHERE repo_id = ?", (repo.id,)
            )
            if (moment := parse(row["published_at"])) is not None
        }
        return AgeBook(
            # Somebody's own code is no stranger's. What it brings along is (``_check_packages``).
            min_age_days=None if repo.own else repo.min_age_days,
            sightings=sightings,
            published=published,
            exceptions=frozenset(e.sha for e in repo.age_exceptions),
            refs=refs,
            now=self._clock(),
        )

    async def _commit_verdict(self, repo: Repo, book: AgeBook, sha: str) -> Verdict:
        """A commit's verdict. One that was never a branch or tag head takes the clock of the
        oldest head it is part of, since it was public from then on."""
        verdict = book.verdict(sha)
        if verdict.since is not None or verdict.exempt or not book.enforced:
            return verdict
        for tip, since, source in book.oldest_first():
            if await self._git.is_ancestor(repo.id, sha, tip):
                return book.judge(sha, since, source)
        return verdict

    async def _admit(self, repo: Repo, target: Target, book: AgeBook) -> None:
        """Refuse a commit younger than the repository's minimum release age."""
        if (verdict := await self._too_young(repo, target, book)) is not None:
            raise TooYoung(repo.slug, target.version, verdict)

    async def _too_young(self, repo: Repo, target: Target, book: AgeBook) -> Verdict | None:
        if not book.enforced or target.sha == repo.installed_ref:
            return None
        verdict = await self._commit_verdict(repo, book, target.sha)
        return None if verdict.eligible else verdict

    async def _observe(self, repo_id: str) -> None:
        """Record when each ref was first seen at its commit, which starts the clock for the
        minimum release age. Called after every fetch."""
        repo = self.get(repo_id)
        refs = await self._git.local_refs(repo_id)
        now = stamp(self._clock())
        with self._db.transaction() as conn:
            conn.executemany(
                """INSERT OR IGNORE INTO ref_sightings
                       (repo_id, kind, name, sha, first_seen, absent_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                [(repo_id, r.kind, r.name, r.sha, now, repo.last_observed) for r in refs],
            )
            conn.execute("UPDATE repos SET last_observed = ? WHERE id = ?", (now, repo_id))

    async def _update_release_dates(self, repo: Repo) -> None:
        """Keep the host's publication dates, where the host has an API."""
        if not self._hosts.supports_api(repo.host):
            return
        try:
            releases = await self._hosts.releases(
                repo.host, repo.owner, repo.name, self._auth_for(repo.credential_id)
            )
        except (HostError, VaultError) as err:
            _LOGGER.info("Release dates unavailable for %s: %s", repo.slug, err)
            return
        rows = [
            (repo.id, r.tag, stamp(moment))
            for r in releases
            if r.tag and (moment := parse(r.published_at)) is not None
        ]
        with self._db.transaction() as conn:
            conn.executemany(
                """INSERT INTO release_dates (repo_id, tag, published_at) VALUES (?, ?, ?)
                   ON CONFLICT (repo_id, tag) DO UPDATE SET published_at = excluded.published_at""",
                rows,
            )

    async def _resolve(self, repo: Repo, ref: str) -> str:
        try:
            return await self._git.resolve(repo.id, ref)
        except GitError as err:
            raise RepositoryError(f"{ref} is not a branch, tag or commit in {repo.slug}") from err

    async def check_ref(self, repo_id: str, ref: str, ref_kind: str | None = None) -> str:
        """Validate a ref about to become the pin (or the followed branch); return it as stored.

        It has to resolve in the mirror. If it does not, the mirror is fetched once in case the
        ref is newer than the last check."""
        repo = self.get(repo_id)
        kind = ref_kind or repo.ref_kind
        try:
            return await self._normalise_ref(repo_id, repo.slug, ref, kind)
        except RepositoryError as first:
            try:
                await self._git.mirror(repo_id, repo.url, self._auth_for(repo.credential_id))
            except (GitError, VaultError) as err:
                _LOGGER.info("Could not fetch %s to look for %s: %s", repo.slug, ref, err)
                raise first from None
            await self._observe(repo_id)
            return await self._normalise_ref(repo_id, repo.slug, ref, kind)

    async def _normalise_ref(self, repo_id: str, slug: str, ref: str, kind: str) -> str:
        ref = ref.strip()
        refs = await self._git.local_refs(repo_id)
        if kind == "branch":
            if not any(r.kind == "branch" and r.name == ref for r in refs):
                raise RepositoryError(f"{ref} is not a branch in {slug}")
            return ref
        try:
            sha = await self._git.resolve(repo_id, ref)
        except GitError as err:
            raise RepositoryError(f"{ref} is not a branch, tag or commit in {slug}") from err
        # A commit is stored in full: an abbreviation can later match a second commit, and for
        # a short one an attacker can manufacture that.
        if _HEX.fullmatch(ref) and not any(r.name == ref for r in refs):
            return sha
        return ref

    async def _manifest(self, repo_id: str, ref: str) -> HacsManifest:
        try:
            raw = await self._git.show(repo_id, ref, "hacs.json")
        except GitError:
            return HacsManifest()
        return HacsManifest.parse(raw)

    async def _psm_manifest(self, repo_id: str, ref: str) -> PsmManifest:
        try:
            raw = await self._git.show(repo_id, ref, "psm.json")
        except GitError:
            return PsmManifest()
        return PsmManifest.parse(raw)

    async def _hot_reload(
        self, repo: Repo, layout: Plan, ref: str, *, apart: bool
    ) -> tuple[bool, str | None]:
        """Load an updated integration without a restart, where the repository and the user allow
        it. One in a process of its own needs no permission from its repository: with the process,
        everything it has started is gone. Nor does one that moves there, or back: the helper
        clears up after it.

        Returns (reloaded, note): the note says why a restart is still needed, when a reload was
        attempted, or what there is of the old code until then."""
        if not repo.hot_reload or not self._hass.available:
            return False, None
        stays: list[str] = []
        if apart or repo.isolation_active:
            if not await self._helper.runs_them():
                return False, "restart Home Assistant once, so that it loads the new helper"
        elif not (await self._psm_manifest(repo.id, ref)).hot_reload:
            return False, None
        elif len(layout.domains) != 1:
            return False, "this repository ships several integrations; restart to load them"
        for domain in layout.domains:
            try:
                stays += (await self._hass.reload_integration(domain)).get("stays") or []
            except HomeAssistantError as err:
                if err.code == "unknown_command":  # the helper isn't installed (or not loaded yet)
                    return False, None
                _LOGGER.warning("Restart-free update of %s failed: %s", domain, err)
                if err.code == "not_set_up":
                    return False, f"It does not work: {err}. {_WHAT_THEN if apart else ''}".strip()
                return False, f"couldn't load it in place ({err}); restart Home Assistant"
            _LOGGER.info("Loaded %s into Home Assistant without a restart", domain)
        if stays:
            return (
                True,
                f"Until the next restart, there still is of its old code: {', '.join(stays)}",
            )
        return True, None

    async def _check_core_version(self, manifest: HacsManifest) -> None:
        if not manifest.homeassistant or not self._hass.available:
            return
        current = await self._hass.core_version()
        if current and _compare_versions(current, manifest.homeassistant) < 0:
            raise RepositoryError(
                f"needs Home Assistant {manifest.homeassistant}, this system runs {current}"
            )

    async def _after_install(
        self, resource_url: str | None, addon_slug: str | None, version: str
    ) -> None:
        if resource_url:
            await self._safe(self._hass.ensure_resource(f"{resource_url}?v={version}"))
        if addon_slug:
            await self._safe(self._hass.reload_store())

    async def _drop_resource(self, repo: Repo, where: str = "/local/community") -> None:
        url = f"{where}/{repo.name}/"
        for item in await self._resources():
            if str(item.get("url", "")).startswith(url):
                await self._safe(self._hass.remove_resource(str(item["url"])))

    async def _resources(self) -> list[dict]:
        try:
            return await self._hass.lovelace_resources()
        except HomeAssistantError as err:
            _LOGGER.warning("Could not read Lovelace resources: %s", err)
            return []

    async def _safe(self, awaitable) -> None:
        try:
            await awaitable
        except HomeAssistantError as err:
            _LOGGER.warning("Home Assistant call failed: %s", err)

    async def refresh_available(self, repo_id: str, *, fetch_releases: bool = True) -> None:
        """Record what the tracked ref currently points at.

        For a tag that is the newest tag. For a branch it is the branch head, so a
        rolling release reports an update whenever the branch moves, which is the
        whole point of tracking one.

        Under a minimum release age only commits old enough (or excepted) count, and the
        newest one held back is recorded with the moment it becomes eligible. A pin does not
        change what is available: a newer release is still reported, it just isn't installed.
        """
        repo = self.get(repo_id)
        if repo.last_observed is None:
            # Mirrored before sightings were recorded: what it holds now is the baseline.
            await self._observe(repo_id)
            repo = self.get(repo_id)
        if repo.min_age_days and fetch_releases:
            await self._update_release_dates(repo)
        refs = await self._git.local_refs(repo_id)
        availability = await self._availability(repo, refs, self._book(repo, refs))

        available, available_ref = repo.installed_version, repo.installed_ref
        if availability.available is not None:
            available = availability.available.version
            available_ref = availability.available.sha
        held = availability.held
        held_until = availability.held_until

        pinned_label = None
        if repo.pinned and repo.pinned_ref:
            try:
                sha = await self._git.resolve(repo_id, repo.pinned_ref)
            except GitError:
                pinned_label = repo.pinned_ref
            else:
                pinned_label = version_label(repo.pinned_ref, sha, refs)
        names = await self.called(
            repo, repo.installed_ref, available_ref, held.sha if held else None, refs=refs
        )
        same = f"{repo.installed_ref}..{available_ref}"
        if repo.same != same and not await self._changes_nothing(repo, available_ref):
            same = None

        self._db.execute(
            """UPDATE repos
                  SET available_version = ?, available_ref = ?, pinned_label = ?,
                      held_back_version = ?, held_back_ref = ?, held_back_until = ?,
                      follows = ?, names = ?, same = ?,
                      last_checked = datetime('now'), last_error = NULL
                WHERE id = ?""",
            (
                available,
                available_ref,
                pinned_label,
                held.version if held else None,
                held.sha if held else None,
                stamp(held_until) if held and held_until else None,
                await self._followed(repo),
                json.dumps(names),
                same,
                repo_id,
            ),
        )

    async def _followed(self, repo: Repo) -> str | None:
        if repo.ref_kind != "branch":
            return None
        return repo.pinned_ref or await self._git.default_branch(repo.id)

    async def called(
        self, repo: Repo, *commits: str | None, refs: list[Ref] | None = None
    ) -> dict[str, dict[str, Any]]:
        """What people call each of these commits: its tags, the newest first, and the branches
        that end there, the one that is followed or else the default one first. One that the
        branch that is followed has gone on from has that branch and how many commits it is
        behind."""
        refs = await self._git.local_refs(repo.id) if refs is None else refs
        follows = await self._followed(repo)
        main = follows or await self._git.default_branch(repo.id)
        head = next((r.sha for r in refs if r.kind == "branch" and r.name == follows), None)
        names: dict[str, dict[str, Any]] = {}
        for sha in filter(None, dict.fromkeys(commits)):
            at = [r for r in refs if r.sha == sha]
            behind = None
            if head not in (None, sha) and await self._git.is_ancestor(repo.id, sha, head):
                by = await self._git.count_after(repo.id, sha, head)
                behind = {"branch": follows, "by": by}
            names[sha] = {
                "tags": sorted(
                    (r.name for r in at if r.kind == "tag"), key=version_key, reverse=True
                ),
                "branches": sorted(
                    (r.name for r in at if r.kind == "branch"), key=lambda n: (n != main, n)
                ),
                "behind": behind,
            }
        return names


def _by_name(repo: Repo, ref: str | None, refs: list[Ref]) -> str | None:
    """One that is there or could be, by its tag: of a commit alone it is not known that there is an
    archive of it, which is what gets installed."""
    tags = {(r.sha, r.name) for r in refs if r.kind == "tag"}
    for one in (
        (repo.held_back_ref, repo.held_back_version), (repo.available_ref, repo.available_version),
        (repo.installed_ref, repo.installed_version),
    ):  # fmt: skip
        if ref == one[0] and one in tags:
            return one[1]
    return ref


def _folders(layout: Plan, staging: Path) -> list[Path]:
    """Where the code is that would be installed."""
    found = {source.parent for source, dest in layout.files if dest.parent in layout.swap_roots}
    return sorted(found) or [staging]


def _installed_is_newer(
    repo: Repo, refs: list[Ref], candidate: str | None, *, or_same: bool = False
) -> bool:
    """Whether the installed commit carries a tag newer than candidate (or as new, with or_same),
    as after installing a prerelease by hand or a release let in early. Offering candidate then
    would be a downgrade, not an update. Nothing at all is older than an install."""
    installed = [r.name for r in refs if r.kind == "tag" and r.sha == repo.installed_ref]
    if candidate is None:
        return bool(installed)
    key = version_key(candidate)
    return any(version_key(tag) > key or (or_same and tag == candidate) for tag in installed)
