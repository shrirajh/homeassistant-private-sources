"""The code that was read, kept for somebody to look at what was found in it.

A finding names a file and a line. What it was found in is a commit, an archive of a release or a
Python package, and all of these are gone again once they have been read. So their text stays here,
for the version that is installed, the one that could be, and the one that was looked at last."""

from __future__ import annotations

import hashlib
import re
import shutil
import time
from collections.abc import Collection
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Final

from . import compiled

_TEXT: Final = frozenset(
    {".cfg", ".css", ".htm", ".html", ".ini", ".js", ".json", ".md", ".mjs", ".pth", ".py", ".pyi",
     ".svg", ".toml", ".ts", ".txt", ".yaml", ".yml", *compiled.SOURCES}
)  # fmt: skip
#: Under this name is what compiled code was made of, or is said to be, apart from the rest.
MADE_OF: Final = "source"
_LARGEST: Final = 4 << 20
_MOST: Final = 60 << 20  # of one version
_KEPT: Final = 90 * 86400  # seconds, of a package that nobody has looked at
_PLACE = re.compile(
    r"(?:(?P<package>[\w.-]+ [\w.!+-]+): )?(?P<file>[^:]+?)(?::(?P<line>\d+))?(?::(?P<column>\d+))?"
    r"(?: \((?P<why>.*)\))?"
)


@dataclass(frozen=True)
class Place:
    """Where something was found: ``card.js:12:5 (eval)``, in a package if one is named."""

    file: str
    line: int | None = None
    column: int | None = None
    why: str | None = None
    package: str | None = None

    @classmethod
    def of(cls, text: str) -> Place:
        found = _PLACE.fullmatch(text)
        if found is None:
            return cls(text)
        line, column = (int(n) if (n := found[k]) else None for k in ("line", "column"))
        return cls(found["file"], line, column, found["why"], found["package"])

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _name(text: str) -> str:
    return re.sub(r"[^\w.!+-]|^\.", "_", text)  # and no folder above, or a hidden one


class Sources:
    def __init__(self, cache: Path) -> None:
        self._folder = cache / "sources"

    def _at(self, repo_id: str, sha: str) -> Path:
        return self._folder / "repos" / _name(repo_id) / _name(sha)

    def _of_package(self, label: str) -> Path:
        return self._folder / "packages" / _name(label)

    def found(self, repo_id: str, folder: str) -> Path:
        """Where the reader keeps what it has found in each file. See scan.py."""
        return self._folder / "found" / _name(repo_id) / f"{_name(folder)}.json"

    def keep(
        self, repo_id: str, sha: str, folders: list[Path], also: Collection[str],
        facts: dict[str, str] | None = None, made_of: tuple[Path, set[str]] | None = None,
    ) -> None:  # fmt: skip
        """``also`` are the versions whose code is to stay as well. ``facts`` is what there is to
        read of what was compiled, by its name, and ``made_of`` where its source is, with the names
        of the files. Runs in a thread."""
        target = self._at(repo_id, sha)
        stay = {_name(one) for one in (sha, *also)}
        if target.parent.is_dir():
            for old in target.parent.iterdir():
                if old.name not in stay:
                    shutil.rmtree(old, ignore_errors=True)
        shutil.rmtree(target, ignore_errors=True)
        for folder in folders:
            _copy(folder, target, None)
        _write(target, facts or {})
        if made_of is not None:
            _copy(made_of[0], target / MADE_OF, made_of[1])
        target.mkdir(parents=True, exist_ok=True)

    def keep_package(
        self, label: str, folder: Path, found: dict[str, dict[str, list[str]]],
        facts: dict[str, str] | None = None, part: str = "",
    ) -> None:  # fmt: skip
        """Only the files that something was found in. ``part`` is for what comes from somewhere
        else, next to what is there."""
        names = {Place.of(p).file for some in found.values() for ps in some.values() for p in ps}
        target = self._of_package(label) / part
        shutil.rmtree(target, ignore_errors=True)
        _copy(folder, target, names)
        _write(target, facts or {})
        target.mkdir(parents=True, exist_ok=True)
        for old in self._of_package(label).parent.iterdir():
            if old.stat().st_mtime < time.time() - _KEPT:
                shutil.rmtree(old, ignore_errors=True)

    def forget(self, repo_id: str) -> None:
        for kind in ("repos", "found"):
            shutil.rmtree(self._folder / kind / _name(repo_id), ignore_errors=True)

    def read(self, repo_id: str, sha: str, place: Place) -> str | None:
        folder = self._of_package(place.package) if place.package else self._at(repo_id, sha)
        path = folder / place.file
        try:
            if not path.resolve().is_relative_to(folder.resolve()):
                return None
            return path.read_text("utf-8", "replace")
        except (OSError, ValueError):
            return None

    def files(self, repo_id: str, sha: str) -> list[str]:
        folder = self._at(repo_id, sha)
        return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())

    def has(self, repo_id: str, sha: str) -> bool:
        return self._at(repo_id, sha).is_dir()

    def excerpt(self, repo_id: str, sha: str, place: Place, around: int = 8) -> str | None:
        """The lines around it, each with its number. Of a line that is very long, a part."""
        text = self.read(repo_id, sha, place)
        if text is None or place.line is None:
            return None
        lines = text.splitlines()
        first, last = max(place.line - around, 1), min(place.line + around, len(lines))
        shown = []
        for number in range(first, last + 1):
            line = lines[number - 1]
            if len(line) > 400:
                middle = (place.column or 1) if number == place.line else 1
                start = max(middle - 300, 0)
                line = f"{'…' if start else ''}{line[start : middle + 300]}…"
                if number != place.line:
                    line = f"{line[:120]}…"
            shown.append(f"{'>' if number == place.line else ' '} {number:>5} | {line}")
        return "\n".join(shown)


def content_of(folders: list[Path]) -> str:
    """The same for the same files, whatever kind they are of. Runs in a thread."""
    whole = hashlib.sha256()
    for folder in folders:
        for path in sorted(folder.rglob("*")):
            name = path.relative_to(folder).as_posix().encode()
            if path.is_symlink():
                whole.update(b"%d link %b" % (len(name), name))
            elif path.is_file():
                with path.open("rb") as file:
                    of_it = hashlib.file_digest(file, "sha256").digest()
                whole.update(b"%d file %b%b" % (len(name), name, of_it))
    return whole.hexdigest()


def _write(target: Path, facts: dict[str, str]) -> None:
    """In place of the files that nobody can read."""
    for name, text in facts.items():
        path = target / name
        if text and path.resolve().is_relative_to(target.resolve()):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")


def _copy(folder: Path, target: Path, only: set[str] | None) -> None:
    total = 0
    for path in sorted(folder.rglob("*")):
        inside = path.relative_to(folder)
        if path.is_symlink() or not path.is_file() or ".git" in inside.parts or (
            path.suffix.lower() not in _TEXT
        ) or (only is not None and inside.as_posix() not in only):  # fmt: skip
            continue
        total += (size := path.stat().st_size)
        if size > _LARGEST or total > _MOST:
            continue
        (target / inside).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target / inside)
