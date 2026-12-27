"""What extensions take of the machine over time, and when that is not as it usually is.

The helper measures it for each that has a process of its own, with all programs that it starts.
Here it is written down: every few minutes for two days, by the hour for two months, and by the day
for two years. What is usual is what that extension did in the two weeks before. So one that always
works hard is nothing to report, and one that begins to is.

It only tells. Nothing is stopped because of it."""

from __future__ import annotations

import asyncio
import logging
import statistics
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Final

from .db import Database
from .hass import HomeAssistant

_LOGGER = logging.getLogger(__name__)

EVERY: Final = 300
HOUR: Final = 3600
DAY: Final = 86400
#: How long each is kept, by how much time one of them is about.
_KEPT: Final = {EVERY: 2 * DAY, HOUR: 60 * DAY, DAY: 730 * DAY}
RANGES: Final = {"day": (EVERY, DAY), "week": (HOUR, 7 * DAY), "months": (HOUR, 60 * DAY),
                 "years": (DAY, 730 * DAY)}  # fmt: skip
#: Disk space takes longer to measure, and changes less.
_DISK_EVERY: Final = 12
MB: Final = 1 << 20
NOTIFICATION: Final = "psm_usage"
#: Hours that somebody has to be there for before anything is called usual.
_KNOWN: Final = 24


@dataclass(frozen=True)
class Point:
    at: int
    cpu: float | None
    memory: int | None
    disk: int | None


@dataclass(frozen=True)
class Unusual:
    kind: str  # cpu, memory, disk
    text: str

    def as_dict(self) -> dict[str, str]:
        return {"kind": self.kind, "text": self.text}


def usual(hours: list[Point], kind: str, now: float) -> float | None:
    """What it hardly ever was above in the two weeks before the last day. None if it has not been
    there for long enough."""
    values = [v for p in hours if now - 15 * DAY <= p.at < now - DAY
              and (v := getattr(p, kind)) is not None]  # fmt: skip
    if len(values) < _KNOWN:
        return None
    return statistics.quantiles(values, n=10, method="inclusive")[-1]


def judge(
    recent: list[Point], hours: list[Point], days: list[Point], free: int | None, now: float
) -> list[Unusual]:
    """``recent`` are those of the last hour. What is said is meant for somebody who does not know
    the numbers, so it says what is usual as well."""
    found = [_cpu(recent, hours, now), _memory(recent, hours, days, now), _disk(hours, free, now)]
    return [one for one in found if one is not None]


def _cpu(recent: list[Point], hours: list[Point], now: float) -> Unusual | None:
    values = [p.cpu for p in recent if p.cpu is not None]
    if len(values) < 6:  # half an hour of it
        return None
    is_, high = statistics.fmean(values), usual(hours, "cpu", now)
    if high is None:
        if is_ >= 80:
            return Unusual("cpu", f"It has kept a processor busy for an hour ({is_:.0f}%)")
    elif is_ >= max(10.0, 3 * high):
        return Unusual("cpu", f"It has used {is_:.0f}% of a processor in the last hour, and is "
                       f"usually below {max(high, 1):.0f}%")  # fmt: skip
    return None


def _memory(
    recent: list[Point], hours: list[Point], days: list[Point], now: float
) -> Unusual | None:
    values = [p.memory for p in recent if p.memory]
    high = usual(hours, "memory", now)
    if values and high is not None and max(values) >= max(1.5 * high, high + 50 * MB):
        return Unusual("memory", f"It has {_size(max(values))} of memory, and is usually below "
                       f"{_size(high)}")  # fmt: skip
    # One that never gives back what it takes grows slowly, and so is never far from the usual.
    last = [p.memory for p in days if p.memory and p.at < now - now % DAY][-5:]
    grows = all(b >= a * 1.03 for a, b in zip(last, last[1:], strict=False))
    if len(last) == 5 and grows and last[-1] >= max(1.3 * last[0], last[0] + 50 * MB):
        return Unusual("memory", f"Its memory has grown every day, from {_size(last[0])} to "
                       f"{_size(last[-1])} in five days")  # fmt: skip
    return None


def _disk(hours: list[Point], free: int | None, now: float) -> Unusual | None:
    sizes = [p for p in hours if p.disk is not None]
    if not sizes:
        return None

    def before(ago: float) -> Point | None:
        return next((p for p in reversed(sizes) if p.at <= now - ago), None)

    is_, day, more = sizes[-1].disk, before(DAY), before(3 * DAY)
    if more is not None and free is not None:
        rate = (is_ - more.disk) / ((sizes[-1].at - more.at) / DAY)
        if rate >= 20 * MB and free / rate < 30:
            return Unusual("disk", f"It adds {_size(rate)} a day. The disk is full in "
                           f"{max(round(free / rate), 1)} days if that goes on")  # fmt: skip
    if day is None or (grown := is_ - day.disk) < 200 * MB:
        return None
    usual_ = [b.disk - a.disk for a, b in _days_of(sizes, now - DAY)]
    if len(usual_) >= 3 and grown < 5 * max(statistics.median(usual_), 0):
        return None
    return Unusual("disk", f"Its files have grown by {_size(grown)} in a day, to {_size(is_)}")


def _days_of(sizes: list[Point], until: float) -> list[tuple[Point, Point]]:
    """The first and the next of each day before that."""
    last: dict[int, Point] = {}
    for point in sizes:
        if point.at <= until:
            last[point.at // DAY] = point
    ordered = [last[k] for k in sorted(last)]
    return list(zip(ordered, ordered[1:], strict=False))


def _size(value: float) -> str:
    if value >= 999.5 * MB:
        return f"{value / (1 << 30):.1f} GB"
    return f"{value / MB:.0f} MB"


class Usage:
    def __init__(
        self, db: Database, hass: HomeAssistant, names: Callable[[], dict[str, str]],
        clock: Callable[[], float] = time.time,
    ) -> None:  # fmt: skip
        """``names`` says what each domain is called."""
        self._db, self._hass, self._names, self._clock = db, hass, names, clock
        self._before: dict[str, tuple[int, float, float]] = {}
        self._rounds = 0
        #: What there is of the machine, and what each had the last time.
        self.machine: dict[str, Any] = {}
        self._now: dict[str, dict[str, Any]] = {}
        self._unusual: dict[str, list[Unusual]] = {}
        self._told: set[tuple[str, str]] = set()

    async def watch(self) -> None:
        while True:
            try:
                await self.measure()
            except Exception:
                _LOGGER.exception("Could not write down what extensions use")
            await asyncio.sleep(EVERY)

    async def measure(self) -> None:
        disk = self._rounds % _DISK_EVERY == 0
        said = await self._hass.usage(disk=disk)
        if said is None:
            return  # Home Assistant may be starting, and there is nothing to be known now
        self._rounds += 1
        now = self._clock()
        self.machine = {k: said.get(k) for k in ("processors", "free", "disk", "memory")}
        for domain, one in said["extensions"].items():
            point = Point(int(now), self._share(domain, one, now), one.get("memory"),
                          one.get("disk"))  # fmt: skip
            had = self._now.get(domain) or {}
            self._now[domain] = {
                "running": one.get("running", False), "machine": one.get("machine"),
                "processes": one.get("processes"), "cpu": point.cpu, "memory": point.memory,
                "disk": had.get("disk") if point.disk is None else point.disk,
                # Fewer were counted than there are.
                "whole": one.get("whole", had.get("whole", True)),
            }  # fmt: skip
            self._write(domain, point)
        for gone in self._now.keys() - said["extensions"].keys():
            del self._now[gone]
        for span, kept in _KEPT.items():
            self._db.execute("DELETE FROM usage WHERE span = ? AND at < ?", (span, now - kept))
        self._unusual = {domain: self._judge(domain, now) for domain in self._now}
        await self._tell()

    def _share(self, domain: str, one: dict[str, Any], now: float) -> float | None:
        """Of one processor, since the last time. A process that has just begun has no last time."""
        if (pid := one.get("pid")) is None:
            self._before.pop(domain, None)
            return None
        was, self._before[domain] = self._before.get(domain), (pid, one["cpu"], now)
        if was is None or was[0] != pid or one["cpu"] < was[1] or now - was[2] < 1:
            return None
        return (one["cpu"] - was[1]) / (now - was[2]) * 100

    def _write(self, domain: str, point: Point) -> None:
        """An hour has the average of its processor time, and the most memory that there was."""
        if point.cpu is None and point.memory is None and point.disk is None:
            return
        for span in _KEPT:
            self._db.execute(
                """INSERT INTO usage (domain, span, at, times, cpu, memory, disk)
                   VALUES (?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT (domain, span, at) DO UPDATE SET
                       cpu = CASE WHEN excluded.cpu IS NULL THEN cpu
                                  ELSE (coalesce(cpu, 0) * times + excluded.cpu) / (times + 1) END,
                       times = times + excluded.times,
                       memory = max(coalesce(memory, 0), coalesce(excluded.memory, 0)),
                       disk = coalesce(excluded.disk, disk)""",
                (domain, span, point.at - point.at % span, int(point.cpu is not None), point.cpu,
                 point.memory, point.disk),
            )  # fmt: skip

    def points(self, domain: str, span: int, since: float) -> list[Point]:
        return [Point(r["at"], r["cpu"], r["memory"], r["disk"]) for r in self._db.all(
            "SELECT at, cpu, memory, disk FROM usage WHERE domain = ? AND span = ? AND at >= ? "
            "ORDER BY at", (domain, span, since))]  # fmt: skip

    def _judge(self, domain: str, now: float) -> list[Unusual]:
        hours = self.points(domain, HOUR, now - 16 * DAY)
        # A disk somewhere else is not the one that we know the size of.
        free = None if self._now[domain]["machine"] else self.machine.get("free")
        return judge(self.points(domain, EVERY, now - HOUR), hours,
                     self.points(domain, DAY, now - 8 * DAY), free, now)  # fmt: skip

    async def _tell(self) -> None:
        """Once for each, until it is over. It may come and go around the limit."""
        now = {(domain, one.kind) for domain, some in self._unusual.items() for one in some}
        if now - self._told:
            names = self._names()
            lines = [f"- **{names.get(domain, domain)}**: {one.text}."
                     for domain, some in self._unusual.items() for one in some]  # fmt: skip
            await self._hass.notify(
                "An extension takes more than usual",
                "\n".join(lines) + "\n\nNothing has been done about it. The Private Sources panel "
                "shows how it has been over time.",
                NOTIFICATION,
            )  # fmt: skip
            self._told |= now
        elif not now and self._told:
            self._told.clear()
            await self._hass.dismiss(NOTIFICATION)

    # --- for the page ------------------------------------------------------------------------

    def about(self) -> dict[str, Any]:
        now = self._clock()
        found = {}
        for domain, one in self._now.items():
            hours = self.points(domain, HOUR, now - 15 * DAY)
            week = [p for p in hours if p.at >= now - 7 * DAY]
            found[domain] = one | {
                "unusual": [u.as_dict() for u in self._unusual.get(domain, ())],
                "usual": {k: usual(hours, k, now) for k in ("cpu", "memory", "disk")},
                "week": [[p.at, p.cpu, p.memory] for p in week],
            }  # fmt: skip
        return {"machine": self.machine, "extensions": found}

    def over(self, domain: str, range_: str) -> dict[str, Any]:
        span, ago = RANGES[range_]
        now = self._clock()
        points = self.points(domain, span, now - ago)
        return {
            "from": now - ago, "to": now, "span": span,
            "points": [[p.at, p.cpu, p.memory, p.disk] for p in points],
        }  # fmt: skip

    def forget(self, domain: str) -> None:
        self._db.execute("DELETE FROM usage WHERE domain = ?", (domain,))
        self._now.pop(domain, None)
        self._unusual.pop(domain, None)
