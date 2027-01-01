# Bezeline Design / 设计规范

[English](#english) | [中文](#中文)

## English

This document describes the rules used by the committed icons. Per-icon
exceptions and exact values live in [`processing/processing.csv`](processing/processing.csv);
that table is the authority when it differs from a general rule here.

![Container geometry](preview/geometry.png)

### 1. Scope

- Application icons only. Each icon keeps its application's original
  logo/artwork; Bezeline unifies the container and surface.
- Each icon is delivered as one SVG (192 × 192 viewBox) and there are no
  fixed-size raster directories. The container, gradient, shadow, bezel and
  sizing geometry are always SVG vector; application artwork is routed by its
  original material and pattern complexity (see `tools/source_materials.py`
  and the `素材类型` / `原图尺寸` / `图案复杂度` columns of
  `processing/processing.csv`): vector originals and approved redraws stay
  pure vector (`Bezeline-work/handdrawn/<name>.svg` or an official/local
  vector logo). Bitmap originals are judged by complexity with no size
  threshold: complex patterns are embedded unmodified as PNG data URIs inside
  the container, while simple patterns (only straight lines and uniform
  curves) are hand-redrawn only after the maintainer approves the redraw and
  are embedded as bitmaps until then. Bitmap embedding is the only accepted
  exception to the pure-vector rule. Per-icon provenance and
  artwork licence status are tracked in `processing/artwork-licenses.csv`.
- 156 unique real SVG source names: 148 live in `src/apps/` and the 8
  white-icon sources live in all five plate colours under
  `alternative/{blue,green,orange,purple,red}/` (40 SVG files). `scalable/apps/`
  exposes 260 IDs via symlinks (the generator working set has 157 entries:
  156 real sources + 1 alias, plus 103 extra aliases); the 8
  white-icon symlinks point to `alternative/blue/` by default. 145 are logo (LOGO) icons, including 141 sized
  by the optical-keyline rule and 4 documented LOGO exceptions (Steam,
  Baidu Netdisk, Motrix, and Executable — full-bleed crop); 11 are whole-image (TILE) icons (all approved
  background-adapted exceptions); 1 is an alias in the generator set.
- Light theme only. A dark variant is deferred. UI and symbolic icons are
  intentionally absent and fall back to Adwaita/hicolor through
  `Inherits=Adwaita,breeze,hicolor`.

### 2. Container geometry

| Item | Value |
| --- | --- |
| Canvas | `192 × 192` |
| Shape | Dux squircle, plate width `168.006` |
| Placement transform | `translate(12, 11.9058) scale(2.62509375)` |
| Default surface | `#F6F6F3` |
| Safe area | `126 × 126`, centred at `(96, 96)` → `33..159`; a visual guide (legacy exceptions only) |
| Hard crop | the squircle container path (`plateClip`) |

Layer order in the generated SVG:

1. drop shadow (`#000`, 10 % opacity, blur 6, `dy=2`);
2. base surface + whole-container vertical gradient (white highlight at the
   top fading by 35 %, 6 % black shade at the bottom) or an icon-specific
   plate/gradient recorded in `processing.csv`;
3. optional dedicated background layer for approved whole-image icons
   (e.g. Motrix's purple squircle sleeve);
4. artwork, clipped by the container; then the bezel stroke;
5. bezel: 4 px stroke clipped to the container, top 0, bottom 15 %, blur 1,
   linear falloff from 16 % top/bottom.

Thin layers may touch the container's inner edge but must not paint outside
the squircle. Safe-area overflow is only allowed for documented protrusions
or approved edge-hugging parts (see the `突出部/裁切` and `贴边部件` columns).
The reusable container template is [`tools/container.svg`](tools/container.svg).

### 3. Sizing and anchoring

![Sizing examples](preview/sizing.png)

Standard LOGO icons (141 of the 145) use the **optical-keyline** rule
(`tools/bezeline_geometry.py`, parameters approved 2026-12-29):

- keyline constants: `S=108`, circle diameter `rc*S` with `rc=20/18`
  (120 px), rectangle short/long-side ratio `rr=0.8`, aspect growth
  `k=0.09`, saturation `e0=0.25`;
- the main-shape bounding box (from `BBOX_OVERRIDE` or the `alpha>0.05`
  bbox) is classified as circle (reviewed `KEYLINE_CIRCLE` list), square
  (keyline `S×S`), vertical rectangle (`rr*rc*S × rc*S`) or horizontal
  rectangle (`rc*S × rr*rc*S`); vertical/horizontal keylines are enlarged
  by `g = 1 + k*e/(e+e0)` where `e = max(aspect, 1/aspect) - 1`;
- the icon is scaled so its bounding box fits that keyline box
  (`s_key = min(kw/bw, kh/bh)`);
- anchor: circles use the bbox centre; other shapes use the bbox centre
  when the uniform-alpha centroid is within 2 % of the bbox centre in both
  axes, otherwise the 0.5 blend of bbox centre and uniform-alpha centroid;
- a hard container guard then checks every pixel with `alpha>0.5`: the
  minimum signed distance to the squircle must be ≥ 1.5 px. If the
  keyline size would violate it, the scale is binary-searched down.

The four documented LOGO exceptions keep their earlier reviewed or bespoke rules:
Steam and Baidu Netdisk use a main-shape MEC (Baidu's cloud core, with the
bottom bar edge-hugging via `CANVAS_OFFSET`), and Motrix uses the 104 px
safe area for its white core plus the redrawn purple squircle sleeve;
Executable (`application/x-executable`) is a full-bleed logo whose hand-drawn
512 art canvas maps 1:1 onto the 168.006 squircle plate (`SAFE_OVERRIDE=168`,
no optical keyline), so the two completed 16-tooth gears are enlarged to the
container edge and cut by the squircle (about half of each gear remains
visible) while the default `#F6F6F3` plate is kept.
`SAFE_OVERRIDE` therefore lists Motrix 104, Steam 126, Baidu 126 and
Executable 168.
TILE icons use the whole-image rule in §4. The 126 × 126 safe area remains
a visual guide for the legacy exceptions and for protrusion checks.
Protrusions (e.g. Krita's brush, Steam's left rod, Arke's wing, Firefox's
tail, ProtonUP's arrow above the core, Waydroid's antennae, GNOME Logs'
magnifier handle, GNOME TextEditor's pencil tail) are excluded from
`BBOX_OVERRIDE` sizing where documented, are still included in the
container guard, and may sit closer to the container edge than the keyline.

### 4. Whole-image exceptions

![Background exceptions](preview/backgrounds.png)

Embedding an unmodified rounded tile is normally forbidden (white fringes
and aliasing against the squircle). Exceptions are allowed only after per-icon
review and background adaptation, recorded as `TILE` in `processing.csv`:

- **Approved and background-adapted (11)**: HustNetworkAuth (original layout,
  blue plate `#1E4DB5` + gradient, transparent screen/avatar shapes, white
  wave flush to the bottom), BakaXL (three-blue background redrawn to fill
  the square, "9" untouched), Koodo Reader (dark gradient redrawn, original
  layout kept), the four WPS components (matched plate colours filling
  clip seams), gThumb (whole original tile filling the container; its
  rounded-square frame is redrawn as a uniform `#5E6AFE` squircle plate
  along the container edge, inner picture unchanged) and Warehouse
  (pattern redrawn on a full 512 canvas: the light-blue 8-frame — outer
  frame and middle bar — is a uniform 14 canvas-px band following the Dux
  squircle, shown by the `#62A0EA` plate; the inner windows and drawer
  panels are clipped to the inward squircle offset while the original
  layout, proportions and labels are kept), and KOOK (the new KOOK
  wordmark: the original lime-green rounded tile is rebuilt as a uniform
  `#87EB00` squircle plate; the black speech bubble and white KOOK
  wordmark keep their original position and proportions), and Plasma System
  Monitor (whole original dark square + green waveform tile kept as-is and
  clipped by the container's squircle; the plate behind it is a vertical
  gradient sampled from the tile edges, `#424649` → `#36393C` → `#498D48`).
- **Baidu Netdisk** is no longer TILE: the cloud core is MEC-sized (safe-area
  126); the detached bottom bar is edge-hugging at the container bottom,
  scaled with the same factor as the core. The complete artwork keeps its
  original scale and relative layout, shifted down only so the bar bottom sits
  on the container edge.
- **Motrix** is no longer TILE: its central white drive is the core pattern
  (rectangle sizing, 104 px safe area); the purple outer sleeve is redrawn
  as a squircle layer at 0.921875 scale with a narrow base-colour gap,
  preserving the original edge/junction texture (soft outer band, inset
  dark-purple line) and core drop shadow.
- **Executable** (`application/x-executable`) is a full-bleed LOGO, not TILE:
  the two complete 16-tooth gears are hand-drawn pure vector paths rebuilt
  from the Adwaita 51 geometry (not copied from the source SVG), the Adwaita
  diamond background is removed and its `#3584E4` blue is given to the
  bottom-right hollow gear, while the top-left solid gear stays `#1A5FB4`;
  the 512 art canvas is mapped 1:1 onto the plate and cut by the squircle so
  both gears remain about half visible on the default `#F6F6F3` plate.

### 5. Colour, background and modification policy

- Default surface: `#F6F6F3`; transparent-background logos keep their
  colours. Application-owned backgrounds are preserved and rebuilt as a
  full-container gradient/surface (e.g. Boxes keeps the green PCB artwork
  from its welcome page on a `#241F31` GNOME Quite Black plate, gThumb keeps
  its blue framed tile as a TILE).
- **White/light artwork** (GNOME Software with the full shopping-bag
  artwork, Decibels, Logs, Yelp, Disk Utility, Weather, Calendar, Settings)
  uses the five-colour plate family. All five variants live in
  `alternative/{blue,green,orange,purple,red}/` with blue `#0067DF`
  (default, top_grad 0.18), green `#2EAA79`, orange `#D49057`, purple
  `#8231BF`, red `#D33068`. The repository stores all 40 SVGs there and
  the 8 white-icon `scalable/apps` symlinks point to `alternative/blue/`.
  `install.sh --color <blue|green|orange|purple|red>` copies the selected
  colour into the installed theme; the default is blue. The repository's
  `alternative/` directory itself is not installed.
- Swapping a white pattern and a brand-coloured background into a coloured
  pattern on the default light surface is only done per icon and recorded in
  the `是否交换图案与背景颜色` column. Currently marked: Bilibili, Clash
  Verge, WeChat, Tencent Meeting, Xmind and Steam.
- Removing an icon's own background, shadow or white disc is not counted as
  modifying the artwork or using only part of it (e.g. MarkText, QQ,
  ProtonUP, Kelivo, Quark, RustDesk, ToDesk). Modifications or partial use
  (recolouring, dropping a base, taking only a sub-element, redrawing) are
  marked in `图案修改/局部使用` and detailed in `图案处理记录`.
- Full-image exceptions must adapt the background to the squircle; do not
  leave transparent margins or white edges inside the container.

### 6. Processing records and reproduction

[`processing/processing.csv`](processing/processing.csv) is the per-icon
record; [`processing/processing.md`](processing/processing.md) explains the
columns and trace legend. `processing/traces/` holds 156 annotated trace
images (one per real source), showing the approximation shape, centroid,
offsets and the recorded parameters.

![Icon size ladder](preview/icon-sizes.png)

The build/extraction pipeline lives in [`tools/`](tools/):

```sh
export BEZELINE_WORK=/share/Icon/Bezeline-work   # optional; default is ../Bezeline-work
python3 tools/extract_review_arts.py   # optional re-extraction of artwork
python3 tools/prepare_vector_sources.py  # vectorise artwork into Bezeline-work/vector_src/
python3 tools/build_theme.py           # build SVG from vector sources/config
python3 tools/sync_repo.py             # sync built SVG into src/apps + alternative/
python3 tools/make_preview.py          # regenerate preview/
python3 tools/generate_maintenance.py  # regenerate processing.csv + traces/
```

`tools/build_theme.py` holds the per-icon configuration (`ART_OVERRIDE`,
`MODE_OVERRIDE`, `BBOX_OVERRIDE`, `SAFE_OVERRIDE`, `PLATE_OVERRIDE`,
`WHITE_ICON_COLORS`, …); the optical-keyline constants and
`compute_keyline_geometry` live in `tools/bezeline_geometry.py`.
`prepare_vector_sources.py` collects hand-drawn vector artwork
(`Bezeline-work/handdrawn/<name>.svg`, highest priority) and official/local
vector logos into `Bezeline-work/vector_src/` (one normalised SVG per source,
viewBox on the art canvas) for icons whose original material is vector or
whose redraw has been approved; no automatic raster tracing is used. Icons
whose original material is a bitmap without redraw approval skip that step
and `build_theme.py` embeds their bitmap as a PNG data URI in the container
(see `tools/source_materials.py`). For vector icons `build_theme.py` embeds
the vector bodies and only renders them to a temporary PNG for geometry and
classification measurements. `verify.py` rejects any source SVG containing
an `<image>` or base64 payload unless `processing.csv` marks the icon as a
bitmap-embedding one.
`build_theme.py` writes all five colour SVGs (blue first) to
`Bezeline-work/theme/alternative/<color>/`, and `sync_repo.py` copies them
to the repository's `alternative/<color>/` directory with the natural
source filenames (e.g. `alternative/blue/GNOME-Software.svg`); the default
symlinks for the 8 white icons point to `alternative/blue/`.
`verify.py` checks all five alternative directories as well. Source artwork and
intermediate files stay in `Bezeline-work/`; the repository contains the
sources, tools, records, traces and preview images needed to reproduce the
committed SVGs. Original comparison experiments were removed once their
decisions moved into `processing.csv` and the traces.

### 7. Verification

Before claiming an icon is done: run the build, sync the repo, install into
`~/.local/share/icons/Bezeline`, confirm each GTK lookup resolves to the
installed SVG (`Gtk.IconTheme.lookup_icon`), check the container bounds, and
regenerate `processing/processing.csv` + `processing/traces/` with
`tools/generate_maintenance.py` and regenerate `processing/artwork-licenses.csv`
with `tools/generate_artwork_licenses.py`. `install.sh [--color COLOR]` needs
only bash and coreutils (no `rsync`): it dereferences the `scalable/apps`
symlinks into regular SVG files, replacing the `alternative/blue` part of
white-icon links with the chosen colour (default blue), copies `LICENSE` and
`licenses/`, and then regenerates the
cache; a failed cache update is an error. An unregistered `src/` directory in
the installed theme — not spaces in source filenames — is what makes
`gtk-update-icon-cache` reject the cache. Run `tools/verify.py` for structure
and register integrity, `tools/verify_render.py` for actual Rsvg rendering of
all exposed IDs, and `tools/verify_gtk.py gtk3|gtk4` (under `xvfb-run -a` when
headless) for GTK icon lookup. Do not commit stale `icon-theme.cache` files.
Light-theme only; dark mode and UI/symbolic icons are separate future work.

## 中文

本规范描述已提交图标所遵循的规则。单个图标的例外与精确参数以
[`processing/processing.csv`](processing/processing.csv) 为准；两者冲突时以
表格为准。

![容器几何](preview/geometry.png)

### 1. 适用范围

- 只做应用图标。每个图标保留应用原本的 logo/图案；Bezeline 统一容器与底板。
- 每个图标只交付一个 SVG，viewBox 为 192 × 192，不含固定尺寸的 PNG 目录。
  容器、渐变、阴影、描边与定尺几何始终是 SVG 矢量；应用图案本身按原图素材
  与图案复杂度分流（见 `tools/source_materials.py` 与
  `processing/processing.csv` 的「素材类型」「原图尺寸」「图案复杂度」列）：
  矢量原图与获准重绘的图标保持纯矢量（`Bezeline-work/handdrawn/<name>.svg`
  或官方/本机矢量 Logo）。位图原图按复杂度判断、不再看尺寸：复杂图案以
  PNG data URI 原样嵌入容器；仅由直线和均匀曲线构成的简单图案要手绘重绘
  前先请示维护者，获批前也先嵌入位图。嵌入位图是纯矢量原则唯一接受的例外。
  每个 ID 的图稿来源与许可状态记录在 `processing/artwork-licenses.csv`。
- 156 个不重复的真实 SVG 源文件名：148 个在 `src/apps/`，8 个白色图标源文件
  以五色底板的形态存放在 `alternative/{blue,green,orange,purple,red}/`
  （共 40 个 SVG 文件）。`scalable/apps/` 通过软链暴露 260 个 ID（生成器
  工作集 157 项：156 个真实源文件 + 1 个别名，另有 103 个额外别名）；
  8 个白色图标的软链默认指向 `alternative/blue/`。
  其中 145 个 LOGO 图标（141 个按光学 keyline 定尺，4 个记录在案的 LOGO 例外：
  Steam、百度网盘、Motrix、Executable〔满幅贴边〕）、11 个整图入容器（TILE）图标、生成器集合中
  1 个别名。
- 目前只有浅色主题；暗色变体后续再做。不含 UI/symbolic 图标，缺失时通过
  `Inherits=Adwaita,breeze,hicolor` 回退。

### 2. 容器几何

| 项目 | 值 |
| --- | --- |
| 画布 | `192 × 192` |
| 形状 | Dux squircle，底板宽 `168.006` |
| 放置变换 | `translate(12, 11.9058) scale(2.62509375)` |
| 默认底色 | `#F6F6F3` |
| 安全区 | `126 × 126`，中心 `(96, 96)` → `33..159`；视觉引导（仅遗留例外使用） |
| 硬裁剪 | squircle 容器路径（`plateClip`） |

生成 SVG 的图层顺序：

1. 阴影（`#000`，10% 不透明度，模糊 6，`dy=2`）；
2. 底色 + 整个容器的纵向渐变（顶部白色高光在 35% 处渐隐，底部 6% 黑色
   压暗），或 `processing.csv` 中按图标记录的专用底板/渐变；
3. 获批准的整图入容器图标可选的专用背景层（如 Motrix 的紫色 squircle 套层）；
4. 图案，按容器裁剪；然后描边；
5. 描边：4 px，裁在容器内，顶部 0、底部 15%，模糊 1，从上下 16% 线性过渡。

细边可以碰到容器内缘，但不得画出 squircle 之外。只有记录在
`突出部/裁切`、`贴边部件` 中的突出部或贴边部件允许越出安全区。
可复用的容器模板见 [`tools/container.svg`](tools/container.svg)。

### 3. 定尺与锚点

![定尺规则示例](preview/sizing.png)

标准 LOGO 图标（145 个中的 141 个）使用**光学 keyline**规则
（`tools/bezeline_geometry.py`，参数于 2026-12-29 定稿）：

- keyline 常数：`S=108`、圆直径 `rc*S`（`rc=20/18`，即 120 px）、矩形
  短长边比 `rr=0.8`、长宽比增长 `k=0.09`、饱和项 `e0=0.25`；
- 主形外接框（来自 `BBOX_OVERRIDE` 或 `alpha>0.05` 的 bbox）分为四类：
  正圆（`KEYLINE_CIRCLE` 审核列表）、方形（keyline `S×S`）、竖矩形
  （`rr*rc*S × rc*S`）、横矩形（`rc*S × rr*rc*S`）；竖/横矩形按
  `g = 1 + k*e/(e+e0)`（`e = max(aspect, 1/aspect) - 1`）增长；
- 图案缩放到外接框刚好放入该类 keyline 框（`s_key = min(kw/bw, kh/bh)`）；
- 锚点：正圆用 bbox 中心；非圆时若均匀 alpha 质心在两轴上都偏离 bbox
  中心不超过 2 %，用 bbox 中心，否则取 bbox 中心与均匀 alpha 质心的 0.5
  混合；
- 容器硬保护：对 `alpha>0.5` 的全部像素检查到 squircle 边界的有符号距离，
  最小值必须 ≥ 1.5 px；若 keyline 尺寸会越界，则二分降低缩放直到满足。

4 个记录在案的 LOGO 例外保持此前复核或专门约定的规则：Steam、百度网盘使用主形最小
外接圆（百度以云朵核心定尺，底条通过 `CANVAS_OFFSET` 贴住底边），
Motrix 以 104 px 安全区定尺白色驱动器并重绘外圈紫色 squircle 套环；
Executable（`application/x-executable`）是满幅贴边的 LOGO，手绘 512 画布
1:1 映射到 168.006 squircle 底板（`SAFE_OVERRIDE=168`，不参与光学 keyline），
两只完整 16 齿齿轮放大到容器边缘并由 squircle 裁切（各露约一半），
底板保持默认 `#F6F6F3`。`SAFE_OVERRIDE` 因此列出 Motrix 104、Steam 126、
百度网盘 126、Executable 168。TILE
图标使用第 4 节的整图规则。`126 × 126` 安全区继续作为遗留例外与突出部
检查的视觉引导。突出部（如 Krita 画笔、Steam 左杆、Arke 翅膀、Firefox
尾、ProtonUP 上伸箭头、Waydroid 天线、GNOME Logs 放大镜柄、GNOME
TextEditor 铅笔尾）在已记录的 `BBOX_OVERRIDE` 中不参与定尺，但仍受容器
硬保护约束，可以比 keyline 更贴近容器边缘。

### 4. 整图入容器例外

![背景适配例外](preview/backgrounds.png)

一般禁止把未处理的圆角 tile 整张塞进容器（会出现白边和 squircle 锯齿）。
只有逐图标审核并完成背景适配后才允许，在 `processing.csv` 中记为 `TILE`：

- **已批准并完成背景适配（11 个）**：校园网认证（原布局，蓝底板 `#1E4DB5`
  + 渐变，屏幕/头像蓝色形状改透明，白波纹贴底）、BakaXL（三条蓝色背景
  按原图重绘铺满，“9”不动）、Koodo Reader（深灰渐变重绘，保留原布局）、
  WPS 四件套（主色底板填补 clip 缝）、gThumb（原图整图入容器；原圆角方形
  外框按 squircle 重绘为均匀 `#5E6AFE` 底板并沿容器边缘，内景不变）、
  Warehouse（在完整 512 画布上重绘图案：浅蓝 8 字框——外框与中横条——
  沿 Dux squircle 做成等宽 14 画布像素的带，由 `#62A0EA` 底板透出；
  内窗与抽屉面板按 squircle 向内偏移裁切，原布局、比例与标签不变）、
  KOOK（新版 KOOK 气泡字标：原绿色圆角方形背景按 Dux squircle 重绘为均匀
  `#87EB00` 品牌绿底板；黑色气泡与白色 KOOK 字标保留原位置与比例）、
  Plasma System Monitor（原图深灰方形+绿色波形整图保留并按容器 squircle 裁切；
  底板为按原图边缘取样的纵向渐变 `#424649` → `#36393C` → `#498D48`）。
- **百度网盘** 已不是 TILE：中央云朵核心按最小外接圆定尺（安全区 126），
  下方独立红蓝条作为贴边部件贴住容器底边，与核心同比例缩放；完整图案保持
  原比例与相对布局，只整体下移使底条底部落在容器底边上。
- **Motrix** 已不是 TILE：中央白色驱动器是核心图案（矩形定尺，安全区
  104）；外圈紫色套环按 squircle 重绘，缩放 0.921875，留窄白边，并保留
  原版边框交界纹理（外缘浅紫带、内嵌深紫线）与核心投影。
- **Executable**（`application/x-executable`）不是 TILE，而是满幅贴边的
  LOGO：两只完整 16 齿齿轮从 Adwaita 51 齿轮几何重建为纯矢量手绘路径
  （未复制原 SVG 路径）；移除 Adwaita 菱形背景，原背景蓝 `#3584E4`
  转给右下空心大齿轮，左上实心小齿轮保留深蓝 `#1A5FB4`；手绘 512 画布
  1:1 映射到容器方形，由 squircle 裁切，两齿轮各露约一半；底板保持
  默认 `#F6F6F3`。

### 5. 颜色、背景与修改口径

- 默认底色 `#F6F6F3`；透明背景图案保留原色。品牌色底可以保留并在容器中重建（Boxes 使用 `#241F31` GNOME Quite Black 底板，LossLessCut 的右下阴影沿原 45° 射线向右下扩展至容器边缘，右上角不铺阴影）。
- 白色/浅色图案（GNOME Software 完整购物袋图案、Decibels、Logs、Yelp、
  磁盘、天气、日历、Settings 原本白色齿轮）使用五色底板族：全部五色（蓝
  `#0067DF` 默认，top_grad 0.18；绿 `#2EAA79`、橙 `#D49057`、紫
  `#8231BF`、红 `#D33068`）都放在
  `alternative/{blue,green,orange,purple,red}/`，仓库保存 40 个 SVG，8 个
  白色图标的 `scalable/apps` 软链默认指向 `alternative/blue/`。
  `install.sh --color <blue|green|orange|purple|red>` 把所选颜色复制进安装
  后的主题，默认蓝色；仓库的 `alternative/` 目录本身不安装。
- “白色图案 + 品牌色背景”改成“默认浅色底 + 有色图案”必须逐图标确认，
  并记在 `是否交换图案与背景颜色` 列；当前为：Bilibili、Clash Verge、
  微信、腾讯会议、Xmind、Steam。
- 去掉自带背景、阴影或白圆盘不算修改图案或局部使用（如 MarkText、QQ、
  ProtonUP、Kelivo、夸克、RustDesk、ToDesk）。重新上色、去底座、只取
  子元素、重绘等记在 `图案修改/局部使用`，并写入 `图案处理记录`。
- 整图入容器必须把背景适配到 squircle，不能在容器内留下透明边距或白边。

### 6. 处理记录与复现

[`processing/processing.csv`](processing/processing.csv) 是每个图标的处理记录；
[`processing/processing.md`](processing/processing.md) 说明各列和作图痕迹图例。
`processing/traces/` 有 156 张图（每个真实源文件一张），标出近似形状、质心、
偏移和记录参数。

![图标尺寸梯](preview/icon-sizes.png)

构建/提取流水线在 [`tools/`](tools/)：

```sh
export BEZELINE_WORK=/share/Icon/Bezeline-work   # 可选；默认用上一级的 Bezeline-work
python3 tools/extract_review_arts.py   # 需要时重新提取图案
python3 tools/prepare_vector_sources.py  # 把图案整理/描摹为 vector_src/ 下的矢量源
python3 tools/build_theme.py           # 按矢量源与配置构建 SVG
python3 tools/sync_repo.py             # 同步到 src/apps + alternative/
python3 tools/make_preview.py          # 重生成 preview/
python3 tools/generate_maintenance.py  # 重生成 processing.csv + traces/
```

逐图标配置在 `tools/build_theme.py`（`ART_OVERRIDE`、`MODE_OVERRIDE`、
`BBOX_OVERRIDE`、`SAFE_OVERRIDE`、`PLATE_OVERRIDE`、`WHITE_ICON_COLORS`
等）；光学 keyline 常数与 `compute_keyline_geometry` 位于
`tools/bezeline_geometry.py`。`prepare_vector_sources.py` 把官方/本地矢量
Logo 或手绘矢量稿（`Bezeline-work/handdrawn/<name>.svg`，最高优先级）写入
`Bezeline-work/vector_src/`（每个源一个规范化 SVG，viewBox 对应图案画布），
适用于原图是矢量或已获重绘批准的图标；不使用自动描摹。原图是位图且未获
重绘批准的图标跳过该步，由 `build_theme.py` 把位图以 PNG data URI 嵌入容器
（见 `tools/source_materials.py`）；矢量图标则直接嵌入矢量内容，仅把矢量
临时渲染成 PNG 用于几何与分类测量。`verify.py` 禁止源 SVG 含 `<image>` 或
base64 位图，除非 `processing.csv` 把该图标标为位图嵌入。
`build_theme.py` 把五色（蓝色在前）SVG 写到
`Bezeline-work/theme/alternative/<color>/`，`sync_repo.py` 复制到仓库的
`alternative/<color>/`（使用自然源文件名，如 `alternative/blue/GNOME-Software.svg`），
8 个白色图标的默认软链指向 `alternative/blue/`；
`verify.py` 同时检查全部五个 alternative 目录。原版素材与中间文件保留在 `Bezeline-work/`；
发布仓库保存图标源文件、工具、处理记录、作图痕迹与预览图，足以从原版图标复现。
对比实验在结论写入 `processing.csv` 与作图痕迹后已删除。

### 7. 验证

声称某个图标完成前：跑构建、同步仓库、安装到 `~/.local/share/icons/Bezeline`，
用 `Gtk.IconTheme.lookup_icon` 确认每个 ID 都解析到已安装 SVG，检查容器边界，
再用 `tools/generate_maintenance.py` 重生成 `processing/processing.csv` 和
`processing/traces/`，并用 `tools/generate_artwork_licenses.py` 重生成
`processing/artwork-licenses.csv`。`install.sh [--color COLOR]` 只依赖 bash
和 coreutils（不用 `rsync`）：把 `scalable/apps` 软链展开为普通 SVG，
白色图标按所选颜色（默认蓝）替换 `alternative/blue` 路径后复制，同时复制
`LICENSE` 和 `licenses/`，再重建缓存；缓存更新失败按错误处理。让 `gtk-update-icon-cache`
报错的是安装目录中未登记的 `src/` 目录，不是源文件名空格。用
`tools/verify.py` 检查结构/许可登记，用 `tools/verify_render.py` 检查全部暴露
ID 能被 Rsvg 渲染，用 `xvfb-run -a tools/verify_gtk.py gtk3|gtk4` 做 GTK 查找
检查；不要把旧的 `icon-theme.cache` 提交进仓库。目前只有浅色主题；暗色和
UI/symbolic 图标属于后续工作。
