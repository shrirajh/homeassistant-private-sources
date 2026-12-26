"""What an extension may do, as the user has it, in terms of what keeps it from the rest.

``access`` is what the add-on writes down: ``{"permissions": [...], "devices": [...]}``. What is not
said there is as for an ordinary extension: it uses Home Assistant as extensions do, and stays away
from credentials, from the Supervisor, and from the machine underneath."""

from __future__ import annotations

import fnmatch
import os
import posixpath
from collections.abc import Iterable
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
_FOLDERS: Final = ("/media", "/share", "/ssl", "/addon_configs")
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
    secrets, orders = found.pop("secrets"), found.pop("orders")
    if not _has(access, "secrets"):
        found["hidden"] += secrets
    if not _has(access, "configuration"):
        found["readonly"] += orders
    if _has(access, "dbus") or _has(access, "bluetooth_adapter"):
        found["hidden"].remove("/run/dbus")
    if _has(access, "raw_network") or _has(access, "bluetooth_adapter"):
        found["keep"].append("net_raw")
    if _has(access, "bluetooth_adapter"):
        found["keep"].append("net_admin")
    _share(found, access.get("shares") or {}, config, domain)
    return found


def _share(found: dict[str, Any], shares: dict[str, Any], config: str, domain: str) -> None:
    """Some of what is kept from it, and if it is to have a folder of its own, some of the rest."""
    asked = [(posixpath.normpath(posixpath.join(config, f["path"])), bool(f.get("write")))
             for f in shares.get("files") or ()]  # fmt: skip
    found["shown"] = [[path, write] for path, write in asked if _may_be_shown(path, config)]
    if names := shares.get("secrets"):
        found["picked"] = {f"{config}/secrets.yaml": list(names)}
    if shares.get("own_folder"):
        found["folder"] = [config, str(own_folder(config, domain))]
        found["hidden"] += [*_FOLDERS, "/backup"]


def _may_be_shown(path: str, config: str) -> bool:
    """Files that are the user's. Not what everybody's limits are made of, nor the machine's own."""
    return path.startswith(tuple(f"{f}/" for f in (config, *_FOLDERS, "/backup"))) and (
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


def allows(path: str, write: bool, config: str) -> tuple[str, dict[str, Any]]:
    """What somebody wanted who was about to open this, and which permission there is for it. The
    path is what an extension says, and is read by whoever is to decide."""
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
    if _may_be_shown(path, config):
        return what, {"file": inside or path, **({"write": True} if write else {})}
    return what, {}


def own_folder(config: str, domain: str) -> Path:
    return Path(config) / "psm_isolated" / domain / "config"


def settle_folder(access: dict[str, Any], config: str, domain: str, others: Iterable[str]) -> None:
    """Before it is started: its files are in the folder that everybody shares, or in its own.

    Which ones are its, their names say. ``others`` are other integrations: what begins with the
    name of one of these is not ours if that name is longer."""
    shared, own = Path(config), own_folder(config, domain)
    longer = tuple(o for o in others if o.startswith(domain) and o != domain)

    def is_its(name: str) -> bool:
        rest = name.removeprefix(domain)
        return name.startswith(domain) and rest[:1] in ("", ".", "_", "-", " ") and not (
            longer and name.startswith(longer)
        )  # fmt: skip

    if (access.get("shares") or {}).get("own_folder"):
        own.mkdir(parents=True, exist_ok=True)
        source, target = shared, own
        names = [p.name for p in shared.iterdir() if is_its(p.name)]
    elif own.is_dir():
        source, target = own, shared
        names = [p.name for p in own.iterdir() if is_its(p.name)]
    else:
        return
    for name in names:
        if not (target / name).exists():
            (source / name).rename(target / name)
