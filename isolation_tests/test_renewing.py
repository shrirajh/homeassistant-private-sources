"""A newer helper takes over, and Home Assistant goes on running."""

from __future__ import annotations

import gc
import logging
import shutil
import sys
import weakref
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from homeassistant.config_entries import ConfigEntryState
from homeassistant.setup import async_setup_component
from test_manager import AddOn, add_entry, add_on, hass, helper  # noqa: F401
from test_moving import DIAGNOSTICS, UNTIDY, everything, site  # noqa: F401

from conftest import HELPER

pytestmark = pytest.mark.asyncio
READY = "psm_isolated/.helper/psm_reloader"


def put_ready(config: Path, version: str, *also: tuple[str, str]) -> None:
    ready = config / READY
    shutil.rmtree(ready, ignore_errors=True)
    shutil.copytree(HELPER, ready, ignore=shutil.ignore_patterns("__pycache__"))
    text = (ready / "const.py").read_text()
    before = text.partition('VERSION: Final = "')[2].partition('"')[0]
    (ready / "const.py").write_text(text.replace(before, version))
    for name, more in also:
        (ready / name).write_text((ready / name).read_text() + more)


def running() -> str:
    return sys.modules["custom_components.psm_reloader.const"].VERSION


async def renew(hass) -> None:  # noqa: F811
    from importlib import import_module

    await import_module("custom_components.psm_reloader.renew").async_renew(hass)


@pytest.fixture
async def house(hass, add_on, site, tmp_path):  # noqa: F811
    """With one integration on its own that leaves things everywhere, one that has no entry, and
    one inside."""
    config = {"cellar": {"colour": "red"}}
    hass.config_entries._hass_config = config
    cellar, attic = AddOn(tmp_path, "cellar"), AddOn(tmp_path, "attic")
    cellar.code = attic.code = (
        "import time\n\nasync def async_setup(hass, config):\n"
        "    hass.states.async_set('sensor.{{}}'.format(__name__.split('.')[1]), time.time_ns(),"
        " {{'colour': (config.get('cellar') or {{}}).get('colour')}})\n    return True\n"
    )
    add_on.code, add_on.more = UNTIDY, {"diagnostics.py": DIAGNOSTICS}
    add_on.install("1.0.0")
    cellar.install("1.0.0")
    attic.install("1.0.0", isolated=False)
    own = await add_entry(hass, "psm_reloader")
    assert own.state is ConfigEntryState.LOADED
    for domain in ("diagnostics", "cellar", "attic"):
        assert await async_setup_component(hass, domain, config)
    entry = await add_entry(hass)
    assert await everything(hass, site, entry) == {"version": "1.0.0", "inside": False}
    return entry


async def test_a_newer_one_takes_over(hass, site, house, tmp_path) -> None:  # noqa: F811
    """Nothing of the one before is left, and it is all there as after a restart."""
    for version in ("8.0.0", "9.0.0"):
        manager = hass.data["psm_reloader"]["manager"]
        manager.history._events.append({"at": 0.0, "what": version})
        before = {d: e.process.pid for d, e in manager.extensions.items()}
        assert set(before) == {"tryout", "cellar"}
        last = weakref.ref(manager)
        attic, cellar = map(hass.states.get, ("sensor.attic", "sensor.cellar"))
        put_ready(tmp_path, version)
        del manager
        await renew(hass)
        assert running() == version and not (tmp_path / READY).exists()
        assert not list(tmp_path.glob("custom_components/.psm-old-*"))
        now = hass.data["psm_reloader"]["manager"]
        assert set(now.extensions) == set(before)
        assert not {e.process.pid for e in now.extensions.values()} & set(before.values())
        assert now.history._events[-1]["what"] == version, "it was written down"
        assert house.state is ConfigEntryState.LOADED
        assert await everything(hass, site, house) == {"version": "1.0.0", "inside": False}
        assert int(hass.states.get("sensor.cellar").state) > int(cellar.state), "set up anew"
        assert hass.states.get("sensor.cellar").attributes["colour"] == "red"
        assert hass.states.get("sensor.attic") is attic, "nobody has touched that one"
        kept = [h for h in logging.getLogger().handlers if type(h).__name__ == "Errors"]
        assert kept == [hass.data["psm_reloader"]["errors"]], "only this one keeps errors"
        gc.collect()
        assert last() is None, "Home Assistant holds nothing of the last one"


@pytest.mark.parametrize(
    "broken",
    [
        ("__init__.py", "\nraise RuntimeError('it is broken')\n"),
        ("__init__.py", "\nasync def async_setup(hass, config):\n    return False\n"),
        ("isolation/manager.py", "\nraise RuntimeError('it is broken')\n"),
    ],
)
async def test_if_it_does_not_work_the_last_one_comes_back(
    hass, site, house, tmp_path, broken  # noqa: F811
) -> None:  # fmt: skip
    before = running()
    put_ready(tmp_path, "9.0.0", broken)
    with pytest.raises(Exception, match=f"does not work, and {before} goes on"):
        await renew(hass)
    assert running() == before
    assert await everything(hass, site, house) == {"version": "1.0.0", "inside": False}
    assert hass.states.get("sensor.cellar").attributes["colour"] == "red"
    put_ready(tmp_path, "9.0.1")
    await renew(hass)
    assert running() == "9.0.1", "and that does not keep the next one away"


async def test_without_a_newer_one_nothing_happens(hass, house) -> None:  # noqa: F811
    manager = hass.data["psm_reloader"]["manager"]
    with pytest.raises(Exception, match="no newer helper"):
        await renew(hass)
    assert hass.data["psm_reloader"]["manager"] is manager
    assert house.state is ConfigEntryState.LOADED
