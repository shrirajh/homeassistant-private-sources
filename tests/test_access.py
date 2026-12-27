"""What an integration wanted and was not given: what that is called, and allowing just that."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest
from aiohttp.test_utils import TestClient

from psm.access import allow, asked, given, names_to_share
from psm.context import DB, HASS, HELPER, SETTINGS
from psm.hass import HomeAssistantError

OPEN = {"permissions": [], "devices": [], "network": {"internet": "all", "lan": "none"}}


@pytest.mark.parametrize(
    ("by", "has"),
    [
        ({"permission": "pages"}, {"pages"}),
        ({"device": "serial"}, {"serial"}),
        ({"integration": "sun_chaser"}, {"integration:sun_chaser"}),
        ({"storage": "core.area_registry"}, {"storage:core.area_registry"}),
        ({"secret": "gate"}, {"secret:gate"}),
        ({"file": "letters"}, {"file:letters"}),
        ({"file": "letters", "write": True}, {"file:letters", "change:letters"}),
        ({"host": "api.vendor.test"}, {"api.vendor.test"}),
        ({"action": "camera.snapshot"}, {"action:camera.snapshot"}),
        ({"call": "homeassistant.core:StateMachine.async_new"},
         {"call:homeassistant.core:StateMachine.async_new"}),
        ({"call": "homeassistant.components.camera:async_new"},
         {"call:homeassistant.components.camera:async_new"}),
    ],
)  # fmt: skip
def test_one_thing_is_allowed_and_nothing_with_it(by: dict[str, Any], has: set[str]) -> None:
    before = {**OPEN, "devices": ["usb"], "refused": ["dbus", *has], "seen": []}
    after = allow(before, by)
    assert given(after) == {"usb", "internet", *has}
    assert (
        after["refused"][0] == "dbus"
        and not {next(iter(has))} & set(after["refused"])
        or (len(has) > 1)
    )
    assert before["devices"] == ["usb"] and "shares" not in before, "a copy"
    assert given(allow(after, by)) == given(after), "twice is no more"


def test_a_host_opens_only_its_side() -> None:
    assert allow(OPEN, {"host": "192.168.1.5"})["network"] == {
        "internet": "all", "lan": "listed", "hosts": ["192.168.1.5"],
    }  # fmt: skip
    closed = {"network": {"internet": "none", "lan": "none"}}
    network = allow(closed, {"host": "api.vendor.test"})["network"]
    assert (network["internet"], network["lan"]) == ("listed", "none")


def test_a_group_of_entities_that_is_allowed_counts() -> None:
    none = {"ha": "none", "ext": "none", "rules": [], "sens": []}
    see = allow({"see": none}, {"see": "type:light"})["see"]
    assert see == {**none, "ha": "list", "rules": [["allow", "type", "light"]]}
    assert allow({}, {"control": "area:kitchen"})["control"]["ha"] == "list"
    see = allow({"see": none}, {"see": "light.kitchen"})["see"]
    assert see == {**none, "rules": [["allow", "entity", "light.kitchen"]]}, "that is one by itself"
    for ha, ext in (("all", "none"), ("none", "list")):
        see = allow({"see": {**none, "ha": ha, "ext": ext}}, {"see": "type:light"})["see"]
        assert (see["ha"], see["ext"]) == (ha, ext), "what somebody has chosen stays"


@pytest.mark.parametrize(
    "by",
    [{}, {"permission": "everything"}, {"device": "disk"}, {"file": "psm_remote"},
     {"file": "/proc/1/environ"}, {"integration": "../x"}, {"else": "x"}],
)  # fmt: skip
def test_what_nobody_can_allow_is_not_allowed(by: dict[str, Any]) -> None:
    with pytest.raises(ValueError):
        allow(OPEN, by)


REFUSED = [
    {"what": "pages of its own (add_extra_js_url)", "allowed_by": {"permission": "pages"},
     "times": 2, "last": 1.0},
    {"what": "pages of its own (async_register_built_in_panel)",
     "allowed_by": {"permission": "pages"}, "times": 1, "last": 1.0},
    {"what": "StateMachine._loop", "allowed_by": {}, "times": 1, "last": 1.0},
    {"what": "letters/two.txt", "allowed_by": {"file": "letters/two.txt"}, "times": 1, "last": 1.0},
    {"what": "strange", "allowed_by": {"something": "new"}, "times": 1, "last": 1.0},
]  # fmt: skip


def test_what_was_refused_is_put_together_by_what_would_allow_it() -> None:
    away = {"names": {"api.vendor.test": 3}, "addresses": ["192.168.1.5"]}
    found = asked({"refused": ["file:letters/two.txt"]}, {"refused": REFUSED, "turned_away": away})
    assert [(e["name"], e["times"], e["settled"], bool(e["opens"])) for e in found] == [
        ("pages", 3, False, True), ("api.vendor.test", 3, False, True),
        ("192.168.1.5", 1, False, True), ("StateMachine._loop", 1, False, False),
        ("strange", 1, False, False), ("file:letters/two.txt", 1, True, True),
    ]  # fmt: skip
    assert len(found[0]["wanted"]) == 2
    for one in found:
        if one["allowed_by"]:
            assert one["name"] in given(allow(OPEN, one["allowed_by"]))


@pytest.mark.parametrize(
    "by",
    [{"file": "www/../.storage/auth"}, {"file": "./secrets.yaml"}, {"file": "/config/www"},
     {"file": "www/\u202egpj.exe"}, {"integration": "sun chaser"}, {"storage": "../auth"},
     {"host": "Api.Vendor.test"}, {"host": "a b"}, {"file": 3}, {"call": "os:system"},
     {"call": "homeassistant.core:HomeAssistant._x"}, {"call": "homeassistant.core:A.b.c"},
     {"action": "light"}, {"action": "light.*"}],
)  # fmt: skip
def test_what_is_offered_is_what_would_be_allowed(by: dict[str, Any]) -> None:
    """Names of files come from the process of the integration, which may say what it likes."""
    [one] = asked({}, {"refused": [{"what": "x", "allowed_by": by, "times": 1}]})
    assert one["allowed_by"] == {} and one["opens"] is None


def test_what_there_is_to_share_is_told_by_its_name_only(tmp_path: Path) -> None:
    assert names_to_share(tmp_path) == {"secrets": [], "storage": [], "integrations": []}
    (tmp_path / "secrets.yaml").write_text("wifi: hunter2\ngate: 1234\n")
    (tmp_path / ".storage").mkdir()
    entries = {"data": {"entries": [{"domain": "shaker", "data": {"password": "hunter2"}}]}}
    (tmp_path / ".storage" / "core.config_entries").write_text(json.dumps(entries))
    found = names_to_share(tmp_path)
    assert found == {
        "secrets": ["gate", "wifi"], "storage": ["core.config_entries"],
        "integrations": ["shaker"],
    }  # fmt: skip


# --- by the page ------------------------------------------------------------------------------


class House:
    """Home Assistant with an integration that is set up twice, as far as the add-on sees it."""

    def __init__(self) -> None:
        self.did: list[str] = []
        self.entries = {"a" * 26: "Hall", "b" * 26: "Garage"}
        self.refused: list[dict[str, Any]] = REFUSED
        self.keeps = ""

    async def command(self, message: dict[str, Any]) -> Any:
        self.did.append(message["type"])
        match message["type"]:
            case "psm_reloader/info":
                process = {"running": True, "refused": self.refused, "turned_away": {}}
                return {"version": "1.4.0", "active": True, "isolated": {"demo": process}}
            case "config_entries/get":
                assert message["domain"] == "demo"
                return [{"entry_id": i, "title": t} for i, t in self.entries.items()]
            case "config/entity_registry/list":
                return [{"config_entry_id": "a" * 26}] * 3
        return {}

    async def request(self, method: str, path: str, payload: dict | None = None) -> dict:
        self.did.append(f"{method} {path.rpartition('/')[2]}")
        if method == "DELETE":
            if self.keeps:
                raise HomeAssistantError(self.keeps)
            self.entries.pop(path.rpartition("/")[2])
        return {}


@pytest.fixture
def house(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> House:
    house, hass = House(), client.app[HASS]
    monkeypatch.setattr(hass, "_command", house.command)
    monkeypatch.setattr(hass, "_request", house.request)
    client.app[HELPER].install_files()
    return house


@pytest.fixture
async def repo(client: TestClient, house: House, tmp_path: Path) -> dict[str, Any]:
    demo = tmp_path / "source" / "custom_components" / "demo"
    demo.mkdir(parents=True)
    (demo / "manifest.json").write_text('{"domain": "demo"}', encoding="utf-8")
    code = "async def async_remove_entry(hass, entry):\n    pass\n"
    (demo / "__init__.py").write_text(code, encoding="utf-8")
    who = {f"GIT_{w}_{x}": "t@example.invalid" for w in ("AUTHOR", "COMMITTER")
           for x in ("NAME", "EMAIL")}  # fmt: skip
    for args in (["init", "-q", "-b", "main"], ["add", "-A"], ["commit", "-q", "-m", "1"]):
        subprocess.run(["git", *args], cwd=tmp_path / "source", check=True, env=os.environ | who)
    url = (tmp_path / "source").as_uri()
    added = await (await client.post("/api/repos", json={"url": url})).json()
    answer = await client.post(f"/api/repos/{added['id']}/install", json={"access": OPEN})
    assert answer.status == 200, await answer.text()
    house.did.clear()
    return added


async def test_what_was_refused_is_shown_and_allowed_or_not(
    client: TestClient, repo: dict[str, Any], house: House
) -> None:
    at = f"/api/repos/{repo['id']}"

    async def questions() -> list[str]:
        found = await (await client.get("/api/processes")).json()
        one = await (await client.get(f"{at}/process")).json()
        assert found == {repo["id"]: one}
        return [e["name"] for e in one["demo"]["asked"] if not e["settled"]]

    assert await questions() == ["pages", "file:letters/two.txt", "StateMachine._loop", "strange"]
    answer = await client.post(f"{at}/allow", json={"allowed_by": {"permission": "pages"}})
    assert (await answer.json())["repo"]["access"]["permissions"] == ["pages"]
    assert "psm_reloader/reload" in house.did, "with that, at once"
    kept = client.app[SETTINGS].ha_config_dir / "psm_isolated/demo/isolation.json"
    assert json.loads(kept.read_text())["access"]["permissions"] == ["pages"]

    house.did.clear()
    house.refused = REFUSED[2:]
    for name in ("file:letters/two.txt", "StateMachine._loop"):
        await client.post(f"{at}/refuse", json={"name": name})
    assert await questions() == ["strange"] and "psm_reloader/reload" not in house.did
    # That holds when somebody changes something else, and can be taken back.
    access = (await (await client.get("/api/repos")).json())[0]["access"]
    await client.put(f"{at}/access", json={**access, "devices": ["serial"]})
    assert await questions() == ["strange"]
    await client.post(f"{at}/refuse", json={"name": "StateMachine._loop", "refused": False})
    assert await questions() == ["StateMachine._loop", "strange"]

    for wrong in ({}, {"allowed_by": {}}, {"allowed_by": {"file": "psm_remote"}}):
        assert (await client.post(f"{at}/allow", json=wrong)).status == 400


async def test_uninstalling_leaves_what_is_set_up_unless_somebody_says_otherwise(
    client: TestClient, repo: dict[str, Any], house: House
) -> None:
    at = f"/api/repos/{repo['id']}"
    there = client.app[SETTINGS].ha_config_dir / "custom_components/demo/__init__.py"
    found = await (await client.get(f"{at}/entries")).json()
    assert found["cleans_up"] is True, "though what is there for all to see is a stand-in"
    assert [(e["title"], e["entities"]) for e in found["entries"]] == [("Hall", 3), ("Garage", 0)]

    assert (await client.post(f"{at}/uninstall", json={})).status == 200
    assert not there.exists() and len(house.entries) == 2
    assert not any(d.startswith("DELETE") for d in house.did)
    assert (await (await client.get(f"{at}/entries")).json())["entries"] == []


async def test_what_is_set_up_goes_first_so_that_it_can_clean_up_after_itself(
    client: TestClient, repo: dict[str, Any], house: House
) -> None:
    at = f"/api/repos/{repo['id']}"
    there = client.app[SETTINGS].ha_config_dir / "custom_components/demo/__init__.py"

    # Nothing is gone before all of it can go.
    text = there.read_text()
    there.write_text("changed by hand")
    answer = await client.post(f"{at}/uninstall", json={"entries": True})
    assert answer.status == 409 and len(house.entries) == 2 and there.exists()
    there.write_text(text)
    house.keeps = "It is in use"
    answer = await client.post(f"{at}/uninstall", json={"entries": True})
    assert answer.status == 502 and "in use" in await answer.text() and there.exists()

    house.keeps = ""
    removed = house.request

    async def request(method: str, path: str, payload: dict | None = None) -> dict:
        assert there.exists() or method != "DELETE", "its code is still there"
        return await removed(method, path, payload)

    client.app[HASS]._request = request
    assert (await client.delete(f"{at}?entries=1")).status == 200
    assert house.entries == {} and not there.exists()
    assert client.app[DB].all("SELECT id FROM repos") == []
