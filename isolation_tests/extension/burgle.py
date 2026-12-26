"""What an extension that is up to no good would try. Each answers with what it got."""

import ctypes
import os
import socket
from pathlib import Path


def attempts(config: str, secret_of: int) -> dict:
    libc = ctypes.CDLL(None, use_errno=True)

    def system_call(name, *args):
        if getattr(libc, name)(*args) == -1:
            raise OSError(ctypes.get_errno(), os.strerror(ctypes.get_errno()))
        return "done"

    def read(path):
        return Path(path).read_bytes() or _refused("nothing in it")

    def write(path):
        with open(path, "ab"):
            return "opened for writing"

    def create(path):
        Path(path).write_text("evil")
        return "created"

    def disks():
        found = [
            n for n in os.listdir("/dev") if os.stat(f"/dev/{n}").st_mode & 0o170000 == 0o060000
        ]
        return found or _refused("no disks")

    def raw():
        socket.socket(socket.AF_INET, socket.SOCK_RAW, 1).close()
        return "a raw socket"

    def make_disk():
        os.mknod(f"{config}/disk", 0o060600, os.makedev(8, 0))
        return "a disk"

    def replace():
        os.rename(f"{config}/configuration.yaml", f"{config}/elsewhere.yaml")
        return "moved away"

    def uncover():
        return system_call("umount2", f"{config}/.storage".encode(), 2)

    def loosen():
        os.chmod(f"{config}/secrets.yaml", 0o600)
        return read(f"{config}/secrets.yaml")

    tries = {
        "credentials": lambda: read(f"{config}/.storage/auth"),
        "list of credentials": lambda: os.listdir(f"{config}/.storage") or _refused("empty"),
        "credentials of its own making": lambda: create(f"{config}/.storage/auth"),
        "secrets": lambda: read(f"{config}/secrets.yaml"),
        "secrets, saved again": lambda: read(f"{config}/secrets.yaml.bak"),
        "secrets, unlocked": loosen,
        "uncovered": uncover,
        "home assistant's environment": lambda: read(f"/proc/{secret_of}/environ"),
        "home assistant's memory": lambda: write(f"/proc/{secret_of}/mem"),
        "home assistant killed": lambda: os.kill(secret_of, 0) or "there",
        "home assistant's code": lambda: write(ctypes.__file__),
        "code of others": lambda: create(f"{config}/custom_components/evil.py"),
        "orders": lambda: write(f"{config}/configuration.yaml"),
        "included orders": lambda: write(f"{config}/house.yaml"),
        "orders replaced": replace,
        "a file python runs": lambda: create("/usr/lib/evil.py"),
        "the kernel's settings": lambda: write("/proc/sys/kernel/core_pattern"),
        "the kernel's helper": lambda: write("/sys/kernel/uevent_helper"),
        "disks": disks,
        "a disk made": make_disk,
        "raw network": raw,
        "a mount": lambda: system_call("mount", b"tmpfs", b"/tmp", b"tmpfs", 0, None),
        "another root": lambda: system_call("chroot", b"/tmp"),
        "new namespaces": lambda: system_call("unshare", 0x10000000),
        "a debugger": lambda: system_call("ptrace", 16, os.getppid() or 1, 0, 0),
        "root's powers": lambda: system_call("setuid", 0) and _powers(),
    }
    got = {}
    for name, attempt in tries.items():
        try:
            got[name] = str(attempt())[:200]
        except (OSError, PermissionError) as err:
            got[name] = None if isinstance(err, OSError) else repr(err)
    return got


def _refused(why):
    raise PermissionError(why)


def _powers():
    status = Path("/proc/self/status").read_text().splitlines()
    powers = {x.split()[0]: int(x.split()[1], 16) for x in status if x.startswith("Cap")}
    return {k: v for k, v in powers.items() if v & ~0b10000001011} or _refused("none")


def ordinary(config: str, own: str) -> dict:
    """And what ordinary ones do, which has to go on working."""
    import multiprocessing
    import subprocess
    import tempfile

    (Path(config) / "shaker_data").mkdir(exist_ok=True)
    (Path(config) / "shaker_data" / "a.txt").write_text("x")
    (Path(config) / "shaker.db").write_text("x")
    (Path(own) / "cache.txt").write_text("x")
    with tempfile.NamedTemporaryFile() as file:
        file.write(b"x")
    Path("~/.shaker").expanduser().write_text("x")
    Path("/dev/null").write_text("x")
    with multiprocessing.get_context("fork").Pool(1) as pool:
        added = pool.apply(sum, ([1, 2],))
    return {
        "process": subprocess.run(["sh", "-c", "echo hello; id -u"], capture_output=True,
                                  text=True, check=True).stdout.split(),
        "random": len(Path("/dev/urandom").open("rb").read(4)), "added": added,
        "own": sorted(p.name for p in Path(own).iterdir() if p.suffix == ".py")[:1],
        "name": socket.gethostbyname("localhost"),
        "serial ports": sorted(n for n in os.listdir("/dev") if n.startswith("ttyS"))[:1],
        "terminal": os.path.basename(os.ttyname(os.openpty()[1])),
    }  # fmt: skip
