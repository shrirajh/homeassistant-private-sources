"""After a crash: nothing of private code or half an installation stays behind."""

from __future__ import annotations

import os
import re
from pathlib import Path

import yaml

from psm.content import Targets
from psm.db import Database
from psm.leftovers import sweep

HEX = "0123456789abcdef" * 2


def put(path: Path, text: str = "x") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")
    return path


def test_code_of_nobody_goes_and_what_goes_on_stays(tmp_path: Path) -> None:
    db, cache = Database(tmp_path / "psm.db"), tmp_path / "cache"
    for ident, state in (("read", "done"), ("open", "open"), ("later", "paused")):
        db.execute("INSERT INTO repos (id, url, host, owner, name, category) VALUES "
                   "(?, ?, 'h', 'o', 'n', 'integration')", (ident, ident))  # fmt: skip
        db.execute(
            "INSERT INTO ai_reviews (repo_id, sha, state) VALUES (?, 'x', ?)", (ident, state)
        )
    db.execute("INSERT INTO ahead (what, before, after, state) VALUES ('core', '1', '2', 'open')")
    for name in ("read", "open", "later", "gone", "ahead-core", "ahead-os"):
        put(cache / f"{name}.git/HEAD")
        put(cache / f"ai/{name}/x/code/__init__.py", "PRIVATE = 1")
        put(cache / f"sources/repos/{name}/sha/__init__.py", "PRIVATE = 1")
    put(cache / "ai/open/older/code/__init__.py", "PRIVATE = 1")
    put(cache / "ahead/core/now/homeassistant/core.py")
    put(cache / "packages/somebody.json")
    sweep(db, cache, Targets(tmp_path / "ha", tmp_path / "addons"))
    assert {p.name for p in cache.glob("*.git")} == {"read.git", "open.git", "later.git"}
    assert {p.name for p in (cache / "ai").iterdir()} == {"open", "later", "ahead-core"}
    assert [p.name for p in (cache / "ai/open").iterdir()] == ["x"], "of another version"
    assert all((cache / f"ai/{n}/x/code/__init__.py").exists() for n in ("later", "ahead-core"))
    assert {p.name for p in (cache / "sources/repos").iterdir()} == {"read", "open", "later"}
    assert not (cache / "ahead").exists() and (cache / "packages/somebody.json").exists()


def test_half_an_installation_is_put_right(tmp_path: Path) -> None:
    db, ha = Database(tmp_path / "psm.db"), tmp_path / "ha"
    inside = ha / "custom_components"
    # One had time for both renames, one only for the first, and one for neither.
    put(inside / "done/__init__.py", "new")
    put(inside / f".psm-old-done-{HEX}/__init__.py", "old")
    put(inside / f".psm-old-half_done-{HEX}/__init__.py", "old")
    put(inside / f".psm-new-half_done-{HEX}/__init__.py", "new")
    put(inside / "begun/__init__.py", "old")
    put(inside / f".psm-new-begun-{HEX}/__init__.py", "new")
    put(inside / ".psm-helper-abc_123/psm_reloader/manifest.json")
    apart = ha / "psm_isolated/shaker/custom_components"
    put(apart / f".psm-old-shaker-{HEX}/__init__.py", "old")
    card = put(ha / "www/community/card/card.js", "mine")
    db.execute("PRAGMA foreign_keys = OFF")
    db.execute("INSERT INTO installed_files (repo_id, path, sha256) VALUES ('x', ?, 'x')",
               (str(card),))  # fmt: skip
    put(card.with_name(f".psm-{HEX}"))
    of_somebody_else = [
        put(inside / ".psm-old-notes"), put(inside / ".hidden/x"), put(ha / f".psm-{HEX}"),
        put(ha / ".storage/.psm-writing-abc"),
    ]  # fmt: skip
    sweep(db, tmp_path / "cache", Targets(ha, tmp_path / "addons"))
    assert (inside / "done/__init__.py").read_text() == "new"
    assert (inside / "half_done/__init__.py").read_text() == "old", "or it would be gone"
    assert (inside / "begun/__init__.py").read_text() == "old"
    assert (apart / "shaker/__init__.py").read_text() == "old" and card.read_text() == "mine"
    left = {p for p in ha.rglob(".psm-*")} | {ha / "custom_components/.hidden/x"}
    assert left == set(of_somebody_else)


def test_keys_and_unpacked_code_are_in_memory_only() -> None:
    """Whatever is not cleaned up in there is gone with the container."""
    root = Path(__file__).parents[1] / "private_source_manager"
    assert yaml.safe_load((root / "config.yaml").read_text("utf-8"))["tmpfs"] is True
    made = {
        path.name: re.findall(r"tempfile\.\w+\(([^)]*)\)", path.read_text("utf-8"))
        for path in (root / "app/psm").glob("*.py")
    }
    elsewhere = {n: [a for a in some if "dir=" in a] for n, some in made.items()}
    assert {n: a for n, a in elsewhere.items() if a} == {
        "helper.py": ['prefix=".psm-helper-", dir=self._target.parent']
    }, "and that one has our own helper in it"
    assert os.sep
