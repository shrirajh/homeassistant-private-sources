"""Transactional installation with a tracked file manifest."""

from __future__ import annotations

import glob
import hashlib
import logging
import os
import shutil
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from . import compiled
from .content import Plan, Targets
from .db import Database
from .isolate import FOLDER

_LOGGER = logging.getLogger(__name__)

_CHUNK = 1 << 16


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(_CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


@dataclass(frozen=True)
class InstallResult:
    files: int
    resource_url: str | None = None
    domain: str | None = None
    addon_slug: str | None = None
    reloaded: bool = False  # loaded into Home Assistant in place, no restart needed
    reload_note: str | None = None  # why it wasn't, when it was attempted
    unchanged: bool = False  # all of it was there already, so there is nothing to load


@dataclass(frozen=True)
class RemovalResult:
    removed: int
    modified: list[str]
    missing: int

    @property
    def clean(self) -> bool:
        return not self.modified


def _protected_directories(targets: Targets) -> set[Path]:
    config = targets.ha_config_dir
    return {
        p
        for p in (
            config,
            config / "custom_components",
            config / "www",
            config / "www" / "community",
            config / "themes",
            config / "python_scripts",
            config / "appdaemon",
            config / "appdaemon" / "apps",
            config / FOLDER,
            targets.addons_dir,
        )
    }


def _forget_compiled(source: Path) -> None:
    """What Python has made of a file that is gone. Nobody else would ever take it away, and the
    folder would stay for it."""
    cache = source.with_name("__pycache__")
    for made in cache.glob(f"{glob.escape(source.stem)}.*.pyc"):
        made.unlink(missing_ok=True)
    if cache.is_dir() and not any(cache.iterdir()):
        cache.rmdir()


class Installer:
    def __init__(self, db: Database, targets: Targets) -> None:
        self._db = db
        self._protected = _protected_directories(targets)

    def apply(self, repo_id: str, plan: Plan) -> InstallResult:
        if plan.swap_roots:
            self._swap(plan)
        else:
            self._write_each(plan)

        self.record(repo_id, plan.destinations)
        _LOGGER.info("Installed %d files for %s", len(plan.files), repo_id)
        return InstallResult(
            files=len(plan.files),
            resource_url=plan.resource_url,
            domain=plan.domain,
            addon_slug=plan.addon_slug,
        )

    def modified(self, repo_id: str) -> list[str]:
        """Files that are no longer as they were installed."""
        rows = self._db.all(
            "SELECT path, sha256 FROM installed_files WHERE repo_id = ?", (repo_id,)
        )
        there = [(r["path"], r["sha256"]) for r in rows if Path(r["path"]).is_file()]
        return [path for path, sha256 in there if sha256_file(Path(path)) != sha256]

    def is_whole(self, repo_id: str) -> bool:
        """Whether every file is there, as it was installed."""
        there = self.tracked(repo_id)
        return all(Path(p).is_file() for p in there) and not self.modified(repo_id)

    def compiled(self, repo_id: str, code: Path) -> dict[str, str]:
        """The files in there that were compiled, with the hash that each had when it was installed.
        What has taken the place of one since then has another one."""
        rows = self._db.all(
            "SELECT path, sha256 FROM installed_files WHERE repo_id = ?", (repo_id,)
        )
        found = {}
        for path, sha256 in ((Path(row["path"]), row["sha256"]) for row in rows):
            if path.is_relative_to(code) and path.is_file():
                with path.open("rb") as file:
                    if compiled.kind(path.name, file.read(8)) is not None:
                        found[path.relative_to(code).as_posix()] = sha256
        return found

    def remove(self, repo_id: str, *, force: bool = False) -> RemovalResult:
        rows = self._db.all(
            "SELECT path, sha256 FROM installed_files WHERE repo_id = ?", (repo_id,)
        )
        removed = 0
        missing = 0
        modified: list[str] = []
        parents: set[Path] = set()

        for row in rows:
            path = Path(row["path"])
            if not path.is_file():
                missing += 1
                continue
            if not force and sha256_file(path) != row["sha256"]:
                modified.append(str(path))
                continue
            path.unlink()
            removed += 1
            parents.add(path.parent)
            if path.suffix == ".py":
                _forget_compiled(path)

        for directory in sorted(parents, key=lambda p: len(p.parts), reverse=True):
            self._prune(directory)

        if not modified:
            self._db.execute("DELETE FROM installed_files WHERE repo_id = ?", (repo_id,))

        _LOGGER.info(
            "Removed %d files for %s, %d missing, %d locally modified",
            removed,
            repo_id,
            missing,
            len(modified),
        )
        return RemovalResult(removed=removed, modified=modified, missing=missing)

    def tracked(self, repo_id: str) -> list[str]:
        return [
            row["path"]
            for row in self._db.all(
                "SELECT path FROM installed_files WHERE repo_id = ? ORDER BY path", (repo_id,)
            )
        ]

    def _swap(self, plan: Plan) -> None:
        """Build the new trees beside the old ones, then exchange each with two renames. If one of
        them fails, those before it are put back."""
        trees = []
        try:
            for root in plan.swap_roots:
                root.parent.mkdir(parents=True, exist_ok=True)
                # By these names it is known what they are, if this is interrupted (leftovers.py).
                staging = root.parent / f".psm-new-{root.name}-{uuid4().hex}"
                trees.append((root, staging, root.parent / f".psm-old-{root.name}-{uuid4().hex}"))
                for source, dest in plan.files:
                    if dest.is_relative_to(root):
                        target = staging / dest.relative_to(root)
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(source, target)
                self._preserve(root, staging, plan)

            begun = []
            try:
                for root, staging, backup in trees:
                    if root.exists():
                        os.replace(root, backup)
                    begun.append((root, backup))
                    os.replace(staging, root)
            except OSError:
                for root, backup in reversed(begun):
                    shutil.rmtree(root, ignore_errors=True)
                    if backup.exists():
                        os.replace(backup, root)
                raise
        finally:
            for _, staging, backup in trees:
                shutil.rmtree(staging, ignore_errors=True)
                shutil.rmtree(backup, ignore_errors=True)

    def _preserve(self, root: Path, staging: Path, plan: Plan) -> None:
        relative = plan.persistent_directory
        if not relative:
            return
        places = [place / relative for place in plan.keep_from.get(root, (root,))]
        source = next((p for p in places if p.is_dir()), None)
        if source is None:
            return
        target = staging / relative
        shutil.rmtree(target, ignore_errors=True)
        shutil.copytree(source, target)
        _LOGGER.info("Preserved %s across the upgrade", relative)

    def _write_each(self, plan: Plan) -> None:
        for source, dest in plan.files:
            dest.parent.mkdir(parents=True, exist_ok=True)
            temporary = dest.parent / f".psm-{uuid4().hex}"
            shutil.copy2(source, temporary)
            os.replace(temporary, dest)

    def record(self, repo_id: str, files: list[Path]) -> None:
        """These are what is installed of it."""
        rows = [(repo_id, str(path), sha256_file(path)) for path in files]
        with self._db.transaction() as conn:
            conn.execute("DELETE FROM installed_files WHERE repo_id = ?", (repo_id,))
            conn.executemany(
                "INSERT INTO installed_files (repo_id, path, sha256) VALUES (?, ?, ?)", rows
            )

    def _prune(self, directory: Path) -> None:
        current = directory
        while current.is_dir() and current not in self._protected:
            if any(current.iterdir()):
                return
            current.rmdir()
            current = current.parent
