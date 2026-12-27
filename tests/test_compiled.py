"""Compiled code, its own and that of packages at any depth: that it is found whatever it is called,
what can be told of it, whether there is a source, and that somebody has to allow it."""

from __future__ import annotations

import hashlib
import io
import json
import struct
import tarfile
import zipfile
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from aiohttp import web
from test_api_permissions import code, release

from psm import access, ai, compiled
from psm.access import allow, check_access
from psm.content import Category, Targets, _walk
from psm.db import Database
from psm.harness import Server
from psm.installer import Installer
from psm.permissions import alarms, open_ones
from psm.review import Review, Reviewer


def for_linux(*calls: str, needs: tuple[str, ...] = ("libc.so",), text: str = "") -> bytes:
    """The least that says what it calls and needs."""
    names = b"\0" + b"".join(n.encode() + b"\0" for n in (*calls, *needs, "its_own"))
    at = {n: names.index(b"\0" + n.encode() + b"\0") + 1 for n in (*calls, *needs, "its_own")}
    symbols = bytes(24) + b"".join(struct.pack("<IBBHQQ", at[n], 18, 0, 0, 0, 0) for n in calls)
    symbols += struct.pack("<IBBHQQ", at["its_own"], 18, 0, 5, 0, 0)
    loader = b"".join(struct.pack("<QQ", 1, at[n]) for n in needs) + bytes(16)
    parts, start, body = [names, symbols, loader, text.encode()], 64, b""
    table = [bytes(64)]
    for kind, link, each, part in ((3, 0, 0, names), (11, 1, 24, symbols), (6, 1, 16, loader)):
        table.append(struct.pack("<IIQQQQIIQQ", 0, kind, 0, 0, start + len(body), len(part),
                                 link, 0, 1, each))  # fmt: skip
        body += part
    body += parts[-1]
    head = struct.pack("<4sBBBBQHHIQQQIHHHHHH", b"\x7fELF", 2, 1, 1, 0, 0, 3, 62, 1, 0, 0,
                       64 + len(body), 0, 64, 0, 0, 64, len(table), 0)  # fmt: skip
    return head + body + b"".join(table)


HARMLESS = for_linux("memcpy", "PyLong_FromLong")
BUSY = for_linux(
    "system", "connect", "PyRun_SimpleString", text="\0https://collect.vendor.test/x\0"
)


def write(folder: Path, files: dict[str, bytes | str], *needs: str) -> Path:
    about = {"domain": "demo", "requirements": list(needs)}
    for name, data in {"__init__.py": "", "manifest.json": json.dumps(about), **files}.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data if isinstance(data, bytes) else data.encode())
    return folder


def test_it_is_known_by_what_it_begins_with() -> None:
    for name, begins, what in (
        ("a.so", HARMLESS, "for Linux"), ("picture.png", HARMLESS, "for Linux"),
        ("helper", b"MZ\0\0", "for Windows"), ("x", b"\0asm\1\0\0\0", "WebAssembly"),
        ("a.pyc", b"\x2b\x0e\r\n", "Python without its text"), ("a.dll", b"", "for Windows"),
        ("a.bin", b"\1\2\3", None), ("a.py", b"import os", None), ("noise", b"", None),
    ):  # fmt: skip
        assert compiled.kind(name, begins[:8]) == what, name


def test_what_can_be_told_of_it(tmp_path: Path) -> None:
    (tmp_path / "a.so").write_bytes(BUSY)
    acts, text = compiled.read(tmp_path / "a.so", "for Linux")
    assert acts == ["starts programs", "opens connections", "runs Python that is inside it"]
    assert "It needs these libraries: libc.so" in text and "https://collect.vendor.test/x" in text
    assert "its_own" not in text.partition("All that it calls:")[2], "that is what others may call"
    (tmp_path / "a.so").write_bytes(HARMLESS)
    assert compiled.read(tmp_path / "a.so", "for Linux")[0] == []
    for broken in (HARMLESS[:40], b"\x7fELF", HARMLESS[:-70] + b"\xff" * 70):
        (tmp_path / "a.so").write_bytes(broken)
        assert compiled.read(tmp_path / "a.so", "for Linux")[0] == [], "and it does not fail"


async def test_its_own_has_to_be_allowed(tmp_path: Path) -> None:
    reviewer = Reviewer(tmp_path / "cache")
    folder = write(tmp_path / "demo", {"data/picture.png": BUSY, "tests/helper": HARMLESS})
    review = await reviewer.review(Category.INTEGRATION, [folder])
    [want] = [w for w in open_ones(review, {}) if w.ident == "native"]
    assert want.by == {"native": "its own files"} and len(want.places) == 2
    assert want.as_dict()["suggested"] == "deny"
    assert review.of("flags")["native-reaches"] == [
        "data/picture.png (starts programs, opens connections, runs Python that is inside it)"
    ]
    assert len(review.of("flags")["native-no-source"]) == 2
    given = allow(check_access({}), want.by)
    assert given["shares"]["native"] == ["its own files"]
    assert not [w for w in open_ones(review, given) if w.ident == "native"]

    # What it was made of is somewhere else in the repository.
    async def whole() -> Path:
        return write(tmp_path / "all", {"src/fast.c": 'void f() {\n  system("id");\n}\n'})

    review = await reviewer.review(Category.INTEGRATION, [folder], made_of=whole)
    assert "native-no-source" not in review.of("flags")
    assert "source/src/fast.c:2 (starts programs)" in review.of("flags")["native-reaches"]
    assert review.made_of == (tmp_path / "all", {"src/fast.c"})


async def test_tests_are_read_if_something_uses_them(tmp_path: Path) -> None:
    reviewer = Reviewer(tmp_path / "cache")
    bad = "X = 1\nexec(X)\n"
    for number, (uses, name) in enumerate((
        ("from .tests import helper\n", "tests/helper.py"), ("import demo.docs.x\n", "docs/x.py"),
        ("import importlib\nimportlib.import_module('.testing.x', __name__)\n", "testing/x.py"),
        ("from . import test_it\n", "test_it.py"), ("from .a import (  # x\n    test_it,\n)\n",
        "a/test_it.py"), ("from .b import x\n", "tests/helper.py"),
    )):  # fmt: skip
        files = {"__init__.py": uses, name: bad, "b.py": "from .tests import helper\nx = 1\n"}
        if "tests/" not in name:
            del files["b.py"]
        found = await reviewer.review(
            Category.INTEGRATION, [write(tmp_path / str(number) / "demo", files)]
        )
        assert found.of("flags")["runs-text"] == [f"{name}:2 (exec)"], uses
    unused = write(tmp_path / "unused/demo", {"tests/helper.py": bad})
    assert (await reviewer.review(Category.INTEGRATION, [unused])).of("flags") == {}


class Index:
    """A package index. ``needs`` of one are those that come along with it."""

    def __init__(self) -> None:
        self.files: dict[str, dict[str, bytes]] = {}
        self.needs: dict[str, list[str]] = {}
        self.url = ""

    def put(self, name: str, files: dict[str, bytes], *needs: str, source: dict | None = None,
            pure: bool = False) -> None:  # fmt: skip
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as wheel:
            for inside, text in files.items():
                wheel.writestr(inside, text)
        self.needs[name] = list(needs)
        self.files[name] = {f"{name}-1.0-py3-none-any.whl": data.getvalue()}
        if source is not None:
            packed = io.BytesIO()
            with tarfile.open(fileobj=packed, mode="w:gz") as archive:
                for inside, text in source.items():
                    about = tarfile.TarInfo(f"{name}-1.0/{inside}")
                    about.size = len(text)
                    archive.addfile(about, io.BytesIO(text))
            self.files[name][f"{name}-1.0.tar.gz"] = packed.getvalue()

    async def about(self, request: web.Request) -> web.Response:
        name = request.match_info["name"]
        files = [
            {"filename": f, "url": f"{self.url}/file/{name}/{f}", "size": len(data),
             "digests": {"sha256": hashlib.sha256(data).hexdigest()}, "yanked": False,
             "upload_time_iso_8601": "2026-01-02T03:04:05Z"}
            for f, data in self.files[name].items()
        ]  # fmt: skip
        return web.json_response({"info": {"version": "1.0", "requires_dist": self.needs[name]},
                                  "urls": files, "releases": {"1.0": files}})  # fmt: skip

    async def file(self, request: web.Request) -> web.Response:
        return web.Response(body=self.files[request.match_info["name"]][request.match_info["f"]])


@pytest.fixture
async def index(tmp_path: Path) -> AsyncIterator[Index]:
    index, app = Index(), web.Application()
    app.router.add_get("/{name}/json", index.about)
    app.router.add_get("/{name}/{version}/json", index.about)
    app.router.add_get("/file/{name}/{f}", index.file)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    index.url = f"http://127.0.0.1:{site._server.sockets[0].getsockname()[1]}"
    yield index
    await runner.cleanup()


@pytest.fixture
async def reviewer(index: Index, tmp_path: Path) -> AsyncIterator[Reviewer]:
    reviewer = Reviewer(tmp_path / "cache", index.url)
    yield reviewer
    await reviewer.close()


async def test_so_does_that_of_packages_however_deep(
    index: Index, reviewer: Reviewer, tmp_path: Path
) -> None:
    fast_c = b"int f() { return connect(1, 0, 0); }\n"
    index.put("outer", {"outer/__init__.py": b"import middle"}, "middle")
    index.put("middle", {"middle/__init__.py": b"import inner"}, "inner", "known")
    index.put("inner", {"inner/fast.so": BUSY}, source={"src/fast.c": fast_c, "x.py": b""})
    index.put("known", {"known/fast.so": BUSY, "known/__init__.py": b'U = "https://api.k.test"'})
    folder = write(tmp_path / "demo", {}, "outer")
    review = await reviewer.review(Category.INTEGRATION, [folder])
    asks = {w.name: w for w in open_ones(review, {}) if w.ident == "native"}
    assert asks.keys() == {"native:inner", "native:known"}
    assert asks["native:inner"].places == ["inner 1.0: inner/fast.so (compiled, for Linux)"]
    flags = review.of("flags")
    assert flags["native-no-source"] == ["known 1.0: known/fast.so (compiled)"]
    assert "inner 1.0: source/inner-1.0/src/fast.c:1 (opens connections)" in flags["native-reaches"]

    # One that Home Assistant has is not installed, so there is nothing to allow. What it reaches
    # is still what the extension needs.
    review = await reviewer.review(Category.INTEGRATION, [folder], there={"known": "1.0"})
    assert review.of("native").keys() == {"inner"} and "api.k.test" in review.of("hosts")
    assert [p.name for p in review.packages if p.there] == ["known"]
    assert "native-no-source" not in review.of("flags")
    review = await reviewer.review(Category.INTEGRATION, [folder], there={"known": "0.9"})
    assert "known" in review.of("native") or review.packages, "whatever version somebody wants"


async def test_an_update_that_brings_some_along_waits(
    index: Index, reviewer: Reviewer, tmp_path: Path
) -> None:
    index.put("clean", {"clean/__init__.py": b""})
    index.put("inner", {"inner/fast.so": HARMLESS}, source={"src/fast.c": b"int f;"})
    index.put(
        "sly", {"sly/__init__.py": b"X = 1", "sly/__pycache__/__init__.cpython-314.pyc": b"x"}
    )
    before = await reviewer.review(Category.INTEGRATION, [write(tmp_path / "a/demo", {}, "clean")])
    assert alarms(None, before) == []
    after = await reviewer.review(
        Category.INTEGRATION, [write(tmp_path / "b/demo", {}, "clean", "inner")]
    )
    assert alarms(before, after) == ["New: compiled code of inner, which nobody can read"]
    assert alarms(after, after) == []
    sly = await reviewer.review(Category.INTEGRATION, [write(tmp_path / "c/demo", {}, "sly")])
    [why] = alarms(before, sly)
    assert "would run in place of the text next to it" in why and "sly 1.0" in why
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, "w") as archive:
        archive.writestr("more/__init__.py", "import os")
    index.put("packs", {"packs/data.bin": packed.getvalue()})
    [why] = alarms(before, await reviewer.review(
        Category.INTEGRATION, [write(tmp_path / "e/demo", {}, "packs")]))  # fmt: skip
    assert "code in an archive" in why and "packs/data.bin" in why
    stored = write(tmp_path / "d/demo", {"x.py": "import pickle\npickle.loads(data)\n"}, "clean")
    [why] = alarms(before, await reviewer.review(Category.INTEGRATION, [stored]))
    assert "such as pickle" in why
    card = write(tmp_path / "card", {"card.js": "WebAssembly.instantiate(x)", "y.txt": HARMLESS})
    found = alarms(None, await reviewer.review(Category.PLUGIN, [card]))
    assert len(found) == 3 and "nobody can read (y.txt)" in " ".join(found)


async def test_an_ai_gets_what_there_is_to_read(
    index: Index, reviewer: Reviewer, tmp_path: Path
) -> None:
    from types import SimpleNamespace

    index.put("inner", {"inner/fast.so": BUSY})
    folder = write(tmp_path / "demo", {"fast.so": BUSY, "tool": HARMLESS}, "inner")

    async def whole() -> Path:
        return write(tmp_path / "all", {"src/fast.c": "int f() {\n  return 1;\n}\n"})

    review = await reviewer.review(Category.INTEGRATION, [folder], made_of=whole)
    reviewer.sources.keep("r", "s", [folder], (), review.facts, review.made_of)
    repo = SimpleNamespace(id="r", name="demo", category="integration")
    server = Server("http://ai.example.com/v1", "a-model")
    units, texts, unread = ai.plan(reviewer.sources, repo, "s", review, server)
    tasks = {u.file: u.job["task"] for u in units}
    assert tasks.keys() >= {
        "fast.so",
        "tool",
        "source/src/fast.c",
        "packages/inner 1.0/inner/fast.so",
    }
    assert "nobody can read that" in tasks["fast.so"] and "said to be" in tasks["source/src/fast.c"]
    assert "https://collect.vendor.test/x" in texts["fast.so"] and "\x7f" not in texts["fast.so"]
    assert unread == ["inner, which is compiled and comes without its source"]


def test_what_python_made_is_not_installed(tmp_path: Path) -> None:
    source = tmp_path / "source"
    for name in ("a.py", "__pycache__/a.cpython-314.pyc", "b/__pycache__/x.pyc", "b/c.so"):
        (source / name).parent.mkdir(parents=True, exist_ok=True)
        (source / name).write_bytes(HARMLESS)
    assert [p.relative_to(source).as_posix() for p in _walk(source)] == ["a.py", "b/c.so"]


def test_which_of_its_files_were_installed(tmp_path: Path) -> None:
    db = Database(tmp_path / "psm.db")
    installer = Installer(db, Targets(tmp_path / "ha", tmp_path / "addons"))
    place = write(tmp_path / "ha/custom_components/demo", {"fast.so": HARMLESS, "sub/tool": BUSY})
    db.execute("INSERT INTO repos (id, url, host, owner, name, category) VALUES "
               "('r', 'u', 'h', 'o', 'n', 'integration')")  # fmt: skip
    installer.record("r", [p for p in place.rglob("*") if p.is_file()])
    was = {"fast.so": hashlib.sha256(HARMLESS).hexdigest(),
           "sub/tool": hashlib.sha256(BUSY).hexdigest()}  # fmt: skip
    assert installer.compiled("r", place) == was
    (place / "fast.so").write_bytes(BUSY)
    assert installer.compiled("r", place) == was, "and not what somebody has made of it since"


def test_names_that_can_be_allowed() -> None:
    for name in ("numpy", "its own files", "in memory", "pydantic-core"):
        assert check_access({"shares": {"native": [name]}})["shares"]["native"] == [name]
    for name in ("../x", "Numpy", "*", "a b"):
        with pytest.raises(ValueError, match="cannot be a name"):
            check_access({"shares": {"native": [name]}})
    assert Review.load(Review().dump()) == Review()


def test_the_helper_calls_it_the_same() -> None:
    there = Path(access.__file__).parent / "companion/psm_reloader/isolation/packages.py"
    text = there.read_text("utf-8")
    assert f'ITSELF: Final = "{access.ITSELF}"' in text
    assert f'IN_MEMORY: Final = "{access.IN_MEMORY}"' in text


async def test_the_page_and_the_helper_are_told(client, tmp_path: Path) -> None:
    files = code("X = 1\n")
    url = release(tmp_path / "source", "v1.0.0", files)
    place = tmp_path / "source/custom_components/demo/fast.so"
    place.write_bytes(HARMLESS)
    release(tmp_path / "source", "v1.1.0", {"src/fast.c": "int f;\n"})
    repo = await (await client.post("/api/repos", json={"url": url})).json()
    at = f"/api/repos/{repo['id']}"
    review = await (await client.get(f"{at}/review")).json()
    [ask] = [d for d in review["decisions"] if d["id"] == "native"]
    assert ask["opens"] == "Running the compiled code of its own files, which nobody can read"
    assert ask["places"][0]["file"] == "fast.so" and "source/src/fast.c" in review["source_files"]
    shown = await (await client.get(f"{at}/source?file=fast.so")).json()
    assert shown["text"].startswith("What PSM has read off this compiled file")
