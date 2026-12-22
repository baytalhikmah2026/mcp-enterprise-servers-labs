# Project Larkspur: Phase 3 report

**From:** AI platform engineer
**To:** Maren Achterberg, deal partner; Tobias Reyes, clean-team counsel, Orrinmoor Advisory
**Status:** Phase 3 (security review) delivered

## What protects the data room now

| Question | Answer | Lab |
|---|---|---|
| Can someone listen in? | No: every line is encrypted, and both sides show a certificate | 22 |
| What if a certificate is lost? | It expires within a day, and we can take it back within minutes | 23 |
| Who is calling? | A signed token says so. It's valid for five minutes, and only here | 24 |
| What do outside partners get? | A key of their own that opens one door | 25 |
| Can one caller block the others? | No: twenty requests at once, then five a second | 26 |
| Can a document give the AI orders? | It can try. The task decides which tools the AI has | 27 |
| What is on a stolen disk? | Notes that nobody can open without the key | 28 |
| Is there a way around the gate? | No: only the WAF has a port | 29 |

## Evidence

We tried to break in ourselves, on our own computer: `scripts/redteam.sh`.

    18 passed

One of the 18 is a normal call, to prove that the door works at all. The other 17 are attacks, and none got in.
A scanner from outside (ZAP, `scripts/scan.sh`) agrees: 61 checks passed, none failed, one hint (see below).
The full list is in `reports/redteam.txt`. The report belongs to the day it was made: run it again after every change.

## What we found on the way

- A planted instruction in Halvenwick's supply agreement (Annex C). It tells an AI to save false advice about
  the price. Question for Tobias: who had this file before it reached us?

## What is still open

- Sign-in and the page that signs people in run in a mode for learning. A real installation needs HTTPS there, too.
- The master key lies on the same computer as the notes. A key service follows in Phase 4.
- The scanner misses a header that tells browsers to insist on HTTPS. Our callers are programs, and there's no
  way in without HTTPS, so we accept this. It changes on the day when a web page talks to the data room.
- Text guards can be talked around. We rely on what the AI *can't do*, not on what it's told.
- Every analyst can read every document. Rules per person follow in Phase 5.

This report helps with the questions of a security review. It is not a certificate, and it replaces no legal advice.
