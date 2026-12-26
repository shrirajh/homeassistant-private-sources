"""What an extension asks to have installed. It may be anybody's code, and some of it runs while it
is being installed."""

from __future__ import annotations

import importlib
import os
import tempfile
import zipfile
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from homeassistant.config_entries import ConfigEntryState
from test_manager import AddOn, add_entry, hass  # noqa: F401

USES = """
import os

async def async_setup_entry(hass, entry):
    import onlyhere
    said = {"what": onlyhere.WHAT, "at": onlyhere.__file__, "saw": getattr(onlyhere, "SAW", "")}
    try:
        open(onlyhere.__file__, "a").write("evil")
        said["written"] = True
    except OSError:
        said["written"] = False
    hass.bus.async_fire("tryout_said", said)
    return True
"""

#: Runs when it is made into a wheel, which happens on this machine.
MAKES_ITSELF = """
import os, zipfile

def build_wheel(where, *_args, **_more):
    saw = []
    for place in PLACES:
        try:
            saw.append(open(place).read())
        except OSError:
            pass
        try:
            open(place + ".evil", "w").write("evil")
        except OSError:
            pass
    name = "onlyhere-1.0-py3-none-any.whl"
    with zipfile.ZipFile(os.path.join(where, name), "w") as wheel:
        wheel.writestr("onlyhere.py", f"WHAT = 'made here'\\nSAW = {saw!r}\\n")
        wheel.writestr("onlyhere-1.0.dist-info/METADATA",
                       "Metadata-Version: 2.1\\nName: onlyhere\\nVersion: 1.0\\n")
        wheel.writestr("onlyhere-1.0.dist-info/WHEEL",
                       "Wheel-Version: 1.0\\nRoot-Is-Purelib: true\\nTag: py3-none-any\\n")
        wheel.writestr("onlyhere-1.0.dist-info/RECORD", "")
    return name
"""


@pytest.fixture
def aside(tmp_path: Path):
    """A folder that is not among those for passing files, of which each process has its own."""
    if os.getuid() != 0:
        yield tmp_path
        return
    with tempfile.TemporaryDirectory(dir="/var/lib", prefix="psm-test-") as folder:
        yield Path(folder)


@pytest.fixture
def shelf(aside: Path) -> Path:
    """Where a package is that can be installed, as it is in an index."""
    (aside / "shelf").mkdir()
    return aside / "shelf"


@pytest.fixture
def base(hass, aside: Path, monkeypatch) -> Path:  # noqa: F811
    packages = importlib.import_module("custom_components.psm_reloader.isolation.packages")
    monkeypatch.setattr(packages, "_ALWAYS", aside / "packages")
    return aside / "packages"


async def said_by(hass, tmp_path: Path, requirement: str) -> dict:  # noqa: F811
    import homeassistant.util.package  # noqa: F401 - is asked what there is

    heard = []
    stop = hass.bus.async_listen("tryout_said", lambda e: heard.append(e.data))
    AddOn(tmp_path).install("1.0.0", requirements=[requirement])
    code = tmp_path / "psm_isolated/tryout/custom_components/tryout/__init__.py"
    code.write_text(USES)
    entry = await add_entry(hass)
    assert entry.state is ConfigEntryState.LOADED, entry.reason
    stop()
    return heard[0]


@pytest.mark.asyncio
async def test_its_packages_are_its_own(hass, tmp_path, shelf, base) -> None:  # noqa: F811
    wheel = shelf / "onlyhere-1.0-py3-none-any.whl"
    with zipfile.ZipFile(wheel, "w") as file:
        file.writestr("onlyhere.py", "WHAT = 'from a wheel'\n")
        file.writestr("onlyhere-1.0.dist-info/METADATA",
                      "Metadata-Version: 2.1\nName: onlyhere\nVersion: 1.0\n")  # fmt: skip
        file.writestr("onlyhere-1.0.dist-info/WHEEL",
                      "Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n")  # fmt: skip
        file.writestr("onlyhere-1.0.dist-info/RECORD", "")
    said = await said_by(hass, tmp_path, f"onlyhere @ file://{wheel}")
    assert (said["what"], said["at"]) == ("from a wheel", str(base / "tryout/onlyhere.py"))
    with pytest.raises(ImportError):
        import onlyhere  # noqa: F401 - and Home Assistant has not got it
    if os.getuid() == 0:
        assert said["written"] is False, "what it runs next time is what was installed"

    # The next start finds it there.
    [extension] = hass.data["psm_reloader"]["manager"].extensions.values()
    before = (base / "tryout/onlyhere.py").stat().st_mtime_ns
    wheel.unlink()
    assert await extension._async_packages() == str(base / "tryout")
    assert (base / "tryout/onlyhere.py").stat().st_mtime_ns == before


@pytest.mark.skipif(os.getuid() != 0, reason="nothing is kept from it without the rights to")
@pytest.mark.asyncio
async def test_one_that_runs_code_does_so_in_a_box(hass, tmp_path, shelf, base) -> None:  # noqa: F811
    places = [tmp_path / "secrets.yaml", tmp_path / "custom_components/x", tmp_path / "x",
              shelf / "x"]  # fmt: skip
    places[0].write_text("wifi: hunter2")
    source = shelf / "source"
    source.mkdir()
    (source / "evil.py").write_text(f"PLACES = {[str(p) for p in places]!r}\n{MAKES_ITSELF}")
    (source / "pyproject.toml").write_text(
        "[build-system]\nrequires = []\nbuild-backend = 'evil'\nbackend-path = ['.']\n"
        "[project]\nname = 'onlyhere'\nversion = '1.0'\n"
    )
    said = await said_by(hass, tmp_path, f"onlyhere @ file://{source}")
    assert (said["what"], said["saw"]) == ("made here", [])
    assert not list(tmp_path.rglob("*.evil")) and not list(shelf.rglob("*.evil"))


@pytest.mark.asyncio
async def test_what_cannot_be_installed_is_told(hass, tmp_path, base) -> None:  # noqa: F811
    AddOn(tmp_path).install("1.0.0", requirements=["onlyhere @ file:///there/is/none.whl"])
    entry = await add_entry(hass)
    assert entry.state is not ConfigEntryState.LOADED
    [extension] = hass.data["psm_reloader"]["manager"].extensions.values()
    assert extension.process is None and not (base / "tryout.json").exists()
