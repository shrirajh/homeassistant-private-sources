"""Asking Home Assistant something over its websocket."""

from __future__ import annotations

import asyncio

from aiohttp import web

from psm import hass as connection
from psm.hass import HomeAssistant


async def test_several_things_can_be_asked_at_once(monkeypatch) -> None:
    """Each has a connection of its own, and is to know its own answer."""
    both = asyncio.Event()
    asked = []

    async def answer(request: web.Request) -> web.WebSocketResponse:
        socket = web.WebSocketResponse()
        await socket.prepare(request)
        await socket.send_json({"type": "auth_required"})
        await socket.receive_json()
        await socket.send_json({"type": "auth_ok"})
        said = await socket.receive_json()
        asked.append(said["type"])
        if len(asked) == 2:
            both.set()
        await both.wait()  # so that the second one is asked before the first one is answered
        await socket.send_json({"id": said["id"], "success": True, "result": said["type"]})
        await socket.close()
        return socket

    app = web.Application()
    app.router.add_get("/", answer)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", 0).start()
    monkeypatch.setattr(connection, "WEBSOCKET", f"http://127.0.0.1:{runner.addresses[0][1]}/")
    house = HomeAssistant("token")
    try:
        async with asyncio.timeout(5):
            found = await asyncio.gather(
                house._command({"type": "one"}), house._command({"type": "two"})
            )
        assert found == ["one", "two"]
    finally:
        await house.close()
        await runner.cleanup()
