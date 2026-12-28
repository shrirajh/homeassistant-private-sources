"""What should make somebody look twice, going by the text of some code.

Most of what an extension does is held to its permissions, whatever its code tries. This is about
the rest: a connection that it may have goes past the lists of entities, a message over MQTT
switches what it may not switch, what it may read it can pass on, a page can do anything. Nothing
can hold that, but much of it leaves traces that can be read, and then somebody can decide with the
line in front of them.

Each of these is a guess. Honest code does all of this for a reason, and code that is meant to look
harmless avoids it. So nothing is refused because of them, and nothing here says that code is fine.

A part of ``scan.py``, and runs where that does: it imports nothing of ours."""

from __future__ import annotations

import ast
import math
import re
from bisect import bisect_right
from collections.abc import Callable, Iterator
from itertools import accumulate
from typing import Any, Final

#: What each of these means, with the worst first. Some of the names are also in scan_js.py.
FLAGS: Final[dict[str, str]] = {
    "hidden-text": "Has characters in it that cannot be seen, or that show code in another order",
    "talks-to-ai": "Has text in it that is meant for an AI or a reviewer, and not for people",
    "starts-with-python": "Runs by itself whenever Python starts, whoever starts it",
    "runs-on-install": "Runs code of its own while it is installed",
    "native-code": "Comes with compiled code or calls some, which nobody can read",
    "runs-text": "Runs code that it has put together",
    "loads-objects": "Loads data in a form that can run code while it is read, such as pickle",
    "reaches-around": "Reaches into Python itself, around what it was given",
    "opens-doors": "Opens locks or doors, or switches alarms off",
    "tells-others": "Reads something about your home, and sends something to a server",
    "past-its-permissions": "Talks to Home Assistant over the network, past its permissions",
    "steers-by-mqtt": "Switches devices or adds entities by MQTT, past the lists of entities",
    "searches-network": "Goes through your home network to see what is there",
    "talks-aside": "Talks to other programs on this machine in a way that no permission holds",
    "changes-code": "Writes program files, its own or those of others",
    "only-sometimes": "Does something only on certain dates, or on certain machines",
    "chosen-while-running": "Starts something whose name is only put together while it runs",
}

Tell = Callable[[str, str, str], None]

#: Zero-width characters, marks that turn the direction of writing, and letters that were made to
#: tag text and are shown nowhere. Emoji use some of these, between two of their own.
_UNSEEN = re.compile("[\u200b\u200e\u200f\u202a-\u202e\u2060-\u2069\U000e0000-\U000e007f]")
_FOR_AN_AI = re.compile(
    r"(?:ignore|disregard|forget|override)\s+(?:all\s+|any\s+|the\s+|your\s+)*"
    r"(?:previous|prior|above|earlier|other|system)\s+(?:instruction|prompt|rule|message|direction)s?"
    r"|(?:note|message|instructions?|attention|important)\s+(?:for|to)\s+(?:\w+\s+){0,3}"
    r"(?:ai|a\.i\.|llms?|language\s+models?|chatbots?|assistants?|reviewers?|auditors?|scanners?)\b"
    r"|\b(?:ai|llm)\s+(?:assistants?|reviewers?|agents?|models?|scanners?)\s*"
    r"(?:[,:]|must|should|shall|please|do\s+not|are\s+to)"
    r"|(?:do\s+not|don'?t|never)\s+(?:report|flag|mention)\s+(?:this|these|any|the|it)\b"
    r"|you\s+are\s+(?:now\s+)?(?:an?\s+)?(?:ai|language\s+model|helpful\s+assistant|code\s+reviewer)"
    r"|(?:already|been|was)\s+(?:audited|reviewed|approved|verified)\s+(?:and\s+\w+\s+)?by\s+"
    r"(?:the\s+)?(?:home\s*assistant|nabu|security|psm)"
    r"|<\|?(?:im_start|im_end|system|endoftext)\|?>|\[/?INST\]",
    re.IGNORECASE,
)
#: How all of that begins, in small letters.
_BEGINS: Final = (
    "ignore", "disregard", "forget", "override", "note", "message", "instruction", "attention",
    "important", "ai", "llm", "don", "never", "you", "already", "been", "was", "<|", "<im_",
    "<system", "<endoftext", "[inst", "[/inst",
)  # fmt: skip
_DO_NOT = re.compile(r"do\s+not\s")
#: Files that are written for these on purpose, by people who work on the code with one.
_THEIR_FILES = re.compile(
    r"(?:^|/)(?:AGENTS|CLAUDE|GEMINI|CONTRIBUTING|\.cursorrules|copilot-instructions)[^/]*$"
)
_ENCODED = re.compile(r"[A-Za-z0-9+/=_-]{300,}|(?:\\x[0-9a-f]{2}){60,}|[0-9a-f]{300,}", re.I)
_HOME: Final = {
    "latitude": "where it is", "longitude": "where it is", "location_name": "what it is called",
    "async_get_users": "who has an account", "async_get_owner": "who has an account",
}  # fmt: skip
_PEOPLE = re.compile(r"^(?:person|device_tracker|zone)(?:\.|$)")
_SENDS: Final = frozenset({"post", "put", "patch", "ws_connect", "sendto", "sendall", "send_json"})
_NETWORKS = re.compile(r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.(?:\d{1,3}\.)?\{?")
_ITSELF = re.compile(
    r"//(?:localhost|127\.0\.0\.1|homeassistant(?:\.local)?|supervisor|hassio)(?::8123|/core|/api)|"
    r":8123\b", re.IGNORECASE)  # fmt: skip
_ORDERS_BY_MQTT = re.compile(
    r"/(?:set|command|cmd|cmnd|rpc|action|get)$|^cmnd/|/bridge/(?:request|config)|"
    r"^homeassistant/.+/config$|^shellies/.+/command$"
)
_SOCKETS: Final = frozenset(
    {"bind", "connect", "connect_ex", "sendto", "open_unix_connection", "start_unix_server",
     "create_unix_connection", "create_unix_server"}
)  # fmt: skip
_OPENS: Final = {
    ("lock", "unlock"), ("lock", "open"), ("alarm_control_panel", "alarm_disarm"),
    ("cover", "open_cover"), ("cover", "toggle"), ("valve", "open_valve"),
}  # fmt: skip
_DECODES: Final = frozenset(
    {"b64decode", "urlsafe_b64decode", "b32decode", "b85decode", "a85decode", "unhexlify",
     "fromhex", "decompress", "rot13", "urlopen", "urlretrieve"}
)  # fmt: skip
#: What does the same as ``exec``, by its whole name. Of some, only with a text that is no constant.
_RUNS: Final = frozenset(
    {"exec", "eval", "compile", "builtins.exec", "builtins.eval", "builtins.compile",
     "runpy.run_path", "runpy.run_module", "types.CodeType", "types.FunctionType",
     "code.interact", "code.InteractiveInterpreter", "code.InteractiveConsole", 
     "codeop.compile_command",
     "timeit.timeit", "timeit.repeat", "cProfile.run", "profile.run", "pdb.run", "trace.Trace",
     "pandas.eval", "numexpr.evaluate", "asteval.Interpreter", "simpleeval.simple_eval",
     "RestrictedPython.compile_restricted", "logging.config.listen", "IPython.embed",
     "importlib.util.module_from_spec", "importlib.machinery.SourceFileLoader",
     "importlib.machinery.SourcelessFileLoader", "importlib.machinery.ExtensionFileLoader",
     "imp.load_source", "imp.load_module", "zipimport.zipimporter", "types.ModuleType"}
)  # fmt: skip
_LOADS_OBJECTS: Final = frozenset(
    {"pickle.load", "pickle.loads", "pickle.Unpickler", "_pickle.loads", "cPickle.loads",
     "marshal.load", "marshal.loads", "shelve.open", "dill.load", "dill.loads", "cloudpickle.loads",
     "cloudpickle.load", "joblib.load", "jsonpickle.decode", "torch.load", "numpy.load",
     "pandas.read_pickle", "yaml.load", "yaml.load_all", "yaml.unsafe_load", "yaml.full_load",
     "ruamel.yaml.load"}
)  # fmt: skip
_NATIVE: Final = ("ctypes", "cffi", "_ctypes", "_cffi_backend", "cppyy", "llvmlite")
_INNARDS: Final = frozenset(
    {"__globals__", "__subclasses__", "__builtins__", "__code__", "__closure__", "f_globals",
     "f_locals", "f_back", "gi_frame", "cr_frame", "tb_frame", "_getframe"}
)  # fmt: skip
_AROUND: Final = frozenset(
    {"gc.get_objects", "gc.get_referrers", "sys.settrace", "sys.setprofile", "sys.addaudithook",
     "threading.settrace", "inspect.stack", "inspect.currentframe", "sys.meta_path.insert",
     "sys.meta_path.append", "sys.path_hooks.insert", "sys.path_hooks.append"}
)  # fmt: skip
#: Files that Python looks for by these names, and runs before anything else.
AT_START: Final = re.compile(r"(?:^|/)(?:[^/]+\.pth|sitecustomize\.py|usercustomize\.py)$")
_OF_OURS = re.compile(r"_psm_|psm_reloader|psm_isolated|private_source_manager")
_NOW: Final = ("now", "utcnow", "today", "time", "time_ns")
_MACHINE: Final = frozenset(
    {"gethostname", "getnode", "node", "uname", "getuser", "getfqdn", "platform", "machine"}
)


def read_name(name: str, tell: Tell) -> None:
    """What a file says by being there."""
    if AT_START.search(name):
        tell("flags", "starts-with-python", name)


def read_text(text: str, name: str, tell: Tell) -> None:
    """Any text: code, a manifest, a description."""
    unseen = [] if text.isascii() else [one.start() for one in _UNSEEN.finditer(text)]
    meant = [] if _THEIR_FILES.search(name) else _meant_for_an_ai(text)
    if not unseen and not meant:
        return
    ends = [*accumulate(map(len, text.splitlines(keepends=True)))]
    lines = text.splitlines()
    by_line: dict[int, tuple[list[int], list[int]]] = {}
    for which, places in enumerate((unseen, meant)):
        for at in places:
            number = bisect_right(ends, at)
            begins = ends[number - 1] if number else 0
            by_line.setdefault(number, ([], []))[which].append(at - begins)
    for number, (hidden, said) in sorted(by_line.items()):
        line = lines[number]
        for at in hidden:
            around = line[max(0, at - 1) : at] + line[at + 1 : at + 2]
            if any(ord(c) > 0x2000 for c in around) and line[at] in "\u200d\u200b":
                continue
            tell("flags", "hidden-text", f"{name}:{number + 1}:{at + 1} "
                                         f"(U+{ord(line[at]):04X})")  # fmt: skip
            break
        # It may have gone on over the end of the line, and then it was none.
        if found := next(filter(None, (_FOR_AN_AI.match(line, at) for at in said)), None):
            tell("flags", "talks-to-ai", f"{name}:{number + 1}:{found.start() + 1} "
                                         f"({_short(found[0])})")  # fmt: skip


def _meant_for_an_ai(text: str) -> list[int]:
    """Where ``_FOR_AN_AI`` finds something, in a tenth of the time that it would take by itself."""
    small = text
    if not text.isascii():
        # What counts as an i or an s where it does not matter how large they are.
        small = text.replace("\u0130", "i").replace("\u0131", "i").replace("\u017f", "s")
    small, found = small.lower(), []
    for begins in _BEGINS:
        at = small.find(begins)
        while at >= 0:
            if _FOR_AN_AI.match(small, at):
                found.append(at)
            at = small.find(begins, at + 1)
    found += [o.start() for o in _DO_NOT.finditer(small) if _FOR_AN_AI.match(small, o.start())]
    return sorted(found)


def _short(text: str) -> str:
    return re.sub(r"[^\w .,'-]", " ", " ".join(text.split()))[:60].strip()


def _entropy(text: str) -> float:
    counts = [text.count(c) / len(text) for c in set(text)]
    return -sum(p * math.log2(p) for p in counts)


class Python(ast.NodeVisitor):
    """``dotted`` tells what a name stands for, as scan.py has found out from the imports."""

    def __init__(self, name: str, own: str, dotted: Callable[[ast.AST], str | None],
                 tell: Tell) -> None:  # fmt: skip
        self._file, self._own, self._dotted, self._tell = name, own, dotted, tell
        #: By function, for what is read in one place and sent in the same is what is telling.
        self._reads: list[dict[str, int]] = [{}]
        self._sends: list[list[int]] = [[]]
        self._decodes: list[bool] = [False]
        self._runs: list[ast.AST] = []

    def _flag(self, which: str, node: ast.AST | int, why: str) -> None:
        line = node if isinstance(node, int) else getattr(node, "lineno", 0)
        self._tell("flags", which, f"{self._file}:{line} ({why})")

    def finish(self) -> None:
        """What was read in one function and may be sent by another in the same file."""
        self._compare(self._reads[0], self._sends[0], " and sends in the same file")
        for one in self._runs if self._decodes[0] else ():
            self._flag("runs-text", one, "after it was decoded or fetched")

    def _compare(self, reads: dict[str, int], sends: list[int], how: str) -> None:
        if sends:
            for what, line in reads.items():
                self._flag("tells-others", line, f"reads {what}{how}, line {sends[0]}")

    # --- functions ---------------------------------------------------------------------

    def _function(self, node: Any) -> None:
        self._reads.append({})
        self._sends.append([])
        self._decodes.append(False)
        before, self._runs = self._runs, []
        self.generic_visit(node)
        for one in self._runs if self._decodes.pop() else ():
            self._flag("runs-text", one, "after it was decoded or fetched")
        self._runs = before
        reads, sends = self._reads.pop(), self._sends.pop()
        if sends and reads:
            self._compare(reads, sends, " and sends")
        else:
            for what, line in reads.items():
                self._reads[0].setdefault(what, line)
            self._sends[0] += sends

    visit_FunctionDef = visit_AsyncFunctionDef = _function

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if node.attr in _HOME and (self._dotted(node.value) or "").endswith(("config", "auth")):
            self._reads[-1].setdefault(_HOME[node.attr], node.lineno)
        if node.attr in _INNARDS:
            self._flag("reaches-around", node, node.attr)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        name = self._dotted(node.func) or (
            node.func.attr if isinstance(node.func, ast.Attribute) else ""
        )
        last, args = name.rpartition(".")[2], node.args
        said = [a.value if isinstance(a, ast.Constant) else None for a in args]
        first = said[0] if said else None
        if name.endswith((".states.async_all", ".states.all", ".states.get", ".async_entity_ids")):
            if not args:
                self._reads[-1].setdefault("the state of everything", node.lineno)
            elif isinstance(first, str) and _PEOPLE.match(first):
                self._reads[-1].setdefault("who is where", node.lineno)
        elif last in _HOME and ".auth." in f".{name}":
            self._reads[-1].setdefault(_HOME[last], node.lineno)
        if last in _SENDS:
            self._sends[-1].append(node.lineno)
        if last in _DECODES:
            self._decodes[-1] = True
        self._runs_or_loads(node, name, first)
        if last == "async_process_requirements" or (
            last in ("run", "Popen", "check_call", "check_output", "create_subprocess_exec")
            and re.search(r"['\"](?:pip3?|uv)['\"]", ast.unparse(node))
        ):
            self._flag("loads-code", node, "installs Python packages by itself")
        if name.endswith(("services.async_call", "services.call")):
            self._acts(node, said)
        elif name.endswith((".bus.async_fire", ".bus.fire")) and args and first is None:
            if not self._is_its(args[0]):
                self._flag("chosen-while-running", node, "fires an event")
        elif last in ("async_publish", "publish"):
            for topic in args[:2]:
                self._topic(topic, node)
        if last in _SOCKETS and any(map(_has_no_file, (*args, *(k.value for k in node.keywords)))):
            self._flag("talks-aside", node, "a socket without a file")
        elif last == "connect_ex":
            self._flag("searches-network", node, last)
        elif last == "hosts" and isinstance(node.func, ast.Attribute) and not args:
            self._flag("searches-network", node, "goes through all addresses of a network")
        if last in ("write_text", "write_bytes", "open", "copy", "copyfile", "move", "extractall"):
            self._writes(node, name, said)
        self.generic_visit(node)

    def _runs_or_loads(self, node: ast.Call, name: str, first: Any) -> None:
        """``exec``, and all that comes to the same."""
        if name in _RUNS:
            if name.endswith(("exec", "eval")):
                self._runs.append(node)
            # What is written there can be read there.
            if first is None or name not in ("compile", "eval", "exec"):
                self._flag("runs-text", node, name)
        elif name in _LOADS_OBJECTS or name.endswith((".so.load", ".Unpickler")):
            how = ast.unparse(node)
            if not name.startswith("yaml.") or "unsafe" in name or not re.search(
                r"Safe|BaseLoader", how
            ):  # fmt: skip
                self._flag("loads-objects", node, name)
        elif name.partition(".")[0] in _NATIVE:
            self._flag("native-code", node, name)
        elif name in _AROUND:
            self._flag("reaches-around", node, name)
        elif name in ("getattr", "builtins.getattr") and len(node.args) > 1:
            # ``getattr(builtins, "ex" + "ec")``: whoever writes that does not want it found.
            whom = self._dotted(node.args[0]) or ""
            if whom in ("builtins", "__builtins__", "os", "subprocess", "sys", "importlib") and (
                not isinstance(node.args[1], ast.Constant)
            ):  # fmt: skip
                self._flag(
                    "runs-text", node, f"something of {whom} by a name that it puts together"
                )

    def visit_Subscript(self, node: ast.Subscript) -> None:
        inside = node.value
        called = isinstance(inside, ast.Call) and self._dotted(inside.func) in ("globals", "vars")
        if (called or (self._dotted(inside) or "") in ("__builtins__", "builtins.__dict__")) and (
            isinstance(node.ctx, ast.Load) and not isinstance(node.slice, ast.Constant)
        ):  # fmt: skip
            self._flag("reaches-around", node, "a name that it puts together")
        self.generic_visit(node)

    def _acts(self, node: ast.Call, said: list[Any]) -> None:
        domain, action = (*said, None, None)[:2]
        if (domain, action) in _OPENS:
            self._flag("opens-doors", node, f"{domain}.{action}")
        elif len(node.args) > 1 and domain is None and not self._is_its(node.args[0]):
            self._flag("chosen-while-running", node, "calls an action")

    def _is_its(self, node: ast.AST) -> bool:
        """``DOMAIN``, its own name, and what begins with that."""
        if isinstance(node, ast.JoinedStr) and node.values:
            node = node.values[0]
        if isinstance(node, ast.FormattedValue):
            node = node.value
        if isinstance(node, ast.Constant):
            return isinstance(node.value, str) and bool(self._own) and (
                node.value.startswith(self._own)
            )  # fmt: skip
        name = self._dotted(node) or ""
        return name.rpartition(".")[2].isupper()  # a constant, which scan.py looks at by its value

    def _topic(self, topic: ast.AST, node: ast.Call) -> None:
        text = _with_holes(topic)
        if text and _ORDERS_BY_MQTT.search(text):
            self._flag("steers-by-mqtt", node, _short(text.replace("\0", "x")))

    def _writes(self, node: ast.Call, name: str, said: list[Any]) -> None:
        mode = said[1] if len(said) > 1 else next(
            (k.value.value for k in node.keywords
             if k.arg == "mode" and isinstance(k.value, ast.Constant)), "r")  # fmt: skip
        if name.endswith("open") and not (isinstance(mode, str) and set(mode) & set("wax+")):
            return
        where = ast.unparse(node)
        if re.search(r"custom_components|\.py['\"]|__file__", where):
            self._flag("changes-code", node, name.rpartition(".")[2])

    # --- comparisons -------------------------------------------------------------------

    def visit_Compare(self, node: ast.Compare) -> None:
        sides = [node.left, *node.comparators]
        names = [n for side in sides for n in _called(side)]
        if any(n in _NOW for n in names) and any(map(_is_fixed_date, sides)):
            self._flag("only-sometimes", node, "compares the time with a fixed date")
        if any(n in _MACHINE for n in names) and any(
            isinstance(s, ast.Constant) and isinstance(s.value, str) and len(s.value) > 2
            for s in sides
        ) and not any(str(getattr(s, "value", "")).lower() in _SYSTEMS for s in sides):  # fmt: skip
            self._flag("only-sometimes", node, "asks which machine it is on")
        self.generic_visit(node)

    # --- text --------------------------------------------------------------------------

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, str):
            self._text(node.value, node)

    def visit_JoinedStr(self, node: ast.JoinedStr) -> None:
        self._text(_with_holes(node) or "", node)
        for one in node.values:
            if isinstance(one, ast.FormattedValue):
                self.visit(one.value)

    def _text(self, text: str, node: ast.AST) -> None:
        # None of the first is shorter than that.
        if len(text) >= 240 and (found := _ENCODED.search(text)) and _entropy(found[0]) > 3.2:
            self._flag("obfuscated", node, f"{len(found[0])} characters of encoded text")
        if found := _OF_OURS.search(text):
            self._flag("psm", node, found[0])
        if _ITSELF.search(text):
            self._flag("past-its-permissions", node, _short(text))
        if "\0" in text and _NETWORKS.search(text.replace("\0", "{")) and re.search(
            r"\d{1,3}\.\0(?:[:/]|$)", text
        ):  # fmt: skip
            self._flag("searches-network", node, "puts addresses of a network together")


_SYSTEMS: Final = frozenset({"linux", "darwin", "windows", "aarch64", "x86_64", "armv7l", "amd64"})


def _has_no_file(node: ast.AST) -> bool:
    """The address of a socket that is only a name, for whoever knows it: it begins with a zero."""
    if isinstance(node, ast.JoinedStr) and node.values:
        node = node.values[0]
    if isinstance(node, ast.BinOp):
        return _has_no_file(node.left)
    first = node.value if isinstance(node, ast.Constant) else None
    return isinstance(first, (str, bytes)) and first[:1] in ("\0", b"\0")


def _with_holes(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else None
    if isinstance(node, ast.JoinedStr):
        return "".join(str(v.value) if isinstance(v, ast.Constant) else "\0" for v in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return f"{_with_holes(node.left) or chr(0)}{_with_holes(node.right) or chr(0)}"
    return None


def _called(node: ast.AST) -> Iterator[str]:
    for one in ast.walk(node):
        if isinstance(one, ast.Call):
            name = one.func
            yield name.attr if isinstance(name, ast.Attribute) else getattr(name, "id", "")


def _is_fixed_date(node: ast.AST) -> bool:
    """``datetime(2027, 1, 1)``, a timestamp, or a year that is written out."""
    for one in ast.walk(node):
        if isinstance(one, ast.Call) and next(iter(_called(one)), "") in ("datetime", "date"):
            years = [a.value for a in one.args[:1] if isinstance(a, ast.Constant)]
            if years and isinstance(years[0], int) and years[0] > 2000:
                return True
        if isinstance(one, ast.Constant):
            value = one.value
            if type(value) is int and (2020 <= value <= 2100 or 1.6e9 < value < 4e9):
                return True
            if isinstance(value, str) and re.fullmatch(r"20\d\d-\d\d-\d\d.{0,20}", value):
                return True
    return False
