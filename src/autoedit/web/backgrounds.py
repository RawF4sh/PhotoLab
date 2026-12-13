"""Photo-mode artwork. Only an explicit accept changes the active background."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import tempfile

from .. import emit, paths
from ..segment.selections import source
from . import edit_steps, projects, service
from .artwork import _require, _save, _read, _export, describe


def _path(folder, digest):
    _require(isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest),
             "Choose a background from this photo.")
    return folder / (digest + ".png")


def _digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _render(file, folder, options, configs_dir, profile):
    # Do not allow this local-only operation to activate a remote model, even through
    # a saved preset. Never feed the full-res photo or its masks to an assistant.
    _require(isinstance(options, dict))
    opts, _ = edit_steps.fold({**options, "decider": "rules", "allow_cloud": False,
                               "local_only": True, "translator": "off"}, service.editor_sliders()[0])
    result = service._edit(str(file), opts, configs_dir, profile, native=True)
    folder.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        candidate = Path(tmp) / "render.png"
        emit.write_image(result["out"], str(candidate), fmt="png",
                         **emit.finish_args(result["result"], result["cfg"]))
        digest = _digest(candidate)
        path = _path(folder, digest)
        if not path.exists():
            candidate.replace(path)
    return digest


def handle(action, payload, profile=None, configs_dir=None):
    path = payload.get("photo")
    _require(isinstance(path, str) and path, "Choose the source photo.")
    service.ensure_allowed(path)
    service.check_image(path)
    file = Path(path).resolve(strict=True)
    service.ensure_allowed(str(file))
    root = Path(paths.profile_dir(profile) or paths.default_profile_dir()) / "backgrounds" / source(file)
    pointer = root / "current"
    def current():
        return pointer.read_text(encoding="ascii") if pointer.exists() else ""

    def preview(digest):
        image = _path(root, digest)
        _require(image.is_file() and _digest(image) == digest, "This background is missing or changed.")
        return describe(image)

    def document(digest):
        return root / (digest + ".json")

    if action == "background":
        projects.require_automatic_export(str(file), projects.manual_sources(str(file.parent), profile))
        candidate = _render(file, root, payload.get("options"), configs_dir, profile)
        active = current()
        return {"current": active, "digest": candidate, "proposed": preview(candidate),
                "previous": preview(active) if active and active != candidate else None,
                "history": [f.stem for f in sorted(root.glob("*.accepted"), key=os.path.getmtime,
                                                    reverse=True) if f.stem != active]}

    digest = payload.get("digest")
    image = _path(root, digest)
    draft = document(digest)
    if action == "inspect":
        _require(image.with_suffix(".accepted").exists())
        return preview(digest)
    with projects.transaction(str(file.parent), profile):
        active = current()
        if action == "accept":
            _require(active == payload.get("current"), "The background changed. Reopen Artwork.")
            info = preview(digest)
            if active and active != digest and not draft.exists():
                # A new canvas keeps layer coordinates. Returning to a saved revision
                # reopens that revision's own layers. Neither can overwrite the other.
                layers, _ = _read(document(active))
                if layers:
                    _save(draft, file, profile, {"revision": "", "layers": layers})
            image.with_suffix(".accepted").touch()
            if active != digest:
                with tempfile.TemporaryDirectory(dir=root) as tmp:
                    target = Path(tmp) / "current"
                    target.write_text(digest, encoding="ascii")
                    target.replace(pointer)
            layers, revision = _read(draft)
            return dict(info, layers=layers, revision=revision, digest=digest)
        _require(active == digest, "The background changed. Reopen Artwork.")
        if action == "save":
            return _save(draft, file, profile, payload)
        _require(action == "export" and _digest(image) == digest, "Choose a current background.")
        destination = file.parent / "AutoEdit Exports"
        service.ensure_allowed(str(destination))
        _require(not destination.is_symlink(), "Choose an unlinked export folder.")
        destination.mkdir(exist_ok=True)
        return _export(destination / file.name, describe(image, full=True), payload)
