# Module 6 Cheat Sheet: Cloud-Native Infrastructure & Deployment

[![A bright factory hall seen from the front. On the left, a conveyor belt runs through a test gate to a packing table with a sealed box. Behind it are a drawing board with a plan and a cabinet with keys. In the middle stands a big thermostat dial with four slots for machines. On the right are a blue house and a green house with a railway switch in front of them, and an old telephone switchboard. In front stands a cockpit desk with small charts and a bell.](maps/module-06.png)](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-06.html)

In Module 6, your workshop turned into a factory. 🏭 A change in the code goes in on one side. On the other side, a sealed box with your MCP servers moves into a house that repairs itself, while the visitors in the house next door don't notice a thing. (MCP is the Model Context Protocol, the open standard through which AI models reach tools and documents.) Most of it works without you. The interesting question is where it still needs you.

[← Module 5](module-05.md) · [Interactive page](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/module-06.html) · [PDF](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/Module%206%20Cheat%20Sheet.pdf) · [All modules](https://baytalhikmah2026.github.io/mcp-enterprise-servers-labs/cheatsheets/index.html) · [Module 7 →](module-07.md)

## 🧱 How we built it

This part tells you how the labs end. If you haven't done Labs 51 to 60 yet, build first and come back.

| Number | In the picture | In your project | What it does | Lab |
|---|---|---|---|---|
| 1 | The belt with the test gate | Pipeline | Every change is tested, built and sealed by a machine that knows only what's in the project. One red test, and the belt stops. | Lab 58 |
| 2 | The sealed box with a leaflet | Image | Our program, its Python and its packages. No shell inside, a list of all parts, and a seal that we check before every delivery. | Labs 51 and 52 |
| 3 | The drawing board | Terraform | The building follows the plan. What it has already built stands in its notebook, the state, and that contains secrets. | Lab 53 |
| 4 | The big thermostat | Kubernetes | You set what should exist, and it looks, compares and acts, all night. A helper called KEDA turns the dial by how much text the models read. | Labs 54 and 56 |
| 5 | The key cabinet with name badges | Vault | A pod, one running copy of the box, shows its pass and gets its own keys, not the whole ring. The database login lives for 15 minutes. | Lab 57 |
| 6 | The telephone switchboard | Istio | Encrypts every line between the pods, knows who's calling, and reads the tool's name on the envelope. It decides which house takes the call. | Lab 55 |
| 7 | Two houses and a railway switch | Blue & green | The new version moves into the empty house. One call in ten tries it, then all go there, and the way back takes seconds. | Lab 59 |
| 8 | The cockpit with a bell | Monitoring | Eight instruments that answer eight real questions, and four alarms that say what to do. | Lab 60 |

### Lab 51: What do we have to install?

**The problem:** Orrinmoor's IT department is on the phone. They'd gladly run your data room on their own machines. That's the place where the documents of the deal, Project Larkspur, lie, and where AI models may read them. One question first: "What do we have to install?" You begin: Python 3.14, not 3.13. The tool uv. About a hundred packages in exact versions. A language model that finds names in texts. The right folder, the right settings. The line goes quiet.

**What do you send them instead of that list?** The answer: One packed box with the program and all it needs.

- **What we do:** Write a `Dockerfile`, the recipe for the box, and a `.dockerignore` that names the few things that may get in.
- **Sounds right, but:** "A file with a password slipped into the box? Then we delete it in the next step, and send the box." The box, called an image, is built in layers: every step of its recipe lays a new one on top. `RUN rm practice.env` hides the file. The layer below still holds `LARKSPUR_PRACTICE=not-a-real-secret`, and anybody who has the image can read it. A secret that was in an image once has to be changed, not deleted. So decide what you send before you build.
- **Why:** A box that brings its own Python and its own packages can't meet a wrong version on somebody else's machine. That's what a manual can never promise: nobody has to repeat your steps, they only start your result.
- **How:** (1) `.dockerignore` begins with `*`, which shuts everything out. Then four lines with `!` let in `pyproject.toml`, `uv.lock`, `README.md` and `src`. A list of what's allowed can't forget next month's secret file. A list of what's forbidden can. (2) The recipe has three stages: one writes the list of packages, one builds them, one is the box. The packages (564MB) and your own code (1.13MB) lie in separate layers. After a changed line of code, the package step says `CACHED`, and the build takes seconds. (3) Inside, the program runs as user `65532`, a user without rights, and the box is started read-only. Keys are handed in when it starts. They're never built in.
- **How you know it works:** In Lab 51, alone in its box, the program says who it is, `65532`, and can't write: `touch: cannot touch '/app/x': Permission denied`. Then the whole building starts from this one image, and the data room answers as before.

```text
docker build -t larkspur:0.6.0 .    # in Lab 51
```

### Lab 52: Is this box ours?

**The problem:** Your box travels to a registry, a shelf where images wait to be fetched. IT opens the lid and finds 261 small programs that your server never calls, among them a shell to type commands into. And they have a question: how would they know that the box on the shelf is yours?

**IT fetches `larkspur:0.6.0`. What should they trust?** The answer: A seal on the box's fingerprint, checked each time.

- **What we do:** Take the shell and all other tools out of the box, write a list of every part, and seal the box's fingerprint. Before every delivery, check the seal.
- **Sounds right, but:** "Then we sign the name, `larkspur:0.6.0`." Your signature would go wherever the name goes, also to a swapped box. The digest, the fingerprint of the content, belongs to one content only, so a signature on it can't slip onto another box. That's why the script signs `larkspur@sha256:…` and never the name.
- **Why:** With a signed fingerprint, IT doesn't have to trust the shelf, the label or the person who brought the box. They check, and the answer is yes or no. And what isn't in the box can't help a burglar, and never needs an update.
- **How:** (1) The last stage of the recipe starts from a distroless base, an image without a shell and without tools. Before: 261 programs in `/usr/bin`. After: 0, and `sh` answers `executable file not found`. An intruder finds hardly anything lying around, only Python is still there. The box didn't get smaller, by the way. (2) `scripts/image.sh ship` pushes the box to the shelf and writes the list of parts, the SBOM (software bill of materials): 14 Linux packages where there were 87, and 119 Python packages. It looks for known holes and stops at a serious one that already has a fix. Then it signs the digest and the list. (3) The seal is made with a secret key that stays with you. IT gets the public half, `cosign.pub`, which can only check. `scripts/image.sh check` asks one thing: is this digest signed with our key? From now on, every delivery begins with it.
- **How you know it works:** The good box: `Ours, unchanged, with its list of parts`. Then you play the villain and push another box under the name `0.6.0`. The shelf takes it, and the check says `Not ours, or changed`.

```text
scripts/image.sh check "$(cat reports/image.txt)"
```

### Lab 53: A second hall, exactly like the first

**The problem:** The box needs a place to run: a cluster, a group of machines that one program looks after. Ours is a small one on your laptop, called `c5-eu`. You could set it up by hand, one command after the other. But some months from now, somebody will ask for a second one, exactly like the first, and you may not be there.

**What do you leave for that person?** The answer: A plan, and a tool that builds what's missing.

- **What we do:** Describe the cluster in files for Terraform, a tool that builds what such files describe. Keep Terraform's notebook, called the state, in a place with its own key, a lock and a history.
- **Sounds right, but:** "Then put everything into Git for them: the plan, and also the tool's notebook of what it has built. That's only a working file." Look into the notebook once: `-----BEGIN RSA PRIVATE KEY-----`. The tool, Terraform, writes down everything it's told, also the administrator's key to the whole cluster, in plain text. Git keeps every old version for ever and gives it to everybody with a copy. So the plan goes into Git, and the notebook into a locked drawer.
- **Why:** A plan says what should exist, not which steps to take. So the same folder builds the same cluster again, on another machine, and a change shows as a difference before anything happens.
- **How:** (1) `scripts/cluster.sh up` runs Terraform for you. It compares three things: the plan, its notebook and what's really there. The first time: `Apply complete! Resources: 1 added`. (2) The notebook lies in the file store from Module 4, in a drawer called `terraform-state`, opened by a third key that's used for nothing else. The keys for the deal files can't read it, because it holds the key to the cluster. (3) `use_lockfile = true`: only one person builds at a time. And the drawer keeps old versions, because a lost notebook is worse than it sounds.
- **How you know it works:** `kubectl`, the command-line tool for the cluster, shows one node, one machine of the cluster, and it's `Ready`. Ask Terraform again, and it says `No changes. Your infrastructure matches the configuration.` And while a colleague is building, you read `Error acquiring the state lock`, with their name.

```text
scripts/cluster.sh up
```

### Lab 54: Two pods, both deleted

**The problem:** Until now you started the data room by hand. Docker starts a crashed program again, but if somebody deletes the container, nobody brings it back. In the cluster, a program called Kubernetes looks after things, and you want to see how. A pod is one running copy of your box. You start one directly, and a second one through something called a Deployment. Then you delete both.

**A few seconds later you look again. What do you bet on?** The answer: Only the second one is back.

- **What we do:** Write down what should exist, in files, and let Kubernetes keep the world that way.
- **Sounds right, but:** "We don't need that. In Compose, `restart: unless-stopped` brings a program back as well." After a crash, yes. But Docker looks after this one container. Once it's deleted, nothing says that there should be another. A Deployment doesn't care about one particular pod, it cares about the number: one should exist, so one is made. It can also be told "three", and it swaps an old version for a new one without a gap.
- **Why:** The second pod came back because a wish stood behind it, and Kubernetes never stops comparing wishes with the world. A pod that you start by hand has no wish behind it. So from now on you don't start programs. You set the dial.
- **How:** (1) The Deployment `dataroom-blue` names the box by its fingerprint. (Blue is only a name for now, Lab 59 shows why.) Small regular questions, called probes, find out whether the program is alive and ready. A new pod starts first, and the old one stops only when the new one is ready. So a wish for a box that doesn't exist ends in `ImagePullBackOff`, and the old pod keeps answering. (2) All of it lives in a namespace, a floor of its own in the cluster, called `larkspur`. Its house rule is `restricted`: no administrator, no extra rights. In the same pod as the data room sits the judge from Module 5, at `127.0.0.1:8181`, so nobody outside can even knock there. `2/2` means: both are up. (3) `scripts/deploy.sh` checks the seal first and only then hands the files to the cluster. The logbook, the book from Module 5 in which every call is written down, lies outside the pod. A new pod writes on where the old one stopped.
- **How you know it works:** `2/2 Running`. Delete the pod, and a new one answers within seconds. The logbook's chain is `ok` across both pods, so nothing was lost in between. And the red team from Module 3 tries to break in again: `20 passed`, nobody got in.

```text
kubectl -n larkspur get pods
```

### Lab 55: A ticket that nobody knows

**The problem:** More visitors are coming, so you turn the dial to two copies of the data room. A caller starts a long indexing job, gets a ticket for it, and asks how far it is. The answer: `no job with that ticket; it may have expired…` The caller asks again, and this time the answer is fine.

**Which explanation fits?** The answer: The question reached a copy that never saw the job.

- **What we do:** Put a switchboard in front of the copies. It comes with Istio, a service mesh: a net through the whole cluster that also encrypts every line between the pods. (Istio's word for the switchboard is waypoint.)
- **Sounds right, but:** "Then ask again until the right copy answers. It worked the second time." With two copies you're lucky about every other time, with four about one time in four. And read what the wrong copy says: `Start a new one with start_indexing`. An AI agent that believes it starts the whole job again, while the first one is still running next door.
- **Why:** A question about a job must reach the copy that holds the job. Only something in front of the copies can see to that, if it can read which tool is called. Since the MCP version of July 2026, the tool's name stands on the envelope, in a header called `Mcp-Name`.
- **How:** (1) **Who gets the call:** a list called `HTTPRoute` sends `index_room`, `start_indexing` and `job_status` to `dataroom-jobs`, and everything else to the house with the visitors (in Lab 55 there's only one, `dataroom-blue`). The jobs copy stays alone, so its memory is in one place. A database could share the tickets, but then the server would have to change. The price: if this copy stops, its running jobs are lost. (2) **Who may talk:** `STRICT` means that nobody talks in here without encryption and an ID. A rule called `nobody` allows nothing at all. In Lab 55, three short rules then open three ways: visitors to the web firewall at the door, the firewall to the switchboard, the switchboard to the data room. (3) **A true envelope:** our server's own encryption is off in here, or the switchboard would see only noise. The mesh encrypts instead. And if envelope and letter name two different tools, the data room answers `400`.
- **How you know it works:** Six questions about one job, six right answers, and the jobs copy's log counts `6 "tool": "job_status"`. An intruder inside the cluster hears `refused by the switchboard (403)`, and on the direct way the line simply drops: `hung up on us`.

```text
- headers: [{name: Mcp-Name, value: job_status}]
```

### Lab 56: Which number turns the dial?

**The problem:** Monday morning, and the whole deal team wants answers at once. Kubernetes can add copies by itself, if you tell it which number to watch. You try it with one busy agent. First it reads the short deal brief, again and again. Then it reads the long maintenance log of a plant, again and again.

**Which number should add a copy?** The answer: Bytes per second handed to the models.

- **What we do:** Count the bytes that the data room hands to the models. Let Prometheus, our meter, collect that number, and let a helper called KEDA turn the dial by it.
- **Sounds right, but:** "Bytes? Everybody in AI counts tokens. Let's take those." Tokens are the small pieces into which a model cuts a text, and every model cuts in its own way. The data room doesn't even know which model is asking. Bytes are exact, whoever reads. If you want tokens, divide by four and say "about".
- **Why:** A dial must follow the thing that really gets scarce. Here that isn't the processor and it isn't the number of calls. It's how much text flows out to the models, and a call can be one line or a whole log.
- **How:** (1) The data room adds up the bytes of every answer in a counter called `larkspur_answer_bytes`. Prometheus, the program that collects such numbers, reads it every 15 seconds. (2) KEDA hands the number to the HPA, the part of Kubernetes that turns the dial: at least 1 copy, at most 4, and `threshold: "4000"` bytes a second for each. With 10,800 coming in, that's 2.7, so three copies. Before it turns down again it waits 60 seconds. And we told KEDA that a missing number doesn't mean "nothing to do". (3) The line `replicas: 1` leaves the Deployment. If it stayed, every `deploy.sh` would turn it back to one, in the middle of the rush.
- **How you know it works:** With the brief: 1,170 bytes a second, and one copy is enough. With the maintenance log: 10,805, and soon there are three. About two minutes after the reading stops, there's one again. In between: `216 answered, 0 failed`.

```text
threshold: "4000"
```

### Lab 57: Nine entries, one Secret

**The problem:** The data room needs passwords and keys. Right now everything travels together, in one Kubernetes Secret called `larkspur-env` with nine entries, and every copy of the data room loads the whole bunch when it starts. It uses three of the nine. `kubectl describe` shows only the sizes of the entries, which looks safe enough.

**How should a pod get its keys from now on?** The answer: From a vault, against the pass that Kubernetes gave it.

- **What we do:** Bring the vault from Lab 32 into the cluster, and let it recognise each server by its pass. Each one gets only its own keys and, where possible, a fresh login that ends by itself.
- **Sounds right, but:** "Leave them in the Secret, it's encrypted. `describe` doesn't even show the values." One more command, ending in `base64 -d`, prints the gateway's password in plain text. `base64` is another way of writing, not a lock. A Secret is a parcel, not a safe: whoever may open parcels in this namespace has all nine entries.
- **Why:** If one server is broken into, the damage should be that server's keys and nothing else. That only works when somebody checks who's asking, and hands out keys one server at a time. And then the old riddle about the password for the safe disappears: there isn't one.
- **How:** (1) You know the vault from Lab 32. There, the finance server signed in with an ID and a secret from a file. New is how the vault recognises who's asking: each server has a service account, the name on its pass, and Kubernetes confirms that the pass is real. The role for finance says: the pass `finance`, from the namespace `larkspur`, and nobody else. (2) A helper fetches the data room's three keys and lays them into a folder that exists only in memory, before the program starts. Not one line of Python changes for that: the program finds its keys where it always looked. (3) The finance server fetches its own database login, as in Lab 32: `a new database login: v-kubernet-finance-…, good for 15 minutes`. Only now, no secret of ours lies next to it any more.
- **How you know it works:** One Secret is left in the namespace, `certs-waf`: the certificate of the front door, and that's new every day. A thief with the data room's real pass asks for the role `finance`: `service account name not authorized`. With the data room's own role, the thief asks for a database login: `permission denied`.

```text
vault.hashicorp.com/role: dataroom
```

### Lab 58: Friday, ten to six

**The problem:** A release is a row of commands in a fixed order: run the tests, test the judge's rules, look at the plans, build the box, list its parts, seal it. You know the row by heart, and you've typed it many times. It's Friday, ten to six, and a small change is waiting.

**Who runs that row from now on?** The answer: A fresh machine that knows only what's in the project.

- **What we do:** Write the row down as a pipeline: one file that a fresh machine follows from the first test to the seal.
- **Sounds right, but:** "Then let that machine deliver into the cluster as well. Nobody has to do anything." For that, the pipeline would need the key to the cluster. Whoever breaks into the pipeline would then hold a door into the data room. So ours stops one step earlier: it puts a sealed box on the shelf. Your side comes, checks the seal and takes the box in.
- **Why:** A machine that begins empty can't be helped by anything on your laptop. When it's green, everything it needs is really in the project, and no step was skipped. Nothing from yesterday can help it, or hurt it.
- **How:** (1) `.github/workflows/ci.yml` is the checklist. The job `test` runs the Python tests with exactly the packages from the lock file, the judge's own stories with `opa test policies`, and a look at the plans. The job `image` says `needs: test`: no green tests, no box. Only this job gets the key for the seal, and only for one step. (2) `scripts/ci.sh` plays the same file at home: each job gets a brand-new container that fetches everything again. You start it by hand. On GitHub, a push starts it. One difference to know: GitHub takes what's in Git, your own run takes the files as they are now, committed or not. (3) `permissions: contents: read` lets the machine read the project and nothing else. The one building block from outside is pinned to its full 40-character fingerprint, because a label such as `v7` can be moved to other code later.
- **How you know it works:** In Lab 58, `scripts/ci.sh` needs about a quarter of an hour: `220 passed`, `PASS: 43/43` for the judge's stories, `[ci/test] Job succeeded`, and a new sealed box on the shelf.

```text
needs: test
```

### Lab 59: Eighty people are inside

**The problem:** Version 0.6.1 is tested and sealed. It tells AI models how to read on in a long document. Eighty people are working in the data room right now. And every engineer knows a story that begins with "All the tests were green …".

**How do you bring the new version to the visitors?** The answer: Into a second house, which gets a few real calls first.

- **What we do:** Build a second house next to the first. Only one has the visitors. The new version moves into the resting one, a few real calls try it, and the old house stays warm as the way back.
- **Sounds right, but:** "And if those few calls go wrong, we leave them there and read the log, until we know what to repair." First the visitors, then the search. One command sends everybody back to the old house, which is still warm. After that you can read logs for as long as you like: the mistake doesn't run away, the visitors do.
- **Why:** A test knows what you thought of. Real visitors do the rest. The swap from Lab 54 waits until a new pod is ready, but ready only means that somebody opens the door, not that the answers are good. So the new version meets a few real calls while the old one still stands next door.
- **How:** (1) The switchboard's list gets two numbers: `weight: 100` for one house, `weight: 0` for the other. Changing them works in the middle of a conversation: since July 2026 every MCP request stands on its own, so one call may go to blue and the next to green. Each house has a dial of its own. (2) `scripts/deploy.sh <image>` checks the seal and puts the box where the weight is 0: `It goes to green, where nobody is visiting.` Then `scripts/switch.sh green 10`, a look at the numbers, and `scripts/switch.sh green`. A house that's left finishes its open calls first. (3) The jobs copy from Lab 55 belongs to neither house. After the move, the next `scripts/deploy.sh` brings it the new version, and a job that's running at that moment is lost.
- **How you know it works:** 189 calls while you move to green, back to blue and to green again: `0 failed`, and the versions `0.6.0` and `0.6.1` stand side by side in one line.

```text
scripts/switch.sh green 10    # in Lab 59
```

### Lab 60: Nobody is looking

**The problem:** The data room repairs itself, grows, and moves house in the middle of the day. And you can't see any of it. Prometheus has collected numbers since Lab 56, and a program called Grafana can draw every one of them.

**What do you put on the screen?** The answer: A few answers to questions that people really ask.

- **What we do:** Build a cockpit with eight instruments, each one a question, and four alarms that each say what to do.
- **Sounds right, but:** "Then at least every number that isn't on the screen gets an alarm." An alarm that rings every day and means nothing is worse than none. After a week nobody hears it, and then the real one comes. Each of our four says what's wrong and what to do, and `for:` makes it wait: a short hiccup wakes nobody.
- **Why:** An instrument earns its place when a person would really ask its question, and an alarm when somebody would do something because of it. Everything else stays dark until it matters, as in a modern cockpit.
- **How:** (1) `scripts/dashboard.py` writes the whole dashboard as a file. Each instrument is a question: "How do the calls end?", "How much do the models read?", "How long do people wait?" The last one shows p95: 95 of 100 calls are faster than this. (2) The four alarms: an agent in a loop, answers that are far too big, a house in which no copy answers, and too many refusals (more than 20 of 100 calls end badly, for a whole minute). Each has an `action`. For the refusals it reads: send the visitors back first, then read the log. A tool called `promtool` plays four little stories against them. (3) No number carries a person's name. An alarm says which tool, and the logbook says who. And the Phase 6 report tells Maren and Tobias what now runs by itself, and what one computer can't show.
- **How you know it works:** An agent gets stuck and reads the same letter twice a second. `AgentInALoop` goes from `inactive` to `pending` to `FIRING` and names the tool. The logbook names the caller: `service-account-larkspur-agent`. Alarm, number, logbook, culprit.

```text
uv run python scripts/dashboard.py
```

## 🔌 Pull the plug

| What somebody does | What happens |
|---|---|
| **The meter.** Prometheus, the meter that collects the numbers, is switched off. It's Monday, and the models read more and more. What happens to the number of copies? | **It stays put, and waits.** KEDA, the helper that turns the dial, has no number any more. We told it that no number doesn't mean no work (`ignoreNullValues: "false"`), so the copies stay as they are, and none are added. The table says `<unknown>`, and yet no alarm rings: somebody has to look. **What you see:** `keda-hpa-dataroom   <unknown>/4k (avg)   ScalingActive False` (Lab 56) |
| **The switch script.** You're in a hurry and move all visitors to green with `kubectl`, not with `scripts/switch.sh`. It works at once. Tomorrow you start the day with `scripts/cluster.sh up`, as always. | **It goes on, unnoticed.** `scripts/cluster.sh up` brings the cluster to what your files say, and `mesh.yaml` still says: blue 100, green 0. Your release is undone, and nobody would know why. That's why `scripts/switch.sh` writes both numbers into the file and then applies it: Git always knows who has the visitors. **What you see:** `blue: 100 of 100, green: 0 of 100` (Lab 59) |
| **The rules between the pods.** Somebody removes the rules of `rules.yaml` from the cluster, the ones that say who may call whom. (The file in your project stays.) An intruder in another pod calls the data room and pretends to be the guard at the door. | **A second guard stops it.** The intruder is stopped, but later than before. With the rules, the switchboard refuses with `403`. Without them, the call gets through, and the data room believes the forged note "certificate checked". One lock is left: it asks for a token, the signed pass that says who's calling, and the intruder has none. That's the `401`. **What you see:** `dataroom       it answers (401)` (Lab 55) |
| **A pod's safety lines.** Somebody starts a plain helper pod in our namespace, `larkspur`. It has none of the lines about users and rights that our own pods carry. | **It refuses, and says why.** The namespace is marked `restricted`, so Kubernetes itself turns away every pod that could get more rights than ours, and names each missing line, such as `runAsNonRoot != true`. **What you see:** `pods "intruder" is forbidden: violates PodSecurity` (Lab 54) |
| **The deploy script.** Somebody with the key to the cluster hands a box straight to Kubernetes, with `kubectl set image`. The box stands on the shelf, but it carries no seal. | **It goes on, unnoticed.** The seal is checked by our script, and a script is a habit, not a wall. Kubernetes starts any box that it can fetch. The Phase 6 report says so in plain words: whoever has the key to the cluster can go around the check, and a real cluster checks at its own door, too. **What you see:** `Our deploy script checks the seal, the cluster itself doesn't.` (Labs 54 and 60) |
| **The vault's memory.** Our practice vault restarts, and it has forgotten every key. A moment later, Kubernetes starts a new copy of the data room. | **It stays put, and waits.** The new pod shows its pass, hears `permission denied`, and waits in front of the door: it doesn't start without its keys. `scripts/vault_cluster.sh` fills the vault again, and the pod gets them at its next try. A real vault keeps its data on a disk, encrypted, and starts locked. **What you see:** `Init:0/2` (Lab 57) |

## 🧩 Your turn: would you be content with this?

1. **A fast Monday.** Since Lab 41, nobody may ask for data more than 120 times in a minute. Two copies of the data room are running. One caller reads the deal brief at four calls a second, for 45 seconds. The counter prints `180 answered, 0 refused, 0 failed`. Everybody is pleased with the speed. **What do you make of that line?**

<details><summary>One way to answer</summary>

Bad news: `0 refused` should be more. You find: Each copy keeps its own count of this caller. The switchboard hands the calls to both copies, so each one sees only half of them: 90 calls, and that's below 120. With four copies, the limit would be worth four times as much. *Where should the count of a caller's calls live?* In one place that every copy asks. A rule that one program kept alone must be checked again as soon as there are two. Ask of every count, every cache and every memory: does each copy have its own? And if Valkey is away, this count goes on in each copy alone: weaker, but better than no limit. (Labs 26, 41 and 56)

</details>

2. **220 green tests.** A colleague changes one word in the rules that the judge reads, the program that decides whether a call is allowed. `default allow := false` becomes `default allow := true`, "only to try something". The pipeline starts, and all 220 Python tests are green. **What do you look at before you believe the green?**

<details><summary>One way to answer</summary>

What else the pipeline checked. You find: The rules have their own little stories: who may do what, and who may not. Their line says `FAIL: 19/43`. The job ends with `Job failed`, and the second job, the one that builds and seals, never starts. *Why did 220 green tests not notice a wide-open door?* They test the code. The open door was in the rules. "All green" is worth as much as the list of things that were checked. When something new matters, a rule file, a plan, an alarm, it gets its own check on the belt, in front of the seal. (Lab 58)

</details>

3. **The plan wants to build again.** Every week you ask Terraform what it would change, and every week it says `No changes.` Today it says `Plan: 1 to add, 0 to change, 0 to destroy.` You look at the cluster: one node, `Ready`, working as always. **What do you do first?**

<details><summary>One way to answer</summary>

Ask why Terraform can't see the cluster. You find: The drawer `terraform-state` is empty. Somebody has deleted the state, Terraform's notebook of what it has built. *How do you get from `Plan: 1 to add` back to `No changes`?* Put back an old page: the drawer keeps every version. Terraform looks at the world through its notebook: it only checks what's written there. Without it, Terraform plans wrongly and sounds sure. So ask every team about their state: where, who may read it, is there a lock, and a history? (Lab 53)

</details>

4. **The first minute of a trial.** A new version is in the resting house, and 10 of 100 calls go to it. After a minute the counter says `104 answered, 4 refused`. You open the alarm page and wait. One of the four alarms is called `ManyCallsRefused`. **Will it ring?**

<details><summary>One way to answer</summary>

No, these are far too few for it. You find: A trial is small on purpose. Even if the new house refuses every call, that's 10 of 100. The alarm's line is at 20. *So who catches a bad trial?* A person at the numbers, with a line drawn beforehand. An alarm watches all calls, and a trial is a small corner of them. So a release needs a person for a few minutes, and a number agreed beforehand. (Labs 59 and 60)

</details>

5. **A new one: ten minutes inside a news site.** This one isn't from any lab. A news site runs one MCP server that lets its AI helper search the archive. It's one container, built the quick way. Inside there's a shell and the usual tools. The program runs as the administrator. Next to it lies a file with every key the company has: for the archive, for the payment service and for sending mail. In the same network stand the database of the subscribers and five other servers, and inside that network nobody asks who's calling. Tonight an attacker finds a hole in the server's code. **What can the attacker do in the first ten minutes? And which things from your factory would have made those ten minutes boring? Name at least three.**

<details><summary>One way to answer</summary>

**What they find:** a shell to type in, tools to fetch more tools, the rights to change anything in the container, and one file that opens the archive, the payment service and the mail. Then they walk on to the subscribers' database, because no line asks them who they are. **The box (Labs 51 and 52):** no shell and no tools inside, a user without rights, and a box that can't be written to. The hole is still there, and the program's own language can still do a lot. But nothing lies around to help. **The keys (Lab 57):** this server would hold only its own. The payment key isn't in the container, and a database login soon ends by itself. **The lines (Lab 55):** every line asks who's calling, and a rule that allows nothing stands first. The step to the subscribers' database ends with a refusal, or the line drops. **And somebody should notice (Lab 60):** strange calls end badly, and an alarm that says what to do reaches a person. (That's open in our own factory, too: our alarms are shown on a page, and nobody is called yet.)

</details>

## 💬 Explain it to a colleague

6. **A colleague from IT, the one who phoned at the start:** So, once more: what do we have to install?

<details><summary>One way to answer</summary>

Docker, and a few tools, most of which a script fetches. The rest comes with us: one sealed box with its Python and packages, and a plan from which one command builds the cluster. And you can check the seal on the box yourself, with our public key. (Labs 51 to 53)

</details>

7. **Maren Achterberg, deal partner:** You wrote that it runs without you. Then what do you still do?

<details><summary>One way to answer</summary>

It restarts, grows and refuses by rules that I wrote down once. I still start the pipeline, fetch the box and move the switch. And three decisions stay with people: whether a new version is good enough, what to do when an alarm rings, and what's worth an alarm. And somebody starts this one computer in the morning, with one command. (Labs 54, 59 and 60)

</details>

8. **A new engineer in your team:** All the keys are in the vault. And where's the password for the vault?

<details><summary>One way to answer</summary>

There isn't one. A pod doesn't prove what it knows, it proves who it is: it shows its pass from Kubernetes, and the vault asks Kubernetes whether it's real. Then it hands over that server's keys only. You won't find a password in our files. (Lab 57)

</details>

## ⌨️ Commands you used

Always from `~/larkspur-dataroom`. Where you see a gap, such as `<name>`, fill it in yourself.

| Command | What it does |
|---|---|
| `scripts/cluster.sh up` | Builds what's missing, starts our systems outside the cluster, brings fresh certificates and fills the vault. Every morning |
| `export KUBECONFIG=~/.kube/larkspur-eu` | Tells kubectl which cluster is ours, once per terminal |
| `kubectl -n larkspur get pods` | Who is running? |
| `kubectl -n larkspur describe pod <name>` | Why doesn't it run? Read the last lines |
| `kubectl -n larkspur logs deploy/dataroom-blue -c dataroom` | What does the program say? For the other house: `dataroom-green` |
| `scripts/ci.sh` | The whole pipeline, on your computer |
| `scripts/deploy.sh "$(cat reports/image.txt)"` | Puts the newest sealed image into the resting house |
| `scripts/switch.sh` | Who has the visitors now? The house with 0 of 100 is resting |
| `scripts/switch.sh <resting house> 10` | 10 of 100 calls go to the resting house (after Lab 59 that's `blue`). Without a number: all of them |
| `scripts/image.sh check localhost:5005/larkspur@sha256:...` | Is this box ours, and unchanged? |
| `scripts/cluster.sh books` | Copies the logbooks out of the cluster |
| `scripts/cluster.sh down` | Saves the logbooks, then deletes the cluster |

## 🔑 Key words

| Word | Meaning |
|---|---|
| Image, container | The packed box / the box while it's running |
| Digest, tag | The fingerprint of the content / the version on the label |
| Distroless, SBOM | Without shell and tools / the list of all parts |
| Terraform state | The notebook of what has been built. It contains secrets |
| Pod, Deployment, Service | One running copy / how many there should be / the fixed name in front |
| Service mesh, waypoint | Encryption and identity in the building / the switchboard that reads the envelope |
| HPA, KEDA | Changes the number of copies / tells it which number to follow |
| Service account | The name on a pod's pass |
| Blue/green, canary | Two houses, one works / a few real calls go first |
| p95, alert | 95 of 100 calls are faster / rings when a question is true for long enough |

## 🩺 Common errors and their fixes

| You see | Why | Fix |
|---|---|---|
| `The connection to the server localhost:8080 was refused` | This terminal doesn't know which cluster is ours | `export KUBECONFIG=~/.kube/larkspur-eu` (Lab 53) |
| `ImagePullBackOff` | The shelf is asleep, or this fingerprint isn't on it | `docker start c5-registry`. Wrong fingerprint? `scripts/deploy.sh` (Lab 54) |
| `Init:0/2` and nothing happens | The pod is waiting for its keys | `kubectl -n larkspur logs <pod> -c vault-agent-init`, then `scripts/vault_cluster.sh` (Lab 57) |
| `Not ours, or changed` | This image doesn't carry our seal | Build it with `scripts/ci.sh` or `scripts/image.sh ship` (Lab 52) |
| `Both houses have visitors` | The last move isn't finished, so there's no resting house | `scripts/switch.sh green` or `scripts/switch.sh blue` (Lab 59) |
| `<unknown>/4k` in the scaling table | The meter is gone. The copies stay as they are | `kubectl -n monitoring get pods`: is Prometheus running? (Lab 56) |

## 💼 Interview questions

1. **"By which number would you scale an MCP server?"** "By the work it really does. Ours computes little, at most 9 % of one processor, so we count the bytes that models read." (Lab 56)
2. **"How do you give secrets to a server in Kubernetes?"** "Each server gets only its own keys, from a vault: ours needed three of nine. And I ask how long a stolen key would live. Our database logins end after 15 minutes." (Lab 57)
3. **"How do you know that the image in production is yours?"** "The pipeline seals the digest after green tests, and we check the seal before every deployment." (Labs 52 and 58)
4. **"All pods are green, and customers still complain. How can that be?"** "A probe only knows that the program runs, not that it helps. So we try a release on a few real calls first." (Labs 59 and 60)

## 🏭 What you built, lab by lab

| Lab | What you added |
|---|---|
| 51 | The data room in a box of its own |
| 52 | No shell inside, a leaflet and a seal |
| 53 | Terraform: the building from a plan |
| 54 | Kubernetes: a data room that repairs itself |
| 55 | Istio: a switchboard that knows our calls |
| 56 | Copies that follow the reading |
| 57 | Vault: own keys, against a pass |
| 58 | A pipeline that never gets tired |
| 59 | Two houses and a switch |
| 60 | A cockpit, four alarms and the Phase 6 report |

## 📁 Your project folder

| Folder | What is in it |
|---|---|
| `Dockerfile` | The recipe for the image |
| `infra/terraform/` | The plans: cluster, mesh, scaling, vault |
| `infra/k8s/` | base (what we want), overlays/eu (which images), cockpit |
| `infra/grafana/, infra/prometheus/` | Eight instruments, four alarms and their tests |
| `.github/workflows/ci.yml` | The pipeline's checklist |
| `scripts/` | cluster, image, ci, deploy, switch |
| `deal-log/` | 06-deployment.md, the Phase 6 report |

Fell behind, or something got tangled? No stress: [snapshot lab-60 on GitHub](https://github.com/baytalhikmah2026/mcp-enterprise-servers-labs/tree/lab-60).

## 👉 Next: Module 7, Advanced Orchestration & Multi-Agent Patterns

One data room now runs by itself. But so far, every server works alone. In Module 7, they learn to work together. Lab 61 starts with one client and many servers. See you there 👋
