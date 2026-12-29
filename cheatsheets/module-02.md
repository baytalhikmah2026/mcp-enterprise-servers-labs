# Module 2 Cheat Sheet: Advanced Server Logic & Schema Design

[![A library reading room. A robot visitor stands before a librarian at a desk with a visitors' book. On the back wall hang a rack of printed question slips and a board with an address pattern. Around them: a cabinet of card drawers, a bindery table with a numbered ticket, an old cabinet with a notice next to its successor, a red news box with a postcard, and a round table with a lantern and a ticked checklist.](maps/module-02.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-02.html)

Ten people are about to ask your data room the same thing in ten ways. 📚 So the room becomes a library: a visitor, a shelf, and then, problem by problem, everything a good library has. Each time you decide first, and then you see what we built, how, and why.

[← Module 1](module-01.md) · [Interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-02.html) · [PDF](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/Module%202%20Cheat%20Sheet.pdf) · [All modules](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/index.html) · [Module 3 →](module-03.md)

## 🧱 How we built it

Haven't done these labs yet? This part gives away their surprises. It's waiting for you after Lab 20.

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The printed slips | Prompts | Approved questions with blanks to fill in: `diligence_question` and `compliance_review`. Everybody asks in the same wording, and the server checks the blanks. | Lab 11 |
| 2 | The call numbers | Address patterns | One pattern explains every address: `dataroom://{company}/{section}/{doc}`, since Lab 18 with an optional `?version=2`. The server suggests what fits each blank, and a section can list what's in it. | Lab 12 |
| 3 | The librarian | Schemas and refusals | Checks every form before a tool runs. When the answer is no, it says what to try next, and never how the server works inside. | Labs 13 and 17 |
| 4 | The bindery | Job tickets | `index_room` works while you wait and reports progress. `start_indexing` gives you a ticket for `job_status` and works in the background. | Lab 14 |
| 5 | The postcards | Live updates | Subscribe once, and the server tells you when a document changes or a new one arrives. | Lab 15 |
| 6 | The card drawers | Search and pages | `search_documents` gives the best five lines and a cursor for more. `read_document` hands out long texts in parts. | Lab 16 |
| 7 | The old cabinet with a notice | Versions | `document_stats` still works, with a label: use `document_stats_v2`, this one goes away in 0.3.0. Old and new stand side by side. | Lab 18 |
| 8 | The visitors' book | Request log | Middleware writes one JSON line per request: which tool, how it ended, how long it took, and the run ID of the question it belongs to. | Lab 19 |
| 9 | The inspection | Tests | Small checks on a throw-away copy of the data room, with a stand-in for the model. They run in seconds. | Lab 20 |

### Lab 11: Ten people, ten wordings

**The problem:** Module 1 left you with a data room: an MCP server (MCP, the Model Context Protocol, is an open standard for how an AI app asks a server what it offers, and then uses it). Yours offers deal documents to read and a few tools, and so far only you have asked it anything. Now Maren Achterberg, the partner who runs the deal, writes: "Everyone on my team asks the same questions in a slightly different way, and we get slightly different answers." One analyst types "any privacy problems?", the next "is this GDPR ok?" (GDPR is the EU's set of rules about personal data).

**Where should the firm's approved wording live?** The answer: On the server, as a ready-made question with blanks.

- **What we do:** Keep the approved questions on the server as two prompts with blanks. The person chooses one by name, and the server refuses a blank that's filled in wrongly.
- **Sounds right, but:** "If the approved wording goes onto the server, the rules can go there too: write 'never show salaries' into the prompt text." A prompt is a request, not a lock. A model may ignore it, and another client may never use the prompt at all. Protection belongs in the server's code, like the path check from Module 1, which keeps every file request inside the data room.
- **Why:** One change of wording reaches every app at once, and the wording has a history in Git, so you can say which question was asked in March. And a blank that the server checks can't be filled in ten ways.
- **How:** (1) `@mcp.prompt` turns a function into a prompt, and its parameters become the blanks. `diligence_question` needs `company` and `topic`. `compliance_review` needs `document` and `framework`: `gdpr`, `eu-ai-act` or `dora`, three sets of EU rules. (2) `one_of()` refuses a value that isn't on the list. The caller gets the standard code `-32602` ("your request is fine, but one of its values isn't") and the values that would have worked. (3) The agent, your small program that lets the local model use the server's tools, gets `--prompt` and `--arg name=value`. The model never sees the list of prompts. And because a small model sometimes gets stuck and keeps writing, a new limit of 400 tokens (a token is about three quarters of a word) cuts such an answer off. The step limit from Module 1 can't do that: one endless answer is still one step.
- **How you know it works:** Ask for the framework `iso`, and the server answers `framework must be one of: gdpr, eu-ai-act, dora`. Leave the document out, and the slip comes straight back: `Missing required arguments: {'document'}`. No model was asked.

```text
uv run larkspur-agent --prompt compliance_review --arg document=shared/brief/deal-brief --arg framework=gdpr 2>/dev/null
```

### Lab 12: The name nobody remembers

**The problem:** To fill in a slip you type `shared/brief/deal-brief`, letter for letter. And every address in the data room, such as `dataroom://quillon/finance/q3-summary`, belongs to exactly one file: the server registers them one by one when it starts. Today there are five documents. A real data room has thousands.

**With ten thousand documents, how does a client find the one it needs?** The answer: Publish the pattern once, and suggest what fits its blanks.

- **What we do:** Publish the address pattern itself, add a shorter pattern that answers with a page made on the spot, and let the server suggest values for a half-filled blank.
- **Sounds right, but:** "Let the suggestions read the folders on disk. Then they're always up to date." The folders can hold files that the server chose not to show. Its own list holds only what passed the checks. A suggestion is an answer too: it must never name something the person couldn't open anyway.
- **Why:** One line explains every address, also the ones that arrive tomorrow. And each choice narrows the next: once you've picked Quillon, only Quillon's sections are offered.
- **How:** (1) `@mcp.resource("dataroom://{company}/{section}/{doc}")`: the names in the braces are the names of the function's parameters. It reads through the server's own checked reader, so the lock from Module 1 guards this door too. (2) `dataroom://{company}/{section}` has no file behind it. The function builds a small index of that section, fresh each time. (3) `@mcp.completion()` answers "what fits here?" from the documents the server already shows. `scripts/complete.py` asks it, the way an app does while you type.
- **How you know it works:** Type `sh` for the document of a compliance review, and the server offers `shared/brief/deal-brief`. And `dataroom://quillon/..%2F..%2Fsecrets/x`, where `%2F` is a slash in disguise, is refused with `Unknown resource`: the MCP library throws out `..` before our function even runs. Two locks on one door.

```text
uv run python scripts/complete.py 2>/dev/null
```

### Lab 13: Two numbers and a percentage

**The problem:** In Module 1 the model once answered your question about the two companies' revenue growth with figures that stood in no document. The real numbers are in a table: Quillon's revenue was 182.4 in Q3 and 171.9 in Q2, in million euros. And the tools still take any text as a document's name, and complain only afterwards.

**Who works out how much Quillon's revenue changed?** The answer: Code on the server. The model gets the result.

- **What we do:** Describe the exact shape of what goes into a tool and what comes out, and let code do the arithmetic. Check our own documents as strictly as a stranger's request.
- **Sounds right, but:** "Once code does the sum, the hard part is over. Call the field `change`: short names are easier to read." The result still has to reach the model without a guess. The model reads field names, and a short one leaves it wondering: change since when, in percent or in millions? `change_from_q2_percent` leaves no doubt about what is compared with what. A long name is cheaper than a wrong sentence in a deal memo.
- **Why:** A form with boxes prevents most mistakes before they happen, and the model can read the rules before it calls. The idea is called **zero trust**: nothing is accepted because of where it comes from. That includes our own tables, because people typed them.
- **How:** (1) A **schema** describes the shape a value must have. `DocumentName` is text with a pattern: one of three top folders (the two companies and `shared`), a section, a document, in small letters, digits and dashes. `Company` has two boxes to tick. The Python library Pydantic checks each value before your function runs. (2) `read_figures()` reads the table of a Q3 summary, turns each cell into a number with `float()`, and works out the change since Q2. (3) The new tool `key_figures` answers in named fields: `item`, `q3`, `q2`, `change_from_q2_percent`.
- **How you know it works:** The agent compares the companies with two short calls: Quillon +6.1 %, Halvenwick −1.3 %, as the documents say. And `company=acme` never reaches your function: `Input should be 'quillon' or 'halvenwick'`.

```text
change = round((new - old) / old * 100, 1)
```

### Lab 14: Busy, or dead?

**The problem:** A real data room holds scanned contracts. Reading one page can take a second, and there may be thousands. When a tool goes quiet for ten minutes, the client can't tell whether it's still working or has crashed. Our documents are tiny, so we build a stand-in for slow work: **indexing** goes through every document once and counts its words, with a pause of one second for each.

**In a real data room, indexing takes forty minutes. What does the tool give the analyst?** The answer: A ticket, at once. They come back with it and ask how far it is.

- **What we do:** Offer both ways, with the same work behind them. `index_room` waits and reports progress: right for a short job with somebody watching. `start_indexing` hands out a ticket for `job_status`: right for a long one. And since not every tool suits a model that answers questions, give the agent its own short list.
- **Sounds right, but:** "A ticket is kept for fifteen minutes. Start the clock when the job starts." Then a job that runs longer than fifteen minutes loses its ticket while it's still working, and the caller hears `no job with that ticket` about work that's going fine. Our clock starts when the job **ends**. A job that's still working always keeps its ticket.
- **Why:** The work is the same. What changes is what the caller does in the meantime. And while a job runs, the server must go on serving everybody else: `await` means "serve somebody else while I wait".
- **How:** (1) `JobRegistry` keeps the jobs in the server's memory. A ticket is a long random ID, so nobody guesses a colleague's. (2) The jobs run in a task group, a place for background work that opens when the server starts and closes when it stops. No work is left wandering around. It comes from `anyio`, the Python library the server uses for everything that has to wait. (3) The server has eight tools by now, and more choice means more wrong choices. `LARKSPUR_AGENT_TOOLS` lists the ones the model may see. A tool that isn't on the list stays out of reach, even if the model makes up its name.
- **How you know it works:** `scripts/index.py` prints one progress line per document while it waits: in Lab 14, `1 of 5` to `5 of 5`. Then it takes a ticket and asks every second. Each time the job says `working`, and next to it stands `list_documents answered in 0.01 s`. Nobody had to queue.

```text
await anyio.sleep(pause)  # stands in for slow work, such as reading a scanned page
```

### Lab 15: Has it changed yet?

**The problem:** A ticket leaves the asking to you. For a job that ends after a minute, that's fine. But Quillon's Q3 summary may change next Tuesday, and nobody wants to ask every five minutes until then. MCP can turn it around: a client **subscribes**, which means it asks once to be told.

**The summary was saved again. What does the server send to everyone who subscribed?** The answer: Only the news that it changed.

- **What we do:** Let clients subscribe once, and let the server tell them when a document is saved or added. And so that anybody can see at a glance how the server is doing, add a health note that any client can read.
- **Sounds right, but:** "A message that only says 'it changed' makes every client ask again. Send the text along: one message where two were needed." Only the clients that want the text ask again, and that second request is an ordinary read: small, quick, and checked like every other. Sending the text along would save one round trip. The price would be document text in a message that no check ever looked at.
- **Why:** Somebody still has to look. But now it happens once, in one place, close to the files, and a hundred clients can listen without asking a hundred times. The message itself carries no text, because reading has rules: whoever wants the new text fetches it through the same checked door as everybody else.
- **How:** (1) `watcher.py` writes down when each file was last saved, waits two seconds, looks again and compares the times. (2) `on_change` hands the news to the event bus, the place inside the server from which it's passed on to everyone who subscribed. A new file goes through the same checks as the ones from the morning, and joins without a restart. A file that can't be read is noted in the log and left out, so one bad file doesn't close the whole library. A deleted document leaves `list_documents`, and the health note counts one less. (3) `dataroom://shared/status/health` is a resource that says how the server is doing. In Lab 15 it reads `ok: 5 documents, 0 jobs working`, and a client can subscribe to it like to any document.
- **How you know it works:** One terminal listens, while the room still holds five documents. In the other you add a line to the Q3 summary and file a new document. The first one prints `changed`, then `new list  7 resources` (six documents and the health note), and the health note goes from five documents to six. Nobody asked.

```text
await events.publish(ResourcesListChanged())
```

### Lab 16: A year of maintenance entries

**The problem:** Halvenwick sends its maintenance log for the year: 541 entries, about 40,000 characters. Somewhere in it is the reason why a pump was recalled. Our model can keep 8,192 tokens in view at once (that's its **context window**), and this log alone would overflow it. Until now, `read_document` simply cut a long text off after 6,000 characters.

**How does the model get to the one entry that matters?** The answer: Search, and return the best few lines first.

- **What we do:** Hand out long documents in numbered parts, and add the tool `search_documents`: it returns the best five lines, the total, and a **cursor**, the server's bookmark for the next page.
- **Sounds right, but:** "How many seals were replaced this year? The model can count the hits it got." It got five. The answer carries another field, `total`, and that one says 78. The page is a sample, and for "how many" the count is in `total`.
- **Why:** What you leave out matters as much as what you put in. The model saw a handful of short lines, not 40,000 characters, and the right ones were among them.
- **How:** (1) `find_lines()` counts how many of your words a line contains, keeps the lines with more than half of them, and puts the best first. It knows letters, not meanings. (2) `one_page()` returns five hits and a cursor. Inside is a position such as `after:5`, packed in a form called Base64. That's packaging, not secrecy: it tells clients "this isn't for you to edit". (3) `read_document` takes a `part` number. The parts end at a line break, never in the middle of a figure.
- **How you know it works:** The agent makes one search, `infusion pump recall Halvenwick`, and answers: valve batch HV-0417. You check it yourself with `grep` in the log itself: the valve stuck on 4 August, and the line restarted on 11 August with batch HV-0422.

```text
if line.strip() and matches * 2 > len(words):
```

### Lab 17: A no has a reader

**The problem:** Unknown documents, strange cursors, parts that don't exist: the server has collected many refusals. For every missing document it says the same thing: `use list_documents to see them all`. That sentence is read by a language model, and the model will do what the sentence suggests. Sometimes it simply asks again.

**The server has said no. The model asks for exactly the same thing a second time. What should the agent do?** The answer: Stop, and say which call it was.

- **What we do:** Sort every failure by who can do something about it, word each refusal for its reader, and teach the agent two manners: don't repeat a call that failed, and don't wait for ever.
- **Sounds right, but:** "A second try can't hurt. Maybe it works this time." A refusal isn't a slow moment. The server looked at the request and said no, and the same request gets the same no, as often as the model asks. A tool that didn't answer in time is another matter. There a second try can make sense, but only for a tool that just reads: "no answer in time" doesn't mean "not done".
- **Why:** A refusal is an instruction to whoever reads it. The client's programmer needs a number to look up, the model needs a sentence that leads to the right next step, and an attacker should learn nothing. And once the model repeats a refused call, another round teaches nobody anything: the agent stops and names the call, so that a person can step in.
- **How:** (1) A broken message gets an error code from JSON-RPC, the message format that MCP is built on: `-32601` for a method that doesn't exist, `-32602` for wrong details. A bug of our own gets no details at all: the caller hears `Error executing tool document_stats`, and the reason goes to our log. (2) `unknown_document()` suggests the real name only when the spelling is at least 80 % alike and both names hold the same numbers. `q4-summary` is one character away from `q3-summary`, and it's a different document: suggest Q3, and a model may read it and present it as Q4. So there the server says that the document is missing. (3) The agent remembers refused calls and stops at a repeat. A tool can also hang, and then no refusal ever comes. So the agent waits at most 30 seconds for one tool, and then tells the person so.
- **How you know it works:** Six broken messages go in and five answers come out. The first one, `{not json`, has no `id` that an answer could carry, so the server ignores it and stays on its feet. Asked about a Q4 summary, the agent says that it isn't in the data room, and offers no figure.

```text
closest = get_close_matches(document, same_numbers, n=1, cutoff=0.8)
```

### Lab 18: Improving a tool that others use

**The problem:** `document_stats` answers one question per call, in a sentence: "90 words". You'd like it to return proper fields: words, lines, headings. But another team at Orrinmoor, your firm, has a script that calls the tool every night and reads that sentence.

**How do you bring in the better answer?** The answer: Add a second tool, and put a date on the old one.

- **What we do:** Run old and new side by side. `document_stats_v2` returns fields. The old tool keeps working and wears a retirement label: use v2, this one goes away in version 0.3.0. Document addresses get the same treatment with an optional `?version=2`, and the server becomes 0.2.0.
- **Sounds right, but:** "Renaming the field `words` to `word_count` in the new tool is a small change. It's five letters." Not for the callers: whoever reads `words` finds nothing there. Judge a change by what callers see, not by how little you typed. Add the new field next to the old one, or make a third version.
- **Why:** **Backwards compatible** means that yesterday's callers still work today. The technical part is small. What people remember is how they were treated: did they get a date, a replacement and enough time?
- **How:** (1) The label is written three times, for three readers: in the tool's description for models and people, in `meta` (a tool's machine-readable notes) for programs, and as a warning in the log for you. (2) An address is a promise too: other programs have it written down. So `{?version}` at the end of the address pattern is optional. Leave it out, and you get version 1, the plain text, as always. Add `?version=2`, and the text starts with a line that names its source and its length. (3) A version has three numbers. We added things and broke nothing, so the middle one goes up: 0.1.0 becomes 0.2.0.
- **How you know it works:** `scripts/versions.py` visits the server twice, as an up-to-date client and as one that speaks an older version of the protocol. Both can read the label. For both, the old tool says `90 words`, and the new one returns `'words': 90, 'lines': 17` and the three headings.

```text
meta={DEPRECATED: {"replacement": "document_stats_v2", "removal": "0.3.0"}},
```

### Lab 19: Which calls were refused yesterday?

**The problem:** The retirement label counts on the log: when its warning stops showing up, the old tool can go. But each tool writes whatever its author felt like, in lines that break across the screen. Ask this log "which calls were refused yesterday?" and you'd be reading for hours. So every request should leave one tidy line.

**What may stand in that line? Tick everything that belongs.** The answer: Which tool was called, and how it ended; How long it took; One ID that all the calls of one question share.

- **What we do:** Put one function where every request passes, on the way in and on the way out. It writes one JSON line per request, and counts and times the tool calls. The agent sends one **run ID** with every tool call of a question.
- **Sounds right, but:** "Every line holds the name of the client. So the log also tells us who asked." It tells you what the calling program calls itself: `by-hand` for a message you typed yourself, `mcp` for the agent. The server writes that name down and checks nothing. On a good day it tells two programs apart. It proves nothing about a person.
- **Why:** Add a log line to ten tools, and you'll forget it in the eleventh. Code at the door, called **middleware**, can't be forgotten: tools you haven't written yet are logged too. The arguments and the answer stay out on purpose, because a log is copied, kept for months and read by many people.
- **How:** (1) `record_requests()` wraps every request. Its `finally` part runs in every case, so no request leaves without signing the book. The lines go to standard error. Standard output is the pipe for the MCP messages, and a log line there is valid JSON but no valid message: the client reports `Failed to parse JSONRPC message from server`. (2) Every request line has the same fields, among them `ts` (the time), `run_id`, `method`, `outcome`, `duration_ms` and `client`. A tool call adds `tool`. The outcome tells a refusal (`refused`) from a bug of our own (`failed`). (3) Two **metrics**, numbers you watch over time, count the calls by tool and outcome, and collect how long they took. A made-up tool name is counted as `unknown`, so no caller can fill the metrics with new rows.
- **How you know it works:** Ask the agent to compare the two companies, keep the log in a file, and search it for `"tools/call"`: three lines with the same `run_id`. The first is the list of documents that the agent fetches before every question, the other two are the `key_figures` calls. The tools took a few thousandths of a second each. The thirteen seconds between the first line and the second were the model thinking.

```text
result = await call_next(ctx)
```

### Lab 20: Did yesterday's change break anything?

**The problem:** The server makes many promises by now: a misspelt name gets a hint, pages never overlap, nobody reaches a file outside the data room. After each change you check a few of them by hand. And the agent is harder still: its answers come from a language model, which is slow and words things differently each time.

**How do you test an agent whose model never answers the same way twice?** The answer: Put a stand-in in the model's place, which says lines you wrote.

- **What we do:** Write each promise as a small test. Every test gets a throw-away copy of the data room and a fresh server inside the same program, and the agent gets a stand-in for the model.
- **Sounds right, but:** "All the tests pass. So the agent's answers are correct." Remember who wrote the stand-in's lines: we did. The tests show that our loop does the right thing with whatever the model says. Whether the real model says something true is a separate question, and for that you compare its answers with the documents.
- **Why:** A test is a promise written as code, and it's checked again after every change, in seconds. The stand-in makes that possible: it says the same lines every time, so a failing test always means that our code changed, never that the model had a different day.
- **How:** (1) A **fixture** prepares what a test needs, fresh each time. `settings` copies the data room into a temporary folder. `client` connects to a new server without a second process. (2) `StandInModel` has the one method our loop uses, `chat`, and reads its lines from a list. `run_agent(llm=…)` takes it in place of the real model. (3) The names of the tests are the promises: `test_misspelt_name_gets_a_hint`, `test_search_pages_never_overlap`, `test_nothing_outside_the_room`. **Coverage** is the share of the code lines that ran during the tests. One rule fails the command below 80 %, and ours reach 83 %. Nobody chases 100 %, because coverage says which lines ran, not whether anybody checked the result.
- **How you know it works:** `23 passed`, in a few seconds, and the model wasn't asked once. Then Maren gets her Phase 2 report, with the valve as its first finding.

```text
uv run pytest --cov=larkspur
```

## 🔌 One change

| What somebody does | What happens |
|---|---|
| **q3-summary becomes q3-sumary.** You subscribe to `dataroom://quillon/finance/q3-sumary`, with one letter missing. Then somebody saves the real Q3 summary. | **It carries on, and nobody finds out.** The listener prints one line, that it's listening, and that line stays the only one. The server accepted the subscription, because a document of that name might arrive tomorrow. A quiet subscription can mean "nothing happened" or "you're waiting for something that doesn't exist". So read an address once before you listen to it. And no hint comes, as it would for a misspelt name in `read_document`: a subscription may wait for a document that isn't there yet. **What you see:** `listening for dataroom://quillon/finance/q3-sumary, the health note and new documents` (Lab 15) |
| **{doc} becomes {document}.** In the address pattern you write `{document}` where it said `{doc}`. The function below still calls its parameter `doc`. You start the server. | **You find out, at your own desk.** The server doesn't start, and the message shows both lists of names. That's the friendly kind of failure: you hear about it before any analyst opens a document. **What you see:** `ValueError: Mismatch between URI parameters {'document', …} and function parameters {'doc', …}` (Lab 12) |
| **The old tool, simply removed.** You're tired of the old `document_stats` and take it off the server, without waiting for version 0.3.0. That night, the other team's script calls it as always. | **The caller is left guessing.** "Not found", and not a word about where it went. The person whose script fails didn't change a thing. With the label in place, they'd have had weeks, a date, and the name of the replacement. **What you see:** `Tool 'document_stats' not found on server.` (Lab 18) |
| **182.4 becomes 182,4.** In Quillon's Q3 summary, somebody types the revenue with a comma, `182,4`, as many Europeans write it. Then the model asks `key_figures` for Quillon. | **The caller is told what to do.** `float()` can't read `182,4`, so the tool refuses, and its sentence tells the caller whom to turn to: the document's owner. Had the code "helped" by removing the comma, the revenue would be 1824, ten times bigger, in an answer that looks perfectly normal. The reason goes to our log: `could not convert string to float`. **What you see:** `the figures in quillon/finance/q3-summary are not usable; ask the document's owner to check them` (Lab 13) |
| **after:5 becomes after:75.** A cursor is only packaged text. Somebody unpacks one, finds `after:5`, writes `after:75`, packs it again and sends it with the search for `seal replaced`, which has 78 hits. | **It works, and no harm is done.** The search answers as always, with the last three of the 78 hits. The forger sees lines that they could have reached by turning pages anyway. A cursor may say where you are, never what you're allowed to see. If one ever has to carry more than a position, it must be signed. Module 3 shows how. **What you see:** `3   (the last three of the 78 hits)` (Lab 16) |
| **await anyio.sleep becomes time.sleep.** Back to Lab 14, when the room held five documents. In the indexing job, the pause `await anyio.sleep(pause)` becomes `time.sleep(pause)`, Python's ordinary pause. Both wait one second per document. You start a job with a ticket and ask every second how far it is. | **It carries on, and nobody finds out.** Your questions get no answer until the job is over, so there isn't a single `working` line. `time.sleep` doesn't step aside: the one worker that serves all requests stood still until the job was over, and every caller stood still behind it. Nothing turned red. With fifty analysts, that's fifty frozen screens. **What you see:** `completed: 5 done; list_documents answered in 0.02 s` (Lab 14) |
| **The lock: if False.** In the path check from Module 1, the line that decides becomes `if False:`. The check now lets every path through. You run the check-up, a script from Module 1 that asks the server whether it answers and what it offers. Then you run the tests. | **You find out, at your own desk.** The check-up is happy: `All checks passed for larkspur-dataroom.` The server answers, and its tools are there. Only the two tests that ask for a path outside the room notice that a door stands open. Without them, nobody would have found out. **What you see:** `2 failed, 21 passed` (Lab 20) |

## 🧩 Your turn: the library has regulars now

1. **"That old check is dead code".** A colleague wants to tidy up: "Since Lab 13, a document's name must fit a pattern: small letters, digits and dashes. A dot isn't allowed, so `..` can't even be written. The path check from Module 1 never fires any more. I'll remove it." **Before you answer: what does each of the two checks look at?**

<details><summary>One way to answer</summary>

One checks how a name is written, the other where it leads. You find: The second test of the lock in Module 1: `kickoff-link` lay in Quillon's finance folder like any other document. It was a link to Maren's private brief, outside the data room. *With the path check gone, would the pattern stop that link?* No. Its name fits the pattern, and it still leads out. A check on the writing doesn't replace a check on the destination. Before you remove a guard, ask what only this guard can see. (Labs 7 and 13)

</details>

2. **The board that's switched off at night.** A colleague plans a screen for the deal team: it subscribes to every document and shows which ones changed. To save power, it's switched off at night. This morning it comes back on. During the night, three documents were changed. **What does the screen learn about the night?**

<details><summary>One way to answer</summary>

Nothing at all. You find: The screen shows "no changes". And that's true for everything since it came back on. *How should a careful client start its day?* Read what it needs once, then listen from there. "No news" only covers the time you were listening. Read first, then listen. (Lab 15)

</details>

3. **"At half past nine it said missing".** An analyst stops you: "At half past nine your data room told me that a document was missing. I don't remember which one. Can you find out what happened?" You have the server's log of this morning. **What do you search the log for?**

<details><summary>One way to answer</summary>

Lines with `"outcome": "refused"` and a time around 09:30. You find: One line: `"outcome": "refused", … "tool": "read_document"`. It also carries a `run_id`, a long random value. *What does that `run_id` give you?* Every other call that belonged to the same question. Search by what happened and when. Then follow the run ID. (Labs 17 and 19)

</details>

4. **A new one: the vet's diary.** This one isn't from any lab. A vet's practice has an AI helper with one tool: `book(text)`. Owners write things like "Tuesday afternoon for Milo, the usual". Last week it booked two animals into the same slot. Once it put "next Friday" into the wrong week. And there are two dogs called Milo. **Rebuild this tool so that it's hard to use wrongly. What are its boxes? What does it say when a slot is taken? And what must it never guess?**

<details><summary>One way to answer</summary>

**Boxes, not free text:** the animal from the practice's own list, the day as a date, the time as one of the free slots, the kind of visit from a fixed list. "The usual" isn't a value. **Suggestions:** for the chosen day, the tool offers the slots that are still free. A slot that's never offered is rarely asked for. **A no that helps:** when a slot is taken, the tool says so and names the next free ones. The model can act on that sentence. **Never guess:** with two dogs called Milo, the tool doesn't pick the likelier one. It says that there are two, and asks which. The names are alike, the animals aren't. **Sums in code:** "next Friday" is worked out by code, from today's date. The model only words the answer. **One promise as a test:** two bookings for the same slot, and the second one is refused.

</details>

## 💬 Explain it to a colleague

5. **Maren Achterberg, deal partner:** Your agent found the valve batch with a single search. How do I know it didn't simply make that up?

<details><summary>One way to answer</summary>

Because I didn't take its word for it. The agent prints every tool call as a step line, so I can see the search it made. And I ran `grep` on the maintenance log myself: the three lines with the batch numbers are there, with the same dates. The model's sentence isn't the evidence. The lines in the document are, and every date and batch number in the report comes from them. (Labs 16 and 20)

</details>

6. **Tobias Reyes, the firm's counsel:** A compliance review should be something a person decided to run. Can your AI start one by itself?

<details><summary>One way to answer</summary>

No. The reviews are prompts, and a prompt is chosen by a person: the model doesn't even see the list. The server only fills in the blanks and hands back text, it runs nothing. And that text says what it is: a first pass for a person to confirm, not legal advice. (Lab 11)

</details>

7. **A colleague from another team:** I started an indexing job yesterday. Today I come back with my ticket, and it says there's no such job. Is that a bug?

<details><summary>One way to answer</summary>

No, it's a limit, and I'd rather say it plainly. Jobs and tickets live in the server's memory: a finished job's ticket is cleared after a while, and a restart clears them all. That's why the refusal tells you what to do: start a new one. A database would keep tickets for good, and we don't have one yet. (Lab 14)

</details>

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
| `uv run pytest -q` | All the tests; add `--cov=larkspur` for coverage |
| `git add -A` then `git commit -m "..."` then `git tag lab-NN` | Saves a checkpoint |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Prompt / address pattern | A ready-made question with blanks, kept on the server / an address with blanks, such as `dataroom://{company}/{section}/{doc}`. MCP calls it a resource template |
| Schema, zero trust | The exact shape a value must have / check everything, wherever it comes from |
| Progress / job ticket | "3 of 5 done" while you wait / an ID to come back with later |
| `await` | "Serve somebody else while I wait". Without it, one slow job holds up every caller |
| Subscription, notification | A standing request to be told / the short message that something changed. It never carries the new text |
| Context window | How much text a model can keep in view at once. Ours holds 8,192 tokens |
| Cursor | The server's bookmark for the next page. It says where you are, never what you may see |
| Deprecated | Still works, but has a goodbye date and a replacement |
| Middleware, run ID | Code that every request passes through / one ID for all the tool calls of one question |
| Fixture, stand-in | Something prepared fresh for each test / a simple replacement for the model |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| The agent says a tool isn't there | It isn't on the agent's list | Add it to `LARKSPUR_AGENT_TOOLS`, or try `--tools all` (Lab 14) |
| `no job with that ticket` | The server restarted, or the job ended more than 15 minutes ago | Start a new job with `start_indexing` (Lab 14) |
| A subscription stays silent | The address is misspelt, or nothing has changed yet | Read the address once before you listen to it (Lab 15) |
| `Stopped: the model asked twice…` | The same call had already failed once | Read the refusal printed above it. If one refusal leads here often, reword it (Lab 17) |
| `Duplicated timeseries in CollectorRegistry` | A metric was created twice in one program | Create metrics at the top level of `metrics.py` (Lab 19) |

## 💼 Interview questions

1. **"How do you keep a language model from making up numbers?"** "I let code do the arithmetic and return typed fields. The model only words the answer, and a missing document is called missing." (Labs 13 and 17)
2. **"How do you change a tool that others rely on?"** "Add the new version next to it, label the old one with a date and a replacement, watch the log until nobody calls it, then remove it." (Lab 18)
3. **"How do you test an AI agent?"** "I test the loop with a stand-in model that says fixed lines, so results are the same every time. The real model's answers are judged separately." (Lab 20)

## 📚 What you built, lab by lab

| Lab | What you added |
|---|---|
| 11 | Two prompts on the server; the agent takes `--prompt` |
| 12 | Address patterns, a section index and suggestions while typing |
| 13 | Strict forms in, typed answers out: `key_figures` |
| 14 | Progress, job tickets, and the agent's own list of tools |
| 15 | Subscriptions, new documents without a restart, a health note |
| 16 | Search with cursors, long documents in parts |
| 17 | Refusals that help, a time limit and a repeat guard |
| 18 | `document_stats_v2`, `?version=2`, server version 0.2.0 |
| 19 | One JSON log line per request, run IDs, metrics |
| 20 | Milestone: tests for the server and the agent, Phase 2 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `src/larkspur/servers/` | dataroom, prompts, catalogue, figures, search |
| `src/larkspur/` | schemas, jobs, watcher, paging, errors, logs, metrics, middleware |
| `scripts/` | complete, index, watch, make_maintenance_log, versions, metrics_demo; wire/broken.jsonl |
| `tests/` | conftest (what every test gets ready-made) and four test files |
| `deal-log/` | 02-index.md, the Phase 2 report |

Fell behind, or something got tangled? No stress: [snapshot lab-20 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-20).

## 👉 Next: Module 3, Transport & Authentication

The data room moves out of your laptop: an address on the network, then locks, certificates and sign-in. Lab 21 starts with the address. Pack your keys 🔑
