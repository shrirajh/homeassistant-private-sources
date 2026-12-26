"""Of what is on the list, some is fine for some things only: to set up its own platform and not
somebody else's, to call an action and not one that runs commands. Those have a rule here.

A rule gets what is said by its name, whichever way it was passed, and may put something else in its
place. If Home Assistant no longer calls it by that name, then the rule does not know what it is
looking at, and that is refused.

What is said comes from the extension, and may be an object of its own that answers something else
the second time, or that claims to be of another class. So a rule decides by things that cannot
change, looks at every argument that matters, and what Home Assistant gets is what was looked at."""

from __future__ import annotations

import datetime as dt
import enum
import functools
import inspect
import os
import re
import types
import uuid
from collections.abc import Callable, Collection, Mapping
from decimal import Decimal
from pathlib import Path
from typing import Any, Final
from urllib.parse import urlsplit

from homeassistant.config_entries import ConfigEntry

from . import doings, media, owned
from .handed import texts_in, with_copies
from .link import is_remote
from .sight import whose_device

_MISSING: Final = object()


class Said:
    """The arguments of a call, by their names."""

    def __init__(self, function: Any, args: list, more: dict[str, Any], *, bound: bool) -> None:
        self.args, self.more, self._where = args, more, {}
        names = _parameters(function)
        for at, name in enumerate(names[1:] if bound else names):
            self._where[name] = at
        self._names = set(names)

    def __contains__(self, name: str) -> bool:
        return self.get(name, _MISSING) is not _MISSING

    def get(self, name: str, default: Any = None) -> Any:
        if name in self.more:
            return self.more[name]
        at = self._where.get(name)
        return self.args[at] if at is not None and at < len(self.args) else default

    def __getitem__(self, name: str) -> Any:
        if name not in self._names:
            raise LookupError(name)
        return self.get(name)

    def __setitem__(self, name: str, value: Any) -> None:
        at = self._where.get(name)
        if name not in self.more and at is not None and at < len(self.args):
            self.args[at] = value
        else:
            self.more[name] = value

    def every(self) -> list[tuple[str, Any]]:
        names = {at: name for name, at in self._where.items()}
        return [*((names.get(at, ""), one) for at, one in enumerate(self.args)),
                *self.more.items()]  # fmt: skip


@functools.lru_cache(512)
def _parameters(function: Any) -> tuple[str, ...]:
    code = inspect.unwrap(
        function
    ).__code__  # its signature may have names in it that are not there
    return code.co_varnames[: code.co_argcount + code.co_kwonlyargcount]


def _word(reach: Any, value: Any) -> str:
    """A text that is one, and is still the same when it is looked at again."""
    if not issubclass(type(value), str):
        raise reach.refuse(f"a {type(value).__name__} for a name")
    return str.__str__(value) if type(value) is str else str(value.value if hasattr(
        value, "value") else str.__str__(value))  # fmt: skip


def _handler(reach: Any, value: Any) -> str:
    """Whose dialog. For a part of an entry it is said along with what kind of part."""
    return _word(reach, value[0] if issubclass(type(value), tuple) and value else value)


# --- setting something up ----------------------------------------------------------------------


def _set_up(reach: Any, said: Said) -> None:
    """Another integration, with a configuration that it makes up: that could run any command."""
    from .objects import BUILDING_BLOCKS

    domain = _word(reach, said["domain"])
    if domain == reach.domain:
        return
    if domain not in BUILDING_BLOCKS and not reach.allowed(domain):
        raise reach.refuse(f"setting up {domain}", integration=domain)
    said["config"] = {}


def _load_platform(reach: Any, said: Said) -> None:
    from .objects import BUILDING_BLOCKS

    component, platform = _word(reach, said["component"]), _word(reach, said["platform"])
    for one in (component, platform):
        if one not in (reach.domain, *(BUILDING_BLOCKS if one is component else ())) and (
            not reach.allowed(one)
        ):  # fmt: skip
            raise reach.refuse(f"setting up {one} ({component})", integration=one)
    said["hass_config"] = getattr(said["hass_config"], "whole", said["hass_config"])


def _for_itself(argument: str, doing: str) -> Callable[[Any, Said], None]:
    """Something that is said to be for one integration, and has to be for this one."""

    def rule(reach: Any, said: Said) -> None:
        whose = _handler(reach, said[argument])
        if not reach.allowed(whose):
            raise reach.refuse(f"{doing} {whose}", integration=whose)

    return rule


def _on_its_entry(reach: Any, said: Said) -> None:
    """Of the entries, only its own are for it to do something to. All that are named, for only
    Home Assistant knows which of them it is that something is done to."""
    entries = reach.hass.config_entries if reach.hass is not None else None
    found = []
    for name, one in said.every():
        if isinstance(one, ConfigEntry) and not is_remote(one):
            found.append(one)
        elif name == "entry_id" and entries is not None:
            entry = entries.async_get_entry(_word(reach, one))
            if entry is None:
                return  # there is none, and Home Assistant will say so
            found.append(entry)
    for entry in found:
        if not reach.allowed(entry.domain):
            raise reach.refuse(f"changing the settings of {entry.domain}",
                               integration=entry.domain)  # fmt: skip
    if not found:
        raise reach.refuse("changing settings that are not its own")


def _of_entry_handler(reach: Any, said: Said) -> None:
    """A dialog for the options of an entry, which goes by the identifier of that."""
    entry = reach.hass.config_entries.async_get_entry(_handler(reach, said["handler"]))
    if entry is not None and not reach.allowed(entry.domain):
        raise reach.refuse(f"changing the settings of {entry.domain}", integration=entry.domain)


def _of_flow(reach: Any, said: Said, owner: Any) -> None:
    """A dialog that is going on already: only if it is one of its own."""
    flow = _word(reach, said["flow_id"])
    try:
        handler = owner.async_get(flow)["handler"]
    except Exception:
        return  # there is none, and Home Assistant will say so
    handler = handler[0] if isinstance(handler, tuple) else handler
    entry = reach.hass.config_entries.async_get_entry(handler)
    whose = entry.domain if entry is not None else handler
    if not reach.allowed(whose):
        raise reach.refuse(f"answering for the user in the dialogs of {whose}", integration=whose)


def _begun_with(reach: Any, said: Said, owner: Any) -> None:
    """Looks for a dialog by what it began with. Where somebody has to sign in again that is all of
    the settings, with the password, so it is asked about its own only."""
    wanted, its = said["matcher"], []
    for flow in owner._progress.values():
        whose = flow.handler[0] if isinstance(flow.handler, tuple) else flow.handler
        entry = reach.hass.config_entries.async_get_entry(whose)
        if reach.allowed(entry.domain if entry is not None else whose):
            its.append(flow.init_data)
    said["matcher"] = lambda data: any(data is one for one in its) and bool(wanted(data))


def _describes(reach: Any, said: Said) -> None:
    """How something is put in the activity log. For what it does itself, or may hear of: it is
    called with the event, and whatever it answers is what people read."""
    event = _word(reach, said["event_name"])
    if not (doings.is_its_event(reach, event) or event in reach.hears or reach.sight.unlimited):
        raise reach.refuse(f"describing the event {event}", hear=event)
    said["domain"] = reach.domain


# --- actions -----------------------------------------------------------------------------------


def behind_action(service: Any) -> Any:
    """The function that an action comes to."""
    found = getattr(getattr(service, "job", None), "target", None)
    for _ in range(20):
        if isinstance(found, functools.partial):
            found = found.func
        elif isinstance(found, types.MethodType):
            found = found.__func__
        elif (inner := getattr(found, "__wrapped__", None)) is not None:
            found = inner
        else:
            break
    return found


def _no_such_action(domain: str, name: str) -> Exception:
    """In the way that Home Assistant says it, for there are extensions that go by that."""
    from homeassistant import exceptions

    if (known := getattr(exceptions, "ServiceNotFound", None)) is not None:
        return known(domain, name)
    return exceptions.HomeAssistantError(f"Action {domain}.{name} not found")


def _is_built_in(domain: str) -> bool:
    import homeassistant.components

    if not re.fullmatch(r"\w+", domain):
        return False
    return any(os.path.isdir(f"{p}/{domain}") for p in homeassistant.components.__path__)


def _call_action(reach: Any, said: Said) -> tuple[Any, int] | None:
    """One of Home Assistant's own if it is on the list. Any that somebody else has added: the
    user's scripts, and what other extensions are there for. And of the entities that it is aimed
    at, those that this one may do something with."""
    from .objects import _BY_PERMISSION, integration_in

    domain = _word(reach, said["domain"]).lower()
    name = _word(reach, said["service"]).lower()
    said["domain"], said["service"] = domain, name
    whole = f"{domain}.{name}"
    if whole in reach.actions:
        return _with_its_files(reach, said, _given(reach, whole, said))
    for permission in ("supervisor", "commands"):
        if domain in _BY_PERMISSION[permission]:  # whoever is behind it
            if permission in reach.permissions:
                return None
            raise reach.refuse(f"the action {whole}", permission=permission)
    services = reach.hass.services
    if (found := services.async_services_for_domain(domain).get(name)) is None:
        # Now, and not when Home Assistant gets to it. By then there may be one.
        raise _no_such_action(domain, name)
    behind = behind_action(found)
    if domain == reach.domain or is_its_own(reach, behind):
        return None
    module = getattr(behind, "__module__", None) or ""
    built_in = integration_in(module) if module.startswith("homeassistant.") else None
    is_ours = built_in is not None or not module or _is_built_in(domain)
    given = _given(reach, whole, said)
    its_files = reach.its_files.find(given) if reach.its_files is not None else ()
    for path in paths_in(given, its_files):
        if not reach.may_read(path):
            raise reach.refuse(f"the action {whole} with the file {path}", action=whole)
    if is_ours and not (module and built_in is None and not module.startswith("homeassistant.")):
        _is_listed(reach, whole, module, behind, given)
    entities = module == "homeassistant.helpers.service" or domain in _TURNS
    if not reach.do(whole, given, entities=entities):
        return ({} if said.get("return_response") else None), 0
    return _with_its_files(reach, said, given)


def _given(reach: Any, whole: str, said: Said) -> dict[str, Any]:
    """What an action is to do and to whom, which Home Assistant puts into one."""
    given: dict[str, Any] = {}
    for part in ("service_data", "target"):
        if said.get(part) is not None:
            plain = _as_it_is(reach, whole, said[part])
            if not isinstance(plain, dict):
                raise reach.refuse(f"a {type(plain).__name__} for what an action is to do")
            given |= plain
    return given


def _with_its_files(reach: Any, said: Said, given: dict[str, Any]) -> tuple[Any, int] | None:
    """What it gives is given, with a copy in place of each file of its own."""
    said["service_data"], said["target"] = given, None
    if reach.its_files is None or not (files := reach.its_files.find(given)):
        return None

    async def call() -> Any:
        try:
            copies = await reach.hass.async_add_executor_job(reach.its_files.copy, files)
        except (OSError, ValueError) as err:
            raise reach.refuse(f"the action {said['domain']}.{said['service']} with a file "
                               f"that is none ({err})") from err  # fmt: skip
        said["service_data"] = with_copies(given, copies)
        return await reach.hass.services.async_call(*said.args, **said.more)

    return call(), 0


#: These go through what they are aimed at by themselves.
_TURNS: Final = ("automation", "homeassistant", "scene", "script")


def _is_listed(reach: Any, whole: str, module: str, behind: Any, given: dict[str, Any]) -> None:
    domain, name = whole.split(".", 1)
    listed = reach.reviewed.actions.get(domain, {}).get(name)
    if listed is None and f"{module}:{_outermost(behind)}" in reach.reviewed.behind_actions:
        listed = frozenset()
    if listed is None:
        raise reach.refuse(f"the action {whole}", action=whole)
    if used := sorted(listed & _keys_in(given)):
        raise reach.refuse(f"the action {whole} with {', '.join(used)}", action=whole)


#: What an action can be given besides dicts and lists. None of these ever changes.
_SIMPLE: Final = (str, bytes, int, float, type(None), dt.date, dt.time, dt.timedelta, dt.tzinfo,
                  enum.Enum, uuid.UUID, Decimal, Path)  # fmt: skip


def _as_it_is(reach: Any, whole: str, value: Any, depth: int = 0) -> Any:
    """A copy of what an action is given, with nothing in it that could be something else by the
    time Home Assistant gets to it."""
    kind = type(value)
    if not is_remote(value) and depth < 20:
        if issubclass(kind, _SIMPLE):
            return value
        if issubclass(kind, Mapping):
            return {_as_it_is(reach, whole, k, depth + 1): _as_it_is(reach, whole, v, depth + 1)
                    for k, v in value.items()}  # fmt: skip
        for plain in (list, tuple, set, frozenset):
            if issubclass(kind, plain):
                return plain(_as_it_is(reach, whole, v, depth + 1) for v in value)
    raise reach.refuse(f"the action {whole} with an object of its own in what it is given",
                       action=whole)  # fmt: skip


def _keys_in(value: Any) -> set[str]:
    if isinstance(value, dict):
        return set(map(str, value)).union(*map(_keys_in, value.values()))
    return set().union(*map(_keys_in, value)) if isinstance(value, (list, tuple)) else set()


def _outermost(function: Any) -> str:
    """The name of the function that this one is in, or its own."""
    return getattr(function, "__qualname__", "").partition(".<locals>")[0]


def paths_in(value: Any, but: Collection[str] = ()) -> list[str]:
    """Files that there are, among all the texts in what an action is given. It would be Home
    Assistant that opens them."""
    return [os.path.realpath(t) for t in texts_in(value) if t not in but and os.path.isfile(t)]


def _own_action(argument: str, name: str) -> Callable[[Any, Said], None]:
    """To offer one, or to take one away: not in the place of somebody else's."""

    def rule(reach: Any, said: Said) -> None:
        from .objects import BUILDING_BLOCKS

        domain, action = _word(reach, said[argument]).lower(), _word(reach, said[name]).lower()
        if reach.allowed(domain):
            return
        found = reach.hass.services.async_services_for_domain(domain).get(action)
        if found is None and domain in BUILDING_BLOCKS:
            return
        if found is not None and is_its_own(reach, behind_action(found)):
            return
        raise reach.refuse(f"replacing the action {domain}.{action}", integration=domain)

    return rule


def is_its_own(reach: Any, function: Any) -> bool:
    return getattr(getattr(function, "_psm_link", None), "whose", None) == reach.domain


# --- states ------------------------------------------------------------------------------------


def _own_state(reach: Any, said: Said) -> tuple[Any, int] | None:
    """What there is to be seen of an entity, whoever it belongs to: that somebody is at home, or
    that a door is locked."""
    said["entity_id"] = name = _word(reach, said["entity_id"]).lower()
    sight = reach.sight
    if name.partition(".")[0] == reach.domain or (about := sight.about(name)) is None:
        sight.made.add(name)
        sight.forget(name)
        return None
    if about.whose is None and sight.controls(name):
        return None
    if about.whose is not None and reach.allowed(about.whose):
        return None
    by = {"integration": about.whose} if about.whose else {"control": name}
    if not sight.sees(name):
        reach.note(f"changing the state of {name}", **by)
        return None, 0
    raise reach.refuse(f"changing the state of {name}, which belongs to {about.whose}", **by)


def _how_many(reach: Any, said: Said) -> tuple[Any, int] | None:
    """Of those that there are for it."""
    if not reach.filters:
        return None
    found = reach.hass.states.async_entity_ids(said.get("domain_filter"))
    return sum(map(reach.sight.sees, found)), 0


#: Of the events that Home Assistant itself speaks of, those that others are meant to say as well.
_FOR_ANYBODY: Final = frozenset({"logbook_entry", "lovelace_updated", "panels_updated",
                                 "shopping_list_updated", "themes_updated"})  # fmt: skip


def _own_event(reach: Any, said: Said) -> None:
    """All others take these for Home Assistant's word: that it stops, or that a door is open."""
    from homeassistant import const

    place = "homeassistant.core:EventBus.async_fire"
    said["event_type"] = event = _word(reach, said["event_type"])
    its = {str(v) for k, v in vars(const).items() if k.startswith("EVENT_")} - _FOR_ANYBODY
    if (event in its or event.endswith("_registry_updated")) and place not in reach.calls:
        raise reach.refuse(f"saying {event} in the place of Home Assistant", call=place)
    doings.fires(reach, event)


# --- addresses ---------------------------------------------------------------------------------

#: What anybody who is signed in may look at, and nothing of what they may do.
_TO_LOOK_AT: Final = ("/api/camera_proxy/", "/api/camera_proxy_stream/", "/api/hls/",
                      "/api/image/", "/api/image_proxy/", "/api/media_player_proxy/",
                      "/api/tts_proxy/", "/local/", "/media/")  # fmt: skip


def _sign(reach: Any, said: Said) -> None:
    """An address that is open to whoever has it, with the rights of the one who asked for it."""
    path = os.path.normpath(urlsplit(_word(reach, said["path"])).path)
    if path.startswith(_TO_LOOK_AT) or _is_its_path(reach, path):
        whose = next((p for p in path.split("/") if "." in p and not reach.sight.sees(p)), None)
        if whose is None:
            return
        raise reach.refuse(f"seeing {whose}", see=whose)
    raise reach.refuse(f"opening {path[:120]} to whoever has the address", permission="accounts")


def _is_its_path(reach: Any, path: str) -> bool:
    for url in reach.its_paths():
        fixed, variable, _ = url.partition("{")
        if path == url or (variable and reach.domain in fixed and path.startswith(fixed)):
            return True
    return False


def _own_command(reach: Any, said: Said) -> None:
    """A command for the pages of Home Assistant: not in the place of one that there is."""
    command = said["command_or_handler"]
    if said.get("handler") is None:  # and then it is the handler, and that says what it is for
        said["handler"], said["schema"] = command, getattr(command, "_ws_schema", None)
        command = getattr(command, "_ws_command", None)
    said["command_or_handler"] = command = _word(reach, command)
    there = (reach.hass.data.get("websocket_api") or {}).get(command)
    if there is not None and not is_its_own(reach, behind_function(there[0])):
        raise reach.refuse(f"replacing the command {command}")


def behind_function(function: Any) -> Any:
    while (inner := getattr(function, "__wrapped__", None)) is not None:
        function = inner
    return function


def _own_intent(reach: Any, said: Said) -> None:
    """What is done when somebody says something: not in the place of what is done already."""
    place = "homeassistant.helpers.intent:async_register"
    if "handler" in said:
        if is_remote(handler := said["handler"]):  # and not one that Home Assistant has for it
            raise reach.refuse(f"a {type(handler).__name__} for what is done when asked")
        about = _word(reach, handler.intent_type)
    else:
        about = _word(reach, said["intent_type"])
    there = (reach.hass.data.get("intent") or {}).get(about)
    if there is None or place in reach.calls:
        return
    if getattr(getattr(there, "_psm_extension", None), "domain", None) != reach.domain:
        raise reach.refuse(f"replacing what is done for {about}", call=place)


def _own_webhook(reach: Any, said: Said) -> None:
    found = (reach.hass.data.get("webhook") or {}).get(_word(reach, said["webhook_id"]))
    if found is not None and not reach.allowed(str(found.get("domain"))):
        raise reach.refuse(f"taking away a webhook of {found.get('domain')}")


#: As a camera has them. ``ffmpeg:`` and the like come with orders for that program.
_STREAMS: Final = ("rtsp", "rtsps", "rtmp", "rtmps", "http", "https")


def may_stream(reach: Any, source: Any) -> bool:
    """Whether Home Assistant may be given this as the address of a stream. It opens it with its own
    rights, and hands it to programs that take much more than an address."""
    if not issubclass(type(source), str) or not source.isprintable() or {"#", " "} & {*source}:
        return False
    try:
        parts = urlsplit(source)
        host = parts.hostname
    except ValueError:
        return False
    from . import network

    return parts.scheme.lower() in _STREAMS and bool(host) and network.may_reach(
        reach.network, host
    )  # fmt: skip


def _stream(argument: str, options: str | None = None) -> Callable[[Any, Said], None]:
    def rule(reach: Any, said: Said) -> None:
        if not may_stream(reach, source := said[argument]):
            shown = re.sub(r"//[^/@]*@", "//", str(source))[:120]
            raise reach.refuse(f"having Home Assistant open {shown}")
        if options is not None:
            said[options] = None

    return rule


def _whose_camera(reach: Any, said: Said) -> None:
    """The address of a camera mostly has a user and a password in it."""
    from homeassistant.helpers import entity_registry

    entity = _word(reach, said["entity_id"])
    found = entity_registry.async_get(reach.hass).async_get(entity)
    component = reach.hass.data.get("camera")
    camera = component.get_entity(entity) if component is not None else None
    platform = getattr(camera, "platform", None)
    whose = found.platform if found is not None else getattr(platform, "platform_name", None)
    if camera is not None and (whose is None or not reach.allowed(whose)):
        raise reach.refuse(f"the address of {entity}, with its password",
                           integration=whose or "camera")  # fmt: skip


def _to_everybody(reach: Any, said: Said) -> None:
    """Questions that devices in the house answer go to all of them, and not to one address."""
    if said.get("addr") is not None and (
        _word(reach, said["addr"]) not in ("224.0.0.251", "ff02::fb")
    ):  # fmt: skip
        raise reach.refuse(f"having Home Assistant send something to {said['addr']}")


# --- the registries ----------------------------------------------------------------------------


def _of_entity(reach: Any, said: Said) -> None:
    """To rename one, to hide it or to take it away is to do something with it."""
    entity = _word(reach, said["entity_id"])
    if not reach.sight.controls(entity) and reach.sight.sees(entity):
        raise reach.refuse(f"changing {entity}", control=entity)


def _of_device(reach: Any, said: Said) -> None:
    from homeassistant.helpers import device_registry

    ident = _word(reach, said["device_id"])
    device = device_registry.async_get(reach.hass).async_get(ident)
    if device is None:
        return
    whose = whose_device(reach.hass, device)
    if _may_all(reach) or all(map(reach.allowed, whose)):
        return
    # Where a device is and how it is labelled goes for the entities of all that are on it.
    of_all = [n for n in ("area_id", "disabled_by", "labels", "name_by_user") if n in said]
    if of_all or not any(map(reach.allowed, whose)):
        raise reach.refuse(f"changing the device {device.name or ident}", control="*")


def _may_all(reach: Any) -> bool:
    return reach.sight.unlimited or reach.sight.control.ha == "all"


def _of_house(reach: Any, _said: Said) -> None:
    """An area, a floor, a label: who is in there may decide what others may see."""
    if not _may_all(reach):
        raise reach.refuse("changing areas, floors and labels", control="*")


# --- what a browser is given -------------------------------------------------------------------


def is_link(address: Any) -> bool:
    """Whether this leads somewhere, and is not a script that runs where it is clicked."""
    if address is None:
        return True
    start = str(address).strip().lower()
    return bool(re.match(r"(https?://|homeassistant://|/(?!/)|media-source://)", start))


def _linked(argument: str) -> Callable[[Any, Said], None]:
    def rule(reach: Any, said: Said) -> None:
        if not is_link(said.get(argument)):
            reach.note(f"a link that is a script: {str(said[argument])[:80]}", permission="pages")
            said[argument] = None

    return rule


def _redirects(reach: Any, said: Said) -> None:
    from .addresses import is_taken

    url = _word(reach, said["url"])
    if "pages" not in reach.permissions:
        raise reach.refuse(f"leading {url[:120]} somewhere else", permission="pages")
    if is_taken(reach.hass, url, reach.domain, reach.its_paths()):
        raise reach.refuse(f"answering at {url[:120]}, where somebody else does")


def _own_platform(reach: Any, _said: Said, owner: Any) -> None:
    if not reach.allowed(owner.platform_name):
        raise reach.refuse(f"adding to the entities of {owner.platform_name}",
                           integration=owner.platform_name)  # fmt: skip


def _own_issue(reach: Any, said: Said) -> None:
    """What the user is to see to. In the name of Home Assistant: what is out of date in it."""
    if _word(reach, said["domain"]) != "homeassistant":
        _for_itself("domain", "raising an issue of")(reach, said)
    _linked("learn_more_url")(reach, said)


#: By the integration or the helper, and the name.
_FUNCTIONS: Final[dict[tuple[str, str], Callable]] = {
    ("setup", "async_setup_component"): _set_up,
    ("discovery", "async_load_platform"): _load_platform,
    ("discovery", "load_platform"): _load_platform,
    ("discovery_flow", "async_create_flow"): _for_itself("domain", "starting a dialog of"),
    ("notify", "async_reload"): _for_itself("integration_name", "loading again what belongs to"),
    ("notify", "async_reset_platform"): _for_itself("integration_name", "taking away actions of"),
    ("conversation", "async_set_agent"): _on_its_entry,
    ("conversation", "async_unset_agent"): _on_its_entry,
    ("http", "async_sign_path"): _sign,
    ("websocket_api", "async_register_command"): _own_command,
    ("webhook", "async_unregister"): _own_webhook,
    ("intent", "async_register"): _own_intent,
    ("intent", "async_remove"): _own_intent,
    ("stream", "create_stream"): _stream("stream_source"),
    ("stream", "async_check_stream_client_error"): _stream("source", "pyav_options"),
    ("camera", "async_get_stream_source"): _whose_camera,
    ("service", "async_register_admin_service"): _own_action("domain", "service"),
    ("service", "async_register_platform_entity_service"):
        _own_action("service_domain", "service_name"),
    ("service", "async_register_batched_platform_entity_service"):
        _own_action("service_domain", "service_name"),
    ("service", "async_set_service_schema"): _own_action("domain", "service"),
    ("issue_registry", "async_create_issue"): _own_issue,
    ("issue_registry", "create_issue"): _own_issue,
    ("logbook", "_async_describe_event"): _describes,
    ("entity_registry", "async_preserve_compat_name_as_alias"): _of_entity,
    **doings.FUNCTIONS,
    **media.FUNCTIONS,
    **owned.FUNCTIONS,
}  # fmt: skip
#: By the class. Those in small letters are what Home Assistant has for them now, whatever that is
#: called.
_METHODS: Final[dict[tuple[str, str], Callable]] = {
    ("services", "async_call"): _call_action,
    ("services", "call"): _call_action,
    ("services", "async_register"): _own_action("domain", "service"),
    ("services", "register"): _own_action("domain", "service"),
    ("services", "async_remove"): _own_action("domain", "service"),
    ("services", "remove"): _own_action("domain", "service"),
    **{("bus", name): _own_event for name in ("async_fire", "async_fire_internal", "fire")},
    ("states", "async_entity_ids_count"): _how_many,
    **{("states", name): _own_state for name in
       ("set", "async_set", "async_set_internal", "remove", "async_remove", "async_reserve")},
    ("ConfigEntriesFlowManager", "async_init"): _for_itself("handler", "starting a dialog of"),
    ("OptionsFlowManager", "async_init"): _of_entry_handler,
    ("ConfigSubentryFlowManager", "async_init"): _of_entry_handler,
    ("FlowManager", "async_configure"): _of_flow,
    ("FlowManager", "async_abort"): _of_flow,
    ("FlowManager", "async_progress_by_init_data_type"): _begun_with,
    ("Stream", "update_source"): _stream("new_source"),
    ("Zeroconf", "async_send"): _to_everybody,
    ("EntityPlatform", "async_register_entity_service"): _own_platform,
    ("EntityPlatform", "add_entities"): _own_platform,
    ("EntityPlatform", "async_add_entities"): _own_platform,
    ("HomeAssistantHTTP", "register_redirect"): _redirects,
    ("EntityRegistry", "async_update_entity"): _of_entity,
    ("EntityRegistry", "async_update_entity_options"): _of_entity,
    ("EntityRegistry", "async_update_entity_platform"): _of_entity,
    ("EntityRegistry", "async_remove"): _of_entity,
    ("DeviceRegistry", "async_update_device"): _of_device,
    ("DeviceRegistry", "async_update_child_device"): _of_device,
    ("DeviceRegistry", "async_remove_device"): _of_device,
    ("IssueRegistry", "async_get_or_create"): _own_issue,
    **{(kind, name): _of_house for kind in ("AreaRegistry", "FloorRegistry", "LabelRegistry")
       for name in ("async_delete", "async_update", "async_reorder")},
    **doings.METHODS,
    **owned.METHODS,
}  # fmt: skip
#: Of the entries, what only looks. All else is done to one of them.
_LOOKS_ENTRIES_UP: Final = frozenset(
    {"async_domains", "async_entries", "async_entry_for_domain_unique_id", "async_entry_ids",
     "async_get_entry", "async_get_known_entry", "async_has_entries", "async_loaded_entries",
     "async_wait_component"}
)  # fmt: skip
#: These know the one that they are asked of, besides what is said.
_WITH_OWNER: Final = (_begun_with, _of_flow, _own_platform, *owned.WITH_OWNER)


def _find(reach: Any, owner: Any, name: Any) -> Callable | None:
    if owner is None:
        parts = (getattr(name, "__module__", None) or "").split(".")
        if parts[0] != "homeassistant" or len(parts) < 2:
            return None
        where = parts[2] if parts[1] in ("components", "helpers") and len(parts) > 2 else parts[1]
        return _FUNCTIONS.get((where, getattr(name, "__name__", "")))
    for kind in ("services", "bus", "states", "entries"):
        if reach.is_a(kind, owner):
            if kind == "entries":
                return None if name in _LOOKS_ENTRIES_UP else _on_its_entry
            return _METHODS.get((kind, name))
    return next((r for c in type(owner).__mro__ if (r := _METHODS.get((c.__name__, name)))), None)


def has_one(reach: Any, owner: Any, name: str, method: Any) -> bool:
    rule = _find(reach, owner, name if owner is not None else method)
    return rule is not None and not reach._everything


#: Arguments that say which entity or device something is about.
_ABOUT: Final = frozenset(
    {"conditions", "conditions_config", "config", "device_id", "device_ids", "entity",
     "entity_id", "entity_id_or_uuid", "entity_ids", "entity_ids_or_uuids", "entities",
     "statistic_id", "statistic_ids", "target", "trigger_config"}
)  # fmt: skip


def ask_for_others(reach: Any, owner: Any, name: Any, args: list, more: dict[str, Any]) -> None:
    """Whom it does not see it cannot ask about. Home Assistant is asked for one that there is not,
    and does what it does then."""
    function = name if owner is None else getattr(type(owner), name, None)
    if (owner is not None and name in _SAYS) or not hasattr(
        inspect.unwrap(function) if callable(function) else None, "__code__"
    ):  # fmt: skip
        return
    said = Said(function, args, more, bound=owner is not None)
    for argument in _ABOUT.intersection(_parameters(function)):
        if (value := said.get(argument)) is not None and not is_remote(value):
            said[argument] = reach.sight.unknown(value)


#: Of these the first argument is one of its own, or has been looked at already.
_SAYS: Final = frozenset(
    {"async_call", "async_reserve", "async_set", "async_set_internal", "call", "set"}
)  # fmt: skip


def apply(
    reach: Any, owner: Any, name: Any, args: list, more: dict[str, Any]
) -> tuple[Any, int] | None:
    """Raises if this is not for it to call like that. ``name`` is the function itself if there is
    no owner. If it answers with something, then that is the answer."""
    rule = _find(reach, owner, name)
    if rule is None or (reach._everything and rule is not _load_platform):
        return None
    function = name if owner is None else getattr(type(owner), name)
    said = Said(function, args, more, bound=owner is not None)
    try:
        return rule(reach, said, owner) if rule in _WITH_OWNER else rule(reach, said)
    except (LookupError, TypeError, AttributeError) as err:
        called = getattr(function, "__qualname__", name)
        raise reach.refuse(f"{called}, which is not what it was ({err})") from err
