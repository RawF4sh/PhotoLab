"""Reference-scale photo transfer with source-guided local light and colour.

This renderer preserves original files and previously exported results. Tone is
a locally affine transform of original log luminance. The detail policy controls
whether generated information can be used at the reference working scale.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time

import cv2
import numpy as np
from PIL import Image, ImageCms

try:
    from . import ai_transfer_v2_common as grade
    from . import ai_transfer_v2_alignment as registration
    from . import ai_transfer_v2_detail as detail
except ImportError:
    import ai_transfer_v2_common as grade
    import ai_transfer_v2_alignment as registration
    import ai_transfer_v2_detail as detail

VERSION = 'ai-transfer-v2-6'


def _reconstruction_polygon(polygon):
    if polygon is None:
        return None
    if not isinstance(polygon, (list, tuple)) or not 3 <= len(polygon) <= 32:
        raise ValueError('Reconstruction polygon requires 3 to 32 normalized vertices')
    points = []
    for point in polygon:
        if not isinstance(point, (list, tuple)) or len(point) != 2:
            raise ValueError('Reconstruction polygon vertices require x y')
        if any(isinstance(v, (bool, str)) or not isinstance(v, (int, float, np.number)) for v in point):
            raise ValueError('Reconstruction polygon coordinates must be finite numbers')
        point = list(map(float, point))
        if not all(np.isfinite(v) and 0 <= v <= 1 for v in point):
            raise ValueError('Reconstruction polygon must be inside [0, 1]')
        points.append(point)
    if len({tuple(p) for p in points}) != len(points):
        raise ValueError('Reconstruction polygon has duplicate vertices')
    contour = np.asarray(points, np.float32)
    if abs(cv2.contourArea(contour)) < 1e-5:
        raise ValueError('Reconstruction polygon has no usable area')
    def cross(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    def on_segment(a, b, p):
        return abs(cross(a,b,p)) < 1e-10 and min(a[0],b[0])-1e-10 <= p[0] <= max(a[0],b[0])+1e-10 and min(a[1],b[1])-1e-10 <= p[1] <= max(a[1],b[1])+1e-10
    for i, a in enumerate(points):
        b = points[(i+1) % len(points)]
        for j in range(i+1, len(points)):
            if j == i+1 or (i == 0 and j == len(points)-1):
                continue
            c, d = points[j], points[(j+1) % len(points)]
            proper = cross(a,b,c)*cross(a,b,d) < 0 and cross(c,d,a)*cross(c,d,b) < 0
            if proper or any((on_segment(a,b,c), on_segment(a,b,d), on_segment(c,d,a), on_segment(c,d,b))):
                raise ValueError('Reconstruction polygon must not self-intersect')
    return points


def _polygon_mask(shape, polygon, *, x=0, y=0, width=None, height=None):
    """Native pixel-centre polygon with inward feather; image edges stay active."""
    h, w = shape
    width, height = width or w, height or h
    xx = (np.arange(w, dtype=np.float32)+x+.5)[None, :]
    yy = (np.arange(h, dtype=np.float32)+y+.5)[:, None]
    inside = np.zeros((h, w), bool)
    distance2 = np.full((h, w), np.inf, np.float32)
    for p, q in zip(polygon, polygon[1:]+polygon[:1]):
        ax, ay = p[0]*width, p[1]*height
        bx, by = q[0]*width, q[1]*height
        if ay != by:
            inside ^= ((ay > yy) != (by > yy)) & (xx < (bx-ax)*(yy-ay)/(by-ay)+ax)
        # Feather only internal boundaries, never the actual outer photo edge.
        if (p[0] == q[0] and p[0] in (0, 1)) or (p[1] == q[1] and p[1] in (0, 1)):
            continue
        vx, vy = bx-ax, by-ay
        t = np.clip(((xx-ax)*vx+(yy-ay)*vy)/(vx*vx+vy*vy), 0, 1)
        dx, dy = xx-(ax+t*vx), yy-(ay+t*vy)
        np.minimum(distance2, dx*dx+dy*dy, out=distance2)
    t = np.minimum(np.sqrt(distance2)/max(1., .01*min(width,height)), 1.)
    return (inside*t*t*(3-2*t)).astype(np.float32)


def fit_reconstruction(pair, polygon):
    """Admit one coherent broad-shape reconstruction, never fine-flow fragments."""
    source, reference = pair['source'], pair['global_aligned']
    valid = np.asarray(pair['global_valid'], np.float32)
    if source.shape != reference.shape or valid.shape != source.shape[:2] or not np.isfinite(valid).all():
        raise ValueError('Reconstruction pair must share a finite original work grid')
    h, w = valid.shape
    alpha = _polygon_mask((h,w), polygon)
    region, core = alpha > 0, alpha >= .99
    if int(core.sum()) < 128:
        raise ValueError('Reconstruction polygon is too small to verify')
    good = valid >= .999
    # One broad spatial scale relative to the full image: microtexture, leaves,
    # bark grooves and blur may differ while root/stone silhouettes agree.
    sigma = max(2., max(h,w)/512.)
    a, b = grade._lab(source)[...,0], grade._lab(reference)[...,0]
    low_a, low_b = (detail._valid_blur(z, good, sigma) for z in (a,b))
    aa, bb = (low-detail._valid_blur(z, good, sigma*4) for low,z in ((low_a,a),(low_b,b)))
    def correlation(mask):
        av, bv = aa[mask].astype(np.float64), bb[mask].astype(np.float64)
        if len(av) < 32:
            return -1., 0.
        av -= av.mean(); bv -= bv.mean()
        rms = float(np.sqrt(np.mean(av*av)))
        denominator = np.sqrt(np.sum(av*av)*np.sum(bv*bv))
        return (float(np.dot(av,bv)/denominator) if denominator > 1e-8 else -1.), rms
    ring_width = max(3, round(.015*min(w,h)))
    ring = (cv2.dilate(region.astype(np.uint8), np.ones((2*ring_width+1,2*ring_width+1),np.uint8)) > 0) & ~region
    overlap = float(good[region].mean())
    ring_overlap = float(good[ring].mean()) if ring.any() else 0.
    core_corr, core_rms = correlation(core & good)
    ring_corr, _ = correlation(ring & good)
    ys, xs = np.where(region)
    x0,x1,y0,y1 = int(xs.min()),int(xs.max()+1),int(ys.min()),int(ys.max()+1)
    cells = []
    for row in range(3):
        for column in range(3):
            cell = np.zeros((h,w),bool)
            cy0,cy1=y0+(y1-y0)*row//3,y0+(y1-y0)*(row+1)//3
            cx0,cx1=x0+(x1-x0)*column//3,x0+(x1-x0)*(column+1)//3
            cell[cy0:cy1,cx0:cx1] = True
            selected = cell & core & good
            if int(selected.sum()) < max(128, int(cell.sum()*.15)):
                continue
            corr,rms=correlation(selected)
            cells.append({'row':row,'column':column,'correlation':corr,'source_rms_L':rms,
                          'supported':bool(corr >= .6 and rms >= .15)})
    matrix=np.asarray(pair['audit']['matrix_work'],np.float64)
    rw,rh=pair['audit']['reference_work_size']
    corners=np.array([[0,0],[rw-1,0],[rw-1,rh-1],[0,rh-1]],np.float64)
    homogeneous=np.c_[corners,np.ones(4)]@matrix.T
    mapped=homogeneous[:,:2]/homogeneous[:,2,None]
    expected=(corners+.5)*np.array([w/rw,h/rh])-.5
    corner_motion=float(np.max(np.linalg.norm(mapped-expected,axis=1))/max(w,h))
    supported=sum(cell['supported'] for cell in cells)
    accepted=(overlap >= .99 and ring_overlap >= .98 and core_corr >= .75 and core_rms >= .25
              and ring_corr >= .75 and len(cells) >= 3 and supported/len(cells) >= .75
              and np.isfinite(corner_motion) and corner_motion <= .02)
    audit={'method':'coherent global reference RGB reconstruction in explicit polygon',
           'accepted':bool(accepted),'reference_key':'global_aligned','local_flow_used':False,
           'source_geometry_changed':False,'historical_truth_claimed':False,
           'outside_polygon':'exact original RGB before encoding; lossless export preserves exact pixels',
           'feather':'inward only, 1% of shorter image side; no feather at actual image edges',
           'core_overlap':overlap,'boundary_ring_overlap':ring_overlap,'core_correlation':core_corr,
           'boundary_ring_correlation':ring_corr,'source_core_rms_L':core_rms,'cells':cells,
           'max_global_corner_motion_fraction':corner_motion,'coarse_sigma_work_px':sigma,
           'mean_abs_broad_L_difference':float(np.mean(np.abs(low_a[core&good]-low_b[core&good]))),
           'thresholds':{'overlap_min':.99,'ring_overlap_min':.98,'core_correlation_min':.75,
               'ring_correlation_min':.75,'source_core_rms_L_min':.25,'eligible_cells_min':3,
               'cell_correlation_min':.6,'supported_cell_fraction_min':.75,'corner_motion_fraction_max':.02}}
    if not accepted:
        raise grade.ReferenceMismatch('Regional reconstruction failed broad geometry verification: '+json.dumps(audit))
    return {'polygon':polygon,'reference_rgb':reference,'valid':good.astype(np.float32)},audit


def _native_reference_tile(model, x, y, w, h):
    """One native reference sample using the already verified global map."""
    inverse = model['native_source_to_reference']
    xx = (np.arange(w,dtype=np.float64)+x)[None,:]
    yy = (np.arange(h,dtype=np.float64)+y)[:,None]
    denominator = inverse[2,0]*xx+inverse[2,1]*yy+inverse[2,2]
    mx = ((inverse[0,0]*xx+inverse[0,1]*yy+inverse[0,2])/denominator).astype(np.float32)
    my = ((inverse[1,0]*xx+inverse[1,1]*yy+inverse[1,2])/denominator).astype(np.float32)
    reference = model['native_reference_rgb']
    rh,rw = reference.shape[:2]
    valid = np.isfinite(mx)&np.isfinite(my)&(mx>=0)&(my>=0)&(mx<=rw-1)&(my<=rh-1)
    target = cv2.remap(reference,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=0)
    return target,valid


def _protected_regions(regions):
    """Validate user intent boxes in normalized ORIGINAL image coordinates."""
    if regions is None:
        return []
    if not isinstance(regions, (list, tuple)):
        raise ValueError('Protected regions must be a list of normalized boxes')
    result = []
    for box in regions:
        if not isinstance(box, (list, tuple)) or len(box) != 4:
            raise ValueError('Each protected region requires x0 y0 x1 y1')
        if any(isinstance(value, (bool, str)) or not isinstance(value, (int, float, np.number)) for value in box):
            raise ValueError('Protected region coordinates must be finite numbers')
        x0, y0, x1, y1 = map(float, box)
        if not all(np.isfinite(value) for value in (x0, y0, x1, y1)) or not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            raise ValueError('Protected regions must have ordered bounds within [0, 1]')
        result.append([x0, y0, x1, y1])
    return result


def _region_mask(shape, regions, *, x=0, y=0, width=None, height=None):
    """Exact core with smooth outward feather, evaluated on any native tile."""
    h, w = shape
    width, height = width or w, height or h
    output = np.zeros((h, w), np.float32)
    if not regions:
        return output
    xx = (np.arange(w, dtype=np.float32) + x + .5)[None, :]
    yy = (np.arange(h, dtype=np.float32) + y + .5)[:, None]
    feather = max(1., .02 * min(width, height))
    for x0, y0, x1, y1 in regions:
        dx = np.maximum(np.maximum(x0*width-xx, xx-x1*width), 0)
        dy = np.maximum(np.maximum(y0*height-yy, yy-y1*height), 0)
        t = np.clip(np.sqrt(dx*dx+dy*dy)/feather, 0, 1)
        alpha = 1-t*t*(3-2*t)
        np.maximum(output, alpha, out=output)
    return output


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def _box(array, radius):
    return cv2.boxFilter(np.asarray(array, np.float32), -1,
                         (radius * 2 + 1, radius * 2 + 1),
                         borderType=cv2.BORDER_REFLECT_101)


def _affine(guide, target, weight, radius, epsilon=.015, limits=None):
    """Weighted local linear fit, followed by coefficient averaging.

    Missing reference pixels contribute neither moments nor normalization.
    Coefficients act on the source; no target edges are pasted by this stage.
    """
    denominator = _box(weight, radius)
    mean = lambda value: _box(value * weight, radius) / np.maximum(denominator, 1e-7)
    mi, mp = mean(guide), mean(target)
    variance = np.maximum(mean(guide * guide) - mi * mi, 0.)
    a = (mean(guide * target) - mi * mp) / (variance + epsilon)
    if limits is not None:
        a = np.clip(a, *limits)
    b = mp - a * mi
    support = denominator > .015
    # Nearest *fitted coefficients* fill narrow uncovered borders. No reflected
    # reference pixels, zero-border samples or original-colour border frame.
    a, b = mean(a), mean(b)
    return _nearest(a, support), _nearest(b, support)


def _nearest(field, valid):
    if valid.all():
        return field.astype(np.float32)
    if not valid.any():
        raise grade.ReferenceMismatch('No reference support for local fitting')
    _, labels = cv2.distanceTransformWithLabels((~valid).astype(np.uint8),
        cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    values = np.empty(int(labels.max()) + 1, np.float32)
    values[0] = 0.
    values[labels[valid]] = field[valid]
    return values[labels]


def _log_y(rgb):
    f = np.asarray(rgb, np.float32) / 255.
    linear = np.where(f <= .04045, f / 12.92, ((f + .055) / 1.055) ** 2.4)
    y = cv2.transform(linear, np.array([[.2126, .7152, .0722]], np.float32))
    return np.log(np.maximum(y, .0002))


def _lightness(log_y):
    y = np.exp(np.clip(log_y, -14., 0.))
    return np.where(y > 216. / 24389., 116. * np.cbrt(y) - 16., 24389. / 27. * y)


def fit_tone(source, reference, valid, confidence, masks=None, *, mode='retouch',
             monochrome=False, redness=0., radius=None, protected_regions=None):
    """Fit light and chroma separately; redness is an explicit user intent."""
    if mode not in ('retouch', 'restore') or not 0 <= redness <= 1:
        raise ValueError('Invalid tone mode or redness strength')
    if source.shape != reference.shape:
        raise ValueError('Tone arrays must share the registered source grid')
    h, w = source.shape[:2]
    protected_regions = _protected_regions(protected_regions)
    explicit_protection = _region_mask((h, w), protected_regions)
    masks = masks or {}
    radius = int(radius if radius is not None else max(5, round(max(w, h) * 12 / 1280)))
    src_lab, ref_lab = grade._lab(source), grade._lab(reference)
    source_log, reference_log = _log_y(source), _log_y(reference)
    weight = np.clip(valid, 0, 1) * (.2 + .8 * np.clip(confidence, 0, 1))
    protection = np.zeros((h, w), np.float32)
    if mode == 'retouch':
        protection, _ = detail._source_only_structures(src_lab[..., 0], ref_lab[..., 0], valid=valid)
        weight *= 1 - protection * .97
    # If Gemini erased an isolated source structure, preserve its original
    # perceptual contrast while transferring the neighbouring background light.
    # Merely excluding it from fitting still lets a darkened sky flatten it.
    preserve_weight = weight * (1 - protection)
    neighbourhood = _box(preserve_weight, radius)
    protected_light_delta = _nearest(
        _box((ref_lab[..., 0] - src_lab[..., 0]) * preserve_weight, radius) /
        np.maximum(neighbourhood, 1e-7), neighbourhood > .015)
    explicit_light_delta = np.zeros((h, w), np.float32)
    if protected_regions:
        # An altered object in the reference must not set its own contrast or
        # light offset. Estimate a broad offset from valid surrounding pixels.
        # A larger neighbourhood spans a boxed region; smoothing the resulting
        # field prevents nearest-fill seams when several boxes overlap.
        outside = weight * (1-np.maximum(protection, explicit_protection))
        shortest_spans = [min((box[2]-box[0])*w, (box[3]-box[1])*h) for box in protected_regions]
        surround_radius = max(radius, int(np.ceil(max(shortest_spans)*.65)))
        support = _box(outside, surround_radius)
        if (support > .015).any():
            raw = _box((ref_lab[..., 0]-src_lab[..., 0])*outside, surround_radius) / np.maximum(support, 1e-7)
            explicit_light_delta = _box(_nearest(raw, support > .015), max(2, radius))
    # Regularize the *change* toward zero, not the output toward a flat patch.
    # Identical source/reference therefore produce the identity transform.
    light_a, light_b = _affine(source_log, reference_log - source_log, weight, radius,
                              limits=(-.85, 4.))
    light_a += 1.
    chroma_a, chroma_b = [], []
    for ch in (1, 2):
        a, b = _affine(source_log, ref_lab[..., ch] - src_lab[..., ch], weight, radius)
        chroma_a.append(a)
        chroma_b.append(b)
    # Skin and clothing corrections are fitted from their own source masks.
    # Only excess red relative to the original is reduced; yellow backlight
    # and the scene's other materials retain their reference colour.
    red_delta = np.zeros((h, w), np.float32)
    red_support = np.zeros((h, w), np.float32)
    if redness:
        for name in ('skin', 'clothing'):
            if name in masks:
                red_support = np.maximum(red_support, np.clip(masks[name], 0, 1))
        red_support = grade._blur(red_support, max(.7, max(w, h) / 1280))
        proposed_a = src_lab[..., 1] + chroma_a[0] * source_log + chroma_b[0]
        # Broad positive shift only: preserve intra-material hue variation.
        excess = grade._smooth(np.maximum(proposed_a - src_lab[..., 1], 0),
                                red_support * weight, max(2., radius / 2))
        red_delta = -redness * np.minimum(excess, 12.) * red_support
    return {'light_a': light_a, 'light_b': light_b,
            'source_structure_protection': protection,
            'protected_light_delta': protected_light_delta,
            'protected_regions': protected_regions,
            'explicit_structure_protection': explicit_protection,
            'explicit_protected_light_delta': explicit_light_delta,
            'chroma_a': np.stack(chroma_a, axis=2),
            'chroma_b': np.stack(chroma_b, axis=2),
            'red_delta': red_delta, 'monochrome': bool(monochrome),
            'work_shape': (h, w), 'audit': {
                'method': 'weighted source-guided local affine log luminance; separate chroma',
                'fit_radius_work_px': radius, 'luminance_slope_bounds': [.15, 5.],
                'face_ellipse': False, 'additive_shadow_lift': False,
                'source_structure_exclusion_fraction': float((protection > .5).mean()),
                'missing_source_structure_contrast': 'original L contrast with neighbouring light offset',
                'protected_regions': protected_regions,
                'explicit_protection_core_fraction': float((explicit_protection == 1).mean()),
                'explicit_protection_policy': 'original L contrast plus smooth surrounding light offset; normal fitted chroma',
                'explicit_protection_feather_short_side_fraction': .02,
                'border_policy': 'extend fitted coefficients; never reflect or paste reference pixels',
                'monochrome_lock': bool(monochrome), 'redness_strength': float(redness),
                'redness_mask_fraction': float((red_support > .5).mean()),
                'mean_redness_delta_a': float(red_delta.mean())}}


def tone_lab(rgb, model, x, y, width, height):
    h, w = rgb.shape[:2]
    sample = lambda field: grade._sample(field, x, y, w, h, width, height)
    src = grade._lab(rgb)
    log_y = _log_y(rgb)
    out = src.copy()
    out[..., 0] = _lightness(sample(model['light_a']) * log_y + sample(model['light_b']))
    protection = sample(model['source_structure_protection'])
    protected_light = src[..., 0] + sample(model['protected_light_delta'])
    out[..., 0] += protection * (protected_light - out[..., 0])
    if model.get('protected_regions'):
        explicit = _region_mask((h, w), model['protected_regions'], x=x, y=y, width=width, height=height)
        protected_light = src[..., 0] + sample(model['explicit_protected_light_delta'])
        out[..., 0] += explicit * (protected_light-out[..., 0])
    out[..., 1:] += sample(model['chroma_a']) * log_y[..., None] + sample(model['chroma_b'])
    out[..., 1] += sample(model['red_delta'])
    if model['monochrome']:
        out[..., 1:] = 0.
    return out


def render_tile(rgb, tone, details, x, y, width, height, *, strength=1., reconstruction=None):
    if strength == 0:
        return np.asarray(rgb).copy()
    h, w = rgb.shape[:2]
    if reconstruction is not None:
        sample = lambda field: grade._sample(field, x, y, w, h, width, height)
        alpha = _polygon_mask((h,w), reconstruction['polygon'], x=x, y=y, width=width, height=height)
        if reconstruction.get('native_source_size') == (width,height):
            target,valid = _native_reference_tile(reconstruction,x,y,w,h)
        else:
            target,valid = sample(reconstruction['reference_rgb']),sample(reconstruction['valid']) >= .999
        alpha *= valid*strength
        target = target.astype(np.float32)
        source = np.asarray(rgb,np.float32)
        return np.clip(source+(target-source)*alpha[...,None]+.5,0,255).astype(np.uint8)
    out = tone_lab(rgb, tone, x, y, width, height)
    if details is not None:
        sample = lambda field: grade._sample(field, x, y, w, h, width, height)
        keep = sample(details['native_detail_keep'])
        residual = sample(details['residual_luminance'])
        if tone.get('protected_regions'):
            explicit = _region_mask((h, w), tone['protected_regions'], x=x, y=y, width=width, height=height)
            keep = 1-(1-keep)*(1-explicit)
            residual *= 1-explicit
        out[..., 0] = detail.compose_luminance(out[..., 0],
            sample(details['base_luminance_work']), residual, keep)
    if strength != 1:
        src = grade._lab(rgb)
        out = src + strength * (out - src)
    out[..., 0] = np.clip(out[..., 0], 0, 100)
    return np.clip(grade._rgb(out) * 255. + .5, 0, 255).astype(np.uint8)


def _save(image, path, preview=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    icc = ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes()
    with tempfile.NamedTemporaryFile(prefix=path.name + '.', suffix='.tmp', dir=path.parent,
                                     delete=False) as stream:
        temporary = Path(stream.name)
    try:
        if path.suffix.lower() == '.png':
            image.save(temporary, format='PNG', icc_profile=icc, compress_level=3)
        elif path.suffix.lower() in ('.jpg', '.jpeg'):
            image.save(temporary, format='JPEG', quality=94 if preview else 98,
                       subsampling=0, icc_profile=icc)
        else:
            raise ValueError('Output must be PNG or JPEG')
        os.link(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _publish(files):
    """Publish a complete new bundle, rolling back only links we created."""
    published = []
    try:
        for temporary, destination in files:
            destination = Path(destination)
            destination.parent.mkdir(parents=True, exist_ok=True)
            os.link(temporary, destination)
            published.append((temporary, destination))
    except Exception:
        for temporary, destination in reversed(published):
            if destination.exists() and destination.samefile(temporary):
                destination.unlink()
        raise


def transfer(original, reference, out, preview=None, audit=None, npz=None, *,
             mode='retouch', generated_details=True, monochrome=False, redness=0.,
             strength=1., work_long=None, tile_size=768, architectural_details=False,
             protected_regions=None, reconstruction_polygon=None):
    started = time.monotonic()
    protected_regions = _protected_regions(protected_regions)
    reconstruction_polygon = _reconstruction_polygon(reconstruction_polygon)
    if reconstruction_polygon is not None and (mode != 'retouch' or not generated_details or
            architectural_details or protected_regions or monochrome or redness != 0):
        raise ValueError('Regional reconstruction requires retouch/generated details without other tone or protection intents')
    if not 0 <= strength <= 1 or not 64 <= tile_size <= 2048:
        raise ValueError('Invalid strength or tile size')
    if mode not in ('retouch', 'restore') or not 0 <= redness <= 1:
        raise ValueError('Invalid mode or redness strength')
    if architectural_details and (mode != 'retouch' or not generated_details):
        raise ValueError('Architectural detail requires retouch with generated details')
    for path in (out, preview):
        if path and Path(path).suffix.lower() not in ('.png', '.jpg', '.jpeg'):
            raise ValueError('Output and preview must be PNG or JPEG')
    inputs = {'original': Path(original), 'reference': Path(reference)}
    if npz:
        inputs['masks'] = Path(npz)
    outputs = [Path(p) for p in (out, preview, audit) if p]
    paths = list(inputs.values()) + outputs
    if len(set(p.resolve() for p in paths)) != len(paths):
        raise ValueError('Transfer inputs and outputs must be distinct')
    for i, path in enumerate(paths):
        if path.exists() and any(other.exists() and path.samefile(other) for other in paths[:i]):
            raise ValueError('Transfer paths must not alias')
    if any(p.exists() or p.is_symlink() for p in outputs):
        raise FileExistsError('Use new output paths; existing results are preserved')
    pins = {name: {'path': str(path.resolve()), 'sha256': sha(path)} for name, path in inputs.items()}
    record = {'version': VERSION, 'status': 'running', 'inputs': pins,
              'code': {p.name: sha(p) for p in (Path(__file__), Path(registration.__file__), Path(detail.__file__), Path(grade.__file__))},
              'mode': mode, 'generated_details': bool(generated_details),
              'architectural_details': bool(architectural_details),
              'protected_regions': protected_regions,
              'reconstruction_polygon': reconstruction_polygon,
              'protected_region_policy': 'preserve source L contrast and native detail; transfer surrounding light and fitted chroma',
              'geometry': 'original_grid', 'original_pixels_warped': False,
              'source_only_pixels': not generated_details,
              'strength': strength}
    with grade._open_srgb(original) as source_image, grade._open_srgb(reference) as reference_image:
        pair = registration.prepare_pair(source_image, reference_image, work_long,
                                         refine=reconstruction_polygon is None)
        source, target = pair['source'], pair['aligned']
        masks = grade._load_masks(npz, source.shape[:2])
        if architectural_details and ('building' not in masks or not np.any(masks['building'] > .5)):
            raise ValueError('Architectural detail requires a non-empty source building mask')
        valid, tone_confidence = pair['valid'], pair['confidence']
        detail_confidence = pair['detail_confidence']
        if mode == 'restore' and generated_details:
            # A damaged eye cannot prove pixelwise optical flow. Restoration
            # instead verifies a coherent whole-face neighbourhood on ONE
            # global map, avoiding partial facial stripes from mixed supports.
            detail_confidence, restoration_audit = registration.restoration_support(pair, masks)
            target = pair['global_aligned']
            valid, tone_confidence = pair['global_valid'], pair['global_confidence']
            record['restoration_correspondence'] = restoration_audit
            record['restored_detail_is_reconstruction'] = True
        wh, ww = source.shape[:2]
        details, reconstruction = None, None
        if reconstruction_polygon is not None:
            reconstruction, evidence = fit_reconstruction(pair,reconstruction_polygon)
            native_matrix = registration.lift_homography(pair['audit']['matrix_work'],
                (ww,wh),pair['audit']['reference_work_size'],source_image.size,reference_image.size)
            reconstruction.update(native_reference_rgb=np.asarray(reference_image),
                                  native_source_size=source_image.size,
                                  native_source_to_reference=np.linalg.inv(native_matrix))
            evidence.update(native_reference_to_source=native_matrix.tolist(),
                native_sampling='one bilinear sample from full supplied reference; constant border; invalid coordinates retain source',
                native_reference_size=list(reference_image.size))
            target, valid = pair['global_aligned'], pair['global_valid']
            tone = None
            tone_audit = {'method':'supplied reference RGB retained inside polygon; no additional tone fitting',
                          'monochrome_lock':False,'redness_strength':0.}
            record.update(regional_reconstruction=evidence, generated_region_is_reconstruction=True)
        else:
            tone = fit_tone(source, target, valid, tone_confidence, masks,
                            mode=mode, monochrome=monochrome, redness=redness,
                            protected_regions=protected_regions)
            tone_audit = tone['audit']
            base = render_tile(source, tone, None, 0, 0, ww, wh)
            if generated_details:
                details, detail_audit = detail.fit_detail(source, base, target, valid,
                    detail_confidence, masks, mode=mode, architectural_details=architectural_details)
                detail_audit['explicit_protected_regions'] = protected_regions
                detail_audit['explicit_protection_render_policy'] = 'native core detail residual=0 and native keep=1; smooth outward feather'
                record['detail'] = detail_audit
        record.update(alignment=pair['audit'], tone=tone_audit, work_size=[ww, wh])
        width, height = source_image.size
        # Review-sized intermediate is diagnostic only; the actual output below
        # is rendered from native source pixels in overlap-padded tiles.
        diagnostic = render_tile(source, tone, details, 0, 0, ww, wh, strength=strength,
                                 reconstruction=reconstruction)
        selected = valid > .99
        delta = grade._lab(diagnostic) - grade._lab(target)
        record['work_diagnostics'] = {
            'reference_mean_abs_L_error': float(np.abs(delta[..., 0][selected]).mean()),
            'reference_mean_abs_ab_error': float(np.abs(delta[..., 1:][selected]).mean()),
            'not_a_photographic_quality_score': True}
        # All neighbourhood estimation is on the work grid. Native rendering
        # uses matching pixel-centre samples and pointwise arithmetic only.
        halo = 0
        output = Image.new('RGB', (width, height))
        try:
            tiles = 0
            for y in range(0, height, tile_size):
                for x in range(0, width, tile_size):
                    box = (max(0, x - halo), max(0, y - halo),
                           min(width, x + tile_size + halo), min(height, y + tile_size + halo))
                    with source_image.crop(box) as crop:
                        rgb = render_tile(np.asarray(crop), tone, details, box[0], box[1],
                                          width, height, strength=strength, reconstruction=reconstruction)
                    tw, th = min(tile_size, width - x), min(tile_size, height - y)
                    output.paste(Image.fromarray(rgb[y-box[1]:y-box[1]+th, x-box[0]:x-box[0]+tw]), (x, y))
                    tiles += 1
            for name, path in inputs.items():
                if sha(path) != pins[name]['sha256']:
                    raise ValueError('Input changed during rendering: ' + name)
            Path(out).parent.mkdir(parents=True, exist_ok=True)
            with tempfile.TemporaryDirectory(prefix='.transfer-v2-', dir=Path(out).parent) as folder:
                private = Path(folder)
                final = private / ('result' + Path(out).suffix.lower())
                _save(output, final)
                files = [(final, out)]
                if preview:
                    reduced_path = private / ('preview' + Path(preview).suffix.lower())
                    with output.copy() as reduced:
                        reduced.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
                        _save(reduced, reduced_path, True)
                    files.append((reduced_path, preview))
                with Image.open(final) as checked:
                    if checked.size != (width, height) or checked.mode != 'RGB':
                        raise ValueError('Encoded output differs from original geometry')
                    checked.verify()
                record.update(status='ok', output={'path': str(Path(out).resolve()), 'width': width,
                    'height': height, 'sha256': sha(final), 'colorspace': 'sRGB', 'bit_depth': 8},
                    tiles=tiles, tile_halo=halo, seconds=round(time.monotonic()-started, 3))
                if audit:
                    audit_path = private / 'audit.json'
                    audit_path.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
                    files.append((audit_path, audit))
                _publish(files)
            return record
        finally:
            output.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('original', 'reference', 'out'):
        parser.add_argument('--'+name, required=True)
    for name in ('preview', 'audit', 'npz'):
        parser.add_argument('--'+name)
    parser.add_argument('--mode', choices=('retouch', 'restore'), default='retouch')
    parser.add_argument('--source-only', dest='generated_details', action='store_false')
    parser.add_argument('--monochrome', action='store_true')
    parser.add_argument('--architectural-details', action='store_true')
    parser.add_argument('--protected-region', dest='protected_regions', action='append', nargs=4, type=float,
                        metavar=('X0', 'Y0', 'X1', 'Y1'),
                        help='Preserve source contrast/detail in normalized original coordinates; repeat for multiple regions')
    parser.add_argument('--reconstruction-polygon', type=json.loads,
                        help='JSON array of normalized [x,y] vertices; explicit coherent generated-region reconstruction')
    parser.add_argument('--redness', type=float, default=0.)
    parser.add_argument('--strength', type=float, default=1.)
    parser.add_argument('--work-long', type=int)
    parser.add_argument('--tile-size', type=int, default=768)
    args = vars(parser.parse_args())
    cv2.setNumThreads(2)
    print(json.dumps(transfer(**args), ensure_ascii=False))


if __name__ == '__main__':
    main()
