# Project Larkspur: Phase 8 report

**From:** AI platform engineer
**To:** Maren Achterberg, deal partner; Tobias Reyes, clean-team counsel, Orrinmoor Advisory
**Status:** Phase 8 (sealed work, and speed) delivered, for sign-off

## In one sentence

The two customer lists can be compared without anybody seeing them, the data room survives the loss of a copy, and we know from
measurements how many agents it carries.

## Sealed work

| What | What it does | What it doesn't do |
|---|---|---|
| Sealed desk (Lab 73) | compares the lists of both companies and gives out five numbers | show a name, or a number about fewer than three customers |
| Pass (Labs 71, 72) | the lists open only for a program whose fingerprint we have agreed to | say that the program is good; it says that it's the one we've read |

**Practice only:** our chip and our sealed room are made of software. They show the way everything works, and they don't protect the
memory from whoever runs the computer. Real customer lists need the real hardware.

## Speed, measured on an ordinary computer with 8 processor cores

| What | Result |
|---|---|
| One call through all guards: WAF, balancer, token, judge, logbook | about 60 ms |
| First word of the AI, question after three documents it has read before | 1.2 seconds |
| The same with documents it has never seen | 35 seconds |
| Three copies under load: last step within our line (P95 below 1 second, nothing wrong) | 10 agents, 4.5 calls a second |
| One copy stops while everybody is working | at a calm pace, no call is lost; in a full crowd, some fail for a few seconds |

The guards aren't what people are waiting for. The model is.

## Ten thousand agents

Calculated from the measurement above, not measured, with 30 percent in reserve.

| Each agent asks | Calls a second | Copies |
|---|---|---|
| once a minute | 167 | 159 |
| every ten seconds | 1,000 | 953 |

The calculation leaves out the shared logbook, the databases, the AI model and the sign-in office. Each has a limit of its own, and
each would have to be measured before anybody signs a contract for ten thousand.

## What we recommend

1. Three copies from now on. It costs little, and an update can happen during the day.
2. A logbook for each copy before there are more than three. Today they share one, and wait for each other.
3. No graphics card yet. First decide which questions people really ask, then measure again.

All companies, people and numbers are made up for a training course.
