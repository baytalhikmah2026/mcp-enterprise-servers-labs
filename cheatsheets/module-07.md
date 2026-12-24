# Module 7 Cheat Sheet: Advanced Orchestration & Multi-Agent Patterns

[![A bright office seen from the front. In the middle stands a round table with an open case folder. Behind it are a cabinet with labelled drawers, a board with a plan, a counter with a narrow slot between two trays, and a glass booth with an abacus. In front are a stand with a notebook, a red post box with a button next to it, and a door with a bell.](maps/module-07.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-07.html)

In Module 7, your agent got a team. 🕵️ They look things up in different places, hand over only what they've checked, keep a notebook and write a plan before they start. They work alone on everything that can be put right again. And in front of the one step that nobody can take back, they stop and look at you. [Open the interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-07.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The table with the case folder | Analyst | Brings everybody's work together in one report. Every number has a source, and every gap has a reason. | Labs 61 and 70 |
| 2 | The cabinet with labelled drawers | Catalogue | All tools of all servers, each with its full name, so that two of them can't be mixed up. The router knows which drawer fits a question. | Labs 61, 63 and 65 |
| 3 | The board with the plan | Planner | First the steps, in writing. Code checks them all before the first one runs. | Lab 68 |
| 4 | The counter with the narrow slot | Chain | From one server to the next, only a checked fact fits through: a name, a number. A whole sentence doesn't. | Lab 62 |
| 5 | The glass booth with the abacus | Numbers desk | An agent behind one tool. It has three tools of its own and a key for one door: finance. | Lab 67 |
| 6 | The notebook on its stand | Memory | One notebook per person. Every page has an end date, and orders to an AI aren't written down. | Lab 64 |
| 7 | The post box with a button | Approval | What leaves the house can't be taken back. So a person is asked, and one yes sends one thing, once. | Lab 66 |
| 8 | The door with the bell | Webhook | Rings when a long job is done. The seal shows who's ringing, and the message doesn't say what's inside. | Lab 69 |

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`. Where you see a gap, such as `<question>`, fill it in yourself.

| Command | What it does |
|---|---|
| `scripts/systems.sh data vault graph blobs` | Wakes the databases, the vault, the graph and the files |
| `docker compose -f infra/compose/compose.yaml --profile ai up -d --wait` | Wakes the AI model |
| `uv run larkspur-catalog` | Who is on the team, and what can they do? |
| `uv run larkspur-route "<question>"` | Which server fits this question? |
| `uv run larkspur-agent --route "<question>"` | Asks the right server by itself |
| `uv run larkspur-recall HV-0417` | The recall chain, without any AI |
| `uv run larkspur-plan "<question>"` | The model writes a plan, code checks it and carries it out |
| `uv run larkspur-plan --file examples/plans/recall.json` | The same with a plan that you wrote |
| `uv run larkspur-analyst HV-0417` | The whole case. It asks you before the letter goes out |
| `uv run python scripts/audit.py show --run <run_id>` | Everything that belongs to one run, from all logbooks |
| `uv run python scripts/show_swap.py` | Which key the numbers desk gets, and which it doesn't |
| `uv run python scripts/ring.py` | One genuine ring and four odd ones. The deal desk has to be awake |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Catalogue, router | All tools with their full names / finds the server that fits a question |
| Namespace, alias | The server's name in front of the tool's / a second, shorter name |
| Tool chain | One tool's checked result becomes the next one's input |
| Working, long-term memory | What the model sees right now / what's still there tomorrow |
| Elicitation, human in the loop | MCP's way to ask the person / nothing risky happens without one |
| Sub-agent, token exchange | An agent that works for another / one key in return for a narrower one |
| Plan-and-solve, reference | First the steps, then the work / `$s1.supplier`: what step 1 has found |
| Webhook, HMAC, replay | A program's call / its seal / a recorded message, sent again |
| SSRF | Talking a server into calling an address of the attacker's choice |
| Run number | One number for everything that belongs to one question. For searching, never for deciding |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `not there: graph (…)` | This server or its database is asleep. The others go on | `scripts/systems.sh data vault graph blobs` (Lab 61) |
| `… isn't clear: choose … or …` | Two servers have a tool with this name | Use the full name, such as `finance__batch_report` (Lab 65) |
| `not sent: nobody said yes (cancel)` | There was no keyboard, or the question ran out | Start it in a terminal of your own, not from a script (Lab 66) |
| `the numbers desk can't work right now` | The model or the finance server is away, or the two copies of its secret differ | Run it again without `2>/dev/null` and read the reason (Lab 67) |
| `Stopped: no plan that works` | Three plans, and every one had a problem | Ask in smaller steps, or write the plan yourself and use `--file` (Lab 68) |
| `turned away: the signature doesn't fit` | One of the two programs still has the old secret | Restart both sides (Lab 69) |

## 💼 Interview questions

1. **"When would you split one agent into several?"** "When a part of the work needs fewer rights than the rest, or gets measurably better with few tools and a short prompt. Otherwise I write a function. It's cheaper, and it doesn't misunderstand me." (Lab 67)
2. **"How do you keep an agent from doing something that can't be undone?"** "Not with a sentence in the prompt. The server asks the person through the protocol, the model never sees the question, and one yes covers one document, one version and one receiver." (Lab 66)
3. **"How do you know that a webhook is genuine?"** "I check an HMAC over its number, its time and the raw text, with a comparison that takes the same time for every guess. I turn old messages away, process each number once, and fetch the content myself." (Lab 69)
4. **"Your agent's report says that nobody else is affected. Do you believe it?"** "I look at how it got there. "We found nothing" and "we couldn't look" have to be two different words in the report, and the run number shows me every step in the logbooks." (Lab 70)

## 🕵️ What you built, lab by lab

| Lab | What you added |
|---|---|
| 61 | One client, many servers |
| 62 | A chain that hands over checked facts |
| 63 | A router that finds the right desk |
| 64 | A memory with an end date |
| 65 | Full names, so nothing gets mixed up |
| 66 | A person says yes first |
| 67 | A numbers desk: an agent behind a tool |
| 68 | First the plan, then the work |
| 69 | A bell with a seal |
| 70 | Milestone: the supply-chain analyst, Phase 7 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `src/larkspur/client/` | catalog, chain, router, person, planner, analyst |
| `src/larkspur/servers/` | memory.py and numbers_desk.py are new |
| `src/larkspur/security/` | approval.py and webhooks.py are new |
| `infra/mcp/` | routes.toml (the cards), names.toml (second names) |
| `infra/webhooks/receivers.toml` | Whom we may ring |
| `examples/plans/` | Plans that we keep |
| `deal-log/` | 07-orchestration.md, the Phase 7 report |

Fell behind, or something got tangled? No stress: [snapshot lab-70 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-70).

## 👉 Next: Module 8, Hardware-Rooted Security & Performance

Your team can be trusted now. But can the computer that it runs on? In Module 8, we go down to the hardware. Lab 71 starts with a chip that can prove what it is. See you there 👋
