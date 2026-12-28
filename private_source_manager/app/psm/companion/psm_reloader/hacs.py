"""Have HACS let go of what the add-on has taken over. It is part of Home Assistant now, as the
Marketplace, and there are still those who have it as an integration of its own."""

from __future__ import annotations

import logging
from typing import Any

_LOGGER = logging.getLogger(__name__)


def _marketplace(hass: Any) -> Any:
    entries = hass.config_entries.async_entries("marketplace")
    return next((m for e in entries if (m := getattr(e, "runtime_data", None)) is not None), None)


async def async_release_from_hacs(hass: Any, ident: str) -> bool:
    """What it does itself when it removes something, but for deleting the files."""
    marketplace = _marketplace(hass)
    if (hacs := marketplace or hass.data.get("hacs")) is None:
        return False
    repository = hacs.repositories.get_by_id(ident)
    if repository is None:
        return False
    data = repository.data
    if getattr(repository, "installing", False):
        raise RuntimeError(f"{data.full_name} is being installed right now")
    data.installed, data.installed_version, data.installed_commit = False, None, None
    data.selected_tag = None
    if marketplace is not None:
        repository.async_dispatch_changed("uninstall")
    else:
        hacs.async_dispatch(
            "hacs_dispatch_repository",
            {"id": 1337, "action": "uninstall", "repository": data.full_name,
             "repository_id": data.id},
        )  # fmt: skip
    await repository.async_remove_entity_device()
    await hacs.data.async_write()
    _LOGGER.info(
        "%s has let go of %s", "The Marketplace" if marketplace else "HACS", data.full_name
    )
    return True
