"""Have HACS let go of what the add-on has taken over."""

from __future__ import annotations

import logging
from typing import Any

_LOGGER = logging.getLogger(__name__)


async def async_release_from_hacs(hass: Any, ident: str) -> bool:
    """What HACS does itself when it removes something, but for deleting the files."""
    if (hacs := hass.data.get("hacs")) is None:
        return False
    repository = hacs.repositories.get_by_id(ident)
    if repository is None:
        return False
    data = repository.data
    data.installed, data.installed_version, data.installed_commit = False, None, None
    data.selected_tag = None
    hacs.async_dispatch(
        "hacs_dispatch_repository",
        {"id": 1337, "action": "uninstall", "repository": data.full_name,
         "repository_id": data.id},
    )  # fmt: skip
    await repository.async_remove_entity_device()
    await hacs.data.async_write()
    _LOGGER.info("HACS has let go of %s", data.full_name)
    return True
