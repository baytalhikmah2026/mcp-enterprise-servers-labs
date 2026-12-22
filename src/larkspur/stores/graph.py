"""The supply chain as a graph: suppliers, parts, products and customers, and the lines between them."""
from neo4j import AsyncGraphDatabase, RoutingControl

from larkspur.settings import Settings
from larkspur.stores.vectors import visible

# Every chain from the beginning of a line to its end. A chain counts only if the caller may see all of it.
SUPPLIERS_OF = """
MATCH path = (:Supplier)-[:MAKES|GOES_INTO*1..6]->(end:Thing)
WHERE toLower(end.name) = toLower($name) AND all(line IN relationships(path) WHERE line.side IN $sides)
RETURN [thing IN nodes(path) | thing.name] AS chain
ORDER BY size(chain), chain LIMIT 50
"""
DEPENDS_ON = """
MATCH path = (start:Thing)-[:MAKES|GOES_INTO|DELIVERED_TO*1..6]->(end:Thing)
WHERE toLower(start.name) = toLower($name) AND all(line IN relationships(path) WHERE line.side IN $sides)
RETURN [thing IN nodes(path) | thing.name] AS chain
ORDER BY size(chain), chain LIMIT 50
"""
NAMES = "MATCH (thing:Thing) WHERE thing.side IN $sides RETURN thing.name AS name ORDER BY name"


class GraphStore:
    def __init__(self, settings: Settings) -> None:
        self.driver = AsyncGraphDatabase.driver(
            settings.neo4j_url,
            auth=("neo4j", settings.neo4j_password.get_secret_value()),
            connection_timeout=5,
            max_transaction_retry_time=5,  # then we say so, instead of trying for half a minute
        )

    async def ask(self, question: str, side: str, **values: str) -> list[dict]:
        """Run one of the questions above. Values travel next to the Cypher, never inside it."""
        records, _, _ = await self.driver.execute_query(
            question, values | {"sides": visible(side)}, routing_=RoutingControl.READ, database_="neo4j"
        )
        return [record.data() for record in records]

    async def suppliers_of(self, side: str, name: str) -> list[list[str]]:
        return [row["chain"] for row in await self.ask(SUPPLIERS_OF, side, name=name)]

    async def depends_on(self, side: str, name: str) -> list[list[str]]:
        return [row["chain"] for row in await self.ask(DEPENDS_ON, side, name=name)]

    async def names(self, side: str) -> list[str]:
        return [row["name"] for row in await self.ask(NAMES, side)]

    async def close(self) -> None:
        await self.driver.close()
