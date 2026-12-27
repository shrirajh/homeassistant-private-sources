"""What an integration uses of Home Assistant's that nobody has reviewed, going by names.

In a process of its own it is refused that. This is to know before it runs there. Of an attribute
the text does not say whose it is, and so any name counts that Home Assistant has where an
integration is given nothing by itself. Names that are the integration's own as well, or Python's,
say nothing and are left out."""

from __future__ import annotations

import ast
import json
from collections import defaultdict
from collections.abc import Callable
from pathlib import Path
from typing import Final

_HERE: Final = Path(__file__).parent
REFUSED: Final = _HERE / "refused.json"
REVIEWED: Final = _HERE / "companion/psm_reloader/isolation/reviewed.json"
#: An integration in a process of its own has ones of the helper's instead (isolation/guest.py).
_STOOD_IN_FOR: Final = frozenset(
    {"homeassistant.components.http.server.HomeAssistantHTTP",
     "homeassistant.config_entries.ConfigEntriesFlowManager", "homeassistant.core.HomeAssistant",
     "homeassistant.core_config._ComponentSet"}
)  # fmt: skip
#: Methods of Python's own, and of a class that runs where the integration does.
_COMMON: Final = frozenset({"async_shutdown", "from_uri", "set_name"})
#: In more places than that it is a word that anybody may use.
_AT_MOST: Final = 3


class Names:
    """Of all files of one integration."""

    def __init__(self) -> None:
        self._own: set[str] = set()
        self._attributes: dict[str, list[str]] = defaultdict(list)
        self._functions: dict[str, list[str]] = defaultdict(list)

    def read(self, tree: ast.AST, dotted: Callable[[ast.AST], str | None], file: str) -> None:
        for node in ast.walk(tree):
            where = f"{file}:{getattr(node, 'lineno', 0)}"
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                self._own.add(node.name)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                self._own.add(node.target.id)
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                for one in node.names:
                    self._functions[f"{node.module}:{one.name}"].append(where)
            elif isinstance(node, ast.Attribute):
                self._attribute(node, dotted, where)
            elif (
                isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in ("getattr", "hasattr") and len(node.args) > 1
                and isinstance(node.args[1], ast.Constant)
            ):  # fmt: skip
                self._attributes[str(node.args[1].value)].append(where)

    def _attribute(
        self, node: ast.Attribute, dotted: Callable[[ast.AST], str | None], where: str
    ) -> None:
        if isinstance(node.ctx, ast.Store):
            self._own.add(node.attr)
            return
        of = dotted(node.value) or ""
        if of.startswith("homeassistant."):
            self._functions[f"{of}:{node.attr}"].append(where)
        elif of not in ("self", "cls"):
            self._attributes[node.attr].append(where)

    def finish(self, add: Callable[[str, str, str], None]) -> None:
        refused = json.loads(REFUSED.read_text("utf-8"))
        reviewed = json.loads(REVIEWED.read_text("utf-8"))["members"]
        listed = {name for names in reviewed.values() for name in names}
        has: dict[str, list[str]] = defaultdict(list)
        for kind, names in refused["members"].items():
            if kind not in _STOOD_IN_FOR:
                for name in set(names) - listed - _COMMON - self._own:
                    if "_" in name.strip("_"):  # a single word may be anybody's
                        has[name].append(kind)

        def size(kind: str) -> int:
            return len(refused["members"].get(kind, ())) + len(reviewed.get(kind, ()))

        for name, places in self._attributes.items():
            # Of classes that are made of each other, the smallest is the one that brings it along.
            first: dict[str, str] = {}
            for kind in sorted(has.get(name, ()), key=lambda k: (size(k), k)):
                first.setdefault(kind.rpartition(".")[0], kind)
            if len(first) <= _AT_MOST:
                for module, kind in first.items():
                    for where in places:
                        add("calls", f"{module}:{kind.rpartition('.')[2]}.{name}", where)
        for whole, places in self._functions.items():
            module, _, name = whole.partition(":")
            if name[:1].islower() and name in refused["functions"].get(module, ()):
                for where in places:
                    add("calls", whole, where)
