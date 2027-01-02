"""What both sides have to agree on about Home Assistant."""

from __future__ import annotations

import contextlib
import enum
import functools
import inspect
import json
import logging
import re
import types
from collections.abc import Callable
from typing import Any, Final

from .link import Link
from .parts import part
from .radio import is_heard, make_heard, take_heard
from .reviewed import Reviewed, runs_there
from .searching import is_info, make_info, take_info

_LOGGER = logging.getLogger(__name__)

#: Packages whose classes are the same on both sides, and so are not references but names.
PACKAGES = frozenset(
    {"homeassistant", "voluptuous", "probatio", "aiohttp", "asyncio", "collections", "datetime",
     "concurrent", "http", "json", "ssl", "socket", "yarl", "webrtc_models", "bleak",
     "bleak_retry_connector", "habluetooth", "home_assistant_bluetooth", "voluptuous_openapi",
     "hassil", "zeroconf", "multidict", "annotatedyaml", "awesomeversion", "zoneinfo", "uuid",
     "ipaddress", "decimal"}
)  # fmt: skip

_VALIDATORS = ("voluptuous", "probatio")
#: What the keys are called that only go together, or only one at a time.
_GROUPS = ("group_of_inclusion", "group_of_exclusion")
#: What a rule may be told when it is made, apart from what it is about.
_TOLD = frozenset(
    {"msg", "required", "min_valid", "max_valid", "description", "default", "cls"}
)  # fmt: skip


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
        more = {"msg": has.get("msg"), "description": has.get("description")}
        if type(default).__name__ != "Undefined":
            more["default"] = default
        if has.get("group_required"):
            more["required"] = True
        return "marker", [has["schema"], *(has[g] for g in _GROUPS if g in has)], more
    if "validators" in has:
        if has.get("discriminant") is not None:
            return None  # it picks from the very ones that it is handed
        more = {k: has[k] for k in ("msg", "required", "min_valid", "max_valid") if k in has}
        return "several", list(has["validators"]), more
    if isinstance(value, dict):  # an Object: what it says of each attribute is in itself
        cls = has.get("cls")
        return "object", dict(value), {} if type(cls).__name__ == "Undefined" else {"cls": cls}
    if any(callable(v) and not isinstance(v, type) for v in has.values()):
        return None
    return "plain", dict(has)


def _make_validator(cls: type, how: str, *parts: Any) -> Any:
    if how == "schema":
        return cls(parts[0], required=parts[1], extra=parts[2])
    if how == "plain":
        return _make_plain(cls, parts[0])
    about, more = parts
    if type(more) is not dict or not more.keys() <= _TOLD:
        raise PermissionError(f"a {cls.__name__} is not told that")
    if how == "marker" or (how == "several" and _one_by_one(cls)):
        return cls(*about, **more)
    return cls(about, **more)


@functools.cache
def _one_by_one(cls: type) -> bool:
    """Whether it wants the rules that it consists of each by itself, or a list of them."""
    first = next(iter(inspect.signature(cls).parameters.values()))
    return first.kind is inspect.Parameter.VAR_POSITIONAL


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


_reviewed: Reviewed | None = None


def reviewed() -> Reviewed:
    """The list of what there is to be had, once in each process."""
    global _reviewed
    if _reviewed is None:
        from .compared import moved_here

        _reviewed = Reviewed(moved_here())
    return _reviewed


def belongs_to(kept_as: str, integration: str) -> bool:
    """Going by its name in ``hass.data``."""
    return kept_as == integration or bool(
        re.match(rf"{re.escape(integration)}[^a-zA-Z0-9]", kept_as)
    )


def remote_rule(module: str) -> Callable[[str], bool] | None:
    """Which functions of a module of Home Assistant's run there when an extension calls them. None
    if they may as well run where the extension is. Whether it may call them is not said here."""
    rule = runs_there(module)
    here = reviewed().here.get(module)
    if rule is None or here is None:
        return rule
    return lambda name: name not in here and rule(name)


def is_pure(module: str) -> bool:
    """One that works something out from what it is given, and knows nothing."""
    return module.partition(".")[0] in _VALIDATORS


def nameable(thing: Any) -> bool:
    """Whether Home Assistant takes this by its name, and makes use of its own. If not, it gets to
    call the one here."""
    if isinstance(thing, type):
        return is_simple(thing) or is_validator(thing)
    module, name = thing.__module__, thing.__qualname__
    return is_pure(module) or name in reviewed().by_name.get(module, ())


def is_simple(kind: type) -> bool:
    """A class of which having an instance made is no danger to anybody."""
    return kind in _SIMPLE_KINDS or issubclass(kind, (enum.Enum, BaseException))


_SIMPLE_KINDS: Final = frozenset(
    {bool, bytes, complex, dict, float, frozenset, int, list, object, set, str, tuple, type(None)}
)


def _is_template(cls: type) -> bool:
    return cls.__module__.startswith("homeassistant.helpers.template") and cls.__name__ == (
        "Template"
    )


def _take_template(link: Link) -> Callable[[Any, type], tuple | None]:
    """Those of Home Assistant are filled in where the extension is. What is put into one there it
    could otherwise call with Home Assistant's rights. Its own ones stay with it as they are."""
    return lambda value, _known: (value.template,) if link._host else None


def _make_template(link: Link, hass: Any) -> Callable[..., Any]:
    def make(cls: type, text: str) -> Any:
        if link._host:
            raise PermissionError("templates of an extension are for it to fill in")
        return cls(text, hass)

    return make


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


@functools.cache
def together(bases: tuple[type, ...]) -> type:
    """What somebody makes a class from: a sensor that also stores something is two things."""
    if len(bases) == 1:
        return bases[0]
    return types.new_class(" and ".join(c.__name__ for c in bases), bases)


def kept_by(base: type) -> tuple[str, ...]:
    """How the names begin of what Home Assistant's classes for entities note down for themselves,
    as when a scene was last used. Not those that all of them have, which are about where it is."""
    return tuple(f"_{c.__name__.lstrip('_')}__" for c in base.__mro__
                 if c.__module__.startswith("homeassistant.components."))  # fmt: skip


#: What an entity wants to have again after a restart, besides its state.
STORED: Final = "extra_restore_state_data"


def written_down(entity: Any, stored: Any) -> str | None:
    """That, in the words in which Home Assistant saves it. It saves those of all entities at once,
    and none of them if one does not answer, so it is not to have to ask for them."""
    from homeassistant.helpers.json import JSONEncoder

    try:
        return json.dumps(stored.as_dict(), cls=JSONEncoder) if stored is not None else None
    except Exception:
        _LOGGER.exception("Cannot save what %s wants to have again", entity.entity_id)
        return None


def read_again(stored: Any) -> Any:
    """As Home Assistant has it when it has read that from its file."""
    found = json.loads(stored) if type(stored) is str else None
    if not isinstance(found, dict):
        return None
    from homeassistant.helpers.restore_state import RestoredExtraData

    return RestoredExtraData(found)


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
    link.kind("service", is_info, take_info, make_info)
    link.kind("template", _is_template, _take_template(link), _make_template(link, hass))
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
