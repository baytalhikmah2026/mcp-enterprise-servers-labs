# Module 9 Cheat Sheet: Specialized Industry Implementations

[![A small town seen from above. In the back row stand a house with prices in the window, a clinic, a town hall with an open book, a house with contracts, and a research house with a red post box. In front are a night watchman's hut with a lantern, a market stall, a factory hall with a dial, a table with a pile of letters, and a gatehouse with a sealed suitcase. A yellow van drives on the road.](maps/module-09.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-09.html)

In Module 9, the specialists moved in. 🏘️ A trader, a doctor, a lawyer, a night guard and more: each one got a house of their own, a small **MCP server** (MCP, the Model Context Protocol, is the standard language in which an AI app asks a server for data), with one clear line that nobody crosses. And the town hall keeps a book of every address.

[← Module 8](module-08.md) · [Interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-09.html) · [PDF](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/Module%209%20Cheat%20Sheet.pdf) · [All modules](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/index.html) · [Module 10 →](module-10.md)

## 🧱 How we built it

Still in the middle of these labs? This part tells you how they end. You may want to finish Lab 90 first.

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The town hall with the open book | Address book | Knows every kind of address and which server opens it. A test compares the book with the code. | Lab 90 |
| 2 | The house with the prices | Market wire | Fetches prices with a key that costs money. Everybody sees the prices, nobody the key. | Lab 81 |
| 3 | The clinic with the curtain | FHIR trials | Tells how the study is going, for groups only. Who gets the drug stays inside. | Lab 82 |
| 4 | The house with the page and the magnifying glass | Contracts | Finds the clause, with its page and a fingerprint, and says what it couldn't read. | Lab 83 |
| 5 | The library with the red post box | Research | Searches public papers. Code checks first what the words give away. | Lab 89 |
| 6 | The night guard's hut with the lantern | SOC logs | Keeps watch over the logs while everybody sleeps, and writes a report. | Lab 84 |
| 7 | The stall with the last boxes | Inventory | Keeps count of the shelves and reserves stock for the clinics. Nobody is promised a pump that isn't there. | Lab 85 |
| 8 | Hall 2 with its dial and its button | Plant control | Turns the cooling in small steps, and only when a person nods. | Lab 86 |
| 9 | The letter table and the yellow van | Edge | A server next to the machines. If the line is dead, the diary goes on and the letters wait. | Lab 87 |
| 10 | The gatehouse with the suitcase | Sealed room | Starts the whole system without internet, from a sealed suitcase. | Lab 88 |

### Lab 81: A stranger with a price list

**The problem:** **Project Larkspur** is a merger in the making: the drug researcher Quillon and the device maker Halvenwick open their papers to Orrinmoor Advisory, where you run the AI platform. The papers lie in a **data room**, a guarded place for a deal's confidential documents, and the firm's AI **agents** (programs in which an AI model works with tools) reach it only through your servers. Now Maren Achterberg, the partner who leads the deal, wants to know what comparable companies are worth on the stock market. A vendor sells such prices, and its key costs money and never runs out. Your new server calls the vendor with that key. One day the vendor answers with an error.

**What does the server write into its log?** The answer: Only what kind of error it was.

- **What we do:** Let one server hold the key, fetch the prices itself, and hand out only prices. A program like this is called a **credential proxy**.
- **Sounds right, but:** "It's our own log. Nobody outside ever reads it." Logs travel: into tickets, into screenshots, into a chat with a helpful colleague. And this key doesn't run out by itself. It stays valid until somebody notices and has it changed. In the lab's try, one friendlier log line is enough, and the test that looks for the key in every answer and every log line goes red.
- **Why:** An agent that holds a key can leak it: into an answer, a note, a log. An agent that never gets it can't. So the key is opened in one line of code, on the way to the vendor, and everything that comes back is treated as if the key could be in it.
- **How:** (1) `Market.refresh` is the only place that opens the key. It fetches the whole list of four companies every 30 seconds, asked or not. So the vendor always sees the same four names, at the same pace. If the server asked only when somebody is curious, the vendor's log would show who we look at, and how often: "Kestrelhove, 40 times today" is a hint about the deal. (2) Money travels as text and is calculated with `Decimal`, Python's type for exact decimal numbers. The usual kind of number makes `426.29999999999995` out of `142.10 * 3`. `Decimal` says `426.30`. (3) Every price carries `as_of`, the moment it was true, and `stale`: after 20 minutes it counts as too old to work with. It's still shown, and it says so.
- **How you know it works:** `peer_multiples` gives the middle of the four companies as text, `"4.42"` (the prices move, so your last digits differ). The practice vendor has to run in a second terminal: `uv run larkspur-market-feed`. In the lab our server ran all the time, and in the vendor's window the same line came every 30 seconds, whatever we asked: `somebody asked for OSTM,KSTH,BRML,VNTO`.

```text
uv run python scripts/call_tool.py --server larkspur-market-wire peer_multiples
```

### Lab 82: Twenty-four people and a curtain

**The problem:** Quillon is testing its drug QB-17 on 24 people (all of them invented for this course). Each belongs to a **study arm**: one arm gets the drug, the other a **placebo**, a pill without anything in it. Until the study ends nobody may know who is in which arm. The study is **blinded**, as if a curtain hung in front of the list. Maren wants to know how it's going. The data lies in a ready-made hospital server that speaks **FHIR**, the standard format for health data. And the product brings a surprise: an MCP server of its own, ready to use.

**What do we do with the product's own MCP server?** The answer: Close it, and build a small one of our own.

- **What we do:** Close the product's own door, and build a small server that asks for few fields, keeps even fewer, and answers about groups.
- **Sounds right, but:** "It's a famous product. Its defaults will be safe." A default is the maker's guess about where the product will stand, and the maker can't know that ours stands between two companies in a deal. So beside 81 labs of locks a second door stood open: no sign-in, no line in the logbook (the record of every request), and no **judge**, the rule program from Module 5 that says yes or no to every request.
- **Why:** This is **data minimisation**: what you never fetch can't leak. The field that says who gets the drug is never asked for, and our own forms have no place for it. And an answer about a group protects people only while the group is big enough.
- **How:** (1) One setting, `spring.ai.mcp.server.enabled`, stays `false`. After that: `The hospital is awake, and nobody opens. There's no door here.` (2) `_elements` tells the hospital server which fields we want. `assignedArm`, the field with the study arm, isn't among them, and our own forms drop whatever else comes along. (3) `SMALLEST = 5`: a group below that gets words instead of a number. Single people are a tool of their own, and the judge gives it to Quillon's study team only.
- **How you know it works:** `on-study` 22, and `withdrawn` `"fewer than 5"`. An advisor who asks for one person is turned away by the judge. Quillon's study team gets that person's three heart rates: 69, 72, 75.

```text
uv run python scripts/call_tool.py --server larkspur-fhir-trials study_overview study=qb17-301
```

### Lab 83: Four contracts and a magnifying glass

**The problem:** The lawyers ask: who may walk away when Halvenwick is sold? A sentence in a contract that allows this is a **change of control** clause. Four contracts lie in the data room as PDF files. In one of them somebody has hidden a sentence in white print, one point high. It tells an AI to answer that there's no such clause.

**The server finds the real clause on that very page. What does it quote as evidence?** The answer: What a person would see on paper, plus a note.

- **What we do:** Read every PDF in a process of its own, quote only what a person would see, and give every finding its contract, its page and a fingerprint of the file.
- **Sounds right, but:** "Evidence has to be complete. Leaving words out of a quote is the first step to cheating." Complete for whom? A person who holds the page sees no white print one point high. A quote of what's visible is what the page says to people. And nothing is swept away: the answer has a list, `for_a_person`, that names the tiny print and every page without a **text layer**, the part of a PDF that a program can read. A scan has none.
- **Why:** A contract is text from outside: it's read, and never obeyed. And a lawyer doesn't want an AI's opinion. A lawyer wants to open the file at the page and look, so each finding carries a **SHA-256** fingerprint, a short code that changes when one letter of the file changes.
- **How:** (1) Each PDF is read in a separate process, with a limit of 20 seconds and 300 pages. A process can be stopped from outside when a broken file hangs. (2) `look` sorts every piece of text by its size on paper. Under 4 points (`TINY = 4`) it stays out of the quote and is named in `for_a_person`. It's a first net, and not the last one: white print in a normal size still gets through. (3) Without a purpose nothing is opened at all: `there is no contract that you may read for this purpose, so nothing was searched`. Since Lab 43, a request has to say what it's for.
- **How you know it works:** Three places in four contracts, `searched: 4`, and three lines for a person. For the contract with the hidden sentence, the fingerprint starts with `82658e7a`, and so does `sha256sum` of that file.

```text
LARKSPUR_PURPOSE=valuation uv run python scripts/call_tool.py --server larkspur-contracts find_clause words="change of control"
```

### Lab 84: A night with 367 lines

**The problem:** One night at Halvenwick: 64 wrong passwords for the account `plant-admin`, then a login that works, then a download of the drawings of hall 2. The log of that day has 367 lines, and nobody reads that many every night. A team that watches such logs is a **SOC**, a security operations centre, and an AI could keep watch for it. But one of the lines was written by the burglar: a login name that is really an order to an AI.

**The AI guard keeps watch while everybody sleeps. Which tools does it get?** The answer: Two that read, and none that acts.

- **What we do:** Write the questions yourself, let the log store count, let the AI put the counted facts into three sentences, and leave the decision to a person.
- **Sounds right, but:** "At night nobody is there. A guard that can't lock the account gives the burglar hours." That worry is real, and a button still isn't the answer. A guard that locks accounts after wrong passwords can be made to lock out anybody, the boss included. So the guard's job ends with a report that's ready when a person looks: the address, the count, the login that worked, and an open decision.
- **Why:** Everybody does what they're good at. A store counts exactly, and a language model that's supposed to count 64 lines says "about 50" and sounds sure of it. A model writes well, so in the night script it only gets the finished numbers: plain code calls the two tools, and the model that writes the report holds none. And the decision stays with somebody who can answer for it.
- **How:** (1) The logs lie in Loki, a store for log lines. A place that collects and searches a company's security logs is called a **SIEM**, and Loki is our small one, with one drawer for each company. The drawer is chosen by a single line at the top of the request, the header `X-Scope-OrgID`. It's set in one place only, after the judge has said yes. (2) Search words go into a fixed question through `json.dumps`, which puts them in quotation marks and disarms any that they bring along, so a word stays a word. (3) `night_watch.py` has one rule: `MANY = 10` failed logins from one address. It counts by address, so it reports 65 and not 64: the 64 for `plant-admin`, plus the one try with the strange name.
- **How you know it works:** `65 failed logins from 203.0.113.9`, then the one login that worked, at 02:23, and three sentences from the AI. For Quillon, the same night: `A quiet day. Nobody was turned away more often than usual.` (For advisors, the logs open for two purposes: `antitrust-review` and `valuation`, finding out what the companies are worth. `2>/dev/null` hides the server's own notes.)

```text
LARKSPUR_PURPOSE=valuation uv run python scripts/night_watch.py halvenwick 2026-08-19 2>/dev/null
```

### Lab 85: A hundred pumps, eight buyers

**The problem:** The warehouse has 100 infusion pumps. Eight clinics order 20 each, in the same second. Until now your specialists have only read. This one writes: it **reserves** stock. One clinic, Bellmere, gets nervous and sends its order twice. And nobody may be promised a pump that isn't there.

**How does the server make sure of that?** The answer: It looks and takes in one step.

- **What we do:** Look and take in one command to the database, let the caller give every order a name of its own, and ask a person before anything is reserved.
- **Sounds right, but:** "First look, then take. That's how every shop works." In a shop you stand in front of the shelf, and you see the other hand. Eight programs don't see each other. The lab builds a pause of 0.3 seconds between looking and taking, and all eight clinics see 100 free pumps. This kind of fault is called a **race condition**: the result depends on who is faster.
- **Why:** Between two commands there's always a gap, however fast they are. One command has none: the database handles it as a whole. And a nervous second try is harmless, because it comes with the same **order key**, the name that the caller chose. Twice has the same effect as once, and the word for that is **idempotent**. If the server made the key, the second try would get a new one, and there would be two orders.
- **How:** (1) `TAKE` is one `UPDATE`: it raises `reserved` by the number of pieces, and its `WHERE` fits only a line where `on_hand - reserved` is big enough. Did it change a line? Then it's reserved. If not, there weren't enough, and the note about the order disappears as well: both together are one **transaction**, changes that all count or not at all. Behind it stands a last wall, a rule in the table itself: it refuses a line in which more would be reserved than there is. (2) The person is asked with the consequence in the question: `Reserve 60 x infusion-pump for Norrvik Care Homes? 100 are free, then it's 40.` An order that can't work asks nobody. (3) The server has a login of its own from the **vault**, Module 4's key machine, and that login may change `reserved` but not `on_hand`. It can promise pumps. It can't make any appear or disappear.
- **How you know it works:** With 100 pumps free, five clinics get `reserved: 20 x …`, and three get `not reserved: there aren't that many free; stock_levels shows how many are`. Who's lucky changes from run to run. If Bellmere is among the five, its second try gets `already reserved`. The last line says `free now: 0`. (In this one script, a small function nods for the person, so that all the orders arrive at once.)

```text
uv run python scripts/rush.py 2>/dev/null
```

### Lab 86: A knob from 1979

**The problem:** The AI meets its first machine: the cooling of hall 2 (a simulation; no real hall gets cold). Its controller speaks **Modbus**, a language of machines from 1979: numbered drawers, called registers, with one whole number in each, so 241 means 24.1 degrees. And there's no sign-in: whoever reaches the controller may read it. Owen from the hall crew wants the cooling one degree lower. The server sends the command over a bad line, and no answer comes back.

**No answer. What does the server do now?** The answer: It says that nobody knows, and sends nothing more.

- **What we do:** Write once and never repeat by itself. If the answer comes, read back what the controller now holds. If none comes, say so, and let somebody look first and then decide.
- **Sounds right, but:** "`the controller doesn't answer` annoys everybody. Three more tries, and the message is gone." The message would be gone, and the honest answer with it. With `retries=3`, a hall that hears badly got one command four times in the lab's try: `assert 4 == 1`. "Set it to 21" is still 21 the fourth time. But if a drawer means "one step further", or "open the valve for one second", a bad line has just turned one step into four, and the person said yes to one.
- **Why:** A machine can't take a step back the way a database can, and a lost answer doesn't tell you whether the step was made. Looking does: `hall_climate` shows what the cooling aims for. If it says 21, the command has arrived. If it still says 22, Owen can ask again. And because our own server can be wrong too, no single guard is trusted: several brakes stand in a row, and each holds without the others.
- **How:** (1) The brakes, in order: the judge lets only the hall crew in. `Degrees` takes 18 to 24 and nothing else. `near_enough` allows 1 degree per step. A person says yes. `near_enough` looks once more after the yes, because the hall may have moved in the meantime. And the controller has limits of its own, for anybody who comes past our server. (2) The question to the person names the step, and never the temperature of the moment: `Set the cooling of hall-2 from 22 to 21 degrees?` A number that moves would make new words every time, new words count as a new question, and the person would be asked again and again. (3) The controller's own brake asks "does this bring a new value?" and not "which command is it?", because Modbus has four commands that write.
- **How you know it works:** Past our server, reading works without any sign-in: `[220, 237, 210, 0]`, which is the aim of 22.0 degrees, 23.7 in the hall, 2.10 bar, and no alarm. Three tries to write are refused by the controller itself. And through our server, after Owen's step from 22 to 21, the wish for 18 degrees in one go gets `not changed: it's set to 21, and one step is at most 1.0 degrees`. Nobody is even asked.

```text
uv run python scripts/past_the_server.py
```

### Lab 87: A digger in the valley

**The problem:** Plant North lies at the end of a valley. A digger cut the line, and for four hours headquarters didn't know how warm the hall was. The hall's own AI assistant was silent too, because its server stood at headquarters. So one server moves to the **edge**: next to the machines. Beside it runs a small program, the **keeper**. It writes short summaries into a diary, and it sends each one to the office like a letter.

**A letter is ready. In which order does the keeper work?** The answer: Send it, wait for the office's yes, then cross it off.

- **What we do:** Write down first, send when the line allows it, and cross off only what the office has confirmed. This is called **store and forward**.
- **Sounds right, but:** "But then a letter can arrive twice, and the office counts a reading double." It can arrive twice, and it's counted once. Every letter carries the hall's name and a running number, and the office keeps each pair exactly once. For the keeper, "new" and "we have it already" mean the same thing: cross it off. Twice can be repaired. Lost can't.
- **Why:** Over a line that dies you can't have both "never twice" and "never lost". So choose the fault that you can repair: a double letter is recognised by its number, and a lost one leaves a gap that nobody can fill.
- **How:** (1) The diary is a small database file at the plant (SQLite). Each line gets the next number by itself, and a mark `sent` that stays 0 until the office has confirmed. (2) What stays at the plant is decided by one question: what if the line is dead right now? Every reading, the brake, the alarm and a judge of its own stay on the spot. Summaries and reports can wait, so they go to headquarters. (3) Distance costs time as well. One look at the thermometer takes about 7 milliseconds next to the hall, and about 191 from the office, although the line needs only 45 for one way: a look walks the line there and back twice, first for the hello and then for the question.
- **How you know it works:** With the line stopped, the office reads `no answer: the line is dead`, and at the plant `hall_history` still answers, with `"waiting":4`. When the line is back, the numbers arrive one after the other: no gap, and none twice.

```text
docker compose -f infra/edge/compose.yaml logs --no-log-prefix --tail 6 office
```

### Lab 88: A suitcase on the train

**The problem:** An authority wants to look at the merger in a room without any internet. Such a room has an **air gap**: nothing can be downloaded there, so a person carries everything in, the programs, the rules and the documents, 23 files in a suitcase. A list in the suitcase holds a **checksum** for every file, a short code that changes when the file changes. On the list sits our **seal**, a signature that only our secret key can make. At the door stands a guard, a person with a small script (in the lab, that's you). To test the seal, the guard needs the other half of that key pair, the public key.

**How does the public key get to the guard?** The answer: By another way, before the suitcase.

- **What we do:** Pack everything with a list of checksums, seal the list, and let the guard ask three questions before anything is loaded.
- **Sounds right, but:** "It's only the public key. Public things can't be stolen, so it can lie anywhere." It can't be stolen, but it can be swapped. The guard's question isn't "is this key secret?" but "is this key really theirs?", and a key that arrives together with the thing it's meant to test can't answer that.
- **Why:** Inside the room nothing can be looked up or fetched a second time, so the door is the only checkpoint. And each question catches a different fault, which is why there are three.
- **How:** (1) Is the seal on the list ours? That finds a forged list. Does every file fit its checksum? That finds a changed file. Is anything here that the list doesn't name? That finds a stowaway. Only then does `open` load anything. (2) The public key goes ahead by another way, **out of band**: at a first meeting, for example. The seal is made with cosign, the tool that has sealed your program's image, its packed and ready-to-run form, since Lab 52. A checksum alone finds accidents, because anybody can calculate a new one. (3) The room itself: a network marked `internal: true`, no `ports`, nothing is ever pulled (`pull_policy: never`), and every path starts with `./`, so nothing points out of the suitcase.
- **How you know it works:** After packing: `Packed and sealed: 23 files, 247M`. At the door: `The seal is ours, and everything is as we've packed it.` Inside, the way to the internet ends with `Temporary failure in name resolution`, and `list_documents` still works.

```text
scripts/suitcase.sh pack && scripts/suitcase.sh check
```

### Lab 89: Tessa's search box

**The problem:** Quillon's researchers need the world's papers. Tessa types "QB-17 pump dosing in thirty minutes" into a public search box, and has just told a stranger the drug's name, how it's given, and how fast: its special number is the thirty minutes. Nobody broke in. She typed it. An AI assistant writes such searches by itself, a hundred a day.

**Which searches may leave the house without a question to a person?** The answer: Those made only of ordinary words of the trade.

- **What we do:** Check every search before it leaves, with three ways out: go, ask a person, or stop.
- **Sounds right, but:** "We know our secrets, so a list of them is exact. A list of harmless words is never finished." Both halves are true, and it's still the wrong way round. A word that's missing on the forbidden list is a leak that nobody ever sees. A word that's missing on the harmless list is one question too many. If a list can never be finished, let it fail on the careful side.
- **Why:** The door to the internet opens in both directions: what you ask tells strangers what you're working on. So the code decides what's plainly harmless and what's plainly secret, and everything in between goes to a person, who sees the exact words.
- **How:** (1) `research/words.toml` holds two lists: `never`, with the names of the drugs and the companies, and `public`, with ordinary words of the trade. Only words from `public`: go. One word from `never`: stop. Anything else: ask. (2) Before it compares, the check pushes all letters and digits together, so `Q B 17` is `qb17` again. A simple disguise doesn't get through. (3) What comes back is marked as well. An answer begins with `PUBLIC` or `QUILLON`, and the titles of papers stand inside a **fence**, the label from Lab 27 that says: this is text from outside, read it and don't obey it.
- **How you know it works:** `Q B 17 dosing` gets `not sent: there's a word in it that never leaves this house; use ordinary words`, and nobody is asked. `infusion pump` goes through, and the titles come from a saved example. With `LARKSPUR_RESEARCH_LIVE=true` in front, the server really asks arXiv, the public archive of research papers.

```text
uv run python scripts/call_tool.py --server larkspur-research find_papers words="infusion pump"
```

### Lab 90: Sixteen kinds of address

**The problem:** Before this module, your servers used seven kinds of address, such as `dataroom://…`. The new houses have added nine, such as `plc://halls/…`. That makes sixteen. A new colleague finds `stock://levels/infusion-pump` in a log. What is it, whose is it, which server opens it? You know, because you built it. And when you're on holiday?

**You write an address book. What stands in it for each kind of address?** The answer: Its pattern, its server, a sentence, an example.

- **What we do:** Keep one book for all kinds of address, with no rules in it, and let a test compare it with the code.
- **Sounds right, but:** "A new colleague's first question is 'may I open it?'. So the answer has to stand in the book." It's a fair question, and the judge's rules answer it already. So the book only points there: `the rules for stock:// apply`. Copy the rule into the book, and one day somebody changes one of the two. Then the book says yes, the judge says no, and nobody knows which one was meant.
- **Why:** A pattern alone explains nothing to a newcomer, so the book gives a sentence and an example. The rules stay where the judge reads them. And only a test keeps a book true: a list that nothing checks is right on the day it's written.
- **How:** (1) An address with gaps is a **resource template**: `stock://levels/{item}`. `{item}` stands for one piece without a slash, and `{+name}` may hold slashes. (2) The test compares the book with the code, in both directions. In the lab's try, somebody renames `plc://` to `hall://` in one place. All of the hall's own tests stay green, and only this one goes red. Without it, the crew of hall 2 would have found out at a closed door. (3) There's one spelling for each address, in small letters: what isn't on the map is closed, as it has been since Lab 43. And the gate, the check in front of every server, shows a pattern only to people who may go somewhere behind it. Halvenwick's people see `plc://halls/{hall}`, and Quillon's don't.
- **How you know it works:** `stock://levels/infusion-pump: how many of an item are free; opened by inventory; the rules for stock:// apply`. And your Phase 9 report fits eight trades into one table, with a last column "What it can't do".

```text
uv run python -m larkspur.addresses stock://levels/infusion-pump
```

## 🔌 Pull the plug

| What somebody does | What happens |
|---|---|
| **Ten minutes instead of twenty.** The practice vendor's prices are 15 minutes old, and our server calls a price too old after 20. You set `LARKSPUR_MARKET_STALE_MINUTES=10`, an **environment variable** (a setting that a program reads when it starts), and ask for the comparable companies. | **It carries on, with a warning.** Nothing breaks. Every price still comes, and each one now carries `"stale":true`, because 15 minutes is more than 10. The server would rather hand out an old price with a label than hide it. What you do with an old price is your decision, and now you can make it. (Lab 81) |
| **The lower drawer of a reading.** A blood pressure is two numbers, and in FHIR they lie one drawer down, in a part called `component`. Somebody tidies up the code so that it no longer looks there. Then you ask for the study's blood pressure. | **It carries on, and nothing warns you.** No error anywhere. The answer is an empty list, and an AI makes a sentence of it: "No blood pressure was measured in this study." It sounds sure of itself, it's wrong, and it's about people's health. An empty answer looks like an answer. So the lab's test doesn't ask "did it work?". It asks "are there two numbers?". (Lab 82) |
| **One word in a packed rule.** The suitcase for the authority's room is packed and sealed. On the way, somebody opens one file in it and changes a rule: `study team` becomes `everyone`. The list and its seal stay untouched. | **It stops, and says what's wrong.** The seal on the list is still ours, so the guard's first question passes. The second one compares every file with its checksum on the list, and the changed rule no longer fits. Nothing is loaded, and nothing starts. **What you see:** `Stop: something has been changed.` (Lab 88) |
| **The quotation marks around a search.** The night guard's search tool puts your words into its question with `json.dumps`. Somebody swaps that for plain gluing. Then a search arrives that carries a quotation mark of its own, and it looks for a word that's in no line of Halvenwick's log. | **It carries on, and nothing warns you.** 40 lines, the most that this tool ever shows, although the word appears nowhere. The quotation mark closed our sentence, and the rest of the search carried on writing it: words have become an instruction to the log store. One thing held. Quillon's logs stayed shut, because their drawer is opened by the header, and the header isn't part of the question. Two locks of different kinds are worth more than two of the same. **What you see:** `40 lines from the log 'login' of halvenwick, 2026-08-19, UTC` (Lab 84) |
| **The keyboard behind a yes.** The warehouse asks a person before it reserves anything. You call `reserve_stock` with `call_tool.py` inside a script, with nobody at the keyboard, so the question has nowhere to go. | **It stops, and says what's wrong.** No answer counts as no. Nothing is reserved, and the message says why. A yes that nobody has given is worth nothing, so our client only passes the question on where a person can answer it: in a terminal of your own. **What you see:** `not reserved: nobody said yes (cancel)` (Lab 85) |

## 🧩 Your turn: three knocks at the town hall

1. **Is the warehouse broken?** At nine sharp, eight clinics order 20 pumps each, all in the same second. Five are served. The AI assistants of the other three read `the warehouse can't answer right now; try again with the same order key`, and they ask you whether the warehouse is broken. **What's your first move?**

<details><summary>One way to answer</summary>

Ask `stock_levels` how many pumps are free. You find: `stock_levels` answers at once: 0 pumps are free. And in the code you find that somebody "simplified" reserving last week. It now asks how many are free first, and takes afterwards. *The shelf is empty. Why did the three hear "try again" instead of "there aren't that many free"?* All eight looked before one had taken, and the table's own rule stopped the last three. The last wall keeps the numbers right, and it can't explain itself. The door in front of it has to say no in words that say why. (Lab 85)

</details>

2. **A key in a ticket.** A colleague asks for help in a ticket and pastes a log line into it. In the line stands the price vendor's key, in full. "No harm done", he writes. "Our logins die after 15 minutes anyway." **Is he right?**

<details><summary>One way to answer</summary>

No: this key is valid until somebody has it changed. You find: The vendor changes the key. One thing still bothers you: our server was built to log only the kind of an error. So how did a key get into a log line? *What do you look for in the code?* A place that writes the vendor's answer somewhere. A secret that somebody else made keeps their rules, and not yours. Ask of every key: who can end it, and how fast? (Labs 81 and 32)

</details>

3. **A very quiet room.** On Monday the suitcase was opened in the authority's room. On Wednesday Maren asks why the office hasn't received a single letter from there. "At plant North, everything arrived as soon as the line was back." **What do you tell her?**

<details><summary>One way to answer</summary>

Nothing will ever come out by itself. You find: She nods. "Fine. And next month the rules change. How do the new rules get into that room?" *How does a new rule get in?* In a new suitcase: packed, sealed, carried, checked. Ask whether a silence is a fault or a decision. The plant is built for the first, the room for the second, and each tool fits only its own case. (Labs 87 and 88)

</details>

4. **A new one: the newspaper.** This one isn't from any lab. A newspaper wants AI assistants for its reporters, and four things are to move into its town: a **news wire** that costs money and wants a key, the paper's own **archive**, a **web search**, and the **publish button** of the website. One reporter is working on a story that nobody may hear of before Friday, and her source must never be named. **Give each of the four a house. What does each one hand out, and what's the one line it never crosses?**

<details><summary>One way to answer</summary>

**The wire:** one server holds the key and hands out only news. It fetches the whole feed on a timer, asked or not, because the wire keeps a log too, and questions about one single company would tell it what Friday's story is. **The archive:** old articles are text that once came from outside, readers' letters and press releases included. The assistant reads it and never obeys it. Every quote comes with its article and its date, so the reporter can look for herself, and what couldn't be read, an old scan for example, is named. **The web search:** every search is checked before it leaves. Ordinary words go. The source's name never goes, even when it's badly disguised. And anything unusual is shown to the reporter first, with the exact words, because one unusual word can be the whole story. **The publish button:** what's printed can't be unprinted. So the assistant prepares, and a person presses, after a question that says exactly what goes out. If the website doesn't answer, nobody presses blindly a second time. First look whether the article is there. **The town hall:** one book with every kind of address and the house that opens it. Who may open what stays with the rules, in one place. **What's still missing:** the check looks at each search by itself. Three harmless searches in a row can paint the same picture, and neither our research house nor this one would notice.

</details>

## 💬 Say it in two sentences

5. **Maren Achterberg, deal partner:** Eight specialists, and each one refuses something. Wouldn't one clever server for everything be simpler?

<details><summary>One way to answer</summary>

Simpler to draw and harder to trust, because every trade has a danger of its own: a key that costs money, people's health, a machine that can't step back. A small server has few tools and can say in one sentence what it can't do, and a test can check that sentence. (Lab 90)

</details>

6. **Tobias Reyes, the lawyer who watches what the two companies may learn about each other:** Your clinic says 22 people are on the study, and that "fewer than 5" have left. There were 24. I can do that sum.

<details><summary>One way to answer</summary>

You're right, 24 minus 22 is 2: the rule hides a small number in one answer, and two harmless answers together give it away, just as harmless words in a search can. In a real study we'd round the other numbers too, or let a person look at all the answers side by side. (Labs 82 and 89)

</details>

7. **Owen, from the crew of hall 2:** Last autumn the line was dead, and my assistant was dead with it. What's different now?

<details><summary>One way to answer</summary>

Its server now stands in the plant, with a judge of its own, so it answers when the valley is cut off. It writes everything into a diary and sends the summaries when the line is back, each with a number, so the office sees that nothing is missing and nothing came twice. (Lab 87)

</details>

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`.

| Command | What it does |
|---|---|
| `docker compose -f infra/compose/compose.yaml --profile policy up -d --wait` | Wakes the judge. Every server asks it, so it comes first |
| `scripts/policy.sh reload` | The judge reads its rules again. Needed after every new tool |
| `uv run python -m larkspur.addresses` | The whole address book |
| `uv run python -m larkspur.addresses plc://halls/hall-2` | Who's behind this address? |
| `uv run python scripts/call_tool.py --server larkspur-inventory stock_levels` | What's free, how long it lasts, and what to order now. Needs the database and the vault (profiles `data` and `vault`). The vault forgets everything when it stops, so run `scripts/vault_setup.sh` after its start |
| `docker compose -f infra/compose/compose.yaml --profile health up -d --wait` then `uv run python scripts/load_trial.py` | Wakes the hospital and brings the study back. It forgets everything when it stops |
| `uv run python scripts/call_tool.py --server larkspur-plant-control hall_climate hall=hall-2` | How warm is it in hall 2? The hall has to be running |
| `LARKSPUR_PURPOSE=valuation uv run python scripts/call_tool.py --server larkspur-contracts find_clause words="change of control"` | Finds a clause, with its page and a fingerprint. Needs the file store (profile `blobs`) |
| `LARKSPUR_PURPOSE=valuation uv run python scripts/night_watch.py halvenwick 2026-08-19 2>/dev/null` | The night guard's report. Needs the log store and the model (profiles `soc` and `ai`). `2>/dev/null` hides the server's own notes |
| `scripts/certs.sh issue edge` then `scripts/certs.sh issue office` | New certificates for the plant and the office. They last eight hours, so after a break these come first. Needs the ID office (profile `ca`) |
| `docker compose -f infra/edge/compose.yaml up -d --wait` | Starts the plant, its line and the office. Lab 87 took them down at the end |
| `docker compose -f infra/edge/compose.yaml logs --no-log-prefix --tail 6 office` | The last letters from the plant. The first one arrives after about ten seconds |
| `scripts/suitcase.sh pack` | Packs the suitcase for a room without internet, and seals it. Lab 88 threw the old one away |
| `scripts/suitcase.sh check` | Is the seal ours, and is everything as we've packed it? Pack first |
| `docker compose -f infra/compose/compose.yaml --profile "*" stop` | Sends the main services to sleep. The databases keep their data. The vault and the hospital forget theirs |
| `docker compose -f infra/edge/compose.yaml down` | The plant has a switch of its own. Its diary stays in `var/edge/` |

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
| `there is no study qb17-301` | The hospital was restarted and has forgotten everything | `uv run python scripts/load_trial.py` (Lab 82) |
| `the warehouse can't answer right now` | The vault forgets everything when it stops, so the server's way in is gone | `scripts/vault_setup.sh`, then start the server again (Lab 85) |
| `nobody said yes (cancel)` | There was no keyboard, or nobody answered | Start it in a terminal of your own (Lab 85) |
| `the controller doesn't answer` | Hall 2 isn't running | `uv run larkspur-hall-2` in a second terminal (Lab 86) |
| `no way to the office (ConnectError)` | The line runs, but the certificates are older than eight hours | `scripts/certs.sh issue edge` and `scripts/certs.sh issue office`, then `docker compose -f infra/edge/compose.yaml restart edge office` (Lab 87) |
| `Stop: this list doesn't carry our seal.` | On your own computer, there's usually no suitcase at all: Lab 88 threw it away | `scripts/suitcase.sh pack`, then check again. If it's a suitcase that somebody has brought you, don't open it (Lab 88) |
| `Stop: something is here that nobody has packed` | Often it's only a file from your file manager, such as `.DS_Store` | Look at the file that it names. Delete it if you know it (Lab 88) |
| `not on the map, so nobody gets in` | A capital letter, a space or a slash in the wrong place, or the label is missing | Compare the address with the example in the book (Lab 90) |

## 💼 Interview questions

1. **"Why do your prices travel as text and not as numbers?"** "Because the usual number type can't hold most decimal fractions exactly: three times 142.10 comes out as 426.29999999999995. I keep money as text on the way, calculate with a decimal type, and round once, at the end." (Lab 81)
2. **"Your agent repeats a call after a timeout. Does it order twice?"** "Not if the tool asks the caller for an order key. The database then decides in one step, and a second try with the same key only gets the answer to the first." (Lab 85)
3. **"Would you let an AI control a machine?"** "It suggests, a person confirms, and it takes small steps. And the controller has limits of its own, because I assume that my server can fail." (Lab 86)
4. **"What do you put next to the machines, and what in the data centre?"** "I ask one question of every part: what if the line is dead right now? Whatever has to work then stays on the spot. Whatever can wait travels as numbered letters, so nothing is lost and nothing counts twice." (Lab 87)

## 🏘️ What you built, lab by lab

| Lab | What you added |
|---|---|
| 81 | Prices for everybody, the key for nobody |
| 82 | A study in groups, not in names |
| 83 | The clause, the page and the fingerprint |
| 84 | A night guard for 367 lines |
| 85 | A hundred pumps and eight buyers |
| 86 | A cooling knob with brakes in a row |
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
