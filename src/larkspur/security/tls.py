"""Mutual TLS: the line is encrypted, and both sides show a certificate signed by our own CA."""
import ssl
from pathlib import Path

from larkspur.settings import Settings


def certificate(settings: Settings, name: str) -> tuple[Path, Path]:
    """The certificate called `name` and its private key."""
    files = settings.certs_dir / f"{name}.crt", settings.certs_dir / f"{name}.key"
    if not all(file.exists() for file in files):
        raise SystemExit(f"No certificate for {name!r} in {settings.certs_dir}. Make them: scripts/certs.sh today")
    return files


def server_context(settings: Settings) -> ssl.SSLContext:
    """For the data room: show our certificate, and ask every caller for theirs."""
    cert, key = certificate(settings, settings.server_cert)
    context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH, cafile=settings.certs_dir / "ca.crt")
    context.load_cert_chain(cert, key)
    context.verify_mode = ssl.CERT_REQUIRED  # no certificate, no conversation
    if settings.revocation_list:  # a certificate on this list no longer counts, even before it expires
        revoked = settings.certs_dir / settings.revocation_list
        if not revoked.exists():
            raise SystemExit(f"No revocation list at {revoked}. Fetch it: scripts/certs.sh crl")
        context.load_verify_locations(revoked)
        context.verify_flags |= ssl.VERIFY_CRL_CHECK_LEAF
    return context


def client_context(settings: Settings) -> ssl.SSLContext:
    """For the agent and our scripts: trust our own CA only, and show our certificate when asked."""
    cert, key = certificate(settings, settings.client_cert)
    context = ssl.create_default_context(cafile=settings.certs_dir / "ca.crt")
    context.load_cert_chain(cert, key)
    return context
