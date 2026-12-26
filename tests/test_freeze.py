"""The helper's freeze watch, on an event loop that really is held up.

The module imports nothing from Home Assistant, so it is loaded here by its path. How the helper
starts it inside Home Assistant is in companion_tests.
"""

from __future__ import annotations

import asyncio
import importlib.util
import logging
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType

import pytest

FREEZE = (
    Path(__file__).resolve().parents[1]
    / "private_source_manager/app/psm/companion/psm_reloader/freeze.py"
)

LOOPER = """
import json
import time

def spin(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        json.dumps(list(range(500)))
"""


def load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


freeze = load(FREEZE, "psm_freeze_under_test")


def integration(tmp_path: Path, parent: str = "custom_components") -> ModuleType:
    path = tmp_path / parent / "looper" / "__init__.py"
    path.parent.mkdir(parents=True)
    path.write_text(LOOPER, encoding="utf-8")
    return load(path, "looper_under_test")


def reports(folder: Path) -> list[Path]:
    return sorted(folder.glob("freeze-*.txt")) if folder.exists() else []


@pytest.fixture
async def watch(tmp_path: Path):
    made = freeze.FreezeWatch(
        asyncio.get_running_loop(),
        tmp_path / "freezes",
        check_every=0.1,
        frozen_after=3,
        look_gap=0.01,
    )
    made.start()
    await asyncio.sleep(0.25)
    yield made
    made.stop()


async def test_names_the_custom_integration_and_its_line(
    watch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    integration(tmp_path).spin(1.2)
    await asyncio.sleep(0.3)

    [path] = reports(tmp_path / "freezes")
    text = path.read_text(encoding="utf-8")
    assert "Busy in: custom integration looper (10 of 10 looks)" in text
    assert "Where: looper/__init__.py, line " in text and ", in spin" in text
    assert "test_names_the_custom_integration" in text, "the whole stack, callers included"
    assert "Responding again after about 1 s" in text

    [error] = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert "custom integration looper (looper/__init__.py, line " in error.getMessage()
    assert freeze.unfinished(tmp_path / "freezes") == [], "it got over it"


async def test_a_built_in_integration_is_called_one(watch, tmp_path: Path) -> None:
    integration(tmp_path, "homeassistant/components").spin(0.9)
    await asyncio.sleep(0.2)
    [path] = reports(tmp_path / "freezes")
    assert "Busy in: built-in integration looper" in path.read_text(encoding="utf-8")


async def test_blames_nobody_without_grounds(watch, tmp_path: Path) -> None:
    time.sleep(0.9)  # noqa: ASYNC251 - holding up the loop is the point
    await asyncio.sleep(0.2)
    [path] = reports(tmp_path / "freezes")
    text = path.read_text(encoding="utf-8")
    assert "Busy in: no integration's code" in text and "Where:" not in text


async def test_a_short_stall_is_not_a_freeze(watch, tmp_path: Path) -> None:
    for _ in range(4):
        time.sleep(0.15)  # noqa: ASYNC251
        await asyncio.sleep(0.12)
    assert reports(tmp_path / "freezes") == []


async def test_looks_no_further_once_it_responds(tmp_path: Path) -> None:
    """What runs after a freeze had no part in it, and must not be what is blamed."""
    made = freeze.FreezeWatch(
        asyncio.get_running_loop(), tmp_path / "freezes", check_every=0.1, frozen_after=3
    )  # looks for a whole second, and is held up for half of one
    made.start()
    await asyncio.sleep(0.25)
    integration(tmp_path).spin(0.6)
    await asyncio.sleep(1.2)
    made.stop()
    [path] = reports(tmp_path / "freezes")
    text = path.read_text(encoding="utf-8")
    assert "Busy in: custom integration looper (" in text and "(10 of 10" not in text
    assert "Responding again" in text


async def test_two_freezes_are_two_reports(watch, tmp_path: Path) -> None:
    looper = integration(tmp_path)
    looper.spin(0.9)
    await asyncio.sleep(0.3)
    looper.spin(0.9)
    await asyncio.sleep(0.3)
    assert len(reports(tmp_path / "freezes")) == 2


async def test_nothing_is_reported_once_stopped(watch, tmp_path: Path) -> None:
    watch.stop()
    integration(tmp_path).spin(0.8)
    await asyncio.sleep(0.2)
    assert reports(tmp_path / "freezes") == []
    assert not watch._thread.is_alive()


async def test_a_report_that_cannot_be_written_still_reaches_the_log(
    watch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    (tmp_path / "freezes").write_text("in the way", encoding="utf-8")
    integration(tmp_path).spin(0.9)
    await asyncio.sleep(0.2)
    [error] = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert "custom integration looper" in error.getMessage()
    assert watch._thread.is_alive()


async def test_only_the_latest_reports_are_kept(watch, tmp_path: Path) -> None:
    folder = tmp_path / "freezes"
    folder.mkdir()
    for day in range(1, 26):
        (folder / f"freeze-202601{day:02}-000000.txt").write_text("old", encoding="utf-8")
    (folder / "notes.txt").write_text("not ours", encoding="utf-8")
    integration(tmp_path).spin(0.9)
    await asyncio.sleep(0.2)
    kept = reports(folder)
    assert len(kept) == freeze.KEEP
    assert kept[0].name == "freeze-20260107-000000.txt" and (folder / "notes.txt").exists()


def test_one_that_never_ends_is_told_once_after_the_restart(tmp_path: Path) -> None:
    """What this is for: the process hangs until something kills it."""
    integration(tmp_path)
    script = tmp_path / "hang.py"
    script.write_text(
        f"""
import asyncio, importlib.util, pathlib, sys

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

freeze = load({str(FREEZE)!r}, "freeze")
looper = load({str(tmp_path / "custom_components/looper/__init__.py")!r}, "looper")

async def main():
    folder = pathlib.Path({str(tmp_path / "freezes")!r})
    freeze.FreezeWatch(asyncio.get_running_loop(), folder, check_every=0.1).start()
    await asyncio.sleep(0.2)
    looper.spin(1e9)

asyncio.run(main())
""",
        encoding="utf-8",
    )
    process = subprocess.Popen([sys.executable, str(script)])
    try:
        for _ in range(150):
            if reports(tmp_path / "freezes"):
                break
            time.sleep(0.1)
        assert process.poll() is None, "it is still hanging"
    finally:
        process.kill()
        process.wait()

    [(name, summary)] = freeze.unfinished(tmp_path / "freezes")
    assert name.startswith("freeze-")
    assert "Busy in: custom integration looper" in summary and "Where: looper/" in summary
    assert "---" not in summary, "the stacks stay in the file"
    assert freeze.unfinished(tmp_path / "freezes") == []


def test_no_folder_is_nothing_to_tell(tmp_path: Path) -> None:
    assert freeze.unfinished(tmp_path / "freezes") == []
