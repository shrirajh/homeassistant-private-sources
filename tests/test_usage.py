"""What extensions take of the machine over time, and when that is not as it usually is."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import pytest
from aiohttp.test_utils import TestClient

from psm.context import DB, HASS, USAGE
from psm.db import Database
from psm.usage import DAY, EVERY, HOUR, MB, NOTIFICATION, Point, Usage, judge

NOW = 2_000 * DAY + 15 * HOUR
GB = 1 << 30


def hours(cpu: Any = 3.0, memory: Any = 80, disk: Any = 10, days: float = 14) -> list[Point]:
    """By the hour until now. Each is a number, or what makes one of the hours before now."""

    def at(what: Any, ago: int) -> float:
        return what(ago) if callable(what) else what

    return [Point(NOW - ago * HOUR, at(cpu, ago), int(at(memory, ago) * MB), int(at(disk, ago) * MB))
            for ago in range(int(days * 24), 0, -1)]  # fmt: skip


def said(
    now: tuple[float, float] = (3, 80), of: list[Point] | None = None, days: list[Point] = (),
    free: int | None = 100 * GB,
) -> dict[str, str]:  # fmt: skip
    recent = [Point(NOW - n * EVERY, now[0], int(now[1] * MB), None) for n in range(12)]
    return {u.kind: u.text for u in judge(recent, of or hours(), list(days), free, NOW)}


def test_what_is_as_usual_is_not_told() -> None:
    assert said() == {}
    # It is busy each evening, and this is one.
    evening = hours(cpu=lambda ago: 60 if ago % 24 < 4 else 2)
    assert said((65, 80), evening) == {}
    # It always works hard.
    assert said((90, 80), hours(cpu=85)) == {}
    # It has never done much, and has done a little.
    assert said((6, 100), hours(cpu=0.1)) == {}


def test_what_is_not_as_usual_is() -> None:
    assert said((42, 80))["cpu"] == (
        "It has used 42% of a processor in the last hour, and is usually below 3%"
    )
    assert "310 MB of memory, and is usually below 80 MB" in said((3, 310))["memory"]
    # Nobody knows yet what is usual, and still.
    new = hours(days=1)
    assert said((30, 900), new) == {}
    assert "kept a processor busy" in said((97, 80), new)["cpu"]


def test_one_that_never_gives_back_what_it_takes() -> None:
    def by_day(*sizes: int) -> list[Point]:
        first = NOW - NOW % DAY - len(sizes) * DAY
        return [Point(first + n * DAY, 3, size * MB, None) for n, size in enumerate(sizes)]

    # Each hour is as good as the one before it, so there is nothing sudden about it.
    slowly = hours(memory=lambda ago: 260 - ago / 24 * 12)
    assert said((3, 260), slowly, by_day(100, 140, 180, 220, 260))["memory"] == (
        "Its memory has grown every day, from 100 MB to 260 MB in five days"
    )
    assert said((3, 260), slowly, by_day(100, 140, 90, 220, 260)) == {}, "it was started again"
    assert said((3, 106), None, by_day(100, 101, 102, 104, 106)) == {}


def test_the_disk() -> None:
    grew = hours(disk=lambda ago: 1000 if ago < 12 else 10)
    assert said(of=grew)["disk"] == "Its files have grown by 990 MB in a day, to 1.0 GB"
    # It records something, and that is what it is for. Until there is not enough room for it.
    records = hours(disk=lambda ago: 50_000 - ago / 24 * 1000)
    assert said(of=records, free=100 * GB) == {}
    assert said(of=records, free=5 * GB)["disk"] == (
        "It adds 1.0 GB a day. The disk is full in 5 days if that goes on"
    )
    assert said(of=records, free=None) == {}, "it is on another machine"


class House:
    """The helper, with one extension."""

    def __init__(self) -> None:
        self.asked: list[bool] = []
        self.now: dict[str, Any] = {"pid": 7, "cpu": 100.0, "memory": 80 * MB, "processes": 2,
                                    "running": True, "machine": None}  # fmt: skip
        self.size, self.there = 10 * MB, True
        self.told: list[str] = []
        self.available = True

    async def usage(self, *, disk: bool) -> dict[str, Any] | None:
        self.asked.append(disk)
        more = {"disk": self.size, "whole": True} if disk else {}
        return {"processors": 4, "free": 50 * GB, "disk": 64 * GB, "memory": 4 * GB,
                "extensions": {"shaker": self.now | more} if self.there else {}}  # fmt: skip

    async def notify(self, title: str, message: str, ident: str) -> None:
        assert ident == NOTIFICATION
        self.told.append(f"{title}: {message}")

    async def dismiss(self, ident: str) -> None:
        self.told.append("over")


async def test_it_is_written_down_and_told_once(tmp_path: Path) -> None:
    house, clock = House(), [float(NOW - 3 * DAY)]
    db = Database(tmp_path / "psm.db")
    usage = Usage(db, house, lambda: {"shaker": "Shaker"}, lambda: clock[0])  # type: ignore[arg-type]

    async def go_on(times: int, share: float) -> None:
        for _ in range(times):
            clock[0] += EVERY
            house.now["cpu"] += share / 100 * EVERY
            await usage.measure()

    await go_on(3 * 288 - 24, 4.0)
    assert house.asked[:13] == [True, *[False] * 11, True], "how large it is, once in an hour"
    about = usage.about()["extensions"]["shaker"]
    assert about["cpu"] == pytest.approx(4) and about["disk"] == 10 * MB and not about["unusual"]
    assert about["usual"]["cpu"] == pytest.approx(4) and len(about["week"]) in (70, 71)
    # Two days in detail, and hours with their averages for longer.
    day = usage.over("shaker", "day")["points"]
    assert len(day) in (288, 289) and math.isclose(day[-1][1], 4, abs_tol=0.01)
    assert len(db.all("SELECT * FROM usage WHERE span = ?", (EVERY,))) <= 2 * 288 + 1
    years = usage.over("shaker", "years")["points"]
    assert len(years) in (3, 4) and years[0][1] == pytest.approx(4)

    assert not house.told
    house.now["memory"] = 400 * MB
    await go_on(12, 60.0)
    assert len(house.told) == 2, "the memory at once, and the processor after half an hour"
    assert "**Shaker**: It has 400 MB of memory" in house.told[0]
    assert "of a processor" in house.told[1] and "Nothing has been done" in house.told[1]
    house.now["memory"] = 80 * MB
    await go_on(24, 4.0)
    assert house.told[2:] == ["over"]

    # A process that was started again begins to count anew, which says nothing.
    house.now |= {"pid": 8, "cpu": 0.5}
    await go_on(1, 0)
    assert usage.about()["extensions"]["shaker"]["cpu"] is None
    house.there = False
    await go_on(1, 0)
    assert usage.about()["extensions"] == {}


async def test_the_page(client: TestClient, monkeypatch) -> None:
    house = House()
    monkeypatch.setattr(client.app[HASS], "usage", house.usage)
    await client.app[USAGE].measure()
    said_ = await (await client.get("/api/usage")).json()
    assert said_["machine"]["processors"] == 4
    assert said_["extensions"]["shaker"]["name"] == "shaker"
    over = await (await client.get("/api/usage/shaker?range=day")).json()
    assert over["span"] == EVERY and over["points"][0][2:] == [80 * MB, 10 * MB]
    assert (await client.get("/api/usage/shaker?range=ever")).status == 400
    client.app[USAGE].forget("shaker")
    assert client.app[DB].all("SELECT * FROM usage") == []


async def test_without_a_helper_that_measures(tmp_path: Path) -> None:
    house = House()

    async def nothing(*, disk: bool) -> None:
        return None

    house.usage = nothing  # type: ignore[method-assign]
    usage = Usage(Database(tmp_path / "psm.db"), house, dict)  # type: ignore[arg-type]
    await usage.measure()
    assert usage.about() == {"machine": {}, "extensions": {}}
