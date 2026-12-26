"""Name lookups of an extension whose network is limited.

Whatever name server its process asks, the question arrives here (see ``network``). If the name is
one that it may reach, the real server is asked, and the addresses in the answer are opened to the
extension before it hears of them. If not, there is no such name.

If it may reach everything in the house, a name that nobody has listed is looked up as well, and
given out if all its addresses are in the house. How else would one know: many a house has names of
its own under a public domain. So such a question does get as far as the house's name server."""

from __future__ import annotations

import asyncio
import contextlib
import ipaddress
import logging
import socket
import struct
from collections import OrderedDict
from collections.abc import Callable
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Final

from .network import is_near

_LOGGER = logging.getLogger(__name__)

_RESOLV_CONF: Final = Path("/etc/resolv.conf")
_PATIENCE: Final = 4.0  # seconds, for each server
_A, _AAAA = 1, 28
_MOST: Final = 4096  # addresses that are open at once
_REMEMBERED: Final = 200


def servers() -> list[str]:
    """Those of this machine."""
    found = []
    with contextlib.suppress(OSError):
        for line in _RESOLV_CONF.read_text("utf-8", "replace").splitlines():
            words = line.split()
            if len(words) > 1 and words[0] == "nameserver":
                with contextlib.suppress(ValueError):
                    found.append(str(ipaddress.ip_address(words[1].partition("%")[0])))
    return found or ["127.0.0.1"]


def _name_at(message: bytes, at: int) -> tuple[str, int]:
    """The name that begins there, and where it ends."""
    labels, end, jumps = [], None, 0
    while (size := message[at]) != 0:
        if size & 0xC0 == 0xC0:  # the rest of it has been said before
            end = end or at + 2
            at = (size & 0x3F) << 8 | message[at + 1]
            jumps += 1
            if jumps > 20:
                raise ValueError("a name that goes round in circles")
            continue
        labels.append(message[at + 1 : at + 1 + size].decode("ascii", "replace"))
        at += 1 + size
    return ".".join(labels).lower(), end or at + 1


def asked_for(message: bytes) -> str:
    if len(message) < 17 or message[2] & 0x80 or struct.unpack_from("!H", message, 4)[0] != 1:
        raise ValueError("not a question")
    return _name_at(message, 12)[0]


def addresses(message: bytes) -> list[str]:
    """All that an answer gives out."""
    questions, answers = struct.unpack_from("!HH", message, 4)
    at = 12
    for _ in range(questions):
        at = _name_at(message, at)[1] + 4
    found = []
    for _ in range(answers):
        at = _name_at(message, at)[1]
        kind, _class, _ttl, size = struct.unpack_from("!HHIH", message, at)
        at += 10
        if (kind, size) in ((_A, 4), (_AAAA, 16)):
            found.append(str(ipaddress.ip_address(message[at : at + size])))
        at += size
    return found


def _no_such_name(question: bytes) -> bytes:
    end = _name_at(question, 12)[1] + 4
    flags = 0x8000 | struct.unpack_from("!H", question, 2)[0] & 0x7900 | 0x0080 | 3
    return question[:2] + struct.pack("!HHHHH", flags, 1, 0, 0, 0) + question[12:end]


class _Asked(asyncio.DatagramProtocol):
    def __init__(self, names: Names) -> None:
        self._names = names

    def connection_made(self, transport: Any) -> None:
        self._transport = transport

    def datagram_received(self, data: bytes, addr: Any) -> None:
        self._names.spawn(self._reply(data, addr))

    async def _reply(self, data: bytes, addr: Any) -> None:
        if (answer := await self._names.async_answer(data, over_tcp=False)) is not None:
            self._transport.sendto(answer, addr)


class _Answered(asyncio.DatagramProtocol):
    def __init__(self, ident: bytes, answer: asyncio.Future[bytes]) -> None:
        self._ident, self._answer = ident, answer

    def datagram_received(self, data: bytes, addr: Any) -> None:
        if data[:2] == self._ident and not self._answer.done():
            self._answer.set_result(data)

    def error_received(self, exc: Exception) -> None:
        if not self._answer.done():
            self._answer.set_exception(exc)


class Names:
    def __init__(
        self, network: dict[str, Any], opened: Callable[[str, bool], None],
        upstream: list[tuple[str, int]] | None = None,
    ) -> None:  # fmt: skip
        """``opened`` is told of an address that may be reached from now on, or no longer."""
        self._internet, self._lan = network.get("internet", "all"), network.get("lan", "all")
        self._hosts = [h for h in network.get("hosts", ()) if "/" not in h]
        self._opened = opened
        self._given = upstream
        self._upstream = upstream or []
        self._open: OrderedDict[str, None] = OrderedDict()
        self._listening: list[Any] = []
        self._tasks: set[asyncio.Task] = set()
        self.port = 0
        #: Names that were asked for in vain, and how often.
        self.turned_away: OrderedDict[str, int] = OrderedDict()

    # --- deciding --------------------------------------------------------------------------

    def _listed(self, name: str) -> bool:
        return any(fnmatchcase(name, pattern) for pattern in self._hosts)

    def _may(self, name: str, address: str) -> bool:
        if is_near(address):
            return self._lan == "all" or (self._lan == "listed" and self._listed(name))
        return self._internet == "all" or (self._internet == "listed" and self._listed(name))

    def _worth_asking(self, name: str) -> bool:
        return "all" in (self._internet, self._lan) or self._listed(name)

    def _turn_away(self, name: str) -> None:
        self.turned_away[name] = self.turned_away.pop(name, 0) + 1
        if len(self.turned_away) > _REMEMBERED:
            self.turned_away.popitem(last=False)

    def _let_through(self, address: str) -> None:
        """To one of a few that are open. The table has those that are open to all."""
        if (self._lan if is_near(address) else self._internet) == "all":
            return
        if address not in self._open:
            self._opened(address, True)
            if len(self._open) >= _MOST:
                self._opened(self._open.popitem(last=False)[0], False)
        self._open[address] = None
        self._open.move_to_end(address)

    def begin_again(self) -> None:
        """There is a new process, with a table of its own."""
        self._open.clear()

    # --- asking and answering ----------------------------------------------------------------

    async def async_answer(self, question: bytes, *, over_tcp: bool) -> bytes | None:
        try:
            name = asked_for(question)
        except (ValueError, IndexError, struct.error):
            return None
        if not self._worth_asking(name):
            self._turn_away(name)
            return _no_such_name(question)
        answer = await self._async_ask(question, over_tcp=over_tcp)
        if answer is None:
            return None  # whoever asked will try again, as if we were not there
        try:
            found = addresses(answer)
        except (ValueError, IndexError, struct.error):
            return None
        if not all(self._may(name, address) for address in found):
            self._turn_away(name)
            return _no_such_name(question)
        for address in found:
            self._let_through(address)
        return answer

    async def _async_ask(self, question: bytes, *, over_tcp: bool) -> bytes | None:
        for server, port in self._upstream:
            with contextlib.suppress(OSError, TimeoutError, asyncio.IncompleteReadError):
                async with asyncio.timeout(_PATIENCE):
                    if over_tcp:
                        return await self._async_ask_tcp(question, server, port)
                    return await self._async_ask_udp(question, server, port)
        return None

    @staticmethod
    async def _async_ask_udp(question: bytes, server: str, port: int) -> bytes:
        loop = asyncio.get_running_loop()
        answer: asyncio.Future[bytes] = loop.create_future()
        transport, _ = await loop.create_datagram_endpoint(
            lambda: _Answered(question[:2], answer), remote_addr=(server, port)
        )
        try:
            transport.sendto(question)
            return await answer
        finally:
            transport.close()

    @staticmethod
    async def _async_ask_tcp(question: bytes, server: str, port: int) -> bytes:
        reader, writer = await asyncio.open_connection(server, port)
        try:
            writer.write(struct.pack("!H", len(question)) + question)
            (size,) = struct.unpack("!H", await reader.readexactly(2))
            return await reader.readexactly(size)
        finally:
            writer.close()

    async def _async_serve_tcp(self, reader: Any, writer: Any) -> None:
        with contextlib.suppress(OSError, asyncio.IncompleteReadError):
            while True:
                (size,) = struct.unpack("!H", await reader.readexactly(2))
                answer = await self.async_answer(await reader.readexactly(size), over_tcp=True)
                if answer is None:
                    break
                writer.write(struct.pack("!H", len(answer)) + answer)
                await writer.drain()
        writer.close()

    def spawn(self, work: Any) -> None:
        task = asyncio.ensure_future(work)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def async_start(self) -> int:
        """Answers with the port, which is the same for all the ways to ask."""
        if not self._given:
            self._upstream = [(server, 53) for server in await asyncio.to_thread(servers)]
        if self._listening:
            return self.port
        loop = asyncio.get_running_loop()
        for _ in range(20):
            sockets = _same_port()
            if sockets is not None:
                break
        else:
            raise OSError("No port is free for name lookups")
        self.port = sockets[0].getsockname()[1]
        for one in sockets:
            if one.type == socket.SOCK_DGRAM:
                transport, _ = await loop.create_datagram_endpoint(lambda: _Asked(self), sock=one)
                self._listening.append(transport)
            else:
                self._listening.append(await asyncio.start_server(self._async_serve_tcp, sock=one))
        return self.port

    def close(self) -> None:
        for one in self._listening:
            one.close()
        self._listening.clear()
        for task in list(self._tasks):
            task.cancel()


def _same_port() -> list[socket.socket] | None:
    """UDP and TCP, over IPv4 and, if there is any, IPv6. Only this machine can get to them."""
    made: list[socket.socket] = []
    port = 0
    try:
        for family, host in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
            for kind in (socket.SOCK_DGRAM, socket.SOCK_STREAM):
                try:
                    one = socket.socket(family, kind)
                except OSError:
                    continue  # there is no IPv6
                made.append(one)
                one.setblocking(False)
                try:
                    one.bind((host, port))
                except OSError as err:
                    if family == socket.AF_INET6 and err.errno not in (98, 48):
                        made.pop().close()  # none on this machine
                        continue
                    raise
                port = one.getsockname()[1]
        return made
    except OSError:  # somebody else has that one
        for one in made:
            one.close()
        return None
