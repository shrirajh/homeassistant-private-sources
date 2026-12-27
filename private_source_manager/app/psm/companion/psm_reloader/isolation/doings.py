"""What an extension has Home Assistant do: actions, events, messages, the assistant. Each of these
is a permission of its own, and which entities it may do something with is in ``sight``.

What only looks is as if there was nothing to be seen. What does something is refused, and says so,
for the extension cannot go on as if it had been done. A message to the user is the exception: many
extensions tell of trouble like that, and are not to fail over it."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any, Final

from .link import CALLS, is_remote
from .sight import names_in

#: Actions that only look. With an answer that has been gone through like all others.
_LOOKS: Final = frozenset(
    {"calendar.get_events", "calendar.list_events", "logbook.log", "media_player.browse_media",
     "media_player.search_media", "recorder.get_history", "recorder.get_statistics",
     "todo.get_items", "weather.get_forecast", "weather.get_forecasts"}
)  # fmt: skip
_STARTS: Final = ("automation", "scene", "script")
_ASSISTANT: Final = ("ai_task", "assist_pipeline", "assist_satellite", "conversation",
                     "intent_script")  # fmt: skip
#: Whatever these do goes to somebody, or takes away what has gone there.
_NOTIFY: Final = ("html5", "mastodon", "matrix", "notify", "ntfy", "persistent_notification",
                  "prowl", "pushover", "smtp", "telegram_bot")  # fmt: skip
_TARGET: Final = ("entity_id", "device_id", "area_id", "floor_id", "label_id")
#: What Home Assistant says of itself, and is no news about anything in the house.
_OF_THE_HOUSE: Final = frozenset(
    {"area_registry_updated", "category_registry_updated", "component_loaded",
     "core_config_updated", "floor_registry_updated", "label_registry_updated", "labs_updated",
     "logging_changed", "lovelace_updated", "panels_updated", "service_registered",
     "service_removed", "themes_updated"}
)  # fmt: skip
_CODES: Final = re.compile(r"code|password|pin|secret|token|credential", re.IGNORECASE)


# --- events ------------------------------------------------------------------------------------


def is_its_event(reach: Any, event: str) -> bool:
    """By the name: whoever has an automation for such a one has it for this extension."""
    return event == reach.domain or event.startswith((f"{reach.domain}_", f"{reach.domain}."))


def heard(reach: Any, event: Any) -> Any:
    """An event as it may hear of it. None if it is not to."""
    kind, data, sight = str(event.event_type), event.data, reach.sight
    if kind in ("state_changed", "state_reported"):
        return event if sight.recalled(data["entity_id"]).sees else None
    if kind == "entity_registry_updated":
        names = {data["entity_id"], data.get("old_entity_id") or data["entity_id"]}
        return event if any(sight.recalled(n).sees for n in names) else None
    if kind == "device_registry_updated":
        return event if sight.recalls_device(data["device_id"], data.get("device")) else None
    if kind.startswith("homeassistant_") or kind in _OF_THE_HOUSE or is_its_event(reach, kind):
        return event
    if kind == "call_service" and data.get("domain") == reach.domain:
        return event
    names = set(names_in(dict(data)))
    if any(not sight.sees(n) for n in names):
        return None
    if not (kind in reach.hears or sight.see.ha == "all" or (
        names and any(map(sight.about, names))
    )):  # fmt: skip
        return None
    return _without_codes(event) if kind == "call_service" else event


def _without_codes(event: Any) -> Any:
    """What somebody has entered to open a door is nobody's business but the door's."""
    given = event.data.get("service_data")
    if not isinstance(given, dict) or not any(_CODES.search(str(k)) for k in given):
        return event
    kept = {k: v for k, v in given.items() if not _CODES.search(str(k))}
    return type(event)(event.event_type, {**event.data, "service_data": kept}, event.origin,
                       event.time_fired_timestamp, event.context)  # fmt: skip


def _listens(reach: Any, said: Any) -> None:
    """The filter is called with what an event says, and so before anybody has looked at that."""
    _wants_to_hear(reach, said)
    if (wanted := said.get("event_filter")) is None or reach.sight.unlimited:
        return
    kind = str(said["event_type"])
    if kind == "*":
        raise reach.refuse("a filter of its own for all events at once")
    from homeassistant.core import Event, callback

    @callback
    def filtered(data: Any) -> bool:
        event = heard(reach, Event(kind, data))
        return event is not None and bool(wanted(event.data))

    said["event_filter"] = filtered


def _wants_to_hear(reach: Any, said: Any) -> None:
    """Nothing is wrong with asking. It just does not hear of some, and somebody may see that."""
    kind = str(said["event_type"])
    if kind in ("state_changed", "state_reported", "*"):
        if reach.sight.see.empty and not reach.sight.unlimited:
            reach.note("seeing what happens to all entities", see="*")
    elif not (
        kind.startswith("homeassistant_") or kind.endswith("_registry_updated")
        or kind in _OF_THE_HOUSE or is_its_event(reach, kind) or kind in reach.hears
        or reach.sight.see.ha == "all" or reach.sight.unlimited
    ):  # fmt: skip
        reach.note(f"hearing the event {kind}", hear=kind)


def _starts_by_event(reach: Any, event: str) -> bool:
    """Whether an automation of the user's waits for it."""
    from .rules import behind_function

    listeners = getattr(reach.hass.bus, "_listeners", {})
    for listener in (*listeners.get(event, ()), *listeners.get("*", ())):
        job = listener[0] if isinstance(listener, tuple) else listener
        target = behind_function(getattr(job, "target", job))
        module = getattr(target, "__module__", None) or getattr(
            getattr(target, "func", None), "__module__", "")  # fmt: skip
        if "triggers.event" in str(module):
            return True
    return False


def fires(reach: Any, event: str) -> None:
    if is_its_event(reach, event) or not _starts_by_event(reach, event):
        return
    if not may_start(reach, f"event:{event}"):
        raise reach.refuse(f"starting automations with the event {event}", start=f"event:{event}")


# --- scripts and automations -------------------------------------------------------------------


def may_start(reach: Any, what: str) -> bool:
    if "scripts" in reach.permissions or what in reach.starts or reach.sight.unlimited:
        reach.sight.used("scripts")
        return True
    return False


# --- actions -----------------------------------------------------------------------------------


def do(reach: Any, whole: str, given: dict[str, Any], *, entities: bool, its: bool) -> bool:
    """Before an action is called. ``given`` is all that it is given, and is changed so that it does
    something to those entities only that this extension may do something with. ``entities``: it is
    one that Home Assistant calls for each of them. False if nothing is left to be done."""
    domain, name = whole.split(".", 1)
    sight = reach.sight
    if its or whole in reach.actions or sight.unlimited:
        return True
    if domain in _NOTIFY:
        if domain == "persistent_notification":
            _not_ours(reach, given.get("notification_id"), all_=name == "dismiss_all")
        return _notifies(reach, whole, quiet=domain == "persistent_notification")
    if domain in _ASSISTANT and name != "reload":
        return asks_assistant(reach, whole)
    if whole == "mqtt.publish":
        publishes(reach, given.get("topic"))
        return True
    if domain == "script" and name not in ("reload", "toggle", "turn_off", "turn_on"):
        if not may_start(reach, whole):
            raise reach.refuse(f"starting {whole}", start=whole)
        return True
    for key in given.keys() - _TARGET:
        given[key] = sight.unknown(given[key])  # as if there were none of that name
    aimed = any(given.get(k) not in (None, [], "none") for k in _TARGET)
    if not aimed and entities and any(k in given for k in _TARGET):
        return False  # at nobody, which is what is left of a name that there is not
    if aimed and not _aim(reach, whole, given, entities):
        return False
    others = {k: v for k, v in given.items() if k not in _TARGET}
    named = set(names_in(others))
    known = {n for n in named if sight.about(n) is not None}
    for one in sorted(known):
        if not _may(reach, whole, one):
            raise _refused(reach, whole, one)
    if not aimed and not known:
        _without_entities(reach, whole, domain)
    return True


def _may(reach: Any, whole: str, entity: str) -> bool:
    if whole in _LOOKS:
        return reach.sight.sees(entity)
    if entity.partition(".")[0] in _STARTS and not whole.startswith("scene.") or (
        whole in ("scene.turn_on", "scene.delete")
    ):  # fmt: skip
        return reach.sight.is_its(entity) or may_start(reach, entity)
    return reach.sight.controls(entity)


def does(reach: Any, whole: str, entity: str) -> None:
    """Asked of the entity itself. No more than the action of that name would do."""
    if not _may(reach, whole, entity):
        raise _refused(reach, whole, entity)


def _by(whole: str, entity: str) -> dict[str, str]:
    """What would allow it."""
    if entity.partition(".")[0] in _STARTS and whole not in ("scene.apply", "scene.create"):
        return {"start": entity}
    return {"see" if whole in _LOOKS else "control": entity}


def _refused(reach: Any, whole: str, entity: str) -> Exception:
    return reach.refuse(f"{whole} for {entity}", **_by(whole, entity))


def _aim(reach: Any, whole: str, given: dict[str, Any], entities: bool) -> bool:
    """Whom it is aimed at, by their names. An area or a label means all that are in it, and those
    that it may not do anything with are left out."""
    from homeassistant.helpers.target import (
        TargetSelection,
        async_extract_referenced_entity_ids,
    )

    domain = whole.partition(".")[0]
    said = _all_of(given.get("entity_id"))
    if "all" in said:
        one = domain if entities and domain != "homeassistant" else None
        known = reach.hass.states.async_entity_ids(one)
        meant, direct = set(known), set()
        if reach.sight.control.empty and whole not in _LOOKS:
            reach.note(f"{whole} for all", control="*")
    else:
        found = async_extract_referenced_entity_ids(reach.hass, TargetSelection(given))
        direct, meant = set(found.referenced), found.referenced | found.indirectly_referenced
    may = {e for e in meant if _may(reach, whole, e)}
    for one in sorted(direct - may):
        if reach.sight.sees(one):
            raise _refused(reach, whole, one)
        reach.note(f"{whole} for {one}", **_by(whole, one))
    for one in sorted(meant - may - direct)[:20]:
        if "all" not in said and (
            not entities or domain in ("homeassistant", one.partition(".")[0])
        ):
            reach.note(f"{whole} for {one}", **_by(whole, one))
    if may:
        reach.sight.used("see" if whole in _LOOKS else "control")
    if entities:
        _is_for(given, may)
        return bool(may)
    return _aim_itself(reach, whole, given, meant, may)


def _is_for(given: dict[str, Any], entities: Iterable[str]) -> None:
    for key in _TARGET:
        given.pop(key, None)
    given["entity_id"] = sorted(entities)


def _aim_itself(
    reach: Any, whole: str, given: dict[str, Any], meant: set[str], may: set[str]
) -> bool:
    """An action that finds out for itself whom it is for, and may do something with a device as
    such, or with an area. What the extension does not see makes no difference to it: neither that
    something is left out, nor that there would have been something."""
    sight, domain = reach.sight, whole.partition(".")[0]
    looks, named = whole in _LOOKS, _all_of(given.get("entity_id"))
    if "all" in named:
        _is_for(given, may)
        return bool(may)
    places = [k for k in _TARGET[2:] if given.get(k)]
    if devices := _all_of(given.get("device_id")):
        if looks or places:
            places.append("device_id")
        elif meant - may:
            raise reach.refuse(f"{whole} for all that there is of a device", action=whole)
        elif not meant:
            for device in devices:
                if not sight.sees_device(device):
                    raise reach.refuse(f"{whole} for a device that it does not see", action=whole)
            _without_entities(reach, whole, domain)
    # Without a place, only a group can have somebody in it who was not named.
    if meant - may - set(named) or (places and (looks or not _may_all(reach, domain))):
        if may:
            _is_for(given, {*may, *sight.unknown(named)} - {n for n in named if n not in meant})
            return True
        if not looks:
            _without_entities(reach, whole, domain)
            return False
    if named:
        given["entity_id"] = sight.unknown(given["entity_id"])
    if meant:
        # A place in which there is nothing for it to see is as good as none.
        given |= {k: _renamed(given[k], sight.phantom) for k in places if not may}
    return True


def _renamed(said: Any, phantom: str) -> Any:
    return said + phantom if isinstance(said, str) else [f"{one}{phantom}" for one in said]


def _all_of(said: Any) -> list[str]:
    return [said] if isinstance(said, str) else [str(s) for s in said or ()]


def _without_entities(reach: Any, whole: str, domain: str) -> None:
    """Nothing says whom it is about. So it takes somebody who may do something with all."""
    if not _may_all(reach, domain):
        raise reach.refuse(f"the action {whole}", action=whole)
    reach.sight.used("control")


def _may_all(reach: Any, domain: str) -> bool:
    from .sight import is_custom

    scope, custom = reach.sight.control, is_custom(reach.hass, domain)
    return (scope.ext if custom else scope.ha) == "all" or (
        ("allow", "integration", domain) in scope.rules
    ) or reach.allowed(domain)  # fmt: skip


# --- messages ----------------------------------------------------------------------------------


def _notifies(reach: Any, what: str, *, quiet: bool) -> bool:
    if "notify" in reach.permissions or reach.sight.unlimited:
        reach.sight.used("notify")
        return True
    if quiet:
        reach.note(f"{what}, to tell you something", permission="notify")
        return False
    raise reach.refuse(what, permission="notify")


def _covers(allowed: str, wanted: str) -> bool:
    """Whether all topics that fit the second one fit the first."""
    have, want = allowed.split("/"), wanted.split("/")
    for at, part in enumerate(have):
        if part == "#":
            return True
        if at >= len(want) or want[at] == "#" or (part != "+" and part != want[at]):
            return False
    return len(have) == len(want)


def may_topic(reach: Any, topic: Any) -> bool:
    if "mqtt" in reach.permissions or reach.sight.unlimited:
        reach.sight.used("mqtt")
        return True
    if type(topic) is str and any(_covers(t, topic) for t in reach.topics):
        reach.sight.used("mqtt")
        return True
    return False


def publishes(reach: Any, topic: Any) -> None:
    if not may_topic(reach, topic):
        raise reach.refuse(f"sending to the MQTT topic {str(topic)[:120]}", topic=str(topic)[:200])


def nothing() -> None:
    """To stop what was never begun."""


def _publishes(reach: Any, said: Any) -> None:
    publishes(reach, said["topic"])


def _subscribes(reach: Any, said: Any) -> tuple[Any, int] | None:
    if may_topic(reach, topic := said["topic"]):
        return None
    reach.note(f"listening to the MQTT topic {str(topic)[:120]}", topic=str(topic)[:200])
    return nothing, CALLS


def _subscribes_to_some(reach: Any, said: Any) -> None:
    kept = {}
    for name, about in dict(said["topics"]).items():
        topic = about.get("topic") if isinstance(about, Mapping) else None
        if topic is None or may_topic(reach, topic):
            kept[name] = about
        else:
            reach.note(f"listening to the MQTT topic {str(topic)[:120]}", topic=str(topic)[:200])
    said["topics"] = kept


# --- the assistant -----------------------------------------------------------------------------


def asks_assistant(reach: Any, what: str) -> bool:
    if "assistant" in reach.permissions or reach.sight.unlimited:
        reach.sight.used("assistant")
        return True
    raise reach.refuse(what, permission="assistant")


def _assistant(what: str, *, answering: bool = False) -> Any:
    """``answering``: also for one that the user has asked something, as long as it answers."""

    def rule(reach: Any, _said: Any) -> None:
        if not (answering and reach.answering):
            asks_assistant(reach, what)

    return rule


def may_offer_tools(reach: Any) -> bool:
    """Whoever offers a tool is told what was asked, and the assistant goes by its answer. Without
    that, there are no tools of it, and the rest of the extension does not suffer."""
    try:
        return asks_assistant(reach, "offering tools to assistants")
    except PermissionError:
        return False


def _offers_tools(reach: Any, _said: Any) -> tuple[Any, int] | None:
    return None if may_offer_tools(reach) else (_nothing, CALLS)


def _nothing() -> None:
    """Takes back what was not done."""


def _asks_for_intent(reach: Any, said: Any) -> None:
    there = (reach.hass.data.get("intent") or {}).get(said["intent_type"])
    if getattr(getattr(there, "_psm_extension", None), "domain", None) != reach.domain:
        asks_assistant(reach, "a voice command")


def _not_ours(reach: Any, ident: Any, *, all_: bool = False) -> None:
    """What we tell the user is about extensions, and none of them is to take it away or to put
    something in its place."""
    if all_ or str(ident).startswith("psm_"):
        raise reach.refuse("taking away a notice that is not its own")


def _tells(reach: Any, said: Any) -> tuple[Any, int] | None:
    _not_ours(reach, said.get("notification_id"))
    return None if _notifies(reach, "a notification", quiet=True) else (None, 0)


def _scans_tag(reach: Any, said: Any) -> None:
    if not may_start(reach, what := f"tag:{said['tag_id']}"):
        raise reach.refuse("starting automations with a tag", start=what)


def _sends_command(reach: Any, said: Any) -> None:
    """For one device that sends them on, as somebody does with a remote control."""
    for one in names_in([v for _, v in said.every() if not is_remote(v)]):
        if not reach.sight.controls(one) and not reach.sight.is_hidden(one):
            raise _refused(reach, "sending a command", one)


# --- orders that Home Assistant carries out later ----------------------------------------------


def _waits_for(reach: Any, said: Any) -> None:
    """Triggers, as an automation has them. Those of the user's house come with what they see."""
    look = [said.get(n) for n in ("trigger_config", "config")]
    for _ in range(200):
        if not look:
            return
        one = look.pop()
        if isinstance(one, (list, tuple)):
            look += one
        elif isinstance(one, Mapping):
            kind = one.get("trigger") or one.get("platform")
            if kind == "mqtt" and not may_topic(reach, one.get("topic")):
                raise reach.refuse("listening to MQTT", topic=str(one.get("topic"))[:200])
            if kind == "event":
                kinds = one.get("event_type")
                for event in kinds if isinstance(kinds, (list, tuple)) else [kinds]:
                    _wants_to_hear(reach, {"event_type": getattr(event, "template", event)})
            if kind in ("conversation", "webhook"):
                asks_assistant(reach, f"a trigger for {kind}")
            look += [one[k] for k in ("triggers",) if k in one]


FUNCTIONS: Final = {
    ("persistent_notification", "async_create"): _tells,
    ("persistent_notification", "async_dismiss"): _tells,
    ("persistent_notification", "create"): _tells,
    ("persistent_notification", "dismiss"): _tells,
    ("mqtt", "async_publish"): _publishes, ("mqtt", "publish"): _publishes,
    ("mqtt", "async_subscribe"): _subscribes, ("mqtt", "subscribe"): _subscribes,
    ("mqtt", "async_on_subscribe_done"): _subscribes,
    ("mqtt", "async_prepare_subscribe_topics"): _subscribes_to_some,
    ("conversation", "async_converse"): _assistant("asking the assistant"),
    ("assist_pipeline", "async_pipeline_from_audio_stream"): _assistant("a voice pipeline"),
    ("llm", "async_register_api"): _offers_tools,
    ("llm", "async_get_api"): _assistant("the tools of the assistant", answering=True),
    ("llm", "async_get_apis"): _assistant("the tools of the assistant", answering=True),
    ("llm", "async_get_authorized_api_instance"):
        _assistant("the tools of the assistant", answering=True),
    ("intent", "async_handle"): _asks_for_intent,
    ("tts", "async_get_media_source_audio"): _assistant("having something spoken"),
    ("tts", "async_create_stream"): _assistant("having something spoken"),
    ("tag", "async_scan_tag"): _scans_tag,
    ("infrared", "async_send_command"): _sends_command,
    ("radio_frequency", "async_send_command"): _sends_command,
    ("trigger", "async_initialize_triggers"): _waits_for,
    ("homeassistant", "async_attach_trigger"): _waits_for,
}  # fmt: skip
METHODS: Final = {
    ("bus", "async_listen"): _listens, ("bus", "async_listen_once"): _wants_to_hear,
    ("bus", "listen"): _wants_to_hear, ("bus", "listen_once"): _wants_to_hear,
    ("ConversationEntity", "async_process"): _assistant("asking the assistant"),
    ("AbstractConversationAgent", "async_process"): _assistant("asking the assistant"),
    ("APIInstance", "async_call_tool"): _assistant("the tools of the assistant", answering=True),
    ("SpeechToTextEntity", "internal_async_process_audio_stream"):
        _assistant("having somebody understood"),
}  # fmt: skip
#: While one of these runs, somebody has asked it something.
ANSWERS: Final = frozenset(
    {"_async_generate_data", "_async_generate_image", "_async_handle_chat_log",
     "_async_handle_message", "async_process"}
)  # fmt: skip
