# 13. The waiting settings as configs folders

Status: done
Blocked by: 12
Spec: [F131](../F131-engine-programme.md), sub-feature F133
Who: Tweaker (Haiku, low)

## What to do

Make fifteen copies of `src/autoedit/configs` under `out-engine/bundle/configs/`, one per row,
and change exactly what the row says. Change nothing else, and nothing under `src/`.

All edits are in the copy's `defaults.toml` unless the row names another file. "Line" means the
line that starts with the text given; keep its comment.

| Folder | Edit | Flags for the tone gate |
|---|---|---|
| `base` | none | none |
| `levels` | line `levels = false` becomes `levels = true` | `--set levels=true` |
| `hold` | line `highlight_hold = false` becomes `highlight_hold = true` | `--set highlight_hold=true` |
| `detail` | line `highlight_detail = false` becomes `highlight_detail = true` | `--set highlight_detail=true` |
| `recover` | line `recover = false` becomes `recover = true` | `--set raw_recover=true` |
| `detail-recover` | both edits of `detail` and `recover` | `--set highlight_detail=true --set raw_recover=true` |
| `rawlift` | line `raw_mode = "none"` becomes `raw_mode = "preview_ev_headroom"` | `--raw-mode preview_ev_headroom` |
| `snap` | a new line `snap_edges = true` directly under the line that starts with `levels =` | `--set snap_edges=true` |
| `bursts` | line `consistency = "brightness"` becomes `consistency = "bursts"` | none: a folder run only |
| `wb` | line `consistency_wb = false` becomes `consistency_wb = true` | none: a folder run only |
| `nights` | line `gentle_nights = false` becomes `gentle_nights = true` | `--set gentle_nights=true` |
| `clean` | a new line `look = "natural_clean"` directly under the line that starts with `intensity =` | `--set look=natural_clean` |
| `ca` | line `lens_ca = false` becomes `lens_ca = true` | `--set lens_ca=true` |
| `fast` | line `fast_analysis = false` becomes `fast_analysis = true` | `--set fast_analysis=true` |
| `denoise` | no edit in `defaults.toml`; a new file `run.toml` in the folder with the two lines `[run]` and `denoise = true` | `--set denoise=true` |

Then write `out-engine/bundle/arms.tsv`: one line per folder, the folder's name, a tab, the flags
of the third column (empty for none).

## Proving command

For each folder ARM, this prints the setting the row changed:

```
AUTOEDIT_PROFILE= PYTHONPATH=src .venv/bin/python -c "import argparse,os,sys; from autoedit.cli import load_run_config; d=sys.argv[1]; r=os.path.join(d,'run.toml'); c=load_run_config(argparse.Namespace(configs_dir=d, backend='stub', style=None, config=r if os.path.exists(r) else None)); print(os.path.basename(d), c.levels, c.highlight_hold, c.highlight_detail, c.raw_recover, c.raw_mode, c.snap_edges, c.consistency, c.consistency_wb, c.gentle_nights, c.look, c.lens_ca, c.fast_analysis, c.denoise)" out-engine/bundle/configs/ARM
```

## Done when

- Fifteen folders and `arms.tsv` exist; `diff -r src/autoedit/configs out-engine/bundle/configs/ARM`
  shows only the row's edit for every folder.
- The proving command prints, for `base`: `base False False False False none False brightness
  False False None False False False`, and for every other folder its name and the same line with
  only its own setting changed.
- Nothing under `src/` changed. No git writes.

## Comments

- 2026-12-14: Fifteen arm folders and arms.tsv made under out-engine/bundle; each loads with only its own setting changed (proving command output matches the table).
