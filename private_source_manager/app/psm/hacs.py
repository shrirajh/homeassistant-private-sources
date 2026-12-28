"""Take over what HACS has installed, or the Marketplace, as it is called since it is part of Home
Assistant.

It writes down what it has installed, and at which version. From that a repository is tracked here
as if it had been installed from here: at the same commit, with the files that are there. Nothing is
downloaded again and nothing changes for Home Assistant. Then it is told to let go of that, for two
that update the same files would undo each other's work."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from .content import Category
from .hass import HomeAssistant, HomeAssistantError
from .repos import RepositoryError, RepositoryStore

_LOGGER = logging.getLogger(__name__)

_CATEGORIES: Final = {
    "integration": Category.INTEGRATION, "plugin": Category.PLUGIN, "lovelace": Category.PLUGIN,
    "theme": Category.THEME, "python_script": Category.PYTHON_SCRIPT,
    "appdaemon": Category.APPDAEMON,
}  # fmt: skip
#: HACS lists itself as well.
ITSELF: Final = "hacs/integration"
_MARKETPLACE: Final = "marketplace.repositories"


@dataclass(frozen=True)
class Installed:
    ident: str
    full_name: str
    category: str
    domain: str | None
    version: str | None
    commit: str | None
    #: A branch, or a version other than the newest, that somebody has chosen.
    selected: str | None
    default_branch: str | None

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": self.ident, "full_name": self.full_name, "category": self.category,
            "domain": self.domain, "version": self.version or (self.commit or "")[:7] or None,
            "supported": self.category in _CATEGORIES and self.full_name != ITSELF,
        }  # fmt: skip


@dataclass(frozen=True)
class TakenOver:
    repo_id: str
    #: Files that are not as they were released. They stay until the next update.
    modified: list[str]
    #: What is left to do by hand, if anything.
    note: str | None


class Hacs:
    def __init__(
        self, config: Path, repos: RepositoryStore, hass: HomeAssistant,
        base: str = "https://github.com",
    ) -> None:  # fmt: skip
        self._storage, self._repos, self._hass, self._base = config / ".storage", repos, hass, base

    @property
    def name(self) -> str:
        """The Marketplace takes HACS's list with it when it takes its place."""
        return "HACS" if self._read(_MARKETPLACE) is None else "The Marketplace"

    def installed(self) -> list[Installed] | None:
        """None if there is none of the two."""
        found = self._read(_MARKETPLACE) or self._read("hacs.repositories")
        if not found and (data := self._read("hacs.data")):
            found = {
                r["id"]: {"category": category, **r}
                for category, some in (data.get("repositories") or {}).items() for r in some
            }  # fmt: skip
        if found is None:
            return None
        return sorted(
            (
                Installed(
                    str(ident), str(about["full_name"]), str(about.get("category") or ""),
                    about.get("domain"), about.get("version_installed"),
                    about.get("installed_commit"), about.get("selected_tag"),
                    about.get("default_branch"),
                )
                for ident, about in found.items()
                if about.get("installed") and about.get("full_name")
            ),
            key=lambda i: i.full_name.lower(),
        )  # fmt: skip

    def _read(self, key: str) -> dict[str, Any] | None:
        try:
            found = json.loads((self._storage / key).read_text(encoding="utf-8"))["data"]
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return found if isinstance(found, dict) else None

    def url(self, one: Installed) -> str:
        return f"{self._base}/{one.full_name}"

    async def take_over(self, ident: str) -> TakenOver:
        one = next((i for i in self.installed() or () if i.ident == ident), None)
        if one is None:
            raise RepositoryError(f"{self.name} has not installed that")
        category = _CATEGORIES.get(one.category)
        if category is None or one.full_name == ITSELF:
            raise RepositoryError(f"{one.full_name} is not of a kind that can be taken over")

        repo = next((r for r in self._repos.list() if _same(r.url, self.url(one))), None)
        added = repo is None
        if repo is None:
            repo = await self._repos.add(self.url(one), category=category)
        elif repo.installed:
            raise RepositoryError(f"{repo.slug} is installed from here already")
        try:
            modified = await self._repos.adopt(
                repo.id, [ref for ref in (one.version, one.commit, one.selected) if ref],
                follow=one.selected or one.default_branch,
            )  # fmt: skip
        except Exception:
            if added:
                await self._repos.delete(repo.id)
            raise
        note = await self._let_go(one)
        _LOGGER.info("Took %s over, with %d changed files", repo.slug, len(modified))
        return TakenOver(repo.id, modified, note)

    async def _let_go(self, one: Installed) -> str | None:
        try:
            if await self._hass.release_from_hacs(one.ident):
                return None
            why = "it is not running"
        except HomeAssistantError as err:
            if err.code == "unknown_command":
                why = "the helper is too old for that, and has to be updated on the Settings tab"
            else:
                why = str(err)
        return (
            f"{self.name} still lists {one.full_name} and would update it too ({why}). Do not use "
            "its own button to remove it, for that deletes the files"
        )


def _same(left: str, right: str) -> bool:
    return left.lower().removesuffix(".git").rstrip("/") == right.lower().removesuffix(".git")
