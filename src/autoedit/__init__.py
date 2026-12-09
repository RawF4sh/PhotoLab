"""AutoEdit — standalone open-vocabulary batch photo auto-editor.

Pipeline: decode → segment (SAM 3) → resolve masks → per-region stats → scene →
decide (rules baseline + optional LLM refine) → looks → apply pixel edits → emit.

The Lua/Rust scaffold of the original Lightroom-plugin product was set aside; the
*concepts* (rules-as-data, per-region stats, looks/intensity, "why" notes) live on here.
"""

import sys

__version__ = "0.3.0"

# Every way in (the `autoedit` command, the installer's launcher, the scripts) imports this first.
# Output to a pipe or a file on Windows takes the code page (cp1252), which has no "→": such a
# character prints as "?" instead of stopping the program. UTF-8 streams are left as they are.
for _stream in (sys.stdout, sys.stderr):
    if (getattr(_stream, "encoding", None) or "utf-8").lower().replace("-", "") != "utf8":
        try:
            _stream.reconfigure(errors="replace")
        except AttributeError:        # not one of io's text streams
            pass
