#!/usr/bin/env python3
"""Source-material classification for Bezeline icons (rule set 2026-12-31 v2).

User rule: classify each icon by its ORIGINAL artwork material
(sources.json → 原版来源, recorded in processing.csv).

* 原图是矢量              → pure-vector workflow (prepare_vector_sources.py)
* 原图是位图, 已获重绘批准 → hand-drawn / vector redraw (vector workflow)
* 原图是位图, 图案复杂     → embed the original bitmap in the container SVG
                            (3D shading, gradients, texture, illustration,
                            detailed wordmark/mascot, etc.)
* 原图是位图, 图案简单     → only when the whole artwork is straight lines and
  (全部由直线和均匀曲线构成)  uniform curves: ask the user before hand-redrawing;
                            MUST NOT be silently redrawn. Until the user
                            approves a redraw it is also embedded as a bitmap.
                            If the user declines the redraw (NO_REDRAW), the
                            bitmap is kept embedded permanently.

There is NO size threshold any more: a 1024 px bitmap whose pattern is simple
is still a redraw-approval candidate, and a 256 px complex bitmap is embedded.

`processing.csv` records 素材类型 (矢量/位图), 原图尺寸 and 图案复杂度 from
this module.
"""
from __future__ import annotations

import os
import pathlib

REPO = pathlib.Path(__file__).resolve().parent.parent
WORK = pathlib.Path(os.environ.get('BEZELINE_WORK', REPO.parent / 'Bezeline-work'))

# 原图（原版来源素材）位图 → 原始尺寸。矢量原图的图标不在此表。
RASTER_ORIGIN: dict[str, tuple[int, int]] = {
    # 未获重绘批准的位图原图（复杂度见 COMPLEX_BITMAP）
    'animeko': (256, 256),
    'bilibili': (256, 256),
    'com.ovital.map': (256, 256),
    'com.qq.QQ': (256, 256),
    'dbeaver': (256, 256),
    'io.github.troyeguo.koodo-reader': (256, 256),
    'kelivo': (256, 256),
    'net.davidotek.pupgui2': (256, 256),
    'org.fedoraproject.MediaWriter': (256, 256),
    'org.gnome.Boxes': (256, 256),
    'org.gnome.gthumb': (256, 256),
    'quark-drive-lite-tauri': (256, 256),
    'rime-desktop': (256, 256),
    'todesk': (256, 256),
    'firefox': (256, 256),
    'org.onlyoffice.desktopeditors': (256, 256),
    'slack': (400, 400),
    # 其余位图原图（部分已获重绘批准，仍走矢量）
    'net.xmind.XMind': (512, 512),
    'nutstore': (512, 512),
    'timeshift': (512, 512),
    'venera-next': (512, 512),
    'waydroid': (512, 512),
    'BakaXL': (256, 256),
    'SPlayer-Next': (512, 512),
    'com.github.marktext.marktext': (512, 512),
    'com.obsproject.Studio': (256, 256),
    'com.tencent.WeChat': (256, 256),
    'linglong-store': (256, 256),
    'motrix': (256, 256),
    'org.audacityteam.Audacity': (512, 512),
    'rustdesk': (256, 256),
    'wps-office2023-etmain': (256, 256),
    'wps-office2023-pdfmain': (256, 256),
    'wps-office2023-wppmain': (256, 256),
    'wps-office2023-wpsmain': (256, 256),
    'clash-verge': (512, 512),
    'telegramdesktop': (1024, 1024),
    # 官方 SVG 内嵌位图（原图实质为位图 493×512，已获准扁平矢量重绘）
    'handbrake': (493, 512),
}

# 用户已明确批准做矢量重绘的图标（2026-12-30/31 两轮）。
APPROVED_REDRAW: set[str] = {
    'anki', 'com.tencent.wemeet', 'com.baidu.NetDisk',
    'rustdesk', 'org.audacityteam.Audacity',
    'wps-office2023-etmain', 'wps-office2023-pdfmain',
    'wps-office2023-wppmain', 'wps-office2023-wpsmain',
    'com.github.marktext.marktext', 'SPlayer-Next',
    'com.tencent.WeChat', 'linglong-store',
    'com.obsproject.Studio', 'motrix', 'BakaXL', 'handbrake',
    # 2026-12-31 第二轮批准：四个“简单”位图（奥维地图/Clash Verge/gThumb/
    # OnlyOffice）+ 指定用既有人工设计的 Rime（草书“裘”）与 Bilibili（白色版）。
    'com.ovital.map', 'clash-verge', 'org.gnome.gthumb',
    'org.onlyoffice.desktopeditors', 'rime-desktop', 'bilibili',
}

# 未获重绘批准、按 2026-12-31 v2 规则判定为“复杂”的位图原图：直接把位图
# 放进容器，不请示重绘。判据是图案含 3D 明暗/渐变、纹理、插画、细节字标或
# 吉祥物等，不属于“全部由直线和均匀曲线构成”的简单几何。
COMPLEX_BITMAP: set[str] = {
    'dbeaver',
    'firefox',
    'io.github.troyeguo.koodo-reader',
    'kelivo',
    'net.xmind.XMind',
    'nutstore',
    'org.fedoraproject.MediaWriter',
    'org.gnome.Boxes',
}

# 2026-12-31 16:24 用户明确不再重绘的简单位图：保持原始位图嵌入，不请示、
# 不静默重绘。
NO_REDRAW: set[str] = {
    'animeko',
    'com.qq.QQ',
    'net.davidotek.pupgui2',
    'quark-drive-lite-tauri',
    'slack',
    'telegramdesktop',
    'timeshift',
    'todesk',
    'venera-next',
    'waydroid',
}

# 嵌入位图时使用的文件（相对 Bezeline-work）；未列出的用 art_png/<name>.png，
# 再不行用 source_png/<name>.png。
BITMAP_SOURCE: dict[str, str] = {
    'timeshift': 'raw_inputs/timeshift-brand.png',
    'telegramdesktop': 'raw_inputs/telegramdesktop-brand.png',
    'dbeaver': 'raw_inputs/dbeaver.png',
    'slack': 'raw_inputs/slack.png',
}


def raster_size(name: str) -> tuple[int, int] | None:
    return RASTER_ORIGIN.get(name)


def material_type(name: str) -> str:
    return '位图' if name in RASTER_ORIGIN else '矢量'


def material_size_text(name: str) -> str:
    size = RASTER_ORIGIN.get(name)
    return f'{size[0]}×{size[1]}' if size else '—'


def approved_redraw(name: str) -> bool:
    return name in APPROVED_REDRAW


def embeds_bitmap(name: str) -> bool:
    """原图是位图且未获重绘批准 → 容器里嵌入位图（复杂图案直接嵌入，
    简单图案在用户批准重绘前也先嵌入）。"""
    return name in RASTER_ORIGIN and name not in APPROVED_REDRAW


def embed_bitmap_names() -> list[str]:
    return sorted(n for n in RASTER_ORIGIN if embeds_bitmap(n))


def pending_redraw_names() -> list[str]:
    """未获批准、图案简单（直线+均匀曲线）的候选重绘名单：交用户逐个决定，
    用户同意前仍嵌入位图。"""
    return sorted(n for n in RASTER_ORIGIN
                  if embeds_bitmap(n) and n not in COMPLEX_BITMAP
                  and n not in NO_REDRAW)


def declined_redraw_names() -> list[str]:
    """图案简单但用户明确不重绘、永久嵌入位图的名单。"""
    return sorted(n for n in RASTER_ORIGIN
                  if embeds_bitmap(n) and n not in COMPLEX_BITMAP
                  and n in NO_REDRAW)


def complex_bitmap_names() -> list[str]:
    """未获批准、图案复杂、直接嵌入位图的名单。"""
    return sorted(n for n in RASTER_ORIGIN
                  if embeds_bitmap(n) and n in COMPLEX_BITMAP)


def complexity_text(name: str) -> str:
    """processing.csv 的「图案复杂度」列。"""
    if name not in RASTER_ORIGIN:
        return '—'
    if name in APPROVED_REDRAW:
        return '—（已批准重绘）'
    if name in COMPLEX_BITMAP:
        return '复杂'
    if name in NO_REDRAW:
        return '简单（不重绘）'
    return '简单（待请示重绘）'


def bitmap_source(name: str) -> pathlib.Path:
    rel = BITMAP_SOURCE.get(name)
    if rel:
        p = WORK / rel
    elif (WORK / 'art_png' / f'{name}.png').is_file():
        p = WORK / 'art_png' / f'{name}.png'
    else:
        p = WORK / 'source_png' / f'{name}.png'
    if not p.is_file():
        raise SystemExit(f'bitmap source for {name} not found: {p}')
    return p
