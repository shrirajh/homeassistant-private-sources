"""Errors that an extension logs since something about it was changed, and did not log before.

Most of what can go wrong with a change goes wrong somewhere in the extension, and all that it does
about that is to say so in the log. The helper keeps what each of them has logged as an error, and
this asks for it every few minutes. New is what comes up within two days after an extension was
updated, moved, given other permissions, or after Home Assistant or this add-on was updated.
Whatever it has logged before that is known, and so is what comes up at some other time, for then it
is probably the service that it talks to.

It only tells. Nothing is undone because of it."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import time
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Final

from .db import Database
from .hass import HomeAssistant

if TYPE_CHECKING:
    from .repos import RepositoryStore

_LOGGER = logging.getLogger(__name__)

EVERY: Final = 300
DAY: Final = 86400
NOTIFICATION: Final = "psm_errors"
#: How long after a change something is because of it.
_BECAUSE: Final = 2 * DAY
#: Without having come up again it is over, after another change or by itself.
_OVER_AFTER: Final = (DAY, 7 * DAY)
_REMEMBERED: Final = 90 * DAY
#: What can be changed, and what to say of it. The first of them that was is the reason.
_CHANGES: Final[dict[str, Callable[[dict[str, Any]], str]]] = {
    "apart": lambda now: (
        "it was moved into a process of its own" if now["apart"] else
        "it was moved into Home Assistant"),
    "machine": lambda now: "it was moved to another machine",
    "sha": lambda now: f"{now['version'] or 'another version'} was installed",
    "home_assistant": lambda now: f"Home Assistant {now['home_assistant']} was installed",
    "may": lambda _now: "what it may do was changed",
    "helper": lambda _now: "Private Source Manager was updated",
}  # fmt: skip


def states(repos: RepositoryStore) -> dict[str, dict[str, Any]]:
    """Of each integration that is here, what may make a difference to it."""
    found = {}
    for repo in repos.list():
        if not repo.installed_ref:
            continue
        # What somebody has said no to makes no difference, for it did not have it before.
        may = {k: v for k, v in (repo.access or {}).items() if k not in ("refused", "seen")}
        text = json.dumps([may, repo.own], sort_keys=True)
        for domain in repos.domains(repo.id):
            found[domain] = {
                "apart": repo.isolation_active, "machine": repo.machine,
                "sha": repo.installed_ref, "version": repo.installed_version,
                "may": hashlib.sha256(text.encode()).hexdigest()[:16],
            }  # fmt: skip
    return found


class Errors:
    def __init__(
        self, db: Database, hass: HomeAssistant, states: Callable[[], dict[str, dict[str, Any]]],
        names: Callable[[], dict[str, str]], clock: Callable[[], float] = time.time,
    ) -> None:  # fmt: skip
        self._db, self._hass, self._clock = db, hass, clock
        self._states, self._names = states, names

    async def watch(self) -> None:
        while True:
            try:
                await self.look()
            except Exception:
                _LOGGER.exception("Could not look for new errors of extensions")
            await asyncio.sleep(EVERY)

    async def look(self) -> None:
        if (said := await self._hass.errors()) is None:
            return  # Home Assistant may be starting, or has a helper that does not keep them
        now, there = self._clock(), self._states()
        since = self._changes(there, {k: said[k] for k in ("home_assistant", "helper")}, now)
        for one in said["errors"]:
            if one["domain"] in there:
                self._write(one, *since[one["domain"]])
        await self._tell(self._forget_old(there, now))

    def _changes(
        self, there: dict[str, dict[str, Any]], both: dict[str, str], now: float
    ) -> dict[str, tuple[float | None, str | None]]:
        """When each was last changed, and how. Never, for those that were here before anybody
        looked: whatever they log now may have been there all along."""
        before = {r["domain"]: r for r in self._db.all("SELECT * FROM watched")}
        found = {}
        for domain, state in there.items():
            state = state | both
            row = before.get(domain)
            if row is None:
                # It came since the last time that somebody looked, whenever that was.
                last = max((r["looked"] for r in before.values()), default=None)
                changed, why = last, "it was installed" if last is not None else None
            else:
                was, changed, why = json.loads(row["state"]), row["changed"], row["why"]
                for what, says in _CHANGES.items():
                    if was.get(what) != state[what]:
                        changed, why = row["looked"], says(state)
                        break
            found[domain] = changed, why
            self._db.execute(
                "INSERT OR REPLACE INTO watched (domain, state, changed, why, looked) "
                "VALUES (?, ?, ?, ?, ?)", (domain, json.dumps(state), changed, why, now),
            )  # fmt: skip
        return found

    def _write(self, one: dict[str, Any], changed: float | None, why: str | None) -> None:
        where = (one["domain"], one["key"])
        row = self._db.one("SELECT * FROM errors WHERE domain = ? AND key = ?", where)
        if row is None:
            new = changed is not None and changed <= one["first"] <= changed + _BECAUSE
            self._db.execute(
                """INSERT INTO errors (domain, key, logger, place, message, trouble, first, last,
                                       times, begun, count, why)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (*where, one["logger"], one["place"], one["message"], one["trouble"], one["first"],
                 one["last"], one["count"], one["first"], one["count"], why if new else None),
            )  # fmt: skip
            return
        # The helper begins to count anew with each start.
        more = one["count"] - (row["count"] if row["begun"] == one["first"] else 0)
        self._db.execute(
            "UPDATE errors SET place = ?, message = ?, trouble = ?, last = ?, times = times + ?, "
            "begun = ?, count = ? WHERE domain = ? AND key = ?",
            (one["place"], one["message"], one["trouble"], max(one["last"], row["last"]),
             max(more, 0), one["first"], one["count"], *where),
        )  # fmt: skip

    def _forget_old(self, there: dict[str, Any], now: float) -> bool:
        """One that has not come up again since the next change was put right by it. It is not kept
        as known then: should it come back, somebody wants to hear of it. Answers with whether
        somebody had been told of one."""
        told = False
        changed = {r["domain"]: r["changed"] or 0 for r in self._db.all("SELECT * FROM watched")}
        for row in self._db.all("SELECT domain, key, last, why, told FROM errors"):
            domain, last = row["domain"], row["last"]
            soon, late = _OVER_AFTER
            over = last < changed.get(domain, 0) < now - soon or last < now - late
            if domain not in there or last < now - _REMEMBERED or (row["why"] and over):
                self._db.execute(
                    "DELETE FROM errors WHERE domain = ? AND key = ?", (domain, row["key"])
                )
                told = told or bool(row["told"])
        for domain in changed.keys() - there.keys():
            self._db.execute("DELETE FROM watched WHERE domain = ?", (domain,))
        return told

    async def _tell(self, over: bool) -> None:
        """Once for each. Without what they say, for everybody in the house can read this."""
        about = self.about()
        if any(not one["told"] for each in about.values() for one in each["errors"]):
            lines = [
                f"- **{each['name']}**: {_errors(len(each['errors']))} since {each['why']}."
                for each in about.values()
            ]
            await self._hass.notify(
                "New errors after a change",
                "\n".join(lines) + "\n\nThey were not there before. Nothing has been done about "
                "it. The Private Sources panel shows them on the page of each.",
                NOTIFICATION,
            )  # fmt: skip
            self._db.execute("UPDATE errors SET told = 1 WHERE why IS NOT NULL")
        elif over and not about:
            await self._hass.dismiss(NOTIFICATION)

    # --- for the page ------------------------------------------------------------------------

    def about(self) -> dict[str, dict[str, Any]]:
        """Those that are new, the latest first."""
        found: dict[str, dict[str, Any]] = {}
        names = self._names()
        for row in self._db.all("SELECT * FROM errors WHERE why IS NOT NULL ORDER BY last DESC"):
            each = found.setdefault(row["domain"], {
                "name": names.get(row["domain"], row["domain"]), "why": row["why"], "errors": [],
            })  # fmt: skip
            each["errors"].append({k: row[k] for k in (
                "key", "logger", "place", "message", "trouble", "first", "last", "times", "why")}
                | {"told": bool(row["told"])})  # fmt: skip
        return found

    async def known(self, domain: str) -> None:
        """Somebody has seen them, and does not want to hear of them again."""
        self._db.execute("UPDATE errors SET why = NULL, told = 0 WHERE domain = ?", (domain,))
        if not self.about():
            await self._hass.dismiss(NOTIFICATION)

    def forget(self, domain: str) -> None:
        for table in ("errors", "watched"):
            self._db.execute(f"DELETE FROM {table} WHERE domain = ?", (domain,))  # noqa: S608


def _errors(count: int) -> str:
    return "1 new error" if count == 1 else f"{count} new errors"
