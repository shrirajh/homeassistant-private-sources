"""JSON API handlers."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Awaitable, Callable
from typing import Any, Final

from aiohttp import web

from . import behaviour
from .access import DEVICES, SENSITIVE, allow, asked, check_access, given, names_to_share
from .ai import of_the_code
from .certificates import CertificateError, UnknownCertificate
from .content import Category, ContentError
from .context import (
    AHEAD,
    AI,
    CERTIFICATES,
    CREDENTIALS,
    ERRORS,
    GIT,
    HACS,
    HASS,
    HELPER,
    REPOS,
    SETTINGS,
    UPDATER,
    USAGE,
    VAULT,
)
from .credentials import CredentialInUse, CredentialKind, UnknownCredential
from .gitops import Auth, GitError, HostKeyUnknown
from .harness import HarnessError, clean_url
from .hass import HomeAssistantError
from .hosts import HostError
from .permissions import (
    ALL,
    DECLARED,
    ENFORCED,
    GROUPS,
    NOTHING,
    TRIED,
    asks_for_more,
    look,
    open_ones,
    what_changed,
)
from .reading import Reading
from .report import findings, write
from .repos import (
    AsksForMore,
    Repo,
    RepositoryError,
    RepositoryStore,
    TooYoung,
    UnknownRepository,
    may,
)
from .review import FLAGS, Review
from .sources import Place
from .sshkeys import InvalidKeyMaterial
from .usage import RANGES
from .vault import (
    InvalidPassphrase,
    InvalidRecoveryCode,
    PassphraseAlreadySet,
    PassphraseNotSet,
    Tier,
    TooManyAttempts,
    VaultError,
    VaultLocked,
)

_LOGGER = logging.getLogger(__name__)

Handler = Callable[[web.Request], Awaitable[web.StreamResponse]]

_STATUS_BY_ERROR: tuple[tuple[type[VaultError], int], ...] = (
    (VaultLocked, 423),
    (InvalidPassphrase, 401),
    (InvalidRecoveryCode, 401),
    (TooManyAttempts, 429),
    (PassphraseNotSet, 409),
    (PassphraseAlreadySet, 409),
    (UnknownCredential, 404),
    (CredentialInUse, 409),
)


class ApiError(Exception):
    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


@web.middleware
async def error_middleware(request: web.Request, handler: Handler) -> web.StreamResponse:
    try:
        return await handler(request)
    except ApiError as err:
        return web.json_response({"error": err.message, "code": "ApiError"}, status=err.status)
    except InvalidKeyMaterial as err:
        return web.json_response({"error": str(err), "code": "InvalidKeyMaterial"}, status=400)
    except UnknownRepository as err:
        return web.json_response({"error": str(err), "code": "UnknownRepository"}, status=404)
    except UnknownCertificate as err:
        return web.json_response({"error": str(err), "code": "UnknownCertificate"}, status=404)
    except CertificateError as err:
        return web.json_response({"error": str(err), "code": "CertificateError"}, status=400)
    except ContentError as err:
        return web.json_response({"error": str(err), "code": "ContentError"}, status=400)
    except TooYoung as err:
        return web.json_response(
            {"error": str(err), "code": "TooYoung", **err.as_dict()}, status=409
        )
    except HarnessError as err:
        return web.json_response({"error": str(err), "code": "HarnessError"}, status=400)
    except AsksForMore as err:
        return web.json_response(
            {"error": str(err), "code": "AsksForMore", "version": err.version, "more": err.more},
            status=409,
        )
    except RepositoryError as err:
        return web.json_response({"error": str(err), "code": "RepositoryError"}, status=400)
    except HomeAssistantError as err:
        return web.json_response({"error": str(err), "code": "HomeAssistantError"}, status=502)
    except HostError as err:
        return web.json_response({"error": str(err), "code": "HostError"}, status=502)
    except HostKeyUnknown as err:
        return web.json_response(
            {"error": str(err), "code": "HostKeyUnknown", "detail": err.stderr}, status=409
        )
    except GitError as err:
        return web.json_response(
            {"error": str(err), "code": "GitError", "detail": err.stderr}, status=400
        )
    except VaultError as err:
        status = next((s for kind, s in _STATUS_BY_ERROR if isinstance(err, kind)), 400)
        headers = {}
        if isinstance(err, TooManyAttempts):
            headers["Retry-After"] = str(int(err.retry_after) + 1)
        return web.json_response(
            {"error": str(err), "code": type(err).__name__}, status=status, headers=headers
        )


async def body(request: web.Request) -> dict[str, Any]:
    try:
        payload = await request.json()
    except ValueError as err:
        raise ApiError(400, "expected a JSON body") from err
    if not isinstance(payload, dict):
        raise ApiError(400, "expected a JSON object")
    return payload


def field(payload: dict[str, Any], key: str) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        raise ApiError(400, f"missing field: {key}")
    return value


def _status_payload(request: web.Request) -> dict[str, Any]:
    vault = request.app[VAULT]
    settings = request.app[SETTINGS]
    status = vault.status()
    return {
        "passphrase_set": status.passphrase_set,
        "unlocked": status.unlocked,
        "failed_attempts": status.failed_attempts,
        "retry_after": round(status.retry_after, 1),
        "kdf_n": status.kdf_n,
        "auto_lock_minutes": settings.auto_lock_minutes,
        "recovery_made_at": status.recovery_made_at,
        "lost": status.lost,
    }


async def get_vault(request: web.Request) -> web.Response:
    return web.json_response(_status_payload(request))


async def set_passphrase(request: web.Request) -> web.Response:
    payload = await body(request)
    params = await request.app[VAULT].set_passphrase(field(payload, "passphrase"))
    _LOGGER.info("Passphrase configured")
    return web.json_response({**_status_payload(request), "kdf_n": params.n})


async def change_passphrase(request: web.Request) -> web.Response:
    payload = await body(request)
    await request.app[VAULT].change_passphrase(field(payload, "current"), field(payload, "new"))
    return web.json_response(_status_payload(request))


async def remove_passphrase(request: web.Request) -> web.Response:
    payload = await body(request)
    moved = await request.app[VAULT].remove_passphrase(field(payload, "passphrase"))
    return web.json_response({**_status_payload(request), "migrated": moved})


async def unlock(request: web.Request) -> web.Response:
    payload = await body(request)
    await request.app[VAULT].unlock(field(payload, "passphrase"))
    return web.json_response(_status_payload(request))


async def make_recovery_code(request: web.Request) -> web.Response:
    code = request.app[VAULT].make_recovery_code()
    return web.json_response(
        {**_status_payload(request), "code": code}, headers={"Cache-Control": "no-store"}
    )


async def recover(request: web.Request) -> web.Response:
    payload = await body(request)
    count = request.app[VAULT].recover(field(payload, "code"))
    return web.json_response({**_status_payload(request), "recovered": count})


async def lock(request: web.Request) -> web.Response:
    request.app[VAULT].lock()
    return web.json_response(_status_payload(request))


async def get_theme(request: web.Request) -> web.Response:
    """The active Home Assistant theme, as CSS custom properties.

    Ingress serves the panel in its own document, so nothing cascades in from the
    Home Assistant frontend. The browser applies these to the root element instead.
    """
    hass = request.app[HASS]
    dark = request.query.get("dark") in ("1", "true", "yes")
    empty = {"name": None, "dark": dark, "variables": {}}
    if not hass.available:
        return web.json_response(empty)

    try:
        payload = await hass.themes()
    except HomeAssistantError as err:
        _LOGGER.debug("Could not read themes: %s", err)
        return web.json_response(empty)

    name = payload.get("default_dark_theme") if dark else payload.get("default_theme")
    theme = (payload.get("themes") or {}).get(name)
    if not isinstance(theme, dict):
        # "default" is not in the themes map, so there is nothing to override with.
        return web.json_response(empty)

    # A theme may carry light and dark variants under modes.
    modes = theme.get("modes")
    if isinstance(modes, dict):
        variant = modes.get("dark" if dark else "light")
        theme = {k: v for k, v in theme.items() if k != "modes"}
        if isinstance(variant, dict):
            theme |= variant

    variables = {k: str(v) for k, v in theme.items() if isinstance(v, str | int | float)}
    return web.json_response({"name": name, "dark": dark, "variables": variables})


def _tier(value: object) -> Tier:
    try:
        return Tier(str(value))
    except ValueError as err:
        raise ApiError(400, "tier must be unattended or protected") from err


async def list_credentials(request: web.Request) -> web.Response:
    return web.json_response([c.as_dict() for c in request.app[CREDENTIALS].list()])


async def create_credential(request: web.Request) -> web.Response:
    payload = await body(request)
    store = request.app[CREDENTIALS]
    label = field(payload, "label")
    tier = _tier(payload.get("tier", Tier.UNATTENDED.value))
    kind = field(payload, "kind")

    if kind == CredentialKind.SSH.value:
        material = payload.get("private_key")
        if material is not None and not isinstance(material, str):
            raise ApiError(400, "private_key must be a string")
        credential = store.create_ssh(label, tier, material.encode("utf-8") if material else None)
    elif kind == CredentialKind.TOKEN.value:
        username = payload.get("username")
        credential = store.create_token(
            label,
            tier,
            field(payload, "token"),
            username if isinstance(username, str) and username else None,
        )
    else:
        raise ApiError(400, "kind must be ssh or token")

    return web.json_response(credential.as_dict(), status=201)


async def get_credential(request: web.Request) -> web.Response:
    return web.json_response(request.app[CREDENTIALS].get(request.match_info["cid"]).as_dict())


async def delete_credential(request: web.Request) -> web.Response:
    request.app[CREDENTIALS].delete(request.match_info["cid"])
    return web.json_response({"deleted": True})


async def rotate_credential(request: web.Request) -> web.Response:
    credential = request.app[CREDENTIALS].rotate_ssh(request.match_info["cid"])
    return web.json_response(credential.as_dict())


async def rename_credential(request: web.Request) -> web.Response:
    label = field(await body(request), "label").strip()
    if not label:
        raise ApiError(400, "missing field: label")
    credential = request.app[CREDENTIALS].rename(request.match_info["cid"], label[:120])
    return web.json_response(credential.as_dict())


async def set_credential_tier(request: web.Request) -> web.Response:
    payload = await body(request)
    credential = request.app[CREDENTIALS].set_tier(
        request.match_info["cid"], _tier(field(payload, "tier"))
    )
    return web.json_response(credential.as_dict())


def auth_for(request: web.Request, credential_id: str | None) -> Auth | None:
    """Decrypt a credential for the git layer. Raises if the tier is unavailable."""
    if not credential_id:
        return None
    store = request.app[CREDENTIALS]
    credential = store.get(credential_id)
    return Auth(
        kind=credential.kind,
        secret=store.secret(credential_id),
        username=credential.username,
    )


async def test_credential(request: web.Request) -> web.Response:
    payload = await body(request)
    url = field(payload, "url")
    auth = auth_for(request, request.match_info["cid"])

    refs = await request.app[GIT].ls_remote(url, auth)
    return web.json_response(
        {
            "ok": True,
            "tags": sorted({r.name for r in refs if r.kind == "tag"}),
            "branches": sorted({r.name for r in refs if r.kind == "branch"}),
        }
    )


async def scan_host(request: web.Request) -> web.Response:
    payload = await body(request)
    host = field(payload, "host")
    try:
        port = int(payload.get("port", 22))
    except (TypeError, ValueError) as err:
        raise ApiError(400, "port must be a number") from err

    keys = await request.app[GIT].scan_host(host, port)
    if not keys:
        raise ApiError(404, f"no host keys returned by {host}")
    return web.json_response({"host": host, "port": port, "keys": keys})


async def trust_host(request: web.Request) -> web.Response:
    payload = await body(request)
    lines = payload.get("lines")
    if not isinstance(lines, list) or not all(isinstance(line, str) for line in lines):
        raise ApiError(400, "lines must be a list of strings")
    return web.json_response({"added": request.app[GIT].trust_host(lines)})


def _category(value: object) -> Category | None:
    if value in (None, ""):
        return None
    try:
        return Category(str(value))
    except ValueError as err:
        raise ApiError(400, f"unknown category {value}") from err


def _optional_bool(payload: dict[str, Any], key: str) -> bool | None:
    value = payload.get(key)
    return None if value is None else bool(value)


async def list_repos(request: web.Request) -> web.Response:
    store = request.app[REPOS]
    return web.json_response([_as_dict(store, repo) for repo in store.list()])


async def add_repo(request: web.Request) -> web.Response:
    payload = await body(request)
    ref_kind = str(payload.get("ref_kind") or "tag")
    if ref_kind not in ("tag", "branch"):
        raise ApiError(400, "ref_kind must be tag or branch")
    repo = await request.app[REPOS].add(
        field(payload, "url"),
        credential_id=payload.get("credential_id") or None,
        category=_category(payload.get("category")),
        ref_kind=ref_kind,
        pinned_ref=payload.get("pinned_ref") or None,
        auto_update=bool(payload.get("auto_update", False)),
        min_age_days=payload.get("min_age_days"),
        own=_optional_bool(payload, "own"),
    )
    return web.json_response(repo.as_dict(), status=201)


async def get_repo(request: web.Request) -> web.Response:
    store = request.app[REPOS]
    return web.json_response(_as_dict(store, store.get(request.match_info["rid"])))


def _as_dict(store: RepositoryStore, repo: Repo) -> dict[str, Any]:
    found = repo.as_dict()
    if found["held_back"]:
        found["held_back"]["stands_out"] = store.stands_out(repo)
    return found


async def patch_repo(request: web.Request) -> web.Response:
    payload = await body(request)
    store = request.app[REPOS]

    # Absent keys must leave the field alone, while an explicit empty value clears it.
    optional: dict[str, Any] = {}
    for key in ("credential_id", "pinned_ref", "min_age_days"):
        if key in payload:
            optional[key] = payload[key]

    ref_kind = payload.get("ref_kind")
    if ref_kind not in (None, "", "tag", "branch"):
        raise ApiError(400, "ref_kind must be tag or branch")

    # A pin (or followed branch) has to exist; a commit is stored as its full hash.
    pin = optional.get("pinned_ref")
    if pin and not payload.get("clear_pin"):
        if not isinstance(pin, str):
            raise ApiError(400, "pinned_ref must be a string")
        optional["pinned_ref"] = await store.check_ref(
            request.match_info["rid"], pin, ref_kind or None
        )

    repo = store.update_settings(
        request.match_info["rid"],
        ref_kind=ref_kind or None,
        auto_update=_optional_bool(payload, "auto_update"),
        hot_reload=_optional_bool(payload, "hot_reload"),
        isolated=_optional_bool(payload, "isolated"),
        category=_category(payload.get("category")),
        clear_pin=bool(payload.get("clear_pin", False)),
        **optional,
    )

    # Switching channel changes what counts as available, so recompute it now rather
    # than leaving a stale version until the next scheduled check.
    with contextlib.suppress(GitError):
        await store.refresh_available(repo.id)
    return web.json_response(store.get(repo.id).as_dict())


async def repo_refs(request: web.Request) -> web.Response:
    return web.json_response(await request.app[REPOS].ref_ages(request.match_info["rid"]))


async def add_age_exception(request: web.Request) -> web.Response:
    payload = await body(request)
    store = request.app[REPOS]
    note = payload.get("note")
    if note is not None and not isinstance(note, str):
        raise ApiError(400, "note must be a string")
    repo = store.add_exception(request.match_info["rid"], field(payload, "sha"), note)
    # An exception can change what counts as available.
    with contextlib.suppress(GitError):
        await store.refresh_available(repo.id)
    return web.json_response(store.get(repo.id).as_dict(), status=201)


async def remove_age_exception(request: web.Request) -> web.Response:
    store = request.app[REPOS]
    repo = store.remove_exception(request.match_info["rid"], request.match_info["sha"])
    with contextlib.suppress(GitError):
        await store.refresh_available(repo.id)
    return web.json_response(store.get(repo.id).as_dict())


async def repo_releases(request: web.Request) -> web.Response:
    releases = await request.app[REPOS].releases(request.match_info["rid"])
    return web.json_response([r.as_dict() for r in releases])


async def refresh_repo(request: web.Request) -> web.Response:
    return web.json_response(
        (await request.app[REPOS].refresh(request.match_info["rid"])).as_dict()
    )


def _access(payload: dict[str, Any]) -> dict[str, Any] | None:
    try:
        return check_access(payload.get("access"))
    except ValueError as err:
        raise ApiError(400, str(err)) from err


async def access_options(request: web.Request) -> web.Response:
    """What can be given to an integration that runs in a process of its own."""
    config = request.app[SETTINGS].ha_config_dir
    names = await asyncio.to_thread(names_to_share, config)
    return web.json_response(
        {
            "groups": [{"id": i, "title": t} for i, t in GROUPS],
            "permissions": [p.as_dict() for p in ALL], "devices": DEVICES, "kinds": SENSITIVE,
            "flags": FLAGS, "names": names,
        }
    )  # fmt: skip


async def access_choices(request: web.Request) -> web.Response:
    """The entities there are, and the areas, labels and extensions to choose them by."""
    return web.json_response(await request.app[HASS].choices())


async def access_history(request: web.Request) -> web.Response:
    return web.json_response(await request.app[HASS].access_history())


#: Seconds that somebody waits for an answer before there is one about how far it is.
_SOON: Final = 0.7


def _how(repo: Repo) -> str:
    """What holds it to its permissions."""
    if repo.category == Category.ADDON.value:
        return DECLARED
    return ENFORCED if repo.isolation_active else NOTHING


def _overview(
    store: RepositoryStore, repo: Repo, running: dict[str, Any], review: Review | None
) -> dict[str, Any]:
    """One extension, with all permissions as they are for it."""
    how, processes = _how(repo), _processes(store, repo, running)
    tried = [one for process in processes.values() for one in process["asked"]]
    uses: dict[str, float] = {}
    for process in processes.values():
        for name, when in (process.get("uses") or {}).items():
            uses[name] = max(when, uses.get(name, 0))
    entries = look(may(repo, review), asked=tried, review=review, uses=uses, how=how)
    if how == DECLARED:
        declared = review.of("declared") if review is not None else {}
        for one in entries:
            items = declared.get(one["id"], [])
            one |= {"state": "allowed" if items else "never", "wide": False, "asking": [],
                    "items": [{"text": t} for t in dict.fromkeys(items)]}  # fmt: skip
    elif repo.category == Category.PLUGIN.value:
        for one in entries:
            one |= {"state": "allowed" if one["id"] == "pages" else "never",
                    "wide": one["id"] == "pages", "items": []}  # fmt: skip
    if repo.own:
        # There is nothing to decide, but for what of the machine it has tried and does not have.
        entries = [{**e, "asking": [a for a in e["asking"] if a["how"] == TRIED]} for e in entries]
    return {
        "own": bool(repo.own), "reading": None,
        "id": repo.id, "slug": repo.slug, "name": store.title(repo), "category": repo.category,
        "version": repo.installed_version, "how": how, "note": repo.isolation_note,
        "domains": store.domains(repo.id),
        "permissions": entries,
        # Nothing allows these, so there is nothing to decide.
        "blocked": [one for one in tried if not one["allowed_by"]],
        "flags": [
            *(one for process in processes.values() for one in behaviour.flags(process)),
            *(review.as_dict()["flags"] if review is not None else []),
        ],
        "inside": sorted(review.of("inside")) if review is not None else [],
        "read": review is not None and not review.unread,
    }  # fmt: skip


async def all_permissions(request: web.Request) -> web.Response:
    """Of everything that is installed."""
    store = request.app[REPOS]
    running = (await request.app[HASS].helper_info() or {}).get("isolated") or {}
    return web.json_response(
        [_overview(store, r, running, store.known_review(r.id)) for r in store.list()
         if r.installed]
    )  # fmt: skip


async def repo_permissions(request: web.Request) -> web.Response:
    """Of one. Its code is read now, if that has not happened yet, and until then there is what is
    known so far."""
    store, rid = request.app[REPOS], request.match_info["rid"]
    running = (await request.app[HASS].helper_info() or {}).get("isolated") or {}
    installed = {
        name: version for domain in store.domains(rid)
        for name, version in ((running.get(domain) or {}).get("packages") or {}).items()
    }  # fmt: skip
    review, reading = await store.look(rid, installed, _SOON)
    found = _overview(store, store.get(rid), running, review)
    return web.json_response({**found, "reading": reading.as_dict() if reading else None})


async def put_own(request: web.Request) -> web.Response:
    """Whether an extension is somebody's own."""
    store, rid = request.app[REPOS], request.match_info["rid"]
    own = (await body(request)).get("own")
    if not isinstance(own, bool):
        raise ApiError(400, "own must be true or false")
    note = await store.set_own(rid, own)
    with contextlib.suppress(GitError):
        await store.refresh_available(rid)  # its age does not hold it back any more
    return web.json_response({"repo": store.get(rid).as_dict(), "note": note})


async def review_repo(request: web.Request) -> web.Response:
    store = request.app[REPOS]
    rid = request.match_info["rid"]
    quick = "quick" in request.query  # it is to be installed, and nobody looks at this
    found = await store.look_at(rid, request.query.get("ref") or None, _SOON, quick=quick)
    if isinstance(found, Reading):
        return web.json_response({"reading": found.as_dict()}, status=202)
    target, review = found
    if quick:
        return web.json_response({"version": target.version, "sha": target.sha})
    repo = store.get(rid)
    access, before = repo.access, await store.reviewed_now(rid)
    is_update = before is not None and repo.installed_ref != target.sha
    return web.json_response(
        {
            "version": target.version, "sha": target.sha, **review.as_dict(),
            "installed": repo.installed_version if is_update else None,
            "names": await store.called(repo, repo.installed_ref, target.sha),
            "asks_for_more": asks_for_more(review, access, before)
                             if access is not None and not repo.own else [],
            "decisions": [] if repo.own else [
                w.as_dict() for w in open_ones(review, access, before if is_update else None)],
            "changed": what_changed(before, review) if is_update else None,
            "changed_files": await store.changed_files(rid, target.sha) if is_update else [],
            "source_files": _files_of(store, rid, target.sha),
        }
    )  # fmt: skip


def _files_of(store: RepositoryStore, rid: str, sha: str) -> list[str]:
    return store.sources.files(rid, sha) if store.sources is not None else []


async def ai_settings(request: web.Request) -> web.Response:
    return web.json_response(request.app[AI].settings())


async def put_ai_settings(request: web.Request) -> web.Response:
    return web.json_response(await request.app[AI].set_server(await body(request)))


async def ai_models(request: web.Request) -> web.Response:
    """What a server has to offer, before it is taken."""
    said = await body(request)
    url = clean_url(str(said.get("url") or ""))
    key = str(said.get("key") or "") or request.app[AI].key_for(url)
    return web.json_response({"url": url, "models": sorted(await request.app[AI].models(url, key))})


async def usage_about(request: web.Request) -> web.Response:
    """What each extension takes of the machine now, and whether that is as usual."""
    said, names = request.app[USAGE].about(), request.app[REPOS].names()
    for domain, one in said["extensions"].items():
        one["name"] = names.get(domain, domain)
    return web.json_response(said)


async def usage_over(request: web.Request) -> web.Response:
    range_ = request.query.get("range", "week")
    if range_ not in RANGES:
        raise ApiError(400, f"range must be one of {', '.join(RANGES)}")
    return web.json_response(request.app[USAGE].over(request.match_info["domain"], range_))


async def errors_about(request: web.Request) -> web.Response:
    """What extensions log as an error since something was changed, and did not before."""
    return web.json_response(request.app[ERRORS].about())


async def errors_known(request: web.Request) -> web.Response:
    await request.app[ERRORS].known(request.match_info["domain"])
    return web.json_response(request.app[ERRORS].about())


async def ahead_about(request: web.Request) -> web.Response:
    """New versions of Home Assistant and its operating system, and how far it is with each."""
    ahead = request.app[AHEAD]
    await ahead.check(older_than=600)
    return web.json_response({"settings": ahead.settings(), "versions": ahead.about()})


async def put_ahead_settings(request: web.Request) -> web.Response:
    return web.json_response(request.app[AHEAD].set(await body(request)))


async def ahead_go(request: web.Request) -> web.Response:
    how = str((await body(request)).get("do") or "")
    if how not in ("now", "pause", "on"):
        raise ApiError(400, "do must be now, pause or on")
    request.app[AHEAD].go(request.match_info["what"], how)
    return web.json_response(request.app[AHEAD].about())


async def ahead_details(request: web.Request) -> web.Response:
    return web.json_response(request.app[AHEAD].details(request.match_info["what"]))


async def ahead_difference(request: web.Request) -> web.Response:
    what, name = request.match_info["what"], request.query.get("name", "")
    return web.json_response({"diff": request.app[AHEAD].difference(what, name)})


async def ahead_report(request: web.Request) -> web.Response:
    """As one text, for a person or for a model that can do more: what stands out, or all of it."""
    short = request.query.get("all") != "1"
    text = request.app[AHEAD].report(request.match_info["what"], short=short)
    return web.json_response({"text": text})


async def ai_review(request: web.Request) -> web.Response:
    """How far it is, and what has been said so far."""
    store, rid = request.app[REPOS], request.match_info["rid"]
    target, review = await store.review(rid, request.query.get("ref") or None)
    return web.json_response(await request.app[AI].about(rid, target.sha, review))


async def begin_ai_review(request: web.Request) -> web.Response:
    ref = request.query.get("ref") or None
    return web.json_response(await request.app[AI].start(request.match_info["rid"], ref))


async def pause_ai_review(request: web.Request) -> web.Response:
    rid = request.match_info["rid"]
    target, _review = await request.app[REPOS].review(rid, request.query.get("ref") or None)
    return web.json_response(await request.app[AI].pause(rid, target.sha))


async def repo_diagnostics(request: web.Request) -> web.Response:
    """All that was found, by whatever means, in the form that editors know."""
    store, rid = request.app[REPOS], request.match_info["rid"]
    target, review = await store.review(rid, request.query.get("ref") or None)
    said = await request.app[AI].about(rid, target.sha, review)
    return web.json_response(
        {"sha": target.sha, "diagnostics": [*of_the_code(review), *said["findings"]]}
    )


async def repo_source(request: web.Request) -> web.Response:
    """The text of one file, of the code as it was read."""
    store, rid = request.app[REPOS], request.match_info["rid"]
    target, _review = await store.review(rid, request.query.get("ref") or None)
    if not (name := request.query.get("file")):
        return web.json_response({"sha": target.sha, "files": _files_of(store, rid, target.sha)})
    place = Place(name, package=request.query.get("package") or None)
    text = None
    if store.sources is not None:
        text = await asyncio.to_thread(store.sources.read, rid, target.sha, place)
    if text is None:
        raise ApiError(404, f"{name} is not there to be shown")
    return web.json_response({"sha": target.sha, "file": name, "text": text})


async def repo_report(request: web.Request) -> web.Response:
    """What was found, for somebody else to look into. ``finding`` is the name of a single one."""
    store, rid = request.app[REPOS], request.match_info["rid"]
    target, review = await store.review(rid, request.query.get("ref") or None)
    repo, sources = store.get(rid), store.sources

    def excerpt(place: Place) -> str | None:
        return sources.excerpt(rid, target.sha, place) if sources is not None else None

    about = {"slug": repo.slug, "category": repo.category, "version": target.version,
             "sha": target.sha}  # fmt: skip
    how = _how(repo) if repo.installed else (
        DECLARED if repo.category == Category.ADDON.value
        else ENFORCED if repo.isolated and repo.category == Category.INTEGRATION.value else NOTHING
    )  # fmt: skip
    said = (await request.app[AI].about(rid, target.sha, review))["findings"]
    only = request.query.get("finding") or None
    try:
        text = await asyncio.to_thread(write, about, review, repo.access, how, excerpt, only, said)
    except LookupError:
        raise ApiError(404, "there is no such finding") from None
    return web.json_response(
        {"text": text, "findings": [one["name"] for one in findings(review)],
         "private": repo.credential_id is not None}
    )  # fmt: skip


async def put_access(request: web.Request) -> web.Response:
    store = request.app[REPOS]
    rid = request.match_info["rid"]
    access = _access({"access": await body(request)})
    before = store.get(rid).access or {}
    # What it has now is no longer refused.
    has = given(access or {})
    kept = {k: [n for n in before[k] if n not in has and not (
                n.endswith(":*") and any(h.startswith(n[:-1]) for h in has))]
            for k in ("refused", "seen") if k in before}  # fmt: skip
    note = await store.set_access(rid, {**(access or {}), **kept})
    return web.json_response({"repo": store.get(rid).as_dict(), "note": note})


async def allow_one(request: web.Request) -> web.Response:
    """One thing that it was refused, or some, and nothing else with it."""
    store = request.app[REPOS]
    rid = request.match_info["rid"]
    said = (await body(request)).get("allowed_by")
    some = said if isinstance(said, list) else [said]
    if not some or not all(isinstance(by, dict) for by in some):
        raise ApiError(400, "allowed_by must say what to allow")
    try:
        access = store.get(rid).access or {}
        for by in some:
            access = allow(access, by)
    except (ValueError, TypeError) as err:
        raise ApiError(400, str(err)) from err
    note = await store.set_access(rid, access)
    return web.json_response({"repo": store.get(rid).as_dict(), "note": note})


async def refuse_one(request: web.Request) -> web.Response:
    """It does not have it, and this is about whether that is to be shown as a question."""
    payload, store = await body(request), request.app[REPOS]
    refused, names = bool(payload.get("refused", True)), payload.get("names")
    for name in names if isinstance(names, list) else [field(payload, "name")]:
        store.refuse(request.match_info["rid"], str(name), refused)
    return web.json_response(store.get(request.match_info["rid"]).as_dict())


async def install_repo(request: web.Request) -> web.Response:
    payload = await body(request) if request.can_read_body else {}
    store = request.app[REPOS]
    result = await store.install(
        request.match_info["rid"], payload.get("ref") or None, access=_access(payload),
        quick=bool(payload.get("quick", False)),
    )  # fmt: skip
    return web.json_response(
        {
            "files": result.files,
            "domain": result.domain,
            "resource_url": result.resource_url,
            "addon_slug": result.addon_slug,
            "reloaded": result.reloaded,
            "reload_note": result.reload_note,
            "unchanged": result.unchanged,
            "repo": store.get(request.match_info["rid"]).as_dict(),
        }
    )


async def repo_entries(request: web.Request) -> web.Response:
    """What there is of an integration in Home Assistant, before somebody uninstalls it."""
    return web.json_response(await request.app[REPOS].entries(request.match_info["rid"]))


async def uninstall_repo(request: web.Request) -> web.Response:
    payload = await body(request) if request.can_read_body else {}
    result = await request.app[REPOS].uninstall(
        request.match_info["rid"],
        force=bool(payload.get("force", False)), entries=bool(payload.get("entries", False)),
    )  # fmt: skip
    return web.json_response(
        {"removed": result.removed, "missing": result.missing, "modified": result.modified},
        status=200 if result.clean else 409,
    )


async def delete_repo(request: web.Request) -> web.Response:
    force, entries = (request.query.get(k) in ("1", "true", "yes") for k in ("force", "entries"))
    domains = request.app[REPOS].domains(request.match_info["rid"])
    result = await request.app[REPOS].delete(
        request.match_info["rid"], force=force, entries=entries
    )
    if result.clean:
        await request.app[AI].forget(request.match_info["rid"])
        for domain in domains:
            request.app[USAGE].forget(domain)
            request.app[ERRORS].forget(domain)
    return web.json_response(
        {"deleted": result.clean, "modified": result.modified},
        status=200 if result.clean else 409,
    )


async def check_updates(request: web.Request) -> web.Response:
    return web.json_response((await request.app[UPDATER].run_once()).as_dict())


async def helper_status(request: web.Request) -> web.Response:
    return web.json_response(await request.app[HELPER].status())


async def install_helper(request: web.Request) -> web.Response:
    helper = request.app[HELPER]
    await asyncio.to_thread(helper.install_files)
    return web.json_response(await helper.status())


async def _certificates(request: web.Request, applied: dict[str, Any] | None) -> web.Response:
    """What there is, and whether the running Home Assistant trusts it. Null is not known."""
    found = await asyncio.to_thread(request.app[CERTIFICATES].list)
    trusted = (applied or {}).get("trusted")
    return web.json_response(
        [
            {**one, "trusted": None if trusted is None else one["fingerprint"] in trusted}
            for one in found
        ]
    )


async def list_certificates(request: web.Request) -> web.Response:
    return await _certificates(request, await request.app[CERTIFICATES].apply())


async def add_certificate(request: web.Request) -> web.Response:
    payload = await body(request)
    certificates = request.app[CERTIFICATES]
    await asyncio.to_thread(certificates.add, field(payload, "pem"))
    return await _certificates(request, await certificates.apply())


async def remove_certificate(request: web.Request) -> web.Response:
    certificates = request.app[CERTIFICATES]
    await asyncio.to_thread(certificates.remove, request.match_info["fingerprint"])
    return await _certificates(request, await certificates.apply())


def _processes(store: RepositoryStore, repo: Repo, running: dict[str, Any]) -> dict[str, Any]:
    return {
        domain: {**running[domain], "asked": asked(repo.access or {}, running[domain])}
        for domain in store.domains(repo.id) if domain in running
    }  # fmt: skip


async def list_processes(request: web.Request) -> web.Response:
    """How the processes of all integrations are doing, and what they were not given."""
    store = request.app[REPOS]
    running = (await request.app[HASS].helper_info() or {}).get("isolated") or {}
    found = {r.id: _processes(store, r, running) for r in store.list() if r.isolation_active}
    return web.json_response({rid: some for rid, some in found.items() if some})


async def repo_process(request: web.Request) -> web.Response:
    store = request.app[REPOS]
    running = (await request.app[HASS].helper_info() or {}).get("isolated") or {}
    return web.json_response(_processes(store, store.get(request.match_info["rid"]), running))


def _agent_command(about: dict[str, Any]) -> str | None:
    """What somebody types on another machine to have it run integrations."""
    if not about.get("url"):
        return None
    url = f"{about['url'].rstrip('/')}{about['path']}"
    fetch = (
        "[ -f /data/agent.pyz ] || { wget -qO /data/new "
        f'"{url}" && echo "{about["sha256"]}  /data/new" | sha256sum -c '
        "&& mv /data/new /data/agent.pyz; }; exec python3 /data/agent.pyz /data"
    )
    image = f"ghcr.io/home-assistant/home-assistant:{about['home_assistant']}"
    return (
        "docker run -d --name psm-agent --restart unless-stopped --privileged --network host "
        f"-v psm-agent:/data -v /dev:/dev --entrypoint sh {image} -c '{fetch}'"
    )


async def list_machines(request: web.Request) -> web.Response:
    about = await request.app[HASS].machines()
    used: dict[str, list[str]] = {}
    for repo in request.app[REPOS].list():
        if repo.machine:
            used.setdefault(repo.machine, []).append(repo.slug)
    return web.json_response(
        {
            "machines": [{**m, "used_by": used.get(m["name"], [])} for m in about["machines"]],
            "home_assistant": about["home_assistant"],
            "port": about["port"],
            "command": _agent_command(about),
        }
    )


async def pair_machine(request: web.Request) -> web.Response:
    payload = await body(request)
    port = payload.get("port")
    if not isinstance(port, int) or not 0 < port < 65536:
        raise ApiError(400, "port must be a number from 1 to 65535")
    await request.app[HASS].pair_machine(
        field(payload, "name"), field(payload, "address"), port, field(payload, "code")
    )
    return await list_machines(request)


async def forget_machine(request: web.Request) -> web.Response:
    name = request.match_info["name"]
    using = [r.slug for r in request.app[REPOS].list() if r.machine == name]
    if using:
        raise ApiError(409, f"{', '.join(using)} would have nowhere to run. Move them first")
    await request.app[HASS].forget_machine(name)
    return await list_machines(request)


async def put_machine(request: web.Request) -> web.Response:
    """Which one an integration runs on."""
    store, rid = request.app[REPOS], request.match_info["rid"]
    name = (await body(request)).get("machine")
    if name is not None and not isinstance(name, str):
        raise ApiError(400, "machine must be a name, or null for this one")
    if name:
        known = [m["name"] for m in (await request.app[HASS].machines())["machines"]]
        if name not in known:
            raise ApiError(404, f"There is no machine called {name}")
    note = await store.set_machine(rid, name)
    return web.json_response({"repo": store.get(rid).as_dict(), "note": note})


async def list_hacs(request: web.Request) -> web.Response:
    """What HACS or the Marketplace has installed, and what of that is managed from here by now."""
    hacs = request.app[HACS]
    installed = await asyncio.to_thread(hacs.installed)
    if installed is None:
        return web.json_response({"present": False, "repositories": []})
    ours = {f"{r.owner}/{r.name}".lower() for r in request.app[REPOS].list() if r.installed}
    return web.json_response(
        {
            "present": True,
            "name": await asyncio.to_thread(lambda: hacs.name),
            "repositories": [
                {**i.as_dict(), "ours": i.full_name.lower() in ours} for i in installed
            ],
        }
    )


async def take_over(request: web.Request) -> web.Response:
    done = await request.app[HACS].take_over(request.match_info["hid"])
    repo = request.app[REPOS].get(done.repo_id)
    return web.json_response({"repo": repo.as_dict(), "modified": done.modified, "note": done.note})


async def restart_core(request: web.Request) -> web.Response:
    await request.app[HASS].restart_core()
    return web.json_response({"restarting": True})


def register(app: web.Application) -> None:
    app.router.add_get("/api/vault", get_vault)
    app.router.add_post("/api/vault/passphrase", set_passphrase)
    app.router.add_put("/api/vault/passphrase", change_passphrase)
    app.router.add_delete("/api/vault/passphrase", remove_passphrase)
    app.router.add_post("/api/vault/unlock", unlock)
    app.router.add_post("/api/vault/lock", lock)
    app.router.add_post("/api/vault/recovery-code", make_recovery_code)
    app.router.add_post("/api/vault/recover", recover)

    app.router.add_get("/api/credentials", list_credentials)
    app.router.add_post("/api/credentials", create_credential)
    app.router.add_get("/api/credentials/{cid}", get_credential)
    app.router.add_delete("/api/credentials/{cid}", delete_credential)
    app.router.add_post("/api/credentials/{cid}/rotate", rotate_credential)
    app.router.add_put("/api/credentials/{cid}/tier", set_credential_tier)
    app.router.add_put("/api/credentials/{cid}/label", rename_credential)
    app.router.add_post("/api/credentials/{cid}/test", test_credential)

    app.router.add_post("/api/hosts/scan", scan_host)
    app.router.add_post("/api/hosts/trust", trust_host)

    app.router.add_get("/api/repos", list_repos)
    app.router.add_post("/api/repos", add_repo)
    app.router.add_get("/api/repos/{rid}", get_repo)
    app.router.add_patch("/api/repos/{rid}", patch_repo)
    app.router.add_delete("/api/repos/{rid}", delete_repo)
    app.router.add_get("/api/repos/{rid}/refs", repo_refs)
    app.router.add_post("/api/repos/{rid}/age-exceptions", add_age_exception)
    app.router.add_delete("/api/repos/{rid}/age-exceptions/{sha}", remove_age_exception)
    app.router.add_get("/api/repos/{rid}/releases", repo_releases)
    app.router.add_post("/api/repos/{rid}/refresh", refresh_repo)
    app.router.add_post("/api/repos/{rid}/install", install_repo)
    app.router.add_post("/api/repos/{rid}/uninstall", uninstall_repo)
    app.router.add_get("/api/repos/{rid}/review", review_repo)
    app.router.add_put("/api/repos/{rid}/access", put_access)
    app.router.add_put("/api/repos/{rid}/own", put_own)
    app.router.add_post("/api/repos/{rid}/allow", allow_one)
    app.router.add_post("/api/repos/{rid}/refuse", refuse_one)
    app.router.add_get("/api/repos/{rid}/entries", repo_entries)
    app.router.add_get("/api/processes", list_processes)
    app.router.add_get("/api/access", access_options)
    app.router.add_get("/api/access/choices", access_choices)
    app.router.add_get("/api/access/history", access_history)
    app.router.add_get("/api/permissions", all_permissions)
    app.router.add_get("/api/repos/{rid}/permissions", repo_permissions)
    app.router.add_get("/api/repos/{rid}/source", repo_source)
    app.router.add_get("/api/repos/{rid}/report", repo_report)

    app.router.add_get("/api/repos/{rid}/diagnostics", repo_diagnostics)
    app.router.add_get("/api/repos/{rid}/ai", ai_review)
    app.router.add_post("/api/repos/{rid}/ai", begin_ai_review)
    app.router.add_post("/api/repos/{rid}/ai/pause", pause_ai_review)
    app.router.add_get("/api/usage", usage_about)
    app.router.add_get("/api/usage/{domain}", usage_over)
    app.router.add_get("/api/errors", errors_about)
    app.router.add_post("/api/errors/{domain}/known", errors_known)
    app.router.add_get("/api/ahead", ahead_about)
    app.router.add_put("/api/ahead", put_ahead_settings)
    app.router.add_get("/api/ahead/{what}", ahead_details)
    app.router.add_post("/api/ahead/{what}", ahead_go)
    app.router.add_get("/api/ahead/{what}/difference", ahead_difference)
    app.router.add_get("/api/ahead/{what}/report", ahead_report)
    app.router.add_get("/api/ai", ai_settings)
    app.router.add_put("/api/ai", put_ai_settings)
    app.router.add_post("/api/ai/models", ai_models)

    app.router.add_get("/api/theme", get_theme)
    app.router.add_post("/api/updates/check", check_updates)
    app.router.add_post("/api/core/restart", restart_core)
    app.router.add_get("/api/helper", helper_status)
    app.router.add_post("/api/helper/install", install_helper)
    app.router.add_get("/api/machines", list_machines)
    app.router.add_post("/api/machines", pair_machine)
    app.router.add_delete("/api/machines/{name}", forget_machine)
    app.router.add_put("/api/repos/{rid}/machine", put_machine)
    app.router.add_get("/api/repos/{rid}/process", repo_process)
    app.router.add_get("/api/hacs", list_hacs)
    app.router.add_post("/api/hacs/{hid}/take-over", take_over)
    app.router.add_get("/api/certificates", list_certificates)
    app.router.add_post("/api/certificates", add_certificate)
    app.router.add_delete("/api/certificates/{fingerprint}", remove_certificate)
