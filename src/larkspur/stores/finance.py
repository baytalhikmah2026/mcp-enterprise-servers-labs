"""The finance database, asked through fixed questions. The AI chooses the values, never the SQL."""
from psycopg.conninfo import make_conninfo
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from larkspur.settings import Settings

FIGURES = """
    SELECT period, amount, currency FROM finance.figures
    WHERE company = %s AND item = %s ORDER BY period
"""
BATCH = "SELECT batch, part, supplier, plant, status FROM finance.batches WHERE batch = %s"
DELIVERIES = """
    SELECT batch, customer, country, pumps, delivered_on FROM finance.deliveries
    WHERE batch = %s ORDER BY delivered_on
"""
CUSTOMER = """
    SELECT batch, customer, country, pumps, delivered_on FROM finance.deliveries
    WHERE strpos(lower(customer), lower(%s)) > 0 ORDER BY delivered_on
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
        password = settings.finance_password.get_secret_value()
        self.pool = AsyncConnectionPool(
            make_conninfo(settings.postgres_url, password=password, options=LIMITS),
            open=False,  # the server opens it when it starts
            min_size=1,
            max_size=5,
            timeout=5,  # how long a caller waits for a free connection
            kwargs={"row_factory": dict_row},
        )

    async def __aenter__(self) -> "FinanceStore":
        await self.pool.open()
        return self

    async def __aexit__(self, *_) -> None:
        await self.pool.close()

    async def rows(self, question: str, *values: str) -> list[dict]:
        """Run one of the questions above. The values travel next to the SQL, never inside it."""
        async with self.pool.connection() as connection:
            answer = await connection.execute(question, values or None)
            return await answer.fetchall()

    async def figures(self, company: str, item: str) -> list[dict]:
        return await self.rows(FIGURES, company, item)

    async def batch(self, batch: str) -> dict | None:
        """One batch of parts, and who received pumps built with it."""
        found = await self.rows(BATCH, batch)
        return found[0] | {"deliveries": await self.rows(DELIVERIES, batch)} if found else None

    async def customer(self, name: str) -> list[dict]:
        return await self.rows(CUSTOMER, name)

    async def tables(self) -> list[dict]:
        return await self.rows(TABLES)
