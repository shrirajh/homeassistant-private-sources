"""What the system itself keeps an extension from, whatever its code tries.

The boundary in ``link`` decides what an extension may ask of Home Assistant. Its process could
still go round that: open the files with everybody's credentials, look into Home Assistant's memory,
write to the disk itself, or change the code that Home Assistant runs next time. So it gets a
process table and mounts of its own, no capabilities, no way back to any, and a filter on the calls
that nothing ordinary makes. What an extension ordinarily does with files goes on working: it has a
configuration directory to write in, and that is one of its own. In the one that everybody shares is
what Home Assistant takes its orders from.

Code for the machine nobody can read. So of that it runs what came with Home Assistant, and what
somebody has allowed by name: whatever else it brings along, fetches or writes is data for the
system, and so is what it puts together in memory. Python is no part of this. It can be read.

This is no protection from a page. What an extension puts into Home Assistant's frontend runs in the
browser of whoever looks at it, with their rights.

Runs in the new process, between the fork and the extension's first line, with nothing imported that
would not be there anyway. It needs to be root with ``CAP_SYS_ADMIN``, as Home Assistant is in its
container on Home Assistant OS. Where it is not, the extension does not start, unless somebody has
allowed that."""

from __future__ import annotations

import contextlib
import ctypes
import glob
import os
import platform
import resource
import stat
import struct
import sys
from pathlib import Path
from typing import Any, Final

_libc = ctypes.CDLL(None, use_errno=True)


class NotHeld(RuntimeError):
    """The system does not keep it from everything that it should. ``missing`` is from what."""

    def __init__(self, missing: list[str]) -> None:
        super().__init__(f"This system cannot hold it: {'; '.join(missing)}")
        self.missing = missing


_MS_NOSUID, _MS_NODEV, _MS_NOEXEC = 2, 4, 8
_ATTR_RDONLY, _ATTR_NOEXEC = 1, 8
_MS_BIND, _MS_REC, _MS_PRIVATE = 4096, 16384, 1 << 18
_AT_FDCWD, _AT_RECURSIVE, _AT_EMPTY_PATH = -100, 0x8000, 0x1000
_NEWNS, _NEWIPC, _NEWPID = 0x20000, 0x8000000, 0x20000000
#: The same everywhere. Not every Python has functions for them, for it depends on the system that
#: it was compiled on.
_SYS_PIDFD_SEND_SIGNAL, _SYS_PIDFD_OPEN, _SYS_MOUNT_SETATTR = 424, 434, 442
_SYS_OPEN_TREE, _SYS_MOVE_MOUNT, SYS_OPENAT2 = 428, 429, 437
NO_LINKS = 4
_PR_SET_NO_NEW_PRIVS, _PR_SET_SECCOMP, _PR_CAPBSET_DROP, _PR_SET_DUMPABLE = 38, 22, 24, 4
_PR_CAP_AMBIENT, _PR_CAP_AMBIENT_CLEAR_ALL = 47, 4
_CAPS: Final = {
    "chown": 0, "dac_override": 1, "fowner": 3, "net_bind_service": 10, "net_admin": 12,
    "net_raw": 13,
}  # fmt: skip

#: Never of use to an extension, and each of them a way out or a way in.
_REFUSED: Final = {
    "x86_64": {
        "ptrace": 101, "process_vm_readv": 310, "process_vm_writev": 311, "mount": 165,
        "umount2": 166, "pivot_root": 155, "chroot": 161, "setns": 308, "unshare": 272,
        "open_tree": 428, "move_mount": 429, "fsopen": 430, "fsmount": 432, "mount_setattr": 442,
        "init_module": 175, "finit_module": 313, "delete_module": 176, "kexec_load": 246,
        "kexec_file_load": 320, "bpf": 321, "perf_event_open": 298, "userfaultfd": 323,
        "add_key": 248, "request_key": 249, "keyctl": 250, "open_by_handle_at": 304,
        "reboot": 169, "swapon": 167, "swapoff": 168, "acct": 163, "quotactl": 179,
        "settimeofday": 164, "clock_settime": 227, "clock_adjtime": 305, "sethostname": 170,
        "setdomainname": 171, "iopl": 172, "ioperm": 173, "io_uring_setup": 425,
        "modify_ldt": 154, "uselib": 134,
    },
    "aarch64": {
        "ptrace": 117, "process_vm_readv": 270, "process_vm_writev": 271, "mount": 40,
        "umount2": 39, "pivot_root": 41, "chroot": 51, "setns": 268, "unshare": 97,
        "open_tree": 428, "move_mount": 429, "fsopen": 430, "fsmount": 432, "mount_setattr": 442,
        "init_module": 105, "finit_module": 273, "delete_module": 106, "kexec_load": 104,
        "kexec_file_load": 294, "bpf": 280, "perf_event_open": 241, "userfaultfd": 282,
        "add_key": 217, "request_key": 218, "keyctl": 219, "open_by_handle_at": 265,
        "reboot": 142, "swapon": 224, "swapoff": 225, "acct": 89, "quotactl": 60,
        "settimeofday": 170, "clock_settime": 112, "clock_adjtime": 266, "sethostname": 161,
        "setdomainname": 162, "io_uring_setup": 425,
    },
}  # fmt: skip
#: What makes memory with code in it out of memory with data, and where that can be seen.
_MAKES_CODE: Final = {
    "x86_64": {"mmap": 9, "mprotect": 10, "pkey_mprotect": 329, "shmat": 30, "personality": 135,
               "memfd_create": 319, "memfd_secret": 447},
    "aarch64": {"mmap": 222, "mprotect": 226, "pkey_mprotect": 288, "shmat": 196,
                "personality": 92, "memfd_create": 279, "memfd_secret": 447},
}  # fmt: skip
_PROT_EXEC, _MAP_ANONYMOUS, _SHM_EXEC, _READ_IMPLIES_EXEC = 4, 0x20, 0o100000, 0x400000
_JUST_ASKS: Final = 0xFFFFFFFF
#: On x86, the same calls once more by other numbers, for programs that nobody has.
_X32: Final = 0x40000000
_ARCH: Final = {"x86_64": (0xC000003E, 56), "aarch64": (0xC00000B7, 220)}  # audit number, clone
_CLONE3: Final = 435
_NEW_ANYTHING: Final = 0x7E020000  # every CLONE_NEW* there is, bar the one that is a signal number


def _call(name: str, *args: Any) -> int:
    if (answer := getattr(_libc, name)(*args)) < 0:
        code = ctypes.get_errno()
        raise OSError(code, f"{name}: {os.strerror(code)}")
    return answer


def system_call(number: int, *args: Any) -> int:
    numbers = [ctypes.c_long(a) if isinstance(a, int) else a for a in (number, *args)]
    return _call("syscall", *numbers)


def call_it(name: str) -> None:
    """This process, in lists of processes."""
    _libc.prctl(15, name.encode()[:15], 0, 0, 0)


def hold(pid: int) -> int:
    """A descriptor for this very process, which goes on meaning it when the number is reused."""
    return system_call(_SYS_PIDFD_OPEN, pid, 0)


def send_signal(held: int, number: int) -> None:
    system_call(_SYS_PIDFD_SEND_SIGNAL, held, number, None, 0)


def _mount(what: str, where: str, kind: str | None, flags: int, data: str | None = None) -> None:
    _call(
        "mount", what.encode(), where.encode(), kind and kind.encode(), ctypes.c_ulong(flags),
        data and data.encode(),
    )  # fmt: skip


def own_namespaces() -> bool:
    """Before a fork, whose child is then the first process in a table of its own."""
    try:
        _call("unshare", _NEWNS | _NEWPID | _NEWIPC)
    except OSError:
        return False
    return True


# ---------------------------------------------------------------------------- files --

#: Always there. Which others an extension gets is a matter of ``devices``.
_DEVICES: Final = ("null", "zero", "full", "random", "urandom", "tty")
#: What the kernel lets the superuser do through files, capabilities or not.
_KERNEL: Final = ("/proc/sys", "/proc/sysrq-trigger", "/proc/irq", "/proc/bus", "/proc/fs")
_KERNELS_OWN: Final = ("/proc/kcore", "/proc/keys", "/proc/timer_list", "/proc/kmsg",
                       "/proc/scsi", "/sys/firmware")  # fmt: skip


def usual(config: str, domain: str, own: str) -> dict[str, Any]:
    """What an extension is confined to. ``own`` is where its code is. ``access`` makes of this
    what one of them may.

    Patterns, looked at each time, for files come and go."""
    return {
        "config": config,
        "writable": [config],
        "readonly": [f"{config}/custom_components", f"{config}/deps", f"{config}/python_scripts",
                     f"{config}/psm_*"],
        "own": [own],
        "place": f"{config}/custom_components/{domain}",
        # Those of add-ons that have their files there, and what somebody logged, are as good.
        "secrets": [f"{config}/.storage", f"{config}/.cloud", f"{config}/secrets.yaml*",
                    f"{config}/*/secrets.yaml*", f"{config}/zigbee2mqtt", f"{config}/zigbee.db*",
                    f"{config}/.*token*", f"{config}/.ssh", f"{config}/.git",
                    f"{config}/home-assistant.log*", f"{config}/home-assistant_v2.db*",
                    f"{config}/backups", f"{config}/psm_isolated/*/config",
                    f"{config}/psm_isolated/*/handed", *_private_keys()],
        "within": [],
        "hidden": [
                   # Ways to the Supervisor, and to the machine underneath.
                   f"{config}/psm_remote",
                   "/run/s6", "/run/os", "/run/dbus", "/run/supervisor", "/run/docker.sock",
                   # Where everybody leaves files as well, by other names than those of _PASSING.
                   "/run/shm", "/run/lock", "/run/user"],
        # Files on a network drive may be anybody's. What is out of bounds is so by the mounts.
        "keep": ["chown", "dac_override", "fowner", "net_bind_service"],
    }  # fmt: skip


def _private_keys() -> list[str]:
    found = []
    for path in Path("/ssl").glob("**/*"):
        with contextlib.suppress(OSError):
            if path.is_file() and b"PRIVATE KEY-----" in path.read_bytes()[: 1 << 16]:
                found.append(str(path))
    return found


def each(patterns: list[str]) -> list[str]:
    return sorted({f for p in patterns for f in glob.glob(p, include_hidden=True)})


def hidden(limits: dict[str, Any]) -> list[str]:
    """All that it is not to see, of what there is now. ``siblings`` are folders in which each
    extension has something, with what is its own there: those of others that come later as well."""
    others = [
        path for folder, own in limits.get("siblings", ()) for path in each([f"{folder}/*"])
        if path != own
    ]  # fmt: skip
    return sorted({*each(limits["hidden"]), *limits.get("gone", ()), *others})


def _change_mount(path: str, on: int, off: int, *, below: bool = False) -> None:
    """Of a mount, and not of what it shows."""
    change = struct.pack("QQQQ", on, off, 0, 0)
    flags = _AT_RECURSIVE if below else 0
    system_call(_SYS_MOUNT_SETATTR, _AT_FDCWD, path.encode(), flags, change, len(change))


def _allow_writing(path: str, allowed: bool, *, below: bool = False) -> None:
    """Nothing in there runs either way, unless ``_let_run`` says so afterwards."""
    on, off = (0, _ATTR_RDONLY) if allowed else (_ATTR_RDONLY, 0)
    _change_mount(path, on | _ATTR_NOEXEC, off, below=below)


def _programs() -> set[str]:
    """The mounts with Python and the system's own programs and libraries. They cannot be written
    to, and what an extension has on one of them has a mount of its own."""
    lines = Path("/proc/self/mountinfo").read_text().splitlines()
    mounts = {line.split()[4].encode().decode("unicode_escape") for line in lines}
    found = set()
    for path in ("/usr", "/bin", "/sbin", "/lib", "/lib64", sys.prefix, sys.base_prefix,
                 sys.executable, struct.__file__, ctypes.__file__):  # fmt: skip
        if os.path.exists(path):
            at = Path(os.path.realpath(path))
            found.add(next(str(p) for p in (at, *at.parents) if str(p) in mounts))
    return found


def _let_run(paths: list[str]) -> None:
    """Single files, each as it is now: they cannot be changed as long as they can be run."""
    how = struct.pack("QQQ", os.O_PATH | os.O_CLOEXEC, 0, NO_LINKS)
    for path in paths:
        try:
            found = system_call(SYS_OPENAT2, _AT_FDCWD, path.encode(), how, len(how))
        except FileNotFoundError:
            continue
        try:
            tree = _hold("", found)
            system_call(_SYS_MOVE_MOUNT, tree, b"", _AT_FDCWD, path.encode(), 4)
            os.close(tree)
        finally:
            os.close(found)
        _change_mount(path, _ATTR_RDONLY, _ATTR_NOEXEC)


def _cover(path: str, room: str, limits: dict[str, Any], picked: dict[str, str]) -> None:
    """Put something there that is empty and stays so, or has only what it may know of it."""
    inside = _inside(path, [shown for shown, _ in limits.get("shown") or ()])
    if path in picked:
        cover = picked[path]
    elif inside and os.path.isdir(path):
        cover = _with_places(path, inside, f"{room}/covers/{path.strip('/').replace('/', '-')}")
    else:
        cover = f"{room}/empty/{'directory' if os.path.isdir(path) else 'file'}"
    _mount(cover, path, None, _MS_BIND)
    _allow_writing(path, False)


def _picked(limits: dict[str, Any], room: str) -> dict[str, str]:
    """Those of the secrets that it may know, in a file like the one that has all of them."""
    return {p: _pick(p, names, room) for p, names in (limits.get("picked") or {}).items()}


def _pick(path: str, names: list[str], room: str) -> str:
    import yaml

    try:
        kept = yaml.safe_load(Path(path).read_text("utf-8")) or {}
    except (OSError, ValueError, yaml.YAMLError):
        kept = {}
    cover = f"{room}/picked.yaml"
    with contextlib.suppress(FileNotFoundError):
        os.unlink(cover)  # and not changed, for that is what is shown now
    with open(os.open(cover, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w") as file:
        yaml.safe_dump({n: kept[n] for n in names if n in kept}, file)
    return cover


def _inside(folder: str, paths: list[str]) -> list[str]:
    return [os.path.relpath(p, folder) for p in paths if p.startswith(folder + "/")]


def _with_places(path: str, inside: list[str], cover: str) -> str:
    """An empty folder, but for places at which something can be shown."""
    os.makedirs(cover, exist_ok=True)
    for name in inside:
        for part in (*Path(name).parents, Path(name)):
            if part != Path() and Path(cover, part).is_symlink():
                Path(cover, part).unlink()  # which it has put there itself
        if os.path.isdir(f"{path}/{name}"):
            os.makedirs(f"{cover}/{name}", exist_ok=True)
        elif os.path.exists(f"{path}/{name}"):
            os.makedirs(os.path.dirname(f"{cover}/{name}"), exist_ok=True)
            Path(f"{cover}/{name}").touch()
    return cover


def _hold(path: str, at: int = _AT_FDCWD) -> int:
    """What is there now, to be shown again once something else covers it."""
    flags = 1 | os.O_CLOEXEC | _AT_RECURSIVE | (0 if path else _AT_EMPTY_PATH)
    return system_call(_SYS_OPEN_TREE, at, path.encode(), flags)


def _hold_all(limits: dict[str, Any]) -> list[tuple[int, str, bool]]:
    """Of what it may see. Not where a link leads to, for it could have put that there itself."""
    held = []
    how = struct.pack("QQQ", os.O_PATH | os.O_CLOEXEC, 0, NO_LINKS)
    for path, writable in limits.get("shown") or ():
        try:
            found = system_call(SYS_OPENAT2, _AT_FDCWD, path.encode(), how, len(how))
        except FileNotFoundError:
            continue
        except OSError as err:
            sys.stderr.write(f"{path} is not shown to it: {err}\n")
            continue
        try:
            held.append((_hold("", found), path, writable))
        finally:
            os.close(found)
    return held


def _show(held: list[tuple[int, str, bool]]) -> None:
    for tree, path, writable in held:
        with contextlib.suppress(FileNotFoundError):  # nothing to show it at
            system_call(_SYS_MOVE_MOUNT, tree, b"", _AT_FDCWD, path.encode(), 4)
            _allow_writing(path, writable, below=True)
        os.close(tree)


def _cover_inside(room: str, limits: dict[str, Any], picked: dict[str, str]) -> None:
    """What stays hidden in a folder that it sees, unless it is this very thing that it may see."""
    shown = [path for path, _ in limits.get("shown") or ()]
    for path in [*hidden(limits), *each(limits.get("within", []))]:
        if path not in shown and any(path.startswith(f"{p}/") for p in shown):
            _cover(path, room, limits, picked)


def _keep(path: str, *, writable: bool) -> None:
    _mount(path, path, None, _MS_BIND | _MS_REC)
    _allow_writing(path, writable, below=True)


def _devices(patterns: list[str], root: str) -> dict[str, tuple]:
    """Every device meant by these, with what it takes to make another one like it."""
    found: dict[str, tuple] = {}
    look = [f for p in patterns for f in glob.glob(p, root_dir=root)]
    while look:
        name = look.pop()
        path = f"{root}/{name}"
        with contextlib.suppress(OSError):
            about = os.lstat(path)
            if stat.S_ISDIR(about.st_mode):
                look += [f"{name}/{inside}" for inside in os.listdir(path)]
            elif stat.S_ISLNK(about.st_mode):
                found[name] = ("link", os.readlink(path))
            elif stat.S_ISCHR(about.st_mode):  # and no disk, whatever it is called
                found[name] = ("device", about.st_mode, about.st_rdev, about.st_uid, about.st_gid)
    return found


def _make_devices(wanted: dict[str, tuple], root: str) -> None:
    for name, (kind, *how) in wanted.items():
        path = f"{root}/{name}"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with contextlib.suppress(FileNotFoundError):
            os.unlink(path)
        if kind == "link":
            os.symlink(how[0], path)
        else:
            os.mknod(path, how[0], how[1])
            os.chown(path, how[2], how[3])
            os.chmod(path, stat.S_IMODE(how[0]))  # whatever the umask is


def _arrange_devices(patterns: list[str]) -> None:
    wanted = _devices([*_DEVICES, *patterns], "/dev")
    _mount("tmpfs", "/dev", "tmpfs", _MS_NOSUID | _MS_NOEXEC, "mode=755,size=64k")
    _make_devices(wanted, "/dev")
    for name in ("pts", "shm"):
        os.mkdir(f"/dev/{name}")
    _mount("devpts", "/dev/pts", "devpts", _MS_NOSUID | _MS_NOEXEC, "newinstance,ptmxmode=0666")
    # This is memory, and as much as a container has. Without a limit it would be half of all.
    flags = _MS_NOSUID | _MS_NODEV | _MS_NOEXEC
    _mount("tmpfs", "/dev/shm", "tmpfs", flags, "mode=1777,size=64m")  # noqa: S108
    for name, target in (("ptmx", "pts/ptmx"), ("fd", "/proc/self/fd"), ("stdin", "fd/0"),
                         ("stdout", "fd/1"), ("stderr", "fd/2")):  # fmt: skip
        os.symlink(target, f"/dev/{name}")


def show_at(path: str, where: str) -> None:
    """A folder somewhere else as well, for this process and those that it starts."""
    _mount("none", "/", None, _MS_REC | _MS_PRIVATE)
    _mount(path, where, None, _MS_BIND | _MS_REC)


_PASSING: Final = ("/tmp", "/var/tmp")  # noqa: S108


def _give_folders(room: str, limits: dict[str, Any]) -> None:
    """For passing files one of its own, for in the one that everybody has are those of all others,
    and the sockets that programs take their orders from. And if it is to have that, one of its own
    in place of the one with everybody's configuration as well. Of what is in those it keeps its
    code, and what it has been allowed."""
    config, own = limits["config"], None
    reads = filter(os.path.isdir, limits.get("reads", ()))  # none if it needs no packages
    stays = [(room, room), *((p, p) for p in (*limits["writable"], *reads)
                             if p.startswith(_PASSING))]  # fmt: skip
    if (folder := limits.get("folder")) is not None:
        config, own = folder
        code = each(limits["own"])
        shown = [path for path, _ in limits.get("shown") or ()] + [*(limits.get("picked") or ())]
        _with_places(config, _inside(config, [*code, limits["place"], *shown]), own)
        stays += [(own, config), *((path, path) for path in code)]
    elif config is not None and config.startswith(_PASSING):  # as it is when this is tried out
        stays.append((config, config))
    here = [at for _, at in stays]
    passing = _with_places("/tmp", _inside("/tmp", here), f"{room}/tmp")  # noqa: S108
    first = [(_hold(passing), path, True) for path in _PASSING if os.path.isdir(path)]
    _show(first + [(_hold(there), at, True) for there, at in dict.fromkeys(stays)])


def arrange(room: str, limits: dict[str, Any]) -> None:
    """The mounts of a process that has its own: what it does not see, and what it cannot change."""
    _mount("none", "/", None, _MS_REC | _MS_PRIVATE)
    empty = Path(room) / "empty"
    with contextlib.suppress(FileExistsError):
        empty.mkdir()
        (empty / "directory").mkdir()
        (empty / "file").touch()

    held, picked = _hold_all(limits), _picked(limits, room)
    _give_folders(room, limits)
    writable = [p for p in each([*limits["writable"], *_PASSING]) if os.access(p, os.W_OK)]
    programs = _programs()
    _allow_writing("/", False, below=True)
    for path in programs:
        _change_mount(path, 0, _ATTR_NOEXEC)
    for path in writable:
        _keep(path, writable=True)
    # These may be below one of those. Of our folder it gets one part, for what covers things is in
    # there as well.
    for path in (room, *limits.get("reads", ())):
        if os.path.isdir(path):
            _keep(path, writable=False)
    _keep(f"{room}/run", writable=True)
    # A home that outlives nothing, for there is where Python looks for code of the user's.
    home = os.path.expanduser("~")
    if not any(p.startswith(home + "/") for p in (sys.prefix, *writable)):
        os.makedirs(f"{room}/home", exist_ok=True)
        _mount(f"{room}/home", home, None, _MS_BIND)
        _allow_writing(home, True)
    for path in each(limits["readonly"]):
        _keep(path, writable=False)
    own = each(limits["own"])
    for path in own:
        _keep(path, writable=True)
    _let_run(limits.get("runs") or [])
    for path in own:
        # Some know their folder by where Home Assistant has it, and stand-ins are of no use here.
        if os.path.isdir(usual := limits["place"]) and usual != path:
            _mount(path, usual, None, _MS_BIND | _MS_REC)
            _change_mount(usual, _ATTR_NOEXEC, _ATTR_RDONLY)

    _arrange_devices(limits["devices"])
    _mount("proc", "/proc", "proc", _MS_NOSUID | _MS_NODEV | _MS_NOEXEC)
    # Among other things a process could write over its own code there.
    _allow_writing("/proc", False)
    for path in filter(os.path.exists, _KERNEL):
        _keep(path, writable=False)
    for path in [*hidden(limits), *each(list(_KERNELS_OWN))]:
        _cover(path, room, limits, picked)
    _show(held)
    _cover_inside(room, limits, picked)


def watched(limits: dict[str, Any]) -> tuple:
    """Differs from the last time if there is something to be put right again: whoever saves a file
    may put a new one in its place, and the cover goes with the old one."""
    files = []
    picked = limits.get("picked") or {}
    shown = [path for path, _ in limits.get("shown") or ()]
    for path in [*hidden(limits), *each([*limits["readonly"], *shown])]:
        with contextlib.suppress(OSError):
            about = os.stat(path)
            files.append((path, about.st_ino, about.st_mtime_ns if path in picked else 0))
    return tuple(files), tuple(sorted(_devices(limits["devices"], "/dev").items()))


def put_right(pid: int, room: str, limits: dict[str, Any]) -> None:
    """Do for a process what ``arrange`` would do now. For a process that ends afterwards, for it
    does not get back from there."""
    devices = _devices(limits["devices"], "/dev")
    lines = Path(f"/proc/{pid}/mountinfo").read_text().splitlines()
    mounted = {line.split()[4].encode().decode("unicode_escape") for line in lines}
    held, fresh = _hold_all(limits), _picked(limits, room)
    root = os.open(f"/proc/{pid}/root", os.O_PATH)
    with open(f"/proc/{pid}/ns/mnt") as mounts:
        _call("setns", mounts.fileno(), _NEWNS)
    # That leads to where those mounts begin, which need not be where the process has its root.
    os.fchdir(root)
    os.chroot(".")
    there = _devices(limits["devices"], "/dev")
    _make_devices({n: d for n, d in devices.items() if there.get(n) != d}, "/dev")
    for name in there.keys() - devices.keys():
        os.unlink(f"/dev/{name}")
    for path in hidden(limits):
        if path in fresh:
            _mount(fresh[path], path, None, _MS_BIND)
            _allow_writing(path, False)
        elif os.path.realpath(path) not in mounted:
            _cover(path, room, limits, fresh)
    _show(held)
    _cover_inside(room, limits, fresh)
    for path in each(limits["readonly"]):
        if os.path.realpath(path) not in mounted:
            _keep(path, writable=False)


# ------------------------------------------------------------------------ privileges --


def _drop_capabilities(keep: list[str]) -> None:
    kept = {_CAPS[k] for k in keep if k in _CAPS}
    _libc.prctl(_PR_CAP_AMBIENT, _PR_CAP_AMBIENT_CLEAR_ALL, 0, 0, 0)
    for number in range(64):
        if number not in kept and _libc.prctl(_PR_CAPBSET_DROP, number, 0, 0, 0) != 0:
            break
    bits = sum(1 << n for n in kept)
    header = struct.pack("Ii", 0x20080522, 0)
    data = struct.pack("IIIIII", bits & 0xFFFFFFFF, bits & 0xFFFFFFFF, 0, bits >> 32, bits >> 32, 0)
    _call("capset", header, data)


def _makes_code(machine: str, refuse: int, allow: int) -> list[tuple[int, int, int, int]]:
    """No memory that is data becomes code. Libraries that are allowed are files, and stay so."""
    load, equal, bits, answer = 0x20, 0x15, 0x45, 0x06
    number = _MAKES_CODE[machine]
    protects, flags = 32, 40  # where the third and the fourth argument are
    lines = []

    def of(call: str, *checks: tuple[int, int, int, int]) -> None:
        lines.extend([(equal, 0, len(checks) + 1, number[call]), *checks, (answer, 0, 0, allow)])

    of("mmap", (load, 0, 0, protects), (bits, 0, 3, _PROT_EXEC), (load, 0, 0, flags),
       (bits, 0, 1, _MAP_ANONYMOUS), (answer, 0, 0, refuse))  # fmt: skip
    for call in ("mprotect", "pkey_mprotect"):
        of(call, (load, 0, 0, protects), (bits, 0, 1, _PROT_EXEC), (answer, 0, 0, refuse))
    of("shmat", (load, 0, 0, protects), (bits, 0, 1, _SHM_EXEC), (answer, 0, 0, refuse))
    of("personality", (load, 0, 0, 16), (equal, 2, 0, _JUST_ASKS), (bits, 0, 1, _READ_IMPLIES_EXEC),
       (answer, 0, 0, refuse))  # fmt: skip
    for call in ("memfd_create", "memfd_secret"):
        lines.extend([(equal, 0, 1, number[call]), (answer, 0, 0, refuse)])
    return lines


def _filter_calls(*, in_memory: bool = False) -> bool:
    """``in_memory``: whether it may put code together there, as somebody has allowed."""
    machine = platform.machine()
    if machine not in _REFUSED:
        return False
    audit, clone = _ARCH[machine]
    load, equal, bits, answer, at_least = 0x20, 0x15, 0x45, 0x06, 0x35
    allow, refuse, unknown = 0x7FFF0000, 0x00050000 | 1, 0x00050000 | 38
    refused = sorted(set(_REFUSED[machine].values()))
    program = [
        (load, 0, 0, 4), (equal, 1, 0, audit), (answer, 0, 0, 0x80000000),
        (load, 0, 0, 0), (at_least, 0, 1, _X32), (answer, 0, 0, unknown),
        # Its flags cannot be looked at, so there is none, and libraries take the older one.
        (equal, 0, 1, _CLONE3), (answer, 0, 0, unknown),
    ]  # fmt: skip
    for number in refused:
        program += [(equal, 0, 1, number), (answer, 0, 0, refuse)]
    if not in_memory:
        program += _makes_code(machine, refuse, allow)
    program += [
        (equal, 0, 3, clone), (load, 0, 0, 16), (bits, 0, 1, _NEW_ANYTHING), (answer, 0, 0, refuse),
        (answer, 0, 0, allow),
    ]  # fmt: skip
    code = b"".join(struct.pack("HBBI", *line) for line in program)
    buffer = ctypes.create_string_buffer(code, len(code))
    whole = struct.pack("HxxxxxxP", len(program), ctypes.addressof(buffer))
    return _libc.prctl(_PR_SET_SECCOMP, 2, whole, 0, 0) == 0


def confine(room: str, limits: dict[str, Any], *, apart: bool, files: int = 4096) -> list[str]:
    """All of it, for this process and whatever it starts. If some of it cannot be had, nothing may
    run in here, and that is said with ``NotHeld``. Unless somebody has allowed it, which is
    ``unheld``. Then this answers with what it is not kept from.

    ``apart`` says whether it has namespaces of its own."""
    missing = []
    with contextlib.suppress(OSError):
        # If the memory runs out, better this one than Home Assistant.
        Path("/proc/self/oom_score_adj").write_text("500")
    if apart:
        try:
            arrange(room, limits)
        except OSError as err:
            missing.append(f"files and devices stay in reach ({err})")
    else:
        missing.append("files, devices and other processes stay in reach (no namespaces)")
    with contextlib.suppress(OSError, ValueError):
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        _, most = resource.getrlimit(resource.RLIMIT_NOFILE)
        files = files if most == resource.RLIM_INFINITY else min(files, most)
        resource.setrlimit(resource.RLIMIT_NOFILE, (files, files))
    try:
        _drop_capabilities(limits["keep"])
    except OSError as err:
        missing.append(f"capabilities stay ({err})")
    if _libc.prctl(_PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
        missing.append("may gain privileges")
    if not _filter_calls(in_memory=bool(limits.get("in_memory"))):
        missing.append("system calls are not filtered")
    if missing and not limits.get("unheld"):
        raise NotHeld(missing)
    return missing
