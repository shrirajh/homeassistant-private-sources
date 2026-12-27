"""Restart-free integration updates: psm.json, the per-repository switch, the helper, the reload."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
from pathlib import Path
from typing import Any

import pytest

from psm.content import PsmManifest, Targets
from psm.credentials import CredentialStore
from psm.db import Database
from psm.gitops import Git
from psm.hass import HomeAssistant, HomeAssistantError
from psm.helper import BUNDLED, Helper
from psm.installer import Installer
from psm.keystore import LocalKeystore
from psm.repos import RepositoryStore
from psm.vault import Vault

_GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, env=_GIT_ENV)


@pytest.fixture
def targets(tmp_path: Path) -> Targets:
    return Targets(ha_config_dir=tmp_path / "homeassistant", addons_dir=tmp_path / "addons")


@pytest.fixture
def integration_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "source"
    demo = repo / "custom_components" / "demo"
    demo.mkdir(parents=True)
    (demo / "manifest.json").write_text('{"domain": "demo", "version": "1.0.0"}', encoding="utf-8")
    (demo / "__init__.py").write_text("VERSION = '1.0.0'", encoding="utf-8")
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "initial")
    _git(repo, "tag", "v1.0.0")
    return repo


class FakeHass(HomeAssistant):
    """Records reload requests; `reply` decides what the helper answers."""

    def __init__(self, reply: Exception | None = None, info: dict | None = None) -> None:
        super().__init__("token")
        self.reply = reply
        self.info = info
        self.reloads: list[str] = []
        self.entries: list[str] = []

    async def reload_integration(self, domain: str) -> dict[str, Any]:
        self.reloads.append(domain)
        if self.reply:
            raise self.reply
        return {"domain": domain, "version": "x", "entries": 1}

    async def helper_info(self) -> dict | None:
        return self.info

    async def create_config_entry(self, domain: str) -> None:
        self.entries.append(domain)

    async def ensure_resource(self, url: str) -> str:  # not used for integrations
        return "unchanged"


def _store(tmp_path: Path, targets: Targets, hass: HomeAssistant) -> RepositoryStore:
    keystore_dir = tmp_path / "keystore"
    keystore_dir.mkdir(exist_ok=True)
    db = Database(tmp_path / "psm.db")
    vault = Vault(db, LocalKeystore(keystore_dir))
    vault.start()
    return RepositoryStore(
        db,
        CredentialStore(db, vault),
        Git(tmp_path / "cache", tmp_path / "known_hosts"),
        Installer(db, targets),
        hass,
        targets,
    )


def _opt_in(repo: Path, value: object = True) -> None:
    (repo / "psm.json").write_text(json.dumps({"hot_reload": value}), encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "opt in")
    _git(repo, "tag", "-f", "v1.0.0")


def test_psm_manifest_parsing() -> None:
    assert PsmManifest.parse(None).hot_reload is False
    assert PsmManifest.parse(b'{"hot_reload": true}').hot_reload is True
    assert PsmManifest.parse(b'{"hot_reload": "yes"}').hot_reload is False  # only a real true
    assert PsmManifest.parse(b"not json").hot_reload is False
    assert PsmManifest.parse(b"[1]").hot_reload is False


def test_old_database_gains_the_column(tmp_path: Path) -> None:
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE repos (id TEXT PRIMARY KEY, url TEXT NOT NULL UNIQUE, host TEXT NOT NULL, "
        "owner TEXT NOT NULL, name TEXT NOT NULL, category TEXT NOT NULL, credential_id TEXT, "
        "ref_kind TEXT NOT NULL DEFAULT 'tag', pinned_ref TEXT, installed_ref TEXT, "
        "installed_version TEXT, available_version TEXT, auto_update INTEGER NOT NULL DEFAULT 0, "
        "hacs_json TEXT, last_checked TEXT, last_error TEXT, "
        "created_at TEXT NOT NULL DEFAULT (datetime('now')), "
        "updated_at TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    conn.execute(
        "INSERT INTO repos (id, url, host, owner, name, category) "
        "VALUES ('r', 'u', 'h', 'o', 'n', 'integration')"
    )
    conn.commit()
    conn.close()
    db = Database(path)
    assert db.one("SELECT hot_reload FROM repos WHERE id = 'r'")["hot_reload"] == 1
    Database(path)  # a second start doesn't try to add it again


async def test_opted_in_integration_is_reloaded(
    tmp_path: Path, targets: Targets, integration_repo: Path
) -> None:
    _opt_in(integration_repo)
    hass = FakeHass()
    store = _store(tmp_path, targets, hass)
    repo = await store.add(integration_repo.as_uri())
    assert repo.hot_reload is True  # on unless switched off
    result = await store.install(repo.id)
    assert hass.reloads == ["demo"] and result.reloaded and result.reload_note is None


async def test_not_reloaded_without_opt_in_or_when_switched_off(
    tmp_path: Path, targets: Targets, integration_repo: Path
) -> None:
    hass = FakeHass()
    store = _store(tmp_path, targets, hass)
    repo = await store.add(integration_repo.as_uri())
    assert not (await store.install(repo.id)).reloaded and hass.reloads == []  # no psm.json

    _opt_in(integration_repo, "true")  # a string isn't an opt-in
    assert not (await store.install(repo.id)).reloaded and hass.reloads == []

    _opt_in(integration_repo)
    store.update_settings(repo.id, hot_reload=False)
    assert store.get(repo.id).hot_reload is False
    assert not (await store.install(repo.id)).reloaded and hass.reloads == []


async def test_missing_helper_and_failed_reload(
    tmp_path: Path, targets: Targets, integration_repo: Path
) -> None:
    _opt_in(integration_repo)
    hass = FakeHass(reply=HomeAssistantError("Unknown command.", code="unknown_command"))
    store = _store(tmp_path, targets, hass)
    repo = await store.add(integration_repo.as_uri())
    result = await store.install(repo.id)
    assert not result.reloaded and result.reload_note is None  # plain "restart to load it"

    hass.reply = HomeAssistantError("Demo refused to unload", code="restart_required")
    result = await store.install(repo.id)
    assert not result.reloaded and "refused to unload" in result.reload_note
    assert store.get(repo.id).installed  # the files are in place either way


async def test_helper_install_and_status(tmp_path: Path, targets: Targets) -> None:
    hass = FakeHass()
    helper = Helper(hass, targets)
    assert (await helper.status())["state"] == "not_installed"

    helper.install_files()
    installed = targets.ha_config_dir / "custom_components" / "psm_reloader"
    assert (installed / "manifest.json").read_bytes() == (BUNDLED / "manifest.json").read_bytes()
    assert not (installed / "__pycache__").exists()
    status = await helper.status()  # not running yet: it tried to create the entry, still waiting
    assert status["state"] == "restart_needed" and hass.entries == ["psm_reloader"]

    hass.info = {"version": helper.bundled_version, "active": True}
    assert (await helper.status())["state"] == "active"

    helper.install_files()  # reinstalling over an existing copy is fine
    hass.info = {"version": "0.0.1", "active": True}
    assert (await helper.status())["state"] == "restart_needed"  # new files, old code running


@pytest.mark.parametrize("version", ["0.0.1"])
async def test_outdated_helper(tmp_path: Path, targets: Targets, version: str) -> None:
    hass = FakeHass(info={"version": version, "active": True})
    helper = Helper(hass, targets)
    helper.install_files()
    manifest = targets.ha_config_dir / "custom_components" / "psm_reloader" / "manifest.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    data["version"] = version  # an older copy left from a previous add-on version
    manifest.write_text(json.dumps(data), encoding="utf-8")
    assert (await helper.status())["state"] == "outdated"


def _commit(repo: Path, path: str, text: str) -> None:
    (repo / path).parent.mkdir(parents=True, exist_ok=True)
    (repo / path).write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", path)


async def test_an_update_of_something_else_needs_nothing(
    tmp_path: Path, targets: Targets, integration_repo: Path
) -> None:
    """A repository can have more in it than what is installed here."""
    _opt_in(integration_repo)
    _commit(integration_repo, "server/run.sh", "one")
    hass = FakeHass()
    store = _store(tmp_path, targets, hass)
    repo = await store.add(integration_repo.as_uri(), ref_kind="branch")
    store.update_settings(repo.id, isolated=False)
    assert not (await store.install(repo.id)).unchanged, "nothing was there"
    assert not store.get(repo.id).changes_nothing, "nor is there an update"
    init = targets.ha_config_dir / "custom_components/demo/__init__.py"
    hass.reloads.clear()

    _commit(integration_repo, "server/run.sh", "two")
    now = await store.refresh(repo.id)
    assert now.update_available and now.changes_nothing and now.as_dict()["changes_nothing"]
    was = init.stat().st_mtime_ns
    result = await store.install(repo.id)
    assert result.unchanged and hass.reloads == [] and init.stat().st_mtime_ns == was
    now = store.get(repo.id)
    assert not now.update_available and now.installed_ref == now.available_ref

    # One that does change it, along with something else.
    _commit(integration_repo, "server/run.sh", "three")
    assert (await store.refresh(repo.id)).changes_nothing
    _commit(integration_repo, "custom_components/demo/__init__.py", "VERSION = '2.0.0'")
    now = await store.refresh(repo.id)
    assert now.update_available and not now.changes_nothing
    assert not (await store.install(repo.id)).unchanged and hass.reloads == ["demo"]
    assert "2.0.0" in init.read_text()

    # Not if it is no longer as it was installed.
    _commit(integration_repo, "server/run.sh", "four")
    init.write_text("VERSION = 'mine'")
    assert not (await store.install(repo.id)).unchanged and "2.0.0" in init.read_text()
    _commit(integration_repo, "server/run.sh", "five")
    init.unlink()
    assert not (await store.install(repo.id)).unchanged and init.is_file()
