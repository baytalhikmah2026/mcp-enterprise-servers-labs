"""The finance database, asked through fixed questions. The AI chooses the values, never the SQL."""
import logging

import psycopg
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from larkspur.metrics import POOL_IN_USE, POOL_WAITING
from larkspur.security.vault import DatabaseLogins
from larkspur.settings import Settings

log = logging.getLogger(__name__)

FIGURES = """
    SELECT period, amount, currency FROM finance.figures
    WHERE company = %s AND item = %s ORDER BY period
"""
BATCH = "SELECT batch, part, supplier, plant, status FROM finance.batches WHERE batch = %s"
DELIVERIES = """
    SELECT batch, customer, country, pumps, delivered_on FROM finance.deliveries
    WHERE batch = %s ORDER BY delivered_on
"""
BATCHES = "SELECT batch, part, supplier, plant, status FROM finance.batches WHERE side = %s ORDER BY batch"
DELIVERIES_OF_MANY = """
    SELECT batch, customer, country, pumps, delivered_on FROM finance.deliveries
    WHERE batch = ANY(%s) ORDER BY delivered_on
"""
CUSTOMER = """
    SELECT batch, customer, country, pumps, delivered_on FROM finance.deliveries
    WHERE strpos(lower(customer), lower(%s)) > 0 ORDER BY delivered_on
"""
CONTACTS = """
    SELECT person_id, customer, name, email, phone FROM finance.contacts
    WHERE strpos(lower(customer), lower(%s)) > 0 ORDER BY person_id
"""
# What may be known about the tables: only those that this login may read, with the comments from the schema.
TABLES = """
    SELECT table_name, column_name, data_type,
           obj_description(format('%I.%I', table_schema, table_name)::regclass) AS about_table,
           col_description(format('%I.%I', table_schema, table_name)::regclass, ordinal_position) AS about_column
    FROM information_schema.columns WHERE table_schema = 'finance' ORDER BY table_name, ordinal_position
"""
# Sent along with every sign-in: this connection only reads, and no question may take longer than 5 seconds.
LIMITS = "-c default_transaction_read_only=on -c statement_timeout=5000"


class FinanceStore:
    """A few open connections to Postgres, shared by all callers."""

    def __init__(self, settings: Settings) -> None:
        self.address = settings.postgres_url
        self.logins = DatabaseLogins(settings)
        self.pool = AsyncConnectionPool(
            self.sign_in,  # a function: the pool calls it for every new connection
            open=False,  # the server opens it when it starts
            min_size=1,
            max_size=5,
            timeout=5,  # how long a caller waits for a free connection
            max_lifetime=480,  # seconds: older than that, and it's replaced when it comes back
            kwargs={"row_factory": dict_row},
        )
        numbers = self.pool.get_stats
        POOL_IN_USE.labels("postgres").set_function(lambda: numbers()["pool_size"] - numbers()["pool_available"])
        POOL_WAITING.labels("postgres").set_function(lambda: numbers().get("requests_waiting", 0))

    async def sign_in(self) -> str:
        """Where the database is, and today's name and password for it."""
        user, password = await self.logins.current()
        return make_conninfo(self.address, user=user, password=password, options=LIMITS)

    async def __aenter__(self) -> "FinanceStore":
        await self.pool.open()
        return self

    async def __aexit__(self, *_) -> None:
        await self.pool.close()

    async def rows(self, side: str, question: str, *values: str | list[str]) -> list[dict]:
        """Run one of the questions above for a caller on this side. The values travel next to the SQL, never inside it."""
        try:
            return await self.ask(side, question, values)
        except psycopg.errors.InsufficientPrivilege:  # our login has ended
            await self.sign_in_again()
            return await self.ask(side, question, values)

    async def sign_in_again(self) -> None:
        """Get a new login, and replace every open connection."""
        log.warning("the database login doesn't count any more; asking for a new one")
        self.logins.forget()
        await self.pool.drain()

    async def ask(self, side: str, question: str, values: tuple) -> list[dict]:
        async with self.pool.connection() as connection:  # one transaction
            # "true" means: only until this transaction ends. The next caller on this connection starts with nothing.
            await connection.execute("SELECT set_config('app.side', %s, true)", (side,))
            answer = await connection.execute(question, values or None)
            return await answer.fetchall()

    async def figures(self, side: str, company: str, item: str) -> list[dict]:
        return await self.rows(side, FIGURES, company, item)

    async def batch(self, side: str, batch: str) -> dict | None:
        """One batch of parts, and who received pumps built with it."""
        found = await self.rows(side, BATCH, batch)
        return found[0] | {"deliveries": await self.rows(side, DELIVERIES, batch)} if found else None

    async def batches(self, side: str, company: str) -> list[dict]:
        return await self.rows(side, BATCHES, company)

    async def deliveries_of(self, side: str, batches: list[str]) -> list[dict]:
        """The deliveries of several batches, with a single question to the database."""
        return await self.rows(side, DELIVERIES_OF_MANY, batches)

    async def customer(self, side: str, name: str) -> list[dict]:
        return await self.rows(side, CUSTOMER, name)

    async def contacts(self, side: str, customer: str) -> list[dict]:
        return await self.rows(side, CONTACTS, customer)

    async def tables(self) -> list[dict]:
        found = await self.rows("", TABLES)  # the same for everybody
        if not found:  # a login that has ended sees no tables, and gets no error either
            await self.sign_in_again()
            found = await self.rows("", TABLES)
        return found
