"""Looks through a new version of Home Assistant, or of its operating system, before somebody
installs it: what is different, which new risks that brings, and what a language model notices.

A new version of Home Assistant changes tens of thousands of lines. So this begins by itself when
one is offered, and works at night, for as many nights as it takes. It gets the source of both
versions from where Home Assistant publishes it, and has ``compare.py`` find out what is different.
That does not go by the reviewed list: also what somebody has been through already for a new version
of this app is in there, for whoever wants to have a look of their own.

It decides nothing. What a new version adds stays out of reach for extensions until it is on the
list, whatever is said here."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import re
import shutil
import sys
import time
from collections.abc import Callable, Iterator
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Final

from packaging.version import InvalidVersion, Version

from . import harness, triage
from .ai import AT_ONCE, Reviews
from .db import Database
from .gitops import Git, GitError
from .harness import HarnessError, Server
from .hass import HomeAssistant, HomeAssistantError
from .triage import Entry, Unit

_LOGGER = logging.getLogger(__name__)

NAMES: Final = {"core": "Home Assistant", "os": "Home Assistant OS"}
_HOME: Final = "https://github.com/home-assistant"
_HOMES: Final = {
    "core": f"{_HOME}/core", "os": f"{_HOME}/operating-system", "build": f"{_HOME}/buildroot",
}  # fmt: skip
#: Of the source of each, what is compared.
_CORE: Final = (
    ":(glob)homeassistant/**/*.py", ":(glob)homeassistant/components/*/manifest.json",
    ":(glob)homeassistant/components/*/services.yaml", "homeassistant/package_constraints.txt",
)  # fmt: skip
_BUILD: Final = (":(glob)package/**/*.mk", ":(glob)package/**/*.hash")
_PROGRAM: Final = Path(__file__).with_name("compare.py")
_TIMEOUT: Final = 3600.0
#: Megabytes that have to be free, or Home Assistant itself might have to go.
_ROOM: Final = {"core": 700, "os": 200}
#: Asked for at a time. Whoever else wants something of the model has a turn after that.
_BATCH: Final = 12
#: One that is too hard for it may fail. So many in a row have another reason.
_TOO_MANY: Final = 6
_CHECK: Final = 6 * 3600.0  # seconds between looking for a new version
_AGAIN: Final = 3600.0  # after something went wrong
_INTRO: Final = {
    "core": "functions and parts of files are new or have changed: what extensions can reach, "
    "Home Assistant's own files, and those of the integrations that are used here.",
    "os": "parts of files are new or have changed. Most of what is in the system was made by "
    "others, such as Linux. Of that there are only the versions, at the end.",
}


@dataclass
class Found:
    """What is different between two versions."""

    functions: list[Entry]
    files: list[Entry]
    rest: dict[str, list[str]]

    @classmethod
    def load(cls, kept: dict[str, Any]) -> Found:
        return cls(*([Entry(**one) for one in kept[k]] for k in ("functions", "files")),
                   kept["rest"])  # fmt: skip

    def dump(self) -> str:
        return json.dumps(asdict(self))

    @property
    def all(self) -> list[Entry]:
        return [*self.functions, *self.files]


@dataclass
class Going:
    """The one that is being worked on."""

    what: str
    step: str = "comparing"  # reading
    units: int = 0
    done: int = 0
    now: dict[str, str] = field(default_factory=dict)
    stop: asyncio.Event = field(default_factory=asyncio.Event)


class Ahead:
    def __init__(
        self, db: Database, git: Git, hass: HomeAssistant, ai: Reviews, cache: Path,
        homes: dict[str, str] = _HOMES, clock: Callable[[], datetime] = datetime.now,
    ) -> None:  # fmt: skip
        self._db, self._git, self._hass, self._ai = db, git, hass, ai
        self._cache, self._homes, self._clock = cache, homes, clock
        #: What there is, and what is on offer.
        self._versions: dict[str, tuple[str | None, str | None]] = {}
        self._checked = 0.0
        self._found: dict[str, Found] = {}
        self._planned: dict[str, tuple[tuple, list[Unit]]] = {}
        self._going: Going | None = None
        #: Somebody does not want to wait for the night.
        self._at_once: set[str] = set()
        self._trouble: dict[str, tuple[float, str]] = {}
        self._wake = asyncio.Event()

    # --- when ------------------------------------------------------------------------------

    def settings(self) -> dict[str, Any]:
        row = self._db.one("SELECT value FROM meta WHERE key = 'ahead'")
        kept = {"on": True, "from": 1, "to": 6} | (json.loads(row["value"]) if row else {})
        return kept | {"ai": self._ai.server() is not None, "clock": f"{self._clock():%H:%M}"}

    def set(self, said: dict[str, Any]) -> dict[str, Any]:
        hours = [int(said[k]) for k in ("from", "to")]
        if not all(0 <= hour < 24 for hour in hours):
            raise HarnessError("These are hours, from 0 to 23")
        kept = {"on": bool(said.get("on")), "from": hours[0], "to": hours[1]}
        self._db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('ahead', ?)",
                         (json.dumps(kept),))  # fmt: skip
        self._wake.set()
        return self.settings()

    def _is_time(self) -> bool:
        """Without a model there is only the comparison, and that somebody has to ask for."""
        kept, hour = self.settings(), self._clock().hour
        if not kept["on"] or not kept["ai"]:
            return False
        begin, end = kept["from"], kept["to"]
        return begin == end or (begin <= hour < end if begin < end else hour >= begin or hour < end)

    def _may(self, what: str) -> bool:
        return what in self._at_once or self._is_time()

    async def check(self, *, older_than: float = 0.0) -> None:
        """Whether there is another version on offer than the last time."""
        if self._checked and time.monotonic() - self._checked < older_than:
            return
        if not self._hass.available:
            return
        self._checked = time.monotonic()
        self._versions = {
            "core": await self._hass.core_versions(), "os": await self._hass.system_versions(),
        }  # fmt: skip
        for what, (now, newest) in self._versions.items():
            row = self._row(what)
            if row is not None and row["state"] != "done" and now == row["after"]:
                self._halt(what)
                self._db.execute("DELETE FROM ahead WHERE what = ?", (what,))  # too late for it
            if not _is_newer(newest, now) or (
                row is not None and (row["before"], row["after"]) == (now, newest)
            ):
                continue
            self._halt(what)
            self._found.pop(what, None)
            self._trouble.pop(what, None)
            self._db.execute(
                "INSERT OR REPLACE INTO ahead (what, before, after, state) "
                "VALUES (?, ?, ?, 'open')",
                (what, now, newest),
            )
            _LOGGER.info("%s %s is there, after %s", NAMES[what], newest, now)
        self._wake.set()

    # --- what the page does ------------------------------------------------------------------

    def go(self, what: str, how: str) -> None:
        """``now``, ``pause`` or ``on``, which is to go on when it is time."""
        if self._row(what) is None:
            raise HarnessError(f"There is no new version of {NAMES.get(what, what)}")
        if how == "pause":
            self._at_once.discard(what)
            self._set_state(what, "paused")
            self._halt(what)
        else:
            if how == "now":
                self._at_once.add(what)
            self._trouble.pop(what, None)
            self._set_state(what, "open")
        self._wake.set()

    def about(self) -> list[dict[str, Any]]:
        """Of each what there is, what is on offer, and how far it is with that."""
        said = []
        for what, name in NAMES.items():
            now, newest = self._versions.get(what, (None, None))
            one: dict[str, Any] = {"what": what, "name": name, "installed": now, "newest": newest,
                                   "state": None}  # fmt: skip
            if row := self._row(what, "what, before, after, state, found IS NOT NULL AS there"):
                going = self._going if self._going and self._going.what == what else None
                one |= {
                    "before": row["before"], "after": row["after"], "state": row["state"],
                    "why": self._trouble.get(what, (0, None))[1], "compared": bool(row["there"]),
                    "at_once": what in self._at_once,
                    "links": _links(what, row["before"], row["after"]),
                }  # fmt: skip
                if going is not None:
                    one |= {"state": going.step, "units": going.units, "done": going.done,
                            "now": sorted(set(going.now.values()))}  # fmt: skip
            if one["state"] or now:
                said.append(one)
        return said

    def details(self, what: str) -> dict[str, Any]:
        """All of it in its order, without the differences, which are much."""
        found = self._load(what)
        listed = []
        for entry in sorted(found.all, key=lambda e: e.rank):
            one = entry.as_dict()
            has = one.pop("diff")
            todo = any(f["code"] in triage.TO_DO for f in entry.findings)
            listed.append(one | {"group": entry.group, "todo": todo, "has_diff": bool(has),
                                 "part": "function" if entry.items else "file"})  # fmt: skip
        return {"entries": listed, "rest": found.rest}

    def difference(self, what: str, name: str) -> str:
        return next(("\n".join(e.diff) for e in self._load(what).all if e.name == name), "")

    def report(self, what: str, *, short: bool = False) -> str:
        found, row = self._load(what), self._row(what)
        title = f"{NAMES[what]} {row['after']}, after {row['before']}"
        return triage.report(found.all, found.rest, title, _INTRO[what], short=short)

    # --- the work ----------------------------------------------------------------------------

    async def watch(self) -> None:
        while True:
            self._wake.clear()
            try:
                await self.check(older_than=_CHECK)
                if (what := self._next()) is not None:
                    await self._work(what)
                    continue
            except Exception:
                _LOGGER.exception("Looking through what is new has failed")
            with contextlib.suppress(TimeoutError):
                await asyncio.wait_for(self._wake.wait(), 300)

    def _next(self) -> str | None:
        for row in self._db.all("SELECT what FROM ahead WHERE state = 'open' ORDER BY what DESC"):
            what = row["what"]  # the system first, which is a matter of minutes
            again, _ = self._trouble.get(what, (0.0, ""))
            if self._may(what) and time.monotonic() >= again:
                return what
        return None

    async def _work(self, what: str) -> None:
        row, going = self._row(what), Going(what)
        self._going = going
        try:
            if row["found"] is None or not self._code(what).is_dir():
                await self._compare(what, row["before"], row["after"])
            self._trouble.pop(what, None)
            server = self._ai.server()
            if server is None or await self._read(what, server, going):
                await self._finish(what)
        except (HarnessError, GitError, OSError) as err:
            _LOGGER.warning("Could not look through the new %s: %s", NAMES[what], err)
            self._trouble[what] = (time.monotonic() + _AGAIN, str(err))
            self._at_once.discard(what)
        finally:
            self._going = None

    async def close(self) -> None:
        """What is open goes on after the next start."""
        if self._going is not None:
            self._going.stop.set()

    def _halt(self, what: str) -> None:
        if self._going is not None and self._going.what == what:
            self._going.stop.set()

    async def _compare(self, what: str, before: str, after: str) -> None:
        if (free := _free()) is not None and free < _ROOM[what]:
            raise HarnessError(f"There is not enough memory free for it now ({free} MB, and it "
                               f"wants {_ROOM[what]})")  # fmt: skip
        folder, mirrors = self._cache / "ahead" / what, [f"ahead-{what}", "ahead-build"]
        await asyncio.to_thread(shutil.rmtree, folder, ignore_errors=True)
        was, now = folder / "before", folder / "now"
        try:
            tags = [f"refs/tags/{v}:refs/tags/{v}" for v in (before, after)]
            await self._git.fetch(mirrors[0], self._homes[what], tags, _TIMEOUT)
            only = _CORE if what == "core" else ()
            for version, target in ((before, was), (after, now)):
                await self._git.unpack(mirrors[0], f"refs/tags/{version}", target, only)
            more: list[str] = []
            if what == "core":
                with contextlib.suppress(HomeAssistantError):
                    names = await self._hass.integrations()
                    more = [n for n in names if re.fullmatch(r"\w+", n)]
            else:
                made = [await self._git.commit_of(mirrors[0], f"refs/tags/{v}", "buildroot")
                        for v in (before, after)]  # fmt: skip
                if all(made):
                    await self._git.fetch(mirrors[1], self._homes["build"], made, _TIMEOUT)
                    for commit, name in zip(made, ("build-before", "build"), strict=True):
                        await self._git.unpack(mirrors[1], commit, folder / name, _BUILD)
                more = [str(folder / "build-before"), str(folder / "build")]
                with contextlib.suppress(HomeAssistantError):
                    more.append(await self._hass.device())
            said = await _run("core" if what == "core" else "system", str(was), str(now), *more)
            found = Found.load(json.loads(said))
            await asyncio.to_thread(triage.lay_out, now, found.all, self._code(what),
                                    everything=what == "os")  # fmt: skip
        finally:
            await asyncio.to_thread(shutil.rmtree, folder, ignore_errors=True)
            for name in mirrors:
                self._git.forget_mirror(name)
        self._found[what] = found
        self._db.execute("UPDATE ahead SET found = ? WHERE what = ? AND after = ?",
                         (found.dump(), what, after))  # fmt: skip

    async def _read(self, what: str, server: Server, going: Going) -> bool:
        """Answers whether it has gone through all of it. If not, it goes on another time."""
        if harness.node() is None:
            raise HarnessError("Node.js is missing here, which the review needs")
        todo = self._units(self._load(what), server, what)
        there = self._said(what)
        open_ = [u for u in todo if u.key not in there]
        folder = self._cache / "ai" / f"ahead-{what}"
        going.step, going.units, going.done = "reading", len(todo), len(todo) - len(open_)
        failed: dict[str, str] = {}
        in_a_row = 0

        def ended(unit: Unit, said: dict[str, Any]) -> None:
            nonlocal in_a_row
            going.done += 1
            in_a_row = in_a_row + 1 if said["why"] is not None else 0
            if said["why"] is None:
                self._db.execute(
                    "INSERT OR REPLACE INTO ahead_units (key, what, said) VALUES (?, ?, ?)",
                    (unit.key, what, json.dumps(said)),
                )
            else:
                failed[unit.key] = said["why"]
            (folder / "at" / f"{unit.key}.sqlite").unlink(missing_ok=True)

        for some in _batches(open_):
            if going.stop.is_set() or not self._may(what):
                return False
            async with self._ai.one:
                if going.stop.is_set():
                    return False
                listening = triage.Listening(some, ended)
                going.now = listening.now
                job = triage.job_for(some, some[0].task, server, folder, AT_ONCE)
                whole = await harness.run(job, listening, going.stop, self._ai.authorities())
            if not whole:
                return False
            if in_a_row >= _TOO_MANY:
                await self._ai.models(server.url, server.key)  # which says so if it is not there
                raise HarnessError(f"The AI fails with everything: {failed[some[-1].key]}")
        return True

    async def _finish(self, what: str) -> None:
        found, row = self._load(what), self._row(what)
        server = self._ai.server()
        if server is not None:
            keys = {u.key for u in self._units(found, server, what)}
            for old in self._said(what).keys() - keys:  # of the version before
                self._db.execute("DELETE FROM ahead_units WHERE key = ?", (old,))
        self._db.execute("UPDATE ahead SET found = ?, state = 'done' WHERE what = ?",
                         (found.dump(), what))  # fmt: skip
        self._at_once.discard(what)
        await asyncio.to_thread(
            shutil.rmtree, self._cache / "ai" / f"ahead-{what}", ignore_errors=True
        )
        if not self._hass.available:
            return
        groups = [e.group for e in found.all]
        todo = sum(any(f["code"] in triage.TO_DO for f in e.findings) for e in found.all)
        lines = [f"- {groups.count('risks')} places with a new risk, found by comparing the code"]
        if server is not None:
            lines += [f"- {groups.count('noted')} more in which an AI has noticed something",
                      f"- {todo} that you may have to do something about, it says"]  # fmt: skip
        await self._hass.notify(
            f"What is new in {NAMES[what]} {row['after']}",
            f"The code has been compared with {row['before']}, which you have:\n"
            + "\n".join(lines) + "\n\nSee the Home Assistant tab in the Private Sources panel.",
            f"psm_ahead_{what}",
        )  # fmt: skip

    # --- what is kept ------------------------------------------------------------------------

    def _row(self, what: str, fields: str = "*") -> Any:
        return self._db.one(f"SELECT {fields} FROM ahead WHERE what = ?", (what,))  # noqa: S608

    def _set_state(self, what: str, state: str) -> None:
        self._db.execute("UPDATE ahead SET state = ? WHERE what = ?", (state, what))

    def _code(self, what: str) -> Path:
        return self._cache / "ai" / f"ahead-{what}" / "code"

    def _said(self, what: str) -> dict[str, dict[str, Any]]:
        return {row["key"]: json.loads(row["said"]) for row in self._db.all(
            "SELECT key, said FROM ahead_units WHERE what = ?", (what,))}  # fmt: skip

    def _load(self, what: str) -> Found:
        """With all that was said so far."""
        if (found := self._found.get(what)) is None:
            row = self._row(what)
            if row is None or row["found"] is None:
                raise HarnessError("There is nothing to be seen of it yet")
            found = self._found[what] = Found.load(json.loads(row["found"]))
        if (server := self._ai.server()) is not None and self._row(what)["state"] != "done":
            said = self._said(what)
            for unit in self._units(found, server, what):
                if unit.key in said:
                    triage.put(unit, said[unit.key])
        return found

    def _units(self, found: Found, server: Server, what: str) -> list[Unit]:
        """What matters most is first, for somebody may look before the end."""
        which = (id(found), server.model, server.thinking)
        if what in self._planned and self._planned[what][0] == which:
            return self._planned[what][1]
        files = triage.FILES if what == "core" else triage.SYSTEM
        all_ = [*triage.units(found.functions, server, triage.FUNCTIONS),
                *triage.units(found.files, server, files)]  # fmt: skip

        def rank(unit: Unit) -> int:
            if any(e.risks for e in unit.entries):
                return 0
            return 2 if all(e.listed for e in unit.entries) else 1

        self._planned[what] = (which, sorted(all_, key=rank))
        return self._planned[what][1]


def _batches(units: list[Unit]) -> Iterator[list[Unit]]:
    """All in one have the same task."""
    some: list[Unit] = []
    for unit in units:
        if some and (len(some) == _BATCH or some[0].task is not unit.task):
            yield some
            some = []
        some.append(unit)
    if some:
        yield some


def _is_newer(one: str | None, other: str | None) -> bool:
    try:
        return bool(one and other) and Version(one) > Version(other)
    except InvalidVersion:
        return False


def _links(what: str, before: str, after: str) -> list[dict[str, str]]:
    home = _HOMES[what]
    found = [("Release notes", f"{home}/releases/tag/{after}"),
             ("All changes", f"{home}/compare/{before}...{after}")]  # fmt: skip
    if what == "core":
        month = ".".join(after.split(".")[:2])
        address = f"https://www.home-assistant.io/changelogs/core-{month}"
        found.insert(0, ("Everything in this month's version", address))
    return [{"text": text, "url": url} for text, url in found]


def _free() -> int | None:
    """Megabytes that a program can have without anybody else having to give some up."""
    try:
        text = Path("/proc/meminfo").read_text("ascii")
    except OSError:
        return None
    found = re.search(r"^MemAvailable:\s+(\d+) kB", text, re.M)
    return int(found[1]) // 1024 if found else None


async def _run(*args: str) -> bytes:
    """The comparison, in a process of its own: what that takes is free again afterwards."""
    environment = {k: os.environ[k] for k in ("PATH", "LANG", "SystemRoot") if k in os.environ}
    process = await asyncio.create_subprocess_exec(
        sys.executable, "-I", str(_PROGRAM), *args, env=environment,
        stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )  # fmt: skip
    try:
        async with asyncio.timeout(_TIMEOUT):
            said, trouble = await process.communicate()
    except TimeoutError:
        raise HarnessError("Comparing the two versions takes too long here") from None
    finally:
        if process.returncode is None:
            process.kill()
            await process.wait()
    if process.returncode:
        _LOGGER.warning("The comparison has failed: %s", trouble.decode("utf-8", "replace")[-2000:])
        raise HarnessError("The two versions could not be compared, see the log")
    return said
