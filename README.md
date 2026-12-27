# Bezeline

[English](#english) | [中文](#中文)

## English

![Bezeline preview: application icons inside one shared Dux squircle](preview/hero.png)

Bezeline is a Linux/GNOME application icon theme built around a single shared
Dux squircle container. Each icon keeps its application's original logo and
branding, while the container, surface, shadow, bezel and sizing rules are
unified. All icons are SVG and scale without fixed-size raster sets.

### Preview

![All icons in the current theme](preview/all-icons.png)

![Legibility at 128 down to 16 pixels](preview/icon-sizes.png)

![Sizing examples](preview/sizing.png)

![Whole-image background exceptions](preview/backgrounds.png)

### Install

```sh
rm -rf ~/.local/share/icons/Bezeline
cp -r Bezeline-icon-theme ~/.local/share/icons/Bezeline
gsettings set org.gnome.desktop.interface icon-theme Bezeline
```

`Inherits=Adwaita,hicolor` in `index.theme` supplies missing application, UI
and symbolic icons. There are no fixed-size directories. Icon-cache
generation is optional; some tools complain about cache keys for symlink
targets containing spaces. Do not keep `.icon-theme.cache` in the installed
theme; verify with GTK icon lookup instead:

```python
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
Gtk.IconTheme.get_default().lookup_icon('firefox', 96, 0)
```

### Current state (2026-12-27)

- 84 real SVG sources; `scalable/apps/` exposes 94 icon IDs via symlinks.
- The generator's working set has 85 entries (84 real sources + 1 alias
  `deepseek-harness-desktop`), plus 9 extra Clash-family aliases that share
  `src/apps/clash.svg`.
- 76 logo icons and 8 whole-image (`TILE`) icons. The 8 TILE icons are 7
  approved background-adapted exceptions (HustNetworkAuth, BakaXL, Koodo
  Reader and the four WPS components) and Baidu Netdisk, which still awaits
  a dedicated redraw.
- 7 GNOME apps (Calendar, Characters, Contacts, Nautilus, SimpleScan,
  font-viewer, gthumb) plus LibreOffice Writer are temporarily placed as
  whole logos and are scheduled for dedicated treatment.
- Light theme only; a dark variant is planned later. UI and symbolic icons
  are not included and fall back to Adwaita.

### Repository layout

```
Bezeline-icon-theme/
├── README.md            this bilingual overview
├── design.md            bilingual design specification
├── index.theme          GTK icon theme metadata
├── LICENSE              MIT licence for Bezeline itself
├── CREDITS.md           artwork sources, references and trademark notice
├── licenses/            third-party licence texts (Dux Icons MIT, …)
├── preview/             README/design illustrations (hero, gallery, geometry, …)
├── processing/
│   ├── processing.md    processing-table guide and trace legend
│   ├── processing.csv   per-icon sizing, background and reproduction records
│   └── traces/          annotated sizing/centroid traces (84 images)
├── scalable/apps/       symlinks only; names are the IDs used by applications
├── src/apps/            real, hand-named SVG sources (84 files)
└── tools/               container template and the build/extraction pipeline
    ├── container.svg    reusable Dux squircle container
    ├── render_svg.py    SVG → PNG renderer (PyGObject/Rsvg)
    ├── collect_sources.py
    ├── extract_review_arts.py
    ├── build_theme.py
    ├── sync_repo.py
    ├── make_preview.py
    └── generate_maintenance.py
```

### Naming

`src/apps/` contains natural-language names and no symlinks. Domestic
software may use short Chinese names (`百度网盘.svg`, `夸克网盘.svg`,
`微信.svg`, `腾讯会议.svg`, `校园网认证.svg`); long but low-information names
are shortened (`OnlyOffice.svg`, `Ubisoft Connect.svg`, `Rime.svg`). Common
brand names keep their usual spelling (`QQ.svg`, `deepseek harness.svg`,
`clash.svg`).

`scalable/apps/` contains only symlinks, named for the IDs applications
actually use; new applications get reverse-domain IDs. Third-party client
IDs point to the shared source (`quark-drive-lite-tauri` → `夸克网盘.svg`,
`lutris_ubisoft-connect` → `Ubisoft Connect.svg`). Aliases share one source:

| Icon IDs | Source file |
| --- | --- |
| `deepseek-harness`, `deepseek-harness-desktop` | `src/apps/deepseek harness.svg` |
| `clash-verge` and common Clash-family IDs | `src/apps/clash.svg` |

The complete mapping is the set of symlinks in `scalable/apps/` and the
`源文件` column of `processing/processing.csv`.

### Processing and reproduction

`processing/processing.csv` records, for every icon, the original source,
plate/background, figure-ground colour swap, artwork modification or partial
use, extraction/redraw recipe, safe-zone size, approximation shape and
parameters, centroid/anchor override, protrusions and edge-hugging parts,
status and the matching trace. `processing/processing.md` documents the
columns and the trace legend.

The pipeline that produced the icons is included in `tools/`:

```sh
export BEZELINE_WORK=/share/Icon/Bezeline-work   # optional; default is ../Bezeline-work
python3 tools/extract_review_arts.py
python3 tools/build_theme.py
python3 tools/sync_repo.py
python3 tools/make_preview.py
python3 tools/generate_maintenance.py
```

Build scripts use Python 3 with Pillow and NumPy; `render_svg.py` needs
PyGObject/Rsvg. Source artwork and intermediate files stay in
`Bezeline-work/`; the repository contains the reproducible records, scripts,
sources and previews. The comparison experiments were dropped from
the repository once their decisions were recorded in `processing.csv`.

### Documentation

- [design.md](design.md) — container geometry, sizing, colour and background rules
- [processing/processing.md](processing/processing.md) — processing columns, trace legend and update workflow
- [processing/processing.csv](processing/processing.csv) — per-icon records
- [processing/traces/](processing/traces/) — annotated sizing traces
- [CREDITS.md](CREDITS.md) — artwork sources, reference projects and licences

### License

The Bezeline theme structure and documentation are MIT licensed
(see [LICENSE](LICENSE)). Third-party application artwork and brands remain
the property of their respective owners. Dux Icons' MIT notice is in
[licenses/Dux-MIT.txt](licenses/Dux-MIT.txt).

## 中文

![Bezeline 预览：统一放进 Dux squircle 容器的应用图标](preview/hero.png)

Bezeline 是一个 Linux/GNOME 应用图标主题：所有图标共用一个 Dux squircle
容器，但保留各应用原本的图案与品牌特征；容器形状、底色、阴影、描边和
定尺规则统一。全部图标为 SVG，不含固定尺寸的位图档。

### 预览

![当前主题的全部图标](preview/all-icons.png)

![128 到 16 像素的可读性](preview/icon-sizes.png)

![定尺规则示例](preview/sizing.png)

![整图入容器的背景适配例外](preview/backgrounds.png)

### 安装

```sh
rm -rf ~/.local/share/icons/Bezeline
cp -r Bezeline-icon-theme ~/.local/share/icons/Bezeline
gsettings set org.gnome.desktop.interface icon-theme Bezeline
```

`index.theme` 里的 `Inherits=Adwaita,hicolor` 负责补齐缺失的应用、UI 和
symbolic 图标。仓库没有固定尺寸目录。图标缓存不是必需的：软链目标带空格时，
`gtk-update-icon-cache` 可能提示无效缓存键；不要在安装主题里保留
`.icon-theme.cache`，用 GTK 图标查找验证：

```python
import gi
gi.require_version('Gtk', '3.0')
from gi.repository import Gtk
Gtk.IconTheme.get_default().lookup_icon('firefox', 96, 0)
```

### 当前状态（2026-12-27）

- 84 个真实 SVG 源文件；`scalable/apps/` 通过软链暴露 94 个图标 ID。
- 生成器工作集 85 项（84 个真实源文件 + 1 个别名 `deepseek-harness-desktop`），
  另有 9 个 Clash 系别名共用 `src/apps/clash.svg`。
- 76 个 LOGO 图标、8 个整图入容器（TILE）图标。8 个 TILE 中，7 个已获
  批准并完成背景适配（校园网认证、BakaXL、Koodo Reader、WPS 四件套），
  百度网盘仍待专门重画。
- 7 个 GNOME 应用（Calendar、Characters、Contacts、Nautilus、SimpleScan、
  font-viewer、gthumb）与 LibreOffice Writer 暂按整图纳入近似，下一轮再
  专门处理。
- 目前只有浅色主题；暗色变体计划后续整理。不含 UI/symbolic 图标，
  缺失时回退 Adwaita。

### 仓库结构

```
Bezeline-icon-theme/
├── README.md            本文件（中英双语）
├── design.md            设计规范（中英双语）
├── index.theme          GTK 图标主题元数据
├── LICENSE              Bezeline 自身的 MIT 许可
├── CREDITS.md           图案来源、参考项目与商标声明
├── licenses/            第三方许可文本（Dux Icons MIT 等）
├── preview/             README/设计文档用预览图（总览、几何图等）
├── processing/
│   ├── processing.md    处理表说明与作图痕迹图例
│   ├── processing.csv   每个图标定尺、背景与复现记录
│   └── traces/          定尺/质心作图痕迹（84 张）
├── scalable/apps/       只放软链，名称为应用实际使用的 ID
├── src/apps/            真实 SVG 源文件（84 个，自然语言命名）
└── tools/               容器模板与构建/提取流水线
    ├── container.svg    可复用的 Dux squircle 容器模板
    ├── render_svg.py    SVG → PNG 渲染器（PyGObject/Rsvg）
    ├── collect_sources.py
    ├── extract_review_arts.py
    ├── build_theme.py
    ├── sync_repo.py
    ├── make_preview.py
    └── generate_maintenance.py
```

### 命名

`src/apps/` 使用自然语言命名，内部不放软链。国产软件可用简短中文名
（`百度网盘.svg`、`夸克网盘.svg`、`微信.svg`、`腾讯会议.svg`、
`校园网认证.svg`）；过长且信息量低的名称精简（`OnlyOffice.svg`、
`Ubisoft Connect.svg`、`Rime.svg`）；常见品牌名保持常用写法
（`QQ.svg`、`deepseek harness.svg`、`clash.svg`）。

`scalable/apps/` 只放软链，名称是应用实际使用的 ID；新应用使用反域名 ID。
第三方客户端的 ID 指向共用源文件（`quark-drive-lite-tauri` →
`夸克网盘.svg`、`lutris_ubisoft-connect` → `Ubisoft Connect.svg`）；共用
图案的别名指向同一源文件：

| 图标 ID | 源文件 |
| --- | --- |
| `deepseek-harness`、`deepseek-harness-desktop` | `src/apps/deepseek harness.svg` |
| `clash-verge` 及常见 Clash 系 ID | `src/apps/clash.svg` |

完整映射见 `scalable/apps/` 中的软链，以及 `processing/processing.csv`
的 `源文件` 列。

### 处理与复现

`processing/processing.csv` 为每个图标记录：原版来源、底板/背景、是否交换
图案与背景颜色、图案修改/局部使用、图案处理记录、安全区大小、近似形状与参数、
质心/锚点覆盖、突出部或贴边部件、状态，以及对应的定尺图。
`processing/processing.md` 说明各列口径和作图痕迹图例。

生成这些图标与记录的流水线位于 `tools/`：

```sh
export BEZELINE_WORK=/share/Icon/Bezeline-work   # 可选；默认用上一级的 Bezeline-work
python3 tools/extract_review_arts.py
python3 tools/build_theme.py
python3 tools/sync_repo.py
python3 tools/make_preview.py
python3 tools/generate_maintenance.py
```

构建脚本需要 Python 3、Pillow 和 NumPy；`render_svg.py` 需要 PyGObject/Rsvg。
原版素材和中间文件留在 `Bezeline-work/`；发布仓库保存可复现的记录、脚本、
图标源文件和预览图。对比实验在结论写入 `processing.csv` 后已从仓库删除。

### 文档

- [design.md](design.md) — 容器几何、定尺、颜色与背景规则
- [processing/processing.md](processing/processing.md) — 处理表列说明、作图痕迹图例与更新流程
- [processing/processing.csv](processing/processing.csv) — 每个图标的处理记录
- [processing/traces/](processing/traces/) — 定尺作图痕迹
- [CREDITS.md](CREDITS.md) — 图案来源、参考项目与许可

### 许可

Bezeline 的主题结构与文档采用 MIT 许可（见 [LICENSE](LICENSE)）。
第三方应用的图案与品牌归各自权利人所有；Dux Icons 的 MIT 声明保存在
[licenses/Dux-MIT.txt](licenses/Dux-MIT.txt)。
