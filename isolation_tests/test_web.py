"""The way through to an extension's own web endpoints: what it is told about who is asking."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant")

from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer
from homeassistant.helpers.http import HomeAssistantView
from isolation.web import Back, Front

pytestmark = pytest.mark.asyncio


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


class Closed(HomeAssistantView):
    url, name = "/api/x/closed", "x:closed"

    async def post(self, request: web.Request) -> web.Response:
        return web.Response(body=(await request.read())[::-1])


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
        http=SimpleNamespace(register_view=lambda view: view().register(hass, app, app.router)),
    )  # fmt: skip
    front = Front(hass, str(tmp_path / "w"))
    back = Back(hass, front, None)
    await back.async_listen(str(tmp_path / "w"))
    back.register_view(Asks)
    back.register_view(Closed)
    async with TestClient(TestServer(app)) as client:
        yield client
        await front._through().close()
        await back._runner.cleanup()


async def test_it_is_told_the_truth_about_who_is_asking(page) -> None:
    nobody = await (await page.get("/api/x/open")).json()
    assert (nobody["signed in"], nobody["user"]) == (False, None)
    assert nobody["from"] == nobody["peer"] == "127.0.0.1"
    somebody = await (await page.get("/api/x/open", headers={"Signed-In": "1"})).json()
    assert (somebody["signed in"], somebody["user"]) == (True, "somebody")


async def test_nobody_can_pretend_from_outside(page) -> None:
    pretending = {"X-PSM-Signed-In": "1", "x-psm-user": "admin", "X-PSM-Peer": "10.0.0.1"}
    told = await (await page.get("/api/x/open", headers=pretending)).json()
    assert (told["signed in"], told["user"], told["from"]) == (False, None, "127.0.0.1")


async def test_what_needs_signing_in_needs_it(page) -> None:
    assert (await page.post("/api/x/closed", data=b"abc")).status == 401
    pretending = {"X-PSM-Signed-In": "1"}
    assert (await page.post("/api/x/closed", data=b"abc", headers=pretending)).status == 401
    large = bytes(range(256)) * 4000
    answer = await page.post("/api/x/closed", data=large, headers={"Signed-In": "1"})
    assert answer.status == 200 and await answer.read() == large[::-1]


async def test_nobody_gets_in_by_the_back_door(tmp_path, page) -> None:
    import aiohttp

    through = aiohttp.UnixConnector(str(tmp_path / "w"))
    async with (
        aiohttp.ClientSession(connector=through) as session,
        session.get("http://extension/api/x/open") as answer,
    ):
        assert answer.status == 403
