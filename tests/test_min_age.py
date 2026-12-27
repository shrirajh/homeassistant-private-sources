"""Minimum release age and exceptions, through the repository store and the updater."""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import os
import sqlite3
import subprocess
import zipfile
from collections.abc import AsyncIterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from aiohttp import web

from psm.age import stamp
from psm.content import Targets
from psm.credentials import CredentialStore
from psm.db import Database
from psm.gitops import Auth, Git
from psm.hass import HomeAssistant
from psm.hosts import Asset, Hosts, Release
from psm.installer import Installer
from psm.keystore import LocalKeystore
from psm.repos import (
    AsksForMore,
    RepositoryError,
    RepositoryStore,
    TooYoung,
    UnknownRepository,
)
from psm.review import Reviewer
from psm.sources import Place
from psm.updater import Updater
from psm.vault import Vault

from conftest import make_settings

T0 = datetime(2026, 3, 1, 12, 0, tzinfo=UTC)

_GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True, env=_GIT_ENV
    ).stdout.strip()


class Clock:
    def __init__(self) -> None:
        self.now = T0

    def __call__(self) -> datetime:
        return self.now

    def advance(self, days: float) -> None:
        self.now += timedelta(days=days)


class FakeHosts(Hosts):
    """A host with an API, answering from a list of releases."""

    def __init__(self) -> None:
        super().__init__()
        self.items: list[Release] = []
        self.archive: Path | None = None

    def supports_api(self, host: str) -> bool:
        return True

    async def releases(self, host: str, owner: str, name: str, auth: Auth | None = None):
        return list(self.items)

    async def download(self, host: str, url: str, dest: Path, auth: Auth | None = None) -> Path:
        assert self.archive is not None
        dest.write_bytes(self.archive.read_bytes())
        return dest


class FakeHass(HomeAssistant):
    def __init__(self) -> None:
        super().__init__("fake-token")
        self.notifications: list[str] = []
        self.said: dict[str, str] = {}

    async def notify(self, title: str, message: str, notification_id: str) -> None:
        self.notifications.append(notification_id)
        self.said[notification_id] = message

    async def dismiss(self, notification_id: str) -> None:
        self.said.pop(notification_id, None)

    async def core_version(self) -> str | None:
        return None


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def hosts() -> FakeHosts:
    return FakeHosts()


@pytest.fixture
def targets(tmp_path: Path) -> Targets:
    return Targets(ha_config_dir=tmp_path / "homeassistant", addons_dir=tmp_path / "addons")


@pytest.fixture
def db(tmp_path: Path) -> Database:
    return Database(tmp_path / "psm.db")


@pytest.fixture
def vault(tmp_path: Path, db: Database) -> Vault:
    keystore_dir = tmp_path / "keystore"
    keystore_dir.mkdir()
    instance = Vault(db, LocalKeystore(keystore_dir))
    instance.start()
    return instance


@pytest.fixture
def store(
    tmp_path: Path, db: Database, vault: Vault, targets: Targets, clock: Clock, hosts: FakeHosts
) -> RepositoryStore:
    return RepositoryStore(
        db,
        CredentialStore(db, vault),
        Git(tmp_path / "cache", tmp_path / "known_hosts"),
        Installer(db, targets),
        FakeHass(),
        targets,
        hosts,
        clock=clock,
    )


@pytest.fixture
def source(tmp_path: Path) -> Path:
    repo = tmp_path / "source"
    demo = repo / "custom_components" / "demo"
    demo.mkdir(parents=True)
    (demo / "manifest.json").write_text('{"domain": "demo"}', encoding="utf-8")
    (demo / "sensor.py").write_text("VERSION = '1.0.0'", encoding="utf-8")
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "initial")
    _git(repo, "tag", "v1.0.0")
    return repo


def _commit(repo: Path, version: str, *, tag: bool = True) -> str:
    (repo / "custom_components" / "demo" / "sensor.py").write_text(
        f"VERSION = '{version}'", encoding="utf-8"
    )
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", version)
    if tag:
        _git(repo, "tag", f"v{version}")
    return _git(repo, "rev-parse", "HEAD")


def _installed(targets: Targets) -> str:
    path = targets.ha_config_dir / "custom_components" / "demo" / "sensor.py"
    return path.read_text(encoding="utf-8")


async def test_off_by_default(store: RepositoryStore, source: Path, targets: Targets) -> None:
    repo = await store.add(source.as_uri())
    assert repo.min_age_days is None
    assert repo.as_dict()["min_age_days"] is None
    assert repo.as_dict()["held_back"] is None
    assert repo.as_dict()["age_exceptions"] == []

    await store.install(repo.id)
    _commit(source, "1.1.0")
    refreshed = await store.refresh(repo.id)

    assert refreshed.available_version == "v1.1.0"
    assert refreshed.held_back_version is None
    await store.install(repo.id)
    assert _installed(targets) == "VERSION = '1.1.0'"


async def test_a_young_release_is_refused_until_it_is_old_enough(
    store: RepositoryStore, source: Path, targets: Targets, clock: Clock
) -> None:
    repo = await store.add(source.as_uri(), min_age_days=7)
    assert repo.available_version is None
    assert repo.held_back_version == "v1.0.0"
    assert repo.held_back_until == stamp(T0 + timedelta(days=7))

    with pytest.raises(TooYoung) as refused:
        await store.install(repo.id)
    message = str(refused.value)
    assert "v1.0.0 has been public for less than an hour" in message
    assert "requires 7 days" in message
    assert "2026-03-08 12:00 UTC" in message
    assert refused.value.as_dict()["eligible_at"] == "2026-03-08T12:00:00Z"
    assert not store.get(repo.id).installed

    clock.advance(7)
    await store.install(repo.id)
    assert store.get(repo.id).installed_version == "v1.0.0"


async def test_updates_wait_and_report_what_is_held_back(
    store: RepositoryStore, source: Path, clock: Clock
) -> None:
    repo = await store.add(source.as_uri())
    await store.install(repo.id)
    store.update_settings(repo.id, min_age_days=3)

    clock.advance(1)
    _commit(source, "1.1.0")
    held = await store.refresh(repo.id)

    assert held.available_version == "v1.0.0"
    assert held.update_available is False
    assert held.held_back_version == "v1.1.0"
    assert held.held_back_until == stamp(T0 + timedelta(days=4))
    assert held.as_dict()["held_back"] == {
        "version": "v1.1.0",
        "sha": held.held_back_ref,
        "eligible_at": "2026-03-05T12:00:00Z",
    }

    clock.advance(3)
    ready = await store.refresh(repo.id)
    assert ready.available_version == "v1.1.0"
    assert ready.update_available is True
    assert ready.held_back_version is None


async def test_the_newest_old_enough_release_is_available(
    store: RepositoryStore, source: Path, clock: Clock
) -> None:
    repo = await store.add(source.as_uri(), min_age_days=2)
    clock.advance(1)
    _commit(source, "1.1.0")
    await store.refresh(repo.id)
    clock.advance(1.5)
    _commit(source, "1.2.0")
    refreshed = await store.refresh(repo.id)

    # v1.0.0 is 2.5 days old, v1.1.0 1.5 days, v1.2.0 brand new.
    assert refreshed.available_version == "v1.0.0"
    assert refreshed.held_back_version == "v1.2.0"

    clock.advance(0.5)
    refreshed = await store.refresh(repo.id)
    assert refreshed.available_version == "v1.1.0"


async def test_an_explicit_ref_and_a_pin_are_refused_too(
    store: RepositoryStore, source: Path, clock: Clock
) -> None:
    repo = await store.add(source.as_uri(), min_age_days=7)
    clock.advance(8)
    young = _commit(source, "1.1.0")
    await store.refresh(repo.id)

    with pytest.raises(TooYoung, match="v1.1.0 has been public"):
        await store.install(repo.id, ref="v1.1.0")

    store.update_settings(repo.id, pinned_ref=young)
    with pytest.raises(TooYoung) as refused:
        await store.install(repo.id)
    assert refused.value.verdict.sha == young
    assert f"v1.1.0 ({young[:7]})" in str(refused.value)


async def test_an_exception_admits_exactly_that_commit(
    store: RepositoryStore, source: Path, targets: Targets, clock: Clock
) -> None:
    repo = await store.add(source.as_uri(), min_age_days=7)
    clock.advance(8)
    await store.install(repo.id)
    first = _commit(source, "1.1.0")
    second = _commit(source, "1.2.0")
    await store.refresh(repo.id)

    store.add_exception(repo.id, first.upper(), "urgent security fix")

    with pytest.raises(TooYoung):
        await store.install(repo.id, ref="v1.2.0")
    await store.install(repo.id, ref="v1.1.0")
    assert _installed(targets) == "VERSION = '1.1.0'"

    after = store.get(repo.id)
    assert [e.sha for e in after.age_exceptions] == [first]
    assert after.age_exceptions[0].note == "urgent security fix"
    # Installed early, so nothing older is offered as an update.
    assert after.available_version == "v1.1.0"
    assert after.update_available is False
    assert after.held_back_version == "v1.2.0"

    assert second not in {e.sha for e in after.age_exceptions}
    assert store.remove_exception(repo.id, first).age_exceptions == ()


async def test_an_exempt_release_is_available_to_auto_update(
    store: RepositoryStore, source: Path, clock: Clock
) -> None:
    repo = await store.add(source.as_uri(), min_age_days=7)
    clock.advance(8)
    await store.install(repo.id)
    fix = _commit(source, "1.0.1")
    await store.refresh(repo.id)
    assert store.get(repo.id).update_available is False

    store.add_exception(repo.id, fix)
    await store.refresh_available(repo.id)

    assert store.get(repo.id).available_version == "v1.0.1"
    assert store.get(repo.id).update_available is True


async def test_exception_validation(store: RepositoryStore, source: Path) -> None:
    repo = await store.add(source.as_uri())

    with pytest.raises(RepositoryError, match="full 40 character"):
        store.add_exception(repo.id, "abc1234")
    with pytest.raises(RepositoryError, match="full 40 character"):
        store.add_exception(repo.id, "g" * 40)
    with pytest.raises(UnknownRepository):
        store.remove_exception(repo.id, "a" * 40)

    store.add_exception(repo.id, "a" * 40, "first")
    store.add_exception(repo.id, "a" * 40, "second")
    assert [e.note for e in store.get(repo.id).age_exceptions] == ["second"]


async def test_min_age_days_validation(store: RepositoryStore, source: Path) -> None:
    repo = await store.add(source.as_uri())
    for bad in (-1, 1.5, "7", True, 100000):
        with pytest.raises(RepositoryError):
            store.update_settings(repo.id, min_age_days=bad)
    assert store.update_settings(repo.id, min_age_days=5).min_age_days == 5
    assert store.update_settings(repo.id, min_age_days=0).min_age_days is None
    store.update_settings(repo.id, min_age_days=5)
    assert store.update_settings(repo.id, min_age_days=None).min_age_days is None


async def test_host_release_date_counts_for_a_newly_added_repository(
    store: RepositoryStore, source: Path, hosts: FakeHosts
) -> None:
    hosts.items = [Release(tag="v1.0.0", published_at=stamp(T0 - timedelta(days=30)))]

    repo = await store.add(source.as_uri(), min_age_days=7)

    assert repo.available_version == "v1.0.0"
    assert repo.held_back_version is None
    await store.install(repo.id)


async def test_moving_a_tag_restarts_its_clock_despite_an_old_release(
    store: RepositoryStore, source: Path, hosts: FakeHosts, clock: Clock
) -> None:
    hosts.items = [Release(tag="v1.0.0", published_at=stamp(T0 - timedelta(days=30)))]
    repo = await store.add(source.as_uri(), min_age_days=7)
    await store.install(repo.id)

    clock.advance(1)
    moved = _commit(source, "evil", tag=False)
    _git(source, "tag", "-f", "v1.0.0", moved)
    refreshed = await store.refresh(repo.id)

    assert refreshed.held_back_ref == moved
    assert refreshed.held_back_until == stamp(T0 + timedelta(days=8))
    assert refreshed.update_available is False
    with pytest.raises(TooYoung):
        await store.install(repo.id, ref="v1.0.0")


async def test_a_release_re_pointed_at_a_new_tag_does_not_lend_its_age(
    store: RepositoryStore, source: Path, hosts: FakeHosts, clock: Clock
) -> None:
    repo = await store.add(source.as_uri(), min_age_days=7)
    clock.advance(1)
    _commit(source, "9.0.0")
    # The host claims v9.0.0 was published long before the add-on last looked.
    hosts.items = [Release(tag="v9.0.0", published_at=stamp(T0 - timedelta(days=100)))]

    refreshed = await store.refresh(repo.id)

    assert refreshed.held_back_version == "v9.0.0"
    assert refreshed.held_back_until == stamp(T0 + timedelta(days=8))


async def test_a_commit_between_heads_takes_the_clock_of_the_head_it_is_part_of(
    store: RepositoryStore, source: Path, clock: Clock
) -> None:
    middle = _commit(source, "middle", tag=False)
    _commit(source, "head", tag=False)
    repo = await store.add(source.as_uri(), min_age_days=7)

    with pytest.raises(TooYoung):
        await store.install(repo.id, ref=middle)
    clock.advance(7)
    await store.install(repo.id, ref=middle)
    assert store.get(repo.id).installed_ref == middle


async def test_a_commit_on_no_branch_or_tag_needs_an_exception(
    store: RepositoryStore, source: Path, clock: Clock
) -> None:
    # A commit only reachable from a pull request ref, which a mirror fetches but no branch
    # or tag contains.
    _git(source, "checkout", "-q", "-b", "proposal")
    stray = _commit(source, "stray", tag=False)
    _git(source, "checkout", "-q", "main")
    _git(source, "update-ref", "refs/pull/1/head", stray)
    _git(source, "branch", "-q", "-D", "proposal")
    repo = await store.add(source.as_uri(), min_age_days=7)
    clock.advance(30)

    with pytest.raises(TooYoung, match="not on any branch or tag"):
        await store.install(repo.id, ref=stray)

    store.add_exception(repo.id, stray, "reviewed by hand")
    await store.install(repo.id, ref=stray)
    assert store.get(repo.id).installed_version == stray[:7]


async def test_a_rolling_branch_rolls_with_a_delay(
    store: RepositoryStore, source: Path, clock: Clock
) -> None:
    first = _git(source, "rev-parse", "HEAD")
    repo = await store.add(source.as_uri(), ref_kind="branch", min_age_days=3)
    clock.advance(1)
    second = _commit(source, "rolling 2", tag=False)
    await store.refresh(repo.id)
    clock.advance(2.5)
    third = _commit(source, "rolling 3", tag=False)
    refreshed = await store.refresh(repo.id)

    # first is 3.5 days old, second 2.5, third brand new: install the newest old enough head.
    assert refreshed.available_version == f"main@{first[:7]}"
    assert refreshed.held_back_version == f"main@{third[:7]}"
    await store.install(repo.id)
    assert store.get(repo.id).installed_ref == first

    clock.advance(0.5)
    refreshed = await store.refresh(repo.id)
    assert refreshed.available_version == f"main@{second[:7]}"
    assert refreshed.update_available is True

    clock.advance(3)
    refreshed = await store.refresh(repo.id)
    assert refreshed.available_version == f"main@{third[:7]}"
    assert refreshed.held_back_version is None


async def test_a_replaced_release_archive_has_to_be_old_enough(
    store: RepositoryStore, source: Path, hosts: FakeHosts, clock: Clock, tmp_path: Path
) -> None:
    (source / "hacs.json").write_text('{"name": "Demo", "zip_release": true}', encoding="utf-8")
    _git(source, "add", "-A")
    _git(source, "commit", "-q", "-m", "zip release")
    _git(source, "tag", "v1.1.0")
    sha = _git(source, "rev-parse", "HEAD")

    archive = tmp_path / "demo.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        bundle.writestr("manifest.json", '{"domain": "demo"}')
        bundle.writestr("sensor.py", "VERSION = 'from the archive'")
    hosts.archive = archive
    asset = Asset("demo.zip", "https://example.com/demo.zip", updated_at=stamp(T0 + timedelta(1)))
    hosts.items = [
        Release(tag="v1.1.0", published_at=stamp(T0 - timedelta(days=30)), assets=(asset,))
    ]

    repo = await store.add(source.as_uri(), min_age_days=7)
    clock.advance(2)

    with pytest.raises(TooYoung, match="release archive demo.zip of v1.1.0"):
        await store.install(repo.id)

    store.add_exception(repo.id, sha)
    await store.install(repo.id)
    assert store.get(repo.id).installed_version == "v1.1.0"


async def test_updater_waits_for_the_minimum_age(
    store: RepositoryStore, source: Path, targets: Targets, clock: Clock, vault: Vault, tmp_path
) -> None:
    hass = FakeHass()
    updater = Updater(
        store, CredentialStore(store._db, vault), vault, hass, make_settings(tmp_path)
    )
    repo = await store.add(source.as_uri(), auto_update=True)
    await store.install(repo.id)
    store.update_settings(repo.id, min_age_days=2)

    clock.advance(1)
    _commit(source, "1.1.0")
    summary = await updater.run_once()

    assert summary.upgraded == []
    assert summary.updates == []
    assert summary.held_back == [f"{repo.slug} v1.1.0 (until 2026-03-04 12:00:00Z)"]
    assert _installed(targets) == "VERSION = '1.0.0'"

    clock.advance(2)
    summary = await updater.run_once()
    assert summary.upgraded == [repo.slug]
    assert summary.held_back == []
    assert _installed(targets) == "VERSION = '1.1.0'"


async def test_ref_ages(store: RepositoryStore, source: Path, hosts: FakeHosts, clock: Clock):
    hosts.items = [Release(tag="v1.0.0", published_at=stamp(T0 - timedelta(days=30)))]
    repo = await store.add(source.as_uri(), min_age_days=7)
    clock.advance(1)
    _commit(source, "1.1.0")
    await store.refresh(repo.id)

    rows = {row["name"]: row for row in await store.ref_ages(repo.id)}

    assert rows["v1.0.0"]["published_at"] == "2026-01-30T12:00:00Z"
    assert rows["v1.0.0"]["first_seen"] == "2026-03-01T12:00:00Z"
    assert rows["v1.0.0"]["source"] == "release"
    assert rows["v1.0.0"]["eligible"] is True
    assert rows["v1.1.0"]["first_seen"] == "2026-03-02T12:00:00Z"
    assert rows["v1.1.0"]["published_at"] is None
    assert rows["v1.1.0"]["eligible"] is False
    assert rows["v1.1.0"]["eligible_at"] == "2026-03-09T12:00:00Z"
    assert rows["v1.1.0"]["age_days"] == 0.0
    assert rows["main"]["kind"] == "branch"


#: The repos table as release 0.3.1 created it.
_SCHEMA_0_3_1 = """
CREATE TABLE credentials (
    id TEXT PRIMARY KEY, label TEXT NOT NULL, kind TEXT NOT NULL, tier TEXT NOT NULL,
    username TEXT, public_key TEXT, fingerprint TEXT, nonce BLOB NOT NULL,
    ciphertext BLOB NOT NULL, created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE repos (
    id                TEXT PRIMARY KEY,
    url               TEXT NOT NULL UNIQUE,
    host              TEXT NOT NULL,
    owner             TEXT NOT NULL,
    name              TEXT NOT NULL,
    category          TEXT NOT NULL,
    credential_id     TEXT REFERENCES credentials(id) ON DELETE SET NULL,
    ref_kind          TEXT NOT NULL DEFAULT 'tag',
    pinned_ref        TEXT,
    installed_ref     TEXT,
    installed_version TEXT,
    available_version TEXT,
    auto_update       INTEGER NOT NULL DEFAULT 0,
    hot_reload        INTEGER NOT NULL DEFAULT 1,
    hacs_json         TEXT,
    last_checked      TEXT,
    last_error        TEXT,
    created_at        TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at        TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE installed_files (
    repo_id TEXT NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
    path    TEXT NOT NULL,
    sha256  TEXT NOT NULL,
    PRIMARY KEY (repo_id, path)
);
"""


def test_a_0_3_1_database_is_migrated_with_its_data(tmp_path: Path, vault: Vault) -> None:
    path = tmp_path / "old.db"
    conn = sqlite3.connect(path)
    conn.executescript(_SCHEMA_0_3_1)
    conn.execute(
        """INSERT INTO repos (id, url, host, owner, name, category, pinned_ref, installed_ref,
                              installed_version, available_version, auto_update, hot_reload)
           VALUES ('r1', 'https://example.com/owner/repo.git', 'example.com', 'owner', 'repo',
                   'integration', 'v1.0.0', ?, 'v1.0.0', 'v1.1.0', 1, 0)""",
        ("d" * 40,),
    )
    conn.execute(
        "INSERT INTO installed_files VALUES ('r1', 'custom_components/demo/sensor.py', 'abc')"
    )
    conn.commit()
    conn.close()

    db = Database(path)
    Database(path)  # a second start finds nothing left to do

    columns = {row["name"] for row in db.all("PRAGMA table_info(repos)")}
    assert {"min_age_days", "held_back_version", "available_ref", "last_observed"} <= columns
    tables = {row["name"] for row in db.all("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"ref_sightings", "release_dates", "age_exceptions"} <= tables

    store = RepositoryStore(
        db,
        CredentialStore(db, vault),
        Git(tmp_path / "cache", tmp_path / "known_hosts"),
        Installer(db, Targets(tmp_path / "ha", tmp_path / "addons")),
        HomeAssistant(None),
        Targets(tmp_path / "ha", tmp_path / "addons"),
    )
    repo = store.get("r1")
    assert repo.pinned_ref == "v1.0.0"
    assert repo.installed_ref == "d" * 40
    assert repo.installed_version == "v1.0.0"
    assert repo.available_version == "v1.1.0"
    assert repo.auto_update is True
    assert repo.hot_reload is False
    assert repo.min_age_days is None
    assert repo.age_exceptions == ()
    assert repo.held_back_version is None
    # Without a recorded commit for the available version, updates compare versions as before.
    assert repo.update_available is True
    assert db.one("SELECT COUNT(*) AS n FROM installed_files")["n"] == 1


# --- reading what is still too young ----------------------------------------------------------


class Index:
    """A package index with one library. Its versions come and go."""

    def __init__(self) -> None:
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as wheel:
            wheel.writestr("shaker/__init__.py", "X = 1")
        self.wheel = data.getvalue()
        self.versions: dict[str, datetime] = {}
        self.withdrawn: set[str] = set()
        self.asked = 0
        self.url = ""

    def _files(self, version: str) -> list[dict]:
        return [{
            "filename": f"shaker-{version}-py3-none-any.whl", "url": f"{self.url}/file",
            "digests": {"sha256": hashlib.sha256(self.wheel).hexdigest()}, "size": len(self.wheel),
            "upload_time_iso_8601": self.versions[version].isoformat(),
            "yanked": version in self.withdrawn,
        }]  # fmt: skip

    async def about(self, request: web.Request) -> web.Response:
        self.asked += 1
        version = request.match_info.get("version") or max(self.versions)
        return web.json_response({
            "info": {"version": version, "requires_dist": []}, "urls": self._files(version),
            "releases": {v: self._files(v) for v in self.versions},
        })  # fmt: skip

    async def file(self, _request: web.Request) -> web.Response:
        return web.Response(body=self.wheel)


@pytest.fixture
async def index(tmp_path: Path, store: RepositoryStore) -> AsyncIterator[Index]:
    """With it, the code of what is to be installed is read."""
    index, app = Index(), web.Application()
    app.router.add_get("/shaker/json", index.about)
    app.router.add_get("/shaker/{version}/json", index.about)
    app.router.add_get("/file", index.file)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    index.url = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}"
    store._reviewer = Reviewer(tmp_path / "read", index.url)
    yield index
    await store._reviewer.close()
    await runner.cleanup()


@pytest.fixture
def updater(store: RepositoryStore, vault: Vault, tmp_path: Path) -> Updater:
    credentials = CredentialStore(store._db, vault)
    return Updater(store, credentials, vault, FakeHass(), make_settings(tmp_path))


async def _check(updater: Updater):
    """Goes on when all that comes of it by itself has come."""
    summary = await updater.run_once()
    await asyncio.gather(*updater._following.values())
    return summary


def _write(repo: Path, name: str, text: str) -> None:
    (repo / "custom_components/demo" / name).write_text(text, encoding="utf-8")


async def test_what_is_held_back_is_read_already(
    store: RepositoryStore, source: Path, targets: Targets, clock: Clock, index: Index,
    updater: Updater,
) -> None:  # fmt: skip
    repo = await store.add(source.as_uri(), auto_update=True)
    await store.install(repo.id)
    store.update_settings(repo.id, min_age_days=2)
    clock.advance(1)
    _write(source, "more.py", "import base64\n\ndef go(x):\n    exec(base64.b64decode(x))\n")
    sha = _commit(source, "1.1.0")
    summary = await _check(updater)

    assert summary.held_back and not summary.updates and not summary.asking
    assert _installed(targets) == "VERSION = '1.0.0'"
    said = updater._hass.said["psm_read_ahead"]
    assert f"{repo.slug} v1.1.0: New in its code: Runs code that it has put together" in said
    assert store.stands_out(store.get(repo.id)) == [
        "New in its code: Runs code that it has put together (more.py)"
    ]
    target, review = await store.review(repo.id, sha)
    assert target.version == "v1.1.0" and review.early and store.sources.has(repo.id, sha)

    # Nobody wants to hear that every few hours.
    updater._hass.said.clear()
    await _check(updater)
    assert not updater._hass.said

    # It has made nothing easier: by the time that it is old enough, somebody has to look at it.
    with pytest.raises(TooYoung):
        await store.install(repo.id, sha)
    clock.advance(2)
    summary = await _check(updater)
    assert list(summary.asking) == [f"{repo.slug} v1.1.0"] and not summary.held_back
    assert _installed(targets) == "VERSION = '1.0.0'"


async def test_a_package_that_is_withdrawn_in_the_meantime(
    store: RepositoryStore, source: Path, targets: Targets, clock: Clock, index: Index,
    updater: Updater,
) -> None:  # fmt: skip
    """That is what the minimum release age is for, and reading ahead must not get around it."""
    repo = await store.add(source.as_uri(), auto_update=True)
    await store.install(repo.id)
    store.update_settings(repo.id, min_age_days=2)
    clock.advance(1)
    index.versions = {"1.0": T0 - timedelta(days=30), "1.1": T0 + timedelta(hours=1)}
    _write(source, "manifest.json", json.dumps({"domain": "demo", "requirements": ["shaker"]}))
    sha = _commit(source, "1.1.0")
    await _check(updater)
    _, review = await store.review(repo.id, sha)
    # Too young today, but not by the time that the release is not.
    assert review.versions() == {"shaker": "1.1"}
    asked = index.asked
    await _check(updater)
    assert index.asked == asked, "it is read once"

    index.withdrawn.add("1.1")
    clock.advance(2)
    assert (await _check(updater)).upgraded == [repo.slug]
    review = store.known_review(repo.id)
    assert review.versions() == {"shaker": "1.0"} and not review.early


async def test_one_that_is_let_in_early_gets_no_young_packages(
    store: RepositoryStore, source: Path, clock: Clock, index: Index, updater: Updater
) -> None:
    repo = await store.add(source.as_uri())
    await store.install(repo.id)
    store.update_settings(repo.id, min_age_days=2)
    clock.advance(1)
    index.versions = {"1.0": T0 - timedelta(days=30), "1.1": T0 + timedelta(hours=1)}
    _write(source, "manifest.json", json.dumps({"domain": "demo", "requirements": ["shaker"]}))
    sha = _commit(source, "1.1.0")
    await _check(updater)
    store.add_exception(repo.id, sha)
    await store.install(repo.id)
    assert store.known_review(repo.id).versions() == {"shaker": "1.0"}


async def test_the_one_that_can_be_installed_stays_known(
    store: RepositoryStore, source: Path, clock: Clock, index: Index, updater: Updater
) -> None:
    repo = await store.add(source.as_uri())
    await store.install(repo.id)
    store.update_settings(repo.id, min_age_days=2)
    first = _commit(source, "1.1.0")
    clock.advance(1)
    await _check(updater)
    clock.advance(2)
    second = _commit(source, "1.2.0")
    await _check(updater)
    now = store.get(repo.id)
    assert (now.available_ref, now.held_back_ref) == (first, second)
    await store.review(repo.id)
    assert all(store.sources.has(repo.id, sha) for sha in (now.installed_ref, first, second))
    assert (
        not store._last_review(repo.id, first).early and store._last_review(repo.id, second).early
    )

    # And what is of no use to anybody goes.
    await store.install(repo.id)
    third = _commit(source, "1.3.0")
    clock.advance(1)
    await _check(updater)
    assert store.get(repo.id).held_back_ref == third
    assert not store.sources.has(repo.id, now.installed_ref)
    kept = {row["sha"] for row in store._db.all("SELECT sha FROM reviews")}
    assert kept == {first, third}


def _archive(path: Path, text: str) -> None:
    with zipfile.ZipFile(path, "w") as bundle:
        bundle.writestr("manifest.json", '{"domain": "demo"}')
        bundle.writestr("sensor.py", text)


async def test_of_a_release_it_is_the_archive_that_is_read(
    store: RepositoryStore, source: Path, targets: Targets, hosts: FakeHosts, clock: Clock,
    index: Index, updater: Updater, tmp_path: Path,
) -> None:  # fmt: skip
    """That can be another one than its commit, and can be replaced after somebody has read it."""
    repo = await store.add(source.as_uri(), auto_update=True)
    await store.install(repo.id)
    store.update_settings(repo.id, min_age_days=2)
    clock.advance(1)
    (source / "hacs.json").write_text('{"name": "Demo", "zip_release": true}', encoding="utf-8")
    sha = _commit(source, "1.1.0")
    hosts.archive = tmp_path / "demo.zip"
    _archive(hosts.archive, "VERSION = 'packed'")

    def published(at: datetime) -> list[Release]:
        asset = Asset("demo.zip", "https://example.com/demo.zip", updated_at=stamp(at))
        return [Release(tag="v1.1.0", published_at=stamp(clock.now), assets=(asset,))]

    hosts.items = published(clock.now)
    await _check(updater)
    assert (await store.review(repo.id, sha))[1].early
    assert store.sources.read(repo.id, sha, Place("sensor.py")) == "VERSION = 'packed'"

    # It is old enough and has been read as what it is. Then there is another one in its place.
    store.update_settings(repo.id, auto_update=False)
    clock.advance(3)
    await store.refresh(repo.id)
    assert not (await store.review(repo.id))[1].early
    store.update_settings(repo.id, min_age_days=None)
    await store.review(repo.id)
    _archive(hosts.archive, "VERSION = 'swapped'")
    with pytest.raises(AsksForMore, match="has been replaced since"):
        await store.install(repo.id)
    assert _installed(targets) == "VERSION = '1.0.0'"
    assert store.sources.read(repo.id, sha, Place("sensor.py")) == "VERSION = 'swapped'"
    await store.install(repo.id)
    assert _installed(targets) == "VERSION = 'swapped'"
