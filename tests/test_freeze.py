"""The helper's freeze watch, on an event loop that really is held up.

Its thread is real, and looks when it is told to. On a clock, how often it had looked by the end of
a freeze would depend on what else the computer is doing. One test at the end does use the clock.

The module imports nothing from Home Assistant, so it is loaded here by its path. How the helper
starts it inside Home Assistant is in companion_tests.
"""

from __future__ import annotations

import asyncio
import importlib.util
import logging
import re
import subprocess
import sys
import threading
import time
from datetime import timedelta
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

def spin(steps):
    for step in steps:
        step()


def spin_for_ever():
    while True:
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


class Steps:
    """The event that the thread waits on between one look and the next. Here, for us."""

    def __init__(self) -> None:
        self._go, self._waiting = threading.Semaphore(0), threading.Semaphore(0)
        self._stopped = False

    def wait(self, _seconds: float) -> bool:
        self._waiting.release()
        if not self._stopped:
            self._go.acquire()
        return self._stopped

    def set(self) -> None:
        self._stopped = True
        self._go.release()

    def one(self) -> None:
        """Let it do what it does between two waits, and come back when it has."""
        self._go.release()
        assert self._waiting.acquire(timeout=30)


CHECKS = 3
#: Until it is sure, and has had all its looks. While it looks, it has begun with the next step.
A_FREEZE = CHECKS + freeze.LOOKS


class Watch:
    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.steps = Steps()
        self.it = freeze.FreezeWatch(
            asyncio.get_running_loop(), folder, check_every=0, frozen_after=CHECKS
        )
        self.it._stopped = self.steps
        self.it.start()
        assert self.steps._waiting.acquire(timeout=30)

    def times(self, many: int) -> list:
        """What to call to be held up for so many of its looks."""
        self.it._ticks += 1  # the loop has just gone round, and does not from here on
        self.steps.one()
        return [self.steps.one] * many

    async def respond(self) -> None:
        """The loop goes round, and the thread sees that."""
        ticks = self.it._ticks
        while self.it._ticks == ticks:
            await asyncio.sleep(0)
        self.steps.one()

    def stop(self) -> None:
        self.it.stop()
        self.it._thread.join(30)


@pytest.fixture
async def watch(tmp_path: Path):
    made = Watch(tmp_path / "freezes")
    yield made
    made.stop()


async def test_names_the_custom_integration_and_its_line(
    watch: Watch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    integration(tmp_path).spin(watch.times(A_FREEZE))
    await watch.respond()

    [path] = reports(watch.folder)
    text = path.read_text(encoding="utf-8")
    assert "Busy in: custom integration looper (10 of 10 looks)" in text
    assert "Where: looper/__init__.py, line " in text and ", in spin" in text
    assert "test_names_the_custom_integration" in text, "the whole stack, callers included"
    assert re.search(r"Responding again after about \d+ s", text)

    [error] = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert "custom integration looper (looper/__init__.py, line " in error.getMessage()
    assert freeze.unfinished(watch.folder) == [], "it got over it"


async def test_a_built_in_integration_is_called_one(watch: Watch, tmp_path: Path) -> None:
    integration(tmp_path, "homeassistant/components").spin(watch.times(A_FREEZE))
    [path] = reports(watch.folder)
    assert "Busy in: built-in integration looper" in path.read_text(encoding="utf-8")


async def test_blames_nobody_without_grounds(watch: Watch) -> None:
    for step in watch.times(A_FREEZE):
        step()
    [path] = reports(watch.folder)
    text = path.read_text(encoding="utf-8")
    assert "Busy in: no integration's code" in text and "Where:" not in text


async def test_a_short_stall_is_not_a_freeze(watch: Watch, tmp_path: Path) -> None:
    looper = integration(tmp_path)
    for _ in range(4):
        looper.spin(watch.times(CHECKS - 1))
        await watch.respond()
    assert reports(watch.folder) == []


async def test_looks_no_further_once_it_responds(watch: Watch, tmp_path: Path) -> None:
    """What runs after a freeze had no part in it, and must not be what is blamed."""
    integration(tmp_path).spin(watch.times(CHECKS + 4))
    await watch.respond()  # sees that, and is done with the report
    await watch.respond()
    [path] = reports(watch.folder)
    text = path.read_text(encoding="utf-8")
    assert "Busy in: custom integration looper (5 of 5 looks)" in text
    assert "Responding again" in text


async def test_two_freezes_are_two_reports(
    watch: Watch, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """They are named after the second they were noticed in."""
    at = freeze._now()
    times = iter([at, at + timedelta(seconds=30)])
    monkeypatch.setattr(freeze, "_now", lambda: next(times))
    looper = integration(tmp_path)
    for _ in range(2):
        looper.spin(watch.times(A_FREEZE))
        await watch.respond()
    assert len(reports(watch.folder)) == 2


async def test_nothing_is_reported_once_stopped(watch: Watch, tmp_path: Path) -> None:
    integration(tmp_path).spin(watch.times(CHECKS - 1))
    watch.stop()
    assert not watch.it._thread.is_alive()
    assert reports(watch.folder) == []


async def test_a_report_that_cannot_be_written_still_reaches_the_log(
    watch: Watch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    watch.folder.write_text("in the way", encoding="utf-8")
    integration(tmp_path).spin(watch.times(A_FREEZE))
    [error] = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert "custom integration looper" in error.getMessage()
    await watch.respond()
    assert watch.it._thread.is_alive()


async def test_only_the_latest_reports_are_kept(watch: Watch, tmp_path: Path) -> None:
    folder = watch.folder
    folder.mkdir()
    for day in range(1, 26):
        (folder / f"freeze-202601{day:02}-000000.txt").write_text("old", encoding="utf-8")
    (folder / "notes.txt").write_text("not ours", encoding="utf-8")
    integration(tmp_path).spin(watch.times(A_FREEZE))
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
    looper.spin_for_ever()

asyncio.run(main())
""",
        encoding="utf-8",
    )
    process = subprocess.Popen([sys.executable, str(script)])
    try:
        until = time.monotonic() + 60
        while not reports(tmp_path / "freezes"):
            assert process.poll() is None and time.monotonic() < until
            time.sleep(0.02)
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
