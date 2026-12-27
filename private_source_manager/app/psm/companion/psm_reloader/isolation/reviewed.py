"""The list of what an extension reaches of Home Assistant: each function, method and action that
somebody has looked at and found to be fine. Whatever is not on it is refused, and that is also so
for all that Home Assistant gets from now on.

It is in ``reviewed.json``, with a fingerprint of the code that was looked at. That code changes
with nearly every release, so there may be several of them, and one that is not known only means
that somebody should look again. See ``tools/review.py``."""

from __future__ import annotations

import functools
import json
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import Any, Final

LIST: Final = Path(__file__).with_name("reviewed.json")
#: Integrations that others are built upon, and that are looked through for what is new.
_CORE: Final = ("auth", "config_entries", "core", "core_config", "data_entry_flow", "helpers",
                "loader", "setup", "util")  # fmt: skip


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
    "homeassistant.helpers.group": lambda n: n in ("expand_entity_ids", "get_entity_ids"),
    "homeassistant.helpers.intent": lambda n: (
        n in ("async_handle", "async_register", "async_remove")
    ),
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


def public(name: str) -> bool:
    return not name.startswith("_")


def runs_there(module: str) -> Callable[[str], bool] | None:
    """Which functions of a module of Home Assistant's have to do with what it knows, and so run
    where it is. None if it is none of them."""
    if module in _LOCAL or module.startswith("custom_components"):
        return None
    if module in _REMOTE_FUNCTIONS:
        return _REMOTE_FUNCTIONS[module]
    parts = module.split(".")
    if parts[:2] == ["homeassistant", "components"] and len(parts) > 2:
        return public
    helper = parts[2] if parts[:2] == ["homeassistant", "helpers"] and len(parts) == 3 else None
    return public if helper in _REMOTE_HELPERS else None


def text() -> bytes:
    """Of the list. On another machine all of this is in one file, which only Python looks into."""
    return __loader__.get_data(str(LIST))  # type: ignore[name-defined]


@functools.cache
def _whole() -> dict[str, Any]:
    return json.loads(text())


def versions() -> list[str]:
    """Those of Home Assistant that it was made for."""
    return list(_whole()["home_assistant"])


def _names(part: str) -> dict[str, frozenset[str]]:
    return {where: frozenset(names) for where, names in _whole()[part].items()}


class Reviewed:
    """What is on the list. ``moved`` says where things are in this Home Assistant that were in
    another place when they were looked at."""

    def __init__(self, moved: dict[str, str] | None = None) -> None:
        #: By module. Those that run in Home Assistant.
        self.functions = _names("functions")
        #: By module. They may run where the extension is, for they are given all that they need.
        self.here = _names("here")
        #: By module. They work something out, and are known by their name on both sides.
        self.by_name = _names("by_name")
        #: By class, what there is to be had of an object. And what may be changed in one.
        self.members = _names("members")
        self.changed = _names("changed")
        #: By integration, and what may not be given to an action.
        self.actions = {
            domain: {name: frozenset(about.get("without", ())) for name, about in some.items()}
            for domain, some in _whole()["actions"].items()
        }
        #: Functions behind actions whose names nobody can know, such as those of scripts.
        self.behind_actions = frozenset(_whole()["behind_actions"])
        #: Classes that Home Assistant has an entity of for one of the extension's.
        self.entities = frozenset(_whole()["entities"])
        #: Classes that extensions make one of and hand over, for Home Assistant to call later.
        self.provided = frozenset(_whole()["provided"])
        #: Names in ``hass.data`` for what is no object with a class to go by.
        self.kept = frozenset(_whole()["kept"])
        #: By class, the permission that it takes to be told what is in one.
        self.only_with: dict[str, str] = dict(_whole()["only_with"])
        looked_at = frozenset(self.members)
        for was, now in (moved or {}).items():
            self._move(was, now, looked_at)
        _whole.cache_clear()  # it is large, and all that is needed is in here

    def _move(self, was: str, now: str, looked_at: frozenset[str]) -> None:
        """A class that is on the list where it is now stays as it is there: it is the same one, and
        was looked at in both places, or it was another one."""
        old, _, name = was.partition(":")
        new = now.partition(":")[0]
        for some in (self.functions, self.here, self.by_name):
            if name in some.get(old, ()):
                some[new] = some.get(new, frozenset()) | {name}
        before, after = f"{old}.{name}", f"{new}.{name}"
        if after not in looked_at:
            for some in (self.members, self.changed):
                if before in some:
                    some[after] = some.get(after, frozenset()) | some[before]
            if before in self.entities:
                self.entities |= {after}
            if before in self.provided:
                self.provided |= {after}
        if before in self.only_with:
            self.only_with.setdefault(after, self.only_with[before])
        for ref in tuple(self.behind_actions):
            module, _, inside = ref.partition(":")
            if module == old and inside.partition(".")[0] == name:
                self.behind_actions |= {f"{new}:{inside}"}

    def has(self, kind: type, name: str) -> bool:
        """Whether this may be had of an instance of this class, or of one that it is made of."""
        return any(name in self.members.get(f"{c.__module__}.{c.__qualname__}", ())
                   for c in kind.__mro__)  # fmt: skip

    def may_change(self, kind: type, name: str) -> bool:
        return any(name in self.changed.get(f"{c.__module__}.{c.__qualname__}", ())
                   for c in kind.__mro__)  # fmt: skip

    def needs(self, kind: type) -> str | None:
        """The permission without which what is listed of this class is not to be had."""
        names = (f"{c.__module__}.{c.__qualname__}" for c in kind.__mro__)
        return next((self.only_with[n] for n in names if n in self.only_with), None)

    def knows(self, kind: type) -> bool:
        return any(f"{c.__module__}.{c.__qualname__}" in self.members for c in kind.__mro__)


# --- comparing it with a Home Assistant ----------------------------------------------------------


def items(whole: dict[str, Any]) -> Iterator[tuple[str, list[str]]]:
    """All that has code behind it, by its place, and the fingerprints that are known of it.
    ``action:`` stands before an action."""
    for module, some in whole["functions"].items():
        for name, prints in some.items():
            yield f"{module}:{name}", prints
    for cls, some in whole["members"].items():
        module, _, short = cls.rpartition(".")
        for name, prints in some.items():
            if prints is not None:
                yield f"{module}:{short}.{name}", prints
    for domain, some in whole["actions"].items():
        for name, about in some.items():
            yield f"action:{domain}.{name}", about["code"]
    for ref, prints in whole["behind_actions"].items():
        yield ref, prints


def places(source: Any, whole: dict[str, Any]) -> tuple[dict[str, str], list[str]]:
    """Where what is on the list is in this Home Assistant, if it is not where it was: its new
    place. And what is not to be found any more, or in several places.

    It has moved if there is one thing of that name in the same integration, or in the same part of
    the core. A second one of that name beside the first is new, and nobody has looked at it."""
    wanted = {f"{m}:{n}" for part in ("functions", "here", "by_name")
              for m, some in whole[part].items() for n in some}  # fmt: skip
    wanted |= {f"{c.rpartition('.')[0]}:{c.rpartition('.')[2]}"
               for c in (*whole["members"], *whole["entities"], *whole["provided"])}  # fmt: skip
    wanted = {w for w in wanted if w.startswith("homeassistant.")}
    lost = [w for w in sorted(wanted) if source.node(*w.split(":")) is None]
    moved, gone = {}, []
    there: dict[str, dict[str, list[str]]] = {}
    for one in lost:
        module, _, name = one.partition(":")
        parts = module.split(".")
        package = ".".join(parts[:3] if parts[1] in ("components", "helpers") else parts[:2])
        if package not in there:
            names: dict[str, list[str]] = {}
            for each in source.modules(package):
                for found in (*source.functions_of(each), *source.classes_of(each)):
                    names.setdefault(found, []).append(each)
            there[package] = names
        found = there[package].get(name, [])
        if len(found) == 1:
            moved[one] = f"{found[0]}:{name}"
        else:
            gone.append(one)
    return moved, gone


def behind(source: Any, item: str, actions: dict[str, dict[str, list[str]]]) -> list[str]:
    """The functions that an item of the list is made of."""
    if not item.startswith("action:"):
        return [item]
    domain, _, name = item.removeprefix("action:").partition(".")
    if domain not in actions:
        actions[domain] = source.actions(domain)
    return actions[domain].get(name, [])


def ends(whole: dict[str, Any], moved: dict[str, str]) -> frozenset[str]:
    """What has a fingerprint of its own, so that it need not be part of all the others."""
    return frozenset(
        placed(one, moved) for one, _prints in items(whole) if not one.startswith("action:")
    )


def placed(item: str, moved: dict[str, str]) -> str:
    """The same item, where it is now."""
    module, _, name = item.partition(":")
    first, dot, rest = name.partition(".")
    now = moved.get(f"{module}:{first}")
    return f"{now}{dot}{rest}" if now else item


def look(source: Any, whole: dict[str, Any], which: Iterable[str] | None = None) -> dict[str, Any]:
    """Each item of the list with its fingerprint in this Home Assistant. Without one, there is
    none, or it could not be found out."""
    moved, gone = places(source, whole)
    known = ends(whole, moved)
    actions: dict[str, dict[str, list[str]]] = {}
    prints = {}
    for item in which if which is not None else (i for i, _ in items(whole)):
        refs = [placed(r, moved) for r in behind(source, item, actions)]
        prints[item] = source.follow(refs, known - set(refs)).fingerprint if refs else ""
    return {"moved": moved, "gone": gone, "prints": prints}


def in_scope(whole: dict[str, Any]) -> list[str]:
    """The packages that are looked through for what is new."""
    integrations = {m.split(".")[2] for part in ("functions", "here", "members")
                    for m in whole[part] if m.startswith("homeassistant.components.")}  # fmt: skip
    return [*(f"homeassistant.{c}" for c in _CORE),
            *(f"homeassistant.components.{i}" for i in sorted(integrations))]  # fmt: skip


def there_is(source: Any, whole: dict[str, Any]) -> dict[str, dict[str, list[str]]]:
    """All that there is in this Home Assistant of the kinds that the list is about."""
    found: dict[str, dict[str, list[str]]] = {"functions": {}, "members": {}, "actions": {}}
    moved, _gone = places(source, whole)
    for package in in_scope(whole):
        for module in source.modules(package):
            rule = runs_there(module)
            if (rule is not None or module in whole["by_name"]) and source.module(module):
                names = [n for n in source.functions_of(module) if rule is None or rule(n)]
                if names:
                    found["functions"][module] = names
    for cls in whole["members"]:
        module, _, name = cls.rpartition(".")
        now = moved.get(f"{module}:{name}", f"{module}:{name}")
        if now.startswith("homeassistant."):
            found["members"][now.replace(":", ".")] = list(source.members_of(*now.split(":")))
    components = source.root / "homeassistant/components"
    for path in sorted(components.iterdir()):
        if (path / "manifest.json").is_file():
            names = sorted(n for n in source.actions(path.name) if n != "*")
            if names:
                found["actions"][path.name] = names
    return found
