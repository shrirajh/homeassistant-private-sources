"""What both sides have to agree on about Home Assistant."""

from __future__ import annotations

import contextlib
import enum
from collections.abc import Callable
from typing import Any, Final

from .link import Link
from .parts import part
from .radio import is_heard, make_heard, take_heard

#: Packages whose classes are the same on both sides, and so are not references but names.
PACKAGES = frozenset(
    {"homeassistant", "voluptuous", "probatio", "aiohttp", "asyncio", "collections", "datetime",
     "concurrent", "http", "json", "ssl", "socket", "yarl", "webrtc_models", "bleak",
     "bleak_retry_connector", "habluetooth", "home_assistant_bluetooth", "voluptuous_openapi",
     "hassil", "zeroconf", "multidict", "annotatedyaml", "awesomeversion", "zoneinfo", "uuid",
     "ipaddress", "decimal"}
)  # fmt: skip

_VALIDATORS = ("voluptuous", "probatio")


def is_validator(cls: type) -> bool:
    return cls.__module__.partition(".")[0] in _VALIDATORS


def _take_validator(value: Any, known: type) -> tuple | None:
    """What a schema, or a part of one, was made from. What it has worked out since is its own."""
    has = getattr(value, "__dict__", None)
    if has is None or type(value) is not known:
        return None
    if "extra" in has and "schema" in has:
        return "schema", has["schema"], has["required"], has["extra"]
    if "default" in has and "schema" in has:  # Required, Optional and the like
        default = has["default"]
        if callable(default) and default.__module__.partition(".")[0] in _VALIDATORS:
            default = default()  # one of theirs, around a value that was given
        return "marker", has["schema"], has.get("msg"), default, has.get("description")
    if "validators" in has:
        return "several", list(has["validators"]), has.get("msg"), has.get("required", False)
    if any(callable(v) and not isinstance(v, type) for v in has.values()):
        return None
    return "plain", dict(has)


def _make_validator(cls: type, how: str, *parts: Any) -> Any:
    if how == "schema":
        return cls(parts[0], required=parts[1], extra=parts[2])
    if how == "marker":
        return cls(parts[0], msg=parts[1], default=parts[2], description=parts[3])
    if how == "several":
        return cls(*parts[0], msg=parts[1], required=parts[2])
    return _make_plain(cls, parts[0])


def _is_listing(cls: type) -> bool:
    return any(c.__name__ in ("BrowseMedia", "SearchMedia") for c in cls.__mro__)


def _take_listing(value: Any, known: type) -> tuple:
    """All of it, and if the extension has a way of its own to tell it, what that comes to."""
    told = None
    if type(value).as_dict is not known.as_dict:
        told = [value.as_dict(parent=parent) for parent in (True, False)]
    # The children come with what they are told as, and once is enough.
    state = {k: v for k, v in vars(value).items() if k != "children" or told is None}
    return state, told


def _make_listing(cls: type, state: dict[str, Any], told: list | None) -> Any:
    made = _make_plain(cls, {"children": None, **state})
    if told is not None:
        made.as_dict = lambda *, parent=True: told[0 if parent else 1]
    return made


def _make_plain(cls: type, state: dict[str, Any]) -> Any:
    made = cls.__new__(cls)
    made.__dict__.update(state)
    return made


def importable(module: str) -> bool:
    return module.partition(".")[0] in PACKAGES


# Classes are the same everywhere and are used here, for extensions make subclasses of them.
# Functions of these modules have to do with what Home Assistant knows, and run where it is.
_REMOTE_HELPERS: Final = frozenset(
    {"area_registry", "category_registry", "condition", "device_registry", "discovery",
     "discovery_flow", "entity_registry", "floor_registry", "instance_id",
     "issue_registry", "label_registry", "llm", "network", "recorder", "restore_state", "script",
     "service", "start", "system_info", "template", "translation", "trigger"}
)  # fmt: skip
#: Of a module that is otherwise fine here, the functions that watch what happens over there.
_REMOTE_FUNCTIONS: Final = {
    "homeassistant.loader": lambda n: n.startswith(("async_get_", "async_suggest_")),
    "homeassistant.setup": lambda n: n.startswith("async_"),
    "homeassistant.helpers.event": lambda n: (
        n.startswith("async_track_")
        and not n.startswith(("async_track_time", "async_track_point", "async_track_utc"))
    ),
}
#: Functions that only prepare something of the extension's own.
_LOCAL: Final = ("homeassistant.components.bluetooth.passive_update_processor",
          "homeassistant.components.http.ban",
          "homeassistant.components.http.data_validator",
          "homeassistant.components.http.decorators",
          "homeassistant.components.websocket_api.decorators",
          "homeassistant.components.websocket_api.messages")  # fmt: skip
#: Those that work something out from what they are given, and know nothing.
_PURE: Final = frozenset(
    {"homeassistant.helpers.config_validation", "homeassistant.helpers.selector",
     "homeassistant.util", "homeassistant.util.color", "homeassistant.util.dt",
     "homeassistant.util.percentage", "homeassistant.util.ulid",
     "homeassistant.util.unit_conversion", "homeassistant.util.uuid"}
)  # fmt: skip


def public(name: str) -> bool:
    return not name.startswith("_")


def remote_rule(module: str) -> Callable[[str], bool] | None:
    """Which functions of a module of Home Assistant's run there when an extension calls them. None
    if they may as well run where the extension is."""
    if module in _LOCAL or module.startswith("custom_components"):
        return None
    if module in _REMOTE_FUNCTIONS:
        return _REMOTE_FUNCTIONS[module]
    parts = module.split(".")
    if parts[:2] == ["homeassistant", "components"] and len(parts) > 2:
        return public
    helper = parts[2] if parts[:2] == ["homeassistant", "helpers"] and len(parts) == 3 else None
    return public if helper in _REMOTE_HELPERS else None


def is_pure(module: str) -> bool:
    return module in _PURE or module.partition(".")[0] in _VALIDATORS


def nameable(thing: Any) -> bool:
    """Whether Home Assistant takes this by its name, and makes use of its own. If not, it gets to
    call the one here."""
    if isinstance(thing, type):
        return is_simple(thing) or is_validator(thing)
    return is_pure(thing.__module__)


def is_simple(kind: type) -> bool:
    """A class of which having an instance made is no danger to anybody."""
    return kind in _SIMPLE_KINDS or issubclass(kind, (enum.Enum, BaseException))


_SIMPLE_KINDS: Final = frozenset(
    {bool, bytes, complex, dict, float, frozenset, int, list, object, set, str, tuple, type(None)}
)


def _spare(link: Link, entries: bool) -> None:
    """What would otherwise be asked for again and again, going by what extensions do."""
    with part("speed"):
        from homeassistant.config_entries import ConfigEntry
        from homeassistant.helpers.entity_platform import EntityPlatform

        # What is sent along is not asked for, so it has to be known when it changes.
        changes = ("data", "options", "title", "unique_id") if entries else ()
        link.facts(ConfigEntry, "entry_id", "domain", *changes)
        link.facts(EntityPlatform, "domain", "platform_name")
    with part("speed"):
        from homeassistant.components.websocket_api.connection import ActiveConnection

        link.facts(ActiveConnection, "user")
        link.one_way(ActiveConnection, "send_message", "send_result", "send_error", "send_event")


def teach(link: Link, hass: Any, *, entries: bool = False) -> None:
    """Which of Home Assistant's objects travel by value: those that never change. If one of them
    cannot any more, it is asked for what is in it, as all others are."""
    link.singletons["hass"] = hass
    for name, how in _records().items():
        with part("speed"):
            _copied(link, name, *how)
    if link._host:
        _spare(link, entries)
    link.kind("validator", is_validator, _take_validator, _make_validator)
    link.kind("listing", _is_listing, _take_listing, _make_listing)
    link.kind("heard", is_heard, take_heard, make_heard)
    with contextlib.suppress(ImportError, AttributeError):  # they are words, and go as such
        from homeassistant.util.hass_dict import HassEntryKey, HassKey

        for key in (HassKey, HassEntryKey):
            link.record(key, lambda k: (str(k),), key)


def _records() -> dict[str, tuple[Callable, Callable, Callable]]:
    """Classes of Home Assistant's core: what to take of one, how to make one of that again, and
    one to try it with."""
    from homeassistant import core

    return {
        "Context": (
            lambda c: (c.user_id, c.parent_id, c.id),
            lambda user, parent, ident: core.Context(user, parent, ident),
            lambda: core.Context("user", "parent", "ident"),
        ),
        "State": (
            lambda s: (s.entity_id, s.state, dict(s.attributes), s.last_changed, s.last_reported,
                       s.last_updated, s.context),
            lambda *a: core.State(*a, validate_entity_id=False),
            lambda: core.State("a.b", "c", {"d": 1}),
        ),
        "Event": (
            lambda e: (e.event_type, dict(e.data), e.origin, e.time_fired_timestamp, e.context),
            lambda *a: core.Event(*a),
            lambda: core.Event("a", {"b": 1}),
        ),
        "ServiceCall": (
            lambda c: (c.hass, c.domain, c.service, dict(c.data), c.context, c.return_response),
            lambda *a: core.ServiceCall(*a),
            lambda: core.ServiceCall(None, "a", "b", {"c": 1}),
        ),
    }  # fmt: skip


def _copied(link: Link, name: str, take: Callable, make: Callable, one: Callable) -> None:
    from homeassistant import core

    parts = take(one())
    if take(make(*parts)) != parts:
        raise ValueError(f"a copy of a {name} is not the same")
    link.record(getattr(core, name), take, make)
