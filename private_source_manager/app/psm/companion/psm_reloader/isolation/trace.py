"""What a function of Home Assistant's leads to, by reading its source. Nothing of it is run.

This helps somebody who reviews, and decides nothing. Python lets a program do much that cannot be
told from its text, so what is found here is there, and what is not found may be there as well.
Whatever a call could not be followed to is listed as such, and says "look yourself".

A fingerprint is that of the code alone, without comments, formatting, docstrings and annotations.
It covers what a function calls within Home Assistant, as far as that can be followed."""

from __future__ import annotations

import ast
import builtins
import functools
import hashlib
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

#: What a name or an expression stands for: a tag, and what it needs.
#: ``module`` name; ``function`` module, name; ``class`` module, name; ``object`` module, class;
#: ``method`` module, class.name; ``library`` dotted name; ``made`` by a library, dotted name;
#: ``plain`` what is in it; ``given`` name of a parameter; ``inner`` a function inside this one.
Meaning = tuple

_FUNCTIONS: Final = (ast.FunctionDef, ast.AsyncFunctionDef)
_HOLDERS: Final = frozenset(
    {"dict", "list", "set", "frozenset", "tuple", "deque", "defaultdict", "OrderedDict", "Mapping",
     "MutableMapping", "Sequence", "Iterable", "Iterator", "Collection", "Set", "Generator",
     "AsyncGenerator", "AsyncIterator", "AsyncIterable", "ValuesView", "KeysView", "ItemsView"}
)  # fmt: skip
_AROUND: Final = frozenset(
    {"Awaitable", "Coroutine", "Final", "Annotated", "ClassVar", "Required", "NotRequired",
     "Optional", "HassKey", "HassEntryKey", "Hass", "ReadOnly"}
)  # fmt: skip
_PLAIN_WORDS: Final = frozenset({"str", "int", "float", "bool", "bytes", "bytearray", "complex"})
#: Of dicts, lists, sets and texts. On something unknown these most likely mean one of those, and
#: are told apart from the rest for that reason, but still told.
_LIKELY_PLAIN: Final = frozenset(
    name for kind in (dict, list, set, str, bytes, tuple) for name in dir(kind) if name[0] != "_"
)

#: By the beginning of a dotted name: what this can do. The first that fits counts.
_DOES: Final[tuple[tuple[str, str], ...]] = (
    ("builtins.open", "files"), ("builtins.exec", "commands"), ("builtins.eval", "commands"),
    ("builtins.compile", "commands"), ("builtins.__import__", "commands"),
    ("os.path.", ""), ("os.environ", "credentials"), ("os.getpid", ""), ("os.cpu_count", ""),
    ("os.system", "commands"), ("os.popen", "commands"), ("os.exec", "commands"),
    ("os.spawn", "commands"), ("os.posix_spawn", "commands"), ("os.fork", "commands"),
    ("os.kill", "commands"), ("os.", "files"),
    ("shutil.", "files"), ("tempfile.", "files"), ("pathlib.Path.home", ""),
    ("glob.", "files"), ("zipfile.", "files"), ("tarfile.", "files"), ("securetar.", "files"),
    ("sqlite3.", "files"), ("atomicwrites.", "files"), ("mimetypes.", ""),
    ("subprocess.", "commands"), ("asyncio.create_subprocess", "commands"), ("pty.", "commands"),
    ("importlib.", "commands"), ("runpy.", "commands"), ("ctypes.", "commands"),
    ("pickle.", "commands"), ("multiprocessing.", "commands"), ("signal.", "commands"),
    ("asyncio.open_", "connections"), ("asyncio.start_", "connections"),
    ("socket.", "connections"), ("ssl.", "connections"), ("aiohttp.Client", "connections"),
    ("aiohttp.web", ""), ("aiohttp.", "connections"), ("requests", "connections"),
    ("httpx", "connections"), ("urllib.request", "connections"), ("urllib3", "connections"),
    ("websockets", "connections"), ("smtplib", "connections"), ("ftplib", "connections"),
    ("paho", "connections"), ("av.open", "connections"), ("aiodns", "connections"),
    ("hass_nabucasa", "connections"), ("aiohasupervisor", "connections"),
    ("jwt.", "credentials"), ("secrets.", ""), ("bcrypt", "credentials"),
)  # fmt: skip
_METHODS_THAT_DO: Final = {
    **dict.fromkeys(("write_text", "write_bytes", "read_text", "read_bytes", "unlink", "mkdir",
                     "rmdir", "rename", "touch", "symlink_to", "hardlink_to", "chmod", "iterdir",
                     "rglob"), "files"),
    **dict.fromkeys(("create_connection", "create_datagram_endpoint", "create_unix_connection",
                     "create_server", "sock_connect", "ws_connect", "sendto"), "connections"),
    **dict.fromkeys(("subprocess_exec", "subprocess_shell", "create_subprocess_exec",
                     "create_subprocess_shell", "import_module"), "commands"),
}  # fmt: skip
#: Functions of Home Assistant that do as they are told by somebody's data. What they lead to is
#: another integration, an action or a page, and no reading of their own code will say which.
_ON_ORDERS: Final = {
    "homeassistant.setup:async_setup_component": "sets up any integration",
    "homeassistant.setup:setup_component": "sets up any integration",
    "homeassistant.core:ServiceRegistry.async_call": "calls an action",
    "homeassistant.core:ServiceRegistry.call": "calls an action",
    "homeassistant.helpers.service:async_call_from_config": "calls an action",
    "homeassistant.helpers.service:async_prepare_call_from_config": "makes up an action call",
    "homeassistant.helpers.service:entity_service_call": "calls a method by its name",
    "homeassistant.helpers.script:Script.async_run": "runs a script",
    "homeassistant.helpers.discovery:async_load_platform": "sets up any platform",
    "homeassistant.helpers.discovery:async_discover": "sets up any integration",
    "homeassistant.helpers.dispatcher:async_dispatcher_send": "tells whoever listens",
    "homeassistant.helpers.dispatcher:async_dispatcher_send_internal": "tells whoever listens",
    "homeassistant.helpers.entity_component:EntityComponent.async_setup_platform":
        "sets up any platform",
    "homeassistant.data_entry_flow:FlowManager.async_init": "starts a dialog of any integration",
    "homeassistant.data_entry_flow:FlowManager.async_configure": "answers a dialog",
    "homeassistant.config_entries:ConfigEntries.async_forward_entry_setups": "sets up platforms",
    "homeassistant.components.stream:create_stream": "opens whatever address it is given",
    "homeassistant.helpers.script:async_validate_actions_config": "loads what a script names",
    "homeassistant.loader:Integration.async_get_platform": "loads code by its name",
    "homeassistant.loader:Integration.async_get_component": "loads code by its name",
    "homeassistant.loader:async_get_loaded_integration": "",
}  # fmt: skip
#: The last ones are addresses, and most of those have a user and a password in them.
_CREDENTIAL_WORDS: Final = ("password", "secret", "token", "credential", "api_key", "apikey",
                            "stream_source", "db_url")  # fmt: skip
_OF_EACH_RELEASE: Final = frozenset(
    {"MAJOR_VERSION", "MINOR_VERSION", "PATCH_VERSION", "__version__", "__short_version__"}
)
#: Modules at a time.
_KEPT: Final = 150
#: What Home Assistant keeps for itself, in files of its own that nobody else names.
_ITS_OWN_FILES: Final = "homeassistant.helpers.storage:"


@dataclass
class Function:
    """One, or a value that a module has, and what is known of it from its text."""

    ref: str
    own: str
    calls: set[str] = field(default_factory=set)
    #: What it does itself, by kind: files, commands, connections, credentials, orders, given.
    does: dict[str, set[str]] = field(default_factory=dict)
    untraced: set[str] = field(default_factory=set)

    def note(self, kind: str, what: str) -> None:
        self.does.setdefault(kind, set()).add(what)


@dataclass
class Findings:
    """Of something that can be reached, with all that it calls."""

    fingerprint: str
    functions: dict[str, Function]
    #: What was found, by kind, and the way there.
    risks: dict[str, list[str]]
    untraced: list[str]


def _bare(node: ast.AST) -> Iterator[str]:
    """The code and nothing else, in the same words whichever Python reads it."""
    if isinstance(node, ast.arg):
        yield f"(arg {node.arg})"
        return
    if isinstance(node, ast.AnnAssign):
        yield "(set"
        yield from _bare(node.target)
        if node.value is not None:
            yield from _bare(node.value)
        yield ")"
        return
    yield f"({type(node).__name__}"
    for name, value in ast.iter_fields(node):
        if name in ("ctx", "kind", "type_comment", "returns", "type_params", "type_ignores"):
            continue
        if name == "body" and isinstance(value, list) and value and isinstance(
            node, (*_FUNCTIONS, ast.ClassDef, ast.Module)
        ) and isinstance(value[0], ast.Expr) and isinstance(value[0].value, ast.Constant) and (
            isinstance(value[0].value.value, str)
        ):  # fmt: skip
            value = value[1:]
        for one in value if isinstance(value, list) else [value]:
            if isinstance(one, ast.AST):
                yield f" {name}="
                yield from _bare(one)
            elif one is not None:
                yield f" {name}={one!r}"
    yield ")"


def own_fingerprint(node: ast.AST) -> str:
    return hashlib.sha256("".join(_bare(node)).encode()).hexdigest()[:12]


class Module:
    """The names that a module has, and where they come from."""

    def __init__(self, name: str, path: Path) -> None:
        self.name, self.path = name, path
        self.package = name if path.name == "__init__.py" else name.rpartition(".")[0]
        self.tree = ast.parse(path.read_bytes())
        self.names: dict[str, tuple] = {}
        self._gather(self.tree.body)

    def _gather(self, body: list[ast.stmt]) -> None:
        for node in body:
            for name, what in self.brought_by(node):
                self.names.setdefault(name, what)
            if isinstance(node, _FUNCTIONS):
                self.names[node.name] = ("function", node)
            elif isinstance(node, ast.ClassDef):
                self.names[node.name] = ("class", node)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        self.names[target.id] = ("value", node.value, None)
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                self.names[node.target.id] = ("value", node.value, node.annotation)
            elif type(node).__name__ == "TypeAlias":  # which older ones do not have
                self.names[node.name.id] = ("value", node.value, None)
            elif isinstance(node, (ast.If, ast.Try, ast.With)):
                for part in ("body", "orelse", "handlers", "finalbody"):
                    for one in getattr(node, part, []):
                        self._gather(one.body if isinstance(one, ast.ExceptHandler) else [one])

    def brought_by(self, node: ast.AST) -> Iterator[tuple[str, tuple]]:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    yield alias.asname, ("module", alias.name)
                else:
                    yield alias.name.partition(".")[0], ("module", alias.name.partition(".")[0])
        elif isinstance(node, ast.ImportFrom):
            source = node.module or ""
            if node.level:
                up = self.package.split(".")
                up = up[: len(up) - node.level + 1]
                source = ".".join([*up, source] if source else up)
            for alias in node.names:
                yield alias.asname or alias.name, ("from", source, alias.name)


class Source:
    """Home Assistant's, below ``root``. Read as far as it is asked for.

    What was made out of a text is some thirty times as large as the text, so only the last ones are
    kept and another one is read again. All of them would be gigabytes."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        #: The last one that was asked for is at the end.
        self._modules: dict[str, Module] = {}
        self._places: dict[str, Path | None] = {}
        self._functions: dict[str, Function | None] = {}
        #: What is being looked for, for one thing may be made from another and that from the first.
        self._busy: set[tuple] = set()
        self._members: dict[tuple, Meaning | None] = {}

    # --- finding things -----------------------------------------------------------------------

    def module(self, name: str) -> Module | None:
        if (found := self._modules.pop(name, None)) is None:
            if (path := self._place(name)) is None:
                return None
            found = Module(name, path)
            while len(self._modules) >= _KEPT:
                del self._modules[next(iter(self._modules))]
        self._modules[name] = found
        return found

    def _place(self, name: str) -> Path | None:
        if name not in self._places:
            path = self.root / name.replace(".", "/")
            both = (path / "__init__.py", path.with_suffix(".py"))
            self._places[name] = (
                next((one for one in both if one.is_file()), None)
                if name.partition(".")[0] == "homeassistant" else None
            )  # fmt: skip
        return self._places[name]

    def find(self, module: str, name: str, depth: int = 0) -> Meaning | None:
        """What this name means in this module, wherever it was imported from."""
        if (there := self.module(module)) is None:
            return ("library", f"{module}.{name}") if module else None
        found = there.names.get(name)
        if found is None or depth > 12:
            return ("module", f"{module}.{name}") if self.module(f"{module}.{name}") else None
        match found[0]:
            case "from":
                if self.module(found[1]) is None:
                    if found[1].startswith("homeassistant"):
                        return None
                    return ("library", f"{found[1]}.{found[2]}")
                return self.find(found[1], found[2], depth + 1)
            case "module":
                return ("module" if self.module(found[1]) else "library", found[1])
            case "value":
                return ("value", module, name)
        return (found[0], module, name)

    def node(self, module: str, name: str) -> ast.AST | None:
        """Of a function, class or method that is defined there."""
        if (there := self.module(module)) is None:
            return None
        first, _, rest = name.partition(".")
        found = there.names.get(first)
        if found is None or found[0] not in ("function", "class", "value"):
            return None
        node = found[1]
        for part in rest.split(".") if rest else ():
            node = next(
                (
                    n
                    for n in reversed(getattr(node, "body", []))
                    if isinstance(n, (*_FUNCTIONS, ast.ClassDef)) and n.name == part
                ),
                None,
            )
        return node

    @functools.cache  # noqa: B019 - as long as this is there
    def lineage(self, module: str, name: str) -> tuple[tuple[str, str], ...]:
        """A class and those it is made of, as far as they are Home Assistant's."""
        node = self.node(module, name)
        if not isinstance(node, ast.ClassDef):
            return ()
        found = [(module, name)]
        for base in node.bases:
            meant = Reader(self, module, "").meaning(
                base.value if isinstance(base, ast.Subscript) else base
            )
            if meant and meant[0] == "class" and (meant[1], meant[2]) != (module, name):
                found += [c for c in self.lineage(meant[1], meant[2]) if c not in found]
        return tuple(found)

    def member(self, module: str, name: str, wanted: str) -> Meaning | None:
        """Something of an instance of this class."""
        key = (module, name, wanted)
        if key not in self._members:
            if key in self._busy:
                return None
            self._busy.add(key)
            try:
                self._members[key] = self._member(*key)
            finally:
                self._busy.discard(key)
        return self._members[key]

    def _member(self, module: str, name: str, wanted: str) -> Meaning | None:
        for where, cls in self.lineage(module, name):
            node = self.node(where, cls)
            for part in getattr(node, "body", ()):
                if isinstance(part, _FUNCTIONS) and part.name == wanted:
                    how = {ast.unparse(d).rpartition(".")[2] for d in part.decorator_list}
                    if how & {"property", "cached_property", "under_cached_property"}:
                        return ("property", where, f"{cls}.{wanted}")
                    return ("method", where, f"{cls}.{wanted}")
                if isinstance(part, ast.AnnAssign) and getattr(part.target, "id", "") == wanted:
                    return Reader(self, where, cls).of_annotation(part.annotation)
            for part in getattr(node, "body", ()):
                if isinstance(part, _FUNCTIONS) and part.name in ("__init__", "__new__"):
                    found = self._set_in(where, cls, part, wanted)
                    if found is not None:
                        return found
        return None

    def _set_in(self, module: str, cls: str, begin: Any, wanted: str) -> Meaning | None:
        for node in ast.walk(begin):
            targets = getattr(node, "targets", None) or [getattr(node, "target", None)]
            if not isinstance(node, (ast.Assign, ast.AnnAssign)) or not any(
                isinstance(t, ast.Attribute) and t.attr == wanted
                and isinstance(t.value, ast.Name) and t.value.id == "self" for t in targets
            ):  # fmt: skip
                continue
            reader = Reader(self, module, cls)
            reader.take_parameters(begin)
            if isinstance(node, ast.AnnAssign):
                return reader.of_annotation(node.annotation)
            return reader.meaning(node.value)
        return None

    def calls_with(
        self, module: str, annotation: ast.AST, depth: int = 0
    ) -> Iterator[tuple[str, ast.AST]]:
        """If this is about a function to be called, what that is given: where this is written, and
        the annotation. Such types mostly have a name of their own."""
        for node in ast.walk(annotation):
            if isinstance(node, ast.Subscript):
                name = ast.unparse(node.value).rpartition(".")[2]
                inside = node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
                if name in ("Callable", "HassJob") and isinstance(inside[0], ast.List):
                    yield from ((module, one) for one in inside[0].elts)
            elif isinstance(node, ast.Name) and depth < 10:
                found = self.find(module, node.id)
                if found and found[0] == "value":
                    there = self.module(found[1]).names[found[2]][1]
                    if there is not None:
                        yield from self.calls_with(found[1], there, depth + 1)

    def modules(self, below: str) -> list[str]:
        """The names of all that there are."""
        path = self.root / below.replace(".", "/")
        found = [below] if path.is_dir() or path.with_suffix(".py").is_file() else []
        for one in sorted(path.rglob("*.py")) if path.is_dir() else ():
            parts = one.relative_to(self.root).with_suffix("").parts
            if parts[-1] != "__init__":
                found.append(".".join(parts))
            elif one.parent != path:
                found.append(".".join(parts[:-1]))
        return found

    def functions_of(self, module: str) -> list[str]:
        """Those that it has itself, and anybody may call."""
        there = self.module(module)
        return sorted(n for n, w in there.names.items() if w[0] == "function" and n[0] != "_")

    def classes_of(self, module: str) -> list[str]:
        return sorted(n for n, w in self.module(module).names.items() if w[0] == "class")

    @functools.cache  # noqa: B019
    def members_of(self, module: str, cls: str) -> dict[str, bool]:
        """What an instance has of its own class, and whether there is code behind it. Those of
        Python's own names count if they do something."""
        node = self.node(module, cls)
        found: dict[str, bool] = {}
        for part in getattr(node, "body", ()):
            if isinstance(part, _FUNCTIONS):
                found[part.name] = True
                for one in ast.walk(part):
                    if isinstance(one, ast.Attribute) and isinstance(one.ctx, ast.Store) and (
                        isinstance(one.value, ast.Name) and one.value.id == "self"
                    ):  # fmt: skip
                        found.setdefault(one.attr, False)
            elif isinstance(part, (ast.Assign, ast.AnnAssign)):
                for target in getattr(part, "targets", None) or [part.target]:
                    if isinstance(target, ast.Name):
                        found.setdefault(target.id, False)
        return {n: c for n, c in sorted(found.items())
                if n[0] != "_" or (n in _WORTH_KNOWING and c)}  # fmt: skip

    # --- actions ------------------------------------------------------------------------------

    def actions(self, integration: str) -> dict[str, list[str]]:
        """Those that a built-in integration registers, with the functions behind each. None of
        those if they were not found, for many are registered in a loop, or by a name that is made
        up on the way. ``*`` stands for the functions that do that."""
        package = f"homeassistant.components.{integration}"
        found: dict[str, list[str]] = {}
        path = self.root / package.replace(".", "/") / "services.yaml"
        for line in path.read_text("utf-8").splitlines() if path.is_file() else ():
            if line[:1].isalpha() and line.rstrip().split("#")[0].rstrip().endswith(":"):
                found[line.partition(":")[0].strip()] = []
        for name in self.modules(package):
            module = self.module(name)
            for ref, node in _functions_in(name, module.tree) if module is not None else ():
                calls = [n for n in ast.walk(node) if isinstance(n, ast.Call)]
                for call in calls:
                    kind = getattr(call.func, "attr", getattr(call.func, "id", ""))
                    if kind in _REGISTERS:
                        self._registered(integration, name, ref, node, call, found)
        for behind in found.values():
            behind += found.get("*", []) if not behind else []
        return found

    def _registered(
        self, integration: str, module: str, ref: str, node: Any, call: ast.Call,
        found: dict[str, list[str]],
    ) -> None:  # fmt: skip
        """Take down what one call registers."""
        kind = getattr(call.func, "attr", getattr(call.func, "id", ""))
        of_one = isinstance(call.func, ast.Attribute)
        text = ast.unparse(call.func)
        if kind.endswith("setup_reload_service"):
            found["reload"] = [f"homeassistant.helpers.reload:{kind}"]
            return
        if kind in ("async_register", "register"):
            if not text.endswith(("services.async_register", "services.register")):
                return
            at = (0, 1, 2)
        elif kind == "async_register_admin_service":
            at = (1, 2, 3)
        elif kind.endswith("platform_entity_service"):
            at = (1, 2, None)
        elif of_one and not text.startswith("service."):
            at = (None, 0, 2)
        else:
            at = (1, 2, 4)
        given = {k.arg: k.value for k in call.keywords}

        def said(where: int | None, *names: str) -> ast.AST | None:
            if where is not None and len(call.args) > where:
                return call.args[where]
            return next((given[n] for n in names if n in given), None)

        cls = ref.partition(":")[2].rpartition(".")[0]
        reader = Reader(self, module, cls if self.node(module, cls) else "")
        domain = said(at[0], "domain", "service_domain")
        whose = self._words(module, node, domain) if domain is not None else []
        if whose not in ([integration], []):
            return  # another integration's, which has it in its own list
        names = self._words(module, node, said(at[1], "service", "service_name", "name"))
        handler = said(at[2], "service_func", "func")
        behind: list[str] = []
        if isinstance(handler, ast.Constant) and isinstance(handler.value, str):
            behind = self._methods_named(integration, handler.value)
        elif handler is not None:
            reader._found = Function(ref, "")
            if isinstance(node, _FUNCTIONS):
                reader.take_parameters(node)
                inside = {n.name for n in ast.walk(node) if isinstance(n, _FUNCTIONS)}
            else:
                inside = set()
            word = getattr(handler, "id", "")
            words = self._words(module, node, handler)
            if words:
                behind = [m for w in words for m in self._methods_named(integration, w)]
            elif word in inside or isinstance(handler, ast.Lambda):
                behind = [ref]  # it is in this one, and read along with it
            else:
                reader._visit(handler)
                behind = sorted(reader._found.calls)
        for name in names or ["*"]:
            found.setdefault(name, []).extend(b for b in behind or [ref]
                                              if b not in found.get(name, []))  # fmt: skip

    def _methods_named(self, integration: str, name: str) -> list[str]:
        """Of the classes that an integration has. Entity services go by the name of a method."""
        return [
            f"{module}:{cls}.{name}"
            for module in self.modules(f"homeassistant.components.{integration}")
            for cls in self.classes_of(module) if self.members_of(module, cls).get(name)
            or (name[:1] == "_" and self.node(module, f"{cls}.{name}"))
        ]  # fmt: skip

    def _words(self, module: str, inside: Any, node: ast.AST | None, depth: int = 0) -> list[str]:
        """The texts that an expression may stand for. None if that cannot be told."""
        if node is None or depth > 6:
            return []
        if isinstance(node, ast.Constant):
            return [node.value] if isinstance(node.value, str) else []
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            return [w for one in node.elts for w in self._words(module, inside, one, depth + 1)]
        if isinstance(node, ast.Dict):
            return [w for one in node.keys if one is not None
                    for w in self._words(module, inside, one, depth + 1)]  # fmt: skip
        if isinstance(node, ast.Attribute):
            if node.attr == "value":
                return self._words(module, inside, node.value, depth + 1)
            meant = Reader(self, module, "").meaning(node.value)
            if meant and meant[0] == "class":
                for part in getattr(self.node(meant[1], meant[2]), "body", ()):
                    if isinstance(part, ast.Assign) and any(
                        getattr(t, "id", "") == node.attr for t in part.targets
                    ):
                        return self._words(meant[1], None, part.value, depth + 1)
            found = self.find(meant[1], node.attr) if meant and meant[0] == "module" else None
        elif isinstance(node, ast.Name):
            for loop in ast.walk(inside) if inside is not None else ():
                if isinstance(loop, (ast.For, ast.comprehension)):
                    target = loop.target
                    parts = [getattr(e, "id", "") for e in getattr(target, "elts", ())]
                    which = parts.index(node.id) if node.id in parts else None
                    source = loop.iter
                    if which == 0 and isinstance(source, ast.Call):  # what.items()
                        source = getattr(source.func, "value", source)
                    if which is not None and isinstance(source, (ast.Tuple, ast.List)):
                        source = ast.Tuple(
                            [
                                e.elts[which]
                                for e in source.elts
                                if isinstance(e, ast.Tuple) and len(e.elts) > which
                            ]
                        )
                    elif which:
                        return []
                    if which is not None or getattr(target, "id", "") == node.id:
                        return self._words(module, inside, source, depth + 1)
            found = self.find(module, node.id)
        else:
            return []
        if not found or found[0] != "value":
            return []
        there = self.module(found[1]).names[found[2]]
        return self._words(found[1], None, there[1], depth + 1)

    # --- following ------------------------------------------------------------------------------

    def function(self, ref: str) -> Function | None:
        """By its place, as in ``homeassistant.core:StateMachine.get``."""
        if ref not in self._functions:
            self._functions[ref] = None
            module, _, name = ref.partition(":")
            node = self.node(module, name)
            if node is not None and not isinstance(node, ast.ClassDef):
                cls = name.rpartition(".")[0]
                self._functions[ref] = Reader(self, module, cls).read(ref, node)
        return self._functions[ref]

    def follow(self, refs: list[str], ends: frozenset[str] = frozenset()) -> Findings:
        """All that these lead to. ``ends`` have a fingerprint of their own, and what they do is
        known, so they are not gone into, and their names are part of this one."""
        found: dict[str, Function] = {}
        way: dict[str, str] = {}
        waiting = [r for r in refs if self.function(r) is not None]
        while waiting:
            ref = waiting.pop(0)
            if ref in found or (one := self.function(ref)) is None:
                continue
            found[ref] = one
            for called in sorted(one.calls):
                if called not in found and called not in ends:
                    way.setdefault(called, ref)
                    waiting.append(called)
        risks: dict[str, list[str]] = {}
        untraced: list[str] = []
        for ref, one in found.items():
            steps = [ref]
            while steps[-1] in way and len(steps) < 30:
                steps.append(way[steps[-1]])
            by = " < ".join(short(s) for s in steps)
            if _ON_ORDERS.get(ref):
                risks.setdefault("orders", []).append(f"{_ON_ORDERS[ref]} in {by}")
            for kind, whats in one.does.items():
                if kind == "files" and any(s.startswith(_ITS_OWN_FILES) for s in steps):
                    kind = "storage"
                risks.setdefault(kind, []).extend(f"{w} in {by}" for w in sorted(whats))
            untraced.extend(f"{u} in {short(ref)}" for u in sorted(one.untraced))
        print_of = hashlib.sha256()
        # Without the module, for code that has only been moved to another file is the same.
        for one in sorted(f"{ref.partition(':')[2]}={found[ref].own};" for ref in found):
            print_of.update(one.encode())
        return Findings(print_of.hexdigest()[:12] if found else "", found, risks, untraced)


def short(ref: str) -> str:
    return ref.removeprefix("homeassistant.").removeprefix("components.").replace(":", ".")


class Reader:
    """Reads one function."""

    def __init__(self, source: Source, module: str, cls: str) -> None:
        self._source, self._module, self._class = source, module, cls
        self._known: dict[str, Meaning | None] = {}
        self._found: Function | None = None
        self._deep = 0

    def read(self, ref: str, node: ast.AST) -> Function:
        self._found = found = Function(ref, own_fingerprint(node))
        if isinstance(node, _FUNCTIONS):
            self.take_parameters(node)
            for default in [*node.args.defaults, *node.args.kw_defaults, *node.decorator_list]:
                if default is not None:
                    self._visit(default)
            self._block(node.body)
        else:
            self._visit(node)
        found.calls.discard(ref)
        return found

    def take_parameters(self, node: Any) -> None:
        every = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
        for number, one in enumerate(every):
            meant = self.of_annotation(one.annotation) if one.annotation is not None else None
            if number == 0 and self._class and one.arg == "self":
                meant = ("object", self._module, self._class)
            elif number == 0 and self._class and one.arg == "cls":
                meant = ("class", self._module, self._class)
            elif one.arg == "hass" and meant is None:
                meant = ("object", "homeassistant.core", "HomeAssistant")
            self._known[one.arg] = meant or ("given", one.arg)
        for one in (node.args.vararg, node.args.kwarg):
            if one is not None:
                self._known[one.arg] = ("plain", ("given", one.arg))

    # --- going through it -------------------------------------------------------------------------

    def _block(self, body: list[ast.stmt]) -> None:
        for node in body:
            if isinstance(node, _FUNCTIONS):  # may be called before what comes after it is known
                self._known[node.name] = ("inner", node.name)
        for node in body:
            self._visit(node)

    def _visit(self, node: ast.AST) -> None:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            there = self._source.module(self._module)
            for name, what in there.brought_by(node) if there else ():
                if what[0] == "from":
                    self._known[name] = self._source.find(what[1], what[2]) or (
                        None if what[1].startswith("homeassistant") else
                        ("library", f"{what[1]}.{what[2]}"))  # fmt: skip
                else:
                    known = self._source.module(what[1]) is not None
                    self._known[name] = ("module" if known else "library", what[1])
            return
        if isinstance(node, _FUNCTIONS):
            before = dict(self._known)
            self.take_parameters(node)
            if node.args.args and node.args.args[0].arg == "self" and "self" in before:
                self._known["self"] = before["self"]
            for one in [*node.decorator_list, *node.args.defaults]:
                self._visit(one)
            self._block(node.body)
            self._known = {**before, node.name: ("inner", node.name)}
            return
        if isinstance(node, ast.Lambda):
            before = dict(self._known)
            self.take_parameters(node)
            self._visit(node.body)
            self._known = before
            return
        if isinstance(node, ast.Assign):
            self._visit(node.value)
            meant = self.meaning(node.value)
            for target in node.targets:
                self._set(target, meant)
            return
        if isinstance(node, ast.AnnAssign):
            if node.value is not None:
                self._visit(node.value)
            self._set(node.target, self.of_annotation(node.annotation))
            return
        if isinstance(node, ast.NamedExpr):
            self._visit(node.value)
            self._set(node.target, self.meaning(node.value))
            return
        if isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
            self._visit(node.iter)
            meant = self.meaning(node.iter)
            self._set(node.target, meant[1] if meant and meant[0] == "plain" else None, loop=True)
            for part in ("ifs", "body", "orelse"):
                self._block(getattr(node, part, []))
            return
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            for one in node.generators:
                self._visit(one)
            for part in ("elt", "key", "value"):
                if (one := getattr(node, part, None)) is not None:
                    self._visit(one)
            return
        if isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                self._visit(item.context_expr)
                if item.optional_vars is not None:
                    self._set(item.optional_vars, self.meaning(item.context_expr))
            self._block(node.body)
            return
        if isinstance(node, ast.Call):
            self._call(node)
            return
        if isinstance(node, (ast.Name, ast.Attribute)):
            if isinstance(node.ctx, ast.Load):
                self._mention(node)
            if isinstance(node, ast.Attribute):
                self._visit(node.value)
            return
        for child in ast.iter_child_nodes(node):
            self._visit(child)

    def _set(self, target: ast.AST, meant: Meaning | None, loop: bool = False) -> None:
        if isinstance(target, ast.Name):
            # What is said first is most often what it is. Later ones may be None or the like.
            if loop or self._known.get(target.id) in (None, ("plain", None)):
                self._known[target.id] = meant
        elif isinstance(target, (ast.Tuple, ast.List)):
            for one in target.elts:
                self._set(one, meant if meant and meant[0] == "given" else None, loop)
        elif target is not None:
            self._visit(target)

    def _mention(self, node: ast.AST) -> None:
        """Something that is named and not called here. Whoever gets it may call it."""
        meant = self.meaning(node)
        if meant is None:
            name = getattr(node, "attr", "")
        else:
            name = meant[-1] if isinstance(meant[-1], str) else ""
            if meant[0] in ("function", "method", "property", "value"):
                self._found.calls.add(f"{meant[1]}:{meant[2]}")
            elif meant[0] in ("library", "made"):
                self._does(meant[1])
            if name in _OF_EACH_RELEASE:
                self._found.calls.discard(f"{meant[1]}:{name}")
        if any(w in name.lower() for w in _CREDENTIAL_WORDS):
            self._found.note("credentials", name)
        if (
            isinstance(node, ast.Attribute)
            and node.attr in ("data", "options")
            and (self.meaning(node.value) or ("",))[-1] == "ConfigEntry"
        ):
            self._found.note("credentials", f"ConfigEntry.{node.attr}")

    def _does(self, name: str) -> None:
        kind = next((k for start, k in _DOES if f"{name}.".startswith(start)
                     or name.startswith(start)), None)  # fmt: skip
        if kind is None:
            kind = _METHODS_THAT_DO.get(name.rpartition(".")[2])
        if kind:
            self._found.note(kind, name)

    def _call(self, node: ast.Call) -> None:
        found = self._found
        for one in [*node.args, *(k.value for k in node.keywords)]:
            self._visit(one)
        meant = self.meaning(node.func)
        text = ast.unparse(node.func)
        if isinstance(node.func, ast.Attribute):
            self._visit(node.func.value)
        elif not isinstance(node.func, ast.Name):
            self._visit(node.func)
        name = node.func.attr if isinstance(node.func, ast.Attribute) else text
        if name in _METHODS_THAT_DO and (meant is None or meant[0] != "method"):
            found.note(_METHODS_THAT_DO[name], text[:80])
        match meant and meant[0]:
            case "function" | "method" | "property" | "value":
                ref = f"{meant[1]}:{meant[2]}"
                found.calls.add(ref)
                if any(w in name.lower() for w in _CREDENTIAL_WORDS):
                    found.note("credentials", name)
                body = getattr(self._source.node(meant[1], meant[2]), "body", None)
                if meant[0] == "method" and body and _is_left_open(body):
                    found.untraced.add(f"{text[:80]}, which whoever has one fills in")
            case "class":
                for begin in ("__init__", "__post_init__", "__new__"):
                    made = self._source.member(meant[1], meant[2], begin)
                    if made and made[0] == "method":
                        found.calls.add(f"{made[1]}:{made[2]}")
            case "library" | "made":
                self._does(meant[1])
                if meant[0] == "made" or meant[1].partition(".")[0] not in _HARMLESS:
                    found.note("libraries", meant[1])
            case "given" if isinstance(node.func, ast.Name):
                found.note("given", f"calls {text[:80]}, which it is given")
            case "given":
                found.untraced.add(f"{text[:80]} (of something that it is given)")
            case "inner" | "plain" | "module":
                pass
            case "object":
                called = self._source.member(meant[1], meant[2], "__call__")
                if called and called[0] == "method":
                    found.calls.add(f"{called[1]}:{called[2]}")
                else:
                    found.untraced.add(text[:80])
            case _:
                likely = isinstance(node.func, ast.Attribute) and name in _LIKELY_PLAIN
                found.untraced.add(f"{text[:80]}{' (most likely of a dict or text)' * likely}")

    # --- what something is ------------------------------------------------------------------------

    def meaning(self, node: ast.AST | None) -> Meaning | None:
        self._deep += 1
        try:
            return self._meaning(node) if self._deep < 40 else None
        finally:
            self._deep -= 1

    def _meaning(self, node: ast.AST | None) -> Meaning | None:
        match node:
            case ast.Name():
                if node.id in self._known:
                    return self._known[node.id]
                found = self._source.find(self._module, node.id)
                if found is None and hasattr(builtins, node.id):
                    return ("library", f"builtins.{node.id}")
                return found
            case ast.Attribute():
                return self._of(self.meaning(node.value), node.attr)
            case ast.Call():
                return self._answer(node)
            case ast.Await() | ast.Starred() | ast.YieldFrom():
                return self.meaning(node.value)
            case ast.Subscript():
                return self._item(node)
            case ast.BoolOp():
                return next((m for v in node.values if (m := self.meaning(v))), None)
            case ast.IfExp():
                return self.meaning(node.body) or self.meaning(node.orelse)
            case ast.NamedExpr():
                return self.meaning(node.value)
            case ast.Constant() if node.value is None:
                return None
            case (
                ast.Constant() | ast.JoinedStr() | ast.Dict() | ast.List() | ast.Set()
                | ast.Tuple() | ast.ListComp() | ast.SetComp() | ast.DictComp()
                | ast.GeneratorExp() | ast.Compare() | ast.UnaryOp()
            ):  # fmt: skip
                inside = getattr(node, "elts", None) or getattr(node, "values", None)
                return ("plain", self.meaning(inside[0]) if inside else None)
            case ast.BinOp():
                return ("plain", None)
            case ast.Lambda():
                return ("inner", "lambda")
        return None

    def _of(self, owner: Meaning | None, name: str) -> Meaning | None:
        match owner and owner[0]:
            case "module":
                return self._source.find(owner[1], name)
            case "library" | "made":
                return ("library", f"{owner[1]}.{name}")
            case "object" | "class":
                found = self._source.member(owner[1], owner[2], name)
                if found and found[0] == "property" and owner[0] == "object":
                    if self._found is not None:
                        self._found.calls.add(f"{found[1]}:{found[2]}")
                    return self._returned(found[1], found[2]) or found
                return found
            case "value":
                return self._of(self._value(owner), name)
            case "plain":
                if name in ("get", "pop", "setdefault", "values", "popitem", "popleft", "copy"):
                    return ("plain", owner[1], name)
                return ("plain", None)
            case "given":
                return ("given", owner[1])
        return None

    def _value(self, owner: Meaning) -> Meaning | None:
        there = self._source.module(owner[1])
        found = there.names.get(owner[2]) if there else None
        if found is None or found[0] != "value":
            return None
        reader = Reader(self._source, owner[1], "")
        reader._deep = self._deep
        if found[2] is not None:
            return reader.of_annotation(found[2])
        return reader.meaning(found[1])

    def _answer(self, node: ast.Call) -> Meaning | None:
        """What a call returns."""
        meant = self.meaning(node.func)
        match meant and meant[0]:
            case "class":
                return ("object", meant[1], meant[2])
            case "function" | "method":
                found = self._returned(meant[1], meant[2])
                if found == ("itself",):
                    return self.meaning(node.func.value)
                return found
            case "library":
                if meant[1] in ("typing.cast", "builtins.super"):
                    if meant[1] == "typing.cast":
                        return self.of_annotation(node.args[0])
                    bases = self._source.lineage(self._module, self._class)[1:2]
                    return ("object", *bases[0]) if bases else None
                if meant[1] in ("builtins.getattr", "builtins.vars", "builtins.globals"):
                    return None  # whatever that is
                if meant[1] in ("builtins.getattr", "builtins.vars", "builtins.globals"):
                    return None  # whatever that is
                if meant[1].startswith("builtins."):
                    if meant[1].endswith((".list", ".set", ".tuple", ".sorted", ".next", ".iter")):
                        inside = self.meaning(node.args[0]) if node.args else None
                        if meant[1].endswith(".next"):
                            return inside[1] if inside and inside[0] == "plain" else None
                        return inside if inside and inside[0] == "plain" else ("plain", None)
                    return ("plain", None)
                return ("made", meant[1])
            case "plain":
                if len(meant) > 2:
                    return ("plain", meant[1]) if meant[2] in ("values", "copy") else meant[1]
                return meant
            case "given":
                return ("given", meant[1])
        return None

    def _returned(self, module: str, name: str) -> Meaning | None:
        node = self._source.node(module, name)
        if not isinstance(node, _FUNCTIONS) or node.returns is None:
            return None
        if ast.unparse(node.returns) in ("Self", "typing.Self"):
            return ("itself",)
        reader = Reader(self._source, module, name.rpartition(".")[0])
        reader._deep = self._deep
        return reader.of_annotation(node.returns)

    def _item(self, node: ast.Subscript) -> Meaning | None:
        owner = self.meaning(node.value)
        key = self.meaning(node.slice) if getattr(node.value, "attr", "") == "data" else None
        if key is not None and key[0] == "value":  # hass.data[A_KEY]
            return self._value(key)
        if owner is None:
            return None
        if owner[0] == "plain":
            return owner[1]
        if owner[0] == "object":
            found = self._source.member(owner[1], owner[2], "__getitem__")
            return self._returned(found[1], found[2]) if found and found[0] == "method" else None
        return ("given", owner[1]) if owner[0] == "given" else None

    def of_annotation(self, node: ast.AST | None) -> Meaning | None:
        match node:
            case ast.Constant() if isinstance(node.value, str):
                try:
                    return self.of_annotation(ast.parse(node.value, mode="eval").body)
                except SyntaxError:
                    return None
            case ast.BinOp():
                return self.of_annotation(node.left) or self.of_annotation(node.right)
            case ast.Subscript():
                name = ast.unparse(node.value).rpartition(".")[2]
                inside = node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
                if name in _HOLDERS:
                    last = [n for n in inside if not (isinstance(n, ast.Constant))]
                    which = 0 if name.endswith("Generator") else -1
                    return ("plain", self.of_annotation(last[which]) if last else None)
                if name in _AROUND:
                    return self.of_annotation(inside[-1 if name in ("Coroutine",) else 0])
                if name == "Callable":
                    return None
                return self.of_annotation(node.value)
            case ast.Name() | ast.Attribute():
                word = ast.unparse(node).rpartition(".")[2]
                if word in _PLAIN_WORDS or word in _HOLDERS:
                    return ("plain", None)
                if word in ("Any", "None", "Self", "object"):
                    return None
                found = self._source.find(self._module, node.id) if isinstance(
                    node, ast.Name) else self.meaning(node)  # fmt: skip
                match found and found[0]:
                    case "class":
                        return ("object", found[1], found[2])
                    case "library":
                        return ("made", found[1])
                    case "value":  # another name for a type
                        there = self._source.module(found[1]).names[found[2]]
                        reader = Reader(self._source, found[1], "")
                        reader._deep = self._deep + 1
                        return reader.of_annotation(there[1]) if reader._deep < 40 else None
        return None


_REGISTERS: Final = frozenset(
    {"async_register", "register", "async_register_admin_service", "async_register_entity_service",
     "async_register_platform_entity_service", "async_register_batched_entity_service",
     "async_register_batched_platform_entity_service", "async_setup_reload_service",
     "setup_reload_service"}
)  # fmt: skip


def _functions_in(module: str, tree: ast.Module) -> Iterator[tuple[str, ast.AST]]:
    """Those of a module and of its classes, each with what is inside it."""
    for node in tree.body:
        if isinstance(node, _FUNCTIONS):
            yield f"{module}:{node.name}", node
        elif isinstance(node, ast.ClassDef):
            for one in node.body:
                if isinstance(one, _FUNCTIONS):
                    yield f"{module}:{node.name}.{one.name}", one


#: Of Python's own names, those that an extension may use on an object.
_WORTH_KNOWING: Final = frozenset(
    f"__{n}__" for n in ("aenter", "aexit", "aiter", "anext", "await", "bool", "call", "contains",
                         "delitem", "enter", "exit", "getitem", "iter", "len", "next", "setitem")
)  # fmt: skip
#: Libraries that compute, and touch nothing.
_HARMLESS: Final = frozenset(
    {"abc", "array", "asyncio", "attr", "base64", "bisect", "builtins", "calendar", "collections",
     "contextlib",
     "contextvars", "copy", "dataclasses", "datetime", "decimal", "difflib", "enum", "fnmatch",
     "fractions", "functools", "hashlib", "heapq", "hmac", "html", "inspect", "ipaddress",
     "itertools", "json", "logging", "math", "mimetypes", "numbers", "operator", "orjson",
     "probatio", "propcache", "random", "re", "secrets", "statistics", "string", "struct",
     "textwrap", "time", "traceback", "types", "typing", "ulid_transform", "unicodedata", "urllib",
     "uuid", "voluptuous", "voluptuous_openapi", "warnings", "weakref", "yarl", "zlib", "zoneinfo"}
)  # fmt: skip


def _is_left_open(body: list[ast.stmt]) -> bool:
    """One that is there to be filled in by somebody else's class."""
    body = [n for n in body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant))]
    return not body or (isinstance(body[0], ast.Raise) and "NotImplemented" in ast.unparse(body[0]))
