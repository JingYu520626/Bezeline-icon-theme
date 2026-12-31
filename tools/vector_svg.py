"""Helpers for normalising source SVGs into pixel-canvas vector artwork."""
from __future__ import annotations

import importlib.util
import os
import pathlib
import re
import shutil
import sys

_ATTR_RE = re.compile(r'([\w:-]+)\s*=\s*"([^"]*)"')
_COMMENT_RE = re.compile(r'<!--.*?-->', re.S)
_DECL_RE = re.compile(r'<\?xml[^>]*\?>|<!DOCTYPE[^>]*>', re.S)


def render_python() -> str:
    """Interpreter that has PyGObject/cairo (librsvg) for rendering SVGs.
    Falls back to BEZELINE_RENDER_PY, then the system python3."""
    if (importlib.util.find_spec('gi') is not None
            and importlib.util.find_spec('cairo') is not None):
        return sys.executable
    env = os.environ.get('BEZELINE_RENDER_PY')
    if env:
        return env
    for cand in ('/usr/bin/python3', '/usr/local/bin/python3'):
        if pathlib.Path(cand).is_file():
            return cand
    return shutil.which('python3') or 'python3'


def parse_svg(text: str):
    """Return (root_attrs, inner_markup, view_box_or_size)."""
    text = _DECL_RE.sub('', text)
    text = _COMMENT_RE.sub('', text)
    # Drop editor metadata / unused extension namespaces that are not declared
    # on the wrapped <svg> root (Inkscape, Sodipodi, RDF/Dublin Core).
    text = re.sub(r'<metadata\b[^>]*>.*?</metadata>', '', text, flags=re.S | re.I)
    for ns in ('inkscape', 'sodipodi', 'cc', 'dc', 'rdf'):
        text = re.sub(rf'<{ns}:[\w.-]+\b[^>]*>.*?</{ns}:[\w.-]+>', '', text, flags=re.S | re.I)
        text = re.sub(rf'<{ns}:[\w.-]+\b[^>]*/>', '', text, flags=re.S | re.I)
        text = re.sub(rf'\s{ns}:[\w:-]+\s*=\s*"[^"]*"', '', text)
    m = re.search(r'<svg\b([^>]*)>', text, re.S | re.I)
    if not m:
        raise ValueError('no <svg> root')
    attrs = {k: v for k, v in _ATTR_RE.findall(m.group(1))}
    end = text.rfind('</svg>')
    inner = text[m.end():end if end != -1 else len(text)]
    vb = _view_box(attrs)
    return attrs, inner, vb


def _view_box(attrs):
    raw = attrs.get('viewBox') or attrs.get('viewbox')
    if raw:
        nums = [float(x) for x in re.split(r'[\s,]+', raw.strip()) if x]
        if len(nums) == 4:
            return nums[0], nums[1], nums[2], nums[3]
    w = _length(attrs.get('width'))
    h = _length(attrs.get('height'))
    if w and h:
        return 0.0, 0.0, w, h
    raise ValueError('SVG has no usable viewBox/width/height')


def _length(value):
    if not value:
        return None
    m = re.match(r'\s*([0-9.]+)', str(value))
    return float(m.group(1)) if m else None


def prefix_ids(inner: str, prefix: str) -> str:
    """Namespace every id/reference so embedded sources cannot collide."""
    ids = re.findall(r'\bid="([^"]+)"', inner)
    ids += re.findall(r"\bid='([^']+)'", inner)
    for ident in sorted(set(ids), key=len, reverse=True):
        inner = inner.replace(f'id="{ident}"', f'id="{prefix}{ident}"')
        inner = inner.replace(f"id='{ident}'", f"id='{prefix}{ident}'")
        inner = inner.replace(f'url(#{ident})', f'url(#{prefix}{ident})')
        inner = inner.replace(f'href="#{ident}"', f'href="#{prefix}{ident}"')
        inner = inner.replace(f'#{ident}{{', f'#{prefix}{ident}{{')
    return inner


def fit_group(inner: str, vb, width: float, height: float) -> str:
    """Wrap inner markup in a group that fits its viewBox into width x height."""
    vx, vy, vw, vh = vb
    if vw <= 0 or vh <= 0:
        raise ValueError(f'bad viewBox {vb}')
    scale = min(width / vw, height / vh)
    tx = (width - vw * scale) / 2.0 - vx * scale
    ty = (height - vh * scale) / 2.0 - vy * scale
    return (f'<g transform="translate({tx:.4f} {ty:.4f}) scale({scale:.6f})">'
            f'{inner}</g>')


def wrap_svg(text: str, width: float, height: float, prefix: str) -> str:
    """Return a standalone SVG whose viewBox is 0 0 width height."""
    _attrs, inner, vb = parse_svg(text)
    body = prefix_ids(inner, prefix)
    body = fit_group(body, vb, width, height)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {width:g} {height:g}" width="{width:g}" height="{height:g}">'
            f'{body}</svg>\n')


def inner_of(path, width=None, height=None):
    """Read a normalised vector source and return its drawable body."""
    text = open(path, encoding='utf-8').read()
    attrs, inner, vb = parse_svg(text)
    w = width if width is not None else vb[2]
    h = height if height is not None else vb[3]
    if vb[0] or vb[1] or abs(vb[2] - w) > 1e-6 or abs(vb[3] - h) > 1e-6:
        inner = fit_group(inner, vb, w, h)
    return inner
