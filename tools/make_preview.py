#!/usr/bin/env python3
"""Generate Bezeline preview images from the built theme.

Outputs (Bezeline-icon-theme/preview/):
  all-icons.png   — every icon in the current theme
  hero.png        — matching showcase banner
  icon-sizes.png  — legibility at 128..16 px
  geometry.png    — container and safe-area diagram
  sizing.png      — examples of optical-keyline, centroid blend and legacy rules
  backgrounds.png — whole-image background exceptions
"""
import os
import pathlib
import subprocess

from PIL import Image, ImageDraw, ImageFont

import vector_svg

TOOLS = pathlib.Path(__file__).resolve().parent
REPO = TOOLS.parent
ROOT = pathlib.Path(os.environ.get('BEZELINE_WORK', REPO.parent / 'Bezeline-work'))
SVG = ROOT / 'theme' / 'apps' / 'scalable'
OUT = REPO / 'preview'
OUT.mkdir(exist_ok=True)
TMP = pathlib.Path('/tmp/Bezeline_prev')
TMP.mkdir(exist_ok=True)
RENDER = TOOLS / 'render_svg.py'
RENDER_PY = vector_svg.render_python()
FONT_PATH = '/usr/share/fonts/google-noto-sans-cjk-vf-fonts/NotoSansCJK-VF.ttc'
FONT_CJK = '/usr/share/fonts/google-noto-sans-cjk-vf-fonts/NotoSansCJK-VF.ttc'


def font(size, index=2):
    return ImageFont.truetype(FONT_PATH, size, index=index)


def render(name, size):
    out = TMP / f'{name}_{size}.png'
    src = SVG / f'{name}.svg'
    subprocess.run([RENDER_PY, str(RENDER), str(src), str(out), str(size)], check=True)
    return Image.open(out).convert('RGBA')


def icon_bg(size, color=(145, 164, 181)):
    return Image.new('RGBA', (size, size), color + (255,))


def rounded_card(draw, box, radius, fill=(255, 255, 255), outline=(226, 231, 238)):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=1)


def gradient_bg(w, h, top=(247, 249, 251), bottom=(231, 236, 243)):
    im = Image.new('RGB', (w, h), top)
    d = ImageDraw.Draw(im)
    for y in range(h):
        t = y / max(1, h - 1)
        col = tuple(int(top[i] * (1 - t) + bottom[i] * t) for i in range(3))
        d.line([(0, y), (w, y)], fill=col)
    return im


def make_all_icons():
    names = sorted(p.stem for p in SVG.glob('*.svg'))
    cols = 8
    cellw, cellh, icon = 170, 188, 128
    pad = (cellw - icon) // 2
    rows = (len(names) + cols - 1) // cols
    im = Image.new('RGB', (cols * cellw, rows * cellh + 20), '#22303a')
    d = ImageDraw.Draw(im)
    f = font(11)
    for i, n in enumerate(names):
        r, c = divmod(i, cols)
        x, y = c * cellw, r * cellh + 10
        ic = render(n, icon)
        bg = icon_bg(icon)
        bg.alpha_composite(ic)
        im.paste(bg.convert('RGB'), (x + pad, y))
        label = n if len(n) <= 24 else n[:23] + '…'
        d.text((x + 4, y + icon + 6), label, font=f, fill='#e8eef6')
    im.save(OUT / 'all-icons.png')
    # keep the old work-tree overview in sync for convenience
    try:
        im.save(ROOT / 'preview_all.png')
    except OSError:
        pass
    return im.size


def make_hero():
    names = ['firefox', 'deepseek-harness', 'com.obsproject.Studio', 'gimp',
             'krita', 'steam', 'org.gnome.Nautilus', 'org.gnome.Software',
             'org.gnome.Settings', 'clash-verge', 'com.qq.QQ', 'com.tencent.WeChat',
             'com.baidu.NetDisk', 'motrix', 'BakaXL', 'wps-office2023-kprometheus']
    W, H = 1600, 560
    im = gradient_bg(W, H)
    d = ImageDraw.Draw(im)
    d.text((W // 2, 28), 'Bezeline', font=font(46), fill=(35, 46, 57), anchor='ma')
    d.text((W // 2, 88), 'a shared Dux squircle for GNOME application icons', font=font(19), fill=(79, 92, 107), anchor='ma')
    cell, icon = 190, 150
    x0 = (W - 8 * cell) // 2
    for i, n in enumerate(names):
        r, c = divmod(i, 8)
        x = x0 + c * cell + (cell - icon) // 2
        y = 140 + r * 195
        ic = render(n, icon)
        im.paste(ic, (x, y), ic)
    im.save(OUT / 'hero.png')
    return im.size


def make_sizes():
    names = ['deepseek-harness', 'firefox', 'gimp',
             'com.baidu.NetDisk', 'motrix', 'org.gnome.Nautilus']
    sizes = [128, 96, 64, 48, 32, 24, 16]
    W, H = 1680, 580
    im = Image.new('RGB', (W, H), '#F4F6F9')
    d = ImageDraw.Draw(im)
    cw, ch = 540, 260
    for i, n in enumerate(names):
        r, c = divmod(i, 3)
        cx, cy = 18 + c * (cw + 12), 18 + r * (ch + 14)
        rounded_card(d, (cx, cy, cx + cw, cy + ch), 18)
        d.text((cx + 18, cy + 14), n, font=font(17), fill=(35, 46, 57))
        total = sum(sizes) + 14 * (len(sizes) - 1)
        x = cx + (cw - total) // 2
        center_y = cy + 145
        for s in sizes:
            ic = render(n, s)
            im.paste(ic, (x, center_y - s // 2), ic)
            d.text((x + s // 2, cy + ch - 28), str(s), font=font(12), fill=(113, 125, 138), anchor='ma')
            x += s + 14
    im.save(OUT / 'icon-sizes.png')
    return im.size


def make_geometry():
    im = Image.new('RGB', (1180, 860), '#F4F6F9')
    d = ImageDraw.Draw(im)
    # render the container template at 4x
    tpl = TMP / 'container.png'
    subprocess.run([RENDER_PY, str(RENDER), str(TOOLS / 'container.svg'), str(tpl), '768'], check=True)
    cont = Image.open(tpl).convert('RGBA')
    ox, oy = 40, 60
    im.paste(cont, (ox, oy), cont)
    # canvas bounds
    d.rectangle([ox, oy, ox + 768, oy + 768], outline=(190, 199, 210), width=2)
    d.text((ox + 4, oy - 32), '192 × 192 canvas', font=font(20), fill=(56, 68, 82))
    # safe area 33..159 at 4x
    sx0, sy0 = ox + 33 * 4, oy + 33 * 4
    sx1, sy1 = ox + 159 * 4, oy + 159 * 4
    def dashed(x0, y0, x1, y1, col, dash=14, gap=8, width=3):
        for (ax, ay, bx, by) in [(x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)]:
            dx, dy = bx - ax, by - ay
            length = max(abs(dx), abs(dy))
            if length == 0:
                continue
            ux, uy = dx / length, dy / length
            pos = 0
            while pos < length:
                end = min(pos + dash, length)
                d.line([(ax + ux * pos, ay + uy * pos), (ax + ux * end, ay + uy * end)], fill=col, width=width)
                pos += dash + gap
    dashed(sx0, sy0, sx1, sy1, (222, 76, 76))
    d.text((sx0 + 4, sy0 - 26), 'safe area 126 × 126  (33 … 159)', font=font(17), fill=(196, 50, 50))
    # centre dashed cross
    cx, cy = ox + 96 * 4, oy + 96 * 4
    d.line([(cx - 28, cy), (cx + 28, cy)], fill=(25, 118, 210), width=3)
    d.line([(cx, cy - 28), (cx, cy + 28)], fill=(25, 118, 210), width=3)
    d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], outline=(25, 118, 210), width=3)
    d.text((cx + 34, cy - 16), '(96, 96)', font=font(17), fill=(25, 118, 210))
    # text column
    x = 860
    d.text((x, 80), 'Container geometry', font=font(28), fill=(35, 46, 57))
    lines = [
        'Canvas              192 × 192',
        'Dux squircle        168.006 wide',
        'Default surface     #F6F6F3',
        'Safe area           126 × 126',
        'Safe bounds         33 … 159',
        'Centre              (96, 96)',
        '',
        'Layer order',
        '1  shadow, blur 6, dy 2, 10% black',
        '2  base surface + vertical gradient',
        '3  optional background layer',
        '4  artwork, clipped by squircle',
        '5  bezel, 2 px stroke, blurred',
    ]
    y = 140
    for i, line in enumerate(lines):
        fnt = font(19)
        d.text((x, y), line, font=fnt, fill=(48, 61, 76) if i < 8 else (90, 102, 116))
        y += 34 if i < 7 else 31
    d.text((ox + 4, oy + 768 + 10), 'Dux squircle container · reusable template: tools/container.svg', font=font(16), fill=(90, 102, 116))
    im.save(OUT / 'geometry.png')
    return im.size


def trace_path(icon_id):
    link = REPO / 'scalable' / 'apps' / f'{icon_id}.svg'
    try:
        target = link.resolve(strict=True)
    except FileNotFoundError:
        target = None
    if target is not None:
        return REPO / 'processing' / 'traces' / f'{target.stem}.png'
    return REPO / 'processing' / 'traces' / f'{icon_id}.png'


def make_sizing():
    picks = [
        ('firefox', 'optical keyline circle (120 px)'),
        ('deepseek-harness', 'keyline square + 0.5 centroid blend'),
        ('gimp', 'keyline square (bbox 256×232)'),
        ('bilibili', 'keyline square; white TV outside bbox'),
        ('steam', 'legacy exception: circle + rod'),
        ('com.baidu.NetDisk', 'legacy exception: cloud MEC + bar'),
    ]
    W, H = 1200, 900
    im = Image.new('RGB', (W, H), '#F4F6F9')
    d = ImageDraw.Draw(im)
    cw, ch, img = 388, 430, 340
    for i, (name, label) in enumerate(picks):
        r, c = divmod(i, 3)
        x, y = 12 + c * (cw + 2), 12 + r * (ch + 6)
        rounded_card(d, (x, y, x + cw, y + ch), 16)
        tr = Image.open(trace_path(name)).convert('RGB')
        tr = tr.crop((0, 0, 768, 768)).resize((img, img), Image.LANCZOS)
        im.paste(tr, (x + (cw - img) // 2, y + 16))
        d.text((x + 16, y + 374), name, font=font(15), fill=(35, 46, 57))
        d.text((x + 16, y + 398), label, font=font(14), fill=(94, 106, 120))
    im.save(OUT / 'sizing.png')
    return im.size


def make_backgrounds():
    picks = [
        ('motrix', 'squircle sleeve + border texture'),
        ('io.github.jingyu520626.HustNetworkAuth', 'blue plate + edge-hugging white wave'),
        ('BakaXL', 'redrawn three-blue background'),
        ('io.github.troyeguo.koodo-reader', 'redrawn dark gradient'),
        ('wps-office2023-etmain', 'WPS: matched plate fills clip seam'),
        ('wps-office2023-wpsmain', 'WPS: matched plate fills clip seam'),
    ]
    W, H = 1140, 780
    im = Image.new('RGB', (W, H), '#F4F6F9')
    d = ImageDraw.Draw(im)
    cw, ch = 360, 360
    for i, (name, label) in enumerate(picks):
        r, c = divmod(i, 3)
        x, y = 18 + c * (cw + 12), 18 + r * (ch + 12)
        rounded_card(d, (x, y, x + cw, y + ch), 18)
        ic = render(name, 260)
        im.paste(ic, (x + (cw - 260) // 2, y + 24), ic)
        d.text((x + 14, y + 300), label[:43], font=font(14), fill=(50, 63, 78))
        d.text((x + 14, y + 324), name[:43], font=font(12), fill=(110, 122, 135))
    im.save(OUT / 'backgrounds.png')
    return im.size


def main():
    print('all-icons', make_all_icons())
    print('hero', make_hero())
    print('icon-sizes', make_sizes())
    print('geometry', make_geometry())
    print('sizing', make_sizing())
    print('backgrounds', make_backgrounds())


if __name__ == '__main__':
    main()
