"""Home Assistant without one of its names, as far as the helper can see. Home Assistant itself goes
on having it: after a change it would use the new one."""

from __future__ import annotations

import ast
import builtins
from collections.abc import Iterator
from pathlib import Path
from typing import Any

_OURS = ("custom_components.psm_reloader", "isolation")


class _Without:
    """A module, as it looks without that name."""

    def __init__(self, module: Any, path: str, gone: str) -> None:
        object.__setattr__(self, "_about", (module, path, gone))

    def __getattribute__(self, name: str) -> Any:
        module, path, gone = object.__getattribute__(self, "_about")
        if f"{path}.{name}" == gone:
            raise AttributeError(f"module {path!r} has no attribute {name!r}")
        found = getattr(module, name)
        if name == "__dict__":
            return {k: v for k, v in found.items() if f"{path}.{k}" != gone}
        return _Without(found, f"{path}.{name}", gone) if gone.startswith(
            f"{path}.{name}.") and type(found) is type(ast) else found  # fmt: skip

    def __setattr__(self, name: str, value: Any) -> None:
        setattr(object.__getattribute__(self, "_about")[0], name, value)


def take_away(gone: str) -> None:
    """For this process, from now on, and only for the helper."""
    real = builtins.__import__

    def importing(
        name: str, globals: Any = None, locals: Any = None, fromlist: Any = (), level: int = 0
    ) -> Any:
        if level or not str((globals or {}).get("__name__")).startswith(_OURS):
            return real(name, globals, locals, fromlist, level)
        if name == gone or name.startswith(gone + "."):
            raise ModuleNotFoundError(f"No module named {name!r}", name=name)
        found = real(name, globals, locals, fromlist, level)
        if not fromlist:
            return _Without(found, name.partition(".")[0], gone) if gone.startswith(
                name.partition(".")[0]) else found  # fmt: skip
        if any(f"{name}.{one}" == gone for one in fromlist):
            raise ImportError(f"cannot import name {gone.rpartition('.')[2]!r} from {name!r}")
        return _Without(found, name, gone) if gone.startswith(name + ".") else found

    builtins.__import__ = importing


def put_back(real: Any) -> None:
    builtins.__import__ = real


def used(helper: Path) -> list[str]:
    """All of Home Assistant's names that the helper goes by."""
    return sorted({name for path in helper.rglob("*.py") for name in _in(path)})


def _in(path: Path) -> Iterator[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    only_for_types = {
        inner for node in ast.walk(tree)
        if isinstance(node, ast.If) and "TYPE_CHECKING" in ast.dump(node.test)
        for inner in ast.walk(node)
    }  # fmt: skip
    means: dict[str, str] = {}
    for node in ast.walk(tree):
        if node in only_for_types:
            continue
        if isinstance(node, ast.ImportFrom) and str(node.module).startswith("homeassistant"):
            for one in node.names:
                means[one.asname or one.name] = f"{node.module}.{one.name}"
        elif isinstance(node, ast.Import):
            means.update({a.asname: a.name for a in node.names if a.asname
                          and a.name.startswith("homeassistant")})  # fmt: skip
    yield from means.values()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            whole = means.get(node.value.id, "")
            if whole.rpartition(".")[2][:1].islower() and node.attr != "__file__":
                yield f"{whole}.{node.attr}"
