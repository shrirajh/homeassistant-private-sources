"""What runs in the other process in these tests. Ordinary code: nothing in it knows about a link."""

import asyncio
import datetime as dt
import functools
import json
import time
import zoneinfo

link = None  # for the tests that look behind the curtain
kept = {}


class Thing:
    kind = "thing"

    def __init__(self, name):
        self.name = name
        self.items = [1, 2]

    def rename(self, name):
        self.name = name
        return self

    async def slowly(self, value):
        await asyncio.sleep(0.01)
        return value, self.name

    def __len__(self):
        return len(self.items)


def make(name):
    return Thing(name)


def same(thing):
    kept.setdefault("thing", thing)
    return kept["thing"] is thing


def use_everything(world):
    out = {}
    out["isinstance"] = isinstance(world, type(world)), type(world).__name__
    out["len"] = len(world)
    out["contains"] = "b" in world, "z" in world
    out["iterated"] = sorted(world)
    out["item"] = world["a"]
    world["new"] = 3
    del world["b"]
    with world as inside:
        out["with"] = inside is world
    out["identity"] = world.child is world.child, world.child.parent is world
    out["equal"] = world.child == world.child
    world.colour = "red"
    try:
        world.fail(7)
    except KeyError as err:
        out["error"] = err.args, "In the other process" in err.__notes__[0]
    out["default"] = getattr(world, "nothing", "missing"), hasattr(world, "nothing")
    out["callable"] = callable(world), callable(world.child), callable(world.echo)
    out["zone"] = world.echo(dt.UTC) is dt.UTC, world.echo(zoneinfo.ZoneInfo("Europe/Paris"))
    out["dict is a dict"] = isinstance(world.settings, dict), dict(world.settings)
    out["changed in place"] = world.settings.setdefault("list", []).append(5)
    return out


def call_back(world, value):
    """Synchronous, into this process again, while this very function has not returned."""
    seen = []

    def inner(x):
        seen.append(x)
        return x * 2

    return world.apply(inner, value), seen


def nested(world, depth):
    return 0 if depth == 0 else 1 + world.apply(functools.partial(nested, world), depth - 1)


def spin(seconds=1e9):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        json.dumps(list(range(500)))
    return "done"


async def spin_soon():
    asyncio.get_running_loop().call_soon(spin)
    await asyncio.sleep(60)


async def cancelled_properly(world):
    world.colour = "asleep"
    try:
        await asyncio.sleep(60)
    except asyncio.CancelledError:
        world.colour = "cancelled"
        raise


async def awaits_the_host(world, value):
    first = await world.later(value)
    try:
        await world.later_fails()
    except ValueError as err:
        return first, str(err)


async def cancels_the_host(world):
    task = asyncio.create_task(world.forever())
    while world.colour != "waiting":
        await asyncio.sleep(0)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        return "cancelled"


async def from_a_thread(world):
    return await asyncio.to_thread(lambda: (world["a"], len(world)))


async def flood(world, times):
    for _ in range(times):
        world["a"]
    return times


async def flood_without_waiting(world, times):
    found = await asyncio.gather(*(world.later(i) for i in range(times)))
    assert found == list(range(1, times + 1))
    return times


def listen(world):
    heard = kept.setdefault("heard", [])

    def callback(value):
        heard.append(value)

    callback._hass_callback = True
    return world.listen(callback)


def heard():
    return list(kept.get("heard", []))


def atomic(world, rounds):
    """No await in here, so nothing else of ours may run in the middle of it."""
    kept["inside"] = True
    try:
        for _ in range(rounds):
            world["a"]
    finally:
        kept["inside"] = False


def was_inside():
    return kept.get("inside", False)


async def chatter(world, times):
    """Asks all the time, and does let others in between."""
    for _ in range(times):
        world["a"]
        await asyncio.sleep(0)
    return times


def ask_and_rest(world):
    # From a timer, so that nobody is going through what has come in at that moment.
    asyncio.get_running_loop().call_later(0.05, lambda: kept.update(answer=world.together()))


def answer():
    return kept.get("answer")


def exports():
    return len(link._exports)


class Forged:
    def __init__(self, *message):
        self.message = message


def forge():
    """What code that means harm would do: leave the proxies aside and write its own messages."""
    honest = link._box
    link._box = lambda value: list(value.message) if type(value) is Forged else honest(value)


def escape(world, how):
    forge()
    get, _call, special = 0, 3, 5
    if how == "class":
        return link._ask(get, world._psm_id, "__class__")
    if how == "init":
        return link._ask(get, world._psm_id, "__init__")
    if how == "globals":
        return link._ask(get, world.plain._psm_id, "__globals__")
    if how == "subclasses":
        return link._ask(special, world._psm_id, "__subclasshook__", ())
    if how == "bound":  # through a method that was never asked for
        return world.echo(Forged(7, world._psm_id, "__reduce__"))
    if how == "eval by name":
        return world.apply(Forged(9, "builtins", "eval"), "1+1")
    if how == "function by name":
        return world.apply(Forged(9, "asyncio.subprocess", "create_subprocess_shell"), "true")
    if how == "code":
        return world.code
    if how == "hidden":
        return world.secret
    if how == "module":
        return link.fetch("os")
    if how == "patch":
        link.fetch("collections").OrderedDict = None
        return "patched"


def bench(world, rounds):
    out = {}
    for name, what in (
        ("item", lambda: world["a"]),
        ("attribute", lambda: link._ask(0, world._psm_id, "number")),
        ("attribute, read again", lambda: world.number),
        ("method", lambda: world.echo(1)),
        ("callback into us and back", lambda: world.apply(int, 5)),
        ("a dict's entry", lambda: world.settings.get("x")),
    ):
        began = time.perf_counter()
        for _ in range(rounds):
            what()
        out[name] = (time.perf_counter() - began) / rounds * 1e6
    return out


def read_twice(world, change):
    """Without letting anything happen, and after something has."""
    first = world.number, world.settings["x"], "x" in world.settings, len(world.settings)
    again = world.number, dict(world.settings)
    asked = world.asked()
    change()
    return first, again, asked, (world.number, world.settings.get("x"), world.settings.get("y", 0))


async def read_across_an_await(world):
    before = world.number
    await world.later(0)
    return before, world.number


def large(world):
    return len(world.many), world.many[700], 699 in world.many, sum(world.many)


def raw(data):
    link._sock.send(data)


raw._hass_callback = True


class Opened:
    """Only ready to be gone through once somebody has begun."""

    def __init__(self, items):
        self._items, self._left = items, None

    def __aiter__(self):
        self._left = iter(self._items)
        return self

    async def __anext__(self):
        for item in self._left:
            return item
        raise StopAsyncIteration


class Shelf:
    """Something else does the going through, as many times as it is asked to."""

    def __init__(self, items):
        self._items = items

    async def __aiter__(self):
        for item in self._items:
            yield item


async def generated(items):
    for item in items:
        yield item


def streams(items):
    return [Opened(items), Shelf(items), generated(items)]


async def gone_through(streams):
    return [[item async for item in stream] for stream in streams]
