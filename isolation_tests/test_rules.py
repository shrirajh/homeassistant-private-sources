"""What an integration says about the input that it takes is of use to Home Assistant: each kind of
rule arrives as what it was, with all that it was made with."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

pytest.importorskip("homeassistant")

import voluptuous as vol
from homeassistant.setup import async_setup_component
from isolation import shared
from test_manager import AddOn, add_entry, hass, helper  # noqa: F401

RULES = """
import voluptuous as vol

def alike(value, rules):
    if not isinstance(value, dict):
        return rules
    return [rule for rule in rules if rule["kind"] == value.get("kind")]

def even(value):
    if value % 2:
        raise vol.Invalid("it is odd")
    return value

KINDS = ({"kind": "cup", "size": int}, {"kind": "tea", "size": str})
RULES = {
    "all": vol.All(int, vol.Range(1, 9)),
    "all_or_this": vol.All(int, vol.Range(1, 9), msg="one to nine"),
    "all_by_its_own": vol.All(vol.Coerce(int), even),
    "any": vol.Any(int, "x"),
    "any_with_everything": vol.Any({"a": int}, {"b": int}, required=True),
    "exactly": vol.ExactSequence([int, str]),
    "exactly_or_this": vol.ExactSequence([int, str], msg="a number and a word"),
    "in_any_order": vol.Unordered([int, str]),
    "in_any_order_or_this": vol.Unordered([int, str], msg="a number and a word"),
    "two_of_them": vol.SomeOf([vol.Range(1, 5), vol.Any(int, float), 6.5], min_valid=2),
    "one_at_most": vol.SomeOf([vol.Range(1, 5), int], max_valid=1, msg="too much of it"),
    "either": vol.Union(*KINDS),
    "the_one_that_is_meant": vol.Union(*KINDS, discriminant=alike),
    "together": {vol.Inclusive("a", "ab"): int, vol.Inclusive("b", "ab"): int},
    "together_or_this": {vol.Inclusive("a", "ab", msg="both"): int,
                         vol.Inclusive("b", "ab", msg="both"): int},
    "one_or_the_other": {vol.Exclusive("a", "ab"): int, vol.Exclusive("b", "ab"): int},
    "one_or_this": {vol.Exclusive("a", "ab", msg="not both"): int,
                    vol.Exclusive("b", "ab", msg="not both"): int},
    "given": {vol.Required("a", default=3, msg="a is missing"): int, vol.Required("b"): int},
    "perhaps": {vol.Optional("a", default=list): [int], vol.Optional("b"): int},
    "left_out": {vol.Remove("a"): int, "b": int},
    "maybe": vol.Maybe(vol.In(["x", "y"])),
}
"""

INPUT = [
    3, 4, 11, 5.5, 6.5, "3", "x", "z", None, [1, "a"], ["a", 1], [1], [1, 2], {}, {"a": 1}, {"b": 2},
    {"a": 1, "b": 2}, {"a": "x", "b": 2}, {"kind": "cup", "size": 1}, {"kind": "tea", "size": 1},
    {"kind": "pot"},
]  # fmt: skip

CODE = """
import voluptuous as vol
from homeassistant.core import SupportsResponse
from .rules import RULES

async def async_setup(hass, config):
    async def given(call):
        return {{"is": call.data["is"]}}

    for name, rule in RULES.items():
        hass.services.async_register("tryout", name, given, vol.Schema({{vol.Required("is"): rule}}),
                                     supports_response=SupportsResponse.ONLY)
    return True

async def async_setup_entry(hass, entry):
    return True

async def async_unload_entry(hass, entry):
    return True
"""


@pytest.mark.asyncio
async def test_rules_say_there_what_they_say_here(hass, tmp_path) -> None:  # noqa: F811
    tryout, here = AddOn(tmp_path), {}
    tryout.code = CODE
    tryout.more = {"rules.py": RULES.replace("{", "{{").replace("}", "}}")}
    tryout.install("1.0.0")
    assert await async_setup_component(hass, "psm_reloader", {})
    await add_entry(hass)
    exec(RULES, here)  # noqa: S102

    async def there(name: str, value: object) -> object:
        try:
            found = await hass.services.async_call(
                "tryout", name, {"is": value}, blocking=True, return_response=True
            )
        except vol.Invalid as err:
            return str(err)
        return found

    for name, rule in here["RULES"].items():
        rule, said = vol.Schema({vol.Required("is"): rule}), set()
        for value in INPUT:
            try:
                wanted = {"is": rule({"is": value})["is"]}
            except vol.Invalid as err:
                wanted = str(err)
            assert await there(name, value) == wanted, (name, value)
            said.add(type(wanted))
        assert said == {dict, str}, f"{name} takes some of it, and not all"


def again(value: object) -> object:
    how, *parts = shared._take_validator(value, type(value))
    return shared._make_validator(type(value), how, *parts)


def test_an_object_has_in_it_what_it_had() -> None:
    made = again(vol.Object({"size": int}, cls=SimpleNamespace))
    assert dict(made) == {"size": int} and vol.Schema(made)(SimpleNamespace(size=3)).size == 3
    for other in (SimpleNamespace(size="x"), Exception()):
        with pytest.raises(vol.Invalid):
            vol.Schema(made)(other)
    assert again(vol.Object({"size": int})).cls is vol.UNDEFINED


def test_a_rule_is_told_only_what_there_is_to_tell() -> None:
    for more in ({"discriminant": print}, {"anything": 1}, [("msg", "x")]):
        with pytest.raises(PermissionError):
            shared._make_validator(vol.Any, "several", [int], more)
