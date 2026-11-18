"""Repository HTTP API."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from aiohttp.test_utils import TestClient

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
