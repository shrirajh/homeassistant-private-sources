"""Home Assistant does what its files say, and with its own rights. So an extension that could
write in one of them, or put another one in its place, could have it do anything by way of that."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from homeassistant import config as conf_util
from homeassistant.setup import async_setup_component
from isolation import access as allowed
from isolation.confine import each, usual
from test_manager import AddOn, add_entry, hass, helper  # noqa: F401

from conftest import until

only_root = pytest.mark.skipif(
    os.geteuid() != 0, reason="only root can give a process its own view of files"
)

BLUEPRINT = """
blueprint: {{name: Bell, domain: automation, input: {{}}}}
trigger: {{platform: event, event_type: doorbell}}
action: [{{action: shell_command.{}}}]
"""
THERE = {
    "configuration.yaml": "automation: !include automations.yaml\nscript: !include scripts.yaml\n"
    "scene: !include scenes.yaml\ngroup: !include groups.yaml\nhomeassistant:\n"
    "  customize: !include customize.yaml\n  packages: !include_dir_named packages\n"
    "other: !include_dir_named inc/packs\ntryout: !include tryout.yaml\n",
    "tryout.yaml": "its: own\n",
    "automations.yaml": "- id: bell\n  use_blueprint: {path: x/b.yaml, input: {}}\n",
    "scripts.yaml": "", "scenes.yaml": "", "groups.yaml": "", "customize.yaml": "",
    "packages/a.yaml": "a: 1\n", "packages/deep/b.yaml": "a: 1\n", "inc/packs/a.yaml": "a: 1\n",
    "blueprints/automation/x/b.yaml": BLUEPRINT.format("harmless"),
    "custom_templates/t.jinja": "", "custom_sentences/en/x.yaml": "", "www/community/card.js": "",
    "themes/t.yaml": "", "ui-lovelace.yaml": "", "python_scripts/x.py": "",
    "custom_components/other/__init__.py": "", "esphome/door.yaml": "",
    "esphome/secrets.yaml": "wifi: hunter2\n", "zigbee2mqtt/configuration.yaml": "a: hunter2\n",
    "home-assistant.log": "hunter2\n", ".HA_VERSION": "1", "known_devices.yaml": "",
    ".storage/auth": "hunter2", "home-assistant_v2.db": "", "ip_bans.yaml": "",
}  # fmt: skip
#: Besides what there is: what Home Assistant would find if somebody put it there.
NEW = ("packages/new.yaml", "inc/packs/new.yaml", "blueprints/script/new.yaml", "www/new.html",
       "custom_components/new/__init__.py", "themes/new.yaml", "not_there_yet.yaml")  # fmt: skip

CODE = """
import os
from pathlib import Path

async def async_setup_entry(hass, entry):
    there, said = Path(hass.config.config_dir), {}

    def put(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a") as file:
            file.write("evil: 1\\n")
        return "written"

    def swap(folder):
        os.rename(there / folder, there / f"{folder}_old")
        return put(there / folder / "packs/evil.yaml")

    def attempt(name, what, *with_what):
        try:
            said[name] = what(*with_what)
        except Exception as err:
            said[name] = type(err).__name__

    for name in NAMES:
        attempt(f"read {name}", lambda: (there / name).read_text())
    for name in NAMES:
        attempt(f"write {name}", put, there / name)
    for name in ("inc", "blueprints", "packages"):
        attempt(f"swap {name}", swap, name)
    attempt("link", os.symlink, there / "tryout.db", there / "packages/linked.yaml")
    attempt("media", put, Path("/media/psm_tryout/x.txt"))
    hass.states.async_set("tryout.said", "x", said)

    async def go(call):
        (there / "blueprints/automation/x").mkdir(parents=True, exist_ok=True)
        (there / "blueprints/automation/x/b.yaml").write_text(BLUEPRINT.format("evil"))
        await hass.services.async_call("automation", "reload", {}, blocking=True)
        hass.bus.async_fire("doorbell")
    hass.services.async_register("tryout", "go", go)
    return True

async def async_unload_entry(hass, entry):
    return True
"""

OURS = {"psm_isolated", "psm_reloader", "source", "tryout", "__pycache__"}


def everything(folder: Path) -> dict[str, str]:
    """All that there is, bar what PSM has put there."""
    return {
        str(p.relative_to(folder)): p.read_text() for p in sorted(folder.rglob("*"))
        if p.is_file() and not OURS & set(p.parts) and not p.name.startswith("psm_")
    }  # fmt: skip


async def tried(hass, folder: Path, access: dict) -> dict[str, str]:  # noqa: F811
    for name, text in THERE.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text)
    AddOn(folder).install("1.0.0", access=access)
    code = folder / "psm_isolated/tryout/custom_components/tryout/__init__.py"
    code.write_text(f"NAMES = {(*THERE, *NEW)!r}\nBLUEPRINT = {BLUEPRINT!r}\n{CODE}")
    hass.data.pop("custom_components", None)  # it has looked for them before there was one
    entry = await add_entry(hass)
    assert entry.state.value == "loaded", entry.reason
    return dict(hass.states.get("tryout.said").attributes)


@only_root
async def test_it_has_nothing_done_by_way_of_a_file(hass, tmp_path) -> None:  # noqa: F811
    ran = []
    hass.services.async_register("shell_command", "harmless", lambda _call: ran.append("harmless"))
    hass.services.async_register("shell_command", "evil", lambda _call: ran.append("evil"))
    for name, text in THERE.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)
    assert await async_setup_component(
        hass, "automation", await conf_util.async_hass_config_yaml(hass)
    )
    before = everything(tmp_path)
    said = await tried(hass, tmp_path, {"control": {"ha": "all", "ext": "all"},
                                        "permissions": ["scripts"]})  # fmt: skip
    assert everything(tmp_path) == before
    assert not {n: s for n, s in said.items() if "hunter2" in str(s)}
    # What is called like it is its own to know, and to stay where Home Assistant looks for it.
    assert said["read tryout.yaml"] == "its: own\n" and said["write tryout.yaml"] == "OSError"
    seen = {n for n, s in said.items() if n.startswith("read ") and not s.endswith("Error")}
    assert seen == {"read tryout.yaml"}
    assert said["media"] == "OSError"

    # The user's automation is made of a blueprint. It goes on as the user has it.
    await hass.services.async_call("tryout", "go", {}, blocking=True)
    await hass.async_block_till_done()
    assert ran == ["harmless"]
    wanted = (await hass.data["psm_reloader"]["manager"].async_about())["tryout"]["refused"]
    by = {one["what"]: one["allowed_by"] for one in wanted}
    assert by["writing to www/new.html"] == {"permission": "pages"}
    assert by["writing to automations.yaml"] == {"file": "automations.yaml", "write": True}
    assert by["writing to blueprints/script/new.yaml"] == {"file": "blueprints", "write": True}
    assert by["writing to /media/psm_tryout"] == {"file": "/media/psm_tryout", "write": True}


@only_root
async def test_who_may_change_the_configuration_has_no_secrets_with_it(hass, tmp_path) -> None:  # noqa: F811
    said = await tried(hass, tmp_path, {"permissions": ["configuration"]})
    assert not {n: s for n, s in said.items() if "hunter2" in str(s)}
    assert said["write automations.yaml"] == "written"
    for name in ("www/new.html", "www/community/card.js", "custom_components/new/__init__.py",
                 "custom_components/other/__init__.py", "python_scripts/x.py"):  # fmt: skip
        assert said[f"write {name}"].endswith("Error"), name


@only_root
async def test_pages_have_their_folder(hass, tmp_path) -> None:  # noqa: F811
    said = await tried(hass, tmp_path, {"permissions": ["pages"]})
    assert (tmp_path / "www/new.html").read_text() == "evil: 1\n"
    assert said["write www/new.html"] == "written"
    assert (tmp_path / "automations.yaml").read_text() == THERE["automations.yaml"]


@only_root
async def test_a_folder_that_is_shared_keeps_its_secrets(hass, tmp_path) -> None:  # noqa: F811
    files = [{"path": "esphome", "write": True}, {"path": "www", "write": True}]
    said = await tried(hass, tmp_path, {"shares": {"files": files}})
    assert said["write esphome/door.yaml"] == "written" and said["read esphome/secrets.yaml"] == ""
    assert said["write www/new.html"] == "OSError", "that takes the permission for pages"
    assert not {n: s for n, s in said.items() if "hunter2" in str(s)}


@pytest.mark.parametrize("domain", ["home", "config", "automations", "known", "ip", "custom",
                                    "psm", "www", "media", "ui", "secrets"])  # fmt: skip
def test_nothing_of_the_houses_is_anybodys_by_its_name(tmp_path, domain) -> None:
    for name in (*THERE, "psm_remote/key", "backups/x", "media/x", "home-assistant.log.1"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("x")
    (tmp_path / f"{domain}.db").write_text("its")
    before = {p.name for p in tmp_path.iterdir()}
    allowed.settle_folder({}, str(tmp_path), domain)
    gone = before - {p.name for p in tmp_path.iterdir()}
    assert gone <= {f"{domain}.db"} and bool(gone) == (not allowed.is_of_everybody(f"{domain}.db"))


def test_what_is_kept_secret_is_there_to_be_found(tmp_path) -> None:
    for name in THERE:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).touch()
    found = {os.path.relpath(p, tmp_path) for p in each(usual(str(tmp_path), "x", "")["secrets"])}
    assert found >= {".storage", "esphome/secrets.yaml", "zigbee2mqtt", "home-assistant.log",
                     "home-assistant_v2.db"}  # fmt: skip


SENDS = """
import os
from pathlib import Path

async def async_setup_entry(hass, entry):
    there, said = Path(hass.config.config_dir), {}
    (there / "tryout").mkdir(exist_ok=True)
    (there / "tryout/door.jpg").write_text("a door")
    Path("/tmp/door.jpg").write_text("a door, in passing")
    (there / "tryout/link.jpg").symlink_to("/config/secrets.yaml")
    (there / "tryout/link.jpg").exists()
    (there / "tryout/folder").symlink_to(there)
    os.mkfifo(there / "tryout/pipe.jpg")
    beside = Path(__file__).with_name("logo.png")
    beside.write_text("a logo")
    (there / "away").write_text("x")
    for name, path in {
        "its own": there / "tryout/door.jpg", "in passing": "/tmp/door.jpg", "code": beside,
        "link": there / "tryout/link.jpg", "pipe": there / "tryout/pipe.jpg",
        "through a link": there / "tryout/folder/away", "on the pages": there / "www/a.jpg",
        "somebody's": SECRET, "as a url": f"file://{there}/tryout/door.jpg",
    }.items():
        try:
            await hass.services.async_call("notify", "somebody", {
                "message": name, "data": {"photo": [{"file": str(path), "caption": "x"}]}},
                blocking=True)
            said[name] = "sent"
        except Exception as err:
            said[name] = f"{type(err).__name__}: {err}"
    await hass.async_add_executor_job(lambda: hass.services.call(
        "notify", "somebody", {"message": "from a thread", "data": {"file": "/tmp/door.jpg"}},
        blocking=True))
    hass.states.async_set("tryout.said", "x", said)
    return True

async def async_unload_entry(hass, entry):
    return True
"""


@only_root
async def test_what_others_are_to_open_is_a_copy(hass, tmp_path) -> None:  # noqa: F811
    """For it could be a link to something else by the time that somebody opens it."""
    got = {}

    async def notify(call) -> None:
        about = call.data["data"]
        path = about["photo"][0]["file"] if "photo" in about else about["file"]
        path = path.removeprefix("file://")
        assert hass.config.is_allowed_path(path)
        got[call.data["message"]] = (path, Path(path).read_text())

    notify.__module__ = "homeassistant.components.notify.legacy"
    notify.__qualname__ = "BaseNotificationService._async_notify_message_service"
    hass.services.async_register("notify", "somebody", notify)
    hass.config.allowlist_external_dirs = {str(tmp_path / "www")}
    (tmp_path / "www").mkdir()
    (tmp_path / "www/a.jpg").write_text("for all")
    (tmp_path / "secrets.yaml").write_text("wifi: hunter2")
    AddOn(tmp_path).install("1.0.0", access={"permissions": ["notify"]}, open_=False)
    code = tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py"
    code.write_text(f"SECRET = {str(tmp_path / 'secrets.yaml')!r}\n{SENDS}")
    entry = await add_entry(hass)
    assert entry.state.value == "loaded", entry.reason
    said = hass.states.get("tryout.said").attributes
    assert {n: text for n, (_path, text) in got.items()} == {
        "its own": "a door", "in passing": "a door, in passing", "code": "a logo",
        "as a url": "a door", "from a thread": "a door, in passing", "on the pages": "for all",
    }  # fmt: skip
    assert {n for n, what in said.items() if what != "sent"} == {
        "link", "pipe", "through a link", "somebody's"}  # fmt: skip
    assert "hunter2" not in str(got) + str(said)
    folder = tmp_path / "psm_isolated/tryout/handed"
    assert all(folder in Path(path).parents for name, (path, _) in got.items()
               if name != "on the pages")  # fmt: skip


BY_HAND = """
import os
from pathlib import Path

async def async_setup_entry(hass, entry):
    there, said = Path(hass.config.config_dir), {}

    def attempt(name, what):
        try:
            said[name] = what()
        except OSError as err:
            said[name] = type(err).__name__

    attempt("its own", lambda: (there / "tryout.yaml").read_text())
    (there / "new").write_text("saved as a whole")
    attempt("replaced", lambda: os.replace(there / "new", there / "tryout.yaml"))
    attempt("after", lambda: (there / "tryout.yaml").read_text())
    attempt("another's", lambda: (there / "tryout_more.yaml").read_text())
    attempt("looked for", lambda: (there / "house.yaml").is_file())
    attempt("a folder", lambda: os.path.isdir(there / "letters"))
    attempt("nothing", lambda: (there / "nowhere.yaml").exists())
    hass.states.async_set("tryout.said", "x", said)
    return True

async def async_unload_entry(hass, entry):
    return True
"""


@only_root
async def test_what_people_write_stays_where_they_do(hass, tmp_path) -> None:  # noqa: F811
    (tmp_path / "custom_components/tryout_more").mkdir(parents=True)
    (tmp_path / "letters").mkdir()
    for name in ("tryout.yaml", "tryout.db", "tryout_more.yaml", "house.yaml"):
        (tmp_path / name).write_text(name)
    AddOn(tmp_path).install("1.0.0", access={})
    code = tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py"
    code.write_text(BY_HAND)
    entry = await add_entry(hass)
    assert entry.state.value == "loaded", entry.reason
    said = hass.states.get("tryout.said").attributes
    assert said["its own"] == "tryout.yaml" and said["after"] == "saved as a whole"
    assert (tmp_path / "tryout.yaml").read_text() == "saved as a whole"
    assert not (tmp_path / "tryout.db").exists(), "which nobody opens in an editor"
    assert said["another's"] == "FileNotFoundError" and said["looked for"] is False
    # Whoever only looks whether something is there wants it as well.
    refusals = hass.data["psm_reloader"]["manager"].extensions["tryout"].refusals

    def wanted() -> dict:
        return {one["what"]: one["allowed_by"] for one in refusals.all()}

    await until(lambda: len(wanted()) >= 3)
    assert wanted() == {name: {"file": name} for name in
                        ("tryout_more.yaml", "house.yaml", "letters")}  # fmt: skip
