"""What an extension wanted of files and devices, and the system did not let it have.

The system only says no: to a program that is a file that is empty, or not there. So its own
process looks at what it is about to open, and tells Home Assistant if that is something it will
not get. That is for the user to know and to decide on, and keeps nobody from anything: what does is
in ``confine``. What it does by way of other programs or C is not seen.

The same goes for code that was compiled, which the system does not run unless somebody has allowed
it. And what stored data may call is decided here, see ``pickled``."""

from __future__ import annotations

import ctypes
import errno
import fnmatch
import functools
import os
import sys
import threading
from collections.abc import Callable
from typing import Any, Final

from .access import is_of_everybody
from .packages import IN_MEMORY
from .pickled import Guard

#: By what Python calls them, with where the path is.
_LOOKS: Final = frozenset({"open", "os.listdir", "os.scandir", "sqlite3.connect"})
#: And what changes something, with how many paths it takes.
_CHANGES: Final = {"os.remove": 1, "os.rename": 2, "os.mkdir": 1, "os.rmdir": 1, "os.truncate": 1,
                   "os.chmod": 1}  # fmt: skip
#: And what runs something, with where the path is.
_RUNS: Final = {"import": 1, "ctypes.dlopen": 0, "subprocess.Popen": 0, "os.exec": 0,
                "os.posix_spawn": 0}  # fmt: skip
#: What it was about to do with something, if it was not to read or to write it.
RUN, LOAD = "run", "load"
_WRITES: Final = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC
_MOST: Final = 200


def _look_at_callbacks(tell: Callable[[], None]) -> None:
    """For a function of Python's that is called from C, ``ctypes`` puts some code together in
    memory, unless it was built to do without. The system says no to that, and Python only says that
    there is no memory left."""

    def telling(make: Callable[..., type]) -> Callable[..., type]:
        @functools.wraps(make)
        def factory(*args: Any, **more: Any) -> type:
            kind = make(*args, **more)
            if "__new__" not in vars(kind):
                kind.__new__ = staticmethod(new)
            return kind

        return factory

    def new(cls: type, *args: Any, **more: Any) -> Any:
        try:
            return ctypes._CFuncPtr.__new__(cls, *args, **more)
        except MemoryError:
            tell()
            raise

    ctypes.CFUNCTYPE, ctypes.PYFUNCTYPE = telling(ctypes.CFUNCTYPE), telling(ctypes.PYFUNCTYPE)


class Notices:
    """For this process, from now on until it ends. There is no way to stop watching."""

    def __init__(self, limits: dict[str, Any]) -> None:
        self._hidden = limits["hidden"]
        self._shown = tuple(path for path, _ in limits.get("shown") or ())
        self._picked = limits.get("picked") or {}
        self._unread = limits.get("unread") or {}
        self._guard = Guard(limits.get("loads") or [], lambda name: self._say(name, LOAD))
        self._config = (limits.get("folder") or [limits.get("alone_in")])[0]
        #: Where Home Assistant looks for something, and will not find what is put here.
        self._looked_at = f"{self._config}/"
        #: The parts without a pattern, for a quick look at whether a path is of interest at all.
        self._begins = tuple({p.partition("*")[0] for p in self._hidden} | {"/dev/"})
        self._told: dict[tuple[str, bool | str], None] = {}
        self._tell: Callable[[str, bool | str], None] | None = None
        self._here = threading.local()
        sys.addaudithook(self._look)
        self._ask_before()
        if not limits.get("in_memory"):
            _look_at_callbacks(lambda: self._say(IN_MEMORY, RUN))

    def begin(self, tell: Callable[[str, bool | str], None]) -> None:
        self._tell = tell
        for what, how in list(self._told):
            tell(what, how)

    def _say(self, what: str, how: bool | str) -> None:
        if (what, how) not in self._told and len(self._told) < _MOST:
            self._told[what, how] = None
            if self._tell is not None:
                self._tell(what, how)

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
        elif (at := _RUNS.get(event)) is not None:
            what = args[at] if self._unread else None
            if isinstance(what, (str, bytes, os.PathLike)) and (
                whose := self._unread.get(os.path.realpath(os.fsdecode(what)))
            ):
                self._say(whose, RUN)
        elif event == "pickle.find_class":
            self._guard.look(*args)

    def _look_at(self, what: Any, write: bool) -> None:
        if not isinstance(what, (str, bytes, os.PathLike)) or getattr(self._here, "busy", False):
            return  # something that is open already, or what we look at ourselves
        self._here.busy = True
        try:
            path = os.path.abspath(os.fsdecode(what))
            if path in self._unread:
                if path.endswith((".pyc", ".pyo")):
                    self._say(self._unread[path], RUN)
            elif self._is_refused(path, write):
                self._say(path, write)
        except Exception:  # whatever is wrong with it, opening it will tell
            return
        finally:
            self._here.busy = False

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
