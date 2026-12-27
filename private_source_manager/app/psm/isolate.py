"""Install an integration so that it runs in a process of its own.

Its code goes to a folder of its own. Where Home Assistant looks for it there are stand-ins: the
same files, but each Python one asks the helper for what the real one offers, and the helper runs
that in another process (see companion/psm_reloader/isolation). What is no code, such as
translations and services, Home Assistant reads by itself, and so that is in both places."""

from __future__ import annotations

import contextlib
import dataclasses
import json
import logging
import os
import re
import shutil
from pathlib import Path
from typing import Any, Final

import yaml

from .access import check_access
from .content import Plan, Targets

_LOGGER = logging.getLogger(__name__)

FOLDER: Final = "psm_isolated"
SETTINGS: Final = "isolation.json"
HELPER: Final = "psm_reloader"
#: The first helper that can run them.
SINCE: Final = (1, 3, 0)

STAND_IN: Final = '''"""Stands in for this integration, which runs in a process of its own."""

from {helper}.isolation.stand_in import stand_in

stand_in(globals())
'''


def folder(targets: Targets, domain: str) -> Path:
    return targets.ha_config_dir / FOLDER / domain


def _code(targets: Targets, domain: str) -> Path:
    # Under the same name as ever, for that is how its modules know each other.
    return folder(targets, domain) / "custom_components" / domain


def code_of(targets: Targets, domain: str) -> Path:
    """Its own code, wherever that is."""
    apart = _code(targets, domain)
    return apart if apart.is_dir() else targets.ha_config_dir / "custom_components" / domain


def write_stand_in(code: Path, target: Path, helper: str = f"custom_components.{HELPER}") -> None:
    """What Home Assistant finds in custom_components instead of the integration itself."""
    for path in sorted(code.rglob("*")):
        inside = path.relative_to(code)
        if "__pycache__" in inside.parts or path.is_dir():
            continue
        there = target / inside
        there.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix == ".py":
            there.write_text(STAND_IN.format(helper=helper), encoding="utf-8")
        elif inside == Path("manifest.json"):
            about = json.loads(path.read_text(encoding="utf-8"))
            # So that it is there before anything asks for this one.
            about["dependencies"] = sorted({*about.get("dependencies", ()), HELPER})
            # Installing one may run code, so the helper does that where the extension is.
            about["requirements"] = []
            there.write_text(json.dumps(about, indent=2), encoding="utf-8")
        elif path.suffix in (".yaml", ".yml"):
            _write_plainly(path, there)
        else:
            shutil.copy2(path, there)


def _write_plainly(source: Path, target: Path) -> None:
    """Home Assistant reads this file with its own rights, and in one of its own there may be orders
    to read others as well, such as the one with the passwords. Not in one of an extension's."""
    try:
        found = yaml.safe_load(source.read_text(encoding="utf-8"))
    except (yaml.YAMLError, UnicodeDecodeError) as err:
        _LOGGER.warning("Left out %s, which is more than plain YAML: %s", source.name, err)
        return
    text = yaml.safe_dump(found, allow_unicode=True, sort_keys=False)
    target.write_text(text, encoding="utf-8")


def apart(plan: Plan, targets: Targets, scratch: Path) -> Plan:
    """The same plan, with the code elsewhere and stand-ins in its place."""
    files, roots, keep = [], [], {}
    for root in plan.swap_roots:
        domain = root.name
        code = _code(targets, domain)
        source = next(s for s, d in plan.files if d == root / "manifest.json").parent
        write_stand_in(source, scratch / domain)
        files += [(s, code / d.relative_to(root)) for s, d in plan.files if d.is_relative_to(root)]
        files += [(p, root / p.relative_to(scratch / domain))
                  for p in sorted((scratch / domain).rglob("*")) if p.is_file()]  # fmt: skip
        roots += [code, root]
        keep |= {code: (code, root), root: ()}
    return dataclasses.replace(plan, files=files, swap_roots=tuple(roots), keep_from=keep)


def together(plan: Plan, targets: Targets) -> Plan:
    """The plan as it is, for one that may have been apart before."""
    return dataclasses.replace(
        plan, keep_from={root: (_code(targets, root.name), root) for root in plan.swap_roots}
    )


def write_settings(
    targets: Targets, domain: str, access: dict[str, Any], machine: str | None = None,
    by: str | None = None, read: dict[str, str] | None = None,
    compiled: dict[str, str] | None = None,
) -> None:  # fmt: skip
    """For the helper to read when it starts the process. ``machine`` is where, if not here, and
    ``by`` who has said so, for whoever is told that it may do more. ``read`` are the versions of
    its packages that were read, which are the ones to install, and ``compiled`` are its files that
    nobody can read, with the hash of what they were when they were installed."""
    path = folder(targets, domain) / SETTINGS
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix(".tmp")
    # All of it is said, and what is not is a no.
    settings = {"domain": domain, "access": check_access(access), "machine": machine,
                "changed_by": by, "read": read or {}, "compiled": compiled or {}}  # fmt: skip
    fresh.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    os.replace(fresh, path)


def is_apart(targets: Targets, domain: str) -> bool:
    return (folder(targets, domain) / SETTINGS).is_file()


def _give_back(own: Path, shared: Path, domain: str) -> None:
    """Its files, if it had a folder of its own, for from now on it looks where everybody does.
    They are named after it, and what is not stays where it is."""
    if own.is_dir():
        for path in own.iterdir():
            if re.fullmatch(rf"{re.escape(domain)}(?:[._\- ].*)?", path.name) and not (
                shared / path.name
            ).exists():  # fmt: skip
                path.rename(shared / path.name)


def clear(targets: Targets, domain: str, *, moved: bool = False) -> None:
    """Take away what is ours or Python's. What the integration has written itself stays, unless
    it has moved: then its new place has what it is to keep, and this would be out of date."""
    base = folder(targets, domain)
    if moved:
        _give_back(base / "config", targets.ha_config_dir, domain)
        shutil.rmtree(base / "custom_components", ignore_errors=True)
    (base / SETTINGS).unlink(missing_ok=True)
    for left in ("places.json", "handed"):
        shutil.rmtree(base / left, ignore_errors=True)
        with contextlib.suppress(OSError):
            (base / left).unlink()
    for cache in list(base.rglob("__pycache__")):
        shutil.rmtree(cache, ignore_errors=True)
    for path in sorted(base.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()
    if base.is_dir() and not any(base.iterdir()):
        base.rmdir()
