"""The other machine: runs extensions for a Home Assistant that is somewhere else.

It is a nursery with a door. Whoever comes in by TCP proves with a certificate that it is the Home
Assistant that this has been paired with, and then says what it wants: a process for an extension,
whose code it brings along, or a connection to the web server of one. The connection that a process
was asked for on becomes its link, so when that breaks the process has nobody left and ends. If it
does not, frozen as it may be, it is ended from here.

Runs in Home Assistant's own container image, for an extension needs all of that around it, and of
the same version. ``python3 agent.pyz DATA [PORT]``."""

from __future__ import annotations

import asyncio
import base64
import contextlib
import gc
import hashlib
import hmac
import io
import json
import os
import secrets
import select
import shutil
import signal
import socket
import ssl
import struct
import sys
import tarfile
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from . import access as allowed
from . import confine, gate, network, nursery, usage
from .packages import Packages, install_apart, its_own
from .packages import compiled as compiled_in
from .rooms import furnish, the_socket

PORT: Final = 8127
#: Of what is said here before the link takes over. Goes up when that changes.
SPEAKS: Final = 1
_LARGEST: Final = 100 << 20
_GRACE: Final = 3.0  # seconds to end by itself, once its connection is gone
_LOOK_EVERY: Final = 1.0
#: It is not to be changed from outside while it is still arranging its own files.
_SETTLED: Final = 3.0
_KEPT_WORDS: Final = 8000


# ---------------------------------------------------------------- spoken by both sides --


def send(to: Any, what: dict[str, Any], more: bytes = b"") -> None:
    text = json.dumps(what).encode()
    to.sendall(struct.pack("!II", len(text), len(more)) + text + more)


def _exactly(source: Any, size: int) -> bytes:
    got = bytearray()
    while len(got) < size:
        if not (piece := source.recv(min(size - len(got), 1 << 20))):
            raise ConnectionError("The other side has hung up")
        got += piece
    return bytes(got)


def receive(source: Any) -> tuple[dict[str, Any], bytes]:
    text, more = struct.unpack("!II", _exactly(source, 8))
    if text > 1 << 20 or more > _LARGEST:
        raise ValueError("too large")
    return json.loads(_exactly(source, text)), _exactly(source, more)


def make_identity(folder: Path, name: str) -> None:
    """A key, and a certificate that nobody has signed but itself: the other side keeps a copy."""
    if (folder / f"{name}.crt").exists():
        return
    import datetime as dt

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec

    key = ec.generate_private_key(ec.SECP256R1())
    who = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, f"psm {name}")])
    now = dt.datetime.now(dt.UTC)
    made = (
        x509.CertificateBuilder().subject_name(who).issuer_name(who).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now - dt.timedelta(days=2))
        .not_valid_after(now + dt.timedelta(days=36500))
        .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
        .sign(key, hashes.SHA256())
    )  # fmt: skip
    folder.mkdir(parents=True, exist_ok=True)
    text = key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    )
    with open(os.open(folder / f"{name}.key", os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600),
              "wb") as file:  # fmt: skip
        file.write(text)
    (folder / f"{name}.crt").write_bytes(made.public_bytes(serialization.Encoding.PEM))


def fingerprint(pem: str) -> bytes:
    return hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).digest()


def pairing_code(pem: str, secret: bytes) -> str:
    """What somebody carries from one screen to the other. With it each knows the other."""
    whole = base64.b32encode(fingerprint(pem)[:15] + secret).decode()
    return "-".join(whole[i : i + 5] for i in range(0, len(whole), 5))


def read_code(code: str) -> tuple[bytes, bytes]:
    whole = base64.b32decode("".join(code.upper().split()).replace("-", ""))
    if len(whole) != 25:
        raise ValueError("That is not all of the code")
    return whole[:15], whole[15:]


# ----------------------------------------------------------------- on the other machine --


@dataclass(eq=False)
class _Kept:
    """The process of an extension, and the connection that it lives by."""

    connection: socket.socket
    pid: int
    held: int
    name: str
    #: The process that decides where it may connect to, and their group, if it is limited.
    gate: tuple[int, str] | None
    since: float
    #: What it is confined to, and how that looked the last time. The first look always finds a
    #: difference, for something may have changed while it was starting.
    limits: dict[str, Any] | None = None
    seen: tuple | None = None
    #: Since when nobody is at the other end.
    lonely_since: float | None = None


class Agent:
    def __init__(self, data: Path, port: int, ready: Any = None) -> None:
        self._data, self._port, self._ready = data, port, ready
        which = hashlib.sha256(str(data).encode()).hexdigest()[:12]
        self._rooms = Path(tempfile.gettempdir(), f"psm-rooms-{which}")
        make_identity(data, "agent")
        #: Visitors that have not said yet what they are: where they say it, their connection,
        #: and their process.
        self._arriving: dict[int, tuple[Any, socket.socket, int]] = {}
        self._workers: list[_Kept] = []
        self._looked = 0.0

    # --- who is there ------------------------------------------------------------------

    @property
    def _host(self) -> Path:
        return self._data / "home-assistant.crt"

    def _secret(self) -> bytes:
        path = self._data / "pairing"
        if not path.exists():
            with open(os.open(path, os.O_CREAT | os.O_WRONLY, 0o600), "wb") as file:
                file.write(secrets.token_bytes(10))
        return path.read_bytes()

    def _introduce(self) -> None:
        if not self._host.exists():
            code = pairing_code((self._data / "agent.crt").read_text(), self._secret())
            print(
                "\nReady to be paired. In Private Sources, on the Settings tab, add this machine "
                f"with the port {self._port} and the code\n\n    {code}\n",
                flush=True,
            )

    def _context(self) -> ssl.SSLContext:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        context.load_cert_chain(self._data / "agent.crt", self._data / "agent.key")
        if self._host.exists():
            context.verify_mode = ssl.CERT_REQUIRED
            context.load_verify_locations(self._host)
        return context

    # --- the loop -----------------------------------------------------------------------

    def run(self) -> None:
        signal.signal(signal.SIGTERM, self._stop)
        self._clean_up()  # after an earlier one of us that had no time to
        self._rooms.mkdir(mode=0o700)  # and if there is something else by that name, not at all
        listening = socket.create_server(("", self._port), backlog=32)
        self._port = listening.getsockname()[1]
        self._introduce()
        if self._ready is not None:
            self._ready(self._port)
        while True:
            watch = select.poll()
            watch.register(listening, select.POLLIN)
            for told in self._arriving:
                watch.register(told, select.POLLIN | select.POLLHUP)
            for worker in self._workers:
                watch.register(worker.held, select.POLLIN)  # it has ended
                if worker.lonely_since is None:
                    watch.register(worker.connection, select.POLLRDHUP)
            lonely = any(w.lonely_since is not None for w in self._workers)
            patience = 500 if lonely else 1000 * _LOOK_EVERY if self._workers else None
            happened = {descriptor for descriptor, _ in watch.poll(patience)}
            # All of it before any of it is acted upon: a number that is closed is given out again.
            arrived = happened & self._arriving.keys()
            ended = [w for w in self._workers if w.held in happened]
            left = [w for w in self._workers if w.connection.fileno() in happened]
            if listening.fileno() in happened:
                self._welcome(listening)
            for told in arrived:
                self._settled(told)
            for worker in left:
                worker.lonely_since = worker.lonely_since or time.monotonic()
            for worker in ended:
                self._see_off(worker)
            for worker in self._workers:
                if worker.lonely_since and time.monotonic() - worker.lonely_since > _GRACE:
                    confine.send_signal(worker.held, signal.SIGUSR1)  # says what it is doing
                    time.sleep(0.2)
                    confine.send_signal(worker.held, signal.SIGKILL)
            if time.monotonic() - self._looked > _LOOK_EVERY:
                self._looked = time.monotonic()
                self._look()

    def _look(self) -> None:
        """New devices, and files that are to stay hidden: what ``nursery`` is told to do by Home
        Assistant at home."""
        for worker in self._workers:
            if time.monotonic() - worker.since < _SETTLED:
                continue
            if worker.limits is None:
                with contextlib.suppress(OSError, ValueError):
                    worker.limits = json.loads(self._kept(worker.name, "limits").read_text())
            if worker.limits is None:
                continue
            now = confine.watched(worker.limits["limits"])
            if now != worker.seen:
                worker.seen = now
                nursery.put_right(worker.pid, worker.limits["room"], worker.limits["limits"],
                                  lambda: None)  # fmt: skip

    def _stop(self, *_: Any) -> None:
        """None of them is to go on with nobody looking after it, or to begin now."""
        for _told, _connection, visitor in self._arriving.values():
            with contextlib.suppress(OSError):
                os.kill(visitor, signal.SIGKILL)
                os.waitpid(visitor, 0)
        for worker in self._workers:
            with contextlib.suppress(OSError):
                confine.send_signal(worker.held, signal.SIGKILL)
            with contextlib.suppress(ChildProcessError):
                os.waitpid(worker.pid, 0)
            if worker.gate is not None:
                gate.end(*worker.gate)  # whose group is empty now
        self._clean_up()
        os._exit(0)

    def _see_off(self, worker: _Kept) -> None:
        self._workers.remove(worker)
        _, status = os.waitpid(worker.pid, 0)
        os.close(worker.held)
        if worker.gate is not None:
            gate.end(*worker.gate)
        shutil.rmtree(self._kept(worker.name), ignore_errors=True)
        # Its last words stay until somebody asks for them. Nothing else does.
        for name in ("run", "tmp", "home", "packages"):
            shutil.rmtree(self._room(worker.name) / name, ignore_errors=True)
        if not any(_domain(w.name) == _domain(worker.name) for w in self._workers):
            self._take_secrets(_domain(worker.name))
        # We have the connection open as well, and it is over when both of us are done with it.
        with contextlib.suppress(OSError):
            worker.connection.shutdown(socket.SHUT_RDWR)
        worker.connection.close()
        (self._data / "ended").mkdir(exist_ok=True)
        code = os.waitstatus_to_exitcode(status)
        (self._data / "ended" / str(worker.pid)).write_text(str(code))

    def _clean_up(self) -> None:
        """While nobody runs."""
        for left in (self._rooms, *(self._data / n for n in ("kept", "ended"))):
            shutil.rmtree(left, ignore_errors=True)
        for own in (self._data / "extensions").glob("*"):
            self._take_secrets(own.name)

    def _take_secrets(self, domain: str) -> None:
        """What it may know of those of the house is sent along with each start."""
        (self._data / "extensions" / domain / "config" / "secrets.yaml").unlink(missing_ok=True)

    def _welcome(self, listening: socket.socket) -> None:
        connection, address = listening.accept()
        told, tell = os.pipe()
        if (child := os.fork()) == 0:
            signal.signal(signal.SIGTERM, signal.SIG_DFL)
            listening.close()
            for other, kept, _pid in self._arriving.values():
                other.close()
                kept.close()
            for worker in self._workers:
                worker.connection.close()
            os.close(told)
            try:
                self._meet(connection, tell)
            except BaseException as err:
                print(f"{address[0]}: {type(err).__name__}: {err}", file=sys.stderr, flush=True)
            finally:
                os._exit(1)
        os.close(tell)
        self._arriving[told] = os.fdopen(told), connection, child

    def _settled(self, told: int) -> None:
        """Only one that is to live on says so. The others end without a word."""
        said, connection, child = self._arriving.pop(told)
        with said:
            text = said.readline()
        os.waitpid(child, 0)
        if text:
            about = json.loads(text)
            self._workers.append(
                _Kept(connection, about["pid"], confine.hold(about["pid"]), about["name"],
                      about["gate"], time.monotonic())
            )  # fmt: skip
        else:
            connection.close()

    # --- in a process for this one visitor -----------------------------------------------

    def _meet(self, connection: socket.socket, tell: int) -> None:
        connection.settimeout(20)
        visitor = self._context().wrap_socket(connection, server_side=True)
        what, more = receive(visitor)
        do = what.pop("do")
        if not self._host.exists():
            if do != "pair":
                raise PermissionError("not paired yet")
            self._pair(visitor, **what)
        elif do == "worker":
            try:
                self._work(visitor, tell, more, **what)
            except Exception as err:
                send(visitor, {"error": f"{type(err).__name__}: {err}"})
                raise
        else:
            {"about": self._about, "web": self._web, "ended": self._ended, "state": self._state,
             "usage": self._usage, "update": self._update,
             "forget": self._forget}[do](visitor, more, **what)  # fmt: skip
        with contextlib.suppress(OSError, ValueError):  # it may be closed already
            visitor.unwrap()
        os._exit(0)

    def _pair(self, visitor: ssl.SSLSocket, secret: str, certificate: str) -> None:
        if not hmac.compare_digest(base64.b64decode(secret), self._secret()):
            raise PermissionError("the wrong code")
        fingerprint(certificate)  # or it is none
        self._host.write_text(certificate)
        (self._data / "pairing").unlink()
        send(visitor, self._versions())
        print("Paired.", flush=True)

    @staticmethod
    def _versions() -> dict[str, Any]:
        from homeassistant.const import __version__

        return {"home_assistant": __version__, "speaks": SPEAKS, "name": socket.gethostname(),
                "bundle": bundle_digest()}  # fmt: skip

    def _about(self, visitor: ssl.SSLSocket, _more: bytes) -> None:
        send(visitor, self._versions())

    def _update(self, visitor: ssl.SSLSocket, more: bytes) -> None:
        """Our own code, from the one side that has it. Whoever started us starts us again."""
        fresh = self._data / "agent.pyz.new"
        fresh.write_bytes(more)
        fresh.replace(self._data / "agent.pyz")
        send(visitor, {})
        os.kill(os.getppid(), signal.SIGTERM)

    def _web(self, visitor: ssl.SSLSocket, _more: bytes, *, name: str) -> None:
        """From Home Assistant's page to the web server of an extension, and back."""
        inside = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        inside.connect(f"/proc/self/fd/{the_socket(str(self._room(name) / 'run/web'))}")
        send(visitor, {})
        asyncio.run(splice(visitor, inside))

    def _state(self, visitor: ssl.SSLSocket, _more: bytes, *, name: str, pid: int) -> None:
        """How one is doing."""
        turned_away = gate.ask(self._kept(name, "gate"))
        memory = (usage.of(pid) or {}).get("memory")
        send(visitor, {"memory": memory, "turned_away": turned_away})

    def _usage(
        self, visitor: ssl.SSLSocket, _more: bytes, *, name: str, pid: int, disk: bool
    ) -> None:
        """What one takes of this machine."""
        found = usage.of(pid) or {}
        if disk:
            room, domain = self._room(name), _domain(name)
            found |= usage.size([self._data / "extensions" / domain,
                                 self._data / "packages" / domain, room])  # fmt: skip
        send(visitor, found)

    def _forget(self, visitor: ssl.SSLSocket, _more: bytes, *, domain: str) -> None:
        """It has been removed at home, and its files go here as well."""
        if not domain.isidentifier():
            raise ValueError("not a domain")
        shutil.rmtree(self._data / "extensions" / domain, ignore_errors=True)
        Packages(domain, [], self._data / "packages").forget()
        send(visitor, {})

    def _ended(self, visitor: ssl.SSLSocket, _more: bytes, *, name: str, pid: int) -> None:
        """What became of one."""
        code = None
        until = time.monotonic() + _GRACE + 3
        path = self._data / "ended" / str(pid)
        while time.monotonic() < until and not path.exists():
            time.sleep(0.05)
        with contextlib.suppress(OSError, ValueError):
            code = int(path.read_text())
            path.unlink()
        words = b""
        with contextlib.suppress(OSError):
            words = (self._room(name) / "said").read_bytes()[-_KEPT_WORDS:]
        shutil.rmtree(self._room(name), ignore_errors=True)
        send(visitor, {"code": code, "words": words.decode("utf-8", "replace")})

    def _room(self, name: str) -> Path:
        """What passes through (see ``rooms``). Among what everybody has there, of which each of
        them has its own, so that nobody sees that of others."""
        return self._rooms / _checked(name)

    def _kept(self, name: str, *what: str) -> Path:
        """What is about it, and none of its business."""
        return self._data.joinpath("kept", _checked(name), *what)

    def _work(
        self, visitor: ssl.SSLSocket, tell: int, code: bytes, *, domain: str, config: str,
        access: dict[str, Any], wanted: list[str], requirements: list[str], home_assistant: str,
        authorities: list[str] | None = None, time_zone: str = "UTC",
        known: dict[str, Any] | None = None, read: dict[str, str] | None = None,
        compiled: dict[str, str] | None = None,
    ) -> None:  # fmt: skip
        """Become the process of an extension. Does not return."""
        from homeassistant.const import __version__

        from . import guest

        if not domain.isidentifier():
            raise ValueError("not a domain")
        if home_assistant != __version__:
            send(visitor, {"error": f"it has Home Assistant {__version__} and needs "
                                    f"{home_assistant}, the same as here"})  # fmt: skip
            return
        name = f"{domain.replace('_', '-')}-{secrets.token_hex(4)}"
        room = self._room(name)
        room.mkdir()  # and not the folder above it, which goes when the agent does
        furnish(str(room))
        said = os.open(room / "said", os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
        own = self._data / "extensions" / domain
        inside = Path("psm_isolated") / domain
        shutil.rmtree(own / "config" / inside, ignore_errors=True)
        (own / "config" / inside).mkdir(parents=True)
        unpack(code, own / "config" / inside / "custom_components" / domain)
        self._kept(name).mkdir(parents=True)
        limited, watched_by = access.get("network") or {}, None
        packages = Packages(domain, requirements, self._data / "packages", read)
        if (trouble := self._install(packages, name, room, network.rules(limited))) is not None:
            send(visitor, {"error": trouble})
            return
        if network.rules(limited) is not None:
            # Before it has namespaces of its own, for that one stays outside.
            def leave() -> None:
                visitor.close()
                os.close(tell)

            watched_by = gate.Gate(f"psm-{name}", limited, self._kept(name, "gate"), leave)
        if not confine.own_namespaces():
            if watched_by is not None:
                watched_by.close()
            send(visitor, {"error": "it has to run as root, with all rights (privileged)"})
            return
        told, telling = os.pipe()
        if (child := os.fork()) != 0:
            # Only here is it known under the number that everybody else has for it.
            os.write(telling, str(child).encode())
            of_gate = (watched_by.pid, watched_by.group) if watched_by is not None else None
            about = {"pid": child, "name": name, "gate": of_gate}
            os.write(tell, (json.dumps(about) + "\n").encode())
            os._exit(0)
        if watched_by is not None:
            network.enter(watched_by.group)
        os.close(tell)
        pid = int(os.read(told, 20))
        os.close(told)
        os.close(telling)
        write_secrets(own / "config" / "secrets.yaml", known or {})
        # Under the names that everything has at home, for they are told to Home Assistant as well.
        Path(config).mkdir(parents=True, exist_ok=True)
        confine.show_at(str(own / "config"), config)
        os.dup2(said, 2)
        limits = allowed.limits(access, config, domain, f"{config}/{inside}/custom_components/"
                                                        f"{domain}")  # fmt: skip
        if limits.pop("folder", None):  # it has one of its own as it is
            limits["alone_in"] = config
        limits["hidden"] += [str(self._data / n) for n in _OURS]
        limits["siblings"] = [[str(p.parent), str(p)] for p in (own, packages.folder)]
        limits["reads"] = [str(packages.folder)]
        code_at = Path(config, inside, "custom_components", domain)
        limits |= allowed.compiled(
            access, compiled_in(packages.folder) | its_own(code_at, compiled or {})
        )
        self._kept(name, "limits").write_text(json.dumps({"room": str(room), "limits": limits}))
        environment = _trusting(room, authorities or [])
        missing = confine.confine(str(room), limits, apart=True)
        os.environ.update(environment, TZ=time_zone)
        time.tzset()
        send(visitor, {"name": name, "pid": pid, "missing": missing,
                       "web": str(room / "run/web"),
                       "installed": packages.installed()})  # fmt: skip
        visitor.settimeout(None)
        sys.path.insert(0, str(packages.folder))
        nursery.settle_in(domain)
        guest.work(visitor, domain, f"{config}/{inside}", wanted, limits)
        os._exit(0)

    def _install(
        self, packages: Packages, name: str, room: Path, limited: list | None
    ) -> str | None:
        """What it needs besides, in a process that is as confined as it will be."""
        if packages.ready():
            return None
        watched_by = None
        if limited is not None:
            # It has to come from somewhere, and need not know anything of the house.
            outside = {"internet": "all", "lan": "none"}
            watched_by = gate.Gate(f"psm-{name}-packages", outside, self._kept(name, "installing"),
                                   lambda: None)  # fmt: skip
        try:
            return install_apart(
                packages, room / "packages",
                [str(self._data / n) for n in (*_OURS, "extensions")],
                (lambda: network.enter(watched_by.group)) if watched_by is not None else (
                    lambda: None),
            )  # fmt: skip
        finally:
            if watched_by is not None:
                watched_by.close()


#: In the folder with the data, what is no extension's business.
_OURS: Final = ("agent.key", "pairing", "ended", "kept")


def _domain(name: str) -> str:
    """Whose process it is."""
    return name.rpartition("-")[0].replace("-", "_")


def _checked(name: str) -> str:
    if not name.replace("-", "").isalnum():
        raise ValueError("not a name")
    return name


def write_secrets(path: Path, known: dict[str, Any]) -> None:
    """What it may know of those of the house. Not through a link that it has put there."""
    import yaml

    path.unlink(missing_ok=True)
    if known:
        with open(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
            yaml.safe_dump(known, file)


def _trusting(room: Path, authorities: list[str]) -> dict[str, str]:
    """For libraries that do not ask Home Assistant whom to trust, but look into a file."""
    if not authorities:
        return {}
    import certifi

    usual = Path(os.environ.get("REQUESTS_CA_BUNDLE") or certifi.where())
    bundle = room / "authorities.pem"
    bundle.write_text("\n".join([usual.read_text("utf-8"), *authorities]), encoding="utf-8")
    return {"REQUESTS_CA_BUNDLE": str(bundle), "SSL_CERT_FILE": str(bundle)}


async def splice(left: Any, right: Any) -> None:
    """Pass on what comes from either side until one has had enough."""
    streams = []
    for one in (left, right):
        one.setblocking(False)
        streams.append(await _streams(one))

    async def pass_on(reader: Any, writer: Any) -> None:
        with contextlib.suppress(OSError):
            while piece := await reader.read(1 << 16):
                writer.write(piece)
                await writer.drain()

    (r1, w1), (r2, w2) = streams
    ways = [asyncio.ensure_future(pass_on(r1, w2)), asyncio.ensure_future(pass_on(r2, w1))]
    await asyncio.wait(ways, return_when=asyncio.FIRST_COMPLETED)
    for one in ways:
        one.cancel()
    for writer in (w1, w2):
        writer.close()


class _Sealed:
    """An ``SSLSocket`` that is up already, which asyncio does not take."""

    def __init__(self, sock: ssl.SSLSocket) -> None:
        self._sock, self._loop = sock, asyncio.get_running_loop()

    async def _when(self, add: Any, remove: Any) -> None:
        ready = asyncio.Event()
        add(self._sock.fileno(), ready.set)
        try:
            await ready.wait()
        finally:
            remove(self._sock.fileno())

    async def read(self, size: int) -> bytes:
        while True:
            try:
                return self._sock.recv(size)
            except ssl.SSLWantReadError:
                await self._when(self._loop.add_reader, self._loop.remove_reader)

    def write(self, data: bytes) -> None:
        self._out = data

    async def drain(self) -> None:
        while self._out:
            try:
                self._out = self._out[self._sock.send(self._out) :]
            except (ssl.SSLWantWriteError, ssl.SSLWantReadError):
                await self._when(self._loop.add_writer, self._loop.remove_writer)

    def close(self) -> None:
        self._sock.close()


async def _streams(sock: Any) -> tuple[Any, Any]:
    if isinstance(sock, ssl.SSLSocket):
        both = _Sealed(sock)
        return both, both
    return await asyncio.open_unix_connection(sock=sock)


# ------------------------------------------------------------------------- what is sent --


def pack(folder: Path) -> bytes:
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:gz") as archive:
        for path in sorted(folder.rglob("*")):
            if "__pycache__" not in path.parts and path.is_file() and not path.is_symlink():
                archive.add(path, path.relative_to(folder).as_posix(), recursive=False)
    return data.getvalue()


def unpack(data: bytes, folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(folder, filter="data")


#: The one thing that Home Assistant's image does not have is brought along the first time.
_STARTS: Final = """import pathlib, subprocess, sys
packages = pathlib.Path(sys.argv[1], "own-packages")
sys.path.insert(1, str(packages))
try:
    import msgpack
except ImportError:
    subprocess.run([sys.executable, "-m", "uv", "pip", "install", "--quiet", "--target",
                    str(packages), "msgpack>=1.1,<2"], check=True)
from isolation import agent
agent.main()
"""


def make_bundle() -> bytes:
    """This package as one file that Python can run."""
    import zipfile

    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        here = Path(__file__).parent
        for path in sorted([*here.glob("*.py"), here / "reviewed.json"]):
            info = zipfile.ZipInfo(f"isolation/{path.name}", (2026, 1, 1, 0, 0, 0))
            archive.writestr(info, path.read_bytes(), zipfile.ZIP_DEFLATED)
        info = zipfile.ZipInfo("__main__.py", (2026, 1, 1, 0, 0, 0))
        archive.writestr(info, _STARTS)
    return data.getvalue()


def bundle_digest() -> str:
    """Of the code that this runs, so that the other side can tell whether it has to be renewed."""
    if sys.argv[0].endswith(".pyz"):
        return hashlib.sha256(Path(sys.argv[0]).read_bytes()).hexdigest()
    return hashlib.sha256(make_bundle()).hexdigest()


def main() -> None:
    from . import guest

    data = Path(sys.argv[1]).resolve()
    port = int(sys.argv[2]) if len(sys.argv) > 2 else PORT
    data.mkdir(parents=True, exist_ok=True)
    gc.disable()
    guest.prepare(list(nursery.COMMON))
    nursery.load_the_rest()
    nursery.become_a_nursery()
    Agent(data, port).run()
