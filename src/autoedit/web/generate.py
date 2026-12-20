"""F152: a new version of one photo from Gemini, carried back onto the full-size photo.

Registered as tools (tools_jobs.TOOLS): generate, generate_transfer, generate_save, generate_status.
Runs live in memory; their files live in one session folder that is removed at exit. The key comes
only from the request body and the prompt only goes to the client: neither is logged, stored, put
in a result, a job record or a file. Only the reduced, metadata-free JPEG and the prompt leave
the computer; the full-size picture and the transfer stay here.
"""

from __future__ import annotations

import atexit
import io
import os
import re
import shutil
import tempfile
import threading
import uuid
from collections import OrderedDict

from PIL import Image

from .. import transfer
from ..decide import gemini_image
from ..decide.gemini import Unavailable
from . import service

_CLIENT = gemini_image.GeminiImage()    # one per app process, so the session count is shared
MAX_RUNS = 12
_ID = re.compile(r"[0-9a-f]{16}\Z")
_LOCK = threading.Lock()
_RUNS: OrderedDict = OrderedDict()      # run id -> {"dir", "stem", "files", "details", "model", "source_size", "generated_size"}
_ROOT = None
_ROOT_LOCK = threading.Lock()
# Body fields that are this command's own: the rest is the page's edit options, as /run-one takes them.
# The export preset and output naming are dropped, so the full-size source is the edit itself.
_OWN = {"dir", "file", "prompt", "gemini_api_key", "api_key", "allow_generate", "allow_cloud", "generated_details",
        "export", "out_dir", "out_name", "out_subdir", "out_long_edge", "id", "kind", "assist_prompt", "assist_style"}
_NO_TRANSFER = "The full-size transfer could not be finished. Gemini's own picture is kept."
_REFUSED = ("The full-size transfer refused this pair: Gemini's picture does not match your photo closely "
            "enough to be carried onto it. Gemini's own picture is kept.")


def _root() -> str:
    global _ROOT
    with _ROOT_LOCK:
        if _ROOT is None:
            _ROOT = tempfile.mkdtemp(prefix="autoedit-generate-")
            atexit.register(shutil.rmtree, _ROOT, True)
        return _ROOT


def _unavailable(error: Unavailable) -> dict:
    return {"status": "unavailable", "reason": error.reason, "message": str(error), "count": _CLIENT.count.status()}


def _precheck(p: dict) -> None:
    """Every refusal that needs no picture, before anything heavy and before anything is sent."""
    if not transfer.available():
        raise Unavailable("opencv", "The full-size transfer needs OpenCV, which is not installed here. Nothing was sent.")
    if p.get("allow_generate") is not True:
        raise Unavailable("consent", "Allow this request to send a copy of your photo (up to 2560 pixels) and your prompt to Google first. Nothing was sent.")
    key = p.get("gemini_api_key")       # only the body: never the environment, a setting or a file
    if not isinstance(key, str) or not key:
        raise Unavailable("missing_key", "Add a Gemini API key for this session. Nothing was sent.")
    if len(key) > 512 or any(not 33 <= ord(c) <= 126 for c in key):
        raise Unavailable("missing_key", "The Gemini API key has an invalid format. Nothing was sent.")
    prompt = p.get("prompt")
    if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > gemini_image.MAX_PROMPT:
        raise Unavailable("invalid_prompt", "Enter a prompt of 1 to 12,000 characters. Nothing was sent.")
    if _CLIENT.count.status()["remaining_calls"] < 1:
        raise Unavailable("budget", "This app session has reached its limit of Gemini picture requests. Nothing was sent.")


def _details(p: dict) -> bool:
    v = p.get("generated_details", True)
    if not isinstance(v, bool):
        raise ValueError("generated_details must be true or false")
    return v


def _copy_to_send(source: str) -> bytes:
    """`source` reduced to at most 2560 px, RGB, sRGB pixels, JPEG 92, with no metadata at all."""
    with Image.open(source) as opened:
        rgb = opened.convert("RGB")
    rgb.thumbnail((gemini_image.MAX_SIDE, gemini_image.MAX_SIDE), Image.LANCZOS)    # never enlarges
    clean = Image.frombytes("RGB", rgb.size, rgb.tobytes())     # a new picture: no EXIF, GPS, XMP, profile or thumbnail
    out = io.BytesIO()
    clean.save(out, "JPEG", quality=92)
    return out.getvalue()


def _size(path: str) -> list:
    with Image.open(path) as im:
        return list(im.size)


def _transfer(run: dict, details: bool) -> dict:
    """The local transfer. A pair it refuses or a failure never costs the generated picture."""
    files, new = run["files"], os.path.join(run["dir"], "transferred-new.jpg")
    try:
        if os.path.exists(new):
            os.remove(new)
        transfer.run(files["source"], files["generated"], new, generated_details=details)
        os.replace(new, os.path.join(run["dir"], "transferred.jpg"))
    except Exception as error:      # nothing of the error is shown: it can name paths
        if os.path.exists(new):
            os.remove(new)
        return {"status": "refused", "message": _REFUSED if isinstance(error, ValueError) else _NO_TRANSFER}
    files["transferred"], run["details"] = os.path.join(run["dir"], "transferred.jpg"), details
    return {"status": "ok", "message": "The edit was carried onto the full-size photo."}


def _pictures(run: dict) -> list:
    return [k for k in ("source", "generated", "transferred") if k in run["files"]]


def _find(run_id) -> dict:
    with _LOCK:
        run = _RUNS.get(run_id) if isinstance(run_id, str) and _ID.fullmatch(run_id) else None
    if run is None:
        raise ValueError("That run is no longer available. Generate again.")
    return run


def _register(run_id: str, run: dict) -> None:
    with _LOCK:
        _RUNS[run_id] = run
        old = [_RUNS.popitem(last=False)[1] for _ in range(max(0, len(_RUNS) - MAX_RUNS))]
    for r in old:
        shutil.rmtree(r["dir"], ignore_errors=True)


def run(p, configs_dir, profile, log) -> dict:
    """The `generate` tool. See the spec F152 for the body; returns the result dict."""
    file = p.get("file")
    if not isinstance(file, str) or not isinstance(p.get("dir", ""), str):
        raise ValueError("file and dir must be paths as text")
    path = os.path.join(p.get("dir") or "", file)
    service.ensure_allowed(path)
    details = _details(p)
    try:
        _precheck(p)
    except Unavailable as error:
        return _unavailable(error)
    run_id = uuid.uuid4().hex[:16]
    folder = os.path.join(_root(), run_id)
    try:
        log("Rendering your edit at full size")
        opts = {k: v for k, v in p.items() if k not in _OWN}
        opts.update(local_only=True, decider="rules", allow_cloud=False, translator="off",
                    out_format="png", metadata="none", history=False)
        source = service.run_one(path, os.path.join(folder, "render"), opts, configs_dir, profile)["image_out"]
        sent = _copy_to_send(source)
        log("Asking Gemini for a new version")
        try:
            answer = _CLIENT.edit(image=sent, prompt=p["prompt"], api_key=p["gemini_api_key"], allow_generate=True)
        except Unavailable as error:
            shutil.rmtree(folder, ignore_errors=True)
            return _unavailable(error)
    except BaseException:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    with Image.open(io.BytesIO(answer["image"])) as g:
        ext = ".png" if g.format == "PNG" else ".jpg"
    generated = os.path.join(folder, "generated" + ext)
    try:
        with open(generated, "wb") as fh:
            fh.write(answer["image"])
    except BaseException:       # no picture to keep (a full disk): leave no full-size render behind either
        shutil.rmtree(folder, ignore_errors=True)
        raise
    run_ = {"dir": folder, "stem": os.path.splitext(os.path.basename(path))[0], "details": details, "id": run_id,
            "photo": os.path.abspath(path),
            "files": {"source": source, "generated": generated}, "model": answer["model"],
            "source_size": _size(source), "generated_size": _size(generated)}
    _register(run_id, run_)
    log("Carrying the edit onto the full-size photo")
    return _answer(run_, _transfer(run_, details))


def _answer(run_: dict, outcome: dict) -> dict:
    """What the page gets for a run; kept with the run, so a page that lost the answer can ask again."""
    run_["answer"] = {"status": "ok", "id": run_["id"], "pictures": _pictures(run_), "source_size": run_["source_size"],
                      "generated_size": run_["generated_size"], "transfer": outcome,
                      "generated_details": run_["details"], "model": run_["model"]}
    return {**run_["answer"], "count": _CLIENT.count.status()}


def redo(p, configs_dir, profile, log) -> dict:
    """The `generate_transfer` tool: only the local transfer again. Sends nothing, leaves the count alone."""
    run_ = _find(p.get("id"))
    details = _details(p)
    log("Carrying the edit onto the full-size photo")
    return _answer(run_, _transfer(run_, details))


def save(p, configs_dir, profile, log) -> dict:
    """The `generate_save` tool: copy a picture of a run into out_dir under a new name, never over a file."""
    run_ = _find(p.get("id"))
    kind, out_dir = p.get("kind"), p.get("out_dir")
    if kind not in ("transferred", "generated") or not isinstance(out_dir, str) or not out_dir:
        raise ValueError("kind must be transferred or generated, and out_dir a folder")
    service.ensure_allowed(out_dir)
    src = run_["files"].get(kind)
    if not src:
        raise ValueError("This run has no full-size transfer to save.")
    ext = ".jpg" if kind == "transferred" else os.path.splitext(src)[1]
    base = run_["stem"] + ("-gemini" if kind == "transferred" else "-gemini-direct")
    os.makedirs(out_dir, exist_ok=True)
    n = 1
    while True:
        dest = os.path.join(out_dir, base + ("" if n == 1 else f"-{n}") + ext)
        try:
            with open(src, "rb") as a, open(dest, "xb") as b:     # "x": an existing file is never touched
                shutil.copyfileobj(a, b)
            return {"path": dest}
        except FileExistsError:
            n += 1


def status(p, configs_dir, profile, log) -> dict:
    ok = transfer.available()
    # A paid picture must not be lost because the page lost its answer: `file` asks for that photo's last run.
    file, last = p.get("file"), None
    if isinstance(file, str) and file:
        with _LOCK:
            last = next((r["answer"] for r in reversed(_RUNS.values())
                         if r["photo"] == os.path.abspath(file) and "answer" in r), None)
    return {**({"last": last} if last else {}), "available": ok, "missing": "" if ok else "opencv", "count": _CLIENT.count.status(),
            "model": gemini_image.MODEL, "image_size": gemini_image.IMAGE_SIZE, "max_side": gemini_image.MAX_SIDE}


def picture(run_id, kind):
    """(path, media type) of one picture of a run, or None for an unknown run or kind."""
    with _LOCK:
        run_ = _RUNS.get(run_id) if isinstance(run_id, str) and _ID.fullmatch(run_id) else None
    path = run_["files"].get(kind) if run_ and isinstance(kind, str) else None
    if not path or not os.path.isfile(path):
        return None
    return path, "image/png" if path.endswith(".png") else "image/jpeg"
