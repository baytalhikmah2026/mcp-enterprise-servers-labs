"""The footnotes: a changed number, a changed answer or a missing line has to be noticed."""
import copy
import sys

import pytest

from larkspur.client.merger import Finding, fingerprint, work_out
from larkspur.security.audit import Logbook

sys.path.insert(0, "scripts")
from evidence import footnotes, lines_of  # noqa: E402

ANSWER = {"result": [{"period": "Q1", "amount": 50.0, "currency": "EUR"}, {"period": "Q2", "amount": 38.0, "currency": "EUR"}]}


@pytest.fixture
def run(tmp_path):
    """A small run: two answers and one no, each with its lines in two logbooks."""
    findings = [
        Finding(id="quillon-cash", tool="finance__quarterly_figures", arguments={"item": "cash"}, state="answered", answer=ANSWER, sha256=fingerprint(ANSWER)),
        Finding(id="corvane", tool="blobs__fetch_file", arguments={"key": "supply"}, state="answered", answer={"text": "hi"}, sha256=fingerprint({"text": "hi"})),
        Finding(id="same-customers", tool="blobs__fetch_file", arguments={"key": "sealed"}, state="denied", reason="this is sealed"),
    ]
    for finding, book in zip(findings, ("finance", "blobs-local", "blobs-local"), strict=True):
        allow = finding.state == "answered"
        Logbook(tmp_path, book).add({"event": "decision", "run_id": "r", "tool": finding.tool.split("__")[1], "arguments": sorted(finding.arguments), "allow": allow})
        Logbook(tmp_path, "merger-local").add({"event": "finding", "run_id": "r", "what": finding.id, "answer": finding.state, "sha256": finding.sha256})
    facts = work_out({finding.id: finding for finding in findings})
    page = {"run_id": "r", "findings": [finding.model_dump() for finding in findings], "facts": [fact.model_dump() for fact in facts]}
    return page, lines_of("r", tmp_path)


def test_every_fact_and_every_no_has_its_lines(run):
    notes = footnotes(*run)
    assert [(one["state"], one["server_line"]) for one in notes["proofs"]] == [("answered", 1), ("answered", 1), ("denied", 2)]
    assert notes["facts"][0]["value"] == "-12.0"


def test_a_prettier_number_has_no_proof(run):
    page, books = copy.deepcopy(run)
    page["facts"][0]["value"] = "12.0"
    with pytest.raises(LookupError, match="doesn't follow"):
        footnotes(page, books)


def test_an_answer_that_was_changed_later_has_no_proof(run):
    page, books = copy.deepcopy(run)
    page["findings"][0]["answer"]["result"][1]["amount"] = 60.0
    page["facts"][0]["value"] = "10.0"  # and they've even worked it out properly
    with pytest.raises(LookupError, match="changed after the run"):
        footnotes(page, books)


def test_without_the_servers_own_line_we_believe_nothing(run):
    page, books = run
    with pytest.raises(LookupError, match="knows nothing"):
        footnotes(page, books | {"finance": []})


def test_one_line_cant_prove_two_answers(run):
    """Somebody invents a second answer from the same tool. The server has only spoken once."""
    page, books = copy.deepcopy(run)
    page["findings"].append(page["findings"][0] | {"id": "quillon-profit"})
    ours = next(line for line in books["merger-local"] if line["what"] == "quillon-cash")
    books["merger-local"].append(ours | {"what": "quillon-profit"})
    with pytest.raises(LookupError, match="quillon-profit: the server finance knows nothing"):
        footnotes(page, books)
