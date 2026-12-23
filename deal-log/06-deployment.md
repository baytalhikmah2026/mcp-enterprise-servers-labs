# Project Larkspur: Phase 6 report

**From:** AI platform engineer
**To:** Maren Achterberg, deal partner; Tobias Reyes, clean-team counsel, Orrinmoor Advisory
**Status:** Phase 6 (a house that runs without us) delivered, for sign-off

## In one sentence

The data room runs in a cluster that repairs itself, grows with the work, is deployed only from images that we have
sealed, and can go back to the version before within seconds.

## What happens when ...

| ... | Then | Lab |
|---|---|---|
| a program crashes | Kubernetes starts a new one in a few seconds; the logbook goes on | 54 |
| somebody breaks into one pod | it can't talk to the others: every line checks who's calling | 55 |
| fifty people come at once | up to four copies, counted by how much text the models read | 56 |
| a server is robbed | it only had its own keys; the finance server has none at all | 57 |
| we change a line of code | a machine tests, builds, lists the parts and seals; one red line stops it | 58 |
| a new version is bad | one in ten visitors notices, and we send them back at once | 59 |
| nobody is looking | four alarms are, and each one says what to do | 60 |

## How to build it again

`scripts/cluster.sh up`, on any computer with our project, our keys and our images. The first time takes a few minutes, because
everything has to be downloaded.

## What one computer can't show

- There is only one node. If this computer stops, everything stops. Real clusters need at least three.
- The logbooks lie on this node. They need a disk that survives it. Until then, `cluster.sh down` copies them out.
- Our deploy script checks the seal, the cluster itself doesn't. Whoever has the key to the cluster can go around it. A real one
  checks at its own door, too.
- The vault is a practice vault: it forgets everything when it stops. A real one is locked, encrypted and backed up.
- Alarms are shown on a page. Nobody is called yet. We need a duty roster before we need a tool for it.

## What we decided, and why

- Keycloak and the databases stay outside the cluster. They keep data for years, and we move one room at a time.
- The pipeline has no key to the cluster. It puts sealed images on the shelf, and we fetch them.
- The numbers never contain a person's name. Who did what stands in the logbook, and only there.

All companies, people and numbers are made up for a training course.
