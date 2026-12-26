"""Notice when Home Assistant stops responding, and write down which code is holding it up.

Every integration shares Home Assistant's event loop, so one that never hands control back stops
all of them, and nothing says which it was: no exception is raised and the log just ends. A thread
of our own still gets a turn while that goes on. It checks that the loop keeps ticking, and when it
no longer does, looks at what the loop's thread is running and puts that in the log and in a file.

It only watches. It never interrupts, disables or restarts anything. Code that blocks without
letting go of Python's interpreter lock (rare, and only in compiled libraries) stops this thread
too, and goes unreported.

Imports nothing from Home Assistant, so that it can be tested without it."""

from __future__ import annotations

import asyncio
import logging
import re
import sys
import threading
import time
import traceback
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

_LOGGER = logging.getLogger(__name__)

CHECK_EVERY = 1.0  # seconds
FROZEN_AFTER = 5  # checks in a row in which the loop has not ticked
LOOKS = 10  # one look can catch an innocent helper; what is stuck is there in most of them
LOOK_GAP = 0.1  # seconds
KEEP = 20  # reports
DEEPEST = 100  # frames

RECOVERED = "Responding again"
RESTARTED = "Home Assistant was started again"

_CUSTOM = re.compile(r"[\\/]custom_components[\\/]([^\\/]+)[\\/]")
_BUILT_IN = re.compile(r"[\\/]homeassistant[\\/]components[\\/]([^\\/]+)[\\/]")


@dataclass(frozen=True)
class Culprit:
    """The integration found in a stack, and the innermost line of it that is its own."""

    name: str
    where: str


def culprit(stack: Stack) -> Culprit | None:
    """A custom integration if there is one anywhere in it, or else one of Home Assistant's own."""
    for pattern, kind in ((_CUSTOM, "custom integration"), (_BUILT_IN, "built-in integration")):
        for file, line, function in reversed(stack):
            if found := pattern.search(file):
                path = file[found.start(1) :].replace("\\", "/")
                return Culprit(f"{kind} {found[1]}", f"{path}, line {line}, in {function}")
    return None


type Stack = tuple[tuple[str, int, str], ...]
"""File, line and function of each call under way, the innermost last."""


def _stack_of(thread_id: int) -> Stack:
    """What a thread is doing at this moment. Quick, and reads no files.

    That thread is still running. With the source lines looked up here as well, the next look would
    come long after this one, and a frame that has returned meanwhile no longer knows its caller."""
    frame = sys._current_frames().get(thread_id)
    calls = (
        [
            (f.f_code.co_filename, line or 0, f.f_code.co_name)
            for f, line in traceback.walk_stack(frame)
        ]
        if frame is not None
        else []
    )
    return tuple(reversed(calls[:DEEPEST]))


def _format(stack: Stack) -> str:
    return "".join(traceback.StackSummary.from_list([(*call, None) for call in stack]).format())


def unfinished(folder: Path) -> list[tuple[str, str]]:
    """Freezes that ended with a restart, as (file name, first lines), each told only once."""
    told = []
    for path in sorted(folder.glob("freeze-*.txt")):
        try:
            text = path.read_text(encoding="utf-8")
            if f"\n{RECOVERED}" in text or f"\n{RESTARTED}" in text:
                continue
            with path.open("a", encoding="utf-8") as file:
                file.write(f"\n{RESTARTED}: {_now():%Y-%m-%d %H:%M:%S}\n")
        except OSError as err:
            _LOGGER.warning("Could not read %s: %s", path, err)
            continue
        told.append((path.name, text.split("\n\n", 1)[0]))
    return told


def _now() -> datetime:
    return datetime.now().astimezone()


class FreezeWatch:
    """Watches one event loop from a thread. Start and stop it from that loop."""

    def __init__(
        self,
        loop: asyncio.AbstractEventLoop,
        folder: Path,
        *,
        check_every: float = CHECK_EVERY,
        frozen_after: int = FROZEN_AFTER,
        look_gap: float = LOOK_GAP,
    ) -> None:
        self._loop = loop
        self._folder = folder
        self._check_every = check_every
        self._frozen_after = frozen_after
        self._look_gap = look_gap
        self._ticks = 0
        self._timer: asyncio.TimerHandle | None = None
        self._loop_thread = 0
        self._stopped = threading.Event()
        self._thread = threading.Thread(target=self._watch, name="psm-freeze-watch", daemon=True)

    def start(self) -> None:
        self._loop_thread = threading.get_ident()
        self._tick()
        self._thread.start()

    def stop(self) -> None:
        self._stopped.set()
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def _tick(self) -> None:
        self._ticks += 1
        self._timer = self._loop.call_later(self._check_every / 2, self._tick)

    # --- in the thread -------------------------------------------------------

    def _watch(self) -> None:
        # Counted in checks rather than read off a clock: a virtual machine that was paused comes
        # back with hours gone by, and nothing in it was frozen.
        seen, missed, report, since = -1, 0, None, time.monotonic()
        while not self._stopped.wait(self._check_every):
            if self._ticks != seen:
                if missed >= self._frozen_after:
                    self._recovered(report, time.monotonic() - since)
                seen, missed, report, since = self._ticks, 0, None, time.monotonic()
                continue
            missed += 1
            if missed == self._frozen_after:
                try:
                    report = self._report(time.monotonic() - since)
                except Exception:
                    _LOGGER.exception("Home Assistant is not responding; looking at why failed")

    def _report(self, silent_for: float) -> Path | None:
        found_at = _now()
        ticks = self._ticks
        looks: Counter[Stack] = Counter()
        for _ in range(LOOKS):
            stack = _stack_of(self._loop_thread)
            if self._ticks != ticks:
                break  # it goes on, and what runs now had no part in this
            looks[stack] += 1
            if self._stopped.wait(self._look_gap):
                break
        others = [
            (ident, _stack_of(ident))
            for ident in sys._current_frames()
            if ident not in (self._loop_thread, threading.get_ident())
        ]
        blamed: Counter[Culprit | None] = Counter()
        for stack, times in looks.items():
            blamed[culprit(stack)] += times

        names: Counter[str] = Counter()
        for who, times in blamed.items():
            names[who.name if who else "no integration's code"] += times
        name, times = names.most_common(1)[0] if names else ("unknown code", 0)
        where = next(
            (who.where for who, _ in blamed.most_common() if who and who.name == name), None
        )

        lines = [
            f"Home Assistant stopped responding. Noticed at {found_at:%Y-%m-%d %H:%M:%S %z}, "
            f"after about {silent_for:.0f} s.",
            f"Busy in: {name} ({times} of {sum(looks.values())} looks)",
        ]
        if where:
            lines.append(f"Where: {where}")
        lines.append("")
        for stack, seen in looks.most_common():
            lines += [f"--- Home Assistant's main thread, seen {seen} times ---", _format(stack)]
        threads = {t.ident: t.name for t in threading.enumerate()}
        for ident, stack in others:
            lines += [f"--- Thread {threads.get(ident, ident)} ---", _format(stack)]

        path = self._write(found_at, "\n".join(lines) + "\n")
        _LOGGER.error(
            "Home Assistant has not responded for %.0f s. Busy in: %s%s. Details: %s",
            silent_for,
            name,
            f" ({where})" if where else "",
            path or "could not be written to a file",
        )
        return path

    def _write(self, at: datetime, text: str) -> Path | None:
        path = self._folder / f"freeze-{at:%Y%m%d-%H%M%S}.txt"
        try:
            self._folder.mkdir(exist_ok=True)
            # In one step: somebody may be about to kill all of this.
            unfinished_file = path.with_suffix(".tmp")
            unfinished_file.write_text(text, encoding="utf-8")
            unfinished_file.replace(path)
            for old in sorted(self._folder.glob("freeze-*.txt"))[:-KEEP]:
                old.unlink()
        except OSError as err:
            _LOGGER.warning("Could not write %s: %s", path, err)
            return None
        return path

    def _recovered(self, report: Path | None, after: float) -> None:
        _LOGGER.warning("Home Assistant is responding again after about %.0f s", after)
        if report is not None:
            try:
                with report.open("a", encoding="utf-8") as file:
                    file.write(f"\n{RECOVERED} after about {after:.0f} s.\n")
            except OSError as err:
                _LOGGER.warning("Could not add to %s: %s", report, err)


async def async_watch(hass: Any, entry: Any, name: str) -> None:
    """From now on until ``entry`` is unloaded. Tells of those that nobody has been told of."""
    from homeassistant.components import persistent_notification
    from homeassistant.core import callback

    folder = Path(hass.config.path(name))
    for report, summary in await hass.async_add_executor_job(unfinished, folder):
        persistent_notification.async_create(
            hass,
            f"{summary}\n\nIt did not recover before Home Assistant was started again. "
            f"The full report is in `{name}/{report}`.",
            title="Home Assistant froze",
            notification_id=f"psm_reloader_{report}",
        )

    watch = FreezeWatch(hass.loop, folder)
    watch.start()
    entry.async_on_unload(watch.stop)
    # The loop is about to end then, which is not a freeze.
    stop = hass.bus.async_listen("homeassistant_stop", callback(lambda _event: watch.stop()))
    entry.async_on_unload(stop)
