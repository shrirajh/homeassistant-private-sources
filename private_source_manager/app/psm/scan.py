"""Read what a piece of code would want to do, without running any of it.

What a program does cannot in general be known from its text: names and addresses can be put
together while it runs. Most code is not like that. It imports ``serial`` if it talks to a serial
port, and has the address of its cloud written in it. So this finds what is plain to see, and says
where, and also where it could not follow. What it misses, the boundary still keeps from it (see
companion/psm_reloader/isolation), and then somebody can decide with a name in front of them.

An add-on is another matter. It declares its rights, the Supervisor holds it to them, and so that
list is exact.

Runs in a process of its own (``python -I scan.py FOLDER CATEGORY``), for reading Python takes a
parser, and those can be crashed. It imports nothing of ours and nothing of what it reads."""

from __future__ import annotations

import ast
import contextlib
import functools
import ipaddress
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Final

_BIGGEST: Final = 4 << 20  # bytes of one file
_PLACES: Final = 8  # that are named for each finding

#: What importing something says. The longest that fits counts.
_IMPORTS: Final[dict[str, str]] = {
    # permissions, by the names that isolation/access.py has for them
    "homeassistant.components.hassio": "supervisor",
    "homeassistant.components.backup": "supervisor",
    "aiohasupervisor": "supervisor",
    **dict.fromkeys(("homeassistant.components.frontend", "homeassistant.components.lovelace",
                     "homeassistant.components.panel_custom"), "pages"),
    "homeassistant.auth.providers": "accounts",
    "homeassistant.auth.mfa_modules": "accounts",
    "homeassistant.auth.auth_store": "accounts",
    "homeassistant.components.cloud": "integration:cloud",
    "homeassistant.components.onboarding": "accounts",
    "hass_nabucasa": "accounts",
    **dict.fromkeys(("dbus", "dbus_fast", "dbus_next", "jeepney", "pydbus", "sdbus"), "dbus"),
    **dict.fromkeys(("usb", "usb1", "hid", "hidapi", "libusb1"), "device:usb"),
    **dict.fromkeys(("aioblescan", "bluetooth", "btsocket", "pygatt"), "bluetooth_adapter"),
    **dict.fromkeys(("scapy", "pcap", "pcapy", "pyshark"), "raw_network"),
    **dict.fromkeys(("serial", "serial_asyncio", "serial_asyncio_fast", "serialx"),
                    "device:serial"),
    **dict.fromkeys(("RPi", "gpiozero", "gpiod", "smbus", "smbus2", "spidev", "periphery",
                     "lgpio", "pigpio", "Adafruit_DHT"), "device:pins"),
    **dict.fromkeys(("pyaudio", "sounddevice", "alsaaudio", "pyalsa"), "device:audio"),
    # what goes through Home Assistant, and needs no permission
    "bleak": "uses:bluetooth", "habluetooth": "uses:bluetooth",
    "homeassistant.components.bluetooth": "uses:bluetooth",
    "homeassistant.components.mqtt": "uses:mqtt",
    # the network
    **dict.fromkeys(
        ("aiohttp", "httpx", "requests", "urllib.request", "urllib3", "http.client", "websockets",
         "websocket", "gql", "grpc", "socketio", "boto3", "botocore", "aiobotocore", "pycurl",
         "homeassistant.helpers.aiohttp_client", "homeassistant.helpers.httpx_client"),
        "net:web"),
    **dict.fromkeys(("socket", "paho", "aiomqtt", "asyncio_mqtt", "telnetlib3", "asyncssh",
                     "paramiko", "pysnmp", "pymodbus", "aioesphomeapi", "scp", "ftplib",
                     "smtplib", "imaplib", "poplib"), "net:other"),
    **dict.fromkeys(("zeroconf", "async_upnp_client", "ssdpy", "netdisco", "wakeonlan",
                     "homeassistant.components.zeroconf", "homeassistant.components.ssdp",
                     "homeassistant.components.dhcp"), "net:lan"),
    # what only works next to all the others
    "homeassistant.helpers.config_entry_oauth2_flow": "inside:signing in through the browser",
    "homeassistant.helpers.entity_component": "inside:a kind of entity of its own",
    "homeassistant.helpers.integration_platform": "inside:parts that others bring along for it",
    # where the text says too little
    **dict.fromkeys(("ctypes", "cffi"), "unclear:calls compiled code directly"),
    "marshal": "unclear:loads code that is no text",
}  # fmt: skip

#: What there is a permission for that covers all of it.
_INSTEAD: Final = frozenset(m for m, says in _IMPORTS.items() if says in ("supervisor", "pages"))

_CALLS: Final[dict[str, str]] = {
    **dict.fromkeys(("eval", "exec"), "unclear:runs code that it has put together"),
    **dict.fromkeys(("asyncio.start_server", "asyncio.start_unix_server", "socketserver.TCPServer",
                     "http.server.HTTPServer", "aiohttp.web.TCPSite", "aiohttp.web.run_app"),
                    "net:listens"),
    "cv2.VideoCapture": "device:cameras",
}  # fmt: skip
_PROGRAMS: Final = frozenset(
    {"subprocess.run", "subprocess.Popen", "subprocess.call", "subprocess.check_call",
     "subprocess.check_output", "asyncio.create_subprocess_exec", "asyncio.create_subprocess_shell",
     "os.system", "os.popen", "os.execv", "os.execvp", "os.execve", "os.spawnv", "os.spawnvp"}
)  # fmt: skip
_ATTRIBUTES: Final[dict[str, str]] = {
    "socket.SOCK_RAW": "raw_network", "socket.AF_PACKET": "raw_network",
    "socket.AF_BLUETOOTH": "bluetooth_adapter", "socket.SO_BROADCAST": "net:lan",
    "socket.IP_ADD_MEMBERSHIP": "net:lan", "socket.IPV6_JOIN_GROUP": "net:lan",
    "homeassistant.helpers.storage.STORAGE_DIR": "secrets",
}  # fmt: skip
#: Parts of paths, in any text.
_PATHS: Final[tuple[tuple[str, str], ...]] = (
    ("secrets.yaml", "file:secrets.yaml"), ("home-assistant_v2.db", "file:home-assistant_v2.db"),
    *((f"{name}.yaml", "configuration") for name in
      ("configuration", "automations", "scripts", "scenes", "customize", "ui-lovelace")),
    *((name, f"file:.cloud/{name}") for name in  # of Home Assistant Cloud
      ("remote_fullchain.pem", "remote_private.pem")),
    ("SUPERVISOR_TOKEN", "supervisor"), ("HASSIO_TOKEN", "supervisor"),
    ("http://supervisor", "supervisor"), ("docker.sock", "supervisor"), ("/run/dbus", "dbus"),
    ("/dev/tty", "device:serial"), ("/dev/serial", "device:serial"),
    ("/dev/video", "device:cameras"), ("/dev/dri", "device:gpu"), ("/dev/snd", "device:audio"),
    ("/dev/i2c", "device:pins"), ("/dev/gpio", "device:pins"), ("/dev/spidev", "device:pins"),
    ("/dev/bus/usb", "device:usb"), ("/dev/hidraw", "device:usb"),
    ("/usr/local/share/ca-certificates", "changes:the system's certificates"),
)  # fmt: skip
_SERVICES: Final = {
    "hassio": "supervisor", "backup": "supervisor", "shell_command": "commands",
    "python_script": "commands",
    **dict.fromkeys(("html5", "mastodon", "matrix", "notify", "ntfy", "persistent_notification",
                     "prowl", "pushover", "smtp", "telegram_bot"), "notify"),
    "script": "scripts", "automation": "scripts", "scene": "scripts", "ai_task": "assistant",
    "assist_pipeline": "assistant", "assist_satellite": "assistant", "conversation": "assistant",
}  # fmt: skip
_CORE: Final = "homeassistant.components."
_HELPERS: Final = "homeassistant.helpers."
#: Functions that tell of entities, with where they are told which ones. None if they do not say.
_SEE: Final[dict[str, int | None]] = {
    **dict.fromkeys((f"{_HELPERS}event.async_track_state_change_event",
                     f"{_HELPERS}event.async_track_state_change",
                     f"{_HELPERS}event.async_track_state_report_event",
                     f"{_CORE}camera.async_get_image", f"{_CORE}camera.async_get_stream_source",
                     f"{_CORE}image.async_get_image"), 1),
    **dict.fromkeys((f"{_HELPERS}event.async_track_state_added_domain",
                     f"{_HELPERS}event.async_track_state_removed_domain",
                     f"{_HELPERS}event.async_track_template_result",
                     f"{_CORE}recorder.history.get_significant_states",
                     f"{_CORE}recorder.history.state_changes_during_period",
                     f"{_CORE}recorder.history.get_last_state_changes",
                     f"{_CORE}recorder.statistics.statistics_during_period",
                     f"{_CORE}recorder.statistics.get_last_statistics"), None),
}  # fmt: skip
_ASKS_THE_ASSISTANT: Final = frozenset(
    {f"{_CORE}conversation.async_converse", f"{_CORE}ai_task.async_generate_data",
     f"{_CORE}ai_task.async_generate_image", f"{_CORE}tts.async_get_media_source_audio",
     f"{_CORE}assist_pipeline.async_pipeline_from_audio_stream",
     f"{_HELPERS}intent.async_handle", f"{_HELPERS}llm.async_get_api",
     f"{_HELPERS}llm.async_register_api"}
)  # fmt: skip
#: Folders of the configuration that Home Assistant looks into.
_ORDERS: Final = frozenset(
    {"blueprints", "custom_sentences", "custom_templates", "packages", "themes"}
)
_ENTITY = re.compile(r"[a-z][a-z0-9_]*\.[a-z0-9_]+")
#: Kinds of entities that have actions of their own.
_KINDS_WITH_ACTIONS: Final = frozenset(
    {"alarm_control_panel", "button", "calendar", "camera", "climate", "counter", "cover", "date",
     "datetime", "device_tracker", "fan", "group", "humidifier", "image", "input_boolean",
     "input_button", "input_datetime", "input_number", "input_select", "input_text", "lawn_mower",
     "light", "lock", "media_player", "number", "remote", "schedule", "select", "siren", "switch",
     "text", "time", "timer", "todo", "update", "vacuum", "valve", "water_heater", "weather"}
)  # fmt: skip
#: Everybody sets something in these, and only for how much is said.
_THEIR_OWN_AFFAIR: Final = frozenset({"logging", "warnings"})
#: Integrations that others are built upon, whose functions are for everybody. The same as the
#: helper has in isolation/objects.py.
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
_STORED = re.compile(r"\.storage/([\w.@-]*)")
_USERS_ONLY: Final = frozenset({"async_get_user", "async_get_users"})

_URL = re.compile(
    r"\b(?:https?|wss?|mqtts?|rtsps?|ftps?|tcp|ssl)://([^\s/\"'<>|\\]*)", re.IGNORECASE
)
_HOST = re.compile(
    r"(?:[a-z0-9_*](?:[a-z0-9_-]*[a-z0-9])?\.)+[a-z][a-z0-9-]*[a-z0-9]", re.IGNORECASE
)
_HOLE = re.compile(r"\{[^{}]*\}|%s|%\(\w+\)s|\$\{?\w+\}?")
#: Where code and what is said about it is kept. Only some of it is there for programs.
_FORGE = re.compile(
    r"https?://(?:www\.)?git(?:hub|lab)\.com/(?!\S*(?:/releases/download/|/raw/))\S*", re.IGNORECASE
)
#: Only names of something, or for people to click on.
_NO_ADDRESS: Final = ("w3.org", "schemas.xmlsoap.org", "schemas.upnp.org", "json-schema.org",
                      "purl.org", "example.com", "example.org", "example.invalid", "xmlsoap.org",
                      "home-assistant.io", "python.org", "readthedocs.io", "onvif.org")  # fmt: skip
_FOR_PEOPLE = re.compile(
    r"configuration_url|documentation|issue|learn_more|placeholder|help|readme|description|docs?_|"
    r"homepage|support|attribution|license|title|namespace|xmlns", re.IGNORECASE)  # fmt: skip
_NAMES_A_HOST = re.compile(r"host|url|server|endpoint|domain|base|broker|address|api|gateway",
                           re.IGNORECASE)  # fmt: skip
#: Of a name without a scheme, so that ``url.path`` and ``data.json`` are not taken for hosts.
_TOP: Final = re.compile(
    r"com|net|org|io|dev|app|cloud|ai|co|eu|info|biz|me|tv|cc|xyz|online|site|tech|services|aws|"
    r"page|link|live|world|systems|network|energy|solar|house|homes|tools|shop|store|"
    r"a[rtu]|b[er]|c[ahnz]|d[ek]|e[es]|f[ir]|g[r]|h[kru]|i[elnst]|j[p]|k[r]|l[tv]|mx|n[loz]|"
    r"p[lt]|r[ou]|s[egk]|t[hrw]|u[aks]|vn|za"
)


class Findings:
    """What was found, and where."""

    def __init__(self) -> None:
        self.found: dict[str, dict[str, list[str]]] = {}
        #: Where it has Home Assistant give out files, which are pages if any of them is.
        self.shows: list[str] = []
        #: Of what was compiled, by its name: what can be told of it.
        self.facts: dict[str, str] = {}

    def add(self, kind: str, what: str, where: str) -> None:
        places = self.found.setdefault(kind, {}).setdefault(what, [])
        if where not in places and len(places) < _PLACES:
            places.append(where)

    def note(self, said: str, where: str, why: str) -> None:
        """``said`` is a value of the tables above."""
        kind, _, what = said.partition(":")
        if kind in ("file", "integration"):
            self.add(f"{kind}s", what, where)
        elif kind == "device":
            self.add("devices", what, f"{where} ({why})")
        elif kind in ("uses", "see", "control", "starts", "topics", "actions"):
            self.add(kind, what, where)
        elif kind == "net":
            self.add("network", what, f"{where} ({why})")
        elif kind in ("unclear", "changes", "inside"):
            self.add(kind, what, where)
        else:
            self.add("permissions", said, f"{where} ({why})")


def address(text: str) -> tuple[str, str] | None:
    """What an address in some code says: ``("host", name)`` for a public one, with ``*`` for what
    is filled in later, ``("lan", …)`` or ``("given", "")`` if somebody enters all of it."""
    text = text.rpartition("@")[2]
    if text.startswith("["):
        name = text[1:].partition("]")[0]
    else:
        name = _HOLE.sub("\0", text).partition(":")[0]
    name = name.strip(".").lower()
    if not name or name == "\0":
        return "given", ""
    with contextlib.suppress(ValueError):
        ip = ipaddress.ip_address(name)
        return ("lan", name) if not ip.is_global else ("host", name)
    if name in ("localhost", "supervisor", "homeassistant") or name.endswith(
        (".local", ".lan", ".home", ".internal", ".home.arpa", ".localhost")
    ):
        return "lan", name.replace("\0", "*")
    labels = name.split(".")
    if "\0" in name:
        # Whatever is left of the last hole can be anything.
        last = max(i for i, label in enumerate(labels) if "\0" in label)
        labels = ["*", *labels[last + 1 :]]
        if len(labels) < 3:
            return "given", ""
    name = ".".join(labels)
    if any(name == n or name.endswith("." + n) for n in _NO_ADDRESS):
        return None
    return ("host", name) if _HOST.fullmatch(name) else None


class _Reader(ast.NodeVisitor):
    def __init__(self, findings: Findings, name: str, about: dict[str, Any]) -> None:
        self._findings, self._file = findings, name
        #: Of the integration that this is, if it is one: what it is called, and which others it
        #: says it needs.
        self._own = str(about.get("domain") or "")
        self._others = {
            str(d) for k in ("dependencies", "after_dependencies") for d in about.get(k) or ()
        }
        #: What a name stands for here: a module, or something out of one.
        self._means: dict[str, str] = {}
        self._for_people = 0

    @property
    def own(self) -> str:
        return self._own

    def dotted(self, node: ast.AST) -> str | None:
        """What a name stands for, once all of it has been read."""
        return self._dotted(node)

    def _at(self, node: ast.AST) -> str:
        return f"{self._file}:{getattr(node, 'lineno', 0)}"

    # --- names -------------------------------------------------------------------------

    def _imported(self, module: str, node: ast.AST) -> None:
        parts = module.split(".")
        for size in range(len(parts), 0, -1):
            if (said := _IMPORTS.get(".".join(parts[:size]))) is not None:
                self._findings.note(said, self._at(node), f"imports {module}")
                return
        if parts[0] == "custom_components" and len(parts) > 1:
            self._of_another(parts[1], node)

    def _of_another(self, domain: str | None, node: ast.AST) -> None:
        """What another integration has, and there is no telling what of it."""
        if domain and domain != self._own:
            self._findings.note(f"integration:{domain}", self._at(node), "")

    def _domain(self, node: ast.AST | None) -> str | None:
        """An integration that is named, or by what it calls itself."""
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        name = self._dotted(node) if isinstance(node, (ast.Name, ast.Attribute)) else None
        parts = (name or "").split(".")
        known = parts[:2] == ["homeassistant", "components"] and parts[-1] == "DOMAIN"
        return parts[2] if known else None

    def visit_Subscript(self, node: ast.Subscript) -> None:
        if (self._dotted(node.value) or "").endswith("hass.data"):
            self._kept(node.slice, node)
        self.generic_visit(node)

    def _kept(self, key: ast.AST | None, node: ast.AST) -> None:
        """``hass.data``, where a name can be anything, unless it is known to be another's."""
        domain = self._domain(key)
        known = not isinstance(key, ast.Constant) or domain in self._others
        if known and domain not in BUILDING_BLOCKS:
            self._of_another(domain, node)

    def visit_Import(self, node: ast.Import) -> None:
        for one in node.names:
            self._means[one.asname or one.name.partition(".")[0]] = (
                one.name if one.asname else one.name.partition(".")[0]
            )
            self._imported(one.name, node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.level or not node.module:
            return  # its own
        for one in node.names:
            whole = f"{node.module}.{one.name}"
            self._means[one.asname or one.name] = whole
            if whole in _ATTRIBUTES:
                self._findings.note(_ATTRIBUTES[whole], self._at(node), whole)
            self._imported(whole, node)

    def _dotted(self, node: ast.AST) -> str | None:
        parts: list[str] = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        if not isinstance(node, ast.Name):
            return None
        return ".".join([self._means.get(node.id, node.id), *reversed(parts)])

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if (name := self._dotted(node)) is not None:
            if name in _ATTRIBUTES:
                self._findings.note(_ATTRIBUTES[name], self._at(node), name)
            before, _, last = name.rpartition(".")
            if before.endswith("hass.auth") and last not in _USERS_ONLY:
                self._findings.note("accounts", self._at(node), f"hass.auth.{last}")
        self.generic_visit(node)

    # --- what is done ------------------------------------------------------------------

    def _patched(self, target: ast.AST, node: ast.AST) -> None:
        """Something of Home Assistant's is given another value, not on an object of one's own."""
        if isinstance(target, ast.Attribute):
            owner = target.value
        elif isinstance(target, ast.Subscript) and self._dotted(target.value) == "sys.modules":
            self._findings.note("core", self._at(node), "replaces a module")
            return
        else:
            return
        self._changed(owner, target.attr, node)

    def _changed(self, owner: ast.AST, what: str, node: ast.AST) -> None:
        name = self._dotted(owner) or ""
        if name.startswith("homeassistant."):
            self._findings.note("core", self._at(node), f"changes {name}{what and '.'}{what}")
        elif self._is_elsewhere(owner) and name.partition(".")[0] not in _THEIR_OWN_AFFAIR:
            self._findings.add("changes", name, self._at(node))

    def _is_elsewhere(self, node: ast.AST) -> bool:
        """Whether this is something out of a library, or a library itself."""
        while isinstance(node, ast.Attribute):
            node = node.value
        return isinstance(node, ast.Name) and node.id in self._means

    def visit_Assign(self, node: ast.Assign) -> None:
        for target in node.targets:
            self._patched(target, node)
        names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        self._named_value(names[0] if names else "", node.value)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self._patched(node.target, node)
        name = node.target.id if isinstance(node.target, ast.Name) else ""
        if node.value is not None:
            self._named_value(name, node.value)

    def _named_value(self, name: str, value: ast.AST) -> None:
        """A value, and what it is called: an address without a scheme only counts if it is called
        one, and a link for people not at all."""
        people = bool(name and _FOR_PEOPLE.search(name))
        if not people and name and _NAMES_A_HOST.search(name):
            self._bare_host(value)
        self._for_people += people
        self.visit(value)
        self._for_people -= people

    def _bare_host(self, value: ast.AST) -> None:
        text = value.value if isinstance(value, ast.Constant) else None
        if not isinstance(text, str):
            return
        name = text.partition(":")[0]
        if _HOST.fullmatch(name) and _TOP.fullmatch(name.rpartition(".")[2].lower()):
            self._address(text, value)

    def visit_keyword(self, node: ast.keyword) -> None:
        self._named_value(node.arg or "", node.value)

    def visit_Dict(self, node: ast.Dict) -> None:
        for key, value in zip(node.keys, node.values, strict=True):
            said = key.value if isinstance(key, ast.Constant) else getattr(key, "id", "")
            self._named_value(str(said), value)

    def visit_Call(self, node: ast.Call) -> None:
        name = self._dotted(node.func) or ""
        where = self._at(node)
        first = node.args[0] if node.args else None
        if name in _CALLS:
            self._findings.note(_CALLS[name], where, name)
        if name in _PROGRAMS:
            self._findings.add("programs", self._program(first), where)
        parts = name.split(".")
        if parts[:2] == ["homeassistant", "components"] and len(parts) > 3 and (
            parts[2] not in (*BUILDING_BLOCKS, "mqtt") and parts[-1][:1].islower()
            and ".".join(parts[:3]) not in _IMPORTS
        ):  # fmt: skip
            self._of_another(parts[2], node)
        if name.endswith((".async_entries", ".async_loaded_entries")):
            self._of_another(self._domain(first), node)
        if name.endswith("hass.data.get"):
            self._kept(first, node)
        if name.endswith((".async_register_static_paths", ".register_static_path")):
            self._findings.shows.append(where)
        if name.endswith((".create_server", ".create_datagram_endpoint")):
            self._findings.note("net:other", where, name.rpartition(".")[2])
        if name.endswith(("services.async_call", "services.call")) and first is not None:
            domain = first.value if isinstance(first, ast.Constant) else None
            self._called_action(domain or self._domain(first), node)
        self._asked_about(name, node)
        if name in ("setattr", "builtins.setattr") and first is not None:
            self._changed(first, "", node)
        if name in ("importlib.import_module", "__import__") and not isinstance(
            first, ast.Constant
        ):
            self._findings.add("unclear", "imports what it has put a name together for", where)
        self.generic_visit(node)

    def _called_action(self, domain: str | None, node: ast.Call) -> None:
        """An action, by whose it is. Of one of its own there is nothing to say."""
        where, second = self._at(node), node.args[1] if len(node.args) > 1 else None
        name = second.value if isinstance(second, ast.Constant) else None
        if domain is None:
            self._findings.add("control", "*", where)
        elif domain in _SERVICES:
            self._findings.note(_SERVICES[domain], where, f"uses actions of {domain}")
        elif domain == "mqtt":
            self._findings.note("mqtt", where, "uses actions of mqtt")
        elif domain == "homeassistant":
            if name in ("turn_on", "turn_off", "toggle", None):
                self._findings.add("control", "*", where)
        elif domain in _KINDS_WITH_ACTIONS:
            self._findings.add("control", f"type:{domain}", where)
        elif domain != self._own and isinstance(name, str):
            self._findings.add("actions", f"{domain}.{name}", where)

    def _entities(self, node: ast.AST | None) -> list[str]:
        """Those that are named there, and a star if there may be any others."""
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            return [name for one in node.elts for name in self._entities(one)]
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return [node.value] if _ENTITY.fullmatch(node.value) else []
        if isinstance(node, ast.Attribute) and node.attr in ("entity_id", "_attr_entity_id") and (
            isinstance(node.value, ast.Name) and node.value.id == "self"
        ):  # fmt: skip
            return []  # it is its own
        return ["*"]

    def _asked_about(self, name: str, node: ast.Call) -> None:
        """What it wants to know of the house, and what it starts."""
        where, args = self._at(node), node.args
        first = args[0] if args else None
        said = first.value if isinstance(first, ast.Constant) else None
        if name.endswith((".states.get", ".states.is_state")):
            for one in self._entities(first):
                self._findings.add("see", one, where)
        elif name.endswith((".states.async_all", ".states.all", ".states.async_entity_ids")):
            what = f"type:{said}" if isinstance(said, str) else "*"
            self._findings.add("see", what, where)
        elif name in _SEE:
            at = _SEE[name]
            for one in self._entities(args[at] if at is not None and len(args) > at else None):
                self._findings.add("see", one, where)
        elif name in _ASKS_THE_ASSISTANT:
            self._findings.note("assistant", where, name.rpartition(".")[2])
        elif name.startswith(f"{_CORE}persistent_notification."):
            self._findings.note("notify", where, name.rpartition(".")[2])
        elif name.startswith(f"{_CORE}mqtt.") and name.endswith(("publish", "subscribe")):
            topic = args[1] if len(args) > 1 else None
            if isinstance(topic, ast.Constant) and isinstance(topic.value, str):
                self._findings.add("topics", topic.value, where)
            else:
                self._findings.note("mqtt", where, name.rpartition(".")[2])
        elif name.endswith((".bus.async_listen", ".bus.async_listen_once")):
            if said == "state_changed" or (self._dotted(first) if first else "") == (
                "homeassistant.const.EVENT_STATE_CHANGED"
            ):  # fmt: skip
                self._findings.add("see", "*", where)
        elif name.endswith((".bus.async_fire", ".bus.fire")):
            if isinstance(said, str) and not said.startswith(self._own or "\0"):
                self._findings.add("starts", f"event:{said}", where)
        elif name == f"{_CORE}tag.async_scan_tag":
            self._findings.note("scripts", where, "scans a tag")
        elif name in (f"{_HELPERS}script.Script", f"{_HELPERS}service.async_call_from_config"):
            self._findings.add("control", "*", where)
        elif name.endswith(".config.path") and isinstance(said, str):
            if said.partition("/")[0] == "www":
                self._findings.note("pages", where, "the folder www")
            elif said.partition("/")[0] in _ORDERS:
                self._findings.note("configuration", where, said)
            elif said and all(isinstance(getattr(a, "value", None), str) for a in args):
                path = "/".join(a.value.strip("/") for a in args)
                # What is called like it is kept for it in a folder of its own.
                if not path.startswith((self._own or "\0", ".storage")):
                    self._findings.add("files", path, where)

    @staticmethod
    def _program(first: ast.AST | None) -> str:
        if isinstance(first, (ast.List, ast.Tuple)) and first.elts:
            first = first.elts[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str) and first.value.strip():
            return first.value.split()[0]
        return "?"

    # --- text --------------------------------------------------------------------------

    def _address(self, text: str, node: ast.AST) -> None:
        if (found := address(text)) is None:
            return
        kind, name = found
        if kind == "host":
            self._findings.add("hosts", name, self._at(node))
        elif kind == "lan":
            self._findings.note("net:lan", self._at(node), name)
        else:
            self._findings.add("network", "given", self._at(node))

    def _text(self, text: str, node: ast.AST) -> None:
        for stored in _STORED.findall(text):
            name = stored.strip(".")
            self._findings.note(f"file:.storage/{name}" if name else "secrets", self._at(node),
                                ".storage/")  # fmt: skip
        for part, said in _PATHS:
            if part in text:
                self._findings.note(said, self._at(node), part)
        # In a sentence, it is for whoever reads that.
        if not self._for_people and not re.search(r"\S\s+\S", text.strip()):
            for found in _URL.finditer(_FORGE.sub("", text)):
                self._address(found[1], node)

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str):
            self._text(node.value, node)

    def visit_JoinedStr(self, node: ast.JoinedStr) -> None:
        self._text(
            "".join(str(v.value) if isinstance(v, ast.Constant) else "{}" for v in node.values),
            node,
        )
        for value in node.values:
            if isinstance(value, ast.FormattedValue):
                self.visit(value.value)

    def visit_Expr(self, node: ast.Expr) -> None:
        if not isinstance(node.value, ast.Constant):  # what explains something does nothing
            self.generic_visit(node)


_NOT_RUN: Final = frozenset({"tests", "test", "testing", "docs", "doc", "examples", ".git"})
_A_TEST = re.compile(r"tests?\.py|test_\w+\.py|\w+_test\.py|conftest\.py|noxfile\.py|setup\.py")


#: Names in some Python that could be those of files: what it imports, and a dotted name in a text.
_NAMED = re.compile(
    r"^[ \t]*(?:from[ \t]+([\w.]+)[ \t]+import[ \t]+(\([^)]*\)|[^\n#]*)|import[ \t]+([^\n#]+))"
    r"|[\"']([\w.]*\.[\w.]+)[\"']",
    re.MULTILINE,
)


def _all_files(folder: Path) -> Iterator[Path]:
    return (p for p in sorted(folder.rglob("*")) if p.is_file() and not p.is_symlink())


def _files(folder: Path, *, builds: bool = False) -> list[Path]:
    """``builds``: what makes a package out of its source runs as well.

    Tests and the like come along with many, and nobody runs them there. Unless something else
    imports them, for a folder with that name can have anything in it."""
    found, others = [], {}
    for path in _all_files(folder):
        inside = path.relative_to(folder).parts
        if part := next((p for p in inside[:-1] if p in _NOT_RUN), None):
            others[path] = part
        elif _A_TEST.fullmatch(path.name) and not (builds and path.name == "setup.py"):
            others[path] = path.stem
        else:
            found.append(path)
    look = list(found)
    while look and others:
        named = _named(look)
        look = [path for path, part in others.items() if part in named and part != ".git"]
        for path in look:
            del others[path]
        found += look
    return sorted(found)


def _named(files: list[Path]) -> set[str]:
    named: set[str] = set()
    for path in files:
        if path.suffix == ".py" and path.stat().st_size <= _BIGGEST:
            for groups in _NAMED.findall(path.read_text("utf-8", "replace")):
                named.update(re.findall(r"\w+", " ".join(groups)))
    return named


def _look_at_compiled(folder: Path, findings: Findings) -> set[Path]:
    """All of it, wherever it is and whatever it is called. Answers with which files that are."""
    compiled = _part("compiled")
    return {
        path for path in _all_files(folder)
        if compiled.look(path, path.relative_to(folder).as_posix(), findings.add, findings.facts)
    }  # fmt: skip


def read_sources(folder: Path, findings: Findings) -> None:
    """What compiled code was made of, or is said to be."""
    compiled = _part("compiled")
    for path in _files(folder):
        if path.suffix in compiled.SOURCES and path.stat().st_size <= _BIGGEST:
            name = path.relative_to(folder).as_posix()
            findings.facts[name] = ""
            compiled.read_source(path.read_text("utf-8", "replace"), name, findings.add)


def _about(folder: Path) -> dict[str, Any]:
    try:
        found = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return {}
    return found if isinstance(found, dict) else {}


#: What people read, and so what somebody may have written for others than people.
_TEXTS: Final = frozenset(
    {".htm", ".html", ".js", ".json", ".md", ".mjs", ".py", ".txt", ".yaml", ".yml"}
)


def _read_text(path: Path, name: str, findings: Findings) -> None:
    if path.suffix in _TEXTS and path.stat().st_size <= _BIGGEST:
        _part("suspicions").read_text(path.read_text("utf-8", "replace"), name, findings.add)


def read_code(
    text: bytes, name: str, findings: Findings, about: dict[str, Any], names: Any = None
) -> None:  # fmt: skip
    """One file of Python."""
    try:
        tree = ast.parse(text)
        reader = _Reader(findings, name, about)
        reader.visit(tree)
        more = _part("suspicions").Python(name, reader.own, reader.dotted, findings.add)
        more.visit(tree)
        more.finish()
        if names is not None:
            names.read(tree, reader.dotted, name)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as err:
        findings.add("unclear", f"could not be read ({type(err).__name__})", name)


def read_python(folder: Path, findings: Findings, *, builds: bool = False) -> None:
    about, pages = _about(folder), []
    names = _part("scan_names").Names() if about.get("domain") else None
    if _look_at_compiled(folder, findings):
        findings.add("unclear", "comes with compiled code", sorted(findings.facts or [""])[0])
    for path in _files(folder, builds=builds):
        name = path.relative_to(folder).as_posix()
        _part("suspicions").read_name(name, findings.add)
        _read_text(path, name, findings)
        if path.suffix in (".js", ".mjs", ".html", ".htm"):
            pages.append(path)
        if path.suffix == ".py":
            if path.stat().st_size > _BIGGEST:
                findings.add("unclear", "is too large to be read", name)
            else:
                read_code(path.read_bytes(), name, findings, about, names)
    if names is not None:
        names.finish(functools.partial(_not_of_another, findings))
    if pages:
        for where in findings.shows:
            findings.note("pages", where, "gives out pages or scripts")
    for path in pages:
        _part("scan_js").read(
            path.read_text("utf-8", "replace"), path.relative_to(folder).as_posix(), findings.add,
            is_page=path.suffix.startswith(".htm"),
        )  # fmt: skip


def _not_of_another(findings: Findings, kind: str, what: str, where: str) -> None:
    """The functions of an integration that others are not built upon come with its permission."""
    parts = what.partition(":")[0].split(".")
    if parts[:2] != ["homeassistant", "components"] or (
        parts[2] in (*BUILDING_BLOCKS, "mqtt") and ".".join(parts[:3]) not in _INSTEAD
    ):
        findings.add(kind, what, where)


@functools.cache
def _part(name: str) -> Any:
    """One of the parts next to this one, by its place: nothing else is to be had from there."""
    import importlib.util

    path = Path(__file__).with_name(f"{name}.py")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_javascript(folder: Path, findings: Findings) -> None:
    script = _part("scan_js")
    _look_at_compiled(folder, findings)
    for path in _files(folder):
        _read_text(path, path.relative_to(folder).as_posix(), findings)
        if path.suffix not in (".js", ".mjs", ".html", ".htm"):
            continue
        name = path.relative_to(folder).as_posix()
        if path.stat().st_size > _BIGGEST:
            findings.add("unclear", "is too large to be read", name)
            continue
        text = path.read_text("utf-8", "replace")
        script.read(text, name, findings.add, is_page=path.suffix.startswith(".htm"))
        for number, line in enumerate(text.splitlines(), 1):
            for found in _URL.finditer(_FORGE.sub("", line)):
                if (said := address(found[1])) is not None and said[0] == "host":
                    findings.add("hosts", said[1], f"{name}:{number}")


def main() -> None:
    folder, category = Path(sys.argv[1]), sys.argv[2]
    with contextlib.suppress(ImportError):
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))
        resource.setrlimit(resource.RLIMIT_CPU, (60, 60))
    findings = Findings()
    if category == "plugin":
        read_javascript(folder, findings)
    elif category == "native":
        read_sources(folder, findings)
    else:
        read_python(folder, findings, builds=category == "source")
    result: dict[str, Any] = {**findings.found, "facts": findings.facts}
    json.dump(result, sys.stdout)


if __name__ == "__main__":
    main()
