"""The verifier: asks a fresh question, checks what the chip has signed, and hands out a pass.

It runs in a container of its own, without a network, and it's the only one that sees the private key:
  python -m larkspur.security.verifier challenge                   a random number, good for one answer
  python -m larkspur.security.verifier appraise <program> <nonce>  check the evidence and write the pass
"""
import hashlib
import re
import secrets
import subprocess
import sys
import time
from pathlib import Path

from larkspur.security.attestation import NotProven, issue, known_programs

EVIDENCE, QUESTIONS, KEY = Path("/evidence"), Path("/questions"), Path("/run/verifier.key")
CHIP = Path("infra/attestation/chip.pem")  # the chip that we trust, because somebody has carried its key over by hand
PATIENCE = 60  # seconds: whoever takes longer has to ask for a new question


def challenge(questions: Path = QUESTIONS) -> str:
    nonce = secrets.token_hex(16)
    (questions / nonce).touch()
    return nonce


def the_open_question(nonce: str, questions: Path = QUESTIONS) -> str:
    """Every question can be answered once, and only for a short time. Asking for it takes it away."""
    question = questions / nonce
    if not re.fullmatch(r"[0-9a-f]{32}", nonce) or not question.is_file():
        raise NotProven("this answers a question that I haven't asked, or one that has been answered already")
    age = time.time() - question.stat().st_mtime
    question.unlink()
    if age > PATIENCE:
        raise NotProven("too slow: this question is no longer open")
    return nonce


def register(evidence: Path, nonce: str, chip: Path = CHIP) -> str:
    """What the chip's register held, if the signature is genuine and answers our question."""
    files = [str(evidence / f"quote.{part}") for part in ("msg", "sig", "pcrs")]
    command = ["tpm2_checkquote", "-u", str(chip), "-m", files[0], "-s", files[1], "-f", files[2], "-g", "sha256", "-q", nonce]
    done = subprocess.run(command, capture_output=True, text=True, timeout=20)
    found = re.search(r"^\s+16\s*: 0x([0-9A-F]{64})$", done.stdout, re.MULTILINE)
    if done.returncode or not found:
        raise NotProven("our chip hasn't signed this")
    return found[1].lower()


def after(fingerprint: str) -> str:
    """What the register must hold after it has taken in this fingerprint: a chip never sets a value, it mixes it in."""
    return hashlib.sha256(bytes(32) + bytes.fromhex(fingerprint)).hexdigest()


def appraise(program: str, nonce: str, private_key: str, evidence: Path = EVIDENCE, questions: Path = QUESTIONS) -> str:
    held, known = register(evidence, the_open_question(nonce, questions)), known_programs()
    if program in known and held != after(known[program]):
        raise NotProven(f"the chip has seen another program, not the {program} that we know")
    return issue(private_key, program, known.get(program, ""), nonce, known)


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["challenge"]:
            print(challenge())
        case ["appraise", program, nonce]:
            try:
                (EVIDENCE / f"{program}.jwt").write_text(appraise(program, nonce, KEY.read_text()))
            except NotProven as error:
                (EVIDENCE / f"{program}.jwt").unlink(missing_ok=True)  # an old pass doesn't stay behind, either
                raise SystemExit(f"NO: {error}") from None
            print(f"a pass for {program}, good for five minutes")
        case _:
            raise SystemExit(__doc__)
