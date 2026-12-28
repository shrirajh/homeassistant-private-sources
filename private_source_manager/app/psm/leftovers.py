"""What an earlier run of ours did not get to clean up, because it was ended all of a sudden.

Keys, packages and unpacked releases only ever are in ``/tmp``, which is memory (``tmpfs`` in the
manifest) and goes with the container. This is about the rest, on the disk: copies of code that a
model was reading, clones of repositories that are not there any more or never came to be, and what
an installation had half done in Home Assistant's folder."""

from __future__ import annotations

import logging
import re
import shutil
from collections.abc import Iterable
from pathlib import Path
from typing import Final

from .content import Targets
from .db import Database
from .isolate import FOLDER

_LOGGER = logging.getLogger(__name__)

#: What a folder was called whose old version this is. See ``Installer._swap``.
_OLD: Final = re.compile(r"\.psm-old-(.+)-[0-9a-f]{32}")
_OURS: Final = re.compile(r"\.psm-(?:new-.+-|helper-|)\w+")


def sweep(db: Database, cache: Path, targets: Targets) -> None:
    """At the start, before anything else is at work. Runs in a thread."""
    repos = {row["id"] for row in db.all("SELECT id FROM repos")}
    for path in cache.glob("*.git"):
        if path.stem not in repos:
            _remove(path)
    for path in (*(cache / "sources/repos").glob("*"), *(cache / "sources/found").glob("*")):
        if path.name not in repos:
            _remove(path)
    _remove(cache / "ahead")
    reviews = db.all("SELECT repo_id, sha FROM ai_reviews WHERE state != 'done'")
    goes_on = {(r["repo_id"], r["sha"]) for r in reviews}
    systems = {f"ahead-{r['what']}" for r in db.all("SELECT what FROM ahead WHERE state != 'done'")}
    for path in (cache / "ai").glob("*"):
        if path.name in systems:
            continue
        for inside in path.glob("*"):
            if (path.name, inside.name) not in goes_on:
                _remove(inside)
        if path.name not in {repo_id for repo_id, _sha in goes_on}:
            _remove(path)
    for folder in _places(db, targets):
        _put_right(folder)


def _places(db: Database, targets: Targets) -> set[Path]:
    """The folders that something is ever installed into."""
    config = targets.ha_config_dir
    found = {
        config / "custom_components", config / "www/community", config / "themes",
        config / "python_scripts", config / "appdaemon/apps", targets.addons_dir,
        *(config / FOLDER).glob("*/custom_components"),
    }  # fmt: skip
    for row in db.all("SELECT path FROM installed_files"):
        path = Path(row["path"])
        found |= {path.parent, path.parent.parent}
    inside = (config, targets.addons_dir)
    return {f for f in found if f != config and any(f.is_relative_to(i) for i in inside)}


def _put_right(folder: Path) -> None:
    """An update takes two renames. If there was only time for the first, the old version is all
    that there is, and goes back to where it was."""
    for path in _named(folder, ".psm-old-*"):
        if (was := _OLD.fullmatch(path.name)) is None:
            continue
        if (target := folder / was[1]).exists():
            _remove(path)
        else:
            path.rename(target)
            _LOGGER.warning("Put %s back, whose update was interrupted", target)
    for path in _named(folder, ".psm-*"):
        if _OURS.fullmatch(path.name):
            _remove(path)


def _named(folder: Path, pattern: str) -> Iterable[Path]:
    return list(folder.glob(pattern)) if folder.is_dir() else []


def _remove(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink(missing_ok=True)
    elif path.is_dir():
        shutil.rmtree(path, ignore_errors=True)
        _LOGGER.info("Removed %s, which was left over", path.name)
