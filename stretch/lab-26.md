# Lab 26 stretch: a smaller bucket for expensive tools

In `src/larkspur/security/ratelimit.py`, a request may cost more than one token. First the script: replace its
two lines about `allowed` with

```lua
local price = tonumber(ARGV[3])
local allowed = tokens >= price
if allowed then tokens = tokens - price end
```

Then a price list above `class Buckets`, and `take` passes the price on:

```python
PRICES = {"index_room": 5, "start_indexing": 5}  # everything else costs 1
```

```python
    async def take(self, caller: str, price: int = 1) -> tuple[bool, float]:
```

```python
                allowed, left = await self.script(keys=[f"rl:{caller}"], args=[self.burst, self.rate, price])
```

Finally, `RateLimit` reads the tool's name from the `Mcp-Name` header, without opening the message:

```python
        price = PRICES.get(Headers(scope=scope).get("Mcp-Name", ""), 1)
        allowed, left = await self.buckets.take(f"{who.client_id}:{who.subject}", price)
```

`Headers` comes from `starlette.datastructures`, like `MutableHeaders`. And the wait at the end is now
`math.ceil((price - left) / self.buckets.rate)`.

Can a caller cheat by writing another name into the header? The MCP server compares the header with the message
and refuses the request if they differ. So the name can be trusted.
