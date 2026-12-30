"""What runs in the other process in these tests. Ordinary code: nothing in it knows about a link."""

import asyncio
import copy
import datetime as dt
import functools
import json
import pickle
import time
import zoneinfo
from collections import OrderedDict, UserDict, defaultdict
from collections.abc import Mapping, Sequence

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


def _matched(value):
    match value:
        case {"a": first, **rest}:
            return "mapping", first, rest
        case [first, *rest]:
            return "sequence", first, rest
    return None


def _orjson(value):
    import orjson

    return orjson.dumps(value), orjson.dumps([{"in": value}], default=str), orjson.dumps(value, str)


def _yaml(value):
    import yaml

    return yaml.safe_dump(value), yaml.dump({"in": [value]})


#: What programs do with a dict, a list or a set, and expect of each to be one.
USES = {
    "json": lambda v: (json.dumps(v), json.dumps({"in": [v]}, indent=1), json.dumps(v, default=str)),
    "a json encoder": lambda v: (json.JSONEncoder(sort_keys=True).encode(v), OwnEncoder().encode(v)),
    "orjson": _orjson,
    "yaml": _yaml,
    "copy": lambda v: (type(copy.copy(v)).__name__, copy.copy(v)),
    "deepcopy": lambda v: (type(copy.deepcopy(v)).__name__, copy.deepcopy(v)),
    "pickle": lambda v: pickle.loads(pickle.dumps(v)),  # noqa: S301
    "match": _matched,
    "repr": repr,
    "str": lambda v: f"{v} {v!r}",
    "len": lambda v: (len(v), v.__len__(), bool(v)),
    "in": lambda v: ("a" in v, 3 in v, v.__contains__(3)),
    "equal": lambda v: (v == copy.deepcopy(v), copy.deepcopy(v) == v, v != v),
    "sorted": sorted,
    "reversed": lambda v: list(reversed(v)),
    "star": lambda v: [*v],
    "as arguments": lambda v: dict(**v),
    "of its kind": lambda v: (isinstance(v, dict), isinstance(v, list), isinstance(v, Mapping),
                              isinstance(v, Sequence), type(v).__name__),
    "or": lambda v: v | {"z": 1},
    "or, right": lambda v: {"z": 1} | v,
    "union": lambda v: {7} | v,
    "difference": lambda v: v - {3},
    "added": lambda v: v + [1],
    "added, right": lambda v: [1] + v,
    "added, wrong": lambda v: (1,) + v,
    "added in place": lambda v: [0].__iadd__(v),
    "slice": lambda v: v[:2],
    "updated": lambda v: {"b": 0, **v} | dict(v),
}  # fmt: skip


class OwnEncoder(json.JSONEncoder):
    def default(self, value):
        return sorted(value) if isinstance(value, (set, frozenset)) else super().default(value)


def used(world):
    """Each of them, as text. Also what goes wrong is to go wrong in the same way."""
    out = {}
    for name in ("a_dict", "a_list", "a_set", "an_ordered_dict", "nothing_in_it"):
        for use, how in USES.items():
            try:
                out[f"{name}: {use}"] = repr(how(getattr(world, name)))
            except Exception as err:
                out[f"{name}: {use}"] = f"{type(err).__name__}: {err}"
    return out


def used_as_an_extension(world):
    from isolation.written import know_stand_ins

    know_stand_ins()
    return used(world)


class Named(dict):
    """A dict with something else to it."""


def kept_by(entry):
    """What it stores there it has a hold of as well, and expects the two to be the same."""
    mine = {"a": 1}
    entry.runtime_data = mine
    mine["later"] = 2
    entry.runtime_data["last"] = 3
    named = Named(b=1)
    named.also = "this"
    entry.named = named
    return entry.runtime_data is mine, mine, entry.named is named, entry.named.also


def of_its_own_kinds():
    return [Named(a=1), defaultdict(list, a=[1]), OrderedDict(a={"b": 1})]


def about_an_enumeration(member, mixed, plain):
    """Of a module that is not loaded here, and is not to be loaded for this."""
    import sys

    loaded = "homeassistant.components.calendar" in sys.modules
    found = {
        "equal": (member == 2, member & 2, int(member), member.value, str(member)),
        "more than one": (repr(member | 1), repr(member & 0), repr(~member), (member | 1).name),
        "in": (type(member)(2) in member, type(member)(1) in member),
        "text": (mixed == "motion", mixed.value, mixed.name, f"{mixed}", {mixed: 1}["motion"]),
        "json": json.dumps([member, mixed]), "names": (type(member).__name__, plain.name),
        "isinstance": (isinstance(member, int), isinstance(mixed, str)),
        "loaded before": loaded, "loaded after": "homeassistant.components.calendar" in sys.modules,
    }  # fmt: skip
    # Somebody who needs the real one after all, later.
    from homeassistant.components.calendar import CalendarEntityFeature as Real

    found["real"] = (Real.DELETE_EVENT in member, Real.CREATE_EVENT in member,
                     Real(member) is Real.DELETE_EVENT, member == Real.DELETE_EVENT)  # fmt: skip
    return found, member, mixed


def name_of(member, _more):
    return member.name


def exported(name):
    """How many of that name the other side still has a hold of."""
    return sum(getattr(e.value, "__name__", "") == name for e in link._exports.values())


def is_busy(world):
    """It is told something and let go of, while this goes on asking without letting anything run."""
    told = []
    world.answer(told.append)
    for _ in range(20):
        world.held_by_us = len(world)
        time.sleep(0.01)
    return lambda: list(told)


def hears_news(world):
    """Stands still for the host, which has more to say meanwhile than the answer."""
    found, told = [], []
    link.news["noted"] = lambda *what: found.append(what)
    world.answer(told.append)
    return found, lambda: list(told)


class Chained(UserDict):
    """Goes through what is in another one, as Home Assistant's variables for scripts do."""

    def __iter__(self):
        return iter(self.data)


def iterators():
    return [Chained({"a": 1}), iter({"b": 2}), iter([])]


def about_a_user(user, asks):
    kept["user"] = user
    return [user.id, user.is_active, user.name if asks else None]


def last_commands(record):
    """What an integration does that measures how long voice commands take."""
    found = []
    for run, debug in [i for runs in record.pipeline_debug.values() for i in runs.items()]:
        events = [(str(e.type), e.data, e.timestamp) for e in debug.events]
        found.append((run, debug.timestamp, events))
    return found


def asks_what_was_said(record, what):
    [debug] = [d for runs in record.pipeline_debug.values() for d in runs.values()]
    return str(getattr(debug, what))


def rewrites_what_was_said(record):
    [debug] = [d for runs in record.pipeline_debug.values() for d in runs.values()]
    first, refused = debug.events[0], []
    for name, change in (
        ("the list", lambda: debug.events.clear()),
        ("when", lambda: setattr(debug, "timestamp", "never")),
        ("an event", lambda: setattr(first, "type", "error")),
        ("its data", lambda: first.data.update(conversation_id="another")),
        ("another run", lambda: record.pipeline_debug["kitchen"].clear()),
    ):
        try:
            change()
        except (AttributeError, PermissionError):
            refused.append(name)
    return refused
