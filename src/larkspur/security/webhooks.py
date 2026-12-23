"""Ringing at somebody's door, and knowing who rings: signed webhooks after the Standard Webhooks specification."""
import base64
import hashlib
import hmac
import json
import logging
import random
import ssl
import time
import tomllib
from collections.abc import Mapping
from pathlib import Path
from uuid import uuid4

import anyio
import httpx2
from pydantic import BaseModel, Field

from larkspur.settings import Settings

log = logging.getLogger(__name__)
PAUSES = (0, 3, 9, 20)  # seconds before each try: four tries in about half a minute
MAX_AGE = 300  # seconds: a message that is older, or from the future, doesn't count


class Receiver(BaseModel):
    """Somebody whom we may ring, from infra/webhooks/receivers.toml."""

    url: str = Field(pattern=r"^https://")
    about: str = ""


class NotGenuine(Exception):
    """This message isn't from whom it says it is, or it isn't fresh."""


def load_receivers(path: Path) -> dict[str, Receiver]:
    if not path.is_file():
        return {}
    return {name: Receiver(**entry) for name, entry in tomllib.loads(path.read_text(encoding="utf-8")).items()}


def secrets_of(settings: Settings, name: str) -> list[str]:
    """The secrets that we share with this receiver. Two of them while we change from an old one to a new one."""
    value = getattr(settings, name.replace("-", "_") + "_secret", None)
    return value.get_secret_value().split() if value else []


def sign(secret: str, message_id: str, timestamp: int, body: bytes) -> str:
    """A seal over three things: the number of the message, the time, and every single letter of the text."""
    key = base64.b64decode(secret.removeprefix("whsec_"))
    content = f"{message_id}.{timestamp}.".encode() + body
    return "v1," + base64.b64encode(hmac.new(key, content, hashlib.sha256).digest()).decode()


def headers_for(secrets: list[str], message_id: str, body: bytes, timestamp: int | None = None) -> dict[str, str]:
    timestamp = int(time.time()) if timestamp is None else timestamp
    return {
        "content-type": "application/json",
        "webhook-id": message_id,
        "webhook-timestamp": str(timestamp),
        "webhook-signature": " ".join(sign(secret, message_id, timestamp, body) for secret in secrets),
    }


def check(secrets: list[str], headers: Mapping[str, str], body: bytes) -> str:
    """For the receiver: is this message genuine and fresh? Returns its number."""
    message_id, written = headers.get("webhook-id", ""), headers.get("webhook-timestamp", "")
    if not message_id or not written.isdecimal():
        raise NotGenuine("the headers are missing")
    if abs(time.time() - int(written)) > MAX_AGE:
        raise NotGenuine("too old, or from the future")
    ours = [sign(secret, message_id, int(written), body).encode() for secret in secrets]
    theirs = [one.encode() for one in headers.get("webhook-signature", "").split()[:5]]
    if not any(hmac.compare_digest(one, other) for one in ours for other in theirs):
        raise NotGenuine("the signature doesn't fit")
    return message_id


async def ring(settings: Settings, name: str, event: str, data: dict[str, str]) -> bool:
    """Tell a receiver that something has happened. Only that it has happened: the content stays with us."""
    receiver, secrets = load_receivers(settings.receivers_file)[name], secrets_of(settings, name)
    body = json.dumps({"type": event, "data": data}).encode()
    message_id = f"msg_{uuid4().hex}"  # the same for every try, so the receiver notices when one comes twice
    trust = ssl.create_default_context(cafile=settings.certs_dir / "ca.crt")
    async with httpx2.AsyncClient(verify=trust, timeout=15, follow_redirects=False) as http:
        for number, pause in enumerate(PAUSES, start=1):
            await anyio.sleep(pause * random.uniform(0.8, 1.2))  # a little chance, or everybody comes back at once
            try:
                answer = await http.post(receiver.url, content=body, headers=headers_for(secrets, message_id, body))
                outcome = str(answer.status_code)
                if answer.is_success:
                    log.info("webhook %s to %s: delivered at try %d", message_id, name, number)
                    return True
                if answer.status_code == 410:  # "gone": they don't want to hear from us any more
                    break
            except httpx2.HTTPError as error:
                outcome = type(error).__name__
            log.warning("webhook %s to %s: try %d: %s", message_id, name, number, outcome)
    log.error("webhook %s to %s: given up; the ticket still works", message_id, name)
    return False
