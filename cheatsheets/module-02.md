# Module 2 Cheat Sheet: Advanced Server Logic & Schema Design

[![A library reading room. A robot visitor stands before a librarian at a desk with a visitors' book. Around them: a rack of printed question slips, a cabinet of card drawers, a bindery table with a numbered ticket, a red news box with a postcard, and a round table with a lantern and a ticked checklist.](maps/module-02.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-02.html)

Module 2 turned your data room into a proper library. 📚 There are printed slips for common questions, a librarian who tells you what to try next, card drawers for searching, a bindery that hands out tickets, and a book at the desk that everyone signs. [Open the interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-02.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The printed slips | Prompts | Approved questions with blanks to fill in: `diligence_question` and `compliance_review`. A person picks one; the server checks the blanks. | Lab 11 |
| 2 | The librarian | Schemas and refusals | Checks every form before a tool runs (Pydantic). When the answer is no, it says what to try next, and never how the server works inside. | Labs 13 and 17 |
| 3 | The card drawers | Search and pages | `search_documents` gives the best five lines and a cursor for more. `read_document` hands out long texts in parts. | Lab 16 |
| 4 | The bindery | Job tickets | `index_room` works while you wait and reports progress. `start_indexing` gives you a ticket for `job_status` and works in the background. | Lab 14 |
| 5 | The postcards | Live updates | Subscribe once, and the server tells you when a document changes. The card says that it changed; you read the new text yourself. | Lab 15 |
| 6 | The visitors' book | Request log | Middleware writes one JSON line per request: which tool, how it ended, how long it took, and the run ID of the question it belongs to. | Lab 19 |
| 7 | The inspection | Tests | 23 checks on a throw-away copy of the data room, with a stand-in for the model. They run in seconds. | Lab 20 |

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`. Where you see a gap, such as `<question>`, fill it in yourself.

| Command | What it does |
|---|---|
| `docker compose -f infra/compose/compose.yaml --profile ai up -d` | First: starts Ollama for the agent |
| `uv run larkspur-agent "<question>" 2>/dev/null` | Asks the agent; `--tools all` offers it every tool |
| `uv run larkspur-agent "<question>" 2>var/run.log` then `grep '"tools/call"' var/run.log` | Asks, keeps the log, and shows which tools were called |
| `uv run python scripts/complete.py 2>/dev/null` | Shows the suggestions for addresses and prompts |
| `uv run python scripts/versions.py 2>/dev/null` | An old and a new client visit the same server |
| `uv run python scripts/metrics_demo.py 2>/dev/null` | Six calls, and what the counters say |
| `uv run pytest -q` | All 23 tests; add `--cov=larkspur` for coverage |
| `git add -A` then `git commit -m "..."` then `git tag lab-NN` | Saves a checkpoint |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Prompt / resource template | A ready-made question with blanks / an address with blanks, such as `dataroom://{company}/{section}/{doc}` |
| Schema, zero trust | The exact shape of data going in or out / check everything, whoever sent it |
| Progress / job ticket | "3 of 5 done" while you wait / an ID to ask with later |
| Subscription, notification | A standing request to be told / the short message that something changed |
| Cursor | The server's bookmark for the next page. It says where you are, never what you may see |
| Deprecated | Still works, but has a goodbye date and a replacement |
| Middleware, run ID | Code every request passes through / one number for all the calls of one question |
| Fixture, stand-in | Something fresh for each test / a simple replacement for the model |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| The agent says a tool isn't there | It isn't on the agent's list | Add it to `LARKSPUR_AGENT_TOOLS`, or try `--tools all` (Lab 14) |
| `no job with that ticket` | The server restarted, or the job ended more than 15 minutes ago | Start a new job with `start_indexing` (Lab 14) |
| A subscription stays silent | The address is misspelt, or nothing has changed yet | Read the address once before you listen to it (Lab 15) |
| `Stopped: the model asked twice…` | The same call had already failed once | Read the refusal above it, then name the document in your question (Lab 17) |
| `Duplicated timeseries in CollectorRegistry` | A metric was created twice in one program | Create metrics at the top level of `metrics.py` (Lab 19) |

## 💼 Interview questions

1. **"How do you keep a language model from making up numbers?"** "I let code do the arithmetic and return typed fields. The model only words the answer, and a missing document is called missing." (Labs 13 and 17)
2. **"How do you change a tool that others rely on?"** "Add the new version next to it, label the old one with a date and a replacement, watch the log until nobody calls it, then remove it." (Lab 18)
3. **"How do you test an AI agent?"** "I test the loop with a stand-in model that says fixed lines, so results are the same every time. The real model's answers are judged separately." (Lab 20)

## 📚 What you built, lab by lab

| Lab | What you added |
|---|---|
| 11 | Two prompts on the server; the agent takes `--prompt` |
| 12 | Address templates, a section index and suggestions while typing |
| 13 | Strict forms in, typed answers out: `key_figures` |
| 14 | Progress, job tickets, and the agent's own list of tools |
| 15 | Subscriptions, new documents without a restart, a health note |
| 16 | Search with cursors, long documents in parts |
| 17 | Refusals that help, a time limit and a repeat guard |
| 18 | `document_stats_v2`, `?version=2`, server version 0.2.0 |
| 19 | One JSON log line per request, run IDs, metrics |
| 20 | Milestone: 23 tests, Phase 2 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `src/larkspur/servers/` | dataroom, prompts, catalogue, figures, search |
| `src/larkspur/` | schemas, jobs, watcher, paging, errors, logs, metrics, middleware |
| `scripts/` | complete, index, watch, versions, metrics_demo; wire/broken.jsonl |
| `tests/` | conftest and four test files |
| `deal-log/` | 02-index.md, the Phase 2 report |

Fell behind, or something got tangled? No stress: [snapshot lab-20 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-20).

## 👉 Next: Module 3, Transport & Authentication

The data room gets a network address, then locks, certificates and sign-in. Lab 21 starts with the address. See you there 👋
