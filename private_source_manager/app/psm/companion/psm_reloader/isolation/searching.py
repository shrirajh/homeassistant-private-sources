"""Looking for devices in the network, for an extension that has Home Assistant do it.

They say who they are by mDNS. There is one instance of ``zeroconf`` for all, in Home Assistant, and
extensions are to use that one. They give it to classes of that library that are compiled and want
the real thing, its memory of what it has heard and all, and what they have is a proxy.

So the search is where that instance is, and what it finds is told. An extension uses the same
classes as ever. If one is given an instance of the extension's own, it does what it always has.

What that instance has for threads waits for its loop or for another thread. That is done over here
as well, where nobody but the extension has to wait."""

from __future__ import annotations

import asyncio
import enum
import queue
import threading
from collections.abc import Callable
from typing import Any, Final

from .link import is_remote

_INFOS: Final = ("ServiceInfo", "AsyncServiceInfo")

# ---------------------------------------------------------------- in Home Assistant --


class Search:
    def __init__(self, hass: Any) -> None:
        self._hass = hass

    def shared(self) -> Any:
        """The instance for all. Nothing if Home Assistant does not use any."""
        if "zeroconf" not in self._hass.config.components:
            return None
        from homeassistant.components.zeroconf import async_get_async_zeroconf

        return async_get_async_zeroconf(self._hass).zeroconf

    def begin(self, zc: Any, types: list[str], question: Any, found: Any) -> Callable[[], None]:
        """Answers with what ends it."""
        from zeroconf.asyncio import AsyncServiceBrowser

        def heard(zeroconf: Any, service_type: str, name: str, state_change: Any) -> None:
            found(service_type, name, state_change)

        browser = AsyncServiceBrowser(
            _real(zc), _plain(list(types)), handlers=[heard], question_type=_plain(question)
        )

        def end() -> None:
            self._hass.async_create_background_task(browser.async_cancel(), "psm-search-ends")

        end._hass_callback = True  # type: ignore[attr-defined]
        return end

    async def async_ask(
        self, zc: Any, about: Any, timeout: float, question: Any = None
    ) -> tuple | None:
        """What a service says of itself. Nothing if it does not, or not in time."""
        from zeroconf.asyncio import AsyncServiceInfo

        _plain((timeout, question))
        info = AsyncServiceInfo(*_named(about))
        return about_it(info) if await info.async_request(_real(zc), timeout, question) else None

    def known(self, zc: Any, about: Any) -> tuple | None:
        """The same, of what has been heard already."""
        from zeroconf.asyncio import AsyncServiceInfo

        info = AsyncServiceInfo(*_named(about))
        return about_it(info) if info.load_from_cache(_real(zc)) else None


for _at_once in (Search.shared, Search.begin, Search.known):
    _at_once._hass_callback = True  # type: ignore[attr-defined]


def _real(zc: Any) -> Any:
    from zeroconf import Zeroconf

    if not isinstance(zc, Zeroconf) or is_remote(zc):
        raise PermissionError("This is no instance of Home Assistant's to search with")
    return zc


def _named(about: Any) -> tuple[str, str]:
    if not is_info(type(about)):
        raise PermissionError("This says nothing of a service")
    return about.type, about.name


def _plain(value: Any) -> Any:
    """Nothing in there is something of the extension's that the library would come back for. By
    what it is, for that may say of itself that it is a text."""
    for one in value if isinstance(value, (tuple, list)) else (value,):
        if one is not None and not issubclass(type(one), (str, bytes, int, float, enum.Enum)):
            raise PermissionError(f"A {type(one).__name__} says nothing of a service")
    return value


# ----------------------------------------------------------------- over the boundary --


def is_info(cls: type) -> bool:
    return cls.__name__ in _INFOS and cls.__module__.partition(".")[0] == "zeroconf"


def about_it(info: Any) -> tuple:
    from zeroconf import IPVersion

    return (
        info.type, info.name, info.port, info.weight, info.priority, info.text, info.server,
        info.host_ttl, info.other_ttl, info.parsed_scoped_addresses(IPVersion.All),
        info.interface_index,
    )  # fmt: skip


def take_info(value: Any, _known: type) -> tuple:
    return about_it(value)


def make_info(cls: type, *parts: Any) -> Any:
    *plain, addresses, interface = parts
    _plain((*plain, *addresses, interface))
    made = cls(parts[0], parts[1])
    _fill(cls, made, parts)
    return made


def _fill(cls: Any, info: Any, parts: tuple) -> None:
    *plain, addresses, interface = parts
    cls.__init__(info, *plain, addresses=addresses, interface_index=interface)


# --------------------------------------------------------------- in the extension's --


def share(zeroconf: Any, runtime: Callable[[], Any]) -> None:
    """Have the classes of ``zeroconf`` go by what Home Assistant finds, as soon as it is loaded."""
    asked, original = zeroconf.ServiceBrowser, zeroconf.Zeroconf

    class ServiceBrowser(asked):
        """Tells of what is found in a thread of its own."""

        def __init__(self, zc: Any, type_: Any, *args: Any, **more: Any) -> None:
            if not is_remote(zc):
                super().__init__(zc, type_, *args, **more)
                return
            threading.Thread.__init__(self, daemon=True, name="zeroconf-ServiceBrowser")
            self.queue: queue.SimpleQueue = queue.SimpleQueue()
            self._psm_end = _begin(self, runtime(), zc, type_, self.queue.put, *args, **more)
            self.start()

        def cancel(self) -> None:
            if (end := getattr(self, "_psm_end", None)) is None:
                super().cancel()
                return
            self.done = True
            end()
            self.queue.put(None)
            # It may be waiting for the loop, or be the one that calls this.
            if threading.get_ident() not in (runtime().hass.loop._thread_id, self.ident):
                self.join()

    def shared(cls: type, *_args: Any, **_more: Any) -> Any:
        """As in Home Assistant: whoever makes one of his own is given that of all."""
        found = runtime().search.shared() if cls is original and runtime() is not None else None
        return found if found is not None else object.__new__(cls)

    zeroconf.ServiceBrowser = _instead(ServiceBrowser, asked)
    zeroconf.ServiceInfo = _asks_there(zeroconf.ServiceInfo, runtime)
    original.__new__ = shared


def share_async(module: Any, runtime: Callable[[], Any]) -> None:
    """The same for ``zeroconf.asyncio``."""
    asked = module.AsyncServiceBrowser

    class AsyncServiceBrowser(asked):
        """Tells of what is found in the loop."""

        def __init__(self, zeroconf: Any, type_: Any, *args: Any, **more: Any) -> None:
            if is_remote(zeroconf):
                tell = self._fire_service_state_changed_event
                self._psm_end = _begin(self, runtime(), zeroconf, type_, tell, *args, **more)
            else:
                super().__init__(zeroconf, type_, *args, **more)

        async def async_cancel(self) -> None:
            if (end := getattr(self, "_psm_end", None)) is None:
                await super().async_cancel()
            elif not self.done:
                self.done = True
                end()

    module.AsyncServiceBrowser = _instead(AsyncServiceBrowser, asked)
    module.AsyncServiceInfo = _asks_there(module.AsyncServiceInfo, runtime)


def _instead(ours: type, theirs: type) -> type:
    """By the same name, for that is what it goes by over there."""
    ours.__module__, ours.__qualname__ = theirs.__module__, theirs.__qualname__
    ours.__name__ = theirs.__name__
    return ours


def _begin(
    browser: Any, runtime: Any, zc: Any, type_: Any, tell: Callable, handlers: Any = None,
    listener: Any = None, addr: Any = None, port: int = 5353, delay: int = 10000,
    question_type: Any = None,
) -> Callable[[], None]:  # fmt: skip
    """What the constructor does, but for the search. ``addr`` and what is after that say how to
    ask, and there everybody's questions are asked together."""
    from zeroconf import ServiceStateChange, service_type_name
    from zeroconf._services import Signal

    if not handlers and listener is None:
        raise AssertionError("You need to specify at least one handler")
    types = set(type_ if isinstance(type_, list) else [type_])
    for one in types:
        service_type_name(one, strict=False)
    if hasattr(handlers, "add_service"):
        handlers, listener = None, handlers
    browser.zc, browser.types, browser.done = zc, types, False
    browser._service_state_changed = Signal()
    for handler in handlers or ():
        browser.service_state_changed.register_handler(handler)
    if listener is not None:
        does = {
            ServiceStateChange.Added: "add_service", ServiceStateChange.Removed: "remove_service",
            ServiceStateChange.Updated: "update_service",
        }  # fmt: skip

        def dispatch(zeroconf: Any, service_type: str, name: str, state_change: Any) -> None:
            if (does_it := getattr(listener, does[state_change], None)) is not None:
                does_it(zeroconf, service_type, name)

        browser.service_state_changed.register_handler(dispatch)

    def found(service_type: str, name: str, change: Any) -> None:
        if not browser.done:
            tell(((name, service_type), change))

    found._hass_callback = True  # type: ignore[attr-defined]
    return runtime.search.begin(zc, sorted(types), question_type, found)


def _of_the_instance(runtime: Callable[[], Any]) -> dict[str, Callable]:
    """What it can do, and is not to do itself. By the names and with the arguments that it has."""
    listening: dict[Any, Any] = {}

    def add_service_listener(zc: Any, type_: str, listener: Any) -> None:
        import zeroconf

        remove_service_listener(zc, listener)
        listening[listener] = zeroconf.ServiceBrowser(zc, type_, listener)

    def remove_service_listener(_zc: Any, listener: Any) -> None:
        if (browser := listening.pop(listener, None)) is not None:
            browser.cancel()

    def remove_all_service_listeners(zc: Any) -> None:
        for listener in list(listening):
            remove_service_listener(zc, listener)

    def get_service_info(
        zc: Any, type_: str, name: str, timeout: int = 3000, question_type: Any = None
    ) -> Any:
        import zeroconf

        info = zeroconf.ServiceInfo(type_, name)
        return info if info.request(zc, timeout, question_type) else None

    def waiting(name: str) -> Callable:
        def wait(zc: Any, *args: Any, **more: Any) -> None:
            async def done() -> None:
                await (await getattr(zc, f"async_{name}")(*args, **more))

            _wait_for(runtime(), done(), 3000)

        return wait

    names = ("register_service", "unregister_service", "update_service")
    return {
        "add_service_listener": add_service_listener,
        "remove_service_listener": remove_service_listener,
        "remove_all_service_listeners": remove_all_service_listeners,
        "get_service_info": get_service_info, **{n: waiting(n) for n in names},
    }  # fmt: skip


def _of_the_async_one() -> dict[str, Callable]:
    listening: dict[Any, Any] = {}

    async def async_add_service_listener(aio: Any, type_: str, listener: Any) -> None:
        from zeroconf import asyncio as module

        await async_remove_service_listener(aio, listener)
        listening[listener] = module.AsyncServiceBrowser(aio.zeroconf, type_, listener)

    async def async_remove_service_listener(_aio: Any, listener: Any) -> None:
        if (browser := listening.pop(listener, None)) is not None:
            await browser.async_cancel()

    async def async_remove_all_service_listeners(aio: Any) -> None:
        for listener in list(listening):
            await async_remove_service_listener(aio, listener)

    return {f.__name__: f for f in (async_add_service_listener, async_remove_service_listener,
                                    async_remove_all_service_listeners)}  # fmt: skip


def done_here(runtime: Callable[[], Any]) -> dict[tuple[str, str], dict[str, Callable]]:
    return {
        ("zeroconf._core", "Zeroconf"): _of_the_instance(runtime),
        ("zeroconf.asyncio", "AsyncZeroconf"): _of_the_async_one(),
    }


#: What Home Assistant's own gives a loop that has a lot to do.
_LONGER: Final = 10.0


def _wait_for(runtime: Any, what: Any, timeout: float) -> Any:
    """From a thread, as in Home Assistant."""
    from zeroconf import EventLoopBlocked

    loop = runtime.hass.loop
    if threading.get_ident() == loop._thread_id:
        what.close()
        raise RuntimeError("Use AsyncServiceInfo.async_request from the event loop")
    waiting = asyncio.run_coroutine_threadsafe(what, loop)
    try:
        return waiting.result(timeout / 1000 + _LONGER)
    except TimeoutError as err:
        waiting.cancel()
        raise EventLoopBlocked from err


def _asks_there(theirs: Any, runtime: Callable[[], Any]) -> type:
    class Info(theirs):
        async def async_request(
            self, zc: Any, timeout: float, question_type: Any = None, *args: Any, **more: Any
        ) -> bool:
            if not is_remote(zc):
                return await super().async_request(zc, timeout, question_type, *args, **more)
            found = await runtime().search.async_ask(zc, self, timeout, question_type)
            return self._psm_take(found)

        def request(self, zc: Any, timeout: float, *args: Any, **more: Any) -> bool:
            if not is_remote(zc):
                return super().request(zc, timeout, *args, **more)
            asked = self.async_request(zc, timeout, *args, **more)
            return _wait_for(runtime(), asked, timeout)

        def load_from_cache(self, zc: Any, now: float | None = None) -> bool:
            if not is_remote(zc):
                return super().load_from_cache(zc, now)
            return self._psm_take(runtime().search.known(zc, self))

        def _psm_take(self, found: tuple | None) -> bool:
            if found is not None:
                _fill(theirs, self, found)
            return found is not None

    return _instead(Info, theirs)
