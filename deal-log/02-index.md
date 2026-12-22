# Project Larkspur: Phase 2 report

**From:** AI platform engineer
**To:** Maren Achterberg, deal partner, Orrinmoor Advisory
**Status:** Phase 2 (document index) delivered

## What the analysts gained

| Need | What the data room does now |
|---|---|
| Ask the same approved question every time | Two prompts: a diligence question and a compliance review |
| Find a document without knowing its name | Suggestions while typing, an index per section, search in every document |
| Compare the companies' figures | `key_figures` works out the changes; the model no longer does the arithmetic |
| Work with long documents | Documents come in parts, search hits in pages |
| Know when something changes | Subscriptions announce new and changed documents |

## Who may use it

Still one engineer on one laptop. Phase 3 adds a network address, sign-in and encryption.

## Evidence

The automated tests, run before this report:

    $ uv run pytest -q
    23 passed

## First finding

The recall that cost Halvenwick revenue in Q3 goes back to one part. The maintenance log shows
pressure valve batch HV-0417 stuck on 4 August 2026, taken out of stock on 5 August,
and pump assembly restarted on 11 August with batch HV-0422.
Question for the next meeting: which customers received pumps with batch HV-0417?

## What we learned

- Giving the model fewer tools makes it choose better. The agent now has its own list.
- A search result page or a word count is evidence. A sentence from the model is not, until we check it.
- Old tools need a goodbye date: `document_stats` leaves in version 0.3.0.

## Next

Phase 3: the data room moves from this laptop's standard input to a secure network address.
