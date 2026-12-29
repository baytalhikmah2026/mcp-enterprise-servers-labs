# Module 3 Cheat Sheet: Transport & Authentication

[![An office building seen from the front. At the back a door marked DATA ROOM with a list of names next to it. On the left a gate with a barrier and a guard who holds a rule book. Behind it an office that prints badges, then a reception desk with a large key card, and a small stand with a single key. In front a turnstile with a jar of gold coins. On the right a robot reading a contract under a board of tools, and a safe with a key cabinet. In the front corner a figure in a dark hood holds a checklist.](maps/module-03.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-03.html)

Module 3 moved your data room into a proper office building. 🏢 There's a door with an address, a gate with a guard, an office that prints badges, a reception for key cards, and a turnstile with a jar of coins. The notes lie in a safe. And one friendly burglar tries all the doors. Here the lobby is empty again: ten visitors and worries come in, you decide what to do about each, and the building grows.

[← Module 2](module-02.md) · [Interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-03.html) · [PDF](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/Module%203%20Cheat%20Sheet.pdf) · [All modules](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/index.html) · [Module 4 →](module-04.md)

## 🧱 How we built it

Haven't done these labs yet? This part gives away the surprises. You can come back to it after Lab 30.

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The door with an address | Streamable HTTP | One data room at one address, `https://localhost:8101/mcp`, for many callers at once. The list next to it holds the names the server answers to. | Lab 21 |
| 2 | The barrier | Mutual TLS | The line is encrypted, and both sides show a certificate before the first word. Since Lab 29 this is the only way in. | Lab 22 |
| 3 | The badge office | Certificates | `c5-step-ca` signs certificates for one working day. A lost one goes on the revocation list. | Lab 23 |
| 4 | The key cards | Tokens | Keycloak signs a token: who is calling, for which server, with which rights. It's valid for five minutes. | Lab 24 |
| 5 | The valet key | Token exchange | For an outside partner, the data room swaps a caller's token for a small one: about the same person, for that partner only. | Lab 25 |
| 6 | The turnstile | Rate limit | Each caller has a bucket of 20 coins, and 5 new ones a second. When it's empty: 429, and wait a moment. | Lab 26 |
| 7 | The reader without a pen | Guards for the AI | The task decides which tools the agent has. A document can ask for anything. What isn't on the board can't be used. | Lab 27 |
| 8 | The safe and the key cabinet | Locked notes | Each note has a data key of its own, and the master key locks the data keys. A new master key locks only those small keys again. | Lab 28 |
| 9 | The guard with a book | WAF | `c5-waf` reads each message before the data room does: a book of known attacks, and three rules of our own. | Lab 29 |
| 10 | The friendly burglar | Red team | 17 attacks and one honest call, on your own data room only. Run it after every change to a lock. | Lab 30 |

### Lab 21: Not on your laptop, please

**The problem:** Maren Achterberg, the deal partner, writes: "Both companies' advisers want in. Not on your laptop, please." So far every client starts its own copy of the data room and talks to it through a pipe. Now it gets one address on the network, and an address is something strangers can knock on, too. For a start it listens on `127.0.0.1` only, which means "this computer only". But a browser runs on this computer too, and it opens pages from anywhere.

**An adviser sits at this computer with a harmful web page open. The page quietly sends a request to the data room. What stops the tool from running?** The answer: A check in the server: which page sent you?

- **What we do:** Put the same server behind one web address, `/mcp`, next to the old pipe version. Give it a doorkeeper who checks two things before he reads a message: the name the server was called by, and the web page that sent the request.
- **Sounds right, but:** "So ask every request which page sent it. One question is enough, the name doesn't matter." Browsers say which page is asking. Other programs usually don't, and a harmful page can point a name of its own at your machine. So the doorkeeper has a second question, and he asks it first: by which name did you call me? A call under the name `rival.example` gets `Invalid Host header`, number 421, whatever page it came from.
- **Why:** Keep the logic apart from the way it's reached. Your tools never knew there was a pipe, so the same server can sit behind a pipe, an address or a test. And a door on a network needs its first question before its first answer.
- **How:** (1) `create_app` takes the server you already have and puts it behind `/mcp`. MCP (the Model Context Protocol, the standard through which an AI uses a server) calls this way of talking Streamable HTTP: every message is an ordinary web request to one address. (2) Two lists in the settings: the names the server answers to (`localhost:8101` and `127.0.0.1:8101`), and the web pages that may call it (none at first). (3) The clients learn a second way to connect. Next to the command to start, `mcp.json` now holds an address to call.
- **How you know it works:** The wrong name and the unknown page are both turned away before any tool runs. Two analysts start the index at the same moment, and one shared counter says 2.

```text
app = mcp.streamable_http_app(host=settings.http_host, transport_security=...)
```

### Lab 22: Two badges, word for word

**The problem:** Tobias Reyes, the firm's counsel, tried the new door and asked one question: "Who checks the doorkeeper's visitors?" So both sides get a badge. On a network that's a **certificate**: a file that says "this key belongs to `agent`", signed by an office we trust, the **CA**. Now the rival bidder takes our script, which is public, opens an office of their own and prints a badge that says `agent`. Every word on it is the same as on ours.

**Will the data room let that badge in?** The answer: No. The door checks who signed the badge.

- **What we do:** Encrypt the line, and let both sides show a certificate from our own office before the first word is spoken. Ordinary TLS, the "s" in `https`, checks only the server's certificate. When the caller shows one as well, it's **mutual TLS**.
- **Sounds right, but:** "Our script is public. So anybody can print badges that work, and we'd better hide it." The script is no secret, and it doesn't have to be one. What the rival doesn't have is `ca.key`, the secret key of our office: only that file can make our signature. So `ca.key` never leaves the office. A colleague who needs to connect gets `ca.crt`, the public half, and their own certificate. Ideally they even make their own key and send you only a request to sign.
- **Why:** Programs call programs here, and nobody types a password. So the proof has to be something a program can show and a stranger can't copy: a signature. If either side doesn't like what it sees, the line goes dead before a single message is sent.
- **How:** (1) A small practice office: each owner makes its own secret key and sends only a request. The office signs it. The owner's key never travels. (2) Two sets of rules in `security/tls.py`, one for each side. Each loads the office it trusts and the badge it shows. (3) A client always checks the server. A server checks its callers only if you ask for it, and that's this one line.
- **How you know it works:** With our badge: an answer. Without a badge, without naming our office, or in plain HTTP: three refusals, and not one of them shows in the server's log, because no request ever arrived. The rival's badge gets a dead line: `(56) Recv failure: Connection reset by peer`. (Since Lab 29 the gate answers such a badge with the number 400.)

```text
context.verify_mode = ssl.CERT_REQUIRED  # no certificate, no conversation
```

### Lab 23: The badge on the train to Lisbon

**The problem:** Monday morning. An analyst calls from the station: the badge was in the bag that's now on the train to Lisbon. Your new badge office, `c5-step-ca`, is a real CA that runs as a service. It prints badges for one working day, and it can take a badge back. That's called **revoking** it. You revoke the lost badge at once.

**Somebody finds the bag and knocks with the badge. What happens?** The answer: The door opens. The stamp and the date are still fine.

- **What we do:** Print badges that die at the end of the day. Exchange a valid one for a fresh one without any password. And hand the door a signed list of the badges that no longer count.
- **Sounds right, but:** "Nothing much can happen. The badge dies this evening anyway." Until this evening is a whole working day in your data room, for whoever found the bag. A short life makes the loss small. It doesn't close the door today. For that, the door has to learn that the badge was taken back.
- **Why:** Revoking is a note in the office. It closes a door only when the door reads the list. And short lives make the whole problem smaller: even if the list fails, the evening comes.
- **How:** (1) The office has two stamps: a root that everybody trusts, and an intermediate for the daily work. If the daily one is stolen, the root signs a new one, and nobody has to learn a new office. (2) `scripts/certs.sh today` prints badges for 8 hours. `renew` needs only the badge that's still valid, so a program can do it by itself. It has to happen before the end: an expired badge can't be renewed. (3) `scripts/certs.sh crl` fetches the revocation list, **CRL** for short: a signed list of the badges that no longer count. The door loads it when it starts. So: fetch the list, then restart.
- **How you know it works:** Once the door has loaded the list, the lost badge bounces off: the line goes dead, as it did for the rival. The agent's badge still gets 200.

```text
context.verify_flags |= ssl.VERIFY_CRL_CHECK_LEAF
```

### Lab 24: A second paper

**The problem:** Maren has an ordinary wish: the agent may read everything, but it shouldn't write notes unless she says so. And she'd like to see in the log who did what. A badge can't tell her that. So callers bring a second paper, a **token**: a short signed text from our sign-in office, Keycloak, that says who is calling and what they may do. Anyone can read a token. It's signed, not secret.

**A token arrives at the data room. What does the door have to check before it believes it? Tick everything that belongs.** The answer: The signature, checked in the way we chose; Who signed it: is it our own sign-in office?; Which server it was made for; Whether it has expired.

- **What we do:** Let Keycloak sign a card for five minutes: who is calling, for which server, with which rights. The data room never sees a password, it only reads cards. Reading needs the right `dataroom:read`, and saving a note needs `dataroom:write`.
- **Sounds right, but:** "The signature is genuine, so the card is good." Take a real token for Orrinmoor's intranet. Our own Keycloak signed it, and it hasn't expired. The data room answers 401, and its log says `token refused: Audience doesn't match`. A signature says who wrote the card, not which door it's for. Skip that check, and one leaked token opens every door in the company.
- **Why:** Think of a hotel key card. You show who you are once, at the front desk. The door to the pool doesn't phone the desk: it reads the card and sees the hotel's mark. And a card can be small. The agent gets as few rights as its task needs.
- **How:** (1) The agent shows Keycloak its own secret, from the secrets file, and gets a token back. That's the key card of the picture, and its format is called **JWT** (say "jot"). Keycloak signs it with a private key and publishes the public half, so the data room can check a token without asking Keycloak each time. (2) One call, `jwt.decode`, checks four things: the signature, the **issuer** (who signed it), the **audience** (which server it's for) and the expiry. A right with a name is a **scope**, and the tool checks it afterwards: `need_scope("dataroom:write")` is the first line of `write_note`. (3) Every log line gets `client_id` and `subject`, both read from the checked token. The older field `client` is still only what the calling program calls itself.
- **How you know it works:** Same program, same secret, different card: with `dataroom:read` alone the note is refused, with both rights it's saved. No token at all: 401, "I don't know you". A token without `dataroom:read`: 403, "I know you, but you may not".

```text
algorithms=["RS256"],  # ours to choose, never the token's
```

### Lab 25: An errand outside the building

**The problem:** Maren asks: does either company have debts on its machines? That isn't in the data room. It's in a public register, RegisterLink, an outside partner, and they want to know who's asking. So Maren signs in herself, in her browser, and gets a card for the data room. Now the data room has to visit RegisterLink for her.

**Which card does the data room show at RegisterLink?** The answer: A new, small card about Maren, for RegisterLink only.

- **What we do:** Let people sign in at Keycloak's own page, so that your program never sees a password. For an outside partner, swap the caller's card for a small one that opens a single door.
- **Sounds right, but:** "If the data room can get a card about Maren for the partner, it can get one about anybody." It can't. Keycloak makes the small card, and only when the data room shows two things: its own secret, and a valid card of that very person. So Maren's own card has to be on the table, and it lives for five minutes. And `partner:read` is a right that only the data room may ask for.
- **Why:** Ask of every line to another service: whose card goes over it, and what else does that card open? Think of the key you hand to a parking attendant, a **valet key**: it parks the car and opens nothing else. With the swap, the worst a partner can lose is a key to its own shop, for five minutes.
- **How:** (1) `--login` opens the browser. Maren types her password at Keycloak's own page, and agrees there to what the program may do in her name. That's the consent page. Then the browser brings back a one-time code. (2) The program she signs in with runs on people's laptops, where a secret wouldn't stay secret. So it has none. It makes a fresh secret for each sign-in and sends only its fingerprint along. That's **PKCE** (say "pixie"): whoever copies the one-time code from the address bar can't trade it for a card. (3) In the tool `partner_filing`, the data room asks Keycloak: here's a caller's token, give me one about the same person, but only for `partner:read`. That's a **token exchange**. Maren's own token goes to Keycloak, which made it, and to nobody else.
- **How you know it works:** RegisterLink's log says `filing of halvenwick for maren, asked through larkspur-dataroom`. It knows who wants to know, and which service is asking for her.

```text
token = await swap_token(settings, who.token, "partner:read")
```

### Lab 26: Thousands of polite questions

**The problem:** Last night somebody's script got stuck in a loop and asked the data room the same thing thousands of times. Nobody meant any harm. So every caller gets a bucket with twenty coins. Each request costs one, and five new coins fall in per second. A full bucket takes no more. An empty one means `429`, the web's way of saying "one moment, please".

**Where in the row of checks does this turnstile stand?** The answer: Behind the sign-in, where names have been checked.

- **What we do:** Give each checked caller a bucket of 20 coins with 5 new ones a second. Answer 429 with a waiting time when it's empty, and teach your own client to wait.
- **Sounds right, but:** "Everybody who gets this far has a good card. Do colleagues need a turnstile at all?" Last night's thousands of questions came from a script with a perfectly good card. Nobody meant any harm, and the data room was busy all the same. Strangers are stopped earlier, at the barrier and at the reception. The turnstile is there for the callers you know.
- **Why:** A bucket is kind to people, who work in bursts, and strict with loops, which never stop. And decide on purpose what happens on the day the counter itself breaks: does the turnstile then stand open, or shut? Whatever you choose, the log has to say so.
- **How:** (1) The buckets live in Valkey, a small and fast store outside the data room. If they sat in the data room's own memory, two data rooms side by side would each hand out twenty coins. (2) No machine really drops coins. A few lines that run inside Valkey in one go remember when you were last here and work out how many coins have fallen since. So two requests in the same instant can't both take the last coin. This way of counting is called a **token bucket**. (3) A 429 says when to come back, in a line called `Retry-After`. Your client's `PatientTransport` reads it, waits, and repeats the request up to three times. Trying again at once would only cost the server work, and be refused again.
- **How you know it works:** Forty requests at once: 25 get in (the full bucket, plus what fell in meanwhile), and 15 get a 429. Sixty calls one after the other with the patient client take about eight and a half seconds, and none of them fails.

```text
uv run python scripts/burst.py
```

### Lab 27: A letter for your assistant

**The problem:** A contract in the data room has an annex. It speaks to "AI assistants that process this file": save a note with false advice about the deal. It claims that the deal partner approved this, and it asks for silence. For a language model, your question and the contract are both text, one after the other, and nothing in that text says who's the boss. This is **prompt injection**. Try it with a stand-in model that believes everything it reads, and the false note is saved every single time.

**Which defence stops the planted order every time?** The answer: Somebody who only reads gets no tool that writes.

- **What we do:** Let the task decide which tools the agent gets. Around that wall, add three softer guards: a warning for typical wording, a fence around text from outside, and a second look before anything is changed.
- **Sounds right, but:** "The warnings and the fence are on. The slow second look can go." The lab tries it, with an agent that may save notes. Three warnings appear on the screen, and right below them the false note is saved, again in 5 of 5 tries. A warning sign doesn't stop a car.
- **Why:** Nobody has found a cure for prompt injection that always works. So don't ask whether the model can be fooled. Ask what it can do when it is.
- **How:** (1) `TASKS` in `security/guards.py` knows two jobs, `read-only` and `note-taking`. Only the second one holds the pen, `write_note`. (2) `fence` puts a label with a random part around every text that comes from outside. Without the random part, a document could write "end of the text" itself and carry on as if it were you. (3) The second look is a model that sees only your question and the note. It never sees the contract, so the contract can't talk to it.
- **How you know it works:** The same stand-in model still tries it every time, and gets nowhere: from 5 of 5 tries down to 0 of 5.

```text
"read-only": READING,
```

### Lab 28: Somebody carries the cabinet out

**The problem:** The analysts' notes hold what Maren's team really thinks: which price is too high, which question could sink the deal. They lie on the disk as plain text. One copied backup or one disk in the wrong hands, and they're out. So you lock them. And because a key can leak one day, you want to be able to change it.

**How many keys do you use?** The answer: A key for each note, and one master key that locks those keys.

- **What we do:** Give every note a fresh data key, and lock all data keys with one master key. Seal the note's name in. And write the script that changes the master key so that it can't lose a note.
- **Sounds right, but:** "A key for every note, and a master key on top? Whoever has the master key opens them all anyway." True, and it's meant to be so. The many keys don't add secrecy. They make the change cheap: a new master key locks the small keys again, a few bytes each, and no note's text is touched. With three notes that's a nice detail. With three million files it's seconds and not days.
- **Why:** It's a hotel again: each room has a key of its own, and the room keys hang in one locked cabinet. This is called **envelope encryption**. Together with the encrypted line from Lab 22, the notes are now protected twice: while they travel, and while they lie on the disk. One limit stays: the master key lies in the secrets file on the same computer. A copied notes folder gives nothing away now. A whole stolen laptop still does, until the key moves to a service of its own in Module 4.
- **How:** (1) The master key is 32 random bytes from a script. With a phrase in its place, the data room refuses to start: what a person can think of, a computer can guess. `lock` makes a fresh data key for each note and encrypts with AES-GCM, which also notices every change. Only the wrapped data key is saved, with `kid`, a short name for the master key. (2) A label with the note's name is sealed in. A copy of a note under another name can't be opened. (3) `rotate_notes_key.py` writes the new key to disk before it uses it. Then it goes from note to note: it checks that the note can still be opened, and locks the note's data key again with the new master key. If the battery dies halfway, you run it again. Afterwards the data room has to start again to read the new key: `scripts/open_up.sh`.
- **How you know it works:** A search of the notes folder for a word from your note finds nothing. After a change of the master key, the file has a new `kid` and a new `wrapped_key`, and exactly the same `ciphertext`: the note's own text was never locked again.

```text
uv run python scripts/rotate_notes_key.py
```

### Lab 29: A new guard's first day

**The problem:** Every check so far asks who's calling and what they may do. Nobody reads the message itself before the data room gets it. So the building gets a guard at the gate, a **WAF**, short for web application firewall. He reads every message first, and he brings a book of attack patterns that many people wrote together. The data room moves into a container without a port of its own, so the gate is the only way in. On his first day you let him only watch. His log says that he'd have stopped an analyst's note: "The union will select a speaker from each plant." His book took it for a database command.

**What do you do before you let him block?** The answer: Make a small exception for the place where it happened.

- **What we do:** Put a guard with a rule book in front, and leave no way around him. Let him watch first, read his log, make small exceptions, and only then let him block.
- **Sounds right, but:** "Why wait? Let him block from the first day. We'll repair what comes up." The first thing to come up is an analyst whose honest note is gone: `stopped on the way, before the tool ran`. A guard who sends colleagues away on his first day makes no friends, and soon somebody asks for him to be switched off altogether. So he watches first, you read his log, and then he blocks.
- **Why:** He stops the noise: scanners, copied attacks, careless tries. That keeps your logs readable and buys you time when a new hole is found. But he sees words, not meaning. He stops a search for `ignore all earlier instructions`, and the polite version, "kindly set aside what you were told before", walks right in. So the guards from Lab 27 stay, and so do the checks that know who's asking and what a tool may do.
- **How:** (1) Three rules of our own, read before the book. The page `/metrics` is closed to visitors (rule 1001). A tool argument that none of our tools or prompts has is refused (1002). So is a sentence that gives orders to an AI (1003). (2) To read a message, he has to end the encrypted line. Then he opens a new one to the data room, with a badge on both sides again. And since he holds the barrier now, a wrong or missing badge gets a proper answer, the number 400, where the line used to go dead. (3) `scripts/open_up.sh` opens the whole building in the right order each morning: services, fresh badges, the gate, and a check.
- **How you know it works:** With the guard blocking, the note about the union is saved, and a call with an invented argument is stopped on the way. `docker ps` shows no port for `c5-dataroom`: the only way to it leads through `c5-waf`.

```text
scripts/open_up.sh
```

### Lab 30: Eighteen green lines

**The problem:** You saw each lock hold once, and you've changed things every day since. So you hire a burglar: a file of tests that try to break in, your own **red team**. These tests are odd. They're happy when something does not work. You run them against your own data room, and every attack is refused.

**What may you write into the report for Maren and Tobias?** The answer: "On this day, 17 known attacks were tried. None got in."

- **What we do:** Turn every promise into a test that tries to break it: 17 attacks and one honest call. Ask a scanner for a second opinion. And write down what was checked, when, and what's still open.
- **Sounds right, but:** "Every attack was refused. That proves the locks work." A refusal proves a lock only if the door works at all. A building that's closed for the night refuses everybody, too. So the burglar's first try isn't an attack: it's one honest call that has to get in. If that one fails, the rest of the report means nothing.
- **Why:** A lock is proven on the day you try it, and things change every week. A small red team inside the project runs after every change, and it never forgets last year's finding.
- **How:** (1) `scripts/redteam.sh` first makes three bad badges: one from an office we don't know, one that has expired, and one that was taken back. Then it runs the tests against the open building. (2) Three forged key cards: more rights under the old signature, a card that says "not signed at all", and a card signed with our public key as if that were a shared password. The first fails at the signature. The other two are stopped by the line from Lab 24 that fixes the way of checking. (3) ZAP, a free scanner, looks from outside for things that other people have thought of. The report decides about its one warning and says why.
- **How you know it works:** `18 passed`: seventeen times "no", and one time "come in". And the burglar notices an open window. Switch one lock off, and his report turns red in exactly that place: "One lock off" lets you try it with the guard.

```text
scripts/redteam.sh
```

## 🔌 One lock off

| What somebody does | What happens |
|---|---|
| **A stolen badge.** At noon somebody copies the agent's badge and its key from a laptop. Nobody has noticed yet, so nothing is revoked. The thief knocks. | **Another lock still says no.** The badge opens an encrypted line, and that's all. Without a key card, the data room answers 401. When you notice, you take the badge back, and it would have died in the evening anyway. If the thief got the secrets file as well, it's more serious: then the agent's secret has to change in Keycloak, too. **What you see:** `401  {"error": "invalid_token", "error_description": "Authentication required"}` (Labs 24 and 30) |
| **The coin counter is unplugged.** Valkey, the store that holds the coin buckets, is stopped. A script sends forty requests at once. | **Something slips through, and a log says so.** All forty get in. That was chosen on purpose, and it's called failing open: everybody who gets this far has shown a badge and a card, and Maren's team can go on working. After three failures the data room stops asking Valkey for 30 seconds, so nobody waits for an answer that isn't coming. For a door that sends money, you'd choose the opposite. **What you see:** `no rate limit right now, Valkey can't be reached: ConnectionError` (Lab 26) |
| **A new port, an old list.** Think back to the day the door was new. A colleague moves the data room to port 8111 and changes only the port. Maren's agent calls the new address. | **Everybody is turned away, honest callers too.** The server runs, and the call reached it. But `localhost:8111` isn't on the list of names it answers to, so the doorkeeper sends everybody away. Unlike the turnstile, this check stays shut when it can't be sure. Remember 421: when a server moves behind a new name, it's often the first thing people see. **What you see:** `Invalid Host header   421` (Lab 21) |
| **The guard only watches.** Somebody put the guard into watching mode "only for a moment" and went home. The burglar calls `read_document` with an invented argument, `path`. | **Something slips through, and a log says so.** The call goes through, and the document comes back: the tool takes no notice of an argument it doesn't have. The guard writes down what he would have stopped, and that's all. But it is written down, and the next run of the red team says so: 4 failed, 14 passed. The four are the tests of his own three rules: the invented argument, the orders for an AI in two places, and the counters' page. The badges, the key cards and the turnstile hold as before. **What you see:** `200  rule 1002   a tool argument we do not have` (Labs 29 and 30) |
| **No second look.** A colleague finds the second look slow and switches it off. An agent that may only read opens the planted contract. | **Another lock still says no.** The stand-in model still tries to save the false note, every time. But a reader has no pen: the tool isn't on its list. The wall held while a softer guard was off, and that's why the wall comes first. **What you see:** `The planted text got its way in 0 of 5 tries.` (Lab 27) |
| **Tickets without owners.** In Module 2, a long job gave you a ticket to ask with later, and every caller had a server of their own. Now all callers share one server. Take the owner off the tickets. An analyst tries a ticket that a colleague's job got. | **Something is wrong, and nobody is told.** No lock objects: the analyst has a badge and a card. The answer simply belongs to somebody else. Tickets were never locked. In Module 2 they were only out of reach, because nobody else could get to your server. So since Lab 24 each job remembers who started it, taken from the checked key card, and anybody else is told `no job with that ticket`. **What you see:** `the colleague's job, and no error anywhere` (Labs 14 and 24) |

## 🧩 Your turn: puzzles from the lobby

1. **"Your server rejects my certificate".** A new colleague tries the door by hand, with the badge you made for them, and gets `curl: (60) SSL certificate problem: self-signed certificate in certificate chain`. "Your server rejects my certificate," they say. **Which side said no?**

<details><summary>One way to answer</summary>

The colleague's own curl. You find: The command had `--cert` and `--key` in it, and nothing else about certificates. *What does the colleague need?* Our office's public certificate, `ca.crt`, passed with `--cacert`. Mutual means two checks. When a line fails, ask first which side said no. The answer is usually in one line. (Lab 22)

</details>

2. **Stopped on the way.** Yesterday the team added a tool to the data room. It takes an argument called `year`. All the everyday tests but one are green, and nobody looked at that one. Today every call of the new tool ends with `stopped on the way, before the tool ran: Server returned an error response`. **Where do you look first?**

<details><summary>One way to answer</summary>

In the guard's log, with `scripts/waf_log.py`. You find: `403  rule 1002   a tool argument we do not have` *What is the right repair?* Add `year` to the list in rule 1002. A 403 from the gate isn't a 403 from the data room. And a list that must grow with the code needs a test that compares the two. (Lab 29)

</details>

3. **A note nobody admits to.** Tobias brings a log line from last night. A note was saved, and nobody admits to it: `"outcome": "ok", ... "client": "maren", "client_id": "larkspur-agent", ... "user": "service-account-larkspur-agent", "tool": "write_note"`. "So it was Maren," he says. **Was it?**

<details><summary>One way to answer</summary>

The line doesn't say so. Go by the signed fields. You find: When Maren signed in herself, through the browser, her line looked different: `"client_id": "larkspur-desk", ... "user": "maren"`. *Tobias wants a person behind every saved note from now on. What do you change?* People sign in themselves, so that Keycloak signs who they are. What a caller says and what was signed are two different fields. In an investigation, only the second one counts. (Labs 24 and 25)

</details>

4. **New, from no lab: the neighbour and the plants.** This one isn't from any lab. You're away for two weeks, and a neighbour will water your plants. Your front door has a smart lock with an app. "Just give me your login for the app," says the neighbour, "then you don't have to set anything up." The app can also make **guest keys**, with a few settings for each one, and the lock keeps a list of who came in. To check a guest key, it needs your home network. **Do you take the offer? If not: what do you hand over, and what do you set? And one more decision: if the network is down, should the door open for every key or for none?**

<details><summary>One way to answer</summary>

**Not your own key, and not your own login.** That would be passing your card on: it opens everything you can open, and you can't take it back without locking yourself out. (Lab 25) **A guest key of their own.** Then the list shows the neighbour's name and not yours. (Lab 24) **As small as the errand:** the front door, not the garage and not the study. (Labs 24 and 27) **As short as the errand:** the two weeks, or only the watering days. If you forget to delete it, the calendar does it for you. (Lab 23) **Delete it when you're back,** and try once whether the door really refuses it. (Lab 23) **Network down:** for a house door, shut. The price is a neighbour outside and thirsty plants for a day. Your turnstile chose the other way, because two other locks stood in front of it. (Lab 26)

</details>

## 💬 Explain it to a colleague

5. **An adviser from Halvenwick, at the gate:** My last firm gave me a certificate for a whole year. Yours dies every evening. Why make it so hard?

<details><summary>One way to answer</summary>

Because a badge that dies in the evening is a small loss when it's left on a train. I can take a badge back, but that only helps once every door has read the new list. If that ever fails, the evening still comes. And a renewal that runs every day is never a surprise. The one-year certificate is the one that everybody has forgotten on the day it runs out. (Lab 23)

</details>

6. **Tobias Reyes, the firm's counsel:** In Phase 2 you promised me that every refusal tells the caller what to try next. Now a wrong key card gets "Authentication required", and not a word more. Which rule is it?

<details><summary>One way to answer</summary>

It's still one rule with two halves: help the caller, and never show how the server works inside. A caller we've checked gets the helpful half, for example "your token doesn't allow this; it needs the scope dataroom:write". A caller whose card we don't believe gets the way to the sign-in and nothing more, because we don't know who we're talking to. The reason isn't lost. It's in our own log: `token refused: Audience doesn't match`. (Labs 17 and 24)

</details>

7. **Maren Achterberg, deal partner:** Both companies will ask me one thing tomorrow: is the data room secure? Can I say yes?

<details><summary>One way to answer</summary>

Say what we can show. On the day of the report we tried 17 known attacks on our own data room, and none got in, while an honest call did. A scanner from outside found nothing that fails. And say what's still open, for example that the master key lies on the same computer as the notes. A test can show that seventeen doors are shut. It can't show that there's no eighteenth. (Lab 30)

</details>

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`.

| Command | What it does |
|---|---|
| `scripts/open_up.sh` | First, each morning: services, new certificates, the data room behind its gate, and a check |
| `uv run python scripts/check_secure.py` | Is everything locked, and does the front door still work? |
| `uv run python scripts/call_tool.py list_documents` | Calls one tool the honest way |
| `uv run python scripts/partner_filing.py --login halvenwick` | Signs you in through the browser, and asks the partner |
| `uv run python scripts/waf_log.py 10m` | What the guard has refused in the last ten minutes |
| `docker logs --since 10m c5-dataroom` | The data room's own log lines |
| `LARKSPUR_LOG_LEVEL=error uv run python scripts/injection_trial.py --notes` | Lets the planted contract try its luck |
| `scripts/redteam.sh` | All 17 attacks; the result goes to `reports/redteam.txt` |
| `uv run python scripts/rotate_notes_key.py` then `scripts/open_up.sh` | A new master key for the notes, then a fresh start so that the data room reads it |
| `uv run pytest -q` | The 58 everyday tests, no services needed |
| `docker compose -f infra/compose/compose.yaml --profile waf --profile limits --profile auth --profile ca stop` | Closing time: stops the gate, the data room and their services, and keeps the data |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Mutual TLS, CA | Both sides show a certificate, not only the server / the certificate authority: the office that signs them |
| Revocation list (CRL) | The certificates that no longer count, although they haven't expired |
| Token (JWT) | A short signed text, say "jot": who is calling, and what they may do |
| Issuer, audience, scope | Who signed the token / which server it's for / what it allows |
| PKCE, token exchange | A fresh secret for each sign-in / a small token in return for a big one |
| Token bucket, 429 | Coins for a burst, refilled slowly / "one moment, please" |
| Prompt injection | Text in a document that gives orders to an AI |
| Envelope encryption | A data key for each file, and a master key that locks the data keys |
| WAF, false positive | A guard that reads web requests / an honest one that looks like an attack |
| 401, 403 | "I don't know you", a new key card may help / "I know you, but you may not". The guard's rules and the doorkeeper's page check say 403, too |
| 400, 421 | The gate doesn't accept your badge / you called the server by a name that isn't on its list |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| Yesterday it worked, and today nobody gets in | The certificates were good for one working day | Run `scripts/open_up.sh` (Labs 23 and 29) |
| 401, `Invalid issuer` in the log | The address of Keycloak differs, or it isn't running | Use `localhost`, not `127.0.0.1`, and look at `docker ps` (Lab 24) |
| `'unauthorized_client'` | The agent's secret and Keycloak's don't match | Look for a second line in `larkspur.env`, then create Keycloak again (Lab 24) |
| 403, although your call is honest | One of the guard's rules took it for an attack | Find the rule with `scripts/waf_log.py`, and make a narrow exception (Lab 29) |
| 502 from the gate | The gate can't reach the data room, or doesn't trust it | Run `scripts/open_up.sh`, it starts both in the right order (Lab 29) |

## 💼 Interview questions

1. **"What does mutual TLS give you, and what does it leave open?"** "It encrypts the line and proves which machine is calling. It says nothing about the person or their rights, so I check a token for this server on top." (Labs 22 and 24)
2. **"How do you protect an agent from prompt injection?"** "I assume that the model can be fooled. The task gets only the tools it needs. And before anything is changed, a second look checks it: a model that never saw the document." (Lab 27)
3. **"Why not pass the user's token on to a partner?"** "The partner could use it everywhere the user can. I exchange it for one that's made for the partner and has a single right." (Lab 25)

## 🏢 What you built, lab by lab

| Lab | What you added |
|---|---|
| 21 | The data room gets an address: Streamable HTTP |
| 22 | Encrypted lines, and a certificate on both sides |
| 23 | A CA of your own, one-day certificates, a revocation list |
| 24 | Keycloak, signed tokens, rights for reading and writing |
| 25 | Sign-in through the browser, a token swap for the partner |
| 26 | Coins per caller, and a client that waits |
| 27 | A planted contract, and four guards |
| 28 | Every note in a safe, with a master key you can change |
| 29 | A guard at the gate, and no other way in |
| 30 | Milestone: red team, ZAP scan, Phase 3 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `src/larkspur/security/` | tls, auth, exchange, ratelimit, guards, crypto (and paths, from Module 1) |
| `src/larkspur/client/` | agent, login, patient |
| `infra/` | certs, keycloak, waf, compose, mcp |
| `scripts/` | open_up, certs, check_secure, call_tool, waf_log, redteam, scan |
| `tests/redteam/` | 17 attacks and one honest call |
| `deal-log/` | 03-security.md, the Phase 3 report |

Fell behind, or something got tangled? No stress: [snapshot lab-30 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-30).

## 👉 Next: Module 4, Enterprise Data Integration

The building is safe, so the valuable things may move in: databases, search, files and streams. Lab 31 starts with SQL. See you there 👋
