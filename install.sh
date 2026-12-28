#!/usr/bin/env bash
# Install the Bezeline icon theme.
#   ./install.sh [--no-activate] [--color blue|green|orange|purple|red] [DEST]
# Default DEST: ${XDG_DATA_HOME:-$HOME/.local/share}/icons/Bezeline
# Default colour for the five-colour white-icon set: blue.
#
# No rsync dependency: the runtime theme is staged with cp. Symlinks in
# scalable/apps are dereferenced to regular SVG files. Repository-only files
# (src/, processing/, preview/, tools/, docs) are not installed; the theme
# LICENSE and third-party licence texts (Dux Icons MIT) are included.
set -euo pipefail

usage() {
    printf 'Usage: %s [--no-activate] [--color COLOR] [DEST]\n\n' "${0##*/}"
    printf '  --no-activate  Do not change the current user icon-theme GSetting\n'
    printf '  --color COLOR  Plate colour for the white-icon set\n'
    printf '                 (blue, green, orange, purple, red; default: blue)\n'
    printf '  DEST           Target icon theme directory (default: %s)\n' \
        "${XDG_DATA_HOME:-$HOME/.local/share}/icons/Bezeline"
}

ACTIVATE=1
COLOR="blue"
DEST=""
while [[ $# -gt 0 ]]; do
    case "$1" in
        --no-activate) ACTIVATE=0 ;;
        --color)
            if [[ $# -lt 2 ]]; then
                echo "error: --color requires a value" >&2
                usage >&2
                exit 2
            fi
            COLOR="$2"
            shift
            ;;
        --color=*) COLOR="${1#--color=}" ;;
        -h|--help) usage; exit 0 ;;
        -*) usage >&2; exit 2 ;;
        *)
            if [[ -n "$DEST" ]]; then usage >&2; exit 2; fi
            DEST="$1"
            ;;
    esac
    shift
done

case "$COLOR" in
    blue|green|orange|purple|red) ;;
    *)
        echo "error: invalid --color '$COLOR' (choose blue, green, orange, purple or red)" >&2
        exit 2
        ;;
esac

SRC="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -f "$SRC/index.theme" || ! -f "$SRC/LICENSE" || ! -f "$SRC/licenses/Dux-MIT.txt" || ! -d "$SRC/scalable/apps" || ! -d "$SRC/src/apps" || ! -d "$SRC/alternative/$COLOR" ]]; then
    echo "error: incomplete Bezeline-icon-theme repository: $SRC" >&2
    exit 1
fi
if [[ -z "$DEST" ]]; then
    if [[ -z "${HOME:-}" ]]; then
        echo "error: HOME is unset; pass an explicit DEST" >&2
        exit 1
    fi
    DEST="${XDG_DATA_HOME:-$HOME/.local/share}/icons/Bezeline"
fi
case "$DEST" in
    /*) ;;
    *) DEST="$PWD/$DEST" ;;
esac

SRC_REAL="$(realpath -m -- "$SRC")"
DEST_REAL="$(realpath -m -- "$DEST")"
if [[ "$SRC_REAL" == "$DEST_REAL" || "$DEST_REAL" == "$SRC_REAL"/* ]]; then
    echo "error: DEST must not be inside the source repository: $DEST" >&2
    exit 1
fi
if [[ "$DEST_REAL" == "/" || "$DEST_REAL" == "$HOME" ]]; then
    echo "error: refusing dangerous DEST: $DEST" >&2
    exit 1
fi

# Refuse to replace a non-empty directory that is not already a Bezeline theme
# (e.g. someone pointing at ~/.local/share/icons must not wipe other themes).
if [[ -e "$DEST" || -L "$DEST" ]]; then
    if [[ ! -d "$DEST" ]]; then
        echo "error: DEST is not a directory: $DEST" >&2
        exit 1
    fi
    if [[ -n "$(ls -A -- "$DEST")" ]]; then
        if [[ ! -f "$DEST/index.theme" ]] || ! grep -qx 'Name=Bezeline' "$DEST/index.theme"; then
            echo "error: refusing to install into non-empty non-Bezeline directory: $DEST" >&2
            echo "       choose an empty directory or the existing Bezeline theme directory" >&2
            exit 1
        fi
    fi
fi

if ! mkdir -p -- "$DEST" 2>/dev/null || [[ ! -w "$DEST" ]]; then
    echo "error: cannot write to $DEST" >&2
    echo "       for a system-wide install run: sudo $0 $DEST" >&2
    exit 1
fi

STAGE="$(mktemp -d "${TMPDIR:-/tmp}/bezeline-stage.XXXXXX")"
trap 'rm -rf -- "$STAGE"' EXIT
mkdir -p -- "$STAGE/scalable/apps" "$STAGE/licenses"
cp -- "$SRC/index.theme" "$SRC/LICENSE" "$STAGE/"
cp -a -- "$SRC/licenses/." "$STAGE/licenses/"
chmod 0644 -- "$STAGE/index.theme" "$STAGE/LICENSE" "$STAGE/licenses/"*.txt

# Dereference the repo's scalable/apps symlinks into regular SVG files.
# For white-icon IDs whose links point into alternative/blue, copy the chosen
# colour variant instead. Repository bookkeeping (src/, alternative/) is not
# installed (an extra src/ directory makes gtk-update-icon-cache reject the cache).
count=0
shopt -s nullglob
for link in "$SRC"/scalable/apps/*.svg; do
    if [[ ! -L "$link" ]]; then
        echo "error: scalable/apps entry is not a symlink: $link" >&2
        exit 1
    fi
    name="${link##*/}"
    if [[ ! -f "$link" ]]; then
        echo "error: dangling symlink in scalable/apps: $link" >&2
        exit 1
    fi
    target="$(readlink -f -- "$link")"
    case "$target" in
        "$SRC"/alternative/*/*.svg)
            file="$SRC/alternative/$COLOR/${target##*/}"
            if [[ ! -f "$file" ]]; then
                echo "error: missing alternative colour file: $file" >&2
                exit 1
            fi
            cp -- "$file" "$STAGE/scalable/apps/$name"
            ;;
        *)
            cp -L -- "$link" "$STAGE/scalable/apps/$name"
            ;;
    esac
    count=$((count + 1))
done
if [[ "$count" -eq 0 ]]; then
    echo "error: no icons found in $SRC/scalable/apps" >&2
    exit 1
fi

# DEST was checked above to be empty or a previous Bezeline installation.
rm -rf -- "$DEST"
mkdir -p -- "$DEST"
cp -a -- "$STAGE/." "$DEST/"

FIREFOX_ICON="$DEST/scalable/apps/firefox.svg"
if [[ ! -f "$DEST/index.theme" || ! -f "$DEST/LICENSE" || ! -f "$DEST/licenses/Dux-MIT.txt" || ! -f "$FIREFOX_ICON" ]]; then
    echo "error: installed theme looks incomplete: $DEST" >&2
    exit 1
fi
if [[ -n "$(find "$DEST/scalable/apps" -maxdepth 1 -type l -print -quit)" ]]; then
    echo "error: installed theme still contains symlinks: $DEST" >&2
    exit 1
fi

# Remove any stale cache and regenerate it. A failed cache update is an error
# when the tool exists: the installed theme should be usable immediately.
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    rm -f -- "$DEST/.icon-theme.cache" "$DEST/icon-theme.cache"
    if ! gtk-update-icon-cache -f -t --quiet "$DEST" >/dev/null 2>&1; then
        echo "error: gtk-update-icon-cache failed for $DEST (cache not generated)" >&2
        exit 1
    fi
    if [[ ! -s "$DEST/icon-theme.cache" ]]; then
        echo "error: gtk-update-icon-cache succeeded but $DEST/icon-theme.cache is missing/empty" >&2
        exit 1
    fi
    echo "Updated icon cache: $DEST/icon-theme.cache"
else
    echo "warning: gtk-update-icon-cache not found; skipped cache generation" >&2
fi

if [[ "$EUID" -eq 0 ]]; then
    echo "Installed to $DEST (system-wide)."
    if [[ "$ACTIVATE" -eq 1 ]]; then
        echo "Running as root: skipped gsettings activation. As your desktop user run:"
        echo "  gsettings set org.gnome.desktop.interface icon-theme Bezeline"
    fi
else
    echo "Installed to $DEST."
    if [[ "$ACTIVATE" -eq 1 ]] && command -v gsettings >/dev/null 2>&1; then
        if gsettings set org.gnome.desktop.interface icon-theme Bezeline 2>/dev/null; then
            echo "Activated icon theme: Bezeline (white-icon colour: $COLOR)"
        else
            echo "Could not set GSettings; activate manually with:"
            echo "  gsettings set org.gnome.desktop.interface icon-theme Bezeline"
        fi
    elif [[ "$ACTIVATE" -eq 1 ]]; then
        echo "gsettings not found; activate manually if needed."
    fi
fi
echo "Verify with tools/verify.py and the GTK lookup checks in DEVELOPMENT.md."
