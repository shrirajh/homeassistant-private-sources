"""How far the reading of some code is. The first time it takes a while, for an extension may bring
many packages along, and whoever waits for it sees what was found so far."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .review import Review


@dataclass
class Reading:
    doing: str = "Getting its code"
    #: How much there is, and how much has been read: of the packages that come along, or of
    #: ``its own code``.
    done: int = 0
    of: int = 0
    what: str = "packages"
    #: What was found so far, or None if that is nothing yet.
    so_far: Review | None = None
    task: asyncio.Task[Any] | None = field(default=None, repr=False)
    began: float = 0.0

    @property
    def is_done(self) -> bool:
        return self.task is not None and self.task.done()

    def as_dict(self) -> dict[str, Any]:
        return {"doing": self.doing, "done": self.done, "of": self.of, "what": self.what}
