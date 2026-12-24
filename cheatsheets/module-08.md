# Module 8 Cheat Sheet: Hardware-Rooted Security & Performance

[![A bright market hall seen from the front. At the back stand a goods lift with crates, an old telephone switchboard, a desk with a chip and a stamp, and a locked room with a black window. A board with rising bars hangs on the wall. In front are three checkouts with people waiting, a pair of scales with boxes, and a bread counter with a stopwatch.](maps/module-08.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-08.html)

In Module 8, you went down to the hardware. 🏪 Two companies pushed their customer lists into a locked room, and only five numbers came out. Then you opened two more checkouts, kept the lines open and weighed the server. And because you measured first, you know what people are really waiting for. [Open the interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-08.html).

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The desk with the chip and the stamp | Attestation | Asks a program: what are you? A chip signs its fingerprint, and the verifier hands out a pass for five minutes. | Labs 71 and 72 |
| 2 | The locked room with the black window | Sealed desk | Compares both customer lists and passes out five numbers. The lists open only for a program with a fresh pass, never for a person. | Lab 73 |
| 3 | The goods lift with crates | Data path | Shows how long data takes from the disk to the memory, and how small it can be packed. Thousands of tiny trips cost more than the disk. | Labs 74 and 75 |
| 4 | The switchboard with open lines | Pool | Keeps a few lines open for everybody. The lines are shared, the names never are. | Lab 76 |
| 5 | The three checkouts | Copies | Three data rooms behind one warden, HAProxy. If one closes, the next call goes to another. | Lab 77 |
| 6 | The scales with the boxes | Memory | Weighs the server while it works. If it keeps getting heavier, two snapshots show which line is holding on to the boxes. | Lab 78 |
| 7 | The bread counter with the stopwatch | First word | Measures how long people wait for the AI's first word, and which part of the way is to blame. | Lab 79 |
| 8 | The board with the bars | Stress test | Sends more and more agents until the wait gets too long. From the last good step, you calculate the rest. | Lab 80 |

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
| `uv run python scripts/pool_demo.py 2>/dev/null` | What does a new line cost, and what does an open one cost? |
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
| TPM, quote | A chip that mixes and signs, and never obeys / its signed statement |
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
| `502 Bad Gateway` from port 8101 | The copies are asleep, or their certificates have run out | `scripts/copies.sh open` (Lab 77) |
| `this is sealed: it only opens for a program with a fresh pass …` | The pass has run out, or a person is asking | `scripts/attest.sh keep` in a second terminal (Lab 73) |
| `NO: our chip hasn't signed this`, for an honest program | The toolbox has a new chip | Find out why, then `scripts/attest.sh enrol` (Lab 72) |
| `NO: the chip has seen another program`, and you've only rebuilt the image | A new image has a new fingerprint | Read the manifest and agree to it with `attest.py learn` (Lab 73) |
| `blobs is busy; try again in a few seconds` | All lines are taken | Wait a moment. If it stays that way, look at the server behind it (Lab 76) |
| `The data room says no. Is the judge awake?` | OPA isn't running, and no answer means no | Start the profile `policy` (Lab 78) |

## 💼 Interview questions

1. **"Your AI runs in a confidential environment. What do you ask next?"** "Who measures, who's the verifier, and what happens when the attestation fails? If the system only writes that into a log and carries on, the room has a lock but the door is open." (Lab 71)
2. **"You speed up a service with a connection pool. What could go wrong?"** "Something shared could carry somebody's name. So I share the lines and keep the token with each request, and the first test I write has two users at the same time." (Lab 76)
3. **"How do you update a server without anybody noticing?"** "Copy by copy. I let one finish its work, renew it, wait for its health check, and then take the next. MCP calls don't need a fixed place, except for jobs that live in memory." (Lab 77)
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

Your data room is closed, quick and honest about its limits. In Module 9, it goes out into the world: to a trading desk, a hospital, a factory hall and a room without internet. Lab 81 starts with prices that move every second. See you there 👋
