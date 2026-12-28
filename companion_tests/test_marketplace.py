"""HACS is part of Home Assistant now. The one that is there lets go of what the add-on has taken
over, and leaves its files alone."""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant.components.marketplace")

import aiohttp
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.components.marketplace import base
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry, entity_registry, issue_registry
from test_reloader import hass  # noqa: F401

pytestmark = pytest.mark.asyncio

ABOUT = {
    "full_name": "somebody/demo", "category": "integration", "domain": "demo", "installed": True,
    "version_installed": "v1.0.0", "installed_commit": "abcdef1", "selected_tag": "v1.0.0",
    "repository_manifest": {"name": "Demo"},
}  # fmt: skip
OTHER = {**ABOUT, "full_name": "somebody/other", "domain": "other"}


def kept(config: Path) -> dict:
    return json.loads((config / ".storage/marketplace.repositories").read_text())["data"]


async def test_it_lets_go_and_the_files_stay(
    hass: HomeAssistant,  # noqa: F811
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    helper = importlib.import_module("custom_components.psm_reloader.hacs")
    async_release_from_hacs = helper.async_release_from_hacs
    assert await async_release_from_hacs(hass, "7") is False, "there is none"
    for domain in ("demo", "other"):
        there = tmp_path / "custom_components" / domain
        there.mkdir(parents=True)
        (there / "manifest.json").write_text(json.dumps({"domain": domain, "version": "1.0.0"}))
    (tmp_path / ".storage").mkdir(exist_ok=True)
    (tmp_path / ".storage/marketplace.repositories").write_text(json.dumps({
        "version": 1, "minor_version": 1, "key": "marketplace.repositories",
        "data": {"7": ABOUT, "8": OTHER},
    }))  # fmt: skip
    for registry in (device_registry, entity_registry, issue_registry):
        if set_up := getattr(registry, "async_setup", None):
            set_up(hass)
        await registry.async_load(hass)
    entry = ConfigEntry(
        version=1, minor_version=1, domain="marketplace", title="Marketplace", source="system",
        unique_id=None, data={}, options={}, discovery_keys={}, subentries_data=None,
    )  # fmt: skip
    hass.config_entries._entries[entry.entry_id] = entry
    hass.data[LOVELACE_DATA] = SimpleNamespace(resource_mode="storage")
    session = aiohttp.ClientSession()  # that asks nobody anything
    monkeypatch.setattr(base, "async_get_clientsession", lambda _hass: session)
    entry.runtime_data = marketplace = base.MarketplaceManager(hass, entry)
    marketplace.set_active_categories()
    assert await marketplace.data.restore()
    known = device_registry.async_get(hass)
    for ident in ("7", "8"):
        known.async_get_or_create(
            config_entry_id=entry.entry_id, identifiers={("marketplace", ident)}
        )

    def devices() -> set[str]:
        found = device_registry.async_entries_for_config_entry(known, entry.entry_id)
        return {i for d in found for _domain, i in d.identifiers}

    assert devices() == {"7", "8"}
    assert await async_release_from_hacs(hass, "9") is False, "it knows nothing of that"
    assert await async_release_from_hacs(hass, "7") is True
    assert devices() == {"8"}
    assert not kept(tmp_path)["7"].get("installed") and kept(tmp_path)["8"]["installed"]
    assert (tmp_path / "custom_components/demo/manifest.json").is_file()
    await session.close()
