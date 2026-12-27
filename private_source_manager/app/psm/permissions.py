"""The permissions as somebody sees them: what each one is, who has it, and what is still open.

``access`` says what one extension may do, ``scan`` what its code seems to want, and its process
what it has tried. Here the three are put side by side, for one page about an extension, one about a
permission, and one before something is installed. Everything has one name, that of ``access``."""

from __future__ import annotations

import ipaddress
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Final

from .access import (
    DEVICES,
    IN_MEMORY,
    ITSELF,
    allows_host,
    given,
    name_of,
    opens,
    takes_orders,
)
from .review import Review
from .sources import MADE_OF, Place

GROUPS: Final = (
    ("all", "As powerful as Home Assistant or you"),
    ("home", "Your home"),
    ("out", "What it can reach and send"),
    ("data", "Files, secrets and other extensions"),
    ("hw", "Hardware and the system underneath"),
)
_ANYTHING: Final = "This lets the extension do anything that Home Assistant can."


@dataclass(frozen=True)
class Permission:
    ident: str
    group: str
    name: str
    what: str
    warns: str = ""
    #: What there is to choose: nothing, or entities, names, hosts, topics, files, devices.
    kind: str = ""
    #: The list of ``shares`` that has single ones of it.
    share: str = ""

    def as_dict(self) -> dict[str, str]:
        return {"id": self.ident, "group": self.group, "name": self.name, "what": self.what,
                "warns": self.warns, "kind": self.kind, "share": self.share}  # fmt: skip


#: The riskiest first, within each group and by the groups.
ALL: Final = (
    Permission(
        "configuration", "all", "Change Home Assistant's configuration",
        "Automations, scripts, blueprints, packages and everything that they include",
        f"{_ANYTHING} Home Assistant runs what is in these files with its own rights, commands "
        "included. The same goes for changing a single one of them.",
    ),
    Permission(
        "commands", "all", "Run commands", "Actions such as shell_command and python_script",
        _ANYTHING,
    ),
    Permission(
        "supervisor", "all", "Supervisor", "Add-ons, backups and the system itself",
        "This lets the extension control the whole machine.",
    ),
    Permission(
        "accounts", "all", "Users and sign-ins",
        "User accounts, their tokens and the Home Assistant Cloud account",
        "This lets the extension sign in as you.",
    ),
    Permission(
        "pages", "all", "Pages and cards of its own",
        "They run in the browser of whoever looks at them",
        "A page can do and see all that you can while you look at it, and that includes changing "
        "the permissions here. The lists of entities do not hold there.",
    ),
    Permission(
        "core", "all", "Change how Home Assistant works",
        "Replacing parts of it while it runs", _ANYTHING,
    ),
    Permission(
        "unreviewed", "all", "What nobody has reviewed",
        "Single functions and actions of Home Assistant that are not on the reviewed list",
        "They run with Home Assistant's own rights. Nobody has looked at what they can be used "
        "for.", "names", "calls",
    ),
    Permission(
        "unheld", "all", "Run without protection",
        "Only counts where the system cannot hold it to its permissions. It does not start there "
        "otherwise",
        "Its files, devices and connections are not limited then, whatever it says here.",
    ),
    Permission(
        "control", "home", "Control entities", "Switch, set, open, lock, rename",
        kind="entities",
    ),
    Permission(
        "see", "home", "See entities", "States, history, statistics, events and camera pictures",
        kind="entities", share="hears",
    ),
    Permission(
        "scripts", "home", "Start scripts and automations",
        "Also scenes, and events that your automations listen for",
        "A script does what is in it, also to entities that the extension may not control itself.",
        "names", "starts",
    ),
    Permission(
        "assistant", "home", "Use the assistant or an AI",
        "Conversation, voice commands, voice pipelines, AI tasks, and tools of its own for them",
        "The assistant can switch whatever you have exposed to it. It goes by what a tool answers, "
        "and whoever offers one is told what was asked. It can also read the record of the last "
        "voice commands: what was said to any assistant, and the answers.",
    ),
    Permission(
        "internet", "out", "Internet", "Which addresses it may connect to",
        "Whatever it knows, it can also send there.", "hosts",
    ),
    Permission(
        "lan", "out", "Home network", "Devices in your house, reached directly",
        "The lists of entities do not hold for a device that it talks to directly.", "hosts",
    ),
    Permission(
        "mqtt", "out", "MQTT", "Sending messages, and listening to those of others",
        "Many devices are controlled this way, so limit it to the topics that it needs.",
        "topics", "topics",
    ),
    Permission(
        "notify", "out", "Send notifications", "To your phone and to the bell in Home Assistant",
        "Whatever it knows, it can also send out this way.",
    ),
    Permission(
        "secrets", "data", "All secrets and what others have stored",
        "secrets.yaml, .storage, private keys and the database, or single ones of these",
        "The database has the history of all entities.", "names", "secrets",
    ),
    Permission(
        "others", "data", "Other extensions and integrations",
        "Their settings and all that they keep, passwords included, one by one", "", "names",
        "integrations",
    ),
    Permission(
        "files", "data", "Files", "Single files and folders of yours, to read or to change",
        kind="files", share="files",
    ),
    Permission(
        "loads", "data", "Stored data that calls something",
        "What data in Python's own format, pickle, may call while it is loaded", "", "names",
        "loads",
    ),
    Permission(
        "native", "hw", "Compiled code",
        "By package. What came with Home Assistant is no part of this",
        "Nobody can read what it does. It is held to everything else here all the same.",
        "names", "native",
    ),
    Permission(
        "devices", "hw", "Devices of the machine", "Serial ports, cameras, USB, graphics",
        kind="devices",
    ),
    Permission(
        "bluetooth_adapter", "hw", "The Bluetooth adapter",
        "Directly, and not by way of Home Assistant",
    ),
    Permission(
        "dbus", "hw", "D-Bus", "Services of the system underneath",
        "Through some of these it can control the machine.",
    ),
    Permission(
        "raw_network", "hw", "Raw network packets", "Its own, and those of others",
    ),
)  # fmt: skip
BY_ID: Final = {p.ident: p for p in ALL}
_BELONGS: Final = {
    "see": "see", "hear": "see", "control": "control", "file": "files", "change": "files",
    "secret": "secrets", "storage": "secrets", "integration": "others", "action": "unreviewed",
    "call": "unreviewed", "start": "scripts", "topic": "mqtt", "native": "native",
    "load": "loads",
}  # fmt: skip
#: Entities by the kind that has to be named. See isolation/sight.py of the helper.
_SENSITIVE: Final = {
    "lock": "locks", "alarm_control_panel": "locks", "camera": "cameras", "image": "cameras",
    "person": "people", "device_tracker": "people", "calendar": "notes", "todo": "notes",
}  # fmt: skip
#: Those that a review does not suggest to allow.
_RATHER_NOT: Final = frozenset({p.ident for p in ALL if p.group == "all"} | {
    "scripts", "assistant", "secrets", "others", "dbus", "raw_network", "native",
    "loads"})  # fmt: skip


def _is_near(host: str) -> bool:
    try:
        return not ipaddress.ip_network(host, strict=False).is_global
    except ValueError:
        return host.endswith((".local", ".lan", ".home", ".internal", ".home.arpa"))


def belongs_to(name: str) -> str:
    """Which permission it is that one thing is a part of, by what ``access`` calls it."""
    if name in BY_ID:
        return name
    if name in DEVICES:
        return "devices"
    kind, sign, _ = name.partition(":")
    if sign and kind in _BELONGS:
        return _BELONGS[kind]
    return "lan" if _is_near(name) else "internet"


# --- what its code seems to want ---------------------------------------------------------------


@dataclass
class Want:
    """One thing that would have to be allowed."""

    #: What would allow it, as for ``access.allow``.
    by: dict[str, Any]
    #: What in its code says so.
    what: str
    places: list[str] = field(default_factory=list)

    @property
    def name(self) -> str:
        return name_of(self.by, self.what)

    @property
    def ident(self) -> str:
        return belongs_to(self.name)

    def as_dict(self) -> dict[str, Any]:
        ident = self.ident
        choose = BY_ID[ident].kind == "entities"
        file = str(self.by.get("file") or "")
        rather_not = ident in _RATHER_NOT or (
            file.startswith(".") or (self.by.get("write") and takes_orders(file))
        )
        return {
            "id": ident, "name": self.name, "allowed_by": self.by, "opens": opens(self.by),
            "what": self.what, "places": [Place.of(p).as_dict() for p in self.places],
            "suggested": "choose" if choose else "deny" if rather_not else "allow",
        }  # fmt: skip


def wants(review: Review) -> list[Want]:
    """The riskiest first."""
    found = [Want({"permission": n}, "", p) for n, p in review.of("permissions").items()]
    found += [Want({"device": n}, "", p) for n, p in review.of("devices").items()]
    for path, places in review.of("files").items():
        by = {"secret": "*"} if path == "secrets.yaml" else {"file": path}
        found.append(Want(by, path, places))
    for does in ("see", "control"):
        found += [Want({does: n}, "", p) for n, p in review.of(does).items()]
    for kind, one in (("integrations", "integration"), ("actions", "action"),
                      ("calls", "call"), ("starts", "start"), ("topics", "topic"),
                      ("native", "native")):  # fmt: skip
        found += [Want({one: n}, "", p) for n, p in review.of(kind).items()]
    found += _network(review)
    order = {p.ident: at for at, p in enumerate(ALL)}
    return sorted(found, key=lambda w: (order[w.ident], w.name))


def _network(review: Review) -> list[Want]:
    from .review import suggest

    network, says = suggest(review)["network"], review.of("network")
    places = [place for some in says.values() for place in some][:8]
    found = [Want({"host": h}, "", p) for h, p in review.of("hosts").items()]
    if network["internet"] == "all":
        found.append(Want({"network": "internet"}, "to addresses that are not in its code", places))
    if network["lan"] == "all":
        found.append(Want({"network": "lan"}, review.iot_class or "", places))
    return found


def _has(access: dict[str, Any], want: Want) -> bool:
    """Whether it has this already, by itself or as part of more."""
    has, name = given(access), want.name
    if name in has:
        return True
    ident, permissions = want.ident, access.get("permissions") or ()
    if "host" in want.by:
        network = access.get("network") or {}
        if network.get("lan" if _is_near(name) else "internet") == "all":
            return True
        return allows_host(list(network.get("hosts") or ()), name)
    if ident in ("see", "control"):
        # All of them, but for the kinds that this does not mean unless they are named.
        what = name.removeprefix(f"{ident}:").removeprefix("type:")
        kind = _SENSITIVE.get(what.partition(".")[0])
        return f"{ident}:*" in has and (
            kind is None or kind in ((access.get(ident) or {}).get("sens") or ()))  # fmt: skip
    if "file" in want.by:
        path, write = str(want.by["file"]), bool(want.by.get("write"))
        return "configuration" in permissions and not path.startswith((".", "/")) or any(
            (path == f["path"] or path.startswith(f"{f['path']}/"))
            and (f.get("write") or not write)
            for f in (access.get("shares") or {}).get("files") or ()
        )  # fmt: skip
    if ident == "others":
        return "secrets" in permissions
    return ident in permissions


def open_ones(
    review: Review, access: dict[str, Any] | None, before: Review | None = None
) -> list[Want]:
    """What it wants that nobody has said yes or no to. ``before`` is what the version wanted that
    is there now: that has been decided on, whatever was made of it."""
    access = access or {}
    settled = {*(access.get("refused") or ()), *(access.get("seen") or ())}
    known = {w.name for w in wants(before)} if before is not None else set()
    return [w for w in wants(review) if w.name not in settled | known and not _has(access, w)]


#: Seldom there for a good reason, and no permission holds it.
_ODD: Final = frozenset(
    {"changes-code", "hidden-code", "hidden-text", "listens-in", "loads-code", "loads-objects",
     "native-code", "native-no-source", "native-reaches", "obfuscated", "opens-doors",
     "packed-code", "past-its-permissions", "psm", "runs-text", "sign-in", "starts-with-python",
     "talks-aside", "talks-to-ai"}
)  # fmt: skip
#: Libraries have reasons for most of that.
_ODD_IN_PACKAGES: Final = frozenset(
    {"hidden-code", "native-reaches", "packed-code", "starts-with-python"}
)


def asks_for_more(
    review: Review, access: dict[str, Any], before: Review | None = None
) -> list[str]:
    """The same in words, for a message."""
    refused = {*(access.get("refused") or ()), *(access.get("seen") or ())}
    changes = before.of("changes") if before is not None else ()
    return [str(opens(w.by)) for w in open_ones(review, access, before)] + [
        f"Changing {name}, which Home Assistant may use as well"
        for name in review.of("changes") if name not in refused and name not in changes
    ]  # fmt: skip


def decided(review: Review, access: dict[str, Any]) -> dict[str, Any]:
    """The same access, with what somebody has said no to who has seen all that a version wants and
    has given it this. It is not asked again."""
    has = given(access)
    refused = {*(access.get("refused") or ()), *review.of("changes")}
    seen = set(access.get("seen") or ())
    for want in wants(review):
        if _has(access, want):
            continue
        listed = any(n.startswith(f"{want.ident}:") for n in has)
        if want.ident in ("see", "control") and listed:
            # Some of them, and not all. If it tries another one, that is worth a question.
            seen.add(want.name)
        else:
            refused.add(want.name)
            if want.ident in ("see", "control"):
                refused.add(f"{want.ident}:*")  # none, whatever it turns out to try
    return {**access, "refused": sorted(refused - has), "seen": sorted(seen - has)}


def refuse(access: dict[str, Any], name: str, *, refused: bool = True) -> dict[str, Any]:
    """Whether somebody has said no to one thing. It does not have it either way."""
    kept = {k: [n for n in access.get(k) or () if n != name] for k in ("refused", "seen")}
    if refused:
        kind, _, rest = name.partition(":")
        # Somebody who has chosen some has not said that there are to be no questions.
        listed = rest == "*" and any(n.startswith(f"{kind}:") for n in given(access))
        kept["seen" if listed else "refused"].append(name)
    return {**access, **{k: sorted(names) for k, names in kept.items()}}


def _new_flags(before: Review, after: Review) -> dict[str, list[str]]:
    seen = {(name, str(Place.of(p).why)) for name, places in before.of("flags").items()
            for p in places}  # fmt: skip
    return {
        name: some for name, places in after.of("flags").items()
        if (some := [p for p in places if (name, str(Place.of(p).why)) not in seen])
    }  # fmt: skip


def alarms(before: Review | None, after: Review, *, own: bool = False) -> list[str]:
    """What is new in the code of a version, and so odd that nobody should get it without having
    seen it. Somebody who has taken over a repository begins with something like that. Of one's
    ``own``, only what comes with it from others counts."""
    new = _new_flags(before or Review(), after)
    found = []
    for flag in Review({"flags": new}).as_dict()["flags"]:
        for place in flag["places"]:
            if place["file"].startswith(f"{MADE_OF}/"):
                continue  # what counts is what the compiled file says
            if own and not place["package"]:
                continue
            if flag["name"] in (_ODD_IN_PACKAGES if place["package"] else _ODD):
                where = " ".join(filter(None, (place["package"], place["file"])))
                found.append(f"New in its code: {flag['means']} ({where})")
                break
    known = before.of("native") if before is not None else ()
    return found + [
        f"New: compiled code of {name}, which nobody can read"
        for name in sorted(after.of("native"))
        if name not in known and not (own and name in (ITSELF, IN_MEMORY))
    ]


def what_changed(before: Review, after: Review) -> dict[str, Any]:
    """Between two versions, besides what is to be decided."""
    old = {p.name.lower(): p.version for p in before.packages}
    names = {w.name for w in wants(after)}
    return {
        "packages": [
            {"name": p.name, "from": old.get(p.name.lower()), "to": p.version}
            for p in after.packages if old.get(p.name.lower()) != p.version
        ] + [
            {"name": p.name, "from": p.version, "to": None} for p in before.packages
            if p.name.lower() not in {q.name.lower() for q in after.packages}
        ],
        "gone": [str(opens(w.by)) for w in wants(before) if w.name not in names],
        "flags": Review({"flags": _new_flags(before, after)}).as_dict()["flags"],
    }  # fmt: skip


# --- what there is to it now --------------------------------------------------------------------


def _items(ident: str, access: dict[str, Any]) -> tuple[bool, list[dict[str, Any]]]:
    """Whether it has all there is of this, and which single ones it has."""
    permissions, shares = access.get("permissions") or (), access.get("shares") or {}
    network = access.get("network") or {}

    def listed(kind: str, one: str) -> list[dict[str, Any]]:
        return [{"text": n, "allowed_by": {one: n}} for n in shares.get(kind) or ()]

    match ident:
        case "see" | "control":
            scope = access.get(ident) or {}
            wide = "all" in (scope.get("ha"), scope.get("ext"))
            some = [{"text": v, "by": b, "never": h == "deny"} for h, b, v in scope.get("rules")
                    or ()]  # fmt: skip
            return wide, some + (listed("hears", "hear") if ident == "see" else [])
        case "internet" | "lan":
            if network.get(ident) == "all":
                return True, []
            hosts = network.get("hosts") or () if network.get(ident) == "listed" else ()
            return False, [{"text": h, "allowed_by": {"host": h}} for h in hosts
                           if _is_near(h) == (ident == "lan")]  # fmt: skip
        case "scripts":
            return ident in permissions, listed("starts", "start")
        case "mqtt":
            return ident in permissions, listed("topics", "topic")
        case "secrets":
            return ident in permissions, listed("secrets", "secret") + listed("storage", "storage")
        case "others":
            return False, listed("integrations", "integration")
        case "native":
            return False, listed("native", "native")
        case "loads":
            return False, listed("loads", "load")
        case "unreviewed":
            return False, listed("actions", "action") + listed("calls", "call")
        case "files":
            return False, [
                {"text": f["path"], "write": bool(f.get("write")),
                 "orders": bool(f.get("write")) and takes_orders(f["path"])}
                for f in shares.get("files") or ()
            ]  # fmt: skip
        case "devices":
            return False, [{"text": DEVICES[d], "allowed_by": {"device": d}}
                           for d in access.get("devices") or ()]  # fmt: skip
    return ident in permissions, []


#: What the page says about how sure this is.
ENFORCED, TRIED, GUESSED, DECLARED, NOTHING = "enforced", "tried", "guessed", "declared", "none"


def look(
    access: dict[str, Any] | None, *, asked: Iterable[dict[str, Any]] = (),
    review: Review | None = None, uses: dict[str, float] | None = None, how: str = ENFORCED,
) -> list[dict[str, Any]]:  # fmt: skip
    """Of one extension, all permissions. ``asked`` is what it was refused, from ``access.asked``.
    ``how`` is what holds it to this: the sandbox, the Supervisor, or nothing."""
    access, uses = access or {}, uses or {}
    refused, tried = set(access.get("refused") or ()), list(asked)
    guesses = wants(review) if review is not None else []
    if how == ENFORCED:
        known = {one["name"] for one in tried} | set(access.get("seen") or ())
        # Whoever has chosen some of the entities has said what it gets instead of all of them. If
        # it tries to see another one, that is a question of its own.
        some = {n.partition(":")[0] for n in given(access)} & {"see", "control"}
        known |= {f"{does}:*" for does in some}
        guesses = [w for w in guesses
                   if not _has(access, w) and w.name not in refused | known]  # fmt: skip
    found = []
    for permission in ALL:
        ident = permission.ident
        wide, items = _items(ident, access)
        # What it was refused before it was allowed is no question any more.
        open_tried = [one for one in tried if one["allowed_by"] and not one["settled"]
                      and belongs_to(one["name"]) == ident
                      and not _has(access, Want(one["allowed_by"], one["name"]))]  # fmt: skip
        open_guessed = [w for w in guesses if w.ident == ident]
        allowed = wide or any(not one.get("never") for one in items)
        denied = sorted(n for n in refused if belongs_to(n) == ident)
        if how == NOTHING:
            state = "allowed" if open_guessed else "never"
        elif allowed:
            state = "allowed"
        elif open_tried or open_guessed:
            state = "asking"
        else:
            state = "denied" if denied else "never"
        found.append({
            "id": ident, "kind": permission.kind, "state": state, "wide": wide, "items": items,
            "how": how,
            "asking": [{**one, "how": TRIED} for one in open_tried]
                      + [{**w.as_dict(), "how": GUESSED} for w in open_guessed],
            "denied": denied, "used": uses.get(ident), "scope": access.get(ident) or None
            if permission.kind == "entities" else None,
        })  # fmt: skip
    return found
