#!/usr/bin/env python3
import re, base64, pathlib, subprocess, math, json, tempfile, sys
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
from collections import deque

import os
REPO_ROOT=pathlib.Path(__file__).resolve().parent.parent
ROOT=pathlib.Path(os.environ.get('BEZELINE_WORK', REPO_ROOT.parent / 'Bezeline-work'))
SRC=ROOT/'source_png'
ART=ROOT/'art_png'; ART.mkdir(exist_ok=True)
RENDER=str(REPO_ROOT/'tools'/'render_svg.py')

def load(n): return Image.open(SRC/f'{n}.png').convert('RGBA')
def save(n,im): im.save(ART/f'{n}.png')
def bbox_alpha(im,minv=8):
    a=np.asarray(im.convert('RGBA'))[:,:,3]
    ys,xs=np.where(a>minv)
    return (int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)) if len(xs) else (0,0,im.width,im.height)
def render_svg(text, name, size=512):
    p=ROOT/f'{name}.svg'; out=ART/f'{name}.png'
    p.write_text(text)
    subprocess.run(['python3',RENDER,str(p),str(out),str(size)],check=True)
    return out

# animeko: circular mask around central mark
im=load('animeko'); w,h=im.size
C=(128.0,128.0); rad=83.0
ss=4
mask=Image.new('L',(w*ss,h*ss),0); d=ImageDraw.Draw(mask)
d.ellipse(((C[0]-rad)*ss,(C[1]-rad)*ss,(C[0]+rad)*ss,(C[1]+rad)*ss),fill=255)
mask=mask.resize((w,h),Image.LANCZOS)
arr=np.asarray(im).copy(); arr[:,:,3]=(np.asarray(mask).astype(np.float32)/255.0*arr[:,:,3]).astype(np.uint8)
save('animeko',Image.fromarray(arr,'RGBA'))

# losslesscut: remove circle background, keep diagonal shadow and clapperboard;
# extend the shadow past the original circular clip to the art canvas corners so
# the Bezeline container (not the old circle) is what clips it; recolor the
# original blue #3387B5 shadow to translucent neutral gray for the light plate
svgp=pathlib.Path('/var/lib/flatpak/exports/share/icons/hicolor/scalable/apps/no.mifi.losslesscut.svg')
s0=svgp.read_text(errors='ignore')
s0=re.sub(r'<circle[^>]*fill:#14B0BF[^>]*/>','',s0)
# The upper-right shadow boundary is the original 45-degree ray from the
# clapperboard's top-right corner (401.833,109.86) through (509.138,217.928);
# keep extending it down-right to the right canvas edge (512,220.81), NOT up
# toward the top-right corner, which would invert the shadow direction.
shadow_bleed=('M512,220.81 L401.833,109.86 L96.691,163.666 l8.771,49.731 l2.463,-0.435 '
              'l0.077,0.435 h-2.54 v168.397 c0,6.38 3.036,12.032 7.67,15.77 '
              'c0.916,1.137 112.067,112.067 112.579,112.579 L512,522 Z')
s0=re.sub(r'(<path style="fill:#3387B5;" d=")[^"]+(")',
          lambda m: m.group(1)+shadow_bleed+m.group(2), s0, count=1, flags=re.S)
s=s0.replace('fill:#3387B5;','fill:#000000;fill-opacity:0.12')
# full art with shadow
render_svg(s,'llc_render',512)
# clapperboard only (remove #3387B5 shadow path) for approximation bbox
s2=re.sub(r'<path style="fill:#3387B5;"[^>]*/>','',s0,flags=re.S)
render_svg(s2,'llc_core',512)
im=Image.open(ART/'llc_render.png').convert('RGBA'); save('no.mifi.losslesscut',im)
core=Image.open(ART/'llc_core.png').convert('RGBA'); print('losslesscut core bbox',bbox_alpha(core))

# bilibili: flatten the TV art on white inside its silhouette so the container
# gradient never shows through the screen / translucent TV body
bili=Image.open(ROOT/'raw_inputs'/'bili_img2.png').convert('RGBA')
ba=np.asarray(bili).astype(np.float64)
mask_img=Image.fromarray(np.where(ba[...,3]>8,255,0).astype(np.uint8),'L').copy()
mw,mh=mask_img.size
for sx,sy in [(x,0) for x in range(mw)]+[(x,mh-1) for x in range(mw)]+[(0,y) for y in range(mh)]+[(mw-1,y) for y in range(mh)]:
    if mask_img.getpixel((sx,sy))==0:
        ImageDraw.floodfill(mask_img,(sx,sy),128,thresh=0)
mk=np.asarray(mask_img)
outside=mk==128
inside=~outside
# keep the outer anti-aliased rim soft by not flattening the pixels right next to outside
dil=outside.copy()
for _ in range(3):
    p=np.pad(dil,1,constant_values=False)
    dil=(p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:]|p[1:-1,1:-1]|
         p[:-2,:-2]|p[:-2,2:]|p[2:,:-2]|p[2:,2:])
flat=inside & ~dil
ba_al=ba[...,3]/255.0
comp=ba[...,:3]*ba_al[...,None]+255.0*(1-ba_al[...,None])
out=ba.copy()
out[...,:3]=np.where(flat[...,None],comp,out[...,:3])
out[...,3]=np.where(flat,255.0,out[...,3])
# compensate the container's top-light/bottom-dark gradient with a subtle
# reverse ramp on the TV itself: slightly brighter at the top, darker at the
# bottom (kept gentle so the TV still reads as one flat white object)
bili_h=out.shape[0]
bili_t=np.arange(bili_h,dtype=np.float64)/(bili_h-1)
bili_f=1.0+0.03*(0.5-bili_t)
bili_on=out[...,3]>0
out[...,:3]=np.where(bili_on[...,None],np.clip(out[...,:3]*bili_f[:,None,None],0,255),out[...,:3])
save('bilibili',Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))
print('bilibili bbox',bbox_alpha(Image.open(ART/'bilibili.png')))

# marktext: extract blue M from black circle
im=load('com.github.marktext.marktext'); a=np.asarray(im).astype(np.float64)
rgb=a[:,:,:3]; al=a[:,:,3]/255.0
maxc=rgb.max(2); alpha=np.clip((maxc-30)/90.0,0,1)*al
out=np.zeros_like(a); out[:,:,3]=alpha*255
# unpremultiply-ish foreground: keep original color, where alpha>0
out[:,:,:3]=rgb
save('com.github.marktext.marktext',Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))

# xmind: derive the ribbons from the app's own official 512px icon (source_png), not
# from any third-party theme. Keep the native 512px resolution, use the official
# white/pink shading as luminance modulation for our orange gradient, and give the
# ribbons a two-layer soft shadow. The BBOX stays (101,101,411,412) at 512px.
xm_im=load('net.xmind.XMind'); xm_a=np.asarray(xm_im).astype(np.float64)
xm_rgb=xm_a[...,:3]; xm_al=xm_a[...,3]/255.0
xm_mn=xm_rgb.min(2)
xm_lum=0.299*xm_rgb[...,0]+0.587*xm_rgb[...,1]+0.114*xm_rgb[...,2]
xm_alpha=np.clip((xm_mn-110.0)/50.0,0,1)*xm_al
xm_region=np.zeros_like(xm_alpha); xm_region[101:412,101:411]=1.0
xm_alpha*=xm_region
# vertical base gradient over the official ribbon extent (312 px tall bbox)
xm_stops=[(0.0,(246,142,68)),(0.35,(242,119,55)),(0.70,(226,86,43)),(1.0,(203,57,28))]
xm_base=np.zeros((512,3))
for yy in range(512):
    tt=float(np.clip((yy-101)/311.0,0,1))
    for i in range(len(xm_stops)-1):
        o0,c0=xm_stops[i]; o1,c1=xm_stops[i+1]
        if (o0<=tt<=o1) or i==len(xm_stops)-2:
            k=float(np.clip((tt-o0)/(o1-o0),0,1))
            xm_base[yy]=np.array(c0)*(1-k)+np.array(c1)*k
            break
xm_shade=np.clip((xm_lum/255.0-0.80)/(0.19),0,1)
xm_factor=0.80+0.32*xm_shade
xm_col=np.clip(xm_base[:,None,:]*xm_factor[...,None],0,255).astype(np.uint8)
xm_rib=Image.fromarray(xm_col,'RGB').convert('RGBA')
xm_layer=Image.fromarray((xm_alpha*255.0).clip(0,255).astype(np.uint8),'L')
xm_rib.putalpha(xm_layer)
def xm_shadow_layer(mask, dx, dy, color):
    lay=Image.new('RGBA',(512,512),color+(0,)); lay.putalpha(mask)
    out=Image.new('RGBA',(512,512),(0,0,0,0)); out.alpha_composite(lay,(dx,dy))
    return out
xm_close=xm_layer.filter(ImageFilter.GaussianBlur(3.0)).point(lambda v:int(v*0.22))
xm_ambient=xm_layer.filter(ImageFilter.GaussianBlur(11.0)).point(lambda v:int(v*0.16))
# third layer: broad downward drop shadow below the ribbons
xm_drop=xm_layer.filter(ImageFilter.GaussianBlur(6.0)).point(lambda v:int(v*0.28))
xm_out=Image.new('RGBA',(512,512),(0,0,0,0))
xm_out.alpha_composite(xm_shadow_layer(xm_drop,0,10,(62,22,0)))
xm_out.alpha_composite(xm_shadow_layer(xm_ambient,2,7,(118,35,0)))
xm_out.alpha_composite(xm_shadow_layer(xm_close,1,2,(90,24,0)))
xm_out.alpha_composite(xm_rib)
save('net.xmind.XMind',xm_out)
print('xmind bbox',bbox_alpha(xm_out))

# audacity: extract pink logo from dark purple background
im=load('org.audacityteam.Audacity'); a=np.asarray(im).astype(np.float64)
bg=np.array([16,0,77.0]); fg=np.array([255,50,84.0])
alpha=np.clip((a[:,:,0]-16)/(255-16),0,1)*a[:,:,3]/255.0
out=np.zeros_like(a); out[:,:,:3]=fg; out[:,:,3]=alpha*255
save('org.audacityteam.Audacity',Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))

# krita: use earlier no-beta vector source (raw_inputs/krita_nobeta.svg), extract nested svg
ks=(ROOT/'raw_inputs'/'krita_nobeta.svg').read_text()
km=re.search(r'<svg x="[^"]*" y="[^"]*" width="[^"]*" height="[^"]*" viewBox="0 0 1024 1024".*?</svg>',ks,re.S).group(0)
km=re.sub(r'^<svg x="[^"]*" y="[^"]*" width="[^"]*" height="[^"]*"', '<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" xmlns:cc="http://creativecommons.org/ns#" xmlns:dc="http://purl.org/dc/elements/1.1/" width="1024" height="1024"', km, count=1)
km=re.sub(r'<metadata.*?</metadata>','',km,flags=re.S)
render_svg(km,'krita',512)
im=Image.open(ART/'krita.png').convert('RGBA'); save('krita',im)
print('krita bbox',bbox_alpha(im))

# tencent wemeet: logo mask -> blue gradient pattern on transparent
im=load('com.tencent.wemeet'); a=np.asarray(im).astype(np.float64); rgb=a[:,:,:3]; H,W=rgb.shape[:2]
alpha=np.clip((rgb[:,:,0]-10)/100.0,0,1)*a[:,:,3]/255.0
# remove faint tile-edge remnants: keep only central logo area
alpha[:55,:]=0; alpha[210:,:]=0; alpha[:,:25]=0; alpha[:,230:]=0
# blue diagonal gradient from sampled bg: bottom-left #0163FE to top-right #059CFF
yy,xx=np.mgrid[0:H,0:W]; t=np.clip((xx/(W-1)+(1-yy/(H-1)))/2,0,1)[...,None]
c0=np.array([1,99,254.0]); c1=np.array([5,156,255.0]); grad=c0*(1-t)+c1*t
# light facet slightly lighter
L=rgb.mean(2,keepdims=True)/255.0; fac=0.72+0.28*L
out=np.zeros_like(a); out[:,:,:3]=np.clip(grad*fac,0,255); out[:,:,3]=alpha*255
save('com.tencent.wemeet',Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))
print('meet bbox',bbox_alpha(Image.open(ART/'com.tencent.wemeet.png')))

# clash-verge: official Clash.Meta logo (raw_inputs/clash-meta-official.png, 512px RGBA)
# traced to vector by potrace into raw_inputs/clash_cat.svg; gradient #225088.. added by us
render_svg((ROOT/'raw_inputs'/'clash_cat.svg').read_text(),'clash_cat_tmp',1024)
save('clash-verge',Image.open(ART/'clash_cat_tmp.png').convert('RGBA'))
(ROOT/'clash_cat_tmp.svg').unlink(missing_ok=True)
(ART/'clash_cat_tmp.png').unlink(missing_ok=True)
print('clash bbox',bbox_alpha(Image.open(ART/'clash-verge.png')))

# white backgrounds: Ovital (ProtonUp is handled separately below)
for n,den in [('com.ovital.map',45.0)]:
    im=load(n); a=np.asarray(im).astype(np.float64); rgb=a[:,:,:3]
    diff=255.0-rgb.min(2)
    alpha=np.clip(diff/den,0,1)*a[:,:,3]/255.0
    out=a.copy(); out[:,:,3]=alpha*255
    save(n,Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))
    print(n,'bbox',bbox_alpha(Image.open(ART/f'{n}.png')))

# warehouse: redraw drawer pattern so the light-blue 8-frame follows the Dux
# squircle with uniform thickness everywhere (frame + middle bar = 14 canvas px).
# The frame colour is the container plate itself; this art only provides the two
# dark-blue windows and the drawer panels clipped to the inward squircle offset.
def redraw_warehouse(t=14.0, N=512, SS=4):
    sys.path.insert(0, str(REPO_ROOT/'tools'))
    import build_theme as bt
    field = bt.get_squircle_field()
    x0 = bt.TX; y0 = bt.TY
    scale_canvas = bt.PLATE / N
    cy = y0 + bt.PLATE / 2.0
    n = N * SS
    xs = x0 + (np.arange(n) + 0.5) / SS * scale_canvas
    ys = y0 + (np.arange(n) + 0.5) / SS * scale_canvas
    XX, YY = np.meshgrid(xs, ys)
    D = field.clearance(XX, YY)
    step = scale_canvas / SS
    def smooth(v): return np.clip(v / step + 0.5, 0.0, 1.0)
    inner = smooth(D - t)
    top = inner * smooth((cy - t / 2.0) - YY)
    bot = inner * smooth(YY - (cy + t / 2.0))
    xL = x0 + t; xR = x0 + bt.PLATE - t; W = xR - xL
    yT_top = y0 + t; yB_top = cy - t / 2.0
    yT_bot = cy + t / 2.0; yB_bot = y0 + bt.PLATE - t
    H = yB_top - yT_top
    img = Image.new('RGB', (n, n), '#3368AA')
    dr = ImageDraw.Draw(img)
    ovs = []
    def rect(xa, ya, xb, yb, col, opacity=1.0):
        X0 = (xa - x0) / scale_canvas * SS; X1 = (xb - x0) / scale_canvas * SS
        Y0 = (ya - y0) / scale_canvas * SS; Y1 = (yb - y0) / scale_canvas * SS
        if opacity >= 1.0:
            dr.rectangle([X0, Y0, X1 - 1, Y1 - 1], fill=col)
        else:
            ov = Image.new('RGBA', (n, n), (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            r, g, b = tuple(int(col[i:i+2], 16) for i in (1, 3, 5))
            od.rectangle([X0, Y0, X1 - 1, Y1 - 1], fill=(r, g, b, int(round(opacity * 255))))
            ovs.append(ov)
    def labels(lx0, ly0, pw, ph, ow, oh, specs):
        sx = pw / ow; sy = ph / oh
        for ox, oy, ww, hh in specs:
            rect(lx0 + ox * sx, ly0 + oy * sy, lx0 + (ox + ww) * sx, ly0 + (oy + hh) * sy, '#FFFFFF', 0.5)
    ax = xL + W * 43.0 / 72.0
    rect(xL, yT_top + H * 8.0 / 36.0, ax, yB_top, '#D4A782')
    rect(ax, yT_top + H * 16.0 / 36.0, xR, yB_top, '#B5835A')
    labels(xL, yT_top + H * 8.0 / 36.0, ax - xL, H * 28.0 / 36.0, 43, 28, [(3, 3, 20, 5), (3, 10, 15, 3)])
    labels(ax, yT_top + H * 16.0 / 36.0, xR - ax, H * 20.0 / 36.0, 29, 20, [(4, 3, 18, 5), (4, 10, 12, 3)])
    bx = xL + W * 29.0 / 72.0
    rect(xL, yT_bot + H * 17.0 / 37.0, bx, yB_bot, '#B5835A')
    rect(bx, yT_bot + H * 9.0 / 37.0, xR, yB_bot, '#D4A782')
    labels(xL, yT_bot + H * 17.0 / 37.0, bx - xL, H * 20.0 / 37.0, 29, 20, [(4, 3, 18, 5), (4, 10, 12, 3)])
    labels(bx, yT_bot + H * 9.0 / 37.0, xR - bx, H * 28.0 / 37.0, 43, 28, [(3, 3, 20, 5), (3, 10, 15, 3)])
    arr = np.asarray(img).astype(np.float64)
    for ov in ovs:
        oa = np.asarray(ov).astype(np.float64)
        a = oa[..., 3:4] / 255.0
        arr = arr * (1 - a) + oa[..., :3] * a
    mask = np.clip(top + bot, 0, 1)
    rgba = np.zeros((n, n, 4), dtype=np.float64)
    rgba[..., :3] = arr * mask[..., None]
    rgba[..., 3:] = (mask * 255.0)[..., None]
    lo = np.zeros((N, N, 3), dtype=np.float64)
    for c in range(3):
        ch = Image.fromarray(rgba[..., c].astype(np.float32), 'F').resize((N, N), Image.LANCZOS)
        lo[..., c] = np.asarray(ch, dtype=np.float64)
    aa = np.asarray(Image.fromarray((mask * 255.0).astype(np.float32), 'F').resize((N, N), Image.LANCZOS), dtype=np.float64) / 255.0
    alpha = np.clip(aa, 0, 1)
    rgb = np.where(alpha[..., None] > 1e-4, lo / np.maximum(alpha[..., None], 1e-4), 0)
    out = np.dstack([np.clip(rgb, 0, 255), alpha[..., None] * 255.0])
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA')
im=redraw_warehouse()
save('io.github.flattool.Warehouse',im)
print('warehouse bbox',bbox_alpha(im))

# linglong: extract pattern mask from flat blue bg, keep original pattern colors
im=load('linglong-store'); a=np.asarray(im).astype(np.float64); rgb=a[:,:,:3]; bg=np.array([2,91,255.0])
dist=np.abs(rgb-bg).max(2); alpha=np.clip((dist-8)/30.0,0,1)*a[:,:,3]/255.0
out=a.copy(); out[:,:,3]=alpha*255
save('linglong-store',Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))
print('linglong bbox',bbox_alpha(Image.open(ART/'linglong-store.png')))

# dsh: extract whale from light tile (use deepseek-harness source)
im=load('deepseek-harness'); a=np.asarray(im).astype(np.float64); rgb=a[:,:,:3]
# whale dark on light; mask darkness (min channel low)
diff=255.0-rgb.max(2); alpha=np.clip((diff-95)/90.0,0,1)*a[:,:,3]/255.0
# crop away remnants of the source tile border/shadow; whale bbox is inside this area
alpha[:60,:]=0; alpha[205:,:]=0; alpha[:,:43]=0; alpha[:,225:]=0
out=np.zeros_like(a); out[:,:,:3]=rgb; out[:,:,3]=alpha*255
save('deepseek-harness',Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))
print('dsh bbox',bbox_alpha(Image.open(ART/'deepseek-harness.png')))

# rime: glyph
save('rime-desktop',Image.open(ROOT/'raw_inputs'/'rime_glyph.png').convert('RGBA'))

# wechat: white bubbles on green tile -> green gradient bubbles on transparent
im=load('com.tencent.WeChat'); a=np.asarray(im).astype(np.float64); rgb=a[:,:,:3]; H,W=rgb.shape[:2]
mn=rgb.min(2)
alpha=np.clip((mn-8)/(255-8),0,1)*a[:,:,3]/255.0
yy,xx=np.mgrid[0:H,0:W]
t=np.clip((yy-13.0)/(242.0-13.0),0,1)[...,None]
c0=np.array([2,226,111.0]); c1=np.array([5,206,102.0]); grad=c0*(1-t)+c1*t
out=np.zeros_like(a); out[:,:,:3]=grad; out[:,:,3]=alpha*255
save('com.tencent.WeChat',Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))
print('wechat bbox',bbox_alpha(Image.open(ART/'com.tencent.WeChat.png')))

# settings: keep the original white skeuomorphic gear on transparent; the
# five-colour plate backgrounds are drawn by build_theme.py.
src_svg=pathlib.Path(json.loads((ROOT/'sources.json').read_text())['org.gnome.Settings']['src'])
with tempfile.TemporaryDirectory() as td:
    raw=pathlib.Path(td)/'settings_src.png'
    subprocess.run(['python3',RENDER,str(src_svg),str(raw),'512'],check=True)
    im=Image.open(raw).convert('RGBA')
save('org.gnome.Settings',im)
print('settings bbox',bbox_alpha(Image.open(ART/'org.gnome.Settings.png')))

# steam: keep the official white piston path, fill it with the original
# background's vertical gradient and drop the blue circular background.
# Only the two rings + link are the safe-zone scaling unit; the left rod
# deliberately bleeds past the safe zone to the container's left edge.
steam_src=pathlib.Path(ROOT/'raw_inputs'/'steam_logo.svg').read_text()
steam_path=re.findall(r'<path[^>]*/>', steam_src)[1]
steam_d=re.search(r'd="([^"]+)"', steam_path).group(1)
# Extend the rod's two parallel edges past the rounded end cap left by the
# official circular background, so the Bezeline container border cuts the
# straight shaft (both edges reach the border) while the main circle stays centered.
# x_L=-0.3 viewBox units (~art x=3.15) is left of the border (art x~10) but still
# inside the 1024px art canvas; the far-left closing segment is clipped away.
_T0=(0.042,29.893); _P0=(17.237,36.98); _B0=(1.302,41.317); _C0=(13.458,46.333)
_xL=-0.3
_st=(_P0[1]-_T0[1])/(_P0[0]-_T0[0])
_sb=(_C0[1]-_B0[1])/(_C0[0]-_B0[0])
_yT=_T0[1]+_st*(_xL-_T0[0]); _yB=_B0[1]+_sb*(_xL-_B0[0])
_cap='L.042 29.893s-.398 6.546 1.26 11.424l12.156 5.016'
assert _cap in steam_d
steam_d=steam_d.replace(_cap, f'L{_xL:.4f} {_yT:.4f}L{_xL:.4f} {_yB:.4f}L{_C0[0]:.4f} {_C0[1]:.4f}', 1)
print('steam rod extended: xL', _xL, 'yT', round(_yT,4), 'yB', round(_yB,4))
steam_stops=[(0,'#111d2e'),(.212,'#051839'),(.407,'#0a1b48'),(.581,'#132e62'),
             (.738,'#144b7e'),(.873,'#136497'),(1,'#1387b8')]
steam_stops_svg=''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o,c in steam_stops)
steam_svg=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 65 65" width="1024" height="1024">
<defs><linearGradient id="steamG" gradientUnits="objectBoundingBox" x1="0" y1="0" x2="0" y2="1">{steam_stops_svg}</linearGradient></defs>
<g transform="translate(.5 .5)"><path d="{steam_d}" fill="url(#steamG)"/></g>
</svg>'''
render_svg(steam_svg, 'steam', 1024)
print('steam bbox',bbox_alpha(Image.open(ART/'steam.png')))


# ptyxis: drop the original gray rounded tile; the container plate is painted
# with a gradient sampled from the source screen (#3d3846 -> #241f31). Only the
# prompt glyphs (> and _) are kept, recolored to the GNOME green accent
# (#3a944a) and anchored in the bottom-left of the safe zone.
pty_svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512">
<g fill="#3a944a" transform="translate(-147.3 -80.2) scale(6)">
<path d="m 48 76.777344 l -16 -10.777344 v 6.824219 l 10 6.417969 v 0.199218 l -10 7.121094 v 6.96875 l 16 -11.625 z m 0 0"/>
<path d="m 50 92 v 4 h 22 v -4 z m 0 0"/>
</g>
</svg>'''
render_svg(pty_svg, 'org.gnome.Ptyxis', 512)
print('ptyxis bbox', bbox_alpha(Image.open(ART/'org.gnome.Ptyxis.png')))

# hylki: keep the official 2.2.0 vector pattern (airmail envelope + letter) on
# transparent background; the blue plate is painted by build_theme.py
hylki_svg = (ROOT/'raw_inputs'/'hylki_logo.svg').read_text()
render_svg(hylki_svg, 'co.hyprlab.Hylki', 1024)
print('hylki bbox', bbox_alpha(Image.open(ART/'co.hyprlab.Hylki.png')))

# qq: remove the white rounded tile + its soft shadow; keep the penguin,
# including the white belly/eyes enclosed by the black outline
im=load('com.qq.QQ'); a=np.asarray(im).astype(np.float64); rgb=a[:,:,:3]; H,W=rgb.shape[:2]
af=a[:,:,3]/255.0
comp=rgb*af[...,None]+255.0*(1-af[...,None])
mn=comp.min(2); chroma=comp.max(2)-mn
bgcand=((mn>=185)&(chroma<=20))|(a[:,:,3]<=8)
seen=np.zeros_like(bgcand,bool); q=deque()
for x in range(W):
    for y in (0,H-1):
        if bgcand[y,x] and not seen[y,x]: seen[y,x]=True; q.append((y,x))
for y in range(H):
    for x in (0,W-1):
        if bgcand[y,x] and not seen[y,x]: seen[y,x]=True; q.append((y,x))
while q:
    y,x=q.popleft()
    for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
        ny,nx=y+dy,x+dx
        if 0<=ny<H and 0<=nx<W and bgcand[ny,nx] and not seen[ny,nx]:
            seen[ny,nx]=True; q.append((ny,nx))
fg=~seen
dil=seen.copy()
for _ in range(2):
    p=np.pad(dil,1,constant_values=False)
    dil=(p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:]|p[1:-1,1:-1]|
         p[:-2,:-2]|p[:-2,2:]|p[2:,:-2]|p[2:,2:])
ring=fg&dil
soft=np.clip((255.0-mn)/135.0,0,1)
alpha=np.where(fg,1.0,0.0)
alpha=np.where(ring&(soft<1.0),soft,alpha)
out=np.zeros_like(a); out[:,:,:3]=rgb; out[:,:,3]=alpha*255
save('com.qq.QQ',Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))
print('qq bbox',bbox_alpha(Image.open(ART/'com.qq.QQ.png')))

# pupgui: drop the white circular backdrop and its shadow ring (radius <= 101);
# keep the core logo (green arrow, PUPGUI text, orange spark)
im=load('net.davidotek.pupgui2'); a=np.asarray(im).astype(np.float64); rgb=a[:,:,:3]; H,W=rgb.shape[:2]
diff=255.0-rgb.min(2)
alpha=np.clip(diff/55.0,0,1)*(a[:,:,3]/255.0)
yy,xx=np.mgrid[0:H,0:W]
alpha=np.where(np.hypot(xx-127.5,yy-127.5)<=101.0,alpha,0.0)
out=a.copy(); out[:,:,3]=alpha*255
save('net.davidotek.pupgui2',Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))
print('pupgui bbox',bbox_alpha(Image.open(ART/'net.davidotek.pupgui2.png')))

# colored core patterns on white/light rounded tiles: keep chroma, drop the tile
for n in ['kelivo','quark-drive-lite-tauri','rustdesk','todesk']:
    im=load(n); a=np.asarray(im).astype(np.float64); rgb=a[:,:,:3]
    chroma=rgb.max(2)-rgb.min(2)
    alpha=np.clip((chroma-6.0)/20.0,0,1)*(a[:,:,3]/255.0)
    out=a.copy(); out[:,:,3]=alpha*255
    save(n,Image.fromarray(np.clip(out,0,255).astype(np.uint8),'RGBA'))
    print(n,'bbox',bbox_alpha(Image.open(ART/f'{n}.png')))

# waydroid: use the original 512px icon, not the old Colloid white-tile redraw
wd_src=pathlib.Path('/usr/share/icons/hicolor/512x512/apps/waydroid.png')
wd_raw=ROOT/'raw_inputs'/'waydroid_original.png'
wd_raw.write_bytes(wd_src.read_bytes())
save('waydroid',Image.open(wd_raw).convert('RGBA'))
print('waydroid bbox',bbox_alpha(Image.open(ART/'waydroid.png')))


# ===== 2026-12-27 third batch =====
# OBS: drop the white ring + soft shadow around the black disc (keep inner white swirl)
im=load('com.obsproject.Studio'); a=np.asarray(im).astype(np.float64); H,W=a.shape[:2]
yy,xx=np.mgrid[0:H,0:W]; rr=np.hypot(xx-127.5,yy-127.5)
a[...,3]=a[...,3]*np.clip((104.5-rr)/1.0,0,1)
save('com.obsproject.Studio',Image.fromarray(np.clip(a,0,255).astype(np.uint8),'RGBA'))
print('obs bbox',bbox_alpha(Image.open(ART/'com.obsproject.Studio.png')))

# BakaXL / Koodo: redraw the app background full-bleed using colours sampled from the
# app's own source icon; keep the original rounded artwork on top. Low-alpha shadow
# padding is ignored via a soft threshold; the original layout/bbox stays unchanged, so
# the Bezeline squircle clips the extended background (no white edge).
def full_bleed_bg(im, c0, c1, lift=60.0, gain=190.0):
    arr=np.asarray(im).astype(np.float64)
    H,W=arr.shape[:2]
    yy,xx=np.mgrid[0:H,0:W]
    t=((xx/(W-1))+(yy/(H-1)))/2.0
    bg=np.array(c0,dtype=np.float64)[None,None,:]*(1-t[...,None])+np.array(c1,dtype=np.float64)[None,None,:]*t[...,None]
    a=np.clip((arr[...,3]-lift)/gain,0,1)[...,None]
    out=arr[...,:3]*a+bg*(1-a)
    return Image.fromarray(np.clip(np.dstack([out,np.full((H,W),255.0)]),0,255).astype(np.uint8),'RGBA')
for n,c0,c1 in [
    ('BakaXL',(45,182,236),(14,97,167)),
    ('io.github.troyeguo.koodo-reader',(72,72,72),(30,30,30)),
]:
    save(n,full_bleed_bg(load(n),c0,c1))
    print(n,'fullbleed bbox',bbox_alpha(Image.open(ART/f'{n}.png')))

# Hust Network Auth: whole icon in original layout, but rebuild the blue background from
# the source blue (#1e4db5) through Bezeline's container gradient. Remove the original
# rounded blue plate + clip; cut out the blue monitor screen and avatar person so the
# gradient background shows through; keep the white wave/text/logo untouched.
hs=pathlib.Path('/usr/share/icons/hicolor/scalable/apps/io.github.jingyu520626.HustNetworkAuth.svg').read_text()
h=hs.replace('  <g clip-path="url(#icon-clip)">','  <g>')
h=h.replace('    <rect x="16" y="16" width="480" height="480" fill="#1e4db5"/>\n\n','')
old='''    <rect x="87" y="74" width="331" height="215" rx="18" fill="#f7faff"/>
    <rect x="108" y="94" width="290" height="169" rx="6" fill="#1e4db5"/>'''
new='''    <rect x="87" y="74" width="331" height="215" rx="18" fill="#f7faff" mask="url(#monitor-screen-cutout)"/>'''
assert old in h; h=h.replace(old,new,1)
old='''    <circle cx="398" cy="251" r="78" fill="#1e4db5"/>
    <circle cx="398" cy="251" r="65.5" fill="#f7faff"/>
    <circle cx="398" cy="230" r="20" fill="#1e4db5"/>
    <path d="M359 284 C359 267 371 254 388 252 L408 252 C425 254 437 267 437 284 C437 289 433 292 427 292 L369 292 C363 292 359 289 359 284 Z" fill="#1e4db5"/>'''
new='''    <circle cx="398" cy="251" r="65.5" fill="#f7faff" mask="url(#avatar-cutout)"/>'''
assert old in h; h=h.replace(old,new,1)
masks='''
    <mask id="monitor-screen-cutout">
      <rect x="87" y="74" width="331" height="215" rx="18" fill="#fff"/>
      <rect x="108" y="94" width="290" height="169" rx="6" fill="#000"/>
    </mask>
    <mask id="avatar-cutout">
      <circle cx="398" cy="251" r="65.5" fill="#fff"/>
      <circle cx="398" cy="230" r="20" fill="#000"/>
      <path d="M359 284 C359 267 371 254 388 252 L408 252 C425 254 437 267 437 284 C437 289 433 292 427 292 L369 292 C363 292 359 289 359 284 Z" fill="#000"/>
    </mask>
'''
assert '  </defs>' in h; h=h.replace('  </defs>', masks+'  </defs>',1)
(ROOT/'raw_inputs'/'hust_network_auth_art.svg').write_text(h)
render_svg(h,'io.github.jingyu520626.HustNetworkAuth',512)
print('hust bbox',bbox_alpha(Image.open(ART/'io.github.jingyu520626.HustNetworkAuth.png')))

# GNOME Tweaks: delete the light base panel, keep only the two toggle switches.
tw=pathlib.Path('/usr/share/icons/hicolor/scalable/apps/org.gnome.tweaks.svg').read_text()
i=tw.index('id="g1769"'); gs=tw.rfind('<g',0,i)
depth=0; end=None
for m in re.finditer(r'</?g\b[^>]*>', tw[gs:]):
    depth += 1 if not m.group(0).startswith('</') else -1
    if depth==0:
        end=gs+m.end(); break
assert end
tw2=tw[:gs]+tw[end:]
(ROOT/'raw_inputs'/'org.gnome.tweaks_switches.svg').write_text(tw2)
render_svg(tw2,'org.gnome.tweaks',512)
print('tweaks bbox',bbox_alpha(Image.open(ART/'org.gnome.tweaks.png')))

# Motrix: keep only the central white drive ("core"); the purple outer sleeve is
# redrawn to follow the Bezeline squircle in build_theme.py (with a narrow white gap).
mim=load('motrix').convert('RGBA'); mw,mh=mim.size; S=4
mm=Image.new('L',(mw*S,mh*S),0); ImageDraw.Draw(mm).rounded_rectangle([50*S,50*S,206*S,206*S],radius=19*S,fill=255)
marr=np.asarray(mim).astype(np.float64); mrgb=marr[...,:3]
alpha=(np.asarray(mm.resize((mw,mh),Image.LANCZOS)).astype(np.float64)/255.0)*(marr[...,3]/255.0)
mpurple=((mrgb[...,0]-mrgb[...,1]>4)&(mrgb[...,2]-mrgb[...,1]>4))
alpha[mpurple]=0
alpha[:49,:]=0; alpha[:,:49]=0; alpha[207:,:]=0; alpha[:,207:]=0
save('motrix', Image.fromarray(np.clip(np.dstack([mrgb,alpha*255.0]),0,255).astype(np.uint8),'RGBA'))
print('motrix core bbox',bbox_alpha(Image.open(ART/'motrix.png')))

# Baidu Netdisk: high-res embedded raster from the source SVG; remove the white tile
# background, keep the central cloud core and the detached bottom bar together so their
# original relative layout/scale is preserved (the bar stays edge-hugging at container bottom).
bim=Image.open(ROOT/'raw_inputs'/'baidu_embedded.png').convert('RGBA')
barr=np.asarray(bim).astype(np.float64); brgb=barr[...,:3]; bal=barr[...,3]/255.0
bmx=brgb.max(2); bmn=brgb.min(2); bchroma=bmx-bmn
balpha=np.clip((bchroma-6)/20.0,0,1)*bal
save('com.baidu.NetDisk', Image.fromarray(np.clip(np.dstack([brgb,balpha*255.0]),0,255).astype(np.uint8),'RGBA'))
print('baidu bbox', bbox_alpha(Image.open(ART/'com.baidu.NetDisk.png')))

# VeneraNext: cut the two blue bars, the white play triangle and the cyan star out of
# the dark navy tile of the app's official 512px icon. The dark brand plate is rebuilt
# in build_theme.py (GRADIENT_PLATE_OVERRIDE) from colours sampled from that tile.
vn=load('venera-next'); va=np.asarray(vn).astype(np.float64)
vrgb,val=va[...,:3],va[...,3]; vopaque=val>0
VH,VW=vrgb.shape[:2]
vbg=np.zeros((VH,3)); vok=np.zeros(VH,bool)
for y in range(VH):
    m=vopaque[y]&(vrgb[y].max(1)<70)
    if m.sum()>20:
        vbg[y]=np.median(vrgb[y][m],axis=0); vok[y]=True
yv=np.where(vok)[0]
for c in range(3): vbg[:,c]=np.interp(np.arange(VH),yv,vbg[yv,c])
vres=np.abs(vrgb-vbg[:,None,:]).max(2)
def _vn_dil(m,it=1):
    out=m.copy()
    for _ in range(it):
        p=np.pad(out,1)
        out=p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:]|out
    return out
def _vn_flood(seedable,seeds):
    lab=seeds.copy(); dq=deque(map(tuple,np.argwhere(seeds)))
    while dq:
        y,x=dq.popleft()
        for ny,nx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
            if 0<=ny<VH and 0<=nx<VW and seedable[ny,nx] and not lab[ny,nx]:
                lab[ny,nx]=True; dq.append((ny,nx))
    return lab
vwin=np.zeros((VH,VW),bool); vwin[95:415,95:435]=True
vbgmask=_vn_flood((vres<14)&vopaque,_vn_dil(~vopaque)&((vres<14)&vopaque))
# dark tile pixels (gap behind the bars / triangle drop shadow) connected to the
# removed background are background too, not part of the logo
vdark=(vrgb[...,1]<70)&(vres<60)
vsh=_vn_flood(vdark,_vn_dil(vbgmask|~vwin)&vdark)
vpat=vopaque&~vbgmask&~vsh&vwin
def _vn_erode(m,it=1):
    out=m.copy()
    for _ in range(it):
        p=np.pad(~out,1)
        out=~(p[:-2,1:-1]|p[2:,1:-1]|p[1:-1,:-2]|p[1:-1,2:]|~out)
    return out
vint=_vn_erode(vpat,2)
vnear=_vn_dil(vpat,2)&vopaque
valpha=np.where(vint,1.0,np.where(vnear&~vint,np.clip(vres/16.0,0,1),0.0))
vam=Image.fromarray((valpha*255).astype(np.uint8),'L').filter(ImageFilter.GaussianBlur(0.7))
valpha=np.asarray(vam).astype(np.float64)/255.0
valpha=np.where(vint,1.0,valpha)
# foreground colour: interior colours propagated outward for the anti-aliased rim,
# then un-blended against the dark tile background
vknown=vint.copy(); vcur=np.where(vint[...,None],vrgb,0.0)
for _ in range(8):
    if vknown.all(): break
    vsrc=np.where(vknown[...,None],vcur,0.0)
    vacc=np.zeros_like(vcur); vcnt=np.zeros((VH,VW))
    for dy,dx in ((-1,0),(1,0),(0,-1),(0,1),(-1,-1),(-1,1),(1,-1),(1,1)):
        s=np.roll(np.roll(vsrc,-dy,0),-dx,1)
        k=np.roll(np.roll(vknown.astype(np.float64),-dy,0),-dx,1)>0
        vacc+=s*k[...,None]; vcnt+=k
    newm=(~vknown)&(vcnt>0)
    vcur[newm]=vacc[newm]/vcnt[newm,None]; vknown|=newm
vden=np.maximum(valpha,0.15)[...,None]
vfg=np.clip(vbg[:,None,:]+(vrgb-vbg[:,None,:])/vden,0,255)
vfg=np.where(vint[...,None],vrgb,vfg)
vout=np.dstack([vfg,valpha*255.0])
vout[vout[...,3]<3,3]=0
save('venera-next',Image.fromarray(np.clip(vout,0,255).astype(np.uint8),'RGBA'))
print('venera-next bbox',bbox_alpha(Image.open(ART/'venera-next.png')))

# KOOK: keep the black speech bubble with the white KOOK wordmark, drop the
# lime-green tile.
# The brand-green plate is rebuilt in build_theme.py (GRADIENT_PLATE_OVERRIDE,
# uniform #87EB00) so the background follows the Dux squircle.
kk=load('kook-linux'); ka=np.asarray(kk).astype(np.float64)
krgb,kal=ka[...,:3],ka[...,3]/255.0
kkR,kkG,kkB=krgb[...,0],krgb[...,1],krgb[...,2]
kgreen=(kkB<20)&(kkG>15)&(kkR<0.75*kkG)
kcov=np.clip(kkG/235.0,0,1)          # green coverage (blend with the black bubble)
kalpha=np.where(kgreen,1.0-kcov,1.0)
kalpha=np.where(kal<0.98,0.0,kalpha)  # drop the noisy tile-edge fringe
kalpha=np.where(kalpha<4/255.0,0.0,kalpha)
kfg=krgb.copy()
kuni=np.clip((krgb-kcov[...,None]*np.array([135.0,235.0,0.0]))/np.maximum(1.0-kcov,0.02)[...,None],0,255)
km=kgreen&(kalpha>0)
kfg[km]=kuni[km]; kfg[kalpha==0]=0
kout=np.dstack([kfg,kalpha*255.0])
save('kook-linux',Image.fromarray(np.clip(kout,0,255).astype(np.uint8),'RGBA'))
print('kook-linux bbox',bbox_alpha(Image.open(ART/'kook-linux.png')))

print('done')
