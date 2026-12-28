"""What the helper takes from Home Assistant, in parts that can do without each other.

Home Assistant changes every month, and what it does not mean for others changes without notice.
Everything here depends on some of that. So each use of it is a part with a name. If Home Assistant
has changed under one, that one is gone, somebody is told which, and the rest goes on.

This knows nothing of Home Assistant itself, or it could be gone as well."""

from __future__ import annotations

import contextlib
import logging
from collections.abc import Callable, Iterator
from typing import Final

_LOGGER = logging.getLogger(__name__)

#: What somebody will notice if one of these does not work.
MEANS: Final = {
    "commands": "The add-on cannot reach the helper",
    "reload": "Updates of integrations inside Home Assistant take a restart",
    "certificates": "Your own certificate authorities may not be trusted",
    "freezes": "It is not written down which integration froze Home Assistant",
    "isolation": "Integrations cannot run in processes of their own",
    "protection": "It could not be made sure that integrations stay within their limits",
    "history": "You are not told when an integration may do more than before",
    "machines": "Integrations cannot run on other machines",
    "moving": "An integration that moves in or out of Home Assistant needs a restart after that",
    "dialogs": "Integrations in processes of their own cannot be set up or changed in dialogs",
    "entities": "Entities of integrations in processes of their own do not work",
    "signals": "Integrations in processes of their own do not hear what others signal",
    "storage": "Integrations in processes of their own cannot read or write what they keep",
    "web": "Web addresses of integrations in processes of their own do not answer",
    "bluetooth": "Integrations in processes of their own cannot use Bluetooth",
    "searching": "Integrations in processes of their own cannot look for devices in the network",
    "mqtt": "Integrations in processes of their own cannot use an MQTT broker of their own",
    "states": "Integrations in processes of their own are slower with many states",
    "time": "Integrations in processes of their own may have the wrong time zone",
    "writing": "Some answers of Home Assistant cannot be written as JSON or YAML",
    "speed": "Integrations in processes of their own are slower",
    "cleaning up": "Something may go on running for entities that have been removed",
    "sign-in": "Integrations may sign in like whoever is in the house, if that takes no password",
    "errors": "Nobody is told of new errors after an extension was changed",
    "issues": "What does not work is not shown in the repairs",
    "renewal": "A newer helper has to be installed by hand",
}

#: Which do not work, and what was wrong.
missing: dict[str, str] = {}
#: Called when that has changed.
_told: list[Callable[[], None]] = []


def when_changed(tell: Callable[[], None]) -> None:
    _told.append(tell)


def _tell() -> None:
    for tell in _told:
        with contextlib.suppress(Exception):
            tell()


def found(name: str) -> None:
    """It works after all."""
    if missing.pop(name, None) is not None:
        _tell()


def lost(name: str, why: BaseException | str) -> None:
    if name not in missing:
        missing[name] = f"{type(why).__name__}: {why}" if isinstance(why, BaseException) else why
        _LOGGER.error(
            "%s. This version of Home Assistant is probably too new for the helper",
            MEANS.get(name, name), exc_info=why if isinstance(why, BaseException) else None,
        )  # fmt: skip
        _tell()


@contextlib.contextmanager
def part(name: str) -> Iterator[None]:
    """What is done in here is one of them. Whatever goes wrong goes no further."""
    try:
        yield
    except Exception as err:
        lost(name, err)


def works(name: str) -> bool:
    return name not in missing
