#!/usr/bin/env python3
"""Shared Bezeline optical-keyline geometry helpers.

The keyline family is based on Material-style equal-area keylines, extended with
an aspect-ratio growth term for tall / wide rectangles.  All sizes are in canvas
pixels (192x192 canvas; squircle plate is 168.006 wide).
"""
from __future__ import annotations

import math
import re

import numpy as np
from PIL import Image, ImageDraw

# --- approved optical keyline parameters (2026-12-29) ---
KEYLINE_S = 108.0          # square keyline side (canvas px)
KEYLINE_RC = 20.0 / 18.0   # circle keyline diameter / S  (circle d = 120)
KEYLINE_RR = 0.8           # short side / long side for vertical/horizontal rectangles
KEYLINE_K = 0.09           # aspect-ratio growth coefficient
KEYLINE_E0 = 0.25          # growth saturation constant
KEYLINE_GUARD = 1.5        # hard clearance from squircle edge for all visible ink (alpha>0.5)

# Icons whose main silhouette is treated as a circle (reviewed list; includes
# animeko / baobab which are compact rounded shapes that visually read as circles).
KEYLINE_CIRCLE = {
    'org.kde.kate',
    'google-chrome',
    'chromium',
    'telegramdesktop',
    'postman',
    'spotify',
    'qbittorrent',
    'SPlayer-Next', 'animeko', 'com.obsproject.Studio', 'com.ovital.map',
    'firefox', 'kelivo', 'krita', 'lutris_ubisoft-connect', 'mpv',
    'net.davidotek.pupgui2', 'net.lutris.Lutris', 'noctalia',
    'org.freedesktop.MalcontentControl', 'org.gnome.Settings', 'org.gnome.Snapshot',
    'org.gnome.baobab', 'org.gnome.clocks', 'org.ppsspp.PPSSPP', 'rustdesk',
    'todesk', 'waydroid',
}

# LOGO icons that keep their legacy/bespoke geometry (documented exceptions).
# application-x-executable: full-bleed gears, 512 art canvas mapped to the
# 168.006 squircle plate (SAFE_OVERRIDE=168) and cut by the container edge.
KEYLINE_EXCEPTIONS = {'application-x-executable', 'motrix', 'com.baidu.NetDisk', 'steam'}


def sample_squircle_path(path_d: str, points_per_seg: int = 24):
    """Parse an SVG path made of M/L/C/Z into a polyline (list of (x, y))."""
    toks = re.findall(r'[A-Za-z]|-?\d+(?:\.\d+)?', path_d)
    i = 0
    cur = None
    start = None
    pts = []
    while i < len(toks):
        c = toks[i]
        i += 1
        if c == 'M':
            cur = (float(toks[i]), float(toks[i + 1]))
            i += 2
            start = cur
            pts.append(cur)
        elif c == 'C':
            x1, y1, x2, y2, x3, y3 = map(float, toks[i:i + 6])
            i += 6
            x0, y0 = cur
            for k in range(1, points_per_seg + 1):
                t = k / points_per_seg
                mt = 1 - t
                x = mt ** 3 * x0 + 3 * mt * mt * t * x1 + 3 * mt * t * t * x2 + t ** 3 * x3
                y = mt ** 3 * y0 + 3 * mt * mt * t * y1 + 3 * mt * t * t * y2 + t ** 3 * y3
                pts.append((x, y))
            cur = (x3, y3)
        elif c in ('Z', 'z'):
            if cur != start:
                pts.append(start)
            cur = start
        elif c == 'L':
            x, y = float(toks[i]), float(toks[i + 1])
            i += 2
            pts.append((x, y))
            cur = (x, y)
        else:
            raise ValueError('unsupported path command: ' + c)
    return np.array(pts, dtype=float)


class SquircleField:
    """Signed distance field of the Dux squircle in canvas coordinates.

    Positive values are inside the squircle.  `clearance(xs, ys)` samples the
    field bilinearly.  Only visible ink needs to be tested, so we sample the
    points passed in rather than every canvas pixel.
    """

    def __init__(self, dux_d: str, tx: float, ty: float, scale: float,
                 canvas: float = 192.0, grid: float = 0.5):
        pts = sample_squircle_path(dux_d)
        pts[:, 0] = tx + pts[:, 0] * scale
        pts[:, 1] = ty + pts[:, 1] * scale
        self.canvas = canvas
        self.grid = grid
        self.n = int(round(canvas / grid))
        coords = (np.arange(self.n) + 0.5) * grid
        gx, gy = np.meshgrid(coords, coords)
        X = gx.reshape(-1)
        Y = gy.reshape(-1)
        min_d2 = np.full(X.shape, 1e9, dtype=np.float64)
        A = pts[:-1]
        B = pts[1:]
        for j in range(len(A)):
            ax, ay = A[j]
            bx, by = B[j]
            vx, vy = bx - ax, by - ay
            L2 = vx * vx + vy * vy
            if L2 == 0:
                continue
            t = np.clip(((X - ax) * vx + (Y - ay) * vy) / L2, 0.0, 1.0)
            dx = X - (ax + t * vx)
            dy = Y - (ay + t * vy)
            d2 = dx * dx + dy * dy
            np.minimum(min_d2, d2, out=min_d2)
        D = np.sqrt(min_d2).reshape(self.n, self.n)
        im = Image.new('L', (self.n, self.n), 0)
        dr = ImageDraw.Draw(im)
        poly = [((x / grid) - 0.5, (y / grid) - 0.5) for x, y in pts]
        dr.polygon(poly, fill=255)
        inside = np.asarray(im) > 127
        self.D = np.where(inside, D, -D)
        self.pts = pts

    def clearance(self, xs, ys):
        x = np.asarray(xs, dtype=float)
        y = np.asarray(ys, dtype=float)
        g = self.grid
        n = self.n
        fx = x / g - 0.5
        fy = y / g - 0.5
        x0 = np.floor(fx).astype(int)
        y0 = np.floor(fy).astype(int)
        x1 = x0 + 1
        y1 = y0 + 1
        tx = fx - x0
        ty = fy - y0
        x0c = np.clip(x0, 0, n - 1)
        x1c = np.clip(x1, 0, n - 1)
        y0c = np.clip(y0, 0, n - 1)
        y1c = np.clip(y1, 0, n - 1)
        D = self.D
        v = (D[y0c, x0c] * (1 - tx) * (1 - ty) + D[y0c, x1c] * tx * (1 - ty) +
             D[y1c, x0c] * (1 - tx) * ty + D[y1c, x1c] * tx * ty)
        outside = (x < 0) | (x > self.canvas) | (y < 0) | (y > self.canvas)
        return np.where(outside, -1.0, v)


def compute_keyline_geometry(name, art_im, bbox, field: SquircleField,
                             cx: float, cy: float,
                             s_const: float = KEYLINE_S, rc: float = KEYLINE_RC,
                             rr: float = KEYLINE_RR, k: float = KEYLINE_K,
                             e0: float = KEYLINE_E0,
                             guard: float = KEYLINE_GUARD,
                             circle_names=None) -> dict:
    """Compute optical-keyline scale / anchor and guard for one LOGO icon.

    Returns a JSON-friendly dict used by build_theme.py and maintenance tools.
    """
    if circle_names is None:
        circle_names = KEYLINE_CIRCLE
    x0, y0, x1, y1 = map(float, bbox)
    bw, bh = x1 - x0, y1 - y0
    bcx, bcy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    asp = bw / bh if bh else 1.0
    is_circle = name in circle_names

    arr = np.asarray(art_im.convert('RGBA'))
    alpha = arr[:, :, 3].astype(np.float64) / 255.0
    H, W = alpha.shape
    xs_pix = np.arange(W, dtype=float) + 0.5
    ys_pix = np.arange(H, dtype=float) + 0.5
    X, Y = np.meshgrid(xs_pix, ys_pix)
    if is_circle:
        r = min(bw, bh) / 2.0
        region = ((X - bcx) ** 2 + (Y - bcy) ** 2) <= r * r
    else:
        region = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
    wmask = np.where(region, alpha, 0.0)
    wsum = wmask.sum()
    if wsum > 0:
        ucx = float((X * wmask).sum() / wsum)
        ucy = float((Y * wmask).sum() / wsum)
    else:
        ucx, ucy = bcx, bcy
    offx = abs(ucx - bcx) / bw if bw else 0.0
    offy = abs(ucy - bcy) / bh if bh else 0.0
    if is_circle:
        ax, ay = bcx, bcy
        anchor_mode = 'circle'
        shape_class = 'circle'
        key_w = key_h = rc * s_const
        s_key = (rc * s_const) / max(bw, bh)
    else:
        if max(offx, offy) <= 0.02:
            ax, ay = bcx, bcy
            anchor_mode = 'bbox'
        else:
            ax, ay = (bcx + ucx) / 2.0, (bcy + ucy) / 2.0
            anchor_mode = 'blend0.5'
        if asp <= rr * rc:
            shape_class = 'vertical'
            kw, kh = rr * rc * s_const, rc * s_const
        elif asp >= 1.0 / (rr * rc):
            shape_class = 'horizontal'
            kw, kh = rc * s_const, rr * rc * s_const
        else:
            shape_class = 'square'
            kw, kh = s_const, s_const
        if shape_class in ('vertical', 'horizontal'):
            e = max(asp, 1.0 / asp) - 1.0
            g = 1.0 + k * e / (e + e0)
            kw *= g
            kh *= g
        key_w, key_h = kw, kh
        s_key = min(kw / bw, kh / bh)

    # --- container guard: all visible pixels (alpha > 0.5) >= guard px inside squircle ---
    yy, xx = np.where(alpha > 0.5)
    px = xx.astype(float) + 0.5
    py = yy.astype(float) + 0.5

    def min_clear(sv):
        if len(px) == 0:
            return 999.0
        cxv = cx + sv * (px - ax)
        cyv = cy + sv * (py - ay)
        return float(field.clearance(cxv, cyv).min())

    clr_key = min_clear(s_key)
    limited = clr_key < guard
    if limited:
        lo, hi = 0.0, s_key
        for _ in range(30):
            mid = (lo + hi) / 2.0
            if min_clear(mid) >= guard:
                lo = mid
            else:
                hi = mid
        s = lo
        s_all = lo
        clearance = min_clear(s)
    else:
        s = s_key
        s_all = s_key
        clearance = clr_key

    return {
        'method': 'keyline',
        'shape_class': shape_class,
        'is_circle': is_circle,
        'aspect': asp,
        'bbox': [x0, y0, x1, y1],
        'bbox_center': [bcx, bcy],
        'uniform_centroid': [ucx, ucy],
        'offset_x': (ucx - bcx) / bw if bw else 0.0,
        'offset_y': (ucy - bcy) / bh if bh else 0.0,
        'anchor_mode': anchor_mode,
        'anchor': [ax, ay],
        'scale': s,
        's_key': s_key,
        's_all': s_all,
        'limited': bool(limited),
        'keyline_w': key_w,
        'keyline_h': key_h,
        'clearance': clearance,
        'params': {'S': s_const, 'rc': rc, 'rr': rr, 'k': k, 'e0': e0, 'guard': guard},
    }
