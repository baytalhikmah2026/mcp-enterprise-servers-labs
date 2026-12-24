"""larkspur-sealed-desk: works with files that no person may see, and gives out only the result.

It runs inside Gramine (infra/gramine), and it needs a pass (scripts/attest.sh) to open the files:
      docker compose -f infra/compose/compose.yaml --profile sealed up -d
"""
import csv
import io
import logging

from mcp.server import MCPServer
from mcp.server.auth.provider import TokenVerifier
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from larkspur import __version__
from larkspur.lake import Lake
from larkspur.middleware import record_requests
from larkspur.security.auth import token_rules
from larkspur.security.gate import Gate
from larkspur.settings import Settings

log = logging.getLogger(__name__)
LIST = "s3://deal-files/sealed/customers/{company}.csv"
TOO_FEW = 3  # with fewer than this, a number alone could give a customer away


class Overlap(BaseModel):
    """What may leave the room."""

    quillon_customers: int
    halvenwick_customers: int
    in_common: int | None = Field(description="empty: fewer than 3, and we don't say how many")
    share_of_quillon_sales: float | None = Field(description="percent of Quillon's sales that go to customers of both")
    share_of_halvenwick_sales: float | None = Field(description="the same for Halvenwick")


def sales_by_customer(file: bytes) -> dict[str, float]:
    """Customer numbers are the same in both lists. Names stay where they are: we don't need them."""
    sales: dict[str, float] = {}
    for row in csv.DictReader(io.StringIO(file.decode())):
        sales[row["number"]] = sales.get(row["number"], 0) + float(row["price"]) * int(row["units"])
    return sales


def compare(quillon: dict[str, float], halvenwick: dict[str, float]) -> Overlap:
    both = quillon.keys() & halvenwick.keys()

    def share(sales: dict[str, float]) -> float | None:
        return round(100 * sum(sales[one] for one in both) / sum(sales.values()), 1) if len(both) >= TOO_FEW else None

    return Overlap(
        quillon_customers=len(quillon), halvenwick_customers=len(halvenwick),
        in_common=len(both) if len(both) >= TOO_FEW else None,
        share_of_quillon_sales=share(quillon), share_of_halvenwick_sales=share(halvenwick),
    )


def build_server(settings: Settings | None = None, verifier: TokenVerifier | None = None, lake=None) -> MCPServer:
    """Create the desk. Tests bring a lake of their own."""
    settings = settings or Settings()
    lake = lake or Lake(settings)
    mcp = MCPServer(
        "larkspur-sealed-desk",
        version=__version__,
        instructions="Answers questions about sealed files. The files themselves never come out.",
        middleware=[record_requests, Gate(settings, "sealed-desk")],
        log_level=None,
        token_verifier=verifier,
        auth=token_rules(settings, "sealed-desk:read") if verifier else None,
    )

    @mcp.tool(annotations=ToolAnnotations(read_only_hint=True, open_world_hint=False))
    async def shared_customers() -> Overlap:
        """How many customers Quillon and Halvenwick have in common, and how much of their sales depends on them."""
        lists = [sales_by_customer(await lake.fetch("blobs", LIST.format(company=one))) for one in ("quillon", "halvenwick")]
        log.info("shared_customers: compared two lists")
        return compare(*lists)

    return mcp
