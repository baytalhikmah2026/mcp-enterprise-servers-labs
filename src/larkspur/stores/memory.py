"""What the assistant remembers, in Postgres. The database itself keeps the owners apart."""
from datetime import datetime, timedelta

import psycopg
from psycopg.rows import dict_row

from larkspur.security.vault import DatabaseLogins
from larkspur.settings import Settings

# One step, even if two runs save at the same moment: a new topic is added, an old one is replaced.
SAVE = """
    INSERT INTO memory.items (owner, topic, text, source, run_id, expires_at)
    VALUES (current_setting('app.owner'), %(topic)s, %(text)s, %(source)s, %(run_id)s, now() + %(keep)s)
    ON CONFLICT (owner, topic) DO UPDATE SET
        text = excluded.text, source = excluded.source, run_id = excluded.run_id,
        updated_at = now(), expires_at = excluded.expires_at
    RETURNING expires_at
"""
READ = "SELECT topic, text, source, updated_at, expires_at FROM memory.items WHERE topic = %(topic)s AND expires_at > now()"
TOPICS = "SELECT topic, updated_at FROM memory.items WHERE expires_at > now() ORDER BY topic"
FORGET = "DELETE FROM memory.items WHERE topic = %(topic)s RETURNING topic"


class MemoryStore:
    def __init__(self, settings: Settings) -> None:
        self.address = settings.postgres_url
        ours = {"vault_role_id": settings.memory_role_id, "vault_secret_id": settings.memory_secret_id}
        self.logins = DatabaseLogins(settings.model_copy(update=ours), role="memory-writer")

    async def ask(self, owner: str, question: str, **values: object) -> list[dict]:
        """One question, as one owner, over a connection of its own. People don't remember things a hundred times a second."""
        user, password = await self.logins.current()
        try:
            async with await psycopg.AsyncConnection.connect(
                self.address, user=user, password=password, row_factory=dict_row, options="-c statement_timeout=5000"
            ) as connection:
                await connection.execute("SELECT set_config('app.owner', %s, true)", (owner,))
                answer = await connection.execute(question, values)
                return await answer.fetchall() if answer.description else []
        except psycopg.Error:
            self.logins.forget()  # perhaps the login has ended; the next question gets a new one
            raise

    async def save(self, owner: str, topic: str, text: str, source: str, run_id: str | None, keep: timedelta) -> datetime:
        await self.ask(owner, "SELECT memory.tidy_up()")
        rows = await self.ask(owner, SAVE, topic=topic, text=text, source=source, run_id=run_id, keep=keep)
        return rows[0]["expires_at"]

    async def read(self, owner: str, topic: str) -> dict | None:
        rows = await self.ask(owner, READ, topic=topic)
        return rows[0] if rows else None

    async def topics(self, owner: str) -> list[dict]:
        return await self.ask(owner, TOPICS)

    async def forget(self, owner: str, topic: str) -> bool:
        return bool(await self.ask(owner, FORGET, topic=topic))
