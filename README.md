# Bezeline

[English](#english) | [中文](#中文)

## English

![Bezeline preview: application icons inside one shared Dux squircle](preview/hero.png)

Bezeline is a Linux/GNOME application icon theme built around a single shared
Dux squircle container. Each icon keeps its application's original logo and
branding, while the container, surface, shadow, bezel and sizing rules are
unified. Every icon ships as a single SVG file, with no fixed-size PNG
directories. The container, gradients, shadows and sizing are always vector;
application artwork follows its original material (details in `DEVELOPMENT.md`):
vector originals and approved redraws stay pure vector (`Bezeline-work/handdrawn/`
or official/local vector logos). Bitmap originals are judged by pattern
complexity, with no size threshold: complex patterns (3D shading, gradients,
texture, illustration, detailed wordmarks/mascots) are embedded as the original
bitmap in the container SVG; simple patterns made only of straight lines and
uniform curves are hand-redrawn only after the maintainer approves the redraw,
and stay embedded bitmaps until then.

### Preview

![All icons in the current theme](preview/all-icons.png)

![Legibility at 128 down to 16 pixels](preview/icon-sizes.png)

![Sizing examples](preview/sizing.png)

![Whole-image background exceptions](preview/backgrounds.png)

### Install

```sh
./install.sh                 # default blue plates for white icons
./install.sh --color green   # blue | green | orange | purple | red
```

`install.sh` copies the runtime files into
`~/.local/share/icons/Bezeline` for the current user, generates the icon cache
(`gtk-update-icon-cache`), and switches the GNOME icon theme with `gsettings`.
It needs only bash and coreutils (no `rsync`); `gtk-update-icon-cache` and
`gsettings` are optional commands. The installed theme contains `index.theme`,
`scalable/apps/*.svg`, `LICENSE` and the third-party licence texts under
`licenses/`. Regular artwork stays in `src/apps/`; the 8 white/light icons have
all five plate colours under `alternative/{blue,green,orange,purple,red}/`
and their `scalable/apps/` symlinks point to `alternative/blue/` by default.
`install.sh --color <blue|green|orange|purple|red>` copies the selected colour
into the installed theme (default blue); the repository `alternative/` tree
itself is not installed.
Use `./install.sh --no-activate` to skip the GSettings change, or pass a
custom destination such as `sudo ./install.sh /usr/share/icons/Bezeline` for
a system-wide install. Removal is explicit: `./uninstall.sh [DEST]` removes
only an installed directory whose `index.theme` declares `Name=Bezeline` and
does not change GSettings.

Development notes, dependencies, build scripts and per-icon processing
records: [DEVELOPMENT.md](DEVELOPMENT.md). Per-icon artwork provenance and
licence status are listed in [processing/artwork-licenses.csv](processing/artwork-licenses.csv);
the core theme structure, documentation and scripts are MIT-licensed, but
that licence does not grant rights to third-party application artwork.

## 中文

![Bezeline 预览：统一放进 Dux squircle 容器的应用图标](preview/hero.png)

Bezeline 是一个 Linux/GNOME 应用图标主题：所有图标共用一个 Dux squircle
容器，但保留各应用原本的图案与品牌特征；容器形状、底色、阴影、描边和
定尺规则统一。每个图标只交付一个 SVG 文件，不含固定尺寸的 PNG 目录。
容器、渐变、阴影与定尺规则始终为矢量；应用图案按原图素材分流（详见
`DEVELOPMENT.md`）：矢量原图与获准重绘的图标保持纯矢量（`Bezeline-work/handdrawn/`
或官方/本机矢量 Logo）。位图原图按图案复杂度判断，不再看尺寸：复杂图案
（3D 明暗、渐变、纹理、插画、细节字标或吉祥物等）直接把原始位图嵌入容器
SVG；仅由直线和均匀曲线构成的简单图案要手绘重绘前先向维护者请示，获批前
同样先嵌入位图。

### 预览

![当前主题的全部图标](preview/all-icons.png)

![128 到 16 像素的可读性](preview/icon-sizes.png)

![定尺规则示例](preview/sizing.png)

![整图入容器的背景适配例外](preview/backgrounds.png)

### 安装

```sh
./install.sh                 # 白色图标默认用蓝色底板
./install.sh --color green   # blue | green | orange | purple | red
```

`install.sh` 把运行所需文件复制到当前用户的
`~/.local/share/icons/Bezeline`，生成图标缓存（`gtk-update-icon-cache`），并用
`gsettings` 切换到 GNOME 的 Bezeline 图标主题。它只依赖 bash 和 coreutils
（不需要 `rsync`）；`gtk-update-icon-cache` 和 `gsettings` 是可选命令。
安装结果包含 `index.theme`、`scalable/apps/*.svg`、`LICENSE` 和
`licenses/` 下的第三方许可文本。普通图案源文件在 `src/apps/`；8 个白色/浅色
图标采用五色底板，全部存放在 `alternative/{blue,green,orange,purple,red}/`，
其 `scalable/apps/` 软链默认指向 `alternative/blue/`。
`install.sh --color <blue|green|orange|purple|red>` 安装时选取颜色（默认蓝）；
仓库的 `alternative/` 目录本身不安装。
`./install.sh --no-activate` 只安装不切换；也可以指定目录，例如
`sudo ./install.sh /usr/share/icons/Bezeline` 做系统级安装。卸载是显式操作：
`./uninstall.sh [DEST]` 只删除 `index.theme` 声明 `Name=Bezeline` 的安装目录，
不会改动 GSettings。

开发、依赖、构建与每个图标的处理记录见 [DEVELOPMENT.md](DEVELOPMENT.md)。
每个图标的图稿来源与许可状态见
[processing/artwork-licenses.csv](processing/artwork-licenses.csv)；
主题结构、文档和脚本采用 MIT 许可，但不授予第三方应用图稿的权利。
