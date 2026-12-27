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

if ! mkdir -p -- "$DEST" 2>/dev/null || [[ ! -w "$DEST" ]]; then
    echo "error: cannot write to $DEST" >&2
    echo "       for a system-wide install run: sudo $0 $DEST" >&2
    exit 1
fi

# Runtime theme files only.  Keep src/apps because scalable/apps symlinks point
# at ../../src/apps/*.svg; previews, processing records and tools stay in the repo.
rsync -a --delete \
    --exclude='.git' --exclude='.gitignore' --exclude='processing' \
    --exclude='preview' --exclude='tools' --exclude='install.sh' \
    -- "$SRC/" "$DEST/"
rm -rf -- "$DEST/processing" "$DEST/preview" "$DEST/tools" "$DEST/.icon-theme.cache"

FIREFOX_LINK="$DEST/scalable/apps/firefox.svg"
if [[ ! -f "$DEST/index.theme" || ! -L "$FIREFOX_LINK" ]] || \
   ! HEADLESS_OK="$(realpath -e -- "$FIREFOX_LINK" 2>/dev/null)"; then
    echo "error: installed theme looks incomplete: $DEST" >&2
    exit 1
fi

# gtk-update-icon-cache can reject this theme because several symlink targets
# contain spaces.  GTK reads scalable/apps without the cache; delete any stale
# cache instead of generating one.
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
echo "No .icon-theme.cache was written; verify with Gtk.IconTheme.lookup_icon if needed."
