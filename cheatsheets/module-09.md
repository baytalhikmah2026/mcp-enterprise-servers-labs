# Module 9 Cheat Sheet: Specialized Industry Implementations

[![A small town seen from above. In the back row stand a house with prices in the window, a clinic, a town hall with an open book, a house with contracts, and a research house with a red post box. In front are a night watchman's hut with a lantern, a market stall, a factory hall with a dial and letters, and a gatehouse with a sealed suitcase. A yellow van drives on the road.](maps/module-09.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-09.html)

In Module 9, the specialists moved in. 🏘️ A trader, a doctor, a lawyer, a night guard, a warehouse, a factory hall: each one got a house of their own, with their own words and one clear line that nobody crosses. And in the town hall lies a book that knows every address. [Open the interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-09.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The town hall with the open book | Address book | Knows every kind of address, whose it is and which server opens it. A test compares the book with the code. | Lab 90 |
| 2 | The house with the prices | Market wire | Fetches prices with a key that costs money. Everybody sees the prices, and nobody ever sees the key. | Lab 81 |
| 3 | The clinic with the curtain | FHIR trials | Tells you how the study is going, for groups only. Fewer than five people, and there's no exact number. | Lab 82 |
| 4 | The house with the page and the magnifying glass | Contracts | Finds the clause, with its page and a fingerprint of the file. And it says which pages it couldn't read. | Lab 83 |
| 5 | The library with the red post box | Research | Searches public papers. Before the words leave the house, code checks what they give away. | Lab 89 |
| 6 | The night guard's hut with the lantern | SOC logs | Counts odd things in the logs and writes a report. It has two tools, and both only read. | Lab 84 |
| 7 | The stall with the last boxes | Inventory | Reserves in one step, and with an order key. So nothing is promised twice, and nothing is ordered twice. | Lab 85 |
| 8 | Hall 2 with its dial, its button and its letters | Plant and edge | Turns the cooling in small steps, and only when a person nods. If the line is dead, the diary goes on and the letters wait. | Labs 86 and 87 |
| 9 | The gatehouse with the suitcase | Sealed room | Starts the whole system without any internet, from a suitcase with a list and our seal. | Lab 88 |

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`.

| Command | What it does |
|---|---|
| `scripts/policy.sh reload` | The judge reads its rules again. Needed after every new tool |
| `uv run python -m larkspur.addresses` | The whole address book |
| `uv run python -m larkspur.addresses plc://halls/hall-2` | Who's behind this address? |
| `uv run python scripts/call_tool.py --server larkspur-inventory stock_levels` | What's free, how long it lasts, and what to order now |
| `uv run python scripts/call_tool.py --server larkspur-plant-control hall_climate hall=hall-2` | How warm is it in hall 2? The hall has to be running |
| `LARKSPUR_PURPOSE=valuation uv run python scripts/call_tool.py --server larkspur-contracts find_clause words="change of control"` | Finds a clause, with its page and a fingerprint |
| `uv run python scripts/night_watch.py halvenwick 2026-08-19 2>/dev/null` | The night guard's report. The numbers come from code |
| `docker compose -f infra/edge/compose.yaml logs --no-log-prefix --tail 6 office` | The last letters from the plant |
| `scripts/suitcase.sh pack` | Packs the suitcase for a room without internet, and seals it |
| `scripts/suitcase.sh check` | Is the seal ours, and is everything as we've packed it? |
| `docker compose -f infra/compose/compose.yaml --profile "*" stop` | Sends everything to sleep. Your data stays |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Credential proxy | A program that uses a key for others and never shows it |
| Stale | Too old to work with. Show it, but say so |
| FHIR, study arm | Health data as JSON / the group somebody is in: drug or placebo |
| Text layer | The part of a PDF that a program can read. A scan has none |
| SIEM, SOC | The place where the logs are collected / the team that watches them |
| Race condition, idempotent | The result depends on who's faster / twice has the same effect as once |
| Modbus, register | An old language of machines / a drawer with one whole number |
| Edge, store and forward | Close to where the data is made / write it down first, send it later |
| Air gap, out of band | No connection at all / by another way, such as the key for our seal |
| Outgoing check | Looks at what leaves the house, a search for example |
| Scheme, resource template | The part before `://` / an address with gaps: `stock://levels/{item}` |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `your role doesn't include this tool` | The judge hasn't read the new rules yet, or it really isn't your job | `scripts/policy.sh reload`, then look at your side and your role (Lab 81) |
| `there are no prices yet; the price vendor can't be reached` | The practice vendor is asleep | `uv run larkspur-market-feed` in a second terminal (Lab 81) |
| `nobody said yes (cancel)` | There was no keyboard, or nobody answered | Start it in a terminal of your own (Lab 85) |
| `the controller doesn't answer` | Hall 2 isn't running | `uv run larkspur-hall-2` in a second terminal (Lab 86) |
| `Stop: something is here that nobody has packed` | Often it's only a file from your file manager, such as `.DS_Store` | Look at the file that it names. Delete it if you know it (Lab 88) |
| `not on the map, so nobody gets in` | A capital letter, a space or a slash in the wrong place, or the label is missing | Compare the address with the example in the book (Lab 90) |

## 💼 Interview questions

1. **"How do you give an AI access to a paid data feed?"** "Through one server that holds the key and hands out only the data. No agent ever sees the key, and a test looks for it in the answers and in the logs." (Lab 81)
2. **"Your agent repeats a call after a timeout. Does it order twice?"** "Not if the tool asks the caller for an order key. The database then decides in one step, and a second try with the same key only gets the answer to the first." (Lab 85)
3. **"Would you let an AI control a machine?"** "It suggests, a person confirms, and it takes small steps. And the controller has limits of its own, because I assume that my server can fail." (Lab 86)
4. **"Isn't a checksum enough to protect a delivery?"** "Only against accidents. A thief simply calculates a new one. So we sign the list, and the key to check it arrives by another way." (Lab 88)

## 🏘️ What you built, lab by lab

| Lab | What you added |
|---|---|
| 81 | Prices for everybody, the key for nobody |
| 82 | A study in groups, not in names |
| 83 | The clause, the page and the fingerprint |
| 84 | A night guard who only reads |
| 85 | One step, one order |
| 86 | A cooling knob with three brakes |
| 87 | A server that works without a line |
| 88 | A suitcase with a seal |
| 89 | A search that gives nothing away |
| 90 | Milestone: the address book, Phase 9 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `src/larkspur/servers/` | Eight new servers, one for each trade |
| `src/larkspur/stores/` | The way to each source: market, FHIR, Loki, stock, hall, papers |
| `src/larkspur/edge/` | Diary, keeper and office for the plant |
| `src/larkspur/security/outgoing.py` | What may leave the house in a search |
| `infra/edge/, infra/room/` | The plant with its line, and the sealed room |
| `infra/mcp/addresses.toml` | The address book |
| `deal-log/` | 09-specialists.md, the Phase 9 report |

Fell behind, or something got tangled? No stress: [snapshot lab-90 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-90).

## 👉 Next: Module 10, Sovereign Deployment & The Capstone

Eight trades live in one town now, and they all follow the same rules. In Module 10, the town becomes a world: several regions, more than one tower, and a red team that seriously tries to get in. It starts with Lab 91. See you there 👋
