# Early signals: protocol

Written and committed before the NCSC list was read and before the new route existed. Only the IBM case (NCSC-2026-0597) was
known at this point; it is reported apart and counts in no total. Assignment: Project SIL, 25 December 2026.

## Question

Does Discovery see relevant public information before NCSC-NL publishes about it, and does a change to its first step help?
NCSC-NL is a point of comparison. It is never a source for the first signal.

## What is compared

Simulated runs at 00:00 and 12:00 UTC, each with a window of twelve hours, from 11 up to and including 24 December 2026.
All arms read the same public history: the commits of `CVEProject/cvelistV5`, as they stood at the time of the run.

- **old**: engine `ffd67e1` with the app at `e1d5440`. It reads the last entry of the CVE Program's own update list and
  follows the first two new identifiers in it (`newest_identifiers`, `NEWEST_FOLLOWED = 2`).
- **new**: lists the commits of the window (at most 2 requests), reads at most 12 of them, the ones with most new identifiers
  first and then the newest. Records with the same assigner and the same address (the reference tagged `vendor-advisory`,
  otherwise the first reference) are one **publication**. It follows two publications, one record each, in this fixed order:
  the assigner writes about its own product; the maker's own CVSS says critical (9.0 or higher), over the network and without
  a login; most records; newest. Within a publication the record with the highest base score is followed.
- **hash**: the same reading as new, but two publications by SHA-256 of `run time|publication`. This shows what chance gives.

The NVD and GitHub steps of Discovery cannot be replayed from history and are left out of every arm.

## Cases

Every NCSC-NL advisory whose first version is dated from 11 up to and including 24 December 2026. The date of that first
version counts. Without a time of day, only a run on an earlier date counts as earlier.

## Counted per advisory

1. **available**: one of its CVE numbers stood in the CVE list before that moment;
2. **seen**: an earlier run of the arm had read one of its records;
3. **followed**: an earlier run of the arm had chosen one of its records for further research.

Also: requests per run, followed publications that no NCSC advisory in the period names (not called false: NCSC selects for
the Netherlands), advisories without any CVE number, and advisories that were never available (missed by every arm).

## Decision, fixed beforehand

The new first step is kept when it has **seen** more advisories than old, and **followed** at least as many as old and as
hash. If only the first holds, the reading is kept and the order is reported as not better than chance.
There is one round. The order is not adjusted to the outcome.

## What this cannot show

This is a reconstruction. It shows what a run could have read, not that SIL signalled anything early. That takes the
prospective part: from the merge of this change, each run stamps the moment it first reads a publication in its append-only journal, and
`sil_early.py` compares those moments afterwards with the first version of NCSC advisories. No claim of being earlier is
made before at least 30 NCSC advisories have passed in that way.
