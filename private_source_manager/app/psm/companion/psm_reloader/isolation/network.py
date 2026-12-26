"""Where an extension may connect to, held to by the system.

Its process, and whatever that starts, is in a control group of its own, and the kernel asks a small
program of ours about each connection and each packet that leaves the group. That looks the address
up in a table: the longest prefix that fits says yes or no. No library, language or trick in the
process makes a difference to that, for nothing in there takes part.

Names are the host's to resolve. Whatever server a question is sent to, it arrives at ``names``, and
the addresses that are given out there for a permitted name are put into the table first. Two hosts
at the same address, as behind large providers, cannot be told apart by this.

Written without a compiler: the programs are a dozen lines each and never change. Runs in the
nursery, which has the rights to it, and the table can be written to in Home Assistant as well. On
another machine both are done by ``gate``."""

from __future__ import annotations

import contextlib
import ctypes
import errno
import ipaddress
import os
import platform
import socket
import struct
from collections.abc import Iterator
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Final

_libc = ctypes.CDLL(None, use_errno=True)
_BPF: Final = {"x86_64": 321, "aarch64": 280}

_MAP_CREATE, _MAP_LOOKUP, _MAP_UPDATE, _MAP_DELETE, _MAP_NEXT, _LOAD, _ATTACH = (
    0, 1, 2, 3, 4, 5, 8,
)  # fmt: skip
_HASH_LRU, _TRIE = 9, 11
_ON_PACKETS, _ON_ADDRESSES = 8, 18  # kinds of programs
_MULTI: Final = 2  # beside whatever else is attached
_ENTRIES: Final = 8192
_REFUSED: Final = 256

#: Everything that is not the internet.
NEARBY: Final = (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16", "100.64.0.0/10",
    "127.0.0.0/8", "0.0.0.0/8", "224.0.0.0/4", "240.0.0.0/4",
    "::/127", "fc00::/7", "fe80::/10", "ff00::/8",
)  # fmt: skip

_NEARBY: Final = [ipaddress.ip_network(prefix) for prefix in NEARBY]

Rule = tuple[str, bool]
#: Everywhere. For one that is only kept from what is closed to all of them.
EVERYWHERE: Final[list[Rule]] = [("0.0.0.0/0", True), ("::/0", True)]


def own_addresses() -> list[str]:
    """Of this machine, besides those that begin with 127."""
    found = set()
    with contextlib.suppress(OSError):
        before = ""
        for line in Path("/proc/net/fib_trie").read_text("ascii").splitlines():
            if "/32 host LOCAL" in line:
                found.add(before.split()[-1])
            before = line
    with contextlib.suppress(OSError):
        for line in Path("/proc/net/if_inet6").read_text("ascii").splitlines():
            found.add(str(ipaddress.IPv6Address(int(line.split()[0], 16))))
    return sorted(a for a in found if not a.startswith("127.") and a != "::1")


def closed_to_all(port: int | None) -> dict[str, Any]:
    """Home Assistant's own web server, on this machine. Somebody may have it that whoever is in the
    house needs no password, and an extension is in the house: it would sign in as its owner."""
    return {"ports": [port], "addresses": own_addresses()} if port else {}


def rules(network: dict[str, Any]) -> list[Rule] | None:
    """``{"internet": …, "lan": …, "hosts": […]}`` as prefixes. None if nothing is kept from it."""
    internet, lan = network.get("internet", "all"), network.get("lan", "all")
    if internet == lan == "all":
        return EVERYWHERE if network.get("closed") else None
    found = [("0.0.0.0/0", internet == "all"), ("::/0", internet == "all")]
    found += [(prefix, lan == "all") for prefix in NEARBY]
    for host in network.get("hosts", ()):
        with contextlib.suppress(ValueError):
            prefix = ipaddress.ip_network(host, strict=False)
            if (lan if is_near(prefix) else internet) != "none":
                found.append((str(prefix), True))
    return found


def may_reach(network: dict[str, Any], host: str) -> bool:
    """Whether Home Assistant may connect there on an extension's behalf. Its connections are not
    held back by any of the above, and a name is not looked up to find out where it leads."""
    if rules(network) is None:
        return True
    host = host.strip("[]").lower()
    with contextlib.suppress(ValueError):
        address = ipaddress.ip_address(host)
        found = [(ipaddress.ip_network(p), a) for p, a in rules(network)]
        fits = [(p.prefixlen, a) for p, a in found if p.version == address.version and address in p]
        return max(fits)[1] if fits else False
    return any(fnmatchcase(host, str(p).lower()) for p in network.get("hosts", ()))


def is_near(address: Any) -> bool:
    """Of an address, or a range of them."""
    whole = ipaddress.ip_network(address)
    return any(whole.version == near.version and whole.subnet_of(near) for near in _NEARBY)


# ------------------------------------------------------------------------ the kernel --


def _bpf(command: int, form: str, *values: Any) -> int:
    attributes = struct.pack(form, *values).ljust(128, b"\0")
    number = _BPF.get(platform.machine())
    if number is None:
        raise OSError(errno.ENOSYS, "not on this kind of machine")
    answer = _libc.syscall(
        ctypes.c_long(number), ctypes.c_long(command), attributes, ctypes.c_long(len(attributes))
    )
    if answer < 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))
    return answer


def _at(buffer: Any) -> int:
    return ctypes.addressof(buffer)


def _buffer(data: bytes) -> Any:
    return ctypes.create_string_buffer(data, len(data))


class Table:
    """From addresses to whether they may be reached, and which have been refused."""

    def __init__(self, descriptors: list[int]) -> None:
        self.v4, self.v6, self.refused4, self.refused6 = self.descriptors = descriptors

    @classmethod
    def make(cls) -> Table:
        return cls([
            _bpf(_MAP_CREATE, "IIIII", _TRIE, 8, 4, _ENTRIES, 1),
            _bpf(_MAP_CREATE, "IIIII", _TRIE, 20, 4, _ENTRIES, 1),
            _bpf(_MAP_CREATE, "IIIII", _HASH_LRU, 4, 4, _REFUSED, 0),
            _bpf(_MAP_CREATE, "IIIII", _HASH_LRU, 16, 4, _REFUSED, 0),
        ])  # fmt: skip

    def set(self, prefix: str, allowed: bool) -> None:
        network = ipaddress.ip_network(prefix)
        packed, length = network.network_address.packed, network.prefixlen
        if network.version == 4:
            self._write(self.v4, struct.pack("I", length) + packed, allowed)
            # Programs that speak IPv6 only say IPv4 addresses like this.
            packed, length = b"\0" * 10 + b"\xff\xff" + packed, length + 96
        self._write(self.v6, struct.pack("I", length) + packed, allowed)

    @staticmethod
    def _write(table: int, key: bytes, allowed: bool) -> None:
        one, value = _buffer(key), _buffer(struct.pack("I", allowed))
        _bpf(_MAP_UPDATE, "IIQQQ", table, 0, _at(one), _at(value), 0)

    def forget(self, address: str) -> None:
        packed = ipaddress.ip_address(address).packed
        keys = [(self.v6, struct.pack("I", 128) + packed.rjust(16, b"\0"))]
        if len(packed) == 4:
            mapped = b"\0" * 10 + b"\xff\xff" + packed
            keys = [(self.v4, struct.pack("I", 32) + packed),
                    (self.v6, struct.pack("I", 128) + mapped)]  # fmt: skip
        for table, key in keys:
            with contextlib.suppress(OSError):
                one = _buffer(key)
                _bpf(_MAP_DELETE, "IIQQQ", table, 0, _at(one), 0, 0)

    def turned_away(self) -> Iterator[str]:
        """Addresses that something was sent to in vain, as far as they are still known."""
        for table, size in ((self.refused4, 4), (self.refused6, 16)):
            key, following = None, _buffer(bytes(size))
            while True:
                try:
                    _bpf(_MAP_NEXT, "IIQQQ", table, 0, _at(key) if key else 0, _at(following), 0)
                except OSError:
                    break
                key = _buffer(following.raw)
                address = ipaddress.ip_address(following.raw)
                if (text := str(getattr(address, "ipv4_mapped", None) or address)) != _PROBE:
                    yield text

    def close(self) -> None:
        for one in self.descriptors:
            os.close(one)


# ---------------------------------------------------------------------- the programs --

_R0, _R1, _R2, _R3, _R4, _R6, _STACK = 0, 1, 2, 3, 4, 6, 10
_ALLOW, _DENY = "allow", "deny"


class _Program:
    """Just enough of an assembler."""

    def __init__(self) -> None:
        self._lines: list[tuple[int, int, int, Any, int]] = []
        self._labels: dict[str, int] = {}

    def _add(self, code: int, to: int = 0, by: int = 0, offset: Any = 0, value: int = 0) -> None:
        self._lines.append((code, to, by, offset, value))

    def label(self, name: str) -> None:
        self._labels[name] = len(self._lines)

    def move(self, to: int, value: int) -> None:
        self._add(0xB7, to, value=value)

    def copy(self, to: int, by: int) -> None:
        self._add(0xBF, to, by)

    def add(self, to: int, value: int) -> None:
        self._add(0x07, to, value=value)

    def load(self, to: int, by: int, offset: int) -> None:
        self._add(0x61, to, by, offset)

    def store(self, to: int, offset: int, by: int) -> None:
        self._add(0x63, to, by, offset)

    def store_value(self, to: int, offset: int, value: int) -> None:
        self._add(0x62, to, 0, offset, value)

    def mask(self, to: int, value: int) -> None:
        self._add(0x57, to, value=value)

    def if_none(self, what: int, label: str) -> None:
        self._add(0x15, what, 0, label)

    def if_equal(self, what: int, value: int, label: str) -> None:
        """Of 32 bits. To compare all 64 the system would take a value that has the highest of
        these set for a negative one, and no address would ever be equal to that."""
        self._add(0x16, what, 0, label, value)

    def go(self, label: str) -> None:
        self._add(0x05, offset=label)

    def if_not_equal(self, what: int, value: int, label: str) -> None:
        self._add(0x56, what, 0, label, value)

    def table(self, to: int, descriptor: int) -> None:
        self._add(0x18, to, 1, 0, descriptor)
        self._add(0)

    def call(self, helper: int) -> None:
        self._add(0x85, value=helper)

    def leave(self) -> None:
        self._add(0x95)

    def look_up(self, table: int, refused: int, size: int) -> None:
        """The address is on the stack, right below its top, with room for the length before it."""
        self.store_value(_STACK, -size - 4, size * 8)
        self.table(_R1, table)
        self.copy(_R2, _STACK)
        self.add(_R2, -size - 4)
        self.call(1)
        self.if_none(_R0, f"no{size}")
        self.load(_R0, _R0, 0)
        self.if_not_equal(_R0, 0, _ALLOW)
        self.label(f"no{size}")
        # Written down, for somebody may want to allow it.
        self.store_value(_STACK, -size - 8, 1)
        self.table(_R1, refused)
        self.copy(_R2, _STACK)
        self.add(_R2, -size)
        self.copy(_R3, _STACK)
        self.add(_R3, -size - 8)
        self.move(_R4, 0)
        self.call(2)
        self.move(_R0, 0)
        self.leave()

    def finish(self) -> bytes:
        self.label(_ALLOW)
        self.move(_R0, 1)
        self.leave()
        out = b""
        for at, (code, to, by, offset, value) in enumerate(self._lines):
            if isinstance(offset, str):
                offset = self._labels[offset] - at - 1
            out += struct.pack("BBhi", code, to | by << 4, offset, _signed(value))
        return out


def _signed(value: int) -> int:
    return value - (1 << 32) if value >= 1 << 31 else value


def _as_loaded(data: bytes) -> int:
    """What a program sees that loads these bytes as a number."""
    return struct.unpack("I", data)[0]


_FAMILY, _IP4, _IP6, _PORT = 0, 4, 8, 24  # in what is asked about an address
_PROTOCOL: Final = 16  # of a packet
_DNS: Final = _as_loaded(struct.pack("!HH", 53, 0))


def _closed(p: _Program, version: int, closed: dict[str, Any]) -> None:
    """Some ports of this machine, whatever address of its somebody uses. The port is in R2."""
    ports, own = closed.get("ports") or (), closed.get("addresses") or ()
    for port in ports:
        p.if_equal(_R2, _as_loaded(struct.pack("!HH", port, 0)), "own?")
    p.go("open")
    p.label("own?")
    known = [ipaddress.ip_address(a).packed for a in own]
    four = [_as_loaded(a) for a in known if len(a) == 4]

    def is_one_of(offset: int) -> None:  # of the IPv4 address there
        p.load(_R2, _R6, offset)
        for one in (0, *four):
            p.if_equal(_R2, one, _DENY)
        p.mask(_R2, 0xFF)
        p.if_equal(_R2, 127, _DENY)

    if version == 4:
        is_one_of(_IP4)
        p.go("open")
        return
    for number, one in enumerate([bytes(15) + b"\1", bytes(16), *(a for a in known if a[4:])]):
        for word in range(4):
            p.load(_R2, _R6, _IP6 + 4 * word)
            p.if_not_equal(_R2, _as_loaded(one[4 * word : 4 * word + 4]), f"not {number}")
        p.go(_DENY)
        p.label(f"not {number}")
    for word, value in enumerate((bytes(4), bytes(4), b"\0\0\xff\xff")):
        p.load(_R2, _R6, _IP6 + 4 * word)
        p.if_not_equal(_R2, _as_loaded(value), "open")
    is_one_of(_IP6 + 12)
    p.go("open")


def _asked_about_address(
    table: Table, version: int, names: int, closed: dict[str, Any] | None = None
) -> bytes:
    """Before a connection is made, or something is sent without one. If ``names`` is 0 then name
    lookups go to where they always do."""
    p = _Program()
    p.copy(_R6, _R1)
    p.load(_R2, _R6, _PORT)
    if closed and closed.get("ports"):
        _closed(p, version, closed)
        p.label(_DENY)
        p.move(_R0, 0)
        p.leave()
        p.label("open")
        p.load(_R2, _R6, _PORT)
    if names:
        p.if_not_equal(_R2, _DNS, "ordinary")
        # A question for a name server, whichever that is.
        if version == 4:
            p.store_value(_R6, _IP4, _as_loaded(socket.inet_aton("127.0.0.1")))
        else:
            for word, value in enumerate((0, 0, 0, _as_loaded(b"\0\0\0\1"))):
                p.move(_R3, value)
                p.store(_R6, _IP6 + 4 * word, _R3)
        p.move(_R3, _as_loaded(struct.pack("!HH", names, 0)))
        p.store(_R6, _PORT, _R3)
        p.move(_R0, 1)
        p.leave()
    p.label("ordinary")
    if version == 4:
        p.load(_R2, _R6, _IP4)
        p.store(_STACK, -4, _R2)
        p.look_up(table.v4, table.refused4, 4)
    else:
        for word in range(4):
            p.load(_R2, _R6, _IP6 + 4 * word)
            p.store(_STACK, -16 + 4 * word, _R2)
        p.look_up(table.v6, table.refused6, 16)
    return p.finish()


def _answer_seems_from(version: int, names: int, server: str) -> bytes:
    """Whoever asked a name server wants to hear from that one, and not from us."""
    p = _Program()
    p.copy(_R6, _R1)
    p.load(_R2, _R6, _PORT)
    p.if_not_equal(_R2, _as_loaded(struct.pack("!HH", names, 0)), _ALLOW)
    packed = ipaddress.ip_address(server).packed
    for word in range(0, len(packed), 4):
        p.move(_R3, _as_loaded(packed[word : word + 4]))
        p.store(_R6, (_IP4 if version == 4 else _IP6) + word, _R3)
    p.move(_R3, _DNS)
    p.store(_R6, _PORT, _R3)
    return p.finish()


def _asked_about_packet(table: Table) -> bytes:
    """What gets this far has been asked about already, mostly. Not so what needs no connection
    and is no UDP, a ping for one."""
    p = _Program()
    p.copy(_R6, _R1)
    p.load(_R2, _R6, _PROTOCOL)
    p.if_equal(_R2, socket.htons(0x86DD), "six")
    p.if_not_equal(_R2, socket.htons(0x0800), _ALLOW)
    for version, offset, size in ((4, 16, 4), (6, 24, 16)):
        if version == 6:
            p.label("six")
        p.copy(_R1, _R6)
        p.move(_R2, offset)
        p.copy(_R3, _STACK)
        p.add(_R3, -size)
        p.move(_R4, size)
        p.call(26)
        p.if_not_equal(_R0, 0, "unread")
        if version == 4:
            p.load(_R2, _STACK, -4)
            p.mask(_R2, 0xFF)
            p.if_equal(_R2, 127, _ALLOW)  # to itself, which was asked about when it connected
            p.look_up(table.v4, table.refused4, 4)
        else:
            p.load(_R2, _STACK, -16)
            p.if_not_equal(_R2, 0, "far")
            p.load(_R2, _STACK, -12)
            p.if_not_equal(_R2, 0, "far")
            p.load(_R2, _STACK, -8)
            p.if_equal(_R2, 0, _ALLOW)
            p.label("far")
            p.look_up(table.v6, table.refused6, 16)
    p.label("unread")
    p.move(_R0, 0)
    p.leave()
    return p.finish()


def _attach(group: int, kind: int, where: int, code: bytes) -> None:
    text, license_ = _buffer(code), _buffer(b"MIT\0")
    said = ctypes.create_string_buffer(1 << 16)
    form = "IIQQIIQII16sII"
    more = (kind, len(code) // 8, _at(text), _at(license_))
    end = (0, 0, b"psm_network", 0, where)
    try:
        program = _bpf(_LOAD, form, *more, 0, 0, 0, *end)
    except OSError as err:
        with contextlib.suppress(OSError):
            os.close(_bpf(_LOAD, form, *more, 1, len(said), _at(said), *end))
        why = said.value.decode("utf-8", "replace").strip().splitlines()[-3:]
        raise OSError(err.errno, f"{err.strerror}: {' / '.join(why)}") from err
    try:
        _bpf(_ATTACH, "IIII", group, program, where, _MULTI)
    finally:
        os.close(program)


#: Refused to everybody, and nobody's: it is set aside for documentation. By this it can be told
#: whether the programs are asked at all.
_PROBE: Final = "192.0.2.1"
_FSOPEN, _FSCONFIG, _FSMOUNT = 430, 431, 432  # the same on both kinds of machines


def _system_call(number: int, *args: Any) -> int:
    answer = _libc.syscall(ctypes.c_long(number), *args)
    if answer < 0:
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))
    return answer


@contextlib.contextmanager
def _groups() -> Iterator[int]:
    """The system's control groups, as an open directory. Mounted for us alone and at no place, so
    it does not matter how, or whether, the machine has them mounted itself."""
    kind = _system_call(_FSOPEN, b"cgroup2", 1)
    try:
        _system_call(_FSCONFIG, kind, 6, None, None, 0)
        mounted = _system_call(_FSMOUNT, kind, 1, 0)
    finally:
        os.close(kind)
    try:
        inside = os.open(".", os.O_RDONLY | os.O_DIRECTORY, dir_fd=mounted)
        try:
            yield inside
        finally:
            os.close(inside)
    finally:
        os.close(mounted)


def groups() -> list[str]:
    with _groups() as inside:
        return [n for n in os.listdir(inside) if n.startswith("psm-")]


def enter(name: str) -> None:
    """This process, and those that it starts from here on. Makes sure that it has worked."""
    with _groups() as inside:
        members = os.open(f"{name}/cgroup.procs", os.O_WRONLY, dir_fd=inside)
        try:
            os.write(members, b"0")
        finally:
            os.close(members)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect((_PROBE, 9))  # which sends nothing yet
        except PermissionError:
            return
        except OSError as err:
            raise RuntimeError(f"The firewall is not asked: {err}") from err
    raise RuntimeError("The firewall is not asked")


def remove(name: str) -> None:
    """Once nobody is in there any more."""
    with _groups() as inside, contextlib.suppress(OSError):
        os.rmdir(name, dir_fd=inside)


class Group:
    """The control group of one extension. Made in the nursery, before its process is."""

    def __init__(
        self, name: str, allowed: list[Rule], names: int, servers: list[str],
        closed: dict[str, Any] | None = None,
    ) -> None:  # fmt: skip
        """``names`` is the port that name lookups are to go to, and ``servers`` who it would have
        asked. ``closed`` are ports of this machine that are not for extensions at all."""
        self._closed = closed
        self.table = Table.make()
        self._name = name
        try:
            for prefix, yes in allowed:
                self.table.set(prefix, yes)
            self.table.set(_PROBE, False)
            with _groups() as inside:
                os.mkdir(name, dir_fd=inside)
                group = os.open(name, os.O_RDONLY, dir_fd=inside)
            try:
                self._attach_all(group, names, servers)
            finally:
                os.close(group)
        except BaseException:
            self.close()
            raise

    def _attach_all(self, group: int, names: int, servers: list[str]) -> None:
        for version, connect, send, hear in ((4, 10, 14, 19), (6, 11, 15, 20)):
            code = _asked_about_address(self.table, version, names, self._closed)
            _attach(group, _ON_ADDRESSES, connect, code)
            _attach(group, _ON_ADDRESSES, send, code)
            server = next((s for s in servers if ipaddress.ip_address(s).version == version), None)
            if server is not None and names:
                _attach(group, _ON_ADDRESSES, hear, _answer_seems_from(version, names, server))
        _attach(group, _ON_PACKETS, 1, _asked_about_packet(self.table))

    def enter(self) -> None:
        enter(self._name)

    def close(self) -> None:
        self.table.close()
        remove(self._name)
