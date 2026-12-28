"""Home Assistant's side: starts the processes, stands in for the extensions, and cleans up."""

from __future__ import annotations

import ast
import asyncio
import contextlib
import functools
import inspect
import json
import logging
import os
import re
import signal
import socket
import sys
import tempfile
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

from homeassistant.config_entries import ConfigEntry, ConfigEntryState, ConfigFlow
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryNotReady

from . import access as allowed
from . import compared, doings, media, network, parts, rules, usage
from .confine import NotHeld
from .files import Files
from .handed import Handed
from .link import GuestLost, Link, _find
from .machines import Machine, MachineError, Machines, RemoteWorker
from .machines import async_worker as async_remote_worker
from .names import Names, servers
from .notice import LOAD, RUN
from .nursery import Nursery, NurseryError, Worker
from .objects import Reach, Refusals, integration_in, kinds
from .packages import IN_MEMORY, ITSELF, PATIENCE, Packages, compiled, constraints, its_own
from .packages import limits as limits_to_install
from .pickled import can_be_allowed
from .radio import Radio
from .rooms import Room
from .searching import Search
from .shared import STORED, importable, kept_by, read_again, teach, together
from .stand_in import code_of, requirements
from .web import Front

_LOGGER = logging.getLogger(__name__)

#: Seconds that Home Assistant stands still for an extension at the very most.
DEADLINE: Final = 1.0
#: Seconds without a sign of life from its event loop, while nobody here waits for it. Some wait for
#: a device in there that does not answer. That would freeze Home Assistant, and here it does nobody
#: any harm, so it is only for one that will not come back.
SILENCE: Final = 30.0
PING_EVERY: Final = 1.0
STARTING: Final = 60.0
#: For the process that installs packages for one that may not reach everything.
_FROM_OUTSIDE: Final = {"internet": "all", "lan": "none"}
#: Seconds until something that has taken the place of a hidden file is hidden as well.
LOOK_EVERY: Final = 1.0
#: Of files and devices that a process says it wanted, for each start.
_REPORTS: Final = 200
#: Between one restart and the next, for one that keeps dying. After the last, somebody has to look.
PAUSES: Final = (0.0, 5.0, 30.0)
#: Seconds after which it counts as having been well.
WELL: Final = 60.0

_extensions: dict[str, Extension] = {}
#: Knows about those that have come since, if somebody looks after them all.
_find_extension: Callable[[str], Extension | None] | None = None
_nursery: Nursery | None = None
#: Certificate authorities that all of them are to trust besides the usual ones.
_authorities: list[str] = []


def _nursery_of(hass: HomeAssistant) -> Nursery:
    global _nursery
    if _nursery is None:
        _nursery = nursery = Nursery(hass.async_add_executor_job)

        async def look() -> None:
            while _nursery is nursery:
                await asyncio.sleep(LOOK_EVERY)
                try:
                    await nursery.async_look()
                except (NurseryError, OSError) as err:
                    _LOGGER.warning("Could not look after what extensions may see: %s", err)

        hass.async_create_background_task(look(), "psm-look-after")
    return _nursery


@callback
def async_trust(authorities: list[str]) -> None:
    """From now on, for those that are running and those to come."""
    _authorities[:] = authorities
    for extension in _extensions.values():
        if authorities and extension.runtime is not None:
            extension.link.tell(extension.runtime.trust, authorities)


#: After these an entity may be one that an extension sees, or no longer.
_CHANGES_WHO_IS_WHERE: Final = ("area_registry_updated", "device_registry_updated",
                                "entity_registry_updated", "label_registry_updated")  # fmt: skip


class Extension:
    """One extension: its process, whenever it has one."""

    def __init__(
        self, hass: HomeAssistant, domain: str, code: Path, *, access: dict[str, Any] | None = None,
        remote: tuple[str, ...] = (), deadline: float = DEADLINE, silence: float = SILENCE,
        ping_every: float = PING_EVERY,
        environment: Callable[[Path], dict[str, str]] = lambda _room: {},
        authorities: Callable[[], list[str]] = list,
    ) -> None:  # fmt: skip
        #: The name of the machine that it runs on, if that is another one.
        self.machine: str | None = None
        #: What the user lets it do. See ``access``. Another one counts from the next process on.
        self.access = access or {}
        #: Modules whose functions are to run in Home Assistant, besides those it has access for.
        self._remote = remote
        #: The versions of its packages that somebody could look at before this was installed.
        self.read: dict[str, str] = {}
        #: Its own compiled files, with what they were when they were installed.
        self.compiled: dict[str, str] = {}
        #: Those that there are now, by the name.
        self.installed: dict[str, str] = {}
        #: What the process finds in its environment besides ours. May leave files in the
        #: directory it is given.
        self._environment = environment
        #: Certificates to be trusted, for one that runs on another machine, which has its own
        #: environment.
        self._authorities = authorities
        self.hass, self.domain, self.code = hass, domain, code
        self._front: Front | None = None
        self._signals = _Signals(hass, self)
        #: Of the process that there is now. See ``rooms``.
        self._room: Room | None = None
        #: Answers its name lookups, if it may not reach everything.
        self.names: Names | None = None
        self._names_for: dict[str, Any] = {}
        self._deadline, self._silence, self._ping_every = deadline, silence, ping_every
        self.link: Link | None = None
        #: What it may do with what Home Assistant has.
        self.reach: Reach | None = None
        self.runtime: Any = None
        self.process: Worker | RemoteWorker | None = None
        self._starting: asyncio.Task | None = None
        self._pinging: asyncio.TimerHandle | None = None
        self._ending: set[asyncio.Task] = set()
        self._says: Any = None
        self._setup: tuple | None = None
        #: Why the process did not start the last time.
        self._did_not: str | None = None
        #: Which entities it has the states of, once it has asked for all.
        self._mirrored: set[str] | None = None
        self._looking_again = False
        self._loaded: set[str] = set()
        #: Which process set an entry up, for that is the only one that can take it down again.
        self._entries: dict[str, Link] = {}
        self._classes: dict[tuple, type] = {}
        self._levels: dict[str, int] = {}
        self._well_since = 0.0
        self._deaths = 0
        #: What it wanted and was not given, since it was started.
        self.refusals = Refusals()
        self._reported: set[tuple[str, bool | str]] = set()
        #: States that it has set without there being an entity, and when it last made use of what
        #: it was allowed.
        self._made: set[str] = set()
        self.uses: dict[str, float] = {}
        #: Where it is written down what it may do, and who has changed that.
        self.history: Any = None
        self.changed_by: str | None = None
        #: Why the last one ended that was not asked to, and when.
        self.ended: dict[str, Any] | None = None
        self.stopping = False
        _extensions[domain] = self
        self._stop_watching: Callable[[], None] = lambda: None
        #: Whether what is known of its entries can be sent along, for it is told of changes.
        self._told_of_entries = False
        with contextlib.suppress(ImportError):
            from homeassistant.config_entries import SIGNAL_CONFIG_ENTRY_CHANGED
            from homeassistant.helpers import dispatcher

            self._stop_watching = dispatcher.async_dispatcher_connect(
                hass, SIGNAL_CONFIG_ENTRY_CHANGED, self._watch_entry
            )
            self._told_of_entries = True

    # --- the process -------------------------------------------------------------------

    async def async_ready(self) -> Any:
        """The process, started if there is none."""
        if self.runtime is not None:
            return self.runtime
        if self._starting is None:
            self._starting = self.hass.async_create_background_task(
                self._start(), f"psm-isolated-{self.domain}"
            )
            self._starting.add_done_callback(self._started)
        return await asyncio.shield(self._starting)

    def _started(self, task: asyncio.Task) -> None:
        self._starting = None
        wrong = None if task.cancelled() else task.exception()
        self._did_not = f"{type(wrong).__name__}: {wrong}" if wrong is not None else None

    async def async_remember(self) -> None:
        """What it may do from now on, for somebody to see if that is more than before."""
        if self.history is None:
            return
        code = self.code / "custom_components" / self.domain
        name = await self.hass.async_add_executor_job(name_of, code)
        kept = self.history.uses(self.domain)
        if self.uses is not kept:
            kept.update(self.uses)
            self.uses = kept
        await self.history.async_look(self.domain, name or self.domain, self.access,
                                      self.changed_by)  # fmt: skip
        self.history.save_soon()

    async def _start(self) -> Any:
        with parts.part("history"):
            await self.async_remember()
        web_at = None
        if self.machine is None:
            ours, process = await self._async_here()
        else:
            ours, process, web_at = await self._async_there(self.machine)
        self.process = process
        if process.missing:
            missing = "; ".join(process.missing)
            _LOGGER.warning("%s is not fully confined: %s", self.domain, missing)
        self.refusals.clear()
        self._reported.clear()
        remote = (*self._remote, *allowed.remote(self.access))
        reach = Reach(
            self.domain, self.access, self.refusals, remote, kinds(self.hass),
            await self.hass.async_add_executor_job(
                compared.reviewed_here, Path(self.hass.config.config_dir)
            ),
            self.hass, lambda: self._front.paths if self._front is not None else set(),
            self._made, self.uses,
            None if self.machine or process.missing else Handed(
                self.hass, self.domain, self.access, self._room.path),
        )  # fmt: skip
        link = Link(
            ours, host=True, policy=reach, deadline=self._deadline,
            importable=importable, lost=self._lost,
        )  # fmt: skip
        link.whose = self.domain
        self.reach, self._mirrored = reach, None
        link.adapts("entity", self._entity)
        link.adapts("provider", self._provider)
        self.link = link
        try:
            async with asyncio.timeout(STARTING):
                runtime = await self._async_begin(link, reach, web_at)
                self._loaded.clear()
                if self._setup is not None:
                    await self._call(runtime, *self._setup)
        except TimeoutError:
            link.close(f"Not ready within {STARTING:g} s")
            raise GuestLost(link.closed) from None
        self.runtime = runtime
        self._well_since = time.monotonic()
        self._ping(link)
        where = f"on {self.machine}" if self.machine else f"in process {process.pid}"
        _LOGGER.info("%s runs %s", self.domain, where)
        return runtime

    async def _async_begin(self, link: Link, reach: Reach, web_at: str | None) -> Any:
        """Before anything of the extension's. What goes wrong here has nothing to do with it, and
        will go wrong for all of them."""
        try:
            runtime = await link.fetch_async("isolation.guest", "runtime")
            self._levels = {}
            self._tell_levels(runtime)
            missing = await runtime.async_begin(
                self.hass,
                self.hass.config.config_dir,
                *self._web(web_at),
                _logged_by(self.domain, self.hass.config.config_dir),
                self._signals,
                Files(self.hass, self.domain, self.access, self.refusals),
                Radio(self.hass),
                Search(self.hass),
                _Data(self.hass, reach),
                self._mirror,
                self._missed,
            )
            if _authorities:
                runtime.trust(list(_authorities))
            link.undo.add(self.hass.bus.async_listen("core_config_updated", self._configured))
            if reach.sight.filters or not reach.sight.control.whole:
                for event in _CHANGES_WHO_IS_WHERE:
                    link.undo.add(self.hass.bus.async_listen(event, self._rearranged))
            teach(link, self.hass, entries=self._told_of_entries)
        except (GuestLost, TimeoutError):
            raise
        except Exception as err:
            parts.lost("isolation", err)
            link.close(f"It could not be begun: {type(err).__name__}")
            raise GuestLost(link.closed) from err
        for name, why in dict(missing).items():
            parts.lost(str(name), str(why))
        parts.found("isolation")
        return runtime

    async def _async_reach(self) -> dict[str, Any] | None:
        """What the system is to know about where it may connect to. None if that is anywhere."""
        allowed_to = await self._async_network()
        if self._names_for != allowed_to:
            self._answer_no_more()
        if (rules := network.rules(allowed_to)) is None:
            return None
        if rules is network.EVERYWHERE:
            return {"allowed": rules, "names": 0, "servers": [], "closed": allowed_to["closed"]}
        if self.names is None:
            self.names, self._names_for = Names(allowed_to, self._open), dict(allowed_to)
        self.names.begin_again()
        return {"allowed": rules, "names": await self.names.async_start(),
                "servers": await self.hass.async_add_executor_job(servers),
                "closed": allowed_to.get("closed")}  # fmt: skip

    async def _async_network(self) -> dict[str, Any]:
        """As the user has it, and what is closed to all of them."""
        port = getattr(self.hass.http, "server_port", None)
        closed = await self.hass.async_add_executor_job(network.closed_to_all, port)
        return {**(self.access.get("network") or {}), **({"closed": closed} if closed else {})}

    def _answer_no_more(self) -> None:
        if self.names is not None:
            self.names.close()
            self.names = None

    def _open(self, address: str, to: bool) -> None:
        """Name lookups give out an address, which is to be reached from now on, or not any more."""
        table = self.process.table if isinstance(self.process, Worker) else None
        if table is not None and to:
            table.set(address, True)
        elif table is not None:
            table.forget(address)

    @callback
    def _missed(self, path: str, write: bool | str) -> None:
        """Its process says that it was about to open something that it will not get. It may say
        what it likes, and as often."""
        if write in (RUN, LOAD):
            return self._not_run(path, write)
        if not isinstance(path, str) or len(self._reported) >= _REPORTS or (
            (path, bool(write)) in self._reported
        ):  # fmt: skip
            return
        self._reported.add((path, bool(write)))

        def look() -> tuple[str, dict[str, Any]] | None:
            config = self.hass.config.config_dir
            if self.machine is not None or os.path.lexists(path) or (
                write and allowed.may_be_made(path, config)
            ):  # fmt: skip
                return allowed.allows(path, bool(write), config)
            return None

        async def note() -> None:
            if (found := await self.hass.async_add_executor_job(look)) is not None:
                self.refusals.add(*found)

        self.hass.async_create_background_task(note(), f"psm-missed-{self.domain}")

    def _not_run(self, name: Any, how: str) -> None:
        """Compiled code that nobody has allowed, by whose it is. Or what stored data has named."""
        if not isinstance(name, str) or len(name) > 200 or len(self._reported) >= _REPORTS or (
            (name, how) in self._reported
        ):  # fmt: skip
            return
        if how == RUN and (
            name in (ITSELF, IN_MEMORY) or re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name)
        ):
            what = "putting code together" if name == IN_MEMORY else "running the compiled code of"
            self.refusals.add(f"{what} {name}", {"native": name})
        elif how == LOAD and re.fullmatch(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+", name):
            by = {"load": name} if can_be_allowed(name) else {}
            self.refusals.add(f"loading data that calls {name}", by)
        else:
            return
        self._reported.add((name, how))

    def state(self) -> dict[str, Any]:
        """The memory it has, and where it wanted to connect to and was not let. Not on the loop,
        for this looks at the system's tables, or asks another machine."""
        process, refused = self.process, self.refusals.all()
        if isinstance(process, RemoteWorker):
            return {**process.state(), "refused": refused, "packages": process.installed}
        table = process.table if process is not None else None
        return {
            "memory": (usage.of(process.pid) or {}).get("memory") if process is not None else None,
            "refused": refused,
            "packages": self.installed,
            "turned_away": {
                "names": dict(self.names.turned_away) if self.names is not None else {},
                "addresses": sorted(set(table.turned_away())) if table is not None else [],
            },
        }

    def usage(self, disk: bool) -> dict[str, Any]:
        """What it takes of the machine that it runs on. Not on the loop either."""
        process = self.process
        if isinstance(process, RemoteWorker):
            return process.usage(disk)
        found = usage.of(process.pid) if process is not None else None
        if not disk:
            return found or {}
        kept = Path(self.hass.config.path(".storage"))
        folders = [self.code, Packages(self.domain, []).folder,
                   *([Path(self._room.path)] if self._room is not None else [])]  # fmt: skip
        its = usage.size(folders)
        for path in (kept / self.domain, *kept.glob(f"{self.domain}.*")):
            with contextlib.suppress(OSError):
                its["disk"] += path.stat().st_size
        return {**(found or {}), **its}

    async def _async_packages(self) -> str:
        """The folder with those that it asks for. They are put there first, if need be."""
        run = self.hass.async_add_executor_job

        def find() -> Packages:
            wanted = requirements(code_of(self.code, self.domain))
            return Packages(self.domain, wanted, read=self.read)

        packages = await run(find)
        if await run(packages.ready):
            self.installed = await run(packages.installed)
            return str(packages.folder)
        _LOGGER.info("Installing for %s: %s", self.domain, ", ".join(packages.missing))
        await run(packages.begin)
        room, names, reach = await run(Room), None, None  # and not the one it will run in
        if network.rules(self.access.get("network") or {}) is not None:
            # It has to come from somewhere, and need not know anything of the house.
            names = Names(_FROM_OUTSIDE, lambda _address, _to: None)
            reach = {"allowed": network.rules(_FROM_OUTSIDE), "names": await names.async_start(),
                     "servers": await run(servers)}  # fmt: skip
        try:
            limits = await run(limits_to_install, packages.folder, "unheld" in self._permissions)
            with await run(tempfile.TemporaryFile) as says, await run(open, os.devnull) as nothing:
                worker = await _nursery_of(self.hass).async_worker(
                    nothing.fileno(), says.fileno(), domain=self.domain, code=self.code,
                    room=room.path, reach=reach, environment={},
                    limits=limits, wanted=[], packages=str(packages.folder),
                    install={"requirements": packages.missing, "folder": str(packages.folder),
                             "constraints": str(constraints()), "read": packages.read},
                )  # fmt: skip
                if not await run(worker.ended, PATIENCE):
                    worker.send_signal(signal.SIGKILL)
                    await run(worker.ended, 5.0)
                if await worker.async_forget() != 0:
                    says.seek(0)
                    why = says.read().decode("utf-8", "replace").strip()[-600:]
                    raise GuestLost(f"The packages of {self.domain} could not be installed: {why}")
        except NurseryError as err:
            raise GuestLost(f"The packages of {self.domain} could not be installed: {err}") from err
        except NotHeld as err:
            raise self._not_held(err) from err
        finally:
            if names is not None:
                names.close()
            await run(room.close)
        await run(packages.done)
        self.installed = await run(packages.installed)
        return str(packages.folder)

    async def _async_here(self) -> tuple[socket.socket, Worker]:
        packages = await self._async_packages()
        ours, theirs = socket.socketpair()

        def prepare() -> tuple[dict, dict[str, str]]:
            room = self._new_room()
            own = str(self.code / "custom_components" / self.domain)
            config = self.hass.config.config_dir
            allowed.settle_folder(self.access, config, self.domain)
            limits = allowed.limits(self.access, self.hass.config.config_dir, self.domain, own)
            limits |= {"reads": [packages], "siblings": [[str(Path(packages).parent), packages]]}
            unread = compiled(Path(packages)) | its_own(Path(own), self.compiled)
            limits |= allowed.compiled(self.access, unread)
            self._says = tempfile.TemporaryFile()  # noqa: SIM115 - as long as the process
            return limits, allowed.environment(self.access) | self._environment(Path(room))

        limits, environment = await self.hass.async_add_executor_job(prepare)
        reach = await self._async_reach()
        try:
            with theirs:
                return ours, await _nursery_of(self.hass).async_worker(
                    theirs.fileno(), self._says.fileno(), domain=self.domain, code=self.code,
                    room=self._room.path, limits=limits, reach=reach, environment=environment,
                    packages=packages,
                    wanted=[*self._remote, *allowed.remote(self.access)],
                )  # fmt: skip
        except NotHeld as err:
            ours.close()
            self._says.close()
            raise self._not_held(err) from err
        except NurseryError as err:
            ours.close()
            self._says.close()
            parts.lost("isolation", err)
            raise GuestLost(f"{self.domain} could not be started: {err}") from err

    async def _async_there(self, machine: str) -> tuple[socket.socket, RemoteWorker, str]:
        """On another machine. Under the same path as here, so that both mean the same files."""

        def find() -> tuple[Machine, str, list[str], dict[str, Any]]:
            config = Path(self.hass.config.config_dir)
            known = allowed.secrets(self.access, config)
            return Machines(config).get(machine), self._new_room(), self._authorities(), known

        self._says = None
        self._answer_no_more()
        try:
            there, room, authorities, known = await self.hass.async_add_executor_job(find)
            access = {**self.access, "network": await self._async_network()}
            connection, worker, web_at = await async_remote_worker(
                there, self.hass.async_add_executor_job, domain=self.domain,
                config=self.hass.config.config_dir, code=self.code, access=access,
                wanted=[*self._remote, *allowed.remote(self.access)], room=room,
                authorities=authorities,
                time_zone=os.environ.get("TZ") or self.hass.config.time_zone, known=known,
                read=self.read, compiled=self.compiled,
            )  # fmt: skip
        except MachineError as err:
            raise GuestLost(f"{self.domain} could not be started: {err}") from err
        return connection, worker, web_at

    @property
    def _permissions(self) -> tuple[str, ...]:
        return tuple(self.access.get("permissions") or ())

    def _new_room(self) -> str:
        """For the process that is to be started. In a thread."""
        if self._room is not None:  # of one that never came to be
            self._room.close()
        self._room = Room()
        return self._room.path

    def _not_held(self, err: NotHeld) -> GuestLost:
        """It does not start, and somebody can allow that it does all the same."""
        self.refusals.clear()
        self.refusals.add(f"running although {'; '.join(err.missing)}", {"permission": "unheld"})
        self.ended = {"why": str(err), "at": time.time()}
        return GuestLost(f"{self.domain} was not started. {err}")

    def _web(self, there: str | None) -> tuple[Front, str]:
        """Where this process is to listen. In a directory that nobody else may look into."""
        path = f"{self._room.path}/run/{self.process.pid}"
        if there is not None:
            path = str(self.process.tunnel.path)
        if self._front is None:
            self._front = Front(
                self.hass, path, lambda: "pages" in (self.access.get("permissions") or ()),
                lambda what, **by: self.reach.refuse(what, **by), self.domain,
            )  # fmt: skip
        else:
            self._front.moved(path)
        return self._front, there or path

    def _mirror(self) -> None:
        """Have the extension know every state, from now on until it ends."""
        link = self.link

        sight = self.reach.sight

        @callback
        def changed(event: Any) -> None:
            entity, state = event.data["entity_id"], event.data["new_state"]
            if event.data["old_state"] is None or state is None:
                sight.forget(entity)
            if sight.sees(entity):
                self._mirrored.add(entity)
                link.tell_news("state", entity, state)

        @callback
        def reported(event: Any) -> None:
            if event.data["entity_id"] in self._mirrored:
                link.tell_news("reported", event.data["entity_id"], event.data["last_reported"])

        states = [s for s in self.hass.states.async_all() if sight.sees(s.entity_id)]
        if sight.filters and sight.see.ha == "none":
            self.reach.note("seeing all entities", see="*")
        undo = []
        with parts.part("states"):
            for kind, tell, more in (
                ("state_changed", changed, {}),
                ("state_reported", reported, {"event_filter": callback(lambda _data: True)}),
            ):
                undo.append(self.hass.bus.async_listen(kind, tell, **more))
                _first(self.hass.bus, kind)
            link.undo.update(undo)
            self._mirrored = {s.entity_id for s in states}
            link.tell_news("states", states)
            return
        for one in undo:  # and it goes on asking each time, which is slower and never wrong
            one()

    @callback
    def _rearranged(self, _event: Any) -> None:
        """An entity has got another area, or another label. It may not be there any more for this
        extension, or be there now."""
        self.reach.sight.forget()
        if self._mirrored is None or self._looking_again:
            return
        self._looking_again = True

        def look() -> None:
            self._looking_again = False
            if self.link is None or self.link.closed or self._mirrored is None:
                return
            for state in self.hass.states.async_all():
                sees, entity = self.reach.sight.sees(state.entity_id), state.entity_id
                if sees != (entity in self._mirrored):
                    self._mirrored ^= {entity}
                    self.link.tell_news("state", entity, state if sees else None)

        self.hass.loop.call_later(0.5, look)  # there may be many at once

    @callback
    def _configured(self, event: Any) -> None:
        if self.runtime is not None and (zone := event.data.get("time_zone")):
            self.hass.async_create_background_task(
                self.runtime.async_set_time_zone(zone), f"psm-time-zone-{self.domain}"
            )

    @callback
    def _watch_entry(self, change: Any, entry: ConfigEntry) -> None:
        if self.link is not None and entry.domain == self.domain:
            self.link.tell_facts(
                entry, data=entry.data, options=entry.options, title=entry.title,
                unique_id=entry.unique_id,
            )  # fmt: skip

    def _tell_levels(self, runtime: Any) -> None:
        """How much of what the extension logs is wanted, where that has changed."""
        known = logging.root.manager.loggerDict
        now = {n: g.level for n, g in list(known.items()) if isinstance(g, logging.Logger)}
        now = {n: level for n, level in now.items() if level or n in self._levels}
        now[""] = logging.root.level
        changed = {n: level for n, level in now.items() if self._levels.get(n) != level}
        if changed:
            self._levels.update(changed)
            runtime._psm_link.tell(runtime.set_levels, changed)

    def _ping(self, link: Link, heard: int = -1, missed: int = 0) -> None:
        """Ask for a sign of life, and see whether there was one since the last time.

        Counted, and not read off a clock. If Home Assistant itself was held up, or the whole
        machine, then a lot of time has gone by in which nobody here could have heard anything."""
        if link.closed:
            return
        missed = missed + 1 if link.heard == heard else 0
        if (silent := missed * self._ping_every) >= self._silence:
            link.close(f"Not responding for {silent:.0f} s")
            return
        link.ping()
        if self.runtime is not None:
            self._tell_levels(self.runtime)
        self._pinging = self.hass.loop.call_later(
            self._ping_every, self._ping, link, link.heard, missed
        )

    @callback
    def _lost(self, why: str) -> None:
        """The process is gone or has to go. Nothing of it may be left in here."""
        link, process, says = self.link, self.process, self._says
        well = self.runtime is not None and time.monotonic() - self._well_since > WELL
        self.link = self.runtime = self.process = None
        if self._pinging is not None:
            self._pinging.cancel()
        self._signals.close()
        for undo in list(link.undo if link and self.hass.is_running else ()):
            with contextlib.suppress(Exception):
                undo()
        for ident, by in self._entries.items():
            entry = self.hass.config_entries.async_get_entry(ident)
            if by is link and entry is not None and (undone := getattr(entry, "_on_unload", None)):
                # Nobody is there any more to be told of the unloading. If this list is called
                # something else, they are called for nothing, and find that out (objects.py).
                undone[:] = [f for f in undone if getattr(f, "_psm_link", None) is not link]
        if process is not None:
            room, self._room = self._room, None
            ending = self.hass.async_create_background_task(
                self._end(process, says, why, self.stopping, room), f"psm-end-{self.domain}"
            )
            self._ending.add(ending)
            ending.add_done_callback(self._ending.discard)
        if self.stopping:
            return

        self.ended = {"why": why, "at": time.time()}
        with parts.part("entities"):
            for platform in _platforms(self.hass, self.domain):
                for entity in list(platform.entities.values()):
                    entity.async_write_ha_state()  # which now says that it is unavailable
        self._deaths = 1 if well else self._deaths + 1
        lost = [i for i, by in self._entries.items() if by is link]
        if self.machine is not None:
            # A cable, a power cut: it will be there again, and nobody needs to look after that.
            pause = min(60.0, 5.0 * (self._deaths - 1))
            self.hass.loop.call_later(pause, self._reload, lost)
            return
        if self._deaths > len(PAUSES):
            _LOGGER.error("%s has failed %d times in a row and is not started again. Reload it to "
                          "try once more", self.domain, self._deaths)  # fmt: skip
            self._deaths = 0
            return
        if lost:
            self.hass.loop.call_later(PAUSES[self._deaths - 1], self._reload, lost)

    @callback
    def _reload(self, entries: list[str]) -> None:
        for ident in entries:
            entry = self.hass.config_entries.async_get_entry(ident)
            if entry is not None and entry.state is ConfigEntryState.LOADED and not self.stopping:
                self.hass.config_entries.async_schedule_reload(ident)

    async def _end(
        self, worker: Worker, says: Any, why: str, wanted: bool, room: Room | None
    ) -> None:
        """Kill it, having asked what it was doing. What it had in passing goes with it."""
        try:
            await self._kill(worker, says, why, wanted)
        finally:
            if room is not None:
                await self.hass.async_add_executor_job(room.close)

    async def _kill(self, worker: Worker, says: Any, why: str, wanted: bool) -> None:

        def kill() -> None:
            if not wanted and not worker.ended():
                worker.send_signal(signal.SIGUSR1)
                worker.ended(0.2)
            worker.send_signal(signal.SIGKILL)
            worker.ended(5.0)

        def said() -> str:
            if says is None:
                return worker.words
            with says:
                says.seek(0)
                return says.read().decode("utf-8", "replace")[-8000:]

        await self.hass.async_add_executor_job(kill)
        code = await worker.async_forget()
        words = await self.hass.async_add_executor_job(said)
        if not wanted:
            _LOGGER.error(
                "%s was ended (%s, exit %s). Its last words:\n%s", self.domain, why, code, words
            )

    async def async_renew(self) -> None:
        """Start again with the code there is now. Home Assistant goes on meanwhile."""
        mine = [i for i, by in self._entries.items() if by is self.link]
        for ident in mine:
            await self.hass.config_entries.async_unload(ident)
        self.async_end()
        for ident in mine:
            await self.hass.config_entries.async_setup(ident)

    @callback
    def async_end(self) -> None:
        """End the process, on purpose. There will be another one when somebody asks for it."""
        if self.link is not None:
            self.stopping = True
            try:
                self.link.close("Making room for another version")
            finally:
                self.stopping = False
        self._deaths = 0

    async def async_settle(self, within: float = 2.0) -> None:
        """Until it has answered everything that it was asked, or that takes too long."""
        if self.link is not None and (waiting := self.link.expected()):
            await asyncio.wait(waiting, timeout=within)

    @callback
    def forget_setup(self) -> None:
        """Home Assistant will set it up anew, and not only its entries."""
        self._setup = None

    async def async_stop(self) -> None:
        self.stopping = True
        self._stop_watching()
        if self.link is not None:
            self.link.close("Home Assistant is stopping")
        if self._front is not None:
            self._front.close()
        self._answer_no_more()
        if self._ending:
            await asyncio.wait(self._ending)
        if self._room is not None:
            room, self._room = self._room, None
            await self.hass.async_add_executor_job(room.close)
        _extensions.pop(self.domain, None)
        global _nursery
        if not _extensions and _nursery is not None:
            nursery, _nursery = _nursery, None
            await self.hass.async_add_executor_job(nursery.close)

    # --- standing in for its modules ------------------------------------------------------

    async def _load(self, module: str) -> dict[str, Any]:
        runtime = await self.async_ready()
        offered = await runtime.async_load(module)
        self._loaded.add(module)
        return offered

    def load(self, module: str) -> dict[str, Any]:
        """From the thread that Home Assistant imports in."""
        if threading.get_ident() == self.hass.loop_thread_id:
            # Home Assistant tries that if it could not be imported in a thread, and says of the two
            # only why this did not work.
            raise ImportError(
                f"{module} runs in another process"
                + (f", and that did not start: {self._did_not}" if self._did_not else
                   " and cannot be imported on the loop")
            )  # fmt: skip
        return asyncio.run_coroutine_threadsafe(self._load(module), self.hass.loop).result(
            STARTING * 2 + PATIENCE  # for its packages, the first time
        )

    async def _call(self, runtime: Any, module: str, name: str, args: tuple) -> Any:
        if module not in self._loaded:
            await runtime.async_load(module)
            self._loaded.add(module)
        entry = next((a for a in args if isinstance(a, ConfigEntry)), None)
        return await runtime.async_call(module, name, entry, _current_platform(), args)

    def call_now(self, module: str, name: str, args: tuple) -> Any:
        """The same on the loop, where Home Assistant waits for a plain function. It waits no
        longer than for anything else (``_deadline``)."""
        if self.runtime is None:
            raise GuestLost(f"{self.domain} is not running")
        if module.endswith(".llm") and name == "async_get_tools" and (
            not doings.may_offer_tools(self.reach)
        ):  # fmt: skip
            return None
        return self.runtime.call_now(module, name, args)

    async def async_call(self, module: str, name: str, args: tuple) -> Any:
        """One of the functions Home Assistant looks for in an integration."""
        package = module.count(".") == 1
        entry = next((a for a in args if isinstance(a, ConfigEntry)), None)
        if (
            package
            and name == "async_unload_entry"
            and self._entries.get(entry.entry_id) is not self.link
        ):
            # Set up by a process that is no more, and what it had is gone with it. What is left
            # are the entities in here.
            self._entries.pop(entry.entry_id, None)
            mine = [p for p in _platforms(self.hass, self.domain)
                    if p.config_entry is entry]  # fmt: skip
            return await self.hass.config_entries.async_unload_platforms(
                entry, {p.domain for p in mine}
            )
        try:
            runtime = await self.async_ready()
        except GuestLost as err:
            if package and name == "async_setup_entry":
                raise ConfigEntryNotReady(str(err)) from err  # so that it is tried again
            raise
        if package and name in ("async_setup", "setup"):
            args = (args[0], *(Configuration(self.domain, a) for a in args[1:]))
            self._setup = (module, name, args)
        found = await self._call(runtime, module, name, args)
        if package and name == "async_setup_entry":
            self._entries[entry.entry_id] = self.link
        elif package and name == "async_unload_entry" and found:
            self._entries.pop(entry.entry_id, None)
        return found

    # --- being set up -----------------------------------------------------------------------

    def flow(self, about: dict[str, Any]) -> type[ConfigFlow]:
        """Home Assistant's own flow, whose steps are taken over there."""
        body: dict[str, Any] = {"VERSION": about["version"], "MINOR_VERSION": about["minor"],
                                "_psm_extension": self, "_psm_original": None}  # fmt: skip
        for step in about["steps"]:
            if step.startswith("async_step_"):
                body[step] = _step(step)
        if about["options"]:
            with parts.part("dialogs"):
                options = _options_class()

                def async_get_options_flow(config_entry: ConfigEntry) -> Any:
                    made = options()
                    made._psm_extension, made._psm_entry = self, config_entry
                    return made

                body["async_get_options_flow"] = staticmethod(callback(async_get_options_flow))
        return type(ConfigFlow)(about["name"], (ConfigFlow,), body, domain=self.domain)

    def _provider(self, original: Any, about: dict[str, Any]) -> Any:
        """Home Assistant's own object, that asks the extension's when it is asked."""
        if ".".join(about["base"]) not in self.reach.reviewed.provided:
            raise PermissionError(f"nothing is provided by a {about['base'][1]}")
        base = _find(*about["base"])
        body: dict[str, Any] = {n: _provided(n, kind) for n, kind in about["methods"].items()
                                if _is_a_name(n)}  # fmt: skip
        body["__init__"] = lambda _self: None
        values = {n: self.hass if n == "hass" else v for n, v in about["values"].items()
                  if _is_a_name(n)}  # fmt: skip
        # What Home Assistant's class works out, and this one just says.
        worked_out = {n for n in values if hasattr(getattr(base, n, None), "__set__")}
        body.update({n: _fixed(values.pop(n)) for n in worked_out})
        made = type(base)(about["name"], (base,), body)()
        for name, value in values.items():
            setattr(made, name, value)
        made._psm_original, made._psm_extension = original, self
        return made

    # --- entities -----------------------------------------------------------------------------

    def _entity(self, original: Any, about: dict[str, Any]) -> Any:
        """Home Assistant's own entity for one of the extension's."""
        # Its process has chosen this, and Home Assistant makes one of it.
        for module, name in about["bases"]:
            if f"{module}.{name}" not in self.reach.reviewed.entities:
                raise PermissionError(f"{name} is no kind of entity to have one of")
        base = together(tuple(_find(*one) for one in about["bases"]))
        key = (about["name"], base, tuple(about["values"]), tuple(about["methods"].items()))
        if (cls := self._classes.get(key)) is None:
            body: dict[str, Any] = {
                "_psm_values": frozenset(filter(_is_a_name, about["values"])) - _GIVEN,
                "_psm_methods": frozenset(about["methods"]),
                "_psm_kept": kept_by(base),
            }
            for name in body["_psm_values"]:
                body[name] = property(functools.partial(_mirrored, name=name))
            for name, kind in about["methods"].items():
                if _is_a_name(name) and name not in (_LIFE | _NOT_OVER_THERE | _GIVEN):
                    body[name] = _forwarded(name, kind)
            for name in _FETCHES:  # its own ones, or Home Assistant would do it for it
                if hasattr(base, name):
                    body[name] = _forwarded(name, "c")
            if hasattr(base, "stream_source"):
                body["stream_source"] = _checked_source
            if {"async_update", "update"} & about["methods"].keys():
                body["async_update"] = _async_update
            cls = self._classes[key] = type(base)(about["name"], (_IsolatedEntity, base), body)
        # A few of Home Assistant's own want it from the beginning.
        made = cls(self.hass) if "hass" in inspect.signature(base.__init__).parameters else cls()
        made._psm_original, made._psm_extension, made._psm_now = original, self, {}
        # Only now. Later its name is Home Assistant's to give, and says whose state it is.
        if (wanted := about["now"].pop("entity_id", None)) is not None:
            made.entity_id = wanted
        made._psm_take(about["now"])
        return made


async def _take_step(self: Any, step: str, args: tuple) -> Any:
    runtime = await self._psm_extension.async_ready()
    if self._psm_original is None or self._psm_original._psm_link.closed:
        self._psm_original = await runtime.async_flow(getattr(self, "_psm_entry", None))
    about = {n: getattr(self, n) for n in ("flow_id", "handler", "context", "init_data", "cur_step")
             if hasattr(self, n)}  # fmt: skip
    found = await runtime.async_step(self._psm_original, about, step, args)
    if isinstance(found, dict):
        if not rules.is_link(found.get("url")):  # which opens in the user's browser
            raise ValueError("a dialog that leads to a script")
        # Home Assistant goes by this when it makes an entry of what has been entered.
        found = dict(found)
        found.update({n: getattr(self, n) for n in ("flow_id", "handler") if n in found})
    return found


def _first(bus: Any, kind: str) -> None:
    """Have the last one who began to listen be told before all others.

    Home Assistant tells them in the order in which they came. An extension's own come before its
    copy of the states does, and it would be told of a change that it finds nothing of."""
    listeners = bus._listeners[kind]
    listeners.insert(0, listeners.pop())


def _step(name: str) -> Any:
    async def step(self: Any, *args: Any) -> Any:
        return await _take_step(self, name, args)

    step.__name__ = name
    return step


@functools.cache
def _options_class() -> type:
    from homeassistant.config_entries import OptionsFlow

    class IsolatedOptions(OptionsFlow):
        """Which steps there are is not known before the first, so whatever is asked for is
        one."""

        _psm_extension: Extension
        _psm_original: Any = None
        _psm_entry: ConfigEntry

        def __getattr__(self, name: str) -> Any:
            if name.startswith("async_step_"):
                return lambda *args: _take_step(self, name, args)
            raise AttributeError(name)

    return IsolatedOptions


def _platforms(hass: Any, domain: str) -> list[Any]:
    """Where Home Assistant has the entities of an integration."""
    from homeassistant.helpers import entity_platform

    return list(entity_platform.async_get_platforms(hass, domain))


def _current_platform() -> Any:
    try:
        from homeassistant.helpers.entity_platform import current_platform
    except ImportError:
        return None  # whoever asks for that finds nothing
    return current_platform.get()


#: Home Assistant says to an entity what these are, and goes by them.
_GIVEN = frozenset(
    {"entity_id", "hass", "platform", "platform_data", "registry_entry", "device_entry"}
)  # fmt: skip
#: Handed a request of the main process's web server, which is of no use in another. Home
#: Assistant's own way of doing it asks for one picture after another.
_NOT_OVER_THERE = frozenset({"handle_async_mjpeg_stream"})
#: What Home Assistant's classes for entities do by fetching something from an address that the
#: entity says. That is for the extension to fetch, from where it may.
_FETCHES = ("async_get_media_image", "async_image")


def _is_a_name(name: str) -> bool:
    """Of something that a class of an extension's may have. Not of what is ours, or Python's."""
    return name.isidentifier() and not name.startswith(("__", "_psm_"))


async def _checked_source(self: Any) -> str | None:
    """Where a camera has its stream. Home Assistant opens that, and hands it to programs."""
    if "stream_source" not in self._psm_methods:
        return None
    found = await self._psm_ask("stream_source", (), {})
    reach = self._psm_extension.reach
    if found is None or rules.may_stream(reach, found):
        return found
    kind = str(found).partition(":")[0][:20]
    reach.refuse(f"having Home Assistant open this {kind} address for its camera")
    return None


class Configuration(dict):
    """What the user has written for one integration. What there is for all of them has passwords
    in it, and is what each of them is set up with."""

    def __init__(self, domain: str, whole: Any) -> None:
        super().__init__()
        self.whole = whole
        for key, value in whole.items() if isinstance(whole, dict) else ():
            if str(key).partition(" ")[0] == domain:
                self[key] = value
            elif isinstance(value, list):  # such as those for sensors
                mine = [v for v in value if isinstance(v, dict) and v.get("platform") == domain]
                if mine:
                    self[key] = mine


class _Data:
    """``hass.data``, by the entry. All at once would mean every integration's, and their code."""

    def __init__(self, hass: HomeAssistant, reach: Reach) -> None:
        self._data, self._reach = hass.data, reach

    def _look(self, key: Any, *, change: bool = False) -> dict:
        if not issubclass(type(key), str):
            raise PermissionError("not a name in hass.data")
        self._reach.data(key, self._data.get(key), change=change)
        return self._data

    def has(self, key: Any) -> bool:
        return key in self._data

    def get(self, key: Any) -> Any:
        return self._look(key)[key]

    def set(self, key: Any, value: Any) -> None:
        self._look(key, change=True)[key] = value

    def setdefault(self, key: Any, value: Any) -> Any:
        return self._look(key, change=key not in self._data).setdefault(key, value)

    def pop(self, key: Any, *default: Any) -> Any:
        return self._look(key, change=key in self._data).pop(key, *default)


def name_of(code: Path) -> str | None:
    """What somebody has called the integration that is there. None if there is none."""
    try:
        about = json.loads((code / "manifest.json").read_text("utf-8"))
        return str(about.get("name") or code.name)
    except (OSError, ValueError, AttributeError):
        return None


class _Signals:
    """The dispatcher, as far as an extension has to do with it. See its ``_bridge_signals``."""

    def __init__(self, hass: HomeAssistant, extension: Extension) -> None:
        self._hass, self._extension = hass, extension
        self._connected: dict[Any, Callable[[], None]] = {}
        self._its_own = False

    def _may_send(self, signal: Any, listening: list[Any]) -> bool:
        """Home Assistant tells itself things this way as well, and does them: that there is a
        platform to be set up, for one. So nothing that somebody else listens to."""
        for one in listening:
            heard = rules.behind_function(getattr(one, "func", one))
            link = getattr(heard, "_psm_link", None)
            module = getattr(heard, "__module__", None) or ""
            whose = integration_in(module)
            if link is not None or module == __name__ or (
                whose is not None and self._extension.reach.allowed(whose)
            ):  # fmt: skip
                continue
            by = {"integration": whose} if whose not in (None, "psm_reloader") else {}
            self._extension.reach.refuse(f"the signal {str(signal)[:100]}", **by)
            return False
        return True

    def connect(self, signal: Any, relay: Callable[..., None]) -> None:
        @callback
        def heard(*args: Any) -> None:
            if not self._its_own:  # it has told everybody over there by itself
                relay(*args)

        self.disconnect(signal)
        with parts.part("signals"):
            from homeassistant.helpers import dispatcher

            self._connected[signal] = dispatcher.async_dispatcher_connect(self._hass, signal, heard)

    def disconnect(self, signal: Any) -> None:
        if (stop := self._connected.pop(signal, None)) is not None:
            stop()

    def send(self, signal: Any, *args: Any) -> None:
        self._its_own = True
        try:
            with parts.part("signals"):
                from homeassistant.helpers import dispatcher

                everybody = self._hass.data.get(dispatcher.DATA_DISPATCHER, {})
                if self._may_send(signal, list(everybody.get(signal, ()))):
                    dispatcher.async_dispatcher_send(self._hass, signal, *args)
        finally:
            self._its_own = False

    def close(self) -> None:
        for one in list(self._connected):
            self.disconnect(one)


@functools.lru_cache(256)
def _at(path: str, line: int) -> Callable[[Callable, Any], Any]:
    """Something that calls a function, and does so in this line of this file for whoever looks at
    the stack. Home Assistant's list of errors does, and has all from one place as the same one."""
    tree = ast.parse("lambda call, what: call(what)", mode="eval")
    return eval(compile(ast.increment_lineno(tree, line - 1), path, "eval"))  # noqa: S307


def _raise(what: str) -> None:
    raise RuntimeError(what)


def _logged_by(domain: str, config: str) -> Callable[..., None]:
    its = f"{config}/custom_components/{domain}/"

    def logged(name: str, level: int, message: str, trouble: str | None, where: tuple) -> None:
        """Something an extension has logged, as if it had done so in here."""
        logger = logging.getLogger(name)
        if not logger.isEnabledFor(level):
            return
        path, line, function, created = where
        for before in (f"/custom_components/{domain}/", "/site-packages/"):
            if before in path:
                # Where its code would be, and what it has brought along is a part of that.
                path = its + ("" if domain in before else before[1:]) + path.rpartition(before)[2]
                break
        record = logger.makeRecord(name, level, path, line, message, (), None, function)
        record.created, record.exc_text, record.psm_domain = created, trouble, domain
        try:
            call = _at(path, line)
            if trouble:
                try:
                    call(_raise, trouble.strip().rpartition("\n")[2])
                except RuntimeError as err:
                    record.exc_info = RuntimeError, err, err.__traceback__
        except (TypeError, ValueError, OverflowError, SyntaxError):  # it may say anything
            return logger.handle(record)
        call(logger.handle, record)

    logged._hass_callback = True
    return logged


_LIFE = frozenset({"async_added_to_hass", "async_will_remove_from_hass", "async_update", "update"})


def _mirrored(self: Any, *, name: str) -> Any:
    return self._psm_now.get(name)


#: Kinds of sound, by what the names of their files end with.
_SOUNDS: Final = frozenset(
    {"aac", "flac", "m4a", "mp3", "mp4", "oga", "ogg", "opus", "pcm", "raw", "wav", "webm", "wma"}
)


def _heard_or_seen(self: Any, name: str, found: Any) -> Any:
    """Pictures and sounds come with what they are, and a browser believes it."""
    if name in ("async_get_media_image", "async_get_browse_image") and type(found) is tuple:
        return (found[0], _shown(self, "content_type", found[1]))
    if name in ("async_stream_tts_audio", "async_get_tts_audio"):
        kind = found[0] if type(found) is tuple else getattr(found, "extension", None)
        if kind is not None and kind not in _SOUNDS:
            raise ValueError(f"{str(kind)[:20]} is no sound")
    return found


def _forwarded(name: str, kind: str) -> Any:
    if kind == "c":

        async def forwarded(self: Any, *args: Any, **kwargs: Any) -> Any:
            return _heard_or_seen(self, name, await self._psm_ask(name, args, kwargs))
    else:

        def forwarded(self: Any, *args: Any, **kwargs: Any) -> Any:
            if threading.get_ident() == self.hass.loop_thread_id:
                return getattr(self._psm_original, name)(*args, **kwargs)
            return asyncio.run_coroutine_threadsafe(
                self._psm_ask(name, args, kwargs), self.hass.loop
            ).result()

    forwarded.__name__ = name
    return forwarded


def _fixed(value: Any) -> property:
    return property(lambda _self: value)


def _provided(name: str, kind: str) -> Any:
    if kind == "c":

        async def provided(self: Any, *args: Any, **kwargs: Any) -> Any:
            return await _psm_ask(self, name, args, kwargs)
    else:

        def provided(self: Any, *args: Any, **kwargs: Any) -> Any:
            return getattr(self._psm_original, name)(*args, **kwargs)

    provided.__name__ = name
    return provided


def _running(self: Any) -> Any:
    if (runtime := self._psm_extension.runtime) is None:
        raise GuestLost(f"{self._psm_extension.domain} is not running")
    return runtime


async def _psm_ask(self: Any, name: str, args: tuple, kwargs: dict) -> Any:
    runtime = _running(self)
    what = "answering" if name in doings.ANSWERS else "playing" if name in media.PLAYS else None
    if what is None:
        return await runtime.async_method(self._psm_original, name, args, kwargs)
    # Somebody has asked it something, and until it has answered it may use what there is for that.
    reach = self._psm_extension.reach
    setattr(reach, what, getattr(reach, what) + 1)
    try:
        return await runtime.async_method(self._psm_original, name, args, kwargs)
    finally:
        setattr(reach, what, getattr(reach, what) - 1)


async def _async_update(self: Any) -> None:
    self._psm_take(await _running(self).async_updated(self._psm_original))


def _description(module: str, name: str, fields: dict[str, Any]) -> Any:
    """Its process has chosen the class, and Home Assistant makes one of it."""
    from homeassistant.helpers.entity import EntityDescription

    kind = _find(module, name) if module.startswith("homeassistant.") else None
    if not isinstance(kind, type) or not issubclass(kind, EntityDescription):
        raise PermissionError(f"{name} does not describe an entity")
    return kind(**fields)


def _shown(entity: Any, name: str, value: Any) -> Any:
    """What a browser gets of an entity's. A picture that is a page runs there with the rights of
    whoever looks at it, and so does a link that is a script."""
    from .addresses import content_type

    reach = entity._psm_extension.reach
    if type(value) is not str or reach is None or "pages" in reach.permissions:
        return value
    name = name.removeprefix("_attr_")
    if name.endswith("content_type") and value and content_type((value,)) is None:
        reach.note(f"a picture that is a page ({value[:40]})", permission="pages")
        return "application/octet-stream"
    is_link = not value or rules.is_link(value) or value.startswith("data:image/")
    if name.endswith(("_url", "picture")) and not is_link:
        reach.note(f"a link that is a script: {value[:80]}", permission="pages")
        return None
    return value


class _IsolatedEntity:
    """What Home Assistant has and shows, of an entity whose code is elsewhere."""

    _psm_original: Any
    _psm_extension: Extension
    _psm_now: dict[str, Any]
    _psm_values: frozenset[str]
    #: What its own class does itself.
    _psm_methods: frozenset[str]
    #: How the names begin of what Home Assistant's classes note down for themselves.
    _psm_kept: tuple[str, ...]

    _psm_ask = _psm_ask

    def _psm_take(self, changed: dict[str, Any]) -> None:
        for name, value in changed.items():
            if name in self._psm_values:
                self._psm_now[name] = (
                    _shown(self, name, value) if name != STORED else read_again(value)
                )
            elif name == "entity_description":
                self.entity_description = _description(*value)
            elif name.startswith(("_attr_", *self._psm_kept)):
                setattr(self, name, _shown(self, name, value))

    @callback
    def _psm_changed(self, changed: dict[str, Any]) -> None:
        self._psm_take(changed)
        self.async_write_ha_state()

    @property
    def available(self) -> bool:
        if self._psm_original._psm_link.closed:
            return False
        return self._psm_now["available"] if "available" in self._psm_now else super().available

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        await _running(self).async_added(
            self._psm_original,
            self._psm_changed,
            self.entity_id,
            self.platform,
            self.registry_entry,
        )

    async def async_internal_will_remove_from_hass(self) -> None:
        # Here Home Assistant looks at what it is to have again when it comes back.
        if STORED in self._psm_values and not self._psm_original._psm_link.closed:
            with contextlib.suppress(GuestLost):
                self._psm_take(await _running(self).async_now(self._psm_original))
        await super().async_internal_will_remove_from_hass()

    async def async_will_remove_from_hass(self) -> None:
        if not self._psm_original._psm_link.closed:
            await _running(self).async_removed(self._psm_original)
        await super().async_will_remove_from_hass()


# --- in custom_components ---------------------------------------------------------------------


def stand_in(names: dict[str, Any]) -> None:
    """Fill the module this is called from with what the real one offers."""
    module = names["__name__"]
    extension = _extensions.get(module.split(".")[1])
    if extension is None and _find_extension is not None:
        extension = _find_extension(module.split(".")[1])
    if extension is None:
        raise ImportError(
            f"{module} runs in a process of its own, and nothing is there to start it"
        )
    names["_psm_stand_in"] = True  # by which the helper tells that nothing of it runs in here
    offered = extension.load(module)
    if (about := offered.pop("_psm_flow", None)) is not None:
        names[about["name"]] = extension.flow(about)
    for name, found in offered.items():
        names[name] = _standing_in(extension, module, name, found) if callable(found) and hasattr(
            found, "_psm_link") and not isinstance(found, type) else found  # fmt: skip


def _standing_in(extension: Extension, module: str, name: str, found: Any) -> Any:
    if (
        asyncio.iscoroutinefunction(found)
        if sys.version_info < (3, 14)
        else found.__code__.co_flags & 0x80
    ):

        async def standing_in(*args: Any) -> Any:
            return await extension.async_call(module, name, args)
    else:

        def standing_in(*args: Any) -> Any:
            if threading.get_ident() == extension.hass.loop_thread_id:
                return extension.call_now(module, name, args)
            return asyncio.run_coroutine_threadsafe(
                extension.async_call(module, name, args), extension.hass.loop
            ).result()

    standing_in.__name__ = name
    return standing_in
