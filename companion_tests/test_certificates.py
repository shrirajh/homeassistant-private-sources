"""Home Assistant trusts what the add-on keeps: its live connections, without a restart."""

from __future__ import annotations

import ssl
import stat
import sys
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))

from aiohttp import ClientConnectorCertificateError, ClientSession, web  # noqa: E402
from authorities import certificate, fingerprint, pem  # noqa: E402
from homeassistant.core import HomeAssistant  # noqa: E402
from homeassistant.helpers import issue_registry  # noqa: E402
from homeassistant.util import ssl as ha_ssl  # noqa: E402
from test_reloader import add_helper, hass, reloader  # noqa: E402, F401

pytestmark = pytest.mark.asyncio


@pytest.fixture
async def private(tmp_path: Path):
    """(authority, address of a server with a certificate from it)"""
    root, key = certificate("Private root")
    server, server_key = certificate("localhost", signed_by=(root, key), ca=False)
    both = tmp_path / "server.pem"
    both.write_text(pem(server) + pem(server_key))
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    context.load_cert_chain(both)
    app = web.Application()
    app.router.add_get("/", lambda _request: web.Response(text="hello"))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0, ssl_context=context)
    await site.start()
    yield root, f"https://localhost:{site._server.sockets[0].getsockname()[1]}/"
    await runner.cleanup()


def keep(hass: HomeAssistant, *made) -> None:  # noqa: F811
    folder = Path(hass.config.path("psm_certificates"))
    folder.mkdir(exist_ok=True)
    for one in made:
        (folder / f"{fingerprint(one)}.pem").write_text(pem(one))


async def certificates(hass: HomeAssistant):  # noqa: F811
    return sys.modules[(await reloader(hass)).__name__ + ".certificates"]


async def test_a_connection_that_failed_works_from_then_on(hass, private) -> None:  # noqa: F811
    root, address = private
    issue_registry.async_get(
        hass
    ) if "issue_registry" in hass.data else await issue_registry.async_load(hass)
    async with ClientSession() as session:
        for context in (ha_ssl.client_context(), ha_ssl.get_default_context()):
            with pytest.raises(ClientConnectorCertificateError):
                await session.get(address, ssl=context)
        keep(hass, root)
        await add_helper(hass)
        for context in (ha_ssl.client_context(), ha_ssl.get_default_context()):
            async with session.get(address, ssl=context) as answer:
                assert await answer.text() == "hello"
    module = await certificates(hass)
    assert len(module.contexts()) >= 12
    assert list(await module.async_apply(hass, "psm_reloader")) == [fingerprint(root)], (
        "again is fine"
    )


async def test_one_that_did_not_get_in_is_reported(hass, monkeypatch) -> None:  # noqa: F811
    await issue_registry.async_load(hass)
    module = await certificates(hass)
    root, _ = certificate("Unlucky")
    keep(hass, root)
    name = f"certificate_not_trusted_{fingerprint(root)}"

    def changed() -> list:
        raise AttributeError("Home Assistant has moved it")

    real = module.contexts
    monkeypatch.setattr(module, "contexts", changed)
    assert await module.async_apply(hass, "psm_reloader") == {}
    registry = issue_registry.async_get(hass)
    assert registry.async_get_issue("psm_reloader", name).severity == "error"

    monkeypatch.setattr(module, "contexts", real)
    assert list(await module.async_apply(hass, "psm_reloader")) == [fingerprint(root)]
    assert registry.async_get_issue("psm_reloader", name) is None


@pytest.mark.skipif(sys.platform == "win32", reason="there is no such store")
async def test_the_system_has_them_too(hass, tmp_path, monkeypatch) -> None:  # noqa: F811
    await issue_registry.async_load(hass)
    module = await certificates(hass)
    store, ran = tmp_path / "store", tmp_path / "ran"
    store.mkdir()
    (store / "somebody-elses.crt").write_text("x")
    command = tmp_path / "bin" / "update-ca-certificates"
    command.parent.mkdir()
    command.write_text(f"#!/bin/sh\necho once >> {ran}\n")
    command.chmod(command.stat().st_mode | stat.S_IEXEC)
    monkeypatch.setenv("PATH", str(command.parent), prepend=":")
    monkeypatch.setattr(module, "SYSTEM_STORE", store)

    first, second = certificate("First")[0], certificate("Second")[0]
    keep(hass, first, second)
    await module.async_apply(hass, "psm_reloader")
    await module.async_apply(hass, "psm_reloader")
    assert ran.read_text() == "once\n", "only when something has changed"
    assert len(list(store.glob("psm-*.crt"))) == 2

    (Path(hass.config.path("psm_certificates")) / f"{fingerprint(first)}.pem").unlink()
    await module.async_apply(hass, "psm_reloader")
    assert {p.name for p in store.iterdir()} == {
        "somebody-elses.crt",
        f"psm-{fingerprint(second)}.crt",
    }


async def test_a_process_of_its_own_trusts_them_from_the_start(
    hass,  # noqa: F811
    private,
    tmp_path,
    monkeypatch,
):
    import asyncio

    root, address = private
    monkeypatch.delenv("REQUESTS_CA_BUNDLE", raising=False)
    module = await certificates(hass)
    code = (
        "import asyncio, aiohttp; from homeassistant.util.ssl import client_context\n"
        "async def main():\n"
        "    async with aiohttp.ClientSession() as s:\n"
        f"        async with s.get({address!r}, ssl=client_context()) as r: print(await r.text())\n"
        "asyncio.run(main())\n"
    )
    folder = Path(hass.config.path("psm_certificates"))
    assert module.environment(folder, tmp_path) == {}, "nothing to add"
    keep(hass, root)
    import os

    for more, expected in (({}, b""), (module.environment(folder, tmp_path), b"hello")):
        process = await asyncio.create_subprocess_exec(
            sys.executable, "-W", "ignore", "-c", code, env={**os.environ, **more},
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL,
        )  # fmt: skip
        out, _ = await process.communicate()
        assert out.strip() == expected
