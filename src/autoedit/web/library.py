"""Local, read-only shoot analysis and compact batch receipts independent of server ports."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile

import numpy as np

from .. import paths
from . import inspection, projects, service


def _root(folder, profile):
    key = hashlib.sha256(os.fsencode(os.path.realpath(folder))).hexdigest()
    return Path(paths.profile_dir(profile) or paths.default_profile_dir()) / "receipts" / key


def remember(job, profile):
    """Never keep secrets, filenames, image bytes, or editing options in the receipt."""
    if not job.items:
        return
    folder = os.path.dirname(job.items[0].src)
    try:
        root = _root(folder, profile)
        root.mkdir(parents=True, exist_ok=True)
        info = dict(at=job.created, total=len(job.items), status=job.status,
                    **{state: sum(i.status == state for i in job.items)
                       for state in ("review", "finished", "failed")})
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            target = Path(tmp) / "receipt.json"
            target.write_text(json.dumps(info), encoding="utf-8")
            target.replace(root / (hashlib.sha256(job.id.encode()).hexdigest() + ".json"))
        for path in sorted(root.glob("*.json"), key=os.path.getmtime, reverse=True)[50:]:
            path.unlink(missing_ok=True)
    except (ValueError, OSError):
        pass  # Receipts cannot turn a completed export into an error.


def measure(rgb):
    """Report preview detail including texture, separately from native noise."""
    lum = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
    delta = np.diff(lum, n=2, axis=1)
    # Spatial colour samples for ranking similar frames, never training labels.
    from PIL import Image
    samples = Image.fromarray((rgb.clip(0, 1) * 255).astype(np.uint8)).resize((8, 8), Image.Resampling.BOX)
    return dict(samples=np.asarray(samples).ravel().tolist(), brightness=float(lum.mean()), contrast=float(lum.std()),
                color=float((rgb.max(axis=2) - rgb.min(axis=2)).mean()),
                warmth=float((rgb[:, :, 0] - rgb[:, :, 2]).mean()),
                highlights=float((rgb.max(axis=2) >= 1).mean()), shadows=float((rgb.min(axis=2) <= 0).mean()),
                detail=float(np.median(np.abs(delta))) if delta.size else 0.0)


def handle(action, payload, profile=None):
    folder = payload.get("dir")
    if not isinstance(folder, str) or not folder:
        raise ValueError("Choose a folder first")
    service.ensure_allowed(folder)
    root = Path(folder).resolve(strict=True)
    if action == "history":
        records = []
        for file in sorted(_root(root, profile).glob("*.json"), key=os.path.getmtime, reverse=True)[:50]:
            try:
                if file.stat().st_size < 1024:
                    records.append(json.loads(file.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                continue
        return {"runs": records}
    if action == "recovery":
        return {"project": projects.recover(folder, profile)}
    files = payload.get("files")
    if not isinstance(files, list) or not 1 <= len(files) <= 10_000:
        raise ValueError("Choose photos in the current folder")
    if action == "measure" and len(files) > 12:
        raise ValueError("Measure at most 12 photos at once")
    results, taken, size = [], set(), 0
    output = root / "AutoEdit Exports"
    if action == "preflight":
        service.ensure_allowed(str(output))
        if output.is_symlink() or (output.exists() and not output.is_dir()) or not os.access(output if output.exists() else root, os.W_OK):
            raise ValueError("Choose a writable export folder without a link.")
    elif action != "measure":
        raise ValueError("Unknown library action")
    for file in files:
        if not isinstance(file, str) or Path(file).resolve().parent != root:
            raise ValueError("Choose photos in the current folder")
        service.ensure_allowed(file)
        try:
            service.check_image(file)
            if action == "measure":
                image = service.load_image(file)
                noise = inspection.noise_sample(image.rgb)
                small = service.downscale_long_edge(image, 512)
                del image
                results.append({"file": file, "noise": noise, **measure(small.rgb)})
            else:
                stem = Path(file).stem
                size += os.path.getsize(file)
                conflict = stem.casefold() in taken or any((output / (stem + ext)).exists()
                    for ext in (".jpg", ".png", ".tif", ".tiff", ".webp", ".autoedit.json"))
                taken.add(stem.casefold())
                results.append({"file": file, "conflict": conflict})
        except (ValueError, OSError, RuntimeError) as e:
            results.append({"file": file, "error": str(e)})
    if action == "measure":
        return {"items": results}
    return {"items": results, "output": str(output), "estimate": size, "free": shutil.disk_usage(root).free}
