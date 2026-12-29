# Module 10 Cheat Sheet: Sovereign Deployment & The Capstone

[![A harbour seen from above. On the left quay stands a house with the sign EU and a chest marked STAYS, on the right quay a house with the sign US. A ship with boxes and a clock sails between them. In front are a fire station with a big stopwatch and a safe, a table with rules, golden scales and a sheet to sign, a counter with three doors and a queue, a framed photo next to moving boxes, a desk where red threads lead from a list to an open logbook, and a board with eleven green marks.](maps/module-10.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-10.html)

Ninety labs ago, no AI could read a single line of this deal. ⚓ Now it asks through **MCP servers**: MCP, the Model Context Protocol, is the standard language in which an AI app asks a server for data. In this last module, the **data room**, the guarded place where two companies keep their deal documents, opens a second house across the sea, survives a fire, invites burglars, and is emptied and furnished again. Then the question from the first day gets its answer, with your name under it. Here, the harbour is empty once more. Ten problems come in, and you decide.

[← Module 9](module-09.md) · [Interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-10.html) · [PDF](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/Module%2010%20Cheat%20Sheet.pdf) · [All modules](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/index.html)

## 🧱 How we built it

Haven't done these labs yet? This part gives away the surprises. You can come back to it after Lab 100.

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The two houses, and the chest behind the barrier | Two regions | One plan builds both houses. What may not leave the EU isn't locked away in the US: it isn't there at all. | Lab 91 |
| 2 | The ship with the clock | Second copy | Brings the figures to the US while the second site is open. If the main database sleeps, the copy answers, and every row says its age. | Lab 92 |
| 3 | The fire station with the safe and the stopwatch | Fire drill | Sealed backups, a diary of every change, and a rehearsal with a real clock. Forgotten people stay forgotten. | Lab 93 |
| 4 | The board with eleven marks | Burglars' list | Every risk with its attacks, and with an honest line about what stays open. An attack that nobody has tried counts as "not tried". | Lab 94 |
| 5 | The moving boxes and the picture of the house | The photo | One list says what goes and what stays. Afterwards, the photo shows whether the new house is the old one. | Lab 95 |
| 6 | The counter with the queue | Three doors | Figures, library and prices, each with a lock, and each counts its callers itself. The crowd shows which one gets full first. | Labs 96 and 99 |
| 7 | The desk with the red threads | Analyst and proof | Asks sixteen questions that a person has written, and carries on after a "no". From every number, a thread leads to a line in a logbook. | Labs 97 and 98 |
| 8 | The table with the rules, the scales and the pen | The answer | People write the rules first. Code applies them to the proven facts. A person signs. | Lab 100 |

### Lab 91: Chicago wants a data room of its own

**The problem:** Project Larkspur is the planned merger of two companies: Quillon Biotherapeutics in Europe and Halvenwick Devices in the United States. Your firm, Orrinmoor Advisory, advises on it. Halvenwick's people in Chicago complain that every click in the data room, the guarded place where both companies keep their deal documents, crosses the Atlantic. They want a data room of their own. Tobias Reyes, the firm's lawyer for this deal, agrees on one condition: the patients' letters stay in the EU. That was promised in writing.

**How do you make sure that no letter ever lies in Chicago?** The answer: Write down what Chicago needs for its work, and send only that.

- **What we do:** Write down what crosses the border, and build both houses from one plan. And teach the judge, the program that says yes or no to every request, where each server stands.
- **Sounds right, but:** "The list for Chicago has two lines for Halvenwick's folders. One line, `dataroom/halvenwick`, is tidier." Halvenwick's folder also holds `letters` and `contracts`, and both stay: the letters because of the promise, and the contracts because nobody in the US has asked for them. The tool that builds the site takes the shorter list without a word, and the letters would travel. Only a test of our own notices: `tests/test_border.py` holds what we really build against the list of what may cross, in both directions, and fails.
- **Why:** We list what may travel, so whatever nobody thought of stays at home. The letters aren't in Chicago at all, and what isn't there can't leak. And if one arrives by mistake, the judge refuses it: a letter now needs two yes answers, for the caller's place and for the server's.
- **How:** (1) **Terraform** is the tool that builds our clusters from files (a cluster is a small group of machines that runs the servers). Both sites use the same files, with one page of values each: `eu.tfvars` and `us.tfvars`. So Chicago gets the same locks as Amsterdam. (2) Each site has its own notebook, the file in which Terraform remembers what it has built (the Terraform state). With one notebook for both, it would read "the cluster is called `c5-eu`", see that you want `c5-us`, and tear down Amsterdam to build Chicago. (3) One line in the judge's rules, `input.environment.home == label.region`: a paper with a region on its label only opens on a server that stands there. A server that doesn't say where it stands gets a no, because a missing fact is always a no in this house.
- **How you know it works:** At Chicago's door, the list shows four documents: no letter, no contract, nothing of Quillon. Ask for a letter anyway: `this has to stay in the region eu, and this server doesn't stand there`. Both "regions" are clusters on your one computer: only the distance is pretend.

```text
REGION=us scripts/cluster.sh up
```

### Lab 92: Seven in the evening, and the database sleeps

**The problem:** The figures, the batches and the deliveries lie in one database in Amsterdam: Postgres, the finance database since Lab 31. At seven in the evening, a hospital asks Maren Achterberg, the deal partner, whether it has pumps from the recalled batch HV-0417. The database is down for maintenance. Everything she needs is written in there, and nobody can read it. A second copy in Chicago could answer.

**What keeps the answers of a copy honest?** The answer: Ask it only when home can't be reached, and let every row say its age.

- **What we do:** Let Postgres send chosen tables to a second Postgres in Chicago, together with a pulse. Ask the copy only when home can't be reached, and mark every row that comes from it.
- **Sounds right, but:** "If the copy has no rows for a question, then the answer is: there are none." Only Halvenwick's figures travel to Chicago, so the copy can't know anything about Quillon's revenue. An empty answer from the copy means "I can't know". It never means "nothing there", and a model would build a neat conclusion on "there are no figures". So the server says: `the finance database is down, and its copy can't answer this; that doesn't mean that there's nothing`.
- **Why:** A spare must never change what an answer means. A no stays a no, an old number says that it's old, and "I can't know" doesn't turn into "nothing".
- **How:** (1) **Logical replication:** Postgres sends every change in chosen tables on to the copy, over an encrypted line. Chosen means Halvenwick's figures, the batches and the deliveries. Tables with people in them stay at home. (2) **A pulse:** one row in the EU changes every ten seconds and is copied like all the others. Why? If the line breaks, the copy goes on answering with old numbers, and they look like new ones. The time of the last pulse travels with every row as `as_of`. (3) The copy has the same row rules as home, the rules that hide one company's rows from the other. And only "nobody can be reached" leads to it, never a "you may not". So a no stays a no.
- **How you know it works:** `scripts/second_site.sh state` counts 32 rows of figures in the EU and 16 in the US, Halvenwick's half. Then: `The copy is 9 seconds old.` Stop the database in Amsterdam, and the batch report still comes, with `as_of` in every row. (The reset of Lab 95 clears this copy away. `scripts/second_site.sh open` brings it back.)

```text
scripts/second_site.sh state
```

### Lab 93: If the database burns down

**The problem:** Tobias asks two questions, and they sound harmless. "If the database burns down, how long until we can work again? And what will be missing?" The copy in Chicago follows every change within a second. You have a feeling about both answers.

**How do you get an answer that you can stand behind?** The answer: Throw the database away on purpose, restore it, and time that.

- **What we do:** Write the goals down first, each with its reason. Keep sealed backups and a diary of every change. Then rehearse: the database is really thrown away, and a stopwatch runs.
- **Sounds right, but:** "The stopwatch stops when the container is running again." Nobody has ever phoned a hospital with a running container (the box in which the database runs). Our clock stops when a real question, the one about batch HV-0417, gets the right answer from the database itself: an answer without `as_of`, so it can't have come from the copy.
- **Why:** A backup that nobody has restored is a hope. The drill turns two feelings into two measured numbers, and it finds the locked door on a quiet day. Each goal has its reason, because without one, somebody writes "0 minutes" everywhere, and every minute less costs money and work.
- **How:** (1) Two goals in `infra/drill.toml`. **RTO**, recovery time objective: how long it may take until it works again, 15 minutes for the database. **RPO**, recovery point objective: how much work may be lost, 2 minutes. The reason stands next to them: a hospital is waiting on the phone. (2) Postgres keeps a diary of every change (the **WAL**, write-ahead log) and hands a page to the archive after a minute at the latest. Backup plus diary can go back to the second before a wrong `DELETE`. After a fire, only the page that was just being written is gone: half a minute of work on average, and at worst a bit more than one. (3) Before anybody trusts a backup, `scripts/backup.sh check` asks: is the seal ours, is every file unchanged, can Postgres really read it? And because a backup also brings back people who have asked to be forgotten, the receipts of all erasures (Lab 48) are read again before the first question, and those people are erased once more.
- **How you know it works:** In our drill, a real question had its right answer again after 186 seconds, and 42 seconds of work were lost. The goals stay 15 and 2 minutes: a goal is a promise, and a measured number is one good day.

```text
uv run python scripts/drill.py --yes
```

### Lab 94: Have you thought of everything?

**The problem:** The project has more than four hundred tests by now, and many of them are break-ins of your own: forged tokens (a token is the short-lived pass that a program shows at a door), planted letters, a borrowed pass. Tobias asks: "Have you thought of everything?"

**What do you put on the table for him?** The answer: A published list of risks, with our attacks next to each.

- **What we do:** Take a list of risks that others have published, write your own attacks next to each one, and add what stays open. One command runs them all and writes one page.
- **Sounds right, but:** "The column 'got in' has a zero in every row. That's a clean audit." Change one test's name on the list to a name that doesn't exist, and nothing runs at all: pytest, the tool that runs our tests, refuses to start when it can't find one of them. It says `no tests ran`. Zero got in everywhere, and it's even true, because nobody tried. So an attack without a result counts as `not tried`, never as `stopped`, and a single `not tried` makes the audit end with a failure.
- **Why:** A list from outside shows the gaps that you can't see in your own tests: a risk with no attack next to it stands out at once. And the line "what stays open" is the part that Tobias can work with. It tells him what a person still has to watch.
- **How:** (1) `compliance/risks.toml` has eleven rows: the ten risks of the **OWASP Top 10 for LLM Applications** (OWASP is a community that publishes such lists, and an LLM is a large language model), and one row of our own, `DOORS`, for passes, certificates (the signed proofs of who a program is) and the logbooks in which every server writes down each call. (2) `scripts/audit_day.py --open` runs every attack on the list and gives each one of three words: `stopped`, `GOT IN` or `not tried`. A test makes sure that every attack named on the list really exists. (3) A second tool that we didn't write, the scanner ZAP, sends our own requests and reads the answers, because our own tests only look where we thought of looking. It found a line in every refusal that nobody had decided: `Access-Control-Allow-Origin: *`. It tells every website that it may read this answer. The firewall in front had added it, unnoticed since Lab 29.
- **How you know it works:** `171 passed`. Eleven rows on the page, and in every one: got in 0, not tried 0. Next to each stands what the tests can't show.

```text
uv run python scripts/audit_day.py --open
```

### Lab 95: Ninety labs of leftovers

**The problem:** The house is full of old things: rows from Lab 31, a memory from Lab 64, test files that nobody remembers. When the final answer is on the table, Tobias will ask: "Which data did that come from, exactly?" Docker, the program that runs our containers, keeps the data of each store in a **volume**, a named disk that survives a restart. This project has twelve of them.

**How do you get a house that you can describe exactly?** The answer: Decide for every store whether it goes or stays, and say why.

- **What we do:** Empty the house by a list, furnish it again with one command, and take a written photo of everything that could change an answer.
- **Sounds right, but:** "The photo says 3 batches and 6 deliveries. So the data is right." The photo says less than that: nothing has changed in number since it was taken. A wrong row that was there on the day of the photo is still there. What the photo is good for is quiet change. One word more in a rule, two rows fewer, and no program crashes: the servers go on answering in a friendly way, just something else. Only the photo notices, and it says where to look.
- **Why:** After that, "which data?" has an answer on one page: this code, these rules, these images, these models, this many rows. And the two lists turn deleting into a decision: a new store has to stand on one of them, or a test fails.
- **How:** (1) `scripts/reset.sh` only talks at first: it prints what would go and what would stay. With `--yes` it deletes, but not if a cluster is still up or the newest backup is older than a day. The logbooks are never deleted. (2) `scripts/fill.sh` furnishes the house again: figures, library and files. (3) `scripts/baseline.py` writes the photo: fingerprints of the files and of what's inside each image, the sealed package that a container starts from (its tag is only a sticker that anybody can move), and counts of the data, not copies. With `--check`, it holds the house against the photo and prints only the differences.
- **How you know it works:** The photo holds `8 files, 21 images, 5 models, 5 data`. And the check says: `Everything is as it was on the page.`

```text
uv run python scripts/baseline.py --check
```

### Lab 96: Three servers, three doors

**The problem:** The last task of the course begins, and it needs no new technology: you know every part. New is that the parts have to work at the same time. Three MCP servers get a door of their own for the final question: finance, the research library and the share prices. Until now, the finance server stood behind a gateway, one front door for several servers (Lab 40). The finance server already checks every caller's certificate and token.

**What else does the finance server need at a door of its own?** The answer: Its own count of how often each caller comes.

- **What we do:** Lay three doors over the big set-up with one small file, and let each of the three servers count its callers itself.
- **Sounds right, but:** "All seven knocks on the door are green. So the door is complete." Take the counting line away. The server runs, and `scripts/capstone.sh check` stays green seven times: with a pass, without one, with a stranger's. The gap only shows when one guest comes a thousand times. One test of our own turns red, and nothing else does. Protection belongs to a place in the building, not to a program.
- **Why:** Every part was fine before, and the gap would have been in between. A brake that lived in the gateway doesn't move along when the server gets a door of its own. When you move a program, ask what its old place did for it.
- **How:** (1) `infra/compose/capstone.yaml` is a small file that Docker Compose, the tool that starts our containers from a list, lays on top of the big one. Finance gets door 8102, the library 8103 and the prices 8113. In front of each stands `127.0.0.1:`, which means: this computer only. (2) One setting, `LARKSPUR_VALKEY_URL`, tells each server where Valkey is, the small, fast store with the buckets of Lab 26. Every caller has one bucket of coins there, the same one for all three doors. Now each server takes the coin itself: every call costs one, and who has none left gets `429`, "too many requests". (3) The price vendor plays a program that somebody else wrote. So it gets no door, none of our folders (`volumes: []`) and one single key, the one for its own door.
- **How you know it works:** Seven `ok` lines for each server, and three times `All checks passed.` In `docker ps`, every door begins with `127.0.0.1`.

```text
scripts/capstone.sh check
```

### Lab 97: Who fetches the facts?

**The problem:** The facts for Maren's question lie behind six servers, and they won't walk to her desk by themselves. Three are the ones with a new door: figures, library and prices. The other three are older: contracts, files and documents. Somebody has to collect them: revenue, cash, the recall, the contracts, the research. There's a language model in the house, and in Lab 68 it planned its own steps quite well.

**Who decides which questions are asked?** The answer: A person beforehand, and code then asks every one of them.

- **What we do:** A person writes the questions. Code asks every one and turns the answers into facts with their sources. Where an answer is missing, there's no fact.
- **Sounds right, but:** "One file is sealed, and we know that it'll say no. Leave that question off the list." Then nobody ever sees that something is missing here, and Maren thinks the page is complete. The analyst asks, gets `denied`, writes the no down with its reason, and doesn't look for another way in. "We asked, and we weren't let in" is a finding, too.
- **Why:** What has to be right, code does. What may be nice, the model may do. A list that a person wrote can be read, argued about and counted, and every question ends in one of four written ways: answered, denied, failed or missing. No zero stands in for a missing number, and no "about".
- **How:** (1) The analyst starts the three older servers itself, on the same computer, so they need no door. Then `ask` knows the four endings. "Try again" or "is down" gets one more try. Any other no is meant, and nobody knocks twice. (2) `work_out` turns answers into facts with exact sums, and every fact remembers which answers it came from. (3) At the end, the model writes a paragraph. It's thrown out if it holds a number that isn't ours. Read it anyway: ours had only right numbers and still two wrong sentences. A check on numbers can't tell whether a sentence is true.
- **How you know it works:** `6 servers are here, 0 missing`. Fifteen of the sixteen questions are answered, and one is `denied`: `this is sealed: it only opens for a program with a fresh pass of its own`. And there's a page of facts, each with its sources.

```text
uv run larkspur-merger
```

### Lab 98: The number from a Friday evening

**The problem:** The analyst's page is full of facts. You believe it, because you built it. Tobias doesn't. He has seen pages on which somebody "just quickly smoothed" a number on a Friday evening, and half a year later two hundred people in a courtroom looked for that one number. Every server keeps a **logbook**, and so does the analyst: a file with one line per call (Lab 45).

**What counts as proof for one number on the page?** The answer: Two logbooks that don't know each other tell the same story.

- **What we do:** For every fact, walk the way back: from the fact to the answer, from the answer to its fingerprint in the analyst's logbook, and from there to the line of the server that answered.
- **Sounds right, but:** "All facts but one are proven. That's nearly there. Print the page." The one without proof would be the one that everybody quotes. So the rule is: one gap, no page. And proving doesn't mean looking whether a number stands somewhere. The sums are done again from the answers: change Quillon's cash from -74.2 to -47.2, and you get `NO PROOF: quillon: change in cash: -47.2 doesn't follow from the answers`.
- **Why:** Two witnesses who don't know each other can't be talked round together: whoever invents an answer in our book has no line for it in the server's. And the question that was refused gets its proof, too. The line with the no shows that we really asked.
- **How:** (1) The thread is the run number. Since Lab 19, every call of one run carries the same number into every logbook that it touches. (2) Four tricks, four proofs. Change a fact: the sums are done again. Change the answer and the fact together: the fingerprint in our book no longer fits. Change our book: each line carries its own fingerprint and that of the line before, and now it no longer fits. Invent an answer: the server's book knows nothing about it. (3) Each line may be a witness only once. We ask finance six questions of the same kind, so six lines look almost alike. If one line could prove two answers, somebody could invent a seventh.
- **How you know it works:** `19 facts, all proven. 19 questions: 18 answered, 1 denied`. There are nineteen questions because the model asked three of its own on top of the sixteen; that there are also 19 facts is chance. Each fact names its witness: for the 298 recalled pumps, it's `finance line 51`.

```text
uv run python scripts/evidence.py
```

### Lab 99: Everybody has just one quick question

**The problem:** So far, there has always been one guest in the house: you. On the day of the decision, both boards, the lawyers and Maren's whole team have "just one quick question", preferably at five to nine. You send a mixed crowd through the three doors. Out of ten callers, five ask finance, three ask the library and two ask for prices.

**How do you find the door that gets full first?** The answer: Compare each server with itself on a quiet day.

- **What we do:** Measure twice, because there are two questions. With all limits on: can one caller knock the house over? Without the limits per caller: what can the machine carry? And compare each server with its own quiet time.
- **Sounds right, but:** "The researchers make every table look bad. Leave them out of the crowd." Forty callers, lovely numbers, and nothing in the table is a lie. It just doesn't say what's missing. The first real day brings the researchers, and everybody is surprised. A load test is as honest as its mix, so the mix belongs next to the number.
- **Why:** "Slow" means nothing without "slower than what". Each server has its own normal, so each one is its own yardstick. And two questions need two measurements, because a brake that works hides what the machine could do.
- **How:** (1) `load/capstone.py` sends the crowd in four steps: 3, 10, 20 and 40 callers at once. The first step is the quiet time that everything else is compared with. (2) `scripts/crucible.sh open` (a crucible is a pot for melting metal) takes the limits per caller away for the test only, and brings them back whatever happens, also when you stop it in the middle with `Ctrl+C`. (3) A real bend stays. With 10 callers, all three were slow, and one step later the finances and the prices were quicker again: most likely, the computer was busy for a moment. The library went on getting slower. So we plan with the step before it bends, 20 callers and 7.5 calls a second. With one question per person and minute, and half as a reserve: 7.5 × 60 × 0.5, about 225 people.
- **How you know it works:** With the limits on, one caller can't knock the house over: about four calls in ten get a `429`, and for the others, the middle answer time stays as short as before. Without the limits, from 20 to 40 callers, the library's middle answer time goes from 1666 ms to 5196 ms, and it answers fewer questions: 1.2 a second instead of 1.7. The middle times of the finances and the prices don't get worse, and both answer more than before.

```text
scripts/crucible.sh open
```

### Lab 100: The question from the first day

**The problem:** On your first day, a letter from Maren held one question: should Quillon Biotherapeutics and Halvenwick Devices merge, and on what terms? Now the proven facts lie on the table. And there's a language model in the house that writes confident pages in seconds.

**Who gives the answer?** The answer: Rules that people wrote down beforehand, applied by code.

- **What we do:** People write down how they want to decide. Code applies those rules to the proven facts. The model may help with the wording. A person signs, and adds three sentences that no program can write.
- **Sounds right, but:** "Let's look at the facts first, and write the rules then. That way, they'll fit the case." They'd fit too well. We'd bend them until the answer that we like comes out, and we wouldn't even notice. So `examples/merger/rules.toml` is written before anybody knows the result: what's a red line, what's the reason for the deal, and what's a condition.
- **Why:** Rules on paper can be read, attacked and changed by people, and the same facts always give the same answer. You can't argue with a model's gut feeling: it's different tomorrow, and nobody can say why. The signature says who stands behind the answer.
- **How:** (1) The order is fixed: red lines first, then the reason, then the conditions. A **red line** is a never, whatever else is good: more than 3 questions without an answer, a recall above 5,000 pumps, a margin under 5 percent, or no proof that the drug and the pump belong together. Whoever starts with the reasons finds the red lines annoying later. (2) A missing fact is a hole, never a zero. A margin that nobody could tell us counts as a broken red line. (3) `scripts/closing_day.sh` runs the whole day once more, from the emptied house at 08:00 to the sealed logbooks at 19:00. The hours are only the names of its nine steps. If one of them stops, you repair it and go on from that hour.
- **How you know it works:** `Yes, but on conditions; and if they aren't met by 30 June 2027, take the licence for the patch pump instead.` (The patch pump is Halvenwick's device, and a licence for it would be the smaller deal.) The main reason: Quillon's drug needs a portion every 30 minutes, and this pump can give one every 10. Two of the five conditions: partners who may leave agree in writing to stay, and Halvenwick puts money aside for the recall. Two things stay unknown: the sealed list of customers, and a scanned page that no program could read. The run took 830 seconds on our computer.

```text
uv run python scripts/decide.py
```

## 🔌 One thing less

| What somebody does | What happens |
|---|---|
| **Two lines at the price vendor.** The price vendor is a program that somebody else wrote. In the list that starts our containers, its lines `env_file` and `volumes: []` are taken out, so it gets the same settings as our own servers. You open the doors, and `scripts/capstone.sh check` knocks on each one. You run nothing else. | **It goes on, and nobody is told.** With our shared settings, a stranger's program could read the data room, the judge's rules, the certificates and every password in `larkspur.env`. Read-only, but read is read. No knock finds that, because nothing is broken: something is open that shouldn't be. Only a test of our own, which reads the list itself, would turn red, and only if somebody runs it. **What you see:** `prices arrive as before, and every knock stays ok` (Lab 96) |
| **The finance server.** You stop the finance server, and then you start the analyst with its sixteen questions. | **It goes on, and names what's missing.** The analyst doesn't stop, and it doesn't guess. Seven questions end as `missing`, each with its reason, and 9 facts are left on the page. No zero stands where a number should be. That's a page with honest holes, and the rules of Lab 100 count the holes before they say anything. **What you see:** `5 servers are here, 1 missing` (Lab 97) |
| **A volume on no list.** A colleague adds a new store with a volume of its own, a named disk for its data. It stands on neither list of the reset: not under what goes, and not under what stays. Then you run the tests of the project. | **Something stops, and a line says why.** A store without a decision would be forgotten, or worse: emptied by accident one day. So a test holds the two lists against the volumes that really exist, and a new one has to be put on a list by a person, with a reason. **What you see:** `FAILED … test_every_volume_is_on_exactly_one_list` (Lab 95) |
| **The language model.** You switch the model off: the analyst runs with `--no-model`, the proofs are written, and then the rules decide. | **Nothing changes, and that's intended.** Code works out the facts, with or without the model. The model's own three questions and its paragraph add colour, and no fact rests on them. And the program that applies the rules has no model in it, no network, and not a single number that isn't from the proofs or the rules. That's why the answer is the same tomorrow. **What you see:** `Yes, but on conditions; …` (Labs 97 and 100) |
| **Two small settings at the copy.** Since Lab 31, row rules hide every row from a login that has no side in the deal, and the login that copies the finance tables to Chicago has none. So it has two small settings. `BYPASSRLS` lifts it above the row rules. `row_security=off` means: if a rule hides rows from me, give me an error. Somebody has tidied away both, because they sound dangerous. | **It goes on, and nobody is told.** The row rules hide everything from this login, so it copies nothing, very neatly. And the one setting that would have complained is gone, too. Only the counts in `scripts/second_site.sh state` would show a `US 0`, if somebody looks. Neither setting is as dangerous as it sounds: the first is for one login that may only read four tables, and the second doesn't switch any rule off. **What you see:** `no error, and an empty copy that thinks it's complete` (Labs 31 and 92) |
| **One line in a logbook.** After the run, somebody changes one word in line 8 of the analyst's logbook. Then the proofs are written. | **Something stops, and a line says why.** Every line carries its own fingerprint and that of the line before it (Lab 45). Change one word, and the line no longer fits its own. Work that one out again, and the next line gives you away. The proof reads the whole book before it believes a single line of it, so there's no page. **What you see:** `NO PROOF: line 8 was changed` (Labs 45 and 98) |
| **The line with trap.** The load test takes the limits per caller away while it measures. The line that begins with `trap` is gone from its script, and you press `Ctrl+C` in the middle. | **It goes on, and nobody is told.** `trap … EXIT` tells the shell: run this when the script ends, however it ends. Without it, three servers go on running without their brake, and they answer as politely as before. Whatever a script switches off for a test, it has to switch on again by itself. **What you see:** `the line "the limits are back" never comes` (Lab 99) |

## 🧩 Your turn: the days around the vote

1. **Every row has a time on it.** A colleague in Chicago sends you this morning's batch report. "Why does every row suddenly have a field `as_of`?" The time in it lies twenty minutes before they asked. Nobody has reported an outage, and the numbers look right. **What does that field tell you first?**

<details><summary>One way to answer</summary>

The answer came from the copy, so home gave no connection. You find: You run `scripts/second_site.sh state`. The outage is over, and home answers again. In Amsterdam, the pulse beats every ten seconds, as it should. The rows are counted on both sides, and the numbers match. The last line gives the age of the copy, and each time you run it, the age is bigger. *Home answers, the counts match, and the copy keeps getting older. What's broken?* The line that carries the changes from Amsterdam to Chicago. A copy that answers isn't a copy that's up to date. Look at its pulse, not at its manners. (Lab 92)

</details>

2. **A name comes back.** On Tuesday, a person asked to be forgotten. The erasure went through every store and wrote its receipt, and on Wednesday her row was gone. On Thursday, somebody deleted the wrong deliveries, and the team took the database back to Monday evening, the last moment that everybody was sure about. On Friday, her row is there again. **What do you suspect first?**

<details><summary>One way to answer</summary>

Thursday's restore brought more back than the deliveries. You find: The restore was done by hand, from Monday's backup, with `scripts/backup.sh restore database` and a time. It worked at once, and the deliveries were back. Then everybody went on working. *What should have followed the restore, before anybody asked a question?* Reading the erasure receipts once more. Every restore brings back the past, all of it. Ask what was in it that you've promised to forget. (Labs 48 and 93)

</details>

3. **One line from the photo.** Two days before the vote, the check against the photo prints a single line: `files: policies  was c06f7bcafcbc40a7, is 112d87bb18d69ed0`. Every server answers, and every knock on the doors is green. A colleague says: "It's only a fingerprint. Take a new photo, and we can go on." **What do you do first?**

<details><summary>One way to answer</summary>

Find out which line changed, and whether you know it. You find: The difference is one word, in two places in `policies/data.json`. In two lists of purposes for which callers may ask, somebody has added `"curiosity"`. Nobody remembers doing it. *How do you find out whether any call has already got through with that purpose?* Search the servers' logbooks for that purpose. When the photo and the house disagree, the house has to explain itself. Find the change before you make it official. (Labs 45 and 95)

</details>

4. **Yesterday's yes.** Yesterday, the program said "Yes, but on conditions". This morning, Tobias changes one number in the rules file and runs it again: `No merger. Take the licence for the patch pump instead.` A board member has heard of it and rings you: "So yesterday's yes was wrong?" **What's different between the two runs?**

<details><summary>One way to answer</summary>

How much not-knowing the rules accept. You find: Under the new answer stands its reason: `1 question without an answer, and more than 0 is guessing`. *What do you tell the board member?* "The yes holds if you accept one sealed question". Don't ask whether the answer is stable. Ask what would turn it, and say that out loud. (Lab 100)

</details>

5. **A new one, and a big one: the mountain rescue.** This one isn't from any lab. The mountain rescue teams on both sides of a border, one in Austria and one in Italy, want one AI helper for their two control rooms. It should answer: which helicopter is free, which hut has beds, what's the weather on the ridge, and where was this hiker's phone seen last? Each team has its own systems. The **medical notes** about a casualty may not leave the country in which they were written. And the helper is needed most in a storm, at night, when half the network is down. **Nobody has built anything yet. Which questions do you ask before the first line of code? Write down as many as you can.**

<details><summary>One way to answer</summary>

**Who's asking?** A name behind every request: a pass for a person, a certificate for a program, both short-lived. (Module 3) **What may this caller see, and who writes it down?** One judge for all servers, and a logbook that can't be changed quietly. (Module 5) **What does the helper do alone, and where does a person say yes?** It may look things up. Sending a helicopter is a decision for a person. (Module 7) **Where does each piece of data stand?** A list of what may cross the border. The medical notes aren't on it, so they aren't over there at all. (Lab 91) **What does it say when a part is down?** In a storm, that's the normal case. An old position that's marked as old is useful. An old one that looks fresh is dangerous, and "I can't know" must never turn into "nobody's there". (Lab 92) **How long until it works again, and who has tried?** A drill with a stopwatch, on a sunny day. (Lab 93) **Who has tried to get in, and what did nobody try?** (Lab 94) **Can you show afterwards where an answer came from?** Two logbooks that don't know each other. (Lab 98) **What can it carry in the night when everybody calls?** A mixed crowd, and each server compared with itself. (Lab 99) **And who decides?** People, with rules that they wrote on a quiet day. The helper lays out facts. (Lab 100)

</details>

## 💬 Say it to somebody

6. **An interviewer, some months from now:** Tell me about a project that you built yourself.

<details><summary>One way to answer</summary>

I built a data room for a merger: a set of MCP servers through which AI analysts could read the data of two companies, and through which nothing else could. Every request had a name behind it, one set of rules decided what each caller saw, and every answer left a line in a sealed logbook. The part I'd show you is the end. The system answered the deal question with rules that people had written first, and every number in that answer leads back to two logbooks. And I know its limits: I've timed a restore, I can say what my load test doesn't show, and my list of attacks has a line for each risk about what they can't show. (Labs 1 to 100)

</details>

7. **Maren Achterberg, deal partner:** On the day of the vote, everybody will ask at once. How many people can it carry?

<details><summary>One way to answer</summary>

About 225, and that number comes with three notes. It's from my computer, with the mix of that day: five of ten asked finance, three the library, two for prices. I took the last step before the library began to bend, 7.5 calls a second, gave each person a minute between two questions, and kept half as a reserve. And the library is the narrowest spot, so that's where a bigger machine would help first. (Lab 99)

</details>

8. **A friend who starts with Lab 1 tomorrow:** You've done all hundred. What should I watch from the first day?

<details><summary>One way to answer</summary>

The four rules in Maren's first letter. An AI reaches the data only through servers that we build. Every request has a name behind it, and every answer leaves a trace. Nothing leaves the data room unless a rule allows it. And all of it runs on our own machines. Nearly every lab serves one of the four. And whenever you build a part, ask what happens when it's missing. The good ones either stop with a clear sentence, or they say honestly what they don't know. (Labs 1 and 100)

</details>

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`.

| Command | What it does |
|---|---|
| `scripts/backup.sh make` | A sealed backup of everything that nobody could make again |
| `scripts/backup.sh check` | Is it ours, is it whole, and can Postgres read it? |
| `uv run python scripts/audit_day.py --open` | All attacks, sorted by risk. First `scripts/open_up.sh` and `scripts/redteam.sh`, then wait a minute |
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
| Sovereign | You decide yourself where your data is, who sees it, and which rules apply |
| Capstone | The last stone on top of a building: here, the final task that needs every part (Labs 95 to 100) |
| Region | A place where computers stand, such as the EU or the US, with its own laws |
| Data residency | The promise in which region data lies |
| Logical replication | The database sends every change on to a copy |
| Staleness | How old a copy is. Every row from ours says it: `as_of` |
| RTO | How long it may take until it works again. A goal, not a measurement |
| RPO | How much work may be lost, in minutes. Also a goal |
| Red team | Invited burglars |
| Coverage | Which risks on the list have at least one attack that was really tried |
| Baseline | A photo of the system, to compare with later |
| Data plane | The part that hands out data: the three servers of Lab 96 |
| Evidence chain | From the fact to the answer, and from there to the lines in two logbooks |
| Mixed load | Different questions at the same time, as real people ask them |
| Bottleneck | The narrowest spot: the part that gets full first |
| Red line | Never, whatever else is good |
| Condition | First this, then yes |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `Stop: the newest backup is older than a day` | No reset without a fresh backup | `scripts/backup.sh make`, then try again (Lab 95) |
| `The key for the price vendor is missing` | The key from Lab 81 isn't in your settings on this computer | Make a new one as in Lab 81, then open the doors again (Lab 96) |
| `NO PROOF: … the server finance knows nothing about it` | The servers write their logbooks into another folder than the one you're reading | `scripts/capstone.sh open`, then a new run: `uv run larkspur-merger` (Lab 98) |
| `scripts/scan.sh plan` ends with `1`, and the answers look right | The scanner ZAP has found something, such as a missing header | `reports/zap/plan.md` says what. Repair it, or write down why it may stay (Lab 94) |
| `turned away` in the load test, although you've chosen `open` | The servers are still running with their limits | Start `scripts/crucible.sh open` again (Lab 99) |
| `STOPPED` in the closing day | One hour didn't work. The lines right below it say why | Repair it, then `scripts/closing_day.sh` with that hour (Lab 100) |

## 💼 Interview questions

1. **"How do you make sure that data stays in one country?"** "I don't copy it in the first place. A list says what may cross the border, and a rule that knows the server's own region says no to the rest. What isn't there can't leak." (Lab 91)
2. **"How do you know that your backup works?"** "I've thrown a database away on purpose, brought it back from the backup, and timed it. The clock only stopped when a real question got the right answer." (Lab 93)
3. **"All your security tests are green. Are you safe?"** "I'd first ask which risks we've tried. My report has a column for "not tried", and one for what the tests can't show. A person watches those." (Lab 94)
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
| `examples/merger/, load/` | The questions and the rules, and the crowd for the test |
| `deal-log/` | Ten memos, from the kick-off to 10-closing.md |

Fell behind, or something got tangled? No stress: [snapshot lab-100 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-100).

## 🏁 Finish line

There's no next module. 🎓 You've built a hundred labs' worth of house, from a small program that reads one file to an answer that you can prove. Show it to somebody, or help a person who's just starting with Lab 1. Goodbye 👋
