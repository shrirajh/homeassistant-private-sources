"""Have Home Assistant trust the certificate authorities the add-on keeps for it.

Home Assistant makes its TLS contexts once, while it is being imported, and every connection shares
them. That is before any integration runs, so one that adds an authority to the system's store is
too late for them, and they only see it at the next start. A core update brings a new container
with an empty store, and so another restart each time.

A context can be given an authority while it is in use, though, and new connections trust it from
then on. So that is done here, at every start. The system's store gets them as well, for what reads
its file: the ``requests`` library, programs that are run, and extensions in their own processes.

An authority cannot be taken out of a context again. One that is removed goes at the next start."""

from __future__ import annotations

import asyncio
import hashlib
import logging
import os
import shutil
import ssl
import subprocess
from pathlib import Path

from homeassistant.core import HomeAssistant
from homeassistant.util import ssl as ha_ssl

from .isolation.parts import part

_LOGGER = logging.getLogger(__name__)

FOLDER = "psm_certificates"  # in the configuration directory, and the add-on's to write
SYSTEM_STORE = Path("/usr/local/share/ca-certificates")
_OURS = "psm-"
_ISSUE = "certificate_not_trusted_"

_applying = asyncio.Lock()


def contexts() -> list[ssl.SSLContext]:
    """Every context that Home Assistant's own connections are made with."""
    alpn = {v for k, v in vars(ha_ssl).items() if k.startswith("SSL_ALPN_")}
    return [ha_ssl.client_context(c, a) for c in ha_ssl.SSLCipherList for a in alpn]


def _read(folder: Path) -> dict[str, str]:
    """By fingerprint, for that is what tells one from another."""
    found = {}
    for path in sorted(folder.glob("*.pem")):
        try:
            pem = path.read_text(encoding="ascii")
            found[hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()] = pem
        except (OSError, ValueError) as err:
            _LOGGER.warning("Ignoring %s: %s", path, err)
    return found


def _to_system(certificates: dict[str, str]) -> None:
    """Make the system's store hold these, and none we put there before."""
    update = shutil.which("update-ca-certificates")
    if update is None or not os.access(SYSTEM_STORE, os.W_OK):
        return
    there = {p.name: p for p in SYSTEM_STORE.glob(f"{_OURS}*.crt")}
    wanted = {f"{_OURS}{name}.crt": pem for name, pem in certificates.items()}
    changed = False
    for name in there.keys() - wanted.keys():
        there[name].unlink()
        changed = True
    for name, pem in wanted.items():
        if name not in there or there[name].read_text(encoding="ascii") != pem:
            (SYSTEM_STORE / name).write_text(pem, encoding="ascii")
            changed = True
    if changed:
        subprocess.run([update], check=True, capture_output=True, timeout=60)  # noqa: S603


def authorities(folder: Path) -> list[str]:
    return list(_read(folder).values())


def environment(folder: Path, room: Path) -> dict[str, str]:
    """For a process that is to trust them from its first moment on.

    Home Assistant's container says where the system's store is, and there they are already.
    Elsewhere the public ones and these are put together in ``room``."""
    if "REQUESTS_CA_BUNDLE" in os.environ or not (certificates := _read(folder)):
        return {}
    import certifi

    bundle = room / "authorities.pem"
    public = Path(certifi.where()).read_text(encoding="utf-8")
    bundle.write_text("\n".join([public, *certificates.values()]), encoding="utf-8")
    return {"REQUESTS_CA_BUNDLE": str(bundle), "SSL_CERT_FILE": str(bundle)}


async def async_apply(hass: HomeAssistant, domain: str) -> dict[str, str]:
    """Trust them, and look whether it worked. Answers with those that are, by fingerprint."""
    async with _applying:
        folder = Path(hass.config.path(FOLDER))
        certificates = await hass.async_add_executor_job(_read, folder)
        try:
            await hass.async_add_executor_job(_to_system, certificates)
        except (OSError, subprocess.SubprocessError) as err:
            _LOGGER.warning("Could not add certificates to the system's store: %s", err)

        try:
            live = contexts() if certificates else []
        except Exception:  # Home Assistant has changed, and the rest of the helper need not suffer
            _LOGGER.exception("Could not find Home Assistant's TLS contexts")
            live = []

        trusted = {}
        for name, pem in certificates.items():
            everywhere = bool(live)
            for context in live:
                try:
                    context.load_verify_locations(cadata=pem)
                except ssl.SSLError as err:
                    _LOGGER.error("Could not load certificate %s: %s", name, err)
                held = context.get_ca_certs(binary_form=True)
                everywhere &= any(hashlib.sha256(der).hexdigest() == name for der in held)
            if everywhere:
                trusted[name] = pem
            else:
                _LOGGER.error("Home Assistant does not trust certificate %s", name)
            with part("issues"):
                _tell(hass, domain, name, everywhere)
        return trusted


def _tell(hass: HomeAssistant, domain: str, name: str, trusted: bool) -> None:
    from homeassistant.helpers import issue_registry as ir

    if trusted:
        ir.async_delete_issue(hass, domain, _ISSUE + name)
        return
    ir.async_create_issue(
        hass, domain, _ISSUE + name, is_fixable=False, severity=ir.IssueSeverity.ERROR,
        translation_key="certificate_not_trusted", translation_placeholders={"fingerprint": name},
    )  # fmt: skip
