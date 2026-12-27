"""Errors that extensions have logged, so that the add-on can say which are new since something was
changed (app/psm/errors.py).

Home Assistant keeps the last ones as well. But of an extension in a process of its own all look as
if they came from the same place there, and what a library of its logs could be anybody's."""

from __future__ import annotations

import logging
import re
import traceback
from collections import OrderedDict
from typing import Any, Final

from .const import DOMAIN

#: Kept of each extension, and how long a text may be. They may log whatever they like.
_MOST: Final = 50
_LONG: Final = 300
_CODE: Final = re.compile(r"custom_components/(\w+)/(.+)")
#: What is different each time in the same message: names in quotes, identifiers and numbers.
_VARIES: Final = re.compile(
    r"'[^']*'|\"[^\"]*\"|\b(?:0x)?[0-9a-f]{8,}\b|\b[a-z_]+\.[a-z0-9_]+\b|\d+(?:[.:,-]\d+)*",
    re.IGNORECASE,
)


def _whose(record: logging.LogRecord) -> tuple[str, str] | None:
    """Which extension it is from, and where in its code. None if it is from none of them."""
    path = record.pathname.replace("\\", "/")
    inside = _CODE.search(path)
    where = inside[2] if inside else "/".join(path.rsplit("/", 2)[-2:])
    if (domain := getattr(record, "psm_domain", None)) is None:
        first, _, rest = record.name.partition(".")
        if first == "custom_components" and rest:
            domain = rest.partition(".")[0]
        elif record.exc_info and record.exc_info[2] is not None:
            # Something of Home Assistant's that has called an extension, which failed.
            for frame, line in traceback.walk_tb(record.exc_info[2]):
                if found := _CODE.search(frame.f_code.co_filename.replace("\\", "/")):
                    domain, where = found[1], f"{found[2]}:{line}"
            return (domain, where) if domain not in (None, DOMAIN) else None
    if domain in (None, DOMAIN):
        return None
    return domain, f"{where}:{record.lineno}"


def _last_line(record: logging.LogRecord) -> str:
    """Of a traceback that is what went wrong."""
    if record.exc_info and record.exc_info[1] is not None and not hasattr(record, "psm_domain"):
        said = traceback.format_exception_only(record.exc_info[1])[-1]
    else:
        said = (record.exc_text or "").strip().rpartition("\n")[2]
    return said.strip()[:_LONG]


class Errors(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.ERROR)
        self._found: dict[str, OrderedDict[str, dict[str, Any]]] = {}

    def emit(self, record: logging.LogRecord) -> None:
        try:
            if (whose := _whose(record)) is None:
                return
            domain, place = whose
            message, trouble = record.getMessage()[:_LONG], _last_line(record)
        except Exception:  # what is said there comes from an extension, and is for Home Assistant
            return
        # The line changes with each version, and is no part of what makes it the same error.
        key = "|".join((record.name, place.rpartition(":")[0], _VARIES.sub("_", message)[:120],
                        trouble.partition(":")[0]))  # fmt: skip
        some = self._found.setdefault(domain, OrderedDict())
        if (one := some.pop(key, None)) is None:
            one = {"first": record.created, "count": 0}
        some[key] = one | {
            "logger": record.name, "place": place, "message": message, "trouble": trouble,
            "last": record.created, "count": one["count"] + 1,
        }  # fmt: skip
        while len(some) > _MOST:
            some.popitem(last=False)

    def about(self) -> list[dict[str, Any]]:
        with self.lock:
            return [
                {"domain": domain, "key": key, **one}
                for domain, some in self._found.items()
                for key, one in some.items()
            ]


def async_watch(hass: Any) -> None:
    from homeassistant.core import callback

    state = hass.data[DOMAIN]
    if state.get("errors") is not None:
        return
    state["errors"] = found = Errors()

    @callback
    def close(_event: Any) -> None:
        state.pop("errors_close", None)
        async_stop(hass)

    logging.getLogger().addHandler(found)
    state["errors_close"] = hass.bus.async_listen_once("homeassistant_close", close)


def async_stop(hass: Any) -> None:
    state = hass.data.get(DOMAIN, {})
    if (found := state.pop("errors", None)) is not None:
        logging.getLogger().removeHandler(found)
    if (unsubscribe := state.pop("errors_close", None)) is not None:
        unsubscribe()
