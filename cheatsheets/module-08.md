# Module 8 Cheat Sheet: Hardware-Rooted Security & Performance

[![A bright market hall seen from the front. At the back stand a goods lift with crates, an old telephone switchboard, a desk with a chip and a stamp, and a locked room with a black window. A board with rising bars hangs on the wall. In front are three checkouts with people waiting, a pair of scales with boxes, and a bread counter with a stopwatch.](maps/module-08.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-08.html)

In Module 8, you went down to the hardware. 🏪 Two customer lists that nobody may read went into a locked room, and one slip of paper came out. Then you opened two more checkouts, kept the lines open and weighed the server. And because you measured first, you know what people are really waiting for.

[← Module 7](module-07.md) · [Interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-08.html) · [PDF](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/Module%208%20Cheat%20Sheet.pdf) · [All modules](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/index.html) · [Module 9 →](module-09.md)

## 🧱 How we built it

Haven't done these labs yet? This part gives away their surprises. You can come back to it after Lab 80.

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The desk with the chip and the stamp | Attestation | Finds out for the whole house whether a program is really the one that we checked. | Labs 71 and 72 |
| 2 | The locked room with the black window | Sealed desk | Compares two customer lists that no person may see, and passes out a slip with the answer. | Lab 73 |
| 3 | The goods lift with crates | Data path | Shows how long data takes from the disk to the memory, and how much room it needs on the way. | Labs 74 and 75 |
| 4 | The switchboard with open lines | Pool | Connects the front door with the servers behind it, without dialling anew for every single file. | Lab 76 |
| 5 | The three checkouts | Copies | Three data rooms behind one warden, HAProxy. He shares out the calls and looks which copy is awake. | Lab 77 |
| 6 | The scales with the boxes | Memory | Weighs the server while it works, and helps to find the line of code that holds on to memory. | Lab 78 |
| 7 | The bread counter with the stopwatch | First word | Measures how long people wait for the AI's first word, and which part of the way is to blame. | Lab 79 |
| 8 | The board with the bars | Stress test | Sends more and more agents, and shows at which step the wait gets too long. | Lab 80 |

### Lab 71: A window with black glass

**The problem:** **Project Larkspur** is a merger that two companies are exploring: Quillon Biotherapeutics and Halvenwick Devices. Your firm, Orrinmoor Advisory, keeps their papers in a **data room**, behind **MCP** servers (Model Context Protocol, the standard way for an AI app to ask a server for tools and data). Now the lawyers want one thing: how many customers do the two companies share? For that, both customer lists have to lie side by side. And nobody may see the other side's list: not Quillon, not Halvenwick, and not you. So a program will do the comparing, in a closed room. Before you push two lists through its slot, you'd like to know what is sitting in there.

**A program knocks and asks for the lists. "I'm the little reader," it says, "the one you checked." What should it show at the door?** The answer: A fingerprint of its files, compared with a list of known programs.

- **What we do:** Build attestation as a play with three roles. The program shows its evidence. The verifier compares it with a list that a person has agreed to, and signs a pass for five minutes. The guard of the documents only looks at the pass.
- **Sounds right, but:** "The pass is signed, it's fresh, and the fingerprint is on our list. So the right program is in the room." In this lab, the program takes its own fingerprint. Our list of known fingerprints is no secret, so a liar copies the right one from it, claims it, and gets a pass: `the liar has a pass: little-reader`. Everything about that pass is genuine, and it proves nothing. Asking somebody what they are only helps if they can't lie.
- **Why:** A fingerprint follows the program and not a name: change the program, and it has a different one. And with a verifier in between, the guard of the documents has to trust one office and needs to know nothing about fingerprints.
- **How:** (1) The fingerprint of a folder has the file names in it. Otherwise two files could swap places, and nobody would see it. (2) The verifier signs with a private key, and the guard checks with the public one. So the guard can read every pass and can't make a single one. (3) Five minutes, because a program can be changed in the next minute. And the pass says how the measuring was done: `"com.orrinmoor/root": "software"`. So everybody can see that no hardware vouched for it.
- **How you know it works:** The practice run prints four numbered steps, with the whole pass in between. The last step says `4. guard: genuine, fresh, and yours. Come in, little-reader. (measured by: software)`. Add one line to the program, and you get `NO: this isn't the little-reader that we know: its fingerprint is different`.

```text
uv run python scripts/attest.py practice little-reader examples/little_reader.py
```

### Lab 72: The liar and the list

**The problem:** The practice version has a hole, and you found it yourself. The program takes its own fingerprint and hands it in. A liar copies the right fingerprint from our list, which is no secret, and walks away with a genuine pass. Whoever measures themselves can lie.

**Somebody else has to say what was loaded. Who can do that, so that a verifier far away believes it?** The answer: A small chip with a key that never leaves it, which signs what it has seen.

- **What we do:** Give the data room a chip. A script measures the file from outside, and the chip mixes the result into its **register**. That's a small store that works like a pot of paint: you can stir in a colour, and in a normal register you can never take one out. (Ours, for practice, is emptied each time.) Then the chip signs register and question together.
- **Sounds right, but:** "The signature comes from our own chip, and it's genuine. That's proof enough." A genuine answer can be recorded. Somebody plays it back for a new question, and the signature on it is still perfect. So the verifier makes up a random question for every proof, called a **nonce**, and the chip signs it together with what it has seen. The recording has the old question under its seal: `NO: our chip hasn't signed this`. Without that question, one honest answer would be good for ever.
- **Why:** A signature from a key that can't be copied is the one thing a liar can't bring along. And the verifier knows which colour to expect: it stirs the same paint itself, with the fingerprint from its own list, and compares.
- **How:** (1) `scripts/attest.sh enrol` carries the chip's public key to the verifier, once and by hand. Everything rests on that step. A liar with a chip of his own gets a no, because nobody enrolled it. (2) The verifier lives in a container of its own (a sealed box for one program), without a network, and only for a few seconds, because it's the only container that gets the key that makes passes. (3) The honest part: our chip is made of software, and it signs whatever the script hands to it. Whoever controls your computer can hand it the right fingerprint and run another program. Real hardware measures a program itself, while it loads. The lab says: this shows the chain, not the protection.
- **How you know it works:** `a pass for little-reader, good for five minutes`. A changed program hears `NO: the chip has seen another program, not the little-reader that we know`.

```text
scripts/attest.sh prove little-reader examples/little_reader.py
```

### Lab 73: Two lists, side by side

**The problem:** The competition lawyers ask how many customers Quillon and Halvenwick have in common, and how much of their sales hangs on those customers. Somebody has to hold both lists next to each other. Before the merger is approved, neither company may allow that. A rival's customers and prices, once seen, can't be unseen. So no person gets this job, not even Maren Achterberg, the partner who leads the deal. A small program does it, in the closed room, and people stand outside and ask.

**What do you let them ask it?** The answer: One fixed question. Nobody can add a word of their own.

- **What we do:** Build a counting machine: an MCP server called `larkspur-sealed-desk`, with one tool, `shared_customers`, and no arguments. It runs in a closed room, and the folder with the lists opens only for a program with a fresh pass of its own.
- **Sounds right, but:** "Only totals come out, and never a name. So nothing on that slip can give a customer away." A small total can. "One customer in common, and it makes up 60 percent of Halvenwick's sales" would tell everybody at Halvenwick who that is. So with fewer than three in common, the machine still gives the length of each list, and leaves the other three fields empty: how many they share, and both shares of sales.
- **Why:** A program with one job can't be curious. It can't remember a name over lunch, and nobody can ask it a clever question. And its pass shows that it's still the program that a person read and agreed to.
- **How:** (1) The folder gets a new label, `"sealed": true`. It doesn't ask **who** you are, but **what** you are. Maren has every role, and she stays outside. The policy judge (OPA, the program that has decided about every call since Module 5) checks the pass, and whether the name in it is the caller's. A pass can be copied, after all. In the lab, two programs show the same one: `larkspur-sealed-desk True`, `larkspur-agent False`. (2) The room is made with Gramine, a tool that starts a program so that it sees only what's on a list, the **manifest**. The list holds the settings and a fingerprint of every file of the program. So the chip measures this one list, and with it the whole program. Another line of code makes another list, and gets no pass. (3) The honest part: this room has walls, but no ceiling. Gramine runs without the special processor here, so the administrator of your computer could still read the memory. With Intel SGX, the processor would encrypt the memory and do the measuring.
- **How you know it works:** Without a pass, even the machine gets nothing. With one, a slip comes out: 12 customers at Quillon, 13 at Halvenwick, `"in_common":5`. Those five make up 27.0 percent of Quillon's sales and 34.6 percent of Halvenwick's. You know what the lawyers need, and you don't know one customer.

```text
scripts/attest.sh prove larkspur-sealed-desk var/attestation/sealed-desk.manifest
```

### Lab 74: Is the disk to blame?

**The problem:** Maren looks ahead: "The research library is growing. If we load a few million vectors one day, will our expensive graphics card sit there and wait for the disk?" (A vector is a long row of numbers that stands for a piece of text.) There's a product for exactly that worry. GPU Direct Storage is a goods lift: it carries data from the disk straight to the graphics card, past the main memory.

**Somebody suggests ordering the lift. What do you do first?** The answer: Measure the stairs: read one file in several ways, with one stopwatch.

- **What we do:** Build one stopwatch for the whole module. Then let five ways of reading the same file of 256 MB race each other: one vector at a time, everything in one go, into a box that's already there, mapped (the system pretends that the file is memory, and fetches what you touch), and with 4 threads.
- **Sounds right, but:** "I measured twice, to be sure. The second run was even faster, so the disk is fine." The second run didn't come from the disk. The operating system keeps what it has just read on a desk of its own in the memory, the page cache, and hands it out again. You measured the memory. So the lab times every way twice: **cold**, with the file cleared off that desk before each run, and **warm**. Always say which one you measured.
- **Why:** A race on your own computer shows what the disk really costs here, before anybody pays for a lift. And numbers can only be compared when the same clock took them, so one stopwatch serves every lab of this module that measures time.
- **How:** (1) The stopwatch gives the **median** and the **P95** of several runs, and never the average. The median is the run in the middle. P95 means: 95 of 100 runs were at least this fast. Why no average? Nine people walk for 10 minutes, the tenth sleeps on a bench for five hours: 39 minutes on average, and nobody ever needed 39. (2) "One vector at a time" asks the system 83,333 times, for about 3 KB each time. Thousands of tiny trips cost more than the disk does. (3) Fresh memory costs time too. Reading into a box that's already there was the quickest way, cold and warm.
- **How you know it works:** Megabytes a second on the lab's computer, cold and then warm: one vector at a time 624 and 1,807. Into the same box 1,423 and 6,480. And the answer to Maren is an honest one: we have no graphics card that waits, so there's nothing to speed up.

```text
uv run python scripts/read_paths.py
```

### Lab 75: Numbers, written out as text

**The problem:** The data room writes everything as **JSON**, which is plain text. The number 4711 travels as four characters, and a table repeats its column names in every row. **MessagePack** packs the same content into compact bytes. Our data lives in three places: the MCP messages between app and server, the logbooks, and the **cache**, the shelf of jars from Module 4 where finished answers wait for the next caller. A colleague is sure: "It's smaller and faster. Let's switch."

**Where does the compact packing go?** The answer: Only into the jars on our own cache shelf, which no stranger ever opens.

- **What we do:** Run a fair race first: the same content, the same stopwatch, and a check that nothing gets lost on the way. Then switch only the cache jars to MessagePack.
- **Sounds right, but:** "Binary is always much smaller. We'll save half of everything." The content decides. One vector shrinks from 15,179 bytes to 6,915, which is less than half. A table of 1,000 rows goes from 62,765 to 48,929, about a fifth, because the column names are still in every row. A contract of plain text goes from 1,032 to 1,003: text stays text. So it pays for jars full of numbers, and hardly at all for documents.
- **Why:** In a private place, nobody else has to understand the packing. Everything that other programs or people read stays as text, and stays MCP.
- **How:** (1) A fair race needs the rival that you really use. Python's own JSON is slow, and our shelf has used a fast one since Lab 39. Against that one, MessagePack packs the table a little quicker (513 against 677 microseconds) and unpacks it more slowly (1519 against 703). So for a table, the gain is size, not speed. For the vector, it's both. (2) The packing gets a name, `FORMAT = "msgpack-1"`, and the name becomes part of every jar's label. Why? So that the new opener never finds an old JSON jar. The old ones simply run out. (3) A jar that can't be opened counts as "not on the shelf": the data room asks the source, and puts a good jar back. And never use Python's own packing, `pickle`, in a shared place. Opening a pickle can run code.
- **How you know it works:** The race prints bytes and times for a table, a contract and a vector. Afterwards the cache demo says what it said in Lab 39: 19 answers from the shelf, 1 from the database. Only the jars look different now.

```text
uv run python scripts/formats.py
```

### Lab 76: Dial, hello, papers, question, goodbye

**The problem:** Watch what the gateway does for one file. (The gateway is the front door from Module 4: a server that asks the others for you.) It reads its certificates from the disk. It calls the sign-in office on a new line and swaps the caller's **token**, the signed slip that says who's asking. It opens a new line to the file server, and both sides show and check their certificates. Then it asks, and hangs up. Fifteen walks through the front door have a median of 164 ms and a P95 of 449 ms.

**The lines should stay open between two questions. What may the callers share?** The answer: The lines, and nothing that carries a name.

- **What we do:** Keep up to ten lines per server open, for everybody. For each question, make a fresh client with the caller's own token, on top of the shared lines.
- **Sounds right, but:** "Why a new client for every caller? One is enough. I write the token on it before each question." Two people ask at the same moment. Maren writes her name on the slip and waits an instant for a free line. In that instant, the other caller, Tomas, writes his name over hers. The lab's test catches it: `'Bearer finance:read, token of tomas'` where Maren's should be. The token is real, the signature is fine, and the logbook gets a clean entry for the wrong person. Tried alone, it works every time.
- **Why:** The expensive part is the hello: dialling, then showing and checking certificates. A line has no name on it, so everybody can use it. A token is a name, and a name is never shared.
- **How:** (1) We close an idle line after 30 seconds, and the server waits 60. Why the difference? So that it's always us who hang up, and we never talk into a line that's already dead. (2) A place on the lines is a ticket from a bowl of ten. Whoever waits longer than 2 seconds hears `blobs is busy; try again in a few seconds`. That's not the `429` of Module 3. `429` means that you ask too often. "Busy" means that everybody together is too much for the server behind. (3) The certificates are new every day. As soon as there's a new one, new lines open. The old lines stay until the next new certificate comes, because somebody may still be talking on them.
- **How you know it works:** One run after the change says: median 111 ms, P95 1092 ms. The middle is lower, and the slow end is worse. Is that better now? It's the first case of "Your turn". And one test plays two people who ask at the same moment: each hears their own name, over the same lines. (`2>/dev/null` at the end of the command only hides the log lines.)

```text
uv run python scripts/pool_demo.py 2>/dev/null
```

### Lab 77: One checkout for the whole town

**The problem:** In Module 6, the cluster shared out the calls for you. Now the cluster sleeps, and on your own computer, one data room stands behind the guard. If its container falls over, everybody stands at a locked door. So you start three copies, and in front of them a **load balancer** that shares out the calls. This time, every decision is yours: who goes where, and when a sick copy is taken out. Ours is HAProxy, and the labs call it the warden. Many guides on the internet warn you: "MCP needs sticky sessions." That means: a caller must always get the same copy.

**Which calls need a fixed copy in our house?** The answer: Only the long jobs, such as building the index.

- **What we do:** Start three copies of the data room behind the warden. The next call goes to the copy with the fewest open ones. Only the job tools always go to copy 1.
- **Sounds right, but:** "Then tie every caller to one copy anyway, just to be safe. It can't do any harm." It can. The warden couldn't send anybody to a free copy any more. In Lab 80, a whole crowd signs in with one and the same token, so for the house it's one caller. Tied to one copy, all hundred agents would stand at one checkout, and the other two would be empty. And when a copy stops, its callers have to move to another one after all.
- **Why:** Only a job leaves something behind in one copy's memory, so only a job needs to find that copy again. For every other call, the warden is free to pick the copy with the least to do.
- **How:** (1) Whatever the next copy needs mustn't live in one copy alone. So the coins for each caller have been in Valkey since Module 3, and the counter of calls per minute since Module 6. (Valkey is a small shared store outside the data room.) Three copies count together, and nobody gets three times the allowance. (2) Every 3 seconds, the warden asks each copy: are you all right? The answer is two letters, `ok`, because a longer one would be a list for a burglar. Three wrong answers, and a copy is out. Two right ones, and it's back, slowly at first. Why not out after one? In a busy hour, all copies answer late. A hasty warden would throw them all out. (3) The warden only tries a call again when a copy didn't pick up at all. After a broken answer, it doesn't: the same letter could go to Halvenwick twice.
- **How you know it works:** Three times `UP`, and half a minute of work is spread over all three. Then `docker stop c5-dataroom-2` while everybody is working: `copy-2 MAINT (resolution)`, which means that the warden can't find this copy any more and sends nobody there. And the load script reports `81 answered, 0 refused, 0 failed`. A third of your data room is gone, and nobody has noticed.

```text
scripts/copies.sh who
```

### Lab 78: Fine on Monday, gone on Sunday

**The problem:** A server is restarted on Monday. By Thursday it's a little slow, and on Sunday night it's gone. Nobody changed anything. Somewhere, a list is added to with every call and never emptied. That's a **memory leak**. You weigh a healthy server and a leaky one. After 3,000 calls, the leaky one is 7.3 MB heavier.

**A colleague shrugs: "Seven megabytes? We have gigabytes." What do you look at?** The answer: The steps: after equal work, is it equally heavier each time?

- **What we do:** Put the server on the scales: the same question thousands of times, and a weighing after every thousand. If the weight climbs, take two snapshots of the memory and look at the difference.
- **Sounds right, but:** "Then give the list a limit: a million entries at most. A list with a limit isn't a leak." The lab does exactly that, and the curve climbs just as before. Each entry holds a whole answer of about 2.4 KB. A million of them are 2.4 gigabytes, for a server that needs 108 MB for all of its work. "It has a limit" isn't an answer. "It has a limit, and I've calculated what it costs" is one. For statistics, a counter does the job, and it always stays the same size.
- **Why:** One weighing can't tell growing from big. Three in a row can. And when it grows, one snapshot would show everything that's there. Only the difference between two shows what was added, down to the file and the line.
- **How:** (1) The first 200 calls don't count. Why? Every program grows while it warms up, and that would look like a leak. (2) Every list that grows needs a rule for how it shrinks. The lab finds a real case in our own house: the counter from Lab 41 kept a list for every caller, also for those who never came back. Now it tidies up as soon as there are more than 1,000 callers. (3) A tool called memray draws the same finding as a flame graph. There, wide means that a line holds a lot of memory. It says nothing about time.
- **How you know it works:** `2102 KB in 1800 pieces  leaky_statistics.py:10`. That's 900 calls and 1,800 pieces: two per call, in line 10 of one file. Numbers that fit the number of calls so neatly are nearly always a leak.

```text
uv run python scripts/memory_watch.py --leaky --where --calls 900 2>/dev/null
```

### Lab 79: Who's to blame for the wait?

**The problem:** Maren tries the data room with the AI. "Nice. But why do I wait so long before anything happens?" That wait has a name: time to first token, **TTFT**, the time until the model's first word. Everybody in the team has a suspect: the network, the model, or our many guards. Every call passes a firewall, the warden, a token check, a counter, the policy judge and the logbook.

**Where do you look first?** The answer: Nowhere yet. Split the wait into its parts, and measure each.

- **What we do:** Stop the clock at the model's first piece of text, and let the model's own numbers say where the time went. Then change one thing at a time: the model asleep or awake, documents new or already read, the question at the end or at the front.
- **Sounds right, but:** "It's the security. Firewall, warden, token check, counter, judge, logbook: that has to cost seconds." Measured over 100 calls: inside one program, a call takes 15.4 ms in the middle. Over the network and through every guard, it takes 59.3 ms. The model's first word after three new documents takes 35 seconds. An answer needs about five calls, which is less than a third of a second. You could throw out every single guard, and Maren wouldn't notice.
- **Why:** A wait that you can't split, you can only guess at. Split up, it names its own cause, and here that's the reading: a model reads everything it's given before it says a word.
- **How:** (1) A model reads from left to right, and it remembers what it has already read, from the beginning on. One different word, and everything after it is read again. So what stays the same goes to the front, and what's new goes to the end. (2) That's why the agent has sent the rules first, then the list of documents, then the question, ever since Lab 9. A friendly "Today is Thursday, 10:42" in the first line would ruin it. (3) Ask for two numbers, and never for the average. Ninety people wait 0.4 seconds, and ten wait 12. The average is 1.6 seconds, and nobody waited 1.6. The median says 0.4, and the P95 says 12.0.
- **How you know it works:** Seconds until the first word: three documents that the model has never seen, 35.0. The same documents and another question, 1.2. The question first and the documents after it, 32.6. Same model, same computer, same documents.

```text
uv run python scripts/ttft.py
```

### Lab 80: Will it hold ten thousand?

**The problem:** Maren's last question in this module: "Can it carry ten thousand agents?" Ten thousand real ones don't fit on a laptop. But you have a crowd tool, Locust, that plays agents: each one asks, thinks for a moment, and asks again. And you have three copies, a warden and a stopwatch.

**What do you answer her first?** The answer: "Doing what?"

- **What we do:** Write down the line first: P95 below 1,000 ms, and nothing wrong. Then load the house in steps, like a bridge: 1, 10, 25, 50 and 100 agents. Find the last step that keeps to the line, and calculate from there, with 30 percent in reserve.
- **Sounds right, but:** "Three copies carry three times as much as one. For a bigger crowd, we simply start more copies." Only if the copies never wait for each other. All of them share one logbook, and it has one pen. The lab measures the pen: one line takes 2.9 ms, so about 340 lines a second, two lines per call, about 170 calls a second. Today the pen isn't the narrow place, because each copy is busy with its processor. But ten thousand agents that ask once a minute need 167, and that's almost all that one pen can write, however many copies you start. So the memo asks for a logbook for each copy before there are more than three.
- **Why:** Once you know what the agents do, the question becomes a number of calls per second, and that's something you can measure on a small scale. What three copies carry is measured. One copy's share, and everything above it, is arithmetic that others can check.
- **How:** (1) The line comes before the numbers. Why? Whoever draws it afterwards always draws it right behind their own result. (2) Look for the bend: more people come, and the number of answers stays the same. From 25 agents on, the house answers 6.4, then 7.7, then 7.8 calls a second, and the wait grows and grows. Nobody got a wrong answer. They only waited. And why only 4.5 calls a second with 10 agents, when one call takes 59 ms in Lab 79? Because ten agents who think for two seconds don't ask more often. The bend lies somewhere between 10 and 25, so 4.5 is a careful number. (3) Why a reserve? If every copy is always full, then on the day when one falls over, the others get its work on top, and go down too.
- **How you know it works:** With 10 agents: 4.5 calls a second and a P95 of 557 ms, inside the line. With 25 agents: a P95 of 5745 ms. So three copies carry 4.5 calls a second, and a third of that is 1.5. Ten thousand agents that ask once a minute make 10,000 / 60 calls a second. Divide that by 1.5 × 0.7, which keeps 30 percent in reserve: 158.7, so 159 copies. The answer to Maren: not with the house as it is, and here's what it would take. The memo adds that this is calculated, not measured.

```text
scripts/stress.sh open 2>/dev/null
```

## 🔌 Take it away

| What somebody does | What happens |
|---|---|
| **Six minutes later.** The sealed desk has worked all morning. Then somebody closes the terminal in which `scripts/attest.sh keep` was running. Six minutes later, the lawyers ask for their numbers once more. | **It stops, and says why.** A pass is good for five minutes, and the desk reads it from its file at every request. `keep` used to put a new one there every four minutes. Now the judge finds an old pass, and the folder stays shut. Start `keep` again, and the desk works. **What you see:** `Error executing tool shared_customers: this is sealed: it only opens for a program with a fresh pass of its own` (Lab 73) |
| **A jar that can't be true.** Somebody puts a jar of five bytes on the cache shelf. Its label is right. Inside, it claims to hold more than four billion things. Then twenty questions arrive. | **It carries on, unnoticed.** The opener knows that five bytes can't hold four billion things, so it doesn't even try. The data room asks the database, and puts a good jar back. Only the log has one line more. One limit remains: a well-made fake with a wrong number inside would still be believed. That's why the shelf listens only on your own computer. **What you see:** `a strange jar on the shelf, asking the source: 4294967295 exceeds max_array_len(5)` (Lab 75) |
| **Copy 1 falls over.** A long job is building the index. Then the container of copy 1 falls over. You start the container again, and ask for your job with the ticket that you got. | **It carries on with a loss.** The other two copies took the calls. But a job lives only in the memory of the copy that started it, and that's copy 1, always. With that copy, the job is gone. The logbook knows that it existed, and not how far it was. So you start it again. **What you see:** `no job with that ticket; it may have expired. Start a new one` (Lab 77) |
| **Two of three copies stop.** A crowd of 25 agents is at work. In the middle of it, two of the three copies are stopped. Half a minute later, the warden has noticed. What is it like now? | **It carries on, slower.** Nothing fails any more, but one copy does the work of three: half as many answers a second, and everybody waits about 2.5 seconds, not 0.1. In the first 20 seconds, almost a third of the calls got a `503`, "nobody could take this call". Why, when nothing failed in Lab 77? There, two calls a second came in, and the next copy was open. Here a crowd asks, and the next copy may be closed, too, until three failed checks have told the warden. A reserve of 30 percent helps a big team catch one copy that falls. It can't replace two out of three. **What you see:** `25      4.5  2542 ms  4484 ms       0%` (Lab 80) |
| **The judge sleeps while you weigh.** You want to weigh the server: thousands of calls, and a look at the scales after every thousand. The container of the policy judge, `c5-opa`, isn't running. | **It stops, and says why.** Without the judge, every call ends at the gate with a no. That's the rule from Module 5: no judge, no answer. A refusal is quick and light. The scales would show a perfectly healthy server, and you'd have weighed nothing but refusals. So the script looks at the first answer, and stops before it measures the wrong thing. **What you see:** `The data room says no. Is the judge awake? (c5-opa has to run)` (Lab 78) |
| **Maren's short question.** Nobody has asked the AI anything for a while, and the model has left the memory. Then Maren types a short question. | **It carries on, slower.** The answer comes, and it's right. But the first word takes 32.3 seconds, and 28.1 of them are loading: the model has to come from the disk into the memory first. Awake, the same short question takes 1.8 seconds. No guard and no network is to blame for this wait. **What you see:** `a short question, the model is asleep        32.3     28.1      6.4       1.0` (Lab 79) |

## 🧩 Your turn: three screens and a bus

1. **The slow calls got slower.** You show a colleague the two runs from Lab 76. Before the open lines: a median of 164 ms and a P95 of 449 ms. After: a median of 111 ms and a P95 of 1092 ms. "The slow calls take more than twice as long now," they say. "Take it out again." **What do you do first?**

<details><summary>One way to answer</summary>

Measure again: several runs before and after, taking turns. You find: The middle results of nine runs each, sorted, in ms. Before: 50 89 90 131 164 324 367 385 1460. After: 88 91 95 101 111 139 151 277 1306. *What do you tell Maren about the open lines, and what do you leave out?* "Usually quicker, by about a third on our computer." Nothing about the slowest calls. One run is an anecdote, and the P95 of fifteen calls is just the slowest one. Before you believe a change, or throw it out, let old and new take turns a few times and look at the middle. (Lab 76)

</details>

2. **A column that says 100%.** A colleague runs the crowd test on a normal day and sends you the table. With 1 agent and with 10 agents, 0% of the calls are "not ok". With 25, 50 and 100 agents, it's 100%. "The house breaks at 25 agents," they write. "We need more copies." **What do you look at before you answer?**

<details><summary>One way to answer</summary>

How long the refused calls took. You find: The last column says `429, turned away`. And all the agents of the test sign in with one and the same token. *Who refused those calls, and how do you find out what the house itself can carry?* Two limits for one caller, the bucket and the counter. Run it with `scripts/stress.sh open`. A refusal is an answer too, and a quick one. Before you call something a failure, read who said no, and why. (Lab 80, with Labs 26 and 41)

</details>

3. **No pass for an honest program.** Monday morning. The little reader hasn't changed since Friday, and it asks for a pass as always. The verifier says `NO: our chip hasn't signed this`. A colleague knows this one: "Somebody tidied up Docker and removed a volume. The chip is a new one now. Run `scripts/attest.sh enrol`, and it works again." **They're probably right. What do you do before you type it?**

<details><summary>One way to answer</summary>

Find out why the chip is a different one. You find: You ask around. A colleague did remove the volume `c5-toolbox-state` on Friday evening, to free some space. Nobody else has touched the computer. *Now you enrol the new chip. What are you doing with that one command, and why is it done by hand?* I tell the verifier: trust this chip from now on. Every chain of trust ends at a step that somebody does by hand. When that step has to be done again, ask why before you do it. (Lab 72)

</details>

4. **A new one: the bus that's never late.** This one isn't from any lab. A town pays its bus company a bonus for being on time. At the end of the month, the company sends its report: "On average, our buses were one minute late. 97 percent were on time." The drivers write down the times themselves, at the last stop. The parents at the school stop have been angry for weeks. The mayor holds the report in one hand and a letter from the parents in the other, and asks you: "Do we pay?" **You may ask the company four questions before the mayor decides. Which ones? And how would you have next month's times taken?**

<details><summary>One way to answer</summary>

**Who holds the watch?** The company is paid for a good number, and it takes that number itself. Nobody has to be lying. But so far the town believes the report, and nobody outside the company has measured anything. It's like the program in Lab 71 that hands in its own fingerprint. **What does the average hide?** One bus leaves four minutes early, the next comes six minutes late, and together they're "one minute late". Ask for the median and the P95, and ask for them at the school stop, at half past seven. **What counts as on time, and when was that decided?** If ten minutes late is still "on time", 97 percent is easy. The line has to be on paper before the month begins. **What isn't in the report?** A bus that never came has no time next to it. So count the missing buses first. **Next month:** a small sealed device in every bus that belongs to the town and notes the time at every stop. Somebody from the town fits it by hand, and writes down which device is in which bus. And now and then, a person stands at the school stop with a watch and compares.

</details>

## 💬 Explain it to a colleague

5. **Maren Achterberg, deal partner:** So the two lists are safe now, even from the person who runs our computers?

<details><summary>One way to answer</summary>

Not on this laptop, and I'd rather say so. Our chip is made of software and signs what a script hands to it. And the closed room runs without the special processor, so whoever controls the computer could still read its memory. What we've built and tried is the chain: measure, sign, check, hand out a pass, and a judge that asks for it. On a machine with the right processor, the same chain runs with a chip that measures by itself and with memory that's encrypted. (Labs 72 and 73)

</details>

6. **Tobias Reyes, the firm's counsel for the clean team:** Only numbers come out of that room. Can a number give a customer away?

<details><summary>One way to answer</summary>

A small one can. "One customer in common, 60 percent of Halvenwick's sales" tells everybody at Halvenwick who that is. So with fewer than three customers in common, the machine gives only the length of each list, and nothing about the customers in common, not even how many there are. And its one tool takes no arguments, so nobody can narrow things down with a row of clever questions. (Lab 73)

</details>

7. **A new colleague on your team:** You always give me two numbers, a median and a P95. Wouldn't one average be simpler?

<details><summary>One way to answer</summary>

Simpler, and it describes nobody. Say ninety people wait 0.4 seconds and ten wait 12. The average is 1.6 seconds, and not one of them waited 1.6. The median, 0.4, is the normal case. The P95, 12.0, is the bad day, and that's the one people remember. With both, you can see whether you have one problem or two. (Labs 74 and 79)

</details>

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`.

| Command | What it does |
|---|---|
| `scripts/copies.sh open` | Starts three copies behind the warden, with fresh certificates |
| `scripts/copies.sh who` | Which copy is awake, and how many calls has it had? |
| `scripts/copies.sh close` | Back to one data room |
| `scripts/attest.sh start` | Switches on the toolbox with its chip |
| `scripts/attest.sh manifest` | Fetches the list of everything in the sealed room |
| `scripts/attest.sh prove larkspur-sealed-desk var/attestation/sealed-desk.manifest` | Measures, signs and fetches a pass for five minutes |
| `scripts/attest.sh keep` | Fetches a new pass every four minutes |
| `uv run python scripts/pool_demo.py 2>/dev/null` | What does a new line cost, and what does an open one cost? (`2>/dev/null` hides the log lines) |
| `uv run python scripts/memory_watch.py 2>/dev/null` | Weighs the server while it works |
| `uv run python scripts/ttft.py` | How long until the AI's first word? |
| `scripts/stress.sh limits` | The crowd on a normal day. Only ever at your own computer |
| `scripts/stress.sh open` | The same without the limit for one caller, to find the bend |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Confidential computing | Memory that stays shut, even for the owner of the computer |
| Attestation, verifier | A program shows what it is / the office that checks it and hands out a pass |
| Measurement, nonce | A program's fingerprint / a question that works only once |
| TPM, register, quote | A chip that only mixes and signs / its store for a fingerprint / its signed statement |
| Enclave, manifest | A closed room in the processor / the list of what exists inside |
| Cold, warm | Read from the disk / read from memory. Always say which one you measured |
| Pool, handshake | Lines that stay open / the hello that you save that way |
| Load balancer, health check | Shares out the calls / asks every few seconds: are you all right? |
| Leak, snapshot | Memory that nobody gives back / a picture of who's holding it |
| TTFT, P95 | Time to the first word / 95 of 100 were at least this fast |
| Bottleneck, sizing | What everybody else is waiting for / calculating how much you'll need |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `502 Bad Gateway` from port 8101 | The WAF, the guard at the front, is looking for its data room at an old address | `scripts/copies.sh open` (Lab 77) |
| `this is sealed: it only opens for a program with a fresh pass …` | The pass is more than five minutes old | `scripts/attest.sh keep` in a second terminal (Lab 73) |
| `NO: our chip hasn't signed this`, for an honest program | The toolbox has a new chip | Find out why, then `scripts/attest.sh enrol` (Lab 72) |
| `NO: the chip has seen another program`, and you've only rebuilt the image | A new image has a new fingerprint | Read the manifest and agree to it with `attest.py learn` (Lab 73) |
| `blobs is busy; try again in a few seconds` | All lines are taken | Wait a moment. If it stays that way, look at the server behind it (Lab 76) |
| `The data room says no. Is the judge awake?` | OPA isn't running, and no answer means no | Start the profile `policy` (Lab 78) |

## 💼 Interview questions

1. **"Your AI runs in a confidential environment. What do you ask next?"** "Who measures, who's the verifier, and what happens when the attestation fails? If the system only writes that into a log and carries on, the room has a lock but the door is open." (Lab 71)
2. **"You speed up a service with a connection pool. What could go wrong?"** "Something shared could carry somebody's name. So I share the lines and keep the token with each request, and the first test I write has two users at the same time." (Lab 76)
3. **"How do you update a server without anybody noticing?"** "Copy by copy. I let one finish its work, renew it, wait for its health check, and then take the next. Before I start, I make sure that the others have room for its calls." (Lab 77)
4. **"Will it hold ten thousand agents?"** "I load it in steps until the wait gets too long, find out who everybody's waiting for, and calculate the rest with a reserve. And I say clearly what I've measured and what I've only calculated." (Lab 80)

## 🏪 What you built, lab by lab

| Lab | What you added |
|---|---|
| 71 | A closed room, and a pass for a program |
| 72 | A chip that signs what it has seen |
| 73 | The sealed desk: two lists, five numbers |
| 74 | The way from the disk to the memory |
| 75 | Packing data smaller, where it pays |
| 76 | Open lines for everybody, names for nobody |
| 77 | Three copies and a warden |
| 78 | On the scales: finding a memory leak |
| 79 | How long until the first word? |
| 80 | Milestone: the stress test, Phase 8 memo |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `src/larkspur/perf/` | The stopwatch, the first word, and the plan for a crowd |
| `src/larkspur/security/` | attestation.py and verifier.py are new |
| `infra/attestation/` | The programs that we've agreed to, and our chip's public key |
| `infra/haproxy/` | The warden and its rules |
| `load/` | The crowd, and the settings for the open test |
| `scripts/` | attest.sh, copies.sh and stress.sh |
| `deal-log/` | 08-performance.md, the Phase 8 memo |

Fell behind, or something got tangled? No stress: [snapshot lab-80 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-80).

## 👉 Next: Module 9, Specialized Industry Implementations

Your data room is closed, quick and honest about its limits. In Module 9, other trades move in, among them a trader, a doctor, a lawyer and a plant engineer. Lab 81 starts with share prices, and with a key that nobody may see 👋
