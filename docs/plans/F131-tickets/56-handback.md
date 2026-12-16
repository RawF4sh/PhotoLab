# 56. The evidence, handed back

Status: done
Blocked by: 11, 16, 17, 23, 28, 33, 36, 40, 43, 46, 47, 50, 54, 55
Spec: [F131](../F131-engine-programme.md), sub-feature F144
Who: the session, with a Tweaker (Haiku, low) for the doc sync and a Checker (Opus, high) for the privacy check

## Goal

One page from which the owner can decide everything this programme left open, and one commit
block. The list above is the last ticket of each sub-feature. One that ended as `wontfix` or `blocked`
counts as closed here.

## Steps

1. Write `out-engine/HANDBACK.md` (private):
   - per sub-feature: what was built, what was measured and not built, each number against its
     baseline, and where its files are;
   - the sheets and galleries, in the order the owner should vote on them (ticket 57), with the
     Checkers' tallies;
   - every row of "Decisions for the owner" with its evidence filled in;
   - every decision taken without the owner, with its reversal;
   - what was rolled back or marked `blocked`, and why.
2. The spec: the Result of every sub-feature, counts and medians only.
3. `docs/FEATURE_PLAN.md`: one row each for F131 to F144 in the status table, and the rows of the
   two decision tables. The session writes the exact lines; a Tweaker puts them in.
4. `CHANGELOG.md`, the settings' descriptions and the docs of every setting that was added: a
   Tweaker, from an exact list.
5. The closing checks once more on the final tree: both suites, the smoke run, the full pins
   (0 changed for every default export), the tone gate with the defaults (0 and 0).
6. A Checker's privacy check before the commit block: `python3 scripts/check_public_repo.py`,
   and, because that reads tracked files only, a search of every new and changed file for a
   home-folder path, a photo's file name, an author's name or a web file name.
7. The commit block, one, for the owner to paste. No git write is made by the run.

## Proving command

```
PYTHONPATH=src python3 tests/run_all.py
PYTHONPATH=src .venv/bin/python tests/run_all.py
autoedit run ./test-corpus ./out --backend stub
PYTHONPATH=src python3 scripts/tone_report.py curated-dolomites-summer-2026/selected_raw --render --fail-on-regression
python3 scripts/check_public_repo.py
```

and the full check of `out-engine/pins/README.md`.

## Done when

- The handback exists and every open decision in it has its evidence and its one-line change.
- The five commands pass and the full pins read 0 changed.
- The privacy check found nothing, or what it found was removed.
- The owner has one commit block. Nothing was committed, pushed, downloaded or installed, and no
  default changed.

## Comments

- 2026-12-15: Handback written (out-engine/HANDBACK.md): per-feature results, votes, O1-O24 with evidence and one-line changes, decisions taken without the owner, rollbacks, follow-ups. Checks on the final checkout: suites system 1727 passed / 6 skipped, .venv 1733 passed, 0 failed; py_compile 3.11 of every changed .py OK; smoke 2 sidecars + run.json; tone gate (curated dolomites RAW) 0 darker, 0 into clipping, 0 hard, 0 errors. Full pins (tree final = the checkout's src and scripts): stub 8 sets and SAM 3 dolomites-12, night, dolomites-raw all same file, 0 changed, 0 missing. Auto auto-6 changed 6/6 against the tree-base pin; ticket 38 showed neutral [fit] gives tree base, so the change is the packaged [fit] keys and F139's limit (Auto unreleased; Simple pins unchanged). Re-pinned from the final run (old pin kept as auto-6.base.json); a second run matched 6/6. Privacy grep over all 54 changed and new files: nothing; check_public_repo PASS. No git writes, downloads or installs; no default changed.
