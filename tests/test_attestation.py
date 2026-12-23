"""The pass for programs: who gets one, and who gets in with one."""
import time

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec

from larkspur.security.attestation import MEASUREMENT, NotProven, check, issue, measure

NAME, NONCE = "little-reader", "00112233445566778899aabbccddeeff"


def pair() -> tuple[str, str]:
    key, pem = ec.generate_private_key(ec.SECP256R1()), serialization.Encoding.PEM
    private = key.private_bytes(pem, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    return private.decode(), key.public_key().public_bytes(pem, serialization.PublicFormat.SubjectPublicKeyInfo).decode()


PRIVATE, PUBLIC = pair()


@pytest.fixture
def program(tmp_path):
    (tmp_path / "reader.py").write_text("print(1)")
    return tmp_path


def test_the_way_of_an_honest_program(program):
    found = check(issue(PRIVATE, NAME, measure(program), NONCE, {NAME: measure(program)}), PUBLIC, NAME)
    assert (found.program, found.measurement, found.root) == (NAME, measure(program), "software")
    assert 0 < found.expires - time.time() <= 300


@pytest.mark.parametrize("change", ["other text", "other name", "one more file"])
def test_every_change_changes_the_fingerprint(program, change):
    before = measure(program)
    if change == "other text":
        (program / "reader.py").write_text("print(2)")
    elif change == "other name":
        (program / "reader.py").rename(program / "writer.py")
    else:
        (program / "extra.py").write_text("")
    assert measure(program) != before
    with pytest.raises(NotProven, match="fingerprint is different"):
        issue(PRIVATE, NAME, measure(program), NONCE, {NAME: before})


def test_a_stranger_gets_no_pass(program):
    with pytest.raises(NotProven, match="nobody has agreed"):
        issue(PRIVATE, "guest", measure(program), NONCE, {NAME: measure(program)})


def test_whose_pass_is_it():
    token = issue(PRIVATE, NAME, "a", NONCE, {NAME: "a"})
    with pytest.raises(NotProven, match="belongs to little-reader"):
        check(token, PUBLIC, "larkspur-agent")
    with pytest.raises(NotProven):
        check(token, pair()[1], NAME)  # signed by somebody else's verifier


@pytest.mark.parametrize("change", [{"exp": 1}, {"aud": "somewhere-else"}, {"iss": "me"}, {MEASUREMENT: None}])
def test_a_pass_that_does_not_count(change):
    claims = jwt.decode(issue(PRIVATE, NAME, "a", NONCE, {NAME: "a"}), options={"verify_signature": False}) | change
    claims = {name: value for name, value in claims.items() if value is not None}
    with pytest.raises(NotProven):
        check(jwt.encode(claims, PRIVATE, algorithm="ES256"), PUBLIC, NAME)
