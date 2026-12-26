"""Files that an extension has somebody else open, such as the picture that goes with a message.

By a name it means what its own process has there, and Home Assistant may have something else there,
or nothing. And what an extension may change could become a link to something else between the
question whether it may be opened and the moment that somebody does. So of all such files others get
a copy, that is where the extension cannot get at it."""

from __future__ import annotations

import os
import posixpath
import secrets
import shutil
import stat
import struct
import time
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any, Final

from . import confine
from .access import own_folder

#: Of a file, in bytes, and how long somebody has to open it.
_MOST: Final = 64 << 20
_KEPT: Final = 600
_BENEATH: Final = 8


def as_path(value: Any) -> str | None:
    """A text that may be the name of a file."""
    if not isinstance(value, (str, bytes, Path)):
        return None
    text = os.fsdecode(value).removeprefix("file://")
    return text if "/" in text and len(text) < 4096 and "\0" not in text else None


class Handed:
    """Of one process, which has a folder of its own in place of the configuration."""

    def __init__(self, hass: Any, domain: str, access: Mapping[str, Any], room: str | None) -> None:
        config = hass.config.config_dir
        code = posixpath.join(config, "psm_isolated", domain)
        self._config, self._folder = hass.config, Path(code, "handed")
        shares = (access.get("shares") or {}).get("files") or ()
        may_change = [posixpath.normpath(posixpath.join(config, f["path"]))
                      for f in shares if f.get("write")]  # fmt: skip
        #: As the extension has it, and as Home Assistant has it.
        self._places: dict[str, str] = {path: path for path in may_change}
        inside = f"custom_components/{domain}"
        for path in (f"{code}/{inside}", f"{config}/{inside}"):
            self._places[path] = f"{code}/{inside}"
        permissions = access.get("permissions") or ()
        if "pages" in permissions:
            self._places[f"{config}/www"] = f"{config}/www"
        if "configuration" in permissions:
            self._places[config] = config
        else:
            #: What it only sees is as Home Assistant has it.
            self._places |= {
                path: "" for f in shares if (path := posixpath.normpath(
                    posixpath.join(config, f["path"]))) not in may_change}  # fmt: skip
            self._places[config] = str(own_folder(config, domain))
        if room is not None:
            self._places |= {"/tmp": f"{room}/tmp", "/var/tmp": f"{room}/tmp"}  # noqa: S108

    def _place(self, text: str) -> tuple[str, str] | None:
        path = posixpath.normpath(text)
        for place in sorted(self._places, key=len, reverse=True):
            if path == place or path.startswith(f"{place}/"):
                if not self._places[place]:
                    return None
                return self._places[place], posixpath.relpath(path, place)
        return None

    def find(self, value: Any) -> dict[str, tuple[str, str]]:
        """Those of its own among all the texts in there, with where each of them is."""
        found = {}
        for text in texts_in(value):
            place = self._place(text)
            if place is not None and os.path.isfile(posixpath.join(*place)):
                found[text] = place
        return found

    def copy(self, files: Mapping[str, tuple[str, str]]) -> dict[str, str]:
        """In a thread. Answers with where each of them is to be had."""
        now = time.time()
        if self._folder.is_dir():
            for old in self._folder.iterdir():
                if old.stat().st_mtime < now - _KEPT:
                    shutil.rmtree(old, ignore_errors=True)
        made = {}
        for text, (folder, name) in files.items():
            target = self._folder / secrets.token_hex(8) / posixpath.basename(name)
            target.parent.mkdir(parents=True)
            with open(_open(folder, name), "rb") as source, target.open("wb") as copy:
                if os.fstat(source.fileno()).st_size > _MOST:
                    raise ValueError(f"{text} is too large to be handed to somebody else")
                shutil.copyfileobj(source, copy)
            made[text] = str(target)
        # Home Assistant opens files for actions in some folders only. Nobody puts anything here
        # but this.
        self._config.allowlist_external_dirs.add(str(self._folder))
        return made


def _open(folder: str, name: str) -> int:
    """Without following a link anywhere on the way, or leaving that folder."""
    at = os.open(folder, os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        flags = os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC
        how = struct.pack("QQQ", flags, 0, confine.NO_LINKS | _BENEATH)
        found = confine.system_call(confine.SYS_OPENAT2, at, name.encode(), how, len(how))
    finally:
        os.close(at)
    if not stat.S_ISREG(os.fstat(found).st_mode):
        os.close(found)
        raise ValueError(f"{name} is no file")
    return found


def texts_in(value: Any) -> Iterable[str]:
    """Whatever could be the name of a file, wherever it is in there."""
    if isinstance(value, dict):
        for pair in value.items():
            for one in pair:
                yield from texts_in(one)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for one in value:
            yield from texts_in(one)
    elif (text := as_path(value)) is not None:
        yield text


def with_copies(value: Any, copies: Mapping[str, str]) -> Any:
    if isinstance(value, dict):
        return {with_copies(k, copies): with_copies(v, copies) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return type(value)(with_copies(v, copies) for v in value)
    if (text := as_path(value)) in copies:
        where = copies[text]
        if isinstance(value, Path):
            return Path(where)
        if isinstance(value, bytes):
            return os.fsencode(where)
        return f"file://{where}" if value.startswith("file://") else where
    return value
