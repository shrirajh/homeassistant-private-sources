"""The minimum release age clock, on its own."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from psm.age import (
    OBSERVED,
    RELEASE,
    AgeBook,
    Sighting,
    describe_duration,
    mapping_since,
    parse,
    stamp,
)
from psm.gitops import Ref

T0 = datetime(2026, 3, 1, 12, 0, tzinfo=UTC)
A = "a" * 40
B = "b" * 40
C = "c" * 40


def day(n: float) -> datetime:
    return T0 + timedelta(days=n)


def book(
    sightings: list[Sighting],
    refs: list[Ref],
    *,
    published: dict[str, datetime] | None = None,
    days: int | None = 7,
    exceptions: frozenset[str] = frozenset(),
    now: datetime | None = None,
) -> AgeBook:
    return AgeBook(
        min_age_days=days,
        sightings=sightings,
        published=published or {},
        exceptions=exceptions,
        refs=refs,
        now=now or day(10),
    )


def test_off_by_default_lets_everything_in() -> None:
    for days in (None, 0):
        ages = book([], [Ref("v1", "tag", A)], days=days)
        assert not ages.enforced
        verdict = ages.verdict(A)
        assert verdict.eligible
        assert verdict.eligible_at is None


def test_first_seen_starts_the_clock_without_a_release() -> None:
    sighting = Sighting("tag", "v1", A, day(5), None)
    ages = book([sighting], [Ref("v1", "tag", A)])

    verdict = ages.verdict(A)

    assert verdict.since == day(5)
    assert verdict.source == OBSERVED
    assert verdict.eligible_at == day(12)
    assert not verdict.eligible
    assert book([sighting], [Ref("v1", "tag", A)], now=day(12)).verdict(A).eligible


def test_published_at_counts_for_a_tag_present_at_the_first_look() -> None:
    sighting = Sighting("tag", "v1", A, day(9), None)
    ages = book([sighting], [Ref("v1", "tag", A)], published={"v1": day(-30)})

    verdict = ages.verdict(A)

    assert verdict.since == day(-30)
    assert verdict.source == RELEASE
    assert verdict.eligible


def test_published_between_two_looks_is_believed() -> None:
    # Not there at day 8.75, seen at day 9, released at day 8.9: consistent.
    sighting = Sighting("tag", "v2", A, day(9), day(8.75))
    since, source = mapping_since(sighting, day(8.9))
    assert (since, source) == (day(8.9), RELEASE)


def test_a_release_older_than_the_tag_is_not_believed() -> None:
    """An old release re-pointed at a brand new tag must not lend the new tag its age."""
    sighting = Sighting("tag", "v9", A, day(9), day(8.75))
    since, source = mapping_since(sighting, day(-100))
    assert (since, source) == (day(9), OBSERVED)


def test_a_release_published_after_the_sighting_does_not_delay_it() -> None:
    sighting = Sighting("tag", "v1", A, day(1), None)
    assert mapping_since(sighting, day(3)) == (day(1), OBSERVED)


def test_moving_a_tag_starts_a_new_clock() -> None:
    sightings = [
        Sighting("tag", "v1", A, day(0), None),
        # The tag was force-moved to B, noticed at day 9; the look before was day 8.75.
        Sighting("tag", "v1", B, day(9), day(8.75)),
    ]
    refs = [Ref("v1", "tag", B)]
    ages = book(sightings, refs, published={"v1": day(-1)})

    moved = ages.verdict(B)
    assert moved.since == day(9)
    assert moved.source == OBSERVED
    assert not moved.eligible
    # The commit the tag used to point at keeps its own clock, without the release date.
    assert ages.verdict(A).since == day(0)
    assert ages.verdict(A).source == OBSERVED


def test_a_commit_takes_its_earliest_sighting() -> None:
    sightings = [
        Sighting("branch", "main", A, day(1), None),
        Sighting("tag", "v1", A, day(4), day(3.75)),
    ]
    ages = book(sightings, [Ref("main", "branch", A), Ref("v1", "tag", A)])
    assert ages.verdict(A).since == day(1)


def test_an_exception_admits_that_commit_only() -> None:
    sightings = [Sighting("tag", "v1", A, day(9), None), Sighting("tag", "v2", B, day(9), None)]
    refs = [Ref("v1", "tag", A), Ref("v2", "tag", B)]
    ages = book(sightings, refs, exceptions=frozenset({A}))

    assert ages.verdict(A).eligible
    assert ages.verdict(A).exempt
    assert not ages.verdict(B).eligible
    assert not ages.verdict(B).exempt


def test_an_unseen_commit_is_never_eligible_without_an_exception() -> None:
    ages = book([], [])
    verdict = ages.verdict(C)
    assert verdict.since is None
    assert verdict.eligible_at is None
    assert not verdict.eligible
    assert book([], [], exceptions=frozenset({C})).verdict(C).eligible


def test_branch_history_is_most_recent_first() -> None:
    sightings = [
        Sighting("branch", "main", A, day(0), None),
        Sighting("branch", "main", B, day(2), day(1)),
        Sighting("branch", "main", C, day(4), day(3)),
        Sighting("branch", "dev", C, day(1), None),
    ]
    assert book(sightings, []).branch_history("main") == [C, B, A]


def test_verdict_as_dict() -> None:
    sighting = Sighting("tag", "v1", A, day(5), None)
    payload = book([sighting], [Ref("v1", "tag", A)]).verdict(A).as_dict()
    assert payload == {
        "since": "2026-03-06T12:00:00Z",
        "source": OBSERVED,
        "age_days": 5.0,
        "eligible": False,
        "eligible_at": "2026-03-13T12:00:00Z",
        "exempt": False,
    }


def test_timestamps_round_trip() -> None:
    assert parse(stamp(T0)) == T0
    assert parse("2026-01-02T03:04:05Z") == datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
    assert parse("2026-01-02 03:04:05") == datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)
    assert parse("yesterday") is None
    assert parse(None) is None


def test_describe_duration() -> None:
    assert describe_duration(timedelta(minutes=5)) == "less than an hour"
    assert describe_duration(timedelta(hours=1)) == "1 hour"
    assert describe_duration(timedelta(hours=30)) == "30 hours"
    assert describe_duration(timedelta(days=3, hours=12)) == "3.5 days"
