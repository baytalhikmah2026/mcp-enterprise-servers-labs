# Lab 34 stretch: search in one document only

The document becomes one more part of the question, as the side did.

In `src/larkspur/stores/milvus.py`, `search` takes a `document` with an empty default:

```python
    async def search(self, side: str, vector: list[float], limit: int, document: str = "") -> list[Hit]:
        rule, values = "side in {sides}", {"sides": visible(side)}
        if document:
            rule += " and document == {document}"
            values["document"] = document
```

and hands `filter=rule, filter_params=values` to Milvus. The name travels as a value, never inside the filter text.

`MemoryStore` gets the same argument and one more condition:

```python
            if p.side in visible(side) and document in ("", p.document)
```

Pinecone's filter gets a second entry: `{"side": {"$in": visible(side)}, "document": {"$eq": document}}`. Don't forget the
signature in `VectorStore`, so the three stay alike.

The tool in `src/larkspur/servers/ip_library.py` gets the optional argument and passes it on:

```python
        document: Annotated[str, Field(max_length=200, description="search only here, for example quillon/qb22-dosing-study")] = "",
```

Two parts of the rule are joined with **and**. So asking for a Halvenwick document as Quillon finds nothing: the
document fits, the side doesn't.
