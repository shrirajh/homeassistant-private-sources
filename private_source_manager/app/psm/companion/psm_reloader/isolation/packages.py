"""The Python packages that an extension asks for.

Home Assistant installs those of its integrations next to its own, with all its rights. But a
package may run code while it is installed, and leave files that every Python there runs when it
starts. For an extension that is kept apart that would be the way out: it would only have to name
one. So its packages go to a folder that nobody but it looks into, and a process that is as confined
as the extension itself puts them there.

What Home Assistant has already in the version that is wanted is taken from there."""

from __future__ import annotations

import contextlib
import importlib.metadata
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

from . import confine
from .compared import version

#: Seconds. Some are large, and some are made on the spot.
PATIENCE: Final = 900.0
#: Until the next version of Home Assistant, which comes with another file system.
_ALWAYS: Final = Path("/var/cache/psm")
#: In the folder with the packages.
INSTALLED: Final = "psm_installed.json"


def _base() -> Path:
    if os.access(_ALWAYS.parent, os.W_OK):
        return _ALWAYS
    return Path(tempfile.gettempdir()) / f"psm-packages-{os.getuid()}"


class Packages:
    """Those of one extension, in one folder."""

    def __init__(
        self, domain: str, requirements: list[str], base: Path | None = None,
        read: dict[str, str] | None = None,
    ) -> None:  # fmt: skip
        """``read``: the versions that somebody could look at before, and so those to take."""
        self.folder = (base or _base()) / domain
        self._listed = self.folder.with_name(f"{domain}.json")
        self.missing = [r for r in requirements if not _is_there(r)]
        self.read = [f"{n}=={v}" for n, v in sorted((read or {}).items())]
        self._which = {"python": sys.version, "home_assistant": version(),
                       "requirements": sorted(self.missing), "read": self.read}  # fmt: skip

    def ready(self) -> bool:
        """Whether there is nothing to be done."""
        if not self.missing:
            return True
        try:
            return json.loads(self._listed.read_text("utf-8")) == self._which
        except (OSError, ValueError):
            return False

    def installed(self) -> dict[str, str]:
        """What came of it, by name and version: with all that came along."""
        try:
            # Code of others has been at work in there, and may have left a link to something.
            with open(os.open(self.folder / INSTALLED, os.O_RDONLY | os.O_NOFOLLOW)) as file:
                found = json.load(file)
            return {str(k): str(v) for k, v in found.items()}
        except (OSError, ValueError, AttributeError):
            return {}

    def forget(self) -> None:
        """The extension has been removed."""
        shutil.rmtree(self.folder, ignore_errors=True)
        self._listed.unlink(missing_ok=True)

    def begin(self) -> None:
        shutil.rmtree(self.folder, ignore_errors=True)
        self._listed.unlink(missing_ok=True)
        self.folder.mkdir(parents=True)

    def done(self) -> None:
        self._listed.write_text(json.dumps(self._which), encoding="utf-8")


def constraints() -> Path:
    import homeassistant

    return Path(homeassistant.__file__ or "").with_name("package_constraints.txt")


def _is_there(requirement: str) -> bool:
    try:
        from homeassistant.util.package import is_installed
    except ImportError:
        return False  # then it gets all of them itself
    return is_installed(requirement)


def limits(folder: Path, unheld: bool = False) -> dict[str, Any]:
    """What the process that does it may touch: that folder, and nothing that is anybody's."""
    found = confine.usual("/nonexistent", "nobody", "/nonexistent")
    return {
        **{name: [] for name in ("orders", "own", "readonly", "secrets")},
        "config": None, "place": "/nonexistent", "writable": [str(folder)], "devices": [],
        "unheld": unheld, "siblings": [[str(folder.parent), str(folder)]],
        "keep": ["chown", "dac_override", "fowner"],
        "hidden": [*found["hidden"], "/backup", "/config", "/data", "/homeassistant", "/media",
                   "/share", "/ssl", "/addon_configs"],
    }  # fmt: skip


def install(
    requirements: list[str], folder: str, constraints: str, read: list[str] | None = None
) -> int:
    """In that process, from which nothing else is to be done."""
    os.environ.pop("PYTHONPATH", None)
    there = Path(folder)
    wanted = there / "psm_read.txt"
    # Home Assistant's own come first: there it is one version for all.
    fixed = _names_in(Path(constraints).read_text("utf-8"))
    wanted.write_text("\n".join(r for r in read or () if _name_of(r) not in fixed), "utf-8")
    code = 1
    # Rather in other versions than not at all. Then somebody is told that nobody has read them.
    for more in (["--constraint", str(wanted)], []):
        code = subprocess.run(
            [sys.executable, "-m", "uv", "pip", "install", "--quiet", "--no-cache", "--target",
             folder, "--index-strategy", "unsafe-first-match", "--constraint", constraints, *more,
             *requirements],
            check=False, stdin=subprocess.DEVNULL, stdout=2,
        ).returncode  # fmt: skip
        if code == 0:
            break
    wanted.unlink()
    if code == 0:
        found = {}
        for about in there.glob("*.dist-info"):
            one = importlib.metadata.PathDistribution(about)
            with contextlib.suppress(KeyError, TypeError):
                found[_name_of(one.metadata["Name"])] = one.version
        (there / INSTALLED).write_text(json.dumps(found, sort_keys=True), "utf-8")
        _drop_what_is_there(there)
    return code


def _name_of(requirement: str) -> str:
    found = re.match(r"[\w.-]+", requirement.strip())
    return re.sub(r"[-_.]+", "-", found[0]).lower() if found else ""


def _names_in(constraints: str) -> set[str]:
    lines = (line.partition("#")[0].strip() for line in constraints.splitlines())
    return {_name_of(line) for line in lines if "==" in line}


def _drop_what_is_there(folder: Path) -> None:
    """Of what those need in turn, Home Assistant has most, and in the same version."""
    for about in folder.glob("*.dist-info"):
        one = importlib.metadata.PathDistribution(about)
        with contextlib.suppress(importlib.metadata.PackageNotFoundError, KeyError):
            if importlib.metadata.version(one.metadata["Name"]) != one.version:
                continue
            for file in one.files or ():
                path = Path(os.path.normpath(folder / file))
                if folder in path.parents:
                    path.unlink(missing_ok=True)
            shutil.rmtree(about, ignore_errors=True)
    for path in sorted(folder.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()


def install_apart(
    packages: Packages, room: Path, hidden: list[str], enter: Callable[[], None] = lambda: None
) -> str | None:
    """For a process that has nothing else to do meanwhile. Says what went wrong. ``enter`` is for
    its limits on the network."""
    if packages.ready():
        return None
    packages.begin()
    room.mkdir(parents=True, exist_ok=True)
    listed = str(constraints())
    told = room / "installing"
    if (child := os.fork()) == 0:
        code = 1
        try:
            enter()
            with open(told, "w") as says:
                os.dup2(says.fileno(), 2)
            apart = confine.own_namespaces()
            if apart and (inner := os.fork()) != 0:
                os._exit(os.waitstatus_to_exitcode(os.waitpid(inner, 0)[1]) & 0xFF)
            allowed = limits(packages.folder)
            allowed["hidden"] += hidden
            confine.confine(str(room), allowed, apart=apart)  # as far as the extension itself is
            code = install(packages.missing, str(packages.folder), listed, packages.read)
        except BaseException as err:
            sys.stderr.write(f"{type(err).__name__}: {err}\n")
        finally:
            os._exit(code)
    if os.waitstatus_to_exitcode(os.waitpid(child, 0)[1]) != 0:
        return f"its packages could not be installed: {told.read_text('utf-8', 'replace')[-500:]}"
    packages.done()
    return None
