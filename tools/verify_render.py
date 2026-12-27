#!/usr/bin/env python3
"""Render every exposed icon SVG with Rsvg and fail on XML-valid but broken SVGs.

Requires PyGObject (Rsvg 2.0) and pycairo:
  Debian/Ubuntu: python3-gi python3-cairo gir1.2-rsvg-2.0
  Fedora:        python3-gobject python3-cairo librsvg2
This checks actual rendering, not just XML parsing.
"""
from __future__ import annotations

import sys
from pathlib import Path

try:
    import gi
    gi.require_version('Rsvg', '2.0')
    from gi.repository import Rsvg
    import cairo
except Exception as exc:  # pragma: no cover - environment diagnostic
    print(f'error: verify_render requires PyGObject/Rsvg and pycairo: {exc}', file=sys.stderr)
    raise SystemExit(2)

REPO = Path(__file__).resolve().parent.parent
LINKS = REPO / 'scalable' / 'apps'
SIZE = 96


def render_check(path: Path) -> int:
    handle = Rsvg.Handle.new_from_file(str(path))
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, SIZE, SIZE)
    cr = cairo.Context(surf)
    vp = Rsvg.Rectangle()
    vp.x = 0
    vp.y = 0
    vp.width = SIZE
    vp.height = SIZE
    handle.render_document(cr, vp)
    surf.flush()
    data = bytes(surf.get_data())
    stride = surf.get_stride()
    # count rows containing any non-transparent pixel
    nonzero = 0
    for y in range(SIZE):
        if any(data[y * stride + 3:(y + 1) * stride:4]):
            nonzero += 1
    return nonzero


def main() -> int:
    if not LINKS.is_dir():
        print('error: missing scalable/apps', file=sys.stderr)
        return 1
    icons = sorted(LINKS.glob('*.svg'))
    if not icons:
        print('error: no icon SVGs found', file=sys.stderr)
        return 1
    failures: list[str] = []
    for path in icons:
        try:
            rows = render_check(path)
        except Exception as exc:
            failures.append(f'{path.name}: {exc}')
            continue
        if rows < SIZE // 4:
            failures.append(f'{path.name}: rendered almost blank ({rows}/{SIZE} rows with alpha)')
    for f in failures:
        print('error:', f, file=sys.stderr)
    if failures:
        print(f'FAILED: {len(failures)} render failure(s) out of {len(icons)}', file=sys.stderr)
        return 1
    print(f'OK: rendered {len(icons)} icon IDs with Rsvg at {SIZE}px')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
