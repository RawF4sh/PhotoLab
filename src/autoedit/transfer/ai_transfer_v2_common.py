"""Color conversion, source masks and coarse registration for Transfer V2."""
from __future__ import annotations

import io
import warnings

import cv2
import numpy as np
from PIL import Image, ImageCms, ImageOps

MAX_PIXELS = 120_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS
REGIONS = ("sky", "clouds", "water", "foliage", "grass", "rock", "mountain",
           "snow", "building", "road", "ground", "sand", "person", "clothing")


class ReferenceMismatch(ValueError):
    """A reference cannot safely be mapped to this original."""


WORK_LONG = 1400        # long edge (px) for feature matching (speed vs. accuracy)
MIN_INLIERS = 25        # below this -> low confidence -> fall back to resize
MIN_INLIER_RATIO = 0.30 # inliers / good-matches; below this -> fall back
RANSAC_THRESH = 4.0     # px reprojection tolerance (at WORK_LONG res)
LOWE_RATIO = 0.75       # Lowe ratio test for SIFT/ORB knn matches
# Reject degenerate homographies via the warped gemini quad (rotation-agnostic,
# so it tolerates the legitimate gem->orig scale AND EXIF-rotation differences):
AREA_LO = 0.20          # warped-gemini area must be >= this x original area
AREA_HI = 5.00          # ... and <= this x original area


def _to_work(img_rgb, long_edge=WORK_LONG):
    """Downscale an RGB array to `long_edge` long edge; return (gray_u8, scale)."""
    h, w = img_rgb.shape[:2]
    s = long_edge / max(h, w)
    if s < 1.0:
        img_rgb = cv2.resize(img_rgb, (max(1, int(round(w * s))), max(1, int(round(h * s)))),
                             interpolation=cv2.INTER_AREA)
    else:
        s = 1.0
    gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY)
    return gray, s


def _match_homography(orig_rgb, gem_rgb):
    """Estimate H mapping gemini(work) -> original(work). Returns (H_work, info).

    H_work maps points in the gemini working image to the original working image.
    info carries detector, n_good, n_inliers, inlier_ratio.
    """
    g_orig, s_orig = _to_work(orig_rgb)
    g_gem, s_gem = _to_work(gem_rgb)

    info = {"detector": None, "n_good": 0, "n_inliers": 0, "inlier_ratio": 0.0,
            "s_orig": s_orig, "s_gem": s_gem}

    def _try(detector_name):
        if detector_name == "SIFT":
            det = cv2.SIFT_create(nfeatures=4000)
            norm = cv2.NORM_L2
        else:
            det = cv2.ORB_create(nfeatures=6000)
            norm = cv2.NORM_HAMMING
        k1, d1 = det.detectAndCompute(g_gem, None)   # source = gemini
        k2, d2 = det.detectAndCompute(g_orig, None)  # dest   = original
        if d1 is None or d2 is None or len(k1) < 10 or len(k2) < 10:
            return None
        bf = cv2.BFMatcher(norm)
        knn = bf.knnMatch(d1, d2, k=2)
        good = [m for m, n in (p for p in knn if len(p) == 2) if m.distance < LOWE_RATIO * n.distance]
        if len(good) < 10:
            return None
        src = np.float32([k1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst = np.float32([k2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
        H, mask = cv2.findHomography(src, dst, cv2.RANSAC, RANSAC_THRESH)
        if H is None:
            return None
        inl = int(mask.sum())
        return H, len(good), inl, det

    best = None
    for name in ("SIFT", "ORB"):
        try:
            r = _try(name)
        except cv2.error:
            r = None
        if r is None:
            continue
        H, n_good, inl, _ = r
        ratio = inl / max(1, n_good)
        if best is None or inl > best[3]:
            best = (name, H, n_good, inl, ratio)
        # SIFT is preferred; accept immediately if it's already solid
        if name == "SIFT" and inl >= MIN_INLIERS and ratio >= MIN_INLIER_RATIO:
            break

    if best is None:
        return None, info
    name, H, n_good, inl, ratio = best
    info.update({"detector": name, "n_good": n_good, "n_inliers": inl,
                 "inlier_ratio": round(ratio, 4)})
    return H, info


def _scale_homography(H_work, s_gem, s_orig):
    """Lift a homography from working res to full res.

    H_work maps gem_work -> orig_work. Full-res points relate by:
       p_work = s * p_full  (per image).
    So H_full = D(1/s_orig) @ H_work @ D(s_gem)  where D(k)=diag(k,k,1).
    """
    Dg = np.diag([s_gem, s_gem, 1.0])         # gem_full -> gem_work
    Do_inv = np.diag([1.0 / s_orig, 1.0 / s_orig, 1.0])  # orig_work -> orig_full
    return Do_inv @ H_work @ Dg


def _homography_sane(H_full, gW, gH, oW, oH):
    """Reject degenerate warps by inspecting where the gemini corners land.

    Rotation-agnostic: warps gemini's 4 full-res corners by H_full and checks the
    resulting quad is finite, convex (non-self-intersecting), and covers a sane
    fraction of the original canvas. This tolerates the legitimate gem->orig
    upscale and any EXIF-induced 90 deg rotation, while killing collapsed/flipped
    homographies from spurious matches.
    """
    if H_full is None or not np.all(np.isfinite(H_full)):
        return False
    corners = np.float32([[0, 0], [gW, 0], [gW, gH], [0, gH]]).reshape(-1, 1, 2)
    warped = cv2.perspectiveTransform(corners, H_full).reshape(-1, 2)
    if not np.all(np.isfinite(warped)):
        return False
    # signed area via shoelace; |area| in original-canvas units
    x, y = warped[:, 0], warped[:, 1]
    signed = 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)
    area = abs(signed)
    canvas = float(oW * oH)
    if area < AREA_LO * canvas or area > AREA_HI * canvas:
        return False
    # convexity: all cross products of consecutive edges share a sign
    v = np.roll(warped, -1, axis=0) - warped
    cross = v[:, 0] * np.roll(v[:, 1], -1) - v[:, 1] * np.roll(v[:, 0], -1)
    if not (np.all(cross > 0) or np.all(cross < 0)):
        return False
    return True


def _open_srgb(path):
    if str(path).lower().endswith((".heic", ".heif")):
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError as exc:
            raise ValueError("HEIC decoder unavailable; normalize the source to PNG first") from exc
    raw = Image.open(path)
    try:
        if raw.width * raw.height > MAX_PIXELS:
            raise ValueError(f"Source exceeds the {MAX_PIXELS // 1_000_000} MP limit")
        profile = raw.info.get("icc_profile")
        # EXIF orientation is consumed once, and removed from the new export.
        ImageOps.exif_transpose(raw, in_place=True)
        if profile:
            try:
                converted = ImageCms.profileToProfile(
                    raw, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                    ImageCms.createProfile("sRGB"), outputMode="RGB")
                raw.close()
                return converted
            except (ImageCms.PyCMSError, OSError, ValueError):
                warnings.warn("Unusable embedded color profile; using decoded RGB", stacklevel=2)
        if raw.mode == "RGB":
            raw.load()
            return raw
        converted = raw.convert("RGB")
        raw.close()
        return converted
    except Exception:
        raw.close()
        raise


def _lab(rgb):
    return cv2.cvtColor(np.asarray(rgb, np.float32) / 255., cv2.COLOR_RGB2LAB)


def _rgb(lab):
    return np.clip(cv2.cvtColor(lab.astype(np.float32), cv2.COLOR_LAB2RGB), 0., 1.)


def _blur(array, sigma):
    return cv2.GaussianBlur(array.astype(np.float32), (0, 0), float(sigma),
                            borderType=cv2.BORDER_REFLECT_101)


def _smooth(array, weight, sigma):
    divisor = _blur(weight, sigma)
    numerator = _blur(array * (weight[..., None] if array.ndim == 3 else weight), sigma)
    return numerator / np.maximum(divisor[..., None] if array.ndim == 3 else divisor, 1e-5)


def _structure(src, dst, valid):
    """Locally normalized detail correlation tolerates large exposure changes."""
    a = cv2.cvtColor(src, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.
    b = cv2.cvtColor(dst, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.
    a -= _blur(a, 3.)
    b -= _blur(b, 3.)
    aa, bb, ab = _blur(a*a, 12), _blur(b*b, 12), _blur(a*b, 12)
    corr = ab / np.sqrt(np.maximum(aa * bb, 1e-9))
    textured = (aa > 2e-5) & (bb > 2e-5) & (valid > .95)
    value = float(np.median(corr[textured])) if textured.sum() > 100 else 0.
    # Textureless skies cannot demonstrate correspondence, but may borrow the
    # confidence of the surrounding successfully matched frame.
    local = np.where((aa > 2e-5) & (bb > 2e-5), np.clip((corr-.10)/.65, 0, 1), .65)
    local = _blur(local, 5) * valid
    return value, local.astype(np.float32)


def _align(source, reference):
    h, w = source.shape[:2]
    rh, rw = reference.shape[:2]
    matrix, info = _match_homography(source, reference)
    chosen, method = None, None
    if matrix is not None and info["n_inliers"] >= 25 and info["inlier_ratio"] >= .30:
        matrix = _scale_homography(matrix, info["s_gem"], info["s_orig"])
        if _homography_sane(matrix, rw, rh, w, h):
            # Mirroring is never an acceptable image-grade registration.
            quad = cv2.perspectiveTransform(np.float32([
                [0, 0], [rw, 0], [rw, rh], [0, rh]]).reshape(-1, 1, 2), matrix)
            if cv2.contourArea(quad, oriented=True) > 0:
                chosen, method = matrix, "homography_" + info["detector"]
    if chosen is None:
        resized = cv2.resize(reference, (w, h), interpolation=cv2.INTER_AREA)
        correlation, _ = _structure(source, resized, np.ones((h, w), np.float32))
        # This fallback is explicitly verified, unlike historical plain resize.
        if abs((rw/rh)/(w/h)-1) < .025 and correlation >= .82:
            chosen = np.diag([w/rw, h/rh, 1.])
            method = "verified_same_frame_resize"
        else:
            raise ReferenceMismatch("Gemini changed the scene/framing too much, or correspondence is uncertain. "
                                    f"No safe alignment (inliers={info['n_inliers']}, correlation={correlation:.2f}).")
    aligned = cv2.warpPerspective(reference, chosen, (w, h), flags=cv2.INTER_LINEAR,
                                 borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    valid = cv2.warpPerspective(np.ones((rh, rw), np.float32), chosen, (w, h),
                               flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    valid = cv2.erode((valid > .999).astype(np.float32), np.ones((5, 5), np.uint8))
    coverage = float(valid.mean())
    correlation, confidence = _structure(source, aligned, valid)
    if coverage < .55 or correlation < .30:
        raise ReferenceMismatch(f"Insufficient verified scene overlap: {coverage:.0%}; "
                                f"structure correlation {correlation:.2f}.")
    record = {"method": method, "inliers": int(info["n_inliers"]),
              "inlier_ratio": float(info["inlier_ratio"]), "coverage": coverage,
              "structure_correlation": correlation, "matrix_work": chosen.tolist(),
              "trusted_fraction": float((confidence > .45).mean())}
    return aligned, valid, confidence, record


def _load_masks(path, shape, orientation=1):
    if not path:
        return {}
    h, w = shape
    result = {}
    with np.load(path, allow_pickle=False) as data:
        for key in (*REGIONS, "face", "skin", "hair", "eyes", "teeth"):
            if key not in data or data[key].ndim != 2:
                continue
            mask = np.nan_to_num(data[key].astype(np.float32))
            ratio = mask.shape[1]/mask.shape[0]
            if abs(ratio/(w/h)-1) > .07:
                if orientation in (5, 6, 7, 8) and abs((1/ratio)/(w/h)-1) < .07:
                    if orientation == 5:
                        mask = mask.T
                    elif orientation == 6:
                        mask = np.rot90(mask, -1)
                    elif orientation == 7:
                        mask = np.rot90(mask.T, 2)
                    else:
                        mask = np.rot90(mask, 1)
                else:
                    raise ValueError("Mask geometry does not match the normalized original")
            if mask.max() > 1:
                mask /= 255. if mask.max() > 2 else mask.max()
            result[key] = np.clip(cv2.resize(mask, (w, h)), 0, 1)
    return result


def _faces(source, masks):
    """Independent face instances, source-only; cached SAM faces augment Haar."""
    h, w = source.shape[:2]
    boxes = []
    cached = masks.get("face", masks.get("skin"))
    if cached is not None:
        count, _, stats, _ = cv2.connectedComponentsWithStats((cached > .35).astype(np.uint8))
        for x, y, bw, bh, area in sorted(stats[1:count], key=lambda s: -s[4]):
            if area >= 48 and bw >= 8 and bh >= 8:
                if any(max(0, min(x+bw, xx+ww*1.1)-max(x, xx-ww*.1)) *
                       max(0, min(y+bh, yy+hh*1.1)-max(y, yy-hh*.1)) > .3*bw*bh
                       for xx, yy, ww, hh in boxes):
                    continue
                boxes.append((int(x), int(y), int(bw), int(bh)))
    if boxes:
        return boxes
    gray = cv2.cvtColor(source, cv2.COLOR_RGB2GRAY)
    gray = cv2.createCLAHE(2., (8, 8)).apply(gray)
    for name, flip in (("haarcascade_frontalface_default.xml", False),
                       ("haarcascade_profileface.xml", False),
                       ("haarcascade_profileface.xml", True)):
        detector = cv2.CascadeClassifier(cv2.data.haarcascades + name)
        if detector.empty():
            continue
        found = detector.detectMultiScale(cv2.flip(gray, 1) if flip else gray,
                                         scaleFactor=1.12, minNeighbors=7, minSize=(26, 26))
        for x, y, bw, bh in found:
            if flip:
                x = w-x-bw
            crop_lab = _lab(source[y:y+bh, x:x+bw])
            plausible_skin = ((crop_lab[..., 1] > 2.) & (crop_lab[..., 1] < 32.) &
                              (crop_lab[..., 2] > -2.) & (crop_lab[..., 2] < 40.))
            if float(plausible_skin.mean()) < .22:
                continue
            if "person" in masks and float(masks["person"][y:y+bh, x:x+bw].mean()) < .25:
                continue
            # Suppress duplicate detections, not separate people.
            if any(max(0, min(x+bw, xx+ww)-max(x, xx)) *
                   max(0, min(y+bh, yy+hh)-max(y, yy)) > .4*min(bw*bh, ww*hh)
                   for xx, yy, ww, hh in boxes):
                continue
            boxes.append((int(x), int(y), int(bw), int(bh)))
    return boxes


def _sample(array, x0, y0, tw, th, full_w, full_h):
    h, w = array.shape[:2]
    xs = (np.arange(x0, x0+tw, dtype=np.float32)+.5)*w/full_w-.5
    ys = (np.arange(y0, y0+th, dtype=np.float32)+.5)*h/full_h-.5
    map_x, map_y = np.meshgrid(xs, ys)
    return cv2.remap(array, map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
