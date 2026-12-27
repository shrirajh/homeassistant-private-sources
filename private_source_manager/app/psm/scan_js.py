"""What stands out in JavaScript and in web pages, going by their text.

Nothing limits a page: it can do all that whoever looks at it can. So all that can be done is to say
what a card or a page seems to be about to do that most do not. That is a guess, and code that is
meant to look harmless will. What was made small or unreadable says next to nothing, and then that
is what is said.

A part of ``scan.py``, and runs where that does."""

from __future__ import annotations

import re
from collections.abc import Callable
from html.parser import HTMLParser
from typing import Any, Final

#: What each of these means, with the worst first. The page shows them in this order.
FLAGS: Final[dict[str, str]] = {
    "sign-in": "Touches the sign-in of whoever looks at it",
    "psm": "Speaks of Private Source Manager or the Supervisor's pages",
    "obfuscated": "Was made unreadable on purpose, as far as can be told",
    "runs-text": "Runs code that it has put together",
    "loads-code": "Loads more code while it runs",
    "listens-in": "Follows what is typed, copied, said or shown, also outside of its own part",
    "sends-out": "Sends something to, or fetches something from, another server",
    "admin": "Uses commands for administrators",
    "own-page": "Reaches into Home Assistant's own page",
    "minified": "Was made small, so little of what it does can be told from it",
}

_TOKEN = re.compile(
    r"""
    (?P<space>\s+|//[^\n]*|/\*[\s\S]*?\*/|<!--[^\n]*)
  | (?P<number>(?:0[xXbBoO][\da-fA-F_]+|\d[\d_]*\.?[\d_]*(?:[eE][+-]?\d+)?|\.\d+)n?)
  | (?P<name>(?:[A-Za-z_$\u0080-\U0010ffff]|\\u[\da-fA-F{}]+)
             (?:[\w$\u0080-\U0010ffff]|\\u[\da-fA-F{}]+)*)
  | (?P<text>"(?:[^"\\\n]|\\[\s\S])*"|'(?:[^'\\\n]|\\[\s\S])*')
  | (?P<sign>=>|\?\.|\.\.\.|[-+*/%&|^!=<>?]=?=?=?|[\[\](){};,.:~@#`])
    """,
    re.VERBOSE,
)
_REGEXP = re.compile(r"/(?:[^/\\\[\n]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/[a-z]*")
#: After one of these a slash begins a pattern, and does not divide anything.
_BEFORE_REGEXP: Final = frozenset(
    {"(", ",", "=", ":", "[", "!", "&", "|", "?", "{", "}", ";", "+", "-", "*", "%", "^", "~", "<",
     ">", "=>", "return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else",
     "do", "&&", "||", "??", "==", "===", "!=", "!=="}
)  # fmt: skip
_ESCAPE = re.compile(r"\\(?:x([\da-fA-F]{2})|u([\da-fA-F]{4})|u\{([\da-fA-F]+)\}|(.))", re.DOTALL)

_SIGN_IN = re.compile(
    r"hassTokens|refresh_token|long_lived_access_token|/auth/token\b|auth/refresh"
)
_SIGN_IN_NAMES: Final = frozenset(
    {"hassTokens", "refresh_token", "refreshToken", "accessToken", "access_token"}
)
#: Of these, what every service calls it that one can sign in to.
_ANY_SIGN_IN: Final = _SIGN_IN_NAMES - {"hassTokens"}
_PSM = re.compile(r"private_source_manager|psm_reloader|psm_isolated|hassio_ingress|api/hassio\b")
_ADMIN = re.compile(
    r"^(?:/?api/)?(?:config/(?:auth|core|automation/config|script/config|scene/config|"
    r"config_entries)|config/auth_provider|auth/(?!sign_path|current_user)|supervisor/|hassio/|"
    r"backup/|config_entries/|lovelace/(?:config/save|config/delete|resources|dashboards/(?:create|"
    r"update|delete))|execute_script|system_log/|blueprint/(?:save|delete|import)|"
    r"persistent_notification/dismiss)"
)
_ADMIN_ACTIONS: Final = frozenset({"shell_command", "python_script", "hassio", "backup"})
_OWN_PAGE = re.compile(r"^(?:home-assistant(?:-main)?|ha-panel-[\w-]+|partial-panel-resolver|"
                       r"ha-drawer|ha-sidebar|hui-root)(?:$|[\s>.:\[#])")  # fmt: skip
_OUTSIDE = re.compile(r"^(?:https?:|wss?:)?//([^/\s\"'`?#]+)", re.IGNORECASE)
#: Only names of something. Nothing is fetched from there.
_NO_SERVER = re.compile(r"(?:^|\.)(?:w3\.org|example\.(?:com|org|net)|home-assistant\.io)$")
_SENDS: Final = frozenset({"fetch", "WebSocket", "EventSource", "sendBeacon", "XMLHttpRequest"})
#: What opens the house. A button for it on a card is no more than that, and worth a look.
_OPENS: Final = frozenset({"unlock", "open", "alarm_disarm", "open_cover", "open_valve"})
_GUARDS: Final = frozenset({"lock", "alarm_control_panel", "cover", "valve"})
_TYPED: Final = frozenset({"keydown", "keyup", "keypress", "input", "paste", "beforeinput"})
_SCRAMBLED = re.compile(r"_0x[\da-f]{4,}")

Tell = Callable[[str, str, str], None]


class _Lines:
    """Where something is, as an editor counts."""

    def __init__(self, text: str, first: int = 1) -> None:
        self._first = first
        self._starts = [0, *(m.end() for m in re.finditer("\n", text))]

    def at(self, position: int) -> str:
        import bisect

        line = bisect.bisect_right(self._starts, position) - 1
        return f"{line + self._first}:{position - self._starts[line] + 1}"


def _said(raw: str) -> str:
    def one(found: re.Match) -> str:
        code = found[1] or found[2] or found[3]
        try:
            return chr(int(code, 16)) if code else found[4]
        except (ValueError, OverflowError):
            return ""

    return _ESCAPE.sub(one, raw)


def tokens(text: str) -> list[tuple[str, str, int]]:
    """``(kind, what, position)`` of all there is to it: names, signs, numbers, texts. A text with
    holes in it is one with ``\\0`` for each of them, and what is in the holes follows."""
    found: list[tuple[str, str, int]] = []
    at, holes, last = 0, [], ""
    size = len(text)

    def template(begin: int) -> int:
        """From after the backtick, or after a hole, to the end or the next hole."""
        end = begin
        while end < size and text[end] != "`":
            if text[end] == "\\":
                end += 2
            elif text.startswith("${", end):
                return end
            else:
                end += 1
        return min(end, size)

    def piece(begin: int, start: int, said: str) -> int:
        end = template(begin)
        said += _said(text[begin:end])
        if text.startswith("${", end):
            holes.append([0, said + "\0", start])
            return end + 2
        found.append(("text", said, start))
        return end + 1

    while at < size:
        if text[at] == "`":
            at, last = piece(at + 1, at, ""), "`"
            continue
        if holes and text[at] in "{}":
            if text[at] == "{":
                holes[-1][0] += 1
            elif holes[-1][0] == 0:
                _depth, said, start = holes.pop()
                at, last = piece(at + 1, start, said), "`"
                continue
            else:
                holes[-1][0] -= 1
        if text[at] == "/" and (last in _BEFORE_REGEXP or not last) and (
            (pattern := _REGEXP.match(text, at)) and text[at : at + 2] not in ("//", "/*")
        ):  # fmt: skip
            found.append(("pattern", pattern[0], at))
            at, last = pattern.end(), "/x/"
            continue
        if (one := _TOKEN.match(text, at)) is None:
            at += 1
            continue
        kind, what = one.lastgroup or "", one[0]
        if kind != "space":
            last = what if kind in ("sign", "name") else kind
            # A name can be written in numbers as well, and is still that name.
            plain = what[1:-1] if kind == "text" else what
            found.append((kind, _said(plain) if kind in ("text", "name") else what, at))
        at = one.end()
    return found


def read(text: str, name: str, tell: Tell, *, is_page: bool = False) -> None:
    """``tell(kind, what, where)`` for all that stands out, and for each server that it names."""
    if is_page:
        _Page(name, tell).feed(text)
        return
    _read_script(text, name, tell, 1)


def _read_script(text: str, name: str, tell: Tell, first_line: int) -> None:
    lines, found = _Lines(text, first_line), tokens(text)
    size = len(found)

    def flag(which: str, position: int, why: str) -> None:
        why = re.sub(r"[^\x20-\x7e]", "…", why)[:80]
        tell("flags", which, f"{name}:{lines.at(position)} ({why})")

    def is_sign(at: int, sign: str) -> bool:
        return at < size and found[at][0] == "sign" and found[at][1] == sign

    def text_at(at: int) -> str | None:
        return found[at][1] if at < size and found[at][0] == "text" else None

    # A page that asks for one of Node's own modules does not even begin in a browser. So this is no
    # part of one, and nobody's sign-in to Home Assistant is anywhere near.
    is_program = any(
        kind == "text"
        and what.startswith("node:")
        and at
        and found[at - 1][1] in ("from", "import")
        for at, (kind, what, _where) in enumerate(found)
    )
    reads: dict[str, int] = {}
    told: list[bool] = []
    _how_readable(text, found, flag)
    for at, (kind, what, where) in enumerate(found):
        if kind == "text":
            _of_text(what, where, flag, is_program)
            server = _OUTSIDE.match(what) if at and found[at - 1][1] in ("from", "import") else None
            if server and not _NO_SERVER.search(server[1].lower()):
                flag("loads-code", where, what)
        elif kind == "name":
            before = found[at - 1][1] if at else ""
            if what in _SIGN_IN_NAMES and not (is_program and what in _ANY_SIGN_IN) and not (
                is_sign(at + 1, "=") and before in ("const", "let", "var")
            ):  # fmt: skip
                flag("sign-in", where, what)
            elif what == "cookie" and before == "." and found[at - 2][1] == "document":
                flag("sign-in", where, "document.cookie")
            elif what == "auth" and before in (".", "?.") and (
                at + 2 < size and found[at + 1][1] in (".", "?.") and found[at + 2][1] == "data"
            ):  # fmt: skip
                flag("sign-in", where, "auth.data")
            elif what == "WebAssembly" and before not in ("const", "let", "var"):
                flag("native-code", where, "runs WebAssembly")
            elif what == "eval" and is_sign(at + 1, "(") and before not in (".", "function"):
                flag("runs-text", where, "eval")
            elif what == "Function" and is_sign(at + 1, "(") and before not in (".", "?."):
                flag("runs-text", where, "Function")
            elif what in ("setTimeout", "setInterval") and text_at(at + 2) is not None:
                flag("runs-text", where, f"{what} with a text")
            elif what == "write" and before == "." and found[at - 2][1] == "document":
                flag("runs-text", where, "document.write")
            elif what == "srcdoc":
                flag("runs-text", where, "srcdoc")
            elif what == "import" and is_sign(at + 1, "("):
                aim = text_at(at + 2)
                if aim is None or "\0" in aim:
                    flag("loads-code", where, "import of a name that it puts together")
                elif _OUTSIDE.match(aim):
                    flag("loads-code", where, f"import of {aim}")
            elif what == "createElement" and (text_at(at + 2) or "").lower() == "script":
                flag("loads-code", where, "a script element")
            elif (
                what == "importScripts"
                or (what in ("Worker", "SharedWorker") and before == "new")
                or (what == "register" and at > 1 and found[at - 2][1] == "serviceWorker")
            ):
                flag("loads-code", where, what)
            elif what in ("parent", "top") and before == "." and found[at - 2][1] == "window":
                flag("own-page", where, f"window.{what}")
            elif what in _SENDS and is_sign(at + 1, "("):
                told.append(_of_sending(what, at, found, flag))
            elif what == "callService" and text_at(at + 2) in _ADMIN_ACTIONS:
                flag("admin", where, f"actions of {text_at(at + 2)}")
            elif what == "callService" and text_at(at + 2) in _GUARDS and text_at(at + 4) in _OPENS:
                flag("opens-doors", where, f"{text_at(at + 2)}.{text_at(at + 4)}")
            elif what == "addEventListener" and before == "." and text_at(at + 2) in _TYPED and (
                found[at - 2][1] in ("window", "document", "body", "documentElement")
            ):  # fmt: skip
                flag("listens-in", where, f"{text_at(at + 2)} anywhere on the page")
            elif what in ("getUserMedia", "getDisplayMedia", "readText") and is_sign(at + 1, "("):
                flag("listens-in", where, what)
            elif (
                what in ("states", "user") and before in (".", "?.") and "hass" in found[at - 2][1]
            ):
                reads.setdefault(f"hass.{what}", where)
    if any(told):
        for what, where in reads.items():
            flag("tells-others", where, f"reads {what} and sends in the same file")


def _of_text(
    what: str, where: int, flag: Callable[[str, int, str], None], is_program: bool = False
) -> None:
    if len(what) > 4000:
        return  # a picture, or a style
    signs = [m[0] for m in _SIGN_IN.finditer(what)]
    if signs := [s for s in signs if not (is_program and s in _ANY_SIGN_IN)]:
        flag("sign-in", where, signs[0])
    if _PSM.search(what):
        flag("psm", where, _PSM.search(what)[0])
    elif _ADMIN.match(what):
        flag("admin", where, what)
    if _OWN_PAGE.match(what):
        flag("own-page", where, what)
    if what.lower().startswith("javascript:") and len(what) > 12 and "void" not in what:
        flag("runs-text", where, "a link that is a script")


def _of_sending(what: str, at: int, found: list, flag: Callable[[str, int, str], None]) -> bool:
    """Whether it goes to somebody else's server, as far as that is written there."""
    where = found[at][2]
    if what == "XMLHttpRequest":
        # Where to is said later on, and may be anywhere.
        aims = [found[i + 4] for i in range(at, min(at + 400, len(found) - 4))
                if found[i][1] == "open" and found[i + 1][1] == "("]  # fmt: skip
        aim = next((a[1] for a in aims if a[0] == "text"), None)
    else:
        kind, aim, _ = found[at + 2] if at + 2 < len(found) else ("", "", 0)
        aim = aim if kind == "text" else None
    if aim is None:
        flag("sends-out", where, f"{what} to an address that it puts together")
    elif server := _OUTSIDE.match(aim):
        flag("sends-out", where, f"{what} to {server[1]}".replace("\0", "*"))
        return not _NO_SERVER.search(server[1].lower())
    return False


def _how_readable(text: str, found: list, flag: Callable[[str, int, str], None]) -> None:
    scrambled = _SCRAMBLED.findall(text)
    if len(scrambled) > 10:
        return flag("obfuscated", text.index(scrambled[0]), f"names such as {scrambled[0]}")
    escaped = len(re.findall(r"\\x[\da-fA-F]{2}", text))
    if escaped > 200 and escaped * 4 > len(text) / 10:
        return flag("obfuscated", text.index("\\x"), "text that is written in numbers")
    for at, (kind, what, where) in enumerate(found):
        if what == "atob" and at + 2 < len(found) and found[at + 2][0] == "text" and (
            kind == "name" and len(found[at + 2][1]) > 200
        ):  # fmt: skip
            flag("obfuscated", where, "a long text that is decoded first")
            break
    names = [what for kind, what, _ in found if kind == "name"]
    longest = max(map(len, text.splitlines()), default=0)
    if longest > 2000 and names and sum(len(n) <= 2 for n in names) > len(names) / 3:
        flag("minified", 0, f"a line of {longest} characters")
    return None


class _Page(HTMLParser):
    def __init__(self, name: str, tell: Tell) -> None:
        super().__init__(convert_charrefs=True)
        self._name, self._tell, self._in_script = name, tell, False

    def _flag(self, which: str, why: str) -> None:
        line, column = self.getpos()
        self._tell("flags", which, f"{self._name}:{line}:{column + 1} ({why[:80]})")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Any]]) -> None:
        said = {k: v or "" for k, v in attrs}
        self._in_script = tag == "script"
        aim = said.get("src") or said.get("href") or said.get("action") or said.get("data") or ""
        if server := _OUTSIDE.match(aim.strip()):
            if tag in ("script", "link", "object", "embed"):
                self._flag("loads-code", f"{tag} from {server[1]}")
            elif tag in ("iframe", "form"):
                self._flag("sends-out", f"{tag} of {server[1]}")
        for name, text in said.items():
            if name.startswith("on") and text:
                _read_script(text, self._name, self._tell, self.getpos()[0])

    def handle_endtag(self, tag: str) -> None:
        self._in_script = self._in_script and tag != "script"

    def handle_data(self, data: str) -> None:
        if self._in_script and data.strip():
            _read_script(data, self._name, self._tell, self.getpos()[0])
