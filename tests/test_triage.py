"""What a new Home Assistant changes, in the order in which to look at it (tools/triage.py)."""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import triage  # noqa: E402
from isolation import reviewed  # noqa: E402
from test_ai import PROBED, Model, finding, finish, model, results  # noqa: E402, F401
from test_review import GET, change, house, listed  # noqa: E402, F401

from psm import harness  # noqa: E402

pytestmark = pytest.mark.skipif(harness.node() is None, reason="needs Node.js")

KEEP = "homeassistant.components.camera.files:_write"
ERASE = "homeassistant.components.camera.files:erase"


@pytest.fixture
def before(house: Path, listed, tmp_path: Path) -> Path:  # noqa: F811
    """One function writes a file now, one is new, one gives out more, one has another word in it."""
    folder = tmp_path / "before"
    shutil.copytree(house / "homeassistant", folder / "homeassistant")
    change(house, "components/camera/files.py", "    return what",
           "    open('/config/x', 'w').write(what)\n    return what\n\n\ndef erase(path):\n"
           "    return path")  # fmt: skip
    change(house, "core.py", "return self._all.get(name)", "return self._all.get(name) or self")
    change(house, "components/camera/__init__.py", 'return "x"', 'return "y"')
    return folder


async def run(house: Path, before: Path, *more: str) -> tuple[int, dict[str, Any], str]:  # noqa: F811
    out = before.parent
    sys.argv = ["triage.py", str(house), "--before", str(before), "--report", str(out / "it.md"),
                "--json", str(out / "it.json"), "--state", str(out / "state"), *more]  # fmt: skip
    code = await triage.main()
    return (
        code,
        json.loads((out / "it.json").read_text("utf-8")),
        (out / "it.md").read_text("utf-8"),
    )


@pytest.fixture(autouse=True)
def nowhere(monkeypatch) -> None:
    monkeypatch.delenv("PSM_AI_URL", raising=False)
    monkeypatch.setattr(sys, "argv", [])


async def test_all_of_it_is_there_without_a_model(house: Path, before: Path) -> None:  # noqa: F811
    code, found, text = await run(house, before)
    assert code == 0
    by_name = {f["name"]: f for f in found["functions"]}
    assert set(by_name) == {KEEP, ERASE, "homeassistant.core:StateMachine.get",
                            "homeassistant.components.camera:CameraEntity.brand"}  # fmt: skip
    one = by_name[KEEP]
    assert one["risks"] == ["files: builtins.open in camera.files._write"] and one["items"] == [GET]
    assert found["functions"][0] is not None and found["functions"][0]["name"] == KEEP
    assert "+    open('/config/x', 'w').write(what)" in one["diff"]
    assert by_name[ERASE]["kind"] == "new" and not by_name[ERASE]["diff"]
    assert all(f["missed"] for f in by_name.values())
    assert text.index("## New risks, found without an AI: 1") < text.index("## Not looked at")


async def test_what_it_says_changes_the_order_and_nothing_else(
    house: Path,  # noqa: F811
    before: Path,
    model: Model,  # noqa: F811
    monkeypatch,
) -> None:
    monkeypatch.setenv("PSM_AI_URL", model.url)
    asked = {}

    def says(_model: Model, file: str, messages: list) -> list:
        if file == "the probe":
            return PROBED
        if results(messages):
            return []
        asked[file] = json.dumps(messages)
        if file.endswith("core.py"):
            return [finding(file, 11, "return self._all.get(name) or self", category="hands-out",
                            title="Gives back itself"),
                    finish("StateMachine.get: It gives back all of them.")]  # fmt: skip
        # It has been talked into it, or does not know better.
        return [finish("_write: Nothing. erase: It gives back the path.")]

    model.says = says
    kept = reviewed.LIST.read_bytes()
    code, found, text = await run(house, before)
    assert code == 0 and reviewed.LIST.read_bytes() == kept, "it accepts nothing"

    # The one with a new risk stays the first, and with what was found, whatever it says.
    assert [f["name"].rpartition(":")[2] for f in found["functions"]] == [
        "_write", "StateMachine.get", "erase", "CameraEntity.brand",
    ]  # fmt: skip
    risky, noted, erased, _ = found["functions"]
    assert risky["risks"] and risky["summary"] == "Nothing."
    assert erased["summary"] == "It gives back the path."
    [one] = noted["findings"]
    assert len(model.asked) == 7, "it can report and finish in one go"
    assert (one["code"], one["severity"], one["range"]["start"]["line"]) == ("hands-out", 1, 8)
    assert "An AI, serious (line 9, hands-out): **Gives back itself**" in text
    files = asked["homeassistant/components/camera/files.py"]
    assert "+    open('/config/x', 'w')" in files and "is new" in files and "risk-1" in files
    assert model.url not in text and "made-up" not in text

    # What was said is kept. Another time only what is new is asked for.
    model.asked.clear()
    change(house, "core.py", "or self", "or self._all")
    _, found, _ = await run(house, before)
    assert {file for file, _ in model.asked} == {"homeassistant/core.py"}
    assert found["functions"][0]["summary"] == "Nothing."
