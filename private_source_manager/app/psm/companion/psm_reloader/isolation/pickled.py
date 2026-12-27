"""What stored data may call while it is loaded.

Python's own format for storing objects, pickle, is a list of orders: whoever loads it calls what it
names, and with what it says. So a file from somewhere, or an answer of a server, can start a
program in an extension that means no harm, and there is no word of that in its code.

Python asks about each name before it is looked up, whichever library does the loading. Here it gets
a no, but for what is only data, for the classes and functions of the extension and of its packages,
and for what somebody has allowed. That is no protection from the extension itself. It could call
all of that without any detour, and there is ``confine`` for it."""

from __future__ import annotations

import _compat_pickle
import copyreg
import enum
import importlib
import os
import pickle
import socket
import stat
import sys
import types
import zoneinfo
from collections.abc import Callable
from typing import Any, Final

_NO_MORE_THAN_DATA: Final[dict[str, frozenset[str]]] = {
    "builtins": frozenset(
        {"Ellipsis", "NotImplemented", "bool", "bytearray", "bytes", "complex", "dict", "enumerate",
         "float", "frozenset", "int", "iter", "list", "object", "range", "reversed", "set", "slice",
         "str", "tuple", "zip"}
    ),
    "_codecs": frozenset({"encode"}),
    "array": frozenset({"_array_reconstructor", "array"}),
    "collections": frozenset(
        {"ChainMap", "Counter", "OrderedDict", "UserDict", "UserList", "UserString", "defaultdict",
         "deque"}
    ),
    "copyreg": frozenset({"__newobj__", "__newobj_ex__", "_reconstructor"}),
    "datetime": frozenset({"date", "datetime", "time", "timedelta", "timezone", "tzinfo"}),
    "decimal": frozenset({"Context", "Decimal"}),
    "email.header": frozenset({"Header"}),
    "email.message": frozenset({"EmailMessage", "Message"}),
    "fractions": frozenset({"Fraction"}),
    "functools": frozenset({"partial"}),  # of what has been looked up before
    "http.cookiejar": frozenset({"Cookie", "CookieJar", "DefaultCookiePolicy", "LWPCookieJar",
                                 "MozillaCookieJar"}),
    "http.cookies": frozenset({"BaseCookie", "Morsel", "SimpleCookie"}),
    "io": frozenset({"BytesIO", "StringIO"}),
    "_io": frozenset({"BytesIO", "StringIO"}),
    "ipaddress": frozenset({"IPv4Address", "IPv4Interface", "IPv4Network", "IPv6Address",
                            "IPv6Interface", "IPv6Network"}),
    **dict.fromkeys(("pathlib", "pathlib._local"),
                    frozenset({"Path", "PosixPath", "PurePath", "PurePosixPath",
                               "PureWindowsPath"})),
    "random": frozenset({"Random"}),
    "re": frozenset({"_compile"}),
    "statistics": frozenset({"NormalDist"}),
    "string": frozenset({"Template"}),
    "time": frozenset({"struct_time"}),
    "types": frozenset({"MappingProxyType", "SimpleNamespace"}),
    "urllib.parse": frozenset({"DefragResult", "ParseResult", "SplitResult"}),
    "uuid": frozenset({"UUID"}),
    "xml.etree.ElementTree": frozenset({"Element"}),
    "zoneinfo": frozenset({"ZoneInfo"}),
}  # fmt: skip
#: Nobody is offered to allow anything in these. Whatever wants that is no data.
_NEVER: Final = frozenset(
    {"_ctypes", "_posixsubprocess", "asyncio", "bdb", "builtins", "cProfile", "code", "codecs",
     "codeop", "concurrent", "ctypes", "gc", "homeassistant", "imp", "importlib", "inspect",
     "marshal", "multiprocessing", "nt", "operator", "os", "pdb", "pickle", "pkgutil", "posix",
     "profile", "pty", "pydoc", "runpy", "shutil", "signal", "site", "socket", "subprocess", "sys",
     "threading", "timeit", "trace", "types", "webbrowser", "zipimport"}
)  # fmt: skip


def can_be_allowed(name: str) -> bool:
    return name.partition(".")[0] not in _NEVER


def _is_everybodys(module: str) -> bool:
    top = module.partition(".")[0]
    return top in sys.stdlib_module_names or top == "homeassistant"


def _as_now(module: str, name: str) -> tuple[str, str]:
    """What was called something else when that was stored, by its name of today."""
    if (module, name) in _compat_pickle.NAME_MAPPING:
        return _compat_pickle.NAME_MAPPING[module, name]
    return _compat_pickle.IMPORT_MAPPING.get(module, module), name


def _look_up(module: str, name: str) -> Any:
    """The way in which it would be looked up next."""
    if module not in sys.modules:
        importlib.import_module(module)
    found: Any = sys.modules[module]
    for part in name.split("."):
        found = getattr(found, part)
        if isinstance(found, types.ModuleType):
            break  # and from there it could go on to anything
    return found


def _is_data(module: str, name: str) -> bool:
    """Of Python's own and of Home Assistant's."""
    if name in _NO_MORE_THAN_DATA.get(module, ()):
        return True
    found = getattr(sys.modules.get(module), name, None)  # so nothing by way of something else
    if not isinstance(found, type) or found.__module__ != module:
        return False
    return module.startswith("homeassistant.") or issubclass(found, (enum.Enum, BaseException))


def refused(module: str, name: str, allowed: frozenset[str]) -> str | None:
    """The name of what is not to be called. None if it may be."""
    if f"{module}.{name}" in allowed:
        return None
    module, name = _as_now(module, name)
    if (asked := f"{module}.{name}") in allowed:
        return None
    if _is_everybodys(module):
        return None if _is_data(module, name) else asked
    try:
        found = _look_up(module, name)
    except Exception:
        return None  # whoever loads it will find that out as well, and say so
    if isinstance(found, types.ModuleType):
        return asked
    where, what = getattr(found, "__module__", None), getattr(found, "__qualname__", "")
    if not callable(found) or not isinstance(where, str) or not _is_everybodys(where):
        return None
    # Something of Python's that a library has under a name of its own.
    real = f"{where}.{what}"
    return None if real in allowed or _is_data(where, what) else real


def store_plainly() -> None:
    """A time zone is stored as a call of ``getattr``, which leads anywhere. It can do without."""

    def reduce(zone: zoneinfo.ZoneInfo) -> tuple[Any, ...]:
        return (zoneinfo.ZoneInfo, (zone.key,)) if zone.key else zone.__reduce__()

    copyreg.pickle(zoneinfo.ZoneInfo, reduce)


def _is_from_its_own() -> bool:
    """Whether this is what one of its processes has just told another. They name each other what to
    call, that is what these messages are for, and nobody else can write into a pipe."""
    frame = sys._getframe(1)
    while frame is not None:
        module = frame.f_globals.get("__name__", "")
        if module == "multiprocessing.queues":
            return True
        if module == "multiprocessing.connection":
            handle = getattr(frame.f_locals.get("self"), "_handle", None)
            return isinstance(handle, int) and _stays_here(handle)
        if module not in _ON_THE_WAY:
            return False
        frame = frame.f_back
    return False


def _stays_here(handle: int) -> bool:
    """No connection to somewhere else, for these can be had by the same means."""
    if stat.S_ISFIFO(os.fstat(handle).st_mode):
        return True
    try:
        with socket.socket(fileno=os.dup(handle)) as same:
            return same.family == socket.AF_UNIX and not same.getsockname()
    except OSError:
        return False


#: What is called between those two and here.
_ON_THE_WAY: Final = frozenset(
    {__name__, __name__.replace("pickled", "notice"), "pickle", "multiprocessing.reduction"}
)


class Guard:
    """For this process. ``tell`` hears of each name that was refused."""

    def __init__(self, allowed: list[str], tell: Callable[[str], None]) -> None:
        self._allowed, self._tell = frozenset(allowed), tell
        store_plainly()

    def look(self, module: Any, name: Any) -> None:
        """Before anything of that name is looked up. What it raises comes out of the loading."""
        what = refused(str(module), str(name), self._allowed)
        if what is not None and not _is_from_its_own():
            self._tell(what)
            raise pickle.UnpicklingError(
                f"This data wants to call {what} while it is loaded, which stored data may not"
            )
