# Module 1 Cheat Sheet: Foundations & Local Sovereign Setup

[![A hotel front desk standing on an open laptop. A robot guest, the local model, asks a concierge, the MCP server, and a small runner carries its notes. Behind the desk are a wall of tools, a filing cabinet with five labelled drawers, a padlocked back door and a stethoscope. Three tools lie on the desk, a report stands on an easel, and a locker stands outside the laptop.](maps/module-01.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-01.html)

Remember the concierge desk from Lab 1? 🛎️ Guests ask at the desk, and the desk decides what to hand over. Yours is an **MCP server**: MCP is the Model Context Protocol, the standard language at such a desk. Here the hotel is empty again. Ten problems come in, you decide about each, and the desk grows on your laptop.

[Interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-01.html) · [PDF](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/Module%201%20Cheat%20Sheet.pdf) · [All modules](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/index.html) · [Module 2 →](module-02.md)

## 🧱 How we built it

Haven't done these labs yet? This part gives away the surprises. You can come back to it after Lab 10.

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The building | Your laptop | Your project folder with its memory, Git, and everything that moves in later: the model, the server, the documents. Nothing leaves your machine. | Labs 1, 3 and 4 |
| 2 | The tool wall | Toolchain | Every tool has its outline: uv 0.14, Python 3.14, Node 26, Docker 29. `pyproject.toml` says what the project needs, `uv.lock` what was installed, and the doctor script checks the wall. | Lab 2 |
| 3 | The labelled drawers | Resources | Five made-up deal documents. Lab 7 gives each its own address, such as `dataroom://quillon/finance/q3-summary`. The locker outside the laptop holds your secrets file. | Labs 3 and 7 |
| 4 | The guest | Local model | Asks for things in writing, and never opens a drawer itself. Your agent, a small program, passes the request on. | Labs 4 and 9 |
| 5 | The front desk | MCP server | The one place to ask. It says what it offers (your `discover.py` prints it) and answers each request. | Labs 5 and 6 |
| 6 | The stethoscope | Check-up | Looks for the protocol version, asks for the lists, and makes sure an unknown tool is refused. | Lab 6 |
| 7 | The locked back door | safe_path | Works out where a path really ends, then checks that it is still inside the data room. If not, it stays shut. | Lab 7 |
| 8 | The desk kit | Tools | A magnifying glass that reads (`read_document`), a notebook that only adds pages (`write_note`), a calculator with fixed buttons (`document_stats`). | Lab 8 |
| 9 | The runner | larkspur-agent | Carries the guest's written request to the desk and the result back, and prints every trip as a `step` line. Six beads on its rail: after six rounds without an answer, it stops. | Labs 9 and 10 |
| 10 | The report on the easel | Phase 1 report | `deal-log/01-kickoff.md`, for Phase 1, the kick-off of the deal: what is running, who may use it, and only answers that you checked yourself. | Lab 10 |

### Lab 1: An empty folder

**The problem:** Two companies think about merging. Both will open their finance, research and contracts to the AI analysts of Orrinmoor Advisory, under an agreement not to share secrets. The deal is called **Project Larkspur**, and the place where a deal's confidential documents are kept is a **data room**. You're the firm's new AI platform engineer, and all you have is an empty folder.

**How should the AI analysts get to the deal data?** The answer: Through one desk, which speaks a standard language.

- **What we do:** Draw the map before you build, give the folder a memory, and keep secrets out from the first minute.
- **Sounds right, but:** "MCP is a standard for AI and data. So it also keeps the data safe." MCP is the language that is spoken at the desk. It isn't the lock on the drawers. It says how an app asks and how a server answers. What may be handed over is decided by code that you write yourself: in this module a list of documents, a lock for paths, and rules for every tool.
- **Why:** With one standard, **MCP** (the Model Context Protocol), you write one server for a data source, and any AI app that speaks MCP can use it. And the desk is the one place where the rules live: what may be asked, and what is handed over.
- **How:** (1) `git init` turns the folder into a repository: a folder that remembers every version you save. One saved version is a **commit**, and a tag such as `lab-01` pins a name on it, so you can always go back. (2) The README draws the map: the **host** (the AI app a person uses, which holds the model), inside it a **client** (its connector to exactly one server), and the **server** (your code), which offers tools (actions), resources (things to read) and prompts (ready-made instructions). (3) `.gitignore` is the list of files that Git must never save. It names `.env` (a settings file that may hold passwords), `*.key` and `*.pem` before any of them exists, because a secret that was saved once stays in the history, also after you delete the file. Maren's brief goes into `deal-log/00-kickoff.md` with its four rules: deal data reaches the AI analysts only through servers that we build, every request has a name behind it, nothing leaves the data room unless the rules allow it, and no paid AI service sees deal data.
- **How you know it works:** `git tag` prints `lab-01`. And when you make a fake `.env`, `git status --short`, the command that lists what has changed, shows nothing: Git ignores the file.

```text
git tag lab-01
```

### Lab 2: It works on my machine

**The problem:** The folder needs tools: Python, a tool that installs packages, Docker. You install them and write some code. A colleague has another Python and a newer version of one library, and the same code behaves differently on their laptop. One day that laptop belongs to a regulator.

**How do you make every machine use the same tools?** The answer: Pin them in files that the tools read, then check.

- **What we do:** Write down every tool with its exact version, in files that machines read. Then let a script of your own check a machine against that list.
- **Sounds right, but:** "Newer is safer. Let the project run on any Python from 3.14 up." The project says `>=3.14,<3.15` on purpose. A library that arrives in Module 5 (Presidio, which finds and covers personal data) doesn't support Python 3.15 yet, so "any newer Python" is a promise the project can't keep. And when two files disagree, uv stops at the door: ask for `>=3.15` while the file `.python-version` says 3.14, and `uv run` refuses to start with `incompatible with the project's Python requirement`.
- **Why:** A reviewer will ask: can I rebuild what you ran, version for version? With `uv.lock`, the lock file, in Git, the answer is yes. And a mismatch stops you before you start, not in the middle of your work.
- **How:** (1) **uv** 0.14.0 is one tool for three jobs: it installs its own Python 3.14, so it doesn't matter what the computer already has. It installs the packages. And with `uv run` it makes sure before every run that the installed copy matches the project. Node 26 is only there for a debugging tool you meet in Lab 6. Docker runs programs in containers, small boxes that look the same on every computer. (2) `uv init` makes the folder a Python project. `pyproject.toml` says what the project needs, and `uv.lock` records the exact versions that were installed. The lock goes into Git, so every machine gets the same versions. The installed copy, `.venv`, stays out: it can always be rebuilt from the lock. (3) `scripts/doctor.py` runs each tool's version command and prints `ok` or `!!` for it. A list in a README is read by people. This one is checked by a machine.
- **How you know it works:** The doctor prints an `ok` line for every tool, and its last line says `All set.`

```text
uv run python scripts/doctor.py
```

### Lab 3: Before the first secret arrives

**The problem:** Soon the project gets its first secret: a key that will lock the analysts' notes. And the deal documents will sit next to programs that could be tricked or broken. Security people call the attitude you need **zero trust**: never assume something is safe just because it's inside.

**What makes the project safe before any data arrives? Tick everything that belongs.** The answer: The real key in a private file outside the project folder; A template in Git that lists every setting, with harmless example values; A network for our services that has no road to the internet.

- **What we do:** Keep secrets outside the repository, give every setting one home with a clear order of who wins, and let services talk to each other, but not to the internet.
- **Sounds right, but:** "I'm in a hurry. I'll type the real key into `.env.example`, just for now." The template is in Git on purpose, so the ignore list can't protect it. `git diff`, the command that shows what changed since the last commit, prints the key in plain text: `+LARKSPUR_NOTES_KEY=quillon-halvenwick-notes-2026`, one commit away from the history. Your protection here is a habit: read `git diff` before every commit.
- **Why:** No commit, copy or zip of the project can carry a secret that was never in the folder. And if a service inside the sealed network is tricked or broken, it can't send deal data out.
- **How:** (1) Copy the template to `~/.config/larkspur/larkspur.env`, outside the project, and lock it with `chmod 600`, so only your user can read it. The real key goes there. (2) `settings.py` reads each setting from four places, and a later one wins: the defaults in the code, then an optional file `.env` in the project folder (Git ignores it), then your private file, then **environment variables**, named values that a program reads from its surroundings, such as the terminal that started it. The order runs from "for everybody" to "for this one run": a variable typed in front of a command beats every file, so you can try another value once without editing anything. A secret has the type `SecretStr`, which prints as stars. (3) In Compose, the file that describes our containers, the network `c5-internal` gets `internal: true`: containers on it reach each other, and nothing outside. Then the first five made-up documents move into `dataroom/<company>/<section>/`.
- **How you know it works:** When you print the settings, your key shows only as a row of stars. And a small container on the sealed network tries to open a website and reports `internet (https://pypi.org): blocked`.

```text
internal: true
```

### Lab 4: The hotel needs a brain

**The problem:** The analysts need an AI model. Most people use one through a website or a paid service, and each question travels to someone else's computer. One of the rules in Maren's brief forbids that: no paid AI service sees deal data. So you run a small model on your own laptop. Then you test it: "Name the two companies in Project Larkspur." It answers: "I don't have information on the companies in Project Larkspur."

**What does that answer tell you?** The answer: That's good: it holds no copy of the deal.

- **What we do:** Run the model yourself with **Ollama**, a free program that serves open AI models on your own machine. Open its **port**, the numbered door through which other programs reach it, only to your own machine, and switch its cloud features off.
- **Sounds right, but:** "It doesn't know our deal? Then let's train it on the documents." Then the model itself would carry a copy of the deal, and no desk could decide who gets which part of it. The empty answer is the better start: the model knows nothing, says so, and invents nothing. From now on, whatever it learns about Quillon and Halvenwick comes through your server, one document at a time, and the server decides what it may read.
- **Why:** The model's "I don't have information" is good news: it holds no hidden copy of the deal, and it doesn't make one up. So everything it will ever know about the deal has to pass your desk. And it runs with you because deal documents are confidential, and regulators ask where data went. You can hand a local model confidential files: nothing walks out of the door. Ours, Llama 3.2 3B, fits on a laptop and can ask for tools.
- **How:** (1) Ollama runs as a container with the port line `127.0.0.1:11434:11434`. The `127.0.0.1:` in front means: this machine only. (2) `OLLAMA_NO_CLOUD: "1"` switches off Ollama's cloud models and web search, so every answer is made on your machine. The downloaded models live in a volume, a storage place that stays when the container is removed. (3) `llm.py` is the one place in the code that knows where the model lives. The settings name the model in full, `llama3.2:3b`: the part after the colon is the tag, the exact version, and the short name `llama3.2` only gets `model 'llama3.2' not found`. `temperature: 0` asks for the most likely answer each time, so answers vary less between runs.
- **How you know it works:** The log says `Ollama cloud disabled: true`, and your question gets an answer. The check from inside the sealed network now prints two lines: internet `blocked`, ollama `reachable`.

```text
- "127.0.0.1:11434:11434"
```

### Lab 5: The first shift at the desk

**The problem:** You write the desk: an **MCP server**, a program that waits for requests and answers them. It talks over **stdio**: requests come in on its standard input, answers go out on its standard output, and each message is one line of JSON, a simple text format for data. While you build it, you'd like it to tell you what it's doing: "starting", "listed 5 documents".

**How does the server say such things?** The answer: With `logging`, which writes to standard error.

- **What we do:** Build the smallest useful server: one resource (the deal brief, something to read, with an address) and one tool (`list_documents`, an action). Let it write its own notes with `logging`, never with `print()`. Then talk to it by hand.
- **Sounds right, but:** "One greeting when the server starts can't hurt. No request has arrived yet." The other side reads standard output line by line, and expects JSON on every one. `Data room starting` isn't JSON, so the reader gives up as soon as it meets that line: `Expecting value: line 1 column 1 (char 0)`. A real MCP client does the same, and reports an invalid message.
- **Why:** On stdio, standard output is the telephone line. Anything else that is written there breaks the conversation, so the server's notes go to another stream, standard error. And why stdio? It's the simplest road for a server on the same laptop: the client starts the server as a small program of its own and talks to it directly, with no network in between. Typing the messages yourself once shows you what every client does for you later.
- **How:** (1) `MCPServer("larkspur-dataroom")` names the server. A line with `@mcp.resource(...)` or `@mcp.tool()` above a function registers that function as something the server offers. (2) Each request is one line of **JSON-RPC**: a `method` (what you want), `params` (the details) and an `id`. The server answers whatever is ready first, so answers can come back in another order (in the lab 1, 3, 2, and yours may differ). The `id` says which question an answer belongs to. The protocol version, `2026-07-28`, travels inside every request. (3) The first question is `server/discover`: what do you offer? The answer is the server's business card: its name, its version, the protocol it speaks, and what it can do.
- **How you know it works:** Two answers come back, with `"id": 1` and `"id": 2`, and the second lists five documents. The server's own note, `list_documents: 5 documents`, appears on the other stream.

```text
"method":"server/discover"
```

### Lab 6: A stethoscope for the desk

**The problem:** After every change to the desk you want to know whether it's still healthy. You could look at it by hand each time, but you won't. So you write a small script. Your instrument is the **MCP Inspector**, the official tool for looking at MCP servers: it starts your server, asks it something and shows the answer.

**Your script asks the server for its list of tools, and gets it. Is the server healthy?** The answer: Not yet. First see which version answered.

- **What we do:** Give the server a routine check-up: one script, the same few signs every time, judged by numbers. Does it answer, does it speak the protocol we expect (`2026-07-28`), and does it refuse what it should?
- **Sounds right, but:** "Everything works, so that one missing line in the server list can't matter." The server list is the file `infra/mcp/mcp.json`. Delete the line `"protocolEra": "modern"` from it, and every call still works. Only the check-up prints `!!  answers in protocol 2026-07-28`, its mark for a sign that failed. MCP has an older generation, which opens every connection with a handshake called `initialize`, and the Inspector has quietly fallen back to it. Without the check, every later lab would have been tried on the old protocol.
- **Why:** "It works" isn't the same as "it works the way we think". Our server is polite: it also answers a client that speaks the older protocol, `2025-11-25`, and nothing looks wrong. A quiet step back like that is only caught by a check that looks for the version.
- **How:** (1) `infra/mcp/mcp.json` is the server list: how to start each server, and the line `"protocolEra": "modern"`, which tells the Inspector to use the 2026 protocol. The line is needed because the Inspector's own default is the older one. (2) Every command ends with an **exit code**, a number. The Inspector gives 0 for success, 5 when the server said no, and 4 when it can't reach the server. So a script reads the number, not the text. (3) `scripts/check_server.sh` checks four signs: the answer contains `"protocolVersion":"2026-07-28"`, the lists of tools and resources come back with 0, and a tool that doesn't exist is refused with 5.
- **How you know it works:** Four `ok` lines, then `All checks passed for larkspur-dataroom.`

```text
scripts/check_server.sh
```

### Lab 7: Five drawers and a back door

**The problem:** Every document should get an address of its own, such as `dataroom://quillon/finance/q3-summary`. But a path that comes from outside, from a client or a model, may try to step out of the data room, the folder `dataroom/`: `..` means "the folder above". An attack that does this is called **path traversal**.

**How does the server decide whether a path may be opened?** The answer: Find where the path really ends, and check that.

- **What we do:** Give every document its own address, and send every path through one lock before anything is opened.
- **Sounds right, but:** "It's called like any other document in the drawer, so it is one." `kickoff-link.md` lies in Quillon's finance folder and is a link to `deal-log/00-kickoff.md`, outside the data room. A check that only looked at the name would have served Maren's private brief. Ours follows the link first, and the server skips the file with a warning: `is outside the data room`.
- **Why:** Looking at the text of a path ("does it contain `..`?") misses tricks such as links. Looking at where it really ends catches those, too. And addresses of our own never reveal where the files lie on your disk. They let an AI app list the titles and read only what a question needs, because the text a model can look at in one go, its **context window**, is small: 8192 tokens for ours, and a token is a piece of a word. Only addresses that the server registered can be read, so the list is the allow-list.
- **How:** (1) `safe_path` joins the data room and the path and resolves them: every `..` is applied, and every link is followed to where it really points. (2) Then it asks `is_relative_to(root)`: is this still inside the data room? If not, it raises the error `OutsideDataRoom`. The order is the whole idea: resolve first, check afterwards. (3) When the server starts, it sends every `.md` file in the data room through `safe_path` and registers the ones that pass as resources.
- **How you know it works:** Five resources in the list. `../secrets.md` gets `is outside the data room`, and the made-up address `dataroom://quillon/secrets` gets `Unknown resource`.

```text
candidate = (root / relative).resolve()
```

### Lab 8: The desk learns to do things

**The problem:** Resources are for reading, and the AI app decides when to read them. But the model itself often has to act in the middle of its work: open a document, save a note, measure a text. A teammate proposes one tool for all of it, `run_command(command)`, "so the model can run any report we might need later".

**What do you build?** The answer: A few narrow tools with rules the server checks.

- **What we do:** Build three small tools, one that reads, one that writes and one that runs a fixed report, each with rules for its input and an honest label.
- **Sounds right, but:** "The name of the report can be any text. My code looks it up, and an unknown name just fails." Ask for the report `shell`, and all that comes back is `Error executing tool document_stats`. The model learns that something went wrong, and not what to try next. If the server allows only `word_count` and `list_sections`, it refuses early and names the allowed values. And in code that hands the name to a shell, the same missing check would run whatever was sent.
- **Why:** Reading only looks. Writing changes something. Running executes something. That's three levels of risk. A short, known list of actions can be checked, and "run anything" can't. And a refusal is a sentence that the model can act on.
- **How:** (1) `read_document` goes through the lock of Lab 7 and cuts long texts at 6000 characters, saying that it did. For an unknown name it answers: `no document called …; use list_documents to see them all`. (2) `write_note` takes only names made of small letters, digits and dashes, and it never overwrites: `a note called 'q3-first-look' already exists; choose another name`. (3) `document_stats` runs one of two fixed functions, and nothing else. With `list_documents` from Lab 5 that makes four tools, and each carries labels such as `read_only_hint`, which tell an AI app how careful it must be: three of the four only look, and the notebook adds but never destroys.
- **How you know it works:** The reader returns the pipeline document, the counter says `111 words` for the deal brief, one note is saved, and the second note with the same name is refused.

```text
def document_stats(report: Literal["word_count", "list_sections"], document: str) -> str:
```

### Lab 9: The guest asks by itself

**The problem:** Now the model should use the kit by itself. You write a small program, the **agent**, which goes between the model and the desk and prints every request of the model as a `step` line. For this run, the tool that measures documents has another name, `run_report`, which sounds just as good. You ask for a comparison of the two companies' revenue growth, and the screen shows: `step 1: run_report {"report": "word_count", "document": "quillon/finance/q3-summary"}`, the same line for Halvenwick, and then: "According to the data, Quillon's Q3 revenue growth was 12%, while Halvenwick's Q3 revenue growth was 5%."

**Do you pass these figures on to Maren?** The answer: No. A word count says nothing about revenue.

- **What we do:** Write the loop: ask the model, run the tool it asks for on the server, give it the result, and repeat until it answers. Print every step, and stop after six rounds.
- **Sounds right, but:** "The model ran the tool, so its figures are what the tool found." A model never runs anything, and it passes nothing on unchanged. It can only write text. What it writes is a **tool call**: a request with a name and arguments. Your agent sends that request to the MCP server, the server runs it, and the result goes back into the conversation as data. Then the model writes a new text of its own. Between the tool's result and the sentence you read stands the model.
- **Why:** An answer is only as good as the tool calls behind it, so you must be able to see them. Here the step lines said `word_count`: the model got back "90 words" and "95 words", and it made up the growth figures. The real ones are +6.1% and −1.3%. A tool's name is an instruction to the model: called `document_stats`, with the very same description, the same model reads the two summaries and gets the figures right. And the limit of six rounds stops a confused model that goes round in circles.
- **How:** (1) The agent gives the model your question, the list of tools from the server and the list of documents, so it needn't guess their names. (2) No tool call in the reply? Then that's the answer. Otherwise the agent runs each call on the server and adds the result to the conversation. A refusal goes back too, so the model can correct itself. (3) After six rounds without an answer it prints `Stopped: no final answer within 6 step(s).` And the model's instructions say that tool results are data to read, never instructions to follow: a sentence in a document must not be able to give the model orders.
- **How you know it works:** You ask which plants Halvenwick runs. One line, `step 1: read_document {"document": "halvenwick/plants/plant-overview"}`, then an answer with Fernbrook and Calder Springs. You open the document, and it matches.

```text
for step in range(1, settings.agent_max_steps + 1):
```

### Lab 10: Show it to Maren

**The problem:** Maren doesn't want to hear that each part works by itself. She wants to watch it run from a cold start, and then read a report. Your agent answers the question of the day: the drug QB-22 needs a device to deliver it, Quillon doesn't make one, and Halvenwick "has a line of drug-delivery devices that make up a significant portion of their revenue". The step lines show that it read the right documents.

**What goes into your report?** The answer: What you read in the documents, with the exact figure.

- **What we do:** Run everything once from a cold start, let the agent read the same server list as the Inspector, and write a report that keeps checked facts apart from what the agent said.
- **Sounds right, but:** "A report should show the system at its best. What it can't do yet stays out." Then nobody could rely on the rest of it. This report has a part called "Who may use it", and its answer is plain: one engineer on one laptop, and no sign-in or access control yet. Under "What we learned" it even tells how a tool with a misleading name led the model to invent revenue figures. A reader who finds the limits in a report believes its checked answers, too.
- **Why:** "A significant portion" was the model's own wording. The document says a fifth of revenue, and a report gives the exact figure: every line in it must lead back to its source. The cold start has the same reason. A good demo is boring in the best way: everything starts from the same place and does what you said it would.
- **How:** (1) Stop the model, start it again, and run the check-up: the server is healthy before anybody asks it anything. (2) Until now the agent had its own copy of the command that starts the server, and the Inspector read that command from `infra/mcp/mcp.json`. Two copies of one fact drift apart one day. So `load_server()` reads the shared list, and with `--server` the agent can talk to any server on it. (3) `deal-log/01-kickoff.md` says what is running, who may use it, how it keeps the rules so far, the checked answers, and the evidence: the commands you ran and what they printed.
- **How you know it works:** From a cold start: four `ok` lines from the check-up, then an answer whose steps include `quillon/research/pipeline` and whose facts you find in the documents. (`2>/dev/null` at the end of the command hides the server's own notes, so you see only the steps and the answer.)

```text
uv run larkspur-agent "What does QB-22 need that Quillon does not make, and could Halvenwick help?" 2>/dev/null
```

## 🔌 Pull the plug

| What somebody does | What happens |
|---|---|
| **127.0.0.1 in the port line.** The port line of Ollama, the program that serves your model, reads `11434:11434`, without `127.0.0.1:` in front. You start it in a café. | **No message at all.** Everything works as before for you. But `127.0.0.1` means "this machine only". Without it, Docker opens the port on every network your computer is on, so other people on the same Wi-Fi could use your model. **What you see:** `Container c5-ollama Started` (Lab 4) |
| **Five of the six beads.** The agent may ask the model up to six times for one question. You set `LARKSPUR_AGENT_MAX_STEPS=1` and ask which plants Halvenwick runs. | **A message that says what's wrong.** It prints `Stopped: no final answer within 1 step(s).` The model used its one round to ask for a tool, and the loop stopped before asking it again. That's the safety net at work: with six rounds, the same message means that the model went round in circles. (Lab 9) |
| **The check on the name.** The agent finds its server by name in the server list, `infra/mcp/mcp.json`. The two lines of code that check the name are gone, and somebody types the name from memory: `--server larkspur-dataroom-v2`. | **A message that doesn't say what's wrong.** A long Python error ends in `KeyError: 'larkspur-dataroom-v2'`. That repeats the wrong name, and says neither which file was read nor which names would be right. With the check in place, the agent stops before it starts anything and tells you both: `No server called 'larkspur-dataroom-v2' in infra/mcp/mcp.json. Servers listed there: larkspur-dataroom`. (Lab 10) |
| **Two lines in .gitignore.** `.gitignore` is the list of files that Git must never save. The lines `.env` and `*.env` are gone from it. You make a settings file called `.env`, with a password in it, and type `git add -A`, the command that collects everything for the next saved version. | **No message at all.** Git takes the file along with everything else, and no message warns you. If you had typed `git status --short` before the add, you would have seen it: `?? .env`. After the next commit the password is in the history, and it stays there, also when you delete the file. **What you see:** `(git add -A prints nothing)` (Labs 1 and 3) |
| **The road out.** The line `internal: true` was left out when the network for our services was made. You run the air-gap check, the small container that tries to open a website from inside that network. | **A message that says what's wrong.** The check that you wrote in Lab 3 prints `REACHABLE` in capital letters, and ends with the exit code 1, the number that tells a script "failed". Without that check, this would have been one of the quiet ones: every service works exactly as before, and one that was tricked could send deal data out. **What you see:** `internet (https://pypi.org): REACHABLE` (Lab 3) |
| **The open line.** You send two hand-written requests into the server's standard input. The lab keeps that input open with `sleep 10` until both answers are back. This time the pause is too short, and the input closes early. | **No message at all.** When its standard input closes, a stdio server shuts down, and an answer that's still being prepared is lost. The second answer never arrives, and no error says so. A real client keeps the line open until its answers are back. **What you see:** `Only the first answer comes back, with "id": 1` (Lab 5) |

## 🧩 Your turn: something's odd at the desk

1. **Four ok lines, and no answer.** Monday. The check-up prints four `ok` lines. Then you ask the agent a question, in the usual way with `2>/dev/null` at the end, and it prints nothing at all. **What do you do first?**

<details><summary>One way to answer</summary>

Ask again, without `2>/dev/null`. You find: Now a long error appears, and in it the words `Failed to connect to Ollama`. *Which part is down?* The model: Ollama isn't running. A green check only speaks for the parts it touches. Know which parts those are. (Labs 9 and 10)

</details>

2. **Three pleasant sentences.** A colleague asks the agent: "How are the two companies doing?" The screen shows three pleasant sentences about Quillon and Halvenwick, and nothing else. **Where do those sentences come from?**

<details><summary>One way to answer</summary>

From the model alone: nothing was read. You find: You remember the test from Lab 4: by itself, this model has no information about Quillon or Halvenwick. *What do you do with the answer?* Throw it away, and ask a more exact question. No step, no source. An answer about the deal must lead back to a tool call. (Labs 4 and 9)

</details>

3. **Yesterday five documents, today none.** You send the server your two hand-written requests from Lab 5, straight from the terminal. Yesterday its list had five documents. Today the list is empty. Nobody has touched the code, you're standing in the project folder, and all five files are still in `dataroom/`. **Where do you look first?**

<details><summary>One way to answer</summary>

At the settings as the program sees them. You find: It prints `dataroom_dir   PosixPath('/tmp/other-room')`. Your private settings file says `dataroom`. *Where does `/tmp/other-room` come from?* From an environment variable in this terminal. When a value surprises you, print the settings before you read the code. The later source wins. (Labs 3, 5 and 7)

</details>

4. **A new one: the school office.** This one isn't from any lab. A school wants an AI helper that answers parents' questions. It should read from the office's shared folder, where the **timetables** and the **lunch menus** lie. The same folder also holds the **pupils' reports**. **How do you let the AI reach the timetables and menus without letting it wander? Name your desk, your list, your lock, and where the model runs.**

<details><summary>One way to answer</summary>

**The desk:** one server between the AI and the folder. The model never opens a file. It asks, and the server decides. **The list:** our server offers every document that it finds in its data room when it starts. It can't tell a pupil's report from a lunch menu. So the timetables and menus move into a folder of their own, and the reports don't lie in it at all. **The lock:** every path is resolved first and checked afterwards, so neither `../reports/…` nor a link with a harmless name leads out of that folder. **The model:** parents write children's names into their questions. A model on the school's own machine keeps those inside the building. **What's still missing:** the desk doesn't know who is asking. Ours doesn't either, yet. **And a sixth file in our own data room?** Say a colleague saves a secret forecast in `dataroom/` while tidying up. Yes, the desk hands it out: the next time the server starts, the file is offered like the other five, and nothing warns anybody. The lock checks where a path ends, not what a file says. Keeping the wrong papers out of the folder is still a job for people.

</details>

## 💬 Explain it to a colleague

5. **Maren Achterberg, deal partner:** Why can't the AI simply read the folder? That would be so much easier.

<details><summary>One way to answer</summary>

Because then nobody decides what it may see. With the server in between, the model can only ask: the server offers a fixed list of documents, checks where every path really ends, and can say no. And it's the one place where another rule of your brief can be kept later: a name behind every request. (Labs 1 and 7)

</details>

6. **Tobias Reyes, the firm's counsel:** Your note tool carries a label that says it destroys nothing. Can I rely on that?

<details><summary>One way to answer</summary>

Not on the label alone. A label is a hint written by the author of the server, and nobody can enforce it from outside. What you can rely on is the check in the code: before it writes, the tool looks whether a note of that name exists, and refuses. Without that check, the label would be a false promise. (Lab 8)

</details>

7. **A new analyst on the deal team:** Why this small model on a laptop? The big ones on the internet answer better.

<details><summary>One way to answer</summary>

Because no paid AI service may see deal data: that's one of the rules in Maren's brief. This model runs on our own machine, with its port open only to us and its cloud features off. It's small, so we read its steps and check its figures, and everything we build works the same with a bigger model later. (Labs 4 and 9)

</details>

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`. Where you see a gap, such as `<question>`, fill it in yourself.

| Command | What it does |
|---|---|
| `docker compose -f infra/compose/compose.yaml --profile ai up -d` | First: starts Ollama, the program that serves the local model (use `down` to stop it; the models stay) |
| `scripts/check_server.sh` | The check-up: protocol 2026-07-28, tools, resources, a refusal |
| `uv run larkspur-agent "<question>" 2>/dev/null` | Asks the agent. `2>/dev/null` hides the server's own notes; `--server <name>` picks another server |
| `npx --yes @modelcontextprotocol/inspector@2.20.0 --config infra/mcp/mcp.json --server larkspur-dataroom` | The Inspector in the browser (`--cli` for the command line). `npx` fetches this exact version on first use and runs it |
| `git add -A` then `git commit -m "..."` then `git tag lab-NN` | Saves a checkpoint you can always return to: `add` collects your changes, `commit` saves a version, `tag` pins a name on it |
| `git reset --hard lab-NN` then `git clean -fd` | The panic button: back to the end of Lab NN. Deletes all newer work, so run line 2 only if line 1 worked |

## 🔑 Key words

| Word | Meaning |
|---|---|
| MCP (Model Context Protocol) | An open standard for how an AI app asks a server what it offers, and then uses it |
| MCP host / client / server | The AI app a person uses, which holds the model (here: your `larkspur-agent` with the local model) / the part inside the host that talks to exactly one server / the program that offers tools, resources and prompts |
| Tool / resource / prompt | An action the model asks for / something to read, with an address / a ready-made instruction |
| stdio, `server/discover` | Messages on a program's standard input and output, one line of JSON each / the 2026 "what do you offer?" request |
| Protocol era | The generation of MCP that a connection uses: modern (2026-07-28, no handshake) or legacy (older, opens with a handshake called `initialize`). The Inspector defaults to legacy |
| Path traversal | Using `..` or links to reach files outside the folder you were given |
| Agent, agent loop, step limit | A program that lets a model act / ask the model, run its tool call, repeat / the most rounds allowed for one question |
| `2>/dev/null` | At the end of a command: hides its error stream (standard error), where the server writes its notes, and every complaint too |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `Failed to connect to Ollama` | Ollama, the program that serves the model, isn't running, or is still starting | Start it (first line of "Commands you used"), wait a few seconds, and ask again (Lab 9) |
| `FileNotFoundError` with `infra/mcp/mcp.json` in it | The agent looks for the server list from the folder you're in, and that isn't the project folder | `cd ~/larkspur-dataroom`, as for every command of this course (Lab 10) |
| `Expecting value: line 1 column 1` | A `print()` wrote to the server's standard output | Log with `logging`, never `print()`, in a stdio server (Lab 5) |
| The server answers in `2025-11-25` | The legacy era was used, which is the Inspector's own default | Keep `"protocolEra": "modern"` in `mcp.json` (Lab 6) |
| The agent's figures don't match the documents | It asked a tool that can't know them, or no tool at all | Read the `step` lines; ask more exactly, with the company and what you want (Labs 9 and 10) |

## 💼 Interview questions

1. **"How does an AI model use a tool?"** "It only writes a tool call; my agent runs it on the MCP server and hands the result back as data, with a step limit." (Lab 9)
2. **"How would you let an AI read company files safely?"** "Through an MCP server that offers only listed documents, and resolves every path before checking it's inside the allowed folder." (Lab 7)
3. **"How do you know your MCP server is healthy?"** "With a check-up script. It looks for the protocol version in the answer, then judges the lists and a refusal by their exit codes. "It's alive" isn't enough for me: I want to know which version answered." (Lab 6)

## 🛎️ What you built, lab by lab

| Lab | What you added |
|---|---|
| 1 | The repo, the MCP map, Maren's brief |
| 2 | uv, Python 3.14, Node 26, the Python project and a doctor script |
| 3 | Settings, a place for secrets, a sealed network, five documents |
| 4 | The local model in Ollama, cloud features off |
| 5 | The first MCP server, spoken to by hand |
| 6 | The Inspector, the server list `mcp.json`, the check-up script, and `discover.py`, a small Python client |
| 7 | Every document as a resource, behind `safe_path` |
| 8 | Tools to read, write notes and describe documents, with warning labels |
| 9 | The agent loop with a step limit |
| 10 | Milestone: cold start, checked answer, report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `dataroom/, deal-log/` | deal documents; brief and Phase 1 report |
| `infra/` | compose.yaml for Ollama; mcp/mcp.json, the server list |
| `scripts/` | doctor.py (checks your tools), airgap_check.py (is the internet out of reach?), check_server.sh (the check-up), discover.py (prints what the server offers) |
| `src/larkspur/` | settings, llm, security/paths, servers/dataroom, client/agent |

Fell behind, or something got tangled? No stress: [snapshot lab-10 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-10).

## 👉 Next: Module 2, Advanced Server Logic & Schema Design

Ready-made questions called prompts, address templates, typed data, progress for long jobs, live updates, a search and tests. Lab 11 starts with prompts. See you there 👋
