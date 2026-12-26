"""What an extension wanted of files and devices, and the system did not let it have.

The system only says no: to a program that is a file that is empty, or not there. So its own
process looks at what it is about to open, and tells Home Assistant if that is something it will
not get. That is for the user to know and to decide on, and keeps nobody from anything: what does is
in ``confine``. What it does by way of other programs or C is not seen."""

from __future__ import annotations

import fnmatch
import os
import sys
from collections.abc import Callable
from typing import Any, Final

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
        self._config = (limits.get("folder") or [None])[0]
        #: The parts without a pattern, for a quick look at whether a path is of interest at all.
        self._begins = tuple({p.partition("*")[0] for p in self._hidden} | {"/dev/"})
        self._told: dict[tuple[str, bool], None] = {}
        self._tell: Callable[[str, bool], None] | None = None
        sys.addaudithook(self._look)

    def begin(self, tell: Callable[[str, bool], None]) -> None:
        self._tell = tell
        for path, write in list(self._told):
            tell(path, write)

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
        if write:
            return "/__pycache__/" not in path and not (
                os.access(path, os.W_OK) or (
                    not os.path.exists(path) and os.access(os.path.dirname(path), os.W_OK))
            ) and os.path.isdir(os.path.dirname(path))  # fmt: skip
        # In a folder of its own there is no telling what the one that others share would have.
        return self._config is not None and path.startswith(self._config + "/") and (
            not os.path.exists(path)
        )  # fmt: skip
