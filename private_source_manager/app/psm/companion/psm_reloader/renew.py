"""A newer helper takes the place of this one.

The add-on puts it ready, and it cannot do more: Home Assistant has loaded this one, and goes on
with it until it is started again. If the files changed before that, some of them would be of one
version and some of the other. So this waits until Home Assistant has stopped, when nobody needs
them any more. Then the next start has the new one, whatever Home Assistant was restarted for."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Final
from uuid import uuid4

from homeassistant.core import Event, HomeAssistant, callback

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

#: In the configuration directory. The add-on writes to it.
READY: Final = f"psm_isolated/.helper/{DOMAIN}"
#: The last event there is, once everything else has been closed.
_CLOSED: Final = "homeassistant_close"


@callback
def async_wait(hass: HomeAssistant) -> None:
    async def closed(_event: Event) -> None:
        await hass.async_add_executor_job(take_over, Path(hass.config.config_dir))

    hass.bus.async_listen_once(_CLOSED, closed)


def take_over(config: Path) -> bool:
    """Whether there was one. If anything goes wrong, the one that is there stays."""
    ready, here = config / READY, config / "custom_components" / DOMAIN
    if not (ready / "manifest.json").is_file():
        return False
    # By this name the add-on puts it back, should there be no time for the second step.
    old = here.with_name(f".psm-old-{DOMAIN}-{uuid4().hex}")
    try:
        here.rename(old)
        try:
            ready.rename(here)
        except OSError:
            old.rename(here)
            raise
    except OSError as err:
        _LOGGER.warning("The new helper could not take the place of this one: %s", err)
        return False
    shutil.rmtree(old, ignore_errors=True)
    return True
