"""Certificate authorities, as the panel adds and removes them."""

from __future__ import annotations

from pathlib import Path

import pytest
from aiohttp.test_utils import TestClient
from authorities import certificate, fingerprint, pem

from psm.context import CERTIFICATES
from psm.hass import HomeAssistantError


def folder(tmp_path: Path) -> Path:
    return tmp_path / "homeassistant" / "psm_certificates"


async def add(client: TestClient, text: str) -> tuple[int, dict | list]:
    response = await client.post("/api/certificates", json={"pem": text})
    return response.status, await response.json()


async def test_one_is_kept_where_the_helper_looks(client: TestClient, tmp_path: Path) -> None:
    root, _ = certificate("My root")
    status, listed = await add(client, f"some words first\n{pem(root)}")
    assert status == 200
    [one] = listed
    assert (one["title"], one["fingerprint"]) == ("My root", fingerprint(root))
    assert one["not_after"] == root.not_valid_after_utc.isoformat()
    assert one["trusted"] is None, "nobody has been asked"

    [kept] = folder(tmp_path).iterdir()
    assert kept.name == f"{fingerprint(root)}.pem"
    assert kept.read_text() == pem(root), "and nothing of what was around it"
    assert (await add(client, pem(root)))[1] == listed, "twice is once"
    assert await (await client.get("/api/certificates")).json() == listed


async def test_several_in_one_text(client: TestClient) -> None:
    first, second = certificate("b")[0], certificate("A")[0]
    _, listed = await add(client, pem(first) + pem(second))
    assert [c["title"] for c in listed] == ["A", "b"]


async def test_removing(client: TestClient, tmp_path: Path) -> None:
    root, _ = certificate("My root")
    await add(client, pem(root))
    response = await client.delete(f"/api/certificates/{fingerprint(root)}")
    assert response.status == 200 and await response.json() == []
    assert list(folder(tmp_path).iterdir()) == []
    assert (await client.delete(f"/api/certificates/{fingerprint(root)}")).status == 404


@pytest.mark.parametrize("name", ["..%2f..%2fsecrets", "x", "A" * 64, "0" * 63])
async def test_only_a_fingerprint_names_one(client: TestClient, tmp_path: Path, name: str) -> None:
    secrets = tmp_path / "homeassistant" / "secrets.pem"
    secrets.parent.mkdir(exist_ok=True)
    secrets.write_text("precious")
    assert (await client.delete(f"/api/certificates/{name}")).status == 404
    assert secrets.exists()


async def test_what_is_not_to_be_trusted_is_refused(client: TestClient, tmp_path: Path) -> None:
    root, key = certificate("My root")
    server, _ = certificate("nas.lan", signed_by=(root, key), ca=False)
    old, _ = certificate("Old root", days=-1)
    for text, why in (
        ("hello", "not a certificate"),
        ("-----BEGIN CERTIFICATE-----\nxx\n-----END CERTIFICATE-----\n", "not a certificate"),
        (pem(server), "nas.lan is not a certificate authority"),
        (pem(root) + pem(server), "nas.lan is not a certificate authority"),
        (pem(old), "Old root expired on"),
        (pem(root) + pem(key), "private key"),
        ("x" * 70_000, "too large"),
    ):
        status, answer = await add(client, text)
        assert status == 400 and why in answer["error"], text[:40]
    assert (await client.post("/api/certificates", json={})).status == 400
    assert not folder(tmp_path).exists() or not list(folder(tmp_path).iterdir()), "none of it"


async def test_home_assistant_is_told_and_says_what_it_trusts(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    good, bad = certificate("Good")[0], certificate("Unlucky")[0]
    hass = client.app[CERTIFICATES]._hass
    asked = []

    async def apply() -> dict:
        asked.append(1)
        return {"trusted": [fingerprint(good)]}

    monkeypatch.setattr(type(hass), "available", True)
    monkeypatch.setattr(hass, "apply_certificates", apply)
    _, listed = await add(client, pem(good) + pem(bad))
    assert {c["title"]: c["trusted"] for c in listed} == {"Good": True, "Unlucky": False}
    assert asked == [1]

    async def too_old() -> dict:
        raise HomeAssistantError("Unknown command.", code="unknown_command")

    monkeypatch.setattr(hass, "apply_certificates", too_old)
    listed = await (await client.get("/api/certificates")).json()
    assert [c["trusted"] for c in listed] == [None, None], "kept, and not known"


async def test_a_file_that_is_no_certificate_does_not_hide_the_others(
    client: TestClient, tmp_path: Path
) -> None:
    await add(client, pem(certificate("My root")[0]))
    (folder(tmp_path) / "broken.pem").write_text("nonsense")
    assert len(await (await client.get("/api/certificates")).json()) == 1
