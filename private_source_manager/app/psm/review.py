"""What a release wants to do, put together for somebody to decide on.

``scan`` reads code. Here it is run on what is about to be installed and on the Python packages that
Home Assistant would install along with it, which is where the addresses of a cloud mostly are. Out
of that comes what to allow, and, on an update, whether it asks for more than it was given."""

from __future__ import annotations

import asyncio
import contextlib
import copy
import functools
import hashlib
import json
import logging
import os
import platform
import re
import sys
import tarfile
import tempfile
import zipfile
from collections.abc import Awaitable, Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime
from io import BytesIO
from pathlib import Path, PurePosixPath
from typing import Any, Final

import aiohttp
from packaging import tags
from packaging.utils import InvalidWheelFilename, canonicalize_name, parse_wheel_filename

from . import compiled, scan_js, suspicions
from .access import DEVICES, ITSELF, PERMISSIONS
from .content import Category
from .depends import Package, Tree, uploaded
from .reading import Reading
from .sources import MADE_OF, Place, Sources

_LOGGER = logging.getLogger(__name__)

PYPI: Final = "https://pypi.org/pypi"
_LARGEST: Final = 40 << 20  # bytes of a package
_UNPACKED: Final = 200 << 20
_TIMEOUT: Final = 90.0
#: How many of these run at a time. Home Assistant is on the same machine and has better to do, so
#: half of it is left alone, however much there is to read.
_AT_ONCE: Final = max(1, min(2, (os.cpu_count() or 1) // 2))
_VERSION: Final = 11  # of what is found; reviews by an older one are made again

#: All that can stand out, with the worst first.
FLAGS: Final = {
    name: {**suspicions.FLAGS, **scan_js.FLAGS, **compiled.FLAGS}[name]
    for name in (
        "sign-in", "psm", "hidden-text", "talks-to-ai", "obfuscated", "starts-with-python",
        "hidden-code", "packed-code", "native-no-source", "native-reaches",
        "past-its-permissions", "changes-code", "runs-text", "loads-code", "runs-on-install",
        "opens-doors", "listens-in", "tells-others", "steers-by-mqtt", "native-code",
        "loads-objects", "reaches-around", "talks-aside", "searches-network", "sends-out", "admin",
        "own-page", "chosen-while-running", "only-sometimes", "minified",
    )
}  # fmt: skip
#: What is said of a package that comes along. The rest is about Home Assistant, or no ground for a
#: question: a library may well import with care.
_OF_PACKAGES: Final = ("files", "flags", "hosts", "devices", "native", "permissions", "programs")
#: And of those that Home Assistant has already. The rest is for Home Assistant to look after.
_OF_THEIRS: Final = ("files", "hosts", "devices", "permissions", "programs")


class _TooLarge(ValueError):
    """It will be the next time as well."""


@dataclass
class Review:
    found: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    packages: list[Package] = field(default_factory=list)
    #: The code's own word for how it reaches its device or service.
    iot_class: str | None = None
    #: Whether this is a declaration that is held to, and not a reading.
    exact: bool = False
    #: Read before it was old enough to be installed. It is read once more by then, for a package
    #: that comes along may have been withdrawn in the meantime.
    early: bool = False
    #: Only the packages have been looked at so far, and not its own code.
    unread: bool = False
    #: Of a release archive, which can be replaced under the same name: what was in it.
    content: str | None = None
    at: float = 0.0
    #: Only as it was just made: what can be told of what was compiled, by the name of the file, and
    #: where the source of that is, with the files there.
    facts: dict[str, str] = field(default_factory=dict)
    made_of: tuple[Path, set[str]] | None = None

    @property
    def digest(self) -> str:
        """The same for as long as there is nothing else to be read."""
        whole = [self.found, [p.as_dict() for p in self.packages], self.content]
        return hashlib.sha256(json.dumps(whole, sort_keys=True).encode()).hexdigest()

    @property
    def whole(self) -> bool:
        """Whether there is nothing that another try might find."""
        return not any(p.problem and not p.lasting for p in self.packages)

    def of(self, kind: str) -> dict[str, list[str]]:
        return self.found.get(kind, {})

    def differs(self, installed: dict[str, str]) -> bool:
        """Whether there are others than those that were read."""
        read = {canonicalize_name(p.name): p.version for p in self.packages}
        return any(read.get(n) != v for n, v in installed.items())

    def versions(self) -> dict[str, str]:
        """Of the packages that were read."""
        return {canonicalize_name(p.name): p.version for p in self.packages
                if p.version is not None and p.problem is None}  # fmt: skip

    def as_dict(self) -> dict[str, Any]:
        def listed(kind: str) -> list[dict[str, Any]]:
            return [{"name": n, "places": p} for n, p in sorted(self.of(kind).items())]

        return {
            "exact": self.exact,
            "early": self.early,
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
               ("changes", "files", "hosts", "inside", "integrations", "native", "network",
                "programs", "unclear", "uses", "rights")},
            "flags": [
                {"name": n, "means": FLAGS[n],
                 "places": [Place.of(p).as_dict() for p in self.of("flags")[n]]}
                for n in FLAGS if n in self.of("flags")
            ],
            "packages": [p.as_dict() for p in self.packages],
            "suggested": suggest(self),
        }  # fmt: skip

    def dump(self) -> str:
        return json.dumps(
            {"v": _VERSION, "found": self.found, "iot_class": self.iot_class, "exact": self.exact,
             "packages": [p.as_dict() | {"lasting": p.lasting} for p in self.packages],
             "early": self.early, "unread": self.unread, "content": self.content, "at": self.at}
        )  # fmt: skip

    @classmethod
    def load(cls, text: str, *, old: bool = False) -> Review | None:
        """``old``: also one that was found by an earlier version of this, to have something to show
        until it has been read again."""
        kept = json.loads(text)
        if kept.get("v") != _VERSION and not old:
            return None
        packages = [Package.load(p) for p in kept["packages"]]
        return cls(kept["found"], packages, kept["iot_class"], kept["exact"], kept["early"],
                   kept.get("unread", False), kept["content"], kept["at"])  # fmt: skip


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
        # An address that somebody enters, of a device that is said to be in the house. And who only
        # waits for others to connect has no need to go out.
        internet = "none" if local or network.keys() == {"listens"} else "all"
    reaches_in = bool({"given", "lan", "other", "listens"} & network.keys())
    lan = "all" if local or reaches_in or (network and not hosts) else "none"
    return {
        "permissions": [n for n in PERMISSIONS if n in review.of("permissions")],
        "devices": [n for n in DEVICES if n in review.of("devices")],
        "network": {"internet": internet, "lan": lan, "hosts": hosts},
        "shares": {
            # Not all of the secrets because it reads one of them: which, somebody has to say.
            "files": [{"path": path, "write": False} for path in sorted(review.of("files"))
                      if path != "secrets.yaml"],
            "secrets": [], "storage": [], "integrations": sorted(review.of("integrations")),
            # Which of these it needs shows once it runs.
            "calls": [], "actions": [], "hears": [], "loads": [],
            # Nobody can say what is in there, so that is for somebody to decide.
            "native": [],
            "starts": sorted(review.of("starts")), "topics": sorted(review.of("topics")),
        },
        # Which ones, only the user can say.
        "see": {"ha": "none", "ext": "none", "rules": [], "sens": []},
        "control": {"ha": "none", "ext": "none", "rules": [], "sens": []},
    }  # fmt: skip


class Reviewer:
    def __init__(self, cache: Path, index: str = PYPI) -> None:
        self._cache = cache / "packages"
        self.sources = Sources(cache)
        self._few = asyncio.Semaphore(2)  # it all goes through memory
        self._at_once = asyncio.Semaphore(_AT_ONCE)
        self._index = index
        self._session: aiohttp.ClientSession | None = None

    async def close(self) -> None:
        if self._session is not None:
            await self._session.close()
            self._session = None

    async def review(
        self, category: Category, folders: list[Path], before: datetime | None = None, *,
        there: dict[str, str] | None = None, made_of: Callable[[], Awaitable[Path]] | None = None,
        reading: Reading | None = None, keep: str | None = None, bare: bool = False,
    ) -> Review:  # fmt: skip
        """``folders`` hold what would be installed, each a whole integration, card or add-on.
        ``before`` is for the packages that come along: how long they are to have been public. And
        ``there`` are those that Home Assistant has. ``made_of`` gets the whole repository, in which
        there may be the source of what was compiled. ``reading`` is told how far this is. What
        is found in each file is kept under the name ``keep``, for the next version. ``bare``: only
        what comes along with it is looked at."""
        if category is Category.THEME:
            return Review()
        if category is Category.ADDON:
            return await asyncio.to_thread(_addon, folders)
        review, reading = Review(unread=bare), reading or Reading()
        for folder in () if bare else folders:
            reading.doing, reading.what = "Reading its own code", "code"
            kept = self.sources.found(keep, folder.name) if keep else None
            found, facts = await self._scan(folder, category.value, kept, reading)
            _merge(review.found, found)
            review.facts |= facts
        if review.facts:
            await self._own_compiled(review, folders, made_of)
        if category is Category.INTEGRATION:
            manifests = [_manifest(folder) for folder in folders]
            review.iot_class = next((m["iot_class"] for m in manifests if m.get("iot_class")), None)
            named = [str(r) for m in manifests for r in m.get("requirements") or ()]
            reading.so_far = Review(copy.deepcopy(review.found), iot_class=review.iot_class)
            reading.doing = "Finding out which packages it brings along"
            reading.done, reading.of, reading.what = 0, 0, "packages"
            review.packages, abouts = await Tree(self._about, before, there).grow(named)
            reading.of = len(review.packages)

            async def read(package: Package) -> dict[str, dict[str, list[str]]]:
                label = f"{package.name} {package.version or ''}".strip()
                reading.doing = f"Reading {label}"
                one = await self._read_package(package, abouts.get(canonicalize_name(package.name)))
                reading.done += 1
                _merge(reading.so_far.found, one, label=label)
                return one

            found = await asyncio.gather(*map(read, review.packages))
            _drop_own(review)
            for package, one in zip(review.packages, found, strict=True):
                _merge(review.found, one, label=f"{package.name} {package.version}")
        return review

    async def read_installed(self, review: Review, installed: dict[str, str]) -> list[str]:
        """An installer may have come to other versions than we have. What there is now is what is
        read then. Answers with the names of those, and changes the review."""
        read = review.versions()
        others = {n: v for n, v in installed.items() if read.get(n) != v}
        by = {canonicalize_name(p.name): p for p in review.packages}
        for name, version in others.items():
            was = by.get(name)
            package = Package(name, version, by=was.by if was else [], pinned=False)
            try:
                about = await self._about(name, version)
                found = await self._read_package(package, about)
            except (aiohttp.ClientError, TimeoutError, OSError, ValueError) as err:
                package.problem = f"It could not be read ({type(err).__name__})"
                found = {}
            if was is not None:
                review.packages.remove(was)
                _forget(review.found, f"{was.name} {was.version}: ")
            review.packages.append(package)
            _merge(review.found, found, label=f"{name} {version}")
        return sorted(others)

    async def _own_compiled(
        self, review: Review, folders: list[Path], made_of: Callable[[], Awaitable[Path]] | None
    ) -> None:
        """What the extension itself has of it, and whether there is anything that was made of."""
        review.found["native"] = {ITSELF: [f"{name} (compiled)" for name in sorted(review.facts)]}
        where = folders if made_of is None else [await made_of()]
        named: set[str] = set()
        for folder in where:
            found, sources = await self._scan(folder, "native")
            named |= sources.keys()
            _merge(review.found, _put_below(found, MADE_OF))
            review.made_of = (folder, named)
        if not named:
            no_source = review.found.setdefault("flags", {}).setdefault("native-no-source", [])
            no_source += [f"{name} (compiled)" for name in sorted(review.facts)[:8]]

    # --- packages --------------------------------------------------------------------------

    async def _about(self, name: str, version: str | None) -> dict[str, Any]:
        which = f"/{version}" if version else ""
        return await self._get_json(f"{self._index}/{name}{which}/json")

    async def _read_package(
        self, package: Package, about: dict[str, Any] | None
    ) -> dict[str, dict[str, list[str]]]:
        if about is None:
            return {}  # it comes from somewhere else, or there is none
        try:
            files = [f for f in about.get("urls") or () if not f.get("yanked")]
            if not files:
                package.problem = "The package index has no files for it, or they were withdrawn"
                return {}
            package.uploaded = uploaded(files)
            async with self._few:
                label = f"{package.name} {package.version}"
                found = await self._scan_file(file := _best(files), label)
                if not package.there:
                    found = await self._made_of(package, files, file, found, label)
            found = _built(found, file)
            if not package.extras:
                found = _without_extras(found, about["info"].get("requires_dist") or ())
        except _TooLarge:
            package.problem, package.lasting = "It is too large to be read", True
            return {}
        except (aiohttp.ClientError, TimeoutError, OSError, ValueError, KeyError) as err:
            _LOGGER.info("Could not read the package %s: %s", package.name, err)
            package.problem = f"It could not be read ({type(err).__name__})"
            return {}
        # What compiled code or a cautious import in a library says is no ground for a question,
        # and what it reaches and touches is.
        of_interest = _OF_THEIRS if package.there else _OF_PACKAGES
        return {k: v for k, v in found.items() if k in of_interest}

    async def _made_of(
        self, package: Package, files: list[dict[str, Any]], file: dict[str, Any],
        found: dict[str, dict[str, list[str]]], label: str,
    ) -> dict[str, dict[str, list[str]]]:  # fmt: skip
        """With what it has that was compiled, and with its source, if there is one. Whether it was
        made of this very source is not known."""
        name = canonicalize_name(package.name)
        there = [p for p in (found.get("flags") or {}).get("native-code", ())
                 if str(Place.of(p).why).startswith("compiled")]  # fmt: skip
        source = next((f for f in files if f["filename"].endswith((".tar.gz", ".zip"))), None)
        if file is source:
            if not (found.get("made of") or {}).get("sources"):
                return found
            # It is compiled where it is installed, if there is anything there to do that with.
            there = [f"{file['filename']} (is compiled where it is installed)"]
        if not there:
            return found
        found = {k: dict(v) for k, v in found.items()} | {"native": {name: there[:3]}}
        flags = found.setdefault("flags", {})
        if source is not None and file is not source:
            with contextlib.suppress(aiohttp.ClientError, TimeoutError, OSError, ValueError):
                more = await self._scan_file(source, label, only_sources=True)
                if (more.get("made of") or {}).get("sources"):
                    _merge(found, _put_below({"flags": more.get("flags") or {}}, MADE_OF))
                    return found
        flags["native-no-source"] = [f"{Place.of(p).file} (compiled)" for p in there[:3]]
        return found

    async def _get_json(self, url: str) -> dict[str, Any]:
        async with self._ensure_session().get(url) as answer:
            answer.raise_for_status()
            return await answer.json()

    def _ensure_session(self) -> aiohttp.ClientSession:
        if self._session is None:
            self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=120))
        return self._session

    async def _scan_file(
        self, file: dict[str, Any], label: str, *, only_sources: bool = False
    ) -> dict[str, dict[str, list[str]]]:
        """``only_sources``: what its compiled code is made of, next to what was read of it."""
        digest = file["digests"]["sha256"]
        kept = self._cache / f"{digest}-{_VERSION}{'-sources' if only_sources else ''}.json"
        if kept.is_file():
            return json.loads(kept.read_text(encoding="utf-8"))
        if int(file.get("size") or 0) > _LARGEST:
            raise _TooLarge
        async with self._ensure_session().get(file["url"]) as answer:
            answer.raise_for_status()
            data = b""
            async for piece in answer.content.iter_chunked(1 << 20):
                data += piece
                if len(data) > _LARGEST:
                    raise _TooLarge
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("not the file the index describes")
        with tempfile.TemporaryDirectory(prefix="psm-package-") as folder:
            await asyncio.to_thread(_unpack, data, file["filename"], Path(folder))
            # One that is there as a source only is built where it is installed, by its own code.
            how = "package" if file["filename"].endswith(".whl") else "source"
            found, facts = await self._scan(Path(folder), "native" if only_sources else how)
            if how == "source" and not only_sources:
                more, facts = await self._scan(Path(folder), "native")
                _merge(found, more)
            if how == "source" and facts:
                found["made of"] = {"sources": [str(len(facts))]}
                facts = {}
            await asyncio.to_thread(
                self.sources.keep_package,
                label,
                Path(folder),
                found,
                facts,
                MADE_OF if only_sources else "",
            )
        self._cache.mkdir(parents=True, exist_ok=True)
        kept.write_text(json.dumps(found), encoding="utf-8")
        return found

    async def _scan(
        self, folder: Path, category: str, kept: Path | None = None, reading: Reading | None = None
    ) -> tuple[dict[str, dict[str, list[str]]], dict[str, str]]:
        """In a process of its own, which may fail without any harm. Answers with what was found,
        and with what can be told of compiled code, or, for the category ``native``, with its
        sources. ``kept`` is where it keeps what it has found in each file."""
        async with self._at_once:
            process = await asyncio.create_subprocess_exec(
                sys.executable, "-I", str(Path(__file__).with_name("scan.py")), str(folder),
                category, *([str(kept)] if kept is not None else ()),
                stdin=asyncio.subprocess.DEVNULL, stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE, env={}, limit=_LARGEST,
            )  # fmt: skip

            async def listen() -> bytes:
                """It says how far it is, and in the end what it has found."""
                last = b""
                async for line in process.stdout:
                    last = line
                    if line.startswith(b'{"done":') and reading is not None:
                        far = json.loads(line)
                        reading.done, reading.of = int(far["done"]), int(far["of"])
                return last

            try:
                async with asyncio.timeout(_TIMEOUT):
                    said, trouble = await asyncio.gather(listen(), process.stderr.read())
                    await process.wait()
            except TimeoutError:
                process.kill()
                await process.wait()
                return {"unclear": {"could not be read in time": []}}, {}
        if process.returncode != 0:
            text = trouble.decode("utf-8", "replace")[-500:]
            _LOGGER.warning("Reading %s failed: %s", folder, text)
            return {"unclear": {"could not be read": []}}, {}
        found = json.loads(said)
        return found, found.pop("facts")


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


def _built(
    found: dict[str, dict[str, list[str]]], file: dict[str, Any]
) -> dict[str, dict[str, list[str]]]:
    """What the name of the file says that is in none of those inside."""
    name = file["filename"]
    if name.endswith("-none-any.whl"):
        return found
    which, why = (
        ("native-code", "made for one kind of machine") if name.endswith(".whl")
        else ("runs-on-install", "is built where it is installed")
    )  # fmt: skip
    flags = found.get("flags", {})
    return {**found, "flags": {**flags, which: [f"{name} ({why})", *flags.get(which, ())]}}


@functools.cache
def _tags() -> dict[Any, int]:
    """What fits where Home Assistant runs, the best first: its containers are made with musl."""
    python, machine = sys.version_info[:2], platform.machine().replace("AMD64", "x86_64")
    platforms = [f"musllinux_1_{n}_{machine}" for n in range(9, -1, -1)] + [f"linux_{machine}"]
    interpreter = f"cp{python[0]}{python[1]}"
    fits = [*tags.cpython_tags(python, platforms=platforms),
            *tags.compatible_tags(python, interpreter, platforms)]  # fmt: skip
    return {tag: at for at, tag in reversed([*enumerate(fits)])}


def _best(files: list[dict[str, Any]]) -> dict[str, Any]:
    """The one that would be installed. Another may say something else: whoever has taken over a
    package need not put what he has to hide in the source that everybody reads."""

    def rank(file: dict[str, Any]) -> int | None:
        with contextlib.suppress(InvalidWheelFilename):
            its = parse_wheel_filename(file["filename"])[3]
            return min((_tags()[t] for t in its if t in _tags()), default=None)
        return None

    fitting = [(r, n) for n, f in enumerate(files) if (r := rank(f)) is not None]
    if fitting:
        return files[min(fitting)[1]]
    sources = [f for f in files if f["filename"].endswith((".tar.gz", ".zip"))]
    return (sources or files)[0]


def _unpack(data: bytes, name: str, folder: Path) -> None:
    """Only what can be read, and under names of ours: what an archive calls its files is not to
    be trusted."""
    total = 0

    def write(inside: str, size: int, read: Any) -> None:
        nonlocal total
        path = PurePosixPath(inside)
        if ".." in path.parts or path.is_absolute() or not path.name:
            return
        with read() as file:
            begins = file.read(8)
            if path.suffix not in (".py", ".pth", *compiled.SOURCES) and (
                compiled.kind(path.name, begins) is None and not begins.startswith(compiled.PACKED)
            ):
                return
            total += size
            if total > _UNPACKED:
                raise _TooLarge
            target = folder.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(begins + file.read())

    if name.endswith((".whl", ".zip")):
        with zipfile.ZipFile(BytesIO(data)) as archive:
            for one in archive.infolist():
                if not one.is_dir():
                    write(one.filename, one.file_size, lambda one=one: archive.open(one))
    else:
        with tarfile.open(fileobj=BytesIO(data)) as archive:
            for member in archive:
                if member.isfile():
                    write(member.name, member.size, lambda m=member: archive.extractfile(m))


def _put_below(
    found: dict[str, dict[str, list[str]]], folder: str
) -> dict[str, dict[str, list[str]]]:
    return {kind: {name: [f"{folder}/{p}" for p in places] for name, places in things.items()}
            for kind, things in found.items()}  # fmt: skip


def _merge(into: dict[str, dict[str, list[str]]], found: dict[str, dict[str, list[str]]], *,
           label: str = "") -> None:  # fmt: skip
    for kind, things in found.items():
        for name, places in things.items():
            there = into.setdefault(kind, {}).setdefault(name, [])
            there += [f"{label}: {p}" if label else p for p in places[: 3 if label else None]]


def _forget(found: dict[str, dict[str, list[str]]], label: str) -> None:
    for kind, things in [*found.items()]:
        kept = {n: [p for p in places if not p.startswith(label)] for n, places in things.items()}
        found[kind] = {n: places for n, places in kept.items() if places}


def _manifest(folder: Path) -> dict[str, Any]:
    try:
        found = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return found if isinstance(found, dict) else {}


# --- add-ons ----------------------------------------------------------------------------------

#: Of what an add-on can ask the Supervisor for: which of the permissions that is.
_IS_LIKE: Final = {
    "full_access": "supervisor", "docker_api": "supervisor", "host_pid": "supervisor",
    "host_network": "lan", "host_dbus": "dbus", "host_ipc": "supervisor", "auth_api": "accounts",
    "homeassistant_api": "control", "hassio_api": "supervisor", "kernel_modules": "supervisor",
    "gpio": "devices", "uart": "devices", "usb": "devices", "audio": "devices", "video": "devices",
}  # fmt: skip
_FOLDERS_LIKE: Final = {
    "config": "configuration", "homeassistant_config": "configuration", "ssl": "secrets",
    "addon_configs": "files", "all_addon_configs": "files", "addons": "supervisor",
    "backup": "secrets",
}  # fmt: skip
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
    like = review.found.setdefault("declared", {})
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
                if key in _IS_LIKE:
                    like.setdefault(_IS_LIKE[key], []).append(means + role)
        for one in about.get("privileged") or ():
            rights.setdefault(f"The privilege {one}", []).append(name)
        for one in about.get("devices") or ():
            said = f"The device {str(one).partition(':')[0]}"
            rights.setdefault(said, []).append(name)
            like.setdefault("devices", []).append(said)
        for one in about.get("map") or ():
            where, writes = (
                (one.get("type"), not one.get("read_only", True)) if isinstance(one, dict)
                else (str(one).partition(":")[0], str(one).endswith(":rw"))
            )  # fmt: skip
            said = f"{'Changing' if writes else 'Reading'} the folder {where}"
            rights.setdefault(said, []).append(name)
            like.setdefault(_FOLDERS_LIKE.get(str(where), "files"), []).append(said)
        for port, on_host in (about.get("ports") or {}).items():
            if on_host:
                rights.setdefault(f"Being reached at port {on_host} ({port})", []).append(name)
        if about.get("apparmor") is False:
            rights.setdefault("Running without the system's own limits (AppArmor)", []).append(name)
    return review
