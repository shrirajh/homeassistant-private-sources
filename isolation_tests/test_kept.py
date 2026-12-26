"""What an extension keeps with Home Assistant's ``Store``: by its files, and if that class is gone
or another one, by its methods. Both are to come to the same."""

from __future__ import annotations

import json

import pytest

pytest.importorskip("homeassistant")

from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE
from homeassistant.helpers import storage
from isolation import kept
from test_manager import hass  # noqa: F401

from conftest import until

pytestmark = pytest.mark.asyncio


class Files:
    """Home Assistant's end of it, see files.py."""

    def __init__(self) -> None:
        self.there: dict[str, str] = {}

    async def async_load(self, key: str) -> bytes | None:
        return self.there[key].encode() if key in self.there else None

    async def async_write(self, key: str, private: bool, atomic: bool, mode: str, data) -> None:
        self.there[key] = data if isinstance(data, str) else data.decode()

    async def async_move_corrupt(self, key: str, postfix: str) -> str:
        self.there[key + ".corrupt"] = self.there.pop(key)
        return key + postfix

    async def async_remove(self, key: str) -> None:
        self.there.pop(key, None)


@pytest.fixture(params=["files", "methods"])
def files(request, monkeypatch) -> Files:
    there = Files()
    for name in ("__init__", "async_load", "async_save", "async_delay_save", "async_remove"):
        monkeypatch.setattr(storage.Store, name, getattr(storage.Store, name))
    monkeypatch.setattr(storage, "_FileStoreIO", storage._FileStoreIO)
    if request.param == "files":
        kept.go_through(lambda: there)
        assert storage.Store.async_load.__module__ == storage.__name__, "nothing else is changed"
    else:
        kept._by_its_methods(storage, lambda: there)
    return there


async def test_it_comes_back_as_it_was(hass, files) -> None:  # noqa: F811
    store = storage.Store(hass, 1, "tryout.things")
    assert await store.async_load() is None
    await store.async_save({"a": [1, "ü"], "when": None})
    whole = json.loads(files.there["tryout.things"])
    assert whole == {
        "version": 1, "minor_version": 1, "key": "tryout.things",
        "data": {"a": [1, "ü"], "when": None},
    }  # fmt: skip
    assert await storage.Store(hass, 1, "tryout.things").async_load() == whole["data"]
    await store.async_remove()
    assert files.there == {} and await store.async_load() is None


async def test_what_is_older_is_brought_up_to_date(hass, files) -> None:  # noqa: F811
    class Newer(storage.Store):
        async def _async_migrate_func(self, major: int, minor: int, data: dict) -> dict:
            return {**data, "was": [major, minor]}

    await storage.Store(hass, 1, "tryout", minor_version=2).async_save({"a": 1})
    store = Newer(hass, 2, "tryout", minor_version=3)
    assert await store.async_load() == {"a": 1, "was": [1, 2]}
    whole = json.loads(files.there["tryout"])
    assert (whole["version"], whole["minor_version"]) == (2, 3)
    assert await store.async_load() == {"a": 1, "was": [1, 2]}, "once is enough"


async def test_what_is_to_be_written_later_is_written(hass, files) -> None:  # noqa: F811
    store = storage.Store(hass, 1, "tryout")
    store.async_delay_save(lambda: {"n": 1}, 60)
    store.async_delay_save(lambda: {"n": 2}, 0)
    await until(lambda: "tryout" in files.there)
    assert json.loads(files.there["tryout"])["data"] == {"n": 2}, "the last one, and once"

    # And also what Home Assistant would not get to any more.
    store.async_delay_save(lambda: {"n": 3}, 60)
    assert json.loads(files.there["tryout"])["data"] == {"n": 2}
    hass.bus.async_fire(EVENT_HOMEASSISTANT_FINAL_WRITE)
    await hass.async_block_till_done()
    assert json.loads(files.there["tryout"])["data"] == {"n": 3}


async def test_what_cannot_be_read_is_put_aside(hass, files) -> None:  # noqa: F811
    files.there["tryout"] = "{ not finished"
    assert await storage.Store(hass, 1, "tryout").async_load() is None
    assert list(files.there.values()) == ["{ not finished"] and "tryout" not in files.there
