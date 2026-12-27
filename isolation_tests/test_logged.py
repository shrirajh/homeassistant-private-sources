"""What an extension logs as an error is kept by whose it is, wherever it runs."""

from __future__ import annotations

import logging

import pytest

pytest.importorskip("homeassistant")

from homeassistant.setup import async_setup_component
from test_manager import AddOn, add_entry, hass  # noqa: F401

from conftest import until

CODE = """
import logging

async def async_setup_entry(hass, entry):
    log = logging.getLogger(__name__)
    log.warning("Only a warning")
    for number in range(3):
        log.error("No answer from %s for %d s", "lamp", number)
    try:
        {}["history"]
    except KeyError:
        log.exception("Could not read it")
    logging.getLogger("some_library.client").error("Closed")
    return True

async def async_unload_entry(hass, entry):
    return True
"""


@pytest.mark.parametrize("isolated", [True, False])
async def test_an_error_is_of_the_one_that_has_logged_it(hass, tmp_path, isolated: bool) -> None:  # noqa: F811
    AddOn(tmp_path).install("1.0.0", access={}, open_=False, isolated=isolated)
    where = "psm_isolated/tryout/custom_components" if isolated else "custom_components"
    (tmp_path / where / "tryout/__init__.py").write_text(CODE)
    assert await async_setup_component(hass, "psm_reloader", {})
    await add_entry(hass)
    kept = hass.data["psm_reloader"]["errors"]
    wanted = 3 if isolated else 2
    await until(lambda: len(kept.about()) == wanted)
    found = {e["message"]: e for e in kept.about()}
    assert {e["domain"] for e in found.values()} == {"tryout"}
    assert found["No answer from lamp for 2 s"]["count"] == 3
    one = found["Could not read it"]
    assert one["trouble"] == "KeyError: 'history'" and one["place"] == "__init__.py:12"
    # From a library, and it is known whose process that was in.
    assert ("Closed" in found) is isolated
    await hass.async_stop(force=True)
    assert kept not in logging.getLogger().handlers


async def test_home_assistant_has_each_where_it_comes_from(hass, tmp_path) -> None:  # noqa: F811
    """In its own list of errors, as if it had been logged in there."""
    AddOn(tmp_path).install("1.0.0", access={}, open_=False)
    (tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py").write_text(CODE)
    assert await async_setup_component(hass, "system_log", {})
    assert await async_setup_component(hass, "psm_reloader", {})
    await add_entry(hass)
    kept = hass.data["system_log"].records

    def errors() -> dict[str, dict]:
        return {e["message"][0]: e for e in kept.to_list() if e["level"] == "ERROR"}

    await until(lambda: "Closed" in errors())
    found, its = errors(), "custom_components/tryout/__init__.py"
    assert tuple(found["No answer from lamp for 0 s"]["source"]) == (its, 8)
    assert found["No answer from lamp for 0 s"]["count"] == 3
    one = found["Could not read it"]
    assert tuple(one["source"]) == (its, 12)
    assert one["exception"].startswith("Traceback") and "KeyError: 'history'" in one["exception"]
    assert "_raise" not in one["exception"], "nothing of how that is done"
    assert tuple(found["Closed"]["source"]) == (its, 13)
    log = logging.Formatter("%(message)s")
    record = logging.makeLogRecord({"msg": "x", "exc_text": one["exception"]})
    assert log.format(record).endswith("KeyError: 'history'")
