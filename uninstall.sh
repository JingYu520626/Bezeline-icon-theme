#!/usr/bin/env bash
# Remove an installed Bezeline icon theme directory.
#   ./uninstall.sh [DEST]
# Default DEST: ${XDG_DATA_HOME:-$HOME/.local/share}/icons/Bezeline
# Only a directory whose index.theme declares Name=Bezeline is removed.
# This script does not change the user's current GSettings icon theme.
set -euo pipefail

usage() {
    printf 'Usage: %s [DEST]\n\n' "${0##*/}"
    printf '  DEST  Installed Bezeline theme directory (default: %s)\n' \
        "${XDG_DATA_HOME:-$HOME/.local/share}/icons/Bezeline"
}

DEST=""
for arg in "$@"; do
    case "$arg" in
        -h|--help) usage; exit 0 ;;
        -*) usage >&2; exit 2 ;;
        *)
            if [[ -n "$DEST" ]]; then usage >&2; exit 2; fi
            DEST="$arg"
            ;;
    esac
done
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
SRC="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SRC_REAL="$(realpath -m -- "$SRC")"
DEST_REAL="$(realpath -m -- "$DEST")"
if [[ "$DEST_REAL" == "/" || "$DEST_REAL" == "$HOME" || "$DEST_REAL" == "$SRC_REAL" || "$DEST_REAL" == "$SRC_REAL"/* ]]; then
    echo "error: refusing dangerous DEST: $DEST" >&2
    exit 1
fi
if [[ ! -e "$DEST" && ! -L "$DEST" ]]; then
    echo "Not installed: $DEST"
    exit 0
fi
if [[ ! -d "$DEST" || ! -f "$DEST/index.theme" ]] || ! grep -qx 'Name=Bezeline' "$DEST/index.theme"; then
    echo "error: refusing to remove a directory that is not an installed Bezeline theme: $DEST" >&2
    exit 1
fi
rm -rf -- "$DEST"
echo "Removed $DEST"
if command -v gsettings >/dev/null 2>&1; then
    current="$(gsettings get org.gnome.desktop.interface icon-theme 2>/dev/null || true)"
    if [[ "$current" == "'Bezeline'" ]]; then
        echo "The current GNOME icon theme is still Bezeline; switch it, for example:"
        echo "  gsettings set org.gnome.desktop.interface icon-theme Adwaita"
    fi
fi
