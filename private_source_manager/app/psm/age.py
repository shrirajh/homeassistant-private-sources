"""Minimum release age: how long a commit has been public, from evidence that cannot be forged.

A repository can require a release to have been public for some days before it is installed,
because a compromised release is usually noticed and pulled within days. How long something
has been public is never read from git: commit, author and tagger dates are written by whoever
made the commit and can say anything. Two clocks are trusted instead:

* the host's ``published_at`` for a release of a tag, which GitHub and GitLab set themselves;
* the moment this add-on first saw a branch or tag point at the commit in its own mirror.

A commit's clock starts at the earliest of these. The host's date is only believed when it is
consistent with what the add-on saw itself. Each sighting records when the add-on last looked
before the mapping appeared (``absent_at``). A release published before that moment belongs to
something else: the tag was created or moved under an existing release, so only the add-on's
own sighting counts. Moving a tag therefore starts a new clock.

Mappings that were already there the first time the add-on looked at a repository have no
``absent_at``, so their release dates are taken at face value. A newly added repository
without host release data starts every clock at the moment it was added.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from .gitops import Ref

#: The host published a release of a tag pointing at the commit.
RELEASE = "release"
#: The add-on saw a branch or tag pointing at the commit (or at a descendant of it).
OBSERVED = "observed"
#: The host's upload time of a release archive.
ASSET = "asset"

#: Upper bound accepted for min_age_days.
MAX_DAYS = 3650


def utcnow() -> datetime:
    return datetime.now(UTC)


def stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse(value: object) -> datetime | None:
    """An ISO 8601 timestamp, or None for anything else. Naive values are taken as UTC."""
    if not isinstance(value, str) or not value:
        return None
    try:
        moment = datetime.fromisoformat(value)
    except ValueError:
        return None
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def describe_duration(span: timedelta) -> str:
    hours = span.total_seconds() / 3600
    if hours < 1:
        return "less than an hour"
    if hours < 48:
        whole = int(hours)
        return f"{whole} hour{'s' if whole != 1 else ''}"
    return f"{hours / 24:.1f} days"


def describe_days(days: int) -> str:
    return f"{days} day{'s' if days != 1 else ''}"


def describe_moment(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%d %H:%M UTC")


@dataclass(frozen=True)
class Sighting:
    """The first time the add-on saw a ref point at a commit."""

    kind: str
    name: str
    sha: str
    first_seen: datetime
    #: The add-on's previous look at the repository, when this mapping was not there yet.
    #: None when it was there on the very first look.
    absent_at: datetime | None


def mapping_since(sighting: Sighting, published_at: datetime | None) -> tuple[datetime, str]:
    """When a ref to commit mapping is known to have been public, and on what evidence."""
    if (
        published_at is not None
        and published_at < sighting.first_seen
        and (sighting.absent_at is None or published_at >= sighting.absent_at)
    ):
        return published_at, RELEASE
    return sighting.first_seen, OBSERVED


@dataclass(frozen=True)
class Verdict:
    """Whether a commit may be installed under a repository's minimum age."""

    sha: str
    since: datetime | None
    source: str | None
    min_age_days: int | None
    exempt: bool
    now: datetime

    @property
    def age(self) -> timedelta | None:
        if self.since is None:
            return None
        return max(self.now - self.since, timedelta(0))

    @property
    def eligible_at(self) -> datetime | None:
        if not self.min_age_days or self.since is None:
            return None
        return self.since + timedelta(days=self.min_age_days)

    @property
    def eligible(self) -> bool:
        if not self.min_age_days or self.exempt:
            return True
        at = self.eligible_at
        return at is not None and self.now >= at

    def as_dict(self) -> dict[str, object]:
        age = self.age
        eligible_at = self.eligible_at
        return {
            "since": stamp(self.since) if self.since else None,
            "source": self.source,
            "age_days": round(age.total_seconds() / 86400, 2) if age is not None else None,
            "eligible": self.eligible,
            "eligible_at": stamp(eligible_at) if eligible_at else None,
            "exempt": self.exempt,
        }


@dataclass
class AgeBook:
    """Everything known about the age of a repository's commits, at one moment."""

    min_age_days: int | None
    sightings: list[Sighting]
    published: Mapping[str, datetime]
    exceptions: frozenset[str]
    refs: list[Ref]
    now: datetime
    _since: dict[str, tuple[datetime, str]] = field(init=False, default_factory=dict)

    def __post_init__(self) -> None:
        self.min_age_days = self.min_age_days or None
        tags_at: dict[str, set[str]] = {}
        for ref in self.refs:
            if ref.kind == "tag":
                tags_at.setdefault(ref.sha, set()).add(ref.name)
        for sighting in self.sightings:
            # A release date only speaks for a tag that still points where it was seen.
            current = sighting.kind == "tag" and sighting.name in tags_at.get(sighting.sha, ())
            published = self.published.get(sighting.name) if current else None
            candidate = mapping_since(sighting, published)
            known = self._since.get(sighting.sha)
            if known is None or candidate[0] < known[0]:
                self._since[sighting.sha] = candidate

    @property
    def enforced(self) -> bool:
        return bool(self.min_age_days)

    def since(self, sha: str) -> tuple[datetime | None, str | None]:
        return self._since.get(sha, (None, None))

    def judge(self, sha: str, since: datetime | None, source: str | None) -> Verdict:
        return Verdict(
            sha=sha,
            since=since,
            source=source,
            min_age_days=self.min_age_days,
            exempt=sha in self.exceptions,
            now=self.now,
        )

    def verdict(self, sha: str) -> Verdict:
        return self.judge(sha, *self.since(sha))

    def first_seen(self, kind: str, name: str, sha: str) -> datetime | None:
        return next(
            (
                s.first_seen
                for s in self.sightings
                if s.kind == kind and s.name == name and s.sha == sha
            ),
            None,
        )

    def oldest_first(self) -> list[tuple[str, datetime, str]]:
        """Every commit seen at a ref, oldest clock first."""
        ordered = sorted(self._since.items(), key=lambda item: item[1][0])
        return [(sha, since, source) for sha, (since, source) in ordered]

    def branch_history(self, branch: str) -> list[str]:
        """Commits the branch has been seen at, most recently seen first."""
        seen = sorted(
            (s for s in self.sightings if s.kind == "branch" and s.name == branch),
            key=lambda s: s.first_seen,
            reverse=True,
        )
        return list(dict.fromkeys(s.sha for s in seen))
