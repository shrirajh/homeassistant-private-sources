"""Puts what a new Home Assistant changes into an order in which to look at it, with the help of a
language model.

    PSM_AI_URL=https://ai.example.com/v1 python tools/triage.py ROOT --before ROOT --report FILE

ROOT is the folder that has the package ``homeassistant`` in it, as for ``tools/review.py``, which
finds out what is new and what has changed, going by the reviewed list. All of that is in there. The
model reads each function and says what it notices. It has the same tools as in the app, which is to
read and to report, so it cannot run, write or fetch anything.

What it says only changes the order. New risks that the comparison has found come first, whatever
it says about them. Then what it has found something in, and then all the rest, with nothing left
out. It accepts nothing: that is for a person, with ``tools/review.py accept``.

The report is for that person, or for a more capable model that goes on from there. ``--json`` has
the same for a program, with findings as an editor has them. ``PSM_AI_MODEL`` and ``PSM_AI_KEY`` are
for a server that needs them. An interrupted run goes on where it was: ``--state`` is where that is
kept."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path
from typing import Any

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).resolve().parents[1]
                                                / "private_source_manager/app")]  # fmt: skip

import review  # noqa: E402

from psm import compare, harness, triage  # noqa: E402

INTRO = (
    "functions that extensions can reach are new or have changed. That was found by comparing the "
    "code, and all of them are in here. Nothing in here has been accepted: that is for a person, "
    "with `tools/review.py accept`."
)


async def ask(root: Path, all_: list[triage.Entry], server: harness.Server, state: Path,
              at_once: int, stop: asyncio.Event) -> bool:  # fmt: skip
    """Puts what it says into the entries. Answers whether it has gone through all of them."""
    state.mkdir(parents=True, exist_ok=True)
    kept = state / "said.jsonl"
    there: dict[str, dict[str, Any]] = {}
    if kept.exists():
        for line in kept.read_text("utf-8").splitlines():
            one = json.loads(line)
            there[one["key"]] = one
    todo = triage.units(all_, server, triage.FUNCTIONS)
    for unit in todo:
        if unit.key in there:
            triage.put(unit, there[unit.key])
    open_ = [u for u in todo if u.key not in there]
    done = len(todo) - len(open_)
    print(f"{len(all_)} functions in {len(todo)} parts, {done} of them done", file=sys.stderr)
    if not open_:
        return True
    await asyncio.to_thread(triage.lay_out, root, all_, state / "code")

    def ended(unit: triage.Unit, said: dict[str, Any]) -> None:
        nonlocal done
        done += 1
        if said["why"] is None:
            with kept.open("a", encoding="utf-8", newline="\n") as file:
                file.write(json.dumps(said) + "\n")
        (state / "at" / f"{unit.key}.sqlite").unlink(missing_ok=True)
        how = said["why"] or f"{len(said['findings'])} findings"
        print(f"{done}/{len(todo)} {unit.entries[0].file}: {how}", file=sys.stderr)

    job = triage.job_for(open_, triage.FUNCTIONS, server, state, at_once)
    return await harness.run(job, triage.Listening(open_, ended), stop)


async def main() -> int:
    sys.setrecursionlimit(20_000)  # some expressions are nested deeply
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("root", type=Path)
    parser.add_argument("--before", type=Path, required=True)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--state", type=Path, default=Path(".triage"))
    parser.add_argument("--only", help="Functions with this in their names")
    parser.add_argument("--at-once", type=int, default=3)
    parser.add_argument("--thinking", choices=("on", "off"))
    said = parser.parse_args()
    server = None
    if address := os.environ.get("PSM_AI_URL"):
        url, key = harness.clean_url(address), os.environ.get("PSM_AI_KEY")
        there = await harness.models(url, key)
        model = os.environ.get("PSM_AI_MODEL") or next(iter(there), "")
        if model not in there:
            raise harness.HarnessError(f"It does not serve {model or 'any model'}")
        thinking = None if said.thinking is None else said.thinking == "on"
        server = harness.Server(url, model, key, min(there[model] or 32768, 200_000), thinking)
    root, before = said.root.resolve(), said.before.resolve()
    refused = json.loads(review.REFUSED.read_text("utf-8"))
    found, rest = await asyncio.to_thread(compare.by_list, root, before, refused)
    all_ = [triage.Entry(**one) for one in found]
    if said.only:
        all_ = [e for e in all_ if said.only in e.name]
    whole = server is None or await ask(
        root, all_, server, said.state.resolve(), said.at_once, asyncio.Event()
    )
    old, new = review.version_of(before), review.version_of(root)
    text = triage.report(all_, rest, f"Home Assistant {new}, after {old}", INTRO)
    (said.report.write_text(text, "utf-8") if said.report else print(text))
    if said.json:
        functions = [e.as_dict() for e in sorted(all_, key=lambda e: e.rank)]
        found = {"before": old, "now": new, "rest": rest, "functions": functions}
        said.json.write_text(json.dumps(found, indent=1), "utf-8")
    return 0 if whole else 1


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except harness.HarnessError as err:
        sys.exit(str(err))
