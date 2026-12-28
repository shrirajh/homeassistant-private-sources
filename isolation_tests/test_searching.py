"""An extension looks for devices in the network with Home Assistant's own instance of ``zeroconf``,
and talks to them over MQTT. Both libraries are the real ones, and so is what is said over the
network of this machine."""

from __future__ import annotations

import asyncio
import secrets
import socket

import pytest

pytest.importorskip("homeassistant")
pytest.importorskip("zeroconf")
pytest.importorskip("paho.mqtt.client")

from homeassistant.components import zeroconf as component
from homeassistant.components.zeroconf.models import HaAsyncZeroconf, HaZeroconf
from homeassistant.components.zeroconf.usage import install_multiple_zeroconf_catcher
from test_manager import AddOn, add_entry, hass  # noqa: F401
from zeroconf import ServiceInfo, Zeroconf
from zeroconf.asyncio import AsyncServiceInfo, AsyncZeroconf

from conftest import until

#: Of this run only, for others may be at it in the same network.
KIND = f"_lamp{secrets.randbelow(10**9)}._tcp.local."
CODE = """
import asyncio, threading

KIND = "THE KIND"

async def async_setup_entry(hass, entry):
    from homeassistant.components.zeroconf import async_get_async_instance, async_get_instance
    from zeroconf import ServiceBrowser, ServiceInfo, Zeroconf
    from zeroconf.asyncio import AsyncServiceBrowser, AsyncServiceInfo
    zc, aio = await async_get_instance(hass), await async_get_async_instance(hass)
    heard, loop, us = [], asyncio.get_running_loop(), threading.get_ident()

    def about(info):
        return info and [info.name, info.port, info.parsed_addresses(), info.properties.get(b"id"),
                         info.server]

    class Listener:
        def add_service(self, zeroconf, type_, name):
            by_it = zeroconf.get_service_info(type_, name)
            by_info = ServiceInfo(type_, name)
            asked = by_info.request(zeroconf, 3000)
            heard.append(["listener", "added", threading.get_ident() != us, about(by_it),
                          asked and about(by_info)])

        def remove_service(self, zeroconf, type_, name):
            heard.append(["listener", "removed", name])

        def update_service(self, zeroconf, type_, name):
            heard.append(["listener", "updated", about(zeroconf.get_service_info(type_, name))])

    def change(zeroconf, service_type, name, state_change):
        async def ask():
            info = AsyncServiceInfo(service_type, name)
            found = await info.async_request(zeroconf, 3000)
            again = AsyncServiceInfo(service_type, name)
            heard.append(["handler", state_change.name, threading.get_ident() == us,
                          found and about(info), again.load_from_cache(zeroconf) and about(again)])
        if state_change.name == "Added":
            asyncio.create_task(ask())
        else:
            heard.append(["handler", state_change.name, name])

    browsers = [ServiceBrowser(zc, [KIND], Listener()),
                AsyncServiceBrowser(aio.zeroconf, KIND, handlers=[change])]

    async def look(call):
        found = [list(h) for h in heard]
        heard.clear()
        return {"heard": found}

    async def other(call):
        missing = AsyncServiceInfo(KIND, "nobody." + KIND)
        its = ServiceInfo(KIND, "its own." + KIND, port=7, addresses=["127.0.0.1"],
                          properties={"id": "x"}, server="its.local.")
        await aio.async_register_service(its)
        return {"nobody": await missing.async_request(zc, 200),
                "own instance": type(Zeroconf()).__name__, "same": Zeroconf() is zc,
                "kinds": [isinstance(b, k) for b, k in zip(browsers, (ServiceBrowser, AsyncServiceBrowser))]}

    async def of_the_instance(call):
        # What it has itself for whoever wants to listen, for threads and for the loop.
        while len(heard) < 2:  # all of what those have to say
            await asyncio.sleep(0.01)
        heard.clear()
        for one in browsers:
            one.cancel() if one is browsers[0] else await one.async_cancel()
        in_thread, in_loop = Listener(), Listener()
        in_loop.add_service = lambda zc, type_, name: heard.append(["loop", name])
        run = hass.async_add_executor_job
        await run(zc.add_service_listener, KIND, in_thread)
        await aio.async_add_service_listener(KIND, in_loop)
        while len(heard) < 2:
            await asyncio.sleep(0.01)
        found = sorted([h[0], h[-1][0] if h[0] == "listener" else h[1]] for h in heard)
        await run(zc.remove_service_listener, in_thread)
        await aio.async_remove_service_listener(in_loop)
        await run(zc.register_service, ServiceInfo(KIND, "by thread." + KIND, port=9,
                  addresses=["127.0.0.1"], server="thread.local."))
        return {"found": found}

    async def stop(call):
        await hass.async_add_executor_job(browsers[0].cancel)
        await browsers[1].async_cancel()
        return {"alive": browsers[0].is_alive(), "done": [b.done for b in browsers]}

    async def wake(call):
        import paho.mqtt.client as mqtt
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        client.connect_async("192.0.2.1")
        client.loop_start()
        client._sockpairW.send(b"x")
        said = client._sockpairR.family.name
        await hass.async_add_executor_job(client.loop_stop)
        return {"by": said}

    for name, does in (("look", look), ("other", other), ("stop", stop), ("wake", wake),
                       ("of_the_instance", of_the_instance)):
        hass.services.async_register("tryout", name, does, supports_response="only")
    return True

async def async_unload_entry(hass, entry):
    return True
"""


#: As the library has it. Once Home Assistant has an instance, whoever makes another one in its process
#: is given that, and there may have been one in a test before this.
_MAKE = Zeroconf.__init__


def as_the_library_has_it() -> None:
    Zeroconf.__new__ = lambda cls, *_args, **_more: object.__new__(cls)
    Zeroconf.__init__ = _MAKE


@pytest.fixture
async def net(hass):  # noqa: F811
    """Home Assistant's instance, and a device somewhere else. All of it on this machine."""
    as_the_library_has_it()
    ours = HaAsyncZeroconf(zc=HaZeroconf(interfaces=["127.0.0.1"]))
    hass.data[component.DATA_INSTANCE] = ours
    hass.config.components.add("zeroconf")
    device = AsyncZeroconf(interfaces=["127.0.0.1"])
    install_multiple_zeroconf_catcher(ours.zeroconf)  # as it does when it makes its own
    yield device, ours.zeroconf
    await device.async_close()
    await ours.ha_async_close()
    as_the_library_has_it()


def lamp(name: str, port: int = 80) -> ServiceInfo:
    return ServiceInfo(KIND, f"{name}.{KIND}", port=port, addresses=[socket.inet_aton("127.0.0.1")],
                       properties={"id": name}, server=f"{name}.local.")  # fmt: skip


async def start(hass, tmp_path, access: dict) -> None:  # noqa: F811
    AddOn(tmp_path).install("1.0.0", access=access, open_=False)
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(
        CODE.replace("THE KIND", KIND)
    )
    await add_entry(hass)


async def test_what_there_is_in_the_network_is_found(hass, tmp_path, net) -> None:  # noqa: F811
    device, ours = net
    listening = len(ours.record_manager.listeners)
    one = lamp("one")
    await device.async_register_service(one)
    await start(hass, tmp_path, {})

    async def ask(what: str) -> dict:
        return await hass.services.async_call(
            "tryout", what, {}, blocking=True, return_response=True
        )

    async def heard(count: int) -> list:
        found: list = []
        async with asyncio.timeout(20):
            while len(found) < count:
                found += (await ask("look"))["heard"]
        return sorted(found)

    about = [f"one.{KIND}", 80, ["127.0.0.1"], b"one", "one.local."]
    assert await heard(2) == [
        ["handler", "Added", True, about, about], ["listener", "added", True, about, about],
    ]  # fmt: skip
    assert len(ours.record_manager.listeners) == listening + 2

    await device.async_update_service(changed := lamp("one", 81))
    assert [h[:2] for h in await heard(2)] == [["handler", "Updated"], ["listener", "updated"]]
    await device.async_unregister_service(changed)
    assert await heard(2) == [
        ["handler", "Removed", f"one.{KIND}"], ["listener", "removed", f"one.{KIND}"],
    ]  # fmt: skip

    assert await ask("other") == {
        "nobody": False, "own instance": "HaZeroconf", "same": True, "kinds": [True, True],
    }  # fmt: skip
    its = AsyncServiceInfo(KIND, f"its own.{KIND}")
    assert await its.async_request(device.zeroconf, 3000) and its.port == 7

    assert await ask("stop") == {"alive": False, "done": [True, True]}
    await until(lambda: len(ours.record_manager.listeners) == listening)


async def test_the_instance_itself_can_be_asked(hass, tmp_path, net) -> None:  # noqa: F811
    """And nobody in Home Assistant waits for a thread of the extension's."""
    device, ours = net
    listening = len(ours.record_manager.listeners)
    await device.async_register_service(lamp("one"))
    await start(hass, tmp_path, {})
    said = await hass.services.async_call(
        "tryout", "of_the_instance", {}, blocking=True, return_response=True
    )
    assert said == {"found": [["listener", f"one.{KIND}"], ["loop", f"one.{KIND}"]]}
    await until(lambda: len(ours.record_manager.listeners) == listening)
    its = AsyncServiceInfo(KIND, f"by thread.{KIND}")
    assert await its.async_request(device.zeroconf, 3000) and its.port == 9
    assert not hass.data["psm_reloader"]["manager"].extensions["tryout"].link.waited


def test_only_words_and_numbers_come_over() -> None:
    """The library of Home Assistant's works with what it is given, and would ask the extension for
    the rest of it."""
    from isolation.searching import about_it, make_info

    parts = about_it(lamp("one"))
    assert about_it(make_info(ServiceInfo, *parts)) == parts

    class Says:
        """What stands in for something of the other side's, and says that it is a text."""

        __class__ = str

    for at in (2, 5, 9):
        wrong = [*parts]
        wrong[at] = [Says()] if at == 9 else Says()
        with pytest.raises(PermissionError):
            make_info(ServiceInfo, *wrong)


async def test_nothing_of_a_search_stays_behind(hass, tmp_path, net) -> None:  # noqa: F811
    _device, ours = net
    listening = len(ours.record_manager.listeners)
    await start(hass, tmp_path, {})
    await until(lambda: len(ours.record_manager.listeners) == listening + 2)
    extension = hass.data["psm_reloader"]["manager"].extensions["tryout"]
    extension.link.close("For the test")
    await until(lambda: len(ours.record_manager.listeners) == listening)


async def test_mqtt_needs_nothing_of_this_machines_network(hass, tmp_path, net) -> None:  # noqa: F811
    """The library wakes its own thread, and that is nobody else's business."""
    await start(hass, tmp_path, {"network": {"internet": "none", "lan": "none", "hosts": []}})
    said = await hass.services.async_call("tryout", "wake", {}, blocking=True, return_response=True)
    assert said == {"by": "AF_UNIX"}
