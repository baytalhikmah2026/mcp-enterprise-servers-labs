# Lab 80, Stretch Challenge: 60,000 people and one row 7

One possible half page. Yours may look different, as long as every number has a reason.

```markdown
# Friday, ten o'clock: will it hold?

**We don't know yet.** 200 people who look around are something else than 60,000 who all click at the same second.

**The load.** Until ten o'clock, people reload the page every 5 seconds: 60,000 / 5 = 12,000 calls a second. That's not
a rush at the end of the day, it's the first second. (Our guess for one click: 5 seconds. Please check it with the
numbers from the last big sale.)

**The one pen.** Pages with pictures can be handed out by many copies. The seating plan can't: seat 14 in row 7 exists
once, so everybody who wants to reserve a seat waits for the same book. We load exactly this step, in stages, and look
for the bend. Everything else is a side show.

**Those who can't get in.** They get a number and a page that doesn't bother the seating plan at all: "You're number
18,204, about 25 minutes." Only as many people are let in as the seating plan can carry, minus 30 percent.
A seat is kept for 10 minutes, then it's free again.

**What we need by Wednesday:** the number of clicks from the last sale, and one evening on which we may load the
seating plan, on our own system and with nobody else on it.
```

| In the data room | In the concert hall |
|---|---|
| an agent asks once a minute | a fan clicks every 5 seconds |
| the logbook: one pen for all copies | the seating plan: one for all copies |
| "busy; try again in a few seconds" | a waiting room with a number |
| 30 percent in reserve | 30 percent as well, because of the copy that falls over |

The most important sentence is the first one. "We don't know yet, and here's how we'll find out" is a better answer than a yes that
nobody has measured.

## An extra for people with a quiet computer: a book for each copy

You suspect that the logbook is the narrowest place in our data room? Then prove it. In this run, each copy writes into a book of its own.

**`load/own-books.yaml`**:

```yaml
# Only for a test: every copy writes into a logbook of its own, on its own small disk in memory.
x-own: &own
  environment:
    LARKSPUR_CALLS_PER_MINUTE: "1000000"
    LARKSPUR_RATE_PER_SECOND: "100000"
    LARKSPUR_RATE_BURST: "100000"
    LARKSPUR_AUDIT_DIR: /tmp/audit

services:
  dataroom: *own
  dataroom-2: *own
  dataroom-3: *own
```

In `scripts/stress.sh`, a third case, next to `open)`:

```bash
books)
  files="$files -f load/own-books.yaml"
  trap 'files="-f infra/compose/compose.yaml"; team; echo "the limits are back"' EXIT
  team; sleep 15 ;;
```

```bash
scripts/stress.sh open
scripts/stress.sh books
```

**How to read it:** if the second table goes up clearly further, the shared pen was the narrowest place. If both look alike, it was something else, and on a laptop that's usually the processor. Both are good results. Before, you had a suspicion.

Two things aren't quite fair here, and you should say so: `/tmp` is in memory, so it's faster than any disk. And the crowd, the servers and the judge still share one computer.

**What would three books cost you?** In one book, every line holds the hash of the line before, so nobody can take a line out of the middle without being noticed. With three books, each has a chain of its own, and that's fine. But the order *between* the books is gone. "Who was first, copy 1 or copy 3?" can only be answered by the clock, and clocks differ a little. You'd also have to seal three books in the evening instead of one (Lab 45), and somebody has to notice if one of them is missing.

In the cluster of Module 6, the pods shared one book as well, because they all ran on one node.
