"""The list of what an isolated extension reaches of Home Assistant, beside a Home Assistant.

    python tools/review.py compare ROOT [--before ROOT] [--report FILE]
    python tools/review.py show ROOT ITEM...
    python tools/review.py accept ROOT (--changed | --added | ITEM...) [--also ROOT]
    python tools/review.py refuse ROOT (--rest | ITEM...)
    python tools/review.py approve
    python tools/review.py approved

ROOT is the folder that has the package ``homeassistant`` in it. An ITEM is a place, as in
``homeassistant.core:StateMachine.get``, or an action, as in ``action:light.turn_on``.

``compare`` fails if there is something that nobody has looked at: something new, or code that has
changed behind something that is on the list. ``--before`` is a Home Assistant that the list was
made for, and with it the report says what changed and which new risks that brings.

Nothing here decides that something is fine. ``accept`` writes down that you do. ``--also`` is for
another version that the list was made for, so that what you say is written down for both.
``approve`` is for a person, who has read the list and stands by it as it is. It goes for exactly
that: ``approved`` fails if an entry has come, gone or been accepted anew since."""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Final

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "private_source_manager/app"))

from psm.compare import (  # noqa: E402
    KINDS,
    TELLING,
    added,
    changes,
    item_of,
    reviewed,
    risks_of,
    text_of,
    there_is,
    trace,
    version_of,
)

#: What was there when somebody last looked, and is not on the list.
REFUSED = ROOT / "private_source_manager/app/psm/refused.json"


#: What this ends with if there is something new or changed. Any other number is a mistake in here.
TO_LOOK_AT: Final = 3


def compare(root: Path, before: Path | None) -> tuple[bool, str]:
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    refused = json.loads(REFUSED.read_text("utf-8"))
    source = trace.Source(root)
    got = reviewed.look(source, whole)
    known = dict(reviewed.items(whole))
    changed = [i for i, p in got["prints"].items() if p and p not in known[i]]
    unseen = [i for i, p in got["prints"].items() if not p]
    new = added(source, whole, refused)
    lines = [f"# Home Assistant {version_of(root)} and the reviewed list", "",
             f"The list was made for {', '.join(whole['home_assistant'])}.", ""]  # fmt: skip
    lines += [f"## New: {len(new)}", "", "Refused until somebody has looked at them.", ""]
    for item in new:
        found = risks_of(source, item, whole, got["moved"])
        told = [f"{k}: {v[0][:160]}" for k, v in found.risks.items() if k in TELLING]
        lines.append(f"- `{item}`" + (f", {len(found.untraced)} calls that could not be followed"
                                      if found.untraced else ""))  # fmt: skip
        lines += [f"  - {t}" for t in told]
    lines += [
        "",
        f"## Changed: {len(changed)} of {len(known)}",
        "",
        "On the list, and the code is not the one that was looked at. They go on working.",
        "",
    ]
    if before is not None and changed:
        causes, fresh, unclear = changes(trace.Source(before), source, whole, changed)
        # Many lead to the same place, and that is to be looked at once.
        by_risk: dict[str, list[str]] = {}
        for item, risks in fresh.items():
            for risk in dict.fromkeys(r.partition(" < ")[0] for r in risks):
                by_risk.setdefault(risk, []).append(item)
        lines += [f"### New risks: {len(by_risk)}", ""]
        for risk, items in sorted(by_risk.items(), key=lambda r: -len(r[1])):
            lines.append(f"- **{risk[:200]}**, behind {_some(items)}")
        lines += ["", f"The changes are in {len(causes)} functions.", ""]
        old = trace.Source(before)
        for name, cause in sorted(causes.items(), key=lambda c: -len(c[1].items)):
            lines += [f"### `{name}`", "", f"Behind {_some(cause.items)}", "", "```diff"]
            lines += list(difflib.unified_diff(
                text_of(old, cause.old), text_of(source, cause.new), cause.old, cause.new,
                lineterm="", n=2))  # fmt: skip
            lines += ["```", ""]
        if unclear:
            lines += [
                "Their own code is the same, and it leads to other functions than before:",
                "",
            ]
            lines += [f"- `{i}`" for i in unclear]
    else:
        lines += [f"- `{i}`" for i in changed]
    lines += ["", f"## Not to be found any more: {len(got['gone'])}", ""]
    lines += [f"- `{i}`" for i in got["gone"]]
    lines += ["", f"## Moved: {len(got['moved'])}", ""]
    lines += [f"- `{a}` is now `{b}`" for a, b in got["moved"].items()]
    lines += ["", f"{len(unseen)} items have code that could not be found."]
    return not new and not changed, "\n".join(lines) + "\n"


def digest(whole: dict[str, Any]) -> str:
    """Of all that somebody approves: each entry, and the code behind it that was looked at."""
    said = {part: about for part, about in whole.items() if part != "approved"}
    return hashlib.sha256(json.dumps(said, sort_keys=True).encode()).hexdigest()


def is_approved(whole: dict[str, Any]) -> bool:
    return whole["approved"] == digest(whole)


def write(path: Path, whole: dict[str, Any]) -> None:
    """One line for each module, class and integration, so that a change to it can be read."""
    lines = []
    for part, about in whole.items():
        if isinstance(about, dict):
            inside = ",\n".join(f"  {json.dumps(k)}: {json.dumps(about[k], sort_keys=True)}"
                                for k in sorted(about))  # fmt: skip
            lines.append(f"{json.dumps(part)}: {{\n{inside}\n}}")
        else:
            lines.append(f"{json.dumps(part)}: {json.dumps(about)}")
    path.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8", newline="\n")


def _some(items: list[str]) -> str:
    named = ", ".join(f"`{i}`" for i in items[:4])
    return f"{len(items)}: {named}{' and others' if len(items) > 4 else ''}"


def accept(
    root: Path, items: list[str], changed: bool, every: bool, also: Iterable[Path] = ()
) -> None:
    """``also`` are other versions that the list was made for. What is on the list has fingerprints
    of its own and is no part of those of others, so with each addition some of these are others
    without anything having changed. They are carried over, if they were the known ones."""
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    refused = json.loads(REFUSED.read_text("utf-8"))
    sources = [trace.Source(r) for r in (root, *also)]
    before = [reviewed.look(s, whole)["prints"] for s in sources]
    if every:
        items = [*items, *added(sources[0], whole, refused)]
    for item in items:
        put(whole, sources[0], item)
        forget(refused, item)
    after = [reviewed.look(s, whole)["prints"] for s in sources]
    for item, prints in reviewed.items(whole):
        known, now = list(prints), []
        for number, (was, has) in enumerate(zip(before, after, strict=True)):
            if has[item] and (
                was.get(item) in known or item in items or (changed and number == 0)
            ):  # fmt: skip
                now.append(has[item])
        over = {was.get(item) for was in before}
        prints[:] = dict.fromkeys([*(p for p in known if p not in over or p in now), *now])
    if changed and (version := version_of(root)) not in whole["home_assistant"]:
        whole["home_assistant"].append(version)
    write(reviewed.LIST, whole)
    write(REFUSED, refused)


def put(whole: dict[str, Any], source: trace.Source, item: str) -> None:
    where, _, name = item.partition(":")
    if where == "action":
        domain, _, action = name.partition(".")
        whole["actions"].setdefault(domain, {}).setdefault(action, {"code": []})
    elif "." in name:
        cls, _, member = name.partition(".")
        has = source.members_of(where, cls).get(member)
        whole["members"].setdefault(f"{where}.{cls}", {}).setdefault(member, [] if has else None)
    else:
        whole["functions"].setdefault(where, {}).setdefault(name, [])


def forget(refused: dict[str, Any], item: str) -> None:
    for kind in KINDS:
        for where, names in refused[kind].items():
            refused[kind][where] = [n for n in names if item_of(kind, where, n) != item]


def refuse(root: Path, items: list[str]) -> None:
    """Write down that somebody has looked at these and does not want them on the list."""
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    refused = json.loads(REFUSED.read_text("utf-8"))
    source = trace.Source(root)
    if items == ["--rest"]:
        items = added(source, whole, refused)
    wanted = set(items)
    for kind, some in there_is(source, whole).items():
        for where, names in some.items():
            more = {n for n in names if item_of(kind, where, n) in wanted}
            if more:
                refused[kind][where] = sorted(more | set(refused[kind].get(where, ())))
    write(REFUSED, refused)


def show(root: Path, items: list[str]) -> None:
    whole = json.loads(reviewed.LIST.read_text("utf-8"))
    source = trace.Source(root)
    moved, _gone = reviewed.places(source, whole)
    for item in items:
        found = risks_of(source, item, whole, moved)
        print(f"\n{item}\n  {len(found.functions)} functions, {found.fingerprint or 'none found'}")
        for kind, risks in sorted(found.risks.items()):
            print(f"  {kind}:", *risks[:12], sep="\n    ")
        print("  could not be followed, look yourself:", *found.untraced[:30], sep="\n    ")


def main() -> int:
    sys.setrecursionlimit(20_000)  # some expressions are nested deeply
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "what", choices=("compare", "show", "accept", "refuse", "approve", "approved")
    )
    parser.add_argument("root", type=Path, nargs="?")
    parser.add_argument("items", nargs="*")
    parser.add_argument("--before", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--also", type=Path, action="append", default=[])
    parser.add_argument("--changed", action="store_true")
    parser.add_argument("--added", action="store_true")
    parser.add_argument("--rest", action="store_true")
    said = parser.parse_args()
    if said.what == "approved":
        if not is_approved(json.loads(reviewed.LIST.read_text("utf-8"))):
            print("Nobody has approved the list as it is now of what extensions may use "
                  "(reviewed.json)")  # fmt: skip
            return 1
        return 0
    if said.what == "approve":
        whole = json.loads(reviewed.LIST.read_text("utf-8"))
        whole["approved"] = digest(whole)
        write(reviewed.LIST, whole)
        return 0
    if said.what == "compare":
        fine, report = compare(said.root, said.before)
        (said.report.write_text(report, "utf-8") if said.report else print(report))
        return 0 if fine else TO_LOOK_AT
    if said.what == "accept":
        accept(said.root, said.items, said.changed, said.added, said.also)
    elif said.what == "refuse":
        refuse(said.root, ["--rest"] if said.rest else said.items)
    else:
        show(said.root, said.items)
    return 0


if __name__ == "__main__":
    sys.exit(main())
