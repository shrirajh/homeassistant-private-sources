"""Repository records and the full add, install, upgrade, remove flow."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

from psm.content import Category, Targets
from psm.credentials import CredentialStore
from psm.db import Database
from psm.gitops import Git, Ref
from psm.hass import HomeAssistant
from psm.installer import Installer
from psm.keystore import LocalKeystore
from psm.repos import (
    RepositoryError,
    RepositoryStore,
    UnknownRepository,
    latest_tag,
    parse_url,
    version_key,
)
from psm.vault import Tier, Vault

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
def store(tmp_path: Path, targets: Targets) -> RepositoryStore:
    keystore_dir = tmp_path / "keystore"
    keystore_dir.mkdir()
    db = Database(tmp_path / "psm.db")
    vault = Vault(db, LocalKeystore(keystore_dir))
    vault.start()
    return RepositoryStore(
        db,
        CredentialStore(db, vault),
        Git(tmp_path / "cache", tmp_path / "known_hosts"),
        Installer(db, targets),
        HomeAssistant(None),
        targets,
    )


@pytest.fixture
def integration_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "source"
    demo = repo / "custom_components" / "demo"
    demo.mkdir(parents=True)
    (demo / "manifest.json").write_text('{"domain": "demo", "version": "1.0.0"}', encoding="utf-8")
    (demo / "sensor.py").write_text("VERSION = '1.0.0'", encoding="utf-8")
    (repo / "hacs.json").write_text('{"name": "Demo Integration"}', encoding="utf-8")
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "initial")
    _git(repo, "tag", "v1.0.0")
    return repo


def _release(repo: Path, version: str) -> None:
    target = repo / "custom_components" / "demo" / "sensor.py"
    target.write_text(f"VERSION = '{version}'", encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", version)
    _git(repo, "tag", f"v{version}")


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://github.com/owner/repo", ("github.com", "owner", "repo")),
        ("https://github.com/owner/repo.git", ("github.com", "owner", "repo")),
        ("https://github.com/owner/repo/", ("github.com", "owner", "repo")),
        ("git@github.com:owner/repo.git", ("github.com", "owner", "repo")),
        ("ssh://git@gitlab.com/group/sub/repo.git", ("gitlab.com", "group/sub", "repo")),
        ("git@gitlab.example.org:group/sub/repo.git", ("gitlab.example.org", "group/sub", "repo")),
        ("https://gitea.lan:3000/me/thing.git", ("gitea.lan", "me", "thing")),
    ],
)
def test_parse_url(url: str, expected: tuple[str, str, str]) -> None:
    assert parse_url(url) == expected


@pytest.mark.parametrize("url", ["", "nonsense", "https://github.com/onlyowner"])
def test_parse_url_rejects_junk(url: str) -> None:
    with pytest.raises(RepositoryError):
        parse_url(url)


def test_version_ordering() -> None:
    tags = ["v1.0.0", "v1.10.0", "v1.2.0", "v0.9.9"]
    assert max(tags, key=version_key) == "v1.10.0"


def test_latest_tag_prefers_stable() -> None:
    refs = [
        Ref("v1.0.0", "tag", "a" * 40),
        Ref("v2.0.0-rc1", "tag", "b" * 40),
        Ref("main", "branch", "c" * 40),
    ]
    assert latest_tag(refs) == "v1.0.0"
    assert latest_tag(refs, allow_prerelease=True) == "v2.0.0-rc1"


def test_a_prerelease_comes_before_its_release() -> None:
    in_order = [
        "v3.1.2",
        "v3.2.0.dev3",
        "v3.2.0a2",
        "v3.2.0b4",
        "v3.2.0b10",
        "v3.2.0-rc1",
        "v3.2.0",
        "v3.2.0-1",
        "v3.2.1-beta.2",
        "v3.2.1",
        "v3.10.0rc1",
    ]
    assert sorted(reversed(in_order), key=version_key) == in_order


@pytest.mark.parametrize("name", ["v2.0.0b3", "2.0.0rc1", "2.0.0-b1", "2.0a1", "v2.0.0.dev1"])
def test_a_prerelease_without_anything_in_between(name: str) -> None:
    refs = [Ref("v1.0.0", "tag", "a" * 40), Ref(name, "tag", "b" * 40)]
    assert latest_tag(refs) == "v1.0.0"
    assert latest_tag(refs, allow_prerelease=True) == name


@pytest.mark.parametrize(
    "name", ["v2.0.0", "2.0.0-1", "2.0.0-a1b2c3d", "2.0.0+b12", "2.0.0-hotfix"]
)
def test_what_only_looks_like_a_prerelease(name: str) -> None:
    assert latest_tag([Ref("v1.0.0", "tag", "a" * 40), Ref(name, "tag", "b" * 40)]) == name


def test_latest_tag_ignores_tags_that_are_not_versions() -> None:
    # draft releases leave "untagged-<hex>" tags whose digits would otherwise outrank everything
    refs = [
        Ref("v2.12.3", "tag", "a" * 40),
        Ref("untagged-5e1f09ab37c2d4e8a611", "tag", "b" * 40),
        Ref("v2.3.1", "tag", "c" * 40),
        Ref("untagged-a07c3e91d2b45f68c903", "tag", "c" * 40),
    ]
    assert latest_tag(refs) == "v2.12.3"
    assert max(["untagged-81b2c4d6e0f3a5978c12", "2024.11.0"], key=version_key) == "2024.11.0"
    # with nothing that looks like a version, the other tags still order among themselves
    assert (
        latest_tag([Ref("release-2", "tag", "a" * 40), Ref("release-10", "tag", "b" * 40)])
        == "release-10"
    )


def test_latest_tag_without_tags() -> None:
    assert latest_tag([Ref("main", "branch", "a" * 40)]) is None


async def test_add_detects_category_and_reads_hacs_json(
    store: RepositoryStore, integration_repo: Path
) -> None:
    repo = await store.add(integration_repo.as_uri())

    assert repo.category == Category.INTEGRATION.value
    assert repo.name == "source"
    assert repo.available_version == "v1.0.0"
    assert repo.installed is False


async def test_add_rejects_duplicates(store: RepositoryStore, integration_repo: Path) -> None:
    await store.add(integration_repo.as_uri())
    with pytest.raises(RepositoryError, match="already tracked"):
        await store.add(integration_repo.as_uri())


async def test_install_upgrade_and_remove(
    store: RepositoryStore, integration_repo: Path, targets: Targets
) -> None:
    repo = await store.add(integration_repo.as_uri())

    result = await store.install(repo.id)
    installed = targets.ha_config_dir / "custom_components" / "demo"
    assert result.files == 2
    assert (installed / "sensor.py").read_text(encoding="utf-8") == "VERSION = '1.0.0'"

    after = store.get(repo.id)
    assert after.installed is True
    assert after.installed_version == "v1.0.0"
    assert after.update_available is False

    _release(integration_repo, "1.1.0")
    refreshed = await store.refresh(repo.id)
    assert refreshed.available_version == "v1.1.0"
    assert refreshed.update_available is True

    await store.install(repo.id)
    assert (installed / "sensor.py").read_text(encoding="utf-8") == "VERSION = '1.1.0'"
    assert store.get(repo.id).update_available is False

    removal = await store.uninstall(repo.id)
    assert removal.clean
    assert not installed.exists()
    assert store.get(repo.id).installed is False


async def test_install_a_specific_ref(
    store: RepositoryStore, integration_repo: Path, targets: Targets
) -> None:
    _release(integration_repo, "2.0.0")
    repo = await store.add(integration_repo.as_uri())

    await store.install(repo.id, ref="v1.0.0")

    installed = targets.ha_config_dir / "custom_components" / "demo"
    assert (installed / "sensor.py").read_text(encoding="utf-8") == "VERSION = '1.0.0'"
    assert store.get(repo.id).installed_version == "v1.0.0"


async def test_branch_tracking(
    store: RepositoryStore, integration_repo: Path, targets: Targets
) -> None:
    repo = await store.add(integration_repo.as_uri(), ref_kind="branch")

    await store.install(repo.id)

    version = store.get(repo.id).installed_version
    assert version is not None
    assert version.startswith("main@")


async def test_rolling_branch_reports_updates_as_the_branch_moves(
    store: RepositoryStore, integration_repo: Path, targets: Targets
) -> None:
    """A branch that moves must register as an update, which is the point of rolling."""
    repo = await store.add(integration_repo.as_uri(), ref_kind="branch")
    await store.install(repo.id)

    installed = store.get(repo.id)
    assert installed.installed_version.startswith("main@")
    assert installed.update_available is False

    # A new commit on the branch, with no tag anywhere.
    (integration_repo / "custom_components" / "demo" / "sensor.py").write_text(
        "VERSION = 'rolling'", encoding="utf-8"
    )
    _git(integration_repo, "add", "-A")
    _git(integration_repo, "commit", "-q", "-m", "move the branch")

    refreshed = await store.refresh(repo.id)
    assert refreshed.update_available is True
    assert refreshed.available_version != installed.installed_version
    assert refreshed.available_version.startswith("main@")

    await store.install(repo.id)
    assert store.get(repo.id).update_available is False
    target = targets.ha_config_dir / "custom_components" / "demo" / "sensor.py"
    assert target.read_text(encoding="utf-8") == "VERSION = 'rolling'"


async def test_switching_to_rolling_recomputes_the_available_version(
    store: RepositoryStore, integration_repo: Path
) -> None:
    repo = await store.add(integration_repo.as_uri())
    await store.install(repo.id)
    assert store.get(repo.id).available_version == "v1.0.0"

    store.update_settings(repo.id, ref_kind="branch", clear_pin=True)
    await store.refresh_available(repo.id)

    assert store.get(repo.id).available_version.startswith("main@")


async def test_clearing_the_credential_stores_null_not_empty_string(
    store: RepositoryStore, integration_repo: Path
) -> None:
    """An empty string would violate the foreign key onto credentials."""
    credential = store._credentials.create_token("tok", Tier.UNATTENDED, "secret-value")
    repo = await store.add(integration_repo.as_uri(), credential_id=credential.id)
    assert store.get(repo.id).credential_id == credential.id

    store.update_settings(repo.id, credential_id="")

    assert store.get(repo.id).credential_id is None
    row = store._db.one("SELECT credential_id FROM repos WHERE id = ?", (repo.id,))
    assert row["credential_id"] is None
    # The credential is now unreferenced, so it must be deletable.
    store._credentials.delete(credential.id)


async def test_settings_left_unspecified_are_preserved(
    store: RepositoryStore, integration_repo: Path
) -> None:
    repo = await store.add(integration_repo.as_uri())
    store.update_settings(repo.id, pinned_ref="v1.0.0")

    store.update_settings(repo.id, auto_update=True)

    kept = store.get(repo.id)
    assert kept.pinned_ref == "v1.0.0"
    assert kept.auto_update is True


async def test_delete_removes_files_and_record(
    store: RepositoryStore, integration_repo: Path, targets: Targets
) -> None:
    repo = await store.add(integration_repo.as_uri())
    await store.install(repo.id)

    result = await store.delete(repo.id)

    assert result.clean
    assert not (targets.ha_config_dir / "custom_components" / "demo").exists()
    with pytest.raises(UnknownRepository):
        store.get(repo.id)


async def test_delete_refuses_when_files_were_edited(
    store: RepositoryStore, integration_repo: Path, targets: Targets
) -> None:
    repo = await store.add(integration_repo.as_uri())
    await store.install(repo.id)
    (targets.ha_config_dir / "custom_components" / "demo" / "sensor.py").write_text(
        "patched by hand", encoding="utf-8"
    )

    result = await store.delete(repo.id)

    assert not result.clean
    assert store.get(repo.id) is not None

    forced = await store.delete(repo.id, force=True)
    assert forced.clean


async def test_update_settings(store: RepositoryStore, integration_repo: Path) -> None:
    repo = await store.add(integration_repo.as_uri())

    changed = store.update_settings(repo.id, auto_update=True, ref_kind="branch")
    assert changed.auto_update is True
    assert changed.ref_kind == "branch"

    pinned = store.update_settings(repo.id, pinned_ref="v1.0.0")
    assert pinned.pinned_ref == "v1.0.0"

    assert store.update_settings(repo.id, clear_pin=True).pinned_ref is None


async def test_minimum_core_version_is_enforced(
    store: RepositoryStore, integration_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (integration_repo / "hacs.json").write_text(
        '{"name": "Demo", "homeassistant": "2099.1.0"}', encoding="utf-8"
    )
    _git(integration_repo, "add", "-A")
    _git(integration_repo, "commit", "-q", "-m", "require newer core")
    _git(integration_repo, "tag", "v1.2.0")

    repo = await store.add(integration_repo.as_uri())
    monkeypatch.setattr(HomeAssistant, "available", property(lambda self: True))
    monkeypatch.setattr(HomeAssistant, "core_version", _fake_version("2024.6.0"))

    with pytest.raises(RepositoryError, match="2099.1.0"):
        await store.install(repo.id)


def _fake_version(value: str):
    async def _core_version(self) -> str:
        return value

    return _core_version


async def test_unknown_repository(store: RepositoryStore) -> None:
    with pytest.raises(UnknownRepository):
        store.get("missing")


def _head(integration_repo: Path, ref: str = "HEAD") -> str:
    return subprocess.run(
        ["git", "rev-parse", f"{ref}^{{commit}}"],
        cwd=integration_repo,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


async def test_pinning_a_commit_installs_it_and_names_it_after_its_tags(
    store: RepositoryStore, integration_repo: Path, targets: Targets
) -> None:
    first = _head(integration_repo)
    _release(integration_repo, "1.1.0")
    repo = await store.add(integration_repo.as_uri())

    pin = await store.check_ref(repo.id, first)
    store.update_settings(repo.id, pinned_ref=pin)
    await store.install(repo.id)

    pinned = store.get(repo.id)
    assert pinned.pinned is True
    assert pinned.installed_ref == first
    assert pinned.installed_version == f"v1.0.0 ({first[:7]})"
    assert pinned.pinned_label == f"v1.0.0 ({first[:7]})"
    installed = targets.ha_config_dir / "custom_components" / "demo" / "sensor.py"
    assert installed.read_text(encoding="utf-8") == "VERSION = '1.0.0'"
    # The newer release is still reported, the pin just does not move to it.
    assert pinned.available_version == "v1.1.0"
    assert pinned.update_available is True


async def test_an_untagged_commit_is_named_by_its_short_hash(
    store: RepositoryStore, integration_repo: Path
) -> None:
    (integration_repo / "notes.txt").write_text("untagged", encoding="utf-8")
    _git(integration_repo, "add", "-A")
    _git(integration_repo, "commit", "-q", "-m", "untagged")
    commit = _head(integration_repo)
    repo = await store.add(integration_repo.as_uri())

    await store.install(repo.id, ref=commit)

    assert store.get(repo.id).installed_version == commit[:7]


def _move(repo: Path, text: str) -> str:
    (repo / "notes.txt").write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", text)
    return _head(repo)


async def test_a_commit_goes_by_the_tags_and_branches_that_are_at_it(
    store: RepositoryStore, integration_repo: Path
) -> None:
    first = _head(integration_repo)
    _git(integration_repo, "tag", "stable")
    _git(integration_repo, "tag", "-a", "v1.0.1", "-m", "the same again")
    _git(integration_repo, "branch", "also-here")
    repo = await store.add(integration_repo.as_uri())
    await store.install(repo.id, ref=first)

    there = store.get(repo.id)
    assert there.follows is None, "it follows releases"
    assert there.names == {
        first: {
            "tags": ["v1.0.1", "v1.0.0", "stable"],
            "branches": ["main", "also-here"],
            "behind": None,
        }
    }

    second = _move(integration_repo, "more")
    after = await store.refresh(repo.id)
    assert after.names[first]["branches"] == ["also-here"], "main has gone on"
    assert after.names[first]["behind"] is None, "and it does not follow that"
    assert second not in after.names


async def test_how_far_it_is_behind_the_branch_that_it_follows(
    store: RepositoryStore, integration_repo: Path
) -> None:
    repo = await store.add(integration_repo.as_uri(), ref_kind="branch")
    first = _move(integration_repo, "one")
    await store.refresh(repo.id)
    # As a bare commit, which is all that is recorded then.
    await store.install(repo.id, ref=first)
    there = store.get(repo.id)
    assert there.follows == "main", "which nobody has named"
    assert there.names[first] == {"tags": [], "branches": ["main"], "behind": None}

    _move(integration_repo, "two")
    third = _move(integration_repo, "three")
    after = await store.refresh(repo.id)
    behind = {"branch": "main", "by": 2}
    assert after.names == {
        first: {"tags": [], "branches": [], "behind": behind},
        third: {"tags": [], "branches": ["main"], "behind": None},
    }

    # Somebody has rewritten the branch: it is on none any more.
    _git(integration_repo, "reset", "-q", "--hard", "v1.0.0")
    _move(integration_repo, "another one")
    assert (await store.refresh(repo.id)).names[first]["behind"] is None


async def test_check_ref_stores_an_abbreviated_commit_in_full(
    store: RepositoryStore, integration_repo: Path
) -> None:
    commit = _head(integration_repo)
    repo = await store.add(integration_repo.as_uri())

    assert await store.check_ref(repo.id, commit[:10]) == commit
    assert await store.check_ref(repo.id, "v1.0.0") == "v1.0.0"
    assert await store.check_ref(repo.id, "main", "branch") == "main"


async def test_check_ref_rejects_what_the_mirror_does_not_have(
    store: RepositoryStore, integration_repo: Path
) -> None:
    repo = await store.add(integration_repo.as_uri())

    with pytest.raises(RepositoryError, match="not a branch, tag or commit"):
        await store.check_ref(repo.id, "f" * 40)
    with pytest.raises(RepositoryError, match="not a branch"):
        await store.check_ref(repo.id, "v1.0.0", "branch")


async def test_check_ref_fetches_once_for_a_ref_newer_than_the_mirror(
    store: RepositoryStore, integration_repo: Path
) -> None:
    repo = await store.add(integration_repo.as_uri())
    _release(integration_repo, "1.1.0")

    assert await store.check_ref(repo.id, "v1.1.0") == "v1.1.0"


async def test_add_rejects_a_pin_that_does_not_exist(
    store: RepositoryStore, integration_repo: Path
) -> None:
    with pytest.raises(RepositoryError, match="not a branch, tag or commit"):
        await store.add(integration_repo.as_uri(), pinned_ref="v9.9.9")
    assert store.list() == []


async def test_an_installed_prerelease_is_not_offered_an_older_release(
    store: RepositoryStore, integration_repo: Path
) -> None:
    _release(integration_repo, "2.0.0-rc1")
    repo = await store.add(integration_repo.as_uri())

    await store.install(repo.id, ref="v2.0.0-rc1")

    after = store.get(repo.id)
    assert after.installed_version == "v2.0.0-rc1"
    assert after.update_available is False


async def test_versions_are_listed_from_the_newest(
    store: RepositoryStore, integration_repo: Path
) -> None:
    for version in ("1.10.0", "2.0.0", "2.0.0b4", "1.2.0", "2.0.0b11"):
        _release(integration_repo, version)
    repo = await store.add(integration_repo.as_uri())

    rows = await store.ref_ages(repo.id)

    tags = ["v2.0.0", "v2.0.0b11", "v2.0.0b4", "v1.10.0", "v1.2.0", "v1.0.0"]
    assert [r["name"] for r in rows if r["kind"] == "tag"] == tags
    assert [r["kind"] for r in rows][len(tags) :] == ["branch"]


async def test_an_installed_prerelease_is_offered_its_release(
    store: RepositoryStore, integration_repo: Path
) -> None:
    _release(integration_repo, "2.0.0b4")
    repo = await store.add(integration_repo.as_uri())
    await store.install(repo.id, ref="v2.0.0b4")
    _release(integration_repo, "2.0.0")

    refreshed = await store.refresh(repo.id)

    assert refreshed.available_version == "v2.0.0"
    assert refreshed.update_available is True


async def test_a_second_tag_on_the_installed_commit_is_not_an_update(
    store: RepositoryStore, integration_repo: Path
) -> None:
    repo = await store.add(integration_repo.as_uri())
    await store.install(repo.id)
    _git(integration_repo, "tag", "v1.0.1")

    refreshed = await store.refresh(repo.id)

    assert refreshed.available_version == "v1.0.1"
    assert refreshed.update_available is False
