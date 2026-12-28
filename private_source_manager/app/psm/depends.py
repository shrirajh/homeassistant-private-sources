"""All the Python packages that come along with an extension: those that it names, those that they
need, and so on to the end.

An extension names a few, and each of them brings others along that its author may never have heard
of. Whoever takes over one of those has his code running in every house that has the extension. So
none is left out here, whoever else uses it as well.

Which versions they are is worked out in the way that an installer does it, from what the package
index says of each. That can differ from what the installer comes to, so it is told to take these
(isolate.py), and what it has really installed is compared with them."""

from __future__ import annotations

import asyncio
import platform
from collections import deque
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Final

from packaging.markers import default_environment
from packaging.requirements import InvalidRequirement, Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

from .age import parse

#: More than anybody needs. Past that it is not known what comes along, and that is what is said.
MOST: Final = 150
_ROUNDS: Final = 12
#: Python where Home Assistant runs, and the system that this runs on as well.
_WHERE: Final = {
    "sys_platform": "linux", "platform_system": "Linux", "os_name": "posix",
    "implementation_name": "cpython", "platform_python_implementation": "CPython",
}  # fmt: skip

About = Callable[[str, str | None], Awaitable[dict[str, Any]]]


@dataclass
class Package:
    """One that comes along."""

    name: str
    version: str | None
    uploaded: datetime | None = None
    #: Whether it is said which version it has to be.
    pinned: bool = True
    #: Why it was not read.
    problem: str | None = None
    #: Whether it would be the same another time.
    lasting: bool = False
    #: Whether it is asked for with parts that are not installed otherwise.
    extras: bool = False
    #: The packages that need it. Empty if the extension itself names it.
    by: list[str] = field(default_factory=list)
    #: Whether Home Assistant has it already, in a version that fits. Then it is not installed.
    there: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name, "version": self.version, "pinned": self.pinned,
            "problem": self.problem, "by": self.by, "there": self.there,
            "uploaded": self.uploaded.isoformat() if self.uploaded else None,
        }  # fmt: skip

    @classmethod
    def load(cls, kept: dict[str, Any]) -> Package:
        return cls(kept["name"], kept["version"], parse(kept["uploaded"]), kept["pinned"],
                   kept["problem"], kept.get("lasting", False), by=kept["by"],
                   there=kept["there"])  # fmt: skip


@dataclass
class _Wanted:
    name: str
    specs: dict[str, SpecifierSet] = field(default_factory=dict)  # by who says so
    extras: set[str] = field(default_factory=set)

    def allows(self, version: str) -> bool:
        return all(spec.contains(version, prereleases=True) for spec in self.specs.values())


class Tree:
    """``about`` asks the package index: of one version, or of the latest with a list of all."""

    def __init__(
        self, about: About, before: datetime | None = None, there: dict[str, str] | None = None
    ) -> None:  # fmt: skip
        """``before``: where there is a choice, one that has been public since then. ``there`` are
        those that Home Assistant has, by name and version."""
        self._ask, self._known, self._before = about, {}, before
        self._there = there or {}
        self._where = {**default_environment(), **_WHERE, "platform_machine": platform.machine()}

    async def _about(self, name: str, version: str | None = None) -> dict[str, Any]:
        key = (name, version)
        if key not in self._known:
            self._known[key] = await self._ask(name, version)
        return self._known[key]

    async def grow(self, named: list[str]) -> tuple[list[Package], dict[str, dict[str, Any]]]:
        """``named`` as they are in a manifest. Answers with all of them, and with what the index
        says of each, by its name."""
        problems: dict[str, Package] = {}
        roots: list[Requirement] = []
        for text in dict.fromkeys(t.strip() for t in named):
            try:
                one = None if "://" in text else Requirement(text)
            except InvalidRequirement:
                problems[text] = _unread(text, "It could not be understood")
                continue
            if one is None or one.url is not None:
                problems[text] = _unread(text, "It does not come from the package index")
            else:
                roots.append(one)

        chosen: dict[str, Package] = {}
        abouts: dict[str, dict[str, Any]] = {}
        # What one needs may leave another in a version that then needs something else. This settles
        # after a few rounds, or it is not known what an installer would do.
        for _ in range(_ROUNDS):
            wanted = self._collect(roots, chosen, abouts)
            changed = await self._choose(wanted, chosen, abouts)
            for name in chosen.keys() - wanted.keys():
                del chosen[name]
                abouts.pop(name, None)
            if len(chosen) > MOST:
                text = f"more than {MOST} packages"
                problems[text] = _unread(text, "Not all that comes along was gone through")
                break
            if not changed:
                break
        return [*chosen.values(), *problems.values()], abouts

    def _collect(
        self, roots: list[Requirement], chosen: dict[str, Package], abouts: dict[str, dict]
    ) -> dict[str, _Wanted]:
        """Who wants what, going by the versions that there are now."""
        wanted: dict[str, _Wanted] = {}
        waiting = deque((r, "") for r in roots)
        seen: set[tuple[str, str]] = set()
        while waiting:
            one, by = waiting.popleft()
            name = canonicalize_name(one.name)
            entry = wanted.setdefault(name, _Wanted(one.name))
            before = entry.specs.get(by, SpecifierSet())
            entry.specs[by] = before & one.specifier
            entry.extras |= one.extras
            if (info := abouts.get(name)) is None:
                continue
            for extra in ("", *sorted(entry.extras)):
                if (name, extra) in seen:
                    continue
                seen.add((name, extra))
                for text in info["info"].get("requires_dist") or ():
                    try:
                        need = Requirement(text)
                    except InvalidRequirement:
                        continue
                    without = {**self._where, "extra": ""}
                    if need.marker is not None and (
                        not need.marker.evaluate({**self._where, "extra": extra})
                        or (extra and need.marker.evaluate(without))
                    ):
                        continue
                    if need.marker is None and extra:
                        continue
                    waiting.append((need, name))
        for name, entry in wanted.items():
            if name in chosen:
                chosen[name].by = sorted(b for b in entry.specs if b)
        return wanted

    async def _choose(
        self, wanted: dict[str, _Wanted], chosen: dict[str, Package], abouts: dict[str, dict]
    ) -> bool:
        async def one(name: str, entry: _Wanted) -> bool:
            now = chosen.get(name)
            if now is not None and (now.version is None or entry.allows(now.version)):
                return False
            exact = {
                s.version for spec in entry.specs.values() for s in spec
                if s.operator in ("==", "===") and not s.version.endswith("*")
            }  # fmt: skip
            package = Package(entry.name, None, pinned=bool(exact), extras=bool(entry.extras),
                              by=sorted(b for b in entry.specs if b))  # fmt: skip
            chosen[name] = package
            try:
                version = exact.pop() if len(exact) == 1 else None
                if (has := self._there.get(name)) is not None and entry.allows(has):
                    version, package.there = has, True
                if version is None:
                    version = _best_of(await self._about(entry.name), entry, self._before)
                abouts[name] = await self._about(entry.name, version)
                package.version = version or abouts[name]["info"]["version"]
            except Exception as err:
                package.problem = f"It could not be read ({type(err).__name__})"
                abouts.pop(name, None)
            return True

        return any(await asyncio.gather(*(one(n, e) for n, e in list(wanted.items()))))


def _unread(text: str, why: str) -> Package:
    return Package(text, None, pinned=False, problem=why, lasting=True)


def uploaded(files: list[dict[str, Any]]) -> datetime | None:
    """When the last one of them came."""
    return max(filter(None, (parse(f.get("upload_time_iso_8601")) for f in files)), default=None)


def _best_of(about: dict[str, Any], entry: _Wanted, before: datetime | None = None) -> str | None:
    """The newest that everybody can live with, if there is one from before that time. None if the
    index names none but the latest."""
    found = []
    for text, files in (about.get("releases") or {}).items():
        try:
            version = Version(text)
        except InvalidVersion:
            continue
        if files and not all(f.get("yanked") for f in files) and entry.allows(text):
            since = uploaded(files) if before else None
            old = before is None or (since is not None and since <= before)
            found.append((old, not version.is_prerelease, version, text))
    if not found and about.get("releases"):
        raise LookupError("no version of it fits")
    return max(found)[3] if found else None
