"""What takes the place of an integration in custom_components, when Home Assistant imports it.

Usually that is the integration in its own process. If this Home Assistant cannot be made to do
that, somebody may decide that an integration is to run inside it for the time being. Then this
loads the real code, right here. That has to work above all when nothing else does, so it needs
nothing of Home Assistant's, and nothing of the rest of the helper."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Final

FOLDER: Final = "psm_isolated"  # in the configuration directory
#: Next to the code of an integration that is to run inside Home Assistant for now.
INSIDE: Final = "inside"


def place(config: Path, domain: str) -> Path:
    return config / FOLDER / domain


def is_inside(config: Path, domain: str) -> bool:
    return (place(config, domain) / INSIDE).is_file()


def all_inside(config: Path) -> list[str]:
    return [p.parent.name for p in (config / FOLDER).glob(f"*/{INSIDE}")]


def all_apart(config: Path) -> list[str]:
    """Whose code is there, wherever it is to run."""
    return [p.parent.name for p in (config / FOLDER).glob("*/custom_components") if p.is_dir()]


def code_of(base: Path, domain: str) -> Path:
    return base / "custom_components" / domain


def requirements(code: Path) -> list[str]:
    """The packages that the integration itself asks for, and not its stand-in."""
    try:
        about = json.loads((code / "manifest.json").read_text(encoding="utf-8"))
        found = about.get("requirements")
    except (OSError, ValueError):
        return []
    return [str(r) for r in found] if isinstance(found, list) else []


def go_inside(config: Path, domain: str, versions: str) -> None:
    """From the next time that it is imported, and for as long as nothing has changed."""
    (place(config, domain) / INSIDE).write_text(versions, encoding="utf-8")


def look_again(config: Path, versions: str) -> None:
    """There is another Home Assistant or another helper, and that may well be able to run them
    where they belong. Before any of them is imported."""
    for domain in all_inside(config):
        kept = place(config, domain) / INSIDE
        if kept.read_text(encoding="utf-8") != versions:
            kept.unlink()


def stand_in(names: dict[str, Any]) -> None:
    """Fill the module this is called from with what the real one offers."""
    here = Path(names["__file__"])
    parts = names["__name__"].split(".")  # custom_components, the domain, and what is in it
    down = len(parts) - (1 if here.name == "__init__.py" else 2)
    components = here.parents[down]
    config, domain = components.parent, parts[1]
    if is_inside(config, domain):
        return _be_it(names, place(config, domain) / components.name / here.relative_to(components))
    try:
        from . import host
    except Exception as err:
        raise ImportError(
            f"{domain} is to run in a process of its own, and that does not work with this version "
            "of Home Assistant. See the repairs in its settings"
        ) from err
    host.stand_in(names)


def _be_it(names: dict[str, Any], code: Path) -> None:
    """Run the real code, as if it had been found instead of the stand-in."""
    names["__file__"] = str(code)
    if code.name == "__init__.py":
        # So that its other modules are looked for where it has them.
        names["__path__"] = [str(code.parent)]
        spec = names.get("__spec__")
        if spec is not None and spec.submodule_search_locations is not None:
            spec.submodule_search_locations = names["__path__"]
    whole = compile(code.read_bytes(), str(code), "exec", dont_inherit=True)
    exec(whole, names)  # noqa: S102 - it is the integration
