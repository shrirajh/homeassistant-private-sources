"""Which packages come along with an extension, to the last of them."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from psm.depends import MOST, Package, Tree

INDEX: dict[str, dict[str, list[str]]] = {
    # by version, what each needs
    "vendorlib": {"1.0": ["shake>=2", "beep[loud]==1.*"], "2.0": ["shake>=3"]},
    "shake": {"1.9": [], "2.0": ["mixer"], "2.5": ["mixer<2"], "3.0": ["mixer>=2"], "4.0b1": []},
    "beep": {"1.0": [
        "speaker; extra == 'loud'", "hidapi; extra == 'other'"], "1.4": [
        "speaker>1; extra == 'loud'", "winsound2; sys_platform == 'win32'",
        "old; python_version < '3'"], "2.0": []},
    "mixer": {"1.0": ["deep"], "2.0": []}, "deep": {"0.1": ["vendorlib"]}, "speaker": {"1": [], "2": []},
    "holds-back": {"1": ["shake<3"]}, "gone-back": {"1": [], "2": []},
}  # fmt: skip
asked: list[tuple[str, str | None]] = []


async def about(name: str, version: str | None) -> dict[str, Any]:
    asked.append((name, version))
    there = INDEX[name]
    version = version or list(there)[-1]
    return {
        "info": {"version": version, "requires_dist": there[version]},
        "releases": {
            v: [
                {
                    "yanked": name == "gone-back" and v == "2",
                    "upload_time_iso_8601": f"2026-0{n}-01T00:00:00Z",
                }
            ]
            for n, v in enumerate(there, 1)
        },
        "urls": [{"filename": f"{name}-{version}-py3-none-any.whl"}],
    }


async def grown(*named: str, before: datetime | None = None) -> dict[str, Package]:
    asked.clear()
    packages, abouts = await Tree(about, before).grow(list(named))
    assert set(abouts) == {p.name for p in packages if p.problem is None}
    return {p.name: p for p in packages}


async def test_all_of_them_and_who_wants_them() -> None:
    found = await grown("vendorlib==1.0")
    assert {n: p.version for n, p in found.items()} == {
        "vendorlib": "1.0", "shake": "3.0", "beep": "1.4", "mixer": "2.0", "speaker": "2",
    }  # fmt: skip
    assert found["vendorlib"].pinned and not found["vendorlib"].by
    assert (found["mixer"].by, found["speaker"].by) == (["shake"], ["beep"])
    assert not found["shake"].pinned, "nobody has said which one"


async def test_what_one_of_them_does_not_want_the_others_do_without() -> None:
    found = await grown("vendorlib==1.0", "holds-back")
    # An older one is taken, and that needs something else, which in turn needs another.
    assert (found["shake"].version, found["mixer"].version) == ("2.5", "1.0")
    assert found["shake"].by == ["holds-back", "vendorlib"]
    assert found["deep"].by == ["mixer"], "and what goes in circles ends"


async def test_one_that_has_been_public_for_long_is_taken_if_there_is_one() -> None:
    # Of the fourth, third, second and first month. The one that is asked for by its version is
    # taken all the same, and it is said how old it is.
    found = await grown("vendorlib==2.0", before=datetime(2026, 1, 15, tzinfo=UTC))
    assert found["vendorlib"].version == "2.0"
    assert found["shake"].version == "3.0", "no older one will do"
    assert found["mixer"].version == "2.0"
    found = await grown("shake", "speaker", before=datetime(2026, 2, 15, tzinfo=UTC))
    assert (found["shake"].version, found["speaker"].version) == ("2.0", "2")
    found = await grown("shake", "speaker", before=datetime(2026, 1, 15, tzinfo=UTC))
    assert (found["shake"].version, found["speaker"].version) == ("1.9", "1")


async def test_what_cannot_be_had_is_said() -> None:
    found = await grown("vendorlib>=3", "nobody", "git+https://x.net/y.git", "a b", "gone-back")
    assert "LookupError" in found["vendorlib"].problem and "KeyError" in found["nobody"].problem
    assert "package index" in found["git+https://x.net/y.git"].problem
    assert "understood" in found["a b"].problem
    assert found["gone-back"].version == "1", "the other one was withdrawn"


async def test_there_is_an_end_to_it() -> None:
    async def endless(name: str, version: str | None) -> dict[str, Any]:
        number = int(name.removeprefix("p"))
        needs = [f"p{number * 2}", f"p{number * 2 + 1}"]
        return {
            "info": {"version": "1", "requires_dist": needs},
            "releases": {"1": [{}]},
            "urls": [],
        }

    packages, _ = await Tree(endless).grow(["p1"])
    assert f"more than {MOST} packages" in {p.name for p in packages}
    assert Package.load(packages[0].as_dict()) == packages[0]
