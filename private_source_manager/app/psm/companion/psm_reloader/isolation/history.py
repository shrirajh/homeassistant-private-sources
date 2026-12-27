"""What each extension may do, as it was the last time that it was started, and what has changed.

Whoever is signed in can allow more, and so can a page that an extension has put into somebody's
browser. So when one may do more than before, that is said where it is seen without looking for it,
and it stays written down. That is Home Assistant's own notice, and not one on the page where it was
allowed."""

from __future__ import annotations

import logging
import time
from collections.abc import Mapping
from typing import Any, Final

from .network import is_near
from .parts import part

_LOGGER = logging.getLogger(__name__)
KEPT_AS: Final = "psm_reloader.access"
_MOST: Final = 500
_SAVE_AFTER: Final = 30

INSIDE: Final = "inside"
_WORDS: Final = {
    INSIDE: "do everything that Home Assistant can, for it runs inside it and nothing limits it",
    "configuration": "change Home Assistant's configuration, and with it do anything that Home "
                     "Assistant can",
    "commands": "run commands, and with them do anything that Home Assistant can",
    "supervisor": "use the Supervisor: add-ons, backups and the system itself",
    "accounts": "read user accounts and sign-ins",
    "pages": "show pages and cards, which can do all that you can while you look at them",
    "core": "change how Home Assistant works while it runs",
    "secrets": "read all secrets and what every other extension has stored",
    "dbus": "use services of the system underneath",
    "bluetooth_adapter": "use the Bluetooth adapter directly",
    "raw_network": "send and read raw network packets",
    "unheld": "run although the system cannot hold it to its permissions",
    "scripts": "start all scripts and automations",
    "assistant": "use the assistant, voice and AI",
    "notify": "send notifications",
    "mqtt": "send and read all MQTT messages",
}  # fmt: skip
_DEVICES: Final = {
    "serial": "serial ports", "cameras": "cameras on this machine", "gpu": "the graphics chip",
    "audio": "sound devices", "pins": "GPIO, I2C and SPI", "usb": "any USB device",
}  # fmt: skip
_SIDES: Final = {"ha": "Home Assistant's own integrations", "ext": "other extensions"}
_KINDS: Final = {
    "locks": "locks and alarms", "doors": "garage and other doors", "cameras": "camera pictures",
    "people": "people and where they are", "notes": "calendars and to-do lists",
}  # fmt: skip
_SHARES: Final = {
    "secrets": "read the secret {}", "storage": "read and change what is stored as {}",
    "integrations": "use everything of {}, its passwords included", "calls": "call {}, which "
    "nobody has reviewed", "actions": "use the action {}", "starts": "start {}",
    "hears": "hear the event {}", "topics": "use the MQTT topic {}",
    "native": "run compiled code, which nobody can read: {}",
    "loads": "call {} when it loads stored data",
}  # fmt: skip
_NOTHING: Final = {"network": {"internet": "none", "lan": "none"}}
#: What has all of these already.
_WIDER: Final = {"secrets": "secrets", "storage": "secrets", "starts": "scripts",
                 "topics": "mqtt", "integrations": "secrets"}  # fmt: skip


def holds(access: Mapping[str, Any]) -> dict[str, str]:
    """All that one has, each under a name of its own and in words that go on after "may"."""
    found = {f"permission:{p}": _WORDS.get(p, p) for p in access.get("permissions") or ()}
    found |= {f"device:{d}": f"use {_DEVICES.get(d, d)}" for d in access.get("devices") or ()}
    network = access.get("network") or {}
    for side, words in (("internet", "the whole internet"), ("lan", "all of your home network")):
        if network.get(side, "all") == "all":
            found[f"network:{side}"] = f"connect to {words}"
    if "listed" in network.values():
        found |= {f"host:{h}": f"connect to {h}" for h in network.get("hosts") or ()}
    for does in ("see", "control"):
        found |= _entities(does, access.get(does) or {})
    shares = access.get("shares") or {}
    for one in shares.get("files") or ():
        does = "change" if one.get("write") else "read"
        found[f"{does}:{one['path']}"] = f"{does} {one['path']}"
    for kind, words in _SHARES.items():
        found |= {f"{kind}:{n}": words.format(n) for n in shares.get(kind) or ()}
    return found


def _entities(does: str, scope: Mapping[str, Any]) -> dict[str, str]:
    found = {}
    everything = [side for side in _SIDES if scope.get(side) == "all"]
    for side in everything:
        found[f"{does}:{side}"] = f"{does} all entities of {_SIDES[side]}"
    if everything:
        found |= {f"{does}:{k}": f"{does} {_KINDS.get(k, k)}" for k in scope.get("sens") or ()}
    for how, by, value in scope.get("rules") or ():
        if how == "allow":
            what = value if by == "entity" else f"entities of the {by} {value}"
            found[f"{does}:{by}:{value}"] = f"{does} {what}"
    return found


def _never(access: Mapping[str, Any]) -> set[tuple[str, ...]]:
    """What is held back from it whatever else it has."""
    return {
        (does, by, value) for does in ("see", "control")
        for how, by, value in (access.get(does) or {}).get("rules") or () if how == "deny"
    }  # fmt: skip


def gained(before: Mapping[str, Any], after: Mapping[str, Any]) -> list[str]:
    """What the second one has and the first one does not, by itself or as a part of more."""
    had, has = holds(before), holds(after)
    new = []
    for name, words in has.items():
        kind, _, value = name.partition(":")
        wider = {f"permission:{_WIDER.get(kind)}", f"change:{value}" if kind == "read" else ""}
        if kind == "host":
            wider.add("network:lan" if _is_near(value) else "network:internet")
        if name not in had and not wider & had.keys():
            new.append(words)
    return new + [
        f"{does} {'' if by == 'entity' else f'entities of the {by} '}{value}, which you had kept "
        "from it" for does, by, value in sorted(_never(before) - _never(after))
        if any(n.startswith(f"{does}:") for n in has)
    ]  # fmt: skip


def _is_near(host: str) -> bool:
    try:
        return is_near(host)
    except ValueError:
        return False  # a name, and those are of the internet


class History:
    def __init__(self, hass: Any) -> None:
        from homeassistant.helpers.storage import Store

        self._hass = hass
        self._store = Store(hass, 1, KEPT_AS)
        self._known: dict[str, dict[str, Any]] = {}
        self._events: list[dict[str, Any]] = []
        self._uses: dict[str, dict[str, float]] = {}
        #: Whether there was anything to compare with. If not, all is new, and none of it is news.
        self._first = True

    async def async_load(self) -> None:
        if (kept := await self._store.async_load()) is not None:
            self._known, self._events = kept["known"], kept["events"]
            self._uses, self._first = kept.get("uses") or {}, False

    @property
    def known(self) -> list[str]:
        return list(self._known)

    def uses(self, domain: str) -> dict[str, float]:
        """When it last made use of what. To be written in by whoever sees that it does."""
        return self._uses.setdefault(domain, {})

    def events(self) -> list[dict[str, Any]]:
        return list(self._events)

    def _data(self) -> dict[str, Any]:
        return {"known": self._known, "events": self._events, "uses": self._uses}

    async def async_save(self) -> None:
        await self._store.async_save(self._data())

    def save_soon(self) -> None:
        self._store.async_delay_save(self._data, _SAVE_AFTER)

    async def async_look(
        self, domain: str, name: str, access: Mapping[str, Any], by: str | None = None
    ) -> None:
        """``access`` is what it has now that it is about to be started."""
        before = self._known.get(domain)
        if before == access:
            return
        self._known[domain] = dict(access)
        less = gained(access, before) if before else []
        await self._note(
            domain, name, gained(before or _NOTHING, access), less, by, is_new=before is None
        )

    async def async_inside(self, domain: str, name: str) -> None:
        """It had limits, and has none now."""
        lost = self._known.pop(domain, None) is not None
        if lost:
            await self._note(domain, name, [_WORDS[INSIDE]], [], None, is_new=False)

    async def async_gone(self, domain: str) -> None:
        self._uses.pop(domain, None)
        if self._known.pop(domain, None) is not None:
            self._events.append({"at": time.time(), "domain": domain, "removed": True})
            await self._store.async_save(self._data())

    async def _note(self, domain: str, name: str, more: list[str], less: list[str],
                    by: str | None, *, is_new: bool) -> None:  # fmt: skip
        if more or less:
            self._events.append({"at": time.time(), "domain": domain, "name": name, "gained": more,
                                 "lost": less, "by": by, "new": is_new})  # fmt: skip
            del self._events[:-_MOST]
        # Before anybody is told, for whoever is not told finds it here.
        await self._store.async_save(self._data())
        if more and not (is_new and self._first):
            self._tell(domain, name, more, by, is_new=is_new)

    def begun(self) -> None:
        """All that there were at the beginning are known. What comes now is news."""
        self._first = False

    def _tell(self, domain: str, name: str, more: list[str], by: str | None, *,
              is_new: bool) -> None:  # fmt: skip
        _LOGGER.warning("%s may now %s", name, "; ".join(more))
        who = f"{_plain(by)} allowed that. " if by else ""
        text = (
            f"{_plain(name)} {'is new, and may' if is_new else 'may now also'}:\n\n"
            + "\n".join(f"- {_plain(one)}" for one in more[:30])
            + (f"\n- and {len(more) - 30} more" if len(more) > 30 else "")
            + f"\n\n{who}If you did not want this, open Private Sources and take it away. A page "
            "or card of an extension can do this in your name while you look at it."
        )
        with part("history"):
            from homeassistant.components import persistent_notification

            persistent_notification.async_create(
                self._hass, text, f"More permissions for {_plain(name)}", f"psm_access_{domain}"
            )


def _plain(text: str) -> str:
    """Part of this is what somebody has typed, and it is shown as Markdown."""
    return "".join(f"\\{c}" if c in "\\`*_{}[]<>()#|!" else c for c in text)[:300]
