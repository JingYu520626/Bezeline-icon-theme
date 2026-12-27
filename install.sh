#!/usr/bin/env bash
# Install the Bezeline icon theme.
#   ./install.sh [--no-activate] [DEST]
# Default DEST: ${XDG_DATA_HOME:-$HOME/.local/share}/icons/Bezeline
set -euo pipefail

usage() {
    printf 'Usage: %s [--no-activate] [DEST]\n\n' "${0##*/}"
    printf '  --no-activate  Do not change the current user icon-theme GSetting\n'
    printf '  DEST           Target icon theme directory (default: %s)\n' \
        "${XDG_DATA_HOME:-$HOME/.local/share}/icons/Bezeline"
}

ACTIVATE=1
DEST=""
for arg in "$@"; do
    case "$arg" in
        --no-activate) ACTIVATE=0 ;;
        -h|--help) usage; exit 0 ;;
        -*) usage >&2; exit 2 ;;
        *)
            if [[ -n "$DEST" ]]; then usage >&2; exit 2; fi
            DEST="$arg"
            ;;
    esac
done

SRC="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if [[ ! -f "$SRC/index.theme" || ! -d "$SRC/scalable/apps" || ! -d "$SRC/src/apps" ]]; then
    echo "error: run install.sh from the Bezeline-icon-theme repository root" >&2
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
if [[ "$SRC_REAL" == "$DEST_REAL" ]]; then
    echo "error: DEST is the source repository itself: $DEST" >&2
    exit 1
fi

if ! command -v rsync >/dev/null 2>&1; then
    echo "error: rsync is required" >&2
    exit 1
fi

# Refuse to --delete into a non-empty directory that is not already a Bezeline
# theme (e.g. someone pointing at ~/.local/share/icons must not wipe other themes).
if [[ -e "$DEST" ]]; then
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

# Runtime theme only.  --copy-links turns the repo's scalable/apps symlinks into
# regular SVG files in the installed theme; src/ is repository bookkeeping and
# must NOT be installed (an extra src/ dir makes gtk-update-icon-cache's
# validator reject the cache).  --delete is safe because DEST was checked above
# to be empty or a previous Bezeline installation.
rsync -aL --delete \
    --exclude='.git' --exclude='.gitignore' --exclude='.github' \
    --exclude='src' --exclude='processing' --exclude='preview' --exclude='tools' \
    --exclude='install.sh' --exclude='README.md' --exclude='DEVELOPMENT.md' \
    --exclude='design.md' --exclude='CREDITS.md' --exclude='licenses' \
    -- "$SRC/" "$DEST/"
rm -rf -- "$DEST/src" "$DEST/processing" "$DEST/preview" "$DEST/tools" "$DEST/licenses" \
    "$DEST/README.md" "$DEST/DEVELOPMENT.md" "$DEST/design.md" "$DEST/CREDITS.md" \
    "$DEST/install.sh" "$DEST/.git" "$DEST/.github" "$DEST/.gitignore" \
    "$DEST/.icon-theme.cache" "$DEST/icon-theme.cache"

FIREFOX_ICON="$DEST/scalable/apps/firefox.svg"
if [[ ! -f "$DEST/index.theme" || ! -f "$FIREFOX_ICON" ]]; then
    echo "error: installed theme looks incomplete: $DEST" >&2
    exit 1
fi
if [[ -n "$(find "$DEST/scalable/apps" -maxdepth 1 -type l -print -quit)" ]]; then
    echo "error: installed theme still contains symlinks: $DEST" >&2
    exit 1
fi

# Source filenames contain no spaces and the installed theme has no extra src/
# directory, so gtk-update-icon-cache can generate a valid theme cache.
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    if gtk-update-icon-cache -f -t --quiet "$DEST" >/dev/null 2>&1; then
        echo "Updated icon cache: $DEST/icon-theme.cache"
    else
        echo "warning: gtk-update-icon-cache failed; removed stale cache" >&2
        rm -f -- "$DEST/.icon-theme.cache" "$DEST/icon-theme.cache"
    fi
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
            echo "Activated icon theme: Bezeline"
        else
            echo "Could not set GSettings; activate manually with:"
            echo "  gsettings set org.gnome.desktop.interface icon-theme Bezeline"
        fi
    elif [[ "$ACTIVATE" -eq 1 ]]; then
        echo "gsettings not found; activate manually if needed."
    fi
fi
echo "Verify with Gtk.IconTheme.lookup_icon if needed."
