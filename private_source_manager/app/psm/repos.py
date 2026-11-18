"""Repository records and the add, install, update and remove flow."""

from __future__ import annotations

import dataclasses
import json
import logging
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from .content import Category, ContentError, HacsManifest, Plan, PsmManifest, Targets, detect, plan
from .credentials import CredentialStore
from .db import Database
from .gitops import Auth, Git, GitError, Ref
from .hass import HomeAssistant, HomeAssistantError
from .hosts import HostError, Hosts, Release, extract_zip
from .installer import Installer, InstallResult, RemovalResult
from .vault import VaultError

_LOGGER = logging.getLogger(__name__)

_SCP_LIKE = re.compile(r"^(?:(?P<user>[^@/]+)@)?(?P<host>[^:/]+):(?P<path>.+)$")
_NUMBERS = re.compile(r"\d+")
_PRERELEASE = re.compile(r"[-+._](alpha|beta|rc|dev|pre|snapshot)", re.IGNORECASE)
_HEX = re.compile(r"[0-9a-fA-F]{4,40}")


#: Distinguishes "this field was not supplied" from "set this field to nothing".
UNSET: object = object()


class RepositoryError(Exception):
    """Something is wrong with a repository record or its contents."""


class UnknownRepository(RepositoryError):
    """No repository with that identifier."""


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
    numbers = [int(n) for n in _NUMBERS.findall(tag.lstrip("vV"))[:4]]
    padded = (numbers + [0, 0, 0, 0])[:4]
    return (padded, 0 if _PRERELEASE.search(tag) else 1, tag)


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


def _compare_versions(left: str, right: str) -> int:
    a, b = version_key(left)[0], version_key(right)[0]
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
    hacs_json: str | None
    last_checked: str | None
    last_error: str | None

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
            "last_checked": self.last_checked,
            "last_error": self.last_error,
        }


_SELECT = """
SELECT id, url, host, owner, name, category, credential_id, ref_kind, pinned_ref,
       installed_ref, installed_version, available_version, available_ref, pinned_label,
       auto_update, hot_reload, hacs_json, last_checked, last_error
  FROM repos
"""


def _to_repo(row) -> Repo:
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
        hacs_json=row["hacs_json"],
        last_checked=row["last_checked"],
        last_error=row["last_error"],
    )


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
    ) -> None:
        self._db = db
        self._credentials = credentials
        self._git = git
        self._installer = installer
        self._hass = hass
        self._targets = targets
        self._hosts = hosts or Hosts()

    def list(self) -> list[Repo]:
        return [_to_repo(row) for row in self._db.all(f"{_SELECT} ORDER BY owner, name")]

    def get(self, repo_id: str) -> Repo:
        row = self._db.one(f"{_SELECT} WHERE id = ?", (repo_id,))
        if row is None:
            raise UnknownRepository(f"no repository {repo_id}")
        return _to_repo(row)

    async def add(
        self,
        url: str,
        *,
        credential_id: str | None = None,
        category: Category | None = None,
        ref_kind: str = "tag",
        pinned_ref: str | None = None,
        auto_update: bool = False,
    ) -> Repo:
        host, owner, name = parse_url(url)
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
                    auto_update, hacs_json)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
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
                json.dumps(manifest.__dict__, default=str),
            ),
        )
        await self.refresh_available(repo_id)
        _LOGGER.info("Tracking %s/%s as %s", owner, name, resolved.value)
        return self.get(repo_id)

    async def refresh(self, repo_id: str) -> Repo:
        repo = self.get(repo_id)
        try:
            await self._git.mirror(repo_id, repo.url, self._auth_for(repo.credential_id))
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
        self, repo: Repo, target: Target, manifest: HacsManifest, staging: Path, workdir: Path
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

        archive = workdir / asset.name
        await self._hosts.download(repo.host, asset.url, archive, auth)
        extract_zip(archive, staging)
        _LOGGER.info("Installed %s from release archive %s", repo.slug, asset.name)

    async def install(self, repo_id: str, ref: str | None = None) -> InstallResult:
        repo = self.get(repo_id)
        auth = self._auth_for(repo.credential_id)
        await self._git.mirror(repo_id, repo.url, auth)

        refs = await self._git.local_refs(repo_id)
        target = await self._install_target(repo, ref, refs)
        # Everything below reads the resolved commit, so a ref that moves mid-install cannot
        # change what is installed.
        sha, version = target.sha, target.version
        manifest = await self._manifest(repo_id, sha)
        await self._check_core_version(manifest)

        category = Category(repo.category)
        with tempfile.TemporaryDirectory(prefix="psm-install-") as tmp:
            staging = Path(tmp) / "tree"
            if manifest.zip_release:
                await self._fetch_zip_release(repo, target, manifest, staging, Path(tmp))
            else:
                await self._git.export(repo_id, sha, staging)
            layout = plan(category, staging, repo.name, manifest, self._targets)
            result = self._installer.apply(repo_id, layout)

        await self._after_install(layout.resource_url, layout.addon_slug, version)
        if category is Category.INTEGRATION:
            reloaded, note = await self._hot_reload(repo, layout, sha)
            result = dataclasses.replace(result, reloaded=reloaded, reload_note=note)

        self._db.execute(
            """UPDATE repos
                  SET installed_ref = ?, installed_version = ?, available_version = ?,
                      available_ref = ?, last_error = NULL, updated_at = datetime('now')
                WHERE id = ?""",
            (sha, version, version, sha, repo_id),
        )
        await self.refresh_available(repo_id)
        _LOGGER.info("Installed %s at %s", repo.slug, version)
        return result

    async def uninstall(self, repo_id: str, *, force: bool = False) -> RemovalResult:
        repo = self.get(repo_id)
        result = self._installer.remove(repo_id, force=force)
        if not result.clean:
            return result

        if repo.category == Category.PLUGIN.value:
            await self._drop_resource(repo)
        if repo.category == Category.ADDON.value:
            await self._safe(self._hass.reload_store())

        self._db.execute(
            """UPDATE repos
                  SET installed_ref = NULL, installed_version = NULL, updated_at = datetime('now')
                WHERE id = ?""",
            (repo_id,),
        )
        return result

    async def delete(self, repo_id: str, *, force: bool = False) -> RemovalResult:
        result = await self.uninstall(repo_id, force=force)
        if result.clean:
            self._git.forget_mirror(repo_id)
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
    ) -> Repo:
        repo = self.get(repo_id)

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
                      category = ?, hot_reload = ?, updated_at = datetime('now')
                WHERE id = ?""",
            (
                new_credential,
                ref_kind or repo.ref_kind,
                new_pin,
                int(repo.auto_update if auto_update is None else auto_update),
                (category.value if category else repo.category),
                int(repo.hot_reload if hot_reload is None else hot_reload),
                repo_id,
            ),
        )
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

    async def _install_target(self, repo: Repo, ref: str | None, refs: list[Ref]) -> Target:
        """What an install puts on disk: an explicit ref, the pin, or the tracked channel."""
        explicit = ref or (repo.pinned_ref if repo.pinned else None)
        if explicit:
            sha = await self._resolve(repo, explicit)
            return Target(explicit, sha, version_label(explicit, sha, refs))

        if repo.ref_kind == "tag":
            newest = latest_tag(refs)
            if newest:
                return Target(newest, next(r.sha for r in refs if r.name == newest), newest)
            _LOGGER.info("No tags found, falling back to the default branch")
            branch = await self._git.default_branch(repo.id)
        else:
            branch = repo.pinned_ref or await self._git.default_branch(repo.id)
        sha = await self._resolve(repo, branch)
        return Target(branch, sha, branch_version(branch, sha))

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

    async def _hot_reload(self, repo: Repo, layout: Plan, ref: str) -> tuple[bool, str | None]:
        """Load an updated integration without a restart, where the repository and the user allow
        it.

        Returns (reloaded, note): the note says why a restart is still needed, when a reload was
        attempted."""
        if not repo.hot_reload or not self._hass.available:
            return False, None
        if not (await self._psm_manifest(repo.id, ref)).hot_reload:
            return False, None
        if len(layout.domains) != 1:
            return False, "this repository ships several integrations; restart to load them"
        domain = layout.domains[0]
        try:
            await self._hass.reload_integration(domain)
        except HomeAssistantError as err:
            if err.code == "unknown_command":  # the helper isn't installed (or not loaded yet)
                return False, None
            _LOGGER.warning("Restart-free update of %s failed: %s", domain, err)
            return False, f"couldn't load it in place ({err}); restart Home Assistant"
        _LOGGER.info("Loaded %s into Home Assistant without a restart", domain)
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

    async def _drop_resource(self, repo: Repo) -> None:
        url = f"/local/community/{repo.name}/"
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

    async def refresh_available(self, repo_id: str) -> None:
        """Record what the tracked ref currently points at.

        For a tag that is the newest tag. For a branch it is the branch head, so a
        rolling release reports an update whenever the branch moves, which is the
        whole point of tracking one.
        """
        repo = self.get(repo_id)
        refs = await self._git.local_refs(repo_id)
        available, available_ref = repo.installed_version, repo.installed_ref

        if repo.ref_kind == "tag":
            newest = latest_tag(refs)
            if newest and not _installed_is_newer(repo, refs, newest):
                available = newest
                available_ref = next(r.sha for r in refs if r.name == newest)
        else:
            target = repo.pinned_ref or await self._git.default_branch(repo_id)
            head = next((r for r in refs if r.kind == "branch" and r.name == target), None)
            if head:
                available, available_ref = branch_version(target, head.sha), head.sha

        pinned_label = None
        if repo.pinned and repo.pinned_ref:
            try:
                sha = await self._git.resolve(repo_id, repo.pinned_ref)
            except GitError:
                pinned_label = repo.pinned_ref
            else:
                pinned_label = version_label(repo.pinned_ref, sha, refs)

        self._db.execute(
            """UPDATE repos
                  SET available_version = ?, available_ref = ?, pinned_label = ?,
                      last_checked = datetime('now'), last_error = NULL
                WHERE id = ?""",
            (available, available_ref, pinned_label, repo_id),
        )


def _installed_is_newer(repo: Repo, refs: list[Ref], candidate: str) -> bool:
    """Whether the installed commit carries a tag newer than candidate, as after installing a
    prerelease by hand. Offering candidate then would be a downgrade, not an update."""
    installed = [r.name for r in refs if r.kind == "tag" and r.sha == repo.installed_ref]
    return any(version_key(tag) > version_key(candidate) for tag in installed)
