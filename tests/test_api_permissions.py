"""What the page asks for about permissions, from an installation over an update to a report."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
from pathlib import Path
from typing import Any

import pytest
from aiohttp.test_utils import TestClient

from psm import api
from psm.context import HASS, HELPER, SETTINGS

WHO = {"X-Remote-User-Display-Name": "Alex"}
FIRST = """API = "https://api.vendor.test"
async def go(hass):
    await hass.services.async_call("cover", "open_cover")
"""
SECOND = f"""{FIRST}
async def more(hass):
    await hass.services.async_call("lock", "unlock")
    await hass.services.async_call("notify", "somebody")
"""
CARD = "class Card extends HTMLElement {{}}\ncustomElements.define('demo-card', Card);\n{}\n"


class House:
    def __init__(self) -> None:
        self.refused: list[dict[str, Any]] = []

    async def command(self, message: dict[str, Any]) -> Any:
        match message["type"]:
            case "psm_reloader/info":
                process = {"running": True, "refused": self.refused, "turned_away": {},
                           "uses": {"see": 7.0}}  # fmt: skip
                return {"version": "1.4.0", "active": True, "isolated": {"demo": process}}
            case "psm_reloader/choices":
                return {"entities": [], "areas": [], "labels": [], "extensions": []}
            case "psm_reloader/history":
                return [{"at": 1, "domain": "demo", "gained": ["send notifications"]}]
        return {}

    async def request(self, _method: str, _path: str, _payload: dict | None = None) -> dict:
        return {}


@pytest.fixture
def house(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> House:
    house = House()
    monkeypatch.setattr(client.app[HASS], "_command", house.command)
    monkeypatch.setattr(client.app[HASS], "_request", house.request)
    client.app[HELPER].install_files()
    return house


def release(folder: Path, tag: str, files: dict[str, str]) -> str:
    who = {f"GIT_{w}_{x}": "t@example.invalid" for w in ("AUTHOR", "COMMITTER")
           for x in ("NAME", "EMAIL")}  # fmt: skip
    if not folder.exists():
        folder.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=folder, check=True)
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    for args in (["add", "-A"], ["commit", "-q", "-m", tag], ["tag", tag]):
        subprocess.run(["git", *args], cwd=folder, check=True, env=os.environ | who)
    return folder.as_uri()


def code(text: str) -> dict[str, str]:
    inside = "custom_components/demo"
    about = json.dumps({"domain": "demo", "name": "Demonstration"})
    return {f"{inside}/__init__.py": text, f"{inside}/manifest.json": about}


async def test_from_an_installation_to_an_update(
    client: TestClient, house: House, tmp_path: Path
) -> None:
    async def get(path: str, status: int = 200) -> Any:
        answer = await client.get(path)
        assert answer.status == status, await answer.text()
        return await answer.json()

    options = await get("/api/access")
    assert options["permissions"][0]["id"] == "configuration" and options["groups"]
    url = release(tmp_path / "source", "v1.0.0", code(FIRST))
    repo = await (await client.post("/api/repos", json={"url": url})).json()
    at = f"/api/repos/{repo['id']}"

    # Before it is installed: all that it wants is to be decided.
    review = await get(f"{at}/review")
    assert [d["name"] for d in review["decisions"]] == ["control:type:cover", "api.vendor.test"]
    assert review["installed"] is None and review["changed"] is None
    assert review["decisions"][0]["places"] == [
        {"file": "__init__.py", "line": 3, "column": None, "why": None, "package": None}
    ]
    some = {"control": {"ha": "list", "rules": [["allow", "label", "blinds"]]}}
    answer = await client.post(f"{at}/install", json={"access": some}, headers=WHO)
    assert answer.status == 200, await answer.text()
    kept = client.app[SETTINGS].ha_config_dir / "psm_isolated/demo/isolation.json"
    settings = json.loads(kept.read_text())
    assert settings["changed_by"] == "Alex", "for whoever is told of it"
    assert settings["access"]["control"]["rules"] == [["allow", "label", "blinds"]]
    assert settings["access"]["network"]["internet"] == "none"

    # What it may do now, on its page and among all others.
    house.refused = [
        {"what": "lock.unlock for lock.a", "allowed_by": {"control": "lock.a"}, "times": 2},
        {"what": "StateMachine._loop", "allowed_by": {}, "times": 1},
    ]
    one = await get(f"{at}/permissions")
    assert await get("/api/permissions") == [one]
    assert one["name"] == "Demonstration" and one["how"] == "enforced"
    entries = {e["id"]: e for e in one["permissions"]}
    assert entries["control"]["state"] == "allowed" and not entries["control"]["wide"]
    assert [a["name"] for a in entries["control"]["asking"]] == ["control:lock.a"]
    assert entries["internet"]["state"] == "denied" and entries["see"]["used"] == 7.0
    assert [b["name"] for b in one["blocked"]] == ["StateMachine._loop"]

    # The next version wants more, and only that is a question.
    release(tmp_path / "source", "v1.1.0", code(SECOND))
    await client.post(f"{at}/refresh")
    review = await get(f"{at}/review")
    assert (review["installed"], review["version"]) == ("v1.0.0", "v1.1.0")
    assert [d["name"] for d in review["decisions"]] == ["control:type:lock", "notify"]
    assert review["changed_files"] == [
        {"path": "custom_components/demo/__init__.py", "how": "changed"}
    ]
    answer = await client.post(f"{at}/install", json={})
    assert answer.status == 409, "nobody has said anything about it yet"
    more = {**some, "permissions": ["notify"]}
    answer = await client.post(f"{at}/install", json={"access": more})
    assert answer.status == 200 and (await get(f"{at}/review"))["decisions"] == []
    assert not any(e["asking"] for e in (await get(f"{at}/permissions"))["permissions"]
                   if e["id"] != "control")  # fmt: skip

    # Several at once, or none of them.
    both = [{"control": "lock.a"}, {"see": "lock.b"}]
    assert (await client.post(f"{at}/allow", json={"allowed_by": both})).status == 200
    assert (await client.post(f"{at}/allow", json={"allowed_by": []})).status == 400
    await client.post(f"{at}/refuse", json={"names": ["internet", "see:*"]})
    access = (await get("/api/repos"))[0]["access"]
    assert "internet" in access["refused"] and "see:*" in access["seen"]
    assert await get("/api/access/history") and (await get("/api/access/choices"))["areas"] == []


async def test_a_card_is_read_and_can_be_looked_at(
    client: TestClient, house: House, tmp_path: Path
) -> None:
    async def get(path: str, status: int = 200) -> Any:
        answer = await client.get(path)
        assert answer.status == status, await answer.text()
        return await answer.json()

    folder = tmp_path / "demo-card"
    url = release(folder, "v1.0.0", {"dist/demo-card.js": CARD.format("eval(a);")})
    answer = await client.post("/api/repos", json={"url": url, "category": "plugin"})
    at = f"/api/repos/{(await answer.json())['id']}"
    assert (await client.post(f"{at}/install", json={})).status == 200
    card = await get(f"{at}/permissions")
    assert card["how"] == "none" and [f["name"] for f in card["flags"]] == ["runs-text"]
    assert {e["id"] for e in card["permissions"] if e["state"] == "allowed"} == {"pages"}

    release(folder, "v1.1.0", {"dist/demo-card.js": CARD.format("eval(a); f(document.cookie);")})
    await client.post(f"{at}/refresh")
    review = await get(f"{at}/review")
    assert [f["name"] for f in review["changed"]["flags"]] == ["sign-in"], "the other was there"
    [place] = review["changed"]["flags"][0]["places"]
    assert (place["line"], place["why"]) == (3, "document.cookie")

    # From there to the line, of the version that is looked at.
    sha = review["sha"]
    shown = await get(f"{at}/source?file={place['file']}&ref={sha}")
    assert shown["text"].splitlines()[2].startswith("eval(a); f(document.cookie)")
    assert await get(f"{at}/source?ref={sha}") == {"sha": sha, "files": [place["file"]]}
    for wrong in ("../../../../secrets.yaml", "nothing.js"):
        await get(f"{at}/source?file={wrong}", 404)

    # And what was found, for somebody else to look into: all of it, or this one.
    whole = await get(f"{at}/report")
    assert whole["findings"] == ["flag:sign-in", "flag:runs-text"] and not whole["private"]
    assert "document.cookie" in whole["text"]
    one = await get(f"{at}/report?finding=flag:runs-text")
    assert "Runs code" in one["text"] and "Touches the sign-in" not in one["text"]
    await get(f"{at}/report?finding=flag:nothing", 404)


async def test_ones_own_is_a_switch_and_updates_with_one_click(
    client: TestClient, house: House, tmp_path: Path, monkeypatch
) -> None:
    source = tmp_path / "source"
    url = release(source, "v1.0.0", code(FIRST))
    repo = await (await client.post("/api/repos", json={"url": url})).json()
    at = f"/api/repos/{repo['id']}"
    assert repo["own"] is None, "nobody has said so"
    assert (await client.post(f"{at}/install", json={"quick": True})).status == 409
    assert (await client.put(f"{at}/own", json={"own": "yes"})).status == 400

    said = await (await client.put(f"{at}/own", json={"own": True})).json()
    assert said["repo"]["own"] is True and said["note"] is None
    assert (await (await client.get(f"{at}/review")).json())["decisions"] == []
    answer = await client.post(f"{at}/install", json={"quick": True})
    assert answer.status == 200, await answer.text()
    release(source, "v1.1.0", code(FIRST + "\nimport serial\n"))
    repo = await (await client.post(f"{at}/refresh")).json()
    assert repo["update_available"]
    body = {"quick": True, "ref": repo["available_ref"]}
    done = await (await client.post(f"{at}/install", json=body)).json()
    assert done["repo"]["installed_version"] == "v1.1.0", "as it was offered, and no commit"

    house.refused = [{"what": "x", "allowed_by": {"permission": "dbus"}, "times": 2}]
    one = await (await client.get(f"{at}/permissions")).json()
    assert one["own"] and one["reading"] is None
    assert [entry["id"] for entry in one["permissions"] if entry["asking"]] == ["dbus"]
    state = {entry["id"]: entry["state"] for entry in one["permissions"]}
    assert (state["secrets"], state["devices"]) == ("allowed", "allowed")
    await client.post(f"{at}/allow", json={"allowed_by": {"permission": "dbus"}})
    kept = client.app[SETTINGS].ha_config_dir / "psm_isolated/demo/isolation.json"
    assert {"dbus", "secrets"} <= set(json.loads(kept.read_text())["access"]["permissions"])


async def test_until_it_has_been_read_there_is_how_far_it_is(
    client: TestClient, tmp_path: Path, monkeypatch
) -> None:
    url = release(tmp_path / "source", "v1.0.0", code(FIRST))
    repo = await (await client.post("/api/repos", json={"url": url})).json()
    at = f"/api/repos/{repo['id']}/review"
    monkeypatch.setattr(api, "_SOON", 0.0)
    answer = await client.get(at)
    assert answer.status == 202
    assert (await answer.json())["reading"]["doing"] == "Getting its code"
    async with asyncio.timeout(30):
        while (answer := await client.get(at)).status == 202:
            await asyncio.sleep(0.05)
    assert (await answer.json())["version"] == "v1.0.0"
