#!/usr/bin/env python3
"""Measurement and comparison helpers for hand-authored vector icons.

This tool never writes SVG.  It only measures a reference PNG and a rendered
candidate PNG so that every anchor, colour and curvature in the hand-drawn SVG
can be derived from numbers instead of eyeballing:

  * alpha / ink bounding boxes, solid mask area, alpha thresholds
  * colour clusters (k-means) and gradient samples along rows/columns
  * sub-pixel marching-squares contours per connected region
  * width profile (run lengths through the shape)
  * corner and curvature-extremum landmarks (arc length, position, radius)
  * comparison metrics between reference and candidate: alpha IoU, boundary
    distance percentiles, RGB error, and a diff overlay PNG.

Usage:
    measure_art.py ref.png --report                 # measurements only
    measure_art.py ref.png --hand candidate.png --out-prefix /tmp/ab/foo
"""
import argparse
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw


# ---------------------------------------------------------------- basics
def load_rgba(path):
    im = Image.open(path).convert('RGBA')
    return np.asarray(im).astype(np.float32) / 255.0, im


def ink_mask(a, threshold=0.5):
    """Pixels that belong to the artwork.

    A pixel counts if it is opaque enough AND (if the artwork has transparent
    canvas) either alpha or colour distance from white is significant.  The
    rule that matches both flat logos on transparent canvas and tiles is
    alpha > threshold."""
    return a[:, :, 3] > threshold


def bbox_of(mask):
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def runs(mask_line):
    """(start, end) index pairs of True runs in a 1D bool array."""
    out = []
    in_run = False
    start = 0
    for i, v in enumerate(mask_line):
        if v and not in_run:
            start = i
            in_run = True
        elif not v and in_run:
            out.append((start, i - 1))
            in_run = False
    if in_run:
        out.append((start, len(mask_line) - 1))
    return out


# ---------------------------------------------------------------- colours
def kmeans(colours, k, iters=25, seed=0):
    rng = np.random.default_rng(seed)
    n = len(colours)
    if n == 0 or k <= 0:
        return np.zeros((0, 4)), np.zeros((0,), int)
    if n <= k:
        return colours.copy(), np.ones(len(colours), int)
    centres = colours[rng.choice(n, k, replace=False)].copy()
    for _ in range(iters):
        d = ((colours[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2)
        labels = d.argmin(axis=1)
        for j in range(k):
            sel = colours[labels == j]
            if len(sel):
                centres[j] = sel.mean(axis=0)
    d = ((colours[:, None, :] - centres[None, :, :]) ** 2).sum(axis=2)
    labels = d.argmin(axis=1)
    counts = np.bincount(labels, minlength=k)
    return centres, counts


def hex_colour(c):
    r, g, b, a = (int(round(x * 255)) for x in c)
    return f'#{r:02x}{g:02x}{b:02x}' + ('' if a >= 255 else f' a={a}')


def sample_colours(a, max_pixels=60000, k=8, seed=0):
    h, w = a.shape[:2]
    flat = a.reshape(-1, 4)
    solid = flat[flat[:, 3] > 0.6]
    if len(solid) == 0:
        return []
    if len(solid) > max_pixels:
        idx = np.random.default_rng(seed).choice(len(solid), max_pixels, replace=False)
        solid = solid[idx]
    centres, counts = kmeans(solid, k, seed=seed)
    order = np.argsort(-counts)
    total = counts.sum()
    return [
        {'hex': hex_colour(centres[i]), 'rgba': [round(float(v), 3) for v in centres[i]],
         'share': round(float(counts[i] / total), 3)}
        for i in order if counts[i] > 0
    ]


def gradient_profile(a, axis, bbox=None, threshold=0.5, n=12):
    """Sample the average ink colour along `axis` ('y' = vertical gradient,
    'x' = horizontal) inside the solid bbox, split into n bands."""
    h, w = a.shape[:2]
    mask = a[:, :, 3] > threshold
    if bbox:
        x0, y0, x1, y1 = bbox
        sub_mask = np.zeros_like(mask)
        sub_mask[y0:y1 + 1, x0:x1 + 1] = mask[y0:y1 + 1, x0:x1 + 1]
        mask = sub_mask
    out = []
    if axis == 'y':
        lo, hi = (bbox[1], bbox[3]) if bbox else (0, h - 1)
    else:
        lo, hi = (bbox[0], bbox[2]) if bbox else (0, w - 1)
    for i in range(n):
        s = int(round(lo + (hi - lo) * i / n))
        e = int(round(lo + (hi - lo) * (i + 1) / n))
        if axis == 'y':
            band = a[s:e + 1][mask[s:e + 1]]
        else:
            band = a[:, s:e + 1][mask[:, s:e + 1]]
        if len(band) == 0:
            continue
        band = band[band[:, 3] > 0.8]
        if len(band) == 0:
            continue
        mean = band.mean(axis=0)
        out.append({'band': i, 'pos': [s, e], 'hex': hex_colour(mean),
                    'rgba': [round(float(v), 3) for v in mean]})
    return out


# ---------------------------------------------------------------- contours
def marching_squares(mask, level=0.5):
    """Return list of closed loops (float arrays Nx2 [x, y]) of the mask
    boundary, interpolated to sub-pixel positions."""
    h, w = mask.shape
    # pad so loops close on the border
    m = np.zeros((h + 2, w + 2), np.float32)
    m[1:-1, 1:-1] = mask.astype(np.float32)
    segs = []  # ((x1,y1), (x2,y2))
    for yy in range(h + 1):
        row0 = m[yy]
        row1 = m[yy + 1]
        for xx in range(w + 1):
            a = row0[xx]
            b = row0[xx + 1]
            c = row1[xx + 1]
            d = row1[xx]
            idx = (a > level) * 8 + (b > level) * 4 + (c > level) * 2 + (d > level)
            if idx in (0, 15):
                continue
            # edge crossing points (offset by -1 because of padding)
            top = None
            right = None
            bottom = None
            left = None
            if (a > level) != (b > level):
                t = float((level - a) / (b - a)) if b != a else 0.5
                top = (xx + t - 1.0, yy - 1.0)
            if (b > level) != (c > level):
                t = float((level - b) / (c - b)) if c != b else 0.5
                right = (xx, yy + t - 1.0)
            if (d > level) != (c > level):
                t = float((level - d) / (c - d)) if c != d else 0.5
                bottom = (xx + t - 1.0, yy)
            if (a > level) != (d > level):
                t = float((level - a) / (d - a)) if d != a else 0.5
                left = (xx - 1.0, yy + t - 1.0)
            pts = [p for p in (top, right, bottom, left) if p is not None]
            # Connect pairs following the standard marching-squares table.
            # For simplicity use the "inside on left" rule by orientation.
            if len(pts) == 2:
                segs.append((pts[0], pts[1]))
            elif len(pts) == 4:
                # saddle: resolve with centre value
                centre = (a + b + c + d) / 4
                if centre > level:
                    segs.append((top, right))
                    segs.append((bottom, left))
                else:
                    segs.append((top, left))
                    segs.append((right, bottom))
    # link segments into loops
    key = lambda p: (round(p[0], 4), round(p[1], 4))
    adj = {}
    for p1, p2 in segs:
        adj.setdefault(key(p1), []).append(p2)
        adj.setdefault(key(p2), []).append(p1)
    loops = []
    visited = set()
    for start in list(adj):
        if start in visited:
            continue
        loop = [start]
        visited.add(start)
        cur = start
        prev = None
        while True:
            nxts = adj[cur]
            nxt = None
            for cand in nxts:
                kc = key(cand)
                if kc not in visited:
                    nxt = (cand, kc)
                    break
            if nxt is None:
                break
            cand, kc = nxt
            visited.add(kc)
            loop.append(kc)
            prev, cur = cur, kc
        if len(loop) >= 8:
            loops.append(np.array(loop, np.float32))
    return loops


def resample(points, n):
    """Resample a closed polyline at n roughly uniform arc-length steps."""
    pts = points
    if not np.allclose(pts[0], pts[-1]):
        pts = np.vstack([pts, pts[0]])
    seg = np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(axis=1))
    cum = np.concatenate([[0], np.cumsum(seg)])
    total = cum[-1]
    if total <= 0:
        return pts[:n]
    t = np.linspace(0, total, n, endpoint=False)
    xs = np.interp(t, cum, pts[:, 0])
    ys = np.interp(t, cum, pts[:, 1])
    return np.stack([xs, ys], axis=1)


def smooth_closed(points, sigma_steps):
    if sigma_steps <= 0:
        return points
    k = int(sigma_steps * 3) + 1
    xs = np.arange(-k, k + 1)
    w = np.exp(-(xs ** 2) / (2 * sigma_steps ** 2))
    w /= w.sum()
    out = np.empty_like(points)
    for i in range(points.shape[1] if points.ndim > 1 else 1):
        col = points[:, i]
        pad = np.concatenate([col[-k:], col, col[:k]])
        out[:, i] = np.convolve(pad, w, mode='same')[k:-k]
    return out


def contour_metrics(points, smooth_steps=0):
    """Arc length, signed curvature, and curvature extrema of a closed loop."""
    pts = resample(points, max(64, min(900, len(points) * 2)))
    sm = smooth_closed(pts, smooth_steps)
    # first/second derivatives wrt arc length index (uniform sampling)
    d1 = np.roll(sm, -1, axis=0) - np.roll(sm, 1, axis=0)
    d2 = np.roll(sm, -1, axis=0) - 2 * sm + np.roll(sm, 1, axis=0)
    cross = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    speed = np.sqrt((d1 ** 2).sum(axis=1)) + 1e-9
    # arc length per step
    seg = np.sqrt(((np.roll(pts, -1, axis=0) - pts) ** 2).sum(axis=1))
    ds = np.sqrt(seg * np.roll(seg, 1)) + 1e-9
    kappa = cross / (speed ** 3) / np.maximum(ds, 1e-9)
    # arc length from start
    s = np.concatenate([[0], np.cumsum(np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(axis=1)))])
    total = s[-1] + float(np.sqrt(((pts[0] - pts[-1]) ** 2).sum()))
    # landmarks: smooth kappa, pick local extrema of |kappa| spaced out
    k_abs = np.abs(smooth_closed(kappa.reshape(-1, 1), 2).ravel())
    thr = max(0.02, np.percentile(k_abs, 85))
    order = np.argsort(-k_abs)
    picks = []
    min_sep = max(4, len(pts) // 24)
    for i in order:
        if k_abs[i] < thr:
            break
        if all(min(abs(int(i) - p), len(pts) - abs(int(i) - p)) > min_sep for p in picks):
            picks.append(int(i))
        if len(picks) >= 16:
            break
    picks.sort()
    landmarks = []
    for i in picks:
        landmarks.append({
            'x': round(float(sm[i, 0]), 2), 'y': round(float(sm[i, 1]), 2),
            's': round(float(s[i]), 1),
            'frac': round(float(s[i] / max(total, 1e-9)), 3),
            'kappa': round(float(kappa[i]), 4),
            'radius': round(float(1 / max(abs(kappa[i]), 1e-6)), 1),
        })
    # bounding box of loop
    return {
        'n_points': int(len(pts)),
        'perimeter': round(float(total), 1),
        'area_approx': round(float(abs(np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) -
                                             np.roll(pts[:, 0], -1) * pts[:, 1]) / 2)), 1),
        'landmarks': landmarks,
        'points': sm,  # runtime use only, not JSON-serialised
    }


def width_profile(mask, axis='x', n=10):
    """Mean run length of the ink mask along scanlines of `axis`."""
    bbox = bbox_of(mask)
    if bbox is None:
        return []
    x0, y0, x1, y1 = bbox
    out = []
    if axis == 'x':  # horizontal scanlines -> widths at sampled y
        ys = np.linspace(y0, y1, n + 1).astype(int)
        for y in yranges(ys):
            runs_row = []
            for yy in range(y[0], y[1] + 1):
                runs_row += [e - s + 1 for s, e in runs(mask[yy])]
            if runs_row:
                out.append({'band': int(y[0]), 'y': [int(y[0]), int(y[1])],
                            'mean_width': round(float(np.mean(runs_row)), 2),
                            'max_width': int(max(runs_row)), 'n_runs': len(runs_row)})
    else:
        xs = np.linspace(x0, x1, n + 1).astype(int)
        for x in yranges(xs):
            runs_col = []
            for xx in range(x[0], x[1] + 1):
                runs_col += [e - s + 1 for s, e in runs(mask[:, xx])]
            if runs_col:
                out.append({'band': int(x[0]), 'x': [int(x[0]), int(x[1])],
                            'mean_height': round(float(np.mean(runs_col)), 2),
                            'max_height': int(max(runs_col)), 'n_runs': len(runs_col)})
    return out


def yranges(vals):
    out = []
    for a, b in runs(np.ones(len(vals), bool)):
        out.append((int(vals[a]), int(vals[b])))
    return out


# ---------------------------------------------------------------- compare
def compare(ref, hand, bg=(246, 246, 243)):
    """Metrics between reference RGBA float array and candidate RGBA array."""
    if ref.shape != hand.shape:
        raise ValueError(f'size mismatch: ref {ref.shape[:2]} vs hand {hand.shape[:2]}')
    # composite over bg for colour comparisons
    def comp(a):
        b = np.array(bg, np.float32) / 255.0
        return a[:, :, :3] * a[:, :, 3:4] + b * (1 - a[:, :, 3:4])

    rm = ref[:, :, 3] > 0.5
    hm = hand[:, :, 3] > 0.5
    inter = (rm & hm).sum()
    union = (rm | hm).sum()
    iou = float(inter / union) if union else 1.0
    # boundary distance via brute force on reduced contour points
    def boundary(a):
        loops = marching_squares(a[:, :, 3], 0.5)
        pts = np.vstack(loops) if loops else np.zeros((0, 2))
        return pts
    rb = boundary(ref)
    hb = boundary(hand)
    dist = {}
    if len(rb) and len(hb):
        if len(rb) > 1500:
            rb = rb[np.linspace(0, len(rb) - 1, 1500).astype(int)]
        if len(hb) > 1500:
            hb = hb[np.linspace(0, len(hb) - 1, 1500).astype(int)]
        dmat = np.sqrt(((rb[:, None, :] - hb[None, :, :]) ** 2).sum(axis=2))
        d_rh = dmat.min(axis=1)
        d_hr = dmat.min(axis=0)
        both = np.concatenate([d_rh, d_hr])
        dist = {
            'mean': round(float(both.mean()), 2),
            'p50': round(float(np.percentile(both, 50)), 2),
            'p90': round(float(np.percentile(both, 90)), 2),
            'max': round(float(both.max()), 2),
        }
    rc = comp(ref)
    hc = comp(hand)
    diff = np.abs(rc - hc)
    # mean abs error over pixels where either has ink
    anymask = rm | hm
    mae = float(diff[anymask].mean()) if anymask.any() else 0.0
    mae_all = float(diff.mean())
    worst = []
    if len(rb) and len(hb):
        for pts, d, tag in ((rb, d_rh, 'need_more' if False else 'ref_edge'),
                            (hb, d_hr, 'hand_edge')):
            for i in np.argsort(-d)[:40]:
                if d[i] < 1.5:
                    continue
                worst.append({'which': tag, 'x': round(float(pts[i, 0]), 1),
                              'y': round(float(pts[i, 1]), 1),
                              'd': round(float(d[i]), 2)})
    return {
        'alpha_iou': round(iou, 4),
        'boundary_px': dist,
        'rgb_mae_ink': round(mae * 255 / 255, 4),
        'rgb_mae_all': round(mae_all, 4),
        'ref_px': int(rm.sum()), 'hand_px': int(hm.sum()),
        'worst': worst,
    }


def diff_overlay(ref, hand, path, upscale=2):
    """PNG overlay: grey = both, red = reference only, blue = candidate only,
    green = colour mismatch where both have ink."""
    h, w = ref.shape[:2]
    rm = ref[:, :, 3] > 0.5
    hm = hand[:, :, 3] > 0.5
    canvas = np.full((h, w, 3), 0.96, np.float32)
    both = rm & hm
    canvas[both] = (0.55, 0.55, 0.55)
    canvas[rm & ~hm] = (0.90, 0.10, 0.10)
    canvas[hm & ~rm] = (0.10, 0.25, 0.90)
    # colour error on shared area
    def comp(a):
        b = np.array([246, 246, 243], np.float32) / 255.0
        return a[:, :, :3] * a[:, :, 3:4] + b * (1 - a[:, :, 3:4])
    ce = np.abs(comp(ref) - comp(hand)).max(axis=2)
    canvas[both & (ce > 0.10)] = (0.15, 0.75, 0.20)
    im = Image.fromarray((canvas * 255).astype(np.uint8))
    if upscale != 1:
        im = im.resize((w * upscale, h * upscale), Image.NEAREST)
    # 8x8 coordinate grid every 16 source px
    d = ImageDraw.Draw(im)
    step = 16 * upscale
    for x in range(0, w, 16):
        d.line([(x * upscale, 0), (x * upscale, h * upscale)], fill=(0, 0, 0, 30))
    for y in range(0, h, 16):
        d.line([(0, y * upscale), (w * upscale, y * upscale)], fill=(0, 0, 0, 30))
    im.save(path)



def corner_candidates(loop, smooth=6, min_sep_frac=0.04, top=24):
    """Curvature-peak corners of a closed contour loop.

    Returns list of dicts with position, tangent vector, turn angle (the
    total heading change across a +-window), curvature radius and arc fraction.
    """
    pts = resample(loop, max(120, min(1200, len(loop) * 3)))
    sm = smooth_closed(pts, smooth)
    n = len(sm)
    d1 = np.roll(sm, -1, axis=0) - np.roll(sm, 1, axis=0)
    d2 = np.roll(sm, -1, axis=0) - 2 * sm + np.roll(sm, 1, axis=0)
    cross = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
    speed = np.sqrt((d1 ** 2).sum(axis=1)) + 1e-9
    seg = np.sqrt(((np.roll(pts, -1, axis=0) - pts) ** 2).sum(axis=1))
    ds = np.sqrt(seg * np.roll(seg, 1)) + 1e-9
    kappa = cross / (speed ** 3) / np.maximum(ds, 1e-9)
    s = np.concatenate([[0], np.cumsum(np.sqrt(((pts[1:] - pts[:-1]) ** 2).sum(axis=1)))])
    total = float(s[-1] + np.sqrt(((pts[0] - pts[-1]) ** 2).sum()))
    heading = np.arctan2(d1[:, 1], d1[:, 0])
    wins = max(2, int(n * 0.02))
    # signed turn across window: heading[i+w] - heading[i-w], wrapped
    turn = np.zeros(n)
    for i in range(n):
        a = heading[(i + wins) % n]
        b = heading[(i - wins) % n]
        d = a - b
        while d > math.pi: d -= 2 * math.pi
        while d < -math.pi: d += 2 * math.pi
        turn[i] = d
    k_abs = np.abs(smooth_closed(kappa.reshape(-1, 1), 2).ravel())
    picks = []
    order = np.argsort(-k_abs)
    min_sep = max(3, int(n * min_sep_frac))
    for i in order:
        if all(min(abs(int(i) - p), n - abs(int(i) - p)) > min_sep for p in picks):
            picks.append(int(i))
        if len(picks) >= top:
            break
    picks.sort()
    out = []
    for i in picks:
        out.append({
            'x': round(float(sm[i, 0]), 2), 'y': round(float(sm[i, 1]), 2),
            'frac': round(float(s[i] / max(total, 1e-9)), 3),
            'angle_deg': round(float(math.degrees(math.atan2(d1[i, 1], d1[i, 0]))), 1),
            'turn_deg': round(float(math.degrees(turn[i])), 1),
            'kappa': round(float(kappa[i]), 4),
            'radius': round(float(1 / max(abs(kappa[i]), 1e-6)), 1),
        })
    return out



def bezier_handles(loop, anchors):
    """Fit cubic Hermite handle lengths for hand-chosen anchor arc fractions.

    `anchors` is a sorted list of arc-length fractions (0..1) where the pen
    stops.  For each span the measured contour gives the endpoints and the
    one-sided unit tangents; the two handle lengths come from a 2-parameter
    least-squares fit against the measured contour samples of that span,
    clipped to [0.05, 1.2] of the span arc length so the result stays a sane
    hand-drawn curve.  Prints (and returns) a path `d` string; the anchor
    choice is the author's, the numbers are measurements.
    """
    pts = resample(loop, 2400)
    seg = np.sqrt(((np.roll(pts, -1, axis=0) - pts) ** 2).sum(axis=1))
    s_cum = np.concatenate([[0], np.cumsum(seg)])
    total = float(s_cum[-1])
    s_cum = s_cum[:len(pts)]
    n = len(pts)
    idx = [min(int(round(a * n)), n - 1) for a in anchors]

    def unit(v):
        ln = float(np.hypot(*v))
        return v / (ln if ln else 1.0)

    def tang_fwd(i0, k):
        return unit(pts[(i0 + k) % n] - pts[i0])

    def tang_bwd(i1, k):
        return unit(pts[i1] - pts[(i1 - k) % n])

    out = []
    for j in range(len(idx)):
        i0 = idx[j]
        i1 = idx[(j + 1) % len(idx)]
        count = (i1 - i0) % n
        if count == 0:
            count = n
        P0 = pts[i0].copy()
        P3 = pts[i1].copy()
        arc = 0.0
        for k in range(count):
            arc += float(np.hypot(*(pts[(i0 + k + 1) % n] - pts[(i0 + k) % n])))
        k_t = max(2, min(count // 4, 12))
        T0 = tang_fwd(i0, k_t)
        T3 = tang_bwd(i1, k_t)
        m = max(8, count // 2)
        ts = np.linspace(0.03, 0.97, m)
        S = np.array([pts[(i0 + int(round(t * count))) % n] for t in ts])
        t = ts[:, None]
        B0 = ((1 - t) ** 3 + 3 * (1 - t) ** 2 * t) * P0 + (3 * (1 - t) * t ** 2 + t ** 3) * P3
        U0 = 3 * (1 - t) ** 2 * t * (T0 * arc)[None, :]
        U1 = 3 * (1 - t) * t ** 2 * (-T3 * arc)[None, :]
        A = np.zeros((2 * len(ts), 2))
        rhs = np.zeros(2 * len(ts))
        A[0::2, 0] = U0[:, 0]; A[1::2, 0] = U0[:, 1]
        A[0::2, 1] = U1[:, 0]; A[1::2, 1] = U1[:, 1]
        rhs[0::2] = (S - B0)[:, 0]; rhs[1::2] = (S - B0)[:, 1]
        sol, *_ = np.linalg.lstsq(A, rhs, rcond=None)
        a = float(np.clip(sol[0], 0.05, 1.2))
        b = float(np.clip(sol[1], 0.05, 1.2))
        C1 = P0 + T0 * arc * a
        C2 = P3 - T3 * arc * b
        out.append({'P0': P0, 'C1': C1, 'C2': C2, 'P3': P3, 'arc': arc,
                    'h0': a, 'h1': b, 'turn': float(np.degrees(np.arctan2(
                        T0[0] * T3[1] - T0[1] * T3[0], T0[0] * T3[0] + T0[1] * T3[1])))})
    d = f'M{out[0]["P0"][0]:.2f} {out[0]["P0"][1]:.2f}'
    for o in out:
        d += (f' C{o["C1"][0]:.2f} {o["C1"][1]:.2f} {o["C2"][0]:.2f} {o["C2"][1]:.2f} '
              f'{o["P3"][0]:.2f} {o["P3"][1]:.2f}')
    d += ' Z'
    return d, out



def extreme_points(loop, dirs=8):
    """Directional extreme points of the contour (tips/corners)."""
    pts = resample(loop, 2400)
    n = len(pts)
    out = []
    dir_vecs = []
    for i in range(dirs):
        ang = 2 * math.pi * i / dirs
        dir_vecs.append((math.cos(ang), math.sin(ang)))
    for dx, dy in dir_vecs:
        proj = pts[:, 0] * dx + pts[:, 1] * dy
        i = int(np.argmax(proj))
        out.append({'dir': round(math.degrees(math.atan2(dy, dx)), 1),
                    'x': round(float(pts[i, 0]), 2), 'y': round(float(pts[i, 1]), 2),
                    'frac': round(i / n, 4)})
    return out


def contour_table(loop, step=20.0):
    """Ordered samples of the largest contour at ~`step` px spacing."""
    pts = resample(loop, max(200, int(np.sqrt(((loop[1:] - loop[:-1]) ** 2).sum(axis=1)).sum()) * 3))
    seg = np.sqrt(((np.roll(pts, -1, axis=0) - pts) ** 2).sum(axis=1))
    s = np.concatenate([[0], np.cumsum(seg)])
    total = float(s[-1])
    d1 = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    out = []
    pos = 0.0
    while pos < total:
        idx = int(np.searchsorted(s, pos))
        idx %= len(pts)
        ang = math.degrees(math.atan2(d1[idx, 1], d1[idx, 0]))
        out.append({'frac': round(pos / total, 3), 'x': round(float(pts[idx, 0]), 1),
                    'y': round(float(pts[idx, 1]), 1), 'angle_deg': round(ang, 1)})
        pos += step
    return out, total


# ---------------------------------------------------------------- report
def measure(path, json_out=None, k=8, n_grad=12, smooth=4, n_width=10):
    a, im = load_rgba(path)
    h, w = a.shape[:2]
    mask = ink_mask(a, 0.5)
    bbox = bbox_of(mask)
    report = {
        'file': path, 'size': [w, h],
        'bbox': bbox,
        'bbox_wh': [bbox[2] - bbox[0] + 1, bbox[3] - bbox[1] + 1] if bbox else None,
        'alpha_bbox': bbox_of(a[:, :, 3] > 0.02),
        'ink_px': int(mask.sum()),
        'solid_px': int((a[:, :, 3] > 0.95).sum()),
        'min_alpha_ink': round(float(a[mask][:, 3].min()), 3) if mask.any() else None,
        'palette': sample_colours(a, k=min(k, 12)),
        'gradient_y': gradient_profile(a, 'y', bbox, n=n_grad) if bbox else [],
        'gradient_x': gradient_profile(a, 'x', bbox, n=n_grad) if bbox else [],
        'width_x': width_profile(mask, 'x', n=n_width),
        'width_y': width_profile(mask, 'y', n=n_width),
        'contours': [],
    }
    loops = marching_squares(a[:, :, 3], 0.5)
    # sort loops by area descending
    infos = []
    for loop in loops:
        cm = contour_metrics(loop, smooth)
        infos.append(cm)
    infos.sort(key=lambda c: -c['area_approx'])
    for idx, cm in enumerate(infos[:8]):
        report['contours'].append({
            'index': idx,
            'perimeter': cm['perimeter'],
            'area_approx': cm['area_approx'],
            'landmarks': cm['landmarks'],
        })
    if json_out:
        with open(json_out, 'w') as f:
            json.dump(report, f, ensure_ascii=False, indent=1)
    return report


def print_report(rep, max_landmarks=10):
    print(f"== {rep['file']}  size={rep['size']}  bbox={rep['bbox']} "
          f"wh={rep['bbox_wh']}  ink={rep['ink_px']}px")
    print('palette:')
    for c in rep['palette'][:8]:
        print(f"  {c['hex']:<22} share={c['share']}")
    if rep['gradient_y']:
        print('gradient_y:', ' '.join(
            f"[{g['pos'][0]}-{g['pos'][1]}] {g['hex']}" for g in rep['gradient_y']))
        print('gradient_x:', ' '.join(
            f"[{g['pos'][0]}-{g['pos'][1]}] {g['hex']}" for g in rep['gradient_x']))
    print('contours:', len(rep['contours']))
    for c in rep['contours'][:4]:
        print(f"  contour {c['index']}: perim={c['perimeter']} area~{c['area_approx']}")
        for lm in c['landmarks'][:max_landmarks]:
            print(f"    (x={lm['x']},y={lm['y']}) s={lm['s']} frac={lm['frac']} "
                  f"kappa={lm['kappa']} r={lm['radius']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ref')
    ap.add_argument('--hand')
    ap.add_argument('--out-prefix')
    ap.add_argument('--json')
    ap.add_argument('--k', type=int, default=8)
    ap.add_argument('--smooth', type=float, default=4)
    ap.add_argument('--table', type=float, default=0.0,
                    help='print contour table of largest loop at STEP px spacing')
    ap.add_argument('--corners', type=int, default=0, help='print N corner candidates')
    ap.add_argument('--anchors', default='', help='comma separated arc fractions for Hermite fits')
    ap.add_argument('--extremes', action='store_true', help='print directional extreme points')
    args = ap.parse_args()
    rep = measure(args.ref, json_out=args.json, k=args.k, smooth=args.smooth)
    print_report(rep)
    if args.table or args.corners or args.anchors or args.extremes:
        a, _ = load_rgba(args.ref)
        loops = marching_squares(a[:, :, 3], 0.5)
        if loops:
            def loop_area(l):
                return abs(np.sum(l[:, 0] * np.roll(l[:, 1], -1) - np.roll(l[:, 0], -1) * l[:, 1]) / 2)
            loop = max(loops, key=loop_area)
            if args.corners:
                print(f'corner candidates (top {args.corners}):')
                for c in corner_candidates(loop, top=args.corners):
                    print(f"  frac={c['frac']} x={c['x']} y={c['y']} "
                          f"ang={c['angle_deg']} turn={c['turn_deg']} "
                          f"r={c['radius']} k={c['kappa']}")
            if args.extremes:
                print('extreme points:')
                for e in extreme_points(loop):
                    print(f"  dir={e['dir']} frac={e['frac']} ({e['x']},{e['y']})")
            if args.anchors:
                anchors = sorted(float(x) for x in args.anchors.split(','))
                d, segs = bezier_handles(loop, anchors)
                print('hermite path:')
                print(d)
                for i, o in enumerate(segs):
                    print(f"  seg{i}: turn={o['turn']:.1f} arc={o['arc']:.1f} "
                          f"h0={o['h0']:.3f} h1={o['h1']:.3f}")
            if args.table:
                print(f'contour table (step {args.table}px):')
                tbl, total = contour_table(loop, args.table)
                print(f'  perimeter={total:.1f}')
                for t in tbl:
                    print(f"  f={t['frac']:.3f} ({t['x']},{t['y']}) ang={t['angle_deg']}")
    if args.hand:
        ref, _ = load_rgba(args.ref)
        hand, _ = load_rgba(args.hand)
        if ref.shape != hand.shape:
            him = Image.open(args.hand).convert('RGBA').resize(
                (ref.shape[1], ref.shape[0]), Image.LANCZOS)
            hand = np.asarray(him).astype(np.float32) / 255.0
        m = compare(ref, hand)
        m_print = {k: v for k, v in m.items() if k != 'worst'}
        print('compare:', json.dumps(m_print, ensure_ascii=False))
        # cluster worst points and print representative ones
        ws = m.get('worst', [])
        if ws:
            print('worst boundary points (clustered within 12px):')
            clusters = []
            for w in ws:
                for c in clusters:
                    if abs(c['x'] - w['x']) < 12 and abs(c['y'] - w['y']) < 12:
                        if w['d'] > c['d']:
                            c.update(w)
                        break
                else:
                    clusters.append(dict(w))
            for c in sorted(clusters, key=lambda c: -c['d'])[:14]:
                print(f"  {c['which']} ({c['x']},{c['y']}) d={c['d']}")
        if args.out_prefix:
            diff_overlay(ref, hand, args.out_prefix + '_diff.png')


if __name__ == '__main__':
    main()
