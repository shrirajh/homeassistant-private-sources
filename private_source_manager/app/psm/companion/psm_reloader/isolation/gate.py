"""On another machine: who decides there where an extension may connect to.

At home that is Home Assistant. It answers the lookups of names, and writes the addresses that it
gives out into the table of ``network``. There it is a process like this one, for each extension
that may not reach everything, with the same rules and the same programs in the kernel. The agent
starts it, and the extension can neither see nor end it. If it ends all the same, no name is found
any more and no address is opened: what is not allowed stays shut."""

from __future__ import annotations

import asyncio
import contextlib
import json
import os
import signal
import socket
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import network
from .names import Names, servers


class Gate:
    def __init__(
        self, group: str, allowed: dict[str, Any], where: Path, leave: Callable[[], None]
    ) -> None:
        """``where`` is a socket on which it tells what it has turned away. ``leave`` closes what
        this process has open and that one is not to have."""
        self.group = group
        told, tell = os.pipe()
        family = {os.getpid(), os.getppid()}  # the second takes over once the first has ended
        self.pid = os.fork()
        if self.pid == 0:
            try:
                os.close(told)
                leave()
                Path("/proc/self/comm").write_text("psm:gate")
                asyncio.run(_keep(group, allowed, where, tell, family))
            except BaseException as err:
                with contextlib.suppress(OSError):
                    os.write(tell, f"{type(err).__name__}: {err}".encode())
            finally:
                os._exit(1)
        os.close(tell)
        with os.fdopen(told) as said:
            text = said.read()
        if text != "ready":
            self.close()
            raise RuntimeError(f"The firewall did not start: {text or 'it ended at once'}")

    def close(self) -> None:
        end(self.pid, self.group)


def end(pid: int, group: str) -> None:
    """Once its extension has ended. For the parent of it, or whoever has taken it over."""
    with contextlib.suppress(ProcessLookupError):
        os.kill(pid, signal.SIGKILL)
    with contextlib.suppress(ChildProcessError):
        os.waitpid(pid, 0)
    network.remove(group)


def ask(where: Path) -> dict[str, Any]:
    """What has been turned away. Nothing, if there is no gate, for then everything is open."""
    text = b""
    with contextlib.suppress(OSError), socket.socket(socket.AF_UNIX) as inside:
        inside.settimeout(5)
        inside.connect(str(where))
        while piece := inside.recv(1 << 16):
            text += piece
    return json.loads(text) if text else {"names": {}, "addresses": []}


async def _keep(
    group: str, allowed: dict[str, Any], where: Path, tell: int, family: set[int]
) -> None:
    def opened(address: str, to: bool) -> None:
        if to:
            table.set(address, True)
        else:
            table.forget(address)

    async def answer(_reader: Any, writer: Any) -> None:
        found = {"names": dict(names.turned_away), "addresses": sorted(set(table.turned_away()))}
        writer.write(json.dumps(found).encode())
        writer.close()

    names = Names(allowed, opened)
    port = await names.async_start()
    table = network.Group(
        group, network.rules(allowed) or [], port, servers(), allowed.get("closed")
    ).table
    listening = await asyncio.start_unix_server(answer, where)
    os.write(tell, b"ready")
    os.close(tell)
    async with listening:
        while os.getppid() in family:
            await asyncio.sleep(1)
