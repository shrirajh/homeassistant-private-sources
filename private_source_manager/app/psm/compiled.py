"""Code that was compiled: what can be told of it without running it.

Nobody can read what is in there, but some of it is written down for the system: which libraries it
needs, and what it calls of the system and of Python. A library for pictures that starts programs is
worth a question. And there is text in it, such as addresses. All of that can be hidden from this by
somebody who wants to, so it is a reason to look, and none to be at ease.

Of the source it was made of, if that is there, there is no telling whether it is the same. That is
read as well, for what it is worth.

A part of ``scan.py``, and runs where that does: it imports nothing of ours."""

from __future__ import annotations

import contextlib
import re
import struct
import zipfile
from pathlib import Path
from typing import Any, Final

FLAGS: Final[dict[str, str]] = {
    "hidden-code": "Comes with compiled Python that would run in place of the text next to it, "
    "which is what everybody reads",
    "packed-code": "Comes with code in an archive, which is not read here. Python can run it there",
    "native-no-source": "Comes with compiled code, and nothing that it was made of",
    "native-reaches": "Its compiled code starts programs, opens connections or runs more code",
}
#: Which each of these begins with.
_BEGINS: Final = {
    b"\x7fELF": "for Linux", b"\0asm": "WebAssembly", b"MZ": "for Windows",
    b"\xcf\xfa\xed\xfe": "for macOS", b"\xce\xfa\xed\xfe": "for macOS",
    b"\xca\xfe\xba\xbe": "for macOS or Java", b"!<arch>\n": "a library of parts",
}  # fmt: skip
_CALLED: Final = {".so": "for Linux", ".pyd": "for Windows", ".dll": "for Windows",
                  ".exe": "for Windows", ".dylib": "for macOS", ".wasm": "WebAssembly",
                  ".node": "for Node.js", ".o": "a part", ".a": "a library of parts",
                  ".jar": "Java"}  # fmt: skip
PYTHON: Final = (".pyc", ".pyo")
PACKED: Final = b"PK\3\4"
#: What such code is written in.
SOURCES: Final = (".c", ".cc", ".cpp", ".cxx", ".h", ".hh", ".hpp", ".hxx", ".inc", ".rs", ".go",
                  ".pyx", ".pxd", ".pxi", ".zig", ".nim", ".asm", ".s", ".S", ".f", ".f90", ".cu",
                  ".m", ".mm", ".swift", ".wat")  # fmt: skip
#: How the text begins that is kept of one, in place of what cannot be read.
READ_OFF: Final = "What PSM has read off this compiled file. Nothing of it was run."

_ACTS: Final[dict[str, frozenset[str]]] = {
    "starts programs": frozenset(
        {"system", "popen", "execl", "execle", "execlp", "execv", "execve", "execvp", "execvpe",
         "execveat", "fexecve", "posix_spawn", "posix_spawnp", "PyOS_System"}
    ),
    "opens connections": frozenset(
        {"connect", "sendto", "sendmsg", "getaddrinfo", "gethostbyname", "gethostbyname_r"}
    ),
    "loads more code": frozenset({"dlopen", "dlmopen", "memfd_create"}),
    "runs Python that is inside it": frozenset(
        {"PyRun_AnyFile", "PyRun_SimpleString", "PyRun_SimpleStringFlags", "PyRun_String",
         "PyRun_StringFlags", "Py_CompileString", "Py_CompileStringExFlags",
         "Py_CompileStringObject", "PyMarshal_ReadObjectFromString"}
    ),
    "looks into other programs": frozenset({"ptrace", "process_vm_readv", "process_vm_writev"}),
}  # fmt: skip
#: The same in what it is written in.
_WRITTEN: Final[tuple[tuple[str, re.Pattern[str]], ...]] = (
    ("starts programs", re.compile(
        r"\b(?:system|popen|exec[lv]p?e?|posix_spawnp?|PyOS_System)\s*\(|\bCommand::new\s*\(|"
        r"\bexec\.Command\s*\(")),
    ("opens connections", re.compile(
        r"\b(?:connect|sendto|getaddrinfo|gethostbyname)\s*\(|"
        r"\b(?:TcpStream|UdpSocket|TcpListener)::|\bnet\.Dial|\breqwest::|\bureq::")),
    ("loads more code", re.compile(
        r"\b(?:dlopen|memfd_create|LoadLibrary\w*)\s*\(|\bPROT_EXEC\b|\bLibrary::new\s*\(")),
    ("runs Python that is inside it", re.compile(
        r"\b(?:PyRun_\w+|Py_CompileString\w*|PyMarshal_Read\w+)\s*\(|\bpy_run!|\.run(?:_bound)?\(\s*c?\""
        )),
    ("looks into other programs", re.compile(r"\b(?:ptrace|process_vm_\w+)\s*\(")),
    ("machine code in the text", re.compile(
        r"\binclude_bytes!|(?:\\x[0-9a-fA-F]{2}){24,}|"
        r"(?:0x[0-9a-fA-F]{2}\s*,\s*){64,}")),
)  # fmt: skip
_TEXT = re.compile(rb"[\x20-\x7e]{6,400}")
#: Of all the text in there, what somebody might want to see.
_TELLS = re.compile(
    r"(?:https?|wss?|mqtts?|ftp)://[^\s\"'<>]{4,}|/(?:bin|dev|etc|proc|sys|run|config|ssl|tmp)/\w"
    r"|supervisor|hassio|secrets\.yaml|\.storage|LD_PRELOAD|/bin/sh|\bcurl\b|\bwget\b|base64 -d"
    r"|(?:^|[^\w])(?:exec|eval)\(|import (?:os|socket|subprocess|ctypes)\b|BEGIN [A-Z ]*PRIVATE KEY"
    r"|\b\d{1,3}(?:\.\d{1,3}){3}\b",
    re.IGNORECASE,
)
_MOST: Final = 150  # lines of each
_LARGEST: Final = 128 << 20


def kind(name: str, begins: bytes) -> str | None:
    """What it was made for. None if it is no such thing. Its name says little, for it can be called
    anything, and what it begins with says it."""
    for sign, what in _BEGINS.items():
        if begins.startswith(sign):
            return what
    ending = name[name.rfind(".") :] if "." in name else ""
    if ending in PYTHON:
        return "Python without its text"
    return _CALLED.get(ending)


def read(path: Path, what: str) -> tuple[list[str], str]:
    """What stands out in what it calls, and all that is worth telling, as a text."""
    data = path.read_bytes()[:_LARGEST]
    needs, calls = _names(data) if data.startswith(b"\x7fELF") else ([], [])
    acts = {act: sorted(names & set(calls)) for act, names in _ACTS.items()}
    acts = {act: names for act, names in acts.items() if names}
    texts = dict.fromkeys(
        found for one in _TEXT.finditer(data) if _TELLS.search(found := one[0].decode("ascii"))
    )
    lines = [READ_OFF, "", f"It was made {what}." if what.startswith("for ") else f"It is {what}."]
    if needs:
        lines += ["", f"It needs these libraries: {', '.join(needs)}"]
    for act, names in acts.items():
        lines += ["", f"It {act}, or could: it calls {', '.join(names)}"]
    if calls:
        lines += ["", "All that it calls:", *_wrapped(calls[: _MOST * 8])]
    if texts:
        lines += ["", "Of the text in it:", *[f"  {t[:200]}" for t in list(texts)[:_MOST]]]
    if not calls and not texts:
        lines += ["", "It does not say what it calls, and there is no text in it that says more."]
    return list(acts), "\n".join(lines) + "\n"


def _wrapped(names: list[str]) -> list[str]:
    lines = ["  "]
    for name in names:
        if len(lines[-1]) + len(name) > 96:
            lines.append("  ")
        lines[-1] += f"{name} "
    return [line.rstrip() for line in lines]


def _names(data: bytes) -> tuple[list[str], list[str]]:
    """Of a file for Linux: the libraries that it needs, and what it takes from others."""
    try:
        return _look_into(data)
    except (struct.error, IndexError, ValueError, OverflowError):
        return [], []


def _look_into(data: bytes) -> tuple[list[str], list[str]]:
    wide, order = data[4] == 2, "<" if data[5] == 1 else ">"
    at = struct.unpack_from(f"{order}Q" if wide else f"{order}I", data, 40 if wide else 32)[0]
    size, count = struct.unpack_from(f"{order}HH", data, 58 if wide else 46)
    sections = []
    for number in range(min(count, 4096)):
        here = at + number * size
        if wide:
            _, sort, _, _, start, length, link, _, _, each = struct.unpack_from(
                f"{order}IIQQQQIIQQ", data, here
            )
        else:
            _, sort, _, _, start, length, link, _, _, each = struct.unpack_from(
                f"{order}10I", data, here
            )
        sections.append((sort, start, length, link, each))

    def name(table: int, offset: int) -> str:
        begin = sections[table][1] + offset
        return data[begin : data.index(b"\0", begin)].decode("utf-8", "replace")[:200]

    needs, calls = [], []
    for sort, start, length, link, each in sections:
        if sort == 6:  # what the loader is to do
            step = "QQ" if wide else "II"
            for tag, value in struct.iter_unpack(
                order + step, data[start : start + length - length % (16 if wide else 8)]
            ):
                if tag == 1:
                    needs.append(name(link, value))
        elif sort == 11 and each:  # names that others look for or have
            for here in range(start, start + min(length, each * 100_000), each):
                offset = struct.unpack_from(f"{order}I", data, here)[0]
                section = struct.unpack_from(f"{order}H", data, here + (6 if wide else 14))[0]
                if section == 0 and offset:
                    calls.append(name(link, offset))
    return needs, sorted(set(calls))


def look(path: Path, name: str, tell: Any, facts: dict[str, str]) -> bool:
    """One file, whatever it is called. Answers whether it is compiled."""
    if "__pycache__" in name.split("/") and name.endswith(PYTHON):
        tell("flags", "hidden-code", name)
        return True
    with path.open("rb") as file:
        begins = file.read(8)
    if begins.startswith(PACKED):
        with contextlib.suppress(zipfile.BadZipFile, OSError, ValueError):
            with zipfile.ZipFile(path) as archive:
                inside = [n for n in archive.namelist() if n.endswith((".py", ".so", *PYTHON))]
            if inside:
                tell(
                    "flags", "packed-code", f"{name} (has {len(inside)} in it, as {inside[0][:80]})"
                )
        return False
    what = kind(name, begins)
    if what is None:
        return False
    if name.endswith(PYTHON):
        acts, text = [], f"{READ_OFF}\n\nIt is Python without the text that it was made of.\n"
    else:
        acts, text = read(path, what)
    tell("flags", "native-code", f"{name} (compiled, {what})")
    if acts:
        tell("flags", "native-reaches", f"{name} ({', '.join(acts)})")
    facts[name] = text
    return True


def read_source(text: str, name: str, tell: Any) -> None:
    """What such code is made of. No more than a look at the words."""
    for number, line in enumerate(text.splitlines(), 1):
        for act, sign in _WRITTEN:
            if sign.search(line) and not line.lstrip().startswith(("//", "*", "/*", "#include")):
                tell("flags", "native-reaches", f"{name}:{number} ({act})")
