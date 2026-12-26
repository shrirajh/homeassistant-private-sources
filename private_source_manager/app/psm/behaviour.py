"""What stands out in what an extension has tried while it was running.

It was refused all of this, so nothing has come of it. But one that goes through names that it can
only have guessed, or knocks at every door in the network, is after something, and whoever let it in
should know. Honest ones do that at times as well, so this is a guess like the one from the code."""

from __future__ import annotations

import ipaddress
import re
from typing import Any, Final

FLAGS: Final[dict[str, str]] = {
    "tried-protected": "Tried to get at the sign-in, at Private Source Manager, or at notices "
    "about extensions",
    "tried-entities": "Tried many entities that it may not see",
    "tried-network": "Tried many addresses in your home network that it may not reach",
}
_PROTECTED: Final = re.compile(
    r"\.storage/(?:auth|onboarding|private_source|psm)|psm_|private_source_manager|"
    r"not its own|hass\.auth|AuthManager|refresh_token|its own web server"
)
_MANY: Final = 12
_SHOWN: Final = 20


def flags(process: dict[str, Any]) -> list[dict[str, Any]]:
    """``process`` as the helper describes it."""
    refused = process.get("refused") or []
    protected = [r["what"] for r in refused if _PROTECTED.search(str(r["what"]))]
    entities = sorted({
        str(by) for r in refused for k, by in (r.get("allowed_by") or {}).items()
        if k in ("see", "control") and "." in str(by)
    })  # fmt: skip
    addresses = [a for a in (process.get("turned_away") or {}).get("addresses") or ()
                 if _is_near(str(a))]  # fmt: skip
    found = {
        "tried-protected": protected,
        "tried-entities": entities if len(entities) >= _MANY else [],
        "tried-network": addresses if len(addresses) >= _MANY else [],
    }
    return [
        {"name": name, "means": FLAGS[name], "tried": True, "count": len(what),
         "examples": [str(w)[:160] for w in what[:_SHOWN]], "places": []}
        for name, what in found.items() if what
    ]  # fmt: skip


def _is_near(address: str) -> bool:
    try:
        return ipaddress.ip_address(address).is_private
    except ValueError:
        return False
