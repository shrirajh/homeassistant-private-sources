"""What does not work any more, in the repairs of Home Assistant's settings."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Final

from homeassistant.core import callback
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN
from .isolation import parts, stand_in

_LOGGER = logging.getLogger(__name__)

#: Integrations are off, and can be run inside Home Assistant for now.
OFF: Final = "not_isolated"
#: Some are, for the time being.
INSIDE: Final = "inside"
#: The rest goes on without these.
SOME: Final = "parts_missing"
_ALL: Final = frozenset({"isolation", "protection"})


@callback
def async_watch(hass: Any) -> None:
    """From now on, and what there is to be told already."""
    parts.when_changed(lambda: hass.loop.call_soon_threadsafe(async_tell, hass))
    async_tell(hass)


@callback
def async_tell(hass: Any) -> None:
    async def tell() -> None:
        with parts.part("issues"):
            await _async_tell(hass)

    hass.async_create_background_task(tell(), "psm-issues")


async def _async_tell(hass: Any) -> None:
    from homeassistant.const import __version__

    def look() -> tuple[list[str], list[str]]:
        config = Path(hass.config.config_dir)
        inside = stand_in.all_inside(config)
        return sorted(set(stand_in.all_apart(config)) - set(inside)), sorted(inside)

    apart, inside = await hass.async_add_executor_job(look)
    gone = sorted(_ALL & parts.missing.keys())
    why = "; ".join(dict.fromkeys(parts.missing[n] for n in reversed(gone)))
    others = [n for n in parts.missing if n not in _ALL]
    severity = ir.IssueSeverity
    _set(hass, OFF, bool(gone and apart), severity.ERROR, names=", ".join(apart),
         data={"domains": ",".join(apart), "why": why, "version": __version__})  # fmt: skip
    _set(hass, INSIDE, bool(inside), severity.WARNING, names=", ".join(inside))
    listed = "\n".join(f"- {parts.MEANS.get(n, n)}." for n in others)
    _set(hass, SOME, bool(others), severity.WARNING, parts=listed, version=__version__)


def _set(hass: Any, issue: str, there: bool, severity: Any, *, data: dict | None = None,
         **placeholders: str) -> None:  # fmt: skip
    if not there:
        ir.async_delete_issue(hass, DOMAIN, issue)
        return
    ir.async_create_issue(
        hass, DOMAIN, issue, is_fixable=data is not None, data=data, severity=severity,
        translation_key=issue, translation_placeholders=placeholders,
    )  # fmt: skip
