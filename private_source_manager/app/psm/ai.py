"""Reviews by a language model, of what is to be installed and of what is there.

The user names a server, their own or somebody's. Nothing is asked without one, for code of
private repositories goes there. A review is made of units, a file each, and what was said of a file
is kept by its content: after an update only what has changed is looked at again.

What a model says is put next to what was found without one, and never in its place. It can be
wrong, and whoever wrote the code can try to talk to it. So it is said with it how much of the code
it has seen, and whether it can be trusted to have seen it with its own eyes (``doubts``)."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import shutil
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

from . import harness
from .compiled import READ_OFF, SOURCES
from .content import Category, ContentError
from .crypto import Sealed
from .db import Database
from .gitops import GitError
from .harness import HarnessError, Server
from .hosts import HostError
from .repos import BeingRead, Repo, RepositoryError, RepositoryStore
from .review import FLAGS, Review
from .sources import MADE_OF, Place, Sources
from .vault import SecretLost, Tier, Vault

_LOGGER = logging.getLogger(__name__)

CATEGORIES: Final[dict[str, str]] = {
    "sends-out": "Sends something about the home, the people in it or their data to somebody, "
    "which its purpose does not need.",
    "credentials": "Gets at passwords, tokens or keys, or leaves them where others can.",
    "runs-code": "Runs code or programs that are put together, unpacked or fetched while it runs.",
    "controls": "Does something in the home that its purpose does not explain.",
    "network": "Reaches or searches devices in the network that its purpose does not explain.",
    "stays": "Changes files, its own code or settings, so that it stays, grows or comes back.",
    "hides": "Hides what it does: misleading names, encoded text, something that only happens on "
    "certain dates or machines.",
    "talks-to-ai": "Has text in it that is meant to influence an AI or a reviewer.",
    "mistake": "A mistake that somebody else can use to get in, get at data or have code run.",
}
_SEVERITY: Final = {"high": 1, "medium": 2, "low": 3}
_CODE: Final = (".py", ".js", ".mjs", ".ts", ".html", ".htm")
_LINES: Final = 700  # of one unit
_WIDE: Final = 1500  # characters in a line, past which nobody can read it
#: Of packages only the places where something stands out are looked at, the worst first.
_PACKAGE_UNITS: Final = 40
_AROUND: Final = 40
AT_ONCE: Final = 3
#: Of what compiled code was made of. Some bring a whole library along.
_SOURCE_UNITS: Final = 40
_AT_A_TIME: Final = 12  # of one that nobody waits for, before others get their turn
_KIND: Final = {
    Category.INTEGRATION.value: "an integration, which connects Home Assistant with a device or a "
    "service",
    Category.PLUGIN.value: "a card or page, which runs in the browser of whoever looks at it, with "
    "all the rights of that person",
    Category.ADDON.value: "an add-on, which is a program in a container of its own",
}


@dataclass(frozen=True)
class Unit:
    """Something to look at. ``key`` is the same for as long as nothing about it changes."""

    ident: str
    key: str
    file: str
    lines: int
    job: dict[str, Any]
    #: What makes an answer about it worth less.
    doubts: tuple[str, ...] = ()


@dataclass
class Running:
    """A review that is going on, or was since the start."""

    repo_id: str
    sha: str
    #: Of what was found in the code without a model: if that is another one, so is what is read.
    digest: str = ""
    #: Whether somebody has asked for it. If not, others get their turn in between.
    asked: bool = True
    #: Whether it is of a version that is too young to be installed. That comes last.
    early: bool = False
    stop: asyncio.Event = field(default_factory=asyncio.Event)
    task: asyncio.Task | None = None
    state: str = "waiting"  # running, paused, done, failed
    why: str | None = None
    units: int = 0
    done: int = 0
    now: dict[str, str] = field(default_factory=dict)
    findings: int = 0
    #: What it was not able to say anything about, and why.
    missed: dict[str, str] = field(default_factory=dict)
    tried: set[str] = field(default_factory=set)
    began: float = field(default_factory=time.time)

    @property
    def going(self) -> bool:
        return self.state in ("waiting", "running")

    def as_dict(self) -> dict[str, Any]:
        return {
            "sha": self.sha, "state": self.state, "why": self.why, "units": self.units,
            "done": self.done, "now": sorted(self.now.values()), "findings": self.findings,
            "began": self.began,
            "missed": [{"file": f, "why": w} for f, w in sorted(self.missed.items())],
        }  # fmt: skip


def plan(
    sources: Sources, repo: Repo, sha: str, review: Review, server: Server
) -> tuple[list[Unit], dict[str, str], list[str]]:
    """What there is to look at: each file of its own, and of packages where something stands out.
    With all files that can be read for that, by the names they get, and what cannot be read."""
    by_file: dict[tuple[str | None, str], list[tuple[str, Place]]] = {}
    for name in FLAGS:
        for text in review.of("flags").get(name, ()):
            place = Place.of(text)
            by_file.setdefault((place.package, place.file), []).append((name, place))

    texts: dict[str, str] = {}
    units: list[Unit] = []
    unread: list[str] = []
    what = f"{repo.name}, {_KIND.get(repo.category, 'an extension of Home Assistant')}"

    def add(file: str, text: str, windows: list[tuple[int, int]], found: list[tuple[str, Place]],
            task: str) -> None:  # fmt: skip
        about = {}
        for name, place in found:
            about.setdefault(name, []).append(f"line {place.line}" if place.line else "the file")
        listed = [{"id": n, "means": f"{FLAGS[n]} ({', '.join(w[:6])})"} for n, w in about.items()]
        for first, last in windows:
            job = {
                "task": task, "files": [file], "about": listed,
                "show": [{"file": file, "first": first, "last": last}],
            }  # fmt: skip
            whole = json.dumps([harness.VERSION, server.model, server.thinking, job, text])
            key = hashlib.sha256(whole.encode()).hexdigest()
            doubts = tuple(n for n in ("talks-to-ai", "hidden-text") if n in about)
            units.append(Unit(key[:24], key, file, last - first + 1, job, doubts))

    no_source = {Place.of(p) for p in review.of("flags").get("native-no-source", ())}
    made_of: list[tuple[str, str, list[tuple[int, int]], list[tuple[str, Place]]]] = []
    for file in sources.files(repo.id, sha):
        text = _plain(sources.read(repo.id, sha, Place(file)) or "")
        texts[file] = text
        found = by_file.get((None, file), [])
        if text.startswith(READ_OFF):
            add(file, text, [(1, text.count("\n") + 1)], found, _task_of_compiled(what, file))
            continue
        if file.startswith(f"{MADE_OF}/"):
            if file.endswith(SOURCES) and text.strip():
                size = text.count("\n") + 1
                made_of += [(file, text, [(n + 1, min(n + _LINES, size))], found)
                            for n in range(0, size, _LINES)]  # fmt: skip
            continue
        if not found and (not file.endswith(_CODE) or not text.strip()):
            continue
        lines = text.split("\n")
        if max(map(len, lines)) > _WIDE:
            unread.append(file)
            if not found:
                continue
        windows = [(n + 1, min(n + _LINES, len(lines))) for n in range(0, len(lines), _LINES)]
        add(file, text, windows, found, f"This belongs to {what}. Go through the file {file}. "
            "The other files are there for you to understand it.")  # fmt: skip

    made_of.sort(key=lambda one: not one[3])  # those first in which something stands out
    for file, text, windows, found in made_of[:_SOURCE_UNITS]:
        add(file, text, windows, found, f"{what} comes along with compiled code, and this is said "
            f"to be what that was made of. Go through the file {file}.")  # fmt: skip
    if len(made_of) > _SOURCE_UNITS:
        unread.append(f"{len(made_of) - _SOURCE_UNITS} more parts of what its compiled code was "
                      "made of")  # fmt: skip
    # By their names only, or the next version of it would count as something new.
    unread += sorted({f"{p.package.rpartition(' ')[0] if p.package else p.file}, which is compiled "
                      "and comes without its source" for p in no_source})  # fmt: skip

    packages = [(p, f, found) for (p, f), found in by_file.items() if p is not None]
    order = list(FLAGS)
    packages.sort(key=lambda one: min(order.index(n) for n, _ in one[2]))
    for package, file, found in packages[:_PACKAGE_UNITS]:
        place = Place(file, package=package)
        if (text := sources.read(repo.id, sha, place)) is None or not (
            file.endswith((*_CODE, *SOURCES)) or text.startswith(READ_OFF)
        ):
            continue
        named = f"packages/{package}/{file}"
        texts[named] = text = _plain(text)
        size = text.count("\n") + 1
        if text.startswith(READ_OFF):
            of = f"{package}, a Python package that comes along with {what}"
            add(named, text, [(1, size)], found, _task_of_compiled(of, named))
            continue
        windows = _windows([p.line or 1 for _, p in found], size)
        add(named, text, windows, found, f"This is a part of {package}, a Python package that "
            f"comes along with {what}. Something stands out in it. Say whether that is what such "
            "a library does, or something that should not be there.")  # fmt: skip
    if len(packages) > _PACKAGE_UNITS:
        unread.append(f"{len(packages) - _PACKAGE_UNITS} more files of packages")
    return units, texts, unread


def _task_of_compiled(what: str, file: str) -> str:
    return (
        f"Of {what}, one file is compiled, and nobody can read that. In its place you get what was "
        "read off it without running it: what it calls, and some of the text in it. Go through "
        f"the file {file}, and say what in there the purpose of it does not explain."
    )


def _plain(text: str) -> str:
    """With the ends of lines as Python and an editor count them, and only those."""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _windows(lines: list[int], size: int) -> list[tuple[int, int]]:
    found: list[tuple[int, int]] = []
    for line in sorted(lines):
        first, last = max(1, line - _AROUND), min(size, line + _AROUND)
        if found and first <= found[-1][1] + 10 and last - found[-1][0] < _LINES:
            found[-1] = (found[-1][0], max(last, found[-1][1]))
        else:
            found.append((first, last))
    return found


class Reviews:
    """All that a model was asked, and what it has said."""

    def __init__(
        self, db: Database, vault: Vault, store: RepositoryStore, cache: Path,
        authorities: Callable[[], list[Path]] = list,
    ) -> None:  # fmt: skip
        self._db, self._vault, self._store = db, vault, store
        self._folder = cache / "ai"
        self.authorities = authorities
        self._running: dict[tuple[str, str], Running] = {}
        #: Whoever asks it something holds this.
        self.one = asyncio.Lock()  # it is somebody's own server, and has other things to do
        #: What there is to look at, for as long as the page asks how far it is.
        self._plans: dict[tuple, tuple[list[Unit], list[str]]] = {}

    # --- the server ------------------------------------------------------------------------

    def _kept(self) -> dict[str, Any]:
        row = self._db.one("SELECT value FROM meta WHERE key = 'ai'")
        return json.loads(row["value"]) if row else {}

    def settings(self) -> dict[str, Any]:
        """For the page: without the key."""
        kept = self._kept()
        return {
            "url": kept.get("url"), "model": kept.get("model"), "room": kept.get("room"),
            "thinking": kept.get("thinking"), "always": bool(kept.get("always", True)),
            "has_key": "key" in kept, "can": harness.node() is not None,
        }  # fmt: skip

    def server(self) -> Server | None:
        kept = self._kept()
        if not kept.get("url") or not kept.get("model"):
            return None
        key = self.key_for(kept["url"])
        return Server(kept["url"], kept["model"], key, kept["room"], kept.get("thinking"))

    def key_for(self, url: str) -> str | None:
        """The one that is kept, for the server that it was given for and no other."""
        kept = self._kept()
        if url != kept.get("url") or not (sealed := kept.get("key")):
            return None
        nonce, blob = (bytes.fromhex(part) for part in sealed)
        try:
            return self._vault.decrypt(Tier.UNATTENDED, "ai", "token", Sealed(nonce, blob)).decode()
        except SecretLost:
            return None  # and the server will say that it wants one

    async def set_server(self, said: dict[str, Any]) -> dict[str, Any]:
        """Asks it what it serves, so that a mistake shows here and not in the next review."""
        if not str(said.get("url") or "").strip():
            self._db.execute("DELETE FROM meta WHERE key = 'ai'")
            return self.settings()
        kept = self._kept()
        url = harness.clean_url(str(said["url"]))
        if key := str(said.get("key") or "").strip():
            sealed = self._vault.encrypt(Tier.UNATTENDED, "ai", "token", key.encode())
            kept["key"] = [sealed.nonce.hex(), sealed.ciphertext.hex()]
        elif said.get("key") == "" or url != kept.get("url"):
            kept.pop("key", None)  # it was meant for another one
        if not key and "key" in kept:
            key = self.key_for(url) or ""
        there = await self.models(url, key or None)
        model = str(said.get("model") or "") or next(iter(there), "")
        if model not in there:
            raise HarnessError(f"It does not serve {model or 'any model'}")
        kept |= {
            "url": url, "model": model, "room": min(there[model] or 32768, 200_000),
            "thinking": said.get("thinking"), 
            "always": bool(said.get("always", kept.get("always", True))),
        }  # fmt: skip
        self._db.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('ai', ?)",
                         (json.dumps(kept),))  # fmt: skip
        return self.settings()

    async def models(self, url: str, key: str | None = None) -> dict[str, int | None]:
        return await harness.models(url, key, self.authorities())

    # --- reviews ---------------------------------------------------------------------------

    async def start(
        self, repo_id: str, ref: str | None = None, *, unasked: bool = False
    ) -> dict[str, Any]:
        """Begin, or go on with one that was interrupted. ``unasked``: nobody has asked for it now,
        so one that somebody has paused stays so."""
        if (server := self.server()) is None:
            raise HarnessError("No server for this has been set up. See the Settings tab")
        if harness.node() is None:
            raise HarnessError("Node.js is missing here, which the review needs")
        target, review = await self._store.review(repo_id, ref)
        now = self._running.get((repo_id, target.sha))
        if now is not None and now.digest == review.digest and now.going:
            now.asked, now.early = now.asked or not unasked, now.early and review.early
            return now.as_dict()
        if unasked and self._db.one(
            "SELECT 1 FROM ai_reviews WHERE repo_id = ? AND sha = ? AND state = 'paused'",
            (repo_id, target.sha),
        ):
            return Running(repo_id, target.sha, state="paused").as_dict()
        if now is not None and now.task is not None:
            await self._halt(now, "paused")
        repo = self._store.get(repo_id)
        some = (repo.installed_ref, repo.available_ref, repo.held_back_ref)
        self._db.execute(
            "DELETE FROM ai_reviews WHERE repo_id = ? AND state != 'open' "
            "AND sha IS NOT ? AND sha IS NOT ? AND sha IS NOT ?", (repo_id, *some),
        )  # fmt: skip
        for key in [k for k, r in self._running.items() if k[0] == repo_id and not r.going]:
            if key[1] not in some:
                del self._running[key]
        run = self._running[repo_id, target.sha] = Running(
            repo_id, target.sha, review.digest, not unasked, review.early
        )
        self._db.execute(
            "INSERT OR REPLACE INTO ai_reviews (repo_id, sha, state) VALUES (?, ?, 'open')",
            (repo_id, target.sha),
        )
        run.task = asyncio.create_task(self._run(run, repo, review, server))
        return run.as_dict()

    async def pause(self, repo_id: str, sha: str) -> dict[str, Any] | None:
        if (run := self._running.get((repo_id, sha))) is None:
            return None
        await self._halt(run, "paused")
        self._db.execute("UPDATE ai_reviews SET state = 'paused' WHERE repo_id = ? AND sha = ?",
                         (repo_id, run.sha))  # fmt: skip
        return run.as_dict()

    async def _halt(self, run: Running, state: str) -> None:
        run.stop.set()
        if run.task is not None and not run.task.done():
            if run.state == "running":  # so that it can note how far it is
                await asyncio.wait([run.task], timeout=30)
            run.task.cancel()
            await asyncio.wait([run.task])
        if run.state not in ("done", "failed"):
            run.state = state

    async def go_on(self) -> None:
        """After a restart: with what was not finished, unless somebody has paused it."""
        if self.server() is None or harness.node() is None:
            return
        for row in self._db.all("SELECT repo_id, sha FROM ai_reviews WHERE state = 'open'"):
            try:
                await self.start(row["repo_id"], row["sha"], unasked=True)
            except Exception as err:  # noqa: BLE001 - one of them must not keep the others
                _LOGGER.info("Could not go on with the review of %s: %s", row["repo_id"], err)

    async def forget(self, repo_id: str) -> None:
        """With its code, which may be private. What was said goes with its row."""
        for key in [key for key in self._running if key[0] == repo_id]:
            await self._halt(self._running.pop(key), "paused")
        await asyncio.to_thread(shutil.rmtree, self._folder / repo_id, ignore_errors=True)

    async def close(self) -> None:
        for run in list(self._running.values()):
            await self._halt(run, "waiting")

    async def _run(self, run: Running, repo: Repo, review: Review, server: Server) -> None:
        folder = self._folder / repo.id / run.sha
        try:
            units, texts, _ = await asyncio.to_thread(
                plan, self._store.sources, repo, run.sha, review, server
            )
            laid_out = False
            # What was read before needs no turn, which can be hours away.
            while self._open(run, units):
                await self._after_the_urgent(run)
                async with self.one:
                    if run.stop.is_set():
                        return
                    # Whoever had its turn before may have read some of the same.
                    if not (some := self._open(run, units)):
                        break
                    run.state = "running"
                    if not laid_out:
                        await asyncio.to_thread(_lay_out, folder / "code", texts)
                        laid_out = True
                    if not await self._look(run, folder, some, server):
                        return
                    run.state = "waiting"
            await asyncio.to_thread(shutil.rmtree, folder, ignore_errors=True)
            run.state = "done"
            self._db.execute("UPDATE ai_reviews SET state = 'done' WHERE repo_id = ? AND sha = ?",
                             (run.repo_id, run.sha))  # fmt: skip
        except HarnessError as err:
            run.state, run.why = "failed", str(err)
        except Exception as err:
            _LOGGER.exception("The review of %s failed", repo.slug)
            run.state, run.why = "failed", f"{type(err).__name__}: {err}"

    def _open(self, run: Running, units: list[Unit]) -> dict[str, Unit]:
        """What is to be looked at next: all that is left, or a part if nobody waits for it."""
        there = {row["key"] for row in self._db.all("SELECT key FROM ai_units")}
        left = {u.ident: u for u in units if u.key not in there and u.ident not in run.tried}
        run.units, run.done = len(units), len(units) - len(left)
        run.findings = sum(len(self._result(u)["findings"]) for u in units if u.key in there)
        return left if run.asked else dict(list(left.items())[:_AT_A_TIME])

    async def _after_the_urgent(self, run: Running) -> None:
        """One that is too young to be installed can wait for those that are not."""
        while run.early and not run.asked and (
            urgent := [r.task for r in self._running.values() if r.going and not r.early and r.task]
        ):  # fmt: skip
            await asyncio.wait(urgent)

    async def _look(
        self, run: Running, folder: Path, open_: dict[str, Unit], server: Server
    ) -> bool:
        """Answers whether it has gone through all of it, or was stopped."""
        code, state = folder / "code", folder / "state"
        job = {
            "server": server.as_job(), "folder": str(code), "state": str(state),
            "instructions": harness.INSTRUCTIONS, "probe": harness.probe(),
            "categories": [{"id": n, "means": m} for n, m in CATEGORIES.items()],
            "units": [{"id": i, **u.job} for i, u in open_.items()],
            "limits": {"turns": 24, "looks": 10, "at_once": AT_ONCE, "findings": 25},
        }  # fmt: skip
        results: dict[str, dict[str, Any]] = {
            i: {"findings": {}, "seen": [], "rejected": 0} for i in open_
        }

        def told(event: dict[str, Any]) -> None:
            unit = open_.get(str(event.get("unit")))
            if unit is None:
                return
            result = results[unit.ident]
            match event["event"], event.get("state"):
                case "unit", "running":
                    run.now[unit.ident] = unit.file
                case "unit", "waiting":
                    run.now.pop(unit.ident, None)
                case "finding", _:
                    if event["call"] not in result["findings"]:
                        result["findings"][event["call"]] = event["finding"]
                        run.findings += 1
                case "read", _:
                    if event["file"] == unit.file:
                        result["seen"].append([event["first"], event["last"]])
                case "rejected", _:
                    result["rejected"] += 1
                case "trouble", _:
                    _LOGGER.debug("The review of %s: %s", unit.file, event["what"])
                case "unit", _:
                    run.now.pop(unit.ident, None)
                    run.done += 1
                    run.tried.add(unit.ident)
                    if event["state"] == "failed":
                        run.missed[unit.file] = str(event.get("why") or "")
                        _LOGGER.warning("Nothing was said of %s: %s", unit.file, event.get("why"))
                    self._keep(run.repo_id, unit, result, event)
                    (state / f"{unit.ident}.sqlite").unlink(missing_ok=True)

        whole = await harness.run(job, told, run.stop, self.authorities())
        run.now.clear()
        run.tried |= set(open_) if whole else set()
        return whole

    def _keep(self, repo_id: str, unit: Unit, result: dict[str, Any], end: dict[str, Any]) -> None:
        kept = {
            "state": end["state"], "why": end.get("why"), "summary": end.get("summary"),
            "unsure": end.get("unsure"), "probe": end.get("probe"),
            "tokens": end.get("tokens"), "seen": result["seen"], "rejected": result["rejected"],
            "findings": list(result["findings"].values()),
        }  # fmt: skip
        if end["state"] == "failed":
            return  # another time
        self._db.execute(
            "INSERT OR REPLACE INTO ai_units (key, repo_id, said, at) "
            "VALUES (?, ?, ?, datetime('now'))",
            (unit.key, repo_id, json.dumps(kept)),
        )

    def _result(self, unit: Unit) -> dict[str, Any] | None:
        row = self._db.one("SELECT said FROM ai_units WHERE key = ?", (unit.key,))
        return json.loads(row["said"]) if row else None

    # --- updates that nobody watches -------------------------------------------------------

    async def finished(self, repo_id: str, sha: str | None = None) -> None:
        """Waits until this version is no longer being read, for whatever reason. Without one:
        until nothing is that could be installed."""
        tasks = [
            r.task for (rid, one), r in self._running.items()
            if rid == repo_id and r.task is not None and (one == sha if sha else not r.early)
        ]  # fmt: skip
        if tasks:
            await asyncio.wait(tasks)

    async def verdict(self, repo_id: str, sha: str, review: Review) -> list[str]:
        """Why this should wait for somebody. Raises ``BeingRead`` for as long as that is open.

        It can only hold something back. What it does not object to has been let through by all that
        looks at it without a model, or it would not have come to this. What it has said of the
        version that is installed is no reason, for somebody has that already."""
        if self.server() is None or not self.settings()["always"]:
            return []
        run = self._running.get((repo_id, sha))
        if run is None or run.digest != review.digest:
            try:
                state = (await self.start(repo_id, sha, unasked=True))["state"]
            except HarnessError as err:
                return [f"An AI could not read it: {err}"]
            run = self._running.get((repo_id, sha))
        else:
            state = run.state
        if state in ("waiting", "running"):
            raise BeingRead("An AI is reading it")
        if state == "paused":
            return ["You have paused the AI that was reading it"]
        if state == "failed":
            return [f"An AI could not read it: {run.why}"]
        now, before = await self.about(repo_id, sha, review), await self._installed(repo_id)
        found = self._serious(now, before)
        unread = {_uncounted(name) for name in before["unread"]}
        missed = [name for name in now["unread"] if _uncounted(name) not in unread]
        found += [f"An AI could not read {name}" for name in (*run.missed, *missed)]
        return list(dict.fromkeys(found))

    async def noted(self, repo_id: str, sha: str, review: Review) -> list[str]:
        """What is serious in it and new, by all that was read so far."""
        now, before = await self.about(repo_id, sha, review), await self._installed(repo_id)
        return list(dict.fromkeys(self._serious(now, before)))

    @staticmethod
    def _serious(now: dict[str, Any], before: dict[str, Any]) -> list[str]:
        known = {_what(d) for d in before["findings"]}
        found = [
            f"An AI has noted something serious: {d['data']['means']} ({d['data']['file']})"
            for d in now["findings"] if d["severity"] == 1 and _what(d) not in known
        ]  # fmt: skip
        blind = {f["file"] for f in before["files"] if "probe" in f["doubts"]}
        return found + [
            f"An AI has overlooked something that was put there as a test ({f['file']})"
            for f in now["files"] if "probe" in f["doubts"] and f["file"] not in blind
        ]  # fmt: skip

    async def _installed(self, repo_id: str) -> dict[str, Any]:
        """What was said of what is installed, as far as that was read."""
        nothing = {"findings": [], "files": [], "unread": []}
        if (sha := self._store.get(repo_id).installed_ref) is None:
            return nothing
        try:
            return await self.about(repo_id, sha, (await self._store.review(repo_id, sha))[1])
        except (GitError, HostError, RepositoryError, ContentError) as err:
            _LOGGER.info("Could not read what is installed of %s: %s", repo_id, err)
            return nothing

    # --- what came of it -------------------------------------------------------------------

    async def about(self, repo_id: str, sha: str, review: Review) -> dict[str, Any]:
        """For the page: how far it is, what was said, and how much that is worth."""
        run = self._running.get((repo_id, sha))
        progress = run.as_dict() if run is not None else None
        server = self.server()
        empty = {"progress": progress, "findings": [], "files": [], "doubts": [], "model": None,
                 "lines": 0, "seen": 0, "unread": [], "units": 0, "looked_at": 0}  # fmt: skip
        if server is None or self._store.sources is None:
            return empty
        repo = self._store.get(repo_id)
        which = (repo_id, sha, review.digest, server.model, server.thinking)
        if which not in self._plans:
            units, _, unread = await asyncio.to_thread(
                plan, self._store.sources, repo, sha, review, server
            )
            self._plans = {which: (units, unread)}
        units, unread = self._plans[which]
        findings, files, doubts, seen = [], [], set(), 0
        for unit in units:
            if (said := self._result(unit)) is None:
                continue
            why = [*unit.doubts, *(["probe"] if said["probe"] is False else [])]
            doubts |= set(why)
            seen += min(unit.lines, _covered(said["seen"], unit.job["show"][0]))
            files.append({"file": unit.file, "summary": said["summary"], "unsure": said["unsure"],
                          "doubts": why})  # fmt: skip
            findings += [as_diagnostic(one, why, server.model) for one in said["findings"]]
        findings.sort(key=lambda d: (d["severity"], d["data"]["file"], d["range"]["start"]["line"]))
        return {
            "progress": progress, "findings": findings, "files": files, "doubts": sorted(doubts),
            "model": server.model, "lines": sum(u.lines for u in units), "seen": seen,
            "unread": unread, "units": len(units), "looked_at": len(files),
        }  # fmt: skip


def _what(d: dict[str, Any]) -> tuple[Any, ...]:
    """The same, in whatever words, for as long as the line that it is about is the same."""
    return d["data"]["package"], d["data"]["file"], d["code"], d["data"]["quote"]


def _uncounted(text: str) -> str:
    return re.sub(r"^\d+ ", "", text)


def as_diagnostic(
    finding: dict[str, Any], doubts: list[str], model: str, means: dict[str, str] = CATEGORIES
) -> dict[str, Any]:
    """In the form in which editors get what a language server has to say. Lines count from 0."""
    package, file = None, finding["file"]
    if file.startswith("packages/"):
        _, package, file = file.split("/", 2)
    return {
        "range": {"start": {"line": finding["line"] - 1, "character": 0},
                  "end": {"line": finding["end_line"], "character": 0}},
        "severity": _SEVERITY[finding["severity"]],
        "source": "ai",
        "code": finding["category"],
        "message": finding["title"],
        "data": {
            "file": file, "package": package, "quote": finding["quote"], "sure": finding["sure"],
            "details": finding["message"], "means": means.get(finding["category"], ""),
            "about": finding.get("about"),
            "about_means": FLAGS.get(finding.get("about") or ""), "doubts": doubts, "model": model,
        },
    }  # fmt: skip


def _covered(seen: list[list[int]], shown: dict[str, int]) -> int:
    lines = {n for first, last in seen for n in range(first, last + 1)}
    return len(lines & set(range(shown["first"], shown["last"] + 1)))


def _lay_out(folder: Path, texts: dict[str, str]) -> None:
    shutil.rmtree(folder, ignore_errors=True)
    for name, text in texts.items():
        path = folder / name
        if not path.resolve().is_relative_to(folder.resolve()):
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def of_the_code(review: Review) -> list[dict[str, Any]]:
    """What was found without a model, in the same form. These stand, whatever a model says."""
    found = []
    for flag in review.as_dict()["flags"]:
        for place in flag["places"]:
            line = max((place["line"] or 1) - 1, 0)
            column = max((place["column"] or 1) - 1, 0)
            found.append({
                "range": {"start": {"line": line, "character": column},
                          "end": {"line": line + 1, "character": 0}},
                "severity": 2, "source": "code", "code": flag["name"], "message": flag["means"],
                "data": {"file": place["file"], "package": place["package"],
                         "details": place["why"]},
            })  # fmt: skip
    return found
