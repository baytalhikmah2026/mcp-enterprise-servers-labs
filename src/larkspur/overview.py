"""One picture of a company, put together from several sources. GraphQL is the order form: you get what you tick."""
import logging
from collections.abc import Awaitable
from dataclasses import dataclass
from typing import Literal, Protocol

import strawberry
from strawberry.dataloader import DataLoader
from strawberry.extensions import DisableIntrospection, MaxAliasesLimiter, MaxTokensLimiter, QueryDepthLimiter
from strawberry.types import Info

log = logging.getLogger(__name__)
Topic = Literal["cash", "revenue", "batches", "files", "suppliers"]


class Sources(Protocol):
    """Where the facts come from. Every question carries the side of the caller."""

    async def figures(self, side: str, company: str, item: str) -> list[dict]: ...

    async def batches(self, side: str, company: str) -> list[dict]: ...

    async def deliveries_of(self, side: str, batches: list[str]) -> list[dict]: ...

    async def files(self, side: str, company: str) -> list[dict]: ...

    async def suppliers(self, side: str, company: str) -> list[str]: ...


@dataclass
class Order:
    """What belongs to one single request: who asks, and a loader that must never be shared with another caller."""

    sources: Sources
    side: str

    def __post_init__(self) -> None:
        self.deliveries = DataLoader(load_fn=self.load_deliveries)

    async def load_deliveries(self, batches: list[str]) -> list[list[dict]]:
        """Called once, with all the batches that anybody asked for in this request."""
        rows = await self.sources.deliveries_of(self.side, batches)
        return [[row for row in rows if row["batch"] == batch] for batch in batches]


@strawberry.type
class Quarter:
    period: str
    amount: float
    currency: str


@strawberry.type
class Delivery:
    customer: str
    country: str
    pumps: int


@strawberry.type
class File:
    key: str
    size: int


@strawberry.type
class Batch:
    batch: str
    supplier: str
    status: str
    owner: strawberry.Private[str]

    @strawberry.field
    async def deliveries(self, info: Info[Order]) -> list[Delivery]:
        rows = await info.context.deliveries.load(self.batch)
        return [Delivery(customer=row["customer"], country=row["country"], pumps=row["pumps"]) for row in rows]

    @strawberry.field
    def company(self) -> "Company":
        return Company(name=self.owner)


@strawberry.type
class Company:
    name: str

    @strawberry.field
    async def figures(self, info: Info[Order], item: str) -> list[Quarter] | None:
        rows = await info.context.sources.figures(info.context.side, self.name, item)
        return [Quarter(**row) for row in rows]

    @strawberry.field
    async def batches(self, info: Info[Order]) -> list[Batch] | None:
        rows = await info.context.sources.batches(info.context.side, self.name)
        return [Batch(batch=r["batch"], supplier=r["supplier"], status=r["status"], owner=self.name) for r in rows]

    @strawberry.field
    async def files(self, info: Info[Order]) -> list[File] | None:
        rows = await info.context.sources.files(info.context.side, self.name)
        return [File(key=row["key"], size=row["size"]) for row in rows]

    @strawberry.field
    async def suppliers(self, info: Info[Order]) -> list[str] | None:
        return await info.context.sources.suppliers(info.context.side, self.name)


@strawberry.type
class Query:
    @strawberry.field
    def company(self, name: str) -> Company:
        return Company(name=name)


schema = strawberry.Schema(
    query=Query,
    extensions=[  # an order form has to end somewhere
        lambda: QueryDepthLimiter(max_depth=5),
        lambda: MaxAliasesLimiter(max_alias_count=10),
        lambda: MaxTokensLimiter(max_token_count=400),
        DisableIntrospection,
    ],
)

# One prepared piece of the form per topic. The caller ticks topics; nobody writes GraphQL.
FRAGMENTS: dict[Topic, str] = {
    "cash": 'cash: figures(item: "cash") { period amount currency }',
    "revenue": 'revenue: figures(item: "revenue") { period amount currency }',
    "batches": "batches { batch supplier status deliveries { customer pumps } }",
    "files": "files { key size }",
    "suppliers": "suppliers",
}


def order_form(topics: list[Topic]) -> str:
    """Put the pieces together: one named fragment per topic, and a query that uses them."""
    names = {topic: topic.capitalize() for topic in dict.fromkeys(topics)}
    fragments = "\n".join(f"fragment {name} on Company {{ {FRAGMENTS[topic]} }}" for topic, name in names.items())
    wanted = " ".join(f"...{name}" for name in names.values())
    return f"query Overview($name: String!) {{ company(name: $name) {{ name {wanted} }} }}\n{fragments}"


async def overview(sources: Sources, side: str, company: str, topics: list[Topic]) -> dict:
    """The ticked topics of one company. A source that is asleep costs us its topic, and not the whole answer."""
    answer: Awaitable = schema.execute(
        order_form(topics), variable_values={"name": company}, context_value=Order(sources, side)
    )
    result = await answer
    missing = sorted({str(error.path[1]) for error in result.errors or [] if error.path and len(error.path) > 1})
    if result.errors:
        log.warning("overview of %s: %s", company, "; ".join(str(error.original_error or error) for error in result.errors))
    return (result.data or {}).get("company", {}) | ({"not_available": missing} if missing else {})
