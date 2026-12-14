# 52. Sub-spec: the AI refine says when it was not used

Status: done
Blocked by: 07
Spec: [F131](../F131-engine-programme.md), sub-feature F143
Who: Planner (Fable, max)

## Goal

Write `docs/plans/F143-llm-fallback.md`. `decide/llm_decider.py` is a protected area.

Today `LlmDecider.decide` returns the rules' edit without a word when the run's call cap or
budget is reached, and on any error after one line on stderr that carries the error's text. The
sidecar takes the decider's name (`decider: "llm"`) either way, so a photo edited by the rules
alone cannot be told from one the model refined. The module's docstring says region statistics
are sent; `_prompt` sends the brief, the scene, the global statistics and the rules' own edit
for the frame and for each region, and the thumbnail goes beside it.

## What the sub-spec must settle

1. **How the fallback reaches the sidecar.** The decider tells the pipeline that it fell back,
   and why. Say through what (`decide/base.py`'s contract), and what the sidecar then holds:
   `decider: "rules"`, one line in `notes` in the app's plain words, and the reason in `audit`.
2. **The reason is one of a fixed list:** the call cap, the budget, no key, the library missing,
   the network, a refusal, an answer that could not be read. The error's own text does not go
   into the sidecar: it can hold what was sent.
3. **A capped run:** every photo after the cap says so; the run's summary counts them.
4. **Nothing else changes:** what is sent, when it is sent, the model, the bounds on what the
   model may change, the default (`decider = "rules"`), and the rule that only a thumbnail and
   statistics leave the machine.
5. **The docstring.** It is corrected to what `_prompt` sends. Sending region statistics would
   change what leaves the machine: that is O17, the owner's, and is not built.
6. **Tests against fakes only.** Name the fakes the existing tests use
   (`tests/test_llm_merge.py`, `tests/test_llm_refresh.py`, `tests/test_byokey.py`) and the new
   cases. No test opens a connection.
7. The files ticket 53 may touch.

## Done when

- The seven points are settled.
- Nothing in the design needs a real call, a key, or a change to what is sent.
- `python3 scripts/check_public_repo.py` passes. No git writes.

## Comments

- 2026-12-14: Written: `docs/plans/F143-llm-fallback.md`. It settles the seven points (a table after its Goal says where), replaces ticket 53's list of files, and gives the owner O17's two options and two new decisions. Checked in scratch copies with fakes only, without a key or a connection: 60 tests pass where 51 did, and the request's digest is unchanged.
