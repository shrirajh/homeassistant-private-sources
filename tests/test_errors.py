"""What extensions log as an error since something was changed, and did not before."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest
from aiohttp.test_utils import TestClient

from psm.context import ERRORS, HASS, REPOS
from psm.db import Database
from psm.errors import DAY, EVERY, NOTIFICATION, Errors

NOW = 2_000.0 * DAY


class House:
    """Home Assistant with a helper, and one extension."""

    def __init__(self, tmp_path: Path) -> None:
        self.at = NOW
        self.log: dict[str, dict[str, Any]] = {}
        self.told: list[str] = []
        self.home_assistant = "2030.1.0"
        self.helper: str | None = "1.0.0"
        self.state = {"apart": False, "machine": None, "sha": "a" * 40, "version": "v1", "may": "x"}
        self.there = {"shaker": self.state}
        self.errors_ = Errors(
            Database(tmp_path / "psm.db"), self, lambda: self.there,  # type: ignore[arg-type]
            lambda: {"shaker": "Shaker"}, lambda: self.at,
        )  # fmt: skip

    def logs(self, message: str, domain: str = "shaker") -> None:
        one = self.log.get(message) or {"first": self.at, "count": 0}
        self.log[message] = one | {
            "domain": domain, "key": f"x|{message}", "logger": "custom_components.shaker",
            "place": "hub.py:12", "message": message, "trouble": "ValueError: no",
            "last": self.at, "count": one["count"] + 1,
        }  # fmt: skip

    async def look(self, after: float = EVERY) -> list[tuple[str, int]]:
        self.at += after
        await self.errors_.look()
        found = self.errors_.about().get("shaker", {"errors": []})
        return [(e["message"], e["times"]) for e in found["errors"]]

    async def errors(self) -> dict[str, Any] | None:
        if self.helper is None:
            return None
        return {"home_assistant": self.home_assistant, "helper": self.helper,
                "errors": [dict(e) for e in self.log.values()]}  # fmt: skip

    async def notify(self, title: str, message: str, ident: str) -> None:
        assert ident == NOTIFICATION
        self.told.append(f"{title}: {message}")

    async def dismiss(self, ident: str) -> None:
        assert ident == NOTIFICATION
        self.told.append("over")


@pytest.fixture
def house(tmp_path: Path) -> House:
    return House(tmp_path)


async def test_what_comes_up_after_a_change_is_new(house: House) -> None:
    house.logs("There all along")
    assert await house.look() == [], "nobody has looked before, so nobody knows"
    house.at += 10
    house.logs("No answer from the vendor")
    assert await house.look() == [], "nothing was changed"

    house.state["apart"] = True
    house.logs("There all along")
    house.at += 10
    house.logs("Could not read history")
    assert await house.look() == [("Could not read history", 1)]
    about = house.errors_.about()["shaker"]
    assert about["why"] == "it was moved into a process of its own"
    [one] = about["errors"]
    assert (one["place"], one["trouble"]) == ("hub.py:12", "ValueError: no")
    [told] = house.told
    assert "**Shaker**: 1 new error since it was moved into a process of its own." in told
    assert "Could not read history" not in told, "everybody in the house can see that"

    house.logs("Could not read history")
    assert await house.look() == [("Could not read history", 2)]
    assert len(house.told) == 1, "once"
    house.logs("And something else")
    assert await house.look() == [("And something else", 1), ("Could not read history", 2)]
    assert "2 new errors" in house.told[1]


@pytest.mark.parametrize(
    ("change", "why"),
    [({"apart": True, "sha": "b" * 40}, "it was moved into a process of its own"),
     ({"machine": "Garage"}, "it was moved to another machine"),
     ({"sha": "b" * 40, "version": "v2"}, "v2 was installed"),
     ({"may": "y"}, "what it may do was changed")],
)  # fmt: skip
async def test_it_says_which_change(house: House, change: dict[str, Any], why: str) -> None:
    await house.look()
    house.state |= change
    house.logs("Oh")
    assert await house.look() == [("Oh", 1)]
    assert house.errors_.about()["shaker"]["why"] == why


async def test_what_everything_runs_on_can_change_as_well(house: House) -> None:
    await house.look()
    # While it starts nobody can be asked, and it counts from the beginning then.
    house.home_assistant, house.helper = "2030.2.0", None
    house.log.clear()
    assert await house.look() == []
    house.helper = "1.0.0"
    house.logs("Gone in this version")
    assert await house.look() == [("Gone in this version", 1)]
    assert house.errors_.about()["shaker"]["why"] == "Home Assistant 2030.2.0 was installed"
    house.log.clear()
    house.logs("Gone in this version")
    assert await house.look() == [("Gone in this version", 2)], "after another start"
    house.helper = "1.1.0"
    house.logs("Another")
    await house.look()
    assert house.errors_.about()["shaker"]["why"] == "Private Source Manager was updated"


async def test_long_after_a_change_it_is_something_else(house: House) -> None:
    await house.look()
    house.state["may"] = "y"
    await house.look()
    house.at += 2 * DAY
    house.logs("No answer from the vendor")
    assert await house.look() == [] and not house.told


async def test_a_new_one_that_is_there(house: House) -> None:
    await house.look()
    house.there["beeper"] = dict(house.state)
    house.logs("Oh", "beeper")
    house.logs("Of one that is not from here", "stranger")
    await house.look()
    found = house.errors_.about()
    assert found.keys() == {"beeper"} and found["beeper"]["why"] == "it was installed"


async def test_one_that_is_put_right_is_over_and_would_be_new_again(house: House) -> None:
    await house.look()
    house.state["sha"] = "b" * 40
    house.logs("Oh")
    assert await house.look() == [("Oh", 1)]
    house.state["sha"], house.log = "c" * 40, {}
    assert await house.look() == [("Oh", 1)], "nobody can say yet"
    assert await house.look(DAY + 1) == [] and house.told[-1] == "over"
    house.state["sha"] = "d" * 40
    house.logs("Oh")
    assert await house.look() == [("Oh", 1)]


async def test_what_somebody_knows_is_not_told_again(house: House) -> None:
    await house.look()
    house.state["sha"] = "b" * 40
    house.logs("Oh")
    await house.look()
    await house.errors_.known("shaker")
    assert house.errors_.about() == {} and house.told[-1] == "over"
    house.logs("Oh")
    house.state["sha"] = "c" * 40
    assert await house.look() == [] and len(house.told) == 2
    # Nothing is left of one that is not here any more.
    house.there.clear()
    await house.look()
    assert not house.errors_._db.all("SELECT * FROM errors")
    assert not house.errors_._db.all("SELECT * FROM watched")


async def test_the_page(client: TestClient, monkeypatch) -> None:
    said = {"home_assistant": "1", "helper": "1", "errors": []}

    async def errors() -> dict[str, Any]:
        return said

    async def nothing(*_args: Any) -> None: ...

    monkeypatch.setattr(client.app[HASS], "errors", errors)
    for name in ("notify", "dismiss"):
        monkeypatch.setattr(client.app[HASS], name, nothing)
    found = client.app[ERRORS]
    now: dict[str, Any] = {
        "shaker": {"sha": "a", "version": "v1", "apart": 1, "machine": 0, "may": 1}
    }
    monkeypatch.setattr(found, "_states", lambda: now)
    await found.look()
    now["shaker"]["sha"] = "b"
    said["errors"] = [{"domain": "shaker", "key": "k", "logger": "l", "place": "p", "message": "Oh",
                       "trouble": "", "first": found._clock(), "last": found._clock(), "count": 1}]  # fmt: skip
    await found.look()
    about = await (await client.get("/api/errors")).json()
    assert about["shaker"]["errors"][0]["message"] == "Oh"
    assert await (await client.post("/api/errors/shaker/known", json={})).json() == {}
    assert client.app[REPOS].list() == []


def test_whose_an_error_is() -> None:
    import logging

    sys.path.insert(
        0, str(Path(__file__).resolve().parents[1] / "private_source_manager/app/psm/companion")
    )
    from psm_reloader.logged import Errors as Kept

    kept = Kept()
    log = logging.getLogger("custom_components.shaker.hub")

    def put(
        name: str, path: str, message: str, *args: Any, exc: Any = None, apart: str = ""
    ) -> None:
        record = log.makeRecord(name, logging.ERROR, path, 7, message, args, exc)
        if apart:
            record.psm_domain, record.exc_text = apart, "Traceback\n  File x\nOSError: gone"
        kept.emit(record)

    put("custom_components.shaker.hub", "/config/custom_components/shaker/hub.py", "No %s", "lamp")
    put("homeassistant.core", "/usr/src/homeassistant/core.py", "Not from any of them")
    put("custom_components.psm_reloader.x", "/config/custom_components/psm_reloader/x.py", "Ours")
    put("asyncio", "/usr/lib/asyncio/base_events.py", "In a library", apart="beeper")
    for number in (1, 2, 3):
        put("custom_components.shaker.hub", "/config/custom_components/shaker/hub.py",
            f"light.a{number} took {number}.5 s, 'x{number}'")  # fmt: skip
    code = compile(
        "def go():\n    raise ValueError('no')\n", "/config/custom_components/shaker/a.py", "exec"
    )
    names: dict[str, Any] = {}
    exec(code, names)  # noqa: S102
    try:
        names["go"]()
    except ValueError:
        put("homeassistant.helpers.event", "/usr/src/homeassistant/helpers/event.py", "Error in job",
            exc=sys.exc_info())  # fmt: skip
    found = [
        (e["domain"], e["place"], e["message"], e["trouble"], e["count"]) for e in kept.about()
    ]
    assert found == [
        ("shaker", "hub.py:7", "No lamp", "", 1),
        ("shaker", "hub.py:7", "light.a3 took 3.5 s, 'x3'", "", 3),
        ("shaker", "a.py:2", "Error in job", "ValueError: no", 1),
        ("beeper", "asyncio/base_events.py:7", "In a library", "OSError: gone", 1),
    ]
    for number in range(200):
        put(
            "custom_components.shaker.hub",
            "x.py",
            "abcdefghij"[number % 10] * (number // 10 + 1) + "y" * 999,
        )
    kept_ = [e for e in kept.about() if e["domain"] == "shaker"]
    assert len(kept_) <= 50 and max(len(e["message"]) for e in kept_) <= 300
