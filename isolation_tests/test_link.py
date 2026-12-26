"""The boundary on its own: that it behaves like Python, and that it isolates."""

from __future__ import annotations

import asyncio
import gc
import statistics
import time
import zoneinfo

import pytest
from isolation.link import GuestLost, Policy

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


async def longest_wait(until) -> float:
    """How long the host's loop was ever held up while something was going on."""
    worst, last = 0.0, time.monotonic()
    while not until():
        await asyncio.sleep(0.001)
        now = time.monotonic()
        worst, last = max(worst, now - last - 0.001), now
    return worst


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
    task = asyncio.create_task(it("cancelled_properly", world))
    await asyncio.sleep(0.1)
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    await asyncio.sleep(0.1)
    assert world.colour == "cancelled", "the guest had its say on the way out"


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
    it, world = guest(deadline=20.0), World()  # it waits for the end of that, however slow we are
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
    busy = asyncio.create_task(it("chatter", world, 0.5))
    count = 0
    while not busy.done():
        assert make(str(count)).name == str(count)
        count += 1
        await asyncio.sleep(0)
    assert count > 100 and await busy > 100 and not it.lost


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
    thing = await asyncio.wait_for(await asked, 2)
    assert thing.name == "x" and await it("answer") == "answered"


async def test_what_is_no_longer_used_is_let_go(guest) -> None:
    it, world = guest(), World()
    await it("use_everything", world)
    for i in range(200):
        await it("make", str(i))
    gc.collect()
    for _ in range(3):
        it.link.ping()
        await asyncio.sleep(0.05)
    assert len(it.link._exports) < 10
    assert await it("exports") < 20


# --- isolated ------------------------------------------------------------------------


async def test_a_guest_that_hangs_does_not_hold_up_the_host(guest) -> None:
    """What happened on 26 December, with a wall in between."""
    it = guest()
    hanging = asyncio.create_task(it("spin"))
    assert await longest_wait(iter([False] * 500 + [True]).__next__) < 0.05
    it.process.kill()
    with pytest.raises(GuestLost):
        await hanging


async def test_the_host_stands_still_for_no_longer_than_the_deadline(guest) -> None:
    it = guest(deadline=0.3)
    make = await it.link.fetch_async("guest_code", "make")
    asyncio.create_task(it("spin")).add_done_callback(lambda t: t.exception())
    await asyncio.sleep(0.05)
    began = time.monotonic()
    with pytest.raises(GuestLost, match=r"No answer within 0\.3 s"):
        make("x")
    assert 0.25 < time.monotonic() - began < 0.4
    [why] = it.lost
    assert why.startswith("No answer within 0.3 s when asked for a call, by test_link.py:")
    assert it.process.wait(2) == -9
    with pytest.raises(GuestLost):
        make("y")


async def test_a_callback_into_a_hanging_guest_costs_the_host_nothing(guest) -> None:
    it, world = guest(), World()
    await it("listen", world)
    asyncio.create_task(it("spin")).add_done_callback(lambda t: t.exception())
    await asyncio.sleep(0.05)
    began = time.monotonic()
    for i in range(1000):
        world.listeners[0](i)
    assert time.monotonic() - began < 0.1 and not it.lost


@pytest.mark.parametrize("how", ["flood", "flood_without_waiting"])
async def test_a_guest_that_asks_without_end_leaves_the_host_its_time(guest, how: str) -> None:
    it, world = guest(), World()
    flood = asyncio.create_task(it(how, world, 1.0))
    assert await longest_wait(flood.done) < 0.05
    assert await flood > 100


async def test_a_guest_that_dies_is_noticed_at_once(guest) -> None:
    it, world = guest(), World()
    waiting = asyncio.create_task(it("cancelled_properly", world))
    await asyncio.sleep(0.1)
    it.process.kill()
    began = time.monotonic()
    with pytest.raises(GuestLost):
        await waiting
    assert time.monotonic() - began < 0.1 and len(it.lost) == 1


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
    await asyncio.sleep(0.2)
    assert len(it.lost) == 1 and "Nonsense" in it.lost[0]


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
