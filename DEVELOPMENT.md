# Bezeline development notes / 开发文档

[English](#english) | [中文](#中文)

## English

Development documentation for Bezeline: repository layout, icon naming, build
and extraction pipeline, processing records, and install verification details.
User-facing overview, previews and installation instructions are in
[README.md](README.md).

### Install details and verification

`Inherits=Adwaita,breeze,hicolor` in `index.theme` supplies missing application,
UI and symbolic icons (Adwaita on GNOME, Breeze on KDE, then hicolor). There are
no fixed-size directories. `install.sh [--color blue|green|orange|purple|red]`
needs only bash and coreutils (no `rsync`): it copies `scalable/apps` symlinks
as regular SVG files while dereferencing them, substituting the chosen colour
for the `alternative/blue` part of white-icon links (default blue), installs
`index.theme`, `LICENSE` and `licenses/`, and
refuses to replace a non-empty directory that is not already a Bezeline
installation. `src/`, `alternative/`, `processing/`, `preview/`, `tools/` and
repository docs are not installed. `gtk-update-icon-cache` rejects the directory when an extra,
unregistered `src/` directory is present, so installs must not contain it; a
failed cache update is treated as an error. `./uninstall.sh [DEST]` removes
only a directory whose `index.theme` declares `Name=Bezeline` and does not
change GSettings.

Dependencies for the **build/verification tools** (the installed theme itself
has no runtime dependencies beyond GTK's SVG loading):

- Python 3.10+ with Pillow and NumPy — `pip install -r requirements.txt`.
- SVG rendering (preview, traces, `verify_render.py`): PyGObject with Rsvg 2.0
  and pycairo. Debian/Ubuntu: `python3-gi python3-cairo gir1.2-rsvg-2.0`
  (plus `librsvg2-bin`); Fedora: `python3-gobject python3-cairo librsvg2`.
- Optional GTK lookup checks: PyGObject typelibs `gir1.2-gtk-3.0` /
  `gir1.2-gtk-4.0` (Debian/Ubuntu) or `gtk3`/`gtk4` (Fedora). Without a
  display, run them under `xvfb-run -a` (package `xvfb` / `xorg-x11-server-Xvfb`).
- Shell scripts need bash, coreutils, `gtk-update-icon-cache` (optional) and
  `gsettings` (optional, for activation).

Verification from the repository root:

```sh
python3 tools/verify.py                 # structure, CSV, traces, licence-register coverage
python3 tools/generate_artwork_licenses.py   # regenerate the per-ID licence register
python3 tools/verify_render.py          # Rsvg rendering of every exposed ID
./install.sh --no-activate "$RUNNER_TEMP/xdg/icons/Bezeline"
XDG_DATA_HOME="$RUNNER_TEMP/xdg" python3 tools/verify_gtk.py gtk3
XDG_DATA_HOME="$RUNNER_TEMP/xdg" python3 tools/verify_gtk.py gtk4
```

The same structure check, artwork-register sync, Rsvg render, installer/cache
smoke test (including `LICENSE` and `licenses/Dux-MIT.txt`), GTK 3/GTK 4
lookups and uninstall smoke test run in GitHub Actions
(`.github/workflows/verify.yml`). Direct lookup equivalent for GTK 3:

```python
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
Gtk.IconTheme.get_default().lookup_icon('firefox', 96, 0)
```

### Current state (2026-12-31)

- 156 unique real SVG source names: 148 in `src/apps/`, plus the 8 white-icon
  sources stored in all five colours under `alternative/{blue,green,orange,purple,red}/`
  (40 SVGs). `scalable/apps/` exposes 260 icon IDs via symlinks; the 8
  white-icon symlinks point to `alternative/blue/` by default.
- The generator's working set has 157 entries (156 real sources + 1 alias
  `deepseek-harness-desktop`), plus 103 extra aliases that share existing
  source SVGs (Clash family, desktop-file IDs, etc.).
- Artwork material (`素材类型` / `原图尺寸` / `图案复杂度` columns): 119 vector
  rows (118 icons + alias) and 38 bitmap-original icons. 18
  bitmap-original icons embed the original PNG data URI in the container SVG:
  8 complex patterns embedded directly (DBeaver, Firefox, Koodo Reader, Kelivo,
  XMind, Nutstore, MediaWriter, GNOME Boxes) and 10 simple patterns the user
  declined to redraw (animeko, QQ, PUPGUI2, Quark Drive, Slack, Telegram
  Desktop, Timeshift, ToDesk, Venera Next, Waydroid), kept embedded as
  bitmaps. 20 approved bitmap redraws stay pure vector: the earlier 14 plus
  Ovital Map, Clash Verge, gThumb, OnlyOffice, Rime (cursive 裘 glyph) and
  Bilibili (white version). Size plays no role.
- 145 logo icons and 11 whole-image (`TILE`) icons. 141 of the 145 logo icons
  use the optical-keyline rule (`S=108`, circle 120, rectangle ratio 0.8,
  aspect growth `k=0.09`, `e0=0.25`, 1.5 px container-clearance guard);
  the other 4 are documented LOGO exceptions (Steam, Baidu Netdisk and
  Motrix legacy geometry, plus Executable's full-bleed crop: the hand-drawn
  512 two-gear art maps 1:1 onto the squircle plate with `SAFE_OVERRIDE=168`,
  no optical keyline). All 11 TILE icons are
  approved, background-adapted exceptions (HustNetworkAuth, BakaXL, Koodo
  Reader, the four WPS components, gThumb, Warehouse, KOOK and Plasma System
  Monitor, whose original dark square + green waveform tile is clipped by the
  squircle over an edge-sampled `#424649` → `#36393C` → `#498D48` gradient plate). Baidu Netdisk is now a logo: its cloud
  core is MEC-sized and its detached bottom bar is edge-hugging at the
  container bottom, scaled together with the core.
- White/light artwork uses a five-colour plate family. All five colours —
  blue `#0067DF` (default), green `#2EAA79`, orange `#D49057`, purple
  `#8231BF`, red `#D33068` — live in `alternative/<color>/` for GNOME
  Software (full shopping-bag artwork), Decibels, Logs, Yelp, Disk Utility,
  Weather, Calendar and Settings. The repository stores all 40 SVGs; the white-icon
  symlinks default to `alternative/blue/`, and
  `install.sh --color <blue|green|orange|purple|red>` installs the chosen
  colour (default blue). The repository's `alternative/` directory itself is
  not installed. Application-owned backgrounds are preserved (e.g. Boxes
  uses the green PCB artwork from its welcome page on a `#241F31` plate,
  gThumb keeps its blue framed tile as a TILE with `#5E6AFE` squircle
  plate). Warehouse is a TILE with its drawer pattern redrawn on a full 512
  canvas: the light-blue 8-frame (outer frame + middle bar) is a uniform
  14-canvas-px band following the Dux squircle via the `#62A0EA` plate, with
  the drawer panels clipped to the inward squircle offset; LossLessCut's
  drop shadow is extended down-right to the container edge along its
  original 45° boundary ray, leaving the top-right corner unshadowed.
- Light theme only; a dark variant is planned later. UI and symbolic icons
  are not included and fall back to Adwaita.

### Repository layout

```
Bezeline-icon-theme/
├── README.md            project overview, previews and installation
├── DEVELOPMENT.md       this development documentation (bilingual)
├── design.md            bilingual design specification
├── install.sh           install/activate script, or install to a custom DEST
├── uninstall.sh         remove an installed Bezeline directory (explicit)
├── requirements.txt     Python packages for the build/maintenance tools
├── index.theme          GTK icon theme metadata
├── LICENSE              MIT licence for Bezeline's own code/docs
├── CREDITS.md           artwork sources, references and trademark notice
├── licenses/            third-party licence texts (Dux Icons MIT, …)
├── preview/             README/design illustrations (hero, gallery, geometry, …)
├── alternative/         white-icon plate colours: blue/green/orange/purple/red (5×8 SVGs; blue is default; not installed)
├── processing/
│   ├── processing.md    processing-table guide and trace legend
│   ├── processing.csv   per-icon sizing, background and reproduction records
│   ├── artwork-licenses.csv   per-ID artwork provenance/licence register
│   └── traces/          annotated sizing traces (156, one per unique source SVG)
├── scalable/apps/       symlinks only; names are the IDs used by applications
├── src/apps/            real, hand-named SVG sources (148 files; white icons live under alternative/blue)
├── .github/workflows/   verify.yml — structure, render, GTK and installer checks
└── tools/               container template and the build/extraction pipeline
    ├── container.svg    reusable Dux squircle container
    ├── render_svg.py    SVG → PNG renderer (PyGObject/Rsvg)
    ├── collect_sources.py
    ├── extract_review_arts.py
    ├── prepare_vector_sources.py  collect hand-drawn/official vector artwork into vector_src/
    ├── vector_svg.py     SVG normalisation / namespace-prefix helpers
    ├── build_theme.py
    ├── bezeline_geometry.py  optical-keyline constants and geometry
    ├── sync_repo.py
    ├── make_preview.py
    ├── generate_maintenance.py
    ├── generate_artwork_licenses.py
    ├── verify.py        structure and records check (stdlib)
    ├── verify_render.py Rsvg render of all exposed IDs
    └── verify_gtk.py    GTK 3 / GTK 4 lookup of all exposed IDs
```

### Naming

`src/apps/` contains natural-language names and no symlinks; the 8
white-icon sources are instead stored under `alternative/blue/` (and their
five colour variants under `alternative/<color>/`). Domestic
software may use short Chinese names (`百度网盘.svg`, `夸克网盘.svg`,
`微信.svg`, `腾讯会议.svg`, `校园网认证.svg`); long but low-information names
are shortened (`OnlyOffice.svg`, `Ubisoft-Connect.svg`, `Rime.svg`). Common
brand names keep their usual spelling (`QQ.svg`, `deepseek-harness.svg`,
`clash.svg`).

`scalable/apps/` contains only symlinks, named for the IDs applications
actually use; new applications get reverse-domain IDs. The 8 white-icon
symlinks point to `alternative/blue/` (8 white-icon IDs) by default. Third-party client
IDs point to the shared source (`quark-drive-lite-tauri` → `夸克网盘.svg`,
`lutris_ubisoft-connect` → `Ubisoft-Connect.svg`). Aliases share one source:

| Icon IDs | Source file |
| --- | --- |
| `deepseek-harness`, `deepseek-harness-desktop` | `src/apps/deepseek-harness.svg` |
| `clash-verge` and common Clash-family IDs | `src/apps/clash.svg` |

The complete mapping is the set of symlinks in `scalable/apps/` and the
`源文件` column of `processing/processing.csv`.

### Processing and reproduction

`processing/processing.csv` records, for every icon, the original source,
its material type (`素材类型`: vector/bitmap) and original bitmap size
(`原图尺寸`), plate/background, figure-ground colour swap, artwork modification or partial
use, extraction/redraw recipe, safe-zone size, approximation shape and
parameters, centroid/anchor override, protrusions and edge-hugging parts,
status and the matching trace. `processing/processing.md` documents the
columns and the trace legend. `processing/artwork-licenses.csv` is the
per-ID artwork provenance/licence register generated by
`tools/generate_artwork_licenses.py`; third-party brand artwork is explicitly
marked `待核实` until a licence or authorisation is actually verified (an
application's software licence or this repository's MIT licence does not by
itself grant artwork rights). `tools/verify.py` checks that every exposed ID
has a register row.

The pipeline that produced the icons is included in `tools/`:

```sh
export BEZELINE_WORK=/share/Icon/Bezeline-work   # optional; default is ../Bezeline-work
python3 tools/extract_review_arts.py
python3 tools/prepare_vector_sources.py
python3 tools/build_theme.py
python3 tools/sync_repo.py
python3 tools/make_preview.py
python3 tools/generate_maintenance.py
python3 tools/generate_artwork_licenses.py
```

Artwork routing follows the original material and pattern complexity
(`tools/source_materials.py`, mirrored in the `素材类型` / `原图尺寸` /
`图案复杂度` columns of
`processing/processing.csv`):

* original artwork is vector (official or local SVG) -> pure-vector workflow;
* original artwork is a bitmap and has been approved for redrawing
  (`APPROVED_REDRAW`) -> hand-drawn vector artwork in
  `Bezeline-work/handdrawn/<name>.svg` (see `Bezeline-work/handdrawn/README.md`
  for the authoring/checking workflow); `prepare_vector_sources.py` prefers
  those files, then official/local vector logos;
* original artwork is a bitmap whose pattern is complex (`COMPLEX_BITMAP`:
  3D shading, gradients, texture, illustration, detailed wordmark/mascot,
  etc.) -> embed the original bitmap into the container SVG as a PNG data URI
  directly; there is no size threshold;
* original artwork is a bitmap whose pattern is simple (only straight lines
  and uniform curves) -> ask the maintainer before hand-redrawing; never
  redraw silently. Until a redraw is approved these icons are embedded as
  bitmaps too. If the maintainer declines the redraw (`NO_REDRAW`), the bitmap
  stays embedded permanently; `source_materials.pending_redraw_names()` lists
  only still-undecided simple icons (currently none).

Build scripts use Python 3 with Pillow and NumPy (`requirements.txt`);
`prepare_vector_sources.py` also needs the `potrace` CLI only for the XMind
fallback rebuild (`potrace` package on Fedora; `apt install potrace` on Debian/Ubuntu);
`render_svg.py` needs PyGObject/Rsvg and pycairo. Run the scripts with an
interpreter that has those Python packages (for example
`~/.local/share/phd-venv/bin/python`); the scripts pick the system Python for
Rsvg rendering automatically, or honour `BEZELINE_RENDER_PY`. The delivered
`verify.py` enforces this routing: a source SVG containing an `<image>`
element or base64 payload is rejected unless `processing.csv` marks its icon
as a bitmap-embedding icon (`素材类型=位图` and in
`source_materials.embeds_bitmap`); every other source SVG must stay pure
vector. The unembedded bitmaps live in `Bezeline-work/` (raw/source/art/
vector_png caches) and in the annotated `processing/traces/` reference
sheets. `sync_repo.py` writes the
regular sources to `src/apps/` and all five white-icon colours to
`alternative/<color>/`; `install.sh --color COLOR` selects the installed
colour. Source artwork and
intermediate files stay in `Bezeline-work/`; the repository contains the
reproducible records, scripts, sources and previews. The artwork register is
regenerated with:

```sh
python3 tools/generate_artwork_licenses.py
```

### Documentation

- [design.md](design.md) — container geometry, sizing, colour and background rules
- [processing/processing.md](processing/processing.md) — processing columns, trace legend and update workflow
- [processing/processing.csv](processing/processing.csv) — per-icon records
- [processing/artwork-licenses.csv](processing/artwork-licenses.csv) — per-ID artwork provenance and licence status
- [processing/traces/](processing/traces/) — annotated sizing traces
- [CREDITS.md](CREDITS.md) — artwork sources, reference projects and licences

### License

The Bezeline theme structure, documentation and scripts are MIT licensed
(see [LICENSE](LICENSE)). That licence does not cover third-party application
artwork or brands; provenance and per-icon licence status are recorded in
`processing/artwork-licenses.csv`, and third-party artwork is marked for
verification where no explicit licence has been confirmed. Dux Icons' MIT
notice is in [licenses/Dux-MIT.txt](licenses/Dux-MIT.txt) and is included in
installed themes.

## 中文

Bezeline 的开发文档：仓库结构、图标命名、构建与提取流水线、处理记录，
以及安装后的验证。面向使用者的介绍、预览和安装说明见 [README.md](README.md)。

### 安装细节与验证

`index.theme` 里的 `Inherits=Adwaita,breeze,hicolor` 负责补齐缺失的应用、UI 和
symbolic 图标（GNOME 用 Adwaita，KDE 用 Breeze，再回退 hicolor）。仓库没有固定
尺寸目录。`install.sh [--color blue|green|orange|purple|red]` 只依赖 bash 和
coreutils（不需要 `rsync`）：它把 `scalable/apps` 软链展开为普通 SVG 文件，
遇到白色图标软链时按所选颜色（默认 blue）复制
`alternative/<color>/` 下的对应文件；同时安装 `index.theme`、`LICENSE` 和
`licenses/`，并在覆盖前确认目标为空目录或已有的 Bezeline 安装；
`src/`、`alternative/`、`processing/`、`preview/`、`tools/` 和仓库文档不安装。
`gtk-update-icon-cache` 失败的实际原因是安装目录里残留了未登记的 `src/`
目录，不是源文件名空格；缓存更新失败现在按错误处理。`./uninstall.sh [DEST]`
只删除 `index.theme` 声明 `Name=Bezeline` 的目录，不会自动改 GSettings。

**构建/验证工具**依赖（安装后的主题本身只需 GTK 的 SVG 支持）：

- Python 3.10+、Pillow、NumPy：`pip install -r requirements.txt`。
- SVG 渲染（预览、定尺图、`verify_render.py`）：PyGObject + Rsvg 2.0 与
  pycairo。Debian/Ubuntu：`python3-gi python3-cairo gir1.2-rsvg-2.0`
  （另可装 `librsvg2-bin`）；Fedora：`python3-gobject python3-cairo librsvg2`。
- 可选 GTK 查找检查：PyGObject typelib（Debian/Ubuntu：`gir1.2-gtk-3.0`、
  `gir1.2-gtk-4.0`；Fedora：`gtk3`、`gtk4`）。无显示环境时用
  `xvfb-run -a`（软件包 `xvfb` / `xorg-x11-server-Xvfb`）。
- Shell 脚本需要 bash、coreutils；`gtk-update-icon-cache`（可选）和
  `gsettings`（可选，用于切换主题）。

在仓库根目录验证：

```sh
python3 tools/verify.py                 # 结构、CSV、定尺图、许可登记覆盖
python3 tools/generate_artwork_licenses.py   # 重新生成每 ID 图稿许可登记
python3 tools/verify_render.py          # 用 Rsvg 渲染所有暴露的图标 ID
./install.sh --no-activate "$RUNNER_TEMP/xdg/icons/Bezeline"
XDG_DATA_HOME="$RUNNER_TEMP/xdg" python3 tools/verify_gtk.py gtk3
XDG_DATA_HOME="$RUNNER_TEMP/xdg" python3 tools/verify_gtk.py gtk4
```

GitHub Actions（`.github/workflows/verify.yml`）会运行同样的结构检查、图稿登记
同步检查、Rsvg 渲染、安装/缓存快速验证（含 `LICENSE` 与
`licenses/Dux-MIT.txt`）、GTK 3/GTK 4 查找和卸载快速验证。GTK 3 的直接查找写法：

```python
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
Gtk.IconTheme.get_default().lookup_icon('firefox', 96, 0)
```

### 当前状态（2026-12-31）

- 156 个不重复的真实 SVG 源文件名：148 个在 `src/apps/`，8 个白色图标源文件以
  五色底板形式存放在 `alternative/{blue,green,orange,purple,red}/`（40 个
  SVG）。`scalable/apps/` 通过软链暴露 260 个图标 ID；8 个白色图标的软链
  默认指向 `alternative/blue/`。
- 生成器工作集 157 项（156 个真实源文件 + 1 个别名 `deepseek-harness-desktop`），
  另有 103 个额外别名共用已有源 SVG（Clash 系、桌面文件 ID 等）。
- 素材类型（`processing.csv` 的「素材类型」「原图尺寸」「图案复杂度」列）：
  119 行矢量（118 个图标 + 别名）、38 个位图原图图标。38 个位图原图中，18 个
  把原始位图以 PNG data URI 嵌入容器 SVG：8 个复杂图案直接嵌入（DBeaver、
  Firefox、Koodo、Kelivo、XMind、坚果云、MediaWriter、GNOME Boxes），10 个
  简单图案待请示重绘（animeko、QQ、PUPGUI2、夸克网盘、Slack、Telegram Desktop、
  Timeshift、ToDesk、Venera Next、Waydroid），获批前同样先嵌入位图；20 个
  位图原图已获重绘批准保持纯矢量（此前 14 个 + 奥维地图、Clash Verge、gThumb、
  OnlyOffice、Rime 草书“裘”、Bilibili 白色版）。10 个简单图案用户已明确不
  重绘（`NO_REDRAW`），保持位图嵌入；不再按尺寸判断。
- 145 个 LOGO 图标、11 个整图入容器（TILE）图标。其中 141 个 LOGO 使用
  光学 keyline 规则（`S=108`、圆 120、矩形短长边比 0.8、长宽比增长
  `k=0.09`、`e0=0.25`、1.5 px 容器余量保护），另 4 个为记录在案的
  LOGO 例外（Steam、百度网盘、Motrix 的遗留几何，以及 Executable 的
  满幅贴边裁切：手绘 512 双齿轮画布 1:1 映射到 squircle 底板，
  `SAFE_OVERRIDE=168`，无光学 keyline）。11 个 TILE 均已获批准
  并完成背景适配（校园网认证、BakaXL、Koodo Reader、WPS 四件套、gThumb、Warehouse、KOOK、Plasma System Monitor；
  后者保留原图深灰方形+绿色波形整图并按容器 squircle 裁切，底板为按原图边缘取样的
  `#424649` → `#36393C` → `#498D48` 纵向渐变）。
  百度网盘已改为 LOGO：中央云朵核心按最小外接圆定尺，下方独立红蓝条作为
  贴边部件贴容器底边，与核心同比例联动。
- 白色/浅色图案使用五色底板族：蓝 `#0067DF`（默认）、绿 `#2EAA79`、橙
  `#D49057`、紫 `#8231BF`、红 `#D33068` 全部存放在 `alternative/<color>/`，
  用于 GNOME Software（完整购物袋图案）、Decibels、Logs、Yelp、磁盘、天气、
  日历、Settings（原本白色齿轮）。仓库保存 40 个 SVG；白色图标软链默认指向 `alternative/blue/`，
  `install.sh --color <blue|green|orange|purple|red>` 安装时选取颜色（默认蓝）。
  仓库的 `alternative/` 目录本身不安装。应用自带背景保留（Boxes 使用欢迎页绿色 PCB 图案配 `#241F31` 底板，gThumb 保持蓝色
  圆角方形整图 TILE 并以 `#5E6AFE` squircle 底板重绘）。Warehouse 为 TILE，抽屉图案在 512 画布上按 Dux squircle 重绘：浅蓝 8 字框（外框+中横条）做成等宽 14 画布像素的带并透出 `#62A0EA` 底板，抽屉面板按内缩 squircle 裁切；LossLessCut 的阴影沿原 45° 边界射线向右下扩展至容器边缘，右上角不铺阴影。
- 目前只有浅色主题；暗色变体计划后续整理。不含 UI/symbolic 图标，
  缺失时回退 Adwaita。

### 仓库结构

```
Bezeline-icon-theme/
├── README.md            项目介绍、预览与安装
├── DEVELOPMENT.md       本开发文档（中英双语）
├── design.md            设计规范（中英双语）
├── install.sh           安装/切换脚本（或安装到指定目录）
├── uninstall.sh        卸载已安装的 Bezeline 目录（显式操作）
├── requirements.txt    构建/维护工具的 Python 依赖
├── index.theme          GTK 图标主题元数据
├── LICENSE              Bezeline 自有代码/文档的 MIT 许可
├── CREDITS.md           图案来源、参考项目与商标声明
├── licenses/            第三方许可文本（Dux Icons MIT 等）
├── preview/             README/设计文档用预览图（总览、几何图等）
├── alternative/         白色图标底板：blue/green/orange/purple/red（5×8 SVG；blue 为默认；不安装）
├── processing/
│   ├── processing.md    处理表说明与作图痕迹图例
│   ├── processing.csv   每个图标定尺、背景与复现记录
│   ├── artwork-licenses.csv   每个 ID 的图稿来源/许可登记
│   └── traces/          定尺作图痕迹（156 张，与唯一源 SVG 同名）
├── scalable/apps/       只放软链，名称为应用实际使用的 ID
├── src/apps/            真实 SVG 源文件（148 个，自然语言命名；白色图标在 alternative/blue）
├── .github/workflows/   verify.yml：结构、渲染、GTK 与安装检查
└── tools/               容器模板与构建/提取流水线
    ├── container.svg    可复用的 Dux squircle 容器模板
    ├── render_svg.py    SVG → PNG 渲染器（PyGObject/Rsvg）
    ├── collect_sources.py
    ├── extract_review_arts.py
    ├── prepare_vector_sources.py  把手绘/官方矢量图案整理到 vector_src/
    ├── vector_svg.py      SVG 规范化 / 命名空间前缀辅助
    ├── build_theme.py
    ├── bezeline_geometry.py  光学 keyline 常数与几何
    ├── sync_repo.py
    ├── make_preview.py
    ├── generate_maintenance.py
    ├── generate_artwork_licenses.py
    ├── verify.py        结构/记录检查（标准库）
    ├── verify_render.py 全部暴露 ID 的 Rsvg 渲染检查
    └── verify_gtk.py    GTK 3 / GTK 4 查找检查
```

### 命名

`src/apps/` 使用自然语言命名，内部不放软链；8 个白色图标源文件改放在
`alternative/blue/`（另见其余四色 `alternative/<color>/`）。国产软件可用简短中文名
（`百度网盘.svg`、`夸克网盘.svg`、`微信.svg`、`腾讯会议.svg`、
`校园网认证.svg`）；过长且信息量低的名称精简（`OnlyOffice.svg`、
`Ubisoft-Connect.svg`、`Rime.svg`）；常见品牌名保持常用写法
（`QQ.svg`、`deepseek-harness.svg`、`clash.svg`）。

`scalable/apps/` 只放软链，名称是应用实际使用的 ID；新应用使用反域名 ID。
8 个白色图标的软链默认指向 `alternative/blue/`。
第三方客户端的 ID 指向共用源文件（`quark-drive-lite-tauri` →
`夸克网盘.svg`、`lutris_ubisoft-connect` → `Ubisoft-Connect.svg`）；共用
图案的别名指向同一源文件：

| 图标 ID | 源文件 |
| --- | --- |
| `deepseek-harness`、`deepseek-harness-desktop` | `src/apps/deepseek-harness.svg` |
| `clash-verge` 及常见 Clash 系 ID | `src/apps/clash.svg` |

完整映射见 `scalable/apps/` 中的软链，以及 `processing/processing.csv`
的 `源文件` 列。

### 处理与复现

`processing/processing.csv` 为每个图标记录：原版来源、素材类型（矢量/位图）、
原图尺寸（位图的原始 W×H；矢量记 —）、底板/背景、是否交换
图案与背景颜色、图案修改/局部使用、图案处理记录、安全区大小、近似形状与参数、
质心/锚点覆盖、突出部或贴边部件、状态，以及对应的定尺图。
`processing/processing.md` 说明各列口径和作图痕迹图例。
`processing/artwork-licenses.csv` 是由 `tools/generate_artwork_licenses.py`
生成的每 ID 图稿来源/许可登记；第三方品牌图稿在取得并核实明确许可/授权前
一律标 `待核实`（应用自身代码的许可证或本仓库的 MIT 许可都不能代替图稿授权）。
`tools/verify.py` 会检查每个暴露 ID 都有登记行。

生成这些图标与记录的流水线位于 `tools/`：

```sh
export BEZELINE_WORK=/share/Icon/Bezeline-work   # 可选；默认用上一级的 Bezeline-work
python3 tools/extract_review_arts.py
python3 tools/prepare_vector_sources.py
python3 tools/build_theme.py
python3 tools/sync_repo.py
python3 tools/make_preview.py
python3 tools/generate_maintenance.py
python3 tools/generate_artwork_licenses.py
```

图案按原图素材类型与图案复杂度分流（`tools/source_materials.py`，并镜像到
`processing/processing.csv` 的「素材类型」「原图尺寸」「图案复杂度」三列）：

* 原图是矢量（官方或本机 SVG）→ 纯矢量工作流；
* 原图是位图、且已获重绘批准（`APPROVED_REDRAW`）→ 手绘矢量稿
  `Bezeline-work/handdrawn/<name>.svg`（绘制/校验流程见
  `Bezeline-work/handdrawn/README.md`），`prepare_vector_sources.py` 优先采用，
  其次官方/本机矢量 Logo；
* 原图是位图、图案复杂（`COMPLEX_BITMAP`：3D 明暗、渐变、纹理、插画、
  细节字标或吉祥物等）→ 直接把原始位图以 PNG data URI 嵌入容器 SVG，
  不再按尺寸判断；
* 原图是位图、图案简单（仅由直线和均匀曲线构成）→ 手绘重绘前先向维护者
  请示，绝不静默重绘；获批前同样先嵌入位图。名单见
  `source_materials.pending_redraw_names()`。若维护者明确不重绘
  （`NO_REDRAW`），位图永久保持嵌入；当前没有仍待请示的简单位图。

构建脚本需要 Python 3、Pillow 和 NumPy（见 `requirements.txt`）；
`prepare_vector_sources.py` 只在 XMind 后备重建时需要 `potrace` 命令行工具
（Fedora 安装 `potrace` 包，Debian/Ubuntu 为 `apt install potrace`）；
`render_svg.py` 需要 PyGObject/Rsvg 和 pycairo。请用装有上述 Python 包的
解释器运行脚本（如 `~/.local/share/phd-venv/bin/python`）；脚本会自动选择
带 Rsvg 的系统 Python 做渲染，也可用 `BEZELINE_RENDER_PY` 指定。
`verify.py` 执行上述分流：源 SVG 含 `<image>` 或 base64 载荷会被拒绝，除非
`processing.csv` 把该图标标为位图嵌入（「素材类型=位图」且在
`source_materials.embeds_bitmap` 中）；其余源 SVG 必须保持纯矢量。未嵌入的位图
只留在 `Bezeline-work/`（raw/source/art/vector_png 缓存）以及
`processing/traces/` 的定尺参考图里。`sync_repo.py` 把普通源文件
写到 `src/apps/`，把五色白色图标写到 `alternative/<color>/`；
`install.sh --color COLOR` 选取安装颜色。原版素材和中间文件留在
`Bezeline-work/`；发布仓库保存可复现的记录、脚本、图标源文件和预览图。
图稿许可登记用下列命令重新生成：

```sh
python3 tools/generate_artwork_licenses.py
```

### 文档

- [design.md](design.md) — 容器几何、定尺、颜色与背景规则
- [processing/processing.md](processing/processing.md) — 处理表列说明、作图痕迹图例与更新流程
- [processing/processing.csv](processing/processing.csv) — 每个图标的处理记录
- [processing/artwork-licenses.csv](processing/artwork-licenses.csv) — 每个 ID 的图稿来源与许可状态
- [processing/traces/](processing/traces/) — 定尺作图痕迹
- [CREDITS.md](CREDITS.md) — 图案来源、参考项目与许可

### 许可

Bezeline 的主题结构、文档与脚本采用 MIT 许可（见 [LICENSE](LICENSE)）。
该许可不涵盖第三方应用图案与品牌；各图标的来源与许可状态见
`processing/artwork-licenses.csv`（未确认明确许可的第三方图稿标为待核实）。
Dux Icons 的 MIT 声明保存在 [licenses/Dux-MIT.txt](licenses/Dux-MIT.txt)，也会
随主题安装到 `licenses/` 目录。
