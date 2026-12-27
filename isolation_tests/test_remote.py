"""An extension on another machine. That one is a process here, but with files and processes of its
own, and there is nothing between the two but a TCP connection."""

from __future__ import annotations

import asyncio
import os
import re
import secrets
import signal
import stat
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from aiohttp import web
from homeassistant.config_entries import ConfigEntryState
from isolation import agent
from isolation.machines import MachineError, Machines
from test_manager import GRANTED, about, add_entry, add_on, hass, helper  # noqa: F401
from test_packages import aside, shelf  # noqa: F401

from conftest import HELPER, certificate, until

pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.skipif(os.geteuid() != 0, reason="the agent needs to be root"),
]


class There:
    """The agent, started as somebody would."""

    def __init__(self, data: Path, port: int = 0) -> None:
        self.data, self.log = data, data.with_suffix(".log")
        self.process = subprocess.Popen(
            [sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv.pop(1)); "
             "from isolation import agent; agent.main()", str(HELPER), str(data), str(port)],
            stdout=self.log.open("wb"), stderr=subprocess.STDOUT,
        )  # fmt: skip

    async def code(self) -> tuple[int, str]:
        pattern = r"port (\d+) and the code\s+([A-Z2-7-]{40,})"
        await until(lambda: re.search(pattern, self.log.read_text()))
        port, code = re.search(pattern, self.log.read_text()).groups()
        return int(port), code

    def stop(self) -> None:
        self.process.terminate()
        self.process.wait(30)


@pytest.fixture
def there(tmp_path_factory):
    made = There(tmp_path_factory.mktemp("there") / "data")
    yield made
    made.stop()


@pytest.fixture
async def paired(there, tmp_path) -> int:
    port, code = await there.code()
    machines = Machines(tmp_path)
    answer = await asyncio.to_thread(machines.pair, "Garage", "127.0.0.1", port, code)
    assert answer["speaks"] == agent.SPEAKS
    return port


def test_the_code_is_for_people() -> None:
    import tempfile

    folder = Path(tempfile.mkdtemp())
    agent.make_identity(folder, "agent")
    pem = (folder / "agent.crt").read_text()
    code = agent.pairing_code(pem, b"0123456789")
    assert agent.read_code(f" {code.lower()} ") == (agent.fingerprint(pem)[:15], b"0123456789")
    assert (folder / "agent.key").stat().st_mode & 0o77 == 0
    with pytest.raises(ValueError):
        agent.read_code(code[:20])


async def test_only_the_one_with_the_code_is_let_in(there, tmp_path) -> None:
    port, code = await there.code()
    machines = Machines(tmp_path)
    pair = machines.pair
    other = tmp_path / "other"
    agent.make_identity(other, "agent")
    wrong = agent.pairing_code((other / "agent.crt").read_text(), agent.read_code(code)[1])
    with pytest.raises(MachineError, match="Another machine answers"):
        await asyncio.to_thread(pair, "Garage", "127.0.0.1", port, wrong)
    known = agent.pairing_code((there.data / "agent.crt").read_text(), b"x" * 10)
    with pytest.raises(MachineError, match="did not accept"):
        await asyncio.to_thread(pair, "Garage", "127.0.0.1", port, known)
    assert machines.all() == []

    await asyncio.to_thread(pair, "Garage", "127.0.0.1", port, code)
    [garage] = machines.all()
    assert (await asyncio.to_thread(garage.about))["home_assistant"]
    with pytest.raises(MachineError):  # that code has been used
        await asyncio.to_thread(Machines(other).pair, "Mine", "127.0.0.1", port, code)
    stranger = Machines(other)
    agent.make_identity(other / "psm_remote", "home-assistant")
    (other / "psm_remote" / "garage.json").write_text(
        (tmp_path / "psm_remote" / "garage.json").read_text()
    )
    with pytest.raises(MachineError):
        await asyncio.to_thread(stranger.get("Garage").about)


async def test_it_runs_there_and_shows_here(
    hass, add_on, paired, there, tmp_path, monkeypatch  # noqa: F811
) -> None:  # fmt: skip
    monkeypatch.setenv("TZ", "Asia/Tokyo")  # as the Supervisor tells Home Assistant
    add_on.install("1.0.0", machine="Garage")
    entry = await add_entry(hass)
    assert entry.state is ConfigEntryState.LOADED, entry.reason
    found = await about(hass, write="made there", local=True)
    assert found["local"] == "+0900", "the time of the house, and not of that machine"
    assert (found["version"], found["pid"]) == ("1.0.0", 1)
    assert not (tmp_path / "made there").exists(), "its files are there"
    assert (there.data / "extensions/tryout/config/made there").exists()
    manager = hass.data["psm_reloader"]["manager"]
    told = (await manager.async_about())["tryout"]
    assert (told["machine"], told["running"], told["not_confined"]) == ("Garage", True, [])

    add_on.install("2.0.0", machine="Garage")
    await helper().async_reload_integration(hass, "tryout")
    assert (await about(hass))["version"] == "2.0.0"
    assert (there.data / "extensions/tryout/config/made there").exists(), "and stay there"


@pytest.mark.parametrize("machine", [None, "Garage"])
async def test_a_device_that_is_plugged_in_later_is_there(
    machine: str | None,
    hass,
    add_on,
    paired,  # noqa: F811
) -> None:
    device = f"/dev/ttyPSM{secrets.token_hex(4)}"  # of this test, whoever else has the same /dev
    add_on.install("1.0.0", machine=machine, access={"devices": ["serial"]})
    await add_entry(hass)

    async def there() -> bool:
        return (await about(hass, exists=device))["exists"]

    async def becomes(what: bool) -> None:
        async with asyncio.timeout(20):
            while await there() is not what:
                await asyncio.sleep(0.1)

    assert not await there()
    os.mknod(device, stat.S_IFCHR | 0o600, os.makedev(1, 3))
    try:
        await becomes(True)
    finally:
        os.unlink(device)
    await becomes(False)


async def test_certificates_are_trusted_there_by_libraries_too(
    hass,
    add_on,
    paired,
    tmp_path,  # noqa: F811
) -> None:
    kept = tmp_path / "psm_certificates"
    kept.mkdir()
    certificate("mine", tmp_path)
    pem = (tmp_path / "mine.crt").read_text()
    (kept / "mine.pem").write_text(pem)
    add_on.install("1.0.0", machine="Garage")
    await add_entry(hass)
    for name in ("REQUESTS_CA_BUNDLE", "SSL_CERT_FILE"):
        held = (await about(hass, holds=name))["holds"]
        assert pem.strip() in held and held.count("BEGIN CERTIFICATE") > 50, "besides the usual"


async def test_a_page_of_its_is_reached_through_home_assistant(
    hass,
    add_on,
    paired,
    tmp_path,  # noqa: F811
) -> None:
    import aiohttp

    add_on.install("1.0.0", machine="Garage")
    hass.http = HTTP()
    await add_entry(hass)
    await about(hass, page=True)
    extension = hass.data["psm_reloader"]["manager"].extensions["tryout"]
    assert {"/tryout", "/tryout/{rest:.*}"} <= set(hass.http.urls)
    connector = aiohttp.UnixConnector(extension._front._path)
    headers = {"X-PSM-Secret": extension._front.secret, "X-PSM-Signed-In": "1"}
    async with aiohttp.ClientSession(connector=connector) as session:
        for size in (5, 3_000_000):
            async with session.get(f"http://x/tryout/{size}", headers=headers) as answer:
                assert len(await answer.read()) == size


class HTTP:
    """Of the web server of Home Assistant, what an extension meets."""

    def __init__(self) -> None:
        self.urls: list[str] = []
        self.app = web.Application()

    def register_view(self, view) -> None:
        self.urls += [view.url, *view.extra_urls]


async def test_what_happens_to_it_is_known_here(hass, add_on, paired, there, caplog) -> None:  # noqa: F811
    add_on.install("1.0.0", machine="Garage")
    entry = await add_entry(hass)
    extension = hass.data["psm_reloader"]["manager"].extensions["tryout"]
    first = extension.process._pid
    os.kill(first, signal.SIGKILL)
    await until(lambda: extension.runtime is None)
    await until(lambda: "exit -9" in caplog.text)
    await until(lambda: extension.runtime is not None and entry.state is ConfigEntryState.LOADED)
    assert extension.process._pid != first

    # And one that hangs is ended there, once nobody here listens to it any more.
    second = extension.process._pid
    os.kill(second, signal.SIGSTOP)
    extension.link.close("Not responding, say")
    await until(lambda: not Path(f"/proc/{second}").exists())


async def test_the_machine_goes_and_comes_back(hass, add_on, paired, there, caplog) -> None:  # noqa: F811
    add_on.install("1.0.0", machine="Garage")
    entry = await add_entry(hass)
    extension = hass.data["psm_reloader"]["manager"].extensions["tryout"]
    there.stop()
    await until(lambda: extension.runtime is None)
    assert await hass.config_entries.async_reload(entry.entry_id) is False
    assert entry.state is ConfigEntryState.SETUP_RETRY and "Garage" in entry.reason
    again = There(there.data, paired)
    try:
        await until(lambda: re.search("Garage|paired", there.log.read_text()) or True)

        async def up() -> bool:
            await hass.config_entries.async_reload(entry.entry_id)
            return entry.state is ConfigEntryState.LOADED

        async with asyncio.timeout(60):
            while not await up():
                await asyncio.sleep(0.2)
        assert (await about(hass))["version"] == "1.0.0"
    finally:
        await extension.async_stop()
        again.stop()


async def test_one_of_another_version_is_not_used(there, paired, tmp_path) -> None:
    garage = Machines(tmp_path).get("Garage")
    what = {"do": "worker", "domain": "tryout", "config": str(tmp_path), "access": {}, "wanted": [],
            "requirements": [], "home_assistant": "2020.1.0"}  # fmt: skip
    with pytest.raises(MachineError, match=r"needs 2020\.1\.0"):
        await asyncio.to_thread(garage.ask, what, b"")


async def test_its_packages_are_installed_there(hass, add_on, paired, there, shelf) -> None:  # noqa: F811
    """A package from a file, so that nobody has to be reached for it. It is not in ``/tmp``, for of
    that the process which installs it has one of its own."""
    pytest.importorskip("uv")
    import zipfile

    wheel = shelf / "onlythere-1.0-py3-none-any.whl"
    about_it = "onlythere-1.0.dist-info"
    with zipfile.ZipFile(wheel, "w") as archive:
        archive.writestr("onlythere.py", "WORD = 'hello'")
        archive.writestr(
            f"{about_it}/METADATA", "Metadata-Version: 2.1\nName: onlythere\nVersion: 1.0\n"
        )
        archive.writestr(
            f"{about_it}/WHEEL", "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n"
        )
        archive.writestr(f"{about_it}/RECORD", "")
    add_on.install("1.0.0", machine="Garage", requirements=[f"onlythere @ file://{wheel}"])
    await add_entry(hass)
    assert (await about(hass, imports="onlythere"))["imports"] == "hello"
    with pytest.raises(ImportError):
        import onlythere  # noqa: F401


def test_all_of_it_is_one_file(tmp_path) -> None:
    (tmp_path / "agent.pyz").write_bytes(agent.make_bundle())
    done = subprocess.run(
        [sys.executable, str(tmp_path / "agent.pyz"), str(tmp_path / "data"), "nonsense"],
        capture_output=True, text=True, check=False,
    )  # fmt: skip
    assert "invalid literal for int" in done.stderr, "it got as far as the port"


async def test_it_has_what_it_may_know_there(hass, add_on, paired, there, tmp_path) -> None:  # noqa: F811
    """And what it was refused over there is written down here."""
    (tmp_path / "secrets.yaml").write_text("wifi: hunter2\ngate: 1234\n")

    async def said(access: dict) -> dict:
        add_on.install("1.0.0", machine="Garage", access=access)
        code = tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py"
        code.write_text(GRANTED)
        if hass.config_entries.async_entries("tryout"):
            await helper().async_reload_integration(hass, "tryout")
        else:
            await add_entry(hass)
        return dict(hass.states.get("tryout.said").attributes)

    got = await said({"shares": {"secrets": ["gate"]}})
    assert got["secrets"] == {"gate": 1234} and got["its file"] == "+"
    kept = (there.data / "extensions/tryout/config/secrets.yaml").read_text()
    assert "hunter2" not in kept

    got = await said({})
    assert got["secrets"] == "FileNotFoundError" and got["its file"] == "++"
    [extension] = hass.data["psm_reloader"]["manager"].extensions.values()
    await until(lambda: "secrets.yaml" in {one["what"] for one in extension.refusals.all()})
