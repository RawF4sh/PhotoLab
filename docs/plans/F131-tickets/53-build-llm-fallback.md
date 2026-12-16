# 53. Build the fallback record, against fakes

Status: done
Blocked by: 52
Spec: [F143 sub-spec](../F143-llm-fallback.md) (written by ticket 52), programme [F131](../F131-engine-programme.md)
Who: Builder (Sonnet, medium)

## What to build

What the sub-spec says, and nothing it does not say: when the AI refine falls back to the rules,
the photo's sidecar says `decider: "rules"`, holds one note and one reason from the fixed list;
the run's summary counts the photos. The docstring of `decide/llm_decider.py` says what is sent.

What is sent, when, and to which model does not change by a byte.

## Files

`src/autoedit/decide/llm_decider.py`, `src/autoedit/decide/base.py`, `src/autoedit/pipeline.py`
(one note and the decider's name), `src/autoedit/emit.py` or `batch.py` (the count in the run's
summary, wherever the sub-spec puts it), `tests/test_llm_merge.py`, `tests/test_llm_refresh.py`,
`tests/test_byokey.py`, `CHANGELOG.md`.

Not beside tickets that edit `pipeline.py`.

## Proving command

`PYTHONPATH=src python3 -m pytest tests/test_llm_merge.py tests/test_llm_refresh.py tests/test_byokey.py tests/test_pipeline.py -q`

## Done when

- Tests, all with fakes: a client that raises leaves `decider: "rules"`, the note and the
  reason; a run past its cap does the same for every later photo and counts them; a client that
  answers leaves `decider: "llm"` and no such note; the request a fake receives is byte for byte
  the request it received before this change; no reason holds text from the error.
- No test opens a connection, and none needs a key.
- The quick pins read 0 changed (the default decider is the rules).
- `PYTHONPATH=src python3 tests/run_all.py` and `PYTHONPATH=src .venv/bin/python tests/run_all.py`
  are green and the tests stay pytest-collectable; the changed files compile under Python 3.11.
- `autoedit run ./test-corpus ./out --backend stub` completes, with images byte-identical to
  before.
- `python3 scripts/check_public_repo.py` passes. CHANGELOG updated.
- No git writes: the owner gets a commit block. A Checker reviews the diff in ticket 54.

## Comments

- 2026-12-14: Built from docs/plans/F143-llm-fallback.md: DecisionContext.fallback with nine reasons, the sidecar's decider rules and audit.llm_fallback, run.json's count, adjust.py's one condition; 9 tests. The request is unchanged (its digest pin passes on both trees). Default smoke: images byte-identical; sidecars differ only in audit.config_digest.
