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
no fixed-size directories. `install.sh` copies the repo's `scalable/apps`
symlinks as regular SVG files with `rsync -aL`, excludes `src/` and the
repository-only docs/tools, and refuses to delete into anything that is not
empty or an existing Bezeline installation. `gtk-update-icon-cache` rejects
the directory when an extra, unregistered `src/` directory is present, so
installs must not contain it. Source filenames contain no spaces as a
convention. Verify with `tools/verify.py` and GTK icon lookup. The same
verification and an installer smoke test run in GitHub Actions
(`.github/workflows/verify.yml`):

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
- 77 logo icons and 7 whole-image (`TILE`) icons. All 7 TILE icons are
  approved, background-adapted exceptions (HustNetworkAuth, BakaXL, Koodo
  Reader and the four WPS components). Baidu Netdisk is now a logo: its cloud
  core is MEC-sized and its detached bottom bar is edge-hugging at the
  container bottom, scaled together with the core.
- The seven GNOME apps (Calendar, Characters, Contacts, Nautilus, SimpleScan,
  font-viewer, gthumb) and LibreOffice Writer are finalized as whole-logo
  rectangular approximations; they are no longer pending.
- The 16 remaining main-shape candidates were reviewed and approved as-is on
  2026-12-27: they keep the current bbox sizing (`已定稿（当前 bbox 定尺）` in
  `processing/processing.csv`). There are no pending approximation decisions.
- Light theme only; a dark variant is planned later. UI and symbolic icons
  are not included and fall back to Adwaita.

### Repository layout

```
Bezeline-icon-theme/
├── README.md            project overview, previews and installation
├── DEVELOPMENT.md       this development documentation (bilingual)
├── design.md            bilingual design specification
├── install.sh           install/activate script, or install to a custom DEST
├── index.theme          GTK icon theme metadata
├── LICENSE              MIT licence for Bezeline itself
├── CREDITS.md           artwork sources, references and trademark notice
├── licenses/            third-party licence texts (Dux Icons MIT, …)
├── preview/             README/design illustrations (hero, gallery, geometry, …)
├── processing/
│   ├── processing.md    processing-table guide and trace legend
│   ├── processing.csv   per-icon sizing, background and reproduction records
│   └── traces/          annotated sizing traces (84, one per src/apps SVG)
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
are shortened (`OnlyOffice.svg`, `Ubisoft-Connect.svg`, `Rime.svg`). Common
brand names keep their usual spelling (`QQ.svg`, `deepseek-harness.svg`,
`clash.svg`).

`scalable/apps/` contains only symlinks, named for the IDs applications
actually use; new applications get reverse-domain IDs. Third-party client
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

Bezeline 的开发文档：仓库结构、图标命名、构建与提取流水线、处理记录，
以及安装后的验证。面向使用者的介绍、预览和安装说明见 [README.md](README.md)。

### 安装细节与验证

`index.theme` 里的 `Inherits=Adwaita,breeze,hicolor` 负责补齐缺失的应用、UI 和
symbolic 图标（GNOME 用 Adwaita，KDE 用 Breeze，再回退 hicolor）。仓库没有固定
尺寸目录。`install.sh` 会用 `rsync -aL` 把仓库的 `scalable/apps` 软链展开为
实际 SVG 文件，排除 `src/` 和仓库专用的文档/工具，并在删除目标内容前确认目标为
空目录或已有的 Bezeline 安装。`gtk-update-icon-cache` 失败的实际原因是安装目录
里残留了未登记的 `src/` 目录，不是源文件名空格。用 `tools/verify.py` 和 GTK
图标查找验证；同样的检查与安装脚本快速验证由 GitHub Actions（`.github/workflows/verify.yml`）运行：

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
- 77 个 LOGO 图标、7 个整图入容器（TILE）图标。7 个 TILE 均已获批准
  并完成背景适配（校园网认证、BakaXL、Koodo Reader、WPS 四件套）。
  百度网盘已改为 LOGO：中央云朵核心按最小外接圆定尺，下方独立红蓝条作为
  贴边部件贴容器底边，与核心同比例联动。
- 7 个 GNOME 应用（Calendar、Characters、Contacts、Nautilus、SimpleScan、
  font-viewer、gthumb）与 LibreOffice Writer 已最终定为整图矩形近似，
  不再是待决项。
- 其余 16 个主形近似候选已于 2026-12-27 复核通过并保持当前实现：
  `processing/processing.csv` 中标为“已定稿（当前 bbox 定尺）”，不再有
  待决的近似选择。
- 目前只有浅色主题；暗色变体计划后续整理。不含 UI/symbolic 图标，
  缺失时回退 Adwaita。

### 仓库结构

```
Bezeline-icon-theme/
├── README.md            项目介绍、预览与安装
├── DEVELOPMENT.md       本开发文档（中英双语）
├── design.md            设计规范（中英双语）
├── install.sh           安装/切换脚本（或安装到指定目录）
├── index.theme          GTK 图标主题元数据
├── LICENSE              Bezeline 自身的 MIT 许可
├── CREDITS.md           图案来源、参考项目与商标声明
├── licenses/            第三方许可文本（Dux Icons MIT 等）
├── preview/             README/设计文档用预览图（总览、几何图等）
├── processing/
│   ├── processing.md    处理表说明与作图痕迹图例
│   ├── processing.csv   每个图标定尺、背景与复现记录
│   └── traces/          定尺作图痕迹（84 张，与 src/apps SVG 同名）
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
`Ubisoft-Connect.svg`、`Rime.svg`）；常见品牌名保持常用写法
（`QQ.svg`、`deepseek-harness.svg`、`clash.svg`）。

`scalable/apps/` 只放软链，名称是应用实际使用的 ID；新应用使用反域名 ID。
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
