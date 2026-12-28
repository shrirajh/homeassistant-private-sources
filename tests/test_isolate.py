"""Integrations that are installed to run in processes of their own: files, switch and record."""

from __future__ import annotations

import asyncio
import copy
import json
import os
import sqlite3
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import pytest
import yaml

from psm.access import check_access
from psm.content import Category, Targets
from psm.credentials import CredentialStore
from psm.db import Database
from psm.gitops import Git
from psm.hass import HomeAssistant, HomeAssistantError
from psm.helper import Helper
from psm.installer import Installer
from psm.isolate import write_stand_in
from psm.keystore import LocalKeystore
from psm.reading import Reading
from psm.repos import AsksForMore, RepositoryError, RepositoryStore, TooYoung
from psm.review import Package, Review, Reviewer
from psm.sources import Sources
from psm.vault import Vault

_GIT_ENV = {
    **os.environ,
    **{f"GIT_{who}_{what}": value for who in ("AUTHOR", "COMMITTER")
       for what, value in (("NAME", "Test"), ("EMAIL", "test@example.invalid"))},
}  # fmt: skip


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, env=_GIT_ENV)


class FakeHass(HomeAssistant):
    def __init__(self, running: str | None = "1.4.0") -> None:
        super().__init__("token")
        self.running, self.reloads, self.stopped = running, [], []
        self.refuses: str | None = None
        self.stays: list[str] = []
        self.code = "restart_required"

    async def helper_info(self) -> dict | None:
        return {"version": self.running, "active": True} if self.running else None

    async def reload_integration(self, domain: str) -> dict[str, Any]:
        self.reloads.append(domain)
        if self.refuses:
            raise HomeAssistantError(self.refuses, code=self.code)
        return {"domain": domain, "stays": self.stays}

    async def stop_integration(self, domain: str) -> None:
        self.stopped.append(domain)


@pytest.fixture
def targets(tmp_path: Path) -> Targets:
    return Targets(ha_config_dir=tmp_path / "homeassistant", addons_dir=tmp_path / "addons")


@pytest.fixture
def source(tmp_path: Path) -> Path:
    repo = tmp_path / "source"
    demo = repo / "custom_components" / "demo"
    (demo / "translations").mkdir(parents=True)
    (demo / "deep").mkdir()
    (demo / "manifest.json").write_text(
        '{"domain": "demo", "version": "1", "dependencies": ["http"], "requirements": ["x==1"]}',
        encoding="utf-8",
    )
    (demo / "__init__.py").write_text("VERSION = '1.0.0'", encoding="utf-8")
    (demo / "deep" / "part.py").write_text("SECRET_SAUCE = 1", encoding="utf-8")
    (demo / "translations" / "en.json").write_text("{}", encoding="utf-8")
    (repo / "hacs.json").write_text('{"persistent_directory": "keep"}', encoding="utf-8")
    _git(repo, "init", "-q", "-b", "main")
    release(repo, "v1.0.0")
    return repo


def release(repo: Path, tag: str) -> None:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "--allow-empty", "-m", tag)
    _git(repo, "tag", tag)


@pytest.fixture
def hass() -> FakeHass:
    return FakeHass()


@pytest.fixture
def store(tmp_path: Path, targets: Targets, hass: FakeHass) -> RepositoryStore:
    (tmp_path / "keystore").mkdir()
    db = Database(tmp_path / "psm.db")
    vault = Vault(db, LocalKeystore(tmp_path / "keystore"))
    vault.start()
    helper = Helper(hass, targets)
    helper.install_files()
    return RepositoryStore(
        db, CredentialStore(db, vault), Git(tmp_path / "cache", tmp_path / "known_hosts"),
        Installer(db, targets), hass, targets, helper=helper,
    )  # fmt: skip


def places(targets: Targets) -> tuple[Path, Path]:
    config = targets.ha_config_dir
    return config / "custom_components/demo", config / "psm_isolated/demo/custom_components/demo"


async def test_its_code_is_apart_and_stand_ins_are_where_it_would_be(
    store: RepositoryStore, targets: Targets, source: Path, hass: FakeHass
) -> None:
    repo = await store.add(source.as_uri())
    assert repo.isolated, "unless switched off"
    result = await store.install(repo.id)
    seen, code = places(targets)

    assert (code / "__init__.py").read_text() == "VERSION = '1.0.0'"
    for name in ("__init__.py", "deep/part.py"):
        text = (seen / name).read_text()
        assert "from custom_components.psm_reloader.isolation.stand_in import stand_in" in text
        assert "VERSION" not in text and "SAUCE" not in text
    assert (seen / "translations/en.json").exists() and (code / "translations/en.json").exists()
    manifest = json.loads((seen / "manifest.json").read_text())
    assert manifest["dependencies"] == ["http", "psm_reloader"], "that one is there first"
    assert manifest["requirements"] == [], "Home Assistant installs nothing for it"
    assert json.loads((code / "manifest.json").read_text())["requirements"] == ["x==1"]
    assert "psm_reloader" not in (code / "manifest.json").read_text()
    settings = json.loads((targets.ha_config_dir / "psm_isolated/demo/isolation.json").read_text())
    # Nobody has said anything, and that is a no to all of it.
    assert settings == {"domain": "demo", "access": check_access({}), "machine": None,
                        "changed_by": None, "read": {}, "compiled": {}}  # fmt: skip

    assert hass.reloads == ["demo"] and result.reloaded, "without the repository's permission"
    repo = store.get(repo.id)
    assert (repo.isolation_active, repo.isolation_note) == (True, None)
    assert not list(targets.ha_config_dir.rglob(".psm-*")), "nothing half done is left"


def test_home_assistant_reads_no_orders_in_its_files(tmp_path: Path, caplog) -> None:
    """It would read others on behalf of whoever has written this one."""
    code, seen = tmp_path / "code", tmp_path / "seen"
    code.mkdir()
    (code / "manifest.json").write_text('{"domain": "demo"}', encoding="utf-8")
    (code / "services.yaml").write_text("go: &a\n  fields: {x: {}}\nstop: *a\n", encoding="utf-8")
    (code / "triggers.yaml").write_text("a: !include ../../secrets.yaml\n", encoding="utf-8")
    write_stand_in(code, seen)
    found = yaml.safe_load((seen / "services.yaml").read_text(encoding="utf-8"))
    assert found == dict.fromkeys(("go", "stop"), {"fields": {"x": {}}})
    assert not (seen / "triggers.yaml").exists() and "triggers.yaml" in caplog.text


async def test_it_can_be_switched_off_and_on_and_keeps_what_is_its_own(
    store: RepositoryStore, targets: Targets, source: Path
) -> None:
    repo = await store.add(source.as_uri())
    await store.install(repo.id)
    seen, code = places(targets)
    (code / "keep").mkdir()
    (code / "keep" / "data").write_text("precious")

    store.update_settings(repo.id, isolated=False)
    assert store.get(repo.id).isolation_active, "until it is installed again"
    await store.install(repo.id, ref="v1.0.0")
    assert (seen / "__init__.py").read_text() == "VERSION = '1.0.0'"
    assert (seen / "keep" / "data").read_text() == "precious"
    assert not (targets.ha_config_dir / "psm_isolated" / "demo").exists()
    assert store.get(repo.id).isolation_active is False

    (seen / "keep" / "data").write_text("more precious")
    store.update_settings(repo.id, isolated=True)
    await store.install(repo.id, ref="v1.0.0")
    assert (code / "keep" / "data").read_text() == "more precious"
    release(source, "v1.1.0")
    await store.install(repo.id)
    assert (code / "keep" / "data").read_text() == "more precious"


async def test_it_moves_without_a_restart(
    store: RepositoryStore, source: Path, hass: FakeHass
) -> None:
    """In both directions, and its repository need not say that it can be reloaded."""
    repo = await store.add(source.as_uri())
    await store.install(repo.id)
    store.update_settings(repo.id, isolated=False)
    assert (await store.install(repo.id, ref="v1.0.0")).reloaded
    assert not (await store.install(repo.id, ref="v1.0.0")).reloaded, "in there it has to say so"
    store.update_settings(repo.id, isolated=True)
    hass.stays = ["a thread (counting)"]
    result = await store.install(repo.id, ref="v1.0.0")
    assert result.reloaded and result.reload_note.endswith("old code: a thread (counting)")
    assert hass.reloads == ["demo"] * 3


class Finds:
    """A reviewer that finds what it is told to, once it is let."""

    def __init__(self, tmp_path: Path) -> None:
        self.sources, self.found = Sources(tmp_path / "read"), {}
        self.packages: list[Package] = []
        self.go_on = asyncio.Event()
        self.go_on.set()
        self.times, self.bare = 0, []

    async def review(self, *_args, reading=None, bare=False, **_more) -> Review:
        self.times += 1
        self.bare.append(bare)
        reading = reading or Reading()
        reading.doing, reading.of = "Reading shiny 1.0", 2
        reading.so_far = Review({"permissions": {"mqtt": ["__init__.py:1"]}})
        await self.go_on.wait()
        return Review(copy.deepcopy(self.found), list(self.packages), unread=bare)

    async def read_installed(self, _review, _installed) -> list[str]:
        return []


@pytest.fixture
def finds(store: RepositoryStore, tmp_path: Path) -> Finds:
    store._reviewer = Finds(tmp_path)
    store._hass.packages = AsyncMock(return_value={})
    return store._reviewer


async def test_ones_own_asks_nothing_and_may_do_everything(
    store: RepositoryStore, targets: Targets, source: Path, hass: FakeHass, finds: Finds
) -> None:
    settings = targets.ha_config_dir / "psm_isolated/demo/isolation.json"

    def may() -> dict:
        return json.loads(settings.read_text())["access"]

    repo = await store.add(source.as_uri(), own=True, min_age_days=None)
    finds.found = {"permissions": {"secrets": ["a.py:1"]}, "devices": {"serial": ["a.py:2"]}}
    result = await store.install(repo.id, quick=True)
    assert result.reloaded and store.get(repo.id).own
    assert {"core", "secrets", "configuration", "supervisor"} <= set(may()["permissions"])
    assert may()["network"]["internet"] == "all" and may()["see"]["sens"]
    assert may()["devices"] == ["serial"], "what its code points to"
    assert "dbus" not in may()["permissions"], "and not the machine if it does not"

    # Another version wants more. That is no question, and neither is what is odd in it.
    release(source, "v1.1.0")
    finds.found |= {"permissions": {"dbus": ["a.py:3"]}, "flags": {"runs-text": ["a.py:4"]}}
    await store.install(repo.id, quick=True)
    assert store.get(repo.id).installed_version == "v1.1.0" and "dbus" in may()["permissions"]

    # What others have made is, for that is how somebody else would get in.
    release(source, "v1.2.0")
    finds.found = {"flags": {"starts-with-python": ["shiny 1.0: b.pth:1"]}}
    with pytest.raises(AsksForMore, match=r"shiny 1\.0"):
        await store.install(repo.id, quick=True)
    with pytest.raises(AsksForMore):
        await store.install(repo.id, unattended=True)
    await store.install(repo.id)  # somebody has looked at it
    assert store.get(repo.id).installed_version == "v1.2.0"

    # It can be taken back, and then it has what it was given one by one.
    await store.set_access(repo.id, {"permissions": ["notify"]})
    assert "core" in may()["permissions"], "not while it is one's own"
    assert await store.set_own(repo.id, False) is None
    assert may()["permissions"] == ["notify"]
    with pytest.raises(AsksForMore, match="Nobody has looked at it"):
        await store.install(repo.id, quick=True)


async def test_ones_own_is_not_too_young_and_its_packages_are(
    store: RepositoryStore, source: Path, finds: Finds
) -> None:
    repo = await store.add(source.as_uri(), min_age_days=7)
    with pytest.raises(TooYoung):
        await store.install(repo.id)
    await store.set_own(repo.id, True)
    await store.refresh_available(repo.id)
    assert store.get(repo.id).held_back_version is None
    finds.packages = [Package("shiny", "1.0", uploaded=datetime.now(UTC))]
    with pytest.raises(TooYoung, match="needs"):
        await store.install(repo.id, quick=True)
    finds.packages[0].uploaded -= timedelta(days=8)
    store._db.execute("DELETE FROM reviews")
    assert (await store.install(repo.id, quick=True)).reloaded


async def test_whoever_waits_for_it_to_be_read_sees_how_far_it_is(
    store: RepositoryStore, source: Path, finds: Finds
) -> None:
    repo = await store.add(source.as_uri())
    finds.go_on.clear()
    first = await store.look_at(repo.id, None, 0.2)
    assert first.as_dict() == {
        "doing": "Reading shiny 1.0", "done": 0, "of": 2, "what": "packages",
    }  # fmt: skip
    assert await store.look_at(repo.id, None, 0.0) is first, "it is read once"
    finds.go_on.set()
    target, review = await store.look_at(repo.id, None, 5)
    assert (target.version, review.found, finds.times) == ("v1.0.0", {}, 1)
    await store.install(repo.id, access={})
    assert await store.look(repo.id, {}, 0) == (store.known_review(repo.id), None), "at once"

    # Another version of the add-on finds it again. Meanwhile there is what was found before.
    store._db.execute("UPDATE reviews SET found = replace(found, '\"v\": ', '\"v\": 1')")
    finds.go_on.clear()
    known, reading = await store.look(repo.id, {}, 0.2)
    assert reading is not None and "mqtt" in known.of("permissions"), "what was found so far"
    finds.go_on.set()
    assert await store.look(repo.id, {}, 5) == (store.known_review(repo.id), None)


async def test_ones_own_inside_home_assistant_does_not_wait_for_its_code_to_be_read(
    store: RepositoryStore, source: Path, finds: Finds
) -> None:
    repo = await store.add(source.as_uri(), own=True, min_age_days=None)
    store.update_settings(repo.id, isolated=False)
    target, _ = await store.look_at(repo.id, None, 5, quick=True)
    assert (await store.install(repo.id, target.sha, quick=True)).files
    assert finds.bare == [True], "what comes along is looked at, and once"
    assert store.known_review(repo.id).unread

    # It is read when somebody looks at what is in it, and that is good for the next install.
    known, _ = await store.look(repo.id, {}, 5)
    assert finds.bare == [True, False] and not known.unread
    release(source, "v1.1.0")
    finds.found = {"flags": {"runs-text": ["a.py:4"]}}
    await store.install(repo.id, quick=True)
    assert finds.bare == [True, False, True]
    # What comes along is no less of a question for that.
    release(source, "v1.2.0")
    finds.found = {"flags": {"starts-with-python": ["shiny 1.0: b.pth:1"]}}
    with pytest.raises(AsksForMore, match=r"shiny 1\.0"):
        await store.install(repo.id, quick=True)

    # In a process of its own, what it is given goes by what is in its code. And others are read.
    finds.found = {}
    store._db.execute("DELETE FROM reviews")
    store.update_settings(repo.id, isolated=True)
    await store.look_at(repo.id, None, 5, quick=True)
    store._db.execute("DELETE FROM reviews")
    store.update_settings(repo.id, isolated=False)
    store._db.execute("UPDATE repos SET own = 0")
    await store.look_at(repo.id, None, 5, quick=True)
    assert finds.bare[-2:] == [False, False]


async def test_what_will_never_be_read_is_not_tried_again(
    store: RepositoryStore, source: Path, finds: Finds
) -> None:
    repo = await store.add(source.as_uri(), min_age_days=None)
    finds.packages = [Package("huge", "1.0", problem="It is too large to be read", lasting=True)]
    await store.install(repo.id, access={})
    now, times = datetime.now(UTC), finds.times
    store._clock = lambda: now + timedelta(hours=1)
    await store.look(repo.id, {}, 5)
    assert finds.times == times

    release(source, "v1.1.0")
    finds.packages = [Package("huge", "1.0", problem="It could not be read (TimeoutError)")]
    await store.install(repo.id, access={})
    store._clock = lambda: now + timedelta(hours=2)
    await store.look(repo.id, {}, 5)
    assert finds.times == times + 2, "once, and once more after a while"


async def test_what_goes_wrong_while_it_is_read_is_said(
    store: RepositoryStore, source: Path, finds: Finds
) -> None:
    repo = await store.add(source.as_uri())
    with pytest.raises(RepositoryError, match="is not a branch, tag or commit"):
        await store.look_at(repo.id, "not-there", 5)
    assert not store._readings


async def test_without_a_helper_that_can_it_is_installed_as_ever_and_says_so(
    store: RepositoryStore, targets: Targets, source: Path, hass: FakeHass
) -> None:
    manifest = targets.ha_config_dir / "custom_components/psm_reloader/manifest.json"
    manifest.write_text(json.dumps({**json.loads(manifest.read_text()), "version": "1.2.0"}))
    repo = await store.add(source.as_uri())
    await store.install(repo.id)
    seen, code = places(targets)
    assert (seen / "__init__.py").read_text() == "VERSION = '1.0.0'" and not code.exists()
    repo = store.get(repo.id)
    assert repo.isolated and not repo.isolation_active and "helper" in repo.isolation_note
    assert hass.reloads == [], "that would have needed the repository's permission"


async def test_a_new_helper_that_does_not_run_yet_needs_a_restart(
    store: RepositoryStore, source: Path, hass: FakeHass
) -> None:
    hass.running = "1.2.0"
    repo = await store.add(source.as_uri())
    result = await store.install(repo.id)
    assert store.get(repo.id).isolation_active and hass.reloads == []
    assert not result.reloaded and "restart Home Assistant once" in result.reload_note


async def test_what_it_may_do_is_written_down_and_applies_at_once(
    store: RepositoryStore, targets: Targets, source: Path, hass: FakeHass
) -> None:
    repo = await store.add(source.as_uri())
    assert await store.set_access(repo.id, {"permissions": ["secrets"]}) is None
    assert hass.reloads == [], "it is not there yet"
    await store.install(repo.id)
    path = targets.ha_config_dir / "psm_isolated/demo/isolation.json"
    assert json.loads(path.read_text())["access"] == check_access({"permissions": ["secrets"]})
    assert await store.set_access(repo.id, {"devices": []}) is None
    assert json.loads(path.read_text())["access"] == check_access({"devices": []})
    assert hass.reloads == ["demo", "demo"]
    hass.refuses = "busy"
    assert "after a restart of Home Assistant (busy)" in await store.set_access(repo.id, {})
    hass.refuses, hass.code = "Demo failed to set up", "not_set_up"
    assert await store.set_access(repo.id, {}) == (
        "it does not work with that: Demo failed to set up"
    )
    result = await store.install(repo.id, ref="v1.0.0")
    assert not result.reloaded and "restart" not in result.reload_note
    assert "refused is on its page" in result.reload_note


async def test_removing_it_leaves_nothing_but_what_it_has_written(
    store: RepositoryStore, targets: Targets, source: Path, hass: FakeHass
) -> None:
    repo = await store.add(source.as_uri())
    await store.install(repo.id)
    seen, code = places(targets)
    (code / "__pycache__").mkdir()
    (code / "__pycache__" / "x.pyc").write_text("")
    assert (await store.uninstall(repo.id)).clean
    assert not seen.exists() and not (targets.ha_config_dir / "psm_isolated" / "demo").exists()
    assert hass.stopped == ["demo"] and not store.get(repo.id).isolation_active

    await store.install(repo.id)
    (code / "written.db").write_text("its own")
    await store.uninstall(repo.id)
    left = [p for p in (targets.ha_config_dir / "psm_isolated").rglob("*") if p.is_file()]
    assert [p.name for p in left] == ["written.db"]


async def test_if_one_folder_cannot_be_replaced_neither_is(
    store: RepositoryStore, targets: Targets, source: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = await store.add(source.as_uri())
    await store.install(repo.id)
    seen, code = places(targets)
    before = {p: p.read_bytes() for root in (seen, code) for p in root.rglob("*") if p.is_file()}
    (source / "custom_components/demo/__init__.py").write_text("VERSION = '2'", encoding="utf-8")
    release(source, "v2.0.0")

    replace = os.replace

    def fails(source_path: Path, target: Path) -> None:
        if target == seen and Path(source_path).name.startswith(".psm-new"):
            raise OSError("no")
        replace(source_path, target)

    monkeypatch.setattr("psm.installer.os.replace", fails)
    with pytest.raises(OSError, match="no"):
        await store.install(repo.id)
    after = {p: p.read_bytes() for root in (seen, code) for p in root.rglob("*") if p.is_file()}
    assert after == before


def test_what_is_installed_already_stays_as_it_is(tmp_path: Path) -> None:
    db = Database(tmp_path / "old.db")
    for column in ("isolated", "isolation_active", "isolation_note", "access"):
        db.execute(f"ALTER TABLE repos DROP COLUMN {column}")
    for name, ref in (("there", "abc"), ("listed", None)):
        db.execute(
            "INSERT INTO repos (id, url, host, owner, name, category, installed_ref) "
            "VALUES (?, ?, 'h', 'o', 'n', 'integration', ?)", (name, name, ref),
        )  # fmt: skip
    db.close()
    db = Database(tmp_path / "old.db")
    found = {r["id"]: r["isolated"] for r in db.all("SELECT id, isolated FROM repos")}
    assert found == {"there": 0, "listed": 1}
    with sqlite3.connect(tmp_path / "old.db") as other:
        other.execute("UPDATE repos SET isolated = 1")
    other.close()
    db.close()
    assert {r["isolated"] for r in Database(tmp_path / "old.db").all("SELECT * FROM repos")} == {1}


# --- what it may do, decided by somebody who has seen what it wants ------------------------------


class Reads(Reviewer):
    """Finds what the test says, and packages of the age that it says."""

    def __init__(self, cache: Path, found: dict, uploaded: datetime | None = None) -> None:
        super().__init__(cache)
        self.found, self.uploaded, self.times = found, uploaded, 0

    async def review(
        self, category: Category, folders: list[Path], before: datetime | None = None, **_more
    ) -> Review:
        self.times += 1
        self.before = before
        assert [f.name for f in folders] == ["demo"], "the integration, and not the repository"
        problem = None if self.uploaded else "It could not be read"
        return Review(self.found, [Package("lib", "1", self.uploaded, problem=problem)])


LONG_AGO = datetime(2020, 1, 1, tzinfo=UTC)
WANTS = {"permissions": {"dbus": ["a.py:1"]}, "devices": {"serial": ["a.py:2"]},
         "hosts": {"api.vendor.net": ["a.py:3"]}}  # fmt: skip


async def test_the_first_install_gives_what_harms_nobody_and_keeps_the_rest(
    store: RepositoryStore, source: Path
) -> None:
    store._reviewer = Reads(source.parent / "cache", WANTS, LONG_AGO)
    repo = await store.add(source.as_uri())
    _, review = await store.review(repo.id)
    await store.install(repo.id)
    assert store._reviewer.times == 1, "it is the same commit"
    assert store.get(repo.id).access == {
        "permissions": [], "devices": ["serial"], "refused": [], "seen": ["dbus"], "shares": {},
        "network": {"internet": "listed", "lan": "none", "hosts": ["api.vendor.net"]},
        **dict.fromkeys(("see", "control"), {"ha": "none", "ext": "none", "rules": [], "sens": []}),
    }  # fmt: skip
    assert review.as_dict()["permissions"][0]["name"] == "dbus", "and says that it wanted this"


async def test_an_update_that_wants_more_waits_for_somebody(
    store: RepositoryStore, targets: Targets, source: Path
) -> None:
    store._reviewer = Reads(source.parent / "cache", WANTS, LONG_AGO)
    repo = await store.add(source.as_uri())
    allowed = {"permissions": ["dbus"], "devices": [], "network": {"internet": "all"}}
    await store.install(repo.id, access=allowed)
    assert store.get(repo.id).access["refused"] == ["serial"]
    release(source, "v1.1.0")
    await store.install(repo.id)
    assert store.get(repo.id).installed_version == "v1.1.0", "what it wanted then, it still wants"

    store._reviewer.found = {**WANTS, "files": {"secrets.yaml": ["a.py:4"]}}
    release(source, "v1.1.1")
    with pytest.raises(AsksForMore, match=r"Some of secrets\.yaml"):
        await store.install(repo.id)
    some = {**allowed, "shares": {"secrets": ["gate"]}}
    await store.install(repo.id, access=some)
    release(source, "v1.1.2")
    await store.install(repo.id)
    assert store.get(repo.id).installed_version == "v1.1.2", "it has some, and that is settled"

    store._reviewer.found = {"permissions": {"dbus": [], "secrets": []}, "devices": {"serial": []}}
    release(source, "v1.2.0")
    with pytest.raises(AsksForMore, match=r"v1\.2\.0 waits for somebody .*credentials"):
        await store.install(repo.id)
    assert store.get(repo.id).installed_version == "v1.1.2"
    assert "1.0.0" in (places(targets)[1] / "__init__.py").read_text(), "nothing was touched"
    await store.install(repo.id, access={**allowed, "permissions": ["dbus", "secrets"]})
    assert store.get(repo.id).installed_version == "v1.2.0"


async def test_one_that_changes_home_assistant_from_inside_waits_for_a_decision(
    store: RepositoryStore, targets: Targets, source: Path
) -> None:
    """It may be a guard, that would do nothing in a process of its own and say all is well."""
    changes = {"tunnel.Connector": ["patch.py:3"]}
    store._reviewer = Reads(source.parent / "cache", {"changes": changes})
    repo = await store.add(source.as_uri())
    with pytest.raises(AsksForMore, match=r"Changing tunnel\.Connector"):
        await store.install(repo.id)
    assert not places(targets)[0].exists()
    store.update_settings(repo.id, isolated=False)
    await store.install(repo.id)
    assert not store.get(repo.id).isolation_active and places(targets)[0].is_dir()
    store.update_settings(repo.id, isolated=True)
    await store.install(repo.id, access={"permissions": [], "devices": [], "network": {}})
    assert store.get(repo.id).isolation_active, "somebody has seen it, and wants it so"
    await store.install(repo.id)


async def test_the_minimum_age_is_for_its_packages_too(
    store: RepositoryStore, source: Path
) -> None:
    store._clock = lambda: datetime.now(UTC) + timedelta(days=30)
    yesterday = store._clock() - timedelta(days=1)
    store._reviewer = Reads(source.parent / "cache", {}, yesterday)
    repo = await store.add(source.as_uri(), min_age_days=7)
    store._db.execute("UPDATE ref_sightings SET first_seen = '2020-01-01T00:00:00+00:00'")
    with pytest.raises(
        TooYoung, match=r"lib 1, which v1\.0\.0 needs, has been public for 24 hours"
    ):
        await store.install(repo.id)
    # Where there is a choice, the reader takes one that is old enough. That is another one for
    # another age, so it reads again.
    reader, week = store._reviewer, timedelta(days=7)
    assert abs(store._clock() - reader.before - week) < timedelta(minutes=5)
    store.update_settings(repo.id, min_age_days=2)
    await store.review(repo.id)
    assert reader.times == 2 and reader.before > store._clock() - timedelta(days=3)
    store.update_settings(repo.id, min_age_days=7)
    store._db.execute("DELETE FROM reviews")
    store._reviewer = Reads(source.parent / "cache", {}, None)
    with pytest.raises(RepositoryError, match="how long that has been public is unknown"):
        await store.install(repo.id)
    store.add_exception(repo.id, subprocess.run(
        ["git", "rev-parse", "v1.0.0^{commit}"], cwd=source, capture_output=True, text=True,
        check=True).stdout.strip(), "looked at it")  # fmt: skip
    await store.install(repo.id)
    assert store.get(repo.id).installed
