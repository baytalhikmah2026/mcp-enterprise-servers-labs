# Lab 36 stretch: how are these two connected?

In `src/larkspur/stores/graph.py`:

```python
CONNECTION = """
MATCH (a:Thing), (b:Thing)
WHERE toLower(a.name) = toLower($one) AND toLower(b.name) = toLower($other)
MATCH path = shortestPath((a)-[*..8]-(b))
WHERE all(line IN relationships(path) WHERE line.side IN $sides)
RETURN [thing IN nodes(path) | thing.name] AS chain
"""
```

Look at the middle: `-[*..8]-` has no arrowhead. A connection may run up to a common customer and down again.

```python
    async def connection(self, side: str, one: str, other: str) -> list[list[str]]:
        return [row["chain"] for row in await self.ask(CONNECTION, side, one=one, other=other)]
```

In `src/larkspur/servers/graph.py`:

```python
    @mcp.tool(annotations=READ_ONLY)
    async def connection_between(one: Name, other: Name) -> list[str]:
        """The shortest chain that connects two names, in any direction."""
        async with graph_database():
            chains = await store.connection(caller_side(settings), one, other)
        return [" – ".join(chain) for chain in chains]
```

```bash
uv run python scripts/call_tool.py --server larkspur-graph connection_between one="Brightwater Glass" other="Corvane Valves" 2>/dev/null
```

The glass maker and the valve maker meet at a customer: glass, vial, QB-17, **Rueda Hospital Group**, infusion pump,
pressure valve, valves. As Quillon, the answer is an empty list, because half of that chain belongs to Halvenwick.
