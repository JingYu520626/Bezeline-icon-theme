#!/usr/bin/env python3
"""Generate Bezeline icon maintenance CSV + trace images.

Run with the workspace scientific venv:
    ~/.local/share/phd-venv/bin/python generate_maintenance.py

Outputs:
    Bezeline-icon-theme/processing/processing.csv
    Bezeline-icon-theme/processing/traces/<source-stem>.png

The trace images are rendered from the currently built SVG, then annotated with:
  * red rectangle = rectangle / bbox approximation
  * blue circle = minimum enclosing circle (MEC) approximation
  * purple outline = trapezoid approximation (none currently)
  * magenta crosshair = alpha-weighted centroid (overrides shape rule)
  * green crosshair = visual-centre anchor (if any)
  * dashed grey rectangle = TILE / unclassifiable whole-icon-in-container (redraw needed)
"""
import os
import base64
import csv
import io
import json
import math
import pathlib
import random
import re
import subprocess
import sys
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from bezeline_geometry import KEYLINE_EXCEPTIONS
import source_materials

REPO = pathlib.Path(__file__).resolve().parent.parent
ROOT = pathlib.Path(os.environ.get('BEZELINE_WORK', REPO.parent / 'Bezeline-work'))
OUT = REPO / 'processing'
TRACE = OUT / 'traces'
TRACE.mkdir(parents=True, exist_ok=True)
META = json.loads((ROOT / 'build_meta.json').read_text())

CANVAS = 192.0
RENDER = 768  # 4x canvas
SCALE_PX = RENDER / CANVAS
FOOTER_H = 260
FONT_PATH = '/usr/share/fonts/google-noto-sans-cjk-vf-fonts/NotoSansCJK-VF.ttc'

# --- keep in sync with build_theme.py ---
CENTROID_CENTER = {'com.mattjakeman.ExtensionManager', 'com.github.marktext.marktext', 'deepseek-harness'}
VISUAL_CENTER = {}
SAFE_FIT = set()
SAFE = 126.0
SAFE_OVERRIDE = {
    'application-x-executable': 168.0,
    'bilibili': 132.0,
    'com.github.marktext.marktext': 114.0,
    'SPlayer-Next': 120.0,
    'steam': 126.0,
    'io.github.koimsurai.Arke': 120.0,
    'org.gnome.Logs': 120.0,
    'org.gnome.tweaks': 114.0,
    'org.gnome.TextEditor': 120.0,
    'waydroid': 120.0,
    'motrix': 104.0,
}

# --- maintenance shape decisions (2026-12-27 initial pass) ---
# One of the user's approximation families: 正圆 / 矩形 / 梯形.
SHAPES = {
    'application-x-executable': '矩形',
    'SPlayer-Next': '正圆',
    'animeko': '矩形',
    'bilibili': '矩形',
    'clash-verge': '矩形',
    'co.hyprlab.Hylki': '矩形',
    'com.obsproject.Studio': '正圆',
    'com.ovital.map': '正圆',
    'com.qq.QQ': '矩形',
    'com.tencent.WeChat': '矩形',
    'com.tencent.wemeet': '矩形',
    'com.baidu.NetDisk': '正圆',
    'com.usebottles.bottles': '矩形',
    'deepseek-harness': '正圆',
    'firefox': '正圆',
    'kelivo': '正圆',
    'libreoffice-writer': '矩形',
    'quark-drive-lite-tauri': '矩形',
    'rustdesk': '正圆',
    'todesk': '正圆',
    'waydroid': '正圆',
    'org.gnome.Calendar': '矩形',
    'org.gnome.Characters': '矩形',
    'org.gnome.Contacts': '矩形',
    'org.gnome.Nautilus': '矩形',
    'org.gnome.SimpleScan': '矩形',
    'org.gnome.font-viewer': '矩形',
    'org.gnome.tweaks': '矩形',
    'gimp': '梯形',
    'io.github.celluloid_player.Celluloid': '矩形',
    'io.github.koimsurai.Arke': '矩形',
    'io.github.kolunmi.Bazaar': '矩形',
    'it.mijorus.gearlever': '矩形',
    'krita': '正圆',
    'linglong-store': '矩形',
    'lutris_ubisoft-connect': '正圆',
    'mpv': '正圆',
    'net.davidotek.pupgui2': '正圆',
    'net.lutris.Lutris': '正圆',
    'net.xmind.XMind': '矩形',
    'no.mifi.losslesscut': '矩形',
    'noctalia': '正圆',
    'org.aegisub.Aegisub': '矩形',
    'org.audacityteam.Audacity': '矩形',
    'org.fedoraproject.MediaWriter': '矩形',
    'org.freedesktop.MalcontentControl': '正圆',
    'org.gnome.Boxes': '矩形',
    'org.gnome.Calculator': '矩形',
    'org.gnome.Connections': '矩形',
    'org.gnome.Decibels': '矩形',
    'org.gnome.DiskUtility': '矩形',
    'org.gnome.Extensions': '矩形',
    'org.gnome.Logs': '矩形',
    'org.gnome.Loupe': '矩形',
    'org.gnome.Maps': '矩形',
    'org.gnome.Papers': '矩形',
    'org.gnome.Ptyxis': '矩形',
    'org.gnome.Settings': '正圆',
    'org.gnome.Showtime': '矩形',
    'org.gnome.Snapshot': '正圆',
    'org.gnome.Software': '矩形',
    'org.gnome.SystemMonitor': '矩形',
    'org.gnome.TextEditor': '矩形',
    'org.gnome.Tour': '矩形',
    'org.gnome.Weather': '矩形',
    'org.gnome.Yelp': '矩形',
    'org.gnome.baobab': '矩形',
    'org.gnome.clocks': '正圆',
    'org.onlyoffice.desktopeditors': '矩形',
    'org.ppsspp.PPSSPP': '正圆',
    'rime-desktop': '矩形',
    'steam': '正圆',
    'wps-office2023-kprometheus': '矩形',
    'motrix': '矩形',
}

# Manually known main-shape approximations (art px)
MANUAL_CIRCLES = {
    # Krita: main circle, brush excluded; circle bbox from BBOX_OVERRIDE (56,56,456,456)
    'krita': (256.0, 256.0, 200.0, '主圆（人工定，画笔不参与）'),
    # SPlayer-Next: main circle, notes excluded; circle bbox (16,33,239,256)
    'SPlayer-Next': (127.5, 144.5, 111.5, '主圆（人工定，右上音符不参与）'),
    # Steam: main shape = two circles + diagonal rod (left rod excluded), MEC
    'steam': (534.0, 527.5, 392.9926844102826, '最小外接圆 MEC（主形两圆+斜连杆，排除左杆）'),
    # 2026-12-27 用户点名改用 MEC 的图标（圆 bbox 已写入 build_theme.py）
    'com.ovital.map': (127.7255, 129.4145, 113.6515, '外接圆 MEC（主轮廓，排除右上角小点/尖角）'),
    'firefox': (127.61, 129.58, 111.71, '外接圆 MEC（贴下方完整圆弧，排除狐狸尾/顶部火焰）'),
    'kelivo': (128.969, 128.792, 79.552, '核心环形 MEC（去白色圆角 tile）'),
    'net.davidotek.pupgui2': (127.5, 127.5, 82.623, '核心图案 MEC（去白色圆形底）'),
    'net.lutris.Lutris': (127.57, 127.16, 123.2, '外接圆 MEC（排除右上突出头部）'),
    'rustdesk': (127.5, 127.5, 104.53, '核心环形 MEC（去白色圆角 tile）'),
    'todesk': (135.381, 110.092, 105.422, '核心叠方 MEC（去白色圆角 tile）'),
    'waydroid': (255.51, 276.76, 235.23, '原版图标外接圆 MEC（排除顶部两根天线）'),
    'com.obsproject.Studio': (128.0, 128.0, 104.0, '圆形主轮廓 MEC（去掉自带白环与阴影）'),
    'com.baidu.NetDisk': (451.5, 481.4080717488789, 387.95007933519554, '中央云朵核心 MEC（底条不参与近似）'),
}
CIRCLE_IMPLEMENTED = {
    'krita', 'SPlayer-Next', 'steam',
    'com.ovital.map', 'firefox', 'kelivo', 'net.davidotek.pupgui2',
    'net.lutris.Lutris', 'rustdesk',
    'todesk', 'waydroid', 'com.obsproject.Studio', 'com.baidu.NetDisk',
}

# 梯形近似参数：x_left, y_left_top, y_left_bottom, x_right, y_right_top, y_right_bottom（art px）
TRAPEZOIDS = {
    'gimp': (0.0, 65.0, 200.0, 256.0, 8.0, 240.0),
}

# 2026-12-27 第三批：整图入容器已批准（需专门背景适配）与搁置
APPROVED_BBOX = {
    'animeko',
    'clash-verge',
    'com.tencent.WeChat',
    'it.mijorus.gearlever',
    'net.xmind.XMind',
    'org.aegisub.Aegisub',
    'org.audacityteam.Audacity',
    'org.gnome.Decibels',
    'org.gnome.Extensions',
    'org.gnome.Papers',
    'org.gnome.Showtime',
    'org.gnome.Tour',
    'org.gnome.Weather',
    'org.gnome.Yelp',
    'org.gnome.baobab',
    'org.onlyoffice.desktopeditors',
}

TILE_APPROVED = {
    'io.github.jingyu520626.HustNetworkAuth',
    'BakaXL',
    'io.github.troyeguo.koodo-reader',
    'wps-office2023-etmain', 'wps-office2023-pdfmain',
    'wps-office2023-wppmain', 'wps-office2023-wpsmain',
    'org.gnome.gthumb',
    'io.github.flattool.Warehouse',
    'kook-linux',
    'plasma-systemmonitor',
}
SHELVED = set()

PROTRUSION = {
    'application-x-executable': '有：两只完整齿轮整体放大贴边，均越出容器边界并被 squircle 裁切（左上实心深蓝齿轮与右下空心齿轮各露约一半）',
    'krita': '有：右下画笔（不参与正圆近似；完整保留，不裁切）',
    'SPlayer-Next': '有：右上音符（不参与正圆近似；完整保留，不裁切）',
    'steam': '有：左侧斜连杆（不参与正圆近似；沿两直边延至容器左边框并被容器裁切）',
    'io.github.koimsurai.Arke': '有：右上翅膀（不参与 keyline 定尺；右缘按文件夹 x=225，完整保留不裁切）',
    'com.baidu.NetDisk': '无（云朵为完整外接圆主形；底条不计入近似，见贴边部件）',
    'bilibili': '有：白色小电视轮廓（不参与矩形近似；仅用粉色字样定尺，小电视完整保留不裁切）',
    'com.ovital.map': '有：右上角小圆点/尖角（不参与正圆近似；保留，可越出安全区）',
    'firefox': '有：顶部狐狸尾/火焰（不参与正圆近似；可越出安全区，不裁切）',
    'net.lutris.Lutris': '有：右上突出头部（不参与正圆近似；完整保留，不裁切）',
    'waydroid': '有：顶部两根天线（不参与正圆近似；可越出安全区，不裁切）',
    'org.gnome.Logs': '有：左侧放大镜柄（不参与矩形近似；完整保留，不裁切）',
    'org.gnome.TextEditor': '有：右侧铅笔尾部/笔帽（不参与矩形近似；完整保留，不裁切）',
}
EDGE_HUG = {
    'application-x-executable': '有：左上实心深蓝齿轮与右下空心齿轮（两齿轮均贴容器边缘，由容器裁切）',
    'com.baidu.NetDisk': '有：底部红蓝条（贴容器底边；不参与云朵近似/质心；与核心同比例缩放，原相对间距保留）',
    'steam': '有：左侧斜连杆（贴容器左边框；不参与主形外接圆）',
    'io.github.jingyu520626.HustNetworkAuth': '有：底部白色波纹（贴容器底边；不参与近似/质心）',
}

SPECIAL_NOTE = {
    'application-x-executable': '满幅贴边：512 手绘画布映射容器方形（s=168/512），两齿轮各露约一半，由 squircle 裁切；无 keyline 定尺',
    'com.github.marktext.marktext': '质心定尺（覆盖近似形状）；SAFE_OVERRIDE=114',
    'com.mattjakeman.ExtensionManager': '质心定尺（覆盖近似形状）；SAFE=126',
    'bilibili': 'SAFE_OVERRIDE=132',
    'SPlayer-Next': 'SAFE_OVERRIDE=120；主圆定尺，忽略右上音符',
    'steam': 'SAFE_OVERRIDE=126；MEC 定尺，忽略左杆；左杆延至容器左边框',
    'no.mifi.losslesscut': 'BBOX 已排除右下阴影；阴影沿原 45° 射线向右下扩展至画布边缘（右上角不铺阴影），由容器 squircle 裁切',
    'org.gnome.Ptyxis': 'BBOX=(0,0,512,512)，整画布构图保留左下 >_',
    'clash-verge': 'BBOX_OVERRIDE=(232,240,792,784)；当前仍按 bbox 中心定尺',
    'krita': 'BBOX_OVERRIDE=(56,56,456,456)；主圆定尺，忽略画笔',
    'animeko': 'BBOX_OVERRIDE=(45,45,211,211)',
    'bilibili': 'BBOX_OVERRIDE=(0,210,853,590)（仅粉色字样）；SAFE_OVERRIDE=132',
    'com.ovital.map': 'BBOX_OVERRIDE=(14.074,15.763,241.377,243.066)（外接圆框）',
    'com.qq.QQ': 'BBOX_OVERRIDE=(54,41,201,216)（企鹅 bbox）；去白色圆角 tile',
    'io.github.koimsurai.Arke': 'BBOX_OVERRIDE=(23,40,225,214)（当前矢量渲染的文件夹机身；忽略右上翅膀）',
    'firefox': 'BBOX_OVERRIDE=(15.9,17.87,239.32,241.29)（外接圆，排除狐狸尾）',
    'kelivo': 'BBOX_OVERRIDE=(49.417,49.240,208.521,208.344)（MEC 框）',
    'net.davidotek.pupgui2': 'BBOX_OVERRIDE=(44.877,44.877,210.123,210.123)（MEC 框）；去白色圆底',
    'net.lutris.Lutris': 'BBOX_OVERRIDE=(4.37,3.96,250.77,250.36)（MEC 框，排除头部）',
    'quark-drive-lite-tauri': 'BBOX_OVERRIDE=(41.070,57.999,213.788,230.718)（MEC 框）',
    'rustdesk': 'BBOX_OVERRIDE=(22.970,22.970,232.030,232.030)（MEC 框）',
    'todesk': 'BBOX_OVERRIDE=(29.959,4.670,240.803,215.514)（MEC 框）',
    'waydroid': 'BBOX_OVERRIDE=(20.28,41.54,490.73,511.99)（原版 512 art，MEC 框，排除天线）',
    'gimp': 'BBOX_OVERRIDE=(0,8,256,240)（梯形 bbox 256×232）；SAFE=126；s=126/256',
    'com.obsproject.Studio': 'BBOX_OVERRIDE=(24,24,232,232)（圆 MEC）；去掉自带白环与阴影',
    'org.gnome.Logs': 'BBOX_OVERRIDE=(24,16,232,232)（排除左侧放大镜柄）；SAFE_OVERRIDE=120',
    'org.gnome.TextEditor': 'BBOX_OVERRIDE=(40,15,216,240)（排除右侧笔尾/笔帽）；SAFE_OVERRIDE=120',
    'org.gnome.tweaks': 'BBOX_OVERRIDE=(136,96,376,384)（仅两开关；去原底座）；SAFE_OVERRIDE=114',
    'waydroid': 'BBOX_OVERRIDE=(20.28,41.54,490.73,511.99)（原版 512 art，MEC 框，排除天线）；SAFE_OVERRIDE=120',
    'io.github.jingyu520626.HustNetworkAuth': 'BBOX_OVERRIDE=(16,16,496,496)；整图入容器已批准；蓝底板 #1E4DB5 + 渐变；底部白波纹贴底边',
    'BakaXL': 'BBOX_OVERRIDE=(13,13,243,243)；背景铺满方形重绘为三蓝渐变；9 原位置不变',
    'io.github.troyeguo.koodo-reader': 'BBOX_OVERRIDE=(13,13,243,243)；背景铺满方形重绘为深灰渐变；原布局不变',
    'wps-office2023-etmain': '整图入容器已批准；底板主色 #069E61（top_grad=0）填缝',
    'wps-office2023-pdfmain': '整图入容器已批准；底板主色 #EB2F3B（top_grad=0）填缝',
    'wps-office2023-wppmain': '整图入容器已批准；底板主色 #F5670F（top_grad=0）填缝',
    'wps-office2023-wpsmain': '整图入容器已批准；底板主色 #1D70F5（top_grad=0）填缝',
    'quark-drive-lite-tauri': '用户 m01789 指定矩形定尺（默认 bbox）；不再按圆',
    'deepseek-harness': '质心定尺=alpha 加权质心 (126.9843,129.6305)@256；覆盖近似形状；bbox=(52,74,213,193)',
    'motrix': '核心白色驱动器矩形定尺 SAFE=104；外圈紫色按 squircle 重绘（scale 0.921875，白色窄边约6.56px）；保留原版边框交界纹理（外缘浅紫带 + 内侧深紫嵌线 scale 0.8672）与核心投影；原图核心/紫色比例不变',
    'com.baidu.NetDisk': 'BBOX_OVERRIDE=(63.549921,93.457992,839.450079,869.358151)（云朵 MEC，r=387.95@891）；CANVAS_OFFSET=(0,+10.0155) 让底条贴容器底边；原图整体等比，未改图案',
    'org.gnome.gthumb': 'BBOX_OVERRIDE=(16,16,240,240)；整图入容器，原圆角方形外框按 squircle 重绘为均匀 #5E6AFE 底板',
    'io.github.flattool.Warehouse': 'BBOX_OVERRIDE=(0,0,512,512)；整图入容器，图案按 Dux squircle 同心重绘，浅蓝 8 字框（外框+中横条）等宽 14px 画布，由 #62A0EA 底板透出',
    'kook-linux': 'BBOX_OVERRIDE=(0,0,512,512)；整图入容器，原绿色圆角方形背景按 Dux squircle 重绘为均匀品牌绿 #87EB00 底板；黑色气泡＋白色 KOOK 字标保留原位置/比例',
}
NOTE_EXTRA = {
    'application-x-executable': '两齿轮 16 齿、外半径 49.44/齿根 42.05/内孔 31.05（Adwaita 源单位）；完整路径手绘，未复制原 SVG 路径；底色菱形已移除，旧背景蓝 #3584E4 转给右下空心大齿轮，左上实心小齿轮保留深蓝 #1A5FB4',
    'bilibili': '仅粉色字样定尺；白色小电视不参与近似',
    'com.qq.QQ': '去白色圆角 tile；仅企鹅矩形定尺',
    'io.github.koimsurai.Arke': '矩形贴文件夹右缘 x=225；右上翅膀不参与 keyline 定尺',
    'com.ovital.map': '外接圆排除右上小点/尖角',
    'firefox': '外接圆贴下方完整圆弧；狐狸尾/火焰不参与',
    'net.lutris.Lutris': '外接圆排除右上突出头部',
    'net.davidotek.pupgui2': '去掉白色圆盘底；仅核心 logo 定尺',
    'waydroid': '使用原版 512px 图标；外接圆排除顶部两根天线',
    'gimp': '梯形定尺已采用（含鼻子；左竖 x=0 y=65..200、右竖 x=256 y=8..240，bbox 256×232，s=126/256）',
    'com.obsproject.Studio': '去掉自带白边/阴影环；圆 d=208 art px',
    'org.gnome.Logs': '排除左侧放大镜柄；SAFE_OVERRIDE=120（-6）',
    'org.gnome.TextEditor': '排除右侧铅笔尾部；SAFE_OVERRIDE=120（-6）',
    'org.gnome.tweaks': '去掉原图底座，仅两个开关；SAFE_OVERRIDE=114（-12）',
    'quark-drive-lite-tauri': '用户改按矩形定尺（默认 bbox）；不再按圆',
    'waydroid': '使用原版 512px 图标；外接圆排除顶部两根天线；SAFE_OVERRIDE=120（-6）',
    'io.github.jingyu520626.HustNetworkAuth': '整图入容器已批准；背景适配（蓝色底板 #1E4DB5 + 渐变；底部白波纹贴底边）',
    'BakaXL': '整图入容器已批准；背景三蓝按原图重绘并铺满方形；9 图案未改',
    'io.github.troyeguo.koodo-reader': '整图入容器已批准；背景深灰渐变按原图重绘并铺满方形；原布局不变',
    'wps-office2023-etmain': '整图入容器已批准；背景主色补缝，已检查无白边',
    'wps-office2023-pdfmain': '整图入容器已批准；背景主色补缝，已检查无白边',
    'wps-office2023-wppmain': '整图入容器已批准；背景主色补缝，已检查无白边',
    'wps-office2023-wpsmain': '整图入容器已批准；背景主色补缝，已检查无白边',
    'deepseek-harness': '已采用质心定尺（用户 m01923）；原 bbox 版本已不再随库保存',
    'motrix': '核心白盘为图案（矩形定尺，安全区 104）；紫色套环随容器 squircle 重绘并保留窄白边；原版内嵌深紫线/外缘浅紫带纹理与核心投影已保留；紫色宽度比 236/256',
    'com.baidu.NetDisk': '云朵核心正圆 MEC（d≈775.9→126）；底条贴容器底边、不参与近似；核心与底条同比例（原布局等比，整体下移使底条贴边）',
    'org.gnome.gthumb': '整图入容器已批准；原圆角方形外框按 Bezeline squircle 重绘（均匀 #5E6AFE 底板 + 容器描边），原图案与内景比例不变',
    'io.github.flattool.Warehouse': '整图入容器已批准；extract_review_arts.py 按 Dux squircle 重绘抽屉图案：浅蓝外框与中横条等宽 14px 画布（#62A0EA 底板），内窗与抽屉面板沿 squircle 向内偏移裁切，布局/标签比例不变',
    'kook-linux': '整图入容器已批准；原绿色圆角方形背景按 Bezeline squircle 重绘（均匀 #87EB00 品牌绿底板），黑色气泡与白色 KOOK 字标原位置/比例不变',
}


# --- reproducibility / special-processing records (2026-12-27 user request) ---
# Blank in CSV = default: source_png direct use, default #F6F6F3 plate + full-container
# gradient, no swap, no modification, safe zone 126. Only special cases are annotated
# so the table can be scanned quickly; details are in these notes.
SOURCE_OVERRIDE = {
    'application-x-executable': '系统 Adwaita 51.0 图标 application-x-executable.svg；按用户 2027-01-01 要求手绘完整双齿轮（左上实心深蓝小齿轮、右下空心大齿轮），原背景蓝 #3584E4 转给大齿轮，整体放大贴边由容器裁切；手绘稿 handdrawn/application-x-executable.svg',
    'kook-linux': '新版 KOOK 气泡字标：homarr-labs/dashboard-icons svg/kook.svg（https://github.com/homarr-labs/dashboard-icons/blob/main/svg/kook.svg；Apache-2.0；复制为 raw_inputs/kook-linux-new-logo.svg，按 512×512 渲染为 source_png/kook-linux.png）',
    'venera-next': '官方已安装 512px 图标 /usr/share/icons/hicolor/256x256/apps/venera-next.png（实为 512×512 RGBA；复制为 raw_inputs/venera-next-original-512.png 与 source_png/venera-next.png）',
    'nutstore': '坚果云官方应用内置图标 /home/jingyu/.nutstore/dist/app-icon/nutstore.png（512×512 透明底；复制为 raw_inputs/nutstore-official-512.png 与 art_png/nutstore.png）',
    'clash-verge': 'MetaCubeX/Clash.Meta 官方 logo（docs/logo.png；工作区副本 Gnome-AppIndicator-Icons/sources/clash-meta.png，512×512）；应用原图标 clash-verge.png 仅作尺寸参考',
    'lutris_ubisoft-connect':
        'Lutris 自带 Ubisoft Connect 图标（source_png/lutris_ubisoft-connect.png；sources.json 的 src=image-missing 已失效）',
    'waydroid':
        '原版 512px 图标：/usr/share/icons/hicolor/512x512/apps/waydroid.png（复制为 raw_inputs/waydroid_original.png）',
    'org.gnome.Boxes':
        'gnome-boxes 50.2 GResource：/org/gnome/Boxes/icons/empty-boxes.png（应用欢迎页绿色 PCB 图案，提取为 source_png/org.gnome.Boxes.png）',
}
PLATE_INFO = {
    'application-x-executable': '默认浅色底 #F6F6F3 + 整容器渐变（无独立底板；手绘齿轮满幅至容器边，由 Dux squircle 裁切）',
    'kook-linux': '均匀品牌绿底板 #87EB00（原图绿色圆角方形背景按 Dux squircle 重绘；保留品牌绿）',
    'venera-next': '深藏青品牌底板（按原图 tile 取样纵向渐变 #121a29→#0b101b，满铺 Dux squircle；用户要求保留黑底）',
    'org.gnome.Software': '#0067DF 默认蓝底板（top_grad=0.18）；完整购物袋图案未修改；五色见 alternative/{blue,green,orange,purple,red}/',
    'org.gnome.Decibels': '#0067DF 默认蓝底板（top_grad=0.18）；五色见 alternative/{blue,green,orange,purple,red}/',
    'org.gnome.Logs': '#0067DF 默认蓝底板（top_grad=0.18）；五色见 alternative/{blue,green,orange,purple,red}/',
    'org.gnome.Yelp': '#0067DF 默认蓝底板（top_grad=0.18）；五色见 alternative/{blue,green,orange,purple,red}/',
    'org.gnome.DiskUtility': '#0067DF 默认蓝底板（top_grad=0.18）；五色见 alternative/{blue,green,orange,purple,red}/',
    'org.gnome.Weather': '#0067DF 默认蓝底板（top_grad=0.18）；五色见 alternative/{blue,green,orange,purple,red}/',
    'org.gnome.Calendar': '#0067DF 默认蓝底板（top_grad=0.18）；五色见 alternative/{blue,green,orange,purple,red}/',
    'org.gnome.Settings': '#0067DF 默认蓝底板（top_grad=0.18）；原本白色齿轮；五色见 alternative/{blue,green,orange,purple,red}/',
    'com.github.marktext.marktext': '#1A1A1A 底板（top_grad=0.0）',
    'timeshift': '#1A1A1A 黑底（top_grad=0.0）；原红色圆角方形底改为黑色底板，黑色字形重着色品牌红渐变 #E4493A→#AF1A19',
    'bilibili': '#FFFFFF 纯白底板（top_grad=1.0）；电视内部按白底压平',
    'co.hyprlab.Hylki': '#005BFF 品牌蓝底板（top_grad=0.18）',
    'linglong-store': '蓝色对角渐变底板 #0B6BFF→#025BFF→#0044E0',
    'org.gnome.Ptyxis': '深色纵向渐变底板 #3d3846→#241f31（原屏幕取色）',
    'org.gnome.Boxes': '#241F31（GNOME Quite Black）底板（top_grad=0.0）',
    'io.github.flattool.Warehouse': '均匀蓝底板 #62A0EA（与原图外框同色；重绘为同心等宽 Dux squircle 8 字框，抽屉面板适配 squircle 裁切）',
    'io.github.jingyu520626.HustNetworkAuth': '蓝色底板 #1E4DB5（top_grad=0.18）+ 整容器渐变',
    'BakaXL': '按原图取样的蓝色对角渐变底板 #2DB6EC→#0E61A7',
    'io.github.troyeguo.koodo-reader': '按原图取样的深灰对角渐变底板 #484848→#1E1E1E',
    'wps-office2023-etmain': '主色底板 #069E61（top_grad=0）',
    'wps-office2023-pdfmain': '主色底板 #EB2F3B（top_grad=0）',
    'wps-office2023-wppmain': '主色底板 #F5670F（top_grad=0）',
    'wps-office2023-wpsmain': '主色底板 #1D70F5（top_grad=0）',
    'motrix': '白色容器底 + 紫色 squircle 层（#CD9FDE→#BB93DC→#7666CA→#5459C2 对角渐变，缩放 0.921875，窄白边）',
    'org.gnome.gthumb': '均匀蓝底板 #5E6AFE（与原图外框同色；整图入容器，圆角方形外框按 squircle 重绘）',
    'plasma-systemmonitor': '按原图边界取样纵向渐变底板 #424649→#36393C→#498D48（top_grad 由渐变定义；原图为深灰方形+绿色波形的完整 tile，整图入容器并按 squircle 裁切）',
}
SWAP = {
    'bilibili', 'clash-verge', 'com.tencent.WeChat', 'com.tencent.wemeet', 'joplin', 'net.xmind.XMind', 'postman', 'qbittorrent', 'spotify', 'steam', 'telegramdesktop', 'timeshift',
}
MODIFIED = {
    'application-x-executable': '局部+修改',
    'bilibili': '修改',
    'clash-verge': '修改',
    'com.tencent.WeChat': '修改',
    'com.tencent.wemeet': '修改',
    'io.github.flattool.Warehouse': '局部',
    'joplin': '修改',
    'krita': '修改',
    'net.xmind.XMind': '修改',
    'no.mifi.losslesscut': '修改',
    'org.gnome.Ptyxis': '局部+修改',
    'postman': '修改',
    'qbittorrent': '修改',
    'rime-desktop': '局部',
    'spotify': '修改',
    'steam': '修改',
    'telegramdesktop': '修改',
    'timeshift': '修改',
    # 只统计“改图案”或“只用图案的一部分”；仅去自带背景/原 tile 再以核心图案定尺不算（用户 m00933）
    # 用户 m00624：彩色底+白/黑图案 → 默认浅色底+彩色图案（重着色）；KDE 五个按用户要求恢复完整官方图标
}

PROCESS = {
    'org.kde.dolphin': '官方 SVG（64px 矢量画布）直接经 tools/render_svg.py 渲染 512px，透明底；未修改颜色/形状；蓝色文件夹+海豚图案完整，无裁切；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 上目视核对；原文件 raw_inputs/org.kde.dolphin.svg',
    'org.kde.kate': '官方 SVG 直接经 tools/render_svg.py 渲染 512px，透明底；蓝圆带 K 形图案为图标自带完整底形，外角透明，按完整 LOGO 图稿使用；未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 上目视核对；原文件 raw_inputs/org.kde.kate.svg',
    'org.kde.konsole': '官方 Breeze 48px 矢量 SVG 直接经 tools/render_svg.py 渲染 512px，透明底；深色圆角方形终端+白色提示符为图标自带完整底形，外角透明，按完整 LOGO 图稿使用；未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 上目视核对；原文件 raw_inputs/org.kde.konsole.svg',
    'org.kde.gwenview': '官方 Breeze 48px 矢量 SVG 直接经 tools/render_svg.py 渲染 512px，透明底；未修改颜色/形状；粉色图像/眼睛图案完整；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 上目视核对；原文件 raw_inputs/org.kde.gwenview.svg',
    'org.kde.okular': '官方 Breeze 48px 矢量 SVG 直接经 tools/render_svg.py 渲染 512px，透明底；未修改颜色/形状；纸张+蓝色标志+眼镜图案完整；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 上目视核对；原文件 raw_inputs/org.kde.okular.svg',
    'org.kde.spectacle': '官方 48px 矢量 SVG 直接经 tools/render_svg.py 渲染 512px，透明底；显示器矩形在官方源中即横贯 0..48 全宽（左右到达画布边缘，属原图设计而非裁切），上下保留透明；未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 上目视核对；原文件 raw_inputs/org.kde.spectacle.svg',
    'org.kde.ark': '官方 48px 矢量 SVG 直接经 tools/render_svg.py 渲染 512px，透明底；未修改颜色/形状；灰色拉链档案图案完整；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 上目视核对；原文件 raw_inputs/org.kde.ark.svg',
    'org.kde.kcalc': '官方 48px 向量 SVG 经 tools/render_svg.py（Rsvg）直接渲染为 512×512 RGBA 透明底 PNG；未修改颜色/形状；已检查透明通道、bbox，并在 #F6F6F3 上目视复核图案完整、无白边、无裁切。raw/org.kde.kcalc.svg 即 Breeze icons/apps/48/kcalc.svg 软链指向的 accessories-calculator.svg 实际内容。；原文件 raw_inputs/org.kde.kcalc.svg',
    'org.kde.discover': '官方 48px 向量 SVG 经 tools/render_svg.py（Rsvg）直接渲染为 512×512 RGBA 透明底 PNG；未修改颜色/形状；已检查透明通道、bbox，并在 #F6F6F3 上目视复核图案完整、无白边、无裁切。；原文件 raw_inputs/org.kde.discover.svg',
    'org.kde.systemsettings': '官方 48px 向量 SVG 经 tools/render_svg.py（Rsvg）直接渲染为 512×512 RGBA 透明底 PNG；未修改颜色/形状；已检查透明通道、bbox，并在 #F6F6F3 上目视复核图案完整、无白边、无裁切。；原文件 raw_inputs/org.kde.systemsettings.svg',
    'org.kde.elisa': '官方 48px 向量 SVG 经 tools/render_svg.py（Rsvg）直接渲染为 512×512 RGBA 透明底 PNG；未修改颜色/形状；已检查透明通道、bbox，并在 #F6F6F3 上目视复核图案完整、无白边、无裁切。；原文件 raw_inputs/org.kde.elisa.svg',
    'org.kde.kdeconnect': '官方 48px 向量 SVG 经 tools/render_svg.py（Rsvg）直接渲染为 512×512 RGBA 透明底 PNG；未修改颜色/形状；已检查透明通道、bbox，并在 #F6F6F3 上目视复核图案完整、无白边、无裁切。；原文件 raw_inputs/org.kde.kdeconnect.svg',
    'org.kde.kwrite': '官方 48px 向量 SVG 经 tools/render_svg.py（Rsvg）直接渲染为 512×512 RGBA 透明底 PNG；未修改颜色/形状；已检查透明通道、bbox，并在 #F6F6F3 上目视复核图案完整、无白边、无裁切。；原文件 raw_inputs/org.kde.kwrite.svg',
    'org.kde.dragonplayer': '官方 48px 向量 SVG 经 tools/render_svg.py（Rsvg）直接渲染为 512×512 RGBA 透明底 PNG；未修改颜色/形状；已检查透明通道、bbox，并在 #F6F6F3 上目视复核图案完整、无白边、无裁切。；原文件 raw_inputs/org.kde.dragonplayer.svg',
    'com.system76.CosmicFiles': '官方 SVG（256×256 viewBox，纯矢量、无内嵌位图）直接渲染 512px，透明底，未修改图案；原文件 raw_inputs/com.system76.CosmicFiles.svg',
    'com.system76.CosmicEdit': '官方 SVG（256×256 viewBox，纯矢量、无内嵌位图）直接渲染 512px，透明底，未修改图案；原文件 raw_inputs/com.system76.CosmicEdit.svg',
    'com.system76.CosmicTerm': '官方 SVG（256×256 viewBox，纯矢量、无内嵌位图）直接渲染 512px，透明底，未修改图案；原文件 raw_inputs/com.system76.CosmicTerm.svg',
    'com.system76.CosmicStore': '官方 SVG（256×256 viewBox，纯矢量、无内嵌位图）直接渲染 512px，透明底，未修改图案；原文件 raw_inputs/com.system76.CosmicStore.svg',
    'com.system76.CosmicSettings': '官方 SVG（256×256 viewBox，纯矢量、无内嵌位图）直接渲染 512px，透明底，未修改图案；原文件 raw_inputs/com.system76.CosmicSettings.svg',
    'dev.edfloreshz.Calculator': 'COSMIC 社区项目 SVG（128×128 viewBox，纯矢量、无内嵌位图）直接渲染 512px，透明底，未修改图案；原文件 raw_inputs/dev.edfloreshz.Calculator.svg',
    'com.system76.CosmicPlayer': '官方 SVG（256×256 viewBox，纯矢量、无内嵌位图）直接渲染 512px，透明底，未修改图案；原文件 raw_inputs/com.system76.CosmicPlayer.svg',
    'com.system76.CosmicScreenshot': '官方 SVG（256×256 viewBox，纯矢量、无内嵌位图）直接渲染 512px，透明底，未修改图案；原文件 raw_inputs/com.system76.CosmicScreenshot.svg',
    'com.system76.CosmicLauncher': '官方 SVG（48×48 viewBox，纯矢量、无内嵌位图）直接渲染 512px，透明底，未修改图案；原文件 raw_inputs/com.system76.CosmicLauncher.svg',
    'com.system76.CosmicAppLibrary': '官方 SVG（48×48 viewBox，纯矢量、无内嵌位图）直接渲染 512px，透明底，未修改图案；原文件 raw_inputs/com.system76.CosmicAppLibrary.svg',
    'google-chrome': '官方 SVG（48×48 viewBox）经 render_svg.py 渲染为 512px，透明底圆形 Chrome 图标，无文字/无白底，未修改图案；原文件 raw_inputs/google-chrome.svg',
    'chromium': '官方仓库 product_logo.svg 经 render_svg.py 渲染为 512px，透明底浅蓝 Chromium 圆形图标，无额外文字，未修改图案；原文件 raw_inputs/chromium.svg',
    'brave-browser': 'Brave 官网 sans-text（无文字）狮头 SVG 经 render_svg.py 渲染为 512px，透明底橙红狮头，未修改图案；原文件 raw_inputs/brave-browser.svg',
    'code': 'VS Code 官网 Brand 资源包 visual-studio-code-icons.zip（https://code.visualstudio.com/assets/branding/visual-studio-code-icons.zip）内 vscode.svg（2021-06-21，官方蓝色 ribbon 标志），矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案；原文件 raw_inputs/code.svg',
    'telegramdesktop': '官方 icon512@2x.png（1024×1024 RGBA）；按每行可见蓝色底估计纵向渐变（约 #30A8E4→#0E86C7），把白色纸飞机转为原背景渐变蓝，去蓝色圆底，透明底；由 raw_inputs/telegramdesktop-brand.png 生成 512px；原文件 raw_inputs/telegramdesktop.png',
    'discord': 'Discord 官网品牌页（discord.com/branding）资源包中 Discord_Symbol_Color/Discord-Symbol-Blurple.svg，render_svg.py 渲染 512px，透明底 Blurple glyph，未修改图案；原文件 raw_inputs/discord.svg',
    'slack': 'Slack 官方 400×400 RGBA 彩色 hash 图标，保比例居中置入 512 透明画布（未放大），透明底四色图，未修改图案；官方图四边贴边为原图紧裁切；原文件 raw_inputs/slack.png',
    'thunderbird': '官方 about-logo.svg（210×210 viewBox）经 render_svg.py 渲染 512px，透明底蓝鸟+信封图标，未修改图案（未用带字标的 about-wordmark.svg）；原文件 raw_inputs/thunderbird.svg',
    'android-studio': 'Android 开发者官网 studio-icon.svg（426×426 viewBox）经 render_svg.py 渲染 512px，透明底蓝绿完整图标（绿 Android 头+深色罗盘 A），未修改图案；天线达顶部为官方图形边界；原文件 raw_inputs/android-studio.svg',
    'intellij-idea': 'JetBrains 官方品牌资源 IntelliJ IDEA 产品 icon SVG（64×64 viewBox）经 render_svg.py 渲染 512px，透明角、彩色渐变丝带+黑色 IJ 方形，为官方产品/桌面应用图标本体，非单色字标；未修改图案；原文件 raw_inputs/intellij-idea.svg',
    'pycharm': '官方彩色 PyCharm 图标（PC 字标+彩色渐变底），直接渲染 512px，透明底，未修改图案；非全黑字标版本。；原文件 raw_inputs/pycharm.svg',
    'postman': 'Postman 官方 SVG（32×32 viewBox）；去橙色圆底，仅保留火箭白色路径并重着色品牌橙 #FF6C37，透明底；由 raw_inputs/postman-brand.svg 矢量渲染 512px；原文件 raw_inputs/postman.svg',
    'dbeaver': '官方仓库仅有 256×256 PNG（dbeaver256.png，索引色带透明）；转 RGBA 后 LANCZOS 等比放大到 512 透明画布，图案含白色圆角方形品牌底与透明外角、海狸+CE 徽标，未改颜色/形状。无官方 SVG。；原文件 raw_inputs/dbeaver.png',
    'spotify': '取自 Spotify 官方 2024 图标包内 Primary_Logo_Green_RGB.svg；仅保留三条声波子路径并重着色品牌绿 #1ED760，去绿色圆底与圆外透明区，透明底；由 raw_inputs/spotify-brand.svg 矢量渲染 512px；原文件 raw_inputs/spotify.svg',
    'vlc': '官方仓库内唯一的矢量应用图标（macOS 资产 vlc_app_icon.svg，512 viewBox，透明底橙白圆锥），矢量直接渲染 512px，未修改；仓库 Linux 图标最高仅 256px PNG，故优先此 SVG。；原文件 raw_inputs/vlc.svg',
    'obsidian': '取自 obsidian.md/brand 页面引用的官方渐变水晶图标 SVG，矢量直接渲染 512px，透明底，未修改；原 viewBox 496×512 与图案紧贴，渲染后图案顶/底接触画布边但未裁切。；原文件 raw_inputs/obsidian.svg',
    'joplin': 'Joplin 官方仓库 Assets/JoplinIcon.svg；去蓝色圆角方形品牌底，保留白色 J 字形并改用原品牌纵向渐变 #004CAF→#1F95F8，透明底；由 raw_inputs/joplin-brand.svg 矢量渲染 512px；原文件 raw_inputs/joplin.svg',
    'anki': '官方 docs-site/media/anki-logo.svg 内嵌的 288×288 RGBA 位图（透明底蓝色星形轮廓），提取为 raw/anki.png 后 LANCZOS 等比放大到 512 透明画布，未修改图案；官方无可用的纯矢量或 ≥256 独立 PNG（安装包 anki.png 仅 176px）。；原文件 raw_inputs/anki.png',
    'calibre': '官方仓库 resources/images/calibre.svg（一排书脊，透明底），矢量直接渲染 512px，未修改。；原文件 raw_inputs/calibre.svg',
    'inkscape': '官方源码仓库 share/branding/inkscape.svg（黑色墨滴+雪山，透明底），矢量直接渲染 512px，未修改。；原文件 raw_inputs/inkscape.svg',
    'blender': '官方 SVG（viewBox 0 0 128 128，纯矢量、无内嵌位图）经 tools/render_svg.py 渲染 512px，透明底；橙/白/蓝 Blender 标志未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 与深色底上目视核对（图案含白色圆环，浅色底对比度偏低属原标志特征）；原文件 raw_inputs/blender.svg',
    'kdenlive': '官方 SVG（128px，纯矢量、无内嵌位图）经 tools/render_svg.py 渲染 512px，透明底；蓝色场记板+红色播放三角标志未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 与深色底上目视核对；原文件 raw_inputs/kdenlive.svg',
    'handbrake': '官方 SVG（1024×1024，内含 493×512 嵌入式 PNG 图案）经 tools/render_svg.py 渲染 512px（约 1.04×，接近原生分辨率），透明底；鸡尾酒+菠萝标志未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 与深色底上目视核对；原文件 raw_inputs/handbrake.svg',
    'qbittorrent': '官方 SVG（1024 画布）；去蓝色圆底（含浅蓝描边），qb 字形主色用原底蓝渐变 #72B4F5→#356EBF，次色 q 波纹用 #4F94E8，透明底；由 raw_inputs/qbittorrent-brand.svg 矢量渲染 512px；原文件 raw_inputs/qbittorrent.svg',
    'virtualbox': '官方 SVG（150×150，纯矢量、无内嵌位图）经 tools/render_svg.py 渲染 512px，透明底；青/橙 VirtualBox 标志未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 与深色底上目视核对；原文件 raw_inputs/virtualbox.svg',
    'gparted': '官方 SVG（48×48 viewBox，纯矢量、无内嵌位图）经 tools/render_svg.py 渲染 512px，透明底；磁盘+分区图案（含自带阴影）未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 与深色底上目视核对；原文件 raw_inputs/gparted.svg',
    'timeshift': 'Linux Mint Mint-Y 512×512 RGBA PNG；按每行红色底估计纵向渐变 #E4493A→#AF1A19，把中央黑色字形转为该红色渐变（裁去外围圆角方形底与 1px 暗边），透明底；黑色底板 #1A1A1A（PLATE_OVERRIDE）；由 raw_inputs/timeshift-brand.png 生成 512px；原文件 raw_inputs/timeshift.png',
    'freecad': '官方 SVG（48×48 viewBox，纯矢量、无内嵌位图）经 tools/render_svg.py 渲染 512px，透明底；红/白/蓝 F 字标志未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 与深色底上目视核对；原文件 raw_inputs/freecad.svg',
    'heroic': '官方 SVG（203×203，纯矢量、无内嵌位图）经 tools/render_svg.py 渲染 512px，透明底；深色六边形+金色剑形标志（与官方 flatpak/com.heroicgameslauncher.hgl.png 一致）未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 与深色底上目视核对；原文件 raw_inputs/heroic.svg',
    'prism-launcher': '官方 SVG（48px，viewBox 12.7mm，纯矢量、无内嵌位图）经 tools/render_svg.py 渲染 512px，透明底；彩色立方体标志未修改颜色/形状；512x512 RGBA、有透明像素、bbox 非空，已在 #F6F6F3 与深色底上目视核对；原文件 raw_inputs/prism-launcher.svg',
    'application-x-executable': 'handdrawn/application-x-executable.svg（纯矢量手绘稿）：从 Adwaita 51 原图标量出齿轮几何（16 齿，外半径 49.44、齿根 42.05、内孔 31.05 源单位），用圆弧/直线路径重新构造两只完整齿轮（未复制原 SVG 路径）；左上实心深蓝小齿轮 #1A5FB4、右下空心大齿轮改用原背景蓝 #3584E4；移除菱形背景与斜边描边；按 k=1.55 画布px/源单位、两齿轮中点置于 art (238,247.9) 排布，512 手绘画布以 SAFE_OVERRIDE=168 铺满容器方形（四边贴边），齿轮由 squircle 硬裁切（实测大齿轮露 49.6%、小齿轮露 50.8%）；默认 #F6F6F3 容器；原文件 raw_inputs/application-x-executable-adwaita.svg',
    'kook-linux': 'extract_review_arts.py：从新版 KOOK 字标 512px 渲染图按 G/B 色相识别绿色圆角 tile；按 G/235 反算绿色覆盖率（黑底混合）得到气泡柔边 alpha，丢弃原 tile 边缘半透明杂色环，保留黑色气泡与白色 KOOK 字标的颜色；均匀品牌绿 #87EB00 底板由 build_theme.py 重建（TILE，原布局/比例不变）',
    'venera-next': 'extract_review_arts.py：按逐行中位数拟合深色 tile 背景；按背景色差（resid<14）从透明环洪泛去除 tile 底，再去除与已去背景连通的暗色间隙/投影区（resid<60），保留两条蓝竖条、白色播放三角与青色星芒；边缘按邻域色传播反混合；深藏青渐变底板由 build_theme.py 重建',
    'nutstore': '无提取；直接使用官方 512px 透明底图标，保留原图案配色；默认 #F6F6F3 容器',
    'animeko': 'extract_review_arts.py：只取中心圆（c=(128,128), r=83），去深色 tile；原图案色保留',
    'no.mifi.losslesscut': 'extract_review_arts.py：删青蓝圆底；去 clapperboard 阴影（llc_core 用于 bbox）；右下阴影由原蓝 #3387B5 改为黑 12% 透明，沿原 45° 边界射线向右下扩展至画布边缘（右上角无阴影），由容器 squircle 裁切',
    'io.github.flattool.Warehouse': 'extract_review_arts.py：按 Dux squircle 重绘抽屉图案——浅蓝外框/中横条等宽 14px 画布（由 #62A0EA 底板透出），内窗与抽屉面板沿 squircle 向内偏移裁切；不再使用原 88×96 圆角矩形框',
    'bilibili': 'handdrawn/bilibili.svg（白色版：粉字+白电视；等同 art_png/bilibili.png）；白底板 SAFE=132；定尺 bbox 仅取粉色字样，白电视不参与',
    'com.github.marktext.marktext': 'extract_review_arts.py：按 alpha=(maxc-30)/90 提取蓝 M；黑底由 PLATE_OVERRIDE #1A1A1A 重建；质心定尺 SAFE=114',
    'net.xmind.XMind': 'extract_review_arts.py：直接使用官方 512px 图标 source_png/net.xmind.XMind.png；按 min(RGB) 平滑提取丝带 alpha（原 512 分辨率，无放大），用官方白/粉丝带亮度调制自定橙色纵向渐变（亮度 0.80..0.99 → 系数 0.80..1.12）；bbox (101,101,411,412)；自加三级柔和投影（底部下落投影 blur6/offset0,10/28%；blur3/offset1,2/22%；blur11/offset2,7/16%）；白底橙丝带',
    'org.audacityteam.Audacity': 'extract_review_arts.py：源图按 R 通道取粉色 #FF3254 logo，透明底；容器默认白底',
    'krita': 'Bezeline-work/krita.svg（官方旧版无 β 纯矢量）渲染 512；保留原画笔/圆底，去 β 徽标',
    'com.tencent.wemeet': 'extract_review_arts.py：按 R 通道取 M alpha（裁剪 55..210,25..230 去 tile 残边），蓝渐变 #0163FE→#059CFF 对角重绘',
    'clash-verge': 'extract_review_arts.py：raw_inputs/clash_cat.svg 渲染 1024（由官方 Clash.Meta 512px logo `raw_inputs/clash-meta-official.png` 的猫轮廓用 potrace 矢量化；非 Colloid 素材）；蓝色纵向渐变 #225088→#1f487d→#1a3b68→#173354→#122544；等比居中',
    'net.davidotek.pupgui2': 'extract_review_arts.py：按白底亮度阈值 den=55 去白，并按半径 <=101 去掉白色圆盘及其阴影环；仅保留绿箭头/黑字/橙火花核心 logo',
    'com.ovital.map': 'extract_review_arts.py：按白底亮度阈值 den=45 去白；保留原蓝色图案；外接圆排除右上小点/尖角',
    'linglong-store': 'extract_review_arts.py：按蓝色底颜色距离提取 cube 图案；底板蓝色对角渐变由 build_theme.py 重建',
    'deepseek-harness': 'extract_review_arts.py：按暗度提取鲸鱼 alpha，裁 tile 残边；默认白容器',
    'rime-desktop': 'handdrawn/rime-desktop.svg（raw_inputs/rime_glyph.png 玄宗体草书“裘”字形），透明底黑字形；仅保留字形，弃原白色圆角 tile',
    'com.tencent.WeChat': 'extract_review_arts.py：min(RGB) 提取白气泡 alpha，重绘绿纵向渐变 #02E26F→#05CE66；眼睛镂空',
    'org.gnome.Settings': 'extract_review_arts.py：源 SVG 渲染 512，保留原本白色齿轮与原有高光/内阴影/投影；五色底板由 build_theme.py 重建',
    'org.gnome.gthumb': '无提取；原图整图入容器；原圆角方形外框按 Bezeline squircle 重绘（均匀 #5E6AFE 底板 + 容器描边），原图案与内景比例不变',
    'org.onlyoffice.desktopeditors': 'vector_sources/di-onlyoffice.svg（官方三菱形矢量）：填色改为原图平涂色 #5DC0E8/#95C038/#FF6F3D；纵向 1.0213 缩放匹配原图；bbox 按三层菱形',
    'org.gnome.Ptyxis': 'extract_review_arts.py：只取源 SVG 的 >_ 两个 path，手调 transform 置于左下；填 GNOME 绿 #3a944a；深色渐变底板 #3d3846→#241f31',
    'steam': 'extract_review_arts.py：raw_inputs/steam_logo.svg 第 2 条活塞 path；按原蓝圆底七段纵向渐变 #111d2e→#051839→#0a1b48→#132e62→#144b7e→#136497→#1387b8 填充；去蓝圆底；左杆两端盖删除、两平行边延长至 xL=-0.3，容器左边框裁切；主形 MEC',
    'co.hyprlab.Hylki': 'extract_review_arts.py：raw_inputs/hylki_logo.svg（官方 2.2.0 矢量）渲染 1024 透明底；蓝底板由 build_theme.py 重建',
    'com.qq.QQ': 'extract_review_arts.py：从圆角白底按亮度/色度 flood-fill 去掉外部背景与阴影（保留被黑轮廓包围的白肚/眼睛）；边缘环按 255-min 得柔边 alpha；result bbox=(54,41,201,216)',
    'kelivo': 'extract_review_arts.py：按 chroma=(max-min) 阈值 alpha=clip((chroma-6)/20,0,1) 提取彩色环，去白色圆角 tile；原色保留',
    'quark-drive-lite-tauri': 'extract_review_arts.py：按 chroma=(max-min) 阈值 alpha=clip((chroma-6)/20,0,1) 提取彩色云，去浅色圆角 tile；原色保留',
    'rustdesk': 'extract_review_arts.py：按 chroma=(max-min) 阈值 alpha=clip((chroma-6)/20,0,1) 提取蓝色环，去白/浅色底；原色保留',
    'todesk': 'extract_review_arts.py：按 chroma=(max-min) 阈值 alpha=clip((chroma-6)/20,0,1) 提取蓝/青叠方，去白色底；原色保留',
    'waydroid': 'extract_review_arts.py：复制 /usr/share/icons/hicolor/512x512/apps/waydroid.png 到 raw_inputs/waydroid_original.png 并直接作为 art（512px，原版）；外接圆排除顶部两根天线',
    'com.obsproject.Studio': 'extract_review_arts.py：按圆形 mask r=104.5 去自带白环、外阴影；保留黑圆与内部白图案；BBOX=(24,24,232,232)',
    'BakaXL': 'extract_review_arts.py：按原图取样背景色 #2DB6EC→#0E61A7 生成全幅对角渐变，再将源图 alpha>60 的原始三蓝+9 图案原位置合上；裁切由容器完成（TILE）；build_theme 底板同渐变',
    'io.github.troyeguo.koodo-reader': 'extract_review_arts.py：按原图取样背景色 #484848→#1E1E1E 生成全幅对角渐变，再合上原图 alpha>60 的 K/书签/虚线图案；原位置不变；build_theme 底板同渐变',
    'io.github.jingyu520626.HustNetworkAuth': 'extract_review_arts.py：手改 raw_inputs/io.github.jingyu520626.HustNetworkAuth_art.svg（去圆角剪裁/蓝底；屏幕内部与头像蓝形改透明，保留下方白波纹、蓝字与白色图标）；render 512；蓝底板 #1E4DB5（top_grad 0.18）由 build_theme.py 重建',
    'org.gnome.tweaks': 'extract_review_arts.py：从 raw_inputs/org.gnome.tweaks_switches.svg 去掉底座 rect（原 g1769），保留两枚开关（蓝/灰）渲染 512x512；透明底',
    'com.baidu.NetDisk': 'raw_inputs/baidu_embedded.png（源 SVG 内嵌 891×937 位图）；按 chroma 去白底保留云朵+底条；核心 MEC 定尺 SAFE=126；底条与核心同比例并贴容器底边（CANVAS_OFFSET +10.0155）',
    'wps-office2023-etmain': '无提取；原图整图保留；build_theme.py 用主色 #069E61 底板填 clip 抗锯齿缝；已检查边界无白边',
    'wps-office2023-pdfmain': '无提取；原图整图保留；build_theme.py 用主色 #EB2F3B 底板填 clip 抗锯齿缝；已检查边界无白边',
    'wps-office2023-wppmain': '无提取；原图整图保留；build_theme.py 用主色 #F5670F 底板填 clip 抗锯齿缝；已检查边界无白边',
    'wps-office2023-wpsmain': '无提取；原图整图保留；build_theme.py 用主色 #1D70F5 底板填 clip 抗锯齿缝；已检查边界无白边',
    'motrix': 'extract_review_arts.py：源图 256 按圆角矩形 (50..206,r=19) 切出中央白色核心，去紫色边缘像素，art bbox (49,49,207,207)；build_theme.py 用 Dux squircle 缩放 0.921875 生成紫色底板层+窄白边，叠加原版边框纹理（外缘浅紫带 stroke-opacity 0.06 宽9.2、内嵌深紫线 #9C74C6 0.72 宽0.7 at scale 0.8672）与核心 feGaussianBlur/feOffset 投影；核心按 SAFE=104 居中，模式 LOGO',
    'webstorm': 'JetBrains 官方品牌资源 WebStorm_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/webstorm.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'phpstorm': 'JetBrains 官方品牌资源 PhpStorm_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/phpstorm.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'rider': 'JetBrains 官方品牌资源 Rider_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/rider.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'goland': 'JetBrains 官方品牌资源 GoLand_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/goland.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'clion': 'JetBrains 官方品牌资源 CLion_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/clion.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'rubymine': 'JetBrains 官方品牌资源 RubyMine_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/rubymine.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'datagrip': 'JetBrains 官方品牌资源 DataGrip_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/datagrip.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'dataspell': 'JetBrains 官方品牌资源 DataSpell_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/dataspell.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'rustrover': 'JetBrains 官方品牌资源 RustRover_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/rustrover.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'aqua': 'JetBrains 官方品牌资源 Aqua_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/aqua.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'fleet': 'JetBrains 官方品牌资源 Fleet_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/fleet.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'appcode': 'JetBrains 官方品牌资源 AppCode_icon.svg（64×64 viewBox，官方彩色渐变底+黑色方形字标）；由 raw_inputs/appcode.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'writerside': 'JetBrains/logos 仓库 web/writerside/writerside.svg（48×48 viewBox，官方产品标志，粉紫渐变 #FF318C→#AF1DF5）；由 raw_inputs/writerside.svg 矢量经 tools/render_svg.py 渲染 512px，透明底，未修改图案',
    'plasma-systemmonitor': '官方 Breeze icons/apps/48/utilities-system-monitor.svg（48px viewBox，纯矢量）经 tools/render_svg.py 渲染 512px 透明底；原图深灰方形背景+青绿波形整图入容器（TILE），按容器 squircle 裁切，未修改图案；底板按原图边界取样纵向渐变 #424649→#36393C→#498D48（GRADIENT_PLATE_OVERRIDE）；原文件 raw_inputs/plasma-systemmonitor.svg',
}


def font(size=18, weight=500):
    f = ImageFont.truetype(FONT_PATH, size, index=2)
    try:
        f.set_variation_by_axes([weight])
    except Exception:
        pass
    return f


def load_config() -> None:
    pass


def art_of(name, info):
    if info.get('art'):
        return pathlib.Path(info['art'])
    return ROOT / 'source_png' / f'{name}.png'


def _vector_python():
    import importlib.util
    if (importlib.util.find_spec('gi') is not None
            and importlib.util.find_spec('cairo') is not None):
        return sys.executable
    for cand in ('/usr/bin/python3', '/usr/local/bin/python3'):
        if pathlib.Path(cand).is_file():
            return cand
    return 'python3'


def vector_art_image(name, info):
    """Rasterise the vector source only to measure alpha geometry for the trace sheet."""
    vec = ROOT / 'vector_src' / f'{name}.svg'
    w, h = info.get('art_size') or (0, 0)
    if not w or not h:
        from vector_svg import parse_svg, inner_of  # noqa: F401
        attrs, _inner, vb = parse_svg(vec.read_text(encoding='utf-8'))
        w, h = max(1, round(vb[2])), max(1, round(vb[3]))
    tmp = pathlib.Path('/tmp/Bezeline_maint_art')
    tmp.mkdir(parents=True, exist_ok=True)
    out = tmp / f'{name}_{w}x{h}.png'
    if not out.is_file() or out.stat().st_mtime < vec.stat().st_mtime:
        subprocess.run([_vector_python(), str(pathlib.Path(__file__).resolve().parent / 'render_svg.py'),
                        str(vec), str(out), str(w), str(h)], check=True)
    return Image.open(out).convert('RGBA')


def svg_image_geometry(svg_path, name, info):
    """Return (ix, iy, iw, ih, art_image_rgba) for the artwork (vector group
    or embedded bitmap)."""
    s = svg_path.read_text()
    m = re.search(
        r'<g clip-path="url\(#plateClip\)"><g[^>]*'
        r'transform="translate\(([-0-9.]+) ([-0-9.]+)\) scale\(([-0-9.]+)\)"', s)
    if m:
        ix, iy, scale = float(m.group(1)), float(m.group(2)), float(m.group(3))
        im = vector_art_image(name, info)
        return ix, iy, im.width * scale, im.height * scale, im
    m = re.search(
        r'<g clip-path="url\(#plateClip\)"><image[^>]*\s'
        r'x="([-0-9.]+)" y="([-0-9.]+)" width="([-0-9.]+)" height="([-0-9.]+)"', s)
    if m:
        ix, iy, iw, ih = (float(g) for g in m.groups())
        rel = info.get('bitmap')
        if not rel:
            raise RuntimeError('embedded bitmap without bitmap record in ' + str(svg_path))
        im = Image.open(ROOT / rel).convert('RGBA')
        return ix, iy, iw, ih, im
    raise RuntimeError('no artwork group in ' + str(svg_path))


def alpha_centroid(im):
    a = np.asarray(im)[:, :, 3].astype(np.float64) / 255.0
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    w = a.sum()
    return float((xx * a).sum() / w), float((yy * a).sum() / w)


def convex_hull(points):
    pts = sorted(set((int(x), int(y)) for x, y in points))
    if len(pts) <= 1:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _c2(p, q):
    return ((p[0] + q[0]) / 2.0, (p[1] + q[1]) / 2.0,
            math.hypot(p[0] - q[0], p[1] - q[1]) / 2.0)


def _c3(a, b, c):
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        # collinear: use the circle on the farthest pair
        pairs = [(a, b), (a, c), (b, c)]
        return max((_c2(p, q) for p, q in pairs), key=lambda t: t[2])
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay)
          + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx)
          + (cx * cx + cy * cy) * (bx - ax)) / d
    return (ux, uy, math.hypot(ax - ux, ay - uy))


def _inside(c, p, eps=1e-7):
    return math.hypot(p[0] - c[0], p[1] - c[1]) <= c[2] + eps


def min_enclosing_circle(im, thresh=32):
    """MEC of alpha>thresh pixels, using per-column extremes -> hull -> Welzl."""
    a = np.asarray(im)[:, :, 3]
    mask = a > thresh
    xs = np.where(mask.any(axis=0))[0]
    if len(xs) == 0:
        raise ValueError('empty alpha mask')
    pts = []
    for x in xs:
        ys = np.where(mask[:, x])[0]
        pts.append((int(x), int(ys.min())))
        pts.append((int(x), int(ys.max())))
    hull = convex_hull(pts)
    random.seed(1)
    P = list(hull)
    random.shuffle(P)
    c = (float(P[0][0]), float(P[0][1]), 0.0)
    for i, p in enumerate(P):
        if not _inside(c, p):
            c = (float(p[0]), float(p[1]), 0.0)
            for j in range(i):
                q = P[j]
                if not _inside(c, q):
                    c = _c2(p, q)
                    for k in range(j):
                        r = P[k]
                        if not _inside(c, r):
                            c = _c3(p, q, r)
    return c, hull


def render_bases(names):
    tmp = pathlib.Path('/tmp/Bezeline_maint_bases')
    tmp.mkdir(parents=True, exist_ok=True)
    jobs = []
    for n in names:
        src = ROOT / 'theme' / 'apps' / 'scalable' / f'{n}.svg'
        dst = tmp / f'{n}.png'
        jobs.append(f'{src}\t{dst}')
    code = r'''
import sys, gi, cairo
gi.require_version('Rsvg', '2.0')
from gi.repository import Rsvg
size = int(sys.argv[1])
for line in sys.stdin:
    line=line.rstrip('\n')
    if not line.strip(): continue
    src,dst=line.split('\t')
    h=Rsvg.Handle.new_from_file(src)
    surf=cairo.ImageSurface(cairo.FORMAT_ARGB32, size, size)
    cr=cairo.Context(surf)
    vp=Rsvg.Rectangle(); vp.x=0; vp.y=0; vp.width=size; vp.height=size
    h.render_document(cr, vp)
    surf.write_to_png(dst)
'''
    inp = '\n'.join(jobs) + '\n'
    r = subprocess.run(['/usr/bin/python3', '-c', code, str(RENDER)], input=inp,
                       text=True, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError('base render failed: ' + r.stderr)
    return {n: tmp / f'{n}.png' for n in names}


def to_px(v):
    return v * SCALE_PX


def draw_dashed_rect(draw, box, color, width=4, dash=14, gap=10):
    x0, y0, x1, y1 = box
    # horizontal
    x = x0
    while x < x1:
        draw.line([(x, y0), (min(x + dash, x1), y0)], fill=color, width=width)
        draw.line([(x, y1), (min(x + dash, x1), y1)], fill=color, width=width)
        x += dash + gap
    y = y0
    while y < y1:
        draw.line([(x0, y), (x0, min(y + dash, y1))], fill=color, width=width)
        draw.line([(x1, y), (x1, min(y + dash, y1))], fill=color, width=width)
        y += dash + gap


def draw_cross(draw, x, y, color, size=48, width=6, label=None, font_obj=None):
    draw.line([(x - size, y), (x + size, y)], fill=color, width=width)
    draw.line([(x, y - size), (x, y + size)], fill=color, width=width)
    r = size * 0.42
    draw.ellipse([x - r, y - r, x + r, y + r], outline=color, width=width)
    if label and font_obj:
        draw.text((x + size + 8, y - size - 8), label, fill=color, font=font_obj,
                  stroke_width=2, stroke_fill=(255, 255, 255))


def tag(draw, xy, text, color, f):
    x, y = xy
    bb = draw.textbbox((x, y), text, font=f)
    draw.rectangle([bb[0] - 6, bb[1] - 4, bb[2] + 6, bb[3] + 4], fill=(255, 255, 255))
    draw.text((x, y), text, fill=color, font=f)


def fit_text(draw, xy, text, max_w, size, color, weight=500):
    s = size
    while s > 10:
        f = font(s, weight)
        if draw.textlength(text, font=f) <= max_w:
            break
        s -= 1
    f = font(s, weight)
    draw.text(xy, text, fill=color, font=f)
    return s


def wrap_text(draw, text, f, max_w, max_lines=4):
    lines, cur = [], ''
    for ch in text:
        if draw.textlength(cur + ch, font=f) <= max_w:
            cur += ch
            continue
        if cur:
            lines.append(cur)
        cur = ch
        if len(lines) >= max_lines - 1:
            break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    return lines[:max_lines]


def fmt_num(v):
    if abs(v - round(v)) < 1e-4:
        return str(int(round(v)))
    return f'{v:.2f}'.rstrip('0').rstrip('.')


def main():
    names = sorted(META)
    real_names = [n for n in names if META[n]['mode'] != 'ALIAS']
    check_unknown = [n for n, v in META.items()
                     if v['mode'] == 'LOGO' and n not in SHAPES and n not in CENTROID_CENTER
                     and not v.get('keyline')]
    if check_unknown:
        raise SystemExit('missing shape decision: ' + ', '.join(check_unknown))
    extra = [n for n in SHAPES if n not in META or META[n]['mode'] != 'LOGO']
    if extra:
        raise SystemExit('SHAPES contains non-LOGO/unknown: ' + ', '.join(extra))

    repo_links = {}
    for lp in (REPO / 'scalable' / 'apps').glob('*.svg'):
        if lp.is_symlink():
            try:
                tgt = lp.resolve().relative_to(REPO.resolve())
            except ValueError:
                continue
            repo_links[lp.stem] = str(tgt)
    for old in TRACE.glob('*.png'):
        old.unlink()
    def trace_stem(n):
        tgt = repo_links.get(n, '')
        return pathlib.Path(tgt).stem if tgt else n
    bases = render_bases(real_names)
    rows = []
    legend_f = font(18, 500)

    for name in names:
        info = META[name]
        mode = info['mode']
        if mode == 'ALIAS':
            target = info.get('target', '')
            rows.append({
                '图标ID': name, '源文件': repo_links.get(name, '—'), '模式': 'ALIAS', '原版来源': '—（别名）',
                '素材类型': source_materials.material_type(target),
                '原图尺寸': source_materials.material_size_text(target),
                '图案复杂度': source_materials.complexity_text(target),
                '底板/背景': '同目标（默认）',
                '是否交换图案与背景颜色': '同目标（否）',
                '图案修改/局部使用': '同目标（否）',
                '图案处理记录': '—（符号链接别名，不单独处理）',
                '安全区_画布px': '126（同 deepseek-harness）',
                '定尺方式': '别名', '近似形状': '—',
                '近似依据': '—', '定尺参数_art_px': '—', '近似锚点_画布px': '—',
                '质心_art_px': '—', '突出部/裁切': '—', '贴边部件': '—',
                '其他定位/定尺覆盖': f'别名 → {info.get("target", "")}', '状态': '别名（同目标图标）',
                '定尺图': f'traces/{trace_stem(name)}.png',
                '备注': '符号链接别名，不单独绘制近似图',
            })
            continue

        ix, iy, iw, ih, art = svg_image_geometry(
            ROOT / 'theme' / 'apps' / 'scalable' / f'{name}.svg', name, info)
        s = iw / art.width
        W, H = art.size

        def map_pt(x, y):
            return ix + s * x, iy + s * y

        def map_box(b):
            x0, y0, x1, y1 = b
            return (to_px(ix + s * x0), to_px(iy + s * y0),
                    to_px(ix + s * x1), to_px(iy + s * y1))

        shape = '—'
        method = ''
        basis = ''
        geom_text = ''
        anchor_text = ''
        centroid_text = '—'
        protr = PROTRUSION.get(name, '无')
        hug = EDGE_HUG.get(name, '无')
        special = SPECIAL_NOTE.get(name, '—')
        status = ''
        note = ''
        source_text = SOURCE_OVERRIDE.get(name) or (info.get('source') or '')
        plate_text = PLATE_INFO.get(name, '')
        swap_text = '是' if name in SWAP else ''
        modified_text = MODIFIED.get(name, '')
        process_text = PROCESS.get(name, '')
        if mode == 'TILE':
            plate_text = PLATE_INFO.get(name, '原版整图（搁置）' if name in SHELVED else '原版整图（TILE 整图入容器，待重画）')
            safe_text = '—（TILE）'
        elif name in SAFE_OVERRIDE:
            v = SAFE_OVERRIDE[name]
            safe_text = ('126（SAFE_OVERRIDE；由 114 调回）' if name == 'steam'
                         else f'{v:g}（SAFE_OVERRIDE {v-126:+g}）')
        elif name in SAFE_FIT:
            safe_text = '126（SAFE_FIT）'
        else:
            safe_text = '126'
        draw_geom = None  # ('rect'|'circle'|'centroid'|'visual'|'tile', data)

        if mode == 'TILE':
            bbox = tuple(info['bbox'])
            geom_text = f'bbox=({fmt_num(bbox[0])},{fmt_num(bbox[1])},{fmt_num(bbox[2])},{fmt_num(bbox[3])})'
            cx, cy = map_pt((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
            anchor_text = f'({cx:.2f},{cy:.2f})'
            if name in SHELVED:
                method = '整图入容器（搁置）'
                shape = '—'
                basis = '用户搁置：将单独重新设计'
                status = '搁置（待重新设计）'
                note = '用户将单独重新设计图标，本轮不处理'
            elif name in TILE_APPROVED:
                method = '整图入容器（已批准·背景适配）'
                shape = '—'
                basis = '整图保持原布局；背景经专门审核/重绘'
                status = '已实现（整图+背景适配）'
                note = '整图入容器已批准（背景适配后无白边/锯齿）；详见底板与处理记录'
            else:
                method = '整图入容器（不可分类）'
                shape = '—'
                basis = '整图标贴入 squircle 容器（待重画）'
                status = '待重画（不可分类）'
                note = '整图完整塞入容器；需按 Bezeline 规则重画（白边/锯齿风险）'
            draw_geom = ('tile', map_box(bbox))
            approx_bw = bbox[2] - bbox[0]
            approx_bh = bbox[3] - bbox[1]
        elif mode == 'LOGO' and info.get('keyline'):
            geo = info['keyline']
            p = geo['params']
            shape = {'circle': '正圆', 'square': '方形',
                     'vertical': '竖矩形', 'horizontal': '横矩形'}[geo['shape_class']]
            method = '光学 keyline'
            bbox = tuple(geo['bbox'])
            kw, kh = geo['keyline_w'], geo['keyline_h']
            ax, ay = geo['anchor']
            ucx, ucy = geo['uniform_centroid']
            cx, cy = map_pt(ax, ay)
            anchor_text = f'({cx:.2f},{cy:.2f})'
            centroid_text = f'({ucx:.4f},{ucy:.4f})'
            geom_text = (f'bbox=({fmt_num(bbox[0])},{fmt_num(bbox[1])},{fmt_num(bbox[2])},{fmt_num(bbox[3])})'
                         f'；keyline={fmt_num(kw)}×{fmt_num(kh)}；s={geo["scale"]:.5f}')
            anchor_mode = geo['anchor_mode']
            basis = (f'光学 keyline：S={p["S"]:g}，rc={p["rc"]:.4f}，rr={p["rr"]:g}，'
                     f'k={p["k"]:g}，e0={p["e0"]:g}；{shape} keyline '
                     f'{fmt_num(kw)}×{fmt_num(kh)}px；锚点 {anchor_mode}（aspect={geo["aspect"]:.3f}）')
            safe_text = f'容器余量 {geo["clearance"]:.2f}px（guard {p["guard"]:g}）'
            special = f'光学 keyline（S={p["S"]:g},k={p["k"]:g}）；锚点 {anchor_mode}'
            status = '已实现（光学 keyline）' if not geo['limited'] else '已实现（光学 keyline，容器限制）'
            note = (f'bbox {bbox[2]-bbox[0]:g}×{bbox[3]-bbox[1]:g}；s={geo["scale"]:.5f}；'
                    f'锚点 {anchor_mode}；clearance={geo["clearance"]:.2f}px；limited={geo["limited"]}')
            cxp, cyp = to_px(cx), to_px(cy)
            if geo['shape_class'] == 'circle':
                draw_geom = ('keyline_circle', (cxp, cyp, to_px(kw / 2.0)))
            else:
                draw_geom = ('keyline_box',
                             (to_px(cx - kw / 2.0), to_px(cy - kh / 2.0),
                              to_px(cx + kw / 2.0), to_px(cy + kh / 2.0)))
            protr = ('有（记录在案；keyline 按完整 bbox 定尺，容器 guard 保护）'
                     if name in PROTRUSION else '无（整幅图案参与 keyline）')
            hug = EDGE_HUG.get(name, '无')
        elif name == 'application-x-executable':
            method = '满幅贴边裁切（容器）'
            shape = '—'
            bbox = tuple(info['bbox'])
            geom_text = f'bbox=({fmt_num(bbox[0])},{fmt_num(bbox[1])},{fmt_num(bbox[2])},{fmt_num(bbox[3])})；s=168/512'
            cx, cy = map_pt((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
            anchor_text = f'({cx:.2f},{cy:.2f})'
            basis = ('两只完整齿轮整幅映射到容器方形（贴边放大），'
                     '由 Dux squircle 硬裁切；底板保持默认 #F6F6F3；'
                     '不使用光学 keyline')
            status = '已实现（满幅贴边裁切）'
            note = ('大齿轮（空心）#3584E4 为原背景色，小齿轮（实心）#1A5FB4；'
                    '两齿轮各露约一半（大齿轮 49.6%、小齿轮 50.8%）')
            draw_geom = ('rect', map_box(bbox))
            approx_bw, approx_bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
        elif name in CENTROID_CENTER:
            method = '质心定尺'
            shape = '—'
            basis = 'alpha 加权质心（覆盖近似形状规则）'
            cx_art, cy_art = alpha_centroid(art)
            centroid_text = f'({cx_art:.4f},{cy_art:.4f})'
            cx, cy = map_pt(cx_art, cy_art)
            anchor_text = f'({cx:.2f},{cy:.2f})'
            geom_text = f'质心=({cx_art:.4f},{cy_art:.4f})'
            status = '已实现（质心覆盖）'
            draw_geom = ('centroid', (to_px(cx), to_px(cy), cx_art, cy_art))
            approx_bw = approx_bh = None
            bbox = tuple(info['bbox'])
            note = f'当前 bbox=({int(bbox[0])},{int(bbox[1])},{int(bbox[2])},{int(bbox[3])})；质心定尺，双轴'
        else:
            method = '近似形状'
            shape = SHAPES[name]
            bw, bh = info['bbox'][2] - info['bbox'][0], info['bbox'][3] - info['bbox'][1]
            approx_bw, approx_bh = bw, bh
            if shape == '正圆':
                if name in MANUAL_CIRCLES:
                    cxx, cyy, rr, basis = MANUAL_CIRCLES[name]
                else:
                    (cxx, cyy, rr), _hull = min_enclosing_circle(art)
                    basis = '最小外接圆 MEC（主轮廓，alpha>32）'
                geom_text = f'MEC=({cxx:.2f},{cyy:.2f},r={rr:.2f},d={2*rr:.2f})'
                cx, cy = map_pt(cxx, cyy)
                anchor_text = f'({cx:.2f},{cy:.2f})'
                # rr is in art pixels; convert through the SVG placement scale
                draw_geom = ('circle', (to_px(cx), to_px(cy), to_px(rr * s)))
                if name in MANUAL_CIRCLES:
                    special = special if special != '—' else '主形外接圆（人工指定）'
                if name in CIRCLE_IMPLEMENTED:
                    status = '已实现（核心正圆 + 底条贴边）' if name == 'com.baidu.NetDisk' else '已实现（主形外接圆）'
                else:
                    diff = (2 * rr / max(bw, bh) - 1.0) * 100.0
                    if abs(diff) <= 0.5:
                        status = f'已符合（当前 bbox≈MEC，差 {diff:+.1f}%）'
                    elif abs(diff) <= 3:
                        status = f'待复核（近圆，当前 bbox 差 {diff:+.1f}%）'
                    else:
                        status = f'待改定尺（当前 bbox；MEC 差 {diff:+.1f}%）'
                    note = f'当前仍按 bbox 定尺（{bw}×{bh}）；目标圆直径 {2*rr:.1f}'
            elif shape == '矩形':
                bbox = tuple(info['bbox'])
                geom_text = f'bbox=({fmt_num(bbox[0])},{fmt_num(bbox[1])},{fmt_num(bbox[2])},{fmt_num(bbox[3])})'
                cx, cy = map_pt((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
                anchor_text = f'({cx:.2f},{cy:.2f})'
                if name == 'com.tencent.wemeet':
                    basis = '矩形 bbox（明显长宽比 1.87:1）'
                elif name == 'rime-desktop':
                    basis = '矩形 bbox（长宽比 1.46:1）'
                elif name == 'wps-office2023-kprometheus':
                    basis = '矩形 bbox（长宽比 1.53:1）'
                elif name == 'io.github.koimsurai.Arke':
                    basis = '主形 bbox（矩形/文件夹直边；排除右上翅膀）'
                elif name == 'bilibili':
                    basis = '矩形 bbox（仅粉色字样；白色小电视不参与近似）'
                elif name == 'com.qq.QQ':
                    basis = '矩形 bbox（企鹅核心；去白色圆角 tile）'
                elif name == 'org.gnome.Ptyxis':
                    basis = '矩形 bbox（整画布，保留左下 >_ 构图）'
                elif name == 'no.mifi.losslesscut':
                    basis = '矩形 bbox（已排除右下阴影；主体直边）'
                elif name == 'org.gnome.Logs':
                    basis = '矩形 bbox（排除左侧放大镜柄，主体纸张/镜片）'
                elif name == 'org.gnome.TextEditor':
                    basis = '矩形 bbox（排除右侧铅笔尾部，保留文档主体）'
                elif name == 'org.gnome.tweaks':
                    basis = '矩形 bbox（仅两个开关，去原底座）'
                elif name == 'waydroid':
                    basis = '正圆近似（原版 512 排除顶部两根天线）'
                elif name in APPROVED_BBOX:
                    basis = '矩形 bbox（用户 m02920 通过：保持当前实现，不再改 MEC）'
                else:
                    basis = '矩形 bbox（主轮廓有≥2条水平/垂直直边或明显长宽比）'
                draw_geom = ('rect', map_box(bbox))
                if name == 'io.github.koimsurai.Arke':
                    status = '已实现（主形 bbox，忽略翅膀）'
                elif name == 'no.mifi.losslesscut':
                    status = '已实现（bbox 已排除阴影）'
                elif name == 'org.gnome.Ptyxis':
                    status = '已实现（整画布构图映射安全区）'
                elif name == 'bilibili':
                    status = '已实现（粉字矩形定尺）'
                elif name == 'com.qq.QQ':
                    status = '已实现（企鹅矩形定尺）'
                elif name in {'org.gnome.Logs', 'org.gnome.TextEditor', 'org.gnome.tweaks', 'quark-drive-lite-tauri'}:
                    status = '已实现（矩形定尺）'
                elif name == 'motrix':
                    status = '已实现（核心矩形定尺 + 紫色 squircle 重绘）'
                elif name in APPROVED_BBOX:
                    status = '已定稿（当前 bbox 定尺）'
                else:
                    status = '已符合（当前 bbox 定尺）'
                note = f'当前 bbox {bw}×{bh}；目标矩形 bbox {bbox[2]-bbox[0]:g}×{bbox[3]-bbox[1]:g}'
                if name in APPROVED_BBOX:
                    note += '；用户 m02920 确认通过，保持当前 bbox 定尺'
            elif shape == '梯形':
                xL, yLt, yLb, xR, yRt, yRb = TRAPEZOIDS[name]
                bbox = tuple(info['bbox'])
                geom_text = (f'梯形: 左竖x={fmt_num(xL)} y={fmt_num(yLt)}..{fmt_num(yLb)}；'
                             f'右竖x={fmt_num(xR)} y={fmt_num(yRt)}..{fmt_num(yRb)}；'
                             f'bbox=({fmt_num(bbox[0])},{fmt_num(bbox[1])},{fmt_num(bbox[2])},{fmt_num(bbox[3])})')
                cx, cy = map_pt((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
                anchor_text = f'({cx:.2f},{cy:.2f})'
                basis = '梯形近似（两条纵向平行边：左短右长；含鼻子）'
                pts = [map_pt(xL, yLt), map_pt(xR, yRt), map_pt(xR, yRb), map_pt(xL, yLb)]
                draw_geom = ('trapezoid', tuple(to_px(v) for p in pts for v in p))
                special = special if special != '—' else '梯形定尺（两条纵向平行边）'
                status = '已实现（梯形定尺）' if name == 'gimp' else '待确认梯形参数'
                note = f'当前 bbox {bw}×{bh}；梯形 bbox {bbox[2]-bbox[0]:g}×{bbox[3]-bbox[1]:g}'
            else:
                raise RuntimeError(f'unknown shape {shape!r} for {name}')

        if name in NOTE_EXTRA and method != '光学 keyline':
            note = (note + '；' if note else '') + NOTE_EXTRA[name]

        # ---- draw trace ----
        base = Image.open(bases[name]).convert('RGBA')
        canvas = Image.new('RGB', (RENDER, RENDER), (255, 255, 255))
        canvas.paste(base, (0, 0), base)
        canvas_full = Image.new('RGB', (RENDER, RENDER + FOOTER_H), (255, 255, 255))
        canvas_full.paste(canvas, (0, 0))
        d = ImageDraw.Draw(canvas_full)
        shape_font = font(20, 600)
        if draw_geom:
            kind, data = draw_geom
            if kind == 'rect':
                d.rectangle(data, outline=(229, 72, 77), width=5)
                tag(d, (data[0] + 8, data[1] + 8), '矩形 bbox', (229, 72, 77), shape_font)
            elif kind == 'rect_visual':
                box, (vx, vy) = data
                d.rectangle(box, outline=(229, 72, 77), width=5)
                tag(d, (box[0] + 8, box[1] + 8), '矩形 bbox', (229, 72, 77), shape_font)
                draw_cross(d, to_px(vx), to_px(vy), (0, 163, 92), 44, 6, 'VISUAL_CENTER', shape_font)
            elif kind == 'trapezoid':
                pts = [(data[0], data[1]), (data[2], data[3]), (data[4], data[5]), (data[6], data[7])]
                d.line(pts + [pts[0]], fill=(138, 43, 226), width=5)
                tag(d, (pts[0][0] + 8, min(data[1], data[3]) + 8), '梯形近似', (138, 43, 226), shape_font)
            elif kind == 'circle':
                cx, cy, rr = data
                d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(30, 111, 255), width=5)
                # small centre cross
                d.line([(cx - 22, cy), (cx + 22, cy)], fill=(30, 111, 255), width=4)
                d.line([(cx, cy - 22), (cx, cy + 22)], fill=(30, 111, 255), width=4)
                tag(d, (cx - rr + 8, cy - rr + 8), '正圆 MEC', (30, 111, 255), shape_font)
            elif kind == 'centroid':
                cx, cy, ax, ay = data
                draw_cross(d, cx, cy, (192, 33, 154), 50, 7,
                           f'质心 ({ax:.2f},{ay:.2f}) art', shape_font)
            elif kind == 'keyline_box':
                x0, y0, x1, y1 = data
                d.rectangle(data, outline=(0, 120, 215), width=4)
                tag(d, (x0 + 8, y0 + 8), 'keyline 框', (0, 120, 215), shape_font)
                draw_cross(d, (x0 + x1) / 2, (y0 + y1) / 2, (192, 33, 154), 36, 5,
                           f'锚点 {geo["anchor_mode"]}', shape_font)
            elif kind == 'keyline_circle':
                cxp, cyp, rr = data
                d.ellipse([cxp - rr, cyp - rr, cxp + rr, cyp + rr],
                          outline=(0, 120, 215), width=4)
                tag(d, (cxp - rr + 8, cyp - rr + 8), 'keyline 圆', (0, 120, 215), shape_font)
                draw_cross(d, cxp, cyp, (192, 33, 154), 36, 5,
                           f'锚点 {geo["anchor_mode"]}', shape_font)
            elif kind == 'tile':
                draw_dashed_rect(d, data, (130, 130, 130), 4)
                tile_label = ('搁置（待重新设计）' if name in SHELVED else
                              '整图入容器（已批准·背景适配）' if name in TILE_APPROVED else
                              '整图入容器（不可分类）')
                tag(d, (data[0] + 8, data[1] + 8), tile_label, (130, 130, 130), shape_font)

        # ---- footer ----
        y = RENDER + 8
        l1 = f'{name}  ·  ' + (f'近似形状 {shape}' if method == '近似形状' else method + (f'  ·  近似形状 {shape}' if shape != '—' else ''))
        fit_text(d, (14, y), l1, RENDER - 28, 19, (20, 20, 20), 600)
        y += 31
        l2 = f'参数(art px): {geom_text}' + (f'  ·  锚点(画布px): {anchor_text}' if anchor_text else '')
        fit_text(d, (14, y), l2, RENDER - 28, 17, (40, 40, 40), 500)
        y += 28
        l3 = f'突出部/裁切: {protr}'
        fit_text(d, (14, y), l3, RENDER - 28, 17, (40, 40, 40), 500)
        y += 28
        l4 = f'贴边部件: {hug}  ·  状态: {status}'
        fit_text(d, (14, y), l4, RENDER - 28, 17, (40, 40, 40), 500)
        y += 28
        l5 = f'质心(art px): {centroid_text}  ·  其他: {special}'
        fit_text(d, (14, y), l5, RENDER - 28, 16, (90, 40, 120), 500)
        y += 26
        swap_disp = '是' if name in SWAP else ('—' if mode == 'TILE' else '否')
        mod_disp = MODIFIED.get(name, '—' if mode == 'TILE' else '否')
        l6 = f'安全区: {safe_text}  ·  交换图案/背景色: {swap_disp}  ·  图案修改/局部使用: {mod_disp}'
        fit_text(d, (14, y), l6, RENDER - 28, 16, (30, 90, 40), 500)
        y += 26
        if process_text:
            pf = font(14, 500)
            for i, line in enumerate(wrap_text(d, f'处理记录: {process_text}', pf, RENDER - 28)):
                d.text((14, y + i * 19), line, fill=(60, 60, 60), font=pf)

        out_png = TRACE / f'{trace_stem(name)}.png'
        canvas_full.save(out_png, optimize=True)

        rows.append({
            '图标ID': name,
            '源文件': repo_links.get(name, '—'),
            '模式': mode,
            '原版来源': source_text,
            '素材类型': source_materials.material_type(name),
            '原图尺寸': source_materials.material_size_text(name),
            '图案复杂度': source_materials.complexity_text(name),
            '底板/背景': plate_text,
            '是否交换图案与背景颜色': swap_text,
            '图案修改/局部使用': modified_text,
            '图案处理记录': process_text,
            '安全区_画布px': safe_text,
            '定尺方式': method,
            '近似形状': shape,
            '近似依据': basis,
            '定尺参数_art_px': geom_text,
            '近似锚点_画布px': anchor_text,
            '质心_art_px': centroid_text,
            '突出部/裁切': protr,
            '贴边部件': hug,
            '其他定位/定尺覆盖': special,
            '状态': status,
            '定尺图': f'traces/{trace_stem(name)}.png',
            '备注': note,
        })

    fieldnames = ['图标ID', '源文件', '模式', '原版来源', '素材类型', '原图尺寸', '图案复杂度',
                  '底板/背景', '是否交换图案与背景颜色',
                  '图案修改/局部使用', '图案处理记录', '安全区_画布px',
                  '定尺方式', '近似形状', '近似依据', '定尺参数_art_px',
                  '近似锚点_画布px', '质心_art_px', '突出部/裁切', '贴边部件',
                  '其他定位/定尺覆盖', '状态', '定尺图', '备注']
    csv_path = OUT / 'processing.csv'
    with csv_path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

    # summary counts
    from collections import Counter
    print('wrote', csv_path, 'rows', len(rows))
    print('shape counts:', Counter(r['近似形状'] for r in rows))
    print('method counts:', Counter(r['定尺方式'] for r in rows))
    print('status counts:', Counter(r['状态'] for r in rows))
    print('trace pngs:', len(list(TRACE.glob('*.png'))))


if __name__ == '__main__':
    main()
