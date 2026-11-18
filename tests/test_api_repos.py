"""Repository HTTP API."""

from __future__ import annotations

import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from aiohttp.test_utils import TestClient

from psm.context import DB

_GIT_ENV = {
    **os.environ,
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True, env=_GIT_ENV
    ).stdout.strip()


@pytest.fixture
def source(tmp_path: Path) -> Path:
    repo = tmp_path / "source"
    demo = repo / "custom_components" / "demo"
    demo.mkdir(parents=True)
    (demo / "manifest.json").write_text('{"domain": "demo"}', encoding="utf-8")
    (demo / "sensor.py").write_text("VERSION = '1.0.0'", encoding="utf-8")
    _git(repo, "init", "-q", "-b", "main")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "initial")
    _git(repo, "tag", "v1.0.0")
    return repo


def _release(repo: Path, version: str) -> None:
    (repo / "custom_components" / "demo" / "sensor.py").write_text(
        f"VERSION = '{version}'", encoding="utf-8"
    )
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", version)
    _git(repo, "tag", f"v{version}")


async def _add(client: TestClient, source: Path, **extra: object) -> dict:
    res = await client.post("/api/repos", json={"url": source.as_uri(), **extra})
    assert res.status == 201, await res.text()
    return await res.json()


async def test_pinning_a_commit_by_its_abbreviation_stores_it_in_full(
    client: TestClient, source: Path
) -> None:
    commit = _git(source, "rev-parse", "HEAD")
    _release(source, "1.1.0")
    repo = await _add(client, source)

    res = await client.patch(f"/api/repos/{repo['id']}", json={"pinned_ref": commit[:8]})
    payload = await res.json()

    assert res.status == 200
    assert payload["pinned_ref"] == commit
    assert payload["pinned"] is True
    assert payload["pinned_label"] == f"v1.0.0 ({commit[:7]})"
    assert payload["available_version"] == "v1.1.0"


async def test_a_pin_that_does_not_resolve_is_refused(client: TestClient, source: Path) -> None:
    repo = await _add(client, source)

    res = await client.patch(f"/api/repos/{repo['id']}", json={"pinned_ref": "a" * 40})
    payload = await res.json()

    assert res.status == 400
    assert "not a branch, tag or commit" in payload["error"]
    assert (await (await client.get(f"/api/repos/{repo['id']}")).json())["pinned_ref"] is None


async def test_a_followed_branch_has_to_be_a_branch(client: TestClient, source: Path) -> None:
    repo = await _add(client, source)

    res = await client.patch(
        f"/api/repos/{repo['id']}", json={"ref_kind": "branch", "pinned_ref": "v1.0.0"}
    )
    assert res.status == 400

    res = await client.patch(
        f"/api/repos/{repo['id']}", json={"ref_kind": "branch", "pinned_ref": "main"}
    )
    payload = await res.json()
    assert res.status == 200
    assert payload["pinned"] is False


async def test_unknown_ref_kind_is_refused(client: TestClient, source: Path) -> None:
    repo = await _add(client, source)

    res = await client.patch(f"/api/repos/{repo['id']}", json={"ref_kind": "nightly"})

    assert res.status == 400


def _backdate(client: TestClient, repo_id: str, days: int) -> None:
    """Pretend the add-on has known every current ref for that many days."""
    moment = (datetime.now(UTC) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    client.server.app[DB].execute(
        "UPDATE ref_sightings SET first_seen = ? WHERE repo_id = ?", (moment, repo_id)
    )


async def test_min_age_settings_round_trip(client: TestClient, source: Path) -> None:
    repo = await _add(client, source)
    assert repo["min_age_days"] is None
    assert repo["age_exceptions"] == []
    assert repo["held_back"] is None

    res = await client.patch(f"/api/repos/{repo['id']}", json={"min_age_days": 7})
    payload = await res.json()
    assert res.status == 200
    assert payload["min_age_days"] == 7
    assert payload["held_back"]["version"] == "v1.0.0"
    assert payload["held_back"]["eligible_at"]

    for bad in (-1, "7", 2.5, True):
        res = await client.patch(f"/api/repos/{repo['id']}", json={"min_age_days": bad})
        assert res.status == 400, bad

    res = await client.patch(f"/api/repos/{repo['id']}", json={"min_age_days": None})
    assert (await res.json())["min_age_days"] is None


async def test_a_too_young_install_is_a_conflict(client: TestClient, source: Path) -> None:
    repo = await _add(client, source, min_age_days=7)

    res = await client.post(f"/api/repos/{repo['id']}/install", json={})
    payload = await res.json()

    assert res.status == 409
    assert payload["code"] == "TooYoung"
    assert payload["min_age_days"] == 7
    assert payload["eligible"] is False
    assert payload["eligible_at"]
    assert len(payload["sha"]) == 40
    assert "requires 7 days" in payload["error"]

    _backdate(client, repo["id"], 8)
    res = await client.post(f"/api/repos/{repo['id']}/install", json={})
    assert res.status == 200
    assert (await res.json())["repo"]["installed_version"] == "v1.0.0"


async def test_exceptions_through_the_api(client: TestClient, source: Path) -> None:
    repo = await _add(client, source, min_age_days=7)
    sha = _git(source, "rev-parse", "HEAD")
    url = f"/api/repos/{repo['id']}/age-exceptions"

    res = await client.post(url, json={"sha": "abc"})
    assert res.status == 400

    res = await client.post(url, json={"sha": sha, "note": "urgent fix"})
    payload = await res.json()
    assert res.status == 201
    assert payload["age_exceptions"][0]["sha"] == sha
    assert payload["age_exceptions"][0]["note"] == "urgent fix"
    assert payload["age_exceptions"][0]["added_at"]
    # The exempt release is available straight away.
    assert payload["available_version"] == "v1.0.0"
    assert payload["held_back"] is None

    res = await client.post(f"/api/repos/{repo['id']}/install", json={})
    assert res.status == 200

    res = await client.delete(f"{url}/{sha}")
    assert res.status == 200
    assert (await res.json())["age_exceptions"] == []
    assert (await client.delete(f"{url}/{sha}")).status == 404


async def test_refs_report_their_age(client: TestClient, source: Path) -> None:
    repo = await _add(client, source, min_age_days=3)
    _backdate(client, repo["id"], 5)
    _release(source, "1.1.0")
    await client.post(f"/api/repos/{repo['id']}/refresh")

    res = await client.get(f"/api/repos/{repo['id']}/refs")
    rows = {row["name"]: row for row in await res.json()}

    assert res.status == 200
    old, new = rows["v1.0.0"], rows["v1.1.0"]
    assert old["kind"] == "tag" and len(old["sha"]) == 40
    assert old["eligible"] is True
    assert old["age_days"] >= 5
    assert old["source"] == "observed"
    assert new["eligible"] is False
    assert new["first_seen"] and new["eligible_at"]
    assert new["published_at"] is None
    assert new["exempt"] is False
