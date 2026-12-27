"""The list of what extensions reach of Home Assistant, and what helps to keep it (tools/review.py).

With a Home Assistant of a few lines, for what matters is what is noticed of a change to it."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import review  # noqa: E402
from isolation import reviewed, trace  # noqa: E402

from psm import permissions  # noqa: E402
from psm.compare import on_the_list  # noqa: E402

CAMERA = '''
"""Cameras."""
from homeassistant.core import HomeAssistant
from .files import keep

async def async_get_image(hass: HomeAssistant, entity_id: str) -> bytes:
    """One picture."""
    picture = hass.states.get(entity_id)
    keep(picture)
    return picture

class CameraEntity:
    @property
    def brand(self) -> str:
        return "x"
'''
FILES = """
def keep(what):
    return _write(what)

def _write(what):
    return what
"""
CORE = '''
from collections.abc import Callable

class StateMachine:
    def __init__(self) -> None:
        self._all: dict[str, str] = {}

    def get(self, name: str) -> str:
        return self._all.get(name)

class ServiceRegistry:
    async def async_call(self, domain, service, data=None):
        """Do it."""

class HomeAssistant:
    def __init__(self) -> None:
        self.states = StateMachine()
        self.services = ServiceRegistry()

    def run(self, job: Callable[[], None]) -> None:
        job()
'''
SERVICES = """
from homeassistant.core import HomeAssistant
SERVICE_LOOK = "look"

async def look(call):
    return 1

async def async_setup(hass: HomeAssistant, config):
    hass.services.async_register("camera", SERVICE_LOOK, look)
    for name, does in (("one", look), ("two", look)):
        hass.services.async_register("camera", name, does)
"""


@pytest.fixture
def house(tmp_path: Path) -> Path:
    write(tmp_path, {
        "__init__.py": "", "const.py": 'MAJOR_VERSION: Final = 2030\nMINOR_VERSION: Final = 1\n'
        'PATCH_VERSION: Final = "0"\n',
        "core.py": CORE, "helpers/__init__.py": "", "components/__init__.py": "",
        "components/camera/__init__.py": CAMERA + SERVICES, "components/camera/files.py": FILES,
        "components/camera/manifest.json": "{}",
        "components/camera/services.yaml": "look:\n  fields: {}\n",
    })  # fmt: skip
    return tmp_path


def write(root: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        path = root / "homeassistant" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


GET = "homeassistant.components.camera:async_get_image"


@pytest.fixture
def listed(house: Path, tmp_path: Path, monkeypatch) -> dict[str, Any]:
    """What somebody has accepted in that house."""
    whole = {
        "home_assistant": ["2030.1.0"], "approved": True,
        "functions": {"homeassistant.components.camera": {"async_get_image": []}},
        "here": {}, "by_name": {}, "changed": {}, "kept": [], "behind_actions": {},
        "provided": [], "only_with": {},
        "entities": ["homeassistant.components.camera.CameraEntity"],
        "members": {"homeassistant.core.StateMachine": {"get": []},
                    "homeassistant.components.camera.CameraEntity": {"brand": []}},
        "actions": {"camera": {n: {"code": []} for n in ("look", "one", "two")}},
    }  # fmt: skip
    monkeypatch.setattr(reviewed, "LIST", tmp_path / "reviewed.json")
    monkeypatch.setattr(review, "REFUSED", tmp_path / "refused.json")
    review.write(reviewed.LIST, whole)
    review.write(review.REFUSED, {k: {} for k in review.KINDS})
    review.accept(house, [], True, False)
    review.refuse(house, ["--rest"])
    fine, report = review.compare(house, None)
    assert fine, report
    return json.loads(reviewed.LIST.read_text("utf-8"))


def change(house: Path, name: str, old: str, new: str) -> None:
    path = house / "homeassistant" / name
    text = path.read_text("utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")


def test_how_it_looks_makes_no_difference(house: Path, listed) -> None:
    change(house, "components/camera/files.py", "    return _write(what)",
           "    # and then\n    return (\n        _write(\n            what)\n    )")  # fmt: skip
    change(house, "components/camera/__init__.py", '"""One picture."""', '"""Another text."""')
    change(house, "components/camera/__init__.py", "entity_id: str) -> bytes", "entity_id)")
    assert review.compare(house, None)[0]


def test_a_change_deeper_down_is_noticed_and_shown(house: Path, listed, tmp_path: Path) -> None:
    before = tmp_path / "before"
    shutil.copytree(house / "homeassistant", before / "homeassistant")
    change(house, "components/camera/files.py", "    return what",
           "    open('/config/x', 'w').write(what)\n    return what")  # fmt: skip
    fine, report = review.compare(house, before)
    assert not fine and "## New: 0" in report and "## Changed: 1 of" in report
    assert "### New risks: 1" in report
    assert f"**files: builtins.open in camera.files._write**, behind 1: `{GET}`" in report
    assert "+    open('/config/x', 'w').write(what)" in report
    review.accept(house, [], True, False)  # somebody has looked at it
    assert review.compare(house, None)[0] and review.compare(before, None)[0], "both are known"


def test_what_is_new_is_told_apart(house: Path, listed) -> None:
    change(house, "core.py", "    def get(self", "    def dump(self, path):\n"
           "        open(path, 'w')\n\n    def get(self")  # fmt: skip
    change(house, "components/camera/files.py", "def keep(what):",
           "def erase(path):\n    import os\n    os.unlink(path)\n\ndef keep(what):")  # fmt: skip
    change(house, "components/camera/services.yaml", "look:", "save:\n  fields: {}\nlook:")
    fine, report = review.compare(house, None)
    new, _, changed = report.partition("## Changed")
    assert not fine and "## New: 3" in new and changed.startswith(": 0")
    for item in ("homeassistant.core:StateMachine.dump", "action:camera.save",
                 "homeassistant.components.camera.files:erase"):  # fmt: skip
        assert f"`{item}`" in new
    assert "files: os" in new
    review.refuse(house, ["--rest"])
    assert review.compare(house, None)[0], "and that it is refused has been written down"
    assert "dump" not in str(json.loads(reviewed.LIST.read_text("utf-8")))


def test_somebody_has_to_be_able_to_look_at_what_is_handed_out(house: Path, listed) -> None:
    """A function that is fine to call gives something of a class that nobody has thought of."""
    change(house, "components/camera/__init__.py", "-> bytes:", "-> Picture:")
    change(house, "components/camera/__init__.py", "class CameraEntity:",
           "class Picture:\n    def __init__(self):\n        self.content = b''\n\n"
           "    def keep(self, path):\n        open(path, 'w')\n\n\n"
           "class CameraEntity:")  # fmt: skip
    fine, report = review.compare(house, None)
    assert not fine and "## New: 2" in report
    picture = "homeassistant.components.camera:Picture"
    assert f"`{picture}.content`" in report and f"`{picture}.keep`" in report
    review.accept(house, [f"{picture}.content"], False, False)
    review.refuse(house, ["--rest"])
    assert review.compare(house, None)[0]
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    assert whole["members"]["homeassistant.components.camera.Picture"] == {"content": None}
    # One that goes over as a copy is there with all that it has.
    change(house, "components/camera/__init__.py", "class Picture:",
           "class Kind(StrEnum):\n    A = 'a'\n\n\nclass Picture:")  # fmt: skip
    change(house, "components/camera/__init__.py", "def brand(self) -> str:",
           "def brand(self) -> Kind:")  # fmt: skip
    assert review.compare(house, None)[0]


def test_more_on_the_list_is_no_change_to_the_rest(house: Path, listed, tmp_path: Path) -> None:
    """Of what is on the list, each has a fingerprint of its own and is no part of the others."""
    other = tmp_path / "other"
    shutil.copytree(house, other)
    change(other, "components/camera/files.py", "return what", "return [what]")
    review.accept(other, [], True, False)
    here, there = (reviewed.look(trace.Source(r), json.loads(reviewed.LIST.read_text("utf-8")))[
        "prints"] for r in (house, other))  # fmt: skip
    image = "homeassistant.components.camera:async_get_image"
    assert here[image] != there[image]
    review.accept(house, ["homeassistant.components.camera.files:keep"], False, False, [other])
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    known = whole["functions"]["homeassistant.components.camera"]["async_get_image"]
    assert not {here[image], there[image]} & set(known) and len(known) == 1, "it no longer matters"
    assert len(whole["functions"]["homeassistant.components.camera.files"]["keep"]) == 2
    assert review.compare(house, None)[0] and review.compare(other, None)[0]
    # And what nobody has looked at does not get in that way.
    change(house, "components/camera/__init__.py", "keep(picture)", "keep([picture])")
    review.accept(house, ["homeassistant.core:StateMachine.get"], False, False, [other])
    assert not review.compare(house, None)[0]


def test_something_that_moves_is_still_the_same(house: Path, listed) -> None:
    """Which happens to half of it at a time. A second one of the same name is another matter."""
    entity = CAMERA[CAMERA.index("class CameraEntity") :]
    change(house, "components/camera/__init__.py", entity, "from .entity import CameraEntity\n")
    write(house, {"components/camera/entity.py": entity})
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    moved, gone = reviewed.places(trace.Source(house), whole)
    was, now = "homeassistant.components.camera", "homeassistant.components.camera.entity"
    assert (moved, gone) == ({f"{was}:CameraEntity": f"{now}:CameraEntity"}, [])
    assert review.compare(house, None)[0]
    assert f"{now}.CameraEntity" in reviewed.Reviewed(moved).entities
    assert reviewed.Reviewed(moved).members[f"{now}.CameraEntity"] == {"brand"}
    write(house, {"components/camera/other.py": entity})
    assert reviewed.places(trace.Source(house), whole)[1] == [f"{was}:CameraEntity"]


def test_what_was_looked_at_where_it_is_now_stays_as_it_is(house: Path, listed) -> None:
    """A class of which there were two, or which was in one place in one version and in another in
    the next. Each has its own entry, and then the first is gone."""
    entity = CAMERA[CAMERA.index("class CameraEntity") :]
    change(house, "components/camera/__init__.py", entity, "from .entity import CameraEntity\n")
    write(house, {"components/camera/entity.py": entity})
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    was, now = "homeassistant.components.camera", "homeassistant.components.camera.entity"
    whole["members"][f"{now}.CameraEntity"] = {"model": None}
    whole["behind_actions"] |= {f"{was}:CameraEntity.go": [], f"{was}:CameraEntityToo.go": []}
    whole["only_with"] = {f"{was}.CameraEntity": "see"}
    reviewed.LIST.write_text(json.dumps(whole), "utf-8")
    moved, _gone = reviewed.places(trace.Source(house), whole)
    assert moved == {f"{was}:CameraEntity": f"{now}:CameraEntity"}
    found = reviewed.Reviewed(moved)
    assert found.members[f"{now}.CameraEntity"] == {"model"}, "neither lost nor added to"
    assert f"{now}.CameraEntity" not in found.entities, "which it was not found fit for there"
    assert f"{now}:CameraEntity.go" in found.behind_actions
    assert f"{now}:CameraEntityToo.go" not in found.behind_actions, "that did not move"
    assert found.only_with[f"{now}.CameraEntity"] == "see", "and still not for everybody"


def test_what_cannot_be_followed_is_said(house: Path) -> None:
    """That is not the same as nothing having been found."""
    write(house, {"components/camera/odd.py": """
import importlib
from homeassistant.setup import async_setup_component

async def by_name(hass, thing, what):
    getattr(thing, what)()
    await hass.services.async_call(thing.domain, "x")
    thing.go()

def loads(name):
    return importlib.import_module(name)

def calls(job):
    job()

def tells(entry_password):
    return entry_password
"""})  # fmt: skip
    source = trace.Source(house)
    found = source.follow(["homeassistant.components.camera.odd:by_name"])
    assert any("getattr(thing, what)" in u for u in found.untraced)
    assert any("thing.go" in u and "given" in u for u in found.untraced)
    assert "calls an action" in str(found.risks["orders"])
    for name, kind in (("loads", "commands"), ("calls", "given"), ("tells", "credentials")):
        assert kind in source.follow([f"homeassistant.components.camera.odd:{name}"]).risks


def test_the_code_behind_an_action_is_found(house: Path) -> None:
    source = trace.Source(house)
    look = "homeassistant.components.camera:look"
    found = source.actions("camera")
    assert found.keys() == {"look", "one", "two"} and found["look"] == [look]
    # Those that are registered in a loop go by the function that does that, and leads to them.
    assert all(look in source.follow(refs).functions for refs in found.values())


def test_the_list_that_goes_out_is_whole() -> None:
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    refused = json.loads(review.REFUSED.read_text("utf-8"))
    for kind in review.KINDS:
        for where, names in refused[kind].items():
            assert not set(names) & on_the_list(whole, kind, where), where
    listed = reviewed.Reviewed()
    for place in ("homeassistant.components.recorder.util:move_away_broken_database",
                  "homeassistant.helpers.recorder:session_scope"):  # fmt: skip
        module, _, name = place.partition(":")
        assert name not in listed.functions.get(module, ()) and name in refused["functions"][module]
    for domain, action in (("camera", "snapshot"), ("update", "install"), ("mqtt", "dump")):
        assert action not in listed.actions[domain] and action in refused["actions"][domain]
    for domain in ("shell_command", "hassio", "downloader"):
        assert domain not in listed.actions
    assert whole["only_with"] and whole["only_with"].keys() <= whole["members"].keys()
    assert set(whole["only_with"].values()) <= {p.ident for p in permissions.ALL}


def test_somebody_approves_exactly_what_there_is(listed: dict[str, Any]) -> None:
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    assert not review.is_approved(whole), "a yes to something else is none"
    whole["approved"] = review.digest(whole)
    assert review.is_approved(whole)
    more = json.loads(json.dumps(whole))
    more["functions"]["homeassistant.components.camera"]["async_get_stream_source"] = []
    assert not review.is_approved(more)
    [prints] = whole["functions"]["homeassistant.components.camera"].values()
    prints.append("0123456789ab")
    assert not review.is_approved(whole), "nor for other code behind the same name"
