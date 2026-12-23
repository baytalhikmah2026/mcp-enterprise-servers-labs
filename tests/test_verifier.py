"""The verifier: its questions, and what it makes of a chip's answer. The chip itself is played here."""
import os
import time
from types import SimpleNamespace

import pytest
from test_attestation import PRIVATE, PUBLIC

from larkspur.security import verifier
from larkspur.security.attestation import NotProven, check, measure
from larkspur.security.verifier import after, appraise, challenge

NAME = "little-reader"


@pytest.fixture
def office(tmp_path, monkeypatch):
    """A verifier that knows one program, and a chip that has seen whatever the test says."""
    program = tmp_path / "reader.py"
    program.write_text("print(1)")
    chip = SimpleNamespace(saw=measure(program), signed=True)

    def checkquote(command, **_):
        assert command[0] == "tpm2_checkquote" and len(command[-1]) == 32  # our question goes to the check, too
        text = f"pcrs:\n  sha256:\n    16: 0x{after(chip.saw).upper()}\n"
        return SimpleNamespace(returncode=0 if chip.signed else 1, stdout=text)

    monkeypatch.setattr(verifier.subprocess, "run", checkquote)
    monkeypatch.setattr(verifier, "known_programs", lambda: {NAME: measure(program)})
    questions = tmp_path / "questions"
    questions.mkdir()
    chip.questions = questions
    chip.ask = lambda name=NAME, nonce=None: appraise(name, nonce or challenge(questions), PRIVATE, tmp_path, questions)
    return chip


def test_a_good_answer_gets_a_pass(office):
    assert check(office.ask(), PUBLIC, NAME).program == NAME


def test_another_program_gets_none(office):
    office.saw = "ab" * 32
    with pytest.raises(NotProven, match="seen another program"):
        office.ask()


def test_an_answer_that_our_chip_has_not_signed(office):
    office.signed = False
    with pytest.raises(NotProven, match="hasn't signed"):
        office.ask()


def test_a_stranger(office):
    with pytest.raises(NotProven, match="nobody has agreed"):
        office.ask("guest")


def test_every_question_counts_once(office):
    nonce = challenge(office.questions)
    office.ask(nonce=nonce)
    with pytest.raises(NotProven, match="answered already"):
        office.ask(nonce=nonce)
    for made_up in ("00" * 16, "../../etc", ""):
        with pytest.raises(NotProven, match="haven't asked"):
            verifier.the_open_question(made_up, office.questions)


def test_too_slow(office):
    nonce = challenge(office.questions)
    os.utime(office.questions / nonce, (time.time() - 61,) * 2)
    with pytest.raises(NotProven, match="too slow"):
        office.ask(nonce=nonce)
