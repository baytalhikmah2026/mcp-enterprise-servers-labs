"""Ring at our own deal desk: once properly, and in four ways that it shouldn't fall for.

Run from the project folder:  uv run python scripts/ring.py
"""
import json
import ssl
import time

import httpx2

from larkspur.security.webhooks import headers_for, secrets_of
from larkspur.settings import Settings

settings = Settings()
door = "https://localhost:8191/doorbell"  # our own stand-in on this computer, never somebody else's
secrets = secrets_of(settings, "deal-desk")
number = int(time.time())
body = json.dumps({"type": "report.completed", "data": {"job_id": "practice"}}).encode()
good = headers_for(secrets, f"msg_practice_{number}", body)

with httpx2.Client(verify=ssl.create_default_context(cafile=settings.certs_dir / "ca.crt")) as http:
    for title, headers, text in [
        ("a genuine message", good, body),
        ("the same one again", good, body),
        ("one word changed", good, body.replace(b"completed", b"cancelled")),
        ("signed with a guessed secret", headers_for(["whsec_Z3Vlc3NlZA=="], "msg_guess", body), body),
        ("an old one, signed properly", headers_for(secrets, "msg_old", body, timestamp=number - 3600), body),
    ]:
        print(f"{title:32}{http.post(door, headers=headers, content=text).status_code}")
