#!/usr/bin/env python3
"""Look up every exposed icon ID through GTK's icon theme API.

Usage: python3 tools/verify_gtk.py gtk3|gtk4
Requires the theme to be installed under a path found by Gtk.IconTheme (e.g.
set XDG_DATA_HOME to a temporary install root). Headless CI runs this under
xvfb-run. Needs PyGObject plus the matching GTK typelibs; the GTK 3 and GTK 4
checks must be run as separate processes.
"""
from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
LINKS = REPO / 'scalable' / 'apps'
THEME = 'Bezeline'


def ids() -> list[str]:
    return sorted(p.name[:-4] for p in LINKS.glob('*.svg'))


def run_gtk3(names: list[str]) -> tuple[list[str], int]:
    import gi
    gi.require_version('Gtk', '3.0')
    from gi.repository import Gtk
    theme = Gtk.IconTheme()
    theme.set_custom_theme(THEME)
    missing = []
    found = 0
    for name in names:
        info = theme.lookup_icon(name, 96, Gtk.IconLookupFlags(0))
        path = info.get_filename() if info else None
        if path:
            found += 1
        else:
            missing.append(name)
    return missing, found


def run_gtk4(names: list[str]) -> tuple[list[str], int]:
    import gi
    gi.require_version('Gtk', '4.0')
    gi.require_version('Gdk', '4.0')
    from gi.repository import Gtk, Gdk
    display = Gdk.Display.get_default()
    if display is None:
        raise RuntimeError('no Gdk display; run under a display server or xvfb-run')
    settings = Gtk.Settings.get_for_display(display)
    settings.set_property('gtk-icon-theme-name', THEME)
    theme = Gtk.IconTheme.get_for_display(display)
    missing = []
    found = 0
    for name in names:
        paintable = theme.lookup_icon(name, None, 96, 1, Gtk.TextDirection.LTR,
                                      Gtk.IconLookupFlags(0))
        path = paintable.get_file().get_path() if paintable and paintable.get_file() else None
        if path:
            found += 1
        else:
            missing.append(name)
    return missing, found


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in ('gtk3', 'gtk4'):
        print('usage: verify_gtk.py gtk3|gtk4', file=sys.stderr)
        return 2
    which = sys.argv[1]
    names = ids()
    if not names:
        print('error: no icon IDs found', file=sys.stderr)
        return 1
    try:
        missing, found = run_gtk3(names) if which == 'gtk3' else run_gtk4(names)
    except Exception as exc:
        print(f'error: GTK {which} lookup unavailable: {exc}', file=sys.stderr)
        return 2
    if missing:
        print(f'package: missing IDs: {", ".join(missing)}', file=sys.stderr)
        print(f'FAILED gtk{which[3:]}: {len(missing)} of {len(names)} IDs not found in {THEME}',
              file=sys.stderr)
        return 1
    print(f'OK gtk{which[3:]}: {found}/{len(names)} IDs found in theme {THEME}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
