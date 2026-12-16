"""Explicit local selection requests. Never run the decider or send the photo away."""
import base64
import io

import numpy as np
from PIL import Image, ImageFilter

from ..concepts import meta_for
from ..segment import refine, selections as masks
from . import inspection, service


def _decode(data, size):
    prefix = "data:image/png;base64,"
    if not isinstance(data, str) or not data.startswith(prefix) or len(data) > 8_000_000:
        raise ValueError("Use a transparent PNG mask under 6 MB")
    buf = io.BytesIO(base64.b64decode(data[len(prefix):], validate=True))
    with Image.open(buf, formats=["PNG"]) as img:
        if img.mode != "RGBA" or img.size != size or img.is_animated:
            raise ValueError("Mask must match the source canvas")
        return img.getchannel("A")


def _candidates(raw, rule, shape):
    accepted, rejected = [], []
    for region in sorted(raw, key=lambda obj: -obj.score):
        m = region.mask
        area = float(m.mean())
        reason = []
        if region.score < rule.min_score:
            reason.append(f"match below {rule.min_score:g}")
        if area < rule.min_coverage or not m.any():
            reason.append(f"area below {rule.min_coverage:.3%}")
        info = dict(score=region.score, area=area)
        if reason:
            rejected.append(dict(info, reason=", ".join(reason)))
        elif len(accepted) < 24:
            accepted.append((m, info))
    count = np.zeros(shape, np.uint8)
    for m, _ in accepted:
        count += m
    found = []
    for m, info in accepted:
        a = m.astype(np.uint8) * 255
        inner = np.asarray(Image.fromarray(a).filter(ImageFilter.MinFilter(3)))
        y, x = np.nonzero(m)
        found.append(dict(info, alpha=service._png_alpha(a), x=float(x.mean() / shape[1]),
                          y=float(y.mean() / shape[0]), overlap=float((count[m] > 1).mean()),
                          rim=float((inner[m] == 0).mean())))
    return dict(candidates=sorted(found, key=lambda obj: obj["x"]), rejected=rejected[:24],
                omitted=len(raw) - len(found) - min(len(rejected), 24))


def handle(action, payload, configs_dir=None, profile=None):
    path = payload.get("file")
    if not isinstance(path, str) or not path or not service.is_supported(path):
        raise ValueError("Choose a supported photo")
    service.ensure_allowed(path)
    token = masks.source(path)
    if action != "open" and payload.get("source") != token:
        raise ValueError("The source file changed. Reopen the photo before editing.")
    if action == "read":
        return {"alpha": service._png_alpha(np.asarray(masks.read(profile, token, payload.get("asset"))))}
    cfg = service.make_cfg({k: payload[k] for k in ("backend", "raw_mode", "fast_analysis",
                            "lens_ca", "lens_vignette", "raw_recover") if k in payload},
                           configs_dir, profile)
    work, proxy = service._preview_images(path, cfg, masks.MAX_EDGE)
    if proxy is None:
        proxy = service.downscale_long_edge(work, cfg.analysis_long_edge)
    if action == "open":
        return dict(source=token, image=service._img_b64(proxy.rgb, masks.MAX_EDGE),
                    width=proxy.width, height=proxy.height, controls=service.editor_sliders()[0],
                    edges=masks.EDGES, limit=masks.LIMIT)
    if action == "find":
        name = refine.name(payload.get("name"))
        pipe = service.build_pipeline(cfg)
        with service.INFERENCE_LOCK:
            found = pipe.segmenter.instances(proxy, name)
        return dict(_candidates(found, meta_for(name, pipe.meta), proxy.rgb.shape[:2]),
                    approximate=not pipe.segmenter.open_vocabulary)
    if action in ("save", "refine"):
        mask = _decode(payload.get("png"), (proxy.width, proxy.height))
        if action == "save":
            return {"asset": masks.save(profile, token, mask)}
        edge = masks.edge_options(payload.get("edge"))
        refined = np.asarray(masks.refined(mask, edge))
        result = {"alpha": service._png_alpha(refined), "area": float(refined.mean() / 255)}
        if payload.get("inspect") is True:
            result["boundary"], low = inspection.boundary(proxy.rgb, refined)
            result["low"] = service._png_alpha(low)
        return result
    raise ValueError("Unknown selection action")
