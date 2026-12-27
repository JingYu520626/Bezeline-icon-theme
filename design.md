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
  sizing geometry are vector; the application artwork embedded in the SVG is
  a base64 PNG. Embedded artwork is kept at its source resolution (typically
  256 or 512 px), so sharpness beyond that is limited by the source image.
  Per-icon provenance and artwork licence status are tracked in
  `processing/artwork-licenses.csv`.
- 84 real SVG sources; `scalable/apps/` exposes 94 IDs via symlinks (the
  generator working set has 85 entries: 84 real sources + 1 alias, plus 9
  extra Clash-family aliases). 77 are logo (LOGO) icons, including 74 sized
  by a shape approximation and 3 by an alpha-weighted centroid; 7 are
  whole-image (TILE) icons (all approved background-adapted exceptions);
  1 is an alias in the generator set.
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
| Safe area | `126 × 126`, centred at `(96, 96)` → `33..159`; a visual guide, not a hard crop |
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

The pattern is scaled so that its chosen main-shape dimension fills the safe
area (`SAFE_OVERRIDE` may lower or raise this per icon), then positioned by
its anchor. The safe area is a guide, not a crop.

Anchor choice order:

1. **bbox centre** (default): the main shape's bounding box is centred.
2. **alpha-weighted centroid** (`CENTROID_CENTER`) when the bbox centre
   visibly misbalances the artwork. Current examples: ExtensionManager,
   MarkText and DeepSeek Harness. The centroid is
   `(Σx·α/Σα, Σy·α/Σα)` in art pixels; the value is recorded in
   `processing.csv`.
3. **another explicit anchor** (`VISUAL_CENTER`, or a documented manual
   rule) only when neither bbox nor centroid works. `org.gnome.Software`
   uses a horizontal λ = 0.5 blend of bbox-centre and centroid coordinates,
   with the vertical bbox centre. Every such use is recorded per icon.

The centroid rule overrides the generic shape approximation for icons where
it is enabled. There is no global optical upward shift.

#### Main-shape approximation

For icons with an exposed protruding part, or where the whole silhouette is
not a good sizing unit, choose the main shape and approximate it as:

- **Rectangle / trapezoid (bbox)** when the main outline has at least two
  fully horizontal or vertical straight edges, or a clear aspect ratio
  (non-nearly-square; screening threshold ≥ 1.4). Long or asymmetric examples
  include Tencent Meeting, the WPS W mark, Rime's glyph and Bilibili's pink
  wordmark (the white TV is excluded from sizing).
- **Minimum enclosing circle (MEC)** otherwise: fit the main shape after
  excluding protrusions, then use the circle's square bbox
  `(cx-r, cy-r, cx+r, cy+r)` as the sizing box, with diameter `2r` equal to
  the safe area. Examples: Firefox (tail excluded), OBS (own white rim
  removed), Ohvital Map (upper-right tab excluded), QQ-like overlaps,
  Kelivo, ProtonUP, Lutris (head excluded), RustDesk, ToDesk, Waydroid
  (antennae excluded), Baidu Netdisk (cloud core; bottom bar edge-hugging).
- **Trapezoid** when a two-parallel-vertical-side approximation is judged
  better. GIMP uses the left vertical x=0 (y 65..200), right vertical x=256
  (y 8..240), bbox 256×232, scaling 126/256.

Protrusions (e.g. Krita's brush, Steam's left rod, Arke's wing, Firefox's
tail, ProtonUP's arrow above the core, Waydroid's antennae, GNOME Logs'
magnifier handle, GNOME TextEditor's pencil tail) are excluded from sizing
and may extend beyond the 126 guide, but stay inside the container unless an
approved edge-hugging rule says otherwise. Edge-hugging parts (Baidu
Netdisk's bottom bar, HustNetworkAuth's white lower wave, Steam's left rod)
are excluded from approximation/centroid and may sit flush against the
container edge.

`SAFE_OVERRIDE` currently includes: MarkText 114; SPlayer-Next 120; Bilibili
132; Arke 120; Waydroid 120; GNOME Logs 120; GNOME TextEditor 120; GNOME
Tweaks 114; Motrix 104; `org.gnome.Software` uses `SAFE_FIT` with 126. Float
overrides are recorded in `processing.csv`.

### 4. Whole-image exceptions

![Background exceptions](preview/backgrounds.png)

Embedding an unmodified rounded tile is normally forbidden (white fringes
and aliasing against the squircle). Exceptions are allowed only after per-icon
review and background adaptation, recorded as `TILE` in `processing.csv`:

- **Approved and background-adapted (7)**: HustNetworkAuth (original layout,
  blue plate `#1E4DB5` + gradient, transparent screen/avatar shapes, white
  wave flush to the bottom), BakaXL (three-blue background redrawn to fill
  the square, "9" untouched), Koodo Reader (dark gradient redrawn, original
  layout kept) and the four WPS components (matched plate colours filling
  clip seams).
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

### 5. Colour, background and modification policy

- Default surface: `#F6F6F3`; transparent-background logos keep their
  colours. Brand-coloured surfaces may be kept and rebuilt in the container.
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
columns and trace legend. `processing/traces/` holds 84 annotated trace
images (one per real source), showing the approximation shape, centroid,
offsets and the recorded parameters.

![Icon size ladder](preview/icon-sizes.png)

The build/extraction pipeline lives in [`tools/`](tools/):

```sh
export BEZELINE_WORK=/share/Icon/Bezeline-work   # optional; default is ../Bezeline-work
python3 tools/extract_review_arts.py   # optional re-extraction of artwork
python3 tools/build_theme.py           # build built SVG from sources/config
python3 tools/sync_repo.py             # copy built SVG into src/apps
python3 tools/make_preview.py          # regenerate preview/
python3 tools/generate_maintenance.py  # regenerate processing.csv + traces/
```

`tools/build_theme.py` holds the per-icon configuration (`ART_OVERRIDE`,
`MODE_OVERRIDE`, `BBOX_OVERRIDE`, `SAFE_OVERRIDE`, `PLATE_OVERRIDE`,
`CENTROID_CENTER`, `VISUAL_CENTER`, `SAFE_FIT`, …). Source artwork and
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
with `tools/generate_artwork_licenses.py`. `install.sh` needs only bash and
coreutils (no `rsync`): it dereferences the `scalable/apps` symlinks into
regular SVG files, copies `LICENSE` and `licenses/`, and then regenerates the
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
  容器、渐变、阴影、描边和定尺几何是矢量；SVG 内嵌的应用图案是 base64 PNG，
  并保持源分辨率（常见 256 或 512 像素），超大尺寸的清晰度受源图限制。
  每个 ID 的图稿来源与许可状态记录在 `processing/artwork-licenses.csv`。
- 84 个真实 SVG 源文件；`scalable/apps/` 通过软链暴露 94 个 ID（生成器
  工作集 85 项：84 个真实源文件 + 1 个别名，另有 9 个 Clash 系别名）。
  其中 77 个 LOGO 图标（74 个按形状近似定尺，3 个按 alpha 加权质心定尺）、
  7 个整图入容器（TILE）图标、生成器集合中 1 个别名。
- 目前只有浅色主题；暗色变体后续再做。不含 UI/symbolic 图标，缺失时通过
  `Inherits=Adwaita,breeze,hicolor` 回退。

### 2. 容器几何

| 项目 | 值 |
| --- | --- |
| 画布 | `192 × 192` |
| 形状 | Dux squircle，底板宽 `168.006` |
| 放置变换 | `translate(12, 11.9058) scale(2.62509375)` |
| 默认底色 | `#F6F6F3` |
| 安全区 | `126 × 126`，中心 `(96, 96)` → `33..159`；是视觉引导，不是硬裁剪 |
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

图案按其选定的主形尺寸缩放，使主形撑满安全区（`SAFE_OVERRIDE` 可按图标
减小或增大），再用锚点定位。安全区只是引导，不是裁剪。

锚点选择顺序：

1. **bbox 中心**（默认）：主形的外接框中心居中。
2. **alpha 加权质心**（`CENTROID_CENTER`）：当 bbox 中心在视觉上明显失衡时
   改用质心。当前例子：ExtensionManager、MarkText、DeepSeek Harness。
   质心为美术像素中的 `(Σx·α/Σα, Σy·α/Σα)`，数值记在 `processing.csv`。
3. **其他显式锚点**（`VISUAL_CENTER` 或记录在案的人工规则）：只有 bbox
   与质心都不适用时才使用。`org.gnome.Software` 水平取 bbox 中心与质心的
   中点（λ = 0.5），垂直取 bbox 中心；每个例子逐图标记录。

启用质心定尺的图标，质心规则覆盖一般形状近似规则；不做全局光学上移。

#### 主形近似

对带有外露突出部、或整个轮廓不适合直接定尺的图标，选取主形后近似为：

- **矩形/梯形（bbox）**：主形轮廓已有至少两条完全水平或垂直的直边，或
  有明显长宽比（非近方形，初筛阈值 ≥ 1.4）。例子：腾讯会议、WPS W 标记、
  Rime 字形、Bilibili 粉色字样（白色小电视不参与定尺）。
- **最小外接圆（MEC）**：其余情况在排除突出部后拟合主形，取圆的正方形外接框
  `(cx-r, cy-r, cx+r, cy+r)` 为定尺框，直径 `2r` 等于安全区。例子：
  Firefox（排除尾）、OBS（去掉自带白环）、奥维地图（排除右上小角）、
  QQ 一类、Kelivo、ProtonUP、Lutris（排除头部）、RustDesk、ToDesk、
  Waydroid（排除天线）、百度网盘（云朵核心；底条贴边）。
- **梯形**：当两条纵向平行边的近似更合适时使用。GIMP 左竖边 x=0
  （y 65..200）、右竖边 x=256（y 8..240），bbox 256×232，缩放 126/256。

突出部（如 Krita 画笔、Steam 左杆、Arke 翅膀、Firefox 尾、ProtonUP 上伸箭头、
Waydroid 天线、GNOME Logs 放大镜柄、GNOME TextEditor 铅笔尾）不参与定尺，
可以超出 126 安全区，但除非贴边规则另有明确记录，不得越出容器。贴边部件
（百度网盘底条、校园网认证底部白波纹、Steam 左杆）不参与近似或质心计算，
可以贴住容器边缘。

当前 `SAFE_OVERRIDE`：MarkText 114；SPlayer-Next 120；Bilibili 132；
Arke 120；Waydroid 120；GNOME Logs 120；GNOME TextEditor 120；
GNOME Tweaks 114；Motrix 104；`org.gnome.Software` 使用 `SAFE_FIT` 与
126。其余例外逐项记录在 `processing.csv`。

### 4. 整图入容器例外

![背景适配例外](preview/backgrounds.png)

一般禁止把未处理的圆角 tile 整张塞进容器（会出现白边和 squircle 锯齿）。
只有逐图标审核并完成背景适配后才允许，在 `processing.csv` 中记为 `TILE`：

- **已批准并完成背景适配（7 个）**：校园网认证（原布局，蓝底板 `#1E4DB5`
  + 渐变，屏幕/头像蓝色形状改透明，白波纹贴底）、BakaXL（三条蓝色背景
  按原图重绘铺满，“9”不动）、Koodo Reader（深灰渐变重绘，保留原布局）、
  WPS 四件套（主色底板填补 clip 缝）。
- **百度网盘** 已不是 TILE：中央云朵核心按最小外接圆定尺（安全区 126），
  下方独立红蓝条作为贴边部件贴住容器底边，与核心同比例缩放；完整图案保持
  原比例与相对布局，只整体下移使底条底部落在容器底边上。
- **Motrix** 已不是 TILE：中央白色驱动器是核心图案（矩形定尺，安全区
  104）；外圈紫色套环按 squircle 重绘，缩放 0.921875，留窄白边，并保留
  原版边框交界纹理（外缘浅紫带、内嵌深紫线）与核心投影。

### 5. 颜色、背景与修改口径

- 默认底色 `#F6F6F3`；透明背景图案保留原色。品牌色底可以保留并在容器中重建。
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
`processing/traces/` 有 84 张图（每个真实源文件一张），标出近似形状、质心、
偏移和记录参数。

![图标尺寸梯](preview/icon-sizes.png)

构建/提取流水线在 [`tools/`](tools/)：

```sh
export BEZELINE_WORK=/share/Icon/Bezeline-work   # 可选；默认用上一级的 Bezeline-work
python3 tools/extract_review_arts.py   # 需要时重新提取图案
python3 tools/build_theme.py           # 按配置构建 SVG
python3 tools/sync_repo.py             # 同步到 src/apps
python3 tools/make_preview.py          # 重生成 preview/
python3 tools/generate_maintenance.py  # 重生成 processing.csv + traces/
```

逐图标配置在 `tools/build_theme.py`（`ART_OVERRIDE`、`MODE_OVERRIDE`、
`BBOX_OVERRIDE`、`SAFE_OVERRIDE`、`PLATE_OVERRIDE`、`CENTROID_CENTER`、
`VISUAL_CENTER`、`SAFE_FIT` 等）。原版素材与中间文件保留在 `Bezeline-work/`；
发布仓库保存图标源文件、工具、处理记录、作图痕迹与预览图，足以从原版图标复现。
对比实验在结论写入 `processing.csv` 与作图痕迹后已删除。

### 7. 验证

声称某个图标完成前：跑构建、同步仓库、安装到 `~/.local/share/icons/Bezeline`，
用 `Gtk.IconTheme.lookup_icon` 确认每个 ID 都解析到已安装 SVG，检查容器边界，
再用 `tools/generate_maintenance.py` 重生成 `processing/processing.csv` 和
`processing/traces/`，并用 `tools/generate_artwork_licenses.py` 重生成
`processing/artwork-licenses.csv`。`install.sh` 只依赖 bash 和 coreutils
（不用 `rsync`）：把 `scalable/apps` 软链展开为普通 SVG，复制 `LICENSE` 和
`licenses/`，再重建缓存；缓存更新失败按错误处理。让 `gtk-update-icon-cache`
报错的是安装目录中未登记的 `src/` 目录，不是源文件名空格。用
`tools/verify.py` 检查结构/许可登记，用 `tools/verify_render.py` 检查全部暴露
ID 能被 Rsvg 渲染，用 `xvfb-run -a tools/verify_gtk.py gtk3|gtk4` 做 GTK 查找
检查；不要把旧的 `icon-theme.cache` 提交进仓库。目前只有浅色主题；暗色和
UI/symbolic 图标属于后续工作。
