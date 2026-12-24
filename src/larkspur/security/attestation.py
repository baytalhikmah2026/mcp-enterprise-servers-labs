"""A pass for programs: what a program is, said by somebody who has checked it, and good for five minutes."""
import hashlib
import time
import tomllib
from pathlib import Path

import jwt
from pydantic import BaseModel, ConfigDict, Field

ISSUER = "larkspur-verifier"
AUDIENCE = "larkspur-sealed-documents"
MINUTES = 5
MEASUREMENT, ROOT = "com.orrinmoor/measurement", "com.orrinmoor/root"  # our own words, so they carry our own name
PROOF = "com.orrinmoor/attestation"  # where a program shows its pass, in the _meta of a request
KNOWN = Path("infra/attestation/known_programs.toml")
PUBLIC_KEY = Path("infra/attestation/verifier.pub")


class NotProven(Exception):
    """This program hasn't shown what it is."""


class Pass(BaseModel):
    """What stands in a pass that we've checked."""

    model_config = ConfigDict(populate_by_name=True)
    program: str = Field(alias="sub")
    measurement: str = Field(alias=MEASUREMENT)
    root: str = Field(alias=ROOT)  # who has measured: "software" here, a chip in a real sealed room
    expires: int = Field(alias="exp")


def measure(path: Path) -> str:
    """The fingerprint of a program: one file, or a folder with everything in it."""
    if path.is_file():
        return hashlib.sha256(path.read_bytes()).hexdigest()
    files = sorted(one for one in path.rglob("*") if one.is_file() and "__pycache__" not in one.parts)
    lines = [f"{measure(one)}  {one.relative_to(path).as_posix()}\n" for one in files]
    return hashlib.sha256("".join(lines).encode()).hexdigest()


def known_programs(path: Path = KNOWN) -> dict[str, str]:
    """The programs that somebody has looked at and agreed to, with their fingerprints."""
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def issue(private_key: str, program: str, measurement: str, nonce: str, known: dict[str, str]) -> str:
    """The verifier's part: compare the fingerprint with our list, and only then sign a pass."""
    if program not in known:
        raise NotProven(f"nobody has agreed to a program called {program!r}")
    if measurement != known[program]:
        raise NotProven(f"this isn't the {program} that we know: its fingerprint is different")
    now = int(time.time())
    claims = {
        "iss": ISSUER, "aud": AUDIENCE, "sub": program, "iat": now, "exp": now + MINUTES * 60,
        "eat_nonce": nonce, MEASUREMENT: measurement, ROOT: "software",
    }
    return jwt.encode(claims, private_key, algorithm="ES256")


def check(token: str, public_key: str, program: str) -> Pass:
    """The guard's part: is this pass genuine, fresh, meant for us, and does it belong to whoever shows it?"""
    try:
        claims = jwt.decode(
            token, public_key, algorithms=["ES256"], issuer=ISSUER, audience=AUDIENCE,
            options={"require": ["exp", "iat", "sub", MEASUREMENT, ROOT]},
        )
    except jwt.InvalidTokenError as error:
        raise NotProven(str(error)) from None
    if claims["sub"] != program:
        raise NotProven(f"this pass belongs to {claims['sub']}, not to {program}")
    return Pass(**claims)
