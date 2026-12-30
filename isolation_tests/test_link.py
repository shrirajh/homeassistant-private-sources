"""The boundary on its own: that it behaves like Python, and that it isolates."""

from __future__ import annotations

import asyncio
import builtins
import gc
import json
import socket
import ssl
import statistics
import threading
import traceback
import zoneinfo
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import guest_code
import pytest
from isolation import agent, machines, tls
from isolation import link as link_module
from isolation.link import GuestLost, Link, Policy

from conftest import certificate, until

pytestmark = pytest.mark.asyncio


class World:
    """Stands for Home Assistant here."""

    number = 1

    def __init__(self) -> None:
        self.held = {"a": 1, "b": 2}
        self.settings = {"x": 1}
        self.colour = None
        self.secret = "hunter2"
        self.listeners = []
        self.child = Child(self)
        self.plain = lambda: None
        self.code = self.plain.__code__

    def __len__(self):
        return len(self.held)

    def __contains__(self, key):
        return key in self.held

    def __iter__(self):
        return iter(self.held)

    def __getitem__(self, key):
        return self.held[key]

    def __setitem__(self, key, value):
        self.held[key] = value

    def __delitem__(self, key):
        del self.held[key]

    def __enter__(self):
        return self

    def __exit__(self, *_error):
        return None

    def fail(self, code):
        raise KeyError(code)

    def echo(self, value):
        return value

    def apply(self, function, value):
        return function(value)

    async def later(self, value):
        await asyncio.sleep(0)
        return value + 1

    async def later_fails(self):
        raise ValueError("on purpose")

    async def forever(self):
        self.colour = "waiting"
        try:
            await asyncio.sleep(60)
        except asyncio.CancelledError:
            self.colour = "cancelled"
            raise

    def listen(self, callback):
        self.listeners.append(callback)
        return lambda: self.listeners.remove(callback)


class Child:
    def __init__(self, parent):
        self.parent = parent


# --- like Python --------------------------------------------------------------------


@pytest.mark.parametrize("sealed", [False, True], ids=["pipe", "tls"])
async def test_the_guest_uses_the_hosts_objects_as_its_own(guest, sealed: bool) -> None:
    world = World()
    out = await guest(sealed=sealed)("use_everything", world)
    assert out["isinstance"] == (True, "World")
    assert out["len"] == 2 and out["contains"] == (True, False)
    assert out["iterated"] == ["a", "b"] and out["item"] == 1
    assert out["with"] is True
    assert out["identity"] == (True, True) and out["equal"] is True
    assert out["error"] == ((7,), True)
    assert out["default"] == ("missing", False)
    assert out["callable"] == (False, False, True)
    assert out["zone"] == (True, zoneinfo.ZoneInfo("Europe/Paris"))
    assert out["dict is a dict"] == (True, {"x": 1})
    # And what it did to them has happened here, to the very objects.
    assert world.held == {"a": 1, "new": 3} and world.colour == "red"
    assert world.settings == {"x": 1, "list": [5]}


async def test_the_host_uses_the_guests_objects(guest) -> None:
    it = guest()
    thing = await it("make", "one")
    assert type(thing).__name__ == "Thing" and thing.name == "one" and len(thing) == 2
    assert thing.rename("two") is thing, "the same object is the same proxy"
    assert asyncio.iscoroutinefunction(thing.slowly) or thing.slowly.__code__.co_flags & 0x80
    assert await thing.slowly(3) == (3, "two")
    assert await it("same", thing) is True, "and is itself again when it comes home"


async def test_calls_nest_through_both_processes(guest) -> None:
    it, world = guest(), World()
    assert await it("call_back", world, 4) == (8, [4])
    assert await it("nested", world, 20) == 20


async def test_reading_twice_asks_once_until_something_happens(guest) -> None:
    it, world = guest(), World()

    def change() -> None:
        world.number, world.settings = 2, {"y": 5}

    def asked() -> int:
        return sum(n for (cls, name), n in it.link.asked.items() if name in ("number", "contents"))

    world.asked = asked
    first, again, count, after = await it("read_twice", world, change)
    assert first == (1, 1, True, 1) and again == (1, {"x": 1})
    assert count == 2, "once for the number and once for the dict"
    assert after == (2, None, 5), "and never what it was before"


async def test_what_was_read_is_forgotten_by_the_next_step(guest) -> None:
    it, world = guest(), World()

    async def later(_value):
        world.number = 7

    world.later = later
    assert await it("read_across_an_await", world) == (1, 7)


async def test_a_large_list_is_asked_for_piece_by_piece(guest) -> None:
    it, world = guest(), World()
    world.many = list(range(1000))
    assert await it("large", world) == (1000, 700, True, sum(range(1000)))


async def test_awaiting_and_cancelling_go_across(guest) -> None:
    it, world = guest(), World()
    assert await it("awaits_the_host", world, 1) == (2, "on purpose")
    assert await it("cancels_the_host", world) == "cancelled" and world.colour == "cancelled"

    world.colour = None
    task = await it.begin("cancelled_properly", world)
    await until(lambda: world.colour == "asleep")
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await until(lambda: world.colour == "cancelled")  # it had its say on the way out


async def test_streams_are_gone_through_from_either_side(guest) -> None:
    it, items = guest(policy=Policy(modules=("collections",))), [1, "two", {"three": 3}]
    opened, shelf, generated = await it("streams", items)
    for stream in (opened, shelf, shelf, generated):
        assert [item async for item in stream] == items
    assert await opened.__aiter__().__anext__() == 1, "written out, as some do"
    assert await it("gone_through", guest_code.streams(items)) == [items] * 3


async def test_the_hosts_containers_do_for_everything_that_real_ones_do(guest) -> None:
    """What is written in C looks into them, or goes by the exact type."""
    there = SimpleNamespace(
        a_dict={"a": 1, "b": {"c": [1, {"d": None}]}}, a_list=[3, 1, 2], a_set={3},
        an_ordered_dict=OrderedDict(a=1, b=OrderedDict(c=[2])), nothing_in_it={},
    )  # fmt: skip
    theirs, ours = await guest()("used_as_an_extension", there), guest_code.used(there)
    # That one PyYAML does not write at all, for want of knowing it. Here it has become a dict.
    for one in (theirs, ours):
        one.pop("an_ordered_dict: yaml")
    named = {k: v.replace("collections.", "") for k, v in ours.items()}
    assert theirs == named


async def test_what_the_guest_gives_away_is_its_own_when_it_gets_it_back(guest) -> None:
    entry = SimpleNamespace()
    it = guest()
    same, mine, named, also = await it("kept_by", entry)
    assert same and named and also == "this"
    assert mine == {"a": 1, "later": 2, "last": 3}
    found = await it("of_its_own_kinds")
    assert all(isinstance(one, dict) for one in found)
    assert json.dumps(found) == '[{"a": 1}, {"a": [1]}, {"a": {"b": 1}}]', "really one"


async def test_an_enumeration_does_not_bring_its_module_along(guest) -> None:
    """For one number in a state's attributes that would be a whole integration."""
    pytest.importorskip("homeassistant")
    from homeassistant.components.binary_sensor import BinarySensorDeviceClass
    from homeassistant.components.calendar import CalendarEntityFeature
    from homeassistant.const import EntityCategory

    it, member = guest(), CalendarEntityFeature.DELETE_EVENT
    assert member == 2
    args = member, BinarySensorDeviceClass.MOTION, EntityCategory.CONFIG
    found, member_again, mixed_again = await it("about_an_enumeration", *args)
    ours, *_ = guest_code.about_an_enumeration(*args)
    assert found.pop("loaded after") is found.pop("loaded before") is False
    del ours["loaded after"], ours["loaded before"]
    assert found == ours
    assert member_again is member and mixed_again is BinarySensorDeviceClass.MOTION


class Telling(World):
    """Tells of something new for the first time with a call, which has to wait until the guest does
    not stand still any more, and then with news, which do not."""

    def __init__(self, link: Link, what) -> None:
        super().__init__()
        self.link, self.what = link, what

    def answer(self, note):
        self.link.tell(note, self.what)
        self.link.tell_news("noted", self.what)


@pytest.mark.parametrize("kind", ["enumeration", "object"])
async def test_news_may_have_in_them_what_a_call_before_them_was_the_first_to_have(
    guest, kind: str
) -> None:
    what = Child(None)
    if kind == "enumeration":
        what = pytest.importorskip("homeassistant.const").EntityCategory.CONFIG
    it = guest()
    found, told = await it("hears_news", Telling(it.link, what))
    assert list(found) == [(what,)]
    await until(lambda: told() == [what])
    assert not it.lost


class Once(World):
    """Calls something one time and has no use for it any more, as a timer does."""

    def __init__(self, link: Link) -> None:
        super().__init__()
        self.link = link

    def answer(self, note):
        self.link.tell(note, "it is time")


async def test_what_is_called_once_and_let_go_is_called(guest) -> None:
    it = guest()
    told = await it("is_busy", Once(it.link))
    await until(lambda: told() == ["it is time"])
    exports = await it.link.fetch_async("guest_code", "exported")
    await until(lambda: not exports("append"))


async def test_what_could_not_be_sent_is_not_taken_for_known(guest) -> None:
    it, new = guest(), pytest.importorskip("homeassistant.const").EntityCategory.CONFIG
    with pytest.raises(UnicodeEncodeError):
        await it("name_of", new, "\ud800")
    assert await it("name_of", new, "") == "CONFIG"


async def test_other_threads_of_the_guest_may_ask_too(guest) -> None:
    assert await guest()("from_a_thread", World()) == (1, 2)


async def test_callbacks_arrive_in_order(guest) -> None:
    it, world = guest(), World()
    stop = await it("listen", world)
    for i in range(500):
        world.listeners[0](i)
    assert await it("heard") == list(range(500))
    stop()
    assert world.listeners == [], "the host's own function came back to it as itself"


async def test_nothing_of_the_guests_runs_in_the_middle_of_its_code(guest) -> None:
    """The host asks while the guest is inside a stretch without an await."""
    it, world = guest(), World()
    was_inside = await it.link.fetch_async("guest_code", "was_inside")
    atomic = asyncio.create_task(it("atomic", world, 4000))
    seen = []
    while not atomic.done():
        seen.append(was_inside())
        await asyncio.sleep(0)
    assert seen and not any(seen)


async def test_both_asking_at_once_is_not_the_end(guest) -> None:
    it, world = guest(), World()
    make = await it.link.fetch_async("guest_code", "make")
    busy = await it.begin("chatter", world, 2000)
    count = 0
    while not busy.done():
        assert make(str(count)).name == str(count)
        count += 1
        await asyncio.sleep(0)
    assert count and await busy == 2000 and not it.lost


async def test_a_request_right_behind_an_answer_is_not_forgotten(guest) -> None:
    """Both in one piece: the guest takes its answer, and nothing more comes to wake it."""
    it, world = guest(), World()
    make = await it.link.fetch_async("guest_code", "make")
    asked = asyncio.get_running_loop().create_future()

    def together():
        it.link._write = lambda: None

        def both():
            del it.link._write
            asked.set_result(asyncio.ensure_future(it.link._ask_async(3, make._psm_id, ("x",), {})))

        asyncio.get_running_loop().call_soon(both)
        return "answered"

    world.together = together
    await it("ask_and_rest", world)
    thing = await asyncio.wait_for(await asked, 30)
    assert thing.name == "x" and await it("answer") == "answered"


async def test_what_is_no_longer_used_is_let_go(guest) -> None:
    it, world = guest(), World()
    await it("use_everything", world)
    for i in range(200):
        await it("make", str(i))
    gc.collect()

    def let_go() -> bool:
        it.link.ping()  # what is no longer used is said along with the next message
        return len(it.link._exports) < 10

    await until(let_go)
    assert await it("exports") < 20


# --- isolated ------------------------------------------------------------------------


async def test_a_guest_that_hangs_does_not_hold_up_the_host(guest) -> None:
    """What happened on 26 December, with a wall in between."""
    it, world = guest(), World()
    await it("listen", world)
    hanging = await it.begin("spin")
    for i in range(1000):
        world.listeners[0](i)  # nor does calling into it, if the answer is of no interest
        await asyncio.sleep(0)
    assert not hanging.done() and not it.lost
    assert it.link.waited == {}, "at no time did the host stand still for it"
    it.process.kill()
    with pytest.raises(GuestLost):
        await hanging


async def test_the_host_stands_still_for_no_longer_than_the_deadline(guest) -> None:
    it = guest(deadline=0.3)
    make = await it.link.fetch_async("guest_code", "make")
    hanging = await it.begin("spin")
    with pytest.raises(GuestLost, match=r"No answer within 0\.3 s"):
        make("x")
    [why] = it.lost
    assert why.startswith("No answer within 0.3 s when asked for a call, by test_link.py:")
    assert it.process.wait(30) == -9
    with pytest.raises(GuestLost):
        await hanging
    with pytest.raises(GuestLost):
        make("y")


class Clock:
    """Stands still, but for what is said to take time."""

    def __init__(self) -> None:
        self.now = 1000.0
        self.monotonic = self.perf_counter = lambda: self.now


@pytest.mark.parametrize("how", ["one at a time", "all at once"])
async def test_a_guest_that_asks_without_end_leaves_the_host_its_time(monkeypatch, how) -> None:
    """Counted on a clock of our own, for on a real one it would depend on what else the computer
    is doing."""
    clock, timers = Clock(), []
    monkeypatch.setattr(link_module, "time", clock)
    ours, theirs = socket.socketpair()
    link = Link(ours, host=True, share=0.005)
    link._loop = SimpleNamespace(
        call_later=lambda after, what: timers.append(after), remove_reader=link._loop.remove_reader
    )
    served = 0

    class Thing:
        @property
        def slow(self) -> int:
            nonlocal served
            served += 1
            clock.now += 0.001
            return 1

    ident = link._export(Thing())[1]
    question = [link_module._CALL, 2, 2, link_module._GET, ident, "slow"]
    link._reply = lambda *_answer: None

    def read() -> None:
        # The next one is there as soon as we look, however often we do.
        if how == "one at a time" and not link._frames:
            link._frames.append(question)

    link._read = read
    link._frames.extend([question] * (3 if how == "one at a time" else 1000))
    for turn in range(1, 4):
        link._drain()
        assert served == 6 * turn, "its share of 5 ms, and the one that went over"
        assert timers == [pytest.approx(0.006)] * turn, "and the others get as much"
        assert link._draining, "until then, what comes in waits"
        clock.now += 0.006
    link._read = lambda: None
    link.close("The test is over")
    theirs.close()


@pytest.mark.parametrize("how", ["flood", "flood_without_waiting"])
async def test_a_flood_is_answered_all_the_same(guest, how: str) -> None:
    it, turns = guest(), 0
    flood = await it.begin(how, World(), 5000)
    while not flood.done():
        await asyncio.sleep(0)
        turns += 1
    assert await flood == 5000 and turns and not it.lost


async def test_a_guest_that_dies_is_noticed_at_once(guest) -> None:
    it, world = guest(), World()
    waiting = await it.begin("cancelled_properly", world)
    await until(lambda: world.colour == "asleep")
    it.process.kill()
    with pytest.raises(GuestLost):
        await waiting
    [why] = it.lost
    assert "ended" in why or "gone" in why, "by the end of the connection, not by its silence"


@pytest.mark.parametrize(
    ("how", "said"),
    [
        ("class", "__class__ is not available"),
        ("init", "__init__ is not available"),
        ("globals", "__globals__ is not available"),
        ("subclasses", "__subclasshook__ is not available"),
        ("bound", "__reduce__ is not available"),
        ("eval by name", "no permission for the module builtins"),
        ("function by name", "no permission for the module asyncio.subprocess"),
        ("code", "code objects stay where they are"),
        ("hidden", "no permission for World.secret"),
        ("module", "no permission for the module os"),
        ("patch", "may not patch collections"),
    ],
)
async def test_what_is_not_allowed_is_refused_by_the_host(guest, how: str, said: str) -> None:
    it = guest(policy=Policy(modules=("collections",), hidden=frozenset({"World.secret"})))
    with pytest.raises((PermissionError, AttributeError), match=said):
        await it("escape", World(), how)


async def test_nonsense_ends_the_guest_and_not_the_host(guest) -> None:
    it = guest()
    await it("make", "x")
    raw = await it.link.fetch_async("guest_code", "raw")
    raw(b"\x05\x00\x00\x00\xc1\xc1\xc1\xc1\xc1")
    await until(lambda: it.lost)
    assert len(it.lost) == 1 and "Nonsense" in it.lost[0]


async def test_only_what_is_the_guests_can_be_held_for_it(guest) -> None:
    link = guest().link
    for wrong in ([19, "x", [2]], [19, [1], [2]], [19, None, 5]):
        with pytest.raises(ValueError, match="nothing that can be held"):
            link._unbox(wrong)


async def test_patching_the_host_is_a_permission_like_any_other(guest, monkeypatch) -> None:
    import collections

    monkeypatch.setattr(collections, "OrderedDict", collections.OrderedDict)
    it = guest(policy=Policy(modules=("collections",), patch=True))
    assert await it("escape", World(), "patch") == "patched"
    assert collections.OrderedDict is None


async def test_large_things_go_over_tls_too(guest) -> None:
    it, world = guest(sealed=True), World()
    large = "x" * 5_000_000
    make = await it.link.fetch_async("guest_code", "make")
    thing = make(large)
    assert thing.name == large and await it("nested", world, 20) == 20


# --- what it costs ---------------------------------------------------------------------


@pytest.mark.parametrize("sealed", [False, True], ids=["pipe", "tls"])
async def test_what_it_costs(guest, capsys, sealed: bool) -> None:
    it, world = guest(sealed=sealed), World()
    runs = [await it("bench", world, 2000) for _ in range(5)]
    with capsys.disabled():
        print()
        for name in runs[0]:
            print(f"  {name}: {statistics.median(r[name] for r in runs):.0f} us")


def _goes_through(them):
    yield from them


async def test_the_end_of_an_iterator_is_the_end_of_it(guest) -> None:
    """Python looks at what the error for that has in it, and ends the whole process if there is
    nothing."""
    chained, some, none = await guest()("iterators")
    assert dict(chained) == {"a": 1} and [*_goes_through(chained)] == [*chained.keys()] == ["a"]
    assert [*_goes_through(some)] == ["b"] and [*_goes_through(none)] == []


async def test_an_error_is_a_whole_one_whatever_they_say_is_in_it() -> None:
    kinds = [k for k in vars(builtins).values() if isinstance(k, type) and issubclass(k, Exception)]
    assert len(kinds) > 50
    for kind in (*kinds, type("Own", (StopIteration,), {}), type("Two", (OSError, KeyError), {})):
        for args in ((), ("x",), (None,) * 5, ("a", b"b", 1, 2, "c"), ("x", [ValueError()])):
            if (made := link_module._make_error(kind, args)) is None:
                assert issubclass(kind, (UnicodeError, BaseExceptionGroup, OSError)), kind
                continue
            assert type(made) is kind and made.args == args
            "".join(traceback.format_exception(made))
            for name in dir(made):
                getattr(made, name, None)
            if isinstance(made, StopIteration):
                assert [*_goes_through(Ends(made))] == []


class Ends:
    def __init__(self, error: Exception) -> None:
        self.error = error

    def __iter__(self):
        return self

    def __next__(self):
        raise self.error


# --- over TLS, when the other side is gone without a word ------------------------------------


def _shaken(there: socket.socket, room: Path) -> ssl.SSLSocket:
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(room / "there.crt", room / "there.key")
    return context.wrap_socket(there, server_side=True)


def _is_well(connection: ssl.SSLSocket) -> bool:
    """It has nothing to read yet, and that is all there is to say about it."""
    with pytest.raises(OSError) as told:
        connection.recv(1)
    return isinstance(told.value, ssl.SSLWantReadError)


@pytest.fixture
def connect(tmp_path):
    """Two ends of a connection. Made in other threads, for that is where Home Assistant has them
    from, and making one takes away what this is about."""
    certificate("there", tmp_path)

    def one() -> tuple[ssl.SSLSocket, ssl.SSLSocket]:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
        with socket.create_server(("127.0.0.1", 0)) as listening:
            here = socket.create_connection(listening.getsockname())
            there, _ = listening.accept()
        with ThreadPoolExecutor(1) as other:
            shaking = other.submit(_shaken, there, tmp_path)
            here, there = context.wrap_socket(here), shaking.result()
        there.sendall(b".")
        assert here.recv(1) == b"."
        here.setblocking(False)
        return here, there

    yield lambda: asyncio.to_thread(one)
    tls.forget_errors()


@pytest.mark.parametrize("by", ["reading", "writing"])
async def test_one_that_is_lost_takes_no_other_connection_along(connect, by) -> None:
    """Home Assistant has others in the same thread, and so do we: the next one of the same
    extension, for a start."""
    (lost, there), (other, _other_there) = await connect(), await connect()
    assert _is_well(other)
    link = Link(lost, host=True)
    there.shutdown(socket.SHUT_RDWR)
    link.ping()  # to which the answer is that there is nobody
    if by == "writing":
        link.ping()
        assert "Broken pipe" in link.closed
    await until(lambda: link.closed)
    assert _is_well(other)


async def test_nor_does_a_machine_that_hangs_up(connect, tmp_path, monkeypatch) -> None:
    """What is asked of one is asked in threads, and those are for everybody as well."""
    other, _other_there = await connect()
    agent.make_identity(tmp_path, "home-assistant")
    gone, send = threading.Event(), agent.send
    listening = socket.create_server(("127.0.0.1", 0))

    def hang_up() -> None:
        with _shaken(listening.accept()[0], tmp_path) as there:
            there.shutdown(socket.SHUT_RDWR)
        gone.set()

    def send_too_late(*what) -> None:
        gone.wait(10)
        send(*what)
        send(*what)

    monkeypatch.setattr(agent, "send", send_too_late)
    garage = machines.Machine(
        tmp_path, "Garage", *listening.getsockname(), (tmp_path / "there.crt").read_text()
    )
    with listening, ThreadPoolExecutor(1) as there:
        there.submit(hang_up)
        with pytest.raises(machines.MachineError, match="Broken pipe"):
            garage.ask({"do": "about"})
    assert _is_well(other)
