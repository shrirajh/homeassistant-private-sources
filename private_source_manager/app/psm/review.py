"""What a release wants to do, put together for somebody to decide on.

``scan`` reads code. Here it is run on what is about to be installed and on the Python packages that
Home Assistant would install along with it, which is where the addresses of a cloud mostly are. Out
of that comes what to allow, and, on an update, whether it asks for more than it was given."""

from __future__ import annotations

import asyncio
import hashlib
import ipaddress
import json
import logging
import re
import sys
import tarfile
import tempfile
import zipfile
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime
from fnmatch import fnmatchcase
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import Any, Final

import aiohttp

from .age import parse
from .content import Category

_LOGGER = logging.getLogger(__name__)

PYPI: Final = "https://pypi.org/pypi"
_LARGEST: Final = 40 << 20  # bytes of a package
_UNPACKED: Final = 200 << 20
_TIMEOUT: Final = 90.0
_VERSION: Final = 1  # of what is found; reviews by an older one are made again

_REQUIREMENT = re.compile(r"^([A-Za-z0-9][\w.-]*)(\[[^\]]*\])?\s*(?:==\s*([\w.!+-]+))?\s*(.*)$")

#: A name, with a star for any number of labels before it.
_PATTERN = re.compile(
    r"(?:\*\.)?(?:[a-z0-9_](?:[a-z0-9_-]*[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]*[a-z0-9])?"
)

#: What each of these opens. In the order in which they are shown.
PERMISSIONS: Final = {
    "supervisor": "The Supervisor: add-ons, backups, the system itself",
    "accounts": "Users, their sign-ins, and the Home Assistant Cloud account",
    "secrets": "Everybody's credentials: secrets.yaml, .storage, private keys, the database",
    "configuration": "Changing Home Assistant's configuration files",
    "commands": "Actions that run commands (shell_command, python_script)",
    "core": "Changing how Home Assistant itself works while it runs",
    "dbus": "D-Bus, and with it services of the system underneath",
    "bluetooth_adapter": "The Bluetooth adapter directly, past Home Assistant",
    "raw_network": "Raw network packets, its own and those of others",
}
DEVICES: Final = {
    "serial": "Serial ports", "cameras": "Cameras on this machine", "gpu": "The graphics chip",
    "audio": "Sound devices", "pins": "GPIO, I2C and SPI", "usb": "Any USB device",
}  # fmt: skip


@dataclass
class Package:
    """One of an integration's requirements."""

    name: str
    version: str | None
    uploaded: datetime | None = None
    #: Whether it is said which version it has to be.
    pinned: bool = True
    #: Why it was not read.
    problem: str | None = None
    #: Whether it is asked for with parts that are not installed otherwise.
    extras: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name, "version": self.version, "pinned": self.pinned,
            "problem": self.problem,
            "uploaded": self.uploaded.isoformat() if self.uploaded else None,
        }  # fmt: skip


@dataclass
class Review:
    found: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    packages: list[Package] = field(default_factory=list)
    #: The code's own word for how it reaches its device or service.
    iot_class: str | None = None
    #: Whether this is a declaration that is held to, and not a reading.
    exact: bool = False

    def of(self, kind: str) -> dict[str, list[str]]:
        return self.found.get(kind, {})

    def as_dict(self) -> dict[str, Any]:
        def listed(kind: str) -> list[dict[str, Any]]:
            return [{"name": n, "places": p} for n, p in sorted(self.of(kind).items())]

        return {
            "exact": self.exact,
            "iot_class": self.iot_class,
            "permissions": [
                {"name": n, "opens": PERMISSIONS[n], "places": self.of("permissions")[n]}
                for n in PERMISSIONS if n in self.of("permissions")
            ],
            "devices": [
                {"name": n, "opens": DEVICES[n], "places": self.of("devices")[n]}
                for n in DEVICES if n in self.of("devices")
            ],
            **{kind: listed(kind) for kind in
               ("changes", "hosts", "network", "programs", "unclear", "uses", "rights")},
            "packages": [p.as_dict() for p in self.packages],
            "suggested": suggest(self),
        }  # fmt: skip

    def dump(self) -> str:
        return json.dumps(
            {"v": _VERSION, "found": self.found, "iot_class": self.iot_class, "exact": self.exact,
             "packages": [p.as_dict() for p in self.packages]}
        )  # fmt: skip

    @classmethod
    def load(cls, text: str) -> Review | None:
        kept = json.loads(text)
        if kept.get("v") != _VERSION:
            return None
        packages = [
            Package(p["name"], p["version"], parse(p["uploaded"]), p["pinned"], p["problem"])
            for p in kept["packages"]
        ]
        return cls(kept["found"], packages, kept["iot_class"], kept["exact"])


def suggest(review: Review) -> dict[str, Any]:
    """What to allow, going by what was found: that, and no more.

    The network is only narrowed to a list if nothing suggests that there is more to it. Whoever
    installs something wants it to work, and the list is there to be used all the same."""
    hosts, network = sorted(review.of("hosts")), review.of("network")
    local = (review.iot_class or "").startswith("local")
    open_ended = (
        "given" in network or bool(review.of("unclear")) or any(p.problem for p in review.packages)
    )
    if hosts:
        internet = "all" if open_ended else "listed"
    elif not network:
        internet = "none"
    else:
        # An address that somebody enters, of a device that is said to be in the house.
        internet = "none" if local else "all"
    reaches_in = bool({"given", "lan", "other", "listens"} & network.keys())
    lan = "all" if local or reaches_in or (network and not hosts) else "none"
    return {
        "permissions": [n for n in PERMISSIONS if n in review.of("permissions")],
        "devices": [n for n in DEVICES if n in review.of("devices")],
        "network": {"internet": internet, "lan": lan, "hosts": hosts},
    }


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
        reach[side] = network.get(side) or "all"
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
        "network": {**reach, "hosts": hosts},
    }  # fmt: skip


def allows_host(allowed: list[str], host: str) -> bool:
    return any(fnmatchcase(host, pattern) or pattern == f"*.{host}" for pattern in allowed)


def asks_for_more(review: Review, access: dict[str, Any]) -> list[str]:
    """What a release wants that it was neither given nor refused. For somebody to read."""
    refused = set(access.get("refused", ()))
    more = [
        opens
        for kind, names in (("permissions", PERMISSIONS), ("devices", DEVICES))
        for name, opens in names.items()
        if name in review.of(kind) and name not in access.get(kind, ()) and name not in refused
    ]
    more += [f"Changing {name}, which Home Assistant may use as well"
             for name in review.of("changes") if name not in refused]  # fmt: skip
    network = access.get("network") or {}
    if network.get("internet") == "listed":
        allowed = [*network.get("hosts", ()), *refused]
        more += [f"{host} on the internet" for host in sorted(review.of("hosts"))
                 if not allows_host(allowed, host)]  # fmt: skip
    return more


def _requirements(manifests: list[dict[str, Any]]) -> list[Package]:
    found: dict[str, Package] = {}
    for text in (str(r).strip() for m in manifests for r in m.get("requirements") or ()):
        if "://" in text or " @ " in text:
            found[text] = Package(
                text, None, pinned=False, problem="It does not come from the package index"
            )
            continue
        match = _REQUIREMENT.match(text.partition(";")[0].strip())
        if match is None:
            found[text] = Package(text, None, pinned=False, problem="It could not be understood")
            continue
        name, extras, version, rest = match.groups()
        found[name.lower()] = Package(
            name, version, pinned=version is not None and not rest, extras=extras is not None
        )
    return list(found.values())


class Reviewer:
    def __init__(self, cache: Path, index: str = PYPI) -> None:
        self._cache = cache / "packages"
        self._few = asyncio.Semaphore(2)  # it all goes through memory
        self._index = index
        self._session: aiohttp.ClientSession | None = None

    async def close(self) -> None:
        if self._session is not None:
            await self._session.close()
            self._session = None

    async def review(self, category: Category, folders: list[Path]) -> Review:
        """``folders`` hold what would be installed, each a whole integration, card or add-on."""
        if category is Category.THEME:
            return Review()
        if category is Category.ADDON:
            return await asyncio.to_thread(_addon, folders)
        review = Review()
        for folder in folders:
            _merge(review.found, await _scan(folder, category))
        if category is Category.INTEGRATION:
            manifests = [_manifest(folder) for folder in folders]
            review.iot_class = next((m["iot_class"] for m in manifests if m.get("iot_class")), None)
            review.packages = _requirements(manifests)
            found = await asyncio.gather(*(self._read_package(p) for p in review.packages))
            _drop_own(review)
            for package, one in zip(review.packages, found, strict=True):
                _merge(review.found, one, label=f"{package.name} {package.version}")
        return review

    # --- packages --------------------------------------------------------------------------

    async def _read_package(self, package: Package) -> dict[str, dict[str, list[str]]]:
        if not re.fullmatch(r"[\w.-]+", package.name):
            return {}  # it comes from somewhere else
        try:
            # Of one that is not pinned, today's.
            which = f"/{package.version}" if package.version else ""
            about = await self._get_json(f"{self._index}/{package.name}{which}/json")
            package.version = package.version or about["info"]["version"]
            files = [f for f in about.get("urls") or () if not f.get("yanked")]
            if not files:
                package.problem = "The package index has no files for it, or they were withdrawn"
                return {}
            package.uploaded = max(filter(None, (parse(f.get("upload_time_iso_8601"))
                                                 for f in files)), default=None)  # fmt: skip
            async with self._few:
                found = await self._scan_file(_best(files))
            if not package.extras:
                found = _without_extras(found, about["info"].get("requires_dist") or ())
        except (aiohttp.ClientError, TimeoutError, OSError, ValueError, KeyError) as err:
            _LOGGER.info("Could not read the package %s: %s", package.name, err)
            package.problem = f"It could not be read ({type(err).__name__})"
            return {}
        # What compiled code or a cautious import in a library says is no ground for a question,
        # and what it reaches and touches is.
        return {k: v for k, v in found.items() if k in ("hosts", "devices", "permissions")}

    async def _get_json(self, url: str) -> dict[str, Any]:
        async with self._ensure_session().get(url) as answer:
            answer.raise_for_status()
            return await answer.json()

    def _ensure_session(self) -> aiohttp.ClientSession:
        if self._session is None:
            self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120))
        return self._session

    async def _scan_file(self, file: dict[str, Any]) -> dict[str, dict[str, list[str]]]:
        digest = file["digests"]["sha256"]
        kept = self._cache / f"{digest}-{_VERSION}.json"
        if kept.is_file():
            return json.loads(kept.read_text(encoding="utf-8"))
        if int(file.get("size") or 0) > _LARGEST:
            raise ValueError("too large")
        async with self._ensure_session().get(file["url"]) as answer:
            answer.raise_for_status()
            data = b""
            async for piece in answer.content.iter_chunked(1 << 20):
                data += piece
                if len(data) > _LARGEST:
                    raise ValueError("too large")
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("not the file the index describes")
        with tempfile.TemporaryDirectory(prefix="psm-package-") as folder:
            await asyncio.to_thread(_unpack, data, file["filename"], Path(folder))
            found = await _scan(Path(folder), Category.INTEGRATION)
        self._cache.mkdir(parents=True, exist_ok=True)
        kept.write_text(json.dumps(found), encoding="utf-8")
        return found


def _drop_own(review: Review) -> None:
    """What it changes in a library that it brings along itself is between the two of them."""
    own = [re.sub(r"[-_.]", "", p.name).lower() for p in review.packages]

    def is_own(changed: str) -> bool:
        library = changed.partition(".")[0].replace("_", "").lower()
        return any(library in name for name in own)

    changes = review.found.pop("changes", {})
    if kept := {name: places for name, places in changes.items() if not is_own(name)}:
        review.found["changes"] = kept


def _without_extras(
    found: dict[str, dict[str, list[str]]], requires: Iterable[str]
) -> dict[str, dict[str, list[str]]]:
    """Without the files that only work with packages that are not installed along: pyserial can
    talk to one USB chip through hidapi, if somebody has that, and is no reason to open every USB
    device."""
    optional = [
        re.split(r"[^\w.-]", r, maxsplit=1)[0].lower() for r in requires
        if re.search(r";.*\bextra\s*==", r)
    ]  # fmt: skip

    idle = {
        place.partition(":")[0]
        for things in found.values() for places in things.values() for place in places
        if (module := re.search(r"\(imports (\w+)", place))
        and any(module[1].lower() in name for name in optional)
    }  # fmt: skip
    return {
        kind: {
            name: kept for name, places in things.items()
            if (kept := [p for p in places if p.partition(":")[0] not in idle])
        }
        for kind, things in found.items()
    }  # fmt: skip


def _best(files: list[dict[str, Any]]) -> dict[str, Any]:
    """The one that shows the most: sources that can be read are in all of them, but a wheel has
    them as they will be."""
    wheels = [f for f in files if f["filename"].endswith(".whl")]
    pure = [f for f in wheels if f["filename"].endswith("-none-any.whl")]
    sources = [f for f in files if f["filename"].endswith((".tar.gz", ".zip"))]
    return (pure or sources or wheels or files)[0]


def _unpack(data: bytes, name: str, folder: Path) -> None:
    """Only what can be read, and under names of ours: what an archive calls its files is not to
    be trusted."""
    total = 0

    def write(inside: str, size: int, read: Any) -> None:
        nonlocal total
        path = PurePosixPath(inside)
        if path.suffix != ".py" or ".." in path.parts or path.is_absolute():
            return
        total += size
        if total > _UNPACKED:
            raise ValueError("too large when unpacked")
        target = folder.joinpath(*path.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(read())

    if name.endswith((".whl", ".zip")):
        with zipfile.ZipFile(BytesIO(data)) as archive:
            for one in archive.infolist():
                if not one.is_dir():
                    write(one.filename, one.file_size, lambda one=one: archive.read(one))
    else:
        with tarfile.open(fileobj=BytesIO(data)) as archive:
            for member in archive:
                if member.isfile():
                    write(member.name, member.size, lambda m=member: archive.extractfile(m).read())


async def _scan(folder: Path, category: Category) -> dict[str, dict[str, list[str]]]:
    """In a process of its own, which may fail without any harm."""
    process = await asyncio.create_subprocess_exec(
        sys.executable, "-I", str(Path(__file__).with_name("scan.py")), str(folder), category.value,
        stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE, env={},
    )  # fmt: skip
    try:
        async with asyncio.timeout(_TIMEOUT):
            said, trouble = await process.communicate()
    except TimeoutError:
        process.kill()
        await process.wait()
        return {"unclear": {"could not be read in time": []}}
    if process.returncode != 0:
        _LOGGER.warning("Reading %s failed: %s", folder, trouble.decode("utf-8", "replace")[-500:])
        return {"unclear": {"could not be read": []}}
    return json.loads(said)


def _merge(into: dict[str, dict[str, list[str]]], found: dict[str, dict[str, list[str]]], *,
           label: str = "") -> None:  # fmt: skip
    for kind, things in found.items():
        for name, places in things.items():
            there = into.setdefault(kind, {}).setdefault(name, [])
            there += [f"{label}: {p}" if label else p for p in places[: 3 if label else None]]


def _manifest(folder: Path) -> dict[str, Any]:
    try:
        found = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


# --- add-ons ----------------------------------------------------------------------------------

#: What an add-on can ask the Supervisor for, and what that means.
_RIGHTS: Final = {
    "full_access": "Every device and all of the hardware",
    "docker_api": "Docker, and through it the whole machine",
    "host_pid": "The programs of the machine underneath",
    "host_network": "The network of the machine underneath, as if it were not in a container",
    "host_dbus": "D-Bus of the machine underneath",
    "host_ipc": "Memory shared with the machine underneath",
    "host_uts": "The name of the machine underneath",
    "auth_api": "Checking names and passwords of Home Assistant's users",
    "homeassistant_api": "Home Assistant, as an administrator",
    "hassio_api": "The Supervisor",
    "kernel_modules": "Loading parts of the operating system's core",
    "devicetree": "The description of the hardware", "udev": "News of devices",
    "gpio": "GPIO", "uart": "Every serial port", "usb": "Every USB device", "audio": "Sound",
    "video": "Every camera", "stdin": "Text that Home Assistant sends it",
}  # fmt: skip


def _addon(folders: list[Path]) -> Review:
    import yaml

    review = Review(exact=True)
    rights = review.found.setdefault("rights", {})
    names = ("config.yaml", "config.yml", "config.json")
    configs = sorted({p for folder in folders for name in names for p in folder.rglob(name)})
    for path in configs:
        try:
            about = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, yaml.YAMLError):
            review.exact = False
            continue
        if not isinstance(about, dict) or "slug" not in about:
            continue
        name = str(about.get("name") or about["slug"])
        for key, means in _RIGHTS.items():
            if about.get(key):
                role = f", as {about['hassio_role']}" if (
                    key == "hassio_api" and about.get("hassio_role")) else ""  # fmt: skip
                rights.setdefault(means + role, []).append(name)
        for one in about.get("privileged") or ():
            rights.setdefault(f"The privilege {one}", []).append(name)
        for one in about.get("devices") or ():
            rights.setdefault(f"The device {str(one).partition(':')[0]}", []).append(name)
        for one in about.get("map") or ():
            where, writes = (
                (one.get("type"), not one.get("read_only", True)) if isinstance(one, dict)
                else (str(one).partition(":")[0], str(one).endswith(":rw"))
            )  # fmt: skip
            rights.setdefault(
                f"{'Changing' if writes else 'Reading'} the folder {where}", []
            ).append(name)
        for port, on_host in (about.get("ports") or {}).items():
            if on_host:
                rights.setdefault(f"Being reached at port {on_host} ({port})", []).append(name)
        if about.get("apparmor") is False:
            rights.setdefault("Running without the system's own limits (AppArmor)", []).append(name)
    return review
