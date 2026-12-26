"""Where an extension may connect to. A network of the test's own, in which nothing is real: some
addresses of the internet and some of the house are all this machine, and it answers to them."""

from __future__ import annotations

import asyncio
import contextlib
import ctypes
import functools
import os
import re
import secrets
import signal
import socket
import struct
import subprocess
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("msgpack")

from isolation import names as names_module
from isolation import network
from isolation.names import Names, addresses, asked_for
from isolation.network import is_near, rules

from conftest import until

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


@contextlib.asynccontextmanager
async def serving(address: str, port: int):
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
    transport, _ = await loop.create_datagram_endpoint(Server, local_addr=(address, port))
    port = transport.get_extra_info("sockname")[1]
    stream = await asyncio.start_server(tcp, address, port)
    yield (address, port), asked
    transport.close()
    stream.close()


@pytest.fixture
async def server():
    async with serving("127.0.0.1", 0) as found:
        yield found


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
    from isolation.machines import Machines
    from test_manager import about, add_entry, add_on, hass, helper  # noqa: F401
    from test_remote import There


@pytest.fixture
def own_network():
    """For this thread, and those that it starts. On a machine that has no control groups mounted,
    for that is its own affair."""
    libc = ctypes.CDLL(None, use_errno=True)
    kinds = {"net": 0x40000000, "mnt": 0x00020000}
    before = {k: os.open(f"/proc/thread-self/ns/{k}", os.O_RDONLY) for k in kinds}
    root, here = os.open("/", os.O_PATH), os.getcwd()
    assert libc.unshare(sum(kinds.values())) == 0, os.strerror(ctypes.get_errno())
    [resolver] = [s for s in names_module.servers() if not s.startswith("127.")][:1]
    for command in (
        "mount --make-rprivate /", "mount -t tmpfs -o ro nothing /sys/fs/cgroup",
        "ip link set lo up", *(f"ip addr add {a}/32 dev lo" for a in
                               ("198.51.100.7", "198.51.100.8", "198.51.100.207", "192.168.77.7",
                                "2001:db8::f7", resolver)),
    ):  # fmt: skip
        subprocess.run(command.split(), check=True)
    yield resolver
    # Only a process with one thread gets back. One of ours may still be reading Home Assistant's
    # code, if that is a version which the list was not made for.
    for thread in threading.enumerate():
        if thread.name == "psm-compare":
            thread.join()
    for kind, held in before.items():
        assert libc.setns(held, kinds[kind]) == 0
        os.close(held)
    # That leads to where those mounts begin, which is not our root if the tests run in a chroot.
    os.fchdir(root)
    os.chroot(".")
    os.chdir(here)
    os.close(root)


def group_of(hass) -> str:  # noqa: F811
    """That of the one extension there is. Others on this machine are none of ours."""
    process = hass.data["psm_reloader"]["manager"].extensions["tryout"].process
    pid = process.pid or process._pid
    [path] = re.findall(r"^0::(.*)$", Path(f"/proc/{pid}/cgroup").read_text(), re.MULTILINE)
    return path.rpartition("/")[2]


def gates(agent: int) -> list[int]:
    children = Path(f"/proc/{agent}/task/{agent}/children").read_text().split()
    return [int(c) for c in children if Path(f"/proc/{c}/comm").read_text() == "psm:gate\n"]


@pytest.mark.skipif(os.geteuid() != 0, reason="only root can ask the system for this")
@pytest.mark.parametrize("machine", [None, "Garage"])
async def test_an_extension_gets_only_where_it_may(
    machine: str | None,
    own_network,
    hass,
    add_on,
    tmp_path,
    tmp_path_factory,  # noqa: F811
) -> None:
    """Here and on another machine, to the letter."""
    async with contextlib.AsyncExitStack() as over:
        await over.enter_async_context(serving(own_network, 53))
        there = None
        if machine is not None:
            there = There(tmp_path_factory.mktemp("there") / "data")
            over.callback(there.stop)
            pair = Machines(tmp_path).pair
            await asyncio.to_thread(pair, machine, "127.0.0.1", *await there.code())
        await _only_where_it_may(hass, add_on, machine, there)


async def _only_where_it_may(hass, add_on, machine: str | None, there: There | None) -> None:  # noqa: F811
    install = functools.partial(add_on.install, "1.0.0", machine=machine)

    async def hello(reader, writer):
        await reader.readuntil(b"\r\n\r\n")
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 5\r\nConnection: close\r\n\r\nhello")
        writer.close()

    web = await asyncio.start_server(hello, "0.0.0.0", 0)  # noqa: S104 - of the made-up network
    port = web.sockets[0].getsockname()[1]
    listed = {"internet": "listed", "lan": "none", "hosts": ["*.vendor.test"]}
    install(access={"network": listed})
    from homeassistant.setup import async_setup_component

    for one in ("network", "psm_reloader"):
        assert await async_setup_component(hass, one, {})
    entry = await add_entry(hass)
    assert entry.state.value == "loaded", entry.reason
    first = group_of(hass)
    assert first.startswith("psm-") and first in network.groups()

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
    assert told["not_confined"] == [] and told["machine"] == machine
    assert told["memory"] > 1 << 20
    assert {"other.test", "trick.vendor.test"} <= told["turned_away"]["names"].keys()
    assert {"198.51.100.8", "192.168.77.7", "127.0.0.1"} <= set(told["turned_away"]["addresses"])

    install(access={"network": {"internet": "none", "lan": "all"}})
    await helper().async_reload_integration(hass, "tryout")
    places = {"nas": f"web nas.test:{port}", "vendor": f"web api.vendor.test:{port}",
              "address": f"tcp 198.51.100.7:{port}"}  # fmt: skip
    found = await reach()
    assert found["nas"] == "hello" and "PermissionError" in found["address"]
    assert "ClientConnector" in found["vendor"]

    if there is not None:
        # Without the one that decides, there is nothing that opens.
        install(access={"network": listed})
        await helper().async_reload_integration(hass, "tryout")
        [gate] = gates(there.process.pid)
        os.kill(gate, signal.SIGKILL)
        places = {"never asked for": f"web api.vendor.test:{port}"}
        assert "ClientConnector" in (await reach())["never asked for"]

    install(access={})
    await helper().async_reload_integration(hass, "tryout")
    places = {"address": f"tcp 198.51.100.7:{port}"}
    assert await reach() == {"address": "connected"}, "and without limits there is nothing at all"
    await until(lambda: first not in network.groups())
    assert there is None or gates(there.process.pid) == []

    # But for Home Assistant's own web server, where whoever is in the house may be let in without
    # a password. By none of the names of this machine, and whatever it may do otherwise.
    other = await asyncio.start_server(hello, "0.0.0.0", 0)  # noqa: S104
    hass.http = SimpleNamespace(server_port=port)
    for may in ({}, {"internet": "none", "lan": "all"}, {"internet": "all", "lan": "none"}):
        install(access={"network": may})
        await helper().async_reload_integration(hass, "tryout")
        here = ("127.0.0.1", "127.8.8.8", "0.0.0.0", "198.51.100.7", "192.168.77.7",  # noqa: S104
                "198.51.100.207", "::1", "::", "2001:db8::f7", "::ffff:127.0.0.1",
                "::ffff:0.0.0.0", "::ffff:198.51.100.8", "::ffff:198.51.100.207")  # fmt: skip
        places = {a: f"tcp {a}:{port}" for a in here}
        found = await reach()
        let = {name: said for name, said in found.items() if "PermissionError" not in said}
        assert let == {}, may
    install(access={})
    await helper().async_reload_integration(hass, "tryout")
    places = {"another port": f"tcp 198.51.100.7:{other.sockets[0].getsockname()[1]}"}
    assert await reach() == {"another port": "connected"}
    hass.http = None
    other.close()

    # If Home Assistant is gone all of a sudden, nothing is left behind either.
    install(access={"network": listed})
    await helper().async_reload_integration(hass, "tryout")
    last = group_of(hass)
    assert last in network.groups()
    if there is not None:
        there.stop()
    else:
        sys.modules["custom_components.psm_reloader.isolation.host"]._nursery.close()
    assert last not in network.groups()
    web.close()


@pytest.mark.skipif(os.geteuid() != 0, reason="only root can ask the system for this")
async def test_a_firewall_that_is_not_asked_is_no_firewall(own_network, monkeypatch) -> None:
    """Whatever the reason: whoever goes in finds out before anything else runs."""
    allowed = rules({"internet": "none", "lan": "all"})
    asked, deaf = (f"psm-test-{secrets.token_hex(6)}" for _ in range(2))

    def go_in(name: str) -> str:
        told, tell = os.pipe()
        if (child := os.fork()) == 0:
            try:
                network.enter(name)
                os.write(tell, b"in")
            except RuntimeError as err:
                os.write(tell, str(err).encode())
            finally:
                os._exit(0)
        os.waitpid(child, 0)
        said = os.read(told, 200).decode()
        os.close(told)
        os.close(tell)
        return said

    group = network.Group(asked, allowed, 5353, [])
    assert go_in(asked) == "in"
    group.close()
    monkeypatch.setattr(network, "_attach", lambda *_: None)
    group = network.Group(deaf, allowed, 5353, [])
    assert go_in(deaf).startswith("The firewall is not asked")
    group.close()
    assert not {asked, deaf} & set(network.groups())
