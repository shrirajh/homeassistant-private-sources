"""Certificate authorities that Home Assistant is to trust besides the public ones.

Kept as files in Home Assistant's configuration directory, where the helper reads them at every
start (see companion/psm_reloader/certificates.py). They are public by nature, so nothing about
them is secret, but whoever can add one can stand in for any server: only what is really a
certificate authority is accepted, and what it is gets shown."""

from __future__ import annotations

import datetime as dt
import logging
import os
import re
from pathlib import Path
from typing import Any
from uuid import uuid4

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization

from .content import Targets
from .hass import HomeAssistant, HomeAssistantError

_LOGGER = logging.getLogger(__name__)

FOLDER = "psm_certificates"
MAX_SIZE = 64 * 1024
_NAME = re.compile(r"[0-9a-f]{64}")


class CertificateError(Exception):
    """What was given is not something to trust."""


class UnknownCertificate(CertificateError):
    """There is none with this fingerprint."""


def _fingerprint(certificate: x509.Certificate) -> str:
    return certificate.fingerprint(hashes.SHA256()).hex()


def _title(certificate: x509.Certificate) -> str:
    for kind in (x509.NameOID.COMMON_NAME, x509.NameOID.ORGANIZATION_NAME):
        if found := certificate.subject.get_attributes_for_oid(kind):
            return str(found[0].value)
    return certificate.subject.rfc4514_string() or "Unnamed"


def parse(pem: str) -> list[x509.Certificate]:
    """The certificate authorities in this text, or a sentence about why it will not do."""
    if len(pem) > MAX_SIZE:
        raise CertificateError("That is too large to be a certificate")
    if "PRIVATE KEY" in pem:
        raise CertificateError(
            "This contains a private key, which must not leave where it belongs. Paste only the "
            "certificate"
        )
    try:
        found = x509.load_pem_x509_certificates(pem.encode())
    except ValueError as err:
        raise CertificateError(
            "This is not a certificate in PEM form (a text that begins with "
            "-----BEGIN CERTIFICATE-----)"
        ) from err
    now = dt.datetime.now(dt.UTC)
    for one in found:
        try:
            authority = one.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
        except (x509.ExtensionNotFound, ValueError):
            authority = False
        if not authority:
            raise CertificateError(
                f"{_title(one)} is not a certificate authority, but the certificate of a server. "
                "Add the authority that signed it"
            )
        if one.not_valid_after_utc < now:
            raise CertificateError(f"{_title(one)} expired on {one.not_valid_after_utc:%Y-%m-%d}")
    return found


class Certificates:
    def __init__(self, hass: HomeAssistant, targets: Targets) -> None:
        self._hass = hass
        self._folder = targets.ha_config_dir / FOLDER

    def _path(self, fingerprint: str) -> Path:
        if not _NAME.fullmatch(fingerprint):
            raise UnknownCertificate("no such certificate")
        return self._folder / f"{fingerprint}.pem"

    def list(self) -> list[dict[str, Any]]:
        listed = []
        for path in sorted(self._folder.glob("*.pem")):
            try:
                one = x509.load_pem_x509_certificate(path.read_bytes())
            except (OSError, ValueError) as err:
                _LOGGER.warning("Ignoring %s: %s", path, err)
                continue
            listed.append(
                {
                    "fingerprint": _fingerprint(one),
                    "title": _title(one),
                    "subject": one.subject.rfc4514_string(),
                    "issuer": one.issuer.rfc4514_string(),
                    "not_after": one.not_valid_after_utc.isoformat(),
                }
            )
        return sorted(listed, key=lambda c: c["title"].lower())

    def add(self, pem: str) -> list[str]:
        """Keep every authority in this text. Answers with their fingerprints."""
        found = parse(pem)
        self._folder.mkdir(parents=True, exist_ok=True)
        for one in found:
            path = self._path(_fingerprint(one))
            temporary = path.with_name(f".{uuid4().hex}")
            temporary.write_bytes(one.public_bytes(serialization.Encoding.PEM))
            os.replace(temporary, path)
            _LOGGER.info("Trusting %s (%s)", _title(one), path.stem)
        return [_fingerprint(one) for one in found]

    def remove(self, fingerprint: str) -> None:
        path = self._path(fingerprint)
        try:
            path.unlink()
        except FileNotFoundError as err:
            raise UnknownCertificate("no such certificate") from err
        _LOGGER.info("No longer trusting %s", fingerprint)

    async def apply(self) -> dict[str, Any] | None:
        """Have the running Home Assistant use them now. None when it has no helper that can, and
        then it does so at its next start with one."""
        if not self._hass.available:
            return None
        try:
            return await self._hass.apply_certificates()
        except HomeAssistantError as err:
            _LOGGER.warning("Home Assistant did not take the certificates: %s", err)
            return None
