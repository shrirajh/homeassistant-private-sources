"""A guest in a process of its own for each test. Needs a Unix."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import signal
import socket
import ssl
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "private_source_manager/app/psm/companion/psm_reloader"
sys.path[:0] = [str(HELPER), str(HELPER.parents[2]), str(Path(__file__).parent)]

from isolation.link import Link, Policy  # noqa: E402

#: All that there is to be allowed of entities and the like, for tests that are about other things.
_ALL = {"ha": "all", "ext": "all", "rules": [],
        "sens": ["locks", "doors", "cameras", "people", "notes"]}  # fmt: skip
OPEN = {
    "network": {"internet": "all", "lan": "all"},
    "permissions": ["scripts", "assistant", "notify", "mqtt"], "see": _ALL, "control": _ALL,
}  # fmt: skip
if os.geteuid() != 0:
    # Without the rights there is nothing to hold it with, and most tests are not about that.
    OPEN["permissions"].append("unheld")


def opened(access: dict | None = None) -> dict:
    """This, and that as well."""
    access = access or {}
    return {**OPEN, **access,
            "permissions": [*OPEN["permissions"], *access.get("permissions", ())]}  # fmt: skip


SHARED = ("asyncio", "collections", "voluptuous", "homeassistant")

GUEST = f"""
import asyncio, socket, sys
sys.path[:0] = [{str(HELPER)!r}, {str(Path(__file__).parent)!r}]
from isolation.link import Link
import guest_code

async def main():
    over = asyncio.Event()
    guest_code.link = Link(
        socket.socket(fileno=int(sys.argv[1])), host=False, lost=lambda _why: over.set(),
        importable=lambda m: m.partition(".")[0] in {SHARED!r},
    )
    await over.wait()

asyncio.run(main())
"""


def certificate(name: str, room: Path) -> None:
    """One that nobody has signed but itself, for the other side to know it by."""
    import datetime as dt

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    key = ec.generate_private_key(ec.SECP256R1())
    who = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, name)])
    now = dt.datetime.now(dt.UTC)
    made = (
        x509.CertificateBuilder().subject_name(who).issuer_name(who).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now - dt.timedelta(hours=1))
        .not_valid_after(now + dt.timedelta(days=2))
        .add_extension(x509.SubjectAlternativeName([x509.DNSName(name)]), critical=False)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )  # fmt: skip
    (room / f"{name}.crt").write_bytes(made.public_bytes(serialization.Encoding.PEM))
    (room / f"{name}.key").write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )


def over_tls() -> tuple[ssl.SSLSocket, subprocess.Popen]:
    """As to another machine: TCP, and each side shows the other that it is who it should be."""
    room = Path(tempfile.mkdtemp(prefix="psm-tls-"))
    for who in ("host", "guest"):
        certificate(who, room)
    listening = socket.create_server(("127.0.0.1", 0))
    code = GUEST.replace("socket.socket(fileno=int(sys.argv[1]))", "sealed(sys.argv[1:])").replace(
        "async def main():",
        """
def sealed(where):
    import ssl
    port, room = where
    context = ssl.create_default_context(cafile=f"{room}/host.crt")
    context.load_cert_chain(f"{room}/guest.crt", f"{room}/guest.key")
    return context.wrap_socket(socket.create_connection(("127.0.0.1", int(port))), server_hostname="host")

async def main():""",
    )
    process = subprocess.Popen(
        [sys.executable, "-c", code, str(listening.getsockname()[1]), str(room)]
    )
    plain, _ = listening.accept()
    listening.close()
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH, cafile=room / "guest.crt")
    context.verify_mode = ssl.CERT_REQUIRED
    context.load_cert_chain(room / "host.crt", room / "host.key")
    sealed = context.wrap_socket(plain, server_side=True)
    shutil.rmtree(room)
    return sealed, process


@pytest.fixture(scope="session")
def compared_before(tmp_path_factory) -> list[Path]:
    """What the helper finds out about a Home Assistant that its list was not made for. It does so
    once and keeps it, and here that is once for all tests. It reads a good part of the source, which
    takes a small machine longer than a test, and each would start with those of the last ones still
    at work."""
    from isolation import compared

    if compared.is_known(compared.version()):
        return []
    config = tmp_path_factory.mktemp("compared")
    for what in ("moved", "changed"):
        compared._kept(config, what, {})
    found = sorted((config / "psm_isolated").iterdir())
    assert [path.name for path in found] == [".changed.json", ".moved.json"]
    return found


async def until(true, within: float = 30.0) -> None:
    """Wait for something that has to happen. How long that takes says something about the
    computer, and only that it never does says something about the code."""
    async with asyncio.timeout(within):
        while not true():
            await asyncio.sleep(0.005)


class Guest:
    def __init__(self, link: Link, process: subprocess.Popen) -> None:
        self.link, self.process = link, process
        self.lost: list[str] = []

    async def __call__(self, name: str, *args):
        """Call a function over there without standing still for it."""
        function = await self.link.fetch_async("guest_code", name)
        from isolation.link import _INVOKE

        return await self.link._ask_async(_INVOKE, function._psm_id, args, {})

    async def begin(self, name: str, *args) -> asyncio.Task:
        """The same, and it has been sent when this returns. What is asked after it is served
        after it."""
        function = await self.link.fetch_async("guest_code", name)
        from isolation.link import _INVOKE

        asking = self.link._ask_async(_INVOKE, function._psm_id, args, {})
        return asyncio.eager_task_factory(asyncio.get_running_loop(), asking)


@pytest.fixture
async def guest():
    made = []

    def start(*, sealed: bool = False, **options) -> Guest:
        ours, theirs = socket.socketpair()
        if sealed:
            ours.close()
            theirs.close()
            ours, process = over_tls()
        else:
            process = subprocess.Popen(
                [sys.executable, "-c", GUEST, str(theirs.fileno())], pass_fds=[theirs.fileno()]
            )
            theirs.close()

        def lost(why: str) -> None:
            it.lost.append(why)
            process.send_signal(signal.SIGKILL)

        options.setdefault("policy", Policy(modules=("collections",)))
        # So long that only a real standstill gets there. What the deadline does has its own test.
        options.setdefault("deadline", 20.0)
        it = Guest(
            Link(
                ours,
                host=True,
                lost=lost,
                importable=lambda m: m.partition(".")[0] in SHARED,
                **options,
            ),
            process,
        )
        made.append(it)
        return it

    yield start
    for it in made:
        it.link.close("The test is over")
        it.process.wait(5)
    assert not os.environ.get("PSM_NEVER")
    await asyncio.sleep(0)


# --- a real Home Assistant core, with the extension that the module of the test says ---------


@pytest.fixture
def code(tmp_path: Path, request: pytest.FixtureRequest) -> Path:
    """What a manager would have installed: the extension aside, and a stand-in in its place."""
    from psm.isolate import write_stand_in

    domain = request.module.DOMAIN
    code = tmp_path / "isolated" / "custom_components" / domain
    shutil.copytree(
        Path(__file__).parent / request.module.CODE,
        code,
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    write_stand_in(code, tmp_path / "custom_components" / domain, helper="")
    for path in (tmp_path / "custom_components").rglob("*.py"):
        path.write_text(path.read_text().replace("from .isolation", "from isolation"))
    # Here it is the test that does what the helper would do.
    manifest = tmp_path / "custom_components" / domain / "manifest.json"
    about = json.loads(manifest.read_text())
    about["dependencies"].remove("psm_reloader")
    manifest.write_text(json.dumps(about))
    return code.parents[1]


@pytest.fixture
async def hass(tmp_path: Path, code: Path):
    from homeassistant import bootstrap, loader
    from homeassistant.config_entries import ConfigEntries
    from homeassistant.core import HomeAssistant

    hass = HomeAssistant(str(tmp_path))
    hass.config.skip_pip = True
    loader.async_setup(hass)
    hass.config_entries = ConfigEntries(hass, {})
    assert await bootstrap.async_load_base_functionality(hass)
    await hass.async_start()
    yield hass
    await hass.async_stop(force=True)
    for name in [n for n in sys.modules if n.startswith("custom_components")]:
        del sys.modules[name]


@pytest.fixture
async def extension(hass, code: Path, request: pytest.FixtureRequest):
    from isolation import host

    it = host.Extension(
        hass,
        request.module.DOMAIN,
        code,
        # So long that only a real standstill gets there, however busy the computer is.
        silence=60.0,
        deadline=60.0,
        remote=getattr(request.module, "REMOTE", ()),
        access=getattr(request.module, "ACCESS", OPEN),
        environment=lambda room: {"PSM_TEST_ROOM": str(room)},
    )
    yield it
    await it.async_stop()
