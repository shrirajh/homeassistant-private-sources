"""Home Assistant's end of running extensions on other machines. See ``agent``."""

from __future__ import annotations

import asyncio
import base64
import contextlib
import functools
import json
import re
import socket
import ssl
import tempfile
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

from . import agent, tls

FOLDER: Final = "psm_remote"  # in the configuration directory
_CONNECT: Final = 10.0
#: The first time, packages are installed there.
_START: Final = 600.0


class MachineError(Exception):
    """It is not there, or does not do what it was asked for."""


class Machine:
    def __init__(self, folder: Path, name: str, address: str, port: int, certificate: str) -> None:
        self._folder = folder
        self.name, self.address, self.port, self.certificate = name, address, port, certificate

    def as_dict(self) -> dict[str, Any]:
        return {"name": self.name, "address": self.address, "port": self.port}

    def _context(self) -> ssl.SSLContext:
        """It is known by its certificate, and not by its name or address."""
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        context.check_hostname = False
        context.load_verify_locations(cadata=self.certificate)
        context.load_cert_chain(self._folder / "home-assistant.crt",
                                self._folder / "home-assistant.key")  # fmt: skip
        return context

    def ask(self, what: dict[str, Any], more: bytes = b"", *, patience: float = _CONNECT
            ) -> tuple[ssl.SSLSocket, dict[str, Any]]:  # fmt: skip
        """In a thread. Answers with the connection as well, for that may go on."""
        try:
            plain = socket.create_connection((self.address, self.port), _CONNECT)
            plain.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sealed = self._context().wrap_socket(plain)
            sealed.settimeout(patience)
            agent.send(sealed, what, more)
            answer, _ = agent.receive(sealed)
        except (OSError, ValueError) as err:
            tls.forget_errors()
            raise MachineError(f"{self.name} ({self.address}:{self.port}): {err}") from err
        if "error" in answer:
            sealed.close()
            raise MachineError(f"{self.name}: {answer['error']}")
        return sealed, answer

    def about(self) -> dict[str, Any]:
        """And have it run the same code as we do."""
        connection, answer = self.ask({"do": "about"})
        connection.close()
        bundle = agent.make_bundle()
        import hashlib

        if answer["bundle"] != hashlib.sha256(bundle).hexdigest():
            self.ask({"do": "update"}, bundle)[0].close()
            answer["updated"] = True
        return answer


class RemoteWorker:
    """As ``nursery.Worker``, for a process that is out of reach."""

    pid = None

    def __init__(self, machine: Machine, answer: dict[str, Any], tunnel: Tunnel) -> None:
        self.machine, self.tunnel = machine, tunnel
        self.missing: list[str] = answer["missing"]
        self._name, self._pid = answer["name"], answer["pid"]
        #: Its packages, by name and version.
        self.installed: dict[str, str] = answer.get("installed") or {}
        #: What it said last, once it has ended.
        self.words = ""

    def ended(self, within: float = 0) -> bool:
        return True  # it does when its connection is gone, or is made to

    def send_signal(self, number: int) -> None: ...

    def state(self) -> dict[str, Any]:
        """See ``host.Extension.state``. In a thread."""
        what = {"do": "state", "name": self._name, "pid": self._pid}
        try:
            connection, answer = self.machine.ask(what)
        except MachineError:
            return {"memory": None, "turned_away": {"names": {}, "addresses": []}}
        connection.close()
        return answer

    def usage(self, disk: bool) -> dict[str, Any]:
        """See ``host.Extension.usage``. In a thread."""
        what = {"do": "usage", "name": self._name, "pid": self._pid, "disk": disk}
        try:
            connection, answer = self.machine.ask(what)
        except MachineError:
            return {}
        connection.close()
        return answer

    async def async_forget(self) -> int | None:
        self.tunnel.close()
        ask = functools.partial(self.machine.ask, {
            "do": "ended", "name": self._name, "pid": self._pid}, patience=20.0)  # fmt: skip
        try:
            connection, answer = await asyncio.get_running_loop().run_in_executor(None, ask)
        except MachineError:
            return None
        connection.close()
        self.words = answer["words"]
        return answer["code"]


class Tunnel:
    """A Unix socket here, whose other end is the web server of an extension over there."""

    def __init__(self, machine: Machine, name: str, path: Path) -> None:
        self._machine, self._name, self.path = machine, name, path
        self._server: asyncio.Server | None = None

    async def async_open(self) -> None:
        self._server = await asyncio.start_unix_server(self._pass_on, self.path)

    async def _pass_on(self, reader: Any, writer: Any) -> None:
        machine = self._machine
        try:
            there = await asyncio.open_connection(
                machine.address, machine.port,
                ssl=await asyncio.get_running_loop().run_in_executor(None, machine._context),
                server_hostname="",
            )  # fmt: skip
            text = json.dumps({"do": "web", "name": self._name}).encode()
            there[1].write(len(text).to_bytes(4) + bytes(4) + text)
            head = await there[0].readexactly(8)
            await there[0].readexactly(int.from_bytes(head[:4]))
        except (OSError, asyncio.IncompleteReadError):
            writer.close()
            return

        async def one_way(source: Any, target: Any) -> None:
            with contextlib.suppress(OSError):
                while piece := await source.read(1 << 16):
                    target.write(piece)
                    await target.drain()

        ways = [asyncio.ensure_future(one_way(reader, there[1])),
                asyncio.ensure_future(one_way(there[0], writer))]  # fmt: skip
        await asyncio.wait(ways, return_when=asyncio.FIRST_COMPLETED)
        for one in ways:
            one.cancel()
        writer.close()
        there[1].close()

    def close(self) -> None:
        if self._server is not None:
            self._server.close()


class Machines:
    """Those that there are, in files that only Home Assistant and the add-on see."""

    def __init__(self, config: Path) -> None:
        self._folder = config / FOLDER
        self._lock = threading.Lock()

    def _path(self, name: str) -> Path:
        return self._folder / f"{re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')}.json"

    def all(self) -> list[Machine]:
        found = []
        for path in sorted(self._folder.glob("*.json")):
            with contextlib.suppress(OSError, ValueError, KeyError):
                kept = json.loads(path.read_text(encoding="utf-8"))
                found.append(Machine(self._folder, kept["name"], kept["address"], kept["port"],
                                     kept["certificate"]))  # fmt: skip
        return found

    def get(self, name: str) -> Machine:
        if (found := next((m for m in self.all() if m.name == name), None)) is None:
            raise MachineError(f"There is no machine called {name}")
        return found

    def pair(self, name: str, address: str, port: int, code: str) -> dict[str, Any]:
        """Get to know one, by the code that it shows."""
        try:
            known, secret = agent.read_code(code)
        except ValueError as err:
            raise MachineError(f"That is no code of a machine: {err}") from err
        if not name.strip() or self._path(name).name == ".json":
            raise MachineError("It needs a name")
        with self._lock:
            agent.make_identity(self._folder, "home-assistant")
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.minimum_version = ssl.TLSVersion.TLSv1_3
            context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
            try:
                plain = socket.create_connection((address, port), _CONNECT)
                with context.wrap_socket(plain) as sealed:
                    pem = ssl.DER_cert_to_PEM_cert(sealed.getpeercert(binary_form=True) or b"")
                    # Before anything is said that is meant for that one only.
                    if agent.fingerprint(pem)[: len(known)] != known:
                        raise MachineError("Another machine answers there than the one whose code "
                                           "this is")  # fmt: skip
                    ours = (self._folder / "home-assistant.crt").read_text()
                    agent.send(sealed, {"do": "pair", "certificate": ours,
                                        "secret": base64.b64encode(secret).decode()})  # fmt: skip
                    answer, _ = agent.receive(sealed)
            except (OSError, ValueError) as err:
                tls.forget_errors()
                raise MachineError(f"{address}:{port} did not accept that: {err}") from err
            kept = {"name": name.strip(), "address": address, "port": port, "certificate": pem}
            self._path(name).write_text(json.dumps(kept, indent=2), encoding="utf-8")
            return answer

    def left_by(self, domain: str, name: str) -> None:
        """An extension that has been removed ran there, and its files are to go as well."""
        connection, _answer = self.get(name).ask({"do": "forget", "domain": domain})
        connection.close()

    def forget(self, name: str) -> None:
        self._path(self.get(name).name).unlink(missing_ok=True)


async def async_worker(
    machine: Machine, run: Callable[..., Any], *, domain: str, config: str, code: Path,
    access: dict[str, Any], wanted: list[str], room: str, authorities: list[str],
    time_zone: str, known: dict[str, Any], read: dict[str, str], compiled: dict[str, str],
) -> tuple[ssl.SSLSocket, RemoteWorker, str]:  # fmt: skip
    """A process over there: the connection to it, and where its web server is to be found."""

    def ask() -> tuple[ssl.SSLSocket, dict[str, Any]]:
        from homeassistant.const import __version__

        # It is that side which holds an extension to its limits, so it has to know all that we do.
        if machine.about().get("updated"):
            raise MachineError(f"{machine.name} is being updated, and will be back in a moment")
        folder = code / "custom_components" / domain
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        return machine.ask(
            {"do": "worker", "domain": domain, "config": config, "access": access,
             "wanted": wanted, "requirements": manifest.get("requirements") or [],
             "home_assistant": __version__, "authorities": authorities,
             "time_zone": time_zone, "known": known, "read": read, "compiled": compiled},
            agent.pack(folder), patience=_START,
        )  # fmt: skip

    connection, answer = await run(ask)
    path = Path(tempfile.mkdtemp(dir=room)) / "web"
    tunnel = Tunnel(machine, answer["name"], path)
    await tunnel.async_open()
    worker = RemoteWorker(machine, answer, tunnel)
    return connection, worker, answer["web"]
