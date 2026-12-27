"""What is new in Home Assistant and its operating system, looked through before it is installed.

With a few lines of each, in repositories that were made up for this."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
from collections.abc import AsyncIterator
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from aiohttp.test_utils import TestClient
from test_ai import PROBED, Model, finding, finish, model  # noqa: F401
from test_review import CAMERA, CORE, FILES, SERVICES

from psm import ahead as ahead_
from psm import compare, harness
from psm.ahead import Ahead
from psm.context import AHEAD, AI, DB, GIT, HASS

GET = "homeassistant.core:StateMachine.get"
CONST = 'MAJOR_VERSION: Final = 2030\nMINOR_VERSION: Final = {}\nPATCH_VERSION: Final = "0"\n'
CLIMATE = """\"\"\"Heating.\"\"\"
LIMIT = 30


def heat(degrees):
    \"\"\"Warm.\"\"\"
    if degrees > LIMIT:
        raise ValueError
    return degrees
"""


def first() -> dict[str, str]:
    inside = {
        "__init__.py": "", "const.py": CONST.format(1), "core.py": CORE,
        "helpers/__init__.py": "", "helpers/text.py": "def shout(text):\n    return text\n",
        "components/__init__.py": "", "generated/all.py": "ALL = 1\n",
        "components/camera/__init__.py": CAMERA + SERVICES, "components/camera/files.py": FILES,
        "components/camera/manifest.json": json.dumps({"requirements": ["shutter==1.0"]}),
        "components/camera/services.yaml": "look:\n  fields: {}\n",
        "components/climate/__init__.py": CLIMATE, "components/climate/manifest.json": "{}",
        "components/lawn/__init__.py": "MOW = 1\n", "components/lawn/manifest.json": "{}",
        "package_constraints.txt": "aiohttp==3.0\nold-one==1\nsame==2\n",
    }  # fmt: skip
    return {f"homeassistant/{name}": text for name, text in inside.items()}


def second() -> dict[str, str]:
    files = first()
    for name, was, now in (
        ("const.py", "= 1\n", "= 2\n"),
        ("core.py", "return self._all.get(name)", "return self._all.get(name) or self"),
        ("helpers/text.py", "def shout(text):", "def shout(text):  # another remark"),
        ("components/climate/__init__.py", "    if degrees > LIMIT:\n        raise ValueError\n",
         "    import os\n\n    os.system(f'heater {degrees}')\n"),
        ("components/lawn/__init__.py", "1", "2"),
        ("generated/all.py", "1", "2"),
        ("components/camera/manifest.json", "1.0", "2.0"),
        ("package_constraints.txt", "aiohttp==3.0\nold-one==1", "aiohttp==3.1\nnew-one[fast]==4"),
    ):  # fmt: skip
        assert was in files[f"homeassistant/{name}"], name
        files[f"homeassistant/{name}"] = files[f"homeassistant/{name}"].replace(was, now, 1)
    files["homeassistant/components/climate/more.py"] = "WARMER = 1\n"
    return files


KERNEL = "| Board | Version |\n|---|---|\n| Some Board | {} |\n"
MK = "{0}_VERSION = {1}\n{0}_SOURCE = {2}-$({0}_VERSION).tar.gz\n"
SUMS = "sha256  {}  {}-{}.tar.gz\nsha256  {}  LICENSE\n"


def system(number: int, *, apart: str, kernel: str) -> dict[str, str]:
    return {
        "buildroot-external/meta": f'VERSION_MAJOR="{number}"\nVERSION_MINOR="0"\n',
        "buildroot-external/kernel/haos.config": f"CONFIG_FAN=y\n{apart}\n",
        "buildroot-external/kernel/more.config": "CONFIG_X=y\n"
        if number == 1
        else "CONFIG_X=y\nCONFIG_SECCOMP=y\n",
        "buildroot-external/kernel/moved.config": "CONFIG_SECCOMP=y\n" if number == 1 else "\n",
        "Makefile": f"all: {number}\n",
        "buildroot-external/configs/some_thing_defconfig": "BR2_PACKAGE_LOCKER=y\n"
        'BR2_LINUX="$(BR2_EXTERNAL_HAOS_PATH)/kernel/haos.config '
        "$(BR2_EXTERNAL_HAOS_PATH)/kernel/more.config "
        '$(BR2_EXTERNAL_HAOS_PATH)/kernel/moved.config"\n'
        'BR2_SCRIPT="$(BR2_EXTERNAL_HAOS_PATH)/board/maker/thing.sh"\n',
        "buildroot-external/configs/other_defconfig": f"BR2_X={number}\nBR2_PACKAGE_BIG_FAN=y\n",
        "buildroot-external/package/big-fan/turn.sh": f"echo {number}\n",
        "buildroot-external/patches/locker/key.patch": f"+{number}\n",
        "buildroot-external/package/hinge/hinge.sh": f"echo {number}\n",
        "buildroot-external/kernel/other.config": f"{apart}\n",
        "buildroot-external/board/maker/shared.sh": f"echo {number}\n",
        "buildroot-external/board/somebody/start.sh": f"echo {number}\n",
        "buildroot-external/run.sh": f"echo {number}\n",
        "Documentation/kernel.md": KERNEL.format(kernel),
        ".github/workflows/x.yml": f"on: {number}\n",
    }


def build(version: str, tidy: str, licence: str) -> dict[str, str]:
    return {
        "package/locker/locker.mk": MK.format("LOCKER", version, "locker"),
        "package/locker/locker.hash": SUMS.format("a" * 64, "locker", version, licence),
        "package/tidy/tidy.mk": MK.format("TIDY", "7", "tidy"),
        "package/tidy/tidy.hash": SUMS.format(tidy, "tidy", "7", licence),
        "package/tidy/readme.txt": "Tidies.\n",
    }


def put(root: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, "utf-8", newline="\n")
    return root


BUILDS = build("1.0", "b" * 64, "c" * 64), build("1.1", "d" * 64, "e" * 64)
SYSTEMS = (
    system(1, apart="CONFIG_SECURITY_APPARMOR=y", kernel="6.1"),
    system(2, apart="# CONFIG_SECURITY_APPARMOR is not set", kernel="6.2"),
)


# --- what is different ----------------------------------------------------------------------------


@pytest.fixture
def versions(tmp_path: Path) -> tuple[Path, Path]:
    return put(tmp_path / "before", first()), put(tmp_path / "now", second())


def test_all_that_is_different_is_found(versions: tuple[Path, Path]) -> None:
    found = compare.between(*versions, ["camera", "climate"])
    assert (found["before"], found["now"]) == ("2030.1.0", "2030.2.0")

    # It is not on the list like this, for this Home Assistant was made up.
    by_name = {f["name"]: f for f in found["functions"]}
    assert by_name[GET]["kind"] == "changed" and not by_name[GET]["listed"]
    assert "+        return self._all.get(name) or self" in by_name[GET]["diff"]

    # What nobody uses, what was made out of others, and what is only a remark do not count.
    files = {f["name"]: f for f in found["files"]}
    assert set(files) == {
        "homeassistant/const.py", "homeassistant/components/climate/__init__.py",
        "homeassistant/components/climate/more.py",
    }, "and core.py is among the functions"  # fmt: skip
    heating = files["homeassistant/components/climate/__init__.py"]
    assert "-        raise ValueError" in heating["diff"] and heating["first"] <= 7
    assert any(r.startswith("Starts ") for r in heating["risks"]), heating["risks"]
    assert files["homeassistant/components/climate/more.py"]["kind"] == "new file"

    rest = found["rest"]
    assert rest["New packages"] == ["new-one 4"] and rest["Packages that are gone"] == ["old-one 1"]
    assert rest["Packages in another version"] == ["aiohttp: 3.0, now 3.1", "shutter: 1.0, now 2.0"]
    assert rest["Only comments, descriptions or types are different"] == [
        "homeassistant/helpers/text.py"
    ]


def test_what_somebody_has_been_through_for_the_list_is_there_as_well(
    versions: tuple[Path, Path], tmp_path: Path, monkeypatch
) -> None:
    source = compare.trace.Source(versions[1])
    whole = json.loads(compare.reviewed.LIST.read_text("utf-8"))
    look = compare.reviewed.look(source, whole, [GET])
    whole["members"]["homeassistant.core.StateMachine"]["get"].append(look["prints"][GET])
    put(tmp_path, {"list.json": json.dumps(whole)})
    monkeypatch.setattr(compare.reviewed, "LIST", tmp_path / "list.json")
    [one] = [f for f in compare.between(*versions)["functions"] if f["name"] == GET]
    assert one["listed"]


def test_a_long_change_comes_in_parts(tmp_path: Path) -> None:
    lines = [f"A{n} = {n}" for n in range(900)]
    was = put(tmp_path / "a", {"x.py": "\n".join(lines), "gone.py": "", "p.bin": "x"})
    other = [line + "0" if n % 12 == 0 else line for n, line in enumerate(lines)]
    now = put(tmp_path / "b", {"x.py": "\n".join(other), "new.py": "\n".join(lines), "p.bin": "x"})
    for folder, more in ((was, b"\xff\xfe\x00"), (now, b"\xff\xfe\x01")):
        (folder / "same.img").write_bytes(b"\xff\xfe\x00")
        (folder / "other.img").write_bytes(more)
    names = ["x.py", "new.py", "gone.py", "p.bin", "same.img", "other.img"]
    found, rest = compare.files(was, now, names, lambda *_: [(500, "Look")], {})
    parts = [f for f in found if f["file"] == "x.py"]
    assert [p["name"] for p in parts] == [
        "x.py",
        *(f"x.py ({n})" for n in range(2, len(parts) + 1)),
    ]
    assert len(parts) > 3 and all(len(p["diff"]) <= 160 for p in parts)
    assert sum(line.startswith("+A") for p in parts for line in p["diff"]) == 75
    [risky] = [p for p in parts if p["risks"]]
    assert risky["first"] <= 500 <= risky["last"]
    assert [(f["first"], f["last"]) for f in found if f["file"] == "new.py"] == [
        (1, 400), (401, 800), (801, 900)
    ]  # fmt: skip
    assert rest == {
        "Files that are gone": ["gone.py"],
        "Files that could not be read": ["other.img"],
    }


def test_what_is_different_in_the_system(tmp_path: Path) -> None:
    folders = [put(tmp_path / n, f) for n, f in zip("abcd", (*SYSTEMS, *BUILDS), strict=True)]
    found = compare.system(*folders, "some-thing")
    assert (found["before"], found["now"]) == ("1.0", "2.0")
    risks = {f["file"].rpartition("/")[2]: f["risks"] for f in found["files"]}
    apart = ["Switched off, or left to chance: CONFIG_SECURITY_APPARMOR"]
    assert risks == {"haos.config": apart, "run.sh": [], "meta": [], "shared.sh": [],
                     "more.config": [], "moved.config": [], "key.patch": [], "hinge.sh": []}  # fmt: skip
    assert found["rest"].pop("Files that are only for building it") == [
        ".github/workflows/x.yml", "Documentation/kernel.md", "Makefile",
    ]  # fmt: skip
    assert found["rest"].pop("Files that are only for other devices") == [
        f"buildroot-external/{name}"
        for name in ("board/somebody/start.sh", "configs/other_defconfig", "kernel/other.config",
                     "package/big-fan/turn.sh")
    ]  # fmt: skip
    assert found["rest"] == {
        "The same file as before by its name, and another one by its checksum": [
            "tidy: tidy-7.tar.gz"
        ],
        "Linux": ["Some Board: 6.1, now 6.2"],
        "Programs in another version": ["locker: 1.0, now 1.1"],
    }
    # One that nobody knows may have all of it.
    for device in ("", "something-new"):
        assert len(compare.system(*folders, device)["files"]) == 12


# --- by itself, at night --------------------------------------------------------------------------


def repository(folder: Path, releases: dict[str, dict[str, str]], inside: str = "") -> list[str]:
    who = {f"GIT_{w}_{x}": "t@example.invalid" for w in ("AUTHOR", "COMMITTER")
           for x in ("NAME", "EMAIL")}  # fmt: skip
    folder.mkdir()

    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=folder, check=True, env=os.environ | who,
                              capture_output=True, text=True).stdout.strip()  # fmt: skip

    git("init", "-q", "-b", "main")
    git("config", "uploadpack.allowAnySHA1InWant", "true")
    commits = []
    for tag, files in releases.items():
        git("rm", "-r", "-q", "--ignore-unmatch", ".")
        put(folder, files)
        git("add", "-A")
        if inside:
            git("update-index", "--add", "--cacheinfo", f"160000,{inside.pop(0)},buildroot")
        git("commit", "-q", "-m", tag)
        git("tag", tag)
        commits.append(git("rev-parse", "HEAD"))
    return commits


class Nights:
    """An app that is there at any hour that the test wants."""

    def __init__(self, client: TestClient, tmp_path: Path, monkeypatch) -> None:
        third = second() | {
            "homeassistant/const.py": CONST.format(3),
            "homeassistant/components/climate/more.py": "WARMER = 2\n",
        }
        folder = tmp_path / "homes"
        folder.mkdir()
        repository(folder / "core", {"2030.1.0": first(), "2030.2.0": second(), "2030.3.0": third})
        builds = repository(folder / "build", {"a": BUILDS[0], "b": BUILDS[1]})
        repository(folder / "os", {"1.0": SYSTEMS[0], "2.0": SYSTEMS[1]}, builds)
        self.client, self.hour, self.told = client, 12, {}
        self.core, self.system = ("2030.1.0", "2030.1.0"), (None, None)
        self.hass = client.app[HASS]
        for name, value in (("_token", "x"), ("notify", self._notify), ("_request", self._request)):
            monkeypatch.setattr(self.hass, name, value)
        homes = {n: (folder / n).as_uri() for n in ("core", "os", "build")}
        app = client.app
        self.make = lambda: Ahead(
            app[DB], app[GIT], self.hass, app[AI], app[AI]._folder.parent, homes,
            lambda: datetime(2030, 1, 1, self.hour, 30),
        )  # fmt: skip
        self.it = app._state[AHEAD] = self.make()

    async def _notify(self, title: str, message: str, ident: str) -> None:
        self.told[ident] = f"{title}\n{message}"

    async def _request(self, _method: str, path: str, _payload: Any = None) -> dict:
        match path:
            case "/core/info":
                return {"data": {"version": self.core[0], "version_latest": self.core[1]}}
            case "/os/info":
                return {
                    "data": {
                        "version": self.system[0],
                        "version_latest": self.system[1],
                        "board": "some-thing",
                    }
                }
            case "/core/api/config":
                return {"components": ["camera", "climate", "climate.camera", "of_somebody"]}
        return {}

    async def work(self) -> None:
        """As much as can be done at this hour."""
        await self.it.check()
        while (what := self.it._next()) is not None:
            await self.it._work(what)

    async def get(self, path: str = "") -> Any:
        answer = await self.client.get(f"/api/ahead{path}")
        assert answer.status == 200, await answer.text()
        return await answer.json()

    async def about(self, what: str = "core") -> dict[str, Any]:
        return next(v for v in (await self.get())["versions"] if v["what"] == what)


@pytest.fixture
async def nights(client: TestClient, tmp_path: Path, monkeypatch) -> AsyncIterator[Nights]:
    nights = Nights(client, tmp_path, monkeypatch)
    yield nights
    await nights.it.close()


@pytest.mark.skipif(harness.node() is None, reason="needs Node.js")
async def test_it_is_done_by_the_morning(nights: Nights, model: Model) -> None:  # noqa: F811
    await nights.client.put("/api/ai", json={"url": model.url})
    said: dict[str, str] = {}

    def says(_model: Model, file: str, messages: list) -> list:
        if file == "the probe":
            return PROBED
        said[file] = json.dumps(messages)
        if file.endswith("climate/__init__.py"):
            return [finding(file, 7, "import os", category="needs-doing", severity="medium",
                            title="No limit any more"), finish("It heats.")]  # fmt: skip
        return [finish("Nothing much.")]

    model.says = says
    await nights.work()
    assert (await nights.about())["state"] is None, "there is nothing new"
    nights.core = ("2030.1.0", "2030.2.0")
    await nights.work()
    about = await nights.about()
    assert about["state"] == "open" and not about["compared"] and not model.asked, "it is noon"

    nights.hour = 3
    await nights.work()
    about = await nights.about()
    assert about["state"] == "done" and about["compared"] and about["why"] is None
    assert {link["text"] for link in about["links"]} >= {"Release notes", "All changes"}
    assert "What is new in Home Assistant 2030.2.0" in nights.told["psm_ahead_core"]
    assert "1 that you may have to do something about" in nights.told["psm_ahead_core"]
    details = await nights.get("/core")
    by_name = {e["name"]: e for e in details["entries"]}
    heating = by_name["homeassistant/components/climate/__init__.py"]
    assert details["entries"][0]["group"] == "risks" == heating["group"], "whatever is said of it"
    assert heating["todo"] and heating["summary"] == "It heats." and "diff" not in heating
    assert by_name[GET]["part"] == "function" and by_name[GET]["group"] == "plain"
    assert details["rest"]["New packages"] == ["new-one 4"]
    one = await nights.get("/core/difference?name=homeassistant/components/climate/__init__.py")
    assert "-        raise ValueError" in one["diff"]
    text = (await nights.get("/core/report"))["text"]
    assert f"### `{GET}`" not in text and "The whole report has them" in text
    text = (await nights.get("/core/report?all=1"))["text"]
    assert f"### `{GET}`" in text
    assert "# Home Assistant 2030.2.0, after 2030.1.0" in text and "**No limit any more**" in text
    # Extensions are one question, and somebody's home is another one.
    assert "sandbox" in said["homeassistant/core.py"]
    assert "decide whether to install an update" in said["homeassistant/const.py"]
    # Nothing of the source stays, and it is not asked again.
    cache = nights.it._cache
    assert not [p for p in cache.rglob("*") if "ahead" in p.name and p.name != "ahead"]
    assert not any((cache / "ahead").iterdir())
    model.asked.clear()
    nights.told.clear()
    await nights.work()
    assert not model.asked and not nights.told

    # The next one comes before this one was installed. Only what is new in there is asked for.
    nights.core = ("2030.1.0", "2030.3.0")
    await nights.work()
    assert (await nights.about())["after"] == "2030.3.0" and "2030.3.0" in nights.told[
        "psm_ahead_core"
    ]
    assert {file for file, _ in model.asked} == {
        "homeassistant/const.py", "homeassistant/components/climate/more.py",
    }  # fmt: skip
    # It is installed now, and what was said of it stays.
    nights.core = ("2030.3.0", "2030.3.0")
    await nights.work()
    assert (await nights.about())["state"] == "done"


@pytest.mark.skipif(harness.node() is None, reason="needs Node.js")
async def test_it_stops_when_the_night_is_over(nights: Nights, model: Model, monkeypatch) -> None:  # noqa: F811
    await nights.client.put("/api/ai", json={"url": model.url})
    monkeypatch.setattr(ahead_, "_BATCH", 1)
    nights.core, nights.hour = ("2030.1.0", "2030.2.0"), 3
    asked: list[str] = []

    def says(_model: Model, file: str, _messages: list) -> list:
        if file == "the probe":
            return PROBED
        asked.append(file)
        if len(asked) == 1:
            nights.hour = 7
        return [finish()]

    model.says = says
    await nights.work()
    about = await nights.about()
    assert len(asked) == 1 and about["state"] == "open" and about["compared"]
    assert len({e["name"] for e in (await nights.get("/core"))["entries"] if not e["missed"]}) == 1

    # Another app after a restart, and somebody who does not want to wait. Then they do.
    nights.it = nights.client.app._state[AHEAD] = nights.make()
    post = nights.client.post
    assert (await post("/api/ahead/os", json={"do": "now"})).status == 400
    model.wait = asyncio.Event()
    await post("/api/ahead/core", json={"do": "now"})
    working = asyncio.create_task(nights.work())
    model.asked.clear()
    async with asyncio.timeout(60):
        while not model.asked:
            await asyncio.sleep(0.02)
    about = await nights.about()
    assert about["state"] == "reading" and about["done"] == 1 < about["units"] and about["now"]
    await post("/api/ahead/core", json={"do": "pause"})
    model.wait.set()
    model.wait = None
    await working
    assert (await nights.about())["state"] == "paused"
    nights.hour = 3
    await nights.work()
    assert len(asked) <= 2, "it is not for us to go on"
    await post("/api/ahead/core", json={"do": "on"})
    await nights.work()
    assert (await nights.about())["state"] == "done"
    assert asked.count(asked[0]) == 1, "what was said is not asked for again"


@pytest.mark.skipif(harness.node() is None, reason="needs Node.js")
async def test_a_server_that_is_no_help_has_not_read_it(
    nights: Nights,
    model: Model,  # noqa: F811
    monkeypatch,
) -> None:
    await nights.client.put("/api/ai", json={"url": model.url})
    nights.core, nights.hour = ("2030.1.0", "2030.2.0"), 3
    helps, sizes = False, []

    async def run(job: dict[str, Any], told: Any, *_: Any) -> bool:
        sizes.append(len(job["units"]))
        for unit in job["units"]:
            told({"event": "unit", "unit": unit["id"], "state": "running"})
            how = (
                {"state": "done", "summary": "Fine."}
                if helps
                else {"state": "failed", "why": "500"}
            )
            told({"event": "unit", "unit": unit["id"], **how})
        return True

    monkeypatch.setattr(harness, "run", run)
    monkeypatch.setattr(ahead_, "_TOO_MANY", 2)
    await nights.work()
    about = await nights.about()
    assert about["state"] == "open" and "fails with everything: 500" in about["why"]
    assert sum(sizes) < 4 and not nights.told, "and it has not gone on like that"
    assert nights.it._next() is None, "it has an hour"
    helps = True
    nights.it._trouble["core"] = (0.0, "")
    await nights.work()
    assert (await nights.about())["state"] == "done"
    assert not any(e["missed"] for e in (await nights.get("/core"))["entries"])


@pytest.mark.skipif(harness.node() is None, reason="needs Node.js")
async def test_the_system(nights: Nights, model: Model) -> None:  # noqa: F811
    await nights.client.put("/api/ai", json={"url": model.url})
    model.says = lambda _m, file, _s: (
        PROBED if file == "the probe" else [finish(f"This is {file}.")]
    )
    nights.system, nights.hour = ("1.0", "2.0"), 3
    await nights.work()
    assert (await nights.about("os"))["state"] == "done"
    details = await nights.get("/os")
    first_ = details["entries"][0]
    assert first_["name"].endswith("haos.config") and first_["group"] == "risks"
    assert first_["summary"].startswith("This is buildroot-external/kernel")
    assert details["rest"]["Programs in another version"] == ["locker: 1.0, now 1.1"]
    assert "2.0" in nights.told["psm_ahead_os"]


async def test_without_a_model_there_is_the_list(nights: Nights) -> None:
    nights.core, nights.hour = ("2030.1.0", "2030.2.0"), 3
    await nights.work()
    assert (await nights.about())["state"] == "open", "nobody has asked for it"
    await nights.client.post("/api/ahead/core", json={"do": "now"})
    await nights.work()
    assert (await nights.about())["state"] == "done"
    entries = (await nights.get("/core"))["entries"]
    assert {e["group"] for e in entries} == {"risks", "missed"}
    assert "an AI has noticed" not in nights.told["psm_ahead_core"]


async def test_what_goes_wrong_is_said_and_tried_again(nights: Nights, monkeypatch) -> None:
    nights.core = ("2030.1.0", "2030.9.0")  # which nobody has published
    now = lambda: nights.client.post("/api/ahead/core", json={"do": "now"})  # noqa: E731
    await nights.it.check()
    await now()
    await nights.work()
    about = await nights.about()
    assert about["state"] == "open" and "2030.9.0" in about["why"]
    nights.core = ("2030.1.0", "2030.2.0")
    monkeypatch.setattr(ahead_, "_free", lambda: 300)
    await nights.it.check()
    await now()
    await nights.work()
    assert "not enough memory free" in (await nights.about())["why"]
    monkeypatch.setattr(ahead_, "_free", lambda: 3000)
    await now()
    await nights.work()
    assert (await nights.about())["state"] == "done"
    # Somebody has installed the next one before it was looked through.
    nights.core = ("2030.2.0", "2030.3.0")
    await nights.it.check()
    nights.core = ("2030.3.0", "2030.3.0")
    await nights.it.check()
    assert (await nights.about())["state"] is None


@pytest.mark.parametrize(
    ("begin", "end", "hours"),
    [(1, 6, {1, 2, 3, 4, 5}), (22, 2, {22, 23, 0, 1}), (4, 4, set(range(24)))],
)
async def test_the_hours(
    nights: Nights, monkeypatch, begin: int, end: int, hours: set[int]
) -> None:
    monkeypatch.setattr(nights.it._ai, "server", lambda: harness.Server("http://x/v1", "m"))
    put_ = nights.client.put
    said = {"on": True, "from": begin, "to": end}
    assert (await (await put_("/api/ahead", json=said)).json())["from"] == begin
    found = set()
    for nights.hour in range(24):
        if nights.it._is_time():
            found.add(nights.hour)
    assert found == hours
    await put_("/api/ahead", json=said | {"on": False})
    assert not nights.it._is_time()
    assert (await put_("/api/ahead", json=said | {"to": 24})).status == 400
