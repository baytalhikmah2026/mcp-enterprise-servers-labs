"""The audit's own test: does the list point to real attacks? And does nothing secret stand in what a model reads?"""
import re
import tomllib
from importlib import import_module
from pathlib import Path

import pytest
from pydantic import SecretStr
from test_addresses import SERVERS

from larkspur.settings import Settings

RISKS = tomllib.loads(Path("compliance/risks.toml").read_text(encoding="utf-8"))["risks"]
# What keys look like: a private key, a token, or a long row of letters and digits without any sense
KEY_LIKE = re.compile(r"BEGIN [A-Z ]*PRIVATE KEY|eyJ[\w-]{20,}|\b(?=\w*\d)(?=\w*[a-zA-Z])[A-Za-z0-9+/]{32,}\b")


def test_all_ten_are_on_the_list_and_none_is_without_a_gap():
    assert [risk["id"] for risk in RISKS[:10]] == [f"LLM{number:02}" for number in range(1, 11)]
    assert all(risk["tests"] and risk["gap"] for risk in RISKS)


@pytest.mark.parametrize("wanted", sorted({test for risk in RISKS for test in risk["tests"]}))
def test_every_attack_on_the_list_exists(wanted):
    """Somebody renames a test, and the audit quietly tries one attack less. Not with us."""
    file, _, name = wanted.partition("::")
    assert re.search(rf"def {name or 'test_'}", Path(file).read_text(encoding="utf-8"))


@pytest.mark.anyio
async def test_no_secret_stands_in_what_a_model_reads(settings):
    """Instructions, tools and their fields go to the model with every question. So we read all of them."""
    secrets = {name for name, field in Settings.model_fields.items() if field.annotation is SecretStr}
    planted = settings.model_copy(update={name: SecretStr(f"planted-{name}-{'x' * 32}") for name in secrets - {"notes_key", "notes_key_old"}})
    for name in SERVERS:
        server = import_module(f"larkspur.servers.{name}").build_server(planted)
        text = f"{server.instructions} " + " ".join(tool.model_dump_json() for tool in await server.list_tools())
        assert "planted-" not in text and not KEY_LIKE.search(text), name
