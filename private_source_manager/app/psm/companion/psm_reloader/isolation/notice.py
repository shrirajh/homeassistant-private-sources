"""What an extension wanted of files and devices, and the system did not let it have.

The system only says no: to a program that is a file that is empty, or not there. So its own
process looks at what it is about to open, and tells Home Assistant if that is something it will
not get. That is for the user to know and to decide on, and keeps nobody from anything: what does is
in ``confine``. What it does by way of other programs or C is not seen."""

from __future__ import annotations

import errno
import fnmatch
import functools
import os
import sys
from collections.abc import Callable
from typing import Any, Final

from .access import is_of_everybody

#: By what Python calls them, with where the path is.
_LOOKS: Final = frozenset({"open", "os.listdir", "os.scandir", "sqlite3.connect"})
#: And what changes something, with how many paths it takes.
_CHANGES: Final = {"os.remove": 1, "os.rename": 2, "os.mkdir": 1, "os.rmdir": 1, "os.truncate": 1,
                   "os.chmod": 1}  # fmt: skip
_WRITES: Final = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC
_MOST: Final = 200


class Notices:
    """For this process, from now on until it ends. There is no way to stop watching."""

    def __init__(self, limits: dict[str, Any]) -> None:
        self._hidden = limits["hidden"]
        self._shown = tuple(path for path, _ in limits.get("shown") or ())
        self._picked = limits.get("picked") or {}
        self._config = (limits.get("folder") or [limits.get("alone_in")])[0]
        #: Where Home Assistant looks for something, and will not find what is put here.
        self._looked_at = f"{self._config}/"
        #: The parts without a pattern, for a quick look at whether a path is of interest at all.
        self._begins = tuple({p.partition("*")[0] for p in self._hidden} | {"/dev/"})
        self._told: dict[tuple[str, bool], None] = {}
        self._tell: Callable[[str, bool], None] | None = None
        sys.addaudithook(self._look)
        self._ask_before()

    def begin(self, tell: Callable[[str, bool], None]) -> None:
        self._tell = tell
        for path, write in list(self._told):
            tell(path, write)

    def _ask_before(self) -> None:
        """Many look whether a file is there before they open it, and nobody is told of that. And
        one that is shown to it by itself cannot be replaced by another one, which is how many save
        a file: what is in the new one goes into it instead."""
        stat, singles = os.stat, {p for p in self._shown if os.path.isfile(p)}

        @functools.wraps(stat)
        def ask(path: Any, *args: Any, **more: Any) -> os.stat_result:
            try:
                return stat(path, *args, **more)
            except FileNotFoundError:
                if self._config is not None and "dir_fd" not in more:
                    self._look_at(path, False)
                raise

        def into(replace: Callable[..., None]) -> Callable[..., None]:
            @functools.wraps(replace)
            def replaced(src: Any, dst: Any, **more: Any) -> None:
                try:
                    return replace(src, dst, **more)
                except OSError as err:
                    there = os.path.abspath(os.fsdecode(dst)) if not more else None
                    if err.errno not in (errno.EBUSY, errno.EXDEV) or there not in singles:
                        raise
                with open(src, "rb") as new, open(dst, "r+b") as old:
                    data = new.read()
                    old.write(data)
                    old.truncate()
                os.unlink(src)

            return replaced

        for known in (os.supports_dir_fd, os.supports_fd, os.supports_follow_symlinks):
            if stat in known:
                known.add(ask)
        os.stat = ask  # type: ignore[assignment]
        os.replace, os.rename = into(os.replace), into(os.rename)

    def _look(self, event: str, args: tuple) -> None:
        if event in _LOOKS:
            write = event == "open" and isinstance(args[2], int) and bool(args[2] & _WRITES)
            self._look_at(args[0], write)
        elif (paths := _CHANGES.get(event)) is not None:
            for path in args[:paths]:
                self._look_at(path, True)

    def _look_at(self, what: Any, write: bool) -> None:
        if not isinstance(what, (str, bytes, os.PathLike)):
            return  # something that is open already
        try:
            path = os.path.abspath(os.fsdecode(what))
            news = self._is_refused(path, write) and (path, write) not in self._told
            if news and len(self._told) < _MOST:
                self._told[path, write] = None
                if self._tell is not None:
                    self._tell(path, write)
        except Exception:  # whatever is wrong with it, opening it will tell
            return

    def _is_refused(self, path: str, write: bool) -> bool:
        if path.startswith(self._begins):
            if path.startswith("/dev/"):
                return not os.path.exists(path)
            if any(path == p or path.startswith(p + "/") for p in self._shown):
                return write and not os.access(path, os.W_OK)
            for pattern in self._hidden:
                if path.startswith(pattern + "/") or fnmatch.fnmatchcase(path, pattern):
                    return write or path not in self._picked
        if self._config is not None and path.startswith(self._looked_at):
            if any(path == p or path.startswith(p + "/") for p in self._shown):
                return write and not os.access(path if os.path.exists(path) else
                                               os.path.dirname(path), os.W_OK)  # fmt: skip
            if not write:
                # There is no telling from here what the one that others share has. The other side
                # looks there.
                return not os.path.exists(path)
            name = path[len(self._looked_at) :].split("/")[0]
            return name != "psm_isolated" and (
                is_of_everybody(name) or not os.path.isdir(os.path.dirname(path))
            )
        if write:
            return "/__pycache__/" not in path and not (
                os.access(path, os.W_OK) or (
                    not os.path.exists(path) and os.access(os.path.dirname(path), os.W_OK))
            ) and os.path.isdir(os.path.dirname(path))  # fmt: skip
        return False
