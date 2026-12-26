"""What there is besides entities, and is somebody's: a past, devices, issues, what a user has set
up. An extension may change what is its own. For the rest it takes what it takes to do something
with the entity, or to use the integration, whichever it belongs to."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any, Final

from . import doings
from .link import is_remote


def _word(reach: Any, value: Any) -> str:
    from .rules import _word as word

    return word(reach, value)


# --- statistics --------------------------------------------------------------------------------


def _named(reach: Any, value: Any) -> Iterable[str]:
    """Statistics go by the name of an entity, or ``integration:something``."""
    if is_remote(value):
        raise reach.refuse(f"a {type(value).__name__} for the names of statistics")
    if isinstance(value, dict):
        value = value.get("statistic_id")
    for one in value if isinstance(value, (list, tuple, set, frozenset)) else [value]:
        if one is not None:
            yield _word(reach, one)


def _changes_the_past(reach: Any, said: Any) -> None:
    for name in ("metadata", "new_statistic_id", "statistic_id", "statistic_ids"):
        if (value := said.get(name)) is None:
            continue
        for one in _named(reach, value):
            whose, external, _ = one.partition(":")
            if external and not reach.allowed(whose):
                raise reach.refuse(f"changing the statistics of {whose}", integration=whose)
            if not external and not reach.sight.recalled(one).controls:
                if not reach.sight.recalled(one).sees:
                    one = "an entity"
                raise reach.refuse(f"changing the statistics of {one}", control=one)


def _comes_back(reach: Any, said: Any) -> None:
    """What an entity is to be after a restart."""
    name = said.get("entity_id") or getattr(said.get("entity"), "entity_id", None)
    if not reach.sight.recalled(_word(reach, name)).controls:
        raise reach.refuse("changing what an entity comes back as", control="*")


def _looks_into_the_past(reach: Any, said: Any) -> None:
    """Of what is not for it there is none."""
    if not reach.filters:
        return
    for name in ("statistic_id", "statistic_ids"):
        if (value := said.get(name)) is None:
            continue
        found = [
            one if _has_a_past(reach, one) else one + reach.sight.phantom
            for one in _named(reach, value)
        ]
        said[name] = found[0] if isinstance(value, str) else type(value)(found)


def _looks_at_all_of_the_past(reach: Any, said: Any) -> None:
    if reach.filters and said.get("statistic_ids") is None:
        raise reach.refuse("the statistics of everything", see="*")
    _looks_into_the_past(reach, said)


def _has_a_past(reach: Any, name: str) -> bool:
    return reach.sight.sees_statistic(name)


# --- the registries, and what else is kept ------------------------------------------------------


def _in_its_entry(reach: Any, said: Any) -> None:
    """A device or an entity is put where the entry is, and one that is there is changed."""
    entry = said.get("config_entry")
    ident = said.get("config_entry_id")
    if entry is None and ident is not None:
        entry = reach.hass.config_entries.async_get_entry(_word(reach, ident))
    if entry is not None and not reach.allowed(entry.domain):
        raise reach.refuse(f"changing what belongs to {entry.domain}", integration=entry.domain)


def _its_entity(reach: Any, said: Any) -> None:
    if not reach.allowed(whose := _word(reach, said["platform"])):
        raise reach.refuse(f"changing what belongs to {whose}", integration=whose)
    _in_its_entry(reach, said)


def _in_order(reach: Any, _said: Any) -> None:
    from .rules import _of_house

    _of_house(reach, _said)


def _of_domain(reach: Any, said: Any) -> None:
    if not reach.allowed(whose := _word(reach, said["domain"])):
        raise reach.refuse(f"settling an issue of {whose}", integration=whose)


def _kept_by(reach: Any, _said: Any, owner: Any) -> None:
    """Tags, voice pipelines, helpers: whatever somebody has made in the settings."""
    from .objects import _PAGES, integration_of

    whose = integration_of(type(owner))
    if whose in _PAGES and "pages" in reach.permissions:
        return
    if whose is None or not reach.allowed(whose):
        raise reach.refuse(
            f"changing what is set up in {whose or type(owner).__name__}",
            **({"integration": whose} if whose else {}),
        )


def _to_entity(name: str) -> Callable[[Any, Any, Any], None]:
    """Asked of the entity itself, and not by way of an action."""

    def rule(reach: Any, _said: Any, owner: Any) -> None:
        its = getattr(getattr(owner, "_psm_extension", None), "domain", None) == reach.domain
        if not its and isinstance(entity := getattr(owner, "entity_id", None), str):
            doings.does(reach, f"{entity.partition('.')[0]}.{name}", entity)

    return rule


_ENTITIES: Final = {
    "CalendarEntity": ("async_create_event", "async_delete_event", "async_update_event"),
    "TodoListEntity": ("async_create_todo_item", "async_delete_todo_items",
                       "async_move_todo_item", "async_update_todo_item"),
    "ToggleEntity": ("async_toggle", "async_turn_off", "async_turn_on", "toggle", "turn_off",
                     "turn_on"),
    "Entity": ("async_set_context",),
}  # fmt: skip
_STATISTICS: Final = ("async_adjust_statistics", "async_change_statistics_unit",
                      "async_clear_statistics", "async_import_statistics",
                      "async_update_statistics_metadata")  # fmt: skip
_TO_ENTITIES: Final = {
    (kind, name): _to_entity(name.removeprefix("async_"))
    for kind, names in _ENTITIES.items() for name in names
}  # fmt: skip

FUNCTIONS: Final[dict[tuple[str, str], Callable]] = {
    **{("recorder", name): _changes_the_past
       for name in (*_STATISTICS, "async_add_external_statistics")},
    **{("recorder", name): _looks_into_the_past
       for name in ("async_list_statistic_ids", "get_last_short_term_statistics",
                    "get_last_statistics", "list_statistic_ids", "statistic_during_period")},
    **{("recorder", name): _looks_at_all_of_the_past
       for name in ("get_metadata", "statistics_during_period")},
    **{("issue_registry", name): _of_domain
       for name in ("async_delete_issue", "async_ignore_issue", "async_keep_issue",
                    "async_refresh_issues", "delete_issue")},
    ("entity_registry", "async_migrate_entries"): _in_its_entry,
}  # fmt: skip
METHODS: Final[dict[tuple[str, str], Callable]] = {
    **{("Recorder", name): _changes_the_past for name in _STATISTICS},
    **{("IssueRegistry", name): _of_domain
       for name in ("async_delete", "async_ignore", "async_refresh_issues")},
    **{("CategoryRegistry", name): _in_order for name in ("async_delete", "async_update")},
    **{("RestoreStateData", f"async_restore_entity_{what}"): _comes_back
       for what in ("added", "moved", "removed")},
    ("EntityRegistry", "async_get_or_create"): _its_entity,
    ("EntityRegistry", "async_update_settings"): _in_order,
    **{("DeviceRegistry", name): _in_its_entry
       for name in ("async_get_or_create", "async_get_or_create_child",
                    "async_get_or_create_child_from_info", "async_get_or_create_from_info")},
    **{("StorageCollection", name): _kept_by
       for name in ("async_create_item", "async_delete_item", "async_update_item")},
    **_TO_ENTITIES,
}  # fmt: skip
#: These know the one that they are asked of, besides what is said.
WITH_OWNER: Final = (_kept_by, *_TO_ENTITIES.values())
