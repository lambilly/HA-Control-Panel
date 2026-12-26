# -*- coding: utf-8 -*-
"""全量落地全局样式（2026-12-25）：
  1) 所有页面 button/obj/slider 的 radius<20 → ×0.45（至少 2）；>=20 圆形/圆点保留
  2) 第一层卡片（page→widgets 直接子项，button/obj/slider 且有底色）：
     border_width=1、border_color=0x34557A（深蓝默认 edge），圆钮/圆形/沉浸页跳过
  按 YAML 节点行号做精确标量行替换，不重排其余内容。
"""
import os, io, re, sys
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, 'ui_ha_control_panel')
SKIP_PREFIX = ('v2mp_', 'v2ac_', 'v2cab_', 'v2_bar_', 'hcp_line_', 'v2div_')

def scalar_of(node):
    return node.value if isinstance(node, yaml.ScalarNode) else None

def map_items(node):
    out = {}
    for k, v in node.value:
        if isinstance(k, yaml.ScalarNode):
            out[k.value] = (k, v)
    return out

def walk_widget(node, depth, edits, stats):
    if not isinstance(node, yaml.MappingNode):
        return
    items = map_items(node)
    if len(items) != 1:
        return
    typ, spec_kv = next(iter(items.items()))
    if typ not in ('button', 'obj', 'slider'):
        return
    spec = spec_kv[1]
    if not isinstance(spec, yaml.MappingNode):
        return
    m = map_items(spec)
    wid = scalar_of(m['id'][1]) if 'id' in m else ''
    # radius
    if 'radius' in m and isinstance(m['radius'][1], yaml.ScalarNode) and not str(wid).startswith(SKIP_PREFIX):
        try:
            r = int(str(m['radius'][1].value))
        except ValueError:
            r = None
        if r is not None and 2 < r < 20:
            nr = max(2, int(r * 0.45 + 0.5))
            edits.append((m['radius'][1].start_mark.line, m['radius'][1].start_mark.column,
                          m['radius'][1].end_mark.column, 'radius', str(nr)))
            stats['radius'] += 1
    if depth == 0 and not str(wid).startswith(SKIP_PREFIX):
        has_bg = 'bg_color' in m
        bgo = scalar_of(m['bg_opa'][1]) if 'bg_opa' in m else None
        transparent = str(bgo).strip() in ('0%', 'transp', 'TRANSP', '0')
        radius = None
        if 'radius' in m:
            try:
                radius = int(str(m['radius'][1].value))
            except ValueError:
                radius = None
        if has_bg and not transparent and (radius is None or radius < 20):
            # border_width -> 1 ; border_color -> 0x34557A
            if 'border_width' in m:
                n = m['border_width'][1]
                if isinstance(n, yaml.ScalarNode) and str(n.value) != '1':
                    edits.append((n.start_mark.line, n.start_mark.column, n.end_mark.column, 'border_width', '1'))
                    stats['bw'] += 1
            else:
                stats['no_bw'] += 1
            if 'border_color' in m:
                n = m['border_color'][1]
                if isinstance(n, yaml.ScalarNode) and str(n.value).lower() not in ('0x34557a',):
                    edits.append((n.start_mark.line, n.start_mark.column, n.end_mark.column, 'border_color', '0x34557A'))
                    stats['bc'] += 1
            else:
                stats['no_bc'] += 1
    if 'widgets' in m and isinstance(m['widgets'][1], yaml.SequenceNode):
        for ch in m['widgets'][1].value:
            walk_widget(ch, depth + 1, edits, stats)

def process(path):
    raw = io.open(path, encoding='utf-8').read()
    lines = raw.splitlines(keepends=False)
    root = yaml.compose(raw, Loader=yaml.SafeLoader)
    # yaml.compose 对未知 tag 仍可解析（不构造）
    edits = []
    stats = {'radius': 0, 'bw': 0, 'bc': 0, 'no_bw': 0, 'no_bc': 0}
    if isinstance(root, yaml.MappingNode):
        rm = map_items(root)
        if 'lvgl' in rm and isinstance(rm['lvgl'][1], yaml.MappingNode):
            lm = map_items(rm['lvgl'][1])
            if 'pages' in lm and isinstance(lm['pages'][1], yaml.SequenceNode):
                for pg in lm['pages'][1].value:
                    if not isinstance(pg, yaml.MappingNode):
                        continue
                    pm = map_items(pg)
                    if 'widgets' not in pm:
                        continue
                    ws = pm['widgets'][1]
                    if isinstance(ws, yaml.SequenceNode):
                        for w in ws.value:
                            walk_widget(w, 0, edits, stats)
    # group edits by line, apply
    by_line = {}
    for ln, c0, c1, kind, val in edits:
        by_line.setdefault(ln, []).append((c0, c1, kind, val))
    for ln, chs in by_line.items():
        line = lines[ln]
        for c0, c1, kind, val in sorted(chs, key=lambda x: -x[0]):
            line = line[:c0] + val + line[c1:]
        lines[ln] = line
    out = chr(10).join(lines)
    if raw.endswith(chr(10)):
        out += chr(10)
    if edits:
        io.open(path, 'w', encoding='utf-8', newline=chr(10)).write(out)
    return stats

def main():
    # 2026-12-25 已应用过一次：重复运行会把圆角二次缩小，默认拒绝，确需重跑加 --force
    if '--force' not in sys.argv:
        print('land_style already applied 2026-12-25; pass --force to re-run')
        return
    total = {}
    for fn in sorted(os.listdir(UI)):
        if fn.startswith('page_') and fn.endswith('.yaml'):
            st = process(os.path.join(UI, fn))
            print(fn, st)
            for k, v in st.items():
                total[k] = total.get(k, 0) + v
    print('TOTAL', total)

if __name__ == '__main__':
    main()
