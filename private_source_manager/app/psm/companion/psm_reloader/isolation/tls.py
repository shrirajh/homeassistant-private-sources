"""What a lost connection to another machine leaves behind, for others to suffer from.

OpenSSL notes what went wrong in a list for each thread, and looks into it to find out how the last
read or write went. Python empties that list with most of the errors that it raises, but not if the
other side is gone and nothing can be sent to it any more. That stays on the list. From then on
each connection of the same thread that has nothing to read yet looks broken, and one of those
threads is the event loop of Home Assistant."""

from __future__ import annotations

import contextlib
import ssl


def forget_errors() -> None:
    """To be called in the same thread once a connection is lost, whatever the reason. This fails,
    and is one of those that empty the list."""
    with contextlib.suppress(ssl.SSLError):
        ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).set_ciphers("none of them")
