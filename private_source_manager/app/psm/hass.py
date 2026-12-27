"""Home Assistant Supervisor and Core API client."""

from __future__ import annotations

import logging
from typing import Any

import aiohttp

_LOGGER = logging.getLogger(__name__)

SUPERVISOR = "http://supervisor"
WEBSOCKET = "ws://supervisor/core/websocket"
_TIMEOUT = aiohttp.ClientTimeout(total=60)


class HomeAssistantError(Exception):
    """A Supervisor or Core API call failed. `code` is Home Assistant's error code, when it gave
    one."""

    def __init__(self, message: str, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code


class HomeAssistant:
    def __init__(self, token: str | None) -> None:
        self._token = token
        self._session: aiohttp.ClientSession | None = None
        self._command_id = 0

    @property
    def available(self) -> bool:
        return bool(self._token)

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()
        self._session = None

    async def core_versions(self) -> tuple[str | None, str | None]:
        """The one that is there, and the one that is on offer."""
        try:
            info = (await self._request("GET", "/core/info")).get("data") or {}
        except HomeAssistantError as err:
            _LOGGER.debug("Could not read core info: %s", err)
            return None, None
        return info.get("version"), info.get("version_latest")

    async def system_versions(self) -> tuple[str | None, str | None]:
        """The same of the operating system. Neither if it is not Home Assistant's."""
        try:
            info = (await self._request("GET", "/os/info")).get("data") or {}
        except HomeAssistantError as err:
            _LOGGER.debug("Could not read os info: %s", err)
            return None, None
        return info.get("version"), info.get("version_latest")

    async def device(self) -> str:
        """What the operating system calls the kind of device that it runs on."""
        info = (await self._request("GET", "/os/info")).get("data") or {}
        return str(info.get("board") or "")

    async def integrations(self) -> list[str]:
        """Those that are loaded, whoever they are from. A part of one is listed as both names."""
        said = await self._request("GET", "/core/api/config")
        return sorted({part for c in said.get("components") or () for part in str(c).split(".")})

    async def core_version(self) -> str | None:
        return (await self.core_versions())[0]

    async def restart_core(self) -> None:
        await self._request("POST", "/core/restart")
        _LOGGER.info("Requested a Home Assistant Core restart")

    async def reload_store(self) -> None:
        await self._request("POST", "/store/reload")
        _LOGGER.info("Asked the Supervisor to rescan the add-on store")

    async def notify(self, title: str, message: str, notification_id: str) -> None:
        try:
            await self._request(
                "POST",
                "/core/api/services/persistent_notification/create",
                {"title": title, "message": message, "notification_id": notification_id},
            )
        except HomeAssistantError as err:
            _LOGGER.warning("Could not raise notification: %s", err)

    async def dismiss(self, notification_id: str) -> None:
        try:
            await self._request(
                "POST",
                "/core/api/services/persistent_notification/dismiss",
                {"notification_id": notification_id},
            )
        except HomeAssistantError as err:
            _LOGGER.debug("Could not dismiss notification: %s", err)

    async def themes(self) -> dict[str, Any]:
        return await self._command({"type": "frontend/get_themes"}) or {}

    async def lovelace_resources(self) -> list[dict[str, Any]]:
        return await self._command({"type": "lovelace/resources"}) or []

    async def ensure_resource(self, url: str) -> str:
        """Make exactly one Lovelace resource point at this path, cache buster included."""
        base = url.split("?", 1)[0]
        for item in await self.lovelace_resources():
            if str(item.get("url", "")).split("?", 1)[0] != base:
                continue
            if item.get("url") == url:
                return "unchanged"
            await self._command(
                {"type": "lovelace/resources/update", "resource_id": item["id"], "url": url}
            )
            return "updated"

        await self._command({"type": "lovelace/resources/create", "res_type": "module", "url": url})
        return "created"

    async def remove_resource(self, url: str) -> bool:
        base = url.split("?", 1)[0]
        for item in await self.lovelace_resources():
            if str(item.get("url", "")).split("?", 1)[0] == base:
                await self._command(
                    {"type": "lovelace/resources/delete", "resource_id": item["id"]}
                )
                return True
        return False

    async def packages(self) -> dict[str, str]:
        """The Python packages that Home Assistant has, by name and version. Nothing if the helper
        is not there to say so: then all of them count as new."""
        try:
            found = await self._command({"type": "psm_reloader/packages"})
        except HomeAssistantError:
            return {}
        return {str(k): str(v) for k, v in found.items()} if isinstance(found, dict) else {}

    async def helper_info(self) -> dict[str, Any] | None:
        """The restart-free update helper's status, or None when Home Assistant doesn't run it."""
        try:
            return await self._command({"type": "psm_reloader/info"})
        except HomeAssistantError as err:
            if err.code == "unknown_command":
                return None
            raise

    async def choices(self) -> dict[str, Any]:
        """The entities there are, and by what some of them can be chosen."""
        return await self._command({"type": "psm_reloader/choices"})

    async def usage(self, *, disk: bool) -> dict[str, Any] | None:
        """What each extension takes of the machine. None without a helper that measures it."""
        try:
            return await self._command({"type": "psm_reloader/usage", "disk": disk})
        except HomeAssistantError as err:
            _LOGGER.debug("Could not read what extensions use: %s", err)
            return None

    async def errors(self) -> dict[str, Any] | None:
        """What extensions have logged as an error. None without a helper that keeps it."""
        try:
            return await self._command({"type": "psm_reloader/errors"})
        except HomeAssistantError as err:
            _LOGGER.debug("Could not read the errors of extensions: %s", err)
            return None

    async def access_history(self) -> list[dict[str, Any]]:
        """When what an extension may do has changed, and by whom."""
        return await self._command({"type": "psm_reloader/history"})

    async def reload_integration(self, domain: str) -> dict[str, Any]:
        """Ask the helper to load an integration's new code in place (raises when it can't)."""
        return await self._command({"type": "psm_reloader/reload", "domain": domain})

    async def renew_helper(self) -> None:
        """Have the newer helper that has been put ready take over now."""
        await self._command({"type": "psm_reloader/renew"})

    async def stop_integration(self, domain: str) -> None:
        """Ask the helper to end the process of an integration that has been removed."""
        await self._command({"type": "psm_reloader/stop", "domain": domain})

    async def config_entries(self, domain: str) -> list[dict[str, Any]]:
        """What is set up of an integration, and how many entities that has."""
        entries = await self._command({"type": "config_entries/get", "domain": domain}) or []
        if not entries:
            return []
        entities = await self._command({"type": "config/entity_registry/list"}) or []
        return [
            {"entry_id": e["entry_id"], "domain": domain, "title": e.get("title") or domain,
             "entities": sum(x.get("config_entry_id") == e["entry_id"] for x in entities)}
            for e in entries
        ]  # fmt: skip

    async def remove_config_entry(self, entry_id: str) -> None:
        await self._request("DELETE", f"/core/api/config/config_entries/entry/{entry_id}")

    async def machines(self) -> dict[str, Any]:
        """Other machines that integrations can run on, and what it takes to start one."""
        return await self._command({"type": "psm_reloader/machines"})

    async def pair_machine(self, name: str, address: str, port: int, code: str) -> dict[str, Any]:
        return await self._command(
            {"type": "psm_reloader/pair", "name": name, "address": address, "port": port,
             "code": code}
        )  # fmt: skip

    async def forget_machine(self, name: str) -> None:
        await self._command({"type": "psm_reloader/forget_machine", "name": name})

    async def release_from_hacs(self, ident: str) -> bool:
        """Have HACS forget that it has installed something. False if there is no HACS running."""
        answer = await self._command(
            {"type": "psm_reloader/release_from_hacs", "repository": ident}
        )
        return bool(answer["released"])

    async def apply_certificates(self) -> dict[str, Any]:
        """Ask the helper to have Home Assistant trust the certificates there are now."""
        return await self._command({"type": "psm_reloader/certificates"})

    async def create_config_entry(self, domain: str) -> None:
        """Run an integration's config flow (one without questions) to create its entry."""
        result = await self._request(
            "POST", "/core/api/config/config_entries/flow", {"handler": domain}
        )
        if result.get("type") not in ("create_entry", "abort"):
            raise HomeAssistantError(f"{domain} config flow ended with {result.get('type')}")

    def _ensure_session(self) -> aiohttp.ClientSession:
        if not self.available:
            raise HomeAssistantError("no Supervisor token, this is not running as an add-on")
        if self._session is None or self._session.closed:
            self._session = aiohttp.ClientSession(
                headers={"Authorization": f"Bearer {self._token}"}, timeout=_TIMEOUT
            )
        return self._session

    async def _request(self, method: str, path: str, payload: dict | None = None) -> dict:
        session = self._ensure_session()
        try:
            async with session.request(method, f"{SUPERVISOR}{path}", json=payload) as response:
                body = await response.text()
                if response.status >= 400:
                    raise HomeAssistantError(f"{method} {path}: {response.status} {body[:200]}")
                if not body.strip():
                    return {}
                try:
                    return await response.json(content_type=None) or {}
                except ValueError:
                    return {}
        except aiohttp.ClientError as err:
            raise HomeAssistantError(f"{method} {path}: {err}") from err

    async def _command(self, message: dict[str, Any]) -> Any:
        session = self._ensure_session()
        try:
            async with session.ws_connect(WEBSOCKET, heartbeat=30) as socket:
                greeting = await socket.receive_json()
                if greeting.get("type") == "auth_required":
                    await socket.send_json({"type": "auth", "access_token": self._token})
                    outcome = await socket.receive_json()
                    if outcome.get("type") != "auth_ok":
                        raise HomeAssistantError("websocket authentication was rejected")

                # Kept here, for others may be asking something at the same time.
                self._command_id = ident = self._command_id + 1
                await socket.send_json({"id": ident, **message})
                while True:
                    reply = await socket.receive_json()
                    if reply.get("id") != ident:
                        continue
                    if not reply.get("success", False):
                        detail = reply.get("error", {})
                        raise HomeAssistantError(
                            str(detail.get("message") or detail or "command failed"),
                            code=detail.get("code") if isinstance(detail, dict) else None,
                        )
                    return reply.get("result")
        except aiohttp.ClientError as err:
            raise HomeAssistantError(f"websocket: {err}") from err
        except TypeError as err:
            raise HomeAssistantError("unexpected websocket payload") from err
