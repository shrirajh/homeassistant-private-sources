"""What stands out in JavaScript and in web pages, going by their text.

Nothing limits a page: it can do all that whoever looks at it can. So all that can be done is to say
what a card or a page seems to be about to do that most do not. That is a guess, and code that is
meant to look harmless will. What was made small or unreadable says next to nothing, and then that
is what is said.

A part of ``scan.py``, and runs where that does."""

from __future__ import annotations

import re
from collections import Counter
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

_SPACE: Final = r"(?:\s+|//[^\n]*|/\*[\s\S]*?\*/|<!--[^\n]*)*+"
_NUMBER: Final = r"(?:0[xXbBoO][\da-fA-F_]+|\d[\d_]*\.?[\d_]*(?:[eE][+-]?\d+)?|\.\d+)n?"
_LETTER: Final = r"[A-Za-z_$\u0080-\U0010ffff]"
_LETTERS: Final = r"[\w$\u0080-\U0010ffff]"
_CODED: Final = r"\\u[\da-fA-F{}]+"  # a letter that is written as a number


def _pattern(special: str) -> re.Pattern[str]:
    """The next piece of some code, with all that means nothing before it. Every search finds one,
    so that whatever is no code at all is gone past. Most pieces are of the first group, and are
    looked at no further. ``special`` are signs that belong to the last one."""
    signs = "".join(c for c in "[](){};,.:~@#" if c not in special)
    return re.compile(
        rf"""{_SPACE}(?:
            ({_LETTER}{_LETTERS}*+(?!{_CODED}) | {_NUMBER}
             | => | \?\. | \.\.\. | [-+*%&|^!=<>?]=?=?=? | [{re.escape(signs)}])
          | ("[^"\\\n]*+(?:\\[\s\S][^"\\\n]*+)*+"|'[^'\\\n]*+(?:\\[\s\S][^'\\\n]*+)*+')
          | ((?:{_LETTER}|{_CODED})(?:{_LETTERS}|{_CODED})*)
          | (/=?=?=? | [\s\S] | \Z)
        )""",
        re.VERBOSE,
    )


_IS_NAME: Final = re.compile(rf"{_LETTER}|\\")
_CODE: Final = _pattern("")
_IN_A_HOLE: Final = _pattern("{}")
_REGEXP = re.compile(r"/(?:[^/\\\[\n]|\\.|\[(?:[^\]\\\n]|\\.)*\])+/[a-z]*")
#: After one of these a slash begins a pattern, and does not divide anything.
_BEFORE_REGEXP: Final = frozenset(
    {"(", ",", "=", ":", "[", "!", "&", "|", "?", "{", "}", ";", "+", "-", "*", "%", "^", "~", "<",
     ">", "=>", "return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else",
     "do", "&&", "||", "??", "==", "===", "!=", "!=="}
)  # fmt: skip
#: Of a text in backticks, up to its end or a hole in it.
_PART = re.compile(r"((?:[^`\\$]|\\[\s\S]|\$(?!\{))*+(?:\\\Z)?)(?:(\$\{)|`|\Z)")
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

#: Names that something is said about below, if the rest fits. All others are gone past.
_NAMES: Final = _SIGN_IN_NAMES | _SENDS | {
    "cookie", "auth", "WebAssembly", "eval", "Function", "setTimeout", "setInterval", "write",
    "srcdoc", "import", "createElement", "importScripts", "Worker", "SharedWorker", "register",
    "parent", "top", "callService", "addEventListener", "getUserMedia", "getDisplayMedia",
    "readText", "states", "user", "atob",
}  # fmt: skip
#: Is found in every text that ``_of_text`` has something to say about.
_WORTH_A_LOOK = re.compile(
    r"oken|psm_|private_source|hassio|auth/|config|supervisor/|backup/|lovelace/|execute_script|"
    r"system_log/|blueprint/|persistent_notification/|home-assistant|ha-|partial-panel|hui-root|"
    r"[tT]:|\\"
)
_QUOTES: Final = ("'", '"', "`")
#: What comes before the name of a file that is loaded, as it was found.
_FROM: Final = frozenset(
    q.format(w) for w in ("from", "import") for q in ("{}", "'{}'", '"{}"', "`{}")
)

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


def _what(raw: str) -> str:
    """What a piece says: without the quotes around it, and with the letters that it stands for."""
    if raw[0] == "`":
        return raw[1:]
    said = raw[1:-1] if raw[0] in _QUOTES else raw
    return _said(said) if "\\" in said and raw[0] != "/" else said


def split(text: str) -> tuple[list[str], list[tuple[int, int]]]:
    """All pieces of some code as they are written there: names, signs, numbers, texts. Of one with
    holes in it that is a backtick and what it says, with ``\\0`` for each hole, and what is in the
    holes comes before it. Then those that are worth a look: which one it is, and where."""
    pieces: list[str] = []
    worth: list[tuple[int, int]] = []
    holes: list[list[Any]] = []
    at, size, add = 0, len(text), pieces.append
    hole = -1  # how many pieces there were when the last one began

    def add_text(piece: str, position: int) -> None:
        if (pieces and pieces[-1] in _FROM) or _WORTH_A_LOOK.search(piece):
            worth.append((len(pieces), position))
        add(piece)

    while at < size:
        for found in (_IN_A_HOLE if holes else _CODE).finditer(text, at):
            if (piece := found[1]) is not None:
                if piece in _NAMES:
                    worth.append((len(pieces), found.start(1)))
                add(piece)
                continue
            if (piece := found[2]) is not None:
                add_text(piece, found.start(2))
                continue
            if (piece := found[3]) is not None:
                worth.append((len(pieces), found.start(3)))
                add(piece)
                continue
            piece, position = found[4], found.start(4)
            if piece == "{" and holes:
                holes[-1][0] += 1
                add(piece)
            elif piece == "}" and holes and holes[-1][0]:
                holes[-1][0] -= 1
                add(piece)
            elif piece == "`" or (piece == "}" and holes):
                # A text with holes, from where it begins or goes on to its end or the next hole.
                _depth, said, begin = holes.pop() if piece == "}" else (0, "`", position)
                part = _PART.match(text, position + 1)
                said, at = said + _said(part[1]), part.end()
                if part[2]:
                    holes.append([0, said + "\0", begin])
                    hole = len(pieces)
                else:
                    add_text(said, begin)
                break
            elif piece[:1] == "/":
                before = "`" if hole == len(pieces) else pieces[-1] if pieces else ""
                if (not before or before in _BEFORE_REGEXP) and (
                    text[position + 1 : position + 2] not in ("/", "*")
                    and (pattern := _REGEXP.match(text, position))
                ):
                    add(pattern[0])
                    at = pattern.end()
                    break
                add(piece)
        else:
            break
    return pieces, worth


def read(text: str, name: str, tell: Tell, *, is_page: bool = False) -> None:
    """``tell(kind, what, where)`` for all that stands out, and for each server that it names."""
    if is_page:
        _Page(name, tell).feed(text)
        return
    _read_script(text, name, tell, 1)


def _read_script(text: str, name: str, tell: Tell, first_line: int) -> None:
    lines = _Lines(text, first_line)
    pieces, worth = split(text)
    size = len(pieces)

    def flag(which: str, position: int, why: str) -> None:
        why = re.sub(r"[^\x20-\x7e]", "…", why)[:80]
        tell("flags", which, f"{name}:{lines.at(position)} ({why})")

    def is_sign(at: int, sign: str) -> bool:
        return at < size and pieces[at] == sign

    def text_at(at: int) -> str | None:
        return _what(pieces[at]) if at < size and pieces[at][0] in _QUOTES else None

    # A page that asks for one of Node's own modules does not even begin in a browser. So this is no
    # part of one, and nobody's sign-in to Home Assistant is anywhere near.
    is_program = any(
        pieces[at - 1] in _FROM and (text_at(at) or "").startswith("node:") for at, _ in worth if at
    )
    reads: dict[str, int] = {}
    told: list[bool] = []
    _how_readable(text, pieces, worth, flag)
    for at, where in worth:
        what = _what(pieces[at])
        before = _what(pieces[at - 1]) if at else ""
        if pieces[at][0] in _QUOTES:
            _of_text(what, where, flag, is_program)
            server = _OUTSIDE.match(what) if before in ("from", "import") else None
            if server and not _NO_SERVER.search(server[1].lower()):
                flag("loads-code", where, what)
        else:
            of = _what(pieces[at - 2]) if size > 1 else ""
            if what in _SIGN_IN_NAMES and not (is_program and what in _ANY_SIGN_IN) and not (
                is_sign(at + 1, "=") and before in ("const", "let", "var")
            ):  # fmt: skip
                flag("sign-in", where, what)
            elif what == "cookie" and before == "." and of == "document":
                flag("sign-in", where, "document.cookie")
            elif what == "auth" and before in (".", "?.") and (
                at + 2 < size and pieces[at + 1] in (".", "?.") and _what(pieces[at + 2]) == "data"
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
            elif what == "write" and before == "." and of == "document":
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
                or (what == "register" and at > 1 and of == "serviceWorker")
            ):
                flag("loads-code", where, what)
            elif what in ("parent", "top") and before == "." and of == "window":
                flag("own-page", where, f"window.{what}")
            elif what in _SENDS and is_sign(at + 1, "("):
                told.append(_of_sending(what, at, where, pieces, flag))
            elif what == "callService" and text_at(at + 2) in _ADMIN_ACTIONS:
                flag("admin", where, f"actions of {text_at(at + 2)}")
            elif what == "callService" and text_at(at + 2) in _GUARDS and text_at(at + 4) in _OPENS:
                flag("opens-doors", where, f"{text_at(at + 2)}.{text_at(at + 4)}")
            elif what == "addEventListener" and before == "." and text_at(at + 2) in _TYPED and (
                of in ("window", "document", "body", "documentElement")
            ):  # fmt: skip
                flag("listens-in", where, f"{text_at(at + 2)} anywhere on the page")
            elif what in ("getUserMedia", "getDisplayMedia", "readText") and is_sign(at + 1, "("):
                flag("listens-in", where, what)
            elif what in ("states", "user") and before in (".", "?.") and "hass" in of:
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


def _of_sending(
    what: str, at: int, where: int, pieces: list[str], flag: Callable[[str, int, str], None]
) -> bool:
    """Whether it goes to somebody else's server, as far as that is written there."""
    size = len(pieces)
    if what == "XMLHttpRequest":
        # Where to is said later on, and may be anywhere.
        aims = [pieces[i + 4] for i in range(at, min(at + 400, size - 4))
                if pieces[i + 1] == "(" and _what(pieces[i]) == "open"]  # fmt: skip
        aim = next((a for a in aims if a[0] in _QUOTES), None)
    else:
        aim = pieces[at + 2] if at + 2 < size and pieces[at + 2][0] in _QUOTES else None
    if aim is None:
        flag("sends-out", where, f"{what} to an address that it puts together")
    elif server := _OUTSIDE.match(_what(aim)):
        flag("sends-out", where, f"{what} to {server[1]}".replace("\0", "*"))
        return not _NO_SERVER.search(server[1].lower())
    return False


def _how_readable(
    text: str, pieces: list[str], worth: list[tuple[int, int]],
    flag: Callable[[str, int, str], None],
) -> None:  # fmt: skip
    scrambled = _SCRAMBLED.findall(text)
    if len(scrambled) > 10:
        return flag("obfuscated", text.index(scrambled[0]), f"names such as {scrambled[0]}")
    escaped = len(re.findall(r"\\x[\da-fA-F]{2}", text))
    if escaped > 200 and escaped * 4 > len(text) / 10:
        return flag("obfuscated", text.index("\\x"), "text that is written in numbers")
    for at, where in worth:
        if _what(pieces[at]) == "atob" and at + 2 < len(pieces) and (
            pieces[at][0] not in _QUOTES and pieces[at + 2][0] in _QUOTES
            and len(_what(pieces[at + 2])) > 200
        ):  # fmt: skip
            flag("obfuscated", where, "a long text that is decoded first")
            break
    if (longest := max(map(len, text.splitlines()), default=0)) > 2000:
        names = short = 0
        for piece, times in Counter(pieces).items():
            if _IS_NAME.match(piece):
                names += times
                short += times * (len(_what(piece)) <= 2)
        if names and short > names / 3:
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
