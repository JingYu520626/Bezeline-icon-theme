#!/usr/bin/env python3
import base64, json, pathlib, re, math, os
from PIL import Image
import numpy as np

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
ROOT = pathlib.Path(os.environ.get('BEZELINE_WORK', REPO_ROOT.parent / 'Bezeline-work'))
SRC = ROOT / 'source_png'
ART = ROOT / 'art_png'
OUT = ROOT / 'theme' / 'apps' / 'scalable'
OUT.mkdir(parents=True, exist_ok=True)

# ---- Bezeline fixed container spec ----
CANVAS = 192.0
TX, TY = 12.0, 11.9058
PLATE = 168.006
SCALE = PLATE / 64.0
CX = CY = 96.0
SAFE = 126.0
BG = '#F6F6F3'
SHADOW = 0.10
SHADOW_BLUR = 6.0
SHADOW_DY = 2.0
BG_BOTTOM_SHADE = 0.06
TOP_GRADIENT = 1.0
BEZEL_W = 2.0
BEZEL_T = 0.0
BEZEL_U = 0.15
BEZEL_L = 16.0
BEZEL_K = 1.0

dux_svg = (ROOT / 'reference/assets/corners/dux/squircle.svg').read_text()
dux_d = re.search(r'<path\s+d="([^"]+)"', dux_svg).group(1)
TRANS = f'translate({TX} {TY}) scale({SCALE:.8f})'
PLATE_PATH = f'<path d="{dux_d}" transform="{TRANS}"/>'
CLIP = f'<clipPath id="plateClip">{PLATE_PATH}</clipPath>'
SHADOW_EL = f'<g filter="url(#shadowFilter)"><path d="{dux_d}" transform="{TRANS}" fill="#000000"/></g>'

# --- review-1 custom art & rules ---
ART_OVERRIDE = {
    'animeko': ART/'animeko.png',
    'no.mifi.losslesscut': ART/'no.mifi.losslesscut.png',
    'bilibili': ART/'bilibili.png',
    'com.github.marktext.marktext': ART/'com.github.marktext.marktext.png',
    'net.xmind.XMind': ART/'net.xmind.XMind.png',
    'org.audacityteam.Audacity': ART/'org.audacityteam.Audacity.png',
    'krita': ART/'krita.png',
    'com.tencent.wemeet': ART/'com.tencent.wemeet.png',
    'clash-verge': ART/'clash-verge.png',
    'net.davidotek.pupgui2': ART/'net.davidotek.pupgui2.png',
    'com.ovital.map': ART/'com.ovital.map.png',
    'io.github.flattool.Warehouse': ART/'io.github.flattool.Warehouse.png',
    'linglong-store': ART/'linglong-store.png',
    'deepseek-harness': ART/'deepseek-harness.png',
    'rime-desktop': ART/'rime-desktop.png',
    'com.tencent.WeChat': ART/'com.tencent.WeChat.png',
    'org.gnome.Settings': ART/'org.gnome.Settings.png',
    'org.gnome.Software': ART/'org.gnome.Software.png',
    'org.gnome.Ptyxis': ART/'org.gnome.Ptyxis.png',
    'steam': ART/'steam.png',
    'co.hyprlab.Hylki': ART/'co.hyprlab.Hylki.png',
    'com.qq.QQ': ART/'com.qq.QQ.png',
    'kelivo': ART/'kelivo.png',
    'quark-drive-lite-tauri': ART/'quark-drive-lite-tauri.png',
    'rustdesk': ART/'rustdesk.png',
    'todesk': ART/'todesk.png',
    'waydroid': ART/'waydroid.png',
    'com.obsproject.Studio': ART/'com.obsproject.Studio.png',
    'io.github.jingyu520626.HustNetworkAuth': ART/'io.github.jingyu520626.HustNetworkAuth.png',
    'BakaXL': ART/'BakaXL.png',
    'io.github.troyeguo.koodo-reader': ART/'io.github.troyeguo.koodo-reader.png',
    'org.gnome.tweaks': ART/'org.gnome.tweaks.png',
    'motrix': ART/'motrix.png',
    'com.baidu.NetDisk': ART/'com.baidu.NetDisk.png',
}
MODE_OVERRIDE = {
    'animeko':'LOGO','no.mifi.losslesscut':'LOGO','bilibili':'LOGO','org.gnome.Calculator':'LOGO',
    'com.github.marktext.marktext':'LOGO','net.xmind.XMind':'LOGO','SPlayer-Next':'LOGO',
    'org.audacityteam.Audacity':'LOGO','krita':'LOGO','com.mattjakeman.ExtensionManager':'LOGO',
    'deepseek-harness':'LOGO','com.tencent.wemeet':'LOGO','clash-verge':'LOGO',
    'net.davidotek.pupgui2':'LOGO','com.ovital.map':'LOGO','io.github.koimsurai.Arke':'LOGO',
    'org.gnome.SystemMonitor':'LOGO','rime-desktop':'LOGO','io.github.flattool.Warehouse':'LOGO',
    'linglong-store':'LOGO','com.tencent.WeChat':'LOGO',
    'org.gnome.Settings':'LOGO',
    'org.gnome.Software':'LOGO',
    'org.gnome.Ptyxis':'LOGO',
    'io.github.celluloid_player.Celluloid':'LOGO',
    'steam':'LOGO',
    'co.hyprlab.Hylki':'LOGO',
    'com.qq.QQ':'LOGO',
    'kelivo':'LOGO',
    'quark-drive-lite-tauri':'LOGO',
    'rustdesk':'LOGO',
    'todesk':'LOGO',
    'waydroid':'LOGO',
    'libreoffice-writer':'LOGO',
    'org.gnome.Calendar':'LOGO',
    'org.gnome.Characters':'LOGO',
    'org.gnome.Contacts':'LOGO',
    'org.gnome.Nautilus':'LOGO',
    'org.gnome.SimpleScan':'LOGO',
    'org.gnome.font-viewer':'LOGO',
    'org.gnome.gthumb':'LOGO',
    'org.gnome.tweaks':'LOGO',
    'motrix':'LOGO',
    'com.baidu.NetDisk':'LOGO',
    'com.obsproject.Studio':'LOGO',
    'org.gnome.Logs':'LOGO',
    'org.gnome.TextEditor':'LOGO',
    # 经审核的整图入容器：保留原布局，背景由 art 铺满/容器裁剪
    'io.github.jingyu520626.HustNetworkAuth':'TILE',
    'BakaXL':'TILE',
    'io.github.troyeguo.koodo-reader':'TILE',
}
BBOX_OVERRIDE = {
    'animeko': (45,45,211,211),
    'SPlayer-Next': (16,33,239,256),
    # Arke: rectangle of the folder body; right edge hugs the folder at x=221, wing stays out
    'io.github.koimsurai.Arke': (8,52,221,239),
    'no.mifi.losslesscut': (96,109,416,403),
    'net.xmind.XMind': (101,101,411,412),
    # Clash classic grey cat: 1024px art, bbox 560x544, bbox centre (512,512)
    'clash-verge': (232,240,792,784),
    # Krita: 按主圆而非整幅图近似——画笔伸出圆外，不参与居中/缩放；主圆 r=200@512 居中 (256,256)
    'krita': (56,56,456,456),
    # Ptyxis: art 是一张 512 透明画布，>_ 已画在左下角，整张画布映射到安全区
    'org.gnome.Ptyxis': (0,0,512,512),
    # Steam: 仅以两圆+连杆组合作为安全区定尺单位（不含左杆）；左杆冲出安全区并裁到容器左缘
    # Steam: 主形为两圆+斜连杆，无两条完全水平/垂直直边 → 按 §2.1 用排除左杆后的主形最小外接圆
    # 圆心 (534, 527.5)、半径 392.992684（两圆外缘最远点 (251,800)/(817,255) 定径），换成正方形 bbox；
    # 左杆的圆头端盖已在 extract_review_arts.py 中去掉并沿两条直边向左延长（允许的图案修改），
    # 容器左边框因此切在杆的两条平行直边之间，主圆中心保持在 (96,96)。
    'steam': (141.0073155897174, 134.50731558971742, 926.9926844102826, 920.4926844102826),
    # Bilibili: 仅粉色字定尺（矩形），白电视图案不参与近似
    'bilibili': (0,210,853,590),
    # Ovital: outer circle MEC excluding the top-right dot/horn: c=(127.726,129.414), r=113.651
    'com.ovital.map': (14.074,15.763,241.377,243.066),
    # QQ: penguin core bbox (rect), white tile removed
    'com.qq.QQ': (54,41,201,216),
    # Firefox: circle following the complete lower arc, fox tail excluded: c=(127.61,129.58), r=111.71
    'firefox': (15.9,17.87,239.32,241.29),
    # Kelivo: core logo MEC (white tile removed): c=(128.969,128.792), r=79.552
    'kelivo': (49.417,49.240,208.521,208.344),
    # ProtonUP: core logo MEC after dropping the white disc: c=(127.5,127.5), r=82.623
    'net.davidotek.pupgui2': (44.877,44.877,210.123,210.123),
    # Lutris: circle excluding the protruding head at top-right: c=(127.57,127.16), r=123.2
    'net.lutris.Lutris': (4.37,3.96,250.77,250.36),
    # RustDesk: core ring MEC: c=(127.5,127.5), r=104.53
    'rustdesk': (22.970,22.970,232.030,232.030),
    # ToDesk: core overlap MEC: c=(135.381,110.092), r=105.422
    'todesk': (29.959,4.670,240.803,215.514),
    # Waydroid: original 512px icon; circle excluding the two antennae: c=(255.51,276.76), r=235.23
    'waydroid': (20.28,41.54,490.73,511.99),
    # GIMP: 采用梯形近似（左竖 x=0 y=65..200；右竖 x=256 y=8..240；含鼻子；bbox 256×232）
    'gimp': (0,8,256,240),
    # OBS: 去掉自带白边后的圆形主体 bbox (r=104.5)
    'com.obsproject.Studio': (24,24,232,232),
    # Hust Network Auth: 512 art，原图 tile 区间(16..496)映射到容器（白波纹贴底边），下方为贴边部件
    'io.github.jingyu520626.HustNetworkAuth': (16,16,496,496),
    # BakaXL / Koodo: 背景已铺满成 256 方形 art，保持旧 bbox 让原图案布局不变、容器裁切圆角
    'BakaXL': (13,13,243,243),
    'io.github.troyeguo.koodo-reader': (13,13,243,243),
    # GNOME Logs: 矩形 bbox 排除左侧放大镜柄（纸张/镜片主体 x24..232, y16..232）
    'org.gnome.Logs': (24,16,232,232),
    # GNOME TextEditor: 排除右侧笔尾（笔帽），保留文档主体 x40..216
    'org.gnome.TextEditor': (40,15,216,240),
    # GNOME Tweaks: 去掉原底座后两个开关的 bbox
    'org.gnome.tweaks': (136,96,376,384),
    # Motrix: core white drive only (outer purple sleeve is redrawn as a squircle layer)
    'motrix': (49,49,207,207),
    # Baidu Netdisk: cloud core MEC c=(451.5,481.408), r=387.950 @891x937; bar excluded from sizing
    'com.baidu.NetDisk': (63.549921,93.457992,839.450079,869.358151),
}
# per-icon safe zone (max side of the pattern inside the 192 canvas), default SAFE=126
SAFE_OVERRIDE = {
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
    'com.baidu.NetDisk': 126.0,
}
# asymmetric marks: anchor point in 512px art coords placed at canvas centre
# org.gnome.Software: 视觉重心 = bbox 中心 (248, 275) 与面积质心 (264.94, 270.18)
# 的折中（λ=0.5 水平，垂直取 bbox 中心）
VISUAL_CENTER = {'org.gnome.Software': (256.47112979545923, 275.0)}
# alpha 加权视觉重心自动计算后放到画布中心（整幅图案含突出，不按方近似）
CENTROID_CENTER = {'com.mattjakeman.ExtensionManager', 'com.github.marktext.marktext', 'deepseek-harness'}
# fit the whole pattern inside the SAFE box (edges reach safe zone, bbox may be off-centre)
SAFE_FIT = {'org.gnome.Software'}
# ExtensionManager 已推翻“按方近似”：整幅图案按默认 126 安全区定尺、alpha 质心居中
CONTAIN_FIT = set()
PLATE_OVERRIDE = {
    'org.gnome.Boxes': ('#5E81AC', 0.18),
    'com.github.marktext.marktext': ('#1A1A1A', 0.0),
    'bilibili': ('#FFFFFF', 1.0),
    'co.hyprlab.Hylki': ('#005BFF', 0.18),
    'io.github.jingyu520626.HustNetworkAuth': ('#1E4DB5', 0.18),
    # WPS 4 件整体保留原布局，仅用各自主色填底板，消除 clip 抗锯齿与白底的 1px 浅缝
    'wps-office2023-etmain': ('#069E61', 0.0),
    'wps-office2023-pdfmain': ('#EB2F3B', 0.0),
    'wps-office2023-wppmain': ('#F5670F', 0.0),
    'wps-office2023-wpsmain': ('#1D70F5', 0.0),
}
GRADIENT_PLATE_OVERRIDE = {
    'linglong-store': dict(x1='0',y1='0',x2='1',y2='1',stops=[(0,'#0B6BFF',1),(.55,'#025BFF',1),(1,'#0044E0',1)]),
    # BakaXL / Koodo: 背景已铺满方形 art，用从原图取样的渐变色填底板，消除边界抗锯齿浅缝
    'BakaXL': dict(x1='0',y1='0',x2='1',y2='1',stops=[(0,'#2DB6EC',1),(1,'#0E61A7',1)]),
    'io.github.troyeguo.koodo-reader': dict(x1='0',y1='0',x2='1',y2='1',stops=[(0,'#484848',1),(1,'#1E1E1E',1)]),
    # Ptyxis: 从原图屏幕渐变取色（screen gradient #3d3846 -> #241f31）
    'org.gnome.Ptyxis': dict(x1='0',y1='0',x2='0',y2='1',stops=[(0,'#3d3846',1),(1,'#241f31',1)]),
}
SYMLINK_ALIASES = {'deepseek-harness-desktop':'deepseek-harness.svg'}
# extra canvas translation (canvas px) after normal centring; used to put edge-hugging parts on the container edge
CANVAS_OFFSET = {'com.baidu.NetDisk': (0.0, 10.015503)}
FORCE_MODE = {'lutris_ubisoft-connect':'LOGO'}

MOTRIX_PURPLE_GRAD = '<linearGradient id="motrixPurple" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#CD9FDE"/><stop offset="0.5" stop-color="#BB93DC"/><stop offset="0.72" stop-color="#7666CA"/><stop offset="1" stop-color="#5459C2"/></linearGradient>'

def make_defs(plate_bg='#F6F6F3', top_grad=TOP_GRADIENT, mid=0.35, grad=None):
    if grad:
        stops = ''.join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o,c,a in grad['stops'])
        bg_grad = (f'<linearGradient id="bgGrad" gradientUnits="objectBoundingBox" '
                   f'x1="{grad.get("x1","0")}" y1="{grad.get("y1","0")}" x2="{grad.get("x2","0")}" y2="{grad.get("y2","1")}">{stops}</linearGradient>')
    else:
        bg_grad = f'''<linearGradient id="bgGrad" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#ffffff" stop-opacity="{top_grad}"/>
<stop offset="{mid}" stop-color="#ffffff" stop-opacity="0"/>
<stop offset="{1-mid}" stop-color="#000000" stop-opacity="0"/>
<stop offset="1" stop-color="#000000" stop-opacity="{BG_BOTTOM_SHADE}"/>
</linearGradient>'''
    return f'''<defs>
{CLIP}
{bg_grad}
<linearGradient id="bezelGrad" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#ffffff" stop-opacity="{BEZEL_T}"/>
<stop offset="{BEZEL_L/100:.4f}" stop-color="#ffffff" stop-opacity="0"/>
<stop offset="{1-BEZEL_L/100:.4f}" stop-color="#000000" stop-opacity="0"/>
<stop offset="1" stop-color="#000000" stop-opacity="{BEZEL_U}"/>
</linearGradient>
<filter id="shadowFilter" x="-60%" y="-60%" width="220%" height="240%">
<feGaussianBlur in="SourceAlpha" stdDeviation="{SHADOW_BLUR}"/>
<feOffset dx="0" dy="{SHADOW_DY}" result="off"/>
<feFlood flood-color="#000000" flood-opacity="{SHADOW}"/>
<feComposite in2="off" operator="in"/>
</filter>
<filter id="bezelBlur" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="{BEZEL_K}"/></filter>
</defs>'''

BEZEL = f'<g clip-path="url(#plateClip)"><g filter="url(#bezelBlur)"><path d="{dux_d}" transform="{TRANS}" fill="none" stroke="url(#bezelGrad)" stroke-width="{BEZEL_W*2:.3f}"/></g></g>'

def classify(name, im):
    a = np.asarray(im.convert('RGBA'))[:,:,3] / 255.0
    ys, xs = np.where(a > 0.05)
    if len(xs) == 0:
        return (MODE_OVERRIDE.get(name, FORCE_MODE.get(name, 'LOGO'))), (0,0,im.width,im.height)
    bx0,bx1,by0,by1 = int(xs.min()),int(xs.max()),int(ys.min()),int(ys.max())
    if name in MODE_OVERRIDE:
        return MODE_OVERRIDE[name], (bx0,by0,bx1+1,by1+1)
    if name in FORCE_MODE:
        return FORCE_MODE[name], (bx0,by0,bx1+1,by1+1)
    x0,x1,y0,y1 = bx0,bx1,by0,by1
    sub = a[y0:y1+1, x0:x1+1]; H,W = sub.shape
    def m(arr): return float(arr.mean()) if arr.size else 0.0
    top = m(sub[max(1,int(H*.04)), int(W*.2):int(W*.8)])
    bot = m(sub[min(H-2,int(H*.96)), int(W*.2):int(W*.8)])
    left = m(sub[int(H*.2):int(H*.8), max(1,int(W*.04))])
    right = m(sub[int(H*.2):int(H*.8), min(W-2,int(W*.96))])
    center = m(sub[int(H*.25):int(H*.75), int(W*.25):int(W*.75)])
    typ = 'TILE' if min(top,bot,left,right) > 0.80 and center > 0.80 else 'LOGO'
    return typ, (x0,y0,x1+1,y1+1)

def get_full_alpha_bbox(im):
    a = np.asarray(im.convert('RGBA'))[:,:,3]
    ys,xs = np.where(a>8)
    if len(xs)==0: return (0,0,im.width,im.height)
    return (int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1))

def make_icon(name, im, mode, bbox):
    art_path = ART_OVERRIDE.get(name, SRC/f'{name}.png')
    art_im = Image.open(art_path).convert('RGBA')
    b64 = base64.b64encode(art_path.read_bytes()).decode()
    grad = GRADIENT_PLATE_OVERRIDE.get(name)
    if grad:
        plate_bg = '#F6F6F3'; top_grad = TOP_GRADIENT; mid=0.35
    elif name in PLATE_OVERRIDE:
        plate_bg, top_grad = PLATE_OVERRIDE[name]; mid=0.50
    else:
        plate_bg = BG; top_grad = TOP_GRADIENT; mid=0.35
    defs = make_defs(plate_bg, top_grad, mid, grad)
    if name == 'motrix':
        motrix_defs = (MOTRIX_PURPLE_GRAD +
            f'<clipPath id="motrixPurpleClip"><path d="{dux_d}" '
            f'transform="translate(96 96) scale(0.921875) translate(-96 -96) {TRANS}"/></clipPath>'
            '<filter id="motrixCoreShadow" x="-15%" y="-15%" width="130%" height="130%">'
            '<feGaussianBlur in="SourceAlpha" stdDeviation="1.6" result="b"/>'
            '<feOffset in="b" dy="1.2" result="o"/>'
            '<feFlood flood-color="#2B1E5E" flood-opacity="0.38" result="f"/>'
            '<feComposite in="f" in2="o" operator="in" result="s"/>'
            '<feMerge><feMergeNode in="s"/><feMergeNode in="SourceGraphic"/></feMerge></filter>')
        defs = defs.replace('</defs>', motrix_defs + '</defs>')
    if grad:
        base_bg = f'<path d="{dux_d}" transform="{TRANS}" fill="url(#bgGrad)"/>'
    else:
        base_bg = f'<path d="{dux_d}" transform="{TRANS}" fill="{plate_bg}"/><path d="{dux_d}" transform="{TRANS}" fill="url(#bgGrad)"/>'
    x0,y0,x1,y1 = bbox
    bw, bh = x1-x0, y1-y0
    cx, cy = (x0+x1)/2.0, (y0+y1)/2.0
    if name in VISUAL_CENTER:
        cx, cy = VISUAL_CENTER[name]
    if name in CENTROID_CENTER:
        arr = np.asarray(art_im, dtype=float)
        aa = arr[:,:,3] / 255.0
        ysg, xsg = np.mgrid[0:aa.shape[0], 0:aa.shape[1]]
        wsum = aa.sum()
        if wsum > 0:
            cx = float((xsg * aa).sum() / wsum)
            cy = float((ysg * aa).sum() / wsum)
    if mode == 'TILE':
        s = PLATE / max(bw, bh)
    else:
        s = SAFE_OVERRIDE.get(name, SAFE) / max(bw, bh)
        if name in SAFE_FIT:
            fx0,fy0,fx1,fy1 = get_full_alpha_bbox(art_im)
            ext = max(cx-fx0, fx1-cx, cy-fy0, fy1-cy)
            s = min(s, (SAFE_OVERRIDE.get(name, SAFE)/2)/ext)
        if name in CONTAIN_FIT:
            fx0,fy0,fx1,fy1 = get_full_alpha_bbox(art_im)
            ext = max(cx-fx0, fx1-cx, cy-fy0, fy1-cy)
            s = min(s, (PLATE/2 - 1.5)/ext)
    iw = art_im.width * s
    ih = art_im.height * s
    ix = CX - cx * s
    iy = CY - cy * s
    ox, oy = CANVAS_OFFSET.get(name, (0.0, 0.0))
    ix += ox; iy += oy
    art_filter = ' filter="url(#motrixCoreShadow)"' if name == 'motrix' else ''
    art = f'<g clip-path="url(#plateClip)"><image{art_filter} x="{ix:.4f}" y="{iy:.4f}" width="{iw:.4f}" height="{ih:.4f}" preserveAspectRatio="xMidYMid meet" xlink:href="data:image/png;base64,{b64}"/></g>'
    body = f'{art}{BEZEL}' if mode == 'TILE' else f'{BEZEL}{art}'
    extra_bg = ''
    if name == 'motrix':
        purple_tf = f'transform="translate(96 96) scale(0.921875) translate(-96 -96) {TRANS}"'
        line_tf = f'transform="translate(96 96) scale(0.8672) translate(-96 -96) {TRANS}"'
        extra_bg = (f'<g clip-path="url(#plateClip)">'
                    f'<path d="{dux_d}" {purple_tf} fill="url(#motrixPurple)"/>'
                    # 原版边框纹理：外缘浅紫带（宽约 4.6px@192）+ 内侧深紫线（约 4.59px inset）
                    f'<path d="{dux_d}" {purple_tf} fill="none" stroke="#F8ECFF" stroke-opacity="0.06" stroke-width="9.2" clip-path="url(#motrixPurpleClip)"/>'
                    f'<path d="{dux_d}" {line_tf} fill="none" stroke="#9C74C6" stroke-opacity="0.72" stroke-width="0.7"/>'
                    f'</g>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="192" height="192" viewBox="0 0 192 192">
{defs}
{SHADOW_EL}
{base_bg}
{extra_bg}
{body}
</svg>'''

def main():
    data = json.loads((ROOT/'sources.json').read_text())
    meta = {}
    for name in sorted(data):
        if name in SYMLINK_ALIASES:
            continue
        art_path = ART_OVERRIDE.get(name, SRC/f'{name}.png')
        im = Image.open(art_path).convert('RGBA')
        if name in BBOX_OVERRIDE:
            mode = MODE_OVERRIDE.get(name, FORCE_MODE.get(name, 'LOGO'))
            bbox = BBOX_OVERRIDE[name]
        else:
            mode, bbox = classify(name, im)
        svg = make_icon(name, im, mode, bbox)
        (OUT/f'{name}.svg').write_text(svg)
        meta[name] = {'mode': mode, 'bbox': bbox, 'source': data[name].get('src'), 'art': str(art_path) if name in ART_OVERRIDE else None}
    for alias,target in SYMLINK_ALIASES.items():
        lp = OUT/f'{alias}.svg'
        if lp.exists() or lp.is_symlink(): lp.unlink()
        lp.symlink_to(target)
        meta[alias] = {'mode':'ALIAS','target':target,'source':data.get(alias,{}).get('src')}
    (ROOT/'build_meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2))
    print('generated', len(meta), 'aliases', list(SYMLINK_ALIASES), 'TILE', sum(1 for v in meta.values() if v['mode']=='TILE'), 'LOGO', sum(1 for v in meta.values() if v['mode']=='LOGO'))

if __name__ == '__main__':
    main()
