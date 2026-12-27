"""Periodic update checks, auto updates and notifications."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Coroutine
from dataclasses import dataclass, field
from typing import Any

from .ai import Reviews
from .config import Settings
from .credentials import CredentialStore, UnknownCredential
from .hass import HomeAssistant
from .permissions import alarms
from .repos import AsksForMore, BeingRead, Repo, RepositoryStore
from .review import Review
from .vault import Vault

_LOGGER = logging.getLogger(__name__)

STARTUP_DELAY_SECONDS = 45
UPDATES_NOTIFICATION = "psm_updates_available"
LOCKED_NOTIFICATION = "psm_vault_locked"
EARLY_NOTIFICATION = "psm_read_ahead"


@dataclass
class UpdateSummary:
    checked: int = 0
    skipped_locked: int = 0
    updates: list[str] = field(default_factory=list)
    upgraded: list[str] = field(default_factory=list)
    #: Of those, the ones that Home Assistant has loaded already.
    loaded: list[str] = field(default_factory=list)
    held_back: list[str] = field(default_factory=list)
    #: To be installed as soon as a language model has read them, unless that speaks against it.
    reading: list[str] = field(default_factory=list)
    #: Not installed, for they want something that nobody has said they may.
    asking: dict[str, list[str]] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)

    def as_dict(self) -> dict[str, object]:
        return {
            "checked": self.checked,
            "skipped_locked": self.skipped_locked,
            "updates": self.updates,
            "upgraded": self.upgraded,
            "loaded": self.loaded,
            "held_back": self.held_back,
            "reading": self.reading,
            "asking": self.asking,
            "failed": self.failed,
        }


class Updater:
    def __init__(
        self,
        repos: RepositoryStore,
        credentials: CredentialStore,
        vault: Vault,
        hass: HomeAssistant,
        settings: Settings,
        ai: Reviews | None = None,
    ) -> None:
        self._repos = repos
        self._credentials = credentials
        self._vault = vault
        self._hass = hass
        self._settings = settings
        self._ai = ai
        self._locked_notice_sent = False
        self._following: dict[str, asyncio.Task[None]] = {}
        #: What was told since the last time that all were checked, for a notification replaces the
        #: one before it, and these come one by one.
        self._told = UpdateSummary()
        #: What stands out in versions that are too young to be installed, by repository and commit.
        self._noticed: dict[tuple[str, str], tuple[str, list[str]]] = {}

    async def close(self) -> None:
        tasks = list(self._following.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    def _follow(self, what: str, work: Coroutine[Any, Any, None]) -> None:
        """Next to everything else, and only once at a time."""
        if what in self._following:
            return work.close()
        task = self._following[what] = asyncio.create_task(work)
        task.add_done_callback(lambda _done: self._following.pop(what, None))

    async def run_once(self) -> UpdateSummary:
        summary = self._told = UpdateSummary()
        young: list[Repo] = []

        for repo in self._repos.list():
            if not self._reachable(repo):
                summary.skipped_locked += 1
                continue

            try:
                refreshed = await self._repos.refresh(repo.id)
            except Exception as err:  # noqa: BLE001 - one bad repo must not stop the sweep
                _LOGGER.warning("Could not check %s: %s", repo.slug, err)
                summary.failed[repo.slug] = str(err)
                continue

            summary.checked += 1
            if refreshed.held_back_version:
                until = (refreshed.held_back_until or "unknown").replace("T", " ")
                summary.held_back.append(
                    f"{refreshed.slug} {refreshed.held_back_version} (until {until})"
                )
                if not refreshed.pinned:
                    young.append(refreshed)
            if not refreshed.update_available:
                continue
            if refreshed.changes_nothing and (refreshed.pinned or not refreshed.auto_update):
                continue  # nobody has to hear of that

            if refreshed.pinned:
                # Reported, never installed: a pin only moves when someone moves it.
                pin = refreshed.pinned_label or refreshed.pinned_ref
                summary.updates.append(
                    f"{refreshed.slug} {refreshed.available_version} (pinned to {pin})"
                )
                continue

            summary.updates.append(f"{refreshed.slug} {refreshed.available_version}")
            if self._ai is not None and self._ai.settings()["always"]:
                # So that there is something to read by the time somebody looks at the update.
                with contextlib.suppress(Exception):
                    await self._ai.start(repo.id, unasked=True)
            if refreshed.auto_update:
                await self._auto_update(refreshed, summary)

        await self._announce(summary)
        held = {(repo.id, repo.held_back_ref) for repo in young}
        if self._noticed and not held & self._noticed.keys():
            await self._hass.dismiss(EARLY_NOTIFICATION)
        self._noticed = {k: v for k, v in self._noticed.items() if k in held}
        if young:
            self._follow("early", self._read_early(young))
        return summary

    async def _read_early(self, repos: list[Repo]) -> None:
        """What the minimum release age holds back is read already. So somebody hears of it days
        before it could be installed, and by then there is little left to do. It is let in no
        sooner for that, and is read once more by then."""
        for repo in repos:
            try:
                target, review = await self._repos.review(repo.id, repo.held_back_ref)
                odd = alarms(await self._repos.reviewed_now(repo.id), review, own=bool(repo.own))
            except Exception as err:  # noqa: BLE001 - it will be read when it is old enough
                _LOGGER.info("Could not read %s %s yet: %s", repo.slug, repo.held_back_version, err)
                continue
            await self._notice(repo, odd)
            if self._ai is None or not self._ai.settings()["always"]:
                continue
            with contextlib.suppress(Exception):
                await self._ai.start(repo.id, target.sha, unasked=True)
                self._follow(f"{repo.id} {target.sha}", self._when_read_early(repo, review))

    async def _when_read_early(self, repo: Repo, review: Review) -> None:
        await self._ai.finished(repo.id, repo.held_back_ref)
        await self._notice(repo, await self._ai.noted(repo.id, repo.held_back_ref, review))

    async def _notice(self, repo: Repo, odd: list[str]) -> None:
        """Tells somebody, but not of the same thing twice."""
        name = (repo.id, repo.held_back_ref or "")
        _what, known = self._noticed.get(name, ("", []))
        if not (new := [line for line in odd if line not in known]):
            return
        self._noticed[name] = (f"{repo.slug} {repo.held_back_version}", [*known, *new])
        lines = "\n".join(f"- {what}: {'; '.join(some)}" for what, some in self._noticed.values())
        await self._hass.notify(
            "Something stands out in releases that are still held back",
            "These are too young to be installed, by the minimum release age that you have set. "
            f"They have been read already:\n{lines}"
            "\n\nThere is time to look at them in the Private Sources panel.",
            EARLY_NOTIFICATION,
        )

    async def _read_all(self) -> None:
        """Another version of this may find other things in the code that is there. So it is read
        once more before somebody waits for that."""
        for repo in self._repos.list():
            if repo.installed:
                with contextlib.suppress(Exception):
                    await self._repos.reviewed_now(repo.id)

    async def loop(self) -> None:
        interval = self._settings.update_interval_hours
        if interval <= 0:
            _LOGGER.info("Update checking is disabled")
            return

        await asyncio.sleep(STARTUP_DELAY_SECONDS)
        await self._read_all()
        while True:
            try:
                await self.run_once()
            except asyncio.CancelledError:
                raise
            except Exception:
                _LOGGER.exception("Update check failed")
            await asyncio.sleep(interval * 3600)

    def _reachable(self, repo: Repo) -> bool:
        """Protected tier repositories cannot be checked while the vault is locked."""
        if not repo.credential_id:
            return True
        try:
            credential = self._credentials.get(repo.credential_id)
        except UnknownCredential:
            return True
        return self._vault.available(credential.tier)

    async def _auto_update(self, repo: Repo, summary: UpdateSummary) -> None:
        what = f"{repo.slug} {repo.available_version}"
        try:
            result = await self._repos.install(
                repo.id, unattended=True, ask=self._ai.verdict if self._ai is not None else None
            )
        except BeingRead:
            summary.updates.remove(what)
            summary.reading.append(what)
            self._follow(repo.id, self._when_read(repo.id))
            return
        except AsksForMore as err:
            summary.asking[f"{repo.slug} {err.version}"] = err.more
            return
        except Exception as err:  # noqa: BLE001 - a failed upgrade must not stop the sweep
            _LOGGER.warning("Auto update of %s failed: %s", repo.slug, err)
            summary.failed[repo.slug] = str(err)
            return
        summary.upgraded.append(repo.slug)
        if result.reloaded or result.unchanged:
            summary.loaded.append(repo.slug)
        summary.updates.remove(what)

    async def _when_read(self, repo_id: str) -> None:
        """Installs one as soon as it has been read. Not at the next check, which may be hours
        away."""
        for _ in range(3):  # another commit may have come in the meantime, which is read as well
            await self._ai.finished(repo_id)
            repo = self._repos.get(repo_id)
            if not repo.auto_update or repo.pinned or not repo.update_available:
                return  # somebody was faster, or does not want it any more
            summary, what = self._told, f"{repo.slug} {repo.available_version}"
            summary.reading = [w for w in summary.reading if not w.startswith(f"{repo.slug} ")]
            summary.updates.append(what)
            await self._auto_update(repo, summary)
            if what not in summary.reading:
                await self._announce(summary)
                return

    async def _announce(self, summary: UpdateSummary) -> None:
        if not self._hass.available:
            return

        if self._settings.notify_on_update:
            if summary.updates:
                lines = "\n".join(f"- {entry}" for entry in summary.updates)
                await self._hass.notify(
                    "Private source updates",
                    f"Updates are available for:\n{lines}",
                    UPDATES_NOTIFICATION,
                )
            else:
                await self._hass.dismiss(UPDATES_NOTIFICATION)

        if summary.upgraded:
            lines = "\n".join(f"- {slug}" for slug in summary.upgraded)
            waiting = [slug for slug in summary.upgraded if slug not in summary.loaded]
            then = "They are running already."
            if waiting:
                then = f"Restart Home Assistant to load {', '.join(waiting)}."
            await self._hass.notify(
                "Private sources updated",
                f"Installed updates for:\n{lines}\n\n{then}",
                "psm_auto_updated",
            )

        if summary.asking:
            lines = "\n".join(f"- {what}: {'; '.join(more)}"
                              for what, more in summary.asking.items())  # fmt: skip
            await self._hass.notify(
                "Updates that wait for you",
                "These were not installed. They want something that they were not given, or "
                f"somebody should look at their code first:\n{lines}"
                "\n\nReview them in the Private Sources panel, and install them if all is well.",
                "psm_asking",
            )

        await self._announce_lock(summary)

    async def _announce_lock(self, summary: UpdateSummary) -> None:
        if not summary.skipped_locked:
            self._locked_notice_sent = False
            await self._hass.dismiss(LOCKED_NOTIFICATION)
            return

        # One reminder per lock session, not one per check.
        if self._locked_notice_sent:
            return
        self._locked_notice_sent = True
        await self._hass.notify(
            "Private source vault is locked",
            f"{summary.skipped_locked} protected repositories were not checked. "
            "Unlock the vault in the Private Sources panel to resume.",
            LOCKED_NOTIFICATION,
        )
