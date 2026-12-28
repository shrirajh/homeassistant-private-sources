"""An integration moves into a process of its own, or back into Home Assistant, while that runs.

When its entries are unloaded it may leave something behind. As long as it stays where it is, its
next version finds that and goes on with it. One that moves begins anew. An address that the old
code still answers at, an action, or a timer would then be there beside the new ones. So all that
is taken away before it is set up again.

It may be anywhere in what Home Assistant keeps, and that is a lot. On a small machine it takes
seconds to go through, so everything else gets its turn in between."""

from __future__ import annotations

import asyncio
import contextlib
import functools
import os
import sys
import threading
import time
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path
from types import BuiltinFunctionType, FunctionType, MethodType, ModuleType
from typing import Any, Final

from homeassistant.config_entries import ConfigEntryState, support_entry_unload
from homeassistant.helpers.entity_platform import async_get_platforms
from homeassistant.setup import async_setup_component

from .shared import belongs_to
from .web import Front

#: How far to look into what is around a function: a job, a view, a wrapper, and what they hold.
_DEEP: Final = 5
#: What Home Assistant's own objects call a function that they were given.
_GIVEN: Final = ("action", "handler", "job", "listener_job", "target")
_PLAIN: Final = (str, bytes, int, float, type(None), ModuleType, BuiltinFunctionType)
#: Seconds until it is the others' turn.
_A_TURN: Final = 0.01
_NOTHING: Final = object()


class Its:
    """Tells what is an integration's own, by where its code is. Or that of some of them, for going
    through everything once is enough."""

    def __init__(self, places: dict[str, Iterable[Path]]) -> None:
        self.domains = frozenset(places)
        self._packages = tuple(f"custom_components.{domain}." for domain in places)
        self._places = tuple(f"{one}{os.sep}" for some in places.values() for one in some)
        #: What the classes say that were seen so far, for there are many of each.
        self._kinds: dict[type, tuple[bool, bool, bool]] = {}

    def of(self, module: Any) -> bool:
        return isinstance(module, str) and f"{module}.".startswith(self._packages)

    def below(self, path: Any) -> bool:
        return isinstance(path, (str, Path)) and f"{path}{os.sep}".startswith(self._places)

    def __call__(self, thing: Any, deep: int = _DEEP) -> bool:
        if isinstance(thing, _PLAIN):
            return False
        if isinstance(thing, Front):
            return thing.domain in self.domains
        if isinstance(thing, FunctionType):
            # What it says of itself may be the name of whoever has used it for a class.
            is_its, holds, proxy = self.of(thing.__globals__.get("__name__")), True, True
        else:
            kind = thing if isinstance(thing, type) else type(thing)
            if (known := self._kinds.get(kind)) is None:
                known = self.of(kind.__module__), _holds(kind), hasattr(kind, "_psm_link")
                self._kinds[kind] = known
            is_its, holds, proxy = known
        if proxy and (link := _look(thing, "_psm_link")) is not None:
            return getattr(link, "whose", None) in self.domains
        if is_its:
            return True
        return holds and deep > 0 and any(self(one, deep - 1) for one in _within(thing))


def _holds(kind: type) -> bool:
    """Whether one of these may have something in it that says whose it is."""
    return kind in (MethodType, tuple) or issubclass(kind, functools.partial) or (
        str(kind.__module__).startswith("homeassistant.")
    )  # fmt: skip


def _look(thing: Any, name: str) -> Any:
    """What it has under this name, without asking it for names that it does not know."""
    kind = type(thing)
    # Most have none, and to be told so by an error takes ten times as long.
    plain = kind.__getattribute__ is object.__getattribute__ and not hasattr(kind, "__getattr__")
    try:
        if plain:
            return getattr(thing, name, None)
        return object.__getattribute__(thing, name)
    except Exception:  # noqa: BLE001 - it may be worked out, and by anything
        return None


def _within(thing: Any) -> Iterator[Any]:
    """What may say whose it is, if it does not do so itself."""
    if isinstance(thing, FunctionType):
        yield _look(thing, "__wrapped__")
        for cell in thing.__closure__ or ():
            with contextlib.suppress(ValueError):  # nothing has been put in it yet
                yield cell.cell_contents
    elif isinstance(thing, MethodType):
        yield from (thing.__func__, thing.__self__)
    elif isinstance(thing, functools.partial):
        yield from (thing.func, *thing.args, *thing.keywords.values())
    elif type(thing) is tuple:
        yield from thing
    elif str(type(thing).__module__).startswith("homeassistant."):
        for name in _GIVEN:
            yield _look(thing, name)


async def async_why_not(hass: Any, domain: str, entries: list[Any]) -> str | None:
    """What would not go away, or not come back, is better left as it is."""
    if any(p.config_entry is None for p in async_get_platforms(hass, domain)):
        return "it has entities from configuration.yaml"
    loaded = any(e.state is ConfigEntryState.LOADED for e in entries)
    if loaded and not await support_entry_unload(hass, domain):
        return "it cannot be unloaded"
    return None


async def async_set_up_again(hass: Any, domain: str) -> bool:
    """One without entries, from what configuration.yaml said when Home Assistant started."""
    return await async_setup_component(hass, domain, hass.config_entries._hass_config)


async def async_take(hass: Any, its: Its, *, look: bool = True) -> list[str]:
    """Take all of it away. Answers with what stays until the next restart, if that is wanted."""
    await _bit_by_bit(_stop_what_runs(hass, its))  # or it could add something behind our back
    await _bit_by_bit(_take_addresses(hass, its))
    await _bit_by_bit(_take_actions(hass, its))
    await _bit_by_bit(_thin(hass.bus._listeners, its))
    await _bit_by_bit(_take_data(hass, its))
    for entry in hass.config_entries.async_entries():
        if entry.domain in its.domains:
            await _bit_by_bit(_thin(entry.update_listeners, its))
    await _bit_by_bit(_stop_what_runs(hass, its))
    if not look:
        return []
    stays = [f"a thread ({t.name})" for t in threading.enumerate()
             if its.of(type(t).__module__) or its(getattr(t, "_target", None))]  # fmt: skip
    return stays + await hass.async_add_executor_job(_replaced, its)


async def _bit_by_bit(steps: Iterator[None]) -> None:
    """Between any two steps something else may happen, so each looks at what there is then."""
    began = time.monotonic()
    for _ in steps:
        if time.monotonic() - began >= _A_TURN:
            await asyncio.sleep(0)
            began = time.monotonic()


def _stop_what_runs(hass: Any, its: Its) -> Iterator[None]:
    for timer in list(getattr(hass.loop, "_scheduled", ())):
        yield
        if not timer.cancelled() and (its(timer._callback) or its(tuple(timer._args or ()))):
            timer.cancel()
    for task in asyncio.all_tasks(hass.loop) - {asyncio.current_task()}:
        yield
        code = getattr(task.get_coro(), "cr_code", None)
        if code is not None and its.below(code.co_filename):
            task.cancel()


def _take_actions(hass: Any, its: Its) -> Iterator[None]:
    for domain, actions in hass.services.async_services().items():
        for name, action in actions.items():
            yield
            if its(action) and hass.services.async_services_for_domain(domain).get(name) is action:
                hass.services.async_remove(domain, name)


def _take_addresses(hass: Any, its: Its) -> Iterator[None]:
    """The first one that was registered for an address answers there, so an old one would do so."""
    if getattr(hass, "http", None) is None:
        return
    router = hass.http.app.router

    def is_its(resource: Any) -> bool:
        if its.below(getattr(resource, "_directory", None)):
            return True
        return any(
            its(route.handler)
            or (isinstance(route.handler, functools.partial)
                and any(its.below(one) for one in route.handler.args))
            for route in resource
        )  # fmt: skip

    gone = []
    for resource in router.resources():
        yield
        if is_its(resource):
            gone.append(resource)
    for held in (router._resources, *router._resource_index.values()):
        held[:] = [r for r in held if not any(r is one for one in gone)]
    for name in [n for n, r in router._named_resources.items() if any(r is one for one in gone)]:
        del router._named_resources[name]


def _take_data(hass: Any, its: Its) -> Iterator[None]:
    """Commands of its pages, signals, tools for assistants: all of that is in here somewhere."""
    others = {e.domain for e in hass.config_entries.async_entries()}
    others |= {c for c in hass.config.components if "." not in c}
    # One whose name begins like this one's has things that would seem to be this one's.
    longer = [o for o in others - its.domains if any(belongs_to(o, d) for d in its.domains)]
    for key, value in list(hass.data.items()):
        yield
        named = any(belongs_to(str(key), d) for d in its.domains)
        if (named and not any(belongs_to(str(key), o) for o in longer)) or its(value):
            if hass.data.get(key, _NOTHING) is value:
                del hass.data[key]
        else:
            yield from _thin(value, its)


def _thin(held: Any, its: Its, deep: int = 3) -> Iterator[None]:
    """Out of a dict, a list or a set, and out of those that are in there."""
    kind = type(held)
    if kind in (dict, defaultdict):
        for key, value in list(held.items()):
            yield
            if its(key) or its(value):
                if held.get(key, _NOTHING) is value:
                    del held[key]
            elif deep:
                yield from _thin(value, its, deep - 1)
    elif kind in (list, set):
        gone = []
        for one in list(held):
            yield
            if its(one):
                gone.append(one)
        if gone and kind is set:
            held.difference_update(gone)
        elif gone:
            held[:] = [one for one in held if not any(one is its_own for its_own in gone)]
    elif deep and str(kind.__module__).startswith("homeassistant."):
        # Such as who listens to a certain entity, or whom to ask for diagnostics.
        slots = [k.__dict__.get("__slots__", ()) for k in kind.__mro__]
        for name in (*(_look(held, "__dict__") or ()), *(n for s in slots for n in s)):
            inside = _look(held, name)
            if type(inside) in (dict, defaultdict, list, set):
                yield from _thin(inside, its, deep - 1)


def _replaced(its: Its) -> list[str]:
    """Where it has put something of its own in the place of what is Home Assistant's. In a
    thread: there is a lot to look at."""
    found = []
    for name, module in list(sys.modules.items()):
        if not name.startswith("homeassistant.") or not isinstance(module, ModuleType):
            continue
        for key, value in list(vars(module).items()):
            if isinstance(value, FunctionType) and its(value, 1):
                found.append(f"{name}.{key}")
            elif isinstance(value, type) and value.__module__ == name:
                for own, method in list(vars(value).items()):
                    method = getattr(method, "__func__", None) or getattr(method, "fget", method)
                    if isinstance(method, FunctionType) and its(method, 1):
                        found.append(f"{name}.{key}.{own}")
    return found
