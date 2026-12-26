"""Where the processes of extensions come from.

Loading Home Assistant's code takes a second or two and a hundred megabytes. One process does that
once and then only makes copies of itself: a copy is there at once, and shares all of that memory
for as long as neither changes it. It runs nothing else and has a single thread, which is what makes
copying it safe.

It keeps the rights that a worker gives up, and is told by Home Assistant alone what to do with
them: to hide a file again that has been replaced, or to add a device that has been plugged in."""

from __future__ import annotations

import asyncio
import contextlib
import gc
import hashlib
import json
import os
import re
import secrets
import select
import signal
import socket
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

from . import confine, network, parts
from . import packages as its_packages

_BOOT: Final = (
    "import sys; sys.path.insert(0, sys.argv.pop(1)); from isolation import nursery; nursery.run()"
)
#: Not for extensions: with it they could do everything the Supervisor can.
_NOT_THEIRS: Final = ("SUPERVISOR_TOKEN", "HASSIO_TOKEN")
_READY: Final = 60.0

#: What nearly everybody needs. What each extension imports comes on top, before it is started.
COMMON: Final = (
    "homeassistant.config_entries",
    "homeassistant.helpers.aiohttp_client",
    "homeassistant.helpers.config_validation",
    "homeassistant.helpers.device_registry",
    "homeassistant.helpers.entity_platform",
    "homeassistant.helpers.entity_registry",
    "homeassistant.helpers.event",
    "homeassistant.helpers.httpx_client",
    "homeassistant.helpers.selector",
    "homeassistant.helpers.storage",
    "homeassistant.helpers.update_coordinator",
    "homeassistant.components.http",
    "homeassistant.components.websocket_api",
    "homeassistant.components.binary_sensor",
    "homeassistant.components.button",
    "homeassistant.components.number",
    "homeassistant.components.select",
    "homeassistant.components.sensor",
    "homeassistant.components.switch",
)


def _files() -> str:
    """Tells one version of the helper's files from another."""
    found = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        found.update(path.name.encode() + b"\0" + path.read_bytes() + b"\0")
    return found.hexdigest()


#: What this was loaded from. An update of the helper replaces the files while Home Assistant goes
#: on with what it has loaded, and the two of them need not understand each other.
_LOADED: Final = _files()


# ------------------------------------------------------------------ in that process --


def become_a_nursery() -> None:
    """Everything is loaded, and from here on there are only copies."""
    import ctypes

    prctl = ctypes.CDLL(None).prctl
    prctl(15, b"psm:nursery", 0, 0, 0)  # its name in lists of processes
    prctl(36, 1, 0, 0, 0)  # orphaned grandchildren come to us
    _keep_what_is_there()


def _keep_what_is_there() -> None:
    """It stays, and the collector need not write into every page to find that out."""
    import ctypes

    gc.collect()
    with contextlib.suppress(AttributeError):
        ctypes.CDLL(None).malloc_trim(0)  # what is free is not worth a copy
    gc.freeze()
    if (threads := threading.active_count()) > 1:
        sys.stderr.write(f"{threads} threads are running, of which copies will have one\n")


def run() -> None:
    """``python -c BOOT HELPER FD``"""
    from . import guest

    sys.path.pop(0)  # where this is from. The extension's modules must not be mixed up with ours
    control = socket.socket(fileno=int(sys.argv[1]))
    gc.disable()
    guest.prepare(list(COMMON))
    # What else the copies want of ours. Not earlier: this loads Home Assistant's code, in which
    # what goes across has to be replaced first.
    with parts.part("web"):
        from . import rules, web  # noqa: F401
    become_a_nursery()
    # Afterwards, so that it is not the same if they were replaced in the meantime.
    control.send(json.dumps({"missing": parts.missing, "files": _files()}).encode())
    #: With what each of them has of the network, if that is less than everything.
    children: dict[int, network.Group | None] = {}
    while True:
        data, descriptors, _, _ = socket.recv_fds(control, 1 << 20, 4)
        if not data:
            break
        what = json.loads(data)
        try:
            answer = _DO[what.pop("do")](control, children, descriptors, **what)
        except Exception as err:
            answer = {"error": f"{type(err).__name__}: {err}"}
        finally:
            for one in descriptors:
                os.close(one)
        group = children.get(answer["pid"]) if "missing" in answer else None
        given = group.table.descriptors if group else []
        socket.send_fds(control, [json.dumps(answer).encode()], given)
    # Home Assistant is gone, and nobody is left to look after them.
    for child, group in children.items():
        with contextlib.suppress(ProcessLookupError):
            os.kill(child, signal.SIGKILL)
        if group is not None:
            with contextlib.suppress(ChildProcessError):
                os.waitpid(child, 0)
            group.close()


def _make(
    control: socket.socket, children: dict[int, network.Group | None], descriptors: list[int], *,
    reach: dict[str, Any] | None, imports: list[str], **what: Any,
) -> dict:  # fmt: skip
    """Another worker. What it wants of Home Assistant is loaded here, and not there: then it is in
    memory once, however many want it."""
    from . import guest

    if guest.load(imports):
        _keep_what_is_there()
    group = None
    if reach is not None:
        group = network.Group(f"psm-{os.getpid()}-{secrets.token_hex(4)}", **reach)
    told, tell = os.pipe()
    if (first := os.fork()) == 0:
        os.close(told)
        control.close()
        try:
            if group is not None:
                group.enter()
            for one in (group, *children.values()):
                if one is not None:
                    one.table.close()
            _grow_up(*descriptors, tell, **what)
        except BaseException as err:
            why = f"{type(err).__name__}: {err}"
            try:
                os.write(tell, json.dumps({"error": why}).encode())
            except OSError:  # it had got further than that
                sys.stderr.write(f"{why}\n")
        finally:
            os._exit(1)
    os.close(tell)
    with os.fdopen(told) as said:
        answer = {k: v for line in said for k, v in json.loads(line).items()}
    pid = answer.setdefault("pid", first)
    if pid != first:
        os.waitpid(first, 0)
    if "missing" in answer:
        children[pid] = group
        return answer
    os.waitpid(pid, 0)
    if group is not None:
        group.close()
    return {"error": answer.get("error", "It ended at once")}


def _put_right(control: socket.socket, _children: Any, _descriptors: list[int], *,
               workers: list[tuple[int, str, dict]]) -> dict:  # fmt: skip
    for pid, room, limits in workers:
        put_right(pid, room, limits, control.close)
    return {}


def put_right(pid: int, room: str, limits: dict, leave: Callable[[], None]) -> None:
    """In a process for each, for whoever has gone in there stays there."""
    if (child := os.fork()) == 0:
        leave()
        try:
            confine.put_right(pid, room, limits)
        except Exception as err:
            if os.path.exists(f"/proc/{pid}/root"):  # and it has not just ended
                sys.stderr.write(f"Could not hide files from process {pid} again: {err}\n")
        finally:
            os._exit(0)
    os.waitpid(child, 0)


def memory(pid: int) -> int | None:
    """Bytes, with its share of what it has in common with others."""
    with contextlib.suppress(OSError, ValueError, StopIteration):
        lines = Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines()
        return int(next(x for x in lines if x.startswith("Pss:")).split()[1]) * 1024
    return None


def _ended(_control: socket.socket, children: dict[int, network.Group | None],
           _descriptors: list[int], *, pid: int) -> dict:  # fmt: skip
    """What became of one that has ended. A negative number is a signal."""
    code = None
    with contextlib.suppress(ChildProcessError):
        code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    if (group := children.pop(pid, None)) is not None:
        group.close()
    return {"code": code}


_DO: Final = {"make": _make, "put right": _put_right, "ended": _ended}


def _grow_up(
    link: int, says: int, tell: int, *, domain: str, code: str, room: str, wanted: list[str],
    limits: dict | None, environment: dict[str, str], packages: str,
    install: dict[str, Any] | None = None,
) -> None:  # fmt: skip
    """From here on this is the extension's process. Does not return."""
    from . import guest

    apart = limits is not None and confine.own_namespaces()
    if apart and (child := os.fork()) != 0:
        # That one is the first in its own table. Only here is it known under the number that
        # everybody else has for it.
        os.write(tell, (json.dumps({"pid": child}) + "\n").encode())
        os._exit(0)
    os.dup2(says, 2)
    missing = [] if limits is None else confine.confine(room, limits, apart=apart)
    os.write(tell, (json.dumps({"missing": missing}) + "\n").encode())
    os.close(tell)
    os.environ.update(environment)
    settle_in(domain)
    if install is not None:
        os._exit(its_packages.install(**install))  # loaded before its code was out of sight
    sys.path.insert(0, packages)
    guest.work(socket.socket(fileno=link), domain, code, wanted, limits)
    os._exit(0)


def settle_in(domain: str) -> None:
    """A copy, about to become a process of its own."""
    with contextlib.suppress(OSError):
        Path("/proc/self/comm").write_text(f"psm:{domain}"[:15])
    _differ()
    gc.enable()


def _differ() -> None:
    """Whatever makes unique identifiers must not go on from the same place in every copy."""
    # Python looks after its own. This one is written in C and does not notice.
    with contextlib.suppress(ImportError, AttributeError):
        from homeassistant.util import ulid

        for _ in range(secrets.randbelow(1 << 18)):
            ulid.ulid_now()


# ---------------------------------------------------------------- in Home Assistant --


def imports(code: Path) -> set[str]:
    """What the extension in there wants of Home Assistant, so that it is there before it is."""
    found: set[str] = set()
    for path in code.glob("custom_components/*/**/*.py"):
        text = path.read_text("utf-8", "replace")
        found.update(re.findall(r"^\s*from (homeassistant[\w.]*) import", text, re.MULTILINE))
        for package, names in re.findall(
            r"^\s*from (homeassistant\.(?:components|helpers)) import (\([^)]*\)|.*)", text,
            re.MULTILINE,
        ):  # fmt: skip
            names = re.sub(r"#.*", "", names)
            found.update(f"{package}.{n}" for n in re.findall(r"(\w+)(?: as \w+)?", names))
    return {m for m in found if ".auth" not in m}


class Worker:
    """A process that is not a child of ours, held by something that cannot become another's."""

    def __init__(self, nursery: Nursery, pid: int, room: str, limits: dict | None,
                 missing: list[str], table: network.Table | None) -> None:  # fmt: skip
        self.pid, self.room, self.limits = pid, room, limits
        #: Which addresses it may reach, if not all.
        self.table = table
        #: What the system did not let us keep it from.
        self.missing = missing
        self._nursery = nursery
        self._held = confine.hold(pid)

    def ended(self, within: float = 0) -> bool:
        return bool(select.select([self._held], [], [], within)[0])

    def send_signal(self, number: int) -> None:
        with contextlib.suppress(ProcessLookupError):
            confine.send_signal(self._held, number)

    async def async_forget(self) -> int | None:
        """To be called once it has ended. Answers with how."""
        self._nursery.workers.discard(self)
        self._nursery._seen.pop(self, None)
        if self.table is not None:
            self.table.close()
            self.table = None
        os.close(self._held)
        with contextlib.suppress(NurseryError):
            return (await self._nursery.async_ask("ended", pid=self.pid, begin=False))["code"]
        return None


async def _receive(control: socket.socket) -> tuple[bytes, list[int]]:
    """A message, and the open files that came with it."""
    loop, ready = asyncio.get_running_loop(), asyncio.Event()
    loop.add_reader(control, ready.set)
    try:
        await ready.wait()
        data, given, _, _ = socket.recv_fds(control, 1 << 16, 8)
    finally:
        loop.remove_reader(control)
    return data, list(given)


class NurseryError(Exception):
    """There is no process to be had."""


class Nursery:
    """Home Assistant's end of it. Starts it when it is needed, and again if it has gone."""

    def __init__(self, in_thread: Callable[..., Any]) -> None:
        self._in_thread = in_thread
        self._process: subprocess.Popen | None = None
        self._control: socket.socket | None = None
        self._asking = asyncio.Lock()
        self._seen: dict[Worker, tuple] = {}
        self.workers: set[Worker] = set()

    async def _begin(self) -> None:
        ours, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        ours.setblocking(False)

        def start() -> subprocess.Popen:
            environment = {k: v for k, v in os.environ.items() if k not in _NOT_THEIRS}
            with theirs:
                return subprocess.Popen(
                    [sys.executable, "-c", _BOOT, str(Path(__file__).parents[1]),
                     str(theirs.fileno())],
                    pass_fds=[theirs.fileno()], stdin=subprocess.DEVNULL, env=environment,
                )  # fmt: skip

        self._process, self._control = await self._in_thread(start), ours
        said = await asyncio.get_running_loop().sock_recv(ours, 1 << 16)
        if not said:
            raise NurseryError("The process that loads Home Assistant's code has ended")
        said = json.loads(said)
        if said["files"] != _LOADED:
            self.close()
            raise NurseryError(
                "The files of the update helper have changed since Home Assistant was started. "
                "Restart Home Assistant, so that it loads them too"
            )
        for name, why in said["missing"].items():
            parts.lost(name, why)

    async def async_ask(
        self, do: str, *descriptors: int, begin: bool = False, **what: Any
    ) -> dict[str, Any]:
        """``begin`` says whether it may be started for this."""
        async with self._asking:
            try:
                async with asyncio.timeout(_READY):
                    if self._process is None or self._process.poll() is not None:
                        self.close()
                        if not begin:
                            raise NurseryError("Not running")
                        await self._begin()
                    message = json.dumps({"do": do, **what}).encode()
                    socket.send_fds(self._control, [message], list(descriptors))
                    answer, given = await _receive(self._control)
            except (OSError, TimeoutError) as err:
                self.close()
                raise NurseryError(f"No process: {err!r}") from err
        if not answer:
            raise NurseryError("The process that loads Home Assistant's code has ended")
        found = json.loads(answer)
        if "error" in found:
            raise NurseryError(found["error"])
        return {**found, "given": given}

    async def async_worker(self, link: int, says: int, *, code: Path, room: str,
                           limits: dict | None, **what: Any) -> Worker:  # fmt: skip
        # From before, or what changes while it starts would go unnoticed.
        seen = limits and await self._in_thread(confine.watched, limits)
        found = await self.async_ask(
            "make", link, says, begin=True, code=str(code), room=room, limits=limits,
            imports=sorted(await self._in_thread(imports, code)), **what,
        )  # fmt: skip
        table = network.Table(found["given"]) if found["given"] else None
        worker = Worker(self, found["pid"], room, limits, found["missing"], table)
        if seen and not worker.missing:
            self._seen[worker] = seen
        self.workers.add(worker)
        return worker

    async def async_look(self) -> None:
        """See to it that what is hidden stays hidden, and that new devices are there."""

        def look(workers: list[Worker]) -> dict[Worker, tuple]:
            return {w: confine.watched(w.limits) for w in workers}

        now = await self._in_thread(look, list(self._seen))
        changed = [w for w, seen in now.items() if self._seen.get(w, seen) != seen]
        self._seen.update({w: now[w] for w in changed})
        if changed:
            await self.async_ask("put right", workers=[(w.pid, w.room, w.limits) for w in changed])

    def close(self) -> None:
        """And with it go all that came from it."""
        control, self._control = self._control, None
        process, self._process = self._process, None
        if control is not None:
            control.close()
        if process is not None:
            try:
                process.wait(1.0)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
