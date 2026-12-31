#!/usr/bin/env python3
"""Lightweight integrity checks for the Bezeline icon theme repository.

Checks source files, ID symlinks, processing records/traces and index.theme.
Uses only the Python standard library so it can run in CI.
"""
from __future__ import annotations

import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import source_materials  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / 'src' / 'apps'
LINKS = REPO / 'scalable' / 'apps'
PROCESSING = REPO / 'processing'
CSV_PATH = PROCESSING / 'processing.csv'
TRACES = PROCESSING / 'traces'
ARTWORK_LICENSES = PROCESSING / 'artwork-licenses.csv'
INDEX = REPO / 'index.theme'
ALTERNATIVE = REPO / 'alternative'
ALT_COLORS = ('blue', 'green', 'orange', 'purple', 'red')
ALT_DEFAULT = ALTERNATIVE / 'blue'
ALT_SOURCES = {
    'GNOME-Calendar.svg', 'GNOME-Decibels.svg', 'GNOME-Disk-Utility.svg',
    'GNOME-Help.svg', 'GNOME-Logs.svg', 'GNOME-Software.svg', 'GNOME-Weather.svg',
    'GNOME-Settings.svg',
}

errors: list[str] = []
warnings: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def warn(msg: str) -> None:
    warnings.append(msg)


def check_index() -> list[str]:
    if not INDEX.is_file():
        err('missing index.theme')
        return []
    dirs: list[str] = []
    inherits = ''
    in_group = False
    group = ''
    for raw in INDEX.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if line.startswith('[') and line.endswith(']'):
            group = line[1:-1]
            in_group = False
            continue
        if '=' not in line or line.startswith('#'):
            continue
        key, value = (p.strip() for p in line.split('=', 1))
        if group == 'Icon Theme' and key == 'Directories':
            dirs = [d.strip() for d in value.split(',') if d.strip()]
        if group == 'Icon Theme' and key == 'Inherits':
            inherits = value
        if group in dirs:
            in_group = True
    for d in dirs:
        p = REPO / d
        if not p.is_dir():
            err(f'index.theme declares missing directory: {d}')
        elif not any(p.iterdir()):
            warn(f'index.theme directory is empty: {d}')
    if 'scalable/apps' not in dirs:
        err('index.theme must declare Directories=scalable/apps')
    if not inherits:
        warn('index.theme does not declare Inherits')
    return dirs


def allowed_raster_sources() -> set[str]:
    """Source SVG basenames that may embed a bitmap (原图是位图且未获重绘批准)."""
    if not CSV_PATH.is_file():
        return set()
    with CSV_PATH.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    return {Path(r['源文件'].strip()).name for r in rows
            if r.get('素材类型', '').strip() == '位图'
            and source_materials.embeds_bitmap(r['图标ID'].strip())}


def check_vector_only(p: Path, allow_raster: bool = False) -> None:
    if allow_raster:
        return
    text = p.read_text(encoding='utf-8', errors='replace')
    if '<image' in text or 'data:image' in text or 'base64,' in text:
        err(f'raster payload in source SVG: {p.relative_to(REPO)}')


def check_sources() -> set[str]:
    if not SRC.is_dir():
        err('missing src/apps')
        return set()
    names: set[str] = set()
    allowed = allowed_raster_sources()
    for p in sorted(SRC.iterdir()):
        if p.is_symlink():
            err(f'symlink inside src/apps: {p.name}')
            continue
        if not p.is_file() or p.suffix != '.svg':
            err(f'unexpected entry in src/apps: {p.name}')
            continue
        if any(c.isspace() for c in p.name):
            err(f'whitespace in source filename: {p.name!r}')
        if p.name.casefold() in {n.casefold() for n in names}:
            err(f'case-colliding source filename: {p.name}')
        names.add(p.name)
        if p.stat().st_size == 0:
            err(f'empty source SVG: {p.name}')
        try:
            ET.parse(p)
        except ET.ParseError as exc:
            err(f'invalid SVG/XML {p.name}: {exc}')
        check_vector_only(p, p.name in allowed)
    return names


def check_links(src_names: set[str]) -> set[str]:
    if not LINKS.is_dir():
        err('missing scalable/apps')
        return set()
    ids: set[str] = set()
    linked_targets: set[str] = set()
    for p in sorted(LINKS.iterdir()):
        if not p.is_symlink():
            err(f'not a symlink in scalable/apps: {p.name}')
            continue
        if p.suffix != '.svg':
            warn(f'non-svg symlink name: {p.name}')
        try:
            target = p.resolve(strict=True)
        except FileNotFoundError:
            err(f'dangling symlink: {p.name}')
            continue
        allowed = {SRC.resolve(), ALT_DEFAULT.resolve()}
        if target.parent not in allowed:
            err(f'symlink points outside src/apps or alternative/blue: {p.name} -> {target}')
            continue
        if not target.is_file():
            err(f'symlink target is not a file: {p.name}')
            continue
        ids.add(p.name[:-4] if p.name.endswith('.svg') else p.name)
        linked_targets.add(target.name)
    unlinked = sorted(src_names - linked_targets)
    if unlinked:
        err('source SVG(s) with no theme ID symlink: ' + ', '.join(unlinked))
    return ids


def check_processing(src_names: set[str], ids: set[str]) -> None:
    if not CSV_PATH.is_file():
        err('missing processing/processing.csv')
        return
    try:
        with CSV_PATH.open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
    except OSError as exc:
        err(f'cannot read processing/processing.csv: {exc}')
        return
    if not rows:
        err('processing/processing.csv has no rows')
        return
    required = {'图标ID', '源文件', '定尺图', '模式', '素材类型', '原图尺寸', '图案复杂度'}
    missing_cols = required - set(rows[0])
    if missing_cols:
        err('processing.csv missing columns: ' + ', '.join(sorted(missing_cols)))
        return
    trace_expected: set[str] = set()
    csv_ids: set[str] = set()
    for i, row in enumerate(rows, start=2):
        icon_id = row['图标ID'].strip()
        csv_ids.add(icon_id)
        expected_type = source_materials.material_type(icon_id)
        if row['素材类型'].strip() != expected_type:
            err(f'processing.csv line {i}: 素材类型 mismatch for {icon_id!r}: '
                f'{row["素材类型"]!r} != {expected_type!r}')
        expected_size = source_materials.material_size_text(icon_id)
        if row['原图尺寸'].strip() != expected_size:
            err(f'processing.csv line {i}: 原图尺寸 mismatch for {icon_id!r}: '
                f'{row["原图尺寸"]!r} != {expected_size!r}')
        expected_complexity = source_materials.complexity_text(icon_id)
        if row['图案复杂度'].strip() != expected_complexity:
            err(f'processing.csv line {i}: 图案复杂度 mismatch for {icon_id!r}: '
                f'{row["图案复杂度"]!r} != {expected_complexity!r}')
        if icon_id not in ids:
            err(f'processing.csv line {i}: 图标ID {icon_id!r} has no scalable/apps symlink')
        source = (REPO / row['源文件'].strip()).resolve()
        allowed = {SRC.resolve(), ALT_DEFAULT.resolve()}
        if source.parent not in allowed or not source.is_file():
            err(f'processing.csv line {i}: 源文件 not found under src/apps or alternative/blue: {row["源文件"]!r}')
        trace_rel = row['定尺图'].strip()
        trace = (PROCESSING / trace_rel).resolve()
        try:
            trace.relative_to(PROCESSING.resolve())
        except ValueError:
            err(f'processing.csv line {i}: 定尺图 escapes processing/: {trace_rel!r}')
            continue
        if not trace.is_file():
            err(f'processing.csv line {i}: trace image missing: {trace_rel!r}')
        if trace.parent != TRACES.resolve():
            err(f'processing.csv line {i}: trace image not in processing/traces/: {trace_rel!r}')
        trace_expected.add(trace.name)
    csv_sources = {(REPO / r['源文件'].strip()).resolve().name for r in rows}
    uncovered = sorted(src_names - csv_sources)
    if uncovered:
        err('source SVG(s) missing from processing.csv: ' + ', '.join(uncovered))
    if TRACES.is_dir():
        actual = {p.name for p in TRACES.iterdir() if p.is_file()}
        extra = sorted(actual - trace_expected)
        missing = sorted(trace_expected - actual)
        if extra:
            err('extra trace image(s) not referenced by processing.csv: ' + ', '.join(extra))
        if missing:
            err('trace image(s) referenced but missing: ' + ', '.join(missing))
    else:
        err('missing processing/traces')
    # CSV ids are a subset of symlink ids; report ids exposed but not in the table.
    extra_ids = sorted(ids - csv_ids)
    if extra_ids:
        warn('theme IDs without processing row (extra aliases): ' + ', '.join(extra_ids))



def check_artwork_licenses(ids: set[str], src_names: set[str]) -> None:
    """Every exposed icon ID must have a provenance/licence record.

    The licence status itself may be '待核实' for third-party brand artwork;
    this check only guarantees that the audit register is complete and
    internally consistent, not that redistribution rights have been granted.
    """
    if not ARTWORK_LICENSES.is_file():
        err('missing processing/artwork-licenses.csv')
        return
    try:
        with ARTWORK_LICENSES.open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
    except OSError as exc:
        err(f'cannot read processing/artwork-licenses.csv: {exc}')
        return
    if not rows:
        err('processing/artwork-licenses.csv has no rows')
        return
    required = {'图标ID', '源文件', '原版来源', '来源类型',
                '图稿许可证/授权状态', '核实说明'}
    missing_cols = required - set(rows[0])
    if missing_cols:
        err('artwork-licenses.csv missing columns: ' + ', '.join(sorted(missing_cols)))
        return
    seen: set[str] = set()
    pending = 0
    for i, row in enumerate(rows, start=2):
        icon_id = row['图标ID'].strip()
        if icon_id in seen:
            err(f'artwork-licenses.csv line {i}: duplicate 图标ID {icon_id!r}')
        seen.add(icon_id)
        if icon_id not in ids:
            err(f'artwork-licenses.csv line {i}: unknown 图标ID {icon_id!r}')
        link = LINKS / f'{icon_id}.svg'
        row_src = row['源文件'].strip()
        if not link.is_symlink():
            err(f'artwork-licenses.csv line {i}: no symlink for {icon_id!r}')
        else:
            try:
                target = link.resolve(strict=True)
            except FileNotFoundError:
                err(f'artwork-licenses.csv line {i}: dangling symlink for {icon_id!r}')
            else:
                allowed = {SRC.resolve(), ALT_DEFAULT.resolve()}
                if target.name != Path(row_src).name or target.parent not in allowed:
                    err(f'artwork-licenses.csv line {i}: 源文件 {row_src!r} does not match {icon_id}.svg target')
        if not row['原版来源'].strip() or row['原版来源'].strip() == '—':
            err(f'artwork-licenses.csv line {i}: empty 原版来源 for {icon_id!r}')
        if not row['图稿许可证/授权状态'].strip():
            err(f'artwork-licenses.csv line {i}: empty 图稿许可证/授权状态 for {icon_id!r}')
        if row['图稿许可证/授权状态'].strip().startswith('待核实'):
            pending += 1
    missing = sorted(ids - seen)
    if missing:
        err('theme ID(s) missing from artwork-licenses.csv: ' + ', '.join(missing))
    extra = sorted(seen - ids)
    if extra:
        err('artwork-licenses.csv has IDs without symlink: ' + ', '.join(extra))
    if pending:
        warn(f'artwork-licenses.csv: {pending} of {len(rows)} artwork entries are still 待核实 (third-party artwork licence/authorisation not verified)')


def check_alternative() -> set[str]:
    """White-icon plate-colour alternatives (blue/green/orange/purple/red)."""
    if not ALTERNATIVE.is_dir():
        err('missing alternative/')
        return set()
    blue_names: set[str] = set()
    allowed = allowed_raster_sources()
    for color in ALT_COLORS:
        d = ALTERNATIVE / color
        if not d.is_dir():
            err(f'alternative: missing colour directory {color}')
            continue
        names = {p.name for p in d.iterdir() if p.is_file() and p.suffix == '.svg'}
        missing = sorted(ALT_SOURCES - names)
        if missing:
            err(f'alternative/{color}: missing SVGs: ' + ', '.join(missing))
        extra_names = sorted(names - ALT_SOURCES)
        if extra_names:
            err(f'alternative/{color}: unexpected SVGs: ' + ', '.join(extra_names))
        if color == 'blue':
            blue_names = names & ALT_SOURCES
        for p in sorted(d.glob('*.svg')):
            if p.name not in ALT_SOURCES:
                err(f'alternative/{color}: unexpected SVG {p.name}')
            try:
                ET.parse(p)
            except ET.ParseError as exc:
                err(f'alternative/{color}/{p.name}: invalid SVG/XML: {exc}')
            check_vector_only(p, p.name in allowed)
    for p in sorted(ALTERNATIVE.iterdir()):
        if p.is_file():
            err(f'alternative: unexpected file {p.name}')
        elif p.name not in ALT_COLORS:
            err(f'alternative: unexpected colour directory {p.name}')
    return blue_names


def main() -> int:
    dirs = check_index()
    src_names = check_sources()
    alt_names = check_alternative()
    all_sources = src_names | alt_names
    ids = check_links(all_sources)
    check_processing(all_sources, ids)
    check_artwork_licenses(ids, all_sources)
    for name in ('.icon-theme.cache', 'icon-theme.cache'):
        if (REPO / name).exists():
            err(f'cache file must not be committed in the repository: {name}')
    for w in warnings:
        print('warning:', w)
    for e in errors:
        print('error:', e)
    if errors:
        print(f'FAILED: {len(errors)} error(s)')
        return 1
    print(f'OK: {len(src_names)} src/apps + {len(alt_names)} alternative/blue SVGs, {len(ids)} theme IDs, '
          f'{len(list(TRACES.glob("*.png")))} trace PNGs, directories={",".join(dirs)}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
