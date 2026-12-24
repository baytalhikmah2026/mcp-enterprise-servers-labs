# Module 4 Cheat Sheet: Enterprise Data Integration

[![A trade fair hall seen from the front. In the middle of the front row stands a round information desk with a guard. Around it are six booths: a finance booth with a tall cabinet behind tinted glass and a small machine that makes keys, a book stall, a cloakroom with numbered tickets, a wall with a map of coloured lines, a radio on a table, and a shelf with labelled jars.](maps/module-04.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-04.html)

Module 4 opened the doors to the companies' real systems. 🎪 Picture a trade fair: every system has its own booth and its own way of answering, and one front desk knows them all. You ask once. The desk asks the booths, all at the same moment, and tells you honestly if one of them is closed. [Open the interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-04.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The front desk | Gateway | One guarded door, port 8107. It asks finance, research and files at once, with a new token for each, and names whoever didn't answer. | Lab 40 |
| 2 | The cabinet behind tinted glass | Finance database | Postgres with fixed questions. Row-level security shows each side only its own rows. The vault makes a login that lasts 15 minutes. | Labs 31 to 33 |
| 3 | The book stall | Vector search | Milvus finds passages by meaning, also when the words are different. Below a score of 0.6 it says nothing. | Lab 34 |
| 4 | The cloakroom | File store | Long texts come in parts. A PDF stays where it is, and you get a ticket: `s3://…` | Lab 35 |
| 5 | The map on the wall | Supply graph | Neo4j follows the lines from supplier to product. Two fixed questions beat free queries, 5 out of 5 against 0. | Lab 36 |
| 6 | The radio | Plant stream | Kafka keeps everything on tape. The server remembers the last events, and taps you on the shoulder at most once a second. | Lab 37 |
| 7 | The shelf with the jars | Cache | Popular answers, kept for a while. The caller's side is on every label. Without the shelf, everything still works. | Lab 39 |

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`.

| Command | What it does |
|---|---|
| `scripts/lake.sh` | Opens everything for the day: systems, vault, certificates, our servers, the guard |
| `scripts/systems.sh data vault` | Starts only the systems you name, stops the others, and sets the vault up |
| `uv run python scripts/call_tool.py --server larkspur-gateway-http batch_file batch=HV-0417` | One question to the front door |
| `LARKSPUR_SIDE=quillon uv run python scripts/call_tool.py --server larkspur-finance batch_report batch=HV-0417` | The same question over stdio, as Quillon |
| `uv run python scripts/load_ip_library.py` | Fills the research library again |
| `scripts/load_graph.sh` | Fills the supply graph again, and locks it |
| `uv run python scripts/plant_events.py` | Plays the plants' week |
| `docker exec c5-valkey-cache valkey-cli flushall` | Clears the whole shelf: only copies, nothing is lost |
| `docker logs --since 10m c5-gateway` | Why somebody didn't answer |
| `uv run pytest -q` | The 100 everyday tests, no services needed |
| `docker compose -f infra/compose/compose.yaml --profile "*" stop` | Closing time: stops every service and keeps the data |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Parameter (`%s`, `$name`) | A value that travels next to a query, never inside it |
| Row-level security | The database itself decides which rows a caller gets |
| Dynamic secret, lease | A login made on demand / how long it lives |
| Embedding, score | Meaning as a list of numbers / how close two meanings are |
| Pointer, presigned link | Where a file is / a link that works for a few minutes |
| Topic, offset, slow reader | A channel in Kafka / a place on its tape / somebody who can't keep up |
| Fragment, N+1 | A prepared piece of a query / one question per row, by accident |
| Cache-aside, TTL, stale | Look, fetch, keep / how long / still there, no longer true |
| Gateway, fan-out | One door for many servers / one question to several at once |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| The finance database can't answer right now | The vault was restarted and has forgotten everything | Run `scripts/systems.sh data vault`, or `scripts/lake.sh` (Lab 32) |
| `"not_available": {"finance": "no answer"}` | A server is asleep, or the token swap was refused | `docker logs c5-gateway` names the reason (Lab 40) |
| Nobody has said which side you belong to | Over stdio nobody signs in, so there's no side | Put `LARKSPUR_SIDE=advisor` in front of the command (Lab 33) |
| The answer is out of date | It's a jar from the shelf, and it's still good | Wait for its time to run out, or clear the shelf (Lab 39) |
| The research library finds nothing | Ollama is asleep, or the library is empty | Start the `ai` profile, then run `scripts/load_ip_library.py` (Lab 34) |

## 💼 Interview questions

1. **"How do you keep two companies' data apart when one AI serves both?"** "The side comes from the checked token, never from an argument. Every store filters by it: Postgres with row-level security, the vector search inside the query, the cache on its label." (Labs 33 to 39)
2. **"Would you let a model write its own SQL?"** "Not as the main way in. I give it a few fixed questions with parameters, on a login that can only read. In our own test free queries were right 0 times out of 5, and the tools 5 out of 5." (Labs 31 and 36)
3. **"What does a good gateway do when one system is down?"** "It gives what it has and names what's missing, with the reason. An empty list would look like "there is nothing", and somebody would believe it." (Lab 40)

## 🎪 What you built, lab by lab

| Lab | What you added |
|---|---|
| 31 | Postgres behind fixed questions |
| 32 | A vault that makes a login for 15 minutes |
| 33 | Each side sees its own rows |
| 34 | Search by meaning with Milvus, and Pinecone's practice server |
| 35 | Files in parts, and pointers for the rest |
| 36 | The supply chain as a graph |
| 37 | News from the plants, and a WebSocket bridge |
| 38 | GraphQL: tick what you need |
| 39 | A shelf for popular answers |
| 40 | Milestone: one front door, Phase 4 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `src/larkspur/stores/` | finance, vectors, milvus, pinecone, files, graph, plant |
| `src/larkspur/servers/` | finance, ip_library, blobs, graph, plant_stream, overview, gateway |
| `src/larkspur/` | network, overview, cache, lake, embeddings |
| `infra/` | postgres, vault, milvus, neo4j, waf/gateway.conf, compose |
| `scripts/` | lake, systems, vault_setup, load_…, watch_plant, cache_demo |
| `deal-log/` | 04-systems.md, the Phase 4 report |

Fell behind, or something got tangled? No stress: [snapshot lab-40 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-40).

## 👉 Next: Module 5, Authorization & Compliance

The data is there, and one door leads to it. Next question: who exactly may do what, from where, and who writes it down? Lab 41 starts with zero trust. See you there 👋
