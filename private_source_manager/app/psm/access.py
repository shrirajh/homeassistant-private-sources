"""What an integration may do in its process, as the user has it.

``{"permissions": […], "devices": […], "network": {…}, "shares": {…}, "refused": […]}``. The helper
holds it to that (see companion/psm_reloader/isolation/access.py). ``shares`` is some of what is
kept from everybody otherwise: a file, a secret by its name, what one other integration has, one
action, or one function of Home Assistant's that is not on the reviewed list.
``refused`` is what somebody has said no to, so that nobody is asked again. ``seen`` is what it was
known to want when nobody was there to be asked: no reason to hold an update back, and to be shown
once it is refused."""

from __future__ import annotations

import copy
import ipaddress
import json
import posixpath
import re
from collections.abc import Iterable
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any, Final

#: A name, with a star for any number of labels before it.
_PATTERN = re.compile(
    r"(?:\*\.)?(?:[a-z0-9_](?:[a-z0-9_-]*[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
)

#: What each of these opens. The riskiest first, which is the order in which they are shown.
PERMISSIONS: Final = {
    "configuration": "Changing Home Assistant's configuration, and with it anything that Home "
                     "Assistant can do",
    "commands": "Actions that run commands (shell_command, python_script), and with them anything "
                "that Home Assistant can do",
    "supervisor": "The Supervisor: add-ons, backups, the system itself",
    "accounts": "Users, their sign-ins, and the Home Assistant Cloud account",
    "pages": "Pages and cards of its own, which can do all that you can while you look at them",
    "core": "Changing how Home Assistant itself works while it runs",
    "secrets": "Everybody's credentials: secrets.yaml, .storage, private keys, the database",
    "scripts": "Starting all scripts, scenes and automations",
    "assistant": "Using the assistant, voice pipelines and AI, and offering tools to them",
    "mqtt": "Sending and reading all MQTT messages",
    "notify": "Sending notifications",
    "dbus": "D-Bus, and with it services of the system underneath",
    "bluetooth_adapter": "The Bluetooth adapter directly, past Home Assistant",
    "raw_network": "Raw network packets, its own and those of others",
    "unheld": "Running although the system cannot hold it to its permissions",
}  # fmt: skip
DEVICES: Final = {
    "serial": "Serial ports", "cameras": "Cameras on this machine", "gpu": "The graphics chip",
    "audio": "Sound devices", "pins": "GPIO, I2C and SPI", "usb": "Any USB device",
}  # fmt: skip

#: Kinds of entities that "all" does not mean unless they are named. The same as the helper has.
SENSITIVE: Final = {
    "locks": "Locks and alarms", "doors": "Garage and other doors", "cameras": "Camera pictures",
    "people": "People and where they are", "notes": "Calendars and to-do lists",
}  # fmt: skip
_SIDES: Final = ("ha", "ext")
_RULES: Final = {
    "entity": re.compile(r"[a-z0-9_]+\.[a-z0-9_]+"), "area": re.compile(r"[a-z0-9_]+"),
    "label": re.compile(r"[a-z0-9_]+"), "type": re.compile(r"[a-z0-9_]+(?::[a-z0-9_]+)?"),
    "integration": re.compile(r"[a-z0-9_]+"),
}  # fmt: skip

#: Where files are that are the user's. The same as the helper has.
_FOLDERS: Final = ("/media", "/share", "/ssl", "/addon_configs", "/backup")
_INTEGRATION = re.compile(r"[a-z0-9_]+")
#: What of ``native`` is in none of its packages. The same words as the helper has.
ITSELF, IN_MEMORY = "its own files", "in memory"
#: The shares that are lists of names, with what a name in there has to look like.
_NAMES: Final = {
    "secrets": re.compile(r"[^\s:#][^\n:#]*"),
    "storage": re.compile(r"(?!psm_)[\w][\w.@ -]*(?:/[\w][\w.@ -]*)*"),
    "integrations": _INTEGRATION,
    "calls": re.compile(r"homeassistant(?:\.[a-z0-9_]+)+:[A-Za-z]\w*(?:\.[A-Za-z]\w*)?"),
    "actions": re.compile(r"[a-z0-9_]+\.[a-z0-9_]+"),
    "starts": re.compile(r"(?:script|scene|automation)\.[a-z0-9_]+|(?:event|tag):\S[^\n]{0,250}"),
    "hears": re.compile(r"\S[^\n]{0,250}"),
    "topics": re.compile(r"[^\s\0][^\n\0]{0,250}"),
    "native": re.compile(rf"{ITSELF}|{IN_MEMORY}|[a-z0-9]+(?:-[a-z0-9]+)*"),
    "loads": re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+"),
}
#: What one of them is called where a single one is asked for.
_ONE: Final = {"secret": "secrets", "storage": "storage", "integration": "integrations",
               "call": "calls", "action": "actions", "start": "starts", "hear": "hears",
               "topic": "topics", "native": "native", "load": "loads"}  # fmt: skip
#: Endings of files that nobody runs or takes orders from.
_NO_ORDERS: Final = frozenset(
    {".bin", ".bmp", ".csv", ".db", ".flac", ".gif", ".gz", ".ico", ".jpeg", ".jpg", ".log", ".mkv",
     ".mp3", ".mp4", ".ogg", ".pdf", ".pem", ".png", ".sqlite", ".tsv", ".txt", ".wav", ".webp",
     ".zip"}
)  # fmt: skip


def takes_orders(path: str) -> bool:
    """Whether Home Assistant or an add-on does what is in there, as far as its name tells. Whoever
    may change it can do anything that they can."""
    if path.startswith(("/media", "/share")):
        return False
    return posixpath.splitext(path)[1].lower() not in _NO_ORDERS


def _path(text: str) -> str:
    """Of a file or a folder, as it is written down: from the configuration folder, or whole."""
    path = posixpath.normpath(posixpath.join("/config", text.strip()))
    if path in _FOLDERS or path.startswith(tuple(f"{f}/" for f in _FOLDERS)):
        return path
    inside = posixpath.relpath(path, "/config")
    if not path.startswith("/config/") or inside.startswith(("psm_", "custom_components")):
        raise ValueError(
            f"{text or 'This'} is not something to share: a file or folder of the configuration, "
            f"or of {', '.join(_FOLDERS)}"
        )
    return inside


def _shares(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("shares must be an object")
    files: dict[str, bool] = {}
    for one in value.get("files") or []:
        if not isinstance(one, dict) or not isinstance(one.get("path"), str):
            raise ValueError("files must be a list of objects with a path")
        path = _path(one["path"])
        files[path] = files.get(path, False) or bool(one.get("write"))
    found: dict[str, Any] = {"files": [{"path": p, "write": w} for p, w in files.items()]}
    for kind, looks in _NAMES.items():
        names = value.get(kind) or []
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
            raise ValueError(f"{kind} must be a list of names")
        names = list(dict.fromkeys(n.strip() for n in names if n.strip()))
        if wrong := next((n for n in names if not looks.fullmatch(n)), None):
            raise ValueError(f"{wrong} cannot be a name for {kind}")
        found[kind] = names
    return found


def _scope(value: Any, what: str) -> dict[str, Any]:
    """Which entities. See companion/psm_reloader/isolation/sight.py for what it means."""
    if not isinstance(value, dict):
        raise ValueError(f"{what} must be an object")
    found: dict[str, Any] = {}
    for side in _SIDES:
        found[side] = value.get(side) or "none"
        if found[side] not in ("all", "list", "none"):
            raise ValueError(f"{what}: {side} must be all, list or none")
    rules = value.get("rules") or []
    if not isinstance(rules, list):
        raise ValueError(f"{what}: rules must be a list")
    found["rules"] = []
    for rule in rules:
        if not (isinstance(rule, (list, tuple)) and len(rule) == 3
                and all(isinstance(part, str) for part in rule)):  # fmt: skip
            raise ValueError(f"{what}: a rule is three texts, as in allow, area, kitchen")
        how, by, name = rule
        if how not in ("allow", "deny") or by not in _RULES or not _RULES[by].fullmatch(name):
            raise ValueError(f"{what}: {' '.join(rule)} is no rule")
        if [how, by, name] not in found["rules"]:
            found["rules"].append([how, by, name])
    kinds = value.get("sens") or []
    if not isinstance(kinds, list) or not all(k in SENSITIVE for k in kinds):
        raise ValueError(f"{what}: sens must be some of {', '.join(SENSITIVE)}")
    found["sens"] = [k for k in SENSITIVE if k in kinds]
    return found


def check_access(value: Any) -> dict[str, Any] | None:
    """As somebody has sent it. Raises ValueError with what is wrong with it."""
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("access must be an object")

    def some(kind: str, known: Any) -> list[str]:
        names = value.get(kind) or []
        if not isinstance(names, list) or not all(n in known for n in names):
            raise ValueError(f"{kind} must be some of {', '.join(known)}")
        return [n for n in known if n in names]

    network = value.get("network") or {}
    if not isinstance(network, dict):
        raise ValueError("network must be an object")
    reach = {}
    for side in ("internet", "lan"):
        reach[side] = network.get(side) or "none"
        if reach[side] not in ("all", "listed", "none"):
            raise ValueError(f"{side} must be all, listed or none")
    hosts = network.get("hosts") or []
    if not isinstance(hosts, list) or not all(isinstance(h, str) for h in hosts):
        raise ValueError("hosts must be a list of names and addresses")
    hosts = list(dict.fromkeys(h.strip().lower() for h in hosts if h.strip()))
    for host in hosts:
        try:
            ipaddress.ip_network(host, strict=False)
        except ValueError:
            if not _PATTERN.fullmatch(host):
                raise ValueError(
                    f"{host} is no host name (as in api.example.com or *.example.com) and no "
                    "range of addresses (as in 192.168.1.0/24)"
                ) from None
    return {
        "permissions": some("permissions", PERMISSIONS), "devices": some("devices", DEVICES),
        "network": {**reach, "hosts": hosts}, "shares": _shares(value.get("shares") or {}),
        "see": _scope(value.get("see") or {}, "see"),
        "control": _scope(value.get("control") or {}, "control"),
    }  # fmt: skip


def allows_host(allowed: list[str], host: str) -> bool:
    return any(fnmatchcase(host, pattern) or pattern == f"*.{host}" for pattern in allowed)


def given(access: dict[str, Any]) -> set[str]:
    """All of what it has, each by the name that ``refused`` would have it under."""
    shares = access.get("shares") or {}
    files = shares.get("files") or ()
    network = access.get("network") or {}
    found = {
        *(access.get("permissions") or ()), *(access.get("devices") or ()),
        *(network.get("hosts") or ()),
        *(side for side in ("internet", "lan") if network.get(side) == "all"),
        *(f"file:{f['path']}" for f in files),
        *(f"change:{f['path']}" for f in files if f.get("write")),
        *(f"{one}:{name}" for one, kind in _ONE.items() for name in shares.get(kind) or ()),
    }  # fmt: skip
    for does in ("see", "control"):
        scope = access.get(does) or {}
        found |= {f"{does}:{name}" if by == "entity" else f"{does}:{by}:{name}"
                  for how, by, name in scope.get("rules") or () if how == "allow"}  # fmt: skip
        if any(scope.get(side) == "all" for side in _SIDES):
            found.add(f"{does}:*")
    return found


# --- one at a time, as it turns out what it wants ---------------------------------------------


def name_of(by: dict[str, Any], what: str) -> str:
    """How ``refused`` has it. ``by`` is what would allow it, and empty if nothing does."""
    for kind, value in by.items():
        if kind in ("permission", "device", "host", "network"):
            return str(value)
        if kind == "file":
            return f"{'change' if by.get('write') else 'file'}:{value}"
        if kind in _ONE or kind in ("see", "control"):
            return f"{kind}:{value}"
    return what


def _is_near(host: str) -> bool:
    try:
        return not ipaddress.ip_address(host).is_global
    except ValueError:
        return False


#: Those that have been looked at, and are for somebody to decide on.
_KNOWN_CALLS: Final = {
    f"homeassistant.components.{one}.entity:Base{one.title()}Entity.raw_config":
        f"How your {one}s are written, with what they use of secrets.yaml filled in"
    for one in ("script", "automation")
}  # fmt: skip


def opens(by: dict[str, Any]) -> str | None:
    """What allowing it means, for somebody to decide on. None if nothing allows it."""
    if name := by.get("permission"):
        return PERMISSIONS.get(name)
    if name := by.get("device"):
        return DEVICES.get(name)
    for kind, does in (("see", "Seeing"), ("control", "Controlling")):
        if name := by.get(kind):
            group, sign, rest = name.partition(":")
            if sign:
                return f"{does} entities of the {'kind' if group == 'type' else group} {rest}"
            return f"{does} {'all entities' if name == '*' else name}"
    if name := by.get("network"):
        return {"internet": "The whole internet", "lan": "Your whole home network"}.get(name)
    if name := by.get("start"):
        kind, _, rest = name.partition(":")
        what = {"event": f"automations that wait for the event {rest}",
                "tag": f"what the tag {rest} starts"}.get(kind, name)  # fmt: skip
        return f"Starting {what}"
    if name := by.get("hear"):
        return f"Hearing the event {name}"
    if name := by.get("topic"):
        return f"Sending and reading MQTT messages at {name}"
    if name := by.get("integration"):
        return f"The settings of {name} and what it keeps, its passwords included"
    if name := by.get("action"):
        return f"The action {name}, which Home Assistant does with its own rights"
    if name := by.get("call"):
        return _KNOWN_CALLS.get(name) or (
            f"{name.partition(':')[2]} of Home Assistant, which nobody has reviewed yet. What it "
            "gives or does is limited by nothing else here"
        )
    if by.get("native") == IN_MEMORY:
        return "Putting machine code together in memory and running it, which nobody can read"
    if name := by.get("native"):
        return f"Running the compiled code of {name}, which nobody can read"
    if name := by.get("load"):
        return f"Calling {name} because stored data says so"
    if name := by.get("storage"):
        return f"What is stored as {name}, to read and to change"
    if by.get("secret"):
        return "Some of secrets.yaml, by name"
    if name := by.get("file"):
        if by.get("write") and takes_orders(name):
            return f"Changing {name}, and with it possibly anything that Home Assistant can do"
        return f"{'Changing' if by.get('write') else 'Reading'} {name}"
    if host := by.get("host"):
        return f"Connections to {host}"
    return None


#: What reaches past Home Assistant into the machine, and what only its code can say it needs.
_OF_THE_MACHINE: Final = frozenset({"bluetooth_adapter", "dbus", "raw_network"})


def whole(
    more: Iterable[dict[str, Any]] = (), besides: dict[str, Any] | None = None
) -> dict[str, Any]:
    """For an extension of somebody's own: whatever Home Assistant can do. ``more`` is what else its
    code points to, such as a serial port, and ``besides`` has what it was allowed one by one."""
    every = {"ha": "all", "ext": "all", "rules": [], "sens": list(SENSITIVE)}
    access = check_access({
        "permissions": [p for p in PERMISSIONS if p not in _OF_THE_MACHINE],
        "network": {"internet": "all", "lan": "all"}, "see": every, "control": every,
        "shares": {"files": [{"path": path, "write": True} for path in _FOLDERS]},
    })  # fmt: skip
    has = given(access)
    for by in more:
        if name_of(by, "") not in has and by.get("secret") != "*":
            access = allow(access, by)
    for name, some in ((besides or {}).get("shares") or {}).items():
        there = access["shares"].setdefault(name, [])
        there += [one for one in some if one not in there]
    for name in ("permissions", "devices"):
        some = (besides or {}).get(name) or ()
        access[name] = list(dict.fromkeys((*access.get(name, ()), *some)))
    return access


def allow(access: dict[str, Any], by: dict[str, Any]) -> dict[str, Any]:
    """The same access with this one thing more. Raises ValueError if there is no such thing."""
    if opens(by) is None:
        raise ValueError("nothing allows that")
    changed = copy.deepcopy(access)
    shares = changed.setdefault("shares", {})
    if name := by.get("permission"):
        changed.setdefault("permissions", []).append(name)
    elif name := by.get("device"):
        changed.setdefault("devices", []).append(name)
    elif host := by.get("host"):
        network = changed.setdefault("network", {})
        network["hosts"] = [*(network.get("hosts") or ()), host]
        # A list only counts for a side that goes by the list.
        side = "lan" if _is_near(host) else "internet"
        if (network.get(side) or "none") == "none":
            network[side] = "listed"
    elif side := by.get("network"):
        changed.setdefault("network", {})[side] = "all"
    elif (does := next((k for k in ("see", "control") if by.get(k)), None)) is not None:
        scope = changed.setdefault(does, {})
        if by[does] == "*":
            scope |= dict.fromkeys(_SIDES, "all")
        else:
            group, sign, name = str(by[does]).partition(":")
            rule = [group, name] if sign else ["entity", by[does]]
            kept = [r for r in scope.get("rules") or () if list(r)[1:] != rule]
            scope["rules"] = [*kept, ["allow", *rule]]
            # A group only counts for a side that goes by the list, as with hosts above.
            if sign and all((scope.get(side) or "none") == "none" for side in _SIDES):
                scope["ha"] = "list"
    elif path := by.get("file"):
        # One entry for both: allowed to change it includes reading it.
        shares["files"] = [*(shares.get("files") or ()),
                           {"path": path, "write": bool(by.get("write"))}]  # fmt: skip
    else:
        kind, name = next((k, by[k]) for k in _ONE if by.get(k))
        shares[_ONE[kind]] = [*(shares.get(_ONE[kind]) or ()), name]
    refused = [n for n in access.get("refused") or () if n != name_of(by, "")]
    return {**(check_access(changed) or {}), "refused": refused}


def _can_be_allowed(by: dict[str, Any]) -> bool:
    """Names come from the integration's process as well, and are shown to somebody who is to
    decide. So what is offered is what would be allowed, letter for letter."""
    if not all(
        isinstance(v, bool) or (isinstance(v, str) and v.isprintable()) for v in by.values()
    ):
        return False
    if by.get("secret") == "*":
        return True
    try:
        return name_of(by, "") in given(allow({}, by))
    except (ValueError, TypeError):
        return False


def _together(topics: list[str]) -> dict[str, str]:
    """Those of a device or a program begin the same, and one question is enough for all of them."""
    first = [t.partition("/")[0] for t in dict.fromkeys(topics) if "/" in t]
    return {name: f"{name}/#" for name in first if first.count(name) >= 3 and name not in "+#"}


def asked(access: dict[str, Any], process: dict[str, Any]) -> list[dict[str, Any]]:
    """What it wanted and was not given, by what would allow it, the latest first. ``settled`` is
    what somebody has said no to."""
    away = process.get("turned_away") or {}
    every = [
        *(process.get("refused") or ()),
        *({"what": name, "allowed_by": {"host": name}, "times": times}
          for name, times in (away.get("names") or {}).items()),
        *({"what": address, "allowed_by": {"host": address}, "times": 1}
          for address in away.get("addresses") or ()),
    ]  # fmt: skip
    refused = set(access.get("refused") or ())
    many = _together([str(one["allowed_by"]["topic"]) for one in every
                      if one["allowed_by"].get("topic")])  # fmt: skip
    found: dict[str, dict[str, Any]] = {}
    for one in every:
        by = one["allowed_by"] if _can_be_allowed(one["allowed_by"]) else {}
        if (all_of := many.get(str(by.get("topic")).partition("/")[0])) and by.get("topic"):
            by = {"topic": all_of}
        name = name_of(by, one["what"])
        entry = found.setdefault(name, {
            "name": name, "allowed_by": by, "opens": opens(by), "wanted": [], "times": 0,
            # Somebody who has said no to all entities is not asked about each of them.
            "settled": name in refused or (
                name.startswith(("see:", "control:")) and f"{name.partition(':')[0]}:*" in refused),
        })  # fmt: skip
        entry["times"] += one["times"]
        if one["what"] not in entry["wanted"]:
            entry["wanted"].append(one["what"])
    return sorted(found.values(), key=lambda e: (e["settled"], not e["allowed_by"]))


def names_to_share(config: Path) -> dict[str, list[str]]:
    """What there is to choose from. Names only: what is in there is nobody's business here."""
    import yaml

    try:
        kept = yaml.safe_load((config / "secrets.yaml").read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError):
        kept = None
    stored, entries = config / ".storage", []
    if stored.is_dir():
        entries = sorted(p.name for p in stored.iterdir() if p.is_file())
    try:
        text = (stored / "core.config_entries").read_text(encoding="utf-8")
        domains = {e["domain"] for e in json.loads(text)["data"]["entries"]}
    except (OSError, ValueError, KeyError, TypeError):
        domains = set()
    return {
        "secrets": sorted(map(str, kept)) if isinstance(kept, dict) else [],
        "storage": entries, "integrations": sorted(domains),
    }  # fmt: skip
