# F143 sub-spec. The AI refine says when it was not used

Status: written 2026-12-14 by ticket 52 of [F131](F131-engine-programme.md), finding G11. Ticket 53
builds it, ticket 54 reviews the diff. Size S.

`decide/llm_decider.py` is a protected area (rule 10 of the programme). Ticket 53 builds what this
page says and nothing it does not say.

One thing has three names. The programme says "the AI refine". The app says **Cloud refine**
(`configs/settings.toml`), and so does the note this feature writes. The code says the LLM decider.

## Goal

A run with `decider = "llm"` leaves a photo to the rules in four ways, and the sidecar explains
none of them. Read from the tree of this date with stand-in clients (no call was made):

| The run asked for cloud refine and | `decider` in the sidecar | `model` | What says that the rules decided |
|---|---|---|---|
| sending was not allowed (no `--allow-cloud`) | `rules` | the model's name | one line on stderr, once per process |
| there is no key | `rules` | the model's name | one line on stderr, once per process |
| the run's call cap or spending limit is reached | `llm` | the model's name | nothing |
| the call fails, the model declines, or its answer cannot be read | `llm` | the model's name | one line on stderr, with the error's text |
| the model answers | `llm` | the model's name | – |

A photo the rules decided alone cannot be told from one the model refined, and a sidecar can name
a model that never saw the photo.

After this feature:

| Field of the sidecar | The model decided | The rules decided |
|---|---|---|
| `decider` | `"llm"` | `"rules"` |
| `model` | the model's name | `null` |
| `notes` | no new line | one new line, the first: `cloud refine: not used, <why>; the rules decided this photo` |
| `audit.llm_fallback` | absent | one word of a fixed list of nine |
| `audit.run_config` | what the run asked for | what the run asked for: `decider: "llm"` and the model's name |

- `run.json` of a run that asked for cloud refine counts the photos the rules decided, by reason,
  and the run prints one line.
- The docstring of `decide/llm_decider.py` says what is sent. Today it says that region statistics
  are sent. They are not.
- What is sent to the cloud model, when, and to which model does not change by a byte.
- A run that does not ask for cloud refine, which is the default, writes the same pixels, the same
  sidecars and the same `run.json` as before. It gets no new field, no new note and no new key.

Where ticket 52's seven points are settled:

| Point of ticket 52 | Where |
|---|---|
| 1. How the fallback reaches the sidecar | Sections 1, 4 and 5; the table above |
| 2. A fixed list of reasons, and never the error's text | Section 2; `_reason` in section 3; D7 |
| 3. A capped run says so on every later photo, and the summary counts them | Sections 3 and 6 |
| 4. Nothing else changes | "Left alone" in section 3; "Why the default cannot have changed" |
| 5. The docstring; region statistics are O17 | The first hunk of section 3; "For the owner" |
| 6. Tests against fakes only | "Tests" |
| 7. The files ticket 53 may touch | "Files" |

## What ran before this spec

All of it ran in scratch copies of `src/` and `tests/`, with stand-in clients, without a key and
without a connection. Nothing in the checkout was changed.

- The design of this page was applied to a copy: seven source files, nine new tests. The diffs and
  the tests below are that copy's, taken by a script, and were applied once more from this page to
  a fresh copy of the checkout.
- `test_llm_merge.py`, `test_llm_refresh.py`, `test_byokey.py`, `test_pipeline.py` and
  `test_adjust.py` together: 51 tests passed before the change and 60 after it, under `python3` and
  under `.venv/bin/python` with `tests/run_all.py`, and under pytest.
- On the unchanged source two of the nine new tests pass (the request pin and the guard's own
  test) and seven fail. On the changed source all nine pass. The two lines of the retry branch in
  `pipeline.py` and the condition in `adjust.py` were each taken out once: the test written for
  them failed.
- The request. `test_the_request_is_what_it_was` passes on the unchanged source, on the changed
  source and on the programme's frozen tree `out-engine/tree/base`. A second digest, over the whole
  request with the thumbnail replaced by its shape and a digest of its pixels, was equal before and
  after the change under both interpreters.
- Ten more test files that use stand-in deciders or render through the pipeline (`test_marks.py`,
  `test_night_sky.py`, `test_bw.py`, `test_grain.py`, `test_lut.py`, `test_consistency.py`,
  `test_exact_colour.py`, `test_recipe.py`, `test_wb_stats.py`, `test_local_translator.py`):
  179 passed and 0 failed against the changed copy.
- Two synthetic photos through `autoedit run --backend stub`, once from the unchanged copy and once
  from the changed one: 5 files, 0 changed (pictures byte for byte; the sidecars and `run.json`
  apart from their timings and the output folder's name).
- The same two photos with `--decider llm`, once without consent and once with consent and no key:
  both sidecars say `decider: "rules"`, `model: null`, the note and the reason; `run.json` holds
  `{"photos": 2, "reasons": {...}}`; the line is printed; the pictures are byte for byte those of
  the rules run.
- The stored runs (rule 12 of the programme). Of 22,059 readable files named `*.autoedit.json`
  under `out-webloop/`, `out-loop/` and `out-engine/`, none says `decider: "llm"`. Six come from a
  run that asked for the LLM, all six with `allow_cloud` off, and each says `decider: "rules"`. So
  no stored sidecar changes its meaning.
- The app shows the first twelve notes of a sidecar and sums up the rest
  (`web/service.py::why_lines`). Of 668 sidecars under `out-engine/` and `out-loop/` on this date,
  5 have twelve notes or more; the median is 6.
- The error classes of the SDK were read from the installed copy (0.96.0), not from memory:
  `APIConnectionError`, `APITimeoutError` under it, and `APIStatusError` with `status_code`, under
  which are `AuthenticationError`, `PermissionDeniedError` and `RateLimitError`.

## Decisions

### For the owner

Listed, not taken. The first row is in the programme's table. The other two were found here; the
session adds them to that table, which ends at O20 (this ticket may write two files).

| | Decision | In an unattended run | Evidence the run leaves | The change, if yes |
|---|---|---|---|---|
| O17 | Send each region's statistics to the cloud model. It changes what leaves the machine | Not built. The docstring says what is sent | The two options below | A ticket of its own, after the owner's yes |
| new | A photo that fell back after the run started does not get the offline reading of the prompt | As today, so that this feature changes no pixel | The measurement below | One condition in `pipeline.py` |
| new | The texts the user reads say "a small thumbnail + image stats". The request also holds the prompt's text and the regions' names | Wording unchanged | The list below | One clause in five places |

**O17, the two options.**

- **A, today, kept.** For each region the model gets its name and the rules' edit for it. The only
  measurements it gets are those of the whole frame (the 54 fields of `GlobalStatsModel`), beside
  the thumbnail.
- **B.** The text also carries each region's `RegionStatsModel`: 21 numbers per region (brightness,
  saturation, clipping low and high, coverage, and sixteen per-channel clipping figures), or the
  first five only. More numbers about the photo leave the machine, and they hang on region names,
  which under SAM 3 are the user's own words. Every photo costs more input tokens on the owner's
  key. It needs one line in `_prompt`, a new request pin, new words in the disclosure and a
  comparison that shows a better edit. That comparison needs real calls, which are O18, so nothing
  in this programme can show that B is worth what it sends.

Recommended: A, until a real comparison is allowed.

**The prompt on a fallback.** `pipeline.py` reads the prompt offline (the `look intent` note) only
when the decider's name is not `llm`. A run without consent or key therefore reads it. A photo that
falls back later (a cap, a failed call) does not: the model has not read the prompt and nothing
else does. Measured on a synthetic photo with a prompt of three look words: the run without a key
equals a rules run with the same prompt, pixel for pixel, and carries the `look intent` note; the
photo whose call failed differs from both (largest difference 0.016 of full scale, about four
levels of 255) and carries no such note. Without a prompt all three are equal. It stays as today.
The change would be `if cfg.prompt and (self.decider.name != "llm" or ctx.fallback):`, with a test
that a failed call and a missing key then give the same picture. Recommended: yes.

**The words of the disclosure.** `decide.DISCLOSURE`, the README ("Privacy / cloud") and three
help texts of `configs/settings.toml` say that a small thumbnail and image statistics ("numbers")
are sent. The request also holds the brief, which includes the text the user typed as the prompt,
the scene's name, the regions' names (under SAM 3 the user's own words for things) and the rules'
edit. The docstring says so from now on. The texts a user reads are the owner's wording and are not
changed here. Recommended: yes, one clause in each.

### Taken without the owner

| | Decision | Why | To reverse |
|---|---|---|---|
| D1 | Nine reasons, where ticket 52 names seven. Added: `no_consent` and `error` | Both exist in the code today. Missing consent is the other way `make_decider` hands a run to the rules. A rate limit, a server error or a bug is none of the seven, and would be filed under a wrong one | Delete the two keys. `make_decider` then passes `"no_key"` twice and `_reason` ends in `"network"` |
| D2 | The fallbacks at the start (no consent, no key) are recorded too | They are the common case, and a missing key is found only there. It also ends sidecars that say `rules` and name a model | `make_decider` returns `RulesDecider()` again, twice |
| D3 | `model` is `null` on a photo the rules decided | No model saw the photo. The model the run asked for stays in `audit.run_config.llm_model` | Drop `and not ctx.fallback` from the `model=` argument |
| D4 | A key the provider rejects (HTTP 401 or 403) is `no_key` | "there is no working key" is what the user has to fix | Delete two lines of `_reason`; it becomes `error` |
| D5 | A re-render is refused only when it would replace the model's edit with the rules' edit (section 7) | With a true `decider`, the rule of today would refuse a photo the rules decided as soon as the model answers, after a billed call | Delete the added condition in `adjust.py` |
| D6 | The count is a key of `run.json` and one printed line, on runs that asked for cloud refine only | A default run's `run.json` must not change. Read back from the sidecars, as the reveal summary is, so a resumed run counts its earlier photos | Delete the block and the two lines in `batch.py` |
| D7 | Only a word of the fixed list reaches the sidecar, whatever a decider wrote | The pipeline is where the sidecar is made. A decider that wrote an error's text would otherwise store it | Delete the `why = ...` line and use `ctx.fallback` |
| D8 | The request is pinned by a digest in a test | Ticket 53 asks for a test that the request is byte for byte what it was. From then on a new statistic or op, which is new data for the cloud model, fails a test until someone replaces the digest on purpose | Delete `test_the_request_is_what_it_was` |
| D9 | The line on stderr stays, with the error's text | It is not stored. The sidecar gets the fixed word | – |
| D10 | The list of files is wider than ticket 53's | D2 needs `decide/rules_decider.py` and `decide/__init__.py`; D5 needs `adjust.py`. `emit.py` needs nothing | – |
| D11 | The note is the first of the sidecar's notes | It says who decided the photo. The app shows the first twelve notes and sums up the rest, so a last line could go unseen | `append` in place of `insert(0, ...)` |

## Design

Each diff below was made against the tree of 2026-12-14 and applies to it with `patch -p1`. Where a
file has moved since, the context lines of a hunk say where the change goes; the line numbers in
the hunk headers may be off, most of all in `pipeline.py`.

### 1. The contract: `decide/base.py`

The decider tells the pipeline through the context it is handed: `DecisionContext.fallback`, empty
unless the rules' edit was returned in place of cloud refine. `decide()` keeps returning two
values. A third value would break every stand-in decider of the tests (seven test files have one)
and `teach.NoEdit`. A context is made per photo, so the field is shared by nothing.

```diff
--- a/src/autoedit/decide/base.py
+++ b/src/autoedit/decide/base.py
@@ -11,7 +11,24 @@
 from ..looks import LookSet
 from ..rules import RuleSet
 
+# Why the rules' edit was returned when cloud refine was asked for (F143). A decider writes one of
+# these keys to `DecisionContext.fallback`; the pipeline copies it to the sidecar (`decider: "rules"`,
+# one note, `audit.llm_fallback`) and the run's summary counts it. The value is the note's wording,
+# in the words of the app's settings. A key is a fixed word: the text of an error never goes here,
+# because it can hold what was sent.
+FALLBACK_REASONS = {
+    "no_consent": "sending to the cloud was not allowed",
+    "no_key": "there is no working key for the cloud model",
+    "no_library": "the anthropic package is not installed",
+    "call_cap": "the run's limit of cloud calls was reached",
+    "budget": "the run's spending limit was reached",
+    "network": "the cloud model could not be reached",
+    "refused": "the cloud model declined",
+    "unreadable": "the cloud model's answer could not be read",
+    "error": "the request failed",
+}
 
+
 @dataclass
 class DecisionContext:
     scene: str
@@ -25,11 +42,16 @@
     brief: str | None = None  # style brief + user --prompt, for the LLM path
     thumb: np.ndarray | None = None  # small RGB proxy for the LLM path
     extra: dict = field(default_factory=dict)
+    # Set by the decider: a key of FALLBACK_REASONS when cloud refine was asked for and the rules'
+    # edit was returned instead (F143).
+    fallback: str = ""
 
 
 class Decider(Protocol):
     name: str
 
     def decide(self, ctx: DecisionContext) -> tuple[Settings, dict[str, Settings]]:
-        """Return (global_settings, {concept_name: settings})."""
+        """Return (global_settings, {concept_name: settings}). When cloud refine was asked for and the
+        rules' edit is returned instead, the decider says why in `ctx.fallback` (a key of
+        FALLBACK_REASONS)."""
         ...
```

### 2. The reasons

| Key | When | Was a request sent | The words of the note |
|---|---|---|---|
| `no_consent` | The decider was built without `--allow-cloud` or `AUTOEDIT_ALLOW_CLOUD` | no | sending to the cloud was not allowed |
| `no_key` | The decider was built without a key, or the provider answered 401 or 403 | no, or yes | there is no working key for the cloud model |
| `no_library` | `anthropic` cannot be imported | no | the anthropic package is not installed |
| `call_cap` | `llm_max_calls` is reached | no | the run's limit of cloud calls was reached |
| `budget` | `llm_budget_usd` is reached | no | the run's spending limit was reached |
| `network` | An `OSError` (a `ConnectionError` and a `TimeoutError` are one) or the SDK's `APIConnectionError` (its `APITimeoutError` is one) | tried; no answer came back | the cloud model could not be reached |
| `refused` | The answer's `stop_reason` is `refusal` | yes, and it is counted and costed | the cloud model declined |
| `unreadable` | The answer has no `tool_use` block, or its input cannot be read | yes, and it is counted and costed | the cloud model's answer could not be read |
| `error` | Anything else: a rate limit, a server error, a wrong model name, a bug | sometimes | the request failed |

The reason is read from the error's class and its HTTP status. The error's text is never read and
never stored: a provider's message can quote the request. The SDK is an optional import, so its
classes are known by name; the names are checked along the error's class hierarchy.

### 3. The decider: `decide/llm_decider.py` (protected)

```diff
--- a/src/autoedit/decide/llm_decider.py
+++ b/src/autoedit/decide/llm_decider.py
@@ -3,10 +3,18 @@
 Default mode is **refine**: the rules compute a baseline, the LLM returns *bounded deltas*
 per region, we add them and re-clamp to op bounds. This is far more consistent and cheaper
 to reason about than free 'propose'. Everything degrades safely to the rules baseline:
-missing `anthropic`, no API key, budget/call cap exceeded, or any error → rules output.
+missing `anthropic`, no API key, budget/call cap exceeded, or any error → rules output, and
+`ctx.fallback` says which (a key of `base.FALLBACK_REASONS`), so the sidecar can say that the
+rules decided the photo.
 
-The image never leaves as full-res: only a small thumbnail + region stats + the baseline
-are sent. Off by default (cfg.decider == "llm" to enable).
+What `decide` sends for a photo, in one request: the text `_prompt` builds, the tool definition
+and a small thumbnail. The text holds the brief (the Style's brief and the user's prompt), the
+scene's name, the global statistics (every field of `GlobalStatsModel`: measurements of the whole
+frame, among them its sky, subject, snow and water figures, and the ISO and exposure read from
+EXIF) and the rules' own edit for the frame and for each region (the region's name with its op
+values). The tool definition names the ops and those regions. Not sent: the per-region statistics
+(`ctx.region_stats`), the file's name, its other metadata, the full-size picture. `translate`
+sends text only. Off by default (cfg.decider == "llm" to enable).
 """
 
 from __future__ import annotations
@@ -79,6 +87,29 @@
 
 def _delta_limit(op: str) -> float:
     return _DELTA.get(op, _DELTA_DEFAULT)
+
+
+class _Fallback(RuntimeError):
+    """An answer that cannot be used. `reason` is a key of base.FALLBACK_REASONS."""
+
+    def __init__(self, reason: str, text: str):
+        super().__init__(text)
+        self.reason = reason
+
+
+def _reason(e: Exception) -> str:
+    """Why the rules' edit is returned after `e`: a key of base.FALLBACK_REASONS. It reads the
+    error's class and HTTP status, never its text: the text can hold what was sent."""
+    if isinstance(e, _Fallback):
+        return e.reason
+    if isinstance(e, ImportError):
+        return "no_library"
+    # The SDK is an optional import, so its error classes are known here by name only.
+    if isinstance(e, OSError) or any(c.__name__ == "APIConnectionError" for c in type(e).__mro__):
+        return "network"       # no answer came back: connection, DNS, TLS, timeout
+    if getattr(e, "status_code", None) in (401, 403):
+        return "no_key"        # the provider did not accept the key
+    return "error"
 
 
 class LlmDecider:
@@ -102,24 +133,30 @@
 
     def decide(self, ctx: DecisionContext) -> tuple[Settings, dict[str, Settings]]:
         g, regions = self._base.decide(ctx)  # always have a safe baseline
-        if self._capped():
+        ctx.fallback = self._cap_reason()
+        if ctx.fallback:
             return g, regions
         try:
             proposal = self._call_llm(ctx, g, regions)
         except Exception as e:
+            ctx.fallback = _reason(e)       # a fixed word for the sidecar; the text stays on stderr
             print(f"llm decider fell back to rules: {e}", file=sys.stderr)
             return g, regions
         return self._merge(g, regions, proposal)
 
     # ── internals ────────────────────────────────────────────────────────────
 
-    def _capped(self) -> bool:
+    def _cap_reason(self) -> str:
+        """The cap that keeps the run from calling again, call_cap or budget, or an empty string."""
         if self.max_calls and self.calls >= self.max_calls:
-            return True
+            return "call_cap"
         if self.budget_usd and self.spent >= self.budget_usd:
-            return True
-        return False
+            return "budget"
+        return ""
 
+    def _capped(self) -> bool:
+        return bool(self._cap_reason())
+
     def _client_or_none(self):
         if self._client is not None:
             return self._client
@@ -148,11 +185,14 @@
         self.calls += 1
         self.spent += self._cost(msg)
         if getattr(msg, "stop_reason", None) == "refusal":
-            raise RuntimeError("the model declined the request")
+            raise _Fallback("refused", "the model declined the request")
         for block in msg.content:
             if getattr(block, "type", None) == "tool_use":
-                return _from_pairs(block.input)
-        raise RuntimeError("LLM returned no tool_use block")
+                try:
+                    return _from_pairs(block.input)
+                except Exception:
+                    raise _Fallback("unreadable", "the model's tool call could not be read") from None
+        raise _Fallback("unreadable", "LLM returned no tool_use block")
 
     def _cost(self, msg) -> float:
         usage = getattr(msg, "usage", None)
```

What each hunk does:

- **The docstring** is G11's correction. It lists what `_prompt` and `_call_llm` send today.
- **`_Fallback`** lets `_call_llm` say which of two things happened: a refusal or an answer that
  cannot be read. It is a `RuntimeError`, as the two errors were before.
- **`_reason`** maps an error to a key. It imports nothing.
- **`decide`** writes `ctx.fallback` on both ways out, and clears it when a call is made. The
  `try` and the `except Exception` are today's, and so are the line on stderr and its text.
- **`_cap_reason`** holds the two tests of `_capped` in the same order. `_capped` stays, because
  `translate` uses it.
- **The tail of `_call_llm`** runs after the answer came back and after the call was counted and
  costed. A tool call whose input cannot be read fell back before as well, with Python's own
  message on stderr; it now says "the model's tool call could not be read".

Left alone, to the byte: `_prompt`, `_edits_tool`, `_from_pairs`, `_png_b64`, `_round`,
`_MODEL_OPS`, `_DELTA`, `_merge`, `_apply_proposal`, `_cost`, `_client_or_none`, `translate`,
`__init__`, and the call `client.messages.create(...)` with its five arguments. So what is sent,
when a call is made, which model is asked and how far the model may move a value are as before.

### 4. The rules when they stand in: `decide/rules_decider.py`, `decide/__init__.py`

`make_decider` hands a run that asked for cloud refine to the rules when consent or the key is
missing. The rules then carry the reason and write it for every photo.

```diff
--- a/src/autoedit/decide/rules_decider.py
+++ b/src/autoedit/decide/rules_decider.py
@@ -11,7 +11,14 @@
 class RulesDecider:
     name = "rules"
 
+    def __init__(self, fallback: str = ""):
+        # Why the rules stand in for a decider that was asked for (a key of base.FALLBACK_REASONS);
+        # "" when the rules themselves were asked for.
+        self.fallback = fallback
+
     def decide(self, ctx: DecisionContext) -> tuple[Settings, dict[str, Settings]]:
+        if self.fallback:
+            ctx.fallback = self.fallback
         g, regions = rules_apply(
             ctx.rules, ctx.scene, ctx.gstats, ctx.region_stats, ctx.region_rule, ctx.intensity
         )
```

```diff
--- a/src/autoedit/decide/__init__.py
+++ b/src/autoedit/decide/__init__.py
@@ -71,11 +71,11 @@
 
     if not consented(cfg):
         _say_once(f"[cloud disabled] {DISCLOSURE}\n  -> falling back to local rules.")
-        return RulesDecider()
+        return RulesDecider("no_consent")
     key = _api_key(cfg)
     if not key:
         _say_once("[cloud] no API key (--api-key or ANTHROPIC_API_KEY) -> falling back to rules.")
-        return RulesDecider()
+        return RulesDecider("no_key")
 
     _say_once(f"[cloud ENABLED] {DISCLOSURE}")
     from .llm_decider import LlmDecider
```

Every other `RulesDecider()` stays as it is: the one inside `LlmDecider`, the one inside the learned
decider, the one the consistency plan swaps in (`consistency._with_rules`), the default.

### 5. The pipeline: `pipeline.py`

```diff
--- a/src/autoedit/pipeline.py
+++ b/src/autoedit/pipeline.py
@@ -24,7 +24,7 @@
 from .concepts import load_concepts, load_sam3_thresholds, meta_for
 from .contract import AUTO_MAX_STRENGTH, Adjustment, HiddenRegion, Result, RunConfig
 from .decide import DecisionContext, make_decider
-from .decide.base import Decider
+from .decide.base import FALLBACK_REASONS, Decider
 from .edit import style_target
 from .edit.mask import snap_to_edges
 from .edit import apply_image, banding, build_alpha, gates, ops, par, reference as ref_match, linear_alpha
@@ -660,6 +660,8 @@
             # copied before the normal pipeline applies rules, fits and editorial adjustments.
             if "decision" not in _retry_inputs:
                 _retry_inputs["decision"] = self.decider.decide(ctx)
+                _retry_inputs["fallback"] = ctx.fallback
+            ctx.fallback = _retry_inputs["fallback"]    # a retry keeps the first answer, and why it was the rules'
             baseline_global, baseline_regions = _retry_inputs["decision"]
             global_settings = dict(baseline_global)
             region_settings = {name: dict(settings) for name, settings in baseline_regions.items()}
@@ -1649,11 +1651,17 @@
             post_region_stats=list(post_regions.values()),
             decode_ev=float(img.decode_ev),
             reveal=reveal_rep,
-            decider=self.decider.name,
-            model=cfg.llm_model if cfg.decider == "llm" else None,
+            decider="rules" if ctx.fallback else self.decider.name,
+            model=cfg.llm_model if cfg.decider == "llm" and not ctx.fallback else None,
             timing_ms=(time.perf_counter() - t0) * 1000.0,
         )
         stage_timings["assess_result"] = (time.perf_counter() - stage_started) * 1000
+        if ctx.fallback:    # cloud refine was asked for and the rules decided this photo (F143)
+            # Only a word of the fixed list reaches the sidecar, whatever a decider wrote.
+            why = ctx.fallback if ctx.fallback in FALLBACK_REASONS else "error"
+            # First: it says who decided, and the app shows the first notes of a sidecar.
+            result.notes.insert(0, f"cloud refine: not used, {FALLBACK_REASONS[why]}; the rules decided this photo")
+            result.audit["llm_fallback"] = why
         result.adjustments = adjs
         result.geometry = geo
         result.stage_timings_ms.update(stage_timings)
```

- **The retry branch.** Auto's fault retry renders a photo again from the same inputs and never
  asks a provider twice: the decision is kept in `_retry_inputs`. Every render builds a new context,
  so the reason is kept beside the decision and put back. Without the two lines the accepted render
  of a retried photo would say `decider: "llm"` again.
- **`build_result`.** `decider` is `"rules"` when the rules' edit was returned. `model` is `null`
  then (D3).
- **The note.** One line, written after the result is built and put first (D11). It goes through
  `FALLBACK_REASONS`, and a word that is not a key becomes `error` (D7).
- **Not changed:** `if cfg.prompt and self.decider.name != "llm":`. It is the owner's second
  decision above. Leaving it alone keeps the pixels of every fallback photo as they are today.
- `emit.build_result` already takes `decider` and `model`. `emit.py` is not touched.

A sidecar of a run capped at one call, second photo:

```json
{
  "decider": "rules",
  "model": null,
  "notes": ["cloud refine: not used, the run's limit of cloud calls was reached; the rules decided this photo", "..."],
  "audit": {"llm_fallback": "call_cap", "run_config": {"decider": "llm", "llm_model": "claude-haiku-5-5"}}
}
```

### 6. The run's summary: `batch.py`

```diff
--- a/src/autoedit/batch.py
+++ b/src/autoedit/batch.py
@@ -14,6 +14,7 @@
 
 from . import consistency, emit, instructions, reveal, segment
 from .contract import RevealReport, RunConfig
+from .decide.base import FALLBACK_REASONS
 from .edit import par
 from .imageio import is_supported
 from .pipeline import Pipeline
@@ -134,6 +135,12 @@
                      "run again without --resume to hide them.")
     n = block.get("unchecked", 0)
     return line + (f" {n} photos not checked (made before the check was on)." if n else "")
+
+
+def fallback_line(block: dict, photos: int) -> str:
+    """The line of a run that asked for cloud refine and has photos the rules decided (F143)."""
+    why = "; ".join(f"{FALLBACK_REASONS[k]}: {n}" for k, n in sorted(block["reasons"].items(), key=lambda t: -t[1]))
+    return f"Cloud refine: not used on {block['photos']} of {photos} photos, the rules decided them ({why})."
 
 
 def run(cfg: RunConfig, input_dir: str, out_dir: str, do_apply: bool = True, resume: bool = False,
@@ -350,6 +357,17 @@
         manifest["colour_report"] = consistency.colour_report(
             sidecars, ((pipeline.rules or {}).get("consistency") or {}).get(
                 "wb_min_confidence", consistency.BURST_DEFAULTS["wb_min_confidence"]))
+    if cfg.decider == "llm":    # cloud refine was asked for: the photos the rules decided, and why (F143)
+        reasons: Counter = Counter()
+        for sc in sidecars:     # read back from the sidecars, so a resumed run counts the earlier photos too
+            try:
+                with open(sc, encoding="utf-8") as fh:
+                    why = (json.load(fh).get("audit") or {}).get("llm_fallback")
+            except (OSError, ValueError, AttributeError):
+                continue
+            if isinstance(why, str) and why in FALLBACK_REASONS:
+                reasons[why] += 1
+        manifest["llm_fallback"] = {"photos": sum(reasons.values()), "reasons": dict(reasons)}
     items: list = []
     unchecked: list[str] = []          # sidecars made with the check off (a resumed run keeps them)
     not_hidden = 0                     # F22: photos a resume skipped that were made without, or with another kind or method of, the hide that is asked for now
@@ -410,4 +428,6 @@
             print(line)
     if "reveal" in manifest:
         print(reveal_line(manifest["reveal"]))
+    if manifest.get("llm_fallback", {}).get("photos"):
+        print(fallback_line(manifest["llm_fallback"], len(images)))
     return manifest
```

`run.json` of that run of three photos gains one key, and the run prints one line after the others:

```json
"llm_fallback": {"photos": 2, "reasons": {"call_cap": 2}}
```

```text
Cloud refine: not used on 2 of 3 photos, the rules decided them (the run's limit of cloud calls was reached: 2).
```

A run that asked for cloud refine and never fell back holds `{"photos": 0, "reasons": {}}` and
prints no such line. A run that did not ask has no such key. A run with `decider = "llm"` has one
worker (`batch._effective_workers`), so "every photo after the cap" is every later photo in order.

### 7. A re-render: `adjust.py`

`autoedit adjust` renders a photo again and refuses to write when the decider of the new render is
not the one the sidecar names. With a true `decider`, that rule alone would refuse a photo the
rules decided as soon as the model answers: after a billed call, with nothing written. One
condition is added.

```diff
--- a/src/autoedit/adjust.py
+++ b/src/autoedit/adjust.py
@@ -137,7 +137,8 @@
                                        wb_bias=tuple(old.wb_bias), on_plan=_planned if explain else None)
     if not apply:           # a plan only: nothing is written
         return {"result": result, "problems": problems}
-    if result.decider != old.decider:
+    # A photo the rules decided because cloud refine fell back (F143) may be decided by the model now.
+    if result.decider != old.decider and not old.audit.get("llm_fallback"):
         raise ValueError(f"the re-render used the {result.decider} decider, the run used "
                          f"{old.decider}; nothing was written")
     warnings: list[str] = []
```

Re-rendering a photo of a run that asked for cloud refine needs `--allow-cloud`, as before; without
it nothing is rendered. With it, for a sidecar written after this change:

| The sidecar says | The re-render: the model answers | The re-render: the rules decide, for any reason |
|---|---|---|
| `decider: "llm"` | written | refused: "nothing was written" |
| `decider: "rules"` with `audit.llm_fallback` | written; the sidecar now says `llm` and has no `llm_fallback` | written; it says `rules` and the reason of this render |

So a re-render is refused only when it would replace the model's edit with the rules' edit. Four
cases differ from today, all on runs that asked for cloud refine:

| In the run | In the re-render | Today | After |
|---|---|---|---|
| the model decided | the call fails | written: the rules' edit replaces the model's and the sidecar still says `llm` | refused |
| no consent or no key | the model answers | refused, after a billed call | written |
| no consent or no key | the call fails | refused: "used the llm decider", which is not so | written |
| a cap or a failed call | there is no key | refused: "the run used llm", which is not so for that photo | written |

A sidecar written before this change has no `audit.llm_fallback`, so it is judged by its `decider`
alone. One that says `llm` is refused when the re-render falls back; today a failed call wrote it.
(It may be a photo the rules decided without a word: the two cannot be told apart.) One that says
`rules` is refused when the model answers, as today, and written when the call fails, which today
refused it.

### 8. The changelog

Two entries at the end of the `### Changed` list under `## [Unreleased]`. Other tickets have entries
there: no other line of the file is touched.

```markdown
- **Cloud refine** says when it was not used. A photo that the built-in rules decided, because
  sending was not allowed, there was no working key, the run's call or spending limit was reached
  or the request failed, says so in its sidecar: `decider: "rules"`, no `model`, one note, and one
  word of a fixed list in `audit.llm_fallback`. Before, such a photo could say `decider: "llm"`.
  `run.json` counts these photos and the run prints one line. What is sent to the cloud model is
  unchanged.
- `autoedit adjust` refuses a re-render that would replace the cloud model's edit with the rules'
  edit, and re-renders a photo the rules decided once the model answers again.
```

### Rules for the Builder

1. In `decide/llm_decider.py` make the hunks of section 3 and no other change. Do not reformat it.
2. The digest in `test_the_request_is_what_it_was` is settled at task 1. After that a failure means
   that your change altered the request: undo it. Never replace the digest to make the test pass.
3. No real call and no key. Do not run `autoedit run` or `autoedit adjust` with `--decider llm` or
   `--allow-cloud` by hand: with a key in the environment that is a real call, and the real call is
   the owner's (O18). Add no test that reaches an `LlmDecider` without a stand-in client outside
   `_NoNet`.
4. Do not start while another ticket edits `pipeline.py`. Find each place by the context lines.
5. No edit to `src/` or `tests/` while a full suite runs: `run_all.py` loads the test files as it
   goes.
6. No git writes. No file outside the list below. Evidence goes to `out-engine/f143/`; only counts
   go into the ticket's Comment.
7. If a hunk's context is gone, or a test of this page fails with the code of this page in place,
   stop and send the ticket back to the Planner. Do not improvise in the protected file.

## Files

| File | What changes |
|---|---|
| `src/autoedit/decide/base.py` | `FALLBACK_REASONS`, `DecisionContext.fallback`, the protocol's docstring |
| `src/autoedit/decide/llm_decider.py` (protected) | the docstring; `_Fallback` and `_reason`; `decide`; `_cap_reason`; the tail of `_call_llm` |
| `src/autoedit/decide/rules_decider.py` | `__init__(fallback="")` and two lines of `decide` |
| `src/autoedit/decide/__init__.py` | two arguments in `make_decider` |
| `src/autoedit/pipeline.py` | one import, two lines in the retry branch, two arguments of `build_result`, the note |
| `src/autoedit/batch.py` | one import, `fallback_line`, the count, the printed line |
| `src/autoedit/adjust.py` | one condition |
| `tests/test_llm_refresh.py` | imports, helpers, eight tests |
| `tests/test_byokey.py` | one test |
| `CHANGELOG.md` | two entries |

This list replaces the one in ticket 53. It adds `decide/rules_decider.py`, `decide/__init__.py`
and `adjust.py` (D10), puts the count in `batch.py`, and leaves out `emit.py` and
`tests/test_llm_merge.py`, which need nothing. Not touched either: `contract.py`, `cli.py`, every
file of `configs/`, the app (`web/`), `decide/learned_decider.py`, and `decide/gemini.py`, which is
the app's assistant and another path.

## Config keys

None. The nine sentences are the words of a note, like the other notes of `pipeline.py` and
`notes.py`. They tune nothing.

## Tasks

In this order. The Builder is one agent; the tasks are not split.

**Task 0. Freeze the tree,** before any edit. `out-engine/tree/f143-before` must not exist yet.

```sh
mkdir -p out-engine/tree/f143-before out-engine/f143
cp -R src out-engine/tree/f143-before/src
```

**Task 1. The pin first.** Add the imports to `tests/test_llm_refresh.py` and the first part of the
test block, down to and with `test_the_request_is_what_it_was`. Run the two tests on the untouched
source (check 1). Both pass.

If the pin fails here, nothing of yours has touched the request yet: an earlier ticket added a
statistic to `GlobalStatsModel` or an op to `OP_BOUNDS`, and with it changed what is sent. The test
prints the request. Find the new field or op in it, name it and its ticket in ticket 53's Comment
so that the Checker and the owner see it, put the digest the test prints in place of the old one,
and go on. That is the only time the digest is replaced.

**Task 2. The code:** sections 1, 3, 4, 5, 6 and 7, in that order.

**Task 3. The rest of the tests:** the remainder of the block in `tests/test_llm_refresh.py`, and
the test in `tests/test_byokey.py`.

**Task 4. The changelog** (section 8).

**Task 5. The acceptance checks,** all of them. Then ticket 53's Comment: the counts, and the commit
block for the owner.

## Tests

No test calls out, needs a key or needs the SDK. All of them run under `tests/run_all.py` (plain
`test_*` functions, the `tmp_path` fixture only) and under pytest.

### The fakes the existing tests use

The test file calls them stand-ins. None of them opens a connection.

| Name | File | What it is |
|---|---|---|
| `_Env` | `tests/test_llm_refresh.py` | Takes `ANTHROPIC_API_KEY` and `AUTOEDIT_ALLOW_CLOUD` out of the environment and empties the pipeline's store of translations; puts them back on exit |
| `_Client(reply=None, error=None)` | same | Stands in for the SDK's client. `messages.create(**kwargs)` notes the request in `.requests`, then raises `error` or returns `reply` |
| `_tool_reply(payload, usage=None, stop="tool_use", name="set_edits")` | same | An answer: a thinking block and one tool call |
| `_usage(i=2000, o=1000)` | same | The tokens of an answer: 0.0007 USD at the default prices |
| `_decider(client, **kw)` | same | An `LlmDecider` whose client is the stand-in, so the SDK is never imported |
| `_ctx(with_region=True)` | same | A `DecisionContext` with fixed statistics, one region (`sky`) and a grey thumbnail of 16 by 16 |
| `_FakeLlm`, `_build`, `_build_with`, `_Answers` | same | Stand-in deciders and pipelines for `translate`. The new tests do not use them |
| `_decider(mode)` | `tests/test_llm_merge.py` | An `LlmDecider` for `_merge` alone. It has no client. The file is not changed |
| `_clear()`, `_restore(saved)` | `tests/test_byokey.py` | Take the key and the consent out of the environment and put them back |

### The new helpers

| Name | What it is |
|---|---|
| `_NoNet` | While it is active, `socket.socket.connect` and `socket.getaddrinfo` refuse and note the address; on exit it fails the test if anything was tried. The system interpreter has the real SDK, and without the guard a test that lost its stand-in client would call out and still pass, as a fallback |
| `_llm_run(decider)` | Inside it, a pipeline built for `decider = "llm"` gets the given decider (it swaps `pipeline.make_decider`), under `_Env` and `_NoNet`, with stderr kept quiet |
| `_photo(path, gain)` | A JPEG of 128 by 128: sky above, foliage below |
| `_note(result)` | The lines of `result.notes` that start with `cloud refine: not used` |

### The new tests

| Test | What it shows |
|---|---|
| `test_the_guard_lets_nothing_out` | The guard refuses a connection and a name lookup, notes both, and puts the real functions back |
| `test_the_request_is_what_it_was` | The request a stand-in client receives from `_call_llm` has the pinned SHA-256. The thumbnail is checked by its pixels and blanked first, because the bytes of a PNG vary with the zlib build. The baseline is given by the test, so tuning `rules.toml` does not move the digest |
| `test_decider_says_why_it_fell_back` | Every key of the list: a refusal, an answer without a tool call, a tool call that cannot be read, `ConnectionError`, `TimeoutError`, classes named like the SDK's, 401, 403, 429, a plain error; then an answer (no reason); then the call cap and the budget (three photos: the first is sent, the two after say so and are not sent); then the missing library. Each returns the rules' edit. The keys covered equal the list |
| `test_sidecar_says_the_rules_decided` | A client that raises leaves `decider: "rules"`, `model: null`, the exact note as the first one, the reason, and `run_config.decider == "llm"`; the error's text is nowhere in the sidecar; the picture and the settings equal a rules run's. The default run has none of it. A client that answers leaves `decider: "llm"`, the model's name, no note, no reason. A decider that writes its own words gets `error`, and its words are nowhere in the sidecar |
| `test_a_retry_keeps_the_first_answer_and_why` | Two renders from the same retry inputs: one request, and both results say `rules`, the reason and one note |
| `test_no_consent_and_no_key_are_said_too` | The real `make_decider`: without consent `no_consent`, with consent and no key `no_key` |
| `test_a_capped_run_counts_the_photos_the_rules_decided` | `batch.run` over three photos with a cap of one: `llm`, `rules`, `rules`; one request; the count in the manifest and in `run.json`; the printed line. A rules run has no such key |
| `test_adjust_after_a_fallback` | A photo the rules decided is re-rendered when the model answers, and then says `llm`. A photo the model decided is not replaced when the re-render falls back: "nothing was written", and both files keep their bytes |
| `test_the_rules_say_why_they_stand_in` (`tests/test_byokey.py`) | `make_decider` gives the rules the reason: none by default, `no_consent`, `no_key` |

The existing tests of the three files stay as they are and stay green, among them
`test_refusal_and_missing_tool_fall_back_to_rules`, `test_request_shape` and
`test_no_default_run_touches_the_llm`.

### `tests/test_llm_refresh.py`: the imports

```diff
--- a/tests/test_llm_refresh.py
+++ b/tests/test_llm_refresh.py
@@ -2,13 +2,22 @@
 No test calls the API: every client is a stand-in built here. An ANTHROPIC_API_KEY in the
 environment is removed for the duration of a test."""
 
+import base64
+import contextlib
+import hashlib
+import io
+import json
 import math
 import os
+import socket
+import sys
 from pathlib import Path
 from types import SimpleNamespace as NS
 
 import numpy as np
+from PIL import Image as PILImage
 
+from autoedit import adjust, batch
 from autoedit import decide as decide_mod
 from autoedit import pipeline as pipeline_mod
 from autoedit import instructions
```

### `tests/test_llm_refresh.py`: appended at the end of the file

```python
# ---- F143: the sidecar says when cloud refine was not used ---------------------------------------

_LLM = dict(backend="stub", decider="llm", allow_cloud=True)
_ANSWER = {"global": [{"op": "contrast", "value": 3}], "regions": []}


class _NoNet:
    """Lets no connection and no name lookup through while it is active, and fails the test that
    tried one. The system interpreter has the real SDK: a test that forgot its stand-in client
    would call out and still pass, as a fallback."""

    def __enter__(self):
        self.tried, self.lookup = [], socket.getaddrinfo

        def refuse(*what, **kw):
            self.tried.append(what[:2])
            raise OSError("tests open no connection")

        socket.socket.connect = lambda sock, *address: refuse(*address)
        socket.getaddrinfo = refuse
        return self

    def __exit__(self, *exc):
        del socket.socket.connect           # the inherited method again
        socket.getaddrinfo = self.lookup
        assert not self.tried, f"a test tried to reach {self.tried}"


@contextlib.contextmanager
def _llm_run(decider):
    """Inside, a pipeline built for decider = "llm" gets `decider`: no key, no SDK client, no call."""
    real, pipeline_mod.make_decider = pipeline_mod.make_decider, lambda cfg: decider
    try:
        with _Env(), _NoNet(), contextlib.redirect_stderr(io.StringIO()):
            yield
    finally:
        pipeline_mod.make_decider = real


def _photo(path, gain=1.0):
    a = np.zeros((128, 128, 3), np.float32)
    a[:70] = [100, 140, 200]    # sky
    a[70:] = [60, 110, 70]      # foliage
    PILImage.fromarray(np.clip(a * gain, 0, 255).astype(np.uint8), "RGB").save(path, quality=95)


def _note(result):
    return [n for n in result.notes if n.startswith("cloud refine: not used")]


def test_the_guard_lets_nothing_out():
    guard = _NoNet()
    with guard:
        for call in (lambda s: s.connect(("127.0.0.1", 9)), lambda s: socket.getaddrinfo("localhost", 9)):
            with socket.socket() as s:
                try:
                    call(s)
                except OSError:
                    pass
        tried, guard.tried = guard.tried, []        # both were refused and noted; the exit check may pass
    assert tried == [(("127.0.0.1", 9),), ("localhost", 9)]
    assert socket.getaddrinfo is guard.lookup and "connect" not in vars(socket.socket)


def test_the_request_is_what_it_was():
    """What goes to the cloud model, pinned (F143). The baseline is given here, so tuning the rules
    does not move the digest. It moves when the prompt, the statistics that are sent, the ops the
    model is offered or the request's settings change. Each of those changes what leaves the machine
    or what the model may do: the feature's spec says so before the digest is replaced."""
    with _Env(), _NoNet():
        client = _Client(_tool_reply({"global": [], "regions": []}))
        _decider(client)._call_llm(_ctx(), {"exposure": 0.2, "contrast": 10.0}, {"sky": {"contrast": 5.0}})
    (req,) = client.requests
    _, image = req["messages"][0]["content"]
    px = np.asarray(PILImage.open(io.BytesIO(base64.b64decode(image["source"]["data"]))).convert("RGB"))
    # the thumbnail is compared by its pixels: the bytes of a PNG vary with the zlib build
    assert px.shape == (16, 16, 3) and (px == 127).all()
    image["source"]["data"] = ""
    wire = json.dumps(req, sort_keys=True)
    digest = hashlib.sha256(wire.encode()).hexdigest()
    pinned = "0fb6b64517aeb03ec2256b44b1a24f20b9c6b78963001ca1ef1c0b8be73f5a0a"
    assert digest == pinned, f"the request changed ({digest}):\n{wire}"


def test_decider_says_why_it_fell_back():
    class APIConnectionError(Exception):        # the SDK's class names, without the SDK
        pass

    class APITimeoutError(APIConnectionError):
        pass

    class AuthenticationError(Exception):
        status_code = 401

    class PermissionDeniedError(Exception):
        status_code = 403

    class RateLimitError(Exception):
        status_code = 429

    payload = {"global": [{"op": "exposure", "value": 0.4}], "regions": []}
    text_only = NS(content=[NS(type="text", text="no")], usage=_usage(), stop_reason="end_turn")
    not_a_dict = NS(content=[NS(type="tool_use", name="set_edits", input="oops")], usage=_usage(),
                    stop_reason="tool_use")
    cases = [(_Client(_tool_reply(payload, stop="refusal")), "refused"),
             (_Client(text_only), "unreadable"),
             (_Client(not_a_dict), "unreadable"),
             (_Client(error=ConnectionError("x")), "network"),
             (_Client(error=TimeoutError("x")), "network"),
             (_Client(error=APIConnectionError("x")), "network"),
             (_Client(error=APITimeoutError("x")), "network"),
             (_Client(error=AuthenticationError("x")), "no_key"),
             (_Client(error=PermissionDeniedError("x")), "no_key"),
             (_Client(error=RateLimitError("x")), "error"),
             (_Client(error=RuntimeError("boom")), "error")]
    with _Env(), _NoNet(), contextlib.redirect_stderr(io.StringIO()):
        want = LlmDecider()._base.decide(_ctx())
        for client, reason in cases:
            ctx = _ctx()
            assert _decider(client).decide(ctx) == want and ctx.fallback == reason, reason
            assert len(client.requests) == 1
        ctx = _ctx()                                    # an answer: no reason
        _decider(_Client(_tool_reply(payload))).decide(ctx)
        assert ctx.fallback == ""
        for cap, reason in (({"max_calls": 1}, "call_cap"), ({"budget_usd": 0.0005}, "budget")):
            client, seen = _Client(_tool_reply(payload)), []     # one call costs 0.0007 USD
            d = _decider(client, **cap)
            for _ in range(3):                          # every photo after the cap says so, and none is sent
                ctx = _ctx()
                d.decide(ctx)
                seen.append(ctx.fallback)
            assert seen == ["", reason, reason] and len(client.requests) == 1
        gone = object()                                 # the library is missing: no client, so no call
        had = sys.modules.get("anthropic", gone)
        sys.modules["anthropic"] = None                 # `import anthropic` now fails, installed or not
        try:
            ctx = _ctx()
            assert LlmDecider().decide(ctx) == want and ctx.fallback == "no_library"
        finally:
            if had is gone:
                del sys.modules["anthropic"]
            else:
                sys.modules["anthropic"] = had
    from autoedit.decide.base import FALLBACK_REASONS
    assert {r for _, r in cases} | {"call_cap", "budget", "no_library", "no_consent"} == set(FALLBACK_REASONS)


def test_sidecar_says_the_rules_decided(tmp_path):
    photo = str(tmp_path / "p.jpg")
    _photo(photo)
    marker = "TEXT-OF-THE-ERROR"
    with _llm_run(_decider(_Client(error=RuntimeError(marker)))):
        out, result = Pipeline.build(RunConfig(**_LLM)).process_one(photo)
    assert result.decider == "rules" and result.model is None
    said = "cloud refine: not used, the request failed; the rules decided this photo"
    assert _note(result) == [said] and result.notes[0] == said  # first: the app shows a sidecar's first notes
    assert result.audit["llm_fallback"] == "error"
    assert result.audit["run_config"]["decider"] == "llm"       # what the run asked for stays on record
    assert marker not in result.model_dump_json()               # no reason holds text from the error
    # it is the photo a rules run gives: pixel for pixel, setting for setting
    plain_out, plain = Pipeline.build(RunConfig(backend="stub")).process_one(photo)
    assert np.array_equal(out, plain_out)
    assert result.global_settings == plain.global_settings and result.masks == plain.masks
    assert plain.decider == "rules" and plain.model is None     # the default run: nothing of this
    assert _note(plain) == [] and "llm_fallback" not in plain.audit

    client = _Client(_tool_reply(_ANSWER))                      # an answer: the model decided
    with _llm_run(_decider(client)):
        _, result = Pipeline.build(RunConfig(**_LLM)).process_one(photo)
    assert result.decider == "llm" and result.model == "claude-haiku-5-5"
    assert _note(result) == [] and "llm_fallback" not in result.audit and len(client.requests) == 1
    assert result.global_settings != plain.global_settings

    class Chatty:                                               # a decider that writes its own words
        name = "llm"

        def decide(self, ctx):
            ctx.fallback = "Error code: 400, with what was sent"
            return decide_mod.RulesDecider().decide(ctx)

    with _llm_run(Chatty()):
        _, result = Pipeline.build(RunConfig(**_LLM)).process_one(photo)
    assert result.audit["llm_fallback"] == "error" and "what was sent" not in result.model_dump_json()


def test_a_retry_keeps_the_first_answer_and_why(tmp_path):
    photo = str(tmp_path / "p.jpg")
    _photo(photo)
    client, kept = _Client(error=RuntimeError("boom")), {}
    with _llm_run(_decider(client)):
        pipe = Pipeline.build(RunConfig(**_LLM))
        for _ in range(2):      # Auto's fault retry renders again from the same inputs and never asks again
            _, result = Pipeline.process_one.__wrapped__(pipe, photo, _retry_inputs=kept)
            assert result.decider == "rules" and result.audit["llm_fallback"] == "error" and len(_note(result)) == 1
    assert len(client.requests) == 1


def test_no_consent_and_no_key_are_said_too(tmp_path):
    photo = str(tmp_path / "p.jpg")
    _photo(photo)
    with _Env(), _NoNet(), contextlib.redirect_stderr(io.StringIO()):
        for cfg, reason in ((RunConfig(backend="stub", decider="llm"), "no_consent"),
                            (RunConfig(backend="stub", decider="llm", allow_cloud=True), "no_key")):
            _, result = Pipeline.build(cfg).process_one(photo)
            assert result.decider == "rules" and result.model is None
            assert result.audit["llm_fallback"] == reason and len(_note(result)) == 1


def test_a_capped_run_counts_the_photos_the_rules_decided(tmp_path):
    src, out = tmp_path / "in", tmp_path / "out"
    src.mkdir()
    for i, name in enumerate("abc"):
        _photo(str(src / f"{name}.jpg"), 1.0 - 0.1 * i)
    client, said = _Client(_tool_reply(_ANSWER)), io.StringIO()
    with _llm_run(_decider(client, max_calls=1)), contextlib.redirect_stdout(said):
        manifest = batch.run(RunConfig(**_LLM, llm_max_calls=1), str(src), str(out))
    docs = [json.loads((out / f"{n}.autoedit.json").read_text(encoding="utf-8")) for n in "abc"]
    assert [d["decider"] for d in docs] == ["llm", "rules", "rules"] and len(client.requests) == 1
    assert [d["audit"].get("llm_fallback") for d in docs] == [None, "call_cap", "call_cap"]
    assert manifest["llm_fallback"] == {"photos": 2, "reasons": {"call_cap": 2}}
    assert json.loads((out / "run.json").read_text(encoding="utf-8"))["llm_fallback"] == manifest["llm_fallback"]
    assert "Cloud refine: not used on 2 of 3 photos" in said.getvalue()
    with contextlib.redirect_stdout(io.StringIO()):     # a run that did not ask for cloud refine has no such count
        plain = batch.run(RunConfig(backend="stub"), str(src), str(tmp_path / "plain"), workers=1)
    assert "llm_fallback" not in plain


def test_adjust_after_a_fallback(tmp_path):
    src, out = tmp_path / "in", tmp_path / "out"
    src.mkdir()
    _photo(str(src / "a.jpg"))
    _photo(str(src / "b.jpg"), 0.85)
    with _llm_run(_decider(_Client(_tool_reply(_ANSWER)), max_calls=1)), contextlib.redirect_stdout(io.StringIO()):
        batch.run(RunConfig(**_LLM), str(src), str(out))
    a, b = str(out / "a.jpg"), str(out / "b.jpg")       # a: the model decided. b: the rules, after the cap
    with _llm_run(_decider(_Client(_tool_reply(_ANSWER)))):
        adjust.rerender(b, allow_cloud=True)            # now the model answers: written, and it says so
    doc = json.loads((out / "b.autoedit.json").read_text(encoding="utf-8"))
    assert doc["decider"] == "llm" and "llm_fallback" not in doc["audit"]
    kept = out / "a.jpg", out / "a.autoedit.json"
    before = [p.read_bytes() for p in kept]
    with _llm_run(_decider(_Client(error=ConnectionError("x")))):
        try:
            adjust.rerender(a, allow_cloud=True)        # a fallback must not replace the model's edit
        except ValueError as e:
            assert "nothing was written" in str(e)
        else:
            raise AssertionError("a fallback replaced the model's edit")
    assert before == [p.read_bytes() for p in kept]
```

### `tests/test_byokey.py`: appended at the end of the file

```python
def test_the_rules_say_why_they_stand_in():
    saved = _clear()
    try:
        assert make_decider(RunConfig()).fallback == ""                     # the rules were asked for
        assert make_decider(RunConfig(decider="llm")).fallback == "no_consent"
        assert make_decider(RunConfig(decider="llm", allow_cloud=True)).fallback == "no_key"
    finally:
        _restore(saved)
```

## Why the default cannot have changed

By the diff:

1. `DecisionContext.fallback` is empty unless a decider writes it. Two places write it.
   `LlmDecider.decide` exists only in a run with `decider = "llm"`, consent and a key.
   `RulesDecider.decide` writes it only when its own `fallback` is set, and `make_decider` sets that
   on two returns, both after `if cfg.decider != "llm": return RulesDecider()`.
2. In `pipeline.py` each new expression hangs on `ctx.fallback`. When it is empty, `decider=` is
   `self.decider.name`, `model=` is the old expression, the note is skipped, and the retry branch
   stores and restores an empty string.
3. In `batch.py` the count runs only `if cfg.decider == "llm"`, and the line is printed only when
   that count is above zero.
4. In `adjust.py` the added condition is read only when the two deciders differ, where today's code
   refused. It lets a write through only for a sidecar with `audit.llm_fallback`, which only this
   feature writes, on a run that asked for cloud refine.
5. A default run does not import `decide/llm_decider.py` (`make_decider` imports it after consent
   and a key). `decide/base.py` gains a constant and a field with a default.

By test: the default run in `test_sidecar_says_the_rules_decided` (`decider: "rules"`,
`model: null`, no note, no key in `audit`), the rules run in
`test_a_capped_run_counts_the_photos_the_rules_decided` (no key in the manifest), the existing
`test_rerender_without_adjustment_is_identical` of `tests/test_adjust.py`, and both suites.

By command: the two smoke runs below differ in no file, and the quick pins read 0 changed.

And the request cannot have changed, by three things that do not lean on each other: the hunks of
section 3 touch no line that builds it; `test_the_request_is_what_it_was` passes before the change
and after it with one digest; a second digest over the whole request was equal before and after.

## Acceptance checks

From the checkout. They are ticket 53's "Done when", with the commands.

**Check 1. Task 1, on the untouched source:** 2 passed.

```sh
PYTHONPATH=src python3 -m pytest tests/test_llm_refresh.py -q -k "the_guard_lets_nothing_out or the_request_is_what_it_was"
```

**Check 2. The path's tests,** with pytest and the SDK present, then without either. Both: 0 failed,
and nine tests more than before (60 passed where 51 did on 2026-12-14).

```sh
PYTHONPATH=src python3 -m pytest tests/test_llm_merge.py tests/test_llm_refresh.py tests/test_byokey.py tests/test_pipeline.py tests/test_adjust.py -q
PYTHONPATH=src .venv/bin/python tests/run_all.py test_llm_merge.py test_llm_refresh.py test_byokey.py test_pipeline.py test_adjust.py
```

**Check 3. Both suites green, and collectable.**

```sh
PYTHONPATH=src python3 tests/run_all.py
PYTHONPATH=src .venv/bin/python tests/run_all.py
PYTHONPATH=src python3 -m pytest --collect-only -q tests | tail -1
```

**Check 4. Python 3.11,** which CI runs.

```sh
python3.11 -m py_compile src/autoedit/decide/base.py src/autoedit/decide/llm_decider.py src/autoedit/decide/rules_decider.py src/autoedit/decide/__init__.py src/autoedit/pipeline.py src/autoedit/batch.py src/autoedit/adjust.py tests/test_llm_refresh.py tests/test_byokey.py
```

**Check 5. The smoke run, byte for byte.** Other agents edit the checkout meanwhile, so the two runs
come from two frozen trees that differ by this ticket's seven files and nothing else. `diff` names
exactly those seven. The last command prints `0 changed`.

```sh
mkdir -p out-engine/tree/f143-after
cp -R out-engine/tree/f143-before/src out-engine/tree/f143-after/src
for f in decide/base.py decide/llm_decider.py decide/rules_decider.py decide/__init__.py pipeline.py batch.py adjust.py; do
  cp src/autoedit/$f out-engine/tree/f143-after/src/autoedit/$f
done
diff -rq -x __pycache__ out-engine/tree/f143-before/src out-engine/tree/f143-after/src
for t in before after; do
  AUTOEDIT_PROFILE= PYTHONPATH=out-engine/tree/f143-$t/src .venv/bin/python -c "import autoedit; print(autoedit.__file__)"
  AUTOEDIT_PROFILE= PYTHONPATH=out-engine/tree/f143-$t/src .venv/bin/python -m autoedit.cli run ./test-corpus out-engine/f143/smoke-$t --backend stub
done > out-engine/f143/smoke.log 2>&1
python3 - out-engine/f143/smoke-before out-engine/f143/smoke-after <<'EOF'
import filecmp, json, pathlib, sys
a, b = map(pathlib.Path, sys.argv[1:3])
drop = {"timing_ms", "stage_timings_ms", "duration_s", "out_dir"}      # what differs between any two runs
def doc(p):
    return {k: v for k, v in json.loads(p.read_text(encoding="utf-8")).items() if k not in drop}
names = sorted(p.name for p in a.iterdir() if p.is_file())
assert names and names == sorted(p.name for p in b.iterdir() if p.is_file()), "the two runs wrote different files"
changed = [n for n in names
           if (doc(a / n) != doc(b / n) if n.endswith(".json") else not filecmp.cmp(a / n, b / n, shallow=False))]
print(f"{len(names)} files, {len(changed)} changed", *changed)
sys.exit(bool(changed))
EOF
```

`autoedit run ./test-corpus ./out --backend stub` from the checkout completes with sidecars and a
manifest, as for every ticket.

**Check 6. The quick pins read 0 changed** (`out-engine/pins/README.md` has the commands). The
default decider is the rules, so no pin may move.

**Check 7. `python3 scripts/check_public_repo.py` passes.** `CHANGELOG.md` has the two entries.

**Check 8. The protected file.** `git diff -- src/autoedit/decide/llm_decider.py` shows four
hunks, the ones of section 3, and no changed line inside `_prompt`, `_edits_tool`, `translate`,
`_merge`, `_apply_proposal`, `_cost`, `_png_b64`, `_round`, or the `client.messages.create(` call.

**Check 9. No git writes.** The owner gets a commit block. The Checker reviews the diff in
ticket 54.

For the Checker, ticket 54's points and where each is settled:

| Point of ticket 54 | Where |
|---|---|
| Against the sub-spec, point by point | Sections 1 to 8; the list of Files |
| The request is unchanged | Check 8; `test_the_request_is_what_it_was`, run against a tree frozen before the change and against the changed one |
| No reason carries an error's text | `_reason` reads a class, class names and `status_code`; the pipeline lets only a key of the list through (D7); the two assertions with a marker text in `test_sidecar_says_the_rules_decided` |
| The path still degrades to the rules on every error | `except Exception` in `decide` is today's; `_reason` ends in `return "error"`; `test_decider_says_why_it_fell_back` compares every case with the rules' edit |
| It is still off by default | `RunConfig.decider` and the gates of `make_decider` are not changed; the two returns gain an argument |
| Only a thumbnail and statistics are sent | The request is unchanged. The docstring lists all of it, and the owner's third decision above is about the words |

## Known limits

- **The learned decider** also returns the rules' edit without a word when its model is missing or
  fails (`decide/learned_decider.py`). It is not cloud refine, its reasons are not these, and it is
  not changed.
- **`translate`,** which lets the cloud model read an instruction, returns nothing when the run is
  capped or the call fails, as before. The clause then stays a reported problem in the notes
  (`instruction ...`). No reason is recorded for it.
- **The app.** No screen is changed; the programme changes nothing in the interface. The Folder
  view lists a photo's notes (`web/service.py::why`), so the note is read there, first. The app's
  batches render photo by photo (`web/jobs.py`) and write a short `run.json`: there is no count
  and no line.
- **A re-render does not update the count** in `run.json`. It is the run's count.
- **`--resume` keeps a photo the rules decided.** It is not sent again. `autoedit adjust` on that
  photo with `--allow-cloud` asks the model.
- **`error` is wide.** A rate limit, a server error and a wrong model name all read "the request
  failed". The text is on stderr, as before.
- **With a prompt,** a photo that fell back after the run started has neither the model's reading
  of it nor the offline one, as today, and the note does not say so (the owner's second decision).
- **Sidecars written before this change** keep what they say. One that says `decider: "llm"` may be
  a photo the rules decided.
- **Not verified:** a real call. Every claim here rests on stand-in clients and on the SDK's source
  (O18 is the owner's).

## Found on the way

- **Every statistic added to `GlobalStatsModel` is sent to the cloud model,** because `_prompt`
  sends the whole model (54 fields today), and so is the name of every op added to `OP_BOUNDS`.
  Nobody decides it when the field is added. From ticket 53 on the request pin fails when it
  happens, so it is seen (D8). A fixed list of statistics to send would be a change to what is
  sent, and is the owner's.
- **The disclosure** leaves out the prompt's text and the regions' names (the owner's third
  decision). `tests/test_byokey.py::test_disclosure_is_honest` checks three words of it.
- **The prompt on a fallback** (the owner's second decision).
