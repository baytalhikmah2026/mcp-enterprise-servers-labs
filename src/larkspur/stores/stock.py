"""Halvenwick's warehouse in Postgres. Two people never get the same pump, and the same order never counts twice."""
from datetime import datetime

import psycopg
from psycopg.rows import dict_row

from larkspur.security.vault import DatabaseLogins
from larkspur.settings import Settings

# Everything that a person would work out with a pocket calculator is worked out here. The average is from the last 30 days
# in the table, not from the last 30 days of the calendar, because our story takes place in August.
LEVELS = """
    WITH pace AS (
        SELECT item, sum(pieces) / 30.0 AS a_day FROM stock.sold
        WHERE sold_on > (SELECT max(sold_on) FROM stock.sold) - 30 GROUP BY item
    )
    SELECT item, about, on_hand - reserved AS free, reserved, lead_days, round(a_day, 1) AS a_day,
           floor((on_hand - reserved) / a_day)::int AS days_left,
           (on_hand - reserved) / a_day < lead_days AS order_now, now() AS as_of
    FROM stock.items JOIN pace USING (item) ORDER BY item
"""
FREE = "SELECT on_hand - reserved AS free FROM stock.items WHERE item = %(item)s"
KNOWN = "SELECT item, clinic, pieces, ordered_at FROM stock.orders WHERE order_key = %(order_key)s"
NOTE = """
    INSERT INTO stock.orders (order_key, item, clinic, pieces, ordered_by)
    VALUES (%(order_key)s, %(item)s, %(clinic)s, %(pieces)s, %(who)s)
    ON CONFLICT (order_key) DO NOTHING RETURNING ordered_at
"""
# Look and take in one step. Between "is there enough?" and "then it's mine", there's no gap for anybody else.
TAKE = """
    UPDATE stock.items SET reserved = reserved + %(pieces)s
    WHERE item = %(item)s AND on_hand - reserved >= %(pieces)s RETURNING on_hand - reserved AS free
"""


class NotEnough(Exception):
    """Fewer are free than somebody wants."""


class OtherOrder(Exception):
    """This key already belongs to a different order."""


class StockStore:
    def __init__(self, settings: Settings) -> None:
        self.address = settings.postgres_url
        ours = {"vault_role_id": settings.inventory_role_id, "vault_secret_id": settings.inventory_secret_id}
        self.logins = DatabaseLogins(settings.model_copy(update=ours), role="stock-keeper")

    async def open(self) -> psycopg.AsyncConnection:
        user, password = await self.logins.current()
        return await psycopg.AsyncConnection.connect(
            self.address, user=user, password=password, row_factory=dict_row, options="-c statement_timeout=5000"
        )

    async def levels(self) -> list[dict]:
        async with await self.open() as connection:
            return await (await connection.execute(LEVELS)).fetchall()

    async def free(self, item: str) -> int:
        async with await self.open() as connection:
            return (await (await connection.execute(FREE, {"item": item})).fetchone())["free"]

    async def known(self, order: dict) -> datetime | None:
        """When exactly this order came in earlier, or None if it's new."""
        async with await self.open() as connection:
            return await self.same(connection, order)

    async def same(self, connection: psycopg.AsyncConnection, order: dict) -> datetime | None:
        row = await (await connection.execute(KNOWN, order)).fetchone()
        if row and any(row[name] != order[name] for name in ("item", "clinic", "pieces")):
            raise OtherOrder(order["order_key"])
        return row["ordered_at"] if row else None

    async def reserve(self, order: dict) -> tuple[datetime, bool]:
        """Note the order and take the pieces: both, or neither. Returns when it was ordered, and whether that was just now."""
        async with await self.open() as connection:  # one transaction; any exception undoes all of it
            noted = await (await connection.execute(NOTE, order)).fetchone()
            if noted is None:
                return await self.same(connection, order), False
            if await (await connection.execute(TAKE, order)).fetchone() is None:
                raise NotEnough(order["item"])
            return noted["ordered_at"], True
