"""The WAF's list of arguments has to grow with our tools and prompts."""
import re
from pathlib import Path

import pytest


@pytest.mark.anyio
async def test_the_waf_knows_every_argument(client):
    rules = Path("infra/waf/before-crs.conf").read_text(encoding="utf-8")
    known = set(re.search(r"arguments\\\.\(\?!\((.+?)\)", rules).group(1).split("|"))
    used = {name for tool in (await client.list_tools()).tools for name in tool.input_schema["properties"]}
    used |= {blank.name for prompt in (await client.list_prompts()).prompts for blank in prompt.arguments or []}
    assert used == known
