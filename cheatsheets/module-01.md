# Module 1 Cheat Sheet: Foundations & Local Sovereign Setup

[![A hotel front desk standing on an open laptop. A robot guest, the local model, asks a concierge, the MCP server. Behind the desk are a filing cabinet with five labelled drawers, a padlocked back door and a stethoscope. Three tools lie on the desk.](maps/module-01.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-01.html)

Remember the concierge desk from Lab 1? 🛎️ Guests never wander the hotel opening doors: they ask at the desk, and the desk decides what to hand over. You built that desk, and the whole hotel runs on your laptop. [Open the interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-01.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The guest | Local model | It asks for things in writing. It never opens a drawer itself: your agent passes on its request. | Labs 4 and 9 |
| 2 | The front desk | MCP server | The one place to ask. It says what it offers (`server/discover`) and answers each request. | Lab 5 |
| 3 | The labelled drawers | Resources | Five documents, each with its own address, such as `dataroom://quillon/finance/q3-summary`. | Lab 7 |
| 4 | The desk kit | Tools | A magnifying glass that reads (`read_document`), a notebook that only adds pages (`write_note`), a calculator with fixed buttons (`document_stats`). | Lab 8 |
| 5 | The locked back door | safe_path | Works out where a path really ends, then checks it is still inside the room. If not, it stays shut. | Lab 7 |
| 6 | The stethoscope | Check-up | Looks for the protocol version, asks for the lists, and makes sure an unknown tool is refused. | Lab 6 |
| 7 | The building | Your laptop | The model, the server and the documents all live here. Nothing leaves your machine. | Labs 3 and 4 |

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`. Where you see a gap, such as `<question>`, fill it in yourself.

| Command | What it does |
|---|---|
| `docker compose -f infra/compose/compose.yaml --profile ai up -d` | First: starts Ollama (use `down` to stop it; the models stay) |
| `scripts/check_server.sh` | The check-up: protocol 2026-07-28, tools, resources, a refusal |
| `uv run larkspur-agent "<question>" 2>/dev/null` | Asks the agent; `--server <name>` picks another server |
| `npx --yes @modelcontextprotocol/inspector@2.20.0 --config infra/mcp/mcp.json --server larkspur-dataroom` | The Inspector in the browser (`--cli` for the command line) |
| `git add -A` then `git commit -m "..."` then `git tag lab-NN` | Saves a checkpoint you can always return to |
| `git reset --hard lab-NN` then `git clean -fd` | The panic button: back to the end of Lab NN. Deletes all newer work, so run line 2 only if line 1 worked |

## 🔑 Key words

| Word | Meaning |
|---|---|
| MCP host / client / server | The AI app (here, your `larkspur-agent`) / its connection to one server / the program that offers data and actions |
| Tool / resource / prompt | An action the model asks for / something to read, with an address / a ready-made instruction |
| stdio, `server/discover` | Messages on standard input and output / the 2026 "what do you offer?" request |
| Protocol era | Modern (2026-07-28) or legacy (`initialize`); the Inspector defaults to legacy |
| Path traversal | Using `..` or links to reach files outside the folder you were given |
| Agent loop, step limit | Ask the model, run its tool call, repeat / the most turns allowed for one question |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| The agent prints nothing at all | Ollama is probably off, and `2>/dev/null` hides the message | Start Ollama, or ask again without `2>/dev/null` to see it (Lab 9) |
| `Expecting value: line 1 column 1` | A `print()` wrote to the server's standard output | Log with `logging`, never `print()`, in a stdio server (Lab 5) |
| The server answers in `2025-11-25` | The legacy era was used | Keep `"protocolEra": "modern"` in `mcp.json` (Lab 6) |
| The agent's figures are wrong | It called the wrong tool | Read the `step` lines; name tools clearly (Lab 9) |

## 💼 Interview questions

1. **"How does an AI model use a tool?"** "It only writes a tool call; my agent runs it on the MCP server and hands the result back as data, with a step limit." (Lab 9)
2. **"How would you let an AI read company files safely?"** "Through an MCP server that offers only listed documents, and resolves every path before checking it's inside the allowed folder." (Lab 7)
3. **"How do you know your MCP server is healthy?"** "A check-up script looks for the protocol version in the answer, then tests the lists and a refusal by exit code; it caught a silent fall-back to the old protocol." (Lab 6)

## 🛎️ What you built, lab by lab

| Lab | What you added |
|---|---|
| 1 | The repo, the MCP map, Maren's brief, the first checkpoint |
| 2 | uv, Python 3.14, Node 26, the Python project and a doctor script |
| 3 | Settings, secrets outside the repo, an internal network, the documents |
| 4 | Ollama with llama3.2:3b in Compose, offline |
| 5 | The first MCP server over stdio, spoken to by hand in JSON-RPC |
| 6 | The Inspector, `mcp.json`, the check-up script, a Python client |
| 7 | Every document as a `dataroom://` resource; `safe_path` locks the back door |
| 8 | Tools to read, write notes and describe documents, with warning labels |
| 9 | The agent loop with a step limit |
| 10 | Milestone: cold start to checked answer, Phase 1 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `dataroom/, deal-log/` | deal documents; brief and Phase 1 report |
| `infra/` | compose.yaml for Ollama; mcp/mcp.json, the server list |
| `scripts/` | doctor, airgap_check, check_server.sh, discover.py |
| `src/larkspur/` | settings, llm, security/paths, servers/dataroom, client/agent |

Fell behind, or something got tangled? No stress: [snapshot lab-10 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-10).

## 👉 Next: Module 2, Advanced Server Logic & Schema Design

Prompts, templates, typed data, progress, live updates and tests. Lab 11 starts with prompts. See you there 👋
