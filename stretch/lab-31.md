# Lab 31 stretch: the biggest deliveries first

The order of rows can't be a parameter. `ORDER BY %s` would sort by the *text* you send, the same for every row,
which means not at all. So the choice picks one of our own sentences.

In `src/larkspur/stores/finance.py`:

```python
ORDERS = {"date": "delivered_on", "pumps": "pumps DESC"}
CUSTOMER_SORTED = {
    order: CUSTOMER.replace("ORDER BY delivered_on", f"ORDER BY {column}") for order, column in ORDERS.items()
}
```

```python
    async def customer(self, name: str, order: str = "date") -> list[dict]:
        return await self.rows(CUSTOMER_SORTED[order], name)
```

The f-string is fine here: `column` comes from our own list, never from a caller. An `order` that isn't in the list
ends in a `KeyError` before any SQL exists.

In `src/larkspur/servers/finance.py`, the tool gets one more argument and passes it on:

```python
        order: Annotated[Literal["date", "pumps"], Field(description="oldest first, or biggest first")] = "date",
```

```python
            found = await store.customer(customer, order)
```

Try it:

```bash
uv run python scripts/call_tool.py --server larkspur-finance customer_deliveries customer=Bellmere order=pumps
```

110 pumps now stand above 96. And `order=customer` is refused, because it isn't one of the two.
