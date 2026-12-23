# Lab 62 stretch: who is missing?

In `src/larkspur/client/chain.py`, move the class `Delivery` above `Suspect`, and give `Suspect` one more field:

```python
    deliveries: list[Delivery]
```

In `follow_recall`, the last check becomes:

```python
    if sum(pumps.values()) != suspect.pumps_delivered:  # two ways to the same number: they have to agree
        unknown = sorted({one.customer for one in suspect.deliveries} - set(pumps))
        raise ChainStopped(
            f"the batch report says {suspect.pumps_delivered} pumps, the customers together {sum(pumps.values())}"
            f"; not in the supply chain: {', '.join(unknown) or 'nobody'}"
        )
```

```bash
uv run larkspur-recall HV-0398 2>/dev/null
```

```text
Stopped: the batch report says 155 pumps, the customers together 110; not in the supply chain: O'Hara Infusion Center
```

"Nobody" can happen, too: then every customer is known, but the numbers of one of them differ. That's another kind of problem, and
it needs another person to look at it.

The right fix for this one isn't in our code, by the way. Somebody has to add the customer to `infra/neo4j/supply-chain.cypher`.
A program that finds a gap in the data shouldn't fill it in by itself.
