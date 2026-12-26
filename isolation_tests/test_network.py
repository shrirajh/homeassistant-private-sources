"""Where an extension may connect to. A network of the test's own, in which nothing is real: some
addresses of the internet and some of the house are all this machine, and it answers to them."""

from __future__ import annotations

import asyncio
import ctypes
import functools
import os
import socket
import struct
import subprocess
import sys

import pytest

pytest.importorskip("msgpack")

from isolation import names as names_module
from isolation.names import Names, addresses, asked_for
from isolation.network import is_near, rules

pytestmark = pytest.mark.asyncio

KNOWN = {
    "api.vendor.test": ["198.51.100.7"], "other.test": ["198.51.100.8"],
    "nas.test": ["192.168.77.7"], "trick.vendor.test": ["192.168.77.7"],
    "both.vendor.test": ["198.51.100.7", "2001:db8::7"],
}  # fmt: skip


def question(name: str, kind: int = 1) -> bytes:
    labels = b"".join(bytes([len(x)]) + x.encode() for x in name.split("."))
    return (
        struct.pack("!HHHHHH", 0x1234, 0x0100, 1, 0, 0, 0)
        + labels
        + struct.pack("!BHH", 0, kind, 1)
    )


def answer(message: bytes) -> bytes:
    """What a name server says. The name is said once and pointed at from then on."""
    name = asked_for(message)
    kind = struct.unpack_from("!H", message, 12 + len(name) + 2)[0]
    family = {1: socket.AF_INET, 28: socket.AF_INET6}.get(kind)
    found = [socket.inet_pton(family, a) for a in KNOWN.get(name, ()) if (":" in a) == (kind == 28)]
    end = 12 + len(name) + 6
    head = message[:2] + struct.pack(
        "!HHHHH", 0x8180 | (0 if name in KNOWN else 3), 1, len(found), 0, 0
    )
    return head + message[12:end] + b"".join(
        b"\xc0\x0c" + struct.pack("!HHIH", kind, 1, 60, len(a)) + a for a in found)  # fmt: skip


@pytest.fixture
async def server():
    """A name server, over both ways of asking it."""
    asked = []

    class Server(asyncio.DatagramProtocol):
        def connection_made(self, transport):
            self.transport = transport

        def datagram_received(self, data, addr):
            asked.append(asked_for(data))
            self.transport.sendto(answer(data), addr)

    async def tcp(reader, writer):
        (size,) = struct.unpack("!H", await reader.readexactly(2))
        said = answer(await reader.readexactly(size))
        writer.write(struct.pack("!H", len(said)) + said)
        writer.close()

    loop = asyncio.get_running_loop()
    transport, _ = await loop.create_datagram_endpoint(Server, local_addr=("127.0.0.1", 0))
    port = transport.get_extra_info("sockname")[1]
    stream = await asyncio.start_server(tcp, "127.0.0.1", port)
    yield ("127.0.0.1", port), asked
    transport.close()
    stream.close()


async def test_what_is_allowed_becomes_prefixes() -> None:
    assert rules({}) is None and rules({"internet": "all", "lan": "all"}) is None
    found = dict(rules({"internet": "listed", "lan": "none",
                        "hosts": ["*.x.net", "203.0.113.0/24", "192.168.1.5"]}))  # fmt: skip
    assert found["0.0.0.0/0"] is False and found["203.0.113.0/24"] is True
    assert "192.168.1.5/32" not in found, "nothing in the house, then not that either"
    assert dict(rules({"internet": "none", "lan": "all"}))["192.168.0.0/16"] is True
    assert is_near("192.168.1.5") and is_near("fe80::1") and not is_near("8.8.8.8")


@pytest.mark.parametrize("over_tcp", [False, True])
async def test_names_are_looked_up_for_those_that_may(server, over_tcp: bool) -> None:
    upstream, asked = server
    opened = []
    names = Names({"internet": "listed", "lan": "none", "hosts": ["*.vendor.test"]},
                  lambda a, yes: opened.append((a, yes)), [upstream])  # fmt: skip
    ask = functools.partial(names.async_answer, over_tcp=over_tcp)
    assert addresses(await ask(question("api.vendor.test"))) == ["198.51.100.7"]
    assert addresses(await ask(question("both.vendor.test", 28))) == ["2001:db8::7"]
    assert opened == [("198.51.100.7", True), ("2001:db8::7", True)]
    asked.clear()
    refused = await ask(question("other.test"))
    assert refused[3] & 15 == 3 and asked == [], "there is no such name, and nobody was asked"
    assert (await ask(question("trick.vendor.test")))[3] & 15 == 3, "leads into the house"
    assert dict(names.turned_away) == {"other.test": 1, "trick.vendor.test": 1}
    assert len(opened) == 2
    assert await ask(b"nonsense") is None and await ask(question("x") + b"\xff" * 3) is not None


async def test_names_of_the_house_are_known_by_where_they_lead(server) -> None:
    upstream, _ = server
    names = Names({"internet": "none", "lan": "all"}, lambda *_: pytest.fail("all of it is open"),
                  [upstream])  # fmt: skip
    assert addresses(await names.async_answer(question("nas.test"), over_tcp=False))
    assert not addresses(await names.async_answer(question("api.vendor.test"), over_tcp=False))
    assert dict(names.turned_away) == {"api.vendor.test": 1}


async def test_only_so_many_addresses_stay_open(server, monkeypatch) -> None:
    monkeypatch.setattr(names_module, "_MOST", 2)
    opened = []
    names = Names({"internet": "listed", "lan": "none", "hosts": ["*"]},
                  lambda a, yes: opened.append((a, yes)), [server[0]])  # fmt: skip
    for address in ("198.51.100.1", "198.51.100.2", "198.51.100.1", "198.51.100.3"):
        names._let_through(address)
    assert opened[-2:] == [("198.51.100.3", True), ("198.51.100.2", False)], "the longest unused"


async def test_the_next_name_server_is_asked_if_one_is_gone(server, monkeypatch) -> None:
    gone, silent = (socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for _ in range(2))
    for one in (gone, silent):
        one.bind(("127.0.0.1", 0))
    where = gone.getsockname()
    gone.close()  # and the system says so
    network = {"internet": "all", "lan": "none"}
    names = Names(network, lambda *_: None, [where, server[0]])
    found = await names.async_answer(question("api.vendor.test"), over_tcp=False)
    assert addresses(found) == ["198.51.100.7"]
    monkeypatch.setattr(names_module, "_PATIENCE", 0.05)
    names = Names(network, lambda *_: None, [silent.getsockname()])
    assert await names.async_answer(question("api.vendor.test"), over_tcp=False) is None
    silent.close()


# --- by the system --------------------------------------------------------------------------------

if os.geteuid() == 0:
    from test_manager import about, add_entry, add_on, hass, helper  # noqa: F401


@pytest.fixture
def own_network():
    """For this thread, and those that it starts."""
    libc = ctypes.CDLL(None, use_errno=True)
    before = os.open("/proc/thread-self/ns/net", os.O_RDONLY)
    assert libc.unshare(0x40000000) == 0, os.strerror(ctypes.get_errno())
    for command in ("link set lo up", "addr add 198.51.100.7/32 dev lo",
                    "addr add 198.51.100.8/32 dev lo", "addr add 192.168.77.7/32 dev lo"):  # fmt: skip
        subprocess.run(["ip", *command.split()], check=True)
    yield
    assert libc.setns(before, 0x40000000) == 0
    os.close(before)


@pytest.mark.skipif(os.geteuid() != 0, reason="only root can ask the system for this")
async def test_an_extension_gets_only_where_it_may(
    own_network,
    server,
    hass,
    add_on,
    monkeypatch,  # noqa: F811
) -> None:
    async def hello(reader, writer):
        await reader.readuntil(b"\r\n\r\n")
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\nConnection: close\r\n\r\nhello")
        writer.close()

    web = await asyncio.start_server(hello, "0.0.0.0", 0)  # noqa: S104 - of the made-up network
    port = web.sockets[0].getsockname()[1]
    add_on.install("1.0.0", access={
        "network": {"internet": "listed", "lan": "none", "hosts": ["*.vendor.test"]}})  # fmt: skip
    from homeassistant.setup import async_setup_component

    for one in ("network", "psm_reloader"):
        assert await async_setup_component(hass, one, {})
    host = sys.modules["custom_components.psm_reloader.isolation.host"]
    monkeypatch.setattr(host, "Names", functools.partial(host.Names, upstream=[server[0]]))
    await add_entry(hass)

    places = {
        "allowed": f"web api.vendor.test:{port}", "by a program": f"program api.vendor.test:{port}",
        "another name": f"web other.test:{port}", "a name for the house": f"web trick.vendor.test:{port}",
        "an address": f"tcp 198.51.100.8:{port}", "in the house": f"tcp 192.168.77.7:{port}",
        "home assistant": f"tcp 127.0.0.1:{port}", "over ipv6": f"tcp ::ffff:198.51.100.8:{port}",
    }  # fmt: skip

    async def reach() -> dict[str, str]:
        found = (await about(hass, reach=list(places.values())))["reach"]
        return {name: found[place] for name, place in places.items()}

    found = await reach()
    assert (found.pop("allowed"), found.pop("by a program")) == ("hello", "hello")
    for name in ("another name", "a name for the house"):
        assert "ClientConnector" in found.pop(name), name
    assert set(found) == {"an address", "in the house", "home assistant", "over ipv6"}
    assert all("PermissionError" in said for said in found.values()), found
    manager = hass.data["psm_reloader"]["manager"]
    told = (await manager.async_about())["tryout"]
    assert told["not_confined"] == []
    assert {"other.test", "trick.vendor.test"} <= told["turned_away"]["names"].keys()
    assert {"198.51.100.8", "192.168.77.7", "127.0.0.1"} <= set(told["turned_away"]["addresses"])

    add_on.install("1.0.0", access={"network": {"internet": "none", "lan": "all"}})
    await helper().async_reload_integration(hass, "tryout")
    places = {"nas": f"web nas.test:{port}", "vendor": f"web api.vendor.test:{port}",
              "address": f"tcp 198.51.100.7:{port}"}  # fmt: skip
    found = await reach()
    assert found["nas"] == "hello" and "PermissionError" in found["address"]
    assert "ClientConnector" in found["vendor"]

    add_on.install("1.0.0", access={})
    await helper().async_reload_integration(hass, "tryout")
    places = {"address": f"tcp 198.51.100.7:{port}"}
    assert await reach() == {"address": "connected"}, "and without limits there is nothing at all"
    web.close()
