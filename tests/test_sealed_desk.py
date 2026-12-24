"""The sealed desk: what goes in, what comes out, and who gets the files at all."""
import json

import pytest
from mcp import Client
from paper_judge import judge
from test_attestation import NONCE, PRIVATE, PUBLIC

from larkspur.security.attestation import issue
from larkspur.servers.sealed_desk import build_server, compare

DESK, FOLDER = "larkspur-sealed-desk", "s3://deal-files/sealed/"
LISTS = {
    "quillon": "number,customer,item,price,units\nC-1,Alba,vial,10,1\nC-2,Bree,vial,10,1\nC-3,Cord,vial,10,2\nC-9,Dunn,vial,10,4\n",
    "halvenwick": "number,customer,item,price,units\nC-1,Alba,pump,5,1\nC-1,Alba,tube,5,1\nC-2,Bree,pump,5,1\nC-3,Cord,pump,5,1\n",
}


class PaperLake:
    async def fetch(self, name, address):
        return LISTS[address.rsplit("/", 1)[-1].removesuffix(".csv")].encode()


@pytest.mark.anyio
async def test_only_figures_come_out(settings):
    async with Client(build_server(settings, lake=PaperLake())) as client:
        answer = await client.call_tool("shared_customers", {})
    assert answer.structured_content == {
        "quillon_customers": 4, "halvenwick_customers": 3, "in_common": 3,
        "share_of_quillon_sales": 50.0, "share_of_halvenwick_sales": 100.0,
    }
    assert "Alba" not in answer.model_dump_json() and "C-1" not in answer.model_dump_json()


def test_too_few_to_say():
    found = compare({"C-1": 1.0, "C-2": 1.0, "C-4": 1.0}, {"C-1": 1.0, "C-2": 1.0})
    assert found.in_common is None and found.share_of_quillon_sales is None


@pytest.fixture
def ask(tmp_path):
    """The judge's answer to: may this program open the sealed folder?"""
    for name in ("data.json", "pause.json"):
        (tmp_path / name).write_text(open(f"policies/{name}", encoding="utf-8").read())
    (tmp_path / "attestation.json").write_text(json.dumps({"attestation": {"key": PUBLIC}}))

    def question(client_id: str = DESK, proof: str = "", purpose: str = "antitrust-review") -> dict:
        subject = {
            "client_id": client_id, "side": "advisor", "roles": ["advisor-lead"], "purpose": purpose,
            "cleared_for": ["antitrust-review", "valuation"], "region": "inside",
        }
        asked = {"subject": subject, "tool": "", "places": [FOLDER], "environment": {"attestation": proof}}
        return judge(asked, tmp_path)

    return question


def test_the_sealed_folder_opens_only_for_the_right_program(ask):
    good = issue(PRIVATE, DESK, "a", NONCE, {DESK: "a"})
    assert ask(proof=good)["allow"]
    for refused in (ask(), ask(proof="made up"), ask("larkspur-agent", good), ask(proof=good, purpose="valuation")):
        assert not refused["allow"] and FOLDER not in refused["readable"]
    assert "fresh pass of its own" in ask("larkspur-agent", good)["reasons"][0]
