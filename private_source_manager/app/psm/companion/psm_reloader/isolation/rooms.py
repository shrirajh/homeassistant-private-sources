"""A folder for one process of an extension: what passes through, what covers the things that it
does not see, and the socket that its web server listens at.

A process gets a new one each time, and it goes with the process. If it had the same one again, it
could put a link into it for its next start to stumble over. It can write to ``run``, and to what it
sees as its ``/tmp`` and its home. The rest is what we need to hold it, and is not for it to change.

They are on the disk. If Home Assistant itself is ended all of a sudden, nobody cleans up. So each
is locked for as long as somebody needs it, and at the next start those that nobody holds go."""

from __future__ import annotations

import contextlib
import fcntl
import os
import shutil
import stat
import tempfile
from pathlib import Path
from typing import Final

_BEGINS: Final = "psm-room-"
_LOCK: Final = "held"


class Room:
    def __init__(self) -> None:
        self.path = tempfile.mkdtemp(prefix=_BEGINS)
        self._held = os.open(f"{self.path}/{_LOCK}", os.O_CREAT | os.O_RDWR | os.O_CLOEXEC, 0o600)
        fcntl.flock(self._held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        furnish(self.path)

    def close(self) -> None:
        """Once nobody is in there any more. Follows no links."""
        shutil.rmtree(self.path, ignore_errors=True)
        os.close(self._held)


def furnish(path: str) -> None:
    for name in ("run", "tmp", "home"):
        os.makedirs(f"{path}/{name}", exist_ok=True)


def sweep() -> int:
    """Take away what is left of an earlier Home Assistant. Answers with how many there were."""
    count = 0
    for path in Path(tempfile.gettempdir()).glob(f"{_BEGINS}*"):
        with contextlib.suppress(OSError):
            about = path.lstat()
            if not stat.S_ISDIR(about.st_mode) or about.st_uid != os.geteuid():
                continue
            held = os.open(path / _LOCK, os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
            try:
                fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)  # or somebody needs it
                shutil.rmtree(path, ignore_errors=True)
                count += 1
            finally:
                os.close(held)
    return count


def the_socket(path: str) -> int:
    """That one, held open, to be connected to by ``/proc/self/fd/``. What is there by that name
    can change at any time, and be a link to somebody else's."""
    found = os.open(path, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC)
    if not stat.S_ISSOCK(os.fstat(found).st_mode):
        os.close(found)
        raise ConnectionRefusedError(f"{path} is no socket")
    return found
