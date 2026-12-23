# Project Larkspur: Phase 7 report

**From:** AI platform engineer
**To:** Maren Achterberg, deal partner; Tobias Reyes, clean-team counsel, Orrinmoor Advisory
**Status:** Phase 7 (a team that works together) delivered, for sign-off

## In one sentence

An analyst follows a recalled batch through four systems on its own, writes down what it found and what it didn't, and stops in
front of the one step that can't be undone: there, a person decides.

## Who does what

| Part | Its job | What it can't do | Lab |
|---|---|---|---|
| Catalogue | knows every tool, by its full name | let two tools share a name | 61, 65 |
| Chain | hands checked facts from one server to the next | pass on a longer text; a very short order would still fit through | 62 |
| Router | finds the right desk for a question | be sure: a question that fits nowhere can still land at a desk | 63 |
| Memory | keeps facts between two days, per person | save text that looks like an order, an e-mail address, a phone or an account number | 64 |
| Numbers desk | answers questions about figures | open a document, or call another desk | 67 |
| Planner | writes the steps down first | run a plan that the check has refused | 68 |
| Doorbell | says that something is ready | say what's in it | 69 |
| Analyst | brings the parts together for a recall | send anything without a yes | 70 |

The memory looks for patterns. A person's name, or an order in unusual words, can still get in. So nothing in it counts as a fact:
the databases have the last word.

## What needs a person

- Every letter or document that leaves the house. One yes sends one thing, once. The analyst's letter goes straight to the outbox,
  without the policy judge of the data room, so whoever starts the analyst has to be somebody who may send letters.
- The questions for a supplier. A model writes them, and a person reads them before they go out.
- Every line under "Not known" in a report. The analyst names the gap, and somebody has to close it.

## What can go wrong, and what we do about it

The names are from the OWASP Top 10 for Agentic Applications 2026.

| Risk | Our answer |
|---|---|
| ASI01 Agent Goal Hijack | facts travel in fixed forms, and a plan is checked before it runs |
| ASI02 Tool Misuse and Exploitation | a list of allowed tools, and a yes for what can't be undone |
| ASI03 Identity and Privilege Abuse | each agent has its own name, and a key for one door |
| ASI06 Memory & Context Poisoning | memories are checked when saved, belong to somebody, and run out |
| ASI07 Insecure Inter-Agent Communication | certificates, tokens and signed messages |
| ASI08 Cascading Failures | a missing server is a gap in the report, and every loop has an end |
| ASI09 Human-Agent Trust Exploitation | the question names what, to whom, and what follows |
| ASI10 Rogue Agents | nobody calls a third agent, and `scripts/policy.sh pause` stops them all |

## What a small model can't do

It mixes up numbers, and it sounds sure when it's wrong. So our numbers never pass through it. It writes questions, and code throws
them away if they contain a number that isn't ours, or the name of another company that we know of. A wrong word can still get
through.

## For the records

`scripts/audit.py show --run <number>` prints one investigation from the first step to the last, from all logbooks. That helps
with the records that DORA asks for. It doesn't make us compliant by itself.

All companies, people and numbers are made up for a training course.
