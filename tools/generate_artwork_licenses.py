#!/usr/bin/env python3
"""Build processing/artwork-licenses.csv: one record per exposed icon ID.

This is a provenance register, not a legal opinion. No third-party artwork
licence is assumed from an application's source licence; anything not backed
by an explicit artwork licence is marked 待核实 so it can be audited before
redistribution. The register is keyed by theme ID so aliases sharing one
source are still visible.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PROC = REPO / 'processing' / 'processing.csv'
OUT = REPO / 'processing' / 'artwork-licenses.csv'
LINKS = REPO / 'scalable' / 'apps'
SRC = REPO / 'src' / 'apps'
FIELDS = ['图标ID', '源文件', '原版来源', '来源类型', '工作区中间素材',
          '上游项目/来源链接', '图稿许可证/授权状态', '核实说明']
UPSTREAM_OVERRIDE = {
    'application-x-executable': {
        'source_type': '系统图标包（GNOME Adwaita）',
        'upstream': 'https://gitlab.gnome.org/GNOME/adwaita-icon-theme/-/blob/master/Adwaita/scalable/mimetypes/application-x-executable.svg',
        'status': 'Adwaita 图标主题许可 LGPL-3.0-only OR CC-BY-SA-3.0（rpm 元数据）；已作局部提取与重新着色',
        'note': ('取自系统 adwaita-icon-theme 51.0 的 application-x-executable.svg，'
                 '按原图标两只 16 齿齿轮的几何（外径/齿根/内孔）重新手绘为完整纯矢量齿轮，'
                 '移除菱形底色并把原背景蓝 #3584E4 转给大齿轮、小齿轮保持深蓝 #1A5FB4，'
                 '整体放大贴边由容器裁切，属衍生图稿；'
                 '如按 CC-BY-SA-3.0 分发须署名并同许可，公开再分发前核实。'),
    },
    'kook-linux': {
        'source_type': '第三方图标库矢量图稿（dashboard-icons）',
        'upstream': 'https://github.com/homarr-labs/dashboard-icons/blob/main/svg/kook.svg',
        'status': '文件许可 Apache-2.0（dashboard-icons）；品牌商标权未授权，待核实',
        'note': ('新版 KOOK 字标取自 homarr-labs/dashboard-icons 的 svg/kook.svg，'
                 '仓库许可 Apache-2.0；该许可只覆盖图稿文件，不包含 KOOK 商标/品牌授权，'
                 '公开再分发前仍需核实。'),
    },
}


def source_type(path: str) -> str:
    if path.startswith('/var/lib/flatpak/'):
        return 'Flatpak 应用图标包'
    if path.startswith('/var/lib/linglong/'):
        return '玲珑应用图标包'
    if path.startswith('/usr/share/icons/'):
        return '系统图标包'
    if '/.local/share/icons/' in path or path.startswith('~/.local/share/icons/'):
        return '用户本地安装图标'
    if 'Clash.Meta' in path or 'Clash Meta' in path:
        return '上游官方图稿（MetaCubeX/Clash.Meta）'
    if path.startswith('/share/Icon/'):
        return '工作区提取的官方图稿/中间文件'
    if not path or path == '—':
        return '未记录'
    return '其他（见原版来源）'


def main() -> int:
    with PROC.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    by_id = {r['图标ID'].strip(): r for r in rows}
    by_src: dict[str, dict] = {}
    for r in rows:
        if r['原版来源'].strip() and not r['原版来源'].strip().startswith('—'):
            by_src.setdefault(r['源文件'].strip(), r)

    out = []
    for link in sorted(LINKS.glob('*.svg')):
        icon_id = link.name[:-4]
        target = link.resolve(strict=True)
        src_file = str(target.relative_to(REPO))
        row = by_id.get(icon_id)
        if row is None or not row['原版来源'].strip() or row['原版来源'].strip().startswith('—'):
            row = by_src.get(src_file)
        if row is None:
            raise SystemExit(f'no processing record for {icon_id} ({src_file})')
        original = row['原版来源'].strip() or '未记录'
        own = icon_id.startswith('io.github.jingyu520626')
        override = UPSTREAM_OVERRIDE.get(icon_id, {})
        if own:
            status = '作者自有应用图稿（待确认授权范围）'
            upstream = '作者自有项目（见原版来源）'
            note = '来源为作者自有应用图标；是否随 Bezeline 以 MIT 发布需作者确认。'
        else:
            status = override.get('status', '待核实（第三方品牌图稿）')
            upstream = override.get('upstream', '待核实（上游项目/版本/链接未记录）')
            note = override.get(
                'note',
                '仅记录来源路径，未取得上游图稿的独立许可或授权文本；'
                '不按应用代码许可证或仓库 MIT 推断；公开再分发前逐项核实。')
        process = row.get('图案处理记录', '')
        refs = sorted(set(re.findall(r'(?:raw_inputs|source_png)/[^\s；;，,（）()`]+', process)))
        if row['图标ID'].strip() != icon_id:
            note += f' 与 {row["图标ID"]} 共享图稿记录。'
        out.append({
            '图标ID': icon_id,
            '源文件': src_file,
            '原版来源': original,
            '来源类型': override.get('source_type', source_type(original)),
            '工作区中间素材': '；'.join(refs) if refs else '—',
            '上游项目/来源链接': upstream,
            '图稿许可证/授权状态': status,
            '核实说明': note,
        })

    with OUT.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(out)
    print(f'wrote {OUT.relative_to(REPO)}: {len(out)} icon IDs')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
