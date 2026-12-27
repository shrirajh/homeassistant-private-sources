"""What is different in a new Home Assistant, or in a new version of its operating system. Found by
comparing the code of both, with nothing left out because somebody finds it unimportant.

    python compare.py core BEFORE NOW [INTEGRATION...]
    python compare.py system BEFORE NOW BUILD_BEFORE BUILD_NOW [DEVICE]

Each is a folder with the source in it, and none of that is run. What is found is written to the
output as JSON: ``functions`` that isolated extensions can reach, ``files`` with the rest of what
has changed, each with its difference and with new risks in it, and lists of what is no code. This
is a program of its own, for it takes some hundred megabytes and a minute or several.

``core`` compares the two with each other, whatever the reviewed list says about them. What is on
that list says which functions extensions can reach, and which of these somebody has been through
already. ``tools/review.py`` keeps the list with what is in here."""

from __future__ import annotations

import ast
import contextlib
import difflib
import filecmp
import hashlib
import json
import os
import re
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any, Final

_APP: Final = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(_APP / "psm/companion/psm_reloader"), str(_APP)]

from isolation import reviewed, trace  # noqa: E402

from psm import scan, suspicions  # noqa: E402
from psm.sources import Place  # noqa: E402

#: Kinds of risk that are worth a line. The others are counted.
TELLING = ("files", "commands", "connections", "credentials", "orders", "given")
KINDS = ("functions", "members", "actions")
#: What is made of one of these goes to an extension as a copy, or like any dict of Python's.
_COPIES = frozenset(
    {"Enum", "StrEnum", "IntEnum", "IntFlag", "Flag", "ReprEnum", "TypedDict", "NamedTuple",
     "Exception", "HomeAssistantError", "dict", "OrderedDict", "EntityDescription", "Template",
     "BrowseMedia", "SearchMedia", "DeviceInfo"}
)  # fmt: skip


def version_of(root: Path) -> str:
    text = (root / "homeassistant/const.py").read_text("utf-8")
    names = ("MAJOR_VERSION", "MINOR_VERSION", "PATCH_VERSION")
    return ".".join(re.search(rf'^{n}(?::[^=]*)? = "?([^"\n]+)', text, re.M)[1] for n in names)


def item_of(kind: str, where: str, name: str) -> str:
    if kind == "actions":
        return f"action:{where}.{name}"
    if kind == "members":
        module, _, cls = where.rpartition(".")
        return f"{module}:{cls}.{name}"
    return f"{where}:{name}"


def on_the_list(whole: dict[str, Any], kind: str, where: str) -> set[str]:
    if kind == "functions":
        return {n for part in ("functions", "here", "by_name") for n in whole[part].get(where, ())}
    return set(whole[kind].get(where, ()))


def handed_out(source: trace.Source, whole: dict[str, Any]) -> dict[str, str]:
    """Classes of Home Assistant that an extension is given one of, as far as the code says so, and
    where: by a function that is on the list, by one that calls it back, or to a method of its own.
    Whoever may ask for a picture has to be able to look at it."""
    moved, _gone = reviewed.places(source, whole)
    found: dict[str, str] = {}

    def note(meant: trace.Meaning | None, by: str) -> None:
        if meant and meant[0] == "object":
            found.setdefault(f"{meant[1]}.{meant[2]}", by)
        elif meant and meant[0] == "plain":
            for one in meant[1:]:
                note(one if isinstance(one, tuple) else None, by)

    def look(ref: str, called: bool) -> None:
        """At what it returns and what it calls back with, or if it is for Home Assistant to call,
        at what it is given."""
        module, _, name = ref.partition(":")
        node = source.node(module, name)
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return
        reader = trace.Reader(source, module, name.rpartition(".")[0])
        if node.returns is not None and not called:
            note(reader.of_annotation(node.returns), ref)
        for one in (*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs):
            if one.annotation is not None:
                if called:
                    note(reader.of_annotation(one.annotation), ref)
                for where, inside in source.calls_with(module, one.annotation):
                    note(trace.Reader(source, where, "").of_annotation(inside), ref)

    for where, names in whole["functions"].items():
        for name in names:
            look(reviewed.placed(f"{where}:{name}", moved), called=False)
    for where, names in whole["members"].items():
        module, _, cls = where.rpartition(".")
        module, _, cls = reviewed.placed(f"{module}:{cls}", moved).partition(":")
        for name in names:
            meant = source.member(module, cls, name)
            if meant and meant[0] in ("method", "property"):
                look(f"{meant[1]}:{meant[2]}", called=False)
            note(meant, f"{module}:{cls}.{name}")
    for where in (*whole["entities"], *whole["provided"]):
        module, _, cls = where.rpartition(".")
        module, _, cls = reviewed.placed(f"{module}:{cls}", moved).partition(":")
        for name, code in source.members_of(module, cls).items():
            if code and name != "__init__":
                look(f"{module}:{cls}.{name}", called=True)
    return {c: by for c, by in found.items() if not _is_copied(source, c)}


def _is_copied(source: trace.Source, where: str) -> bool:
    module, _, name = where.rpartition(".")
    for place, cls in source.lineage(module, name):
        node = source.node(place, cls)
        bases = {ast.unparse(getattr(b, "value", b) if isinstance(b, ast.Subscript) else b)
                 .rpartition(".")[2] for b in node.bases}  # fmt: skip
        if cls in _COPIES or bases & _COPIES or any(
            "dataclass" in (how := ast.unparse(d)) and "frozen=True" in how
            for d in node.decorator_list
        ):  # fmt: skip
            return True
    return False


def there_is(source: trace.Source, whole: dict[str, Any]) -> dict[str, dict[str, list[str]]]:
    found = reviewed.there_is(source, whole)
    for where in handed_out(source, whole):
        module, _, cls = where.rpartition(".")
        if where not in found["members"] and (has := source.members_of(module, cls)):
            found["members"][where] = list(has)
    return found


def added(source: trace.Source, whole: dict[str, Any], refused: dict[str, Any]) -> list[str]:
    """What nobody has looked at. Something that has only moved is not new."""
    moved, _gone = reviewed.places(source, whole)
    was = {now: before for before, now in moved.items()}
    before_that: dict[str, set[str]] = {}
    for kind in ("functions",):  # refused ones move as well, and are known by their integration
        for where, names in refused[kind].items():
            before_that.setdefault(".".join(where.split(".")[:3]), set()).update(names)
    found = []
    for kind, some in there_is(source, whole).items():
        for where, names in some.items():
            looked_at = on_the_list(whole, kind, where) | set(refused[kind].get(where, ()))
            if kind == "members":
                module, _, cls = where.rpartition(".")
                old = was.get(f"{module}:{cls}", "").replace(":", ".")
                looked_at |= on_the_list(whole, kind, old) | set(refused[kind].get(old, ()))
            elif kind == "functions":
                looked_at |= {n for n in names if f"{where}:{n}" in was}
                looked_at |= before_that.get(".".join(where.split(".")[:3]), set())
            found += [item_of(kind, where, n) for n in names if n not in looked_at]
    return found


def risks_of(source: trace.Source, item: str, whole: dict[str, Any], moved: dict[str, str]) -> Any:
    refs = [reviewed.placed(r, moved) for r in reviewed.behind(source, item, {})]
    return source.follow(refs, reviewed.ends(whole, moved) - set(refs))


class Change:
    """Behind which items one function has changed, and how."""

    def __init__(self, old: str | None, new: str | None) -> None:
        self.old, self.new, self.items = old, new, []


def text_of(source: trace.Source, ref: str | None) -> list[str]:
    if ref is None:
        return []
    module, _, name = ref.partition(":")
    node = source.node(module, name)
    text = source.module(module).path.read_text("utf-8")
    return (ast.get_source_segment(text, node, padded=True) or "").splitlines()


def changes(
    before: trace.Source, after: trace.Source, whole: dict[str, Any], which: list[str]
) -> tuple[dict[str, Change], dict[str, list[str]], list[str]]:
    """The functions that the changes are in, the risks that came with them by item, and the items
    where only the way through the code is another one."""
    there = [reviewed.places(s, whole)[0] for s in (before, after)]
    ends = [reviewed.ends(whole, m) for m in there]
    causes: dict[str, Change] = {}
    fresh: dict[str, list[str]] = {}
    unclear: list[str] = []
    actions: list[dict] = [{}, {}]
    for item in which:
        found = []
        for source, moved, known, act in zip((before, after), there, ends, actions, strict=True):
            refs = [reviewed.placed(r, moved) for r in reviewed.behind(source, item, act)]
            found.append(source.follow(refs, known - set(refs)))
        old, new = ({r: one.own for r, one in f.functions.items()} for f in found)
        now = {r: r for r in old.keys() & new.keys()}
        named: dict[str, list[str]] = {}
        for ref in new.keys() - now.keys():
            named.setdefault(ref.partition(":")[2], []).append(ref)
        for ref in old.keys() - now.keys():  # it may have been moved to another file
            if len(one := named.get(ref.partition(":")[2], [])) == 1:
                now[ref] = one[0]
        both = [r for r in now if old[r] != new[now[r]]]
        for ref in both:
            causes.setdefault(now[ref], Change(ref, now[ref])).items.append(item)
        if not both:
            unclear.append(item)
        for kind in TELLING:
            was = {r.partition(" in ")[0] for r in found[0].risks.get(kind, ())}
            more = [r for r in found[1].risks.get(kind, ()) if r.partition(" in ")[0] not in was]
            fresh.setdefault(item, []).extend(f"{kind}: {r}" for r in more)
    return causes, {i: r for i, r in fresh.items() if r}, unclear


def _where_they_come_from(
    causes: dict[str, Change], fresh: dict[str, list[str]]
) -> dict[str, list[str]]:
    """New risks, each with the changed function through which it is reached now. Many ways lead
    through the same one."""
    behind: dict[str, dict[str, str]] = {}
    for ref, cause in causes.items():
        for item in cause.items:
            behind.setdefault(item, {})[trace.short(ref)] = ref
    found: dict[str, list[str]] = {}
    for item, risks in fresh.items():
        mine = behind.get(item, {})
        for risk in risks:
            what, *way = risk.split(" < ")
            through = [mine[f] for f in (what.rpartition(" in ")[2], *way) if f in mine]
            for ref in through[:1] or mine.values():
                found.setdefault(ref, []).append(what)
    return {ref: _shorter(risks) for ref, risks in found.items()}


def _shorter(risks: Iterable[str]) -> list[str]:
    """Without ``open.write`` if there is ``open``, in the same function."""
    parts = {r: r.rpartition(" in ") for r in risks}
    whats: dict[str, set[str]] = {}
    for what, _, where in parts.values():
        whats.setdefault(where, set()).add(what)
    return [
        risk for risk, (what, _, where) in parts.items()
        if not any(what.startswith(f"{other}.") for other in whats[where])
    ]  # fmt: skip


# --- functions that extensions can reach ----------------------------------------------------------


def _functions(
    old: trace.Source, new: trace.Source, whole: dict[str, Any], changed: list[str],
    fresh: Iterable[str], moved: dict[str, str],
) -> tuple[list[dict[str, Any]], dict[str, list[str]]]:  # fmt: skip
    """Those that the changes behind some items of the list are in, and those behind new items."""
    causes, risky, other_way = changes(old, new, whole, changed)
    risks, found = _where_they_come_from(causes, risky), []
    for ref, cause in causes.items():
        was, now = text_of(old, cause.old), text_of(new, cause.new)
        diff = list(difflib.unified_diff(was, now, "before", "now", lineterm="", n=3))
        found.append(_entry(new, ref, "changed", cause.items, risks.get(ref, ()), diff))
    by_ref = {one["name"]: one for one in found}
    actions: dict[str, dict[str, list[str]]] = {}
    unplaced = []
    for item in fresh:
        about = risks_of(new, item, whole, moved)
        its = _shorter(f"{k}: {r.partition(' < ')[0]}" for k, all_ in about.risks.items()
                       if k in TELLING for r in all_)  # fmt: skip
        refs = [r for r in reviewed.behind(new, item, actions) if _node(new, r) is not None]
        if not refs:
            unplaced.append(item)
        for ref in refs:
            if (there := by_ref.get(ref)) is None:
                by_ref[ref] = _entry(new, ref, "new", [item], its, [])
            else:
                there["items"].append(item)
                if there["kind"] == "new":
                    there["risks"] = _shorter([*there["risks"], *its])
    rest = {"Changed only in what they lead to": other_way,
            "New, with code that could not be found": unplaced}  # fmt: skip
    return list(by_ref.values()), rest


def _entry(
    source: trace.Source, ref: str, kind: str, items: Iterable[str], risks: Iterable[str],
    diff: list[str],
) -> dict[str, Any]:  # fmt: skip
    node = _node(source, ref)
    path = source.module(ref.partition(":")[0]).path
    first = min([node.lineno, *(d.lineno for d in getattr(node, "decorator_list", ()))])
    # The difference counts from the line of the ``def``: decorators are not in it.
    return {
        "name": ref, "kind": kind, "file": path.relative_to(source.root).as_posix(),
        "first": first, "last": node.end_lineno, "items": list(items), "risks": list(risks),
        "diff": diff, "starts": node.lineno,
        "print": _print((_text(path) or "").split("\n")[first - 1 : node.end_lineno]),
    }  # fmt: skip


def _print(lines: list[str]) -> str:
    """The same for as long as nothing in it changes."""
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()[:16]


def _node(source: trace.Source, ref: str) -> Any:
    module, _, name = ref.partition(":")
    return source.node(module, name)


def by_list(
    root: Path, before: Path, refused: dict[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, list[str]]]:
    """What nobody has been through yet, going by the list."""
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    old, new = trace.Source(before), trace.Source(root)
    got = reviewed.look(new, whole)
    known = dict(reviewed.items(whole))
    changed = [i for i, p in got["prints"].items() if p and p not in known[i]]
    found, rest = _functions(old, new, whole, changed, added(new, whole, refused), got["moved"])
    rest |= {"Not to be found any more": got["gone"],
             "Moved": [f"{a} is now {b}" for a, b in got["moved"].items()]}  # fmt: skip
    return found, {k: v for k, v in rest.items() if v}


# --- everything else ------------------------------------------------------------------------------

#: Lines of a difference in one entry, and of a file that is new.
_LONG: Final = 160
_LONG_NEW: Final = 400
_LARGEST: Final = 2 << 20  # bytes


def _text(path: Path) -> str | None:
    try:
        if not path.is_file() or path.stat().st_size > _LARGEST:
            return None
        return re.sub(r"\r\n?", "\n", path.read_text("utf-8"))
    except (OSError, UnicodeDecodeError):
        return None


def _hunks(was: list[str], now: list[str]) -> Iterator[tuple[int, int, int, int, list[str]]]:
    """The places that differ: lines in the new one with what is around them, then only those that
    are other ones, and the difference as it is usually written."""
    for some in difflib.SequenceMatcher(None, was, now).get_grouped_opcodes(3):
        a, b, c, d = some[0][1], some[-1][2], some[0][3], some[-1][4]
        lines = [f"@@ -{a + 1},{b - a} +{c + 1},{d - c} @@"]
        for tag, i, j, k, m in some:
            if tag == "equal":
                lines += [f" {line}" for line in was[i:j]]
            else:
                lines += [f"-{line}" for line in was[i:j]] + [f"+{line}" for line in now[k:m]]
        other = [o for o in some if o[0] != "equal"]
        yield c + 1, max(d, c + 1), other[0][3] + 1, max(other[-1][4], other[0][3] + 1), lines


def files(
    before: Path, root: Path, names: Iterable[str], risks: Any,
    elsewhere: dict[str, list[tuple[int, int]]],
) -> tuple[list[dict[str, Any]], dict[str, list[str]]]:  # fmt: skip
    """The changes in these files, in parts that can be read. ``elsewhere`` are lines that are in
    another entry already. ``risks`` says what is new in one, each with its line."""
    found: list[dict[str, Any]] = []
    gone, words, unread = [], [], []
    for name in names:
        was, now = _text(before / name), _text(root / name)
        if now is None or (was is None and (before / name).is_file()):
            if not (root / name).is_file():
                gone.append(name)
            elif not _same_bytes(before / name, root / name):
                unread.append(name)
            continue
        if was == now:
            continue
        if was is not None and name.endswith(".py") and _same_code(was, now):
            words.append(name)
            continue
        new = now.split("\n")
        parts: list[dict[str, Any]] = []
        if was is None:
            for first in range(1, len(new) + 1, _LONG_NEW):
                last = min(first + _LONG_NEW - 1, len(new))
                parts.append(_part_of(name, "new file", first, last, []))
        else:
            for first, last, begins, ends, lines in _hunks(was.split("\n"), new):
                if any(a <= begins and ends <= b for a, b in elsewhere.get(name, ())):
                    continue
                if parts and len(parts[-1]["diff"]) + len(lines) <= _LONG:
                    parts[-1]["last"] = last
                    parts[-1]["diff"] += lines
                else:
                    parts.append(_part_of(name, "changed", first, last, lines))
        for line, risk in risks(name, was, now) if parts else ():
            nearest = min(parts, key=lambda p: max(p["first"] - line, line - p["last"], 0))
            nearest["risks"].append(risk)
        for part in parts:
            part["print"] = _print(new[part["first"] - 1 : part["last"]])
        for number, part in enumerate(parts[1:], 2):
            part["name"] = f"{name} ({number})"
        found += parts
    rest = {
        "Files that are gone": gone,
        "Only comments, descriptions or types are different": words,
        "Files that could not be read": unread,
    }
    return found, {k: v for k, v in rest.items() if v}


def _same_bytes(one: Path, other: Path) -> bool:
    return other.is_file() and one.is_file() and filecmp.cmp(one, other, shallow=False)


def _part_of(name: str, kind: str, first: int, last: int, diff: list[str]) -> dict[str, Any]:
    return {"name": name, "kind": kind, "file": name, "first": first, "last": last, "items": [],
            "risks": [], "diff": list(diff), "starts": 1}  # fmt: skip


def _same_code(was: str, now: str) -> bool:
    try:
        return len({trace.own_fingerprint(ast.parse(text)) for text in (was, now)}) == 1
    except (SyntaxError, ValueError, RecursionError):
        return False


def _risks_of_code(name: str, was: str | None, now: str) -> list[tuple[int, str]]:
    """What stands out in a file and did not before. The same as for extensions, as far as it is
    about more than their permissions."""
    if not name.endswith(".py"):
        return []
    parts = name.split("/")
    about = {"domain": parts[2]} if parts[:2] == ["homeassistant", "components"] else {}
    both = []
    for text in (was, now):
        findings = scan.Findings()
        if text is not None:
            scan.read_code(text.encode(), name, findings, about)
            suspicions.read_text(text, name, findings.add)
        said = {}
        for kind, words in (("flags", "{}"), ("hosts", "Talks to {}"), ("programs", "Starts {}")):
            for what, places in findings.found.get(kind, {}).items():
                for place in map(Place.of, places):
                    why = f" ({place.why})" if kind == "flags" and place.why else ""
                    risk = words.format(suspicions.FLAGS.get(what, what)) + why
                    said.setdefault(risk, place.line or 1)
        both.append(said)
    return [(line, risk) for risk, line in both[1].items() if risk not in both[0]]


# --- Home Assistant itself ------------------------------------------------------------------------


def between(before: Path, root: Path, used: Iterable[str] = ()) -> dict[str, Any]:
    """Two versions of it. ``used`` are the integrations that somebody has, whose files count."""
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    old, new = trace.Source(before), trace.Source(root)
    had, has = reviewed.look(old, whole), reviewed.look(new, whole)
    changed = [i for i, p in has["prints"].items()
               if p and had["prints"].get(i) and p != had["prints"][i]]  # fmt: skip
    was = there_is(old, whole)
    known = {now for a, now in has["moved"].items() if had["moved"].get(a, a) != now}
    fresh = [
        item for kind, some in there_is(new, whole).items() for where, names in some.items()
        for name in names if name not in was[kind].get(where, ())
        and (item := item_of(kind, where, name)) not in known
    ]  # fmt: skip
    functions, rest = _functions(old, new, whole, changed, fresh, has["moved"])
    prints = dict(reviewed.items(whole))
    for one in functions:
        # Somebody has been through it as it is now, and it is on the list.
        one["listed"] = all(has["prints"].get(i) in prints.get(i, ()) for i in one["items"])
    rest["Not to be found any more"] = [i for i in has["gone"] if i not in had["gone"]]

    elsewhere: dict[str, list[tuple[int, int]]] = {}
    for one in functions:
        elsewhere.setdefault(one["file"], []).append((one["first"], one["last"]))
    used = sorted(set(used))
    more, others = files(before, root, _core_files(before, root, used), _risks_of_code, elsewhere)
    packages = _packages(before, root, used)
    rest = {**packages, **rest, **others}
    return {
        "before": version_of(before), "now": version_of(root), "functions": functions,
        "files": more, "rest": {k: v for k, v in rest.items() if v},
    }  # fmt: skip


def _core_files(before: Path, root: Path, used: list[str]) -> list[str]:
    """Its own, and those of integrations that somebody has. What was made out of others, such as
    the list of all integrations, is left out."""
    found = set()
    for folder in (before, root):
        base = folder / "homeassistant"
        for part in (base, *(base / "components" / name for name in used)):
            for path in part.rglob("*.py") if part.is_dir() else ():
                inside = path.relative_to(base).parts
                if part is not base or inside[0] not in ("components", "generated"):
                    found.add(path.relative_to(folder).as_posix())
    return sorted(found)


def _packages(before: Path, root: Path, used: list[str]) -> dict[str, list[str]]:
    """What it brings along of others, for itself and for these integrations."""
    was, now = _wanted(before, used), _wanted(root, used)
    return {
        "New packages": [f"{n} {now[n]}" for n in sorted(now.keys() - was.keys())],
        "Packages in another version": [
            f"{n}: {was[n]}, now {now[n]}" for n in sorted(was.keys() & now.keys())
            if was[n] != now[n]
        ],
        "Packages that are gone": [f"{n} {was[n]}" for n in sorted(was.keys() - now.keys())],
    }  # fmt: skip


def _wanted(root: Path, used: list[str]) -> dict[str, str]:
    base, lines = root / "homeassistant", []
    if (text := _text(base / "package_constraints.txt")) is not None:
        lines += text.split("\n")
    for name in used:
        with contextlib.suppress(OSError, ValueError):
            about = json.loads((base / "components" / name / "manifest.json").read_text("utf-8"))
            lines += about.get("requirements") or ()
    found = {}
    for line in lines:
        if made := re.match(r"\s*([\w.-]+)(?:\[[^\]]*\])?\s*==\s*([^\s;#]+)", line):
            found.setdefault(re.sub(r"[-_.]+", "-", made[1]).lower(), made[2])
    return found


# --- the operating system -------------------------------------------------------------------------

#: What it is made from. The rest is for the people who work on it, and never on a device.
_ON_IT: Final = "buildroot-external/"
#: Options of the kernel that keep programs apart from each other and from the system. PSM and the
#: Supervisor count on many of these.
_KEEPS_APART = re.compile(
    r"CONFIG_(?:SECURITY|DEFAULT_SECURITY|LSM|APPARMOR|SECCOMP|LANDLOCK|NAMESPACES|\w+_NS$|CGROUP|"
    r"BPF|NF_TABLES|NFT|IP_NF|IP6_NF|NETFILTER|VETH|INTEGRITY|MODULE_SIG|DM_VERITY|FORTIFY|HARDENED|"
    r"STACKPROTECTOR|STRICT_|RANDOMIZE_|KEYS$|AUDIT)"
)
_SET = re.compile(r"^(CONFIG_\w+|BR2_\w+)=(.*)$", re.M)
_VERSION = re.compile(r"^([A-Z0-9_]+?)_VERSION(_\w+)?[ \t]*[:?]?=[ \t]*(\S.*?)[ \t]*$", re.M)

#: And not its licence, which is in there as well.
_MADE_FROM = re.compile(r"\.(?:t[a-z]+z2?|tar(?:\.\w+)?|zip|patch|diff|bin|jar|crate|whl)$")


def _switched_on(text: str) -> set[str]:
    return {option for option, value in _SET.findall(text) if value in ("y", "m")}


def _risks_of_system(root: Path, mine: list[str]) -> Any:
    """An option that has only moved to another file of the same device is still there."""
    configs = [_text(root / n) or "" for n in mine if n.endswith((".config", "_defconfig"))]
    still = set().union(*map(_switched_on, configs))

    def risks(name: str, was: str | None, _now: str) -> list[tuple[int, str]]:
        gone = _switched_on(was or "") - still if name.endswith((".config", "_defconfig")) else ()
        return [(1, f"Switched off, or left to chance: {option}") for option in sorted(gone)
                if _KEEPS_APART.match(option)]  # fmt: skip

    return risks


def _is_for(root: Path, device: str) -> Any:
    """Says whether a file has to do with a device, going by what its configuration names. Those of
    one maker share some files, and what cannot be told apart counts."""
    config = f"buildroot-external/configs/{device.replace('-', '_')}_defconfig"
    if not device or (text := _text(root / config)) is None:
        return lambda name: True
    named = {f"buildroot-external/{n}" for n in re.findall(r"_HAOS_PATH\)/([^\s\"]+)", text)}
    makers = {
        "/".join(n.split("/")[:3]) for n in named if n.startswith("buildroot-external/board/")
    }
    mine = _chosen(text)
    others = _chosen(*((_text(p) or "") for p in root.rglob("*_defconfig"))) - mine

    def concerns(name: str) -> bool:
        match name.split("/")[1:]:
            case ["configs", *_]:
                return name == config
            case ["board", _, *_]:
                return "/".join(name.split("/")[:3]) in makers
            case ["kernel", *_]:
                return name in named
            case ["package" | "patches", program, *_]:
                # One that no device names is there because another program needs it.
                return program.upper().replace("-", "_") not in others
        return True

    return concerns


def _chosen(*configs: str) -> set[str]:
    """The programs that are switched on in these."""
    return {name for text in configs for name in re.findall(r"^BR2_PACKAGE_(\w+)=y", text, re.M)}


def system(
    before: Path, root: Path, build_before: Path, build: Path, device: str = ""
) -> dict[str, Any]:
    """Two versions of the operating system. Most of what is in it was made by others: of that, only
    the versions are here. The folders with ``build`` have what it is put together with. ``device``
    is what it calls the kind that it runs on. Of others there are only the names of the files."""
    names = {
        path.relative_to(folder).as_posix() for folder in (before, root)
        for path in folder.rglob("*") if path.is_file() and not path.is_symlink()
    }  # fmt: skip
    concerns = [_is_for(folder, device) for folder in (before, root)]
    mine = sorted(n for n in names if n.startswith(_ON_IT) and any(c(n) for c in concerns))
    others = sorted(n for n in names - set(mine) if not _same_bytes(before / n, root / n))
    found, rest = files(before, root, mine, _risks_of_system(root, mine), {})
    chosen = _chosen(*((_text(p) or "") for p in root.rglob("*_defconfig")))
    programs: dict[str, list[str]] = {"": [], "other": []}
    replaced = []
    for a, b in ((before, root), (build_before, build)):
        old, new = _programs(a), _programs(b)
        for name in sorted(old.keys() & new.keys()):
            (was, sums), (now, sums_now) = old[name], new[name]
            if was != now:
                key = "" if name.upper().replace("-", "_") in chosen else "other"
                programs[key].append(f"{name}: {was}, now {now}")
            replaced += [f"{name}: {file}" for file in sums.keys() & sums_now.keys()
                         if sums[file] != sums_now[file]]  # fmt: skip
    rest = {
        "The same file as before by its name, and another one by its checksum": sorted(replaced),
        "Linux": _kernels(before, root),
        "Programs in another version": programs[""],
        "In another version, and perhaps not in it": programs["other"],
        **rest,
        "Files that are only for other devices": [n for n in others if n.startswith(_ON_IT)],
        "Files that are only for building it": [n for n in others if not n.startswith(_ON_IT)],
    }
    return {
        "before": _release(before), "now": _release(root), "functions": [], "files": found,
        "rest": {k: v for k, v in rest.items() if v},
    }  # fmt: skip


def _release(root: Path) -> str:
    text = _text(root / "buildroot-external/meta") or ""
    said = dict(re.findall(r'^VERSION_(\w+)="?([^"\n]*)', text, re.M))
    return ".".join(filter(None, (said.get(p) for p in ("MAJOR", "MINOR", "SUFFIX"))))


def _kernels(before: Path, root: Path) -> list[str]:
    """By board, as its documentation has it."""
    was, now = (
        dict(re.findall(r"^\| ([^|]+?) \| (\d[^|]*?) \|$",
                        _text(f / "Documentation/kernel.md") or "", re.M)) for f in (before, root)
    )  # fmt: skip
    return [f"{board}: {was.get(board, 'none')}, now {now[board]}"
            for board in now if was.get(board) != now[board]]  # fmt: skip


def _programs(root: Path) -> dict[str, tuple[str, dict[str, str]]]:
    """By name: the version, and the checksums of the files that it is made from."""
    found = {}
    for path in root.rglob("*.mk"):
        said = {part: value for name, part, value in _VERSION.findall(_text(path) or "")
                if name.lower() == path.stem.replace("-", "_")}  # fmt: skip
        version = said.get("") or ".".join(v for k, v in sorted(said.items()) if k)
        if not version or path.stem in found:
            continue
        for part, value in said.items():
            for name in (path.stem, path.stem.replace("-", "_")):
                version = version.replace(f"$({name.upper()}_VERSION{part})", value)
        sums = {}
        for line in (_text(path.with_suffix(".hash")) or "").split("\n"):
            words = line.split()
            if len(words) == 3 and words[0] in ("sha256", "sha512") and _MADE_FROM.search(words[2]):
                sums[words[2]] = f"{words[0]} {words[1]}"
        found[path.stem] = (version, sums)
    return found


def main() -> int:
    sys.setrecursionlimit(20_000)  # some expressions are nested deeply
    with contextlib.suppress(AttributeError, OSError):
        os.nice(19)
    what, before, root, *more = sys.argv[1:]
    if what == "core":
        found = between(Path(before), Path(root), more)
    else:
        found = system(Path(before), Path(root), *map(Path, more[:2]), *more[2:])
    json.dump(found, sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
