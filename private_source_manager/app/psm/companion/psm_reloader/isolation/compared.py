"""The list beside the Home Assistant that is running, if it was not made for that one.

What is on it may have been moved to another file since, and is found again. Its code may have
changed, and then somebody should look at it again: that is said, and changes nothing. An update of
Home Assistant is no reason for extensions to stop working. What is new stays out of reach."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import logging
import os
import re
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any, Final

from .reviewed import Reviewed, text, versions

_LOGGER = logging.getLogger(__name__)

_MOVED: Final = "PSM_MOVED"
_RUN: Final = (
    "import sys; sys.path.insert(0, sys.argv[1]); from isolation import compared; compared.run()"
)
#: Seconds, on a slow machine and with nothing but what the others leave.
_PATIENCE: Final = 600.0

_lock = threading.Lock()
_reviewed: Reviewed | None = None
#: What there is to tell. ``changed`` comes later than the rest, for it takes a while.
about: dict[str, Any] = {}


def _source() -> Path:
    """Of Home Assistant. Found without loading any of it."""
    spec = importlib.util.find_spec("homeassistant")
    return Path(spec.origin or "").parents[1]


def version() -> str:
    """Of Home Assistant, as its source has it."""
    text = (_source() / "homeassistant/const.py").read_text("utf-8")
    names = ("MAJOR_VERSION", "MINOR_VERSION", "PATCH_VERSION")
    return ".".join(re.search(rf'^{n}\b[^=]*= "?([^"\n]+)', text, re.MULTILINE)[1] for n in names)


def is_known(version: str) -> bool:
    return version in versions()


def _compare(what: str) -> dict[str, Any]:
    """In a process of its own, for it reads a good part of Home Assistant's source, and is not to
    be in the way of anybody."""
    done = subprocess.run(
        [sys.executable, "-c", _RUN, str(Path(__file__).parents[1]), what],
        capture_output=True, text=True, timeout=_PATIENCE, check=True, stdin=subprocess.DEVNULL,
        env={k: v for k, v in os.environ.items() if not k.endswith("_TOKEN")},
    )  # fmt: skip
    return json.loads(done.stdout.splitlines()[-1])


def run() -> None:
    """What that process does."""
    from . import reviewed, trace

    os.nice(19)
    sys.setrecursionlimit(20_000)
    whole = json.loads(text())
    source = trace.Source(_source())
    if sys.argv[2] == "moved":
        moved, gone = reviewed.places(source, whole)
        print(json.dumps({"moved": moved, "gone": gone}))
        return
    known = dict(reviewed.items(whole))
    prints = reviewed.look(source, whole)["prints"]
    changed = [i for i, now in prints.items() if now and now not in known[i]]
    print(json.dumps({"changed": changed}))


def reviewed_here(config: Path) -> Reviewed:
    """The list as it is for this Home Assistant. Reads files, so in a thread."""
    global _reviewed
    with _lock:
        if _reviewed is None:
            running = version()
            about.update(home_assistant=running, made_for=versions(), known=is_known(running),
                         moved={}, gone=[], changed=None)  # fmt: skip
            if not about["known"]:
                about.update(_kept(config, "moved", {"moved": {}, "gone": []}))
                threading.Thread(
                    target=_find_changed, args=(config,), name="psm-compare", daemon=True
                ).start()
            _reviewed = Reviewed(about["moved"])
            # For the processes that we start.
            os.environ[_MOVED] = json.dumps(about["moved"])
        return _reviewed


def _find_changed(config: Path) -> None:
    about.update(_kept(config, "changed", {"changed": None}))
    if about["changed"]:
        _LOGGER.warning(
            "This version of the Private Source Manager has not been reviewed with Home Assistant "
            "%s. The code behind %d functions that isolated extensions may use has changed since. "
            "They go on working", about["home_assistant"], len(about["changed"]),
        )  # fmt: skip


def _kept(config: Path, what: str, otherwise: dict[str, Any]) -> dict[str, Any]:
    """What was found out before, for the same Home Assistant and the same list."""
    path = config / "psm_isolated" / f".{what}.json"
    which = [version(), hashlib.sha256(text()).hexdigest()]
    try:
        kept = json.loads(path.read_text("utf-8"))
        if kept["which"] == which:
            return kept["found"]
    except (OSError, ValueError, KeyError):
        pass
    try:
        found = _compare(what)
    except (OSError, ValueError, IndexError, subprocess.SubprocessError) as err:
        _LOGGER.warning("Could not compare the list of what extensions may use with this Home "
                        "Assistant: %s", err)  # fmt: skip
        return otherwise
    try:
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps({"which": which, "found": found}), encoding="utf-8")
    except OSError as err:
        _LOGGER.debug("Could not keep what was found out: %s", err)
    return found


def moved_here() -> dict[str, str]:
    """For a process that extensions run in, which was told, or one on another machine."""
    if (told := os.environ.get(_MOVED)) is not None:
        return json.loads(told)
    return {} if is_known(version()) else _compare("moved")["moved"]
