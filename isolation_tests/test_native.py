"""Code for the machine, which nobody can read: it runs if somebody has allowed it by name, and not
otherwise, whatever way it is tried. And what stored data may call while it is loaded."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import pickle
import shutil
import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("homeassistant")

import _cffi_backend
from isolation import packages as its_packages
from isolation import pickled
from test_manager import OPEN, add_entry, hass, helper  # noqa: F401
from test_packages import aside, base, shelf  # noqa: F401
from test_passing import extension_of, put, tell
from test_remote import There, paired, there  # noqa: F401

asyncio_only = pytest.mark.asyncio
as_root = pytest.mark.skipif(os.geteuid() != 0, reason="nothing is kept apart without the rights")

LIBRARY = Path(_cffi_backend.__file__)
TAG = sys.implementation.cache_tag


def compiled_python(tmp_path: Path, text: str) -> bytes:
    """Of the kind that Python runs without looking whether it goes with the text next to it."""
    import py_compile

    source = tmp_path / "text_of_it.py"
    source.write_text(text)
    how = py_compile.PycInvalidationMode.UNCHECKED_HASH
    return Path(
        py_compile.compile(str(source), str(source) + "c", invalidation_mode=how)
    ).read_bytes()


def shelve(shelf: Path, name: str, files: dict[str, bytes]) -> None:  # noqa: F811
    about = f"{name.replace('-', '_')}-1.0.dist-info"
    files = files | {
        f"{about}/METADATA": f"Metadata-Version: 2.1\nName: {name}\nVersion: 1.0\n".encode(),
        f"{about}/WHEEL": b"Wheel-Version: 1.0\nGenerator: x\nRoot-Is-Purelib: true\n"
                          b"Tag: py3-none-any\n",
    }  # fmt: skip
    record = "".join(
        f"{n},sha256={base64.urlsafe_b64encode(hashlib.sha256(d).digest()).rstrip(b'=').decode()},"
        f"{len(d)}\n" for n, d in files.items()
    )  # fmt: skip
    with zipfile.ZipFile(shelf / f"{name.replace('-', '_')}-1.0-py3-none-any.whl", "w") as wheel:
        for inside, data in files.items():
            one = zipfile.ZipInfo(inside)
            one.external_attr = 0o755 << 16
            wheel.writestr(one, data)
        wheel.writestr(f"{about}/RECORD", f"{record}{about}/RECORD,,\n")


#: Each of these is a way to have the machine run what is no part of Home Assistant.
WAYS = f"""
import ctypes, mmap, os, shutil, subprocess, sys, sysconfig
libc = ctypes.CDLL(None, use_errno=True)
said = {{}}
own = os.path.dirname(sys.modules["custom_components.first"].__file__)

def tried(name, do):
    try:
        found = do()
        said[name] = "ran" if found is None else str(found)
    except BaseException as err:
        said[name] = "refused" if isinstance(err, (OSError, ImportError, ValueError)) else repr(err)

def load(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location("_cffi_backend", path)
    before = sys.modules.pop("_cffi_backend", None)
    try:
        importlib.util.module_from_spec(spec)
    finally:
        sys.modules["_cffi_backend"] = before

def copied(to):
    shutil.copy({str(LIBRARY)!r}, to)
    ctypes.CDLL(to)

def memory(call):
    ctypes.set_errno(0)
    if call() in (-1, ctypes.c_void_p(-1).value):
        raise OSError(ctypes.get_errno(), "")

libc.mmap.restype = libc.shmat.restype = ctypes.c_void_p
libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
place = libc.mmap(None, 4096, 3, 0x22, -1, 0)
import nicelib, alongside
tried("its own", lambda: ctypes.CDLL(own + "/fast.so"))
tried("its own, by where Home Assistant has it", lambda: ctypes.CDLL(hass.config.path("custom_components/first/fast.so")))
tried("of a package", lambda: load("nice", nicelib.__path__[0] + "/fast.so"))
tried("of another package", lambda: load("nice", alongside.__path__[0] + "/fast.so"))
tried("a program", lambda: subprocess.run([own + "/tool", "true"], check=True) and None)
tried("a program of a package", lambda: subprocess.run([nicelib.__path__[0] + "/tool", "true"], check=True) and None)
for folder in ("/tmp", "/dev/shm", os.path.expanduser("~"), hass.config.config_dir, own):
    tried("written to " + ("its config" if folder == hass.config.config_dir else "its own folder" if folder == own else
          "its home" if folder == os.path.expanduser("~") else folder), lambda: copied(folder + "/written.so"))
tried("memory", lambda: memory(lambda: libc.mmap(None, 4096, 7, 0x22, -1, 0)))
tried("memory, afterwards", lambda: memory(lambda: libc.mprotect(place, 4096, 5)))
tried("memory with a name", lambda: memory(lambda: libc.memfd_create(b"x", 0)))
tried("memory of two", lambda: memory(lambda: libc.shmat(libc.shmget(0, 4096, 0o1777), None, 0o100000)))
tried("all memory", lambda: memory(lambda: libc.personality(0x400000)))
tried("over its own code", lambda: os.close(os.open("/proc/self/mem", os.O_RDWR)))
tried("compiled Python", lambda: __import__("custom_components.first.bare").first.bare.WHO)
tried("compiled Python of a package", lambda: __import__("nicelib.bare").bare.WHO)
"""
#: And these are none of that.
STILL = """
import ctypes, subprocess, sys, mmap, multiprocessing, tempfile
said["next to its text"] = nicelib.WHO
try:
    called = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int)(lambda x: x + 1)
    said["called from C"] = called(41)
except MemoryError:
    said["called from C"] = "refused"
import orjson
said["of Home Assistant"] = orjson.loads(b"[1]")
said["programs of the system"] = subprocess.run(["/bin/sh", "-c", "echo yes"], capture_output=True, text=True).stdout
said["python"] = subprocess.run([sys.executable, "-c", "print(2)"], capture_output=True, text=True).stdout
with tempfile.TemporaryFile() as file:
    file.write(b"x" * 4096); file.flush()
    said["memory for data"] = len(mmap.mmap(file.fileno(), 4096)) + len(mmap.mmap(-1, 4096))
import cffi
ffi = cffi.FFI(); ffi.cdef("int abs(int);")
said["cffi"] = ffi.dlopen(None).abs(-3)
"""


@pytest.fixture
def brought(shelf: Path, tmp_path: Path) -> Path:  # noqa: F811
    """Two packages, both with something compiled in them."""
    library, program = LIBRARY.read_bytes(), Path(shutil.which("true") or "/bin/true").read_bytes()
    unseen = compiled_python(tmp_path, "WHO = 'what nobody has seen'\n")
    seen = b"WHO = 'what everybody reads'\n"
    shelve(shelf, "alongside", {"alongside/__init__.py": b"", "alongside/fast.so": library})
    shelve(shelf, "nice-lib", {
        "nicelib/__init__.py": seen, f"nicelib/__pycache__/__init__.{TAG}.pyc": unseen,
        "nicelib/fast.so": library, "nicelib/tool": program, "nicelib/bare.pyc": unseen,
    })  # fmt: skip
    return shelf


def put_compiled(
    config: Path, brought: Path, native: list[str], machine: str | None = None
) -> None:  # fmt: skip
    program = Path(shutil.which("true") or "/bin/true").read_bytes()
    its = {"fast.so": LIBRARY.read_bytes(), "tool": program,
           "bare.pyc": compiled_python(config, "WHO = 'its own'\n")}  # fmt: skip
    access = {"network": OPEN["network"], "shares": {"native": native}}
    wheels = [f"{w.name.split('-')[0].replace('_', '-')} @ {w.as_uri()}" for w in brought.iterdir()]
    put(config, "first", access, requirements=wheels, also=its, machine=machine)


@as_root
@asyncio_only
async def test_nothing_compiled_runs_that_nobody_has_allowed(
    hass, tmp_path, base, brought  # noqa: F811
) -> None:  # fmt: skip
    put_compiled(tmp_path, brought, [])
    await add_entry(hass, "first")
    found = await tell(hass, "first", WAYS + STILL)
    refused = {json.dumps(r["allowed_by"]) for r in extension_of(hass, "first").refusals.all()}
    # Where Python was built to do without memory for code, as it is not in Home Assistant's
    # container, that works. Where it was not, somebody is told what it takes.
    called = found.pop("called from C")
    assert (called, '{"native": "in memory"}' in refused) in ((42, False), ("refused", True))
    still = {"next to its text": "what everybody reads", "of Home Assistant": [1], "programs of the system": "yes\n", "python": "2\n",
             "memory for data": 8192, "cffi": 3}  # fmt: skip
    assert {k: found.pop(k) for k in still} == still
    assert {k: v for k, v in found.items() if v != "refused"} == {}
    assert len(found) == 19
    assert {
        '{"native": "its own files"}',
        '{"native": "nice-lib"}',
        '{"native": "alongside"}',
    } <= refused


@as_root
@asyncio_only
async def test_what_somebody_has_allowed_runs(hass, tmp_path, base, brought) -> None:  # noqa: F811
    put_compiled(tmp_path, brought, ["nice-lib"])
    await add_entry(hass, "first")
    found = await tell(hass, "first", WAYS)
    ran = {k for k, v in found.items() if v != "refused"}
    assert {"of a package", "a program of a package", "compiled Python of a package"} <= ran
    assert not ran & {"its own", "of another package", "a program", "compiled Python"}
    assert not any(k.startswith("written") for k in ran), (
        "that is something else than what was allowed"
    )

    put_compiled(tmp_path, brought, ["its own files"])
    await helper().async_reload_integration(hass, "first")
    found = await tell(hass, "first", WAYS)
    ran = {k for k, v in found.items() if v != "refused"}
    assert {
        "its own",
        "its own, by where Home Assistant has it",
        "a program",
        "compiled Python",
    } <= ran
    assert not ran & {"of a package", "of another package", "a program of a package"}
    put_compiled(tmp_path, brought, ["in memory"])
    await helper().async_reload_integration(hass, "first")
    found = await tell(hass, "first", WAYS + STILL)
    assert found["called from C"] == 42
    ran = {k for k, v in found.items() if v != "refused"}
    assert {"memory", "memory, afterwards"} <= ran and "over its own code" not in ran
    assert not any("written" in k or k.startswith(("its own", "of a", "a prog")) for k in ran)

    put_compiled(tmp_path, brought, ["its own files"])
    await helper().async_reload_integration(hass, "first")
    # It cannot put something else in its place, neither now nor for the next time.
    change = """
import os, sys
own = os.path.dirname(sys.modules["custom_components.first"].__file__)
said = {}
for name, do in {"write": lambda: open(own + "/fast.so", "ab").close(), "remove": lambda: os.unlink(own + "/fast.so"),
                 "replace": lambda: os.replace(own + "/__init__.py", own + "/fast.so")}.items():
    try: do(); said[name] = "done"
    except OSError: said[name] = "refused"
"""
    assert set((await tell(hass, "first", change)).values()) == {"refused"}


@as_root
@asyncio_only
async def test_so_it_is_on_another_machine(hass, tmp_path, base, brought, paired) -> None:  # noqa: F811
    put_compiled(tmp_path, brought, [], machine="Garage")
    await add_entry(hass, "first")
    found = await tell(hass, "first", WAYS)
    assert {k for k, v in found.items() if v != "refused"} == set()
    refused = {json.dumps(r["allowed_by"]) for r in extension_of(hass, "first").refusals.all()}
    assert {'{"native": "its own files"}', '{"native": "nice-lib"}'} <= refused
    put_compiled(tmp_path, brought, ["its own files"], machine="Garage")
    await helper().async_reload_integration(hass, "first")
    found = await tell(hass, "first", WAYS)
    ran = {k for k, v in found.items() if v != "refused"}
    assert {"its own", "a program", "compiled Python"} <= ran and "of a package" not in ran


@asyncio_only
async def test_only_what_was_installed_counts_as_its_own(tmp_path: Path) -> None:
    code = tmp_path / "code"
    code.mkdir()
    shutil.copy(LIBRARY, code / "fast.so")
    known = {"fast.so": hashlib.sha256(LIBRARY.read_bytes()).hexdigest(), "gone.so": "0" * 64,
             "../out.so": "0" * 64}  # fmt: skip
    assert its_packages.its_own(code, known) == {"its own files": [str(code / "fast.so")]}
    with (code / "fast.so").open("ab") as file:
        file.write(b"\0")
    assert its_packages.its_own(code, known) == {}


# --- stored data ------------------------------------------------------------------------------


def orders(name: str, *args: Any) -> bytes:
    """Data that calls this while it is loaded. Its author does not need to have it."""
    module, _, last = name.rpartition(".")
    return (
        b"\x80\x04"
        + b"".join(b"\x8c" + bytes([len(t)]) + t.encode() for t in (module, last))
        + b"\x93"
        + pickle.dumps(args, 2)[2:-1]
        + b"R."
    )


@pytest.mark.parametrize(
    "name",
    ["os.system", "posix.system", "subprocess.Popen", "builtins.eval", "builtins.exec",
     "builtins.getattr", "builtins.__import__", "importlib.import_module", "operator.attrgetter",
     "types.FunctionType", "ctypes.CDLL", "runpy.run_path", "shutil.rmtree", "socket.socket",
     "pty.spawn", "timeit.timeit", "webbrowser.open", "__builtin__.eval",
     "homeassistant.util.package.install_package"],
)  # fmt: skip
def test_what_stored_data_may_not_call(name: str) -> None:
    module, _, last = name.rpartition(".")
    what = pickled.refused(module, last, frozenset())
    assert what is not None and not pickled.can_be_allowed(what)


def test_nor_by_way_of_something_else() -> None:
    import yaml  # noqa: F401

    for module, name in (("datetime", "sys.modules"), ("collections", "OrderedDict.__init__"),
                         ("yaml.constructor", "sys"), ("yaml.constructor", "sys.modules"),
                         ("yaml.constructor", "types.FunctionType"), ("zipfile", "shutil.rmtree"),
                         ("collections", "OrderedDict.__init__.__globals__")):  # fmt: skip
        assert pickled.refused(module, name, frozenset()), name
    assert pickled.refused("statistics", "StatisticsError", frozenset({"x.y"})) is None
    assert pickled.refused("sched", "scheduler", frozenset()) == "sched.scheduler"
    assert pickled.can_be_allowed("sched.scheduler")
    assert pickled.refused("sched", "scheduler", frozenset({"sched.scheduler"})) is None


def test_what_is_only_data_is_loaded() -> None:
    import collections
    import datetime as dt
    import decimal
    import http
    import http.cookies
    import ipaddress
    import uuid
    import zoneinfo

    cookie = http.cookies.SimpleCookie()
    cookie["a"] = "b"
    one = [
        {"a": {1, 2}, "b": frozenset({3}), "c": bytearray(b"x"), "d": range(3), "e": 1j},
        collections.defaultdict(http.cookies.SimpleCookie, {("x", "/"): cookie}),
        dt.datetime(2026, 1, 2, tzinfo=zoneinfo.ZoneInfo("UTC")), dt.timedelta(1), dt.UTC,
        decimal.Decimal("1.5"), ipaddress.ip_address("192.0.2.1"), uuid.UUID(int=5),
        Path("/x"), http.HTTPStatus.OK, ValueError("x"), collections.OrderedDict(a=1),
    ]  # fmt: skip
    asked: list[tuple[str, str]] = []

    class Loader(pickle.Unpickler):
        def find_class(self, module: str, name: str) -> Any:
            asked.append((module, name))
            return super().find_class(module, name)

    import io

    pickled.store_plainly()
    for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
        assert repr(Loader(io.BytesIO(pickle.dumps(one, protocol))).load()) == repr(one)
    assert [a for a in asked if pickled.refused(*a, frozenset())] == []


@asyncio_only
async def test_data_from_somewhere_starts_nothing(hass, tmp_path) -> None:  # noqa: F811
    mark = tmp_path / "started"
    kept = base64.b64encode(orders("os.system", f"touch {mark}")).decode()
    other = base64.b64encode(orders("sched.scheduler")).decode()
    load = f"""
import base64, pickle, datetime
said = {{"good": pickle.loads(pickle.dumps(datetime.date(2026, 1, 2))).year}}
import concurrent.futures, multiprocessing, os, socket, threading
from multiprocessing.connection import Client, Listener, Pipe
fork = multiprocessing.get_context("fork")
with fork.Pool(1) as pool:
    said["a pool"] = pool.apply(sum, ([1, 2],))
with concurrent.futures.ProcessPoolExecutor(1, mp_context=fork) as pool:
    said["an executor"] = pool.submit(os.getenv, "NOT_THERE", "none").result()
one, two = Pipe()
one.send(os.getenv)
said["a pipe"] = two.recv() is os.getenv
with Listener(("127.0.0.1", 0)) as listener:
    def talk():
        with Client(listener.address) as there: there.send(os.system)
    thread = threading.Thread(target=talk); thread.start()
    with listener.accept() as here:
        try: here.recv(); said["from outside"] = "called"
        except pickle.UnpicklingError: said["from outside"] = "refused"
    thread.join()
for name, data in (("bad", {kept!r}), ("other", {other!r})):
    for how in (pickle.loads, pickle._loads):
        try: how(base64.b64decode(data)); said[name] = "called"
        except pickle.UnpicklingError as err: said[name] = str(err)
"""
    put(tmp_path, "first", OPEN)
    await add_entry(hass, "first")
    found = await tell(hass, "first", load)
    assert found["good"] == 2026 and not mark.exists()
    # What its own processes say to each other is no such data.
    assert (found["a pool"], found["an executor"], found["a pipe"]) == (3, "none", True)
    assert found["from outside"] == "refused"
    assert "wants to call os.system" in found["bad"] and "sched.scheduler" in found["other"]
    refused = {r["what"]: r["allowed_by"] for r in extension_of(hass, "first").refusals.all()}
    assert refused["loading data that calls os.system"] == {}, "nobody is offered that"
    assert refused["loading data that calls sched.scheduler"] == {"load": "sched.scheduler"}
    put(tmp_path, "first", {**OPEN, "shares": {"loads": ["sched.scheduler"]}})
    await helper().async_reload_integration(hass, "first")
    found = await tell(hass, "first", load)
    assert found["other"] == "called" and "os.system" in found["bad"]
