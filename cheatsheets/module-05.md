# Module 5 Cheat Sheet: Authorization & Compliance

[![A small courthouse seen from the front. In the middle a judge sits at a high bench with a rulebook and a gavel. On the left a visitor stands before a gate with a scanner, next to a globe with a fence. Behind it is a shelf of folders with coloured labels. In front lies a big logbook with a chain and a wax seal. On the right are a desk with a lamp and a letter with black bars, a stand with a red lever and a report, and a shredder with a receipt.](maps/module-05.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-05.html)

Module 5 gave your servers a conscience. ⚖️ Picture a small courthouse: every request walks through the same gate, one judge decides, and a clerk writes it all down before anything happens. And there are things here that only people may do, such as pulling the red lever. [Open the interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-05.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The gate with the scanner | Context | Every request, every time: whose token, whose computer, how often, and from where? A stolen badge on another computer stops here. | Labs 41 and 49 |
| 2 | Folders with coloured labels | Labels | Each place has an owner, a sensitivity and sometimes a region. Jobs open tools, and a purpose opens the clean team's folders. | Labs 42 and 43 |
| 3 | The judge with one rulebook | OPA | All servers ask the same judge. The rules are files with tests. If the judge doesn't answer, the answer is no. | Lab 44 |
| 4 | A bound book with a chain and a seal | Logbook | Each line holds the fingerprint of the line before. What can't be written down doesn't happen. | Lab 45 |
| 5 | The desk with the black marker | Redaction | Patterns find numbers and addresses, Presidio finds names. Only the copy that goes out is covered. | Lab 46 |
| 6 | The red lever and the report | Oversight | A page shows what the assistant does, a person can stop it at once, and the report says what we can prove, and what we can't. | Labs 47 and 50 |
| 7 | The shredder with a receipt | Erasure | Counts a person's traces in five stores, erases them all, and signs a receipt that doesn't say the name. | Lab 48 |

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`. Where you see a gap, such as `NN`, fill it in yourself.

| Command | What it does |
|---|---|
| `scripts/open_up.sh` | Opens the data room for the day, with the judge |
| `uv run python scripts/call_tool.py who_am_i` | What the server knows about you: role, side, purpose, region |
| `scripts/policy.sh check` | Tests the rules, changes nothing |
| `scripts/policy.sh reload` | Tests the rules and gives them to the judge |
| `scripts/policy.sh pause "why"` | Stops every server at once |
| `scripts/policy.sh resume` | Lets the assistant work again |
| `uv run python scripts/audit.py verify` | Do all the logbooks fit together? |
| `uv run python scripts/audit.py seal` | Signs the last page of each book, once a week |
| `uv run larkspur-governance` | The governance page, on port 8110 |
| `uv run larkspur-report gdpr` | The evidence report; also `dora` and `ai-act` |
| `uv run python scripts/forget.py P-NN --decided-by "..." --because "..."` | Deletes a person's data in five stores. There is no way back |
| `scripts/redteam.sh` | Twenty attacks on your own data room |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Zero Trust, context | Nobody is trusted for being inside / everything we know about one request |
| RBAC, ABAC | Rights belong to a job / rights come from facts about person, thing and purpose |
| Decision point, enforcement point | The judge who decides / the gate that acts on it |
| Rego, policy as code | OPA's language for rules / rules in files, with tests and Git |
| Hash chain, seal | Each line holds the last one's fingerprint / a signature kept elsewhere |
| Redaction, masking | Covering completely / leaving enough to recognise |
| Human oversight | A person understands it, watches it and can stop it |
| Right to erasure, receipt | A person may be forgotten / proof of it, without the name |
| Geo-fencing | The answer depends on where the caller is. An address is a hint, no passport |
| Control, evidence | What you do to keep a rule / facts that show it works |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `the rules can't be checked right now` | The judge is asleep, so every answer is no | Run `scripts/policy.sh reload` or `scripts/open_up.sh` (Lab 44) |
| `the assistant is stopped: …` | Somebody pulled the lever, and left the reason there | Ask them. Then `scripts/policy.sh resume` (Lab 47) |
| `this address isn't on our map` | A new folder has no label yet, and unknown places stay shut | Give it a label in `policies/data.json`, reload, and restart the servers (Lab 43) |
| You changed a rule, and nothing happens | The judge still has the old rulebook | `scripts/policy.sh reload` (Lab 44) |
| `this can't be written into the logbook, so it doesn't happen` | The folder is full or locked, or the last line is damaged | `uv run python scripts/audit.py verify` names the place (Lab 45) |
| `we can't tell where you are calling from` | Your address isn't in the address book | Add your network to `infra/regions/addresses.csv`, and restart the data room (Lab 49) |

## 💼 Interview questions

1. **"Why keep the rules outside of the application?"** "One judge decides for all servers, a lawyer can read the file, and every change has tests and a history. The application only enforces, and without an answer it says no." (Lab 44)
2. **"How do you make a log that nobody can quietly change?"** "Every line contains the hash of the one before. The last hash gets signed, and the signature is kept somewhere else. The chain finds a changed line, and the seal finds a replaced book." (Lab 45)
3. **"Is your AI system compliant with the AI Act?"** "It depends on the use, not on the tool. I can show our register of uses, the logs, and who can stop it. The report counts evidence, and it says where a person has to decide." (Labs 47 and 50)
4. **"Somebody asks to be forgotten. What do you do?"** "First find out if we may erase. Then count all the copies before the first one goes: files, vectors, cache, database. If one store is asleep, nothing is erased yet. At the end there's a signed receipt without a name." (Lab 48)

## ⚖️ What you built, lab by lab

| Lab | What you added |
|---|---|
| 41 | Who, which computer, how often: one gate for every request |
| 42 | Four jobs, and a table of tools |
| 43 | Labels and purposes: need to know |
| 44 | One judge for all servers: OPA |
| 45 | A logbook that shows every change |
| 46 | Names covered on their way out |
| 47 | A governance page with a stop button |
| 48 | Forgetting a person in five places |
| 49 | Letters that stay in Europe |
| 50 | Milestone: evidence for three laws, Phase 5 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `policies/` | access.rego (the rules), data.json (the tables), cases_test.json, pause.json |
| `src/larkspur/security/` | context, gate, labels, policy, audit, redact, regions |
| `src/larkspur/` | compliance, governance, erasure, report |
| `compliance/` | ai-uses.toml, controls.toml, seals, erasures/ |
| `var/audit/` | One logbook per server. Git doesn't keep it |
| `deal-log/` | 05-compliance.md, the Phase 5 report |

Fell behind, or something got tangled? No stress: [snapshot lab-50 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-50).

## 👉 Next: Module 6, Cloud-Native Infrastructure & Deployment

The rules hold, but the whole house still stands on one laptop. In Module 6 it moves to a place that never sleeps. Lab 51 packs your first server into a box. See you there 👋
