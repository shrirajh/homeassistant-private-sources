"""Restart-free updates: the psm_reloader helper integration this add-on ships and installs into
Home Assistant.

The add-on can't touch Home Assistant's running Python, so a small integration on the Home Assistant
side does the reload (see companion/psm_reloader). Installing it needs one Home Assistant restart;
after that the add-on creates its config entry and every opted-in integration update is applied in
place."""

from __future__ import annotations

import json
import logging
import shutil
import tempfile
from pathlib import Path
from typing import Any

from . import isolate
from .content import Targets
from .hass import HomeAssistant, HomeAssistantError

_LOGGER = logging.getLogger(__name__)

DOMAIN = "psm_reloader"
BUNDLED = Path(__file__).with_name("companion") / DOMAIN


def _version(manifest: Path) -> str | None:
    try:
        return str(json.loads(manifest.read_text(encoding="utf-8"))["version"])
    except (OSError, ValueError, KeyError):
        return None


def _isolates(version: str | None) -> bool:
    try:
        return tuple(map(int, (version or "").split("."))) >= isolate.SINCE
    except ValueError:
        return False


class Helper:
    def __init__(self, hass: HomeAssistant, targets: Targets) -> None:
        self._hass = hass
        self._target = targets.ha_config_dir / "custom_components" / DOMAIN

    @property
    def bundled_version(self) -> str | None:
        return _version(BUNDLED / "manifest.json")

    @property
    def installed_version(self) -> str | None:
        return _version(self._target / "manifest.json")

    @property
    def isolates(self) -> bool:
        """Whether the one in Home Assistant's folder can run integrations in processes."""
        return _isolates(self.installed_version)

    async def runs_them(self) -> bool:
        """And whether that is the one that is running."""
        try:
            return _isolates(await self._running_version())
        except HomeAssistantError as err:
            _LOGGER.warning("Could not ask the helper: %s", err)
            return False

    def install_files(self) -> None:
        """Copy the bundled helper into custom_components, replacing an older copy in one step."""
        self._target.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=".psm-helper-", dir=self._target.parent))
        try:
            shutil.copytree(BUNDLED, staging / DOMAIN, ignore=shutil.ignore_patterns("__pycache__"))
            old = self._target.with_name(f".{DOMAIN}.old")
            shutil.rmtree(old, ignore_errors=True)
            if self._target.exists():
                self._target.rename(old)
            (staging / DOMAIN).rename(self._target)
            shutil.rmtree(old, ignore_errors=True)
        finally:
            shutil.rmtree(staging, ignore_errors=True)
        _LOGGER.info("Installed the restart-free update helper %s", self.bundled_version)

    async def status(self) -> dict[str, Any]:
        """Where things stand; also finishes the setup (creates the config entry) once Home
        Assistant knows it."""
        installed = self.installed_version
        running = None
        if installed and self._hass.available:
            running = await self._running_version()
            if running is None:
                try:
                    await self._hass.create_config_entry(DOMAIN)
                    running = await self._running_version()
                except HomeAssistantError as err:
                    # Typically: Home Assistant hasn't been restarted since the files arrived.
                    _LOGGER.debug("Helper not loadable yet: %s", err)
        if not installed:
            state = "not_installed"
        elif running is None or running != installed:
            state = "restart_needed"
        else:
            state = "active"
        if state == "active" and installed != self.bundled_version:
            state = "outdated"
        return {
            "state": state,
            "bundled_version": self.bundled_version,
            "installed_version": installed,
            "running_version": running,
            "isolates": self.isolates,
        }

    async def _running_version(self) -> str | None:
        info = await self._hass.helper_info()
        return str(info["version"]) if info and info.get("active") else None
