"""The way through to an extension's own web endpoints: what it is told about who is asking."""

from __future__ import annotations

import gzip
import re
import zlib
from pathlib import Path
from types import SimpleNamespace
from typing import ClassVar

import pytest

pytest.importorskip("homeassistant")

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from homeassistant.helpers.http import HomeAssistantView
from isolation.addresses import API, is_taken
from isolation.web import Back, Front


class Asks(HomeAssistantView):
    """Asks Home Assistant for no sign-in, and looks for itself, as some libraries do."""

    url, name, requires_auth = "/api/x/open", "x:open", False

    async def get(self, request: web.Request) -> web.Response:
        user = request.get("hass_user")
        return self.json(
            {
                "signed in": request["ha_authenticated"],
                "user": user and user.id,
                "from": request.remote,
                "peer": request.transport.get_extra_info("peername")[0],
                "secrets": [h for h in request.headers if h.lower().startswith("x-psm")],
            }
        )


class Shows(HomeAssistantView):
    """Whatever the test wants, as an extension could answer that writes to the socket itself."""

    url, name, requires_auth = "/api/x/shows", "x:shows", False
    now: ClassVar[list[tuple[str, str]]] = []
    asked: ClassVar[dict[str, str]] = {}

    async def get(self, request: web.Request) -> web.Response:
        Shows.asked = dict(request.headers)
        answer = web.StreamResponse()
        answer.headers.extend(self.now)
        await answer.prepare(request)
        await answer.write(b"<script>alert(1)</script>")
        return answer


class Closed(HomeAssistantView):
    url, name = "/api/x/closed", "x:closed"
    asked: ClassVar[dict[str, str]] = {}

    async def post(self, request: web.Request) -> web.Response:
        Closed.asked = dict(request.headers)
        return web.Response(body=(await request.read())[::-1])


refused: list = []
may: set[str] = set()


@pytest.fixture
async def page(tmp_path):
    """Home Assistant's server in front, where the header Signed-In stands for signing in."""

    @web.middleware
    async def sign_in(request: web.Request, handler):
        request["ha_authenticated"] = "Signed-In" in request.headers
        if request["ha_authenticated"]:
            request["hass_user"] = SimpleNamespace(id="somebody")
        return await handler(request)

    app = web.Application(middlewares=[sign_in])

    async def user(ident: str):
        return SimpleNamespace(id=ident)

    hass = SimpleNamespace(
        is_stopping=False, auth=SimpleNamespace(async_get_user=user), data={},
        http=SimpleNamespace(
            app=app, register_view=lambda view: view().register(hass, app, app.router)),
    )  # fmt: skip
    refused.clear(), may.clear()

    def refuse(what: str, **by: str) -> PermissionError:
        refused.append((what, by))
        return PermissionError(what)

    front = Front(hass, str(tmp_path / "w"), lambda: "pages" in may, refuse, "x")
    back = Back(hass, front, None)
    await back.async_listen(str(tmp_path / "w"))
    back.register_view(Asks)
    back.register_view(Closed)
    back.register_view(Shows)
    async with TestClient(TestServer(app)) as client:
        yield client
        await front._through().close()
        await back._runner.cleanup()


@pytest.mark.asyncio
async def test_it_is_told_the_truth_about_who_is_asking(page) -> None:
    nobody = await (await page.get("/api/x/open")).json()
    assert (nobody["signed in"], nobody["user"]) == (False, None)
    assert nobody["from"] == nobody["peer"] == "127.0.0.1"
    somebody = await (await page.get("/api/x/open", headers={"Signed-In": "1"})).json()
    assert (somebody["signed in"], somebody["user"]) == (True, "somebody")


@pytest.mark.asyncio
async def test_nobody_can_pretend_from_outside(page) -> None:
    pretending = {"X-PSM-Signed-In": "1", "x-psm-user": "admin", "X-PSM-Peer": "10.0.0.1"}
    told = await (await page.get("/api/x/open", headers=pretending)).json()
    assert (told["signed in"], told["user"], told["from"]) == (False, None, "127.0.0.1")


@pytest.mark.asyncio
async def test_what_needs_signing_in_needs_it(page) -> None:
    assert (await page.post("/api/x/closed", data=b"abc")).status == 401
    pretending = {"X-PSM-Signed-In": "1"}
    assert (await page.post("/api/x/closed", data=b"abc", headers=pretending)).status == 401
    large = bytes(range(256)) * 4000
    answer = await page.post("/api/x/closed", data=large, headers={"Signed-In": "1"})
    assert answer.status == 200 and await answer.read() == large[::-1]


@pytest.mark.parametrize(("how", "packed"), [
    ("gzip", gzip.compress), ("GZIP", gzip.compress), ("deflate", zlib.compress),
])  # fmt: skip
@pytest.mark.asyncio
async def test_what_comes_packed_arrives_as_it_was(page, how, packed) -> None:
    """Home Assistant's server unpacks it, and then it is neither packed nor as long as it says."""
    text = b"a word or two, " * 20_000
    with_it = {"Signed-In": "1", "Content-Encoding": how}
    answer = await page.post("/api/x/closed", data=packed(text), headers=with_it)
    assert answer.status == 200 and await answer.read() == text[::-1]
    assert not {"Content-Encoding", "Content-Length"} & Closed.asked.keys()


@pytest.mark.asyncio
async def test_what_the_server_does_not_unpack_says_so_still(page) -> None:
    with_it = {"Signed-In": "1", "Content-Encoding": "aes128gcm"}
    answer = await page.post("/api/x/closed", data=b"abc", headers=with_it)
    assert answer.status == 200 and await answer.read() == b"cba"
    assert Closed.asked["Content-Encoding"] == "aes128gcm"


@pytest.mark.asyncio
async def test_nobody_gets_in_by_the_back_door(tmp_path, page) -> None:
    import aiohttp

    through = aiohttp.UnixConnector(str(tmp_path / "w"))
    async with (
        aiohttp.ClientSession(connector=through) as session,
        session.get("http://extension/api/x/open") as answer,
    ):
        assert answer.status == 403


@pytest.mark.parametrize("said", [
    ["text/html"], ["Text/HTML; charset=utf-8"], ["image/svg+xml"], ["text/javascript"],
    ["application/xhtml+xml"], ["text/css"], ["application/wasm"], ["x/y"],
    # What browsers make of these is not what they seem to say.
    ["text/plain", "text/html"], ["image/png, text/html"], ["image/png;a=,text/html"], ["image/"],
    ["image/png;a=\"b,text/html"], ["image/png text/html"], [""], ["*/*"],
])  # fmt: skip
@pytest.mark.asyncio
async def test_there_is_no_page_without_permission(page, said) -> None:
    Shows.now = [("Content-Type", one) for one in said]
    answer = await page.get("/api/x/shows")
    assert answer.status == 403 and "script" not in await answer.text()
    assert [by for _what, by in refused] == [{"permission": "pages"}]
    assert "/api/x/shows" in refused[0][0]
    may.add("pages")
    answer = await page.get("/api/x/shows")
    assert answer.status == 200 and answer.headers.getall("Content-Type") == said


@pytest.mark.asyncio
async def test_what_is_no_page_is_not_taken_for_one(page) -> None:
    Shows.now = [
        ("Content-Type", "multipart/x-mixed-replace; boundary=frame"), ("Set-Cookie", "a=b"),
        ("Service-Worker-Allowed", "/"), ("Clear-Site-Data", "*"), ("Refresh", "0;url=//x.test"),
        ("Alt-Svc", "h2=x.test"), ("Link", "</a.js>;rel=preload"), ("X-Of-Its-Own", "1"),
        ("X-Accel-Redirect", "/secret"), ("X-Content-Type-Options", "no"), ("Etag", "1"),
        ("Content-Security-Policy", "default-src *"),
    ]  # fmt: skip
    answer = await page.get("/api/x/shows", headers={
        "Cookie": "a=b", "Cf-Access-Jwt-Assertion": "x", "X-Mine": "1"})  # fmt: skip
    said = {k: answer.headers.getall(k) for k in answer.headers}
    said = {k: v for k, v in said.items() if k not in ("Date", "Transfer-Encoding", "Server")}
    assert said == {
        "Content-Type": ["multipart/x-mixed-replace; boundary=frame"],
        "X-Content-Type-Options": ["nosniff"], "X-Of-Its-Own": ["1"], "Etag": ["1"],
        "Content-Security-Policy": ["sandbox; default-src 'none'"],
    }  # fmt: skip
    assert "X-Mine" in Shows.asked
    assert not {"Cookie", "Cf-Access-Jwt-Assertion"} & Shows.asked.keys()
    # One that may show pages could do all of that anyway, besides what is for a proxy.
    may.add("pages")
    answer = await page.get("/api/x/shows", headers={"Cookie": "a=b"})
    assert answer.headers["Set-Cookie"] == "a=b" and "X-Accel-Redirect" not in answer.headers
    assert Shows.asked["Cookie"] == "a=b"


@pytest.mark.asyncio
async def test_nobody_elses_address_is_to_be_had(page) -> None:
    async def there(_request) -> None: ...

    router = web.Application().router
    router.add_get("/api/friend/{what}", there), router.add_get("/cards", there)
    router.add_resource("/api/files/{path:.+}")
    hass = SimpleNamespace(
        data={"custom_components": {"stranger": 1, "x": 1}},
        http=SimpleNamespace(app=SimpleNamespace(router=router)),
    )
    for url in ("/", "", "/local/x.js", "/frontend_latest/core.js", "/lovelace", "/auth/token",
                "/api", "/api/", "/api/{x}", "/api/states/{x}", "/api/camera_proxy/{entity_id}",
                "/api/hassio/x", "/api/stranger/x", "/api/friend/{other}", "/api/friend/known", "/api/tts_proxy/x",
                "/cards", "/cards/mine.js", "/service_worker.js", "api/x", "//x", "/%61pi/states",
                "/api/webhook/{x}", "/.well-known/x", "/{path:.+}"):  # fmt: skip
        assert is_taken(hass, url, "x"), url
    assert is_taken(hass, "/api/friend/of/mine", "x") is False, "that has one part more"
    for url in ("/api/x", "/api/x/{y}", "/x/page", "/api/fancy/things", "/fancy_files/{path:.+}"):
        assert not is_taken(hass, url, "x"), url
    # Those that it has already are no reason to have no more.
    router.add_get("/fancy", there), router.add_get("/fancy/{one}", there)
    assert is_taken(hass, "/fancy/two", "x")
    assert not is_taken(hass, "/fancy/two", "x", ["/fancy", "/fancy/{one}"])
    # Its own, where it takes the place of one that comes with Home Assistant.
    assert is_taken(hass, "/api/camera/x", "x") and not is_taken(hass, "/api/camera/x", "camera")


def test_home_assistants_addresses_are_known() -> None:
    """One that is not in use yet is not to be had either."""
    import homeassistant.components as there

    known = re.compile(r"""^\s*(?:extra_)?urls?\b.*?["']/api/([a-z_0-9]+)""", re.MULTILINE)
    found = {
        name for one in Path(there.__path__[0]).rglob("*.py")
        for name in known.findall(one.read_text(encoding="utf-8"))
    }  # fmt: skip
    of_nobody = {n for n in found if not (Path(there.__path__[0]) / n).is_dir()} - API
    assert len(found) > 30 and not of_nobody
