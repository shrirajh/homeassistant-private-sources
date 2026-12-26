"""Run integrations inside Home Assistant that belong in processes of their own, for as long as
those cannot be had. That is until there is another Home Assistant or another helper: then it is
tried again, at the start (isolation/stand_in.py)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from . import _versions
from .isolation import stand_in

_LOGGER = logging.getLogger(__name__)


async def async_run_inside(hass: Any, domains: list[str]) -> None:
    """At once: nothing of them has been loaded, or nothing that ran."""
    from .issues import async_tell
    from .reload import async_forget

    config = Path(hass.config.config_dir)
    for domain in domains:
        # Which are Home Assistant's to install, now that it runs in there.
        its = await hass.async_add_executor_job(
            stand_in.requirements, stand_in.code_of(stand_in.place(config, domain), domain)
        )
        if its:
            from homeassistant.requirements import async_process_requirements

            await async_process_requirements(hass, domain, its)
        await hass.async_add_executor_job(stand_in.go_inside, config, domain, _versions())
        async_forget(hass, domain)
        _LOGGER.warning("%s runs inside Home Assistant now, where nothing limits it", domain)
        for entry in hass.config_entries.async_entries(domain):
            if entry.state.recoverable and not entry.disabled_by:
                await hass.config_entries.async_reload(entry.entry_id)
    async_tell(hass)
