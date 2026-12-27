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
./install.sh
```

`install.sh` copies the runtime files into
`~/.local/share/icons/Bezeline` for the current user, generates the icon cache
(`gtk-update-icon-cache`), and switches the GNOME icon theme with `gsettings`.
Use `./install.sh --no-activate` to skip the GSettings change, or pass a
custom destination such as `sudo ./install.sh /usr/share/icons/Bezeline` for
a system-wide install. Artwork stays in `src/apps/`; `scalable/apps/` contains
relative symlinks to it.

Development notes, build scripts and per-icon processing records: [DEVELOPMENT.md](DEVELOPMENT.md).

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
./install.sh
```

`install.sh` 把运行所需文件复制到当前用户的
`~/.local/share/icons/Bezeline`，生成图标缓存（`gtk-update-icon-cache`），并用
`gsettings` 切换到 GNOME 的 Bezeline 图标主题。`./install.sh --no-activate`
只安装不切换；也可以指定目录，例如 `sudo ./install.sh /usr/share/icons/Bezeline`
做系统级安装。图案仍在 `src/apps/`，`scalable/apps/` 只放指向它的相对软链。

开发、构建与每个图标的处理记录见 [DEVELOPMENT.md](DEVELOPMENT.md)。
