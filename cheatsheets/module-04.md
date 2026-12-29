# Module 4 Cheat Sheet: Enterprise Data Integration

[![A trade fair hall seen from the front. In the middle of the front row stands a round information desk with a guard. Around it are the booths: a finance booth with a tall cabinet behind tinted glass and a small machine that makes keys, a book stall, a cloakroom with numbered tickets, a wall with a map of coloured lines, a stand with an order form, a radio on a table, and a shelf with labelled jars.](maps/module-04.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-04.html)

Module 4 opened the doors to the companies' real systems. 🎪 Picture a trade fair: every system has its own booth and its own way of answering. One front desk stands before three of them: finance, research and files. You ask once, the desk asks them, and it tells you honestly if one of them is closed.

[← Module 3](module-03.md) · [Interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-04.html) · [PDF](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/Module%204%20Cheat%20Sheet.pdf) · [All modules](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/index.html) · [Module 5 →](module-05.md)

## 🧱 How we built it

Haven't done these labs yet? This part gives away the surprises. You can come back to it after Lab 40.

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The front desk | Gateway | One guarded door, port 8107, in front of finance, research and files. It asks each with a new token of its own, and names whoever didn't answer. | Lab 40 |
| 2 | The cabinet | Finance database | Postgres behind a few fixed questions. The AI fills in a batch number or a name, and the login can only read. | Lab 31 |
| 3 | The key machine | Vault | Makes a brand-new database login when the server asks, and takes it away after 15 minutes. | Lab 32 |
| 4 | The tinted glass | Row-level security | The database itself checks every row. Each side sees only its own, and the side comes from the token. | Lab 33 |
| 5 | The book stall | Vector search | Milvus finds passages by meaning, also when the words are different. Below a score of 0.6 it says nothing. | Lab 34 |
| 6 | The cloakroom | File store | A text comes in parts of about a page. Any other file stays where it is, and you get a ticket: `s3://…` | Lab 35 |
| 7 | The map on the wall | Supply graph | Neo4j follows the lines from supplier to product, several steps deep. The AI picks one of two fixed questions and a name. | Lab 36 |
| 8 | The radio | Plant stream | Kafka keeps everything on tape. The server remembers the last events, and taps you on the shoulder at most once a second. | Lab 37 |
| 9 | The order form | GraphQL | Tick topics, and get one answer from several systems with nothing extra on it. The only way to it is the tool `company_overview`. | Lab 38 |
| 10 | The shelf with the jars | Cache | Popular answers, kept for a while, each jar with a label and a time. Without the shelf, everything still works. | Lab 39 |

### Lab 31: A question that is in no document

**The problem:** The open question from your second report is in no document: which customers received pumps with batch HV-0417? The answer sits in the tables of Halvenwick's finance database, and a database wants to be asked in **SQL**. The AI speaks plain English.

**Who should write the SQL?** The answer: You, once, ahead of time. The AI only fills in the values.

- **What we do:** Put a translator in front of the database: a second server that speaks MCP (the Model Context Protocol, the standard through which an AI uses a server's tools), with a handful of fixed questions. The AI chooses the values, never the SQL.
- **Sounds right, but:** "Fixed questions, fine. And the customer's name I simply paste into the sentence." A customer called O'Hara is enough. The apostrophe ends the text too early, and the database answers `syntax error at or near "Hara"`. Today that's only an error. But if a name can become part of the command, then whoever chooses the name chooses the command.
- **Why:** With fixed questions, a mistake or an instruction hidden in a document can at worst ask for the wrong batch. With free SQL, every sentence the model invents runs against real data.
- **How:** (1) Postgres runs in the container `c5-postgres`. Its `finance` part has three tables: figures, batches and deliveries. Each carries a comment that the AI can read. (2) The questions stand in `stores/finance.py`, with `%s` where a value goes. The value travels next to the question, never inside it. So a name stays a name. (3) The server signs in as a member of the group `finance_reader`. That group got `GRANT SELECT`, the right to read, and nothing else. A question may run for 5 seconds at most. (4) The `LARKSPUR_SIDE=advisor` in front of the command says whose rows you may see, because at your own keyboard nobody signs in. Lab 33 brings it in, two cards further down.
- **How you know it works:** Three customers come back: Bellmere Clinics with 96 pumps, Norrvik Care Homes with 140 and Rueda Hospital Group with 62, and below them `"pumps_delivered":298`. And when the server's own login tried an `UPDATE` in this lab, the database said `permission denied for table batches`.

```text
LARKSPUR_SIDE=advisor uv run python scripts/call_tool.py --server larkspur-finance batch_report batch=HV-0417
```

### Lab 32: A password in two files

**The problem:** The server signs in to the database with a password. It stands in a file, it was copied into a second one, and it never changes. Whoever copies that file today can still read the figures at Christmas.

**What do you do about that password?** The answer: Stop keeping one. Borrow a fresh login each time.

- **What we do:** Let the vault (ours is HashiCorp Vault) make a new database user on demand and delete it after 15 minutes. That span of time is called a **lease**.
- **Sounds right, but:** "Then we move the fixed password into a vault as it is. That's what such a program is for: it keeps secrets." Many teams begin like that, and it helps a little. But the login still lives forever. If it leaks, the lock has to be changed for everybody at once, so nobody ever does it. A login that ends by itself needs no such day.
- **Why:** A login that somebody copied this morning is only a string of letters this afternoon. And every borrowed login has a name of its own, so a strange query tells you which server had it.
- **How:** (1) `creation.sql` tells the vault how to make a user: `VALID UNTIL` a certain moment, and `IN ROLE finance_reader`, the read-only group from Lab 31. (2) Our vault runs in **dev mode**, a mode for learning: it keeps everything in memory. So `scripts/vault_setup.sh` runs after every start. It also lets the vault change the password of its own login in the database. After that only the vault knows it, not even the script. (3) Three times work together. The server uses a login for 5 minutes, a connection lives for 8 at most, and 5 + 8 = 13 stays under the 15 of the lease. So no connection outlives its login. (4) A login can also end early. Then Postgres says "permission denied", and the server borrows a new login and tries once more.
- **How you know it works:** The list shows a user whose name starts with `v-`, and next to it `Password valid until …` with a time a few minutes from now.

```text
docker exec c5-postgres psql -U postgres -d larkspur -c '\du v-*'
```

### Lab 33: Two companies, one table

**The problem:** Next week Quillon's own people come in, and Ines Faulkner is one of them. Halvenwick's deliveries and Quillon's rows lie in the same tables, told apart only by a column called `side`. Tobias Reyes, the firm's counsel, has said what that means: Quillon must not see Halvenwick's customers. "Not in a list, not in a total, not by accident."

**Where does the server learn which side is asking?** The answer: From the caller's token. Keycloak writes the side into it.

- **What we do:** Switch on **row-level security**: the database checks every single row against the caller's side before it hands the row over. The server only passes a note along with each question, saying who's asking.
- **Sounds right, but:** "On my own keyboard nobody signs in. So there the server can simply treat the caller as an advisor." Then one forgotten setting would show everything. It's the other way round: where nobody signs in, the server reads the setting `LARKSPUR_SIDE`, and while that's empty it shows nothing and says that nobody has named a side. You write `advisor` there yourself, because you work for Orrinmoor, the advisors, who may see both companies.
- **Why:** An AI may choose what to ask. It must never choose as whom. A `WHERE side = …` in every query would also keep the sides apart, until one query forgets it. A rule inside the database covers the query that somebody writes next year.
- **How:** (1) One rule per table: `current_setting('app.side', true) IN ('advisor', side)`. Read it like this: the note says "advisor", or it says the same as this row's own `side`. (2) The server writes the note with `set_config('app.side', %s, true)`, in the same **transaction** as the question. That's a few database commands that belong together. The last `true` means: forget the note when the transaction ends. Connections are shared, and the next caller must not inherit it. (3) No note at all? Then no row matches. Forget something, and you see less, not more.
- **How you know it works:** Look at the deliveries through four pairs of glasses. An advisor sees 6 rows with 491 pumps (the 298 from Lab 31 were one batch of them). Halvenwick sees the same 6. Quillon sees 0, and a caller with no side sees 0. Totals are hidden too. And Ines, signed in from Quillon, asks for batch HV-0417 and reads `there is no batch HV-0417`.

```text
LARKSPUR_SIDE=quillon uv run python scripts/call_tool.py --server larkspur-finance batch_report batch=HV-0417
```

### Lab 34: Two texts without a common word

**The problem:** Quillon's study says that its drug needs "something that a patient wears and forgets about". Halvenwick's patent describes "a pump you can stick on". It's the same idea, and the two texts share not one important word. Maren's team wants to find such pairs, and a normal search box compares words.

**How does a search find the second text from the first?** The answer: Turn each passage into numbers that stand for its meaning.

- **What we do:** Search by meaning: a model gives every paragraph a place, the question gets a place too, and the nearest paragraphs come back. Below a score of 0.6 the server returns nothing.
- **Sounds right, but:** "Text is text. When a model turns texts into numbers, the question goes through it in exactly the same way as the documents." This model wants to be told which is which: documents get the words `search_document:` in front, questions get `search_query:`. Leave them out, and the search still answers, only worse, and nothing warns you.
- **Why:** People don't know the other company's words. And an empty list is an honest answer, better than three weak hits that a model turns into a confident story.
- **How:** (1) The model `nomic-embed-text` runs on your own machine and turns a text into 768 numbers. A **score** says how near two such places are. It's no percentage: with this model even nonsense scores about 0.5, and good hits lie around 0.65 to 0.7. That's why the line is at 0.6. (2) **Milvus** is a database for such numbers: it finds the nearest ones fast. It doesn't know who's asking, so our own code puts the caller's side into every search as a filter. (3) The same code also fits Pinecone, a vector database that you rent on the internet. You can try its calls without an account or a bill: a practice server plays Pinecone from its published description. It checks only the form of a request, not how good the search is.
- **How you know it works:** As an advisor you get Quillon's dosing study at 0.695 and 0.688, and Halvenwick's patch pump at 0.666: both halves, side by side. Ask the same as Quillon, and the third hit is Quillon's own depot gel at 0.652. Only the advisors may see the match, and that's on purpose.

```text
LARKSPUR_SIDE=advisor uv run python scripts/call_tool.py --server larkspur-ip-library search_by_meaning question="a device that gives many small doses"
```

### Lab 35: Five megabytes of measurements

**The problem:** The inspection report for batch HV-0417 is a PDF with a chart. Next to it lies a table of 400,000 measurements: 5,488,908 bytes. The AI asks for both.

**What does the tool give back for files like these?** The answer: One sentence about the file, and a ticket that says where it is.

- **What we do:** Build a cloakroom. A text comes back as text, in parts of 4,000 bytes: about a page each, a comfortable bite for a small model. The long documents of Lab 16 came the same way. Any other file stays where it is, and the tool hands out a ticket: one sentence, and an address that starts with `s3://`. MCP calls it a **resource link**.
- **Sounds right, but:** "Then hand out an address in place of the file. With it, a program can fetch any file through the server. The five megabytes too." The address is the right idea. But the server looks at a file's size before it fetches anything, and above 2,000,000 bytes it refuses: `is too large to send: 5488908 bytes, the limit is 2000000`. So the big table gets an address that names it, and it's still too heavy to travel this way.
- **Why:** Tools are for the model, and a model needs words. The heavy file is for the program around it, or for a person. Each one gets what it can use.
- **How:** (1) **SeaweedFS** runs as `c5-seaweedfs`. It's an **object store**: it takes any file, keeps it under a name, and hands it back. It speaks S3, the common language of such stores. (2) Two keys exist before its first start: the loader's may read and write, the server's may only read. A store with no key at all lets everybody do everything. (3) A person turns a ticket into the file with a small program. `scripts/open_file.py` reads the address from the server as an MCP **resource** and saves the file. (4) The first folder in a file's name is the side. "Not there" and "not yours" get the same answer.
- **How you know it works:** For the PDF: `1740 bytes. A person can open it at s3://deal-files/halvenwick/inspections/HV-0417.pdf`, and `scripts/open_file.py` saves it for you. For the table, the same program gets the clear no from above. And when the server's key tries to write: `AccessDenied`.

```text
LARKSPUR_SIDE=advisor uv run python scripts/call_tool.py --server larkspur-blobs list_files
```

### Lab 36: If this supplier drops out

**The problem:** A contract says that Corvane Valves may leave when Halvenwick is sold. Maren asks: what hangs on them? Who delivers to whom is a chain of several steps. So the supply chain goes into a **graph database**: dots for suppliers, parts and products, and lines for who makes what. Its language is called Cypher, and a local model can write it.

**Do you let the model write the queries? The lab held a contest: five questions, the model's own queries against two fixed tools. How did it end?** The answer: Own queries 0 right, tools 5: keep to the fixed tools.

- **What we do:** Offer two fixed questions as tools: who stands behind a product, and what depends on a supplier. The model picks a tool and a name.
- **Sounds right, but:** "A query that runs without an error is a right query." The model asked for a "Product" called "Pressure Valve". In the graph that's a part, written in small letters. So the database found nothing and answered `[]`. No error. And an empty list reads like "there are none".
- **Why:** A wrong query doesn't fail. It answers. You only find out by counting right answers, so count before you trust.
- **How:** (1) **Neo4j** runs as `c5-neo4j`. Its free edition has no logins that can only read, so the whole database is started read-only. `scripts/load_graph.sh` opens it, fills it, and locks it again. (2) Both questions follow the lines up to six steps deep, and only lines that the caller's side may see. (3) An unknown name doesn't give an empty list. The tool answers with the names it knows.
- **How you know it works:** Four chains lead to the infusion pump. And one name, Tessaly Polymers, stands behind products of both companies: the infusion pump and QB-17. Neither of them knew.

```text
LARKSPUR_SIDE=advisor uv run python scripts/call_tool.py --server larkspur-graph suppliers_of name="infusion pump"
```

### Lab 37: A message that nobody heard

**The problem:** 4 August, 14:05. A machine in the plant writes: "3 of 20 valves stay shut". The message was sent and stored, but nobody was listening. The plants talk all day through **Kafka**, a kind of radio station for programs that also keeps everything on tape. An AI, though, only speaks when it's asked.

**How do the plants' messages reach the AI?** The answer: The server listens, and sends a short "something changed".

- **What we do:** Let the server listen for the model: hear everything, remember a little, announce slowly.
- **Sounds right, but:** "Then send a note for every single message. That way nobody misses anything." In the lab, 5,000 messages come in at once. The server announces at most once a second, so the client got 2 notes for those 5,000. It lost nothing, because the news itself waits on the server.
- **Why:** A model can't sit next to a radio. But it can be tapped on the shoulder, and then ask one good question.
- **How:** (1) Kafka runs as `c5-kafka`. A channel is called a **topic**, and ours is `plant.events`. Every message on its tape has a number, its **offset**. The server reads from the first one, so even a server that starts late learns the whole story. (2) For each plant it remembers the last 50 messages in a small **buffer**. Alarms get 20 seats of their own. (3) Before each answer it makes sure that it has heard everything up to now. "No news" and "I can't hear" must never look alike. (4) The tap on the shoulder is standard MCP, as in Lab 15: the client subscribes to a resource, here `plant://north/latest`, and the server tells it "this one has changed". The lab also builds a bridge of its own, MCP over a **WebSocket**, a line that stays open, because web pages and control rooms often have one already. That bridge isn't part of the standard, so both ends have to be ours.
- **How you know it works:** Start the watcher and let the machine speak. One second later the watcher prints an update.

```text
uv run python scripts/watch_plant.py north
```

### Lab 38: Three pages for one number

**The problem:** Five servers, five answers. To find one number, Halvenwick's cash, the AI has read three pages. And what nobody needed doesn't only take up room. It distracts.

**How does the AI get only what it needs, from several systems, in one answer?** The answer: It ticks topics on a form that we prepared, and one answer comes back.

- **What we do:** Put an order form inside the server. It's **GraphQL**: a query language in which the caller lists the fields it wants, and the answer has exactly that shape. Our caller only ticks topics. Only the ticked fields are fetched, from several stores, and one answer comes back.
- **Sounds right, but:** "Let the caller name the topics it wants, such as cash or files. Five `if` lines in one function will do. Nobody needs a query language for that." For five topics that would work today. But the order form that we build does more than choose. Each field is a small function that runs only if it was ticked, a source that's asleep costs only its own topic, and many small questions are collected into one. With `if` lines you'd build each of those yourself, and again for every new topic.
- **Why:** Short answers keep a small model on the point. And one tool with five boxes to tick is easier to choose than five tools.
- **How:** (1) The form is written with the library Strawberry, in `overview.py`. For each topic (cash, revenue, batches, files, suppliers) there's a prepared piece of a query. Such a piece is called a **fragment**. (2) Asking once for 200 batches and then once more for the deliveries of each makes 201 questions. That mistake has a name, **N+1**. A **loader** collects the small questions and asks them as one: 2 in place of 201. Every request gets a new loader, because one that lived longer would hand Quillon what an advisor fetched a minute ago. (3) There's no GraphQL address on the network. The only door is the tool `company_overview`. And an order may go 5 levels deep at most, as a second lock.
- **How you know it works:** Tick only `cash`, and the answer has 243 characters. Tick all five topics, and it has 1276.

```text
LARKSPUR_SIDE=advisor uv run python scripts/call_tool.py --server larkspur-overview company_overview company=halvenwick 'topics=["cash","suppliers"]'
```

### Lab 39: The same question, twenty times

**The problem:** The same question arrives twenty times in a minute, and the server walks to the database every single time. A **cache** is a shelf for answers: look there first, fetch only when the jar is missing, and keep a copy for the next caller.

**Which of these may stand on the shelf for a while? Tick all that may.** The answer: The list of tables and what's in them; A quarter's figures; The report on one batch.

- **What we do:** Look, fetch, keep: the pattern is called **cache-aside**. Each jar gets a label, and a time to live, its **TTL**.
- **Sounds right, but:** "What may stand on the shelf may stand there all day. A quarter's figures don't change any more." A correction may still come, and a batch that's "in use" can turn into "recalled". So every jar gets a time of its own: the list of tables one hour, a quarter's figures ten minutes, a batch one minute. To find the time, ask one question: what happens if this answer is a little out of date?
- **Why:** The shelf saves the walk for answers that rarely change. And it stays a convenience, because nothing is ever only on the shelf.
- **How:** (1) `c5-valkey-cache` is a Valkey of its own, on port 6380. When it's full, it drops the jars that are asked for least. That's why it doesn't share the Valkey of the rate limits: a dropped limit would hand a caller a full bucket of coins again (Lab 26). (2) The label names everything that could change the answer: the server, the caller's side in plain text, and a fingerprint of the question and its values. (3) Each jar gets a few random seconds on top, so that they don't all run out at the same moment.
- **How you know it works:** Twenty identical questions: `from the shelf: 19, from the database: 1`.

```text
LARKSPUR_SIDE=advisor uv run python scripts/cache_demo.py
```

### Lab 40: One question, three addresses

**The problem:** "Which customers received pumps with batch HV-0417, and what do we know about it?" The figures are at one address, the research at a second, the files at a third. So you build a **gateway**: a front desk, one server that asks the others. A caller arrives there with a token.

**The desk now has to ask three servers for this caller. What does it show them?** The answer: A new token for each server. Keycloak swaps the caller's for it.

- **What we do:** Open one guarded door, on port 8107. Behind it the desk swaps the token for each server. For the question above it asks finance and files at the same moment and then the library, and it waits 15 seconds at most in each round.
- **Sounds right, but:** "The desk has checked the caller. So the servers behind it can trust the desk and skip their own check." Each server still checks the token for itself: was it made for me, and which side stands in it? In the lab the desk decided nothing about sides. The caller's side travelled inside the swapped token, and each system behind decided for itself.
- **Why:** One address is easier to guard and easier to use, and nobody who asks has to know which system holds what. And with a new token per server, nothing that arrives at the front can open the rooms behind.
- **How:** (1) The lab calls the three systems behind the desk a **data lake**: rows, meanings and files, reached from one shore. `lake.py` asks Keycloak for one token per server, each with a single right: `finance:read`, `blobs:read` (the files) and `ip-library:read` (the research library: patents and studies are a company's intellectual property, IP for short). (2) The desk has two tools of its own and doesn't repeat the tools of the servers behind, because our small model chose better from a short list. `batch_file` works in two rounds: only when the figures are there does it know which part the batch is about, a pressure valve, and can ask the library. `find_in_sources` looks for a name or a topic in all three at once. (3) Of the five new services, only one has a port on your machine: 8107. Finance, library and files can't be reached from your machine at all. The guard in front lets through just two arguments, `batch` and `words`.
- **How you know it works:** One call brings it all: the three customers and their pumps, the reason from the research library (a softener makes the spring sticky above thirty degrees), and two tickets, for the inspection report and for the table of measurements.

```text
uv run python scripts/call_tool.py --server larkspur-gateway-http batch_file batch=HV-0417
```

## 🔌 Pull the plug

| What somebody does | What happens |
|---|---|
| **The alarms' own seats.** The plant server remembers the last 50 messages of a plant, and alarms have 20 seats of their own. A colleague calls that double work, and reads the alarms from the 50 seats as well. Then a busy night brings thousands of temperature readings. | **It answers as if all were well, and it isn't.** 27 degrees, everything looks fine. The alarm about batch HV-0417 was washed out of the 50 seats by messages that mean nothing. No error and no warning. Whenever a memory has a limit, ask what gets pushed out first. **What you see:** `latest (12 Aug 07:23): 27 degrees in hall 2` (Lab 37) |
| **Every login the vault has lent.** A program asks the finance database for a customer's deliveries every 3 seconds. In the middle of it, somebody tells the vault to end all the logins it has lent out, at once. | **It carries on, and hardly anybody notices.** One warning in the log, one new login, and the answers go on. It's the second try from Lab 32 at work. And it stays at one: if the database still says no after that, something else is wrong, and then you want to hear about it. **What you see:** `docker exec c5-vault vault lease revoke -prefix database/creds/finance-reader` (Lab 32) |
| **The side on a jar's label.** The label of a jar names the caller's side. "It's the same batch for everybody", says a colleague, and takes the side off to save room. Quillon asks about Halvenwick's batch and is told that there is none. A refusal leaves no jar. Then an advisor asks. Then Quillon asks once more, with the very same words. | **It answers as if all were well, and it isn't.** The third answer comes from the shelf, and it's the advisor's jar. Row-level security and the borrowed login are still in place, but the database wasn't even asked. Everything that could change an answer belongs on the label. **What you see:** `"pumps_delivered":298` (Lab 39) |
| **The depth limit of the order form.** An order may go 5 levels deep. "Our tool only sends prepared orders anyway", says somebody, and switches that limit off. Months later a colleague adds a tool that takes free orders. A caller orders the batches of a company, for each batch its company again, for that company its batches again … four rounds. The company has three batches. | **It answers, but at a much higher price.** It still answers. But one short order caused 40 questions, and with twenty batches it would be more than eight thousand. The loader can't help: it collects the questions for deliveries, and these ask for batches. With the limit switched on, the same order is refused before the database hears of it: `exceeds maximum operation depth of 5`. Today the tool only sends prepared orders, so the limit is a second lock, made for exactly that later day. **What you see:** `1 + 3 + 9 + 27 = 40 questions to the database` (Lab 38) |
| **One small entry at Keycloak.** The right `gateway:read` at Keycloak carries two small additions, called mappers. The second one writes the desk's own name onto every token with that right. It's easy to overlook, and somebody deletes it. | **Nothing comes through, and the reason is written down.** Keycloak only swaps a token for somebody whose name stands on it. Now the desk's name is missing, so Keycloak refuses, the desk gets no token for any server behind it, and all of them stay silent. The desk's log shows Keycloak's answer: a `400` or a `403` points to this mapper, or to a right that's missing at the gateway's own entry at Keycloak. **What you see:** `docker logs c5-gateway \| tail` (Lab 40) |

## 🧩 Your turn: odd things in the hall

1. **One token for everything.** A colleague reads the gateway's code and shakes their head. "Three trips to Keycloak for every question? The caller's token is valid. Pass it on to finance, files and research, and we save all three." **What's the risk in that?**

<details><summary>One way to answer</summary>

A token that opens every room is worth stealing at the front. You find: You've solved this once before. In Lab 25 a partner's server needed something on a user's behalf, and you didn't hand over the user's token. You exchanged it at Keycloak for one that was made for the partner, with a single right. *The desk swaps the token three times. What has to be different in the three new tokens, and what has to stay the same?* Different: the one door each opens. The same: who's asking, and for which side. A token should open one door. A server that has to ask on somebody's behalf swaps the token. It doesn't pass it on. (Labs 25 and 40)

</details>

2. **Three confident hits about football.** Somebody has been tidying the settings. The usual questions still get their good hits. Then Maren asks the research library, just for fun: "Who won the football match?" The library holds papers about pumps and medicines. It answers with three passages. **What has most likely happened?**

<details><summary>One way to answer</summary>

The floor under the scores has been taken away. You find: The three scores are 0.497, 0.496 and 0.495, almost the same. And the setting `LARKSPUR_MIN_SCORE` stands at 0. *The AI receives those three passages with the words "here's what the research library says". What will it do with them?* Build a confident answer out of the three passages. A search by meaning never comes back empty by itself. You decide what's too far away, and you measure where that line lies for your own model. (Lab 34)

</details>

3. **Monday, and finance is silent.** Monday morning. Your laptop was off over the weekend. You start the servers and ask for batch HV-0417. The tool answers: `the finance database can't answer right now`. Postgres is running. **Where do you look first?**

<details><summary>One way to answer</summary>

At the vault. The server borrows its login there. You find: The vault's container is up. But this vault keeps everything in memory, and over the weekend it was stopped. Its rules are gone, and so is the server's way in. *A colleague says: "This will happen again. Let's put a fixed password into the settings as a spare." What do you answer?* No. One command gives the vault its rules back. When a safety part fails, repair the part. Don't build a way around it. (Lab 32)

</details>

4. **A new one: two clinics, one pharmacy.** This one isn't from any lab. Two clinics, North and South, share one pharmacy service, and the service wants an AI helper. The **stock** is in a database, and both clinics' rows lie in the same tables. The **delivery notes** are scanned PDFs. And every **fridge** reports its temperature every few seconds. A nurse at South asks: "Is our insulin from last week's delivery still good, and where's the delivery note?" **Plan the hall. How does the AI ask the stock database? Who decides that the nurse sees only South's rows? What does she get for the PDF? Who listens to the fridges? And what does the helper say if the fridge system is down just then?**

<details><summary>One way to answer</summary>

**The stock:** a few fixed questions, such as "what do we have of this medicine?". The AI fills in the name. It never writes the query, and the server's login can only read. **The clinic:** it comes from the nurse's sign-in, never from something the AI fills in. The database itself hides North's rows, so one forgotten filter can't show them. **The delivery note:** a ticket, not the scan. The scan is heavy, and the nurse's own program can open it with the ticket. **The fridges:** a server listens all day and keeps the latest readings. It tells the helper only that something has changed, and the helper then asks. And a fridge's state never goes on a shelf of old answers. **A system is down:** the helper says what it knows and names what's missing. "I can't reach the fridges right now" is a very different sentence from "no alarms".

</details>

## 💬 Explain it without the jargon

5. **Tobias Reyes, the firm's counsel:** Who in this building knows the password of the finance database?

<details><summary>One way to answer</summary>

The server's password? Nobody, because there isn't one any more. The vault makes a fresh login for the server that lasts 15 minutes and can only read. If one of those ever leaks, it's worthless within minutes, and its name tells us which server had borrowed it. What's left is the administrator's password: it lies in one file that only I can read, and none of our own servers ever sees it. (Labs 31 and 32)

</details>

6. **Maren Achterberg, deal partner:** I asked for the inspection report and got an address that starts with s3://. Where's my PDF?

<details><summary>One way to answer</summary>

It's still in the file store, and that's the right place for it. The AI only gets a ticket: a whole file would have to be rewritten in letters and would grow by a third, and a model needs words, not bytes. Your program takes the ticket, reads the file from the server and opens it for you, as long as your side may see it. (Lab 35)

</details>

7. **A new developer on the team:** Why is GraphQL hidden inside a tool? Give the AI the address and let it ask what it wants.

<details><summary>One way to answer</summary>

Because an open address would be a second front door: it would need a guard, a sign-in and limits of its own, and any caller could write any order. Now there's one door, the tool. The pieces are prepared, the model only ticks topics, and whatever comes in has passed the same checks as every other tool call. (Lab 38)

</details>

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`.

| Command | What it does |
|---|---|
| `scripts/lake.sh` | Opens the lake for the day: finance, vault, library, files, shelf, certificates, our servers, the guard. The graph and the plants stay asleep |
| `scripts/systems.sh data vault blobs graph` | Starts only the systems you name and stops the others. This set serves the map and the order form; put `stream` at the end for the radio |
| `uv run python scripts/call_tool.py --server larkspur-gateway-http batch_file batch=HV-0417` | One question to the front door |
| `LARKSPUR_SIDE=quillon uv run python scripts/call_tool.py --server larkspur-finance batch_report batch=HV-0417` | The same question from your own keyboard (stdio), where you name the side yourself: here as Quillon |
| `uv run python scripts/load_ip_library.py` | Fills the research library again |
| `scripts/load_graph.sh` | Fills the supply graph again, and locks it |
| `uv run python scripts/plant_events.py` | Plays the plants' week |
| `docker exec c5-valkey-cache valkey-cli flushall` | Clears the whole shelf: only copies, nothing is lost |
| `docker logs --since 10m c5-gateway` | Why somebody didn't answer |
| `uv run pytest -q` | The 100 everyday tests, no services needed |
| `docker compose -f infra/compose/compose.yaml --profile "*" stop` | Closing time: stops every service. The data stays, but the vault forgets its rules: start again with `scripts/lake.sh` |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Parameter (`%s`, `$name`) | A value that travels next to a query, never inside it |
| Row-level security | The database itself decides which rows a caller gets |
| Vault, lease | A program that keeps secrets and hands them out / how long a borrowed login lives |
| Embedding, score | Meaning as a list of numbers / how close two meanings are |
| Ticket (resource link) | Names a file without carrying it |
| Topic, offset, buffer | A channel in Kafka / the number of a message on its tape / a small memory for the last few things |
| Fragment, N+1, loader | A prepared piece of a query / one question per row, by accident / the helper that collects them into one |
| Cache-aside, TTL, stale | Look, fetch, keep / how long / still there, no longer true |
| Gateway, fan-out | One door for many servers / one question to several at once |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `the finance database can't answer right now` | The vault was restarted and has forgotten everything | `scripts/lake.sh`. When only finance is running: `scripts/systems.sh data vault` (Labs 32 and 40) |
| `"not_available": {"finance": "no answer"}` | A server is asleep, or the token swap was refused | `docker logs c5-gateway` names the reason (Lab 40) |
| `nobody has said which side you belong to` | Over stdio nobody signs in, so there's no side | Put `LARKSPUR_SIDE=advisor` in front of the command, or into `.env` (Lab 33) |
| The answer is out of date | It's a jar from the shelf, and its time hasn't run out yet | Wait for its time to run out, or clear the shelf (Lab 39) |
| `the research library can't answer right now` | The model server or Milvus is asleep, or the library was never loaded | `scripts/lake.sh` wakes both. Still silent? Fill the library: `uv run python scripts/load_ip_library.py` (Lab 34) |
| `the supply chain can't be read right now`, or `we can't hear the plants right now` | Neo4j or Kafka is asleep. `scripts/lake.sh` doesn't wake them | `scripts/systems.sh data vault blobs graph`, with `stream` at the end for the plants (Labs 36 to 38) |

## 💼 Interview questions

1. **"How do you keep two companies' data apart when one AI serves both?"** "The side comes from the checked token, never from an argument. Every store filters by it: Postgres with row-level security, the vector search inside the query, the cache on its label." (Labs 33 to 39)
2. **"Would you let a model write its own SQL?"** "Not as the main way in. I give it a few fixed questions with parameters, on a login that can only read. When we tried free queries on our supply graph, the model's own were right 0 times out of 5, and the fixed tools 5 out of 5." (Labs 31 and 36)
3. **"What does a good gateway do when one system is down?"** "It gives what it has and names what's missing, with the reason. An empty list would look like "there is nothing", and somebody would believe it." (Lab 40)

## 🎪 What you built, lab by lab

| Lab | What you added |
|---|---|
| 31 | Postgres behind fixed questions |
| 32 | A vault that makes a login for 15 minutes |
| 33 | Each side sees its own rows |
| 34 | Search by meaning with Milvus, and a practice server for Pinecone |
| 35 | Texts in parts, and tickets for every other file |
| 36 | The supply chain as a graph |
| 37 | News from the plants, and our own WebSocket bridge |
| 38 | GraphQL: tick what you need |
| 39 | A shelf for popular answers |
| 40 | One front door for three systems, and the Phase 4 report |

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

The data is there, and one door leads to it. Next question: who exactly may do what, from where, and which record proves it afterwards? Lab 41 starts with zero trust. See you there 👋
