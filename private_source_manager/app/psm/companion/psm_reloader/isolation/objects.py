"""What of Home Assistant an extension may touch, by way of the objects it is given.

The system keeps its process from files, devices and networks. That is worth nothing if Home
Assistant, which has all of them, does a favour for whoever asks: writes a file, opens a connection,
or tells what another integration signs in with. An extension is handed living objects, and from
most of them there is a way to all the others.

So nothing is within its reach but what is on a list (``reviewed``), of which somebody has looked at
each: what extensions are made to use, such as states, actions, events, the registries, its own
entries, and what the integrations that others build upon offer. Some of that is fine for some
things only, and then has a rule (``rules``). Beyond the list somebody has to allow it, one thing at
a time if that is enough.

And whatever arrives here was said by the extension's process, which may say anything."""

from __future__ import annotations

import asyncio
import concurrent.futures
import copy
import functools
import inspect
import io
import os
import socket
import ssl
import sys
import time
import types
from collections import OrderedDict, deque
from collections.abc import Awaitable, Callable, Iterable
from typing import Any, Final

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event

from . import doings
from .link import CALLS, CHANGES, LOOKS, SAID, Policy, is_remote, there
from .reviewed import Reviewed
from .shared import belongs_to, is_pure, is_simple, is_validator
from .sight import Scope, Sight

#: Integrations that others are built upon. What they keep is nobody's secret.
BUILDING_BLOCKS: Final = frozenset(
    {"ai_task", "air_quality", "alarm_control_panel", "assist_pipeline", "assist_satellite",
     "automation", "binary_sensor", "bluetooth", "bluetooth_adapters", "button", "calendar",
     "camera", "climate", "conversation", "counter", "cover", "date", "datetime",
     "device_automation", "device_tracker", "dhcp", "diagnostics", "energy", "event", "fan",
     "geo_location", "group", "hardware", "history", "homeassistant", "http", "humidifier",
     "image", "image_processing", "infrared", "input_boolean", "input_button", "input_datetime",
     "input_number", "input_select", "input_text", "intent", "labs", "lawn_mower", "light", "llm",
     "lock", "logbook", "media_player", "media_source", "network", "notify", "number",
     "persistent_notification", "person", "radio_frequency", "recorder", "remote", "repairs",
     "scene", "schedule", "script", "search", "select", "sensor", "siren", "ssdp", "stream", "stt",
     "sun", "switch", "system_health", "tag", "text", "time", "timer", "timer_list", "todo",
     "trace", "tts", "update", "usb", "vacuum", "valve", "wake_word", "water_heater", "weather",
     "webhook", "websocket_api", "zeroconf", "zone"}
)  # fmt: skip
#: What these are told to show runs in the browser of whoever is signed in, with their rights.
_PAGES: Final = frozenset({"frontend", "lovelace", "panel_custom"})
_BY_PERMISSION: Final = {
    "supervisor": ("hassio", "backup"),
    "accounts": ("auth", "cloud", "onboarding"),
    "commands": ("command_line", "python_script", "shell_command"),
}

#: Never within reach, whoever has them. An extension has its own.
_KEPT: Final = (
    asyncio.AbstractEventLoop, asyncio.AbstractServer, asyncio.BaseTransport,
    asyncio.subprocess.Process, concurrent.futures.Executor, socket.socket, io.IOBase,
    aiohttp.ClientSession, aiohttp.BaseConnector, aiohttp.ClientResponse,
    aiohttp.ClientWebSocketResponse,
)  # fmt: skip
#: Of these libraries what an object says of itself is all there is to it.
_PLAIN_LIBRARIES: Final = frozenset(
    {"_asyncio", "_thread", "_weakref", "abc", "annotatedyaml", "asyncio", "attr", "builtins",
     "collections", "datetime", "decimal", "enum", "itertools", "multidict", "operator", "pathlib",
     "probatio", "propcache", "re", "types", "uuid", "voluptuous", "voluptuous_openapi",
     "webrtc_models", "yarl", "zoneinfo"}
)  # fmt: skip
#: Some of Home Assistant's remember what they have answered.
_FUNCTIONS: Final = (types.FunctionType, functools._lru_cache_wrapper)
_HOLDERS: Final = (dict, list, set, frozenset, tuple, deque)
#: Ours. By the name of the class, what the process on the other side is there to use.
_OURS: Final = {
    "Front": {"async_user", "offer", "secret"},
    "Files": {"async_load", "async_move_corrupt", "async_remove", "async_write"},
    "Radio": {"connection", "heard", "scanner"},
    "Search": {"async_ask", "begin", "known", "shared"},
    "Configuration": {n for n in dir(dict) if n[0] != "_"},
    "Connection": {"async_connect", "async_do", "async_notify", "mtu_size"},
    "_Data": {"get", "has", "pop", "set", "setdefault"},
    "_Signals": {"connect", "disconnect", "send"},
}

#: What is in dicts and lists of these functions, and came from them before.
_HANDED_ON: Final = frozenset(
    {("homeassistant.components.mqtt.subscription", "EntitySubscription")}
)
_SELECTORS: Final = "homeassistant.helpers.selector"
#: Of an entry that belongs to another integration: which one it is, and how it is doing.
_OF_ANY_ENTRY: Final = frozenset(
    {"created_at", "disabled_by", "domain", "entry_id", "error_reason_translation_key",
     "minor_version", "modified_at", "pref_disable_new_entities", "pref_disable_polling", "reason",
     "source", "state", "supports_options", "supports_reconfigure", "supports_remove_device",
     "supports_unload", "title", "unique_id", "version"}
)  # fmt: skip


def kinds(hass: Any) -> dict[str, type]:
    """Home Assistant's classes that have rules of their own. Taken from the objects that there
    are, for a rule that goes by a name is gone the day that Home Assistant has another one, and
    nobody would notice. Raises if they are not what they are taken for."""
    found = {
        "house": type(hass), "config": type(hass.config), "entries": type(hass.config_entries),
        "services": type(hass.services), "bus": type(hass.bus), "states": type(hass.states),
    }  # fmt: skip
    for name, does in (("config", "is_allowed_path"), ("entries", "async_get_entry"),
                       ("services", "async_call"), ("states", "async_set")):  # fmt: skip
        if not hasattr(found[name], does):
            raise LookupError(f"{found[name].__name__} is not what it was")
    return found


#: What there is for threads, by the class or the module, and does no more than to have the one that
#: is called ``async_`` run in the loop, and to wait for that. A test looks for others like these.
FOR_THREADS: Final = frozenset(
    {*(("EventBus", n) for n in ("listen", "listen_once", "listeners")),
     *(("ServiceRegistry", n) for n in ("call", "register", "remove", "services")),
     *(("StateMachine", n) for n in ("all", "entity_ids", "remove", "set")),
     ("EntityPlatform", "add_entities"), ("client", "subscribe"),
     ("issue_registry", "create_issue"), ("issue_registry", "delete_issue"),
     ("service", "extract_entity_ids")}
)  # fmt: skip


#: These read the database, which Home Assistant has a few threads for.
READ_THE_DATABASE: Final = frozenset(
    {*(("history", n) for n in ("get_last_state_changes", "get_significant_states",
                                "state_changes_during_period")),
     *(("statistics", n) for n in ("get_last_short_term_statistics", "get_last_statistics",
                                   "get_metadata", "list_statistic_ids",
                                   "statistic_during_period", "statistics_during_period"))}
)  # fmt: skip


#: Of these it may read all that there is anyway.
_SAY_ALL: Final = frozenset({"Context", "Event", "ServiceCall", "State"})


class _TooMuch(Exception):
    """It is not to hear of this at all."""


class Refusals:
    """What an extension wanted and was not given, for somebody to see and to decide on.

    An extension can bring about as many as it likes, so only so many are kept."""

    _MOST: Final = 120

    def __init__(self) -> None:
        self._found: OrderedDict[str, dict[str, Any]] = OrderedDict()

    def add(self, what: str, by: dict[str, str]) -> None:
        one = self._found.setdefault(what, {"what": what, "allowed_by": by, "times": 0})
        one["times"] += 1
        one["last"] = time.time()
        self._found.move_to_end(what)
        if len(self._found) > self._MOST:
            self._found.popitem(last=False)

    def all(self) -> list[dict[str, Any]]:
        return [dict(one) for one in reversed(list(self._found.values()))]

    def clear(self) -> None:
        self._found.clear()


def integration_in(module: str) -> str | None:
    parts = module.split(".")
    if parts[:2] == ["homeassistant", "components"] and len(parts) > 2:
        return parts[2]
    return parts[1] if parts[0] == "custom_components" and len(parts) > 1 else None


@functools.cache
def integration_of(kind: type) -> str | None:
    """The one that a class belongs to. None for Home Assistant itself, and for a library's."""
    return integration_in(kind.__module__)


def _annotated(cls: type) -> Iterable[str]:
    try:
        return inspect.get_annotations(cls)
    except Exception:  # some are of names that exist only for who checks types
        return ()


def _place(kind: type, name: str) -> str | None:
    """Where something of an object's comes from, if that is Home Assistant."""
    for cls in kind.__mro__:
        if name in vars(cls) or name in _annotated(cls):
            break
    else:
        cls = kind
    if cls.__module__.partition(".")[0] != "homeassistant":
        return None
    return f"{cls.__module__}:{cls.__qualname__}.{name}"


class Reach(Policy):
    """For one extension, going by what it has been allowed."""

    def __init__(
        self, domain: str, access: dict[str, Any], refusals: Refusals, remote: tuple[str, ...] = (),
        kinds: dict[str, type] | None = None, reviewed: Reviewed | None = None, hass: Any = None,
        its_paths: Callable[[], set[str]] = set, made: set[str] | None = None,
        uses: dict[str, float] | None = None, its_files: Any = None,
    ) -> None:  # fmt: skip
        super().__init__(modules=("homeassistant", "voluptuous", "probatio"))
        self.kinds = kinds or {}
        self.domain, self.refusals, self.hass = domain, refusals, hass
        self.reviewed = reviewed or Reviewed()
        #: The files that it has others open.
        self.its_files = its_files
        #: How many things it is answering now that somebody has asked it.
        self.answering = 0
        #: And how many it is playing or looking up for somebody.
        self.playing = 0
        #: The addresses that Home Assistant has from it.
        self.its_paths = its_paths
        self._remote = remote
        self.permissions = frozenset(access.get("permissions") or ())
        self.network = access.get("network") or {}
        shares = access.get("shares") or {}
        self._others = frozenset(shares.get("integrations") or ())
        #: Of what nobody has looked at yet: places, as in ``homeassistant.core:Some.thing``, and
        #: actions.
        self.calls = frozenset(shares.get("calls") or ())
        self.actions = frozenset(shares.get("actions") or ())
        self._files = [f["path"] for f in shares.get("files") or ()]
        self._everything = self._patch = "core" in self.permissions
        #: Scripts and automations that it may start, and events that do. Events of others that it
        #: hears, and topics of MQTT.
        self.starts = frozenset(shares.get("starts") or ())
        self.hears = frozenset(shares.get("hears") or ())
        self.topics = tuple(shares.get("topics") or ())
        self.sight = Sight(
            hass, domain, Scope.of(access.get("see")), Scope.of(access.get("control")),
            self._others, self._everything or hass is None, self.note,
            {} if uses is None else uses, set() if made is None else made,
        )  # fmt: skip
        self.filters, self.phantom = self.sight.filters, self.sight.phantom
        from . import rules

        self._rules = rules

    def do(self, whole: str, given: dict[str, Any], *, entities: bool) -> bool:
        return doings.do(self, whole, given, entities=entities, its=False)

    def note(self, what: str, **by: str) -> None:
        """Something that it does not get and is not told so."""
        self.refusals.add(what, by)

    def hides(self, value: Any, words: bool) -> bool:
        return self.sight.hides(value, words)

    def instead(self, owner: Any, name: str) -> str:
        return f"async_{name}" if (type(owner).__name__, name) in FOR_THREADS else name

    def elsewhere(self, function: Any) -> Callable[[Callable], Awaitable] | None:
        module = getattr(function, "__module__", None) or ""
        if (module.rpartition(".")[2], getattr(function, "__name__", "")) in READ_THE_DATABASE and (
            integration_in(module) == "recorder"
        ):  # fmt: skip
            return self._from_the_database
        return None

    async def _from_the_database(self, read: Callable) -> Any:
        from homeassistant.helpers.recorder import get_instance

        return await get_instance(self.hass).async_add_executor_job(read)

    def said(self, text: Any) -> Any:
        return self.sight.without(text) if isinstance(text, str) else text

    def speaks(self, value: Any) -> bool:
        kind = type(value)
        if kind.__module__ == "homeassistant.core" and kind.__name__ in _SAY_ALL:
            return True
        try:
            self.special(value, "__repr__")
        except PermissionError:
            return False
        return True

    def shown(self, owner: Any, name: str, value: Any) -> Any:
        """Who has an account here is as good as who lives here."""
        if name != "name" or value is None or type(owner).__name__ != "User" or (
            not type(owner).__module__.startswith("homeassistant.auth")
            or "accounts" in self.permissions
        ):  # fmt: skip
            return value
        for state in self.hass.states.async_all("person"):
            if state.attributes.get("user_id") == owner.id:
                if self.sight.sees(state.entity_id):
                    return value
                self.note("the name of a user", see=state.entity_id)
                return None
        self.note("the name of a user", permission="accounts")
        return None

    def says(self, value: Any, words: bool) -> bool:
        """What others say of themselves may name some that are not there for it: a group does."""
        if type(value).__name__ != "State":
            return words
        return not self.sight.is_its(value.entity_id)

    def unknown(self, args: list) -> list:
        return self.sight.unknown(args)

    def told(self, args: Any, more: dict[str, Any]) -> tuple[Any, dict[str, Any]] | None:
        """What Home Assistant calls it with, if it may hear of all of that."""
        try:
            return [self._told(a) for a in args], {k: self._told(v) for k, v in more.items()}
        except _TooMuch:
            return None

    def _told(self, value: Any, depth: int = 0) -> Any:
        """Triggers have events, states and entities in what they say."""
        if type(value) is dict:
            found = value if depth > 4 else {k: self._told(v, depth + 1) for k, v in value.items()}
            return value if all(found[k] is value[k] for k in value) else found
        if isinstance(value, Event):
            if (value := doings.heard(self, value)) is None:
                raise _TooMuch
        elif type(value) is not str and self.sight.hides(value, words=False):
            raise _TooMuch
        return value

    def quiet(self) -> Reach:
        twin = copy.copy(self)
        twin.refusals = Refusals()
        return twin

    def allowed(self, integration: str) -> bool:
        """Whether all that there is of this one is for it to use."""
        return (
            integration == self.domain
            or integration in self._others
            or "secrets" in self.permissions
            or any(integration in who and permission in self.permissions
                   for permission, who in _BY_PERMISSION.items())
        )  # fmt: skip

    def refuse(self, what: str, **by: str) -> PermissionError:
        """``by`` is what would allow it: a permission, an integration, or this one call. Without,
        nothing does."""
        self.refusals.add(what, by)
        return PermissionError(f"{self.domain} has no permission for {what}")

    def is_a(self, kind: str, owner: Any) -> bool:
        return kind in self.kinds and isinstance(owner, self.kinds[kind])

    def may_read(self, path: str) -> bool:
        """Of a file that Home Assistant is to open for it. One that anybody can see on its pages,
        and one that the user has shared with it."""
        if self.hass is None or "secrets" in self.permissions:
            return "secrets" in self.permissions
        config = self.hass.config.config_dir
        shared = [os.path.realpath(os.path.join(config, f)) for f in self._files]
        shared.append(os.path.realpath(f"{config}/www"))
        path = os.path.realpath(path)
        return any(path == f or path.startswith(f + "/") for f in shared)

    # --- objects ------------------------------------------------------------------------------

    def touch(self, owner: Any) -> None:
        kind = type(owner)
        if isinstance(owner, ssl.SSLContext) and "homeassistant.util.ssl" in self._remote:
            return
        if isinstance(owner, (*_KEPT, ssl.SSLContext)):
            raise self.refuse(f"a {kind.__name__} of Home Assistant's")
        if is_remote(owner):
            raise self.refuse("what is in the process of another extension")

    def alike(self, owner: Any) -> bool:
        # The settings of an integration are somebody's, and so is what is there for an extension.
        return not isinstance(owner, ConfigEntry) and not hasattr(owner, "_psm_extension")

    def attribute(self, owner: Any, name: str, *, change: bool = False) -> None:
        try:
            super().attribute(owner, name, change=change)
        except PermissionError as err:
            named = getattr(owner, "__name__", type(owner).__name__)
            raise self.refuse(f"{named}.{name}") from err
        if isinstance(owner, types.ModuleType):
            if not change:
                there(owner, name)
                self.function(owner.__name__, name)
            return
        if not change:
            there(owner, name)
        kind = type(owner)
        ours = _OURS.get(kind.__name__) if ".isolation." in f".{kind.__module__}" else None
        if ours is not None:
            if change or name not in ours:
                raise self.refuse(f"{kind.__name__}.{name}")
            return
        self.touch(owner)
        if name.startswith("_psm_"):
            raise self.refuse(name)
        if self._everything or self._may_have(owner, kind, name, change):
            return
        raise self._not_its(owner, kind, name, change)

    def _may_have(self, owner: Any, kind: type, name: str, change: bool) -> bool:
        if isinstance(owner, ConfigEntry):
            if change:
                return owner.domain == self.domain and self.reviewed.may_change(kind, name)
            listed = self.reviewed.has(kind, name) or _place(kind, name) in self.calls
            return listed and (name in _OF_ANY_ENTRY or self.allowed(owner.domain))
        extension = getattr(owner, "_psm_extension", None)
        whose = extension.domain if extension is not None else integration_of(kind)
        if whose is not None and whose not in _PAGES and whose != self.domain and (
            self.allowed(whose) and extension is None
        ):  # fmt: skip
            return True
        if change:
            return self.reviewed.may_change(kind, name)
        if kind.__module__.startswith("homeassistant.auth") and "accounts" in self.permissions:
            return not name.startswith("_")
        if _place(kind, name) in self.calls or (
            self.reviewed.has(kind, name) and self._has_what_it_takes(kind)
        ):  # fmt: skip
            return True
        library = kind.__module__.partition(".")[0]
        if whose is None and library not in ("homeassistant", *_PLAIN_LIBRARIES) and (
            not self.reviewed.knows(kind)
            and (self._others or self.permissions & {"accounts", "secrets", "supervisor"})
        ):  # fmt: skip
            return True  # what came with an integration that it may use, and is a library's
        if name.startswith("_"):
            return False
        if name in LOOKS and _is_pythons(kind, name):
            return True
        return library in _PLAIN_LIBRARIES or isinstance(
            owner,
            (types.FunctionType, types.MethodType, ssl.SSLContext),  # see ``touch``
        )

    def _has_what_it_takes(self, kind: type) -> bool:
        return (needs := self.reviewed.needs(kind)) is None or needs in self.permissions

    def _not_its(self, owner: Any, kind: type, name: str, change: bool) -> PermissionError:
        """What to say, and what would allow it."""
        what = f"{'changing ' if change else ''}{kind.__name__}.{name}"
        if isinstance(owner, ConfigEntry) and not name.startswith("_") and not change and (
            not self.allowed(owner.domain)
        ):  # fmt: skip
            return self.refuse(f"the settings of {owner.domain}", integration=owner.domain)
        if self.is_a("config", owner) and "update" in name:
            return self.refuse(f"changing Home Assistant's own settings ({name})",
                               permission="configuration")  # fmt: skip
        if kind.__module__.startswith("homeassistant.auth") and not name.startswith("_"):
            return self.refuse(what, permission="accounts")
        whose = integration_of(kind)
        if whose is not None and whose not in BUILDING_BLOCKS and whose != "psm_reloader":
            return self.refuse(f"{what}, which belongs to {whose}", integration=whose)
        if not change and self.reviewed.has(kind, name) and (
            (needs := self.reviewed.needs(kind)) is not None
        ):  # fmt: skip
            return self.refuse(what, permission=needs)
        place = _place(kind, name)
        if place is None or name.startswith("_") or change:
            return self.refuse(what)
        return self.refuse(what, call=place)

    def special(self, owner: Any, name: str) -> None:
        kind = type(owner)
        if self._everything or name in ("__eq__", "__ne__", "__bool__", "__len__"):
            return
        if kind.__module__.partition(".")[0] in _PLAIN_LIBRARIES or self.reviewed.has(kind, name):
            return
        if name in ("__contains__", "__getitem__", "__iter__") and _is_pythons(kind, name):
            return
        if name == "__call__" and isinstance(owner, (*_FUNCTIONS, functools.partial)):
            return self.invoke(owner, 0)
        whose = integration_of(kind)
        if whose is not None and whose not in _PAGES and self.allowed(whose):
            return
        # An entry with a ``.data`` that is a dict is looked at through that, and not by this.
        raise self.refuse(f"{kind.__name__}.{name}")

    def given_by(self, owner: Any, name: str) -> int:
        """Of an object on the list, a function that it has is on it as well. Not one that is in a
        dict that it has: what is in there may be anybody's."""
        kind = type(owner)
        return (
            (SAID if isinstance(owner, ConfigEntry) else 0)
            | (CALLS if self.reviewed.has(kind, name) else 0)
            | (CHANGES if self.reviewed.may_change(kind, name) else 0)
        )

    def answers(self, owner: Any, name: str) -> int:
        """``hass.data`` hands out what others keep there. Everything else has been asked."""
        return 0 if type(owner).__name__ == "_Data" else CALLS

    def change(self, holder: Any, given: int) -> None:
        if not given & CHANGES and not self._everything:
            raise self.refuse(f"changing a {type(holder).__name__} that Home Assistant uses")

    def back(self, value: Any, given: int) -> Any:
        if isinstance(value, _HOLDERS) and not given & CHANGES and not self._everything:
            return _copy_of(value)  # or somebody could hand it out again, as an argument
        if not callable(value) or given & CALLS or isinstance(value, type):
            return value
        if not isinstance(value, (*_FUNCTIONS, types.MethodType, types.BuiltinFunctionType,
                                  functools.partial)):  # fmt: skip
            self.special(value, "__call__")  # it can be called, whatever else it is
            return value
        self.invoke(value, given)
        if isinstance(value, types.MethodType):
            return self.handed(value.__self__, value.__name__, value)
        return self.handed(None, "", value)

    def handed(self, owner: Any, name: str, method: Any) -> Any:
        """Whoever calls it later does not come by here, so the rule for it goes along."""
        if not callable(method) or not self._rules.has_one(self, owner, name, method):
            return method

        @functools.wraps(method)
        def by_the_rule(*args: Any, **more: Any) -> Any:
            every = list(args)
            instead = self.call(owner, name if owner is not None else method, every, more)
            if instead is None:
                return method(*every, **more)
            return _answered(instead[0]) if inspect.iscoroutinefunction(method) else instead[0]

        return by_the_rule

    def within(self, value: Any, function: Any) -> None:
        """Whoever goes through a dict may do anything with what is in it. Templates do."""
        kind = type(value)
        if (getattr(function, "__module__", ""), kind.__name__) in _HANDED_ON:
            return
        frozen = getattr(kind, "__dataclass_params__", None)
        if (
            self._everything
            or isinstance(value, _HOLDERS)
            or kind.__module__.partition(".")[0] != "homeassistant"
            or (frozen is not None and frozen.frozen)
            or getattr(kind, "__attrs_attrs__", None) is not None
            or getattr(value, "_psm_extension", None) is not None
            or kind.__module__ == _SELECTORS  # what may be put in a field, and no more than that
            or isinstance(value, BaseException)
        ):
            return
        raise self.refuse(f"handing on a {kind.__name__} inside something else")

    def data(self, key: Any, value: Any, *, change: bool = False) -> None:
        """Something out of ``hass.data``."""
        kept_as = str(key)
        kind = type(value)
        by = next((i for i in (*self._others, *(i for who in _BY_PERMISSION.values() for i in who),
                               *_PAGES) if belongs_to(kept_as, i)), None)  # fmt: skip
        whose = by or integration_of(kind)
        if self._everything or (by is not None and by not in _PAGES and self.allowed(by)):
            return
        if by in _PAGES:
            if "pages" not in self.permissions:
                raise self.refuse(f"what is kept as {kept_as}", permission="pages")
            return
        if change:
            raise self.refuse(f"putting something in place of what is kept as {kept_as}")
        if value is None or belongs_to(kept_as, self.domain):
            return
        if (by is None and kept_as in self.reviewed.kept) or (
            by is None and self.reviewed.knows(kind)
        ) or "secrets" in self.permissions:  # fmt: skip
            return
        raise self.refuse(f"what is kept as {kept_as}", integration=whose or kept_as)

    # --- functions ----------------------------------------------------------------------------

    def function(self, module: str, name: str) -> Any:
        """One that is to run in Home Assistant, by where it is."""
        whose = integration_in(module)
        if whose in _PAGES and "pages" not in self.permissions:
            raise self.refuse(f"pages of its own ({name})", permission="pages")
        place = f"{module}:{name}"
        listed = (
            name in self.reviewed.functions.get(module, ())
            or name in self.reviewed.by_name.get(module, ())
            or place in self.calls
            or (is_pure(module) and not module.startswith("homeassistant"))
            or module in self._remote
            or self._everything
        )
        if not listed and whose is not None and whose not in _PAGES and whose != self.domain:
            listed = self.allowed(whose) and whose != "psm_reloader"
        if not listed:
            if whose is not None and whose not in (*BUILDING_BLOCKS, "mqtt", *_PAGES):
                raise self.refuse(f"{name} of {whose}", integration=whose)
            public = not name.startswith("_") and module.startswith("homeassistant.")
            if public and _is_function(module, name):
                raise self.refuse(f"{module}.{name}", call=place)
            raise self.refuse(f"{module}.{name}")
        if whose is not None and not _is_loaded(module, whose):
            # So there is nothing that it would know better, and the extension has its own.
            raise LookupError(f"{whose} is not in use")
        if (module.rpartition(".")[2], name) in FOR_THREADS:
            name = f"async_{name}"
        found = super().function(module, name)
        # And not something that this module has imported from elsewhere for its own use.
        if not isinstance(found, _FUNCTIONS) or found.__module__ != module:
            raise self.refuse(f"{module}.{name}")
        return found

    def kind(self, cls: type) -> None:
        """A class by its name, that Home Assistant may come to make instances of."""
        if not (is_simple(cls) or is_validator(cls)):
            raise self.refuse(f"having a {cls.__name__} made")

    def invoke(self, function: Any, given: int) -> None:
        """What it was handed is for it to call. What it has found somewhere is as if it had asked
        for it by its name."""
        if given & CALLS or self._everything:
            return self.touch(function)
        if isinstance(function, types.MethodType):
            return self.attribute(function.__self__, function.__name__)
        if isinstance(function, types.BuiltinFunctionType):
            holder = function.__self__
            if isinstance(holder, (*_HOLDERS, str, bytes)) and function.__name__ in LOOKS:
                return None
        elif isinstance(function, _FUNCTIONS):
            module, name = function.__module__ or "", function.__qualname__
            if "<" not in name and "." not in name:
                self.function(module, name)
                return None
            whose = integration_in(module)
            if whose is not None and whose != self.domain and self.allowed(whose):
                return None
            by = {"integration": whose} if whose not in (None, "psm_reloader") else {}
            raise self.refuse(f"{name} of {whose or 'Home Assistant'}", **by)
        raise self.refuse(f"calling a {type(function).__name__} that it has found")

    def call(
        self, owner: Any, name: Any, args: list, more: dict[str, Any]
    ) -> tuple[Any, int] | None:
        """If it answers with something, that is what the extension gets, and nothing is called."""
        for said in (*args, *more.values()):
            # One that says that it is an entry, and answers something else each time it is asked.
            # What does not change, such as a text, always comes as itself.
            if is_remote(said) and isinstance(
                said, (ConfigEntry, str, bytes, tuple, *self.kinds.values())
            ):
                raise self.refuse(f"passing off something of its own as a {_said_to_be(said)}")
        if isinstance(owner, ConfigEntry) and name.startswith("async_on_"):
            args[:] = [_unless_gone(a) for a in args]
        if name == "async_add_executor_job" and args and is_remote(args[0]):
            # There are few threads that read the database. If they waited for an extension that
            # reads from it in turn, there would soon be none left to do it.
            job = args[0]._psm_link.in_a_thread(*args)
            return self.hass.async_create_background_task(job, f"{self.domain} in a thread"), CALLS
        if (instead := self._rules.apply(self, owner, name, args, more)) is not None:
            return instead
        if self.filters:
            self._rules.ask_for_others(self, owner, name, args, more)
        return None


async def _answered(found: Any) -> Any:
    return found


def _is_pythons(kind: type, name: str) -> bool:
    """Whether a class has this as a dict or a list has it, and no way of its own to do it."""
    owner = next((c for c in kind.__mro__ if name in vars(c)), object)
    return owner.__module__ in ("builtins", "collections", "collections.abc")


def _said_to_be(value: Any) -> str:
    return getattr(value.__class__, "__name__", "thing")


def _is_function(module: str, name: str) -> bool:
    found = getattr(sys.modules.get(module), name, None)
    return isinstance(found, _FUNCTIONS) and found.__module__ == module


def _is_loaded(module: str, whose: str) -> bool:
    return module.startswith("custom_components.") or (
        f"homeassistant.components.{whose}" in sys.modules
    )


def _copy_of(value: Any) -> Any:
    """And of what is in it, as far as that also only has other things in it."""
    if isinstance(value, dict):
        return {k: _copy_of(v) for k, v in value.items()}
    if type(value) in (list, set, frozenset, tuple):
        return type(value)(map(_copy_of, value))
    return [_copy_of(v) for v in value] if isinstance(value, (list, deque)) else value


def _unless_gone(function: Any) -> Any:
    """Something of the extension's that Home Assistant calls when an entry is unloaded. By then its
    process may have ended, and that is no reason not to unload it."""
    link = getattr(function, "_psm_link", None)
    if link is None or not callable(function):
        return function

    @functools.wraps(function)
    def told(*args: Any) -> Any:
        return None if link.closed else function(*args)

    return told
