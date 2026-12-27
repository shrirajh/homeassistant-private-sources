"""What the add-on finds out about its helper, and says without being asked."""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Any

import pytest

from psm import helper as helpers
from psm.content import Targets
from psm.hass import HomeAssistantError
from psm.helper import Helper


class House:
    """As much of Home Assistant as the helper has to do with."""

    available = True

    def __init__(self) -> None:
        self.info: dict[str, Any] | None = None
        self.entries: list[dict[str, Any]] = [{"entry_id": "1"}]
        self.versions: tuple[str | None, str | None] = ("2026.12.2", "2026.12.2")
        self.said: list[str] = []
        self.renewals, self.refuses = 0, ""

    async def renew_helper(self) -> None:
        self.renewals += 1
        if self.refuses:
            raise HomeAssistantError(self.refuses, code="restart_required")

    async def helper_info(self) -> dict[str, Any] | None:
        return self.info

    async def config_entries(self, _domain: str) -> list[dict[str, Any]]:
        return self.entries

    async def create_config_entry(self, _domain: str) -> None: ...

    async def core_versions(self) -> tuple[str | None, str | None]:
        return self.versions

    async def notify(self, _title: str, _message: str, ident: str) -> None:
        self.said.append(ident)

    async def dismiss(self, ident: str) -> None:
        self.said.append(f"not {ident}")


@pytest.fixture
def house() -> House:
    return House()


@pytest.fixture
def helper(house: House, tmp_path: Path) -> Helper:
    one = Helper(house, Targets(tmp_path / "config", tmp_path / "addons"))  # type: ignore[arg-type]
    one.install_files()
    return one


async def test_what_does_not_work_is_passed_on(house: House, helper: Helper) -> None:
    review = {"home_assistant": "2027.1.0", "made_for": ["2026.12.2"], "known": False,
              "gone": 1, "changed": 12}  # fmt: skip
    house.info = {
        "version": helper.installed_version, "active": True, "inside": ["shaker"],
        "missing": {"web": {"means": "Addresses do not answer", "why": "x"}}, "review": review,
    }  # fmt: skip
    status = await helper.status()
    assert status["state"] == "active" and status["inside"] == ["shaker"]
    assert status["missing"] == ["Addresses do not answer"] and status["review"] == review
    house.info = {"version": "1.1.0", "active": True}  # one that knows nothing of all that
    status = await helper.status()
    assert (status["missing"], status["inside"], status["review"]) == ([], [], None)


@pytest.mark.parametrize(
    ("there", "offered", "untried"),
    [
        ("2026.12.2", "2027.1.0", "2027.1.0"), ("2026.12.2", "2027.1.0b3", "2027.1.0b3"),
        ("2026.12.2", "2026.12.3", None), ("2026.11.0", "2026.12.0", None),
        ("2026.12.2", "2026.12.2", None), ("2027.1.0", "2027.1.0", None), (None, None, None),
    ],
)  # fmt: skip
async def test_an_update_that_nobody_has_tried_with_this_is_told(
    house: House, helper: Helper, monkeypatch, there, offered, untried
) -> None:
    monkeypatch.setattr(helpers, "made_for", lambda: ["2026.11.0", "2026.12.2"])
    house.versions = (there, offered)
    assert (await helper.status())["untried"] == untried


def test_it_knows_what_it_was_made_for() -> None:
    assert helpers.made_for() and all(v.count(".") == 2 for v in helpers.made_for())
    listed = json.loads((helpers.BUNDLED / "isolation/reviewed.json").read_text(encoding="utf-8"))
    assert listed["functions"] and listed["members"] and listed["actions"]


async def test_one_that_does_not_answer_is_missed(house: House, helper: Helper) -> None:
    """It could not say so itself. Once, and not each time that somebody looks."""
    watching = asyncio.create_task(helper.watch(every=0.001))

    async def said(what: list[str]) -> None:
        async with asyncio.timeout(10):
            while house.said != what:
                await asyncio.sleep(0.001)

    ident = helpers.SILENT_NOTIFICATION
    await said([ident])
    await asyncio.sleep(0.02)
    house.info = {"version": helper.installed_version, "active": True}
    await said([ident, f"not {ident}"])
    house.info, house.entries = None, []  # it has never been there, for want of a restart
    await asyncio.sleep(0.02)
    assert house.said == [ident, f"not {ident}"]
    watching.cancel()


async def test_a_newer_one_is_put_ready_by_itself(
    house: House, helper: Helper, tmp_path: Path, monkeypatch
) -> None:
    """If the one that is running makes room for it. The files of that one stay until then."""
    here = tmp_path / "config/custom_components/psm_reloader/manifest.json"
    ready = tmp_path / "config/psm_isolated/.helper/psm_reloader/manifest.json"

    def is_running(version: str) -> None:
        house.info = {"version": version, "active": True}
        here.write_text(json.dumps({"version": version}))

    is_running("1.4.0")
    monkeypatch.setattr(Helper, "bundled_version", "1.4.1")
    monkeypatch.setattr(helpers, "BUNDLED", tmp_path / "bundled")
    (tmp_path / "bundled").mkdir()
    (tmp_path / "bundled/manifest.json").write_text(json.dumps({"version": "1.4.1"}))
    for _ in range(2):
        assert (await helper.status())["state"] == "ready"
        assert json.loads(ready.read_text())["version"] == "1.4.1"
        assert helper.installed_version == "1.4.0"

    house.info |= {"missing": {"renewal": {"means": "by hand"}}}  # it would, and cannot
    assert (await helper.status())["state"] == "outdated"
    is_running("1.3.1")  # does not know how
    assert (await helper.status())["state"] == "outdated"
    helper.install_files()
    assert (await helper.status())["state"] == "restart_needed" and not ready.exists()
    house.info = {"version": "1.4.1", "active": True}
    assert (await helper.status())["state"] == "active"


async def test_somebody_is_told_of_a_newer_one_once(house: House, helper: Helper) -> None:
    ident = helpers.OUTDATED_NOTIFICATION
    current, manifest = helper.installed_version, helper._target / "manifest.json"
    house.info = {"version": "1.1.0", "active": True}
    manifest.write_text(json.dumps({"version": "1.1.0"}))
    told = await helper._remind("")
    assert (told, await helper._remind(told), house.said) == ("outdated", "outdated", [ident])
    helper.install_files()
    assert await helper._remind(told) == "restart_needed" and house.said == [ident, ident]
    house.info = {"version": current, "active": True}
    assert await helper._remind("restart_needed") == ""
    assert house.said == [ident, ident, f"not {ident}"]


def test_each_part_that_can_be_missing_is_described() -> None:
    from psm.companion.psm_reloader.isolation.parts import MEANS

    named = {
        name for path in helpers.BUNDLED.rglob("*.py")
        for name in re.findall(r"\b(?:part|lost|works)\(\"([^\"]+)\"", path.read_text("utf-8"))
    }  # fmt: skip
    assert "renewal" in named and named <= MEANS.keys()


@pytest.mark.parametrize(
    ("there", "refuses", "asks", "done"),
    [("1.4.2", "", 1, True), ("1.4.2", "it refused to unload", 1, False), ("1.4.1", "", 0, False)],
)
async def test_a_newer_one_is_asked_to_take_over_once(
    house: House, helper: Helper, tmp_path: Path, monkeypatch, there, refuses, asks, done
) -> None:
    """If the one that is running knows how. If not, or if it cannot, it waits for a restart."""
    here = tmp_path / "config/custom_components/psm_reloader/manifest.json"
    here.write_text(json.dumps({"version": there}))
    house.info, house.refuses = {"version": there, "active": True}, refuses
    monkeypatch.setattr(Helper, "bundled_version", "1.5.0")
    monkeypatch.setattr(helpers, "BUNDLED", tmp_path / "bundled")
    (tmp_path / "bundled").mkdir()
    (tmp_path / "bundled/manifest.json").write_text(json.dumps({"version": "1.5.0"}))
    assert await helper.renew() is done
    assert await helper.renew() is False, "not again and again"
    assert house.renewals == asks and house.said == []
    assert (tmp_path / "config/psm_isolated/.helper/psm_reloader/manifest.json").exists()


async def test_nothing_is_asked_if_there_is_nothing_newer(house: House, helper: Helper) -> None:
    house.info = {"version": helper.bundled_version, "active": True}
    assert await helper.renew() is False and house.renewals == 0
