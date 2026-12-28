"""One extension, in a process of its own.

``prepare`` is what all of them have in common, done once in the process that they are copies of.

It gets a real ``HomeAssistant``: the event loop, tasks and executor are this process's, while the
states, services, bus, registries and configuration are those of the main process. The extension's
code is the ordinary code, imported under its ordinary name."""

from __future__ import annotations

import asyncio
import contextlib
import contextvars
import dataclasses
import faulthandler
import functools
import importlib
import importlib.machinery
import inspect
import logging
import os
import signal
import socket
import sys
import threading
import types
from collections.abc import Callable
from typing import Any, Final

from . import kept
from .link import Link, _kind_of, find_markers
from .notice import Notices
from .parts import missing, part
from .radio import give_a_backend
from .reviewed import public as _public
from .searching import done_here, share, share_async
from .shared import (
    STORED,
    belongs_to,
    importable,
    kept_by,
    nameable,
    remote_rule,
    reviewed,
    teach,
    together,
    written_down,
)
from .written import know_stand_ins

#: What this one extension wants from the main process besides.
_wanted: frozenset[str] = frozenset()


def _is_remote(module: str) -> Any:
    return _public if module in _wanted else remote_rule(module)


def _is_provider(value: Any) -> bool:
    return any(
        f"{c.__module__}.{c.__qualname__}" in reviewed().provided for c in type(value).__mro__
    )


class _Finder:
    """Puts the functions of the main process where a module's own would be."""

    def find_spec(self, name: str, path: Any, target: Any = None) -> Any:
        if not name.startswith("homeassistant.") and name not in _IN_LIBRARIES:
            return None
        remote = _is_remote(name)
        spec = importlib.machinery.PathFinder.find_spec(name, path)
        if spec is None or spec.loader is None:
            return None
        run = spec.loader.exec_module

        def exec_module(module: types.ModuleType) -> None:
            _loading.depth = getattr(_loading, "depth", 0) + 1
            try:
                run(module)
            finally:
                _loading.depth -= 1
            if name in _IN_LIBRARIES:
                what, give = _IN_LIBRARIES[name]
                with part(what):
                    give(module)
            if remote is not None:
                _replace(module, remote)
            for value in vars(module).values():
                if isinstance(value, type) and "_dataclass" in vars(value):
                    _descriptions[value._dataclass] = value

        spec.loader.exec_module = exec_module
        return spec


def _wake_by_a_pipe(client: types.ModuleType) -> None:
    """To wake its thread, it connects to itself over the network of this machine, for the sake of a
    system that has nothing else. There is nobody in that network that an extension is to reach."""

    def pair() -> tuple[socket.socket, socket.socket]:
        both = socket.socketpair()
        for one in both:
            one.setblocking(False)
        return both

    if not hasattr(client, "_socketpair_compat"):
        raise AttributeError("It wakes its thread in some other way")
    client._socketpair_compat = pair


#: What some libraries need to work in here, by their modules, and what does not work without it.
_IN_LIBRARIES: Final[dict[str, tuple[str, Callable[[Any], None]]]] = {
    "bleak": ("bluetooth", lambda module: give_a_backend(module, lambda: runtime.radio)),
    "paho.mqtt.client": ("mqtt", _wake_by_a_pipe),
    "zeroconf": ("searching", lambda module: share(module, lambda: runtime)),
    "zeroconf.asyncio": ("searching", lambda module: share_async(module, lambda: runtime)),
}


#: While one of Home Assistant's own modules is loaded, in this thread. What it calls then, such as
#: a decorator of another one, is for this very copy of it.
_loading = threading.local()

#: Classes that make instances of another one, by that one, which has no name of its own.
_descriptions: dict[type, type] = {}


def _replace(module: types.ModuleType, remote: Any) -> None:
    made = {}
    for key, found in list(vars(module).items()):
        if (type(found) is types.FunctionType and found.__module__ == module.__name__
                and not hasattr(found, "_psm_import") and remote(key)):  # fmt: skip
            made[found] = _stub(module.__name__, key, found)
            setattr(module, key, made[found])
    # Some are another one with some of its arguments given.
    for key, found in list(vars(module).items()):
        if type(found) is functools.partial and type(found.func) is types.FunctionType and (
            instead := made.get(found.func)
        ):  # fmt: skip
            setattr(module, key, functools.partial(instead, *found.args, **found.keywords))


def _stub(module: str, name: str, local: types.FunctionType) -> types.FunctionType:
    there = None

    def original() -> Any:
        nonlocal there
        if getattr(_loading, "depth", 0):
            return local
        if there is None:
            try:
                there = runtime.link.fetch(module, name)
            except LookupError:
                return local  # Home Assistant does not use that, so it knows nothing we do not
        return there

    if _kind_of(local) == "c":

        async def remote(*args: Any, **kwargs: Any) -> Any:
            return await original()(*args, **kwargs)
    else:

        def remote(*args: Any, **kwargs: Any) -> Any:
            return original()(*args, **kwargs)

    remote.__name__, remote.__qualname__ = name, name
    remote.__module__, remote.__doc__ = module, local.__doc__
    if getattr(local, "_hass_callback", False):
        remote._hass_callback = True
    remote._psm_import = (module, name)
    return remote


def _bridge_signals() -> None:
    """Signals of the extension to itself stay here, which is nearly all of them.

    Were they sent round through the main process, it would have to wait for us each time.
    Those from elsewhere come in, and it is told of ours, without anybody waiting."""
    from homeassistant.helpers import dispatcher

    # The one that all others come to, if it is still there.
    inner = "async_dispatcher_send_internal"
    name = inner if hasattr(dispatcher, inner) else "async_dispatcher_send"
    connect, send = dispatcher.async_dispatcher_connect, getattr(dispatcher, name)
    listening: dict[Any, int] = {}

    def connect_here(hass: Any, signal: Any, target: Any) -> Any:
        if not listening.get(signal):

            def relay(*args: Any) -> None:
                send(hass, signal, *args)

            relay._hass_callback = True
            runtime.signals.connect(signal, relay)
        listening[signal] = listening.get(signal, 0) + 1
        stop = connect(hass, signal, target)

        def disconnect() -> None:
            stop()
            listening[signal] -= 1
            if not listening[signal]:
                runtime.signals.disconnect(signal)

        return disconnect

    def send_here(hass: Any, signal: Any, *args: Any) -> None:
        send(hass, signal, *args)
        runtime.link.tell(runtime.signals.send, signal, *args)

    connect_here._hass_callback = send_here._hass_callback = True
    dispatcher.async_dispatcher_connect = connect_here
    setattr(dispatcher, name, send_here)


class _Data(dict):
    """``hass.data``: what belongs to this extension is here, and the rest where it always was."""

    def __init__(self, domain: str, there: Any, private: frozenset[str]) -> None:
        super().__init__()
        self._domain, self._there, self._private = domain, there, private

    def _here(self, key: Any) -> bool:
        return key in self._private or belongs_to(str(key), self._domain)

    def _new(self, key: Any) -> bool:
        """Of a name that says nothing about whose it is, and that nobody has used. So it stays
        here as well: nobody else would look for it."""
        return self._here(key) or super().__contains__(key) or not self._there.has(key)

    def __missing__(self, key: Any) -> Any:
        if self._here(key):
            raise KeyError(key)
        return self._there.get(key)

    def __contains__(self, key: Any) -> bool:
        return super().__contains__(key) or (not self._here(key) and self._there.has(key))

    def __setitem__(self, key: Any, value: Any) -> None:
        if self._new(key):
            super().__setitem__(key, value)
        else:
            self._there.set(key, value)

    def __delitem__(self, key: Any) -> None:
        if self._new(key):
            super().__delitem__(key)
        else:
            self._there.pop(key)

    def get(self, key: Any, default: Any = None) -> Any:
        try:
            return self[key]
        except KeyError:
            return default

    def setdefault(self, key: Any, default: Any = None) -> Any:
        if self._new(key):
            return super().setdefault(key, default)
        return self._there.setdefault(key, default)

    def pop(self, key: Any, *default: Any) -> Any:
        return super().pop(key, *default) if self._new(key) else self._there.pop(key, *default)


class _Report(logging.Handler):
    """What is logged here appears in Home Assistant's log."""

    def __init__(self, link: Link, there: Any) -> None:
        super().__init__()
        self._link, self._there = link, there
        self._plain = logging.Formatter()

    def emit(self, record: logging.LogRecord) -> None:
        trouble = self._plain.formatException(record.exc_info) if record.exc_info else None
        try:
            self._link.tell(
                self._there, record.name, record.levelno, record.getMessage(), trouble,
                (record.pathname, record.lineno, record.funcName, record.created),
            )  # fmt: skip
        except Exception:  # there is nobody left to tell
            sys.stderr.write(f"{record.name}: {record.getMessage()}\n")


class _States:
    """``hass.states``. Whoever reads a lot of them gets a copy that is kept up to date.

    Changes arrive in the order they were made, before anybody is told of them and before the
    answer to anything that made one, so reading what one has just set works as it always has."""

    #: Reads, before that pays.
    _OFTEN = 30

    def __init__(self, link: Link, there: Any, mirror: Any) -> None:
        self._link, self._there, self._mirror = link, there, mirror
        self._asked = 0
        self._all: dict[str, Any] | None = None
        link.news.update(states=self._begin, state=self._changed, reported=self._reported)

    @property
    def __class__(self) -> type:
        from homeassistant import core

        return getattr(core, "StateMachine", _States)

    def _here(self) -> dict[str, Any] | None:
        if self._all is None:
            self._asked += 1
            if self._asked == self._OFTEN + 1:
                self._mirror()  # and by the time that is answered they are here, if they can be
        return self._all

    def _begin(self, states: list) -> None:
        self._all = {s.entity_id: s for s in states}

    def _changed(self, entity_id: str, state: Any) -> None:
        if state is None:
            self._all.pop(entity_id, None)
        else:
            self._all[entity_id] = state

    def _reported(self, entity_id: str, at: Any) -> None:
        if (state := self._all.get(entity_id)) is not None:
            # As Home Assistant does it: this one thing changes in a state that is there.
            state.last_reported = at
            state._cache["last_reported_timestamp"] = at.timestamp()

    def get(self, entity_id: str) -> Any:
        if (states := self._here()) is None:
            return self._there.get(entity_id)
        return states.get(entity_id) or states.get(entity_id.lower())

    def is_state(self, entity_id: str, state: str) -> bool:
        found = self.get(entity_id)
        return found is not None and found.state == state

    def _of(self, domain_filter: Any) -> list:
        states = self._all.values()
        if domain_filter is None:
            return list(states)
        wanted = (domain_filter,) if isinstance(domain_filter, str) else tuple(domain_filter)
        return [s for s in states if s.domain in {w.lower() for w in wanted}]

    def async_all(self, domain_filter: Any = None) -> list:
        if self._here() is None:
            return self._there.async_all(domain_filter)
        return self._of(domain_filter)

    def async_entity_ids(self, domain_filter: Any = None) -> list[str]:
        if self._here() is None:
            return self._there.async_entity_ids(domain_filter)
        return [s.entity_id for s in self._of(domain_filter)]

    @property
    def _states(self) -> dict[str, Any]:
        """Where Home Assistant itself has them, and where templates look that want all."""
        if self._all is None:
            self._mirror()
        if self._all is None:
            return {s.entity_id: s for s in self._there.async_all()}
        return self._all

    def __getattr__(self, name: str) -> Any:
        return getattr(self._there, name)


class _Bus:
    """``hass.bus``. Whether an extension wants to hear of an event it says itself, over here. In
    Home Assistant everything would have to wait for what it says."""

    def __init__(self, hass: Any, there: Any) -> None:
        self._hass, self._there = hass, there

    @property
    def __class__(self) -> type:
        from homeassistant import core

        return getattr(core, "EventBus", _Bus)

    def async_listen(
        self, event_type: Any, listener: Any, event_filter: Any = None, **more: Any
    ) -> Any:
        if event_filter is not None:
            listener = self._if(event_filter, listener)
        return self._there.async_listen(event_type, listener, event_filter, **more)

    def _if(self, wanted: Any, listener: Any) -> Any:
        from homeassistant.core import HassJob, callback

        job = HassJob(listener)

        @callback
        def heard(event: Any) -> None:
            if wanted(event.data):
                self._hass.async_run_hass_job(job, event)

        return heard

    def __getattr__(self, name: str) -> Any:
        return getattr(self._there, name)


@functools.cache
def _make_hass(there: Any, config_dir: str) -> Any:
    """This process's loop, and everything else from the main one."""
    from homeassistant.core import HomeAssistant

    class GuestHass(HomeAssistant):
        @property
        def state(self) -> Any:
            return there.state

        @state.setter
        def state(self, value: Any) -> None: ...

        @property
        def is_running(self) -> bool:
            return there.is_running

        @property
        def is_stopping(self) -> bool:
            return there.is_stopping

    return GuestHass(config_dir)


#: Helpers of Home Assistant's that work something out and remember what they found.
_THINKS_HERE: Final = tuple(
    f"homeassistant.helpers.{n}" for n in ("chat_session", "icon", "script", "template")
)


def _kept_here() -> frozenset[str]:
    """What Home Assistant's own helpers keep in ``hass.data`` that belongs to a process: its
    connections, and what they have found out. By whatever names they keep it under."""
    names = {"storage_manager", "dispatcher", "passive_update_processor", "template.environment",
             "template.hass_loader", "helpers.script", "icon_cache"}  # fmt: skip
    for helper in ("aiohttp_client", "dispatcher", "httpx_client", "storage"):
        module = sys.modules.get(f"homeassistant.helpers.{helper}")
        names |= {str(v) for k, v in vars(module or types).items()
                  if k.isupper() and isinstance(v, str)}  # fmt: skip
    # An extension fills in its own templates and runs its own scripts. These have many more words
    # in capitals, and those that things are kept under are of a kind of their own.
    for name, module in list(sys.modules.items()):
        if name.startswith(_THINKS_HERE):
            names |= {str(v) for v in vars(module).values() if type(v).__name__ == "HassKey"}
    return frozenset(names)


def _current(module: str, name: str) -> contextvars.ContextVar:
    """What Home Assistant says it is busy with. If it has another name for that, then whoever
    asks finds nothing, and we have something to say it to."""
    found = getattr(sys.modules.get(module), name, None)
    return found if found is not None else contextvars.ContextVar(name, default=None)


def _written(write: Callable[[Any], None]) -> Callable[[Any], None]:
    def async_write_ha_state(self: Any) -> None:
        write(self)

    async_write_ha_state._hass_callback = True  # type: ignore[attr-defined]
    return async_write_ha_state


def _is_said(name: str, value: Any, base: type) -> bool:
    """Whether this is something that an entity says about itself: worked out each time, or simply
    in the place of what Home Assistant's class has."""
    if isinstance(value, (types.FunctionType, staticmethod, classmethod)):
        return False
    return hasattr(value, "__get__") or (
        name != "entity_description" and hasattr(base, name) and not callable(value)
    )


def _is_asked_for(name: str, base: type) -> bool:
    """Whether Home Assistant may call this on something of the extension's: what everybody may,
    and what its own class ``base`` has itself and leaves to be filled in."""
    return not name.startswith("_") or (hasattr(base, name) and not name.startswith("__"))


def _is_a_method(value: Any) -> bool:
    """And not something that says what it is, which can be called as well, as a schema can."""
    return isinstance(value, (*_METHODS, type)) or hasattr(value, "_psm_link")


_METHODS: Final = (types.FunctionType, types.MethodType, types.BuiltinFunctionType, staticmethod,
                   classmethod, functools.partial, functools.partialmethod)  # fmt: skip


def _say_where(entity: Any, name: str) -> None:
    """Home Assistant notes how far an entity has come, and goes by that when it is told of a
    change. Here we are told, so this is only for who looks."""
    from homeassistant.helpers import entity as known

    if (state := getattr(getattr(known, "EntityPlatformState", None), name, None)) is not None:
        entity._platform_state = state


class Runtime:
    """What the main process asks of this one, apart from the extension itself."""

    def __init__(self, link: Link, domain: str, notices: Notices | None) -> None:
        self.link, self.domain, self._notices = link, domain, notices
        link.here.update(done_here(lambda: self))
        self.hass: Any = None
        self.signals: Any = None
        self.files: Any = None
        self.radio: Any = None
        self.search: Any = None

    async def async_begin(
        self, there: Any, config_dir: str, front: Any, web_at: str, logged: Any, signals: Any,
        files: Any, radio: Any, search: Any, data: Any, mirror: Any, missed: Any,
    ) -> dict[str, str]:  # fmt: skip
        """Answers with what does not work in here, and why."""
        with part("time"):
            await self.async_set_time_zone(there.config.time_zone)
        if self._notices is not None:
            self._notices.begin(lambda path, write: self.link.tell(missed, path, write))
        self.signals, self.files, self.radio, self.search = signals, files, radio, search
        logging.getLogger().addHandler(_Report(self.link, logged))
        self.hass = hass = _make_hass(there, config_dir)
        hass.data = _Data(self.domain, data, _kept_here())
        for name in ("bus", "services", "config", "config_entries"):
            setattr(hass, name, getattr(there, name))
        with part("signals"):
            hass.bus = _Bus(hass, there.bus)
        hass.states = there.states
        with part("states"):
            hass.states = _States(self.link, there.states, mirror)
        if there.http is not None:
            with part("web"):
                from .web import Back

                back = Back(hass, front, there.http)
                await back.async_listen(web_at)
                hass.http = back
        type(hass).auth = property(lambda _self: there.auth)
        teach(self.link, hass)
        with contextlib.suppress(ImportError, AttributeError):  # only for who uses what is old
            from homeassistant.helpers import frame

            frame.async_setup(hass)
        self._current_entry = _current("homeassistant.config_entries", "current_entry")
        self._current_platform = _current(
            "homeassistant.helpers.entity_platform", "current_platform"
        )
        self._unwatched = {}
        with part("entities"):
            from homeassistant.helpers.entity import Entity

            self.link.adapter(lambda v: isinstance(v, Entity), "entity", self._describe_entity)
            # The one that everybody calls, and the one that all of its kind come to.
            Entity.async_write_ha_state = _written(self._write)
            if hasattr(Entity, "_async_write_ha_state"):
                Entity._async_write_ha_state = lambda of: self._write(of)
        self.link.adapter(_is_provider, "provider", self._describe_provider)
        return missing

    def set_levels(self, levels: dict[str, int]) -> None:
        """How much is logged is decided in the main process, and may change at any time."""
        for name, level in levels.items():
            logging.getLogger(name or None).setLevel(level)

    @staticmethod
    async def async_set_time_zone(name: str) -> None:
        """That of the house, which Home Assistant keeps for the whole process."""
        from homeassistant.util import dt

        if (zone := await dt.async_get_time_zone(name)) is not None:
            dt.set_default_time_zone(zone)

    def trust(self, authorities: list[str]) -> None:
        """Contexts are made while Home Assistant's code is loaded, and connections share them."""
        with part("certificates"):
            from homeassistant.util import ssl

            alpn = {v for k, v in vars(ssl).items() if k.startswith("SSL_ALPN_")}
            for context in (ssl.client_context(c, a) for c in ssl.SSLCipherList for a in alpn):
                context.load_verify_locations(cadata="\n".join(authorities))

    # --- the extension's modules -----------------------------------------------------

    async def async_load(self, module: str) -> dict[str, Any]:
        """What a module of the extension has to offer Home Assistant."""
        found = await self.hass.async_add_executor_job(importlib.import_module, module)
        await self._async_remember_heard()
        offered = {}
        for name, value in vars(found).items():
            if name.startswith("_") or isinstance(value, types.ModuleType):
                continue
            if isinstance(value, types.FunctionType):
                if value.__module__ == module:
                    offered[name] = value
            elif isinstance(value, type):
                continue
            elif name.isupper():
                offered[name] = value
        if module.endswith(".config_flow"):
            offered["_psm_flow"] = self._describe_flow()
        return offered

    async def _async_remember_heard(self) -> None:
        """What Bluetooth devices said last is saved for the next start. In Home Assistant it is by
        everybody together, and there each would have to be there and answer. So each its own."""
        heard = sys.modules.get("homeassistant.components.bluetooth.passive_update_processor")
        if heard is None:
            return
        with part("bluetooth"):
            if heard.PASSIVE_UPDATE_PROCESSOR not in self.hass.data:
                heard.STORAGE_KEY = f"{self.domain}.{heard.PASSIVE_UPDATE_PROCESSOR}"
                await heard.async_setup(self.hass)

    # --- being set up ------------------------------------------------------------------

    def _flow_kind(self) -> Any:
        """The one that the extension has. Home Assistant keeps a list, and if it is not to be
        found, then it is the one in that module that no other is made of."""
        from homeassistant import config_entries

        if (kind := getattr(config_entries, "HANDLERS", {}).get(self.domain)) is not None:
            return kind
        package = f"custom_components.{self.domain}"
        kinds = [v for v in vars(sys.modules[f"{package}.config_flow"]).values()
                 if isinstance(v, type) and issubclass(v, config_entries.ConfigFlow)
                 and v.__module__.startswith(package)]  # fmt: skip
        return next(k for k in kinds if not any(o is not k and issubclass(o, k) for o in kinds))

    def _describe_flow(self) -> dict[str, Any]:
        from homeassistant.config_entries import ConfigFlow

        kind = self._flow_kind()
        usual = getattr(ConfigFlow, "async_get_options_flow", None)
        return {
            "name": kind.__name__, "version": kind.VERSION,
            "minor": getattr(kind, "MINOR_VERSION", 1),
            "steps": [n for n in dir(kind) if n.startswith("async_step_")
                      and getattr(kind, n) is not getattr(ConfigFlow, n, None)],
            "options": getattr(kind, "async_get_options_flow", usual) is not usual,
        }  # fmt: skip

    async def async_flow(self, entry: Any) -> Any:
        """A new flow: to add an entry, or for the options of one there is."""
        kind = self._flow_kind()
        return kind() if entry is None else kind.async_get_options_flow(entry)

    def flow_steps(self, flow: Any) -> list[str]:
        return [n for n in dir(type(flow)) if n.startswith("async_step_")]

    async def async_step(self, flow: Any, about: dict[str, Any], step: str, args: tuple) -> Any:
        flow.hass = self.hass
        for name, value in about.items():
            setattr(flow, name, value)
        return await getattr(flow, step)(*args)

    def call_now(self, module: str, name: str, args: tuple) -> Any:
        """A plain function that Home Assistant calls on its loop, so it runs on the one here."""
        return getattr(importlib.import_module(module), name)(*args)

    async def async_call(
        self, module: str, name: str, entry: Any, platform: Any, args: tuple
    ) -> Any:
        """Run one of the functions Home Assistant looks for, in the context it would have."""
        if entry is not None:
            self._current_entry.set(entry)
        if platform is not None:
            self._current_platform.set(platform)
        function = getattr(sys.modules[module], name)
        if inspect.iscoroutinefunction(function):
            return await function(*args)
        return await self.hass.async_add_executor_job(function, *args)

    # --- entities --------------------------------------------------------------------

    def _describe_entity(self, entity: Any) -> dict[str, Any]:
        """The class Home Assistant should have one of, and what this one does itself."""
        kind = type(entity)
        from homeassistant.helpers.entity import Entity

        # Of those that Home Assistant has one of for an extension. If it is made from another one,
        # as from that of some integration, then the code of that runs here with its own.
        known = [c for c in kind.__mro__ if issubclass(c, Entity)
                 and f"{c.__module__}.{c.__qualname__}" in reviewed().entities]  # fmt: skip
        bases = [c for c in known if not any(c is not d and issubclass(d, c) for d in known)]
        base = together(tuple(bases))
        own: dict[str, Any] = {}
        theirs: set[str] = set()
        for cls in kind.__mro__:  # whoever comes first is asked
            if cls in base.__mro__:
                theirs.update(vars(cls))
            else:
                own.update({n: v for n, v in vars(cls).items() if n not in own.keys() | theirs})
        values = [n for n, v in own.items() if n[0] != "_" and _is_said(n, v, base)]
        methods = {n: _kind_of(v) for n, v in own.items()
                   if _is_asked_for(n, base) and isinstance(v, types.FunctionType)}  # fmt: skip
        entity._psm_values, entity._psm_sent = values, {}
        entity._psm_kept = kept_by(base)
        # Home Assistant gives it this before it asks for anything, and here is where we ask.
        entity.hass = self.hass
        return {
            "name": kind.__name__, "values": values,
            "bases": [(c.__module__, c.__qualname__) for c in bases],
            "methods": methods, "now": self._changes(entity),
        }  # fmt: skip

    def _describe_provider(self, provider: Any) -> dict[str, Any]:
        """Something that Home Assistant keeps and calls when it wants what this provides."""
        kind = type(provider)
        base = next(
            c for c in kind.__mro__ if f"{c.__module__}.{c.__qualname__}" in reviewed().provided
        )
        own = {n: v for c in reversed(kind.__mro__[: kind.__mro__.index(base)])
               for n, v in vars(c).items() if _is_asked_for(n, base)}  # fmt: skip
        kept = dict(getattr(provider, "__dict__", {}))
        if dataclasses.is_dataclass(kind):
            kept.update({f.name: getattr(provider, f.name) for f in dataclasses.fields(kind)})
        return {
            "name": kind.__name__, "base": (base.__module__, base.__qualname__),
            "methods": {n: _kind_of(v) for n, v in own.items()
                        if isinstance(v, types.FunctionType)},
            "values": {
                **{n: getattr(provider, n) for n, v in own.items() if not _is_a_method(v)},
                # Of what it keeps, what says something about it, and what Home Assistant knows of.
                **{n: v for n, v in kept.items()
                   if not n.startswith("_") and n != "hass" and not _is_a_method(v)
                   and (hasattr(base, n) or isinstance(v, (str, int, float, bool, tuple)))},
                **({"hass": None} if "hass" in kept else {}),  # which the other side has
            },
        }  # fmt: skip

    def _changes(self, entity: Any) -> dict[str, Any]:
        """What is different from what the main process was told last."""
        now: dict[str, Any] = {}
        for name in dir(type(entity)):
            if name.startswith("_attr_"):
                with contextlib.suppress(AttributeError):
                    now[name] = getattr(entity, name)
        for name in entity._psm_values:
            found = getattr(entity, name)
            now[name] = found if name != STORED else written_down(entity, found)
        for name, value in vars(entity).items():
            if name.startswith(entity._psm_kept):
                now[name] = value
        about = getattr(entity, "entity_description", None)
        if about is not None and about is not entity._psm_sent.get("described"):
            now["entity_description"] = self._description(about)
            entity._psm_sent["described"] = about
        if (ident := getattr(entity, "entity_id", None)) and not hasattr(entity, "_psm_there"):
            now["entity_id"] = ident
        sent = entity._psm_sent
        changed = {k: v for k, v in now.items() if k not in sent or sent[k] != v}
        # Compared by value next time, so not with something that is changed in place.
        sent.update(
            {k: v.copy() if type(v) in (dict, list, set) else v for k, v in changed.items()}
        )
        return changed

    @staticmethod
    def _description(about: Any) -> tuple[str, str, dict[str, Any]]:
        """Home Assistant's part of a description that the extension may have added fields to.

        Its classes make instances of another one, kept in ``_dataclass``, and that has no name
        anybody could find it by."""
        for cls in type(about).__mro__:
            if "_dataclass" not in vars(cls):
                if (named := _descriptions.get(cls)) is None:
                    continue
                cls = named
            fields = {f.name: getattr(about, f.name) for f in dataclasses.fields(cls._dataclass)}
            return cls.__module__, cls.__qualname__, fields
        for cls in type(about).__mro__:  # or they are like any other
            if importable(cls.__module__) and dataclasses.is_dataclass(cls):
                fields = {f.name: getattr(about, f.name) for f in dataclasses.fields(cls)}
                return cls.__module__, cls.__qualname__, fields
        raise TypeError(f"{type(about).__name__} is not a description Home Assistant knows")

    def _write(self, entity: Any) -> None:
        there = getattr(entity, "_psm_there", None)
        if there is not None and (changed := self._changes(entity)) is not None:
            # Without waiting, or it would in turn wait for whatever of ours follows this state.
            self.link.tell(there, changed)

    async def async_added(
        self, entity: Any, there: Any, entity_id: str, platform: Any, registered: Any
    ) -> None:
        entity.hass, entity.entity_id, entity.platform = self.hass, entity_id, platform
        with contextlib.suppress(AttributeError):
            entity.platform_data = platform.platform_data
        entity.registry_entry = registered
        entity._psm_there = there
        _say_where(entity, "ADDING")
        entity._verified_state_writable = True
        await entity.async_added_to_hass()
        _say_where(entity, "ADDED")
        self._write(entity)

    async def async_removed(self, entity: Any) -> None:
        await entity.async_will_remove_from_hass()
        with part("cleaning up"):
            entity._call_on_remove_callbacks()
        entity._psm_there = None
        _say_where(entity, "REMOVED")

    async def async_now(self, entity: Any) -> dict[str, Any]:
        """What it has not told yet, for nobody writes a state each time that something changes."""
        return self._changes(entity)

    async def async_method(self, entity: Any, name: str, args: tuple, kwargs: dict) -> Any:
        """Something of an entity's, on the loop or off it as Home Assistant would have it."""
        method = getattr(entity, name)
        if inspect.iscoroutinefunction(method) or getattr(method, "_hass_callback", False):
            found = method(*args, **kwargs)
            found = await found if inspect.isawaitable(found) else found
        else:
            found = await self.hass.async_add_executor_job(lambda: method(*args, **kwargs))
        return found

    async def async_updated(self, entity: Any) -> dict[str, Any]:
        await self.async_method(
            entity, "async_update" if hasattr(entity, "async_update") else "update", (), {}
        )
        return self._changes(entity)


runtime: Runtime | None = None


#: Many of those are no modules, but something in one.
_tried: set[str] = set()


def prepare(modules: list[str]) -> None:
    """Before there is an extension: load what it will want of Home Assistant's code."""
    reviewed()  # which is asked about each module of Home Assistant's
    sys.meta_path.insert(0, _Finder())
    # Before anything imports what these replace.
    with part("writing"):
        know_stand_ins()
    with part("signals"):
        _bridge_signals()
    kept.go_through(lambda: runtime.files)
    load(modules)


def load(modules: list[str]) -> bool:
    """What copies of this process will have in common. False if all of it was there."""
    missing = [name for name in modules if name not in sys.modules and name not in _tried]
    for name in missing:
        # Whoever needs what cannot be loaded will find that out, and say so.
        with contextlib.suppress(Exception):
            importlib.import_module(name)
    _tried.update(missing)
    if missing:
        find_markers(importable)
    return bool(missing)


def _compile(code: str) -> None:
    """In a process that takes the memory for it along when it ends. All of it each time, for it can
    write to this folder, and what is in there runs in place of the text that everybody reads."""
    if (child := os.fork()) == 0:
        with contextlib.suppress(Exception):
            import compileall

            compileall.compile_dir(code, quiet=2, force=True)
        os._exit(0)
    os.waitpid(child, 0)


def work(
    connection: socket.socket, domain: str, code: str, wanted: list[str], limits: dict | None = None
) -> None:  # fmt: skip
    """Be the process of this extension, until Home Assistant is gone or has had enough of it."""
    global runtime, _wanted
    notices = Notices(limits) if limits is not None else None
    # From C, so that it also works when Python no longer gets a turn.
    faulthandler.register(signal.SIGUSR1, all_threads=True)
    _compile(f"{code}/custom_components/{domain}")
    sys.path.insert(0, code)
    _wanted = frozenset(wanted)
    for name in _wanted & sys.modules.keys():
        # Home Assistant's own code goes on with the one it has.
        before = sys.modules[name]
        seen = sys.modules[name] = types.ModuleType(name)
        vars(seen).update(vars(before))
        _replace(seen, _public)
        package, _, last = name.rpartition(".")
        setattr(sys.modules[package], last, seen)

    async def main() -> None:
        global runtime
        over = asyncio.Event()
        link = Link(connection, host=False, importable=importable, nameable=nameable,
                lost=lambda _why: over.set())  # fmt: skip
        runtime = Runtime(link, domain, notices)
        await over.wait()

    asyncio.run(main())
