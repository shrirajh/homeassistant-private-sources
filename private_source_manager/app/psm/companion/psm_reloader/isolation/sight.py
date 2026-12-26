"""Which entities there are for an extension, and which of them it may do something with.

Its own always. Others as the user has it: ``{"ha": "all", "ext": "list", "sens": ["locks"],
"rules": [["allow", "area", "kitchen"]]}``. ``ha`` are those of Home Assistant's own
integrations, ``ext`` those of other extensions, and each is ``none``, ``list`` or ``all``. A rule
goes by ``entity``, ``area``, ``label``, ``type`` or ``integration``. Those for an ``entity`` or for
all of an ``integration`` count whatever is said of its side, and ``deny`` always wins. ``sens`` are
the kinds that ``all`` does not mean unless they are named.

One that it does not see is not there for it. That is not asked at each function that might give one
away, but where answers and calls leave for its process (link.py), whatever they come from."""

from __future__ import annotations

import re
import secrets
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any, Final

from .media import entity_in

SENSITIVE: Final[dict[str, Callable[[str, str], bool]]] = {
    "locks": lambda kind, _of: kind in ("alarm_control_panel", "lock"),
    "doors": lambda kind, of: kind == "cover" and of in ("door", "garage", "gate"),
    "cameras": lambda kind, _of: kind in ("camera", "image"),
    "people": lambda kind, _of: kind in ("device_tracker", "person"),
    "notes": lambda kind, _of: kind in ("calendar", "todo"),
}
_ENTITY = re.compile(r"[a-z0-9_]+\.[a-z0-9_]+")
_DEVICE = re.compile(r"[0-9a-f]{32}")


@dataclass(frozen=True)
class Scope:
    ha: str = "none"
    ext: str = "none"
    rules: tuple[tuple[str, str, str], ...] = ()
    sens: frozenset[str] = frozenset()

    @classmethod
    def of(cls, said: dict[str, Any] | None) -> Scope:
        said = said or {}
        return cls(
            said.get("ha") or "none", said.get("ext") or "none",
            tuple((str(d), str(b), str(v)) for d, b, v in said.get("rules") or ()),
            frozenset(said.get("sens") or ()),
        )  # fmt: skip

    @property
    def empty(self) -> bool:
        """Whether nobody has let it have any."""
        return "all" not in (self.ha, self.ext) and not any(r[0] == "allow" for r in self.rules)

    @property
    def whole(self) -> bool:
        return self.ha == self.ext == "all" and self.sens >= SENSITIVE.keys() and not any(
            rule[0] == "deny" for rule in self.rules
        )  # fmt: skip


@dataclass(frozen=True)
class About:
    """An entity, as far as somebody may go by it."""

    entity_id: str
    whose: str | None
    custom: bool
    of: str = ""
    areas: frozenset[str] = frozenset()
    labels: frozenset[str] = frozenset()
    members: tuple[str, ...] = ()
    #: Areas and labels that it has only by a device that the extension has added itself to, and so
    #: may have changed. They can keep it from something, and not give it anything.
    doubtful: frozenset[str] = frozenset()

    @property
    def kind(self) -> str:
        return self.entity_id.partition(".")[0]

    def fits(self, by: str, value: str) -> bool:
        match by:
            case "entity":
                return self.entity_id == value
            case "area":
                return value in self.areas
            case "label":
                return value in self.labels
            case "type":
                return value in (self.kind, f"{self.kind}:{self.of}")
            case "integration":
                return self.whose == value
        return False

    def within(self, scope: Scope) -> bool:
        how = scope.ext if self.custom else scope.ha
        if any(d == "deny" and (self.fits(b, v) or (b in ("area", "label") and v in self.doubtful))
               for d, b, v in scope.rules):  # fmt: skip
            return False
        allowed = {b for d, b, v in scope.rules if d == "allow" and self.fits(b, v)}
        # These are meant one by one. An area or a label has entities of both sides.
        if allowed & {"entity", "integration"} or (allowed and how != "none"):
            return True
        return how == "all" and not any(
            is_one(self.kind, self.of) for name, is_one in SENSITIVE.items()
            if name not in scope.sens
        )  # fmt: skip


@dataclass
class _Known:
    sees: bool
    controls: bool
    #: Whether that is so because somebody has allowed it.
    allowed: bool = False


@dataclass
class Sight:
    """Of one extension."""

    hass: Any
    domain: str
    see: Scope
    control: Scope
    #: Integrations that it may use all of.
    others: frozenset[str] = frozenset()
    #: If it may change Home Assistant itself, then this would hold nothing back.
    unlimited: bool = False
    #: Written down, for the user to decide on.
    note: Callable[..., Any] = lambda *_a, **_k: None
    #: When it last made use of something that it was allowed.
    uses: dict[str, float] = field(default_factory=dict)
    #: States that it has put there itself, without there being an entity.
    made: set[str] = field(default_factory=set)
    #: Added to the name of one that is not there for it. So Home Assistant is asked for one that
    #: it does not know, and does whatever it does then.
    phantom: str = field(default_factory=lambda: f"_{secrets.token_hex(8)}")
    _known: dict[str, _Known] = field(default_factory=dict)
    _devices: dict[str, bool] = field(default_factory=dict)
    #: As it was when they were last looked at, for when they are gone.
    _last: dict[str, _Known] = field(default_factory=dict)
    _last_devices: dict[str, bool] = field(default_factory=dict)

    @property
    def filters(self) -> bool:
        return not self.unlimited and not self.see.whole

    def forget(self, entity_id: str | None = None) -> None:
        """Something about them has changed."""
        self._devices.clear()
        if entity_id is None:
            self._known.clear()
        else:
            self._known.pop(entity_id, None)

    def used(self, what: str) -> None:
        self.uses[what] = time.time()

    # --- entities -----------------------------------------------------------------------------

    def about(self, entity_id: str) -> About | None:
        """None if there is no such entity."""
        from homeassistant.helpers import device_registry, entity, entity_registry

        state = self.hass.states.get(entity_id)
        entry = entity_registry.async_get(self.hass).async_get(entity_id)
        source = entity.entity_sources(self.hass).get(entity_id)
        if state is None and entry is None and source is None:
            return None
        whose = entry.platform if entry is not None else (source or {}).get("domain")
        if whose is None and entity_id in self.made:
            whose = self.domain
        attributes = state.attributes if state is not None else {}
        areas, labels, of = set(), set(), attributes.get("device_class") or ""
        doubtful: set[str] = set()
        if entry is not None:
            areas.add(entry.area_id)
            labels |= entry.labels
            of = entry.device_class or entry.original_device_class or of
            device = device_registry.async_get(self.hass).async_get(entry.device_id or "")
            if device is not None:
                on_it = {device.area_id} if entry.area_id is None else set()
                if whose != self.domain and self._is_on(device):
                    doubtful = {*device.labels, *filter(None, on_it)}
                else:
                    labels |= device.labels
                    areas |= on_it
        members = attributes.get("entity_id")
        return About(
            entity_id, whose, is_custom(self.hass, whose or entity_id.partition(".")[0]), str(of),
            frozenset(filter(None, areas)), frozenset(labels),
            tuple(m for m in members if isinstance(m, str) and m != entity_id)
            if isinstance(members, (list, tuple, set)) else (), frozenset(doubtful),
        )  # fmt: skip

    def _is_on(self, device: Any) -> bool:
        """Whether the extension has added itself to this device. Anybody can who knows its address
        or its serial number."""
        return self.domain in whose_device(self.hass, device)

    def _look(self, entity_id: str) -> _Known | None:
        if (known := self._known.get(entity_id)) is None:
            if (about := self.about(entity_id)) is None:
                return None
            self._known[entity_id] = _Known(False, False)  # for groups that go in circles
            self._known[entity_id] = self._last[entity_id] = known = self._judged(about)
        return known

    def _judged(self, about: About) -> _Known:
        if self.unlimited or about.whose == self.domain or about.whose in self.others:
            return _Known(True, True)
        if about.kind == "sun":  # which anybody can work out who knows the time and place
            return _Known(True, False)
        controls = about.within(self.control) and all(self.controls(m) for m in about.members)
        sees = controls or about.within(self.see)
        return _Known(sees, controls, allowed=sees)

    def recalled(self, entity_id: str) -> _Known:
        """The same for one that is not there any more. Its past still is, and says that there was
        one: as it was when it was there, or else by what is left of it."""
        if (known := self._look(entity_id)) is not None:
            return known
        if (known := self._last.get(entity_id)) is None:
            whose = self.domain if entity_id in self.made else None
            about = About(entity_id, whose, is_custom(self.hass, entity_id.partition(".")[0]))
            for one in self._gone():
                if one.entity_id == entity_id:
                    about = self._about_gone(one)
            self._last[entity_id] = known = self._judged(about)
        return known

    def _gone(self) -> Iterable[Any]:
        from homeassistant.helpers import entity_registry

        return entity_registry.async_get(self.hass).deleted_entities.values()

    def _about_gone(self, one: Any) -> About:
        """What the registry keeps of one that was removed, should it come back."""
        return About(
            one.entity_id, one.platform, is_custom(self.hass, one.platform),
            str(getattr(one, "device_class", None) or ""),
            frozenset(filter(None, [getattr(one, "area_id", None)])),
            frozenset(getattr(one, "labels", ())),
        )  # fmt: skip

    def sees_statistic(self, name: str) -> bool:
        """Those of an entity, or what an integration has added by itself."""
        whose, external, _ = name.partition(":")
        if not external:
            return self.recalled(name).sees
        how = self.see.ext if is_custom(self.hass, whose) else self.see.ha
        return (
            self.unlimited or whose == self.domain or whose in self.others or how == "all"
            or ("allow", "integration", whose) in self.see.rules
        )  # fmt: skip

    def is_its(self, entity_id: str) -> bool:
        about = self.about(entity_id)
        return about is not None and about.whose == self.domain

    def sees(self, entity_id: str) -> bool:
        known = self._look(entity_id)
        if known is not None and known.allowed:
            self.used("see")
        return known is None or known.sees

    def controls(self, entity_id: str) -> bool:
        """Also one that there is not, for that does no harm, and then Home Assistant says so."""
        known = self._look(entity_id)
        return known is None or known.controls

    def is_hidden(self, text: str) -> bool:
        """Whether this is the name of an entity that is not there for it."""
        if len(text) > 255 or not _ENTITY.fullmatch(text):
            return False
        return not self.sees(text)

    def without(self, text: str) -> str:
        """The same, if it names one that is not there for it, with nobody named."""
        return _ENTITY.sub(lambda m: "unknown" if self.is_hidden(m[0]) else m[0], text)

    # --- devices ------------------------------------------------------------------------------

    def sees_device(self, ident: str) -> bool:
        """Those with an entity that it sees, its own, and of whom it may see all."""
        if (known := self._devices.get(ident)) is None:
            from homeassistant.helpers import device_registry, entity_registry

            device = device_registry.async_get(self.hass).async_get(ident)
            if device is None:
                return True
            whose = whose_device(self.hass, device)
            known = bool(whose & {self.domain, *self.others}) or any(
                self.sees(e.entity_id) for e in entity_registry.async_entries_for_device(
                    entity_registry.async_get(self.hass), ident, include_disabled_entities=True)
            )  # fmt: skip
            self._devices[ident] = self._last_devices[ident] = known
        return known

    def recalls_device(self, ident: str, was: Any = None) -> bool:
        """Also of one that has been removed. ``was`` is what is said of it then."""
        from homeassistant.helpers import device_registry

        if self.unlimited or device_registry.async_get(self.hass).async_get(ident) is not None:
            return self.sees_device(ident)
        if ident in self._last_devices:
            return self._last_devices[ident]
        was = was if isinstance(was, dict) else {}
        entries = [was.get("config_entry_id"), *(was.get("config_entries") or ())]
        found = map(self.hass.config_entries.async_get_entry, filter(None, entries))
        return any(e is not None and e.domain in (self.domain, *self.others) for e in found)

    # --- what leaves for its process ----------------------------------------------------------

    def hides(self, value: Any, words: bool) -> bool:
        """``words``: also if only the name of one is said. Not where it is the extension that has
        said it before, or the user has to it."""
        kind = type(value)
        if kind is str:
            return words and (self.is_hidden(value) or self._is_hidden_device(value))
        if kind is dict:
            if not words:
                return False
            which, past = value.get("entity_id"), value.get("statistic_id")
            return (
                (type(which) is str and self.is_hidden(which))
                or (type(past) is str and not self.sees_statistic(past))
                or self._is_hidden_to_play(value.get("media_content_id"))
            )
        if (how := _KINDS.get(kind)) is None:
            how = _KINDS[kind] = _how(kind)
        return how(self, value) if how is not _NOTHING else False

    def _is_hidden_to_play(self, ident: Any) -> bool:
        which = entity_in(ident) if ident is not None else None
        return which is not None and self.is_hidden(which)

    def _is_hidden_device(self, text: str) -> bool:
        return len(text) == 32 and bool(_DEVICE.fullmatch(text)) and not self.sees_device(text)

    def unknown(self, value: Any, depth: int = 0) -> Any:
        """What it asks about, with the names of those that it does not see made into others."""
        kind = type(value)
        if kind is str:
            if self.is_hidden(value):
                self.note(f"seeing {value}", see=value)
                return value + self.phantom
            return value + self.phantom if self._is_hidden_device(value) else value
        if depth > 12:
            return value
        if kind is dict:
            return {self.unknown(k, depth + 1): self.unknown(v, depth + 1)
                    for k, v in value.items()}  # fmt: skip
        if kind in (list, tuple, set, frozenset):
            found = [self.unknown(v, depth + 1) for v in value]
            return value if all(a is b for a, b in zip(found, value, strict=True)) else kind(found)
        return value


def whose_device(hass: Any, device: Any) -> set[str]:
    """The integrations that it belongs to. Since 2026.11 that is one, and before there could be
    several, each of which had added itself."""
    ident = getattr(device, "config_entry_id", None)
    entries = map(hass.config_entries.async_get_entry, [ident] if ident else device.config_entries)
    return {entry.domain for entry in entries if entry is not None}


def is_custom(hass: Any, integration: str) -> bool:
    """Whether this one was installed, and did not come with Home Assistant."""
    known = hass.data.get("custom_components")
    return isinstance(known, dict) and integration in known


def choices(hass: Any) -> dict[str, Any]:
    """What there is, for somebody to say which of it an extension may see. The entities as this
    here goes by them, so that what is shown is what counts."""
    from homeassistant.helpers import area_registry, entity_registry, label_registry

    look = Sight(hass, "", Scope(), Scope(), unlimited=True)
    entries = entity_registry.async_get(hass).entities
    found = []
    for name in sorted({*hass.states.async_entity_ids(), *entries}):
        if (about := look.about(name)) is None:
            continue
        state = hass.states.get(name)
        kind = next((n for n, is_one in SENSITIVE.items() if is_one(about.kind, about.of)), None)
        found.append({
            "id": name, "name": state.name if state is not None else None, "whose": about.whose,
            "ext": about.custom, "areas": sorted(about.areas), "labels": sorted(about.labels),
            "type": about.kind, "of": about.of, "sens": kind, "members": list(about.members),
        })  # fmt: skip
    custom = hass.data.get("custom_components")
    custom = custom if isinstance(custom, dict) else {}
    return {
        "entities": found,
        "areas": [{"id": a.id, "name": a.name}
                  for a in area_registry.async_get(hass).async_list_areas()],
        "labels": [{"id": one.label_id, "name": one.name}
                   for one in label_registry.async_get(hass).async_list_labels()],
        "extensions": [{"id": d, "name": getattr(i, "name", d)} for d, i in sorted(custom.items())],
    }  # fmt: skip


# --- by the class -----------------------------------------------------------------------------


def _NOTHING(_sight: Sight, _value: Any) -> bool:  # noqa: N802
    return False


def _by_name(sight: Sight, value: Any) -> bool:
    name = getattr(value, "entity_id", None)
    return isinstance(name, str) and not sight.sees(name)


def _by_state(sight: Sight, value: Any) -> bool:
    return _by_past_state(sight, value.state)


def _by_past_state(sight: Sight, value: Any) -> bool:
    """There are some of entities that are gone: what was kept, and what is said as they go."""
    return not sight.recalled(value.entity_id).sees


def _by_what_is_left(sight: Sight, value: Any) -> bool:
    return not sight._judged(sight._about_gone(value)).sees


def _by_whose(sight: Sight, value: Any) -> bool:
    """An issue, or a device that is not there any more: nobody's business but of who had it."""
    if (whose := getattr(value, "domain", None)) is not None:
        its = {whose, getattr(value, "issue_domain", None)}
    else:
        its = whose_device(sight.hass, value)
    return not sight.unlimited and not its & {sight.domain, *sight.others}


def _by_ident(sight: Sight, value: Any) -> bool:
    return not sight.sees_device(value.id)


def _by_media(sight: Sight, value: Any) -> bool:
    return sight._is_hidden_to_play(value.media_content_id)


_KINDS: dict[type, Callable[[Sight, Any], bool]] = {}


def _how(kind: type) -> Callable[[Sight, Any], bool]:
    """By what an object tells which entity or device it is about, if it is about one."""
    names = {c.__name__ for c in kind.__mro__ if c.__module__.startswith("homeassistant.")}
    if names & {"Entity", "RegistryEntry"}:
        return _by_name
    if "State" in names:
        return _by_past_state
    if "StoredState" in names:
        return _by_state
    if "DeletedRegistryEntry" in names:
        return _by_what_is_left
    if names & {"DeletedDeviceEntry", "IssueEntry"}:
        return _by_whose
    if "BrowseMedia" in names:
        return _by_media
    return _by_ident if names & {"DeviceEntry", "BaseDeviceEntry"} else _NOTHING


def names_in(value: Any, depth: int = 0) -> Iterable[str]:
    """The entities that are named in something plain."""
    if isinstance(value, str):
        if len(value) <= 255 and _ENTITY.fullmatch(value):
            yield value
    elif depth < 12 and isinstance(value, dict):
        for pair in value.items():
            for one in pair:
                yield from names_in(one, depth + 1)
    elif depth < 12 and isinstance(value, (list, tuple, set, frozenset)):
        for one in value:
            yield from names_in(one, depth + 1)
