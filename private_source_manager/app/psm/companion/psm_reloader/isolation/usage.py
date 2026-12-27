"""What an extension takes of the machine: processor time, memory and disk space, with all programs
that it starts. Nothing is limited or ended by this. It is there to be looked at, and to see that
something is not as it usually is."""

from __future__ import annotations

import contextlib
import os
import stat
import time
from collections.abc import Iterable
from pathlib import Path
from typing import Any, Final

#: Where the system tells about processes.
_PROC: Final = Path("/proc")
#: Files that are counted, and seconds that it may take. A folder with more says "at least".
_MOST: Final = 200_000
_PATIENCE: Final = 20.0


def _told(pid: int) -> tuple[int, int] | None:
    """Who started a process, and the clock ticks that it has used, with those of the programs that
    it started and that have ended."""
    try:
        # The name in there is the program's to choose, with spaces and brackets.
        said = (_PROC / str(pid) / "stat").read_bytes().rpartition(b")")[2].split()
        return int(said[1]), sum(int(n) for n in said[11:15])
    except (OSError, ValueError, IndexError):
        return None


def _family(pid: int) -> dict[int, int]:
    """This process and all below it, with their ticks."""
    every = {
        int(name): told for name in os.listdir(_PROC)
        if name.isdigit() and (told := _told(int(name))) is not None
    }  # fmt: skip
    below: dict[int, list[int]] = {}
    for one, (parent, _ticks) in every.items():
        below.setdefault(parent, []).append(one)
    found, open_ = {}, [pid]
    while open_:
        one = open_.pop()
        if one in every and one not in found:
            found[one] = every[one][1]
            open_ += below.get(one, ())
    return found


def _memory(pid: int) -> int:
    """Bytes, with its share of what it has in common with others."""
    with contextlib.suppress(OSError, ValueError, StopIteration):
        lines = (_PROC / str(pid) / "smaps_rollup").read_text("ascii").splitlines()
        return int(next(x for x in lines if x.startswith("Pss:")).split()[1]) * 1024
    return 0


def _in_memory(pid: int) -> int:
    """Files in its ``/dev/shm``, which is memory that belongs to no process."""
    with contextlib.suppress(OSError):
        its, ours = f"{_PROC}/{pid}/root/dev/shm", "/dev/shm"  # noqa: S108
        if os.stat(its).st_dev != os.stat(ours).st_dev:
            about = os.statvfs(its)
            return (about.f_blocks - about.f_bfree) * about.f_frsize
    return 0


def of(pid: int | None) -> dict[str, Any] | None:
    """Seconds of one processor since it was started, and bytes. None if there is no process."""
    if pid is None or not (family := _family(pid)):
        return None
    return {
        "pid": pid, "cpu": sum(family.values()) / os.sysconf("SC_CLK_TCK"),
        "memory": sum(map(_memory, family)) + _in_memory(pid), "processes": len(family),
    }  # fmt: skip


def size(folders: Iterable[Path]) -> dict[str, Any]:
    """The room that these take on the disk. Links are not followed: what they lead to is somebody
    else's, or is counted where it is."""
    total, files, until = 0, 0, time.monotonic() + _PATIENCE
    seen: set[tuple[int, int]] = set()
    open_ = [str(f) for f in folders]
    while open_:
        with contextlib.suppress(OSError), os.scandir(open_.pop()) as inside:
            for one in inside:
                about = one.stat(follow_symlinks=False)
                if stat.S_ISDIR(about.st_mode):
                    open_.append(one.path)
                elif about.st_nlink > 1:
                    if (which := (about.st_dev, about.st_ino)) in seen:
                        continue
                    seen.add(which)
                total += about.st_blocks * 512
                files += 1
        if files > _MOST or time.monotonic() > until:
            return {"disk": total, "whole": False}
    return {"disk": total, "whole": True}
