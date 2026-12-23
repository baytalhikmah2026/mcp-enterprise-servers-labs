"""Fetch the file behind a pointer and save it, so that a person can open it. Text comes to the screen.

Run from the project folder:  uv run python scripts/open_file.py s3://deal-files/halvenwick/inspections/HV-0417.pdf
                          uv run python scripts/open_file.py --server larkspur-dataroom-http job://<job_id>
"""
import argparse
import base64
from pathlib import Path

import anyio
from mcp import MCPError
from mcp.types import TextResourceContents

from larkspur.client.agent import connect, load_server
from larkspur.settings import Settings


async def main(server: str, uri: str) -> None:
    async with connect(load_server(server), Settings()) as client:
        try:
            [content] = (await client.read_resource(uri)).contents
        except MCPError as error:
            print(f"no file: {error}")
            return
    if isinstance(content, TextResourceContents):
        print(content.text)
        return
    target = Path("var/files") / uri.rsplit("/", 1)[-1]
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(base64.b64decode(content.blob))  # files travel inside JSON as letters
    print(f"{target}: {target.stat().st_size:,} bytes. Open it with any program you like.")


parser = argparse.ArgumentParser(description="Save the file behind a pointer.")
parser.add_argument("uri")
parser.add_argument("--server", default="larkspur-blobs")
args = parser.parse_args()
anyio.run(main, args.server, args.uri)
