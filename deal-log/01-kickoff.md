# Project Larkspur: Phase 1 report

**From:** AI platform engineer
**To:** Maren Achterberg, deal partner, Orrinmoor Advisory
**Status:** Phase 1 (kick-off) delivered

## What is running

| Part | What it does | Where |
|---|---|---|
| Local model | llama3.2:3b on Ollama, on this laptop, cloud features off | `infra/compose/compose.yaml`, profile `ai` |
| Data room server | Five documents as `dataroom://` resources; tools to list, read, describe and annotate them | `larkspur-dataroom` |
| Analyst agent | Asks the model, runs the tools it picks, answers from what they return | `larkspur-agent` |
| Server list | One file that tells every client how to start each server | `infra/mcp/mcp.json` |
| Check-up | Protocol version, tools, resources, refusals in one command | `scripts/check_server.sh` |

## Who may use it

Phase 1: one engineer on one laptop. There is no sign-in or access control yet;
Phase 3 (Module 3) adds who may connect, and Phase 5 (Module 5) adds who may see what.

## How it keeps the rules

1. The analysts reach the data only through the MCP server: the model never opens a file itself.
2. Paths are resolved and checked, so nothing outside the data room can be read.
3. Notes are only added, never overwritten, and stay out of the Git history.
4. No paid AI service sees deal data: the model runs on our own machine.

## First answers (checked against the documents)

- Halvenwick runs two plants: North (Fernbrook, Ohio) and South (Calder Springs, Texas).
- Q3 revenue: Quillon grew 6.1%; Halvenwick fell 1.3%.
- QB-22 needs a drug-delivery device that Quillon does not make; Halvenwick's drug-delivery line
  could supply one. This is the first sign of a reason for the merger.

## Evidence

The check-up, run from a cold start:

    $ scripts/check_server.sh
    ok  answers in protocol 2026-07-28
    ok  lists its tools
    ok  lists its resources
    ok  refuses an unknown tool
    All checks passed for larkspur-dataroom.

The documents the agent read for the QB-22 answer:

    $ uv run larkspur-agent "What does QB-22 need that Quillon does not make, and could Halvenwick help?"
      step 1: read_document {"document": "quillon/research/pipeline"}
      step 1: read_document {"document": "halvenwick/finance/q3-summary"}
      step 1: read_document {"document": "quillon/finance/q3-summary"}

## What we learned

- A small local model picks tools by their names and descriptions. A tool called `run_report`
  led it to invent revenue figures; renamed `document_stats`, it answered correctly every time.
- Always read the agent's steps before trusting its answer.

## Next

Phase 2: more ways for the analysts to work with the data room (prompts, progress, live updates).
