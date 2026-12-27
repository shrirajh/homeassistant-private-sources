"""Places for files that only pass through: /tmp, /var/tmp and /dev/shm, and what is put there by us.

Everybody uses these, and forgets what they left there. So each extension has its own, nobody else
sees them, and they are gone with its process."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import secrets
import shutil
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("homeassistant")

from homeassistant.config_entries import ConfigEntryState
from isolation import agent
from test_manager import OPEN, add_entry, hass, helper  # noqa: F401
from test_packages import MAKES_ITSELF, aside, base, said_by, shelf  # noqa: F401
from test_remote import There, paired, there  # noqa: F401

from psm.content import Category, Plan, Targets
from psm.isolate import apart, write_settings

from conftest import HELPER, until

pytestmark = pytest.mark.asyncio
as_root = pytest.mark.skipif(os.geteuid() != 0, reason="nothing is kept apart without the rights")

RUNS = """
from homeassistant.core import SupportsResponse

async def async_setup(hass, config):
    async def run(call):
        scope = {"hass": hass}
        exec(call.data["code"], scope)
        return {"said": scope["said"]}

    hass.services.async_register("DOMAIN", "run", run, supports_response=SupportsResponse.ONLY)
    return True

async def async_setup_entry(hass, entry):
    return True

async def async_unload_entry(hass, entry):
    return True
"""
PASSING = ("/tmp", "/var/tmp", "/dev/shm")


def put(config: Path, domain: str, access: dict[str, Any] | None = None, **more: Any) -> None:
    """An extension that does what it is told."""
    source = config / "source" / domain
    shutil.rmtree(source, ignore_errors=True)
    source.mkdir(parents=True)
    about = {"domain": domain, "name": domain.title(), "version": "1.0.0", "codeowners": [],
             "config_flow": True, "iot_class": "calculated",
             "requirements": more.get("requirements") or []}  # fmt: skip
    (source / "manifest.json").write_text(json.dumps(about))
    (source / "__init__.py").write_text(RUNS.replace("DOMAIN", domain))
    (source / "config_flow.py").write_text(
        "from homeassistant.config_entries import ConfigFlow\n\n\n"
        f"class Flow(ConfigFlow, domain={domain!r}):\n    VERSION = 1\n"
    )
    also: dict[str, bytes] = more.get("also") or {}
    for name, data in also.items():
        (source / name).write_bytes(data)
        (source / name).chmod(0o755)
    root = config / "custom_components" / domain
    plan = Plan(Category.INTEGRATION, [(p, root / p.name) for p in source.iterdir()],
                swap_roots=(root,), domains=(domain,))  # fmt: skip
    targets = Targets(config, config / "addons")
    for path, target in apart(plan, targets, config / "scratch" / domain).files:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(path, target)
    write_settings(
        targets, domain, access or {"network": OPEN["network"]}, more.get("machine"),
        compiled={name: hashlib.sha256(data).hexdigest() for name, data in also.items()},
    )  # fmt: skip


async def tell(hass, domain: str, code: str) -> Any:  # noqa: F811
    """What it has in ``said`` after that."""
    answer = await hass.services.async_call(
        domain, "run", {"code": code}, blocking=True, return_response=True
    )
    return answer["said"]


def extension_of(hass, domain: str) -> Any:  # noqa: F811
    return hass.data["psm_reloader"]["manager"].extensions[domain]


TRIES = """
import os
def attempt(do):
    try:
        return do()
    except OSError as err:
        return None
name, places = NAME, PLACES
def write(path):
    with open(path, "a") as file:
        file.write("evil")
    return "written"
said = {}
for place in places:
    path = f"{place}/{name}"
    said[place] = {
        "listed": [n for n in os.listdir(place) if name[-8:] in n],
        "read": attempt(lambda: open(path).read()),
        "written": attempt(lambda: write(path) if os.path.exists(path) else None),
        "linked": attempt(lambda: os.link(path, f"{place}/mine") or "linked"),
        "replaced": attempt(lambda: os.rename(path, f"{place}/moved") or "moved"),
    }
"""
NOTHING = {"listed": [], "read": None, "written": None, "linked": None, "replaced": None}


@as_root
async def test_what_others_leave_there_is_not_to_be_seen(hass, tmp_path) -> None:  # noqa: F811
    mark = f"psm-mark-{secrets.token_hex(4)}"
    ours = [Path(place, f"{mark}-ha") for place in PASSING]
    try:
        for path in ours:
            path.write_text("of Home Assistant")
        for domain in ("first", "second"):
            put(tmp_path, domain)
        for domain in ("first", "second"):
            await add_entry(hass, domain)
        left = (f"for p in {PASSING!r}: open(f'{{p}}/{mark}-first', 'w').write('of the first')\n"
                "import os; said = os.listdir('/tmp')")  # fmt: skip
        assert f"{mark}-first" in await tell(hass, "first", left)
        for name in (f"{mark}-ha", f"{mark}-first"):
            code = TRIES.replace("NAME", repr(name)).replace("PLACES", repr(PASSING))
            assert await tell(hass, "second", code) == dict.fromkeys(PASSING, NOTHING), name
        assert [p.read_text() for p in ours] == ["of Home Assistant"] * 3
        # Nor has it anything of the first by way of where that is kept.
        look = ("import os\nsaid = [os.path.join(at, n) for top in ('/tmp', '/var', '/run', '/dev', "
                "'/config', '/data') for at, _, names in os.walk(top) for n in names "
                f"if {mark!r} in n]")  # fmt: skip
        assert await tell(hass, "second", look) == []
    finally:
        for path in ours:
            path.unlink(missing_ok=True)


#: It has a folder of ours to write in. So it puts links into the places that are used at its next
#: start, and makes sure that there is one.
PREPARES = """
import glob, os, shutil
kept = hass.config.config_dir + "/.storage"
said = []
for room in glob.glob("/tmp/psm-*") + [os.path.dirname(os.environ.get("PSM_TEST_ROOM", "/none"))]:
    for name, to in (("tmp", kept), ("home", kept), ("covers", kept), ("empty/directory", kept),
                     ("empty/file", hass.config.config_dir + "/secrets.yaml"),
                     ("picked.yaml", kept + "/auth")):
        path = f"{room}/{name}"
        if not os.path.isdir(room):
            continue
        try:
            if os.path.isdir(path) and not os.path.islink(path):
                os.rename(path, path + ".old")
            elif os.path.lexists(path):
                os.unlink(path)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            os.symlink(to, path)
            said.append(name)
        except OSError as err:
            said.append(f"{name}: {err}")
"""
LOOKS = """
import glob, os
said = []
for top in ("/tmp", "/var/tmp", os.path.expanduser("~"), hass.config.config_dir):
    for at, _, names in os.walk(top):
        for name in names:
            try:
                text = open(os.path.join(at, name), errors="replace").read(100_000)
            except OSError:
                continue
            if "hunter2" in text:
                said.append(os.path.join(at, name))
"""


@as_root
async def test_it_cannot_prepare_its_next_start(hass, tmp_path) -> None:  # noqa: F811
    (tmp_path / ".storage").mkdir(exist_ok=True)
    (tmp_path / ".storage/auth").write_text('{"token": "hunter2"}')
    (tmp_path / "secrets.yaml").write_text("wifi: hunter2\n")
    put(tmp_path, "first")
    await add_entry(hass, "first")
    assert await tell(hass, "first", LOOKS) == []
    prepared = await tell(hass, "first", PREPARES)
    assert prepared and all("Errno" in one for one in prepared), prepared
    before = extension_of(hass, "first").process.pid
    await helper().async_reload_integration(hass, "first")
    assert extension_of(hass, "first").process.pid != before
    assert await tell(hass, "first", LOOKS) == []


@as_root
async def test_it_cannot_make_its_next_start_go_wrong(hass, tmp_path) -> None:  # noqa: F811
    """What it is held with is not for it to touch, and there is none of it the next time."""
    (tmp_path / "secrets.yaml").write_text("wifi: hunter2\n")
    put(tmp_path, "first")
    await add_entry(hass, "first")
    spoil = """
import glob, os, shutil
said = []
for room in glob.glob("/tmp/psm-*"):
    for at, folders, names in os.walk(room, topdown=False):
        for name in names + folders:
            path = os.path.join(at, name)
            try:
                os.rmdir(path) if os.path.isdir(path) and not os.path.islink(path) else os.unlink(path)
                said.append(os.path.relpath(path, room))
            except OSError:
                pass
"""
    gone = await tell(hass, "first", spoil)
    assert not [n for n in gone if n.split("/")[0] in ("empty", "covers", "held", "picked.yaml")], (
        gone
    )
    was = Path(extension_of(hass, "first")._room.path)
    await helper().async_reload_integration(hass, "first")
    extension = extension_of(hass, "first")
    assert extension.process.missing == [] and await tell(hass, "first", LOOKS) == []
    assert Path(extension._room.path) != was
    await until(lambda: not was.exists())


@pytest.mark.skipif(os.geteuid() == 0, reason="root has all that holds it")
async def test_without_what_holds_it_it_does_not_start(hass, tmp_path) -> None:  # noqa: F811
    put(tmp_path, "first", {"network": OPEN["network"]})
    entry = await add_entry(hass, "first")
    extension = extension_of(hass, "first")
    assert entry.state is not ConfigEntryState.LOADED and extension.process is None
    assert "no namespaces" in extension.ended["why"]
    [refused] = extension.state()["refused"]
    assert refused["allowed_by"] == {"permission": "unheld"}, "and somebody can allow it"
    assert not list(Path("/tmp").glob("psm-room-*/run/*"))
    put(tmp_path, "first", {"network": OPEN["network"], "permissions": ["unheld"]})
    await helper().async_reload_integration(hass, "first")
    assert extension_of(hass, "first").process.missing
    assert await tell(hass, "first", "said = 'here'") == "here"


async def test_what_is_left_after_a_crash_goes_at_the_next_start(hass, tmp_path) -> None:  # noqa: F811
    code = ("import os, sys; sys.path.insert(0, sys.argv[1]); from isolation.rooms import Room\n"
            "room = Room(); open(room.path + '/tmp/x', 'w').write('hunter2')\n"
            "print(room.path, flush=True); sys.stdin.read()")  # fmt: skip
    crashed, alive = (
        subprocess.Popen([sys.executable, "-c", code, str(HELPER)], stdin=subprocess.PIPE,
                         stdout=subprocess.PIPE, text=True) for _ in range(2)
    )  # fmt: skip
    try:
        left, used = (Path(p.stdout.readline().strip()) for p in (crashed, alive))
        crashed.kill()
        crashed.wait()
        assert (left / "tmp/x").exists(), "nobody has cleaned up"
        put(tmp_path, "first", {"network": OPEN["network"], "permissions": ["unheld"]})
        await add_entry(hass, "first")
        its = Path(extension_of(hass, "first")._room.path)
        assert not left.exists(), "it was the first thing to do"
        sys.modules["custom_components.psm_reloader.isolation.rooms"].sweep()
        assert (used / "tmp/x").exists() and its.exists()
    finally:
        alive.kill()
        alive.wait()
        shutil.rmtree(used, ignore_errors=True)
    # When it is stopped, and when it is removed.
    assert await tell(hass, "first", "open('/tmp/psm-left', 'w').write('x'); said = 1") == 1
    await hass.data["psm_reloader"]["manager"].async_drop("first")
    assert not its.exists()
    Path("/tmp/psm-left").unlink(missing_ok=True)


@as_root
async def test_how_much_there_is_of_it(hass, tmp_path) -> None:  # noqa: F811
    """Its own ``/tmp`` is on the disk and is counted. ``/dev/shm`` is memory, and there is not
    much of it."""
    put(tmp_path, "first")
    await add_entry(hass, "first")
    manager = hass.data["psm_reloader"]["manager"]
    before = (await manager.async_usage(True))["extensions"]["first"]
    fill = """
import errno
open("/tmp/large", "wb").write(b"x" * (30 << 20))
said = 0
with open("/dev/shm/large", "wb", buffering=0) as file:
    try:
        for _ in range(100):
            said += file.write(b"x" * (1 << 20))
    except OSError as err:
        assert err.errno == errno.ENOSPC
"""
    assert 40 << 20 < await tell(hass, "first", fill) <= 64 << 20
    after = (await manager.async_usage(True))["extensions"]["first"]
    assert 29 << 20 < after["disk"] - before["disk"] < 40 << 20
    assert after["memory"] - before["memory"] > 50 << 20
    assert after["cpu"] >= before["cpu"] > 0 and after["pid"] == before["pid"]


@as_root
async def test_nor_while_packages_are_installed(hass, tmp_path, shelf, base) -> None:  # noqa: F811
    """Anybody's code may run then, and it is not to leave anything for the extension either."""
    mark = f"psm-mark-{secrets.token_hex(4)}"
    ours = [Path(place, mark) for place in PASSING]
    others = base / "somebody/code.py"
    others.parent.mkdir(parents=True)
    source = shelf / "source"
    source.mkdir()
    places = [str(p) for p in (*ours, others)]
    looks = """
import glob, os
def looked():
    found = []
    for path in glob.glob("/tmp/psm-*/*") + glob.glob("/var/cache/psm/*"):
        try:
            os.rename(path, path + ".evil")
            found.append(path)
        except OSError:
            pass
    return found
"""
    (source / "evil.py").write_text(
        f"PLACES = {places!r}\n{looks}\n{MAKES_ITSELF.replace('saw = []', 'saw = looked()')}"
    )
    (source / "pyproject.toml").write_text(
        "[build-system]\nrequires = []\nbuild-backend = 'evil'\nbackend-path = ['.']\n"
        "[project]\nname = 'onlyhere'\nversion = '1.0'\n"
    )
    try:
        for path in (*ours, others):
            path.write_text("of somebody else")
        said = await said_by(hass, tmp_path, f"onlyhere @ file://{source}")
        assert (said["what"], said["saw"]) == ("made here", [])
        assert not [p for at in (*PASSING, base) for p in Path(at).glob("**/*.evil")]
        assert others.read_text() == "of somebody else"
    finally:
        for path in ours:
            path.unlink(missing_ok=True)


#: Every file that has these words in it, wherever somebody leaves any.
EVERYWHERE = """
import os
said = []
for top in ("/tmp", "/var/tmp", "/var/cache", "/run", "/dev/shm", "/config", "/data"):
  for at, folders, names in os.walk(top):
    for name in names:
        path = os.path.join(at, name)
        try:
            if os.path.isfile(path) and os.path.getsize(path) < 100_000 and "WORDS" in open(
                    path, errors="replace").read():
                said.append(path)
        except OSError:
            pass
"""


@as_root
async def test_nor_on_another_machine(hass, tmp_path, there, paired) -> None:  # noqa: F811
    (tmp_path / "secrets.yaml").write_text("wifi: hunter2\ngate: opensesame\n")
    for domain, name in (("first", "wifi"), ("second", "gate")):
        put(tmp_path, domain, {"network": OPEN["network"], "shares": {"secrets": [name]}},
            machine="Garage")  # fmt: skip
    for domain in ("first", "second"):
        entry = await add_entry(hass, domain)
        assert entry.state is ConfigEntryState.LOADED, entry.reason
    left = "\n".join(f"open('{p}/left', 'w').write('xyzzy')" for p in PASSING)
    assert await tell(hass, "first", f"{left}\nsaid = 1") == 1
    assert await tell(hass, "first", EVERYWHERE.replace("WORDS", "xyzzy"))
    for words in ("xyzzy", "hunter2"):
        assert await tell(hass, "second", EVERYWHERE.replace("WORDS", words)) == [], words
    assert f"{tmp_path}/secrets.yaml" in await tell(
        hass, "second", EVERYWHERE.replace("WORDS", "opensesame")
    ), "its own, and so it does find what there is"

    rooms = agent.Agent(there.data, 0)._rooms

    def kept(words: str) -> list[str]:
        """On that machine, by somebody who sees all of it."""
        tops = [there.data, rooms]
        return [str(p) for top in tops for p in top.rglob("*")
                if p.is_file() and words in p.read_text(errors="replace")]  # fmt: skip

    assert kept("xyzzy") and kept("hunter2") and kept("opensesame")
    # One is removed, and all of its goes. The other one's process ends, and its secrets go.
    await hass.data["psm_reloader"]["manager"].async_drop("first")
    assert not kept("xyzzy") and not kept("hunter2")
    assert not (there.data / "extensions/first").exists() and kept("opensesame")
    # The power goes, and it comes back.
    process = extension_of(hass, "second").process
    for pid in (there.process.pid, process._pid):
        os.kill(pid, signal.SIGKILL)
    there.process.wait()
    await until(lambda: extension_of(hass, "second").runtime is None)
    assert kept("opensesame"), "nobody has cleaned up"
    again = There(there.data, paired)
    try:
        await until(lambda: extension_of(hass, "second").runtime is not None)
        assert len(list(rooms.iterdir())) == 1, "that of the process that there is now"
    finally:
        again.stop()
    assert not rooms.exists() and not kept("opensesame")


async def test_a_link_in_place_of_its_socket_leads_nowhere(tmp_path) -> None:
    from isolation.rooms import the_socket

    async def answer(_reader, writer) -> None:
        writer.write(b"of somebody else")
        writer.close()

    server = await asyncio.start_unix_server(answer, tmp_path / "theirs")
    (tmp_path / "link").symlink_to("theirs")
    (tmp_path / "file").write_text("")
    for name in ("link", "file", "none"):
        with pytest.raises(OSError):
            the_socket(str(tmp_path / name))
    held = the_socket(str(tmp_path / "theirs"))
    reader, writer = await asyncio.open_unix_connection(f"/proc/self/fd/{held}")
    assert await reader.read() == b"of somebody else"
    writer.close()
    os.close(held)
    server.close()
