"""What there is to play. Home Assistant has it in one place for all: the cameras, what others have
recorded or keep, the files in its media folder, and what it says aloud.

An extension has its own, and the cameras and pictures that it sees. Of the rest it may use what the
user has it use, or while somebody plays something on it or looks for something to play."""

from __future__ import annotations

import copy
import re
from collections.abc import Callable
from typing import Any, Final

#: While one of these runs, somebody wants something played by it.
PLAYS: Final = frozenset({"async_browse_media", "async_play_media", "async_search_media"})
_ITEM: Final = re.compile(r"media-source://([\da-z_]+)(?:/(.+))?", re.DOTALL)
#: What these have is an entity each, and goes by the name of that.
_ENTITIES: Final = ("camera", "image")


def entity_in(ident: Any) -> str | None:
    """The entity that something to play is a picture of."""
    if type(ident) is not str or (found := _ITEM.fullmatch(ident)) is None:
        return None
    return found[2] if found[1] in _ENTITIES else None


def _which(reach: Any, said: Any) -> str | None:
    """What it asks for, if it may. As if there were none if it is one that it does not see."""
    ident = said["media_content_id"]
    if ident is not None and type(ident) is not str:
        raise reach.refuse(f"a {type(ident).__name__} for something to play")
    if not ident:
        # Home Assistant may take this for its media folder.
        ident = "media-source://"
    if (found := _ITEM.fullmatch(ident)) is None:
        said["media_content_id"] = ident
        return None
    whose, which = found.groups()
    if whose in _ENTITIES:
        if which is not None and (hidden := reach.sight.unknown(which)) != which:
            ident = f"media-source://{whose}/{hidden}"
    elif not (reach.playing or reach.allowed(whose) or reach.sight.unlimited):
        if whose == "tts":
            from .doings import asks_assistant

            asks_assistant(reach, "having something spoken")
        else:
            raise reach.refuse(f"what there is to play of {whose}", integration=whose)
    said["media_content_id"] = ident
    return whose


def _resolves(reach: Any, said: Any) -> None:
    _which(reach, said)


def _browses(reach: Any, said: Any) -> tuple[Any, int] | None:
    whose, wanted = _which(reach, said), said.get("content_filter")
    if not reach.filters:
        return None

    async def browse() -> Any:
        from homeassistant.components.media_source import async_browse_media

        found = copy.copy(await async_browse_media(said["hass"], said["media_content_id"]))
        if found.children is None:
            return found
        there = [c for c in found.children if not reach.sight.hides(c, words=True)]
        found.children = [c for c in there if wanted is None or c.can_expand or wanted(c)]
        # How many there are that nobody can watch is as much as it gets to know.
        found.not_shown = 0 if whose in _ENTITIES else (
            found.not_shown + len(there) - len(found.children))  # fmt: skip
        return found

    return browse(), 0


FUNCTIONS: Final[dict[tuple[str, str], Callable]] = {
    ("media_source", "async_browse_media"): _browses,
    ("media_source", "async_get_media_image"): _resolves,
    ("media_source", "async_resolve_media"): _resolves,
    ("media_source", "async_search_media"): _resolves,
}
