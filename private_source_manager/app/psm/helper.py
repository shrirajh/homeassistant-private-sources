"""Restart-free updates: the psm_reloader helper integration this add-on ships and installs into
Home Assistant.

The add-on can't touch Home Assistant's running Python, so a small integration on the Home Assistant
side does the reload (see companion/psm_reloader). Installing it needs one Home Assistant restart;
after that the add-on creates its config entry and every opted-in integration update is applied in
place."""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import re
import shutil
import tempfile
from pathlib import Path
from typing import Any
from uuid import uuid4

from . import isolate
from .content import Targets
from .hass import HomeAssistant, HomeAssistantError

_LOGGER = logging.getLogger(__name__)

DOMAIN = "psm_reloader"
SILENT_NOTIFICATION = "psm_helper_silent"
OUTDATED_NOTIFICATION = "psm_helper_outdated"
#: From this version on, a newer one that is put ready takes its place when Home Assistant stops.
RENEWS_ITSELF = (1, 4, 0)
#: And from this one on at once, if it is asked to.
RENEWS_AT_ONCE = (1, 4, 2)
_REMINDERS = {
    "outdated": "This version of the Private Source Manager comes with a newer helper. Open "
    "Private Sources to install it, which needs one restart of Home Assistant.",
    "restart_needed": "The new helper of the Private Source Manager is installed, and starts with "
    "the next restart of Home Assistant. Until then, integrations that run in processes of their "
    "own cannot be started anew.",
}
BUNDLED = Path(__file__).with_name("companion") / DOMAIN


def _version(manifest: Path) -> str | None:
    try:
        return str(json.loads(manifest.read_text(encoding="utf-8"))["version"])
    except (OSError, ValueError, KeyError):
        return None


def _since(version: str | None, first: tuple[int, ...]) -> bool:
    try:
        return tuple(map(int, (version or "").split("."))) >= first
    except ValueError:
        return False


def _isolates(version: str | None) -> bool:
    return _since(version, isolate.SINCE)


def _release(version: str) -> tuple[int, ...]:
    """The year and the month."""
    return tuple(int(n) for n in re.findall(r"\d+", version)[:2])


def made_for() -> list[str]:
    """The versions of Home Assistant whose functions have been reviewed for this one."""
    try:
        text = (BUNDLED / "isolation" / "reviewed.json").read_text(encoding="utf-8")
        return list(json.loads(text)["home_assistant"])
    except (OSError, ValueError, KeyError):
        return []


class Helper:
    def __init__(self, hass: HomeAssistant, targets: Targets) -> None:
        self._hass = hass
        self._target = targets.ha_config_dir / "custom_components" / DOMAIN
        #: See ``renew.py`` in the helper.
        self._ready = targets.ha_config_dir / "psm_isolated" / ".helper" / DOMAIN
        #: The one that was asked to take over at once. If it did not, it does with a restart.
        self._asked: str | None = None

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
        self._copy_to(self._target)
        shutil.rmtree(self._ready.parent, ignore_errors=True)
        _LOGGER.info("Installed the restart-free update helper %s", self.bundled_version)

    def put_ready(self) -> None:
        """For the one that is running to make room for when Home Assistant stops."""
        self._copy_to(self._ready)
        _LOGGER.info("The helper %s starts with Home Assistant's next restart",
                     self.bundled_version)  # fmt: skip

    def _copy_to(self, target: Path) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        staging = Path(tempfile.mkdtemp(prefix=".psm-helper-", dir=target.parent))
        try:
            shutil.copytree(BUNDLED, staging / DOMAIN, ignore=shutil.ignore_patterns("__pycache__"))
            old = target.with_name(f".psm-old-{DOMAIN}-{uuid4().hex}")
            if target.exists():
                target.rename(old)
            (staging / DOMAIN).rename(target)
            shutil.rmtree(old, ignore_errors=True)
        finally:
            shutil.rmtree(staging, ignore_errors=True)

    async def status(self) -> dict[str, Any]:
        """Where things stand; also finishes the setup (creates the config entry) once Home
        Assistant knows it."""
        installed = self.installed_version
        running, info = None, {}
        if installed and self._hass.available:
            running, info = await self._ask()
            if running is None:
                try:
                    await self._hass.create_config_entry(DOMAIN)
                    running, info = await self._ask()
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
            if _since(running, RENEWS_ITSELF) and "renewal" not in (info.get("missing") or {}):
                if _version(self._ready / "manifest.json") != self.bundled_version:
                    await asyncio.to_thread(self.put_ready)
                state = "ready"
        return {
            "state": state,
            "bundled_version": self.bundled_version,
            "installed_version": installed,
            "running_version": running,
            "isolates": self.isolates,
            "missing": sorted(m["means"] for m in (info.get("missing") or {}).values()),
            "inside": info.get("inside") or [],
            "review": info.get("review"),
            "untried": await self._untried_version(),
        }

    async def _ask(self) -> tuple[str | None, dict[str, Any]]:
        info = await self._hass.helper_info() or {}
        return (str(info["version"]) if info.get("active") else None), info

    async def _running_version(self) -> str | None:
        return (await self._ask())[0]

    async def _untried_version(self) -> str | None:
        """Of Home Assistant, if there is one on offer that this add-on was not made for yet. What
        extensions may use of it was looked at for each release, and not for each repair of one."""
        if not (self.isolates and self._hass.available):
            return None
        there, offered = await self._hass.core_versions()
        if not offered or offered == there:
            return None
        return offered if _release(offered) > max(map(_release, made_for()), default=(0,)) else None

    async def _is_silent(self) -> bool:
        """It has been set up in Home Assistant, and that is running and knows nothing of it."""
        if not (self.isolates and self._hass.available):
            return False
        try:
            return await self._running_version() is None and bool(
                await self._hass.config_entries(DOMAIN)
            )
        except HomeAssistantError:
            return False  # it is Home Assistant itself that does not answer

    async def renew(self) -> bool:
        """Have a newer one take over while Home Assistant runs, if the one that is there can make
        room for it. Integrations in processes of their own are away for a few seconds then."""
        status = await self.status()
        wanted = status["bundled_version"]
        if status["state"] != "ready" or self._asked == wanted or not _since(
            status["running_version"], RENEWS_AT_ONCE
        ):  # fmt: skip
            return False
        self._asked = wanted
        try:
            await self._hass.renew_helper()
        except HomeAssistantError as err:
            _LOGGER.warning("The helper %s waits for the next restart of Home Assistant: %s",
                            wanted, err)  # fmt: skip
            return False
        _LOGGER.info("The helper %s has taken over from %s", wanted, status["running_version"])
        return True

    async def _remind(self, told: str) -> str:
        """An update of the add-on brings a newer one along, which needs a restart. Said once, and
        not at all of one that is put ready, for that comes with any restart."""
        try:
            state = (await self.status())["state"]
        except HomeAssistantError:
            return told
        now = state if state in ("outdated", "restart_needed") and self._hass.available else ""
        if now == "restart_needed" and await self._running_version() is None:
            return told  # and then that is said elsewhere
        if now and now != told:
            await self._hass.notify(
                "Private sources: update the helper", _REMINDERS[now], OUTDATED_NOTIFICATION
            )
        elif told and not now:
            await self._hass.dismiss(OUTDATED_NOTIFICATION)
        return now

    async def watch(self, every: float = 300.0) -> None:
        """If it does not work, it cannot say so itself. Twice in a row, for while Home Assistant
        starts there is a moment when it is not there yet."""
        silent, told = 0, ""
        await asyncio.sleep(min(every, 10.0))  # the page may be open, and is to come up first
        while True:
            with contextlib.suppress(HomeAssistantError):
                await self.renew()
            await asyncio.sleep(every)
            told = await self._remind(told)
            before, silent = silent, silent + 1 if await self._is_silent() else 0
            if silent == 2:
                await self._hass.notify(
                    "Private sources: the helper does not answer",
                    "Home Assistant runs without the helper of the Private Source Manager, and the "
                    "integrations that are to run in processes of their own do not run at all. If "
                    "Home Assistant has just been updated, look for an update of the add-on. "
                    "Home Assistant's log says what went wrong with psm_reloader.",
                    SILENT_NOTIFICATION,
                )
            elif before >= 2 and not silent:
                await self._hass.dismiss(SILENT_NOTIFICATION)
