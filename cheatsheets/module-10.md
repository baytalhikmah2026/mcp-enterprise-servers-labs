# Module 10 Cheat Sheet: Sovereign Deployment & The Capstone

[![A harbour seen from above. On the left quay stands a house with the sign EU and a chest marked STAYS, on the right quay a house with the sign US. A ship with boxes and a clock sails between them. In front are a fire station with a big stopwatch and a safe, a table with rules, golden scales and a sheet to sign, a counter with three doors and a queue, a framed photo next to moving boxes, a desk where red threads lead from a list to an open logbook, and a board with ten green marks.](maps/module-10.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-10.html)

Module 10 was closing day. ⚓ The data room opened a second house across the sea, survived a fire, had burglars as invited guests, and was emptied and furnished again. And then somebody finally answered the question from the very first day. That somebody was you. [Open the interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-10.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The two houses, and the chest behind the barrier | Two regions | One plan builds both houses. What may not leave the EU isn't locked away in the US: it isn't there at all. | Lab 91 |
| 2 | The ship with the clock | Second copy | Brings the figures to the US all the time. If the main database sleeps, the copy answers, and every row says how old it is. | Lab 92 |
| 3 | The fire station with the safe and the stopwatch | Fire drill | Sealed backups, a diary of every change, and a rehearsal with a real clock. Forgotten people stay forgotten. | Lab 93 |
| 4 | The board with ten marks | Burglars' list | Every risk with its attacks, and with an honest line about what stays open. An attack that nobody has tried counts as "not tried". | Lab 94 |
| 5 | The moving boxes and the picture of the house | Reset and photo | One list says what goes and what stays. Afterwards, the photo shows whether the new house is the old one. | Lab 95 |
| 6 | The counter with the queue | Three doors | Figures, library and prices, each with its own lock and its own counter. The crowd shows which one gets full first. | Labs 96 and 99 |
| 7 | The desk with the red threads | Analyst and proof | Asks sixteen questions that a person has written, and carries on after a "no". From every number, a thread leads to a line in a logbook. | Labs 97 and 98 |
| 8 | The table with the rules, the scales and the pen | The answer | People write the rules first. Code applies them to the proven facts. A person signs. | Lab 100 |

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`.

| Command | What it does |
|---|---|
| `scripts/backup.sh make` | A sealed backup of everything that nobody could make again |
| `scripts/backup.sh check` | Is it ours, is it whole, and can Postgres read it? |
| `uv run python scripts/audit_day.py --open` | All attacks, sorted by risk. The building has to be open |
| `scripts/reset.sh` | Only shows what would go and what would stay. With `--yes`, it deletes the data |
| `scripts/fill.sh` | Furnishes the house again |
| `scripts/capstone.sh open` | Certificates for today, and the three doors |
| `scripts/capstone.sh check` | Knocks on every door |
| `uv run larkspur-merger` | Asks the sixteen questions |
| `uv run python scripts/evidence.py` | Two lines in two logbooks for every answer |
| `scripts/crucible.sh open` | Sends the crowd in. Only on your own computer |
| `uv run python scripts/decide.py` | Applies the rules to the proven facts |
| `scripts/closing_day.sh` | The whole last day. It empties the house first, so make a backup |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Region, residency | A place with its own system / data that has to stay in one country |
| Logical replication | The database sends every change on to a copy |
| Staleness | How old a copy may be. We show it with every row: `as_of` |
| RTO, RPO | How long until it runs again / how much work may be lost |
| Red team, coverage | Invited burglars / which risks they have really tried |
| Baseline | A photo of the system, to compare with later |
| Data plane | The part that hands out data: here, three servers |
| Evidence chain | Fact, answer, line in the logbook. No gap allowed |
| Mixed load, bottleneck | Different questions at the same time / the narrowest spot |
| Red line, condition | Never, whatever else is good / first this, then yes |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `Stop: the newest backup is older than a day` | `reset.sh` doesn't delete anything without a fresh backup | `scripts/backup.sh make`, then try again (Lab 95) |
| `The key for the price vendor is missing` | The key from Lab 81 isn't in your settings on this computer | Make a new one as in Lab 81, then open the doors again (Lab 96) |
| `NO PROOF: … our own logbook tells it differently` | The page and the logbook don't belong to the same run, or somebody has changed a number | Start `uv run larkspur-merger` again, then `evidence.py` (Lab 98) |
| `not tried` in many lines of the audit | A test on the list has a wrong name, or the bad certificates are missing | Read the line with `ERROR`, or run `scripts/redteam.sh` once (Lab 94) |
| `turned away` in the load test, although you've chosen `open` | The servers are still running with their limits | Start `scripts/crucible.sh open` again (Lab 99) |
| `STOPPED` in the closing day | One hour didn't work. The last lines above it say why | Repair it, then `scripts/closing_day.sh` with that hour (Lab 100) |

## 💼 Interview questions

1. **"How do you make sure that data stays in one country?"** "I don't copy it in the first place. A list says what may cross the border, and a rule that knows the server's own region says no to the rest. What isn't there can't leak." (Lab 91)
2. **"How do you know that your backup works?"** "I've restored it, on an empty system, with a stopwatch. A backup that nobody has ever restored is only a hope." (Lab 93)
3. **"All your security tests are green. Are you safe?"** "I'd first ask which risks we've tried. My report has a column for "not tried", and one for what each test can't show. A person watches those." (Lab 94)
4. **"Would you let an AI make a decision like this?"** "No. People write the rules before they see the result, code applies them to facts that I can prove, and a person signs. The model may help with the wording." (Lab 100)

## ⚓ What you built, lab by lab

| Lab | What you added |
|---|---|
| 91 | One plan, two houses, and a chest that stays |
| 92 | A copy that knows how old it is |
| 93 | Sealed backups and a fire drill |
| 94 | The burglars' list, and what stays open |
| 95 | Empty the house, compare the photo |
| 96 | Three doors for the last question |
| 97 | Sixteen questions and an honest "no" |
| 98 | A thread from every number to a logbook |
| 99 | A mixed crowd and the narrowest spot |
| 100 | Milestone: closing day, and your answer |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `infra/regions/, infra/terraform/` | What may cross the border, and one plan for two houses |
| `scripts/backup.sh, scripts/drill.py` | The safe and the fire drill |
| `compliance/` | risks.toml, baseline.json, and strategy/ with the proofs |
| `infra/compose/capstone.yaml` | Doors for the three servers |
| `examples/merger/` | The questions, and the rules for the answer |
| `load/` | The crowd for the stress test |
| `deal-log/` | Ten memos, from the kick-off to 10-closing.md |

Fell behind, or something got tangled? No stress: [snapshot lab-100 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-100).

## 🏁 Finish line

There's no next module. 🎓 You've built a hundred labs' worth of house, from a small program that reads one file to an answer that you can prove. Show it to somebody, use one of the servers for something of your own, or help a person who's just starting with Lab 1. Goodbye, and make it a good one 👋
