"""The extension's own web endpoints.

The worker has a web server of its own, so a request there is a real one, and an answer can be a
file, a stream or a websocket. It listens where only Home Assistant can reach it. Home Assistant has
the address everybody knows, checks who is asking, and passes the bytes on in both directions."""

from __future__ import annotations

import asyncio
import contextlib
import os
import secrets
from collections.abc import Callable
from pathlib import Path
from typing import Any, Final

import aiohttp
from aiohttp import web

from .addresses import asked_with, content_type, headers, is_taken
from .parts import part
from .rooms import the_socket

#: Between the two servers only. Taken out of whatever comes from outside.
_SECRET: Final = "X-PSM-Secret"  # noqa: S105 - the name of the header
_USER: Final = "X-PSM-User"
_PEER: Final = "X-PSM-Peer"
_SIGNED_IN: Final = "X-PSM-Signed-In"
_AUTHENTICATED: Final = "ha_authenticated"  # Home Assistant's name for it
_HOP: Final = frozenset(
    {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization", "te", "trailer",
     "transfer-encoding", "upgrade", "host", "authorization", _SECRET.lower(), _USER.lower(),
     _PEER.lower(), _SIGNED_IN.lower()}
)  # fmt: skip
#: What Home Assistant's server has unpacked on the way in is neither packed any more nor that long.
_PACKED: Final = frozenset({"content-encoding", "content-length"})
_METHODS: Final = ("get", "post", "put", "patch", "delete", "head", "options")


class Front:
    """In Home Assistant: the addresses, and the way through."""

    def __init__(
        self, hass: Any, socket_path: str, pages: Callable[[], bool] = lambda: False,
        refuse: Callable[..., Any] = lambda *_a, **_k: None, domain: str = "",
    ) -> None:  # fmt: skip
        self._hass, self._path, self.domain = hass, socket_path, domain
        #: Whether it may show pages, and whom to tell if it wants to and may not.
        self._pages, self._refuse = pages, refuse
        self.secret = secrets.token_hex(32)
        self._routes: set[tuple[str, str]] = set()
        self._session: aiohttp.ClientSession | None = None
        self._socket: int | None = None

    @property
    def paths(self) -> set[str]:
        """The addresses that it has asked for."""
        return {url for url, _method in self._routes}

    def moved(self, socket_path: str) -> None:
        """Another process has taken over, and the addresses stay what they are."""
        self._path = socket_path
        self.close()

    def close(self) -> None:
        session, self._session = self._session, None
        if session is not None:
            self._hass.async_create_task(session.close())
        socket, self._socket = self._socket, None
        if socket is not None:
            os.close(socket)

    def _through(self) -> aiohttp.ClientSession:
        if self._session is None:
            try:
                self._socket = the_socket(self._path)
            except OSError as err:
                raise aiohttp.ClientConnectionError(str(err)) from err
            self._session = aiohttp.ClientSession(
                connector=aiohttp.UnixConnector(f"/proc/self/fd/{self._socket}"),
                auto_decompress=False,
                timeout=aiohttp.ClientTimeout(total=None, connect=5),
            )  # fmt: skip
        return self._session

    async def async_user(self, ident: str) -> Any:
        return await self._hass.auth.async_get_user(ident)

    def offer(
        self, urls: list[str], name: str, requires_auth: bool, cors: bool, methods: list[str]
    ) -> None:
        """Answer at these addresses. Those there already are left alone: a second route for the
        same one would never be reached."""
        new = [
            m for m in methods if m in _METHODS and any((u, m) not in self._routes for u in urls)
        ]
        if not new:
            return
        for url in urls:
            if url not in self.paths and is_taken(self._hass, url, self.domain, self.paths):
                raise self._refuse(f"answering at {url[:120]}, where somebody else does")
        self._routes.update((u, m) for u in urls for m in new)

        async def passed_on(_view: Any, request: web.Request, **_match: str) -> web.StreamResponse:
            return await self._pass(request)

        body: dict[str, Any] = {
            "url": urls[0], "extra_urls": urls[1:], "name": name, "requires_auth": requires_auth,
            "cors_allowed": cors, **dict.fromkeys(new, passed_on),
        }  # fmt: skip
        with part("web"):
            self._hass.http.register_view(type("IsolatedView", (view_class(),), body))

    async def _pass(self, request: web.Request) -> web.StreamResponse:
        pages = self._pages()
        asked = {
            k: v for k, v in asked_with(request.headers, pages).items()
            if k.lower() not in (_HOP | _PACKED if request._message.compression else _HOP)
        }  # fmt: skip
        asked[_SECRET] = self.secret
        if (user := request.get("hass_user")) is not None:
            asked[_USER] = user.id
        asked[_PEER] = request.remote or ""
        if request.get(_AUTHENTICATED) is True:
            asked[_SIGNED_IN] = "1"
        address = f"http://extension{request.rel_url.raw_path_qs}"
        if request.headers.get("Upgrade", "").lower() == "websocket":
            return await self._pass_websocket(request, address, asked)
        try:
            async with self._through().request(
                request.method, address, headers=asked, allow_redirects=False,
                data=request.content if request.body_exists else None,
            ) as answer:  # fmt: skip
                said = answer.headers.getall("Content-Type", [])
                if not pages and (kind := content_type(said)) is None:
                    self._refuse(f"a page or script at {request.path[:120]} "
                                 f"({', '.join(said)[:60]})", permission="pages")  # fmt: skip
                    raise web.HTTPForbidden(text="This extension may not show pages")
                response = web.StreamResponse(status=answer.status, reason=answer.reason)
                for key, value in headers(answer.headers, None if pages else kind):
                    if key.lower() not in _HOP:
                        response.headers.add(key, value)
                await response.prepare(request)
                async for piece in answer.content.iter_any():
                    await response.write(piece)
                await response.write_eof()
                return response
        except aiohttp.ClientConnectionError as err:
            raise web.HTTPServiceUnavailable(text="The extension is not running") from err

    async def _pass_websocket(
        self, request: web.Request, address: str, asked: dict
    ) -> web.WebSocketResponse:
        asked = {k: v for k, v in asked.items() if not k.lower().startswith("sec-websocket")}
        async with self._through().ws_connect(address, headers=asked) as there:
            here = web.WebSocketResponse()
            await here.prepare(request)

            async def pump(source: Any, target: Any) -> None:
                async for message in source:
                    if message.type is aiohttp.WSMsgType.TEXT:
                        await target.send_str(message.data)
                    elif message.type is aiohttp.WSMsgType.BINARY:
                        await target.send_bytes(message.data)

            pumps = [
                asyncio.ensure_future(pump(here, there)),
                asyncio.ensure_future(pump(there, here)),
            ]
            await asyncio.wait(pumps, return_when=asyncio.FIRST_COMPLETED)
            for one in pumps:
                one.cancel()
                with contextlib.suppress(asyncio.CancelledError, ConnectionError):
                    await one
            await here.close()
            return here


def view_class() -> type:
    """What Home Assistant has its views made of, wherever that is."""
    try:
        from homeassistant.helpers.http import HomeAssistantView
    except ImportError:
        from homeassistant.components.http import HomeAssistantView
    return HomeAssistantView


_CACHED: Final = {"Cache-Control": "public, max-age=2678400"}  # as Home Assistant has it


class _Files:
    """A file, or all those below a folder. To be made a view of."""

    requires_auth = False
    path: Path
    headers: dict[str, str]

    async def get(self, _request: web.Request, path: str = "") -> web.StreamResponse:
        found = (self.path / path).resolve() if path else self.path
        if path and not found.is_relative_to(self.path.resolve()):
            raise web.HTTPForbidden
        if not found.is_file():
            raise web.HTTPNotFound
        return web.FileResponse(found, headers=self.headers)

    head = get


class Back:
    """In the worker: what ``hass.http`` is there."""

    def __init__(self, hass: Any, front: Any, there: Any) -> None:
        self._hass, self._front, self._there = hass, front, there
        self._secret = front.secret
        self.app = web.Application(middlewares=[self._who], client_max_size=16 << 20)
        self.app["hass"] = hass
        with contextlib.suppress(ImportError):
            from homeassistant.helpers.http import KEY_HASS

            self.app[KEY_HASS] = hass
        self._runner: web.AppRunner | None = None

    async def async_listen(self, path: str) -> None:
        self.app._router.freeze = lambda: None  # views come later, as they do in Home Assistant
        self._runner = web.AppRunner(self.app, access_log=None)
        await self._runner.setup()
        await web.UnixSite(self._runner, path).start()

    @web.middleware
    async def _who(self, request: web.Request, handler: Any) -> web.StreamResponse:
        if not secrets.compare_digest(request.headers.get(_SECRET, ""), self._secret):
            raise web.HTTPForbidden
        # As Home Assistant found it. That it let somebody through says nothing: a view may ask
        # for no sign-in and look for itself, and then it has to see the truth.
        request[_AUTHENTICATED] = _SIGNED_IN in request.headers
        if (ident := request.headers.get(_USER)) is not None:
            request["hass_user"] = await self._front.async_user(ident)
        if peer := request.headers.get(_PEER):
            # Who is asking, and not the socket between the two of us, which has no address.
            with contextlib.suppress(AttributeError):
                request.transport._extra["peername"] = (peer, 0)
            request._transport_peername = (peer, 0)
        return await handler(request)

    def register_view(self, view: Any) -> None:
        view = view() if isinstance(view, type) else view
        view.register(self._hass, self.app, self.app.router)
        self._front.offer(
            [view.url, *view.extra_urls], view.name, view.requires_auth, view.cors_allowed,
            [m for m in _METHODS if hasattr(view, m)],
        )  # fmt: skip

    async def async_register_static_paths(self, configs: list[Any]) -> None:
        """Files, which are read here and not by Home Assistant, for that could read any."""
        for one in configs:
            url, path = one.url_path.rstrip("/") or "/", Path(one.path)
            sent_with = dict(_CACHED) if one.cache_headers else {}
            if await self._hass.async_add_executor_job(path.is_dir):
                url = f"{url}/{{path:.+}}"
            view = type("Files", (_Files, view_class()), {"url": url, "name": f"files:{url}"})()
            view.path, view.headers = path, sent_with
            self.register_view(view)

    def __getattr__(self, name: str) -> Any:
        """Anything else is Home Assistant's to know."""
        return getattr(self._there, name)
