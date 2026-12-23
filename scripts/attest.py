"""The practice room for attestation. You play all three parts: the program, the verifier and the guard.

Run from the project folder:
  uv run python scripts/attest.py keys                     make the verifier's pair of keys, once
  uv run python scripts/attest.py learn <name> <path>      agree to a program: write down its fingerprint
  uv run python scripts/attest.py practice <name> <path>   the whole way: evidence, verifier, pass, guard
"""
import json
import os
import secrets
import sys
from pathlib import Path

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from larkspur.security.attestation import KNOWN, PUBLIC_KEY, NotProven, check, issue, known_programs, measure
from larkspur.settings import SECRETS_FILE

PRIVATE_KEY = SECRETS_FILE.with_name("verifier.key")
PASSES = Path("var/attestation")


def keys() -> None:
    if PRIVATE_KEY.exists():
        raise SystemExit(f"There is a key already: {PRIVATE_KEY}")
    key = ec.generate_private_key(ec.SECP256R1())
    pem, plain = serialization.Encoding.PEM, serialization.NoEncryption()
    with os.fdopen(os.open(PRIVATE_KEY, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as file:  # only you may read it
        file.write(key.private_bytes(pem, serialization.PrivateFormat.PKCS8, plain))
    PUBLIC_KEY.write_bytes(key.public_key().public_bytes(pem, serialization.PublicFormat.SubjectPublicKeyInfo))
    print(f"private: {PRIVATE_KEY}\npublic:  {PUBLIC_KEY}")


def learn(name: str, path: str) -> None:
    known = known_programs() | {name: measure(Path(path))}
    lines = ["# The programs that we know. Somebody has read each one and agreed to it: scripts/attest.py learn <name> <path>"]
    KNOWN.write_text("\n".join(lines + [f'{one} = "{known[one]}"' for one in sorted(known)]) + "\n", encoding="utf-8")
    print(f"{name}: {known[name]}")


def practice(name: str, path: str) -> None:
    nonce = secrets.token_hex(16)
    print(f"1. verifier: tell me what you are, and repeat this number: {nonce}")
    evidence = {"program": name, "measurement": measure(Path(path)), "nonce": nonce}
    print(f"2. program:  {json.dumps(evidence)}")
    token = issue(PRIVATE_KEY.read_text(), name, evidence["measurement"], evidence["nonce"], known_programs())
    PASSES.mkdir(parents=True, exist_ok=True)
    (PASSES / f"{name}.jwt").write_text(token)
    print(f"3. verifier: I know you. Your pass: {token[:24]}...")
    print(json.dumps(jwt.decode(token, options={"verify_signature": False}), indent=4))
    found = check(token, PUBLIC_KEY.read_text(), name)
    print(f"4. guard:    genuine, fresh, and yours. Come in, {found.program}. (measured by: {found.root})")


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["keys"]:
            keys()
        case ["learn", name, path]:
            learn(name, path)
        case ["practice", name, path]:
            try:
                practice(name, path)
            except NotProven as error:
                raise SystemExit(f"NO: {error}") from None
        case _:
            raise SystemExit(__doc__)
