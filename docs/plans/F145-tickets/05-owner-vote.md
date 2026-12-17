# 05. The vote

Status: wontfix
Closed 2026-12-16 by ticket 01's no-go.
Blocked by: 04
Spec: [F145](../F145-repair-where-it-fails.md)
Who: the owner

## What waits

1. The gallery of ticket 04, today against the repair. A yes is `fault_repair = true` under `[run]` in
   `configs/defaults.toml`.
2. If yes: F132's `fault_check` stays as a setting that is off, or is taken out.

Score the gallery with `scripts/blindtest.py --score results.csv`.

## Done when

- Each row has a vote or a "not now", written under Comments with the date.
- A default that changes is changed in its own commit, and the pins are made again once.

## Comments
