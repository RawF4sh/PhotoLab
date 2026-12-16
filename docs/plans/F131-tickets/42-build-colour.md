# 42. Build the colour remedy

Status: wontfix
Blocked by: 41
Spec: [F139 sub-spec](../F139-colour.md) (written by ticket 41, if an arm passes), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, high)

## Triage

Ticket 41 sets this to `ready-for-agent` when an arm reaches its bar, and to `wontfix`
otherwise.

## What to build

What the sub-spec says, and nothing it does not say. The change reaches Auto's own goals only,
behind keys in `auto.toml` whose neutral values are today's fit.

## Files

`src/autoedit/edit/style_target.py`, `src/autoedit/configs/auto.toml`, `src/autoedit/styles.py`,
`tests/test_style_target.py`. Only if the sub-spec chose a new op: `src/autoedit/edit/ops.py`,
`tests/test_ops.py`, and the op's bounds where the other ops have theirs.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_style_target.py tests/test_ops.py tests/test_styles.py -q`,
then the replay of the 97 into `out-engine/colour/built`.

## Done when

- The sub-spec's tests pass. A new op has a math test, is bounded, is gated on a non-zero amount,
  and `apply_ops({})` is still the identity.
- With the keys neutral: Auto's pins read 0 changed. Simple's quick pins read 0 changed with the
  packaged values.
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block.

## Comments

- 2026-12-14: Ticket 41: no colour arm reaches 30 % of the way on the frame (out-engine/colour/RESULT.md); nothing to build.
