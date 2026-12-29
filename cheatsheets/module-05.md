# Module 5 Cheat Sheet: Authorization & Compliance

[![A small courthouse seen from the front. In the middle a judge sits at a high bench with a rulebook and a gavel. On the left a visitor stands before a gate with a scanner, next to a globe with a small fence around Europe. Behind the gate stands a board with four rows of keys, and behind that a shelf of folders with coloured labels. In front lies a big logbook with a chain and a wax seal. On the right are a desk with a lamp and a letter with black bars, a stand with a red lever, a desk with a report, and a shredder with a receipt.](maps/module-05.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-05.html)

Module 5 gave your servers a conscience. ⚖️ Picture a small courthouse inside your building: every request walks through the same gate, one judge decides, and a clerk writes it all down before anything happens. And there are things here that only people may do, such as pulling the red lever. On this page the hall is empty again: ten questions come in, you decide what to do about each, and the courthouse grows.

[← Module 4](module-04.md) · [Interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-05.html) · [PDF](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/Module%205%20Cheat%20Sheet.pdf) · [All modules](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/index.html) · [Module 6 →](module-06.md)

## 🧱 How we built it

Haven't done these labs yet? This part gives away their surprises. Come back to it after Lab 50.

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The gate with the scanner | Context | Every request, every time: whose key card, which computer, how fast? A stolen secret on a strange computer stops here. | Lab 41 |
| 2 | The board with four jobs | Roles | Each person has a job, and each job has its tools. The agent can't show up as the lead, and you only see the tools that are yours. | Lab 42 |
| 3 | Folders with coloured labels | Labels | Each place has an owner and a sensitivity, and the most exact label wins. A purpose opens the clean team's folders. | Lab 43 |
| 4 | The judge with one rulebook | OPA | All eight servers ask the same judge. The rules are one file with tested stories, and a change needs no restart. | Lab 44 |
| 5 | A bound book with a chain and a seal | Logbook | One line before anything happens, and one after. Each line holds the fingerprint of the line before. | Lab 45 |
| 6 | The desk with the black marker | Redaction | Patterns find numbers and addresses, a reading model finds names. Only the copy that leaves is covered. | Lab 46 |
| 7 | The red lever | Oversight | A page shows people what the assistant is used for and what it refused. One pull stops every server, and the reason goes to every caller. | Lab 47 |
| 8 | The shredder with a receipt | Erasure | Counts one person's copies in five stores, erases them all, and signs a receipt that doesn't say the name. | Lab 48 |
| 9 | The globe with a fence | Regions | An address book says where a caller is. A letter with a home in Europe is only read there, whoever asks. | Lab 49 |
| 10 | The report with a line to sign | Evidence | Code counts, a table links each number to its law, and a person signs. It says what you can prove, and what you can't. | Lab 50 |

### Lab 41: The thief with a real badge

**The problem:** Tobias Reyes is the firm's counsel for the clean team: the lawyer who makes sure that Quillon and Halvenwick don't learn each other's secrets too early. His first question: "If somebody steals a badge tonight, what do they see tomorrow morning?" So you play the thief. Somebody got hold of the AI agent's secret. That's the password with which the agent fetches its **token**, the signed key card from Module 3 that says who is calling. The thief sits at a guest laptop, and that laptop even has a real **certificate**, a computer's badge, from your own badge office.

**The next morning the thief asks the data room for its list of documents. What comes back?** The answer: The whole list, from the deal brief to Halvenwick's supply agreement.

- **What we do:** Collect everything you know about one request in a small record, the **caller's context**: whose key card, which computer's badge, how many calls in the last minute. One gate looks at it before every request, in all eight servers.
- **Sounds right, but:** "The key card has run out by morning. It only lives five minutes." A stolen card is useless after five minutes, that's true. But the thief holds the secret, and fetches a fresh card whenever the old one runs out. From then on, only the things around the call can give the thief away.
- **Why:** The thief's first try brought back the whole list of documents. A key card answers one question only: who? The computer and the pace belong to this single request, and they can be wrong when the name is right. That's the idea called **zero trust**: nobody is trusted just for being inside already.
- **How:** (1) The gate asks three things. Is there a name? Is this computer on our short list? And is the pace human? More than 120 requests for data in one minute is somebody emptying the shelves. The turnstile from Lab 26 wouldn't stop them: two requests a second are no flood. (2) This gate is new, and it stands inside each server, right behind the door. The guard from Lab 29 stands outside, at the front door: the WAF, a filter that reads every message before your servers do. He tells the gate the computer's name. He writes it himself and throws away whatever the caller wrote there. So the switch that says "a guard stands in front of me" is on only where one really stands. (3) The record is frozen, so no later step can scribble on it.
- **How you know it works:** The thief tries again and gets, twice: `Turned away: your token is fine, but it doesn't belong on this computer`. And the server's log has a line for Tobias, with the caller and the computer: `service-account-larkspur-agent`, on `guest`.

```text
uv run python scripts/call_tool.py who_am_i
```

### Lab 42: Owen wants to look things up himself

**The problem:** Two people join the deal today. Tobias gets an account at last, and Owen Tarrant from Halvenwick wants to look things up himself. Maren Achterberg is the partner who leads the deal. So far, only one thing decides about the tools: the **scopes** on the key card, from Lab 24. They say what a program may do for you: read and search, or also use `write_note`, which saves a note that the AI will read later. Owen signs in through the same program as Maren, so his card carries the same scopes as hers.

**What is missing, so that Owen can read and can't write?** The answer: A job for each person, and a table of tools for each job.

- **What we do:** Give every person a job, a **role**, in Keycloak, your sign-in office from Module 3, so that it's signed into the key card. Write one table: which group of jobs may use which tool. The gate reads the table before a tool runs, and it shows each caller only their own tools.
- **Sounds right, but:** "Write the allowed jobs above each tool, right in the code. It's one short line per tool." You'll meet that at work, and it is short. But it can't change the list of tools that a caller is shown. And when somebody leaves the line out, that tool is open to everybody. In a table it's the other way round: a tool that was left out is for nobody.
- **Why:** What a program may do and what a person may do are two questions. The scope answers the first. A job answers the second in a way that survives Monday mornings: you write down once what a job may use, and after that you only say who has which job.
- **How:** (1) Four jobs: the lead of the deal (Maren), the clean team (Tobias, and the agent), and the staff of each company (Ines for Quillon, Owen for Halvenwick). The sign-in office also knows which program may carry which job. The agent can never show up as the lead, whatever somebody clicks by mistake. (2) The table speaks about groups of jobs, such as `advisors`. A new tool is one line in it, and a lawyer can read the whole of it on one page. (3) The list of tools is filtered as well, and marked as private, so that no client keeps one caller's list for the next caller. The check at the call itself stays.
- **How you know it works:** A rival bidder's AI has an account, a real badge, a real key card and the right scope. It hears `nobody has given you a role here`. Owen signs in and tries to save a note: `your role doesn't include this tool`.

```text
"write_note": "advisors"
```

### Lab 43: Quillon's research plans

**The problem:** Owen from Halvenwick may read documents: that's part of his job. But the tool takes the name of any document, and Owen types the name of Quillon's research plans. They open. His job lets him use the tool, and that was all anybody asked. The clean team is the opposite worry. Its members are advisers who may see both sides, because somebody has to compare the two companies before the merger. Should they see everything, always?

**What has to be compared before a document opens?** The answer: A label on the place with what the caller needs it for.

- **What we do:** Give every place a label: whose side, and how sensitive (`open`, `internal` or `clean-team`; Lab 46 adds a fourth, `personal`). A clean-team place also lists the purposes that open it. The caller names a purpose, such as `recall-check`, and a small set of rules compares the two.
- **Sounds right, but:** "Compare the caller's company with the document's company. That's all it takes." It sends Owen back to his own side, and that's half of it. The clean team sits on neither side and may see both. So a clean-team folder asks one more thing: what do you need it for? A recall check opens Halvenwick's contracts. It doesn't open Quillon's research.
- **Why:** A job says which tools you may use. It can't say which document, or for what reason. Those are facts about the thing and about this one request, so they're written down where the thing is, and asked at every request. The trade calls it ABAC: rights that come from attributes, which is another word for such facts.
- **How:** (1) Labels belong to places, and the most exact place wins: `quillon/research/` beats `quillon/`. Each address has one spelling only, so nobody reaches a drawer under a second name. (2) The purpose travels next to the arguments of a call, never inside them. The model fills in the arguments, and a helpful model would happily invent a reason. And only a purpose that you're cleared for counts: the sign-in office signs that list into your key card. (3) A no never says whether the thing exists. The side doors follow the same rule: lists, search and suggestions don't name what you may not open.
- **How you know it works:** Somebody from Quillon asks for Halvenwick's supply agreement: `this belongs to the other side of the deal`, and their list shows three documents, with no word of the others. The agent gets the same contract with the purpose `recall-check`. With `antitrust-review`, the question whether the merger would hurt competition, it hears `you aren't cleared for the purpose 'antitrust-review'`.

```text
uv run python scripts/call_tool.py --purpose recall-check read_document document=halvenwick/contracts/supply-agreement
```

### Lab 44: One word in the rulebook

**The problem:** "Why do I need a programmer to change a rule?" Tobias asks. Because the rules from Labs 42 and 43 are code inside each of your eight servers. On the day one server is forgotten, two servers give two answers to the same request. So the rules move out, into one file that a small judge reads. The judge is a program called OPA, the Open Policy Agent, and all eight servers ask it before they do anything. A lawyer can read the file, and now everything depends on it. Today Tobias says the recall check is finished. He takes the word `recall-check` off the label of the contracts.

**Tobias hands his change to the judge. What happens?** The answer: The hand-over stops, and names a story that now ends differently.

- **What we do:** Put the rules into one file, `policies/access.rego`. Rego is the language that OPA reads. Keep the short stories next to it, each with its expected answer. One script checks the spelling, plays the stories, and only then hands the rules to the judge.
- **Sounds right, but:** "The judge takes it at once. That's what one rulebook is for." It does take changes in seconds, and no server restarts. But first a script plays a list of short stories, each with the answer you once agreed on. A story that ends differently has to be changed on purpose. Otherwise a slip of one word would open or close a door in eight servers at the same moment.
- **Why:** One rulebook means one answer for all eight servers. It also means that one slip reaches all eight. The stories are the brake: a yes can't turn into a no by accident, and a no can't turn into a yes.
- **How:** (1) The rulebook starts with `default allow := false`. Every yes has to be earned by all its conditions. Written the other way round, "yes, unless something speaks against it", every forgotten reason would be an open door. (2) The gate believes one thing only: a real `true`. An answer that is polite and empty isn't a yes. (3) The old Python rules stay in your tests as a second opinion. Both judges have to agree on every story.
- **How you know it works:** The first hand-over stops, and the judge keeps the old rules. Tobias changes the story to a no and reloads: `The judge has the new rules.` The next recall check on the contract hears `it needs a purpose, one of: valuation`. And `docker ps` shows that not one server was restarted. Afterwards the word goes back in, because the next labs need the recall check.

```text
scripts/policy.sh reload
```

### Lab 45: The auditor's notebook

**The problem:** The auditor sits down across from you and opens a notebook. "Who read the supply agreement this week? And how do I know that nobody has tidied up this list before I came?" You do have a log, since Lab 19: one line for every request, as plain text. Anybody who gets hold of that text can change a word in it, and afterwards it looks as good as before.

**What makes a changed line show?** The answer: Every line carries the fingerprint of the line before it.

- **What we do:** Write a logbook. One line when the judge has decided, before anything happens, and one when the answer is ready. Chain every line to the one before. And from time to time, sign the newest fingerprint and keep that note somewhere else.
- **Sounds right, but:** "Keep a second copy of the log on another disk. If the two differ, somebody cheated." And which of the two is the true one? Whoever tidies one copy tidies the other, if both lie within reach. A chain needs no second book to show a change, because the book stops fitting together by itself. What you keep elsewhere is tiny: one signed note of the newest fingerprint.
- **Why:** A fingerprint depends on every letter of its line. So no line can change without breaking the link to the next one. Somebody patient could work out all the later fingerprints again. But then the newest one no longer matches the signed note, and the forger can't sign a new one.
- **How:** (1) First the line, then the tool. If the line can't be written, the call is refused: nothing may happen without a record. (2) The book holds who asked, for what purpose, which place, and the answer. Of a tool's arguments it keeps only the names, never the values. A search for a patient's name would otherwise put that name into a book that nobody may ever change. (3) The signed note is the **seal**. Its secret key lies outside the project. The seals lie in Git, where everybody can check them.
- **How you know it works:** `audit.py show supply-agreement` prints two lines: a no without a purpose, and a yes with `recall-check`. That was the first question. For the second you change one word in the book, and the check says `PROBLEM: line 3 was changed`. (Your line number may be another one.)

```text
uv run python scripts/audit.py verify
```

### Lab 46: Names in the letters

**The problem:** Two customers have written about the recalled pumps. Femke Oosterdijk of Norrvik Care Homes reports two pumps that ran too slowly. Aoife Brannigan of Bellmere Clinics has kept three valves in a labelled bag. The letters hold names, phone numbers and a bank account. The AI should read them, because they matter for the deal: which batch, how many pumps, what happened. It doesn't need to know who wrote them. So the copy that goes out gets black bars, like a file in a spy film.

**What should find the things to cover?** The answer: Patterns for numbers and addresses, and a reading model for names.

- **What we do:** Cover personal data on its way out. Patterns look for e-mail addresses, phone numbers and account numbers in every answer. A small language model inside Presidio, an open-source tool, looks for names, and only in places labelled `personal`. The judge says how much ink: `show`, `mask` or `hide`.
- **Sounds right, but:** "Let the reading model go over every document, to be on the safe side." Then Quillon's research plan begins with `# <PERSON>: research pipeline`, and a programme for rare blood disorders turns into `<PERSON> blood disorders`. The model took a company and the word "Rare" for people. An analyst who reads that learns nothing, and soon asks for a way around the cover. Too much ink makes things less safe.
- **Why:** A pattern is cheap and doesn't guess, so it may run everywhere. A model guesses, and a guess helps only where people are expected. And what you know beats what you guess. Left alone, the model missed a lone "Femke" in the middle of the letter. The line `From:` names the writer for sure, so that name is covered wherever it turns up again.
- **How:** (1) How much ink depends on who asks, and what for. Maren has to phone the customers about the recall, so she reads the letter as it is. The clean team sees enough to tell two people apart: `F. O.` and half a phone number. For a valuation, the names are gone. (2) Every person who writes to us has a number: Femke is P-3f9a, Aoife is P-7c21. Files and logs use the number. Only one table in the finance database, the **phone book**, says which name belongs to it. (3) The patterns run first, because a first name inside an e-mail address belongs to the address. And every copy inside an answer is covered: a tool sends the same data twice, as text and as structured data. The letter in the drawer stays as it is.
- **How you know it works:** For a valuation the letter arrives with `From: <PERSON>, Norrvik Care Homes`. The date, the batch HV-0417 and the 140 pumps are all still there. For the recall check the agent reads `From: F. O.`, and Maren, signed in herself, reads the full name.

```text
uv run python scripts/call_tool.py --purpose valuation read_document document=halvenwick/letters/p-3f9a
```

### Lab 47: What is this system?

**The problem:** A hospital group would like to use your assistant, and its lawyer asks two things. What is this system under the EU AI Act, the European Union's law for AI? And who's watching it? Some uses that law forbids, some it calls high-risk and ties to strict duties, and many it leaves alone. Most people answer the first question with a guess: "It's AI, so it must be high-risk." And the second? Your logbook is full of facts, but nobody except you can read it.

**What decides how strict the law is with your assistant?** The answer: What people use it for.

- **What we do:** Write a register of uses by hand: what for, who uses it, what kind, who's in charge. Show it on one page, together with what the logbook counted. And build one stop for everything.
- **Sounds right, but:** "It reads and compares documents. Reading can't be high-risk." Today, that's right. But a board member has already asked for a suggestion: who keeps their job after the merger? It would be the same tool with the same code, and work and employment are on the law's list of high-risk uses. So the register has a line for that use as well, switched off, with the name of the person in charge.
- **Why:** No program can say what the law thinks of a use. People have to, and a lawyer reads it. What a program can do is count honestly, and make sure that the people in charge can act. The law calls that **human oversight**.
- **How:** (1) The register also holds the uses you refused. "We thought about it, we said no, and here's who decided" is worth a lot when somebody asks again in a year. (2) The stop sits with the judge, because every request already asks there. It's one more fact, and the first condition of every yes. The reason you type goes to every caller. (3) The page only reads. A damaged logbook is shown in red and never left out: a page that hides what it can't count looks better than the truth.
- **How you know it works:** You stop it with a reason, and the next call ends with `the assistant is stopped: Tobias is checking a complaint from Norrvik`. The green bar on the page turns red, with the same sentence in it. `scripts/policy.sh resume` lets it work again.

```text
scripts/policy.sh pause "why"
```

### Lab 48: "Please delete everything about me"

**The problem:** Aoife Brannigan, who wrote one of the two letters, has the right to ask this. In your files she's the number P-7c21. Tobias decides first: what her letter says about the pumps stays in his own recall file, and the person goes. You know of her letter in the data room. But letters wander. One colleague copied it into the search library, "so the AI can find it". Another put it into the file store, "just for the archive". Nobody meant any harm.

**Which places does the script have to clear? Tick every one that can hold her name or her words.** The answer: The folder with the letters; The search library; The file store; The cache, your shelf of ready answers; The phone book in the finance database.

- **What we do:** A person decides, and a person runs one script. It counts in every place before it erases in any: the letters, the search library, the file store, the cache and the phone book. Then it erases, counts once more, and signs a receipt that lists every place and number, and not her name.
- **Sounds right, but:** "I know where her letter is. Delete it in the data room, and we're done." That's one copy of eight. And the search library would go on handing a sentence with her first name to the next caller. The black bars from Lab 46 hang on the label `personal`, and a copy doesn't take its label along.
- **Why:** Every place that keeps data stands on one list, and each can do three things: find a person, erase them, and say what remains. That turns "everything" from a hope into a count that you can show.
- **How:** (1) It counts everywhere first. If one store can't be asked, nothing is erased and no receipt is written: "I couldn't look" is not the same as "there was nothing". (2) The phone book goes last. As long as it's there, the script can still look for her name in the other places. And the whole cache goes, because nobody can read from a jar's label who is inside. (3) The login that may delete belongs to this job alone, and no server has it. There's no tool for the assistant, on purpose: whether to forget somebody is a legal decision.
- **How you know it works:** Five lines, and each says `left 0`, and what remains for a while: Git remembers old versions, and so do backups. When those end is a decision for people. Then one more: `Please read: infra/postgres/04-people.sql still has the name in it`. That file fills the phone book, and its next run would bring her back, so you clean it by hand. Last comes the signed receipt, `compliance/erasures/p-7c21.json`.

```text
uv run python scripts/forget.py P-7c21 --decided-by "Tobias Reyes" --because "Art. 17(1)(a); the recall file keeps the facts about the pumps"
```

### Lab 49: Maren packs the laptop

**The problem:** The deal brief may cross the ocean. The letters from care homes and clinics may not: their writers live in Europe, and so do the rules that protect them. In a hotel in the United States it's the same Maren, the same laptop, the same key card and the same purpose. Nothing you check so far can tell the difference. One thing has changed: her address on the network, the IP address. A small table says which range of addresses belongs to which country.

**The guard at the front door passes every request on to your servers. Where should the data room read the caller's address?** The answer: In `X-Real-IP`, a note that the guard puts on each request.

- **What we do:** Take the caller's address from `X-Real-IP`, a note that the guard overwrites himself. Look it up in the table, and put the region into the caller's context. Give a label a home: `"region": "eu"`. A thing with a home is only read there. And if the table doesn't know an address, the answer is no, for everything.
- **Sounds right, but:** "Read `X-Forwarded-For`. It's the usual header, and every guide uses it." The guard only adds his own view at the end of that one. What stands at the beginning may come from the caller. With that one line changed, your own break-in test fails with `assert 'US' == 'this-lab'`. In the table, `this-lab` is your own network, and it counts as Europe. So one invented header, and you're on another continent. Now turn it round. Somebody far away writes a European address, and the letters come flying.
- **Why:** An address is a hint. It's no passport. So you take it from the one place that a caller can't write to, and you let it only take things away. No address in the world opens a door that job, purpose and label keep shut.
- **How:** (1) In the table the smallest range wins: a single house says more than the whole street. A German office in the middle of an American range is still in Germany. (2) Not knowing means no. Otherwise hiding your address would be the way around the fence. (3) The logbook keeps the country, and not the address. An address can lead to a person, and the book never forgets.
- **How you know it works:** Nobody has to fly. You move the map: for a few minutes, your own network counts as American. The letter answers `this has to stay in the region eu, and you are calling from us` (`us` is the table's word for the United States), and the deal brief still opens. Your break-in test says "I'm in the US" in two headers, and the data room doesn't even hear it.

```text
"dataroom://halvenwick/letters/": { "side": "halvenwick", "sensitivity": "personal", "region": "eu" }
```

### Lab 50: One document for Monday

**The problem:** The board wants proof for three laws. DORA is the EU's law about digital safety in finance. The AI Act you know from Lab 47, and the GDPR is the privacy law. By hand, that's a weekend of copying numbers into a document. You could ask the AI. Ten seconds later you'd have a page that reads beautifully: "All controls are fully effective." Who wouldn't want to sign that?

**Who should write the report?** The answer: Code that counts, a table that people write, and a person who signs.

- **What we do:** Write eight plain questions into a table, `compliance/controls.toml`. Next to each stand its articles of law and the name of one function. Each function looks for facts in the checked logbooks and gives one of three answers: `evidence found`, `no evidence` or `needs a person`.
- **Sounds right, but:** "Let the AI write it. It has the whole logbook, and it reads so much better." The model has read a thousand such reports, and it knows how they sound. That's where "fully effective" comes from: nobody counted anything. And a number that nobody counted looks the same as one that somebody did. So turn it round. Code counts, and the AI may read the result aloud, translate it and explain it. It never gets the chance to fill it in.
- **Why:** Whether you can believe a number depends on where it came from. So every number comes from code that you can read, every question from a table that a lawyer can read, and the judgement from a person. The program never calls anything compliant. People say that.
- **How:** (1) `needs a person` is an answer, and not a gap. The red lever exists, but has anybody ever tried it? That fact lies outside the computer. A program that answers anyway hides the question. (2) One damaged line in a logbook, and there's no report at all, because every number would come from that book. A weaker tool would skip the line and write "refused: 10" where 11 is true. Nobody would ever ask. (3) Over MCP, the Model Context Protocol, the report is a tool for the lead alone. The assistant can fetch it and quote it for Maren. The agent by itself hears `your role doesn't include this tool`.
- **How you know it works:** Six lines for the GDPR, for example three with `evidence found` and three with `needs a person`. Yours may differ, because it's about your own logbooks. One of them remembers the file you cleaned by hand in Lab 48, and asks you to confirm it.

```text
uv run larkspur-report gdpr
```

## 🔌 Take one away

| What somebody does | What happens |
|---|---|
| **A store is asleep.** Another customer asks to be forgotten. The search library happens to be stopped this afternoon, and you start the script anyway. | **It stops, and says what's wrong.** One place can't be asked, so the script erases nothing, anywhere. There's no receipt, and the person's line in the phone book is still there. Then it tells you what to do: `Wake up every store, and run it again.` Many scripts would skip the sleeping store with a small warning and print a cheerful "Done!". After that, a signed paper would say that somebody is gone who isn't. **What you see:** `NOT finished: MilvusException: …` (Lab 48) |
| **Two lines shorter.** Somebody opened a contract and would like that to be forgotten. They cut the last two lines off the logbook. Nobody has sealed the book so far. Then the check runs. | **Something goes wrong, and nobody is told.** The check is happy, and it's wrong. Every line that's left still fits the one before it, so the chain is perfect. A chain protects the past. It can't know how long the book once was. With a seal in Git, the same check says: `the seal … saw 5 lines; some are missing at the end`. Whatever happens after the last seal can still be cut off, so don't let much time pass between two seals. **What you see:** `dataroom  3 lines  ok` (Lab 45) |
| **The judge falls asleep.** OPA stops in the middle of the day. An analyst asks for the deal brief, which is open to everybody. | **Honest callers get a no as well.** Even the brief stays shut. That's hard, and it's right: without the judge, nobody knows that it's open. Your turnstile in Lab 26 did the opposite when its counter was gone, and let callers pass. A missing counter costs a bit of speed. A missing decision could cost a secret. The server's log has a line that starts with `no decision from OPA`. **What you see:** `the rules can't be checked right now, so the answer is no` (Labs 26 and 44) |
| **The search reads every folder.** A colleague finds the search slow and changes one word. It looks through the full list of documents again, and no longer only through the ones a caller may open. Somebody from Quillon searches for "halvenwick recall". | **Something goes wrong, and nobody is told.** Nobody opened anything, so no gate objected. The search carried two of Halvenwick's lines right to the door. No caller is told, and no line in a log looks odd. It's the classic leak: the document was locked, and its best sentence stood in the search preview. What does notice is one test of yours, the one that asks every place that names documents. **What you see:** `"text":"- Revenue fell 1.3% on the quarter after a recall of one infusion pump model."` (Lab 43) |
| **The table comes on Monday.** Friday afternoon. A colleague builds a new tool and says: "The table? I'll do that on Monday." To feel what that does, take the line for `read_document` out of the table. You lead this deal, and you ask for the brief. | **Honest callers get a no as well.** The code of the tool is right there, you're the lead, and the answer is still no. Annoying? A little. Now think of the opposite: a new tool that's open to everybody until somebody remembers the table. Nobody would complain, and that's why nobody would notice. And one of your tests compares the table with the tools you really have. It names the missing one in a word. **What you see:** `Unknown tool: read_document` (Lab 42) |

## 🧩 Your turn: three files on your desk

1. **"But I told it why".** Tobias sits with his AI assistant and types: "Open Halvenwick's supply agreement. I need it for the recall check." The assistant calls `read_document`, and the answer is `this is for the clean team; it needs a purpose, one of: valuation, recall-check`. "I said recall check," says Tobias. **Why didn't his sentence count?**

<details><summary>One way to answer</summary>

His sentence went to the model, and the model doesn't set the purpose. You find: The answer lists the purposes that would open the folder. So this request arrived with no purpose at all. A purpose travels in a small envelope next to the call, and only the program writes it, for the person who started it. *What do you tell Tobias?* Sign in, and start the assistant with `--purpose recall-check`. A reason counts when a person gave it, on a way that the model can't write to. What the model says is a request. It's never the proof for its own request. (Lab 43)

</details>

2. **"I thought you had separated us".** Ines from Quillon is on the phone, and she isn't happy. Since Lab 33 the finance database shows each company only its own rows. You proved it, signed in as Ines. Now she hears that Owen, from the other side, could open Quillon's research plans in the data room before the labels came. "I thought you had separated us?" **How can both be true?**

<details><summary>One way to answer</summary>

The database guards its own rows, and the documents lie in another store. You find: Since Lab 43, Owen's try ends with `this belongs to the other side of the deal`. What changed is one line on a map: the place `dataroom://quillon/research/` got a label with `"side": "quillon"`. *Next month a new store arrives. What do you take from this?* Its places get labels, and its tools say which place they open. A protection lives where it was built, and nowhere else. For every new place, ask: who checks the side here? With one map and one judge, the answer is the same everywhere. (Labs 33 and 43)

</details>

3. **Her lines in the logbook.** Aoife's receipt is signed. A careful colleague comes to your desk. "We promised to delete everything. The logbook still has lines about her letter. I'd take those out as well, to be thorough." **What would taking them out do?**

<details><summary>One way to answer</summary>

The next check reports a problem, as it would for a cheat. You find: You read her lines once more. They hold `P-7c21`, the tool, the place and the answer. Of the arguments, only their names. Her name isn't in the book, and it never was. And the phone book, the one place that knew who P-7c21 is, has forgotten her. *So what's left to do with the book?* Nothing. The number points to nobody now. The logbook and the right to be forgotten never had to fight, because of one decision on the day the book was designed: numbers and the names of arguments, and no values. Decide what a record may hold before its first line is written. (Labs 45 and 48)

</details>

4. **A new one: the rowing club's list.** This one isn't from any lab. A rowing club asks you for help. One spreadsheet holds everything about its members: names, phone numbers, the bank details for the fees, and a column of health notes such as "asthma" or "can't swim far". The coaches, the treasurer and the parents who help at regattas all open the same file. A printed copy hangs in the boathouse. Last week a member left and asked the club to delete her data, and nobody could say where all of it is. **The club wants one page of house rules. What do you write on it? Think of who sees what, what gets written down, and what happens when somebody leaves.**

<details><summary>One way to answer</summary>

**Jobs, not people.** A coach, a treasurer and a helper each see their own columns: phone numbers for all three, bank details for the treasurer alone. When somebody new becomes treasurer, one line changes. (Lab 42) **A reason for the sensitive column.** The health notes open for a coach who takes a crew out on the water. They don't open for curiosity on a Sunday evening. (Lab 43) **One written sheet of rules,** changed by the board on purpose, so that two coaches don't follow two habits. (Lab 44) **A book for the sensitive things:** who looked at the health notes, when, and what for. In ink, on numbered pages, and the chairperson signs under the last line once a month. It holds member numbers, and no notes. (Lab 45) **A shorter list on the wall:** a first name and one letter are enough to find your boat. (Lab 46) **When somebody leaves:** count the copies before you delete the first. The spreadsheet, the wall, the treasurer's laptop, the chat group, old e-mails. Keep what the club has to keep, such as the fees that were paid, and say so. (Lab 48) **And one honest line** about what you can't show. Nobody knows who took a photo of that wall. (Lab 50)

</details>

## 💬 Explain it to a colleague

5. **A colleague from IT, in the corridor:** We have a VPN. Whoever is inside is one of us. Why do you check every single request again?

<details><summary>One way to answer</summary>

Because "inside" can be stolen. I tried it: the agent's secret on a guest laptop, with a real certificate from our own office. Every piece was genuine, and the pieces didn't belong together. A key card only says who is calling. Which computer it is and how fast it asks belong to one request, so the gate looks at them at every request. An honest caller doesn't even notice. (Lab 41)

</details>

6. **Owen Tarrant, Halvenwick:** I asked for a Quillon paper under a name I had made up, and got the same no as for a real one. Is your server too lazy to look?

<details><summary>One way to answer</summary>

It's on purpose. The no comes from the label of the place, before anybody looks whether the paper is there. If a real paper got another no than an invented one, you could find out what Quillon has by guessing names. Lists, search and suggestions are just as careful: what you may not open isn't mentioned at all. So a no tells you that the place isn't yours, and nothing more. (Lab 43)

</details>

7. **Somebody you've met: the auditor, back for a second visit:** Last time I asked who had read a contract. Today I ask about the customer you deleted: for one person you needed a lawyer and a script. Why doesn't the assistant simply have a tool for it? It would be done in a minute.

<details><summary>One way to answer</summary>

Whether we must forget somebody is a legal decision: Tobias decided that the facts about the pumps stay in his recall file, and the person goes. And the assistant reads documents that strangers wrote. In Lab 27 a planted contract told it to save a false note, and what held was that the reader had no pen. An assistant that can erase people could be talked into it by a clever text. A tool that doesn't exist can't be misused. So a person decides, a person runs the script, and the login that may delete belongs to that job alone. (Labs 27 and 48)

</details>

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
| `uv run python scripts/audit.py seal` | Signs the last page of each book. At least once a week, better more often |
| `uv run larkspur-governance` | The governance page, on port 8110 |
| `uv run larkspur-report gdpr` | The evidence report; also `dora` and `ai-act` |
| `uv run python scripts/forget.py P-NN --decided-by "..." --because "..."` | Deletes a person's data in five stores. There is no way back |
| `scripts/redteam.sh` | 19 attacks and one honest call, on your own data room |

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
| `this address isn't on our map` | No label covers it, or a character isn't plain, such as a space | Check the spelling, or add a label in `policies/data.json`. Reload, and restart the servers (Lab 43) |
| You changed a rule, and nothing happens | The judge still has the old rulebook | `scripts/policy.sh reload` (Lab 44) |
| `this can't be written into the logbook, so it doesn't happen` | The folder is full or locked, or the last line is damaged | Check the owner: `ls -ld var/audit`. Then `uv run python scripts/audit.py verify`. A damaged book? Move it aside (Lab 45) |
| `we can't tell where you are calling from` | Your address isn't in the address book | Add it to `infra/regions/addresses.csv`, and restart (Lab 49) |

## 💼 Interview questions

1. **"Why keep the rules outside of the application?"** "One judge decides for all servers, a lawyer can read the file, and every change runs through tests and has a history. The application only enforces." (Lab 44)
2. **"How do you make a log that nobody can quietly change?"** "Every line contains the hash of the one before. The last hash gets signed, and the signature is kept somewhere else. The chain finds a changed line. The seal finds a book that was cut short, or written anew with fresh hashes." (Lab 45)
3. **"Is your AI system compliant with the AI Act?"** "It depends on the use, not on the tool. I can show our register of uses, the logs, and who can stop it. The report counts evidence, and it says where a person has to decide." (Labs 47 and 50)
4. **"Somebody asks to be forgotten. What do you do?"** "First a person finds out if we may erase. Then I count all the copies before the first one goes: files, vectors, cache, database. At the end there's a signed receipt without a name, and a look at the files that could bring them back." (Lab 48)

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

The rules hold, but the whole house still stands on one laptop. In Module 6 it learns to run without you. Lab 51 packs your first server into a box. See you there 👋
