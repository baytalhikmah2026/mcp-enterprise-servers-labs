"""larkspur-recall: from a batch number to everyone who's affected, through two servers and without any AI.

Run:  uv run larkspur-recall HV-0417
"""
import argparse
import hashlib
import json
import logging
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

import anyio
from mcp import MCPError
from pydantic import BaseModel, Field, ValidationError

from larkspur.client.catalog import Catalog, NoSuchTool, load_servers, open_catalog
from larkspur.client.connection import result_text
from larkspur.middleware import RUN_ID
from larkspur.security.context import PURPOSE
from larkspur.settings import Settings

SERVERS = ["larkspur-finance", "larkspur-graph"]  # this chain needs these two, whoever else is on the team
# A name is one to five short words. A letter full of orders doesn't fit; a very short order still would.
Name = Annotated[str, Field(pattern=r"^\w[\w'&-]{0,24}( [\w&][\w'&-]{0,24}){0,4}$")]
Batch = Annotated[str, Field(pattern=r"^HV-\d{4}$")]


# What one step hands to the next. Everything else in an answer stays behind.
class Suspect(BaseModel):
    """From the batch report: what the graph server needs to go on."""

    batch: Batch
    part: Name
    supplier: Name
    status: str
    pumps_delivered: int = Field(ge=0)


class Paths(BaseModel):
    """From the supply chain: lines such as "a supplier → a part → a product → a customer"."""

    result: list[str]

    def ends(self) -> list[str]:
        """Who stands at the very end of a line: the customers. Everybody else also stands somewhere in the middle."""
        lines = [line.split(" → ") for line in self.result]
        middle = {name for line in lines for name in line[:-1]}
        return sorted({line[-1] for line in lines} - middle)


class Delivery(BaseModel):
    batch: Batch
    customer: Name
    pumps: int = Field(ge=0)


class Deliveries(BaseModel):
    """From the finance server: everything that one customer has received."""

    result: list[Delivery]


class Step(BaseModel):
    """One line of the run's diary. It keeps a fingerprint of the answer, not the answer."""

    server: str
    tool: str
    arguments: dict[str, str]
    answer: str
    at: datetime


class Recall(BaseModel):
    """The end of the chain: who's affected, and how we found out."""

    run_id: str
    batch: Batch
    part: str
    supplier: str
    status: str
    pumps: dict[str, int] = Field(description="customer: how many pumps with a part from this batch")
    total: int
    steps: list[Step]


class ChainStopped(Exception):
    """A step didn't work, or its answer isn't what the next step needs. We never guess the missing piece."""


class Chain:
    """Runs tools one after the other. Results go from server to server through this program, not through a model."""

    def __init__(self, team: Catalog, settings: Settings) -> None:
        self.team, self.settings = team, settings
        self.run_id = str(uuid4())
        self.steps: list[Step] = []

    async def step[Answer: BaseModel](self, tool: str, arguments: dict[str, str], into: type[Answer]) -> Answer:
        """Call one tool, and check that its answer has the shape that the next step expects."""
        where = f"step {len(self.steps) + 1}, {tool}"
        try:
            entry = self.team.find(tool)
        except NoSuchTool as reason:
            raise ChainStopped(f"{where}: {reason}") from None
        try:
            answer = await self.team.clients[entry.server].call_tool(
                entry.tool.name,
                arguments,
                read_timeout_seconds=self.settings.tool_timeout_seconds,
                meta={RUN_ID: self.run_id, PURPOSE: self.settings.purpose},
            )
        except (MCPError, RuntimeError) as error:  # it didn't come back, or not in the form that the server promises
            raise ChainStopped(f"{where}: {error}") from None
        if answer.is_error:
            raise ChainStopped(f"{where}: {result_text(answer)}")
        text = json.dumps(answer.structured_content, sort_keys=True).encode()
        self.steps.append(
            Step(
                server=entry.server, tool=entry.tool.name, arguments=arguments,
                answer=hashlib.sha256(text).hexdigest()[:12], at=datetime.now(UTC),
            )
        )
        try:
            return into.model_validate(answer.structured_content)
        except ValidationError as error:
            first = error.errors()[0]
            field = ".".join(str(part) for part in first["loc"])
            raise ChainStopped(f"{where}: {field} isn't what we expect, so we don't pass it on") from None


async def follow_recall(batch: str, team: Catalog, settings: Settings) -> Recall:
    """The batch, its supplier, everyone behind that supplier, and what each of them received."""
    chain = Chain(team, settings)
    suspect = await chain.step("batch_report", {"batch": batch}, Suspect)
    paths = await chain.step("what_depends_on", {"name": suspect.supplier}, Paths)
    pumps: dict[str, int] = {}
    for customer in paths.ends():
        received = await chain.step("customer_deliveries", {"customer": customer}, Deliveries)
        if number := sum(one.pumps for one in received.result if one.batch == suspect.batch):
            pumps[customer] = number
    if sum(pumps.values()) != suspect.pumps_delivered:  # two ways to the same number: they have to agree
        raise ChainStopped(
            f"the batch report says {suspect.pumps_delivered} pumps, the customers together {sum(pumps.values())}"
        )
    return Recall(
        run_id=chain.run_id, batch=suspect.batch, part=suspect.part, supplier=suspect.supplier, status=suspect.status,
        pumps=pumps, total=suspect.pumps_delivered, steps=chain.steps,
    )


async def run(batch: str, settings: Settings) -> int:
    async with open_catalog(load_servers(SERVERS), settings) as team:
        try:
            recall = await follow_recall(batch, team, settings)
        except ChainStopped as reason:
            print(f"Stopped: {reason}")
            return 1
    for number, step in enumerate(recall.steps, start=1):
        print(f"  {number}  {step.server:<8} {step.tool:<20} {', '.join(step.arguments.values()):<22} -> {step.answer}")
    print(f"\n{recall.batch}: {recall.part} from {recall.supplier}, {recall.status}")
    for customer, number in recall.pumps.items():
        print(f"  {number:>4}  {customer}")
    print(f"  {recall.total:>4}  pumps in all, counted two ways\nrun {recall.run_id}")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Who is affected by a batch of parts?")
    parser.add_argument("batch", help="for example HV-0417")
    logging.basicConfig(level=logging.ERROR)
    raise SystemExit(anyio.run(run, parser.parse_args().batch, Settings()))
