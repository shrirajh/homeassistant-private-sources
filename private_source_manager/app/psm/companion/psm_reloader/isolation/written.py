"""For what writes things down: JSON, YAML, and copies.

A dict of Home Assistant's is a stand-in here, that asks for what is in it. To Python code that is a
dict like any other. What is written in C, or goes by the exact type, looks into the object itself
instead, and finds that it is none. Such code has a place where it asks what to do with something
that it does not know. There it is told what the dict has in it, all of it in one go."""

from __future__ import annotations

import functools
import json
import sys
from collections.abc import Callable
from typing import Any

from .link import plain


def _asked_first(default: Callable[[Any], Any] | None) -> Callable[[Any], Any]:
    """Before whatever somebody has given for things that cannot be written."""
    if getattr(default, "_psm_first", False):
        return default  # type: ignore[return-value]

    def look(value: Any) -> Any:
        if (found := plain(value)) is not None:
            return found
        if default is None:
            raise TypeError(f"Type is not JSON serializable: {type(value).__name__}")
        return default(value)

    look._psm_first = True  # type: ignore[attr-defined]
    return look


def know_stand_ins() -> None:
    """For this process, before anything imports what is changed here."""
    begin = json.JSONEncoder.iterencode

    def iterencode(self: json.JSONEncoder, o: Any, _one_shot: bool = False) -> Any:
        self.default = _asked_first(self.default)  # type: ignore[method-assign]
        return begin(self, o, _one_shot)

    json.JSONEncoder.iterencode = functools.wraps(begin)(iterencode)  # type: ignore[method-assign]

    import orjson
    import yaml

    dumps = orjson.dumps

    def as_ever(obj: Any, /, default: Any = None, option: int | None = None) -> bytes:
        return dumps(obj, _asked_first(default), option)

    # By its own name, for there are libraries that write that into code that they make. And that
    # may be the one of another module, which orjson only passes on.
    functools.update_wrapper(as_ever, dumps)
    for module in (orjson, sys.modules.get(dumps.__module__)):
        if getattr(module, "dumps", None) is dumps:
            module.dumps = as_ever  # type: ignore[union-attr]

    represent = yaml.representer.BaseRepresenter.represent_data

    def represent_data(self: Any, data: Any) -> Any:
        return represent(self, data if (found := plain(data)) is None else found)

    yaml.representer.BaseRepresenter.represent_data = functools.wraps(represent)(represent_data)
