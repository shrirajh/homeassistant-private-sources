"""Python objects across a process boundary.

Both ends hold a ``Link`` over one socket. What crosses is copied if nobody could tell (immutable
values, and mutable ones that nobody else holds), and is otherwise a reference: a proxy of a class
made for it, with the special methods the real one has, that reports the real ``__class__``, comes
back as the very same object, and is the same proxy every time it arrives. Functions arrive as real
functions, and ``async def`` ones as real ``async def`` ones, since callers look at that.

Three rules carry the isolation:

* The guest may block on the host. The host never waits for the guest without a deadline, and a
  guest that misses it is killed. Where nobody looks at what a callback returns, the host does not
  wait at all.
* While the guest waits, it serves what the host asks *as part of that same call*, and nothing
  else. So a callback into the caller works, and unrelated code does not run in between two
  statements that have no ``await`` between them. The host, while it waits, also serves whatever
  the guest is standing still for: both may have begun to ask at the same moment, and then one of
  them has to give way.
* Permissions are looked at by the host, on every access. The guest owns its own process, so
  nothing checked in there means anything."""

from __future__ import annotations

import asyncio
import contextlib
import copy
import dataclasses
import datetime as dt
import decimal
import enum
import functools
import importlib
import inspect
import itertools
import logging
import os
import pathlib
import select
import socket
import ssl
import struct
import sys
import threading
import time
import traceback
import types
import uuid
import weakref
import zoneinfo
from collections import deque
from collections.abc import Awaitable, Callable, Mapping, MappingView, Sequence, Set
from typing import Any, Final

import msgpack

from .tls import forget_errors

__all__ = ["GuestLost", "Link", "Policy", "RemoteError", "is_remote"]


_LOGGER = logging.getLogger(__name__)


class GuestLost(ConnectionError):
    """The process an object lived in is gone, or was ended for not answering."""


class RemoteError(Exception):
    """An exception of a class that does not exist on this side."""


# What a value is, where msgpack has no word for it. Every list on the wire begins with one.
(
    _TUPLE,
    _LIST,
    _DICT,
    _SET,
    _FROZENSET,
    _MINE,
    _YOURS,
    _MEMBER,
    _ENUM,
    _NAMED,
    _RECORD,
    _SMALL,
    _BIG,
    _PROXYMAP,
    _ERROR,
    _SINGLETON,
    _ADAPTED,
    _KIND,
    _COROUTINE,
    _HELD,
) = range(20)

# Frames: [kind, id, chain, ...]
_CALL, _ACALL, _POST, _OK, _FAIL, _CANCEL, _RELEASE, _PING, _PONG, _NEWS, _MEANS = range(11)

# What is asked of an object.
_GET, _SET_, _DEL, _INVOKE, _INVOKE_MEMBER, _SPECIAL, _IMPORT, _CONTENTS, _WHOLE = range(9)

#: Entries, beyond which a dict or list is asked for one at a time.
_LARGE: Final = 500
#: Seconds.
_SPIN: Final = 0.00005
#: Times something is asked for before it is sent along without being asked for.
_OFTEN: Final = 20
#: What may go along with an object as it is.
_SIMPLE: Final = (str, int, float, bool, bytes)
#: These go over as they are, whatever is in them.
_AS_IT_IS: Final = frozenset({str, float, bool, bytes, type(None)})
_ALWAYS: Final = frozenset({"user", "data", "options"})

_SPECIALS: Final = (
    "__len__", "__getitem__", "__setitem__", "__delitem__", "__contains__", "__iter__",
    "__next__", "__reversed__", "__call__", "__enter__", "__exit__", "__bool__", "__int__",
    "__float__", "__index__", "__str__", "__repr__", "__eq__", "__ne__", "__lt__", "__le__",
    "__gt__", "__ge__", "__add__", "__radd__", "__iadd__", "__sub__", "__rsub__", "__mul__",
    "__rmul__", "__truediv__", "__floordiv__", "__mod__", "__or__", "__ror__", "__ior__",
    "__and__", "__xor__", "__neg__", "__abs__", "__format__", "__fspath__", "__bytes__",
    "__divmod__", "__pow__", "__round__",
)  # fmt: skip
_ASYNC_SPECIALS: Final = ("__aenter__", "__aexit__", "__anext__")

_SMALL_TYPES: Final[dict[type, tuple[int, Callable, Callable]]] = {
    dt.datetime: (0, dt.datetime.isoformat, dt.datetime.fromisoformat),
    dt.date: (1, dt.date.isoformat, dt.date.fromisoformat),
    dt.time: (2, dt.time.isoformat, dt.time.fromisoformat),
    dt.timezone: (
        13,
        lambda v: v.utcoffset(None).total_seconds(),
        lambda v: dt.timezone(dt.timedelta(seconds=v)),
    ),
    zoneinfo.ZoneInfo: (14, str, zoneinfo.ZoneInfo),
    dt.timedelta: (3, lambda v: [v.days, v.seconds, v.microseconds], lambda v: dt.timedelta(*v)),
    uuid.UUID: (4, str, uuid.UUID),
    decimal.Decimal: (5, str, decimal.Decimal),
    pathlib.PosixPath: (6, str, pathlib.Path),
    pathlib.PurePosixPath: (7, str, pathlib.PurePosixPath),
    complex: (8, lambda v: [v.real, v.imag], lambda v: complex(*v)),
    range: (9, lambda v: [v.start, v.stop, v.step], lambda v: range(*v)),
    slice: (10, lambda v: [v.start, v.stop, v.step], lambda v: slice(*v)),
    types.EllipsisType: (11, lambda _v: None, lambda _v: ...),
    types.NotImplementedType: (12, lambda _v: None, lambda _v: NotImplemented),
}
#: What only has other things in it. Whoever may look at one may look through it.
_HOLDERS: Final = (dict, list, set, frozenset, tuple, deque)
#: Names by which one of those is looked at. All others are taken to change it.
LOOKS: Final = frozenset(
    {"copy", "count", "difference", "fromkeys", "get", "index", "intersection", "isdisjoint",
     "issubset", "issuperset", "items", "keys", "maxlen", "symmetric_difference", "union",
     "values"}
)  # fmt: skip
_CHANGING: Final = frozenset({"__setitem__", "__delitem__", "__iadd__", "__ior__", "__iand__",
                              "__isub__", "__imul__", "__ixor__"})  # fmt: skip
_GONE_THROUGH: Final = (Mapping, MappingView, Sequence, Set)
#: What tells of all that is in something at once.
_SUMMED_UP: Final = frozenset({"__len__", "__str__", "__repr__", "__format__"})
#: Bytes in one message. Larger than anything that makes sense, and smaller than memory.
_LARGEST: Final = 64 << 20

_CONTAINERS: Final = (
    dict, list, set, tuple, frozenset, deque, type({}.keys()), type({}.values()), type({}.items()),
)  # fmt: skip
_SMALL_BACK: Final = {code: back for code, _to, back in _SMALL_TYPES.values()}


def _kind_of(function: Any) -> str:
    """How something callable wants to be called: ``c`` awaited, ``b`` a callback, ``s`` plainly."""
    inner = function
    while isinstance(inner, functools.partial):
        inner = inner.func
    if inspect.iscoroutinefunction(inner):
        return "c"
    return "b" if getattr(inner, "_hass_callback", False) is True else "s"


# ------------------------------------------------------------------- permissions --


#: How the guest has come by something of the host's. What it was handed, as an argument or an
#: answer, is for it to call. What came as an argument is also for it to change. And what it has
#: only found, by looking into something else, is for neither.
CALLS, CHANGES = 1, 2
#: On the way out: it is the extension itself that has said this before, or the user has to it.
SAID: Final = 4
GIVEN: Final = CALLS | CHANGES


class _Unsaid:
    """In the text of a list, for something that is not to say what is in it."""

    def __init__(self, kind: type) -> None:
        self._text = f"<{kind.__module__}.{kind.__qualname__} object>"

    def __repr__(self) -> str:
        return self._text


class Policy:
    """What the guest may do with what it can reach. Looked at by the host only.

    This one keeps Python's own machinery out of reach: from a function there is a way to its
    globals, and from there to everything, so it ends here whatever else is allowed. ``modules``
    are the ones it may import from the host, ``patch`` whether it may replace what is in them,
    and ``hidden`` names attributes by the class they belong to, as ``"HomeAssistant.auth"``."""

    _MACHINERY = (
        types.CodeType, types.FrameType, types.TracebackType, types.CellType,
    )  # fmt: skip
    _HARMLESS = frozenset({"__name__", "__qualname__", "__module__", "__doc__"})

    def __init__(
        self, *, modules: tuple[str, ...] = (), without: tuple[str, ...] = (), patch: bool = False,
        hidden: frozenset[str] = frozenset(), only: dict[str, frozenset[str]] | None = None,
    ) -> None:  # fmt: skip
        #: Parts of ``modules`` that are not to be had after all.
        self._without = without
        #: Classes of which nothing but these attributes is to be had.
        self._only = only or {}
        self._modules = modules
        self._patch = patch
        self._hidden = hidden

    #: Whether something is kept from it that it is not to know of either.
    filters = False
    #: Added to names that are asked for and are not there for it. Taken off again on the way back.
    phantom = ""

    def hides(self, value: Any, words: bool) -> bool:
        """Whether this is to be left out of what it is given."""
        return False

    def said(self, text: Any) -> Any:
        """A text that something was made into."""
        return text

    def speaks(self, value: Any) -> bool:
        """Whether its text may be part of another. What it is made of can be anything."""
        return True

    def shown(self, owner: Any, name: str, value: Any) -> Any:
        """What an attribute is to be, for one that it may ask for."""
        return value

    def instead(self, owner: Any, name: str) -> str:
        """The name of what is to run in place of this. All that the guest calls runs in the loop,
        and one that is for threads would wait there for the loop, and so for itself."""
        return name

    def elsewhere(self, function: Any) -> Callable[[Callable], Awaitable] | None:
        """What runs this one, if it is not for the loop to do."""
        return None

    def says(self, value: Any, words: bool) -> bool:
        """Whether names in there are to be gone through, for one that is copied whole."""
        return words

    def told(self, args: Any, more: dict[str, Any]) -> tuple[Any, dict[str, Any]] | None:
        """What it is called with by the host. None if it is not to hear of it."""
        return args, more

    def unknown(self, args: list) -> list:
        """What it looks up in a dict or list, if there may be something that it does not see."""
        return args

    def quiet(self) -> Policy:
        """The same, for what nobody has asked for. One that keeps a record does not of that."""
        return self

    def attribute(self, owner: Any, name: str, *, change: bool = False) -> None:
        if name.startswith("__") and name.endswith("__") and name not in self._HARMLESS:
            if not change:
                there(owner, name)
            raise PermissionError(f"{name} is not available across the boundary")
        for cls in type(owner).__mro__:
            if f"{cls.__name__}.{name}" in self._hidden or (
                (some := self._only.get(cls.__name__)) is not None and (change or name not in some)
            ):
                raise PermissionError(f"This extension has no permission for {cls.__name__}.{name}")
        if change and isinstance(owner, (types.ModuleType, type)) and not self._patch:
            raise PermissionError(f"This extension may not patch {owner.__name__}")

    def value(self, found: Any) -> Any:
        if isinstance(found, self._MACHINERY):
            raise PermissionError(f"{type(found).__name__} objects stay where they are")
        if isinstance(found, types.ModuleType):
            self.module(found.__name__)
        return found

    def module(self, name: str) -> None:
        def within(some: tuple[str, ...]) -> bool:
            return any(name == m or name.startswith(m + ".") for m in some)

        if not within(self._modules) or within(self._without):
            raise PermissionError(f"This extension has no permission for the module {name}")

    def alike(self, owner: Any) -> bool:
        """Whether ``attribute`` says the same of every other one of this class, as long as all of
        them have the same attributes."""
        return False

    def touch(self, owner: Any) -> None:
        """Before something is done with an object itself: called, looked into, gone through."""

    def function(self, module: str, name: str) -> Any:
        """Something out of a module that the guest names."""
        self.module(module)
        return self.value(getattr(importlib.import_module(module), name))

    def kind(self, cls: type) -> None:
        """A class that the guest names, and hands to something of the host's."""

    def call(self, owner: Any, name: str, args: list, more: dict[str, Any]) -> None:
        """A method of something of the host's. May put something else in place of ``args``. Without
        an owner it is a function, and ``name`` is that itself."""

    def invoke(self, function: Any, given: int) -> None:
        """Before something is called. ``given`` says how the guest has come by it."""
        self.touch(function)

    def special(self, owner: Any, name: str) -> None:
        """Before one of Python's own names is used on an object, as in ``owner[1]``."""

    def answers(self, owner: Any, name: str) -> int:
        """What the guest may do with the answer of a method. It was made or looked up for it."""
        return CALLS

    def change(self, holder: Any, given: int) -> None:
        """Before something is changed in a dict, a list or the like."""

    def given_by(self, owner: Any, name: str) -> int:
        """What the guest may do with what it has just read from an object."""
        return GIVEN

    def back(self, value: Any, given: int) -> Any:
        """Something of the host's that the guest hands to the host. That will act upon it with its
        own rights, so this may be the place to put something else there."""
        return value

    def handed(self, owner: Any, name: str, method: Any) -> Any:
        """A method that the guest hands over by its name. Nobody asks again when it is called."""
        return method

    def within(self, value: Any, function: Any) -> None:
        """Something of the host's in a dict, list or the like that the guest has made, and gives to
        this function."""


def there(owner: Any, name: str) -> None:
    """Raise AttributeError if there is no such thing. Much code asks for what may not be there,
    and goes on without it, which it would not do if it were refused."""
    nothing = object()
    if inspect.getattr_static(owner, name, nothing) is nothing and not hasattr(
        type(owner), "__getattr__"
    ):
        raise AttributeError(f"{type(owner).__name__!r} object has no attribute {name!r}")


class _Anything(Policy):
    """What the guest applies to the host: nothing. It is the host's to use."""

    def attribute(self, owner: Any, name: str, *, change: bool = False) -> None: ...
    def value(self, found: Any) -> Any:
        return found

    def module(self, name: str) -> None: ...
    def invoke(self, function: Any, given: int) -> None: ...
    def function(self, module: str, name: str) -> Any:
        return getattr(importlib.import_module(module), name)

    def call(self, owner: Any, name: str, args: list, more: dict[str, Any]) -> None: ...


# ------------------------------------------------------------------------ proxies --


#: Of a plain dict or list, what only reads.
_READS: Final[dict[str, Callable]] = {
    "get": lambda c, *a: c.get(*a) if type(c) is dict else _no("get"),
    "keys": lambda c: c.keys(),
    "values": lambda c: c.values(),
    "items": lambda c: c.items(),
    "copy": lambda c: c.copy(),
    "index": lambda c, *a: c.index(*a),
    "count": lambda c, *a: c.count(*a),
    "__getitem__": lambda c, key: c[key],
    "__contains__": lambda c, key: key in c,
    "__len__": len,
}
_PLAIN: Final = (dict, list)
_PLAIN_KINDS: Final = (dict, list, set)


def _is_plain(value: Any) -> bool:
    """Those from a YAML file are of kinds that also know where they were written."""
    kind = type(value)
    return kind in _PLAIN or (isinstance(value, _PLAIN) and kind.__module__ == _WRITTEN)


_WRITTEN: Final = "annotatedyaml.objects"


def _no(name: str) -> Any:
    raise AttributeError(name)


class _Stays:
    """A dict, list or set that the guest gives an object of the host's to keep. It is to get that
    very one back, and not one that is the same."""

    def __init__(self, it: Any) -> None:
        self.it = it


class _Whole(_Stays):
    """An answer that is to be copied with everything in it."""


class _HeldDict(dict):
    """What the host has instead: a real one for it to use, that says whose it is."""

    __slots__ = ("__weakref__", "_psm_original")


class _HeldList(list):
    __slots__ = ("__weakref__", "_psm_original")


class _HeldSet(set):
    __slots__ = ("_psm_original",)


_HOLDS: Final[tuple[tuple[type, type], ...]] = (
    (dict, _HeldDict), (list, _HeldList), (set, _HeldSet),
)  # fmt: skip
#: What code that is written in C knows from the inside, and nothing else will do for it.
_KNOWN_TO_C: Final = (dict, list, set, frozenset, tuple)


def plain(value: Any) -> Any:
    """What is in a dict, list or set of the other side, as a real one, and what is in that as
    well. None if it is nothing of the kind."""
    kind = type(value)
    if not issubclass(kind, _Ref) or kind._psm_plain is None:
        return None
    return value._psm_link._ask(_WHOLE, value._psm_id)


def _copied_as(value: Any, inside: Any) -> Any:
    """In the class that it is over there, if there is one and it can be made like that."""
    cls = type(value)
    if (known := _class_of(cls)) in (None, cls._psm_plain):
        return inside
    try:
        return known(inside)
    except Exception:
        return inside


def _same(value: Any) -> Any:
    return value


def _is_words(value: Any) -> bool:
    if type(value) is dict:
        return all(type(k) is str and _is_words(v) for k, v in value.items())
    return value is None or type(value) in (bool, float, int, str)


def _make_error(cls: type[BaseException], args: tuple) -> BaseException | None:
    """One like theirs, without whatever its own class would do about it. But Python's part of it
    has to be whole: it reads some of what is in one without looking whether it is there."""
    pythons = next(c for c in cls.__mro__ if c.__module__ == "builtins")
    for given in (args, ()):
        with contextlib.suppress(Exception):
            made = pythons.__new__(cls, *given)
            pythons.__init__(made, *given)
            made.args = args
            return made
    return None


#: For stand-ins of dicts and the like, by the name that Python has for it.
_COPIES: Final[dict[str, Callable]] = {
    "__copy__": lambda self: _copied_as(
        self, self._psm_plain(self.items() if self._psm_plain is dict else self)
    ),
    "__deepcopy__": lambda self, memo: _copied_as(self, copy.deepcopy(plain(self), memo)),
    "__reduce_ex__": lambda self, _protocol: (_same, (_copied_as(self, plain(self)),)),
}


def _class_of(cls: type) -> type | None:
    """The nearest class that both sides have, so that isinstance() says what it would over there.

    Whoever asks for one has imported it. So nothing is imported to find out, for with a class can
    come half of Home Assistant, but it is looked at again when there is more."""
    if cls._psm_among != len(sys.modules):
        cls._psm_among = len(sys.modules)
        cls._psm_class = next(
            (c for m, q in cls._psm_bases
             if m in sys.modules and isinstance(c := _find(m, q), type)), None
        )  # fmt: skip
    return cls._psm_class


class _Ref:
    """Stands for an object on the other side."""

    __slots__ = ("__weakref__", "_psm_id", "_psm_link")

    def __getattribute__(self, name: str) -> Any:
        if name.startswith("_psm_"):
            return object.__getattribute__(self, name)
        cls = type(self)
        if name == "__class__":
            return _class_of(cls) or cls
        link = object.__getattribute__(self, "_psm_link")
        ref = object.__getattribute__(self, "_psm_id")
        kind = cls._psm_methods.get(name)
        if kind is not None:
            if name in _READS and (inside := link._contents(self)) is not None:
                return functools.partial(_READS[name], inside)
            return _member(link, self, ref, name, kind)
        if name in cls._psm_specials:  # somebody spells out what usually has a syntax for it
            return object.__getattribute__(self, name)
        facts = link._known.get(ref)
        if facts is not None and name in facts:
            return facts[name]
        return link._get(ref, name)

    def __setattr__(self, name: str, value: Any) -> None:
        if type(value) in _PLAIN_KINDS:
            value = _Stays(value)
        self._psm_link._ask(_SET_, self._psm_id, name, value)

    def __delattr__(self, name: str) -> None:
        self._psm_link._ask(_DEL, self._psm_id, name)

    def __hash__(self) -> int:
        return hash((id(self._psm_link), self._psm_id))

    def __dir__(self) -> list[str]:
        return sorted(type(self)._psm_methods)


class _MappingRef(_Ref):
    __slots__ = ()


class _SequenceRef(_Ref):
    __slots__ = ()


# ``match`` goes by a mark on the class. It gets there like this, and whatever is made of it has it.
Mapping.register(_MappingRef)
Sequence.register(_SequenceRef)


def _special(name: str) -> Callable:
    read = _READS.get(name)

    def call(self: Any, *args: Any) -> Any:
        link = self._psm_link
        if read is not None and (inside := link._contents(self)) is not None:
            return read(inside, *args)
        return link._ask(_SPECIAL, self._psm_id, name, args)

    call.__name__ = name
    return call


def _iterate(self: Any) -> Any:
    if (inside := self._psm_link._contents(self)) is not None:
        return iter(list(inside))
    # For a plain container this is all there is in it, fetched at once. Or else an iterator.
    found = self._psm_link._ask(_SPECIAL, self._psm_id, "__iter__", ())
    return iter(found) if type(found) is list else found


def _async_special(name: str) -> Callable:
    async def call(self: Any, *args: Any) -> Any:
        return await self._psm_link._ask_async(_SPECIAL, self._psm_id, name, args)

    call.__name__ = name
    return call


class _Stream:
    """What ``async for`` goes through. It asks for this without waiting, and what makes it may
    have something to do for it, so that is done along with the first step."""

    def __init__(self, over: Any) -> None:
        self._over, self._steps = over, None

    def __aiter__(self) -> Any:
        return self

    async def __anext__(self) -> Any:
        if self._steps is None:
            over = self._over
            self._steps = await over._psm_link._ask_async(_SPECIAL, over._psm_id, "__aiter__", ())
        return await self._steps.__anext__()


def _await(self: Any) -> Any:
    return self._psm_link._ask_async(_SPECIAL, self._psm_id, "__await__", ()).__await__()


def _equal(self: Any, other: Any) -> Any:
    return self is other or self._psm_link._ask(_SPECIAL, self._psm_id, "__eq__", (other,))


def _function(link: Link, kind: str, ask: tuple, name: str) -> Callable:
    """A real function that calls the one over there."""
    if kind == "c":

        async def remote(*args: Any, **kwargs: Any) -> Any:
            return await link._ask_async(*ask, args, kwargs)

    elif kind == "o":

        def remote(*args: Any, **kwargs: Any) -> None:
            link._post(*ask, args, kwargs)

    elif kind == "b":

        def remote(*args: Any, **kwargs: Any) -> Any:
            return link._ask_callback(*ask, args, kwargs)

        remote._hass_callback = True
    else:

        def remote(*args: Any, **kwargs: Any) -> Any:
            if link.closed and link._host and not args and not kwargs:
                return None  # as good as always something to be undone, and it is all gone
            return link._ask(*ask, args, kwargs)

    remote.__name__ = remote.__qualname__ = name
    remote._psm_link = link
    return remote


def _member(link: Link, owner: _Ref, ref: int, name: str, kind: str | Callable) -> Callable:
    if callable(kind):
        return functools.partial(kind, owner)
    made = _function(link, kind, (_INVOKE_MEMBER, ref, name), name)
    made._psm_member = (owner, name)  # and keeps its owner alive, as a bound method does
    return made


def _only_itself(value: Any) -> bool:
    """Whether a value has nothing but its identity: "not given", "not supported" and the like."""
    kind = type(value)
    if kind is object or kind.__name__ in ("sentinel", "Sentinel", "Undefined"):
        return True
    return _is_empty(kind) and not value.__dict__


@functools.cache
def _is_empty(kind: type) -> bool:
    return (
        kind.__module__ != "builtins"
        and kind.__mro__ == (kind, object)
        and bool(kind.__dictoffset__)
        and all(name.startswith("__") and name != "__call__" for name in vars(kind))
    )


#: Where these are, by what ``id`` says of them. They live as long as their modules.
_markers: dict[int, tuple[str, str]] = {}


def find_markers(importable: Callable[[str], bool]) -> None:
    """Look for all there are. Before a process is copied, for looking at everything writes to it:
    each object counts who has it."""
    for name, module in list(sys.modules.items()):
        if importable(name):
            for key, held in list(vars(module).items()):
                if _only_itself(held):
                    _markers.setdefault(id(held), (name, key))


def _call_of(function: Any, args: tuple) -> tuple:
    """How to ask for one of theirs to be called, whether it is a method or not."""
    if (member := getattr(function, "_psm_member", None)) is not None:
        return _INVOKE_MEMBER, member[0]._psm_id, member[1], args, {}
    return _INVOKE, function._psm_id, args, {}


def is_remote(value: Any) -> bool:
    return issubclass(type(value), _Ref) or hasattr(value, "_psm_link")


# --------------------------------------------------------------------------- link --


class _Export:
    __slots__ = ("count", "given", "key", "value")

    def __init__(self, value: Any, key: Any) -> None:
        self.value, self.key, self.count, self.given = value, key, 0, 0


class Link:
    """One end. Everything on it happens in the thread of the event loop it belongs to; other
    threads may use the proxies, and are passed through that one."""

    #: See ``_measure``.
    _counting: list[int] | None = None

    def __init__(
        self,
        sock: socket.socket,
        *,
        host: bool,
        policy: Policy | None = None,
        deadline: float | None = None,
        share: float = 0.005,
        importable: Callable[[str], bool] = lambda _module: False,
        nameable: Callable[[Any], bool] = lambda _thing: True,
        lost: Callable[[str], None] | None = None,
    ) -> None:
        self._sock = sock
        self._sealed = isinstance(sock, ssl.SSLSocket)
        sock.setblocking(False)
        if sock.family != getattr(socket, "AF_UNIX", None):
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        for option in (socket.SO_SNDBUF, socket.SO_RCVBUF):
            with contextlib.suppress(OSError):
                sock.setsockopt(socket.SOL_SOCKET, option, 1 << 20)
        self._host = host
        self._policy = policy or (Policy() if host else _Anything())
        self._sifts = host and self._policy.filters
        self._words = False
        #: Whether what was asked for last is for threads, so that its twin was taken.
        self._for_threads = False
        self._unasked = self._policy.quiet()
        self._deadline = deadline
        self._share = share
        self._importable = importable
        #: Whether the other side takes a class or function by its name, and does not come back
        #: here for it.
        self._nameable = nameable
        self._on_lost = lost
        self._loop = asyncio.get_running_loop()
        self._thread = threading.get_ident()
        self._ids = itertools.count(1 if host else 2, 2)
        self._poll = select.poll()
        self._poll.register(sock, select.POLLIN)

        self._in = bytearray()
        # Both are large, and to get and give back that much memory for each message can take longer
        # than all the rest of it.
        self._piece = memoryview(bytearray(1 << 18))
        self._packer = msgpack.Packer(autoreset=True)
        self._out = bytearray()
        #: What the numbers mean that the next message may have in it. It goes out before that.
        self._ahead = bytearray()
        self._writing = False
        self._frames: deque[list] = deque()
        #: What they have let go of while we stood still. A call that was put off may be for it.
        self._let_go: list[list] = []
        self._draining = False
        self._waiting: dict[int, Any] = {}
        self._tasks: dict[int, asyncio.Task] = {}
        #: The call being served now, if the other side is standing still for it.
        self._chain = 0

        self._exports: dict[int, _Export] = {}
        self._exported: dict[Any, int] = {}
        self._imports: weakref.WeakValueDictionary[int, Any] = weakref.WeakValueDictionary()
        self._received: dict[int, int] = {}
        self._dead: deque[tuple[int, int]] = deque()
        #: What the numbers of their classes mean: the description, and once it is needed, a class.
        self._types: dict[int, Any] = {}
        self._told: dict[type, int] = {}
        #: The same for enumerations.
        self._enums: dict[int, list] = {}
        self._told_enums: dict[type, int] = {}
        self.singletons: dict[str, Any] = {}
        self._records: dict[type, tuple[Callable, Callable]] = {}
        #: Classes the other side needs an object of its own for: how to describe one here, and,
        #: over there, what to make of the description.
        self._adapters: list[tuple[Callable[[Any], bool], str, Callable[[Any], Any]]] = []
        #: Whole families of classes that are copied, by rules of their own.
        self._kinds: dict[str, tuple[Callable[[type], bool], Callable, Callable]] = {}
        self._adapt: dict[str, Callable[[Any, Any], Any]] = {}
        self._adapted: weakref.WeakValueDictionary[int, Any] = weakref.WeakValueDictionary()
        #: Inside something that is copied as a whole.
        self._copying = False
        #: What the other side may do with what is sent to it now. See ``GIVEN``.
        self._giving = 0
        #: How deep in dicts and lists of the other side's we are, and what they are given to.
        self._within = 0
        self._called: Any = None
        #: What undoes a registration of the guest's, while it has not been undone.
        self.undo: set[Callable[[], Any]] = set()

        #: Where the host has stood still for the guest without being asked by it, and how often.
        self.waited: dict[tuple, tuple[int, str]] = {}
        #: Of our classes, what never changes and goes along with an object, and the methods that
        #: nobody waits for because they return nothing.
        self._facts: dict[type, tuple[str, ...]] = {}
        #: Those of which all that is listed there may be told, whichever one it is.
        self._settled: set[type] = set()
        self._one_way: dict[type, frozenset[str]] = {}
        #: Methods of theirs that are done over here, by where the class is and what it is called.
        self.here: dict[tuple[str, str], dict[str, Callable]] = {}
        #: And what came along with theirs, by reference.
        self._known: dict[int, dict[str, Any]] = {}
        #: Attributes that are asked for so often that they are sent along unasked.
        self._hot: dict[type, set[str]] = {}
        #: Does something with news that is to be known before anything else goes on.
        self.news: dict[str, Callable[..., None]] = {"facts": self._new_facts}
        #: What the guest has read since it last let anything happen. Reading it again would give
        #: the same: in one process nothing could have changed it either. None for the host.
        self._seen: dict[Any, Any] | None = None if host else {}
        self._large: set[int] = set()
        self._streak = 0
        self._spin = _SPIN if (os.cpu_count() or 1) > 1 else 0.0
        #: What the other side has asked of our objects, by class and name, and how often.
        self.asked: dict[tuple[type, str], int] = {}
        self.closed = ""
        #: Goes up with whatever comes from the other side.
        self.heard = 0
        #: Seconds of this side's event loop spent on the other side's requests.
        self.served = 0.0
        self._loop.add_reader(sock.fileno(), self._readable)

    # --- what crosses ---------------------------------------------------------

    def record(self, cls: type, take: Callable[[Any], tuple], make: Callable[..., Any]) -> None:
        """Copy instances of this class, by what ``take`` makes of them. On both sides."""
        self._records[cls] = (take, make)

    def kind(
        self, name: str, fits: Callable[[type], bool], take: Callable[[Any, type], tuple | None],
        make: Callable[..., Any],
    ) -> None:  # fmt: skip
        """Copy instances of every class that ``fits``. ``take`` may say None to one after all."""
        self._kinds[name] = (fits, take, make)

    def adapter(
        self, fits: Callable[[Any], bool], name: str, describe: Callable[[Any], Any]
    ) -> None:
        self._adapters.append((fits, name, describe))

    def adapts(self, name: str, make: Callable[[Any, Any], Any]) -> None:
        self._adapt[name] = make

    def facts(self, cls: type, *names: str) -> None:
        self._facts[cls] = names

    def one_way(self, cls: type, *names: str) -> None:
        self._one_way[cls] = frozenset(names)

    def _facts_of(self, value: Any) -> dict[str, Any] | None:
        kind = type(value)
        names = self._facts.get(kind)
        if names is None:
            names = ()
            if self._host and self._importable(kind.__module__ or ""):
                if dataclasses.is_dataclass(kind) and kind.__dataclass_params__.frozen:
                    names = tuple(f.name for f in dataclasses.fields(kind))
                elif (given := getattr(kind, "__attrs_attrs__", None)) is not None:
                    # One of these may have its own way of setting and be anything but frozen.
                    about = getattr(kind, "__attrs_props__", None)
                    frozen = getattr(about, "is_frozen", False)
                    names = tuple(a.name for a in given) if frozen else ()
            names = tuple(n for n in names if not n.startswith("_"))
            if names and self._policy.alike(value):
                # There may be thousands of these, and somebody asks for all of them at once.
                names = tuple(n for n in names if self._may_be_told(value, n))
                self._settled.add(kind)
            self._facts[kind] = names
        if not names:
            return None
        settled = kind in self._settled
        if settled and not self._sifts:
            found = {n: getattr(value, n, None) for n in names}
        else:
            found = {
                n: self._shown(value, n) for n in names if settled or self._may_be_told(value, n)
            }
        return {n: v for n, v in found.items() if v is None or type(v) in _SIMPLE or n in _ALWAYS}

    def _shown(self, owner: Any, name: str, missing: Any = None) -> Any:
        """An attribute as it would be if somebody asked for it, which nobody has."""
        found = getattr(owner, name, missing)
        if self._sifts and found is not missing:
            found = self._unasked.shown(owner, name, found)
            if type(found) is str and self._policy.hides(found, words=True):
                return None
        return found

    def _may_be_told(self, value: Any, name: str) -> bool:
        """What nobody has asked for is not to be told if asking would be refused."""
        try:
            self._unasked.attribute(value, name)
        except PermissionError:
            return False
        return True

    def _whole(self, values: Any) -> list:
        before, self._copying = self._copying, True
        try:
            return [self._box(v) for v in values]
        finally:
            self._copying = before

    def _is_hidden(self, value: Any) -> bool:
        kind = type(value)
        if kind in (bool, int, float, bytes, type(None)):
            return False
        return self._policy.hides(value, self._words)

    def _box(self, value: Any) -> Any:
        kind = type(value)
        if self._sifts:
            if kind is str and self._policy.phantom in value:
                return value.replace(self._policy.phantom, "")
            if self._is_hidden(value):
                return None
        if value is None or kind in (bool, str, float, bytes):
            return value
        if kind is int:
            return value if -(1 << 63) <= value < (1 << 64) else [_BIG, str(value)]
        if kind is _Whole:
            return self._copied(value.it)
        if kind is _Stays:
            return self._box(value.it) if self._host else self._held(value.it)
        if issubclass(kind, _Ref):
            if value._psm_link is self:
                return [_YOURS, value._psm_id]
            return self._export(value)
        if kind is types.FunctionType and value.__dict__.get("_psm_link") is self:
            if (member := value.__dict__.get("_psm_member")) is not None:
                return [_MEMBER, member[0]._psm_id, member[1]]
            return [_YOURS, value._psm_id]
        if kind is tuple:
            return [_TUPLE, *map(self._box, value)]
        if (small := _SMALL_TYPES.get(kind)) is not None:
            return [_SMALL, small[0], small[1](value)]
        if isinstance(value, enum.Enum) and self._shared(kind):
            # Several flags together, or none, have no name.
            which = value.value if isinstance(value, enum.Flag) else value.name
            if (known := self._told_enums.get(kind)) is None:
                known = self._explain(_ENUM, self._told_enums, kind, _about_enum(kind))
            return [_ENUM, known, which]
        if kind is frozenset:
            return [_FROZENSET, *map(self._box, value)]
        if kind is types.MappingProxyType:  # only to be read, and so is what is in it
            return [_PROXYMAP, *self._whole(x for pair in value.items() for x in pair)]
        if (there := getattr(value, "_psm_original", None)) is not None and there._psm_link is self:
            return [_YOURS, there._psm_id]
        if _only_itself(value) and (marker := self._marker(value)):
            return [_NAMED, *marker]
        for name, one in self.singletons.items():
            if value is one:
                return [_SINGLETON, name]
        if (how := self._records.get(kind)) is not None:
            before = self._words
            if self._sifts:
                self._words = self._policy.says(value, before)
            try:
                return [_RECORD, kind.__module__, kind.__qualname__, *self._whole(how[0](value))]
            finally:
                self._words = before
        if isinstance(value, BaseException):
            return self._box_error(value)
        if (named := getattr(value, "_psm_import", None)) is not None:
            return [_NAMED, *named]
        if isinstance(value, str) and not isinstance(value, enum.Enum):
            return str.__str__(value)
        if isinstance(value, enum.Enum) and isinstance(value, (str, int)):
            return value.value  # one the other side does not have, and equal to this
        for name, (fits, take, _make) in self._kinds.items():
            if not fits(kind):
                continue
            # The extension may have made a class of its own out of one of these.
            known = next((c for c in kind.__mro__ if fits(c) and self._shared(c)), None)
            if known is not None and (parts := take(value, known)) is not None:
                return [_KIND, name, known.__module__, known.__qualname__, *self._whole(parts)]
        if isinstance(value, tuple) and hasattr(kind, "_fields") and self._shared(kind):
            return [_RECORD, kind.__module__, kind.__qualname__, *map(self._box, value)]
        for fits, name, describe in self._adapters:
            if fits(value):
                return [_ADAPTED, name, self._export(value), self._copied(describe(value))]
        if kind is types.CoroutineType:
            # A task can only be made of a real one, so there will be one that awaits this.
            async def awaited() -> Any:
                return await value

            awaited.__name__ = awaited.__qualname__ = value.__qualname__
            return [_COROUTINE, self._export(awaited)]
        if not self._host and kind is types.GeneratorType:
            return [_LIST, *map(self._box, value)]  # it is gone through once, so why not here
        # The host is not to come back for the contents: that would be waiting for the guest.
        if (not self._host or self._copying) and kind in _PLAIN_KINDS:
            return self._copy(value)
        if not self._host and isinstance(value, _PLAIN_KINDS):
            return self._held(value)  # of a class of its own, with whatever else it has to it
        if (
            (isinstance(value, type) or kind is types.FunctionType)
            and self._shared(value)
            and (self._host or self._nameable(value))
        ):
            return [_NAMED, value.__module__, value.__qualname__]
        if (
            dataclasses.is_dataclass(kind)
            # The host would have to come and ask for what is in one that can change.
            and (kind.__dataclass_params__.frozen or not self._host)
            and self._shared(kind)
        ):
            fields = [getattr(value, f.name) for f in dataclasses.fields(kind)]
            return [_RECORD, kind.__module__, kind.__qualname__, *self._whole(fields)]
        return self._export(value)

    def _copied(self, value: Any) -> Any:
        return self._whole((value,))[0]

    def _held(self, value: Any) -> list:
        base = next(b for b in _PLAIN_KINDS if isinstance(value, b))
        return [_HELD, self._export(value), self._copy(base(value))]

    def _copy(self, value: Any) -> list:
        if self._sifts:
            value = self._sifted(value)
        if type(value) is dict:
            return [_DICT, *(self._box(x) for pair in value.items() for x in pair)]
        return [_LIST if type(value) is list else _SET, *map(self._box, value)]

    def _sifted(self, value: Any) -> Any:
        """Without what is not there for the other side."""
        hidden = self._is_hidden
        if isinstance(value, Mapping):
            return {k: v for k, v in value.items() if not (hidden(k) or hidden(v))}
        # What a dict has comes in pairs.
        there = [v for v in value
                 if not (any(map(hidden, v)) if type(v) is tuple else hidden(v))]  # fmt: skip
        return type(value)(there) if type(value) in (set, frozenset, tuple) else there

    def _as_told(self, value: Any, depth: int = 0) -> Any:
        """The same with everything that is in it, to be made into a text here."""
        kind = next((k for k in _HOLDERS if isinstance(value, k)), None)
        if kind is None or depth > 12:
            return value if self._unasked.speaks(value) else _Unsaid(type(value))
        if self._sifts:
            value = self._sifted(value)
        if kind is dict:
            return {
                self._as_told(k, depth + 1): self._as_told(v, depth + 1) for k, v in value.items()
            }
        return kind(self._as_told(v, depth + 1) for v in value)

    def _summed_up(self, owner: Any, name: str, args: tuple) -> Any:
        """How many there are, or all of them as a text."""
        self._words = True
        try:
            if name == "__len__":
                sifts = self._sifts and isinstance(owner, _GONE_THROUGH)
                return len(self._sifted(owner) if sifts else owner)
            if type(owner) in _HOLDERS:
                owner = self._as_told(owner)
            return self._policy.said(getattr(type(owner), name)(owner, *args))
        finally:
            self._words = False

    def _shared(self, thing: Any) -> bool:
        """Whether the other side has this very class or function under the same name."""
        module, name = getattr(thing, "__module__", None), getattr(thing, "__qualname__", "<")
        if not module or "<" in name:
            return False
        if module != "builtins" and not self._importable(module):
            return False
        # It is here, so if it is what it says, its module has been imported.
        if getattr(thing, "_psm_made", False):
            return True
        return module in sys.modules and _find(module, name) is thing

    def _marker(self, value: Any) -> tuple[str, str] | None:
        """Where a value that only stands for itself is kept. Its identity is all it has."""
        if id(value) not in _markers:
            find_markers(self._importable)
        found = _markers.get(id(value))
        return found if found is not None and _find(*found) is value else None

    def _export(self, value: Any) -> list:
        key: Any = id(value)
        if isinstance(value, types.MethodType):
            key = (id(value.__self__), id(value.__func__))  # made anew by every access
        ref = self._exported.get(key)
        if ref is None:
            ref = next(self._ids)
            self._exports[ref] = _Export(value, key)
            self._exported[key] = ref
        self._exports[ref].count += 1
        self._exports[ref].given |= self._giving

        if isinstance(value, (types.FunctionType, types.MethodType, types.BuiltinFunctionType,
                              functools.partial)):  # fmt: skip
            name = getattr(value, "__name__", "partial")
            hung = {k: v for k, v in getattr(value, "__dict__", {}).items()
                    if not k.startswith(("__", "_psm_")) and k != "_hass_callback"}  # fmt: skip
            more = [self._copied(hung)] if hung and not isinstance(value, functools.partial) else []
            return [_MINE, ref, 0, _kind_of(value), name, *more]
        kind = type(value)
        if (known := self._told.get(kind)) is None:
            known = self._explain(_MINE, self._told, kind, self._describe(kind))
        if self._exports[ref].count > 1:  # they have it, and what goes along with it
            return [_MINE, ref, known, None, None]
        facts = self._facts_of(value)
        if not facts:
            return [_MINE, ref, known, None, None]
        box, as_it_is = self._box, _AS_IT_IS if not self._sifts else ()
        more = {n: v if type(v) in as_it_is else box(v) for n, v in facts.items()}
        return [_MINE, ref, known, None, None, more]

    def _explain(self, what: int, told: dict[type, int], kind: type, about: list) -> int:
        """The number that a class goes by from now on.

        What it means is a message of its own, and not a part of the one that is being made. That
        may never be sent, and over there it may have to wait while later ones do not."""
        known = len(told) + 1
        self._ahead += self._packed([_MEANS, what, known, about])
        told[kind] = known
        return known

    def _describe(self, kind: type) -> list:
        methods = {}
        for name in dir(kind):
            if name.startswith("__") and name.endswith("__"):
                continue
            found = inspect.getattr_static(kind, name, None)
            if isinstance(found, (staticmethod, classmethod)):
                found = found.__func__
            if isinstance(found, types.FunctionType):
                methods[name] = _kind_of(found)
            elif isinstance(found, (types.MethodDescriptorType, types.BuiltinFunctionType)):
                methods[name] = "s"
        # Looked up on the class itself: every class can be called, and that says nothing of what
        # it makes.
        given = {n for c in kind.__mro__[:-1] for n, v in vars(c).items() if v is not None}
        specials = [n for n in (*_SPECIALS, *_ASYNC_SPECIALS, "__await__", "__aiter__")
                    if n in given]  # fmt: skip
        bases = [[c.__module__, c.__qualname__] for c in kind.__mro__[:-1]]
        for name in self._one_way.get(kind, ()):
            methods[name] = "o"
        return [kind.__name__, bases, methods, specials]

    def _proxy_class(self, about: list) -> type:
        name, bases, methods, specials = about
        for base in bases if self.here else ():
            methods.update(self.here.get(tuple(base), {}))
        body: dict[str, Any] = {"__slots__": (), "_psm_methods": methods}
        for special in specials:
            if special == "__await__":
                body[special] = _await
            elif special == "__iter__":
                body[special] = _iterate
            elif special == "__aiter__":
                own = bases[0][1] == "async_generator"  # known to be all there is to it
                body[special] = (lambda self: self) if own else (lambda self: _Stream(self))
            elif special in _ASYNC_SPECIALS:
                body[special] = _async_special(special)
            else:
                body[special] = _special(special)
        if "__eq__" in body:
            body["__eq__"] = _equal
            body["__hash__"] = _Ref.__hash__
        body.setdefault("__repr__", lambda self: f"<{name} in another process>")
        body["_psm_plain"] = known = next(
            (b for m, q in bases for b in _KNOWN_TO_C if (m, q) == ("builtins", b.__name__)), None
        )
        if known is not None:
            body.update(_COPIES)
        if known is list:
            # Asked when the left one is a real list, which only knows its own kind.
            body["__radd__"] = lambda self, other: (
                other + list(self) if isinstance(other, list) else NotImplemented
            )
        body["_psm_specials"] = frozenset(specials) | (_COPIES.keys() if known else set())
        body["_psm_class"], body["_psm_among"] = None, 0
        body["_psm_bases"] = [
            (m, q) for m, q in bases if m == "builtins" or self._importable(m)
        ]  # fmt: skip
        body["_psm_whole"] = known in _PLAIN and bases[0][0] in ("builtins", _WRITTEN)
        # By name, and not with issubclass(): that goes through every class there is, once for each
        # new one, and writes to all of them.
        among = {q for m, q in bases if m in ("builtins", "collections.abc", "typing")}
        kind = (_MappingRef if among & {"dict", "Mapping"}
                else _SequenceRef if among & {"list", "tuple", "Sequence"} else _Ref)  # fmt: skip
        return type(name, (kind,), body)

    def _import(self, ref: int, kind: int, about: Any, name: str | None, hung: Any = None) -> Any:
        found = self._imports.get(ref)
        self._received[ref] = self._received.get(ref, 0) + 1
        if found is not None:
            return found
        if kind:
            made = object.__new__(self._class_of(kind))
            object.__setattr__(made, "_psm_link", self)
            object.__setattr__(made, "_psm_id", ref)
            if hung:
                self._known[ref] = {n: self._unbox(v) for n, v in hung.items()}
        else:
            made = _function(self, about, (_INVOKE, ref), name or "remote")
            made._psm_id = ref
            if hung is not None:
                made.__dict__.update(self._unbox(hung))
        self._imports[ref] = made
        weakref.finalize(made, self._forget, ref).atexit = False
        return made

    def _class_of(self, number: int) -> type:
        found = self._types[number]
        if type(found) is list:
            found = self._types[number] = self._proxy_class(found)
        return found

    def _forget(self, ref: int) -> None:
        """A proxy is gone. May run in any thread and at any moment, so it only makes a note."""
        if (count := self._received.pop(ref, 0)) and not self.closed:
            self._dead.append((ref, count))

    def _unbox(self, value: Any) -> Any:
        if type(value) is not list:
            return value
        tag, rest = value[0], value[1:]
        if tag <= _FROZENSET or tag == _PROXYMAP:
            self._within += 1
            try:
                return self._unbox_many(tag, rest)
            finally:
                self._within -= 1
        match tag:
            case 5:
                return self._import(*rest)
            case 6:
                export = self._exports[rest[0]]
                if self._within:
                    self._policy.within(export.value, self._called)
                return self._policy.back(export.value, export.given)
            case 7:
                owner = self._exports[rest[0]].value
                self._policy.attribute(owner, rest[1])
                method = self._policy.value(getattr(owner, rest[1]))
                return self._policy.handed(owner, rest[1], method)
            case 8:
                module, name, *members = self._enums[rest[0]]
                if members and not self._host and module not in sys.modules:
                    cls = _enum_like(module, name, *members)
                else:
                    cls = self._named(module, name, enum.Enum)
                return cls(rest[1]) if issubclass(cls, enum.Flag) else cls[rest[1]]
            case 9:
                return self._named(rest[0], rest[1])
            case 10:
                return self._make_record(rest)
            case 11:
                return _SMALL_BACK[rest[0]](rest[1])
            case 12:
                return int(rest[0])
            case 14:
                return self._unbox_error(rest)
            case 15:
                if self._within:
                    self._policy.within(self.singletons[rest[0]], self._called)
                return self.singletons[rest[0]]
            case 18:
                return self._unbox(rest[0])()
            case 19:
                original, inside = map(self._unbox, rest)
                kind = next((k for b, k in _HOLDS if type(inside) is b), None)
                if kind is None or not issubclass(type(original), _Ref):
                    raise ValueError("nothing that can be held")
                held = kind(inside)
                held._psm_original = original
                return held
            case 17:
                fits, _take, make = self._kinds[rest[0]]
                cls = self._named(rest[1], rest[2], object)
                if not fits(cls):
                    raise PermissionError(f"{cls.__name__} is no {rest[0]}")
                return make(cls, *(self._unbox(v) for v in rest[3:]))
            case 16:
                original = self._unbox(rest[1])
                about = self._unbox(rest[2])
                if (made := self._adapted.get(original._psm_id)) is None:
                    made = self._adapt[rest[0]](original, about)
                    self._adapted[original._psm_id] = made
                return made
        raise ValueError(f"Unknown value {tag}")

    def _unbox_many(self, tag: int, rest: list) -> Any:
        """What has more than one thing in it."""
        if tag in (_DICT, _PROXYMAP):
            items = iter(rest)
            made = {self._unbox(k): self._unbox(next(items)) for k in items}
            return made if tag == _DICT else types.MappingProxyType(made)
        kind = {_TUPLE: tuple, _LIST: list, _SET: set, _FROZENSET: frozenset}[tag]
        return kind(map(self._unbox, rest))

    def _named(self, module: str, name: str, base: type | None = None) -> Any:
        if module != "builtins" and not self._importable(module):
            raise PermissionError(f"{module} is not shared across the boundary")
        found = _find(module, name)
        if found is None or (base and not (isinstance(found, type) and issubclass(found, base))):
            raise LookupError(f"{module}.{name} does not exist on this side")
        if self._host and base is None and not _only_itself(found):
            if isinstance(found, type):
                self._policy.kind(found)
            else:  # one the guest may import
                return self._policy.handed(None, name, self._policy.function(module, name))
        return found

    def _make_record(self, rest: list) -> Any:
        cls = self._named(rest[0], rest[1], object)
        values = [self._unbox(v) for v in rest[2:]]
        if (how := self._records.get(cls)) is not None:
            return how[1](*values)
        if issubclass(cls, tuple) and hasattr(cls, "_make"):
            return cls._make(values)
        if not dataclasses.is_dataclass(cls):
            raise PermissionError(f"{cls.__name__} does not travel by value")
        made = object.__new__(cls)
        for field, found in zip(dataclasses.fields(cls), values, strict=True):
            object.__setattr__(made, field.name, found)
        return made

    def _box_error(self, err: BaseException) -> list:
        kind = type(err)
        # One of an extension's own goes as what it is made of. Home Assistant tries again after one
        # that says that something is not ready yet, and shows what is in one that is for people.
        known = next((c for c in kind.__mro__ if self._shared(c)), Exception)
        its_own, shared = known is not kind, known not in (Exception, BaseException)
        text, said = "".join(traceback.format_exception(err, limit=-12)), str(err)
        cause = err.__cause__ if isinstance(err.__cause__, Exception) else None
        more = {k: v for k, v in vars(err).items() if not k.startswith("__")} if shared else {}
        args = tuple(err.args)
        if its_own:
            more = {k: v for k, v in more.items() if _is_words(v)}
            if kind.__str__ is not known.__str__ or not all(map(_is_words, args)):
                args = (said,)
        if self._sifts:
            text, said, args, more = map(self._worded, (text, said, args, more))
        name = known.__qualname__ if shared else kind.__qualname__
        return [_ERROR, known.__module__ if shared else "", name,
                self._box(args), self._copy(more), said, text,
                self._box_error(cause) if cause is not None else None]  # fmt: skip

    def _worded(self, value: Any, depth: int = 0) -> Any:
        """The words of an error, without names that the other side has not said itself. Those have
        something added to them, which comes off again here."""
        kind = type(value)
        if kind is str:
            return self._policy.said(value).replace(self._policy.phantom, "")
        if depth < 4 and kind is dict:
            return {k: self._worded(v, depth + 1) for k, v in value.items()}
        if depth < 4 and kind in (list, tuple):
            return kind(self._worded(v, depth + 1) for v in value)
        return value

    def _unbox_error(self, rest: list) -> BaseException:
        module, name, args, more, said, text, cause = rest
        try:
            cls = self._named(module, name, Exception) if module else None
            if (module, name) == ("asyncio.exceptions", "CancelledError"):
                cls = asyncio.CancelledError
        except (LookupError, PermissionError):
            cls = None
        if cls is None:
            made: BaseException = RemoteError(f"{name}: {said}")
        else:
            made = _make_error(cls, self._unbox(args)) or RemoteError(f"{name}: {said}")
            for key, value in self._unbox(more).items():
                with contextlib.suppress(AttributeError):
                    setattr(made, key, value)
        if cause is not None:
            made.__cause__ = self._unbox(cause)
        made.add_note(f"In the other process:\n{text}")
        return made

    # --- asking -----------------------------------------------------------------

    def _get(self, ref: int, name: str) -> Any:
        """An attribute. The one thing that is asked for more than anything else."""
        seen = self._seen
        if seen is None or threading.get_ident() != self._thread:
            return self._ask(_GET, ref, name)
        key = (ref, name)
        if key in seen:
            return seen[key]
        found = self._ask(_GET, ref, name)
        self._remember(key, found)
        return found

    def _contents(self, proxy: Any) -> Any:
        """All that is in a plain dict or list of theirs, for as long as nothing has happened.
        None if it is no such thing, or too large to be fetched for one look."""
        if self._seen is None or not type(proxy)._psm_whole:
            return None
        ref = proxy._psm_id
        if ref in self._large:
            return None
        key = (ref, None)
        if key in self._seen and threading.get_ident() == self._thread:
            return self._seen[key]
        found = self._ask(_CONTENTS, ref)
        if found is None:
            self._large.add(ref)
        elif threading.get_ident() == self._thread:
            self._remember(key, found)
        return found

    def _remember(self, key: Any, found: Any) -> None:
        if not self._seen:
            self._loop.call_soon(self._seen.clear)
        self._seen[key] = found

    def _may_hear(self, what: tuple) -> tuple | None:
        """A call to the other side, as it may hear of it. None if it is not to."""
        if what[0] not in (_INVOKE, _INVOKE_MEMBER):
            return what
        told = self._policy.told(what[-2], what[-1])
        return None if told is None else (*what[:-2], *told)

    def _ask(self, *what: Any) -> Any:
        """And stand still until there is an answer."""
        self._alive()
        if self._sifts and (what := self._may_hear(what)) is None:
            return None
        if self._seen and what[0] not in (_GET, _CONTENTS, _WHOLE):
            self._seen.clear()  # whatever this does, it may change what was read
        if threading.get_ident() != self._thread:
            return self._ask_from_afar(what)
        ident, chain = next(self._ids), self._chain
        if self._host and not chain:
            self._note_waiting(what)
        self._send([_CALL, ident, chain or ident, *self._boxed(what)])
        before, self._chain = self._chain, chain or ident
        try:
            return self._stand_still(ident, chain or ident, what)
        finally:
            self._chain = before

    def _note_waiting(self, what: tuple) -> None:
        """The host is about to stand still for the guest, of its own accord. It is allowed, up to
        the deadline, and each place where it happens is one that a frozen guest can hold up."""
        # This happens often, so finding out more is for the first time at each place only.
        frame = sys._getframe(1)
        while frame.f_back is not None and frame.f_code.co_filename == __file__:
            frame = frame.f_back
        key = (frame.f_code, frame.f_lineno)
        count, where = self.waited.get(key, (0, ""))
        if not count:
            name, stack = _about(what)
            where = f"{name}, by " + " < ".join(reversed(stack))
        self.waited[key] = (count + 1, where)
        if not count:
            _LOGGER.debug("Home Assistant waits for %s", where)

    def _ask_from_afar(self, what: tuple) -> Any:
        async def there() -> Any:
            return await self._ask_async(*what, afar=True)

        waiting = asyncio.run_coroutine_threadsafe(there(), self._loop)
        try:
            return waiting.result(self._deadline and self._deadline * 10)
        except TimeoutError:
            if waiting.done():
                raise
            waiting.cancel()
            raise GuestLost("No answer from the other process") from None

    def _ask_callback(self, *what: Any) -> Any:
        """Call something that returns nothing anybody looks at.

        If the other side is standing still for us it runs right now, as it would in one process.
        Otherwise it is told, in order, and nobody waits."""
        if self._chain or not self._host:
            return self._ask(*what)
        if self._sifts and (what := self._may_hear(what)) is None:
            return None
        if threading.get_ident() != self._thread:
            self._loop.call_soon_threadsafe(self._ask_callback, *what)
        elif not self.closed:
            # A copy of what is in there now. When they get to it, it may have changed here.
            before, self._copying = self._copying, True
            try:
                self._send([_POST, 0, 0, *self._boxed(what), *self._more(what)])
            finally:
                self._copying = before
        return None

    def _more(self, what: tuple) -> list:
        """What goes along with a call that nobody stands still for."""
        if not self._hot or what[0] not in (_INVOKE, _INVOKE_MEMBER):
            return []
        along = self._along(what[-2])
        return [along] if along else []

    def _post(self, *what: Any) -> None:
        if threading.get_ident() != self._thread:
            self._loop.call_soon_threadsafe(self._post, *what)
            return
        self._alive()
        if self._seen:
            self._seen.clear()
        self._send([_POST, 0, 0, *self._boxed(what)])

    def tell(self, function: Any, *args: Any) -> None:
        """Call one of theirs without waiting for it, whatever it is. From any thread."""
        if threading.get_ident() != self._thread:
            self._loop.call_soon_threadsafe(self.tell, function, *args)
        elif not self.closed:
            self._send([_POST, 0, 0, *self._boxed(_call_of(function, args))])

    async def in_a_thread(self, function: Any, *args: Any) -> Any:
        """Call one of theirs that may take its time, without a thread of ours waiting for it."""
        return await self._ask_async(*_call_of(function, args), afar=True)

    async def _ask_async(self, *what: Any, afar: bool = False) -> Any:
        """``afar``: it is called from a thread, and may take its time over there as well."""
        self._alive()
        if self._sifts and (what := self._may_hear(what)) is None:
            return None
        if self._seen:
            self._seen.clear()
        ident = next(self._ids)
        waiting = self._waiting[ident] = self._loop.create_future()
        self._send([_ACALL, ident, int(afar), *self._boxed(what), *self._more(what)])
        try:
            return await waiting
        except asyncio.CancelledError:
            if ident in self._waiting and not self.closed:
                self._send([_CANCEL, ident, 0])
            raise
        finally:
            self._waiting.pop(ident, None)

    def _boxed(self, what: tuple) -> list:
        # These are arguments, and whoever gets some may do with them what they like.
        before, self._giving = self._giving, GIVEN
        try:
            return self._boxed_as_it_is(what)
        finally:
            self._giving = before

    def _boxed_as_it_is(self, what: tuple) -> list:
        op, *rest = what
        if op in (_INVOKE, _INVOKE_MEMBER):
            *head, args, kwargs = rest
            return [
                op,
                *head,
                [self._box(a) for a in args],
                {k: self._box(v) for k, v in kwargs.items()},
            ]
        if op == _SPECIAL:
            return [op, rest[0], rest[1], [self._box(a) for a in rest[2]]]
        if op in (_GET, _CONTENTS, _WHOLE):
            return [op, *rest]
        return [op, *(self._box(r) for r in rest)]

    def _alive(self) -> None:
        if self.closed:
            raise GuestLost(self.closed)

    def _stand_still(self, ident: int, chain: int, what: tuple) -> Any:
        until = None if self._deadline is None else time.monotonic() + self._deadline
        put_off: list[list] = []
        try:
            while True:
                while self._frames:
                    frame = self._frames.popleft()
                    if frame[0] in (_OK, _FAIL) and frame[1] == ident:
                        if frame[0] == _FAIL:
                            raise self._unbox(frame[2])
                        return self._unbox(frame[2])
                    if frame[0] == _CALL and (self._host or frame[2] == chain):
                        self._serve(frame)
                    elif frame[0] == _RELEASE:
                        self._let_go.append(frame)
                    elif frame[0] == _NEWS:
                        self._hear(frame)
                    else:
                        put_off.append(frame)
                left = None if until is None else until - time.monotonic()
                if left is not None and left <= 0:
                    name, where = _about(what)
                    self.close(
                        f"No answer within {self._deadline:g} s when asked for {name}, by "
                        + " < ".join(reversed(where))
                    )
                self._alive()
                if self._look():
                    continue
                self._poll.modify(self._sock, select.POLLIN | (select.POLLOUT if self._out else 0))
                if self._poll.poll(None if left is None else max(1, int(left * 1000))):
                    self._write()
                    self._read()
        finally:
            self._frames.extendleft(reversed(put_off))
            if self._frames or self._let_go:
                # Those, or what came in the same piece as the answer. The socket will not say
                # again that there is something.
                self._drain_soon()

    def _look(self) -> bool:
        """Keep looking for a moment before going to sleep.

        Most answers are here sooner than it takes the system to wake somebody up."""
        if self._out or not self._spin:
            return False
        until = time.perf_counter() + self._spin
        while not self._frames and not self.closed:
            self._read()
            if time.perf_counter() > until:
                break
        return bool(self._frames) or bool(self.closed)

    # --- being asked -------------------------------------------------------------

    def _readable(self) -> None:
        self._read()
        if self._frames and not self._draining:
            self._drain()

    def _drain_soon(self, after: float = 0.0) -> None:
        if not self._draining:
            self._draining = True
            if after:
                self._loop.call_later(after, self._drain)
            else:
                self._loop.call_soon(self._drain)

    def _drain(self) -> None:
        """Serve what has come in, for no longer than this side's share.

        Everybody else on this loop gets at least as long as the guest just had. One that asks
        without end slows itself down, and not the house."""
        self._draining = False
        if self._let_go:  # after all that was put off, which is here again
            self._frames.extend(self._let_go)
            self._let_go.clear()
        began = time.monotonic()
        while (self._frames or (self._streak > 1 and self._look())) and not self.closed:
            # Before each, whether it was here already or is one that we have waited for: a guest
            # that asks one thing at a time never has a second one waiting.
            if self._host and (spent := time.monotonic() - began) > self._share:
                self._drain_soon(spent)
                break
            frame = self._frames.popleft()
            # One question on the heels of another: there will be a third, and it is quicker to
            # wait for that than to go to sleep and be woken up.
            self._streak = self._streak + 1 if frame[0] == _CALL and self._host else 0
            try:
                self._handle(frame)
            except Exception as err:
                self.close(f"Nonsense from the other process: {err!r}")
                return
        self.served += time.monotonic() - began
        self._tidy()

    def _handle(self, frame: list) -> None:
        kind = frame[0]
        if self._seen:
            self._seen.clear()
        if kind == _CALL:
            self._serve(frame)
        elif kind == _POST:
            try:
                self._do(frame[3:])
            except Exception:
                self._loop.call_exception_handler(
                    {"message": "Error in a callback", "exception": sys.exception()}
                )
        elif kind == _ACALL:
            task = asyncio.Task(self._serve_async(frame), loop=self._loop, eager_start=True)
            if not task.done():
                self._tasks[frame[1]] = task
                task.add_done_callback(lambda _t, i=frame[1]: self._tasks.pop(i, None))
        elif kind in (_OK, _FAIL):
            waiting = self._waiting.pop(frame[1], None)
            if waiting is not None and not waiting.done():
                answer = self._unbox(frame[2])
                if kind == _OK:
                    waiting.set_result(answer)
                elif isinstance(answer, asyncio.CancelledError):
                    waiting.cancel()
                else:
                    waiting.set_exception(answer)
        elif kind == _CANCEL:
            if (task := self._tasks.get(frame[1])) is not None:
                task.cancel()
        elif kind == _RELEASE:
            self._released(frame)
        elif kind == _NEWS:
            self._hear(frame)
        elif kind == _PING:
            self._send([_PONG, 0, 0])

    def _serve(self, frame: list) -> None:
        if self._seen:
            self._seen.clear()
        before, self._chain = self._chain, frame[2]
        self._for_threads = False
        try:
            found, given = self._do(frame[3:])
            if self._for_threads and inspect.iscoroutine(found):
                found.close()
                raise RuntimeError("Cannot be called from within the event loop")
            self._reply(frame, found, given)
        except Exception as err:
            self._send([_FAIL, frame[1], self._box_error(err)])
        finally:
            self._chain = before

    async def _serve_async(self, frame: list) -> None:
        # Nobody stands still for this one, whatever it was started from.
        try:
            before, self._chain = self._chain, 0
            try:
                found, given = self._do(frame[3:], afar=bool(frame[2]) and not self._host)
            finally:
                self._chain = before
            if frame[3] != _IMPORT and inspect.isawaitable(found):
                found = await found
            if not self.closed:
                self._reply(frame, found, given)
        except (Exception, asyncio.CancelledError) as err:
            if not self.closed:
                self._send([_FAIL, frame[1], self._box_error(err)])

    def _reply(self, frame: list, found: Any, given: int) -> None:
        held = sys.getrefcount(found)
        if self._counting is not None:
            self._counting.append(held)
            return
        before, self._giving = self._giving, given & ~SAID
        self._words = not given & SAID
        try:
            if frame[3] == _IMPORT:
                # The very one from here, where its name may mean something else over there.
                answer = self._export(found)
            elif type(found) in _PLAIN_KINDS and held <= _HELD_BY_REPLY:
                # Something nobody but us has a hold of was made for the one who asked, and a copy
                # is as good as the thing itself.
                answer = self._copy(found)
            else:
                answer = self._box(found)
            self._send([_OK, frame[1], answer])
        finally:
            self._giving, self._words = before, False

    def _run(self, function: Any, args: list, more: dict[str, Any], afar: bool) -> Any:
        """Whoever calls a plain function from a thread expects that it may take its time, so it
        gets one here as well."""
        if afar and _kind_of(function) == "s" and isinstance(
            function, (types.FunctionType, types.MethodType, functools.partial)
        ):  # fmt: skip
            return self._loop.run_in_executor(None, functools.partial(function, *args, **more))
        return function(*args, **more)

    def _do(self, what: list, afar: bool = False) -> tuple[Any, int]:
        """What it asks for, and what it may do with the answer."""
        op = what[0]
        if op == _IMPORT:
            if what[2]:
                return self._policy.function(what[1], what[2]), CALLS
            self._policy.module(what[1])
            return importlib.import_module(what[1]), 0
        export = self._exports[what[1]]
        owner, given = export.value, export.given
        if op == _INVOKE:
            self._policy.invoke(owner, given)
        elif op in (_CONTENTS, _SPECIAL, _WHOLE):
            self._policy.touch(owner)
        if op == _INVOKE:
            counted = (type(owner), getattr(owner, "__name__", "?"))
        else:
            counted = (type(owner), what[2] if op not in (_CONTENTS, _WHOLE) else "contents")
        self.asked[counted] = count = self.asked.get(counted, 0) + 1
        if count == _OFTEN and op == _GET and self._host:
            self._hot.setdefault(type(owner), set()).add(what[2])
        if op == _CONTENTS:
            # One of a class of its own may do something else when it is asked, so it is asked.
            return (owner.copy() if _is_plain(owner) and len(owner) <= _LARGE else None), given
        if op == _WHOLE:
            return _Whole(next(k for k in _KNOWN_TO_C if isinstance(owner, k))(owner)), given
        if op == _INVOKE:
            self._heard_along(what, 4)
            self._called = owner
            args = [self._unbox(a) for a in what[2]]
            more = {k: self._unbox(v) for k, v in what[3].items()}
            if isinstance(owner, types.MethodType):
                whose, name = owner.__self__, owner.__name__
                if (other := self._policy.instead(whose, name)) != name:
                    owner, self._for_threads = getattr(whose, other), True
                instead = self._policy.call(whose, other, args, more)
            else:
                instead = self._policy.call(None, owner, args, more)
            if instead is not None:
                return instead
            if (elsewhere := self._policy.elsewhere(owner)) is not None:
                self._for_threads = True
                return elsewhere(functools.partial(owner, *args, **more)), CALLS
            answers = 0 if isinstance(owner, types.BuiltinFunctionType) else CALLS
            return self._undoable(self._run(owner, args, more, afar), args, more), answers
        name = what[2]
        if op == _SPECIAL:
            args = tuple(map(self._unbox, what[3]))
            if self._sifts:
                args = self._policy.unknown(args)
            if name == "__await__":
                return owner, CALLS
            holds = isinstance(owner, _HOLDERS)
            if holds and name in _CHANGING:
                self._policy.change(owner, given)
            elif not holds and name in _SPECIALS + _ASYNC_SPECIALS + ("__aiter__",):
                self._policy.special(owner, name)
            answers = given if holds else CALLS if name == "__call__" else 0
            if name in _ASYNC_SPECIALS or name == "__aiter__":
                return getattr(type(owner), name)(owner, *args), answers
            if name not in _SPECIALS:
                raise PermissionError(f"{name} is not available across the boundary")
            if self._host and name in _SUMMED_UP:
                return self._summed_up(owner, name, args), 0
            if name == "__iter__" and (
                type(owner) in _CONTAINERS or (self._sifts and isinstance(owner, _GONE_THROUGH))
            ):
                return list(owner), answers
            if self._sifts and name == "__next__":
                return self._next_of(owner), answers
            return self._policy.value(getattr(type(owner), name)(owner, *args)), answers
        if op == _INVOKE_MEMBER and isinstance(owner, _HOLDERS) and name not in LOOKS:
            self._policy.change(owner, given)
        self._policy.attribute(owner, name, change=op in (_SET_, _DEL))
        if op == _GET:
            if (other := self._policy.instead(owner, name)) != name and isinstance(
                getattr(type(owner), name), property
            ):  # fmt: skip
                return getattr(owner, other)(), 0
            found = self._policy.value(getattr(owner, name))
            if self._sifts:
                found = self._policy.shown(owner, name, found)
            return found, self._policy.given_by(owner, name)
        if op == _INVOKE_MEMBER:
            if (other := self._policy.instead(owner, name)) != name:
                name, self._for_threads = other, True
            self._heard_along(what, 5)
            self._called = method = self._policy.value(getattr(owner, name))
            args = [self._unbox(a) for a in what[3]]
            more = {k: self._unbox(v) for k, v in what[4].items()}
            if self._sifts and isinstance(owner, _HOLDERS):
                args = list(self._policy.unknown(args))
            if (instead := self._policy.call(owner, name, args, more)) is not None:
                return instead
            answers = given if isinstance(owner, _HOLDERS) else self._policy.answers(owner, name)
            return self._undoable(self._run(method, args, more, afar), args, more), answers
        if op == _SET_:
            return setattr(owner, name, self._unbox(what[3])), 0
        return delattr(owner, name), 0

    def _next_of(self, owner: Any) -> Any:
        """The next one that is there for it."""
        while True:
            found = self._policy.value(next(owner))
            self._words = True
            try:
                if not self._is_hidden(found):
                    return found
            finally:
                self._words = False

    def _undoable(self, found: Any, args: list, more: dict) -> Any:
        """Given a callback, or a thing to look after, Home Assistant returns what takes it away
        again.

        The guest would call that when it is done. If it dies before, somebody else has to."""
        if (
            not self._host
            or not isinstance(found, (types.FunctionType, types.MethodType, functools.partial))
            or not any(is_remote(a) or hasattr(a, "_psm_original") for a in (*args, *more.values()))
        ):
            return found
        done = False

        def undo() -> None:
            nonlocal done
            if not done:
                done = True
                self.undo.discard(undo)
                found()

        undo._hass_callback = True
        self.undo.add(undo)
        return undo

    def _released(self, frame: list) -> None:
        for ref, count in frame[3]:
            if (held := self._exports.get(ref)) is not None:
                held.count -= count
                if held.count <= 0:
                    del self._exports[ref]
                    self._exported.pop(held.key, None)

    def _tidy(self) -> None:
        if self._dead and not self.closed:
            gone = []
            while self._dead:
                gone.append(list(self._dead.popleft()))
                if gone[-1][0] not in self._imports:
                    self._known.pop(gone[-1][0], None)
            self._send([_RELEASE, 0, 0, gone])

    # --- the other side's modules and health ---------------------------------------

    def fetch(self, module: str, name: str = "") -> Any:
        """Something out of a module over there, or the module itself."""
        return self._ask(_IMPORT, module, name)

    async def fetch_async(self, module: str, name: str = "") -> Any:
        return await self._ask_async(_IMPORT, module, name)

    # --- news ----------------------------------------------------------------------

    def tell_news(self, about: str, *what: Any) -> None:
        """Something the other side keeps a copy of has changed. It takes note at once, also in
        the middle of waiting for an answer, so that the answer never comes before it."""
        if not self.closed:
            self._send([_NEWS, 0, 0, about, self._whole(what)])

    def tell_facts(self, value: Any, **facts: Any) -> None:
        """New ones about an object they have, if they have it."""
        ref = self._exported.get(id(value))
        if ref is not None:
            self.tell_news("facts", ref, facts)

    def _hear(self, frame: list) -> None:
        self.news[frame[3]](*map(self._unbox, frame[4]))
        if self._seen:
            self._seen.clear()

    def _new_facts(self, ref: int, facts: dict[str, Any]) -> None:
        if ref in self._known:
            self._known[ref].update(facts)

    def _along(self, args: Any) -> list:
        """What will be asked about these first, going by what always has been."""
        found = []
        look = list(args)
        while look:
            value = look.pop()
            kind = type(value)
            if kind in self._facts:
                look += [f for n in self._facts[kind] if type(f := getattr(value, n)) in self._hot]
            if hot := self._hot.get(kind):
                ref = self._exported.get(id(value))
                now = [[n, v] for n in hot if type(v := self._shown(value, n, ...)) in _SIMPLE]
                if ref is not None and now:
                    found.append([ref, now])
        return found

    def _heard_along(self, frame: list, at: int) -> None:
        if len(frame) > at and self._seen is not None:
            for ref, now in frame[at]:
                for name, value in now:
                    self._remember((ref, name), value)

    def ping(self) -> None:
        if not self.closed:
            self._send([_PING, 0, 0])
            self._tidy()

    # --- the socket -------------------------------------------------------------------

    def _send(self, frame: list) -> None:
        if self.closed:
            return
        data = self._packed(frame)
        if self._ahead:
            self._out += self._ahead
            self._ahead.clear()
        self._out += data
        self._write()

    def _packed(self, frame: list) -> bytes:
        data = self._packer.pack(frame)
        return struct.pack("<I", len(data)) + data

    def _write(self) -> None:
        while self._out:
            try:
                sent = self._sock.send(self._out)
            except (BlockingIOError, ssl.SSLWantReadError, ssl.SSLWantWriteError):
                break
            except OSError as err:
                self.close(f"The other process is gone: {err}")
                return
            del self._out[:sent]
        if bool(self._out) != self._writing:
            self._writing = bool(self._out)
            if self._writing:
                self._loop.add_writer(self._sock.fileno(), self._write)
            else:
                self._loop.remove_writer(self._sock.fileno())

    def _read(self) -> None:
        try:
            while size := self._sock.recv_into(self._piece):
                self.heard += 1
                self._in += self._piece[:size]
                # Over TLS a record is all there is at once, and more may be waiting inside.
                if size < len(self._piece) and not self._sealed:
                    break
            else:
                self.close("The other process ended")
                return
        except (BlockingIOError, ssl.SSLWantReadError, ssl.SSLWantWriteError):
            pass
        except OSError as err:
            self.close(f"The other process is gone: {err}")
            return
        at = 0
        while len(self._in) - at >= 4:
            (size,) = struct.unpack_from("<I", self._in, at)
            if size > _LARGEST:
                self.close(f"A message of {size} bytes from the other process")
                return
            if len(self._in) - at - 4 < size:
                break
            try:
                with memoryview(self._in) as all_of_it:
                    frame = msgpack.unpackb(all_of_it[at + 4 : at + 4 + size], strict_map_key=False)
                if frame[0] == _MEANS:  # known before anything that comes after it
                    _, what, number, about = frame
                    {_ENUM: self._enums, _MINE: self._types}[what][number] = about
                else:
                    self._frames.append(frame)
            except (ValueError, TypeError, LookupError) as err:
                self.close(f"Nonsense from the other process: {err!r}")
                return
            at += 4 + size
        del self._in[:at]

    def expected(self) -> list[asyncio.Future]:
        """What the other side has not answered yet."""
        return [f for f in self._waiting.values() if not f.done()]

    def close(self, why: str) -> None:
        """Let go of everything. Whoever waits for an answer hears that there will be none."""
        if self.closed:
            return
        self.closed = why
        self._loop.remove_reader(self._sock.fileno())
        if self._writing:
            self._loop.remove_writer(self._sock.fileno())
        self._sock.close()
        if self._sealed:
            forget_errors()
        waiting, self._waiting = self._waiting, {}
        for future in waiting.values():
            if not future.done():
                future.set_exception(GuestLost(why))
                future.exception()
        for task in list(self._tasks.values()):
            task.cancel()
        self._frames.clear()
        self._let_go.clear()
        self._exports.clear()
        self._exported.clear()
        if self._on_lost is not None:
            self._on_lost(why)


def _about(what: tuple) -> tuple[str, list[str]]:
    """What is being asked of the other side, and by which code. For somebody to read."""
    if what[0] == _INVOKE:
        name = "a call"
    elif what[0] == _IMPORT:
        name = f"{what[1]}.{what[2]}"
    else:
        name = str(what[2])
    stack = [f for f in traceback.extract_stack(limit=16) if f.filename != __file__]
    return name, [f"{f.filename.rpartition('/')[2]}:{f.lineno} {f.name}" for f in stack[-6:]]


class _Flags(enum.IntFlag):
    """If the real ones are imported after all, they are to be found in these as well."""

    def __contains__(self, other: Any) -> bool:
        return isinstance(other, int) and other & self._value_ == other


#: Enumerations whose members are also something else, and equal to that.
_LIKE: Final = (enum.IntFlag, enum.IntEnum, enum.StrEnum)
_MADE_FROM: Final = (_Flags, enum.IntEnum, enum.StrEnum)
_made_enums: dict[tuple[str, str], type[enum.Enum]] = {}


def _about_enum(kind: type[enum.Enum]) -> list:
    """Which it is, and if it is also something else, all that is needed to make one like it."""
    about: list = [kind.__module__, kind.__qualname__]
    base = next((b for b in _LIKE if issubclass(kind, b)), None)
    if base is not None:
        members = kind.__members__.items()
        about += [_LIKE.index(base), {name: member.value for name, member in members}]
    return about


def _enum_like(module: str, name: str, like: int, members: dict[str, Any]) -> type[enum.Enum]:
    """An enumeration whose module nobody has imported here, without importing it: for one number
    in the attributes of a state that would be a whole integration of Home Assistant's. Whoever
    asks for the real one has imported it, and what is in these is equal to what is in that."""
    if (found := _made_enums.get((module, name))) is None:
        short = name.rpartition(".")[2]
        found = _MADE_FROM[like](short, members, module=module, qualname=name)
        found._psm_made = True
        _made_enums[module, name] = found
    return found


def _find(module: str, name: str) -> Any:
    found = sys.modules.get(module)
    if found is None:
        try:
            found = importlib.import_module(module)
        except ImportError:
            return None
    for part in name.split("."):
        found = getattr(found, part, None)
    return found


def _measure() -> int:
    """How many hold on to a value that only ``_reply`` was handed: it differs by Python version."""

    class Probe(Link):
        def __init__(self) -> None: ...
        def _do(self, _what: list) -> tuple[Any, int]:
            return [], 0

    probe = Probe()
    probe._chain, probe._seen, probe._counting = 0, None, []
    probe._serve([_CALL, 0, 0, None])
    return probe._counting[0]


_HELD_BY_REPLY: Final = _measure()
