"""Whoever is signed in can allow an extension more, and so can a page that an extension has put
into a browser. So when one may do more, that is said where the user sees it, and stays written."""

from __future__ import annotations

import json

import pytest

pytest.importorskip("homeassistant")

from homeassistant.components import persistent_notification
from homeassistant.setup import async_setup_component
from isolation.history import INSIDE, KEPT_AS, History, gained, holds
from isolation.manager import Manager
from test_manager import AddOn, add_entry, hass, helper  # noqa: F401

NOTHING = {"network": {"internet": "none", "lan": "none"}}


@pytest.mark.parametrize(
    ("before", "after", "more"),
    [
        ({}, {}, []),
        ({}, {"permissions": ["pages"]}, ["show pages and cards"]),
        ({"permissions": ["pages"]}, {}, []),
        ({}, {"devices": ["serial"]}, ["use serial ports"]),
        ({}, {"network": {"internet": "all", "lan": "none"}}, ["connect to the whole internet"]),
        ({}, {"network": {"internet": "listed", "lan": "none", "hosts": ["api.vendor.test"]}},
         ["connect to api.vendor.test"]),
        ({"network": {"internet": "all", "lan": "none"}},
         {"network": {"internet": "listed", "lan": "none", "hosts": ["api.vendor.test"]}}, []),
        ({}, {"see": {"ha": "all", "sens": ["locks"]}},
         ["see all entities of Home Assistant's", "see locks"]),
        ({}, {"control": {"rules": [["allow", "area", "kitchen"], ["deny", "entity", "a.b"]]}},
         ["control entities of the area kitchen"]),
        # To hold back less is more.
        ({"see": {"ha": "all", "rules": [["deny", "entity", "lock.front"]]}},
         {"see": {"ha": "all"}}, ["see lock.front, which you had kept from it"]),
        ({}, {"shares": {"files": [{"path": "a.txt", "write": True}]}}, ["change a.txt"]),
        ({"shares": {"files": [{"path": "a.txt", "write": True}]}},
         {"shares": {"files": [{"path": "a.txt"}]}}, []),
        ({"shares": {"files": [{"path": "a.txt"}]}},
         {"shares": {"files": [{"path": "a.txt", "write": True}]}}, ["change a.txt"]),
        ({"permissions": ["scripts"]}, {"shares": {"starts": ["script.x"]}}, []),
        ({}, {"shares": {"starts": ["script.x"], "topics": ["a/#"]}},
         ["start script.x", "use the MQTT topic a/#"]),
    ],
)  # fmt: skip
def test_what_is_more(before: dict, after: dict, more: list[str]) -> None:
    found = gained({**NOTHING, **before}, {**NOTHING, **after})
    assert len(found) == len(more) and all(map(str.startswith, found, more)), found


def test_all_that_can_be_given_has_words() -> None:
    from isolation.access import DEVICES
    from isolation.history import _DEVICES, _WORDS

    assert set(_DEVICES) == set(DEVICES)
    found = holds({"permissions": sorted(_WORDS)})
    assert INSIDE in _WORDS and all(" " in words for words in found.values())


def told(hass) -> dict[str, str]:  # noqa: F811
    return {i: n["message"] for i, n in hass.data.get("persistent_notification", {}).items()}


async def test_more_is_said_and_less_is_written_down(hass, tmp_path) -> None:  # noqa: F811
    add_on = AddOn(tmp_path)
    assert await async_setup_component(hass, "psm_reloader", {})

    async def start(access: dict, by: str | None = None) -> None:
        add_on.install("1.0.0", access=access, open_=False)
        settings = tmp_path / "psm_isolated/tryout/isolation.json"
        settings.write_text(json.dumps({**json.loads(settings.read_text()), "changed_by": by}))
        hass.data.pop("custom_components", None)
        if hass.config_entries.async_entries("tryout"):
            await helper().async_reload_integration(hass, "tryout")
        else:
            await add_entry(hass)

    await start({"see": {"ha": "none", "rules": [["allow", "entity", "light.kitchen"]]}})
    history = hass.data["psm_reloader"]["manager"].history
    [first] = history.events()
    assert first["new"] and "see light.kitchen" in first["gained"]
    assert "is new" in told(hass)["psm_access_tryout"]

    await start({"permissions": ["scripts"]}, by="Al*x")
    assert history.events()[-1]["gained"] == ["start all scripts and automations"]
    assert history.events()[-1]["lost"] == ["see light.kitchen"]
    assert history.events()[-1]["by"] == "Al*x"
    said = told(hass)["psm_access_tryout"]
    assert "may now also" in said and "- start all scripts" in said and "Al\\*x allowed" in said

    # The same again is no news, and neither is less.
    persistent_notification.async_dismiss_all(hass)
    await start({"permissions": ["scripts"]})
    await start({})
    assert told(hass) == {} and len(history.events()) == 3
    kept = json.loads((tmp_path / ".storage" / KEPT_AS).read_text())["data"]
    assert kept["known"].keys() == {"tryout"} and len(kept["events"]) == 3


async def test_what_happened_while_home_assistant_was_away(hass, tmp_path) -> None:  # noqa: F811
    add_on = AddOn(tmp_path)

    async def begin() -> Manager:
        persistent_notification.async_dismiss_all(hass)
        found = Manager(hass, lambda _room: {}, list)
        await found.async_load()
        return found

    # The first time there is nothing to compare with.
    add_on.install("1.0.0", access={}, open_=False)
    first = await begin()
    assert told(hass) == {} and first.history.known == ["tryout"]
    add_on.install("1.0.1", access={"permissions": ["pages"]}, open_=False)
    await begin()
    assert "show pages and cards" in told(hass)["psm_access_tryout"]

    # And if nothing limits it any more, that is the most there is.
    code = tmp_path / "psm_isolated/tryout"
    (code / "isolation.json").unlink()
    inside = await begin()
    assert "do everything that Home Assistant can" in told(hass)["psm_access_tryout"]
    assert inside.history.known == []
    add_on.install("1.0.2", access={}, open_=False)
    await begin()
    (code / "isolation.json").unlink()
    for path in (tmp_path / "custom_components/tryout").glob("manifest.json"):
        path.unlink()
    gone = await begin()
    assert told(hass) == {} and gone.history.events()[-1]["removed"]


async def test_nobody_else_writes_in_it(hass, tmp_path) -> None:  # noqa: F811
    history = History(hass)
    await history.async_load()
    await history.async_look("tryout", "Tryout", {})
    from isolation.files import Files
    from isolation.objects import Refusals

    files = Files(hass, "tryout", {"shares": {"storage": [KEPT_AS]}}, Refusals())
    with pytest.raises(PermissionError):
        await files.async_load(KEPT_AS)
