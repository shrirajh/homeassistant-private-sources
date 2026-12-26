"""Where an extension may answer in Home Assistant's web server, and with what.

Whatever a browser runs from there has the rights of whoever is signed in. So without permission
for pages there are none, whatever an answer says of itself, and none takes another's place."""

from __future__ import annotations

import functools
import os
import re
from collections.abc import Iterable, Mapping
from typing import Any, Final

#: What a browser shows, plays or saves, and does not run.
_HARMLESS: Final = frozenset(
    {"application/json", "application/octet-stream", "application/pdf",
     "application/vnd.apple.mpegurl", "application/x-mpegurl", "application/zip", "text/calendar",
     "text/csv", "text/event-stream", "text/plain", "text/vtt", "multipart/x-mixed-replace"}
)  # fmt: skip
#: With what else belongs to one. Of two with a comma between them browsers take the last.
_KIND: Final = re.compile(
    r"([a-z0-9]+/[a-z0-9.+-]+)(\s*;\s*[a-z-]+=(\"[^\",]*\"|[^\s\",;]*))*", re.IGNORECASE
)
#: What an answer may say besides. Others tell a browser what to do about all of Home Assistant,
#: such as to ask somewhere else from now on, or to have a script look after its requests.
_TO_SAY: Final = frozenset(
    {"accept-ranges", "access-control-allow-credentials", "access-control-allow-headers",
     "access-control-allow-methods", "access-control-allow-origin", "access-control-expose-headers",
     "access-control-max-age", "age", "allow", "cache-control", "content-disposition",
     "content-encoding", "content-language", "content-length", "content-range", "date", "etag",
     "expires", "last-modified", "location", "pragma", "retry-after", "vary"}
)  # fmt: skip
#: These are for a server in front of Home Assistant, that would answer with a file of its own.
_FOR_A_PROXY: Final = ("x-accel-", "x-lighttpd-", "x-litespeed-", "x-reproxy-", "x-sendfile")
#: What somebody else has signed in with, that comes along with each request.
_SIGNED_IN_ELSEWHERE: Final = ("cf-access-", "x-auth-request-", "x-forwarded-access-", "x-hassio-",
                               "x-ingress-", "x-supervisor-")  # fmt: skip

#: Of Home Assistant's own pages, which the browser asks for and which are no address of their own.
_PAGES: Final = frozenset(
    {"/.well-known", "/auth", "/config", "/developer-tools", "/energy", "/frontend_es5",
     "/frontend_latest", "/hacsfiles", "/history", "/home", "/local", "/logbook", "/lovelace",
     "/manifest.json", "/map", "/media-browser", "/onboarding.html", "/profile", "/robots.txt",
     "/service_worker.js", "/static", "/sw-modern.js", "/todo"}
)  # fmt: skip
#: Below ``/api``, besides those that are called like an integration. A test compares them with what
#: Home Assistant has.
API: Final = frozenset(
    {"calendars", "camera_proxy", "camera_proxy_stream", "components", "core", "error", "error_log",
     "events", "hassio_auth", "hassio_ingress", "hassio_push", "hls", "image_proxy",
     "image_proxy_stream", "log_out", "media_player_proxy", "plex_image_proxy", "rss_template",
     "services", "states", "telegram_webhooks", "tts_get_url", "tts_proxy", "websocket"}
)  # fmt: skip


def content_type(said: Iterable[str]) -> str | None:
    """The one of an answer without pages. None if it may be a page or a script, or if it is said in
    a way that a browser may understand differently."""
    said = list(said)
    if not said:
        return "application/octet-stream"
    if len(said) > 1 or (found := _KIND.fullmatch(said[0].strip())) is None:
        return None
    kind = found[1].lower()
    if kind in _HARMLESS or (
        kind.startswith(("audio/", "font/", "image/", "video/")) and "xml" not in kind
    ):
        return said[0].strip()
    return None


def headers(answer: Any, kind: str | None) -> list[tuple[str, str]]:
    """Of an answer, as they go on to the browser. Without ``kind`` it may show pages."""
    found = [(k, v) for k, v in answer.items() if not k.lower().startswith(_FOR_A_PROXY)]
    if kind is None:
        return found
    found = [(k, v) for k, v in found if k.lower() in _TO_SAY or k.lower().startswith("x-")]
    found = [(k, v) for k, v in found if k.lower() != "x-content-type-options"]
    found += [("Content-Type", kind), ("X-Content-Type-Options", "nosniff")]
    if not kind.startswith("application/pdf"):  # which browsers do not show with this
        # One that is shown in parts could have a page among them.
        found.append(("Content-Security-Policy", "sandbox; default-src 'none'"))
    return found


def asked_with(request: Mapping[str, str], pages: bool) -> dict[str, str]:
    """What the extension is told that came along with a request."""
    return {
        k: v for k, v in request.items()
        if not k.lower().startswith(_SIGNED_IN_ELSEWHERE) and (pages or k.lower() != "cookie")
    }  # fmt: skip


@functools.cache
def _comes_with(name: str) -> bool:
    """Whether Home Assistant has an integration of this name, used or not."""
    try:
        import homeassistant.components as there
    except ImportError:
        return False
    return name.isidentifier() and any(os.path.isdir(f"{p}/{name}") for p in there.__path__)  # noqa: PTH112


def is_taken(hass: Any, url: str, domain: str = "", its: Iterable[str] = ()) -> bool:
    """Whether Home Assistant or somebody else answers there already, or at what this is a part of,
    or would if it was in use. The longest address counts, so one more in a folder of files would be
    asked before those. ``its`` are those that it has already."""
    path = _ANY.sub("x", url)
    parts = path.split("/")
    if len(parts) < 2 or parts[0] or not parts[1] or "%" in path or "\\" in path:
        return True
    if "{" in "".join(url.split("/")[: 3 if parts[1] == "api" else 2]):
        return True  # everything there is
    first, second = f"/{parts[1]}", parts[2] if len(parts) > 2 else ""
    if first in _PAGES or (first == "/api" and second != domain and (
        not second or second in API or _comes_with(second)
        or second in (hass.data.get("custom_components") or ())
    )):  # fmt: skip
        return True
    mine = {_ANY.sub("x", one) for one in its}
    for resource in hass.http.app.router.resources():
        known = resource.canonical
        if known in ("", "/") or (there := _ANY.sub("x", known)) in mine:
            continue
        if path == there or path.startswith(f"{there}/") or _fits(known, path):
            return True
        if known.partition("{")[0].rstrip("/") == first != "/api":
            return True
    return False


_ANY: Final = re.compile(r"\{[^{}]*\}")


@functools.lru_cache(4096)
def _fits(known: str, path: str) -> bool:
    """Whether somebody who asks for this would have been answered there."""
    if "{" not in known:
        return False
    pattern = "".join(
        re.escape(part) if at % 2 == 0 else ".+" if ":" in part else "[^/]+"
        for at, part in enumerate(re.split(r"\{([^{}]*)\}", known))
    )  # fmt: skip
    return re.fullmatch(pattern, path) is not None
