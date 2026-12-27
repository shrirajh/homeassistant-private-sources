"""What an extension may do, as the user has it, in terms of what keeps it from the rest.

``access`` is what the add-on writes down: ``{"permissions": [...], "devices": [...]}``. What is not
said there is as for an ordinary extension: it uses Home Assistant as extensions do, and stays away
from credentials, from the Supervisor, and from the machine underneath."""

from __future__ import annotations

import contextlib
import fnmatch
import json
import os
import posixpath
import re
from pathlib import Path
from typing import Any, Final

from . import confine

#: By the names the add-on knows them by.
DEVICES: Final = {
    "serial": ("tty[A-Z]*", "serial"),
    "cameras": ("video*", "media*"),
    "gpu": ("dri",),
    "audio": ("snd",),
    "pins": ("gpiochip*", "i2c-*", "spidev*"),
    "usb": ("bus/usb", "hidraw*", "usb"),
}
#: Of the user's, besides the configuration.
_FOLDERS: Final = ("/media", "/share", "/ssl", "/addon_configs", "/backup")
#: What Home Assistant and add-ons look for in the folder that everybody shares, without what comes
#: after a dot. An integration may be called like one of these, and is not its owner for that.
_OF_EVERYBODY: Final = frozenset(
    {"", "appdaemon", "automations", "backups", "blueprints", "configuration", "custom_components",
     "custom_sentences", "custom_templates", "customize", "dashboards", "deps", "esphome", "groups",
     "image", "ip_bans", "known_devices", "lovelace", "media", "node-red", "nodered", "packages",
     "python_scripts", "scenes", "scripts", "secrets", "templates", "themes", "tts", "ui-lovelace",
     "www", "zigbee", "zigbee2mqtt"}
)  # fmt: skip
_ORDINARY_DEVICES: Final = ("serial", "cameras", "gpu", "audio", "pins")


def _has(access: dict[str, Any], permission: str) -> bool:
    return permission in access.get("permissions", ())


def remote(access: dict[str, Any]) -> tuple[str, ...]:
    """Modules whose functions run in Home Assistant, though its own would do for most: for one
    that looks into Home Assistant's TLS context, rather than having one."""
    return ("homeassistant.util.ssl",) if _has(access, "core") else ()


def environment(access: dict[str, Any]) -> dict[str, str]:
    if not _has(access, "supervisor"):
        return {}
    return {k: os.environ[k] for k in ("SUPERVISOR_TOKEN", "HASSIO_TOKEN") if k in os.environ}


def limits(access: dict[str, Any], config: str, domain: str, own: str) -> dict[str, Any]:
    """By the system. Looks at files, so not on the loop."""
    found = confine.usual(config, domain, own)
    groups = access.get("devices", _ORDINARY_DEVICES)
    found["devices"] = [p for group in groups for p in DEVICES.get(group, ())]
    secrets, shown = found.pop("secrets"), _shared(access, config)
    folders = [f for f in _FOLDERS if not (_has(access, "secrets") and f in ("/ssl", "/backup"))]
    found["hidden"] += folders
    if names := (access.get("shares") or {}).get("secrets"):
        found["picked"] = {f"{config}/secrets.yaml": list(names)}
        found["hidden"].append(f"{config}/secrets.yaml")
    if not _has(access, "secrets"):
        # Its own may be called like that, but what is in a folder that it is shown may not be.
        found["hidden" if _has(access, "configuration") else "within"] += secrets
    if _has(access, "configuration"):
        if not _has(access, "pages"):
            found["readonly"].append(f"{config}/www")
    else:
        found["folder"] = [config, str(own_folder(config, domain))]
        # Its process runs our code as well, and not all of that has been imported by then.
        shown.append([f"{config}/custom_components/psm_reloader", False])
        if _has(access, "pages"):
            os.makedirs(f"{config}/www", exist_ok=True)
            shown.append([f"{config}/www", True])
        if _has(access, "secrets"):
            shown += [[p, False] for p in confine.each(secrets) if p.startswith(f"{config}/")]
        shown += [[path, write] for path, write in _by_hand(Path(config), domain)
                  if path not in {p for p, _ in shown}]  # fmt: skip
    found["shown"] = shown
    found["unheld"] = _has(access, "unheld")
    found["loads"] = list((access.get("shares") or {}).get("loads") or ())
    if _has(access, "dbus") or _has(access, "bluetooth_adapter"):
        found["hidden"].remove("/run/dbus")
    if _has(access, "raw_network") or _has(access, "bluetooth_adapter"):
        found["keep"].append("net_raw")
    if _has(access, "bluetooth_adapter"):
        found["keep"].append("net_admin")
    return found


def compiled(access: dict[str, Any], found: dict[str, list[str]]) -> dict[str, Any]:
    """Further limits, by what it has that nobody can read: ``found`` has the files, by whose they
    are. The system runs those that somebody has allowed. ``unread`` are the others, for its process
    to say so when it tries one."""
    allowed = set((access.get("shares") or {}).get("native") or ())
    others = {path: whose for whose, paths in found.items() if whose not in allowed
              for path in paths}  # fmt: skip
    runs = [path for whose, paths in found.items() if whose in allowed for path in paths]
    return {
        "runs": runs,
        # What is allowed could do that in ways of its own, and some of it has to.
        "in_memory": bool(runs) or "in memory" in allowed,
        "unread": others,
        # Python runs these itself, and asks nobody. So they are not there.
        "gone": [path for path in others if path.endswith((".pyc", ".pyo"))],
    }


def _shared(access: dict[str, Any], config: str) -> list[list]:
    """What the user has it see, and whether to change as well. ``www`` is where the browser finds
    pages and scripts, so to change something there it takes the permission for those too."""
    found = []
    for one in (access.get("shares") or {}).get("files") or ():
        path = posixpath.normpath(posixpath.join(config, one["path"]))
        write = bool(one.get("write"))
        if path.startswith(f"{config}/www") and not _has(access, "pages"):
            write = False
        if _may_be_shown(path, config):
            if write and path.startswith(_FOLDERS) and not posixpath.splitext(path)[1]:
                with contextlib.suppress(OSError):  # one that it asked to have made
                    os.makedirs(path, exist_ok=True)
            found.append([path, write])
    return found


def _may_be_shown(path: str, config: str) -> bool:
    """Files that are the user's. Not what everybody's limits are made of, nor the machine's own."""
    return path.startswith(tuple(f"{f}/" for f in (config, *_FOLDERS))) and (
        not path.startswith((f"{config}/psm_", f"{config}/custom_components"))
    ) or path in _FOLDERS  # fmt: skip


def secrets(access: dict[str, Any], config: Path) -> dict[str, Any]:
    """Those that it may know, for one that is where the file with all of them is not."""
    import yaml

    names = (access.get("shares") or {}).get("secrets") or ()
    if not names and not _has(access, "secrets"):
        return {}
    try:
        kept = yaml.safe_load((config / "secrets.yaml").read_text("utf-8")) or {}
    except (OSError, ValueError, yaml.YAMLError):
        return {}
    return kept if _has(access, "secrets") else {n: kept[n] for n in names if n in kept}


def may_be_made(path: str, config: str) -> bool:
    """Whether somebody could have been about to make this. A device is there or it is not."""
    if path.startswith("/dev/"):
        return False
    if path.startswith(f"{config}/"):
        return is_of_everybody(posixpath.relpath(path, config)) or (
            os.path.isdir(posixpath.dirname(path)))  # fmt: skip
    return path.startswith(_FOLDERS) or os.path.isdir(posixpath.dirname(path))


def allows(path: str, write: bool, config: str) -> tuple[str, dict[str, Any]]:
    """What somebody wanted who was about to open this, and which permission there is for it. The
    path is what an extension says, and is read by whoever is to decide. Looks at files."""
    if not path.isprintable() or len(path) > 300:
        return repr(path[:300]), {}
    path = posixpath.normpath(path)
    if path.startswith("/dev/"):
        name = path.removeprefix("/dev/")
        for group, patterns in DEVICES.items():
            if any(fnmatch.fnmatchcase(name, p) or name.startswith(p + "/") for p in patterns):
                return path, {"device": group}
        return path, {}
    inside = posixpath.relpath(path, config) if path.startswith(config + "/") else None
    what = f"{'writing to ' if write else ''}{inside or path}"
    if path.startswith("/run/dbus"):
        return what, {"permission": "dbus"}
    if inside is not None and inside.startswith("secrets.yaml") and not write:
        return what, {"secret": "*"}
    if inside in (".storage", ".cloud"):  # all of it, and not one that has a name
        return what, {"permission": "secrets"}
    if inside is not None and write and inside.split("/")[0] == "www":
        return what, {"permission": "pages"}
    if not _may_be_shown(path, config):
        return what, {}
    if write and not os.path.lexists(path):
        # There is nothing yet that it could be given, so it is about where that is to be.
        if inside is None:
            parts, is_folder = path.split("/"), not posixpath.splitext(path)[1]
            path = "/".join(parts[:3] if len(parts) > 3 or is_folder else parts[:2])
        else:
            while not os.path.lexists(path := posixpath.dirname(path)) and path != config:
                pass
            if path == config or not _may_be_shown(path, config):
                return what, {"permission": "configuration"}
            inside = posixpath.relpath(path, config)
    return what, {"file": inside or path, **({"write": True} if write else {})}


def is_of_everybody(name: str) -> bool:
    """Of a file or folder that is directly in the one with the configuration."""
    name = name.split("/")[0]
    return name.partition(".")[0] in _OF_EVERYBODY or name.startswith(("home-assistant", "psm_"))


def own_folder(config: str, domain: str) -> Path:
    return Path(config) / "psm_isolated" / domain / "config"


def included(config: Path) -> set[Path]:
    """The files that Home Assistant's configuration is made of."""
    found, look = set(), [config / "configuration.yaml"]
    while look:
        if (path := look.pop()) in found:
            continue
        with contextlib.suppress(OSError, UnicodeDecodeError, ValueError):
            if path.is_dir():
                look += path.glob("**/*.yaml")
            elif path.is_file() and config in path.parents:
                names = re.findall(r"!include(?:_dir_\w+)?\s+(\S+)", path.read_text("utf-8"))
                look += [path.parent / name.strip("\"'") for name in names]
                found.add(path)
    return found


def _is_called(name: str, domain: str, others: tuple[str, ...]) -> bool:
    """Whether a file is this extension's, by its name. ``others`` are integrations with a longer
    one that begins the same."""
    rest = name.removeprefix(domain)
    return name.startswith(domain) and rest[:1] in ("", ".", "_", "-", " ") and not (
        is_of_everybody(name) or (others and name.startswith(others))
    )  # fmt: skip


def _longer(config: Path, domain: str) -> tuple[str, ...]:
    """Other integrations, of the user's or Home Assistant's, whose names begin like this one."""
    import homeassistant

    built_in = Path(homeassistant.__file__).with_name("components")
    found = {p.name for where in (config / "custom_components", built_in)
             for p in where.glob(f"{domain}*")}  # fmt: skip
    return tuple(found - {domain})


def _by_hand(config: Path, domain: str) -> list[list]:
    """Files of this extension's that are written by people: it finds them where they are, and may
    change them, but for those that Home Assistant's configuration is made of."""
    orders, others = included(config), _longer(config, domain)
    found = [p for pattern in ("*.yaml", "*.yml") for p in sorted(config.glob(pattern))]
    return [
        [str(p), p not in orders] for p in found
        if p.is_file() and not p.is_symlink() and _is_called(p.name, domain, others)
    ]  # fmt: skip


def settle_folder(access: dict[str, Any], config: str, domain: str) -> None:
    """Before it is started. It has a folder of its own for its files, or, if it may change Home
    Assistant's configuration, they are in the one that everybody shares."""
    shared, own = Path(config), own_folder(config, domain)
    longer = _longer(shared, domain)
    if _has(access, "configuration"):
        if not own.is_dir():
            return
        source, target, stay = own, shared, set()
    else:
        own.mkdir(parents=True, exist_ok=True)
        shown = [p for p, _ in (*_shared(access, config), *_by_hand(shared, domain))]
        if (access.get("shares") or {}).get("secrets"):
            shown.append(f"{config}/secrets.yaml")
        _clear_places(own, [posixpath.relpath(p, config) for p in shown if p.startswith(config)])
        # What somebody edits or Home Assistant reads as well stays where they look for it.
        source, target = shared, own
        stay = {Path(path) for path, _ in _by_hand(shared, domain)}
    for path in list(source.iterdir()):
        if path not in stay and _is_called(path.name, domain, longer) and (
            not (target / path.name).exists()
        ):  # fmt: skip
            path.rename(target / path.name)


def _clear_places(own: Path, shown: list[str]) -> None:
    """Where it is shown something there has to be a file or folder, and an empty one is left when
    it is not any more. To see nothing there is another thing than to see something empty."""
    note = own.with_name("places.json")
    try:
        made = json.loads(note.read_text("utf-8"))
    except (OSError, ValueError):
        made = []
    for name in set(made).difference(shown):
        for path in [own / name, *(own / name).parents]:
            if path == own or own not in path.parents:
                break
            with contextlib.suppress(OSError):
                if path.is_dir() and not path.is_symlink():
                    path.rmdir()
                elif path.lstat().st_size == 0:
                    path.unlink()
    made = [name for name in shown if name in made or not os.path.lexists(own / name)]
    note.write_text(json.dumps(made), "utf-8")
