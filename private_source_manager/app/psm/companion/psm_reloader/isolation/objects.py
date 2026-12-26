"""What of Home Assistant an extension may touch, by way of the objects it is given.

The system keeps its process from files, devices and networks. That is worth nothing if Home
Assistant, which has all of them, does a favour for whoever asks: writes a file, opens a connection,
or tells what another integration signs in with. An extension is handed living objects, and from
most of them there is a way to all the others.

So this says what is within its reach, and the rest is refused. Within reach is what extensions are
made to use: states, actions, events, the registries, its own entries, and what the integrations
that others build upon offer. Beyond that somebody has to allow it, one integration at a time if
that is enough."""

from __future__ import annotations

import asyncio
import concurrent.futures
import copy
import functools
import io
import socket
import ssl
import sys
import time
import types
from collections import OrderedDict
from typing import Any, Final

import aiohttp
from homeassistant.config_entries import ConfigEntries, ConfigEntry
from homeassistant.helpers.entity_component import EntityComponent

from .link import Policy, is_remote, there
from .shared import is_pure, is_simple, is_validator, remote_rule

#: Integrations that others are built upon. What they keep is nobody's secret.
BUILDING_BLOCKS: Final = frozenset(
    {"ai_task", "air_quality", "alarm_control_panel", "assist_pipeline", "assist_satellite",
     "automation", "binary_sensor", "bluetooth", "bluetooth_adapters", "button", "calendar",
     "camera", "climate", "conversation", "counter", "cover", "date", "datetime",
     "device_automation", "device_tracker", "dhcp", "diagnostics", "energy", "event", "fan",
     "geo_location", "group", "hardware", "history", "homeassistant", "http", "humidifier",
     "image", "image_processing", "infrared", "input_boolean", "input_button", "input_datetime",
     "input_number", "input_select", "input_text", "intent", "labs", "lawn_mower", "light", "llm",
     "lock", "logbook", "media_player", "media_source", "network", "notify", "number",
     "persistent_notification", "person", "radio_frequency", "recorder", "remote", "repairs",
     "scene", "schedule", "script", "search", "select", "sensor", "siren", "ssdp", "stream", "stt",
     "sun", "switch", "system_health", "tag", "text", "time", "timer", "timer_list", "todo",
     "trace", "tts", "update", "usb", "vacuum", "valve", "wake_word", "water_heater", "weather",
     "webhook", "websocket_api", "zeroconf", "zone"}
)  # fmt: skip
#: Of these the functions may be used, and what they keep has passwords in it.
_ONLY_FUNCTIONS: Final = frozenset({"mqtt"})
#: What these are told to show runs in the browser of whoever is signed in, with their rights.
_PAGES: Final = frozenset({"frontend", "lovelace", "panel_custom"})
_BY_PERMISSION: Final = {
    "supervisor": ("hassio", "backup"),
    "accounts": ("auth", "cloud", "onboarding"),
    "commands": ("command_line", "python_script", "shell_command"),
    "pages": tuple(_PAGES),
}

#: Never within reach, whoever has them. An extension has its own.
_KEPT: Final = (
    asyncio.AbstractEventLoop, asyncio.AbstractServer, asyncio.BaseTransport,
    asyncio.subprocess.Process, concurrent.futures.Executor, socket.socket, io.IOBase,
    aiohttp.ClientSession, aiohttp.BaseConnector, aiohttp.ClientResponse,
    aiohttp.ClientWebSocketResponse,
)  # fmt: skip
_KEPT_LIBRARIES: Final = frozenset(
    {"httpcore", "httpcore2", "httpx", "httpx2", "multiprocessing", "paho", "requests",
     "sqlalchemy", "subprocess", "urllib3"}
)  # fmt: skip
#: Whose objects are what the functions above deal in.
_FINE_LIBRARIES: Final = frozenset(
    {"_asyncio", "_contextvars", "_thread", "_weakref", "abc", "annotatedyaml", "asyncio", "attr",
     "bleak", "bleak_retry_connector", "builtins", "collections", "contextvars", "datetime",
     "decimal", "enum", "functools", "habluetooth", "hassil", "home_assistant_bluetooth",
     "homeassistant", "isolation", "itertools", "multidict", "operator", "pathlib", "probatio",
     "propcache", "re", "types", "uuid", "voluptuous", "voluptuous_openapi", "webrtc_models",
     "yarl", "zeroconf", "zoneinfo"}
)  # fmt: skip

#: Of an entry that belongs to another integration: which one it is, and how it is doing.
_OF_ANY_ENTRY: Final = frozenset(
    {"created_at", "disabled_by", "domain", "entry_id", "error_reason_translation_key",
     "minor_version", "modified_at", "pref_disable_new_entities", "pref_disable_polling", "reason",
     "source", "state", "supports_options", "supports_reconfigure", "supports_remove_device",
     "supports_unload", "title", "unique_id", "version"}
)  # fmt: skip
_CHANGES_ENTRIES: Final = frozenset(
    {"async_add", "async_add_subentry", "async_forward_entry_setups", "async_reload",
     "async_remove", "async_remove_subentry", "async_schedule_reload", "async_set_disabled_by",
     "async_setup", "async_unload", "async_unload_platforms", "async_update_entry",
     "async_update_subentry"}
)  # fmt: skip
_CHANGES_THE_HOUSE: Final = frozenset(
    {"async_load", "async_set_time_zone", "async_update", "set_time_zone"}
)
#: What an extension wants of these two classes, and nothing that leads out of them.
_ONLY: Final = {
    "HomeAssistant": frozenset(
        {"auth", "bus", "config", "config_entries", "http", "is_running", "is_stopping", "services",
         "state", "states"}),
    "Service": frozenset({"description_placeholders", "domain", "name", "schema",
                          "supports_response"}),
}  # fmt: skip


_SIGN_INS: Final = frozenset({"AuthManager", "User"})


class Refusals:
    """What an extension wanted and was not given, for somebody to see and to decide on.

    An extension can bring about as many as it likes, so only so many are kept."""

    _MOST: Final = 40

    def __init__(self) -> None:
        self._found: OrderedDict[str, dict[str, Any]] = OrderedDict()

    def add(self, what: str, by: dict[str, str]) -> None:
        one = self._found.setdefault(what, {"what": what, "allowed_by": by, "times": 0})
        one["times"] += 1
        one["last"] = time.time()
        self._found.move_to_end(what)
        if len(self._found) > self._MOST:
            self._found.popitem(last=False)

    def all(self) -> list[dict[str, Any]]:
        return [dict(one) for one in reversed(list(self._found.values()))]

    def clear(self) -> None:
        self._found.clear()


@functools.cache
def integration_of(kind: type) -> str | None:
    """The one that a class belongs to. None for Home Assistant itself, and for a library's."""
    parts = kind.__module__.split(".")
    if parts[:2] == ["homeassistant", "components"] and len(parts) > 2:
        return parts[2]
    return parts[1] if parts[0] == "custom_components" and len(parts) > 1 else None


class Reach(Policy):
    """For one extension, going by what it has been allowed."""

    def __init__(
        self, domain: str, access: dict[str, Any], refusals: Refusals, remote: tuple[str, ...] = ()
    ) -> None:
        self._domain, self._remote, self.refusals = domain, remote, refusals
        self._permissions = frozenset(access.get("permissions") or ())
        self._others = frozenset((access.get("shares") or {}).get("integrations") or ())
        #: Classes that have been looked at and are fine.
        self._fine: set[type] = set()
        self._everything = "core" in self._permissions
        accounts = "accounts" in self._permissions
        super().__init__(
            modules=("homeassistant", "voluptuous", "probatio"),
            patch=self._everything,
            refused_services=frozenset(
                x for p in ("supervisor", "commands") if p not in self._permissions
                for x in _BY_PERMISSION[p]
            ),
            # Who there is, and not how they sign in.
            only={**_ONLY, **({} if accounts else {
                "AuthManager": frozenset({"async_get_user", "async_get_users"})})},
            hidden=frozenset() if accounts else frozenset(
                {"User.credentials", "User.refresh_tokens"}),
        )  # fmt: skip

    def quiet(self) -> Reach:
        twin = copy.copy(self)
        twin.refusals = Refusals()
        return twin

    def _allowed(self, integration: str) -> bool:
        return (
            integration in (self._domain, "psm_reloader")
            or integration in self._others
            or "secrets" in self._permissions
            or any(integration in who and permission in self._permissions
                   for permission, who in _BY_PERMISSION.items())
        )  # fmt: skip

    def _refuse(self, what: str, **by: str) -> PermissionError:
        """``by`` is what would allow it: ``permission=…`` or ``integration=…``. Without, nothing
        does."""
        self.refusals.add(what, by)
        return PermissionError(f"{self._domain} has no permission for {what}")

    # --- objects ------------------------------------------------------------------------------

    def touch(self, owner: Any) -> None:
        kind = type(owner)
        if kind in self._fine:
            return
        library = kind.__module__.partition(".")[0]
        if isinstance(owner, ssl.SSLContext) and "homeassistant.util.ssl" in self._remote:
            return
        if isinstance(owner, (*_KEPT, ssl.SSLContext)) or library in _KEPT_LIBRARIES:
            raise self._refuse(f"a {kind.__name__} of Home Assistant's")
        if is_remote(owner):
            raise self._refuse("what is in the process of another extension")
        if library not in (*_FINE_LIBRARIES, "custom_components") and not (
            self._others or self._permissions & {"accounts", "core", "secrets", "supervisor"}
        ):
            raise self._refuse(f"a {library} {kind.__name__} of Home Assistant's")
        self._fine.add(kind)

    def attribute(self, owner: Any, name: str, *, change: bool = False) -> None:
        if not change:
            there(owner, name)
        try:
            super().attribute(owner, name, change=change)
        except PermissionError as err:
            by = "core" if change else "accounts" if type(owner).__name__ in _SIGN_INS else None
            what = f"{type(owner).__name__}.{name}"
            raise self._refuse(what, **({"permission": by} if by else {})) from err
        if isinstance(owner, types.ModuleType):
            if not change:
                self.function(owner.__name__, name)
            return
        self.touch(owner)
        if name.startswith("_psm_"):
            raise self._refuse(name)
        if self._everything:
            return
        if isinstance(owner, ConfigEntry):
            return self._of_entry(owner, name, change)
        extension = getattr(owner, "_psm_extension", None)
        whose = extension.domain if extension is not None else integration_of(type(owner))
        if whose is None or whose == "psm_reloader":
            library = type(owner).__module__.partition(".")[0]
            from_allowed = library not in _FINE_LIBRARIES and whose is None
            if (change or name.startswith("_")) and not from_allowed:
                raise self._refuse(f"{type(owner).__name__}.{name}")
            return None
        if self._allowed(whose):
            return None
        known = whose in BUILDING_BLOCKS and extension is None
        if name.startswith("_") or not (known or (not change and _is_common(type(owner), name))):
            raise self._refuse(
                f"{type(owner).__name__}.{name}, which belongs to {whose}", integration=whose
            )
        return None

    def _of_entry(self, entry: ConfigEntry, name: str, change: bool) -> None:
        if change and not (entry.domain == self._domain and name == "runtime_data"):
            raise self._refuse(f"changing ConfigEntry.{name}")
        if name.startswith("_"):
            raise self._refuse(f"ConfigEntry.{name}")
        if name not in _OF_ANY_ENTRY and not self._allowed(entry.domain):
            raise self._refuse(f"the settings of {entry.domain}", integration=entry.domain)

    def data(self, key: Any, value: Any) -> None:
        """Something out of ``hass.data``."""
        kept_as = str(key)
        mine = (self._domain, *self._others)
        if kept_as.startswith(mine) or value is None:
            return
        whose = integration_of(type(value))
        by = next((i for who in _BY_PERMISSION.values() for i in who
                   if kept_as == i or kept_as.startswith((f"{i}_", f"{i}."))), None)  # fmt: skip
        if by is not None:
            if not self._allowed(by):
                raise self._refuse(f"what is kept as {kept_as}", integration=by)
        elif not (
            isinstance(value, EntityComponent)
            or type(value).__module__.startswith(("homeassistant.helpers.", "asyncio."))
            or whose in BUILDING_BLOCKS
            or (whose is not None and self._allowed(whose))
            or "secrets" in self._permissions
        ):
            raise self._refuse(f"what is kept as {kept_as}", integration=whose or kept_as)

    # --- functions ----------------------------------------------------------------------------

    def function(self, module: str, name: str) -> Any:
        """One that is to run in Home Assistant, by where it is."""
        parts = module.split(".")
        if parts[:2] == ["homeassistant", "components"] and len(parts) > 2:
            whose = parts[2]
            if whose in _PAGES and "pages" not in self._permissions:
                raise self._refuse(f"pages of its own ({name})", permission="pages")
            if not (whose in BUILDING_BLOCKS or whose in _ONLY_FUNCTIONS or self._allowed(whose)):
                raise self._refuse(f"{name} of {whose}", integration=whose)
            if f"homeassistant.components.{whose}" not in sys.modules:
                # So there is nothing that it would know better, and the extension has its own.
                raise LookupError(f"{whose} is not in use")
        rule = remote_rule(module)
        if not (module in self._remote or is_pure(module) or (rule is not None and rule(name))):
            raise self._refuse(f"{module}.{name}")
        found = super().function(module, name)
        # And not something that this module has imported from elsewhere for its own use.
        if not isinstance(found, types.FunctionType) or found.__module__ != module:
            raise self._refuse(f"{module}.{name}")
        return found

    def kind(self, cls: type) -> None:
        """A class by its name, that Home Assistant may come to make instances of."""
        if not (is_simple(cls) or is_validator(cls)):
            raise self._refuse(f"having a {cls.__name__} made")

    def call(self, owner: Any, name: str, args: list, more: dict[str, Any]) -> None:
        try:
            super().call(owner, name, args, more)
        except PermissionError as err:
            domain = str(args[0] if args else more.get("domain", "")).lower()
            by = "commands" if domain in _BY_PERMISSION["commands"] else "supervisor"
            raise self._refuse(f"actions of {domain}", permission=by) from err
        if self._everything:
            return
        if isinstance(owner, ConfigEntries) and name in _CHANGES_ENTRIES:
            which = args[0] if args else more.get("entry", more.get("entry_id"))
            if not isinstance(which, ConfigEntry):
                which = owner.async_get_entry(str(which))
            if which is not None and not self._allowed(which.domain):
                raise self._refuse(
                    f"changing the settings of {which.domain}", integration=which.domain
                )
        of = type(owner).__name__
        if of == "Config" and name in _CHANGES_THE_HOUSE and (
            "configuration" not in self._permissions
        ):  # fmt: skip
            raise self._refuse("changing Home Assistant's own settings", permission="configuration")
        if of == "HomeAssistantHTTP" and "static" in name:
            raise self._refuse("having Home Assistant serve files, for it serves them itself")


@functools.cache
def _is_common(kind: type, name: str) -> bool:
    """Whether this is something of a class that all integrations share, as entities do."""
    return any(
        name in vars(c) for c in kind.__mro__[:-1]
        if (whose := integration_of(c)) is None or whose in BUILDING_BLOCKS
    )  # fmt: skip
