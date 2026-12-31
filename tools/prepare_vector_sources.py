#!/usr/bin/env python3
"""Materialise the per-icon pure-vector artwork into Bezeline-work/vector_src.

Each icon's artwork is normalised to the pixel canvas of the bitmap artwork it
replaces (same width/height, viewBox 0 0 W H).  Icon artwork comes from, in
order of preference:

1. Bezeline-work/handdrawn/<name>.svg - vector artwork authored by hand
   (measured contours fitted as cubic Beziers, gradients rebuilt) for icons
   whose upstream only ships raster artwork,
2. explicit SVG sources (official or previously authored vectors),
3. local official SVGs (sources.json src is an .svg, or a sibling
   hicolor/scalable/apps/<name>.svg next to the source PNG),
4. raw_inputs/<name>.svg or vector_sources/<name>.svg in the work directory,
5. two special rebuilds (LosslessCut official SVG edits, XMind ribbons).

Icons whose artwork still only exists as a bitmap are reported as PENDING and
keep their previously prepared vector_src file; no tracing fallback is used.

The build (build_theme.py) embeds vector_src/<name>.svg into the theme SVG;
no bitmap remains in the output.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

REPO = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / 'tools'))
import vector_svg  # noqa: E402
import source_materials  # noqa: E402

WORK = pathlib.Path(os.environ.get('BEZELINE_WORK', REPO.parent / 'Bezeline-work'))
RAW = WORK / 'raw_inputs'
VS = WORK / 'vector_sources'
HAND = WORK / 'handdrawn'
VEC = WORK / 'vector_src'
SRC = WORK / 'source_png'
ART = WORK / 'art_png'
PYTHON = sys.executable

# Icons whose current artwork is a deliberate bezeline-specific redraw; trace
# the bitmap instead of switching to a different official drawing.
TRACE = {
    'BakaXL', 'SPlayer-Next', 'animeko', 'bilibili', 'com.baidu.NetDisk',
    'com.github.marktext.marktext', 'com.obsproject.Studio', 'com.ovital.map',
    'com.qq.QQ', 'com.tencent.WeChat', 'com.tencent.wemeet', 'dbeaver',
    'io.github.flattool.Warehouse', 'io.github.troyeguo.koodo-reader',
    'kelivo', 'linglong-store', 'motrix', 'net.davidotek.pupgui2',
    'no.mifi.losslesscut', 'nutstore', 'org.audacityteam.Audacity',
    'org.fedoraproject.MediaWriter', 'org.gnome.Boxes', 'org.gnome.gthumb',
    'rime-desktop', 'rustdesk', 'timeshift', 'todesk', 'venera-next', 'waydroid',
}

LOSS_LESSCUT_SVG = pathlib.Path(
    '/var/lib/flatpak/exports/share/icons/hicolor/scalable/apps/no.mifi.losslesscut.svg')
FLATPAK_SCALABLE = pathlib.Path(
    '/var/lib/flatpak/exports/share/icons/hicolor/scalable/apps')

# Explicit SVG sources (key -> (kind, raw svg text)).
def explicit_source(name):
    def read(p):
        return pathlib.Path(p).read_text(encoding='utf-8')

    special = {
        'steam': WORK / 'steam.svg',
        'org.gnome.Ptyxis': WORK / 'org.gnome.Ptyxis.svg',
        'org.gnome.tweaks': WORK / 'org.gnome.tweaks.svg',
        'co.hyprlab.Hylki': RAW / 'hylki_logo.svg',
        'io.github.jingyu520626.HustNetworkAuth': WORK / 'io.github.jingyu520626.HustNetworkAuth.svg',
        'clash-verge': RAW / 'clash_cat.svg',
        'net.xmind.XMind': WORK / 'xmind_art.svg',
        # 无 β 标志的官方旧版矢量（Bezeline-work/krita.svg；原
        # raw_inputs/krita_nobeta.svg 只是把 64px 位图包进 SVG，不能用于纯矢量）
        'krita': WORK / 'krita.svg',
        'firefox': VS / 'di-firefox.svg',
        'slack': VS / 'di-slack.svg',
        'org.onlyoffice.desktopeditors': VS / 'di-onlyoffice.svg',
        'telegramdesktop': VS / 'di-telegram.svg',
        'gimp': VS / 'gimp.svg',
        'org.ppsspp.PPSSPP': VS / 'org.ppsspp.PPSSPP.svg',
        'io.github.koimsurai.Arke': VS / 'io.github.koimsurai.Arke.svg',
        'application-x-executable': pathlib.Path('/usr/share/icons/Adwaita/scalable/mimetypes/application-x-executable.svg'),
    }
    if name in special:
        p = special[name]
        if not p.exists():
            raise FileNotFoundError(p)
        return read(p)
    if name == 'kook-linux':
        # keep the black bubble wordmark, drop the green background path
        text = read(RAW / 'kook-linux-new-logo.svg')
        text = re.sub(r'<path[^>]*fill:#87eb00[^>]*/>', '', text, count=1)
        return text
    if name == 'deepseek-harness':
        text = read(VS / 'di-deepseek.svg')
        return text.replace('#4d6bfe', '#2D3139')
    return None


def local_source(name, src):
    if src and not re.match(r'^[a-z]+://', src) and src.lower().endswith(('.svg', '.svgz')):
        p = pathlib.Path(src)
        if p.exists():
            return p
    if src and src.startswith('/'):
        # sibling scalable SVG of an installed PNG icon
        p = pathlib.Path(src)
        parts = list(p.parts)
        for i, part in enumerate(parts):
            if re.match(r'^\d+x\d+(@\d+)?$', part):
                cand = pathlib.Path(*parts[:i]) / 'scalable' / 'apps' / f'{name}.svg'
                if cand.exists():
                    return cand
                break
    return None


def art_canvas(name, meta):
    art = meta.get('art')
    if art:
        p = pathlib.Path(art)
        if p.exists():
            with Image.open(p) as im:
                return p, im.size
    # Match build_theme.py: the artwork actually embedded for icons listed in
    # ART_OVERRIDE lives in art_png/ (whose canvas can differ from source_png,
    # e.g. bilibili 853×760, Clash Verge 1024, Rime/Krita 512). Fixed
    # BBOX_OVERRIDE coordinates are expressed on that art canvas.
    for p in (ART / f'{name}.png', SRC / f'{name}.png'):
        if p.exists():
            with Image.open(p) as im:
                return p, im.size
    for p in sorted(ART.glob(f'{name}*.png')):
        with Image.open(p) as im:
            return p, im.size
    size = meta.get('art_size')
    if size:
        return None, (size[0], size[1])
    raise FileNotFoundError(f'no canvas reference for {name}')


def potrace_mask(mask, td):
    """Trace a boolean mask (True = shape) to a potrace path group."""
    h, w = mask.shape
    bits = np.packbits(mask.astype(np.uint8), axis=1)
    pbm = pathlib.Path(td) / 'm.pbm'
    svg = pathlib.Path(td) / 'm.svg'
    with open(pbm, 'wb') as f:
        f.write(b'P4\n%d %d\n' % (w, h))
        f.write(bits.tobytes())
    subprocess.run(['potrace', '-s', '-o', str(svg), '-t', '2', '-a', '1.0',
                    '-O', '0.2', '-u', '10', str(pbm)], check=True)
    text = svg.read_text(encoding='utf-8')
    ds = re.findall(r'<path d="([^"]+)"', text)
    m = re.search(r'<g transform="([^"]+)"', text)
    tr = f' transform="{m.group(1)}"' if m else ''
    return ''.join(f'<path d="{d}"{tr}/>' for d in ds)


def losslesscut_vector():
    """Official LosslessCut SVG with the same edits as extract_review_arts.py:
    drop the teal circle, extend the clapperboard shadow to the canvas edges and
    recolour it to translucent neutral grey."""
    s0 = LOSS_LESSCUT_SVG.read_text(encoding='iso-8859-1')
    s0 = re.sub(r'<circle[^>]*fill:#14B0BF[^>]*/>', '', s0)
    shadow_bleed = ('M512,220.81 L401.833,109.86 L96.691,163.666 l8.771,49.731 '
                    'l2.463,-0.435 l0.077,0.435 h-2.54 v168.397 c0,6.38 3.036,12.032 '
                    '7.67,15.77 c0.916,1.137 112.067,112.067 112.579,112.579 L512,522 Z')
    s0 = re.sub(r'(<path style="fill:#3387B5;" d=")[^"]+(")',
                lambda m: m.group(1) + shadow_bleed + m.group(2), s0, count=1, flags=re.S)
    return s0.replace('fill:#3387B5;', 'fill:#000000;fill-opacity:0.12')


def xmind_vector(src_png, w, h):
    """Rebuild the XMind ribbons as one gradient path plus soft vector shadows."""
    arr = np.asarray(Image.open(src_png).convert('RGBA'))
    mask = arr[..., 3] >= 254
    with tempfile.TemporaryDirectory() as td:
        path = potrace_mask(mask, td)
    grad_id = 'ribbonGrad'
    filt_id = 'ribbonShadow'
    stops = [(0.0, '#F68E44'), (0.35, '#F27737'), (0.70, '#E2562B'), (1.0, '#CB391C')]
    stop_xml = ''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in stops)
    defs = (
        f'<defs>'
        f'<linearGradient id="{grad_id}" gradientUnits="userSpaceOnUse" '
        f'x1="0" y1="101" x2="0" y2="412">{stop_xml}</linearGradient>'
        f'<filter id="{filt_id}" x="-40%" y="-40%" width="180%" height="180%" '
        f'color-interpolation-filters="sRGB">'
        f'<feGaussianBlur in="SourceAlpha" stdDeviation="6" result="b1"/>'
        f'<feOffset in="b1" dx="0" dy="10" result="o1"/>'
        f'<feFlood flood-color="#3E1600" flood-opacity="0.28" result="c1"/>'
        f'<feComposite in="c1" in2="o1" operator="in" result="s1"/>'
        f'<feGaussianBlur in="SourceAlpha" stdDeviation="11" result="b2"/>'
        f'<feOffset in="b2" dx="2" dy="7" result="o2"/>'
        f'<feFlood flood-color="#762300" flood-opacity="0.16" result="c2"/>'
        f'<feComposite in="c2" in2="o2" operator="in" result="s2"/>'
        f'<feGaussianBlur in="SourceAlpha" stdDeviation="3" result="b3"/>'
        f'<feOffset in="b3" dx="1" dy="2" result="o3"/>'
        f'<feFlood flood-color="#5A1800" flood-opacity="0.22" result="c3"/>'
        f'<feComposite in="c3" in2="o3" operator="in" result="s3"/>'
        f'<feMerge><feMergeNode in="s1"/><feMergeNode in="s2"/>'
        f'<feMergeNode in="s3"/><feMergeNode in="SourceGraphic"/></feMerge>'
        f'</filter></defs>'
    )
    body = (f'<g filter="url(#{filt_id})" fill="url(#{grad_id})">{path}</g>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}">{defs}{body}</svg>')


def special_vector(name, src_png, w, h):
    if name == 'no.mifi.losslesscut':
        return losslesscut_vector()
    if name == 'net.xmind.XMind':
        return xmind_vector(src_png, w, h)
    return None


def safe(name):
    return re.sub(r'[^A-Za-z0-9_-]', '_', name)


def main():
    VEC.mkdir(parents=True, exist_ok=True)
    sources = json.loads((WORK / 'sources.json').read_text())
    meta = json.loads((WORK / 'build_meta.json').read_text())
    names = sorted(meta)
    report = []
    for name in names:
        if name in ('deepseek-harness-desktop',):
            continue
        if source_materials.embeds_bitmap(name):
            # 原图是位图且未获重绘批准：由 build_theme.py 直接嵌入位图，
            # 这里不生成也不保留 vector_src（避免误用旧矢量稿）。
            out = VEC / f'{name}.svg'
            if out.exists():
                out.unlink()
            report.append((name, 'bitmap', source_materials.material_size_text(name)))
            continue
        src = sources.get(name, {}).get('src')
        text = None
        origin = ''
        hp = HAND / f'{name}.svg'
        if hp.exists():
            text = hp.read_text(encoding='utf-8')
            origin = 'handdrawn'
        else:
            try:
                text = explicit_source(name)
            except Exception as exc:
                report.append((name, 'ERROR', str(exc)))
                continue
            origin = 'explicit'
            if text is None and name not in TRACE:
                cands = [RAW / f'{name}.svg', VS / f'{name}.svg', local_source(name, src)]
                for p in cands:
                    if p and pathlib.Path(p).exists():
                        p = pathlib.Path(p)
                        if p.suffix == '.svgz':
                            import gzip
                            text = gzip.open(p, 'rt', encoding='utf-8').read()
                        else:
                            text = p.read_text(encoding='utf-8')
                        origin = str(p.relative_to(WORK)) if p.is_relative_to(WORK) else str(p)
                        break
        out = VEC / f'{name}.svg'
        clean_text = text is not None and '<image' not in text
        special = None
        if name in ('no.mifi.losslesscut', 'net.xmind.XMind') and not clean_text:
            art_path, (w, h) = art_canvas(name, meta.get(name, {}))
            special = special_vector(name, art_path, w, h)
        if special is not None:
            out.write_text(vector_svg.wrap_svg(special, w, h, f's-{safe(name)}-'), encoding='utf-8')
            report.append((name, 'special', name))
        elif clean_text:
            art_path, (w, h) = art_canvas(name, meta.get(name, {}))
            out.write_text(vector_svg.wrap_svg(text, w, h, f's-{safe(name)}-'), encoding='utf-8')
            report.append((name, 'vector', origin))
        elif out.exists():
            why = ('chosen svg contains raster payload' if text is not None
                   else 'no hand-drawn vector yet')
            report.append((name, 'PENDING', f'{why}; kept previous vector_src'))
        else:
            why = ('chosen svg contains raster payload' if text is not None
                   else 'no vector source')
            report.append((name, 'ERROR', f'{why}; no previous vector_src'))

    pending = [r for r in report if r[1] == 'PENDING']
    special = [r for r in report if r[1] == 'special']
    errors = [r for r in report if r[1] == 'ERROR']
    bitmaps = [r for r in report if r[1] == 'bitmap']
    for r in pending:
        print('PENDING', r[0])
    for r in special:
        print('SPECIAL', r[0])
    for r in errors:
        print('ERROR', r)
    for r in bitmaps:
        print('BITMAP', r[0], r[2])
    print(f'generated {len(report) - len(errors) - len(pending) - len(bitmaps)} vector sources '
          f'({len(report) - len(errors) - len(pending) - len(bitmaps) - len(special)} vector, '
          f'{len(special)} special, {len(pending)} pending), '
          f'{len(bitmaps)} bitmap embeds')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
