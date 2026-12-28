#!/usr/bin/env python3
"""Copy current built SVGs from Bezeline-work/theme into the Bezeline repo.

The repo's scalable/apps/* symlinks define which icon ID maps to which natural-named
source file. Regular icons live in src/apps/; the white-icon set (five plate colours)
is stored under alternative/<color>/ and its default blue symlink points there.
For shared source files (clash.svg, deepseek-harness.svg) prefer the regular built
SVG over an alias symlink.
"""
import json, pathlib, sys, os, shutil

REPO = pathlib.Path(__file__).resolve().parent.parent
ROOT = pathlib.Path(os.environ.get('BEZELINE_WORK', REPO.parent / 'Bezeline-work'))
BUILT = ROOT / 'theme' / 'apps' / 'scalable'

def main():
    meta = json.loads((ROOT / 'build_meta.json').read_text())
    built_names = set(meta)
    # all non-alias built names (including DeepSeek alias symlink) exist in work/theme
    missing = sorted(n for n in built_names if not (BUILT / f'{n}.svg').exists())
    if missing:
        print('MISSING built SVGs:', missing); return 1

    by_target = {}
    id_to_target = {}
    alt_colors = ('blue', 'green', 'orange', 'purple', 'red')
    for lp in sorted((REPO / 'scalable' / 'apps').iterdir()):
        if not lp.is_symlink():
            continue
        target = lp.resolve().relative_to(REPO.resolve())
        id_to_target[lp.name[:-4]] = target
        if target.parts and target.parts[0] == 'alternative':
            continue
        by_target.setdefault(target, []).append(lp.name[:-4])

    changed = 0
    for target, ids in sorted(by_target.items()):
        candidates = [i for i in ids if (BUILT / f'{i}.svg').exists()]
        primary = None
        for i in candidates:
            p = BUILT / f'{i}.svg'
            if not p.is_symlink():
                primary = i; break
        if primary is None and candidates:
            primary = candidates[0]
        if primary is None:
            print('NO BUILT SVG for', target, 'aliases', ids); return 1
        data = (BUILT / f'{primary}.svg').read_bytes()
        dst = REPO / target
        old = dst.read_bytes() if dst.exists() else None
        if old != data:
            dst.write_bytes(data)
            print('updated', target, 'from', primary)
            changed += 1
    # sanity: every non-alias built name has a symlink in the repo
    linked = set(id_to_target)
    nonalias = {n for n, m in meta.items() if m.get('mode') != 'ALIAS'}
    unknown = sorted(nonalias - linked)
    if unknown:
        print('built names without repo symlink:', unknown); return 1

    # Alternative plate-colour SVGs (all five colours; white icons only).
    alt_built = ROOT / 'theme' / 'alternative'
    alt_repo = REPO / 'alternative'
    if not alt_built.is_dir():
        print('missing built alternative directory:', alt_built); return 1
    if alt_repo.exists():
        shutil.rmtree(alt_repo)
    alt_count = 0
    for color in alt_colors:
        color_dir = alt_built / color
        if not color_dir.is_dir():
            print('missing built alternative colour:', color); return 1
        dst_dir = alt_repo / color
        dst_dir.mkdir(parents=True, exist_ok=True)
        for svg in sorted(color_dir.glob('*.svg')):
            target = id_to_target.get(svg.stem)
            if target is None:
                print('alternative SVG without repo target:', color, svg.name)
                return 1
            dst = dst_dir / pathlib.Path(target).name
            data = svg.read_bytes()
            old = dst.read_bytes() if dst.exists() else None
            if old != data:
                dst.write_bytes(data)
                changed += 1
            alt_count += 1
        # The default symlinks must resolve to alternative/blue.
        if color == 'blue':
            expected = {p.name for p in sorted(dst_dir.glob('*.svg'))}
            alt_links = {
                p.resolve().name
                for p in (REPO / 'scalable' / 'apps').glob('*.svg')
                if p.is_symlink() and p.resolve().parent == (alt_repo / 'blue').resolve()
            }
            if alt_links != expected:
                print('alternative/blue symlink mismatch:', sorted(expected - alt_links))
                return 1
    print('synced alternative', alt_count, 'SVGs')
    print('synced', len(by_target), 'source SVGs; changed', changed)
    return 0

if __name__ == '__main__':
    sys.exit(main())
