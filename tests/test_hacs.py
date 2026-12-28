"""Taking over what HACS or the Marketplace has installed: same files, same commit, and it lets
go."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from test_isolate import FakeHass, _git, release, source, store, targets  # noqa: F401

from psm.content import Targets
from psm.hacs import Hacs
from psm.hass import HomeAssistantError
from psm.repos import RepositoryError, RepositoryStore


class Hass(FakeHass):
    def __init__(self) -> None:
        super().__init__()
        self.released: list[str] = []
        self.answer: bool | Exception = True
        self.resources = [{"id": "1", "url": "/hacsfiles/card/card.js?hacstag=1"}]

    async def release_from_hacs(self, ident: str) -> bool:
        self.released.append(ident)
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    async def lovelace_resources(self) -> list[dict]:
        return self.resources

    async def ensure_resource(self, url: str) -> str:
        self.resources.append({"id": "2", "url": url})
        return "created"

    async def remove_resource(self, url: str) -> bool:
        self.resources = [r for r in self.resources if r["url"] != url]
        return True


@pytest.fixture
def hass() -> Hass:
    return Hass()


@pytest.fixture
def hacs(tmp_path: Path, targets: Targets, store: RepositoryStore, hass: Hass) -> Hacs:  # noqa: F811
    return Hacs(targets.ha_config_dir, store, hass, base=tmp_path.as_uri())


def keep(targets: Targets, key: str = "hacs", **about) -> None:  # noqa: F811
    path = targets.ha_config_dir / ".storage" / f"{key}.repositories"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "1": {"full_name": "hacs/integration", "category": "integration", "installed": True},
        "2": {"full_name": "some/listed", "category": "integration"},
        "3": {"full_name": "some/template", "category": "template", "installed": True},
        "7": {"full_name": "source", "category": "integration", "installed": True,
              "domain": "demo", "version_installed": "v1.0.0", **about},
    }  # fmt: skip
    path.write_text(json.dumps({"version": 6, "key": path.name, "data": data}))


def put(source: Path, targets: Targets) -> Path:  # noqa: F811
    """As HACS would have."""
    import shutil

    there = targets.ha_config_dir / "custom_components" / "demo"
    shutil.copytree(source / "custom_components" / "demo", there)
    return there


def test_what_it_has_installed_is_listed(targets: Targets, hacs: Hacs) -> None:  # noqa: F811
    assert hacs.installed() is None
    keep(targets)
    assert [(i.full_name, i.as_dict()["supported"]) for i in hacs.installed()] == [
        ("hacs/integration", False), ("some/template", False), ("source", True),
    ]  # fmt: skip


async def test_nothing_changes_but_who_looks_after_it(
    store: RepositoryStore,
    targets: Targets,
    source: Path,
    hacs: Hacs,
    hass: Hass,  # noqa: F811
) -> None:
    keep(targets)
    there = put(source, targets)
    (there / "own.db").write_text("its own")
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in there.rglob("*") if p.is_file()}
    release(source, "v1.1.0")

    done = await hacs.take_over("7")
    assert (done.modified, done.note, hass.released) == ([], None, ["7"])
    assert before == {
        p: (p.read_bytes(), p.stat().st_mtime_ns) for p in there.rglob("*") if p.is_file()
    }
    repo = store.get(done.repo_id)
    assert (repo.installed_version, repo.ref_kind, repo.pinned_ref) == ("v1.0.0", "tag", None)
    assert repo.available_version == "v1.1.0" and repo.update_available
    assert repo.isolated and not repo.isolation_active and "Install it again" in repo.isolation_note
    assert hass.reloads == []
    with pytest.raises(RepositoryError, match="already"):
        await hacs.take_over("7")

    await store.install(repo.id, "v1.0.0")
    assert store.get(repo.id).isolation_active, "and from then on it is one like any other"
    assert (await store.uninstall(repo.id)).clean


async def test_the_marketplace_has_taken_its_place(
    targets: Targets,
    source: Path,
    hacs: Hacs,
    hass: Hass,  # noqa: F811
) -> None:
    """Since it is part of Home Assistant. What HACS has left behind counts no more."""
    keep(targets, installed=False)
    assert hacs.name == "HACS" and "source" not in [i.full_name for i in hacs.installed()]
    keep(targets, "marketplace")
    put(source, targets)
    assert hacs.name == "The Marketplace"
    assert [i.full_name for i in hacs.installed() if i.as_dict()["supported"]] == ["source"]
    hass.answer = False
    done = await hacs.take_over("7")
    assert done.modified == [] and hass.released == ["7"]
    assert done.note.startswith("The Marketplace still lists source")


async def test_what_somebody_has_changed_is_named_and_stays(
    targets: Targets,
    source: Path,
    hacs: Hacs,  # noqa: F811
) -> None:
    keep(targets)
    there = put(source, targets)
    (there / "__init__.py").write_text("mine")
    (there / "deep" / "part.py").unlink()
    done = await hacs.take_over("7")
    assert done.modified == [str(there / "__init__.py"), str(there / "deep" / "part.py")]
    assert (there / "__init__.py").read_text() == "mine"


async def test_one_from_a_branch_goes_on_following_it(
    store: RepositoryStore,
    targets: Targets,
    source: Path,
    hacs: Hacs,  # noqa: F811
) -> None:
    import subprocess

    put(source, targets)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=source, check=True, text=True,
                          capture_output=True).stdout.strip()  # fmt: skip
    keep(targets, version_installed=None, installed_commit=head[:7], default_branch="main")
    _git(source, "tag", "-d", "v1.0.0")
    done = await hacs.take_over("7")
    repo = store.get(done.repo_id)
    assert (repo.ref_kind, repo.pinned_ref, repo.installed_ref) == ("branch", "main", head)


async def test_what_cannot_be_told_is_left_alone(
    store: RepositoryStore,
    targets: Targets,
    source: Path,
    hacs: Hacs,
    hass: Hass,  # noqa: F811
) -> None:
    keep(targets, version_installed="v9")
    put(source, targets)
    with pytest.raises(RepositoryError, match="v9 is not known"):
        await hacs.take_over("7")
    keep(targets)
    import shutil

    shutil.rmtree(targets.ha_config_dir / "custom_components" / "demo")
    with pytest.raises(RepositoryError, match="none of its files"):
        await hacs.take_over("7")
    for ident in ("1", "3", "2"):
        with pytest.raises(RepositoryError):
            await hacs.take_over(ident)
    assert store.list() == [] and hass.released == []


@pytest.mark.parametrize(
    ("answer", "said"),
    [(False, "not running"), (HomeAssistantError("x", code="unknown_command"), "too old")],
)
async def test_if_hacs_does_not_let_go_somebody_is_told(
    targets: Targets,
    source: Path,
    hacs: Hacs,
    hass: Hass,
    answer,
    said: str,  # noqa: F811
) -> None:
    hass.answer = answer
    keep(targets)
    put(source, targets)
    assert said in (await hacs.take_over("7")).note


async def test_a_card_is_served_from_its_new_address(
    tmp_path: Path,
    targets: Targets,
    hacs: Hacs,
    hass: Hass,  # noqa: F811
) -> None:
    """HACS serves cards itself, at an address that goes with it."""
    card = tmp_path / "card"
    card.mkdir()
    (card / "card.js").write_text("// a card")
    _git(card, "init", "-q", "-b", "main")
    release(card, "v2.0.0")
    there = targets.ha_config_dir / "www" / "community" / "card"
    there.mkdir(parents=True)
    (there / "card.js").write_text("// a card")
    (there / "card.js.gz").write_bytes(b"")  # HACS makes one of each
    keep(targets, full_name="card", category="lovelace", version_installed="v2.0.0", domain=None)
    done = await hacs.take_over("7")
    assert done.modified == []
    assert [r["url"] for r in hass.resources] == ["/local/community/card/card.js?v=v2.0.0"]
