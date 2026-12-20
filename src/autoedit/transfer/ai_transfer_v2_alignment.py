"""Reference-scale registration for Transfer V2.

The source is only resized, never warped. A verified <=1280 px registration is
lifted with pixel-centre transforms and the reference is sampled once at the
larger working resolution. Restrained optical flow refines reference sampling;
failed flow retains the global registration and cannot authorize detail use.
Inputs must already be oriented RGB sRGB images, as returned by grade._open_srgb.
"""
from __future__ import annotations

import math
import time

import cv2
import numpy as np
from PIL import Image

try:
    from . import ai_transfer_v2_common as grade
except ImportError:
    import ai_transfer_v2_common as grade


VERSION = "ai-transfer-v2-alignment-1"
REGISTRATION_LONG = 1280
DEFAULT_MAX_WORK_LONG = 4096


def resize_matrix(old_size, new_size):
    """Map old pixel centres to new centres, including rounded-axis scales."""
    ow, oh = old_size
    nw, nh = new_size
    if min(ow, oh, nw, nh) <= 0:
        raise ValueError("Image sizes must be positive")
    sx, sy = nw / ow, nh / oh
    return np.array([[sx, 0., (sx - 1.) * .5],
                     [0., sy, (sy - 1.) * .5], [0., 0., 1.]], np.float64)


def lift_homography(matrix, source_registration_size, reference_registration_size,
                    source_work_size, reference_work_size):
    """Lift reference->source H without assuming equal/nominal resize scales."""
    source_up = resize_matrix(source_registration_size, source_work_size)
    reference_down = resize_matrix(reference_work_size, reference_registration_size)
    result = source_up @ np.asarray(matrix, np.float64) @ reference_down
    if not np.isfinite(result).all() or abs(result[2, 2]) < 1e-12:
        raise grade.ReferenceMismatch("Invalid lifted registration")
    return result / result[2, 2]


def _size_at(image, long_edge):
    scale = min(1., float(long_edge) / max(image.size))
    return max(1, round(image.width * scale)), max(1, round(image.height * scale))


def _resize(image, size):
    if image.size == size:
        return np.asarray(image).copy()
    with image.resize(size, Image.Resampling.LANCZOS) as resized:
        return np.asarray(resized).copy()


def _inverse_maps(matrix, width, height, flow=None):
    """Compose source->global-reference coordinates with reference-side flow."""
    inverse = np.linalg.inv(matrix)
    yy, xx = np.mgrid[:height, :width].astype(np.float32)
    if flow is not None:
        xx += flow[..., 0]
        yy += flow[..., 1]
    denominator = inverse[2, 0] * xx + inverse[2, 1] * yy + inverse[2, 2]
    safe = np.isfinite(denominator) & (np.abs(denominator) > 1e-8)
    denominator = np.where(safe, denominator, 1.)
    mx = ((inverse[0, 0] * xx + inverse[0, 1] * yy + inverse[0, 2]) / denominator).astype(np.float32)
    my = ((inverse[1, 0] * xx + inverse[1, 1] * yy + inverse[1, 2]) / denominator).astype(np.float32)
    mx[~safe] = -1.e4
    my[~safe] = -1.e4
    return mx, my


def _sample(reference, mx, my):
    h, w = reference.shape[:2]
    valid = (np.isfinite(mx) & np.isfinite(my) & (mx >= 1.) & (mx <= w - 2.) &
             (my >= 1.) & (my <= h - 2.)).astype(np.float32)
    sampled = cv2.remap(reference, mx, my, cv2.INTER_LINEAR,
                        borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    # Neither reflected borders nor partially interpolated black-edge pixels
    # enter fitting. Keep the invalid output black as well as confidence zero.
    sampled[valid == 0] = 0
    return sampled, valid


def _flow_gray(rgb):
    """Locally standardized log linear luminance: exposure gain cancels out."""
    srgb = rgb.astype(np.float32) / 255.
    linear = np.where(srgb <= .04045, srgb / 12.92,
                      ((srgb + .055) / 1.055) ** 2.4)
    luminance = cv2.transform(linear, np.array([[.2126, .7152, .0722]], np.float32))
    signal = np.log(np.maximum(luminance, .0003))
    sigma = max(4., max(rgb.shape[:2]) / 128.)
    mean = cv2.GaussianBlur(signal, (0, 0), sigma)
    residual = signal - mean
    variance = cv2.GaussianBlur(residual * residual, (0, 0), sigma)
    normalized = residual / np.sqrt(np.maximum(variance, .012 ** 2))
    return np.ascontiguousarray(np.clip(127.5 + normalized * 36., 0, 255).astype(np.uint8))


def _topology(flow):
    """Positive, modest local deformation; reject folds and severe shears."""
    uy, ux = np.gradient(flow[..., 0])
    vy, vx = np.gradient(flow[..., 1])
    determinant = (1. + ux) * (1. + vy) - uy * vx
    deformation = np.sqrt(ux * ux + uy * uy + vx * vx + vy * vy)
    good = (np.isfinite(determinant) & np.isfinite(deformation) &
            (determinant > .45) & (determinant < 2.) & (deformation < .85))
    return good, determinant


def _refine(source, global_reference, global_valid):
    h, w = source.shape[:2]
    # Fill invalid RGB before any spatial normalization: replacing only the
    # final gray border leaves its black pixels in neighbouring blur/statistics,
    # which can invent near-border motion even for an identical photo pair.
    reference_for_flow = global_reference.copy()
    reference_for_flow[global_valid < .99] = source[global_valid < .99]
    src, ref = _flow_gray(source), _flow_gray(reference_for_flow)
    # Invalid positions remain ineligible for flow regardless of this fill.
    ref[global_valid < .99] = src[global_valid < .99]
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    dis.setUseSpatialPropagation(True)
    forward = dis.calc(src, ref, None)
    backward = dis.calc(ref, src, None)
    finite = np.isfinite(forward).all(axis=2) & np.isfinite(backward).all(axis=2)
    forward = np.nan_to_num(forward, nan=0., posinf=0., neginf=0.)
    backward = np.nan_to_num(backward, nan=0., posinf=0., neginf=0.)
    yy, xx = np.mgrid[:h, :w].astype(np.float32)
    mx, my = xx + forward[..., 0], yy + forward[..., 1]
    back = cv2.remap(backward, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    roundtrip = np.linalg.norm(forward + back, axis=2)
    displacement = np.linalg.norm(forward, axis=2)
    target_valid = cv2.remap(global_valid, mx, my, cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_CONSTANT)
    scale = max(h, w) / REGISTRATION_LONG
    limit = min(12., max(2., 4. * scale))
    error_limit = min(1.75, max(.6, .65 * scale))
    topology, _ = _topology(forward)
    good = (finite & topology & (global_valid > .99) & (target_valid > .999) &
            (roundtrip < error_limit) & (displacement < limit))
    # Feather *inside* verified support, never blur reliability into failures.
    distance = cv2.distanceTransform(good.astype(np.uint8), cv2.DIST_L2, 3)
    feather_width = max(4., limit * 2.)
    weight = np.clip(distance / feather_width, 0., 1.)
    effective = forward * weight[..., None]
    # Feathering changes the Jacobian. Recheck the actual final map and remove
    # the surrounding support if a blended transition is excessively distorted.
    for _ in range(3):
        final_good, _ = _topology(effective)
        bad = good & ~final_good
        if not bad.any():
            break
        rejected = cv2.dilate(bad.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        good &= ~rejected
        distance = cv2.distanceTransform(good.astype(np.uint8), cv2.DIST_L2, 3)
        weight = np.clip(distance / feather_width, 0., 1.)
        effective = forward * weight[..., None]
    final_good, determinant = _topology(effective)
    # Any remaining pathological transition disables refinement for the pair.
    # Global registration remains available; detail confidence becomes zero.
    if not final_good.all():
        effective.fill(0.)
        weight.fill(0.)
        final_good, determinant = _topology(effective)
    support = weight * np.clip(1. - roundtrip / error_limit, 0., 1.) * global_valid
    record = {
        'method': 'DIS on locally normalized log linear luminance; bidirectional and topology gates',
        'max_displacement_px': limit, 'max_roundtrip_error_px': error_limit,
        'accepted_fraction': float((weight > .5).mean()),
        'mean_support': float(support.mean()),
        'actual_max_displacement_px': float(np.linalg.norm(effective, axis=2).max()),
        'actual_jacobian_min': float(determinant.min()),
        'actual_jacobian_max': float(determinant.max()),
        'source_warped': False,
    }
    return effective, support.astype(np.float32), record


def prepare_pair(source_image, reference_image, work_long=None, *,
                 max_work_long=DEFAULT_MAX_WORK_LONG, refine=True):
    """Return a verified reference on the unchanged source working grid.

    ``confidence`` is tone fitting support and does not require successful local
    optical flow. ``detail_confidence`` additionally requires verified flow and
    local structural correspondence; callers must use it for borrowed detail.
    The returned ``valid`` is a strict border/overlap mask. Audit matrices map
    ``reference_work_size`` pixel centres to ``work_size`` centres.
    """
    started = time.monotonic()
    if not isinstance(source_image, Image.Image) or not isinstance(reference_image, Image.Image):
        raise TypeError('prepare_pair expects Pillow images')
    if source_image.mode != 'RGB' or reference_image.mode != 'RGB':
        raise ValueError('Images must be oriented RGB sRGB before registration')
    if min(*source_image.size, *reference_image.size) < 32:
        raise grade.ReferenceMismatch('Images are too small to verify registration')
    for name, value in (('max_work_long', max_work_long), ('work_long', work_long)):
        if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or
                                  not math.isfinite(value) or value < 32):
            raise ValueError(f'{name} must be a finite pixel length >=32')
    cap = min(max(source_image.size), max(reference_image.size), float(max_work_long))
    if work_long is not None:
        cap = min(cap, float(work_long))
    source_size, reference_size = _size_at(source_image, cap), _size_at(reference_image, cap)
    if min(*source_size, *reference_size) < 32:
        raise grade.ReferenceMismatch('Working grid is too narrow to verify registration')
    low_cap = min(REGISTRATION_LONG, cap)
    source_low_size = _size_at(source_image, low_cap)
    reference_low_size = _size_at(reference_image, low_cap)
    source_low = _resize(source_image, source_low_size)
    reference_low = _resize(reference_image, reference_low_size)
    _, _, low_confidence, registration = grade._align(source_low, reference_low)
    if registration['method'] == 'verified_same_frame_resize':
        # Legacy fallback uses origin-only scaling. Its structural verification
        # remains useful, but the actual resize map needs half-pixel offsets.
        registration = dict(registration)
        registration['legacy_matrix_work'] = registration['matrix_work']
        registration['matrix_work'] = resize_matrix(reference_low_size, source_low_size).tolist()
        registration['resize_pixel_centres_corrected'] = True
    matrix = lift_homography(registration['matrix_work'], source_low_size,
                             reference_low_size, source_size, reference_size)
    source = _resize(source_image, source_size)
    reference = _resize(reference_image, reference_size)
    w, h = source_size
    mx, my = _inverse_maps(matrix, w, h)
    global_aligned, global_valid = _sample(reference, mx, my)
    global_confidence = cv2.resize(low_confidence, source_size, interpolation=cv2.INTER_LINEAR)
    global_confidence = np.clip(global_confidence, 0., 1.) * global_valid
    if refine:
        flow, flow_support, flow_audit = _refine(source, global_aligned, global_valid)
        mx, my = _inverse_maps(matrix, w, h, flow)
        aligned, valid = _sample(reference, mx, my)
    else:
        aligned, valid = global_aligned.copy(), global_valid.copy()
        flow_support = np.zeros((h, w), np.float32)
        flow_audit = {'method': 'disabled', 'source_warped': False, 'accepted_fraction': 0.}
    local_correlation, local_confidence = grade._structure(source, aligned, valid)
    # Low-res, global correspondence supports broad light even in greatly
    # brightened faces. Do not equate flow failure to absence of tone evidence.
    confidence = np.clip(global_confidence * .7 + local_confidence * .3, 0., 1.) * valid
    detail_confidence = (np.minimum(global_confidence, local_confidence) * flow_support * valid)
    audit = {
        'version': VERSION, 'registration': registration,
        'registration_source_size': list(source_low_size),
        'registration_reference_size': list(reference_low_size),
        'work_size': list(source_size), 'reference_work_size': list(reference_size),
        'matrix_work': matrix.tolist(), 'pixel_center_scaling': True,
        'sampling': 'single linear sample from reference working pixels; constant zero border',
        'source_geometry': 'resize only, original field of view',
        'valid_fraction': float(valid.mean()), 'tone_confidence_mean': float(confidence.mean()),
        'detail_confidence_mean': float(detail_confidence.mean()),
        'refined_structure_correlation': local_correlation, 'flow': flow_audit,
        'seconds': round(time.monotonic() - started, 3),
    }
    return {'source': source, 'aligned': aligned, 'global_aligned': global_aligned,
            'global_valid': global_valid.astype(np.float32),
            'valid': valid.astype(np.float32), 'confidence': confidence.astype(np.float32),
            'detail_confidence': detail_confidence.astype(np.float32),
            'global_confidence': global_confidence.astype(np.float32),
            'audit': audit, 'work_size': source_size}


def _correlation(a, b, selected):
    if int(selected.sum()) < 16:
        return 0.
    aa, bb = a[selected].astype(np.float64), b[selected].astype(np.float64)
    energy = float(np.linalg.norm(aa) * np.linalg.norm(bb))
    return float(np.dot(aa, bb) / energy) if energy > 1. else 0.


def _restoration_face_evidence(source_signal, reference_signal, valid, box):
    """Verify coarse facial shape, surrounding structure, and spatial coverage."""
    x, y, w, h = box
    height, width = valid.shape
    margin = max(5, round(min(w, h) * .25))
    x0, y0 = max(0, x-margin), max(0, y-margin)
    x1, y1 = min(width, x+w+margin), min(height, y+h+margin)
    sx, sy = x-x0, y-y0
    sigma = max(1.25, min(w, h) * .025)
    signals = []
    for signal in (source_signal, reference_signal):
        a = cv2.GaussianBlur(signal[y0:y1, x0:x1], (0, 0), sigma)
        a -= cv2.GaussianBlur(a, (0, 0), max(3., min(w, h) * .20))
        signals.append(a)
    a, b = signals
    core = np.zeros(a.shape, bool)
    core[sy:sy+h, sx:sx+w] = True
    valid_roi = valid[y0:y1, x0:x1] > .99
    ring = ~core
    coverage = float(valid_roi[core].mean()) if core.any() else 0.
    ring_coverage = float(valid_roi[ring].mean()) if ring.any() else 0.
    core_correlation = _correlation(a, b, core & valid_roi)
    ring_correlation = _correlation(a, b, ring & valid_roi)
    cells = []
    for row in range(3):
        for column in range(3):
            cell = np.zeros(a.shape, bool)
            cell[sy+row*h//3:sy+(row+1)*h//3,
                 sx+column*w//3:sx+(column+1)*w//3] = True
            cells.append(_correlation(a, b, cell & valid_roi))
    supported_cells = np.array(cells).reshape(3, 3) >= .5
    spatially_supported = (int(supported_cells.sum()) >= 6 and
                           bool(supported_cells.any(axis=0).all()) and
                           bool(supported_cells.any(axis=1).all()))
    accepted = (coverage >= .97 and ring_coverage >= .90 and
                core_correlation >= .65 and ring_correlation >= .55 and
                spatially_supported)
    return {'box_work': list(box), 'accepted': bool(accepted),
            'core_correlation': core_correlation, 'boundary_ring_correlation': ring_correlation,
            'cell_correlations': cells, 'supported_cells': int(supported_cells.sum()),
            'core_overlap': coverage, 'ring_overlap': ring_coverage,
            'decision': 'coherent_global_reference_face' if accepted else 'whole_face_abstained'}


def restoration_support(pair, masks):
    """Explicit-restoration confidence for ``pair['global_aligned']`` ONLY.

    This does not change retouch or source-only detail. Damaged faces can lack
    local flow correspondence while their coarse shape still verifies one
    global registration. A face either receives complete coherent support or
    abstains as a whole; no optical-flow holes splice two facial appearances.
    Reconstructed fine facial features remain generated hypotheses.
    """
    source, reference = pair['source'], pair['global_aligned']
    valid = np.asarray(pair.get('global_valid', pair['valid']), np.float32)
    if source.shape != reference.shape or valid.shape != source.shape[:2]:
        raise ValueError('Restoration pair geometry differs')
    if not np.isfinite(valid).all() or not np.isfinite(pair['global_confidence']).all():
        raise ValueError('Nonfinite restoration support')
    for name, mask in masks.items():
        if np.asarray(mask).shape != valid.shape:
            raise ValueError(f'Restoration mask geometry differs: {name}')
    confidence = np.clip(pair['global_confidence'], 0., 1.).astype(np.float32) * valid
    source_signal = _flow_gray(source).astype(np.float32)
    reference_signal = _flow_gray(reference).astype(np.float32)
    reference_signal[valid < .99] = source_signal[valid < .99]
    records = []
    face_mask = masks.get('face')
    height, width = valid.shape
    for box in grade._faces(source, masks):
        x, y, w, h = box
        if min(w, h) < 12 or x < 0 or y < 0 or x+w > width or y+h > height:
            continue
        record = _restoration_face_evidence(source_signal, reference_signal, valid, box)
        # A filled source silhouette includes cracks that may split a semantic
        # mask. Its interior is constant; only the outer boundary is feathered.
        shape = np.zeros((height, width), np.uint8)
        if face_mask is not None:
            component = (face_mask[y:y+h, x:x+w] > .25).astype(np.uint8)
            contours, _ = cv2.findContours(component, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours:
                hull = cv2.convexHull(np.concatenate(contours))
                filled = np.zeros_like(component)
                cv2.fillConvexPoly(filled, hull, 1)
                shape[y:y+h, x:x+w] = filled
        if not shape.any():
            cv2.ellipse(shape, (x+w//2, y+h//2), (max(1,w//2), max(1,h//2)), 0, 0, 360, 1, -1)
        radius = max(1, round(min(w,h)*.025))
        shape = cv2.dilate(shape, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*radius+1,2*radius+1)))
        alpha = cv2.GaussianBlur(shape.astype(np.float32), (0,0), max(.6,min(w,h)*.012))
        if record['accepted']:
            confidence = confidence*(1.-alpha) + alpha
        else:
            confidence *= 1.-alpha
        records.append(record)
    confidence = np.clip(confidence, 0., 1.) * valid
    return confidence.astype(np.float32), {
        'method': 'global registration; coherent coarse-shape and boundary-ring face decisions',
        'explicit_restoration_only': True, 'reference_key': 'global_aligned',
        'local_flow_used': False, 'source_geometry_changed': False,
        'faces': records, 'accepted_faces': sum(row['accepted'] for row in records),
        'abstained_faces': sum(not row['accepted'] for row in records),
        'mean_confidence': float(confidence.mean()),
        'limitation': 'Accepted broad shape does not authenticate reconstructed fine facial features',
    }
