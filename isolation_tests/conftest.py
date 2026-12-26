"""A guest in a process of its own for each test. Needs a Unix."""

from __future__ import annotations

import asyncio
import os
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
sys.path[:0] = [str(HELPER), str(Path(__file__).parent)]

from isolation.link import Link, Policy  # noqa: E402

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


def over_tls() -> tuple[ssl.SSLSocket, subprocess.Popen]:
    """As to another machine: TCP, and each side shows the other that it is who it should be."""
    room = Path(tempfile.mkdtemp(prefix="psm-tls-"))
    for who in ("host", "guest"):
        subprocess.run(
            ["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
             "-nodes", "-days", "2", "-subj", f"/CN={who}", "-addext", f"subjectAltName=DNS:{who}",
             "-keyout", room / f"{who}.key", "-out", room / f"{who}.crt"],
            check=True, capture_output=True,
        )  # fmt: skip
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
    return context.wrap_socket(plain, server_side=True), process


class Guest:
    def __init__(self, link: Link, process: subprocess.Popen) -> None:
        self.link, self.process = link, process
        self.lost: list[str] = []

    async def __call__(self, name: str, *args):
        """Call a function over there without standing still for it."""
        function = await self.link.fetch_async("guest_code", name)
        from isolation.link import _INVOKE

        return await self.link._ask_async(_INVOKE, function._psm_id, args, {})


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
        options.setdefault("deadline", 1.0)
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
