"""Certificate authorities of the user's own, here and in the processes of extensions."""

from __future__ import annotations

import sys
from typing import Any

from .const import DOMAIN


async def async_trust(hass: Any) -> list[str]:
    from .certificates import async_apply

    trusted = await async_apply(hass, DOMAIN)
    # Not loaded for this: if it is not there, then neither are they.
    host = sys.modules.get(f"{__package__}.isolation.host")
    if host is not None and hass.data[DOMAIN]["manager"] is not None:
        host.async_trust(list(trusted.values()))
    return list(trusted)
