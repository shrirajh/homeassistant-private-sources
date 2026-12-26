"""What both sides have to agree on about Home Assistant."""

from __future__ import annotations

from typing import Any

from .link import Link

#: Packages whose classes are the same on both sides, and so are not references but names.
PACKAGES = frozenset(
    {"homeassistant", "voluptuous", "probatio", "aiohttp", "asyncio", "collections", "datetime",
     "concurrent", "http", "json", "ssl", "socket", "yarl"}
)  # fmt: skip


def importable(module: str) -> bool:
    return module.partition(".")[0] in PACKAGES


def teach(link: Link, hass: Any) -> None:
    """Which of Home Assistant's objects travel by value: those that never change."""
    from homeassistant.core import Context, Event, ServiceCall, State
    from homeassistant.util.hass_dict import HassEntryKey, HassKey

    link.singletons["hass"] = hass
    link.record(
        Context,
        lambda c: (c.user_id, c.parent_id, c.id),
        lambda user, parent, ident: Context(user, parent, ident),
    )
    link.record(
        State,
        lambda s: (s.entity_id, s.state, dict(s.attributes), s.last_changed, s.last_reported,
                   s.last_updated, s.context),
        lambda *a: State(*a, validate_entity_id=False),
    )  # fmt: skip
    link.record(
        Event,
        lambda e: (e.event_type, dict(e.data), e.origin, e.time_fired_timestamp, e.context),
        Event,
    )
    link.record(
        ServiceCall,
        lambda c: (c.hass, c.domain, c.service, dict(c.data), c.context, c.return_response),
        ServiceCall,
    )
    for key in (HassKey, HassEntryKey):
        link.record(key, lambda k: (str(k),), key)
