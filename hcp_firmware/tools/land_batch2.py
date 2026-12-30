# -*- coding: utf-8 -*-
"""批次2落地：场景二级 / 灯光二级+三级（6页）/ 空调二级英文小字。

对应模拟页 gen_preview.py 的 _v2_scene_level2 / _v2_light_level2 / _v2_light_level3 / _v2_climate_level2。
设备端 DOM 结构为原生 LVGL YAML（button/label/obj 键），本脚本就地改 page_scene/page_light/page_climate。
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import landlib as L
from landlib import Hex

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
UI = os.path.join(ROOT, 'ui_ha_control_panel')

SCENE_EN = ('Back Home', 'Media Time', 'Rest Time', 'Voice Auto', 'Away Home', 'Motion Auto')
EN_ROOMS = ('Living Room', 'Dining Room', 'Main Room', 'Second Room', 'Study Room', 'Balcony')
AC_ROOMS = ('Living Room', 'Main Bedroom', 'Guest Bedroom', 'Study Room')


def kids_of(w, kind):
    return [c[kind] for c in (w.get('widgets') or []) if kind in c]


def remove_kids(w, pred):
    if 'widgets' in w:
        w['widgets'] = [c for c in w['widgets'] if not pred(c)]


def lbl(c):
    return c.get('label') if isinstance(c, dict) else None


def objn(c):
    return c.get('obj') if isinstance(c, dict) else None


def bar_obj(idx, x, y, w_, h_, align='LEFT_MID', radius=2):
    return {'obj': {
        'pad_all': 0, 'scrollable': False, 'scrollbar_mode': 'OFF',
        'align': align, 'x': x, 'y': y, 'width': w_, 'height': h_,
        'radius': radius, 'bg_opa': 'cover', 'border_width': 0, 'outline_width': 0,
        'id': 'v2_bar_%d' % idx, 'bg_color': Hex(0x8AA6C8)}}


def replace_str_in_lambdas(node, pairs):
    """递归把节点里字符串（含 !lambda 文本）中的旧控件 id 替换为新 id"""
    if isinstance(node, dict):
        for k, v in list(node.items()):
            if isinstance(v, str) and not isinstance(v, Hex):
                nv = v
                for a, b in pairs:
                    nv = nv.replace(a, b)
                node[k] = nv
            else:
                replace_str_in_lambdas(v, pairs)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            if isinstance(v, str) and not isinstance(v, Hex):
                nv = v
                for a, b in pairs:
                    nv = nv.replace(a, b)
                node[i] = nv
            else:
                replace_str_in_lambdas(v, pairs)


def land_scene():
    path = os.path.join(UI, 'page_scene.yaml')
    d = L.load(path)
    p = L.pages(d)['scene_page']
    for w in p['widgets']:
        b = w.get('button')
        if not b or (b.get('width'), b.get('height')) != (200, 108):
            continue
        ids = [lbl(c).get('id', '') for c in (b.get('widgets') or []) if lbl(c)]
        if not any(x.startswith('scene_name_') for x in ids):
            continue
        i = int(next(x for x in ids if x.startswith('scene_name_')).split('_')[-1])
        # 去顶部横线，改左竖线
        remove_kids(b, lambda c: objn(c) is not None and str(objn(c).get('id', '')).startswith('hcp_line_'))
        kids = b.get('widgets') or []
        icon = next(c['label'] for c in kids if lbl(c) and lbl(c).get('id') == 'hcp_icon_%d' % i)
        name = next(c['label'] for c in kids if lbl(c) and lbl(c).get('id') == 'scene_name_%d' % i)
        icon.update({'align': 'CENTER', 'x': -33, 'y': 0})
        name.update({'align': 'RIGHT_MID', 'x': -20, 'y': -10, 'text_font': 'ui_font_large'})
        kids.append({'label': {
            'id': 'v2_scene_en_%d' % i, 'text': SCENE_EN[i], 'align': 'RIGHT_MID',
            'x': -20, 'y': 18, 'text_font': 'ui_font_small', 'text_color': Hex(0x8AA6C8)}})
        kids.append(bar_obj(i, 18, 0, 3, 72))
        b['widgets'] = kids
    # on_press 即时反相 lambda 里引用的 hcp_line_0..5 → v2_bar_0..5
    replace_str_in_lambdas(d, [('id(hcp_line_%d)' % i, 'id(v2_bar_%d)' % i) for i in range(6)])
    L.dump(path, d, header='# HCP page_scene — 场景二级（v2 改版 2026-12-25 已落地，自动生成勿手改）')


def land_light():
    path = os.path.join(UI, 'page_light.yaml')
    d = L.load(path)
    ps = L.pages(d)
    # ---- 二级 ----
    p = ps['light_page']
    for w in p['widgets']:
        b = w.get('button')
        if not b or (b.get('width'), b.get('height')) != (200, 108):
            continue
        ids = [lbl(c).get('id', '') for c in (b.get('widgets') or []) if lbl(c)]
        if not any(x.startswith('light_room_name_') for x in ids):
            continue
        i = int(next(x for x in ids if x.startswith('light_room_name_')).split('_')[-1])
        remove_kids(b, lambda c: objn(c) is not None and str(objn(c).get('id', '')).startswith('hcp_line_'))
        kids = b.get('widgets') or []
        icon = next(c['label'] for c in kids if lbl(c) and lbl(c).get('id') == 'hcp_icon_%d' % (6 + i))
        name = next(c['label'] for c in kids if lbl(c) and lbl(c).get('id') == 'light_room_name_%d' % i)
        icon.update({'align': 'LEFT_MID', 'x': 32, 'y': 0})
        name.update({'align': 'RIGHT_MID', 'x': -26, 'y': -10, 'text_font': 'ui_font_large'})
        kids.append({'label': {
            'id': 'v2_light_en_%d' % i, 'text': EN_ROOMS[i], 'align': 'RIGHT_MID',
            'x': -26, 'y': 18, 'text_font': 'ui_font_small', 'text_color': Hex(0x8AA6C8)}})
        b['widgets'] = kids
    # 次卧(9) 与 书房(10) 图标对调
    ic9 = ic10 = None
    for w in p['widgets']:
        b = w.get('button')
        if not b:
            continue
        for c in (b.get('widgets') or []):
            l = lbl(c)
            if l and l.get('id') == 'hcp_icon_9':
                ic9 = l
            if l and l.get('id') == 'hcp_icon_10':
                ic10 = l
    if ic9 and ic10:
        ic9['text'], ic10['text'] = ic10['text'], ic9['text']

    # ---- 三级 6 页 ----
    for pid, p in ps.items():
        if not pid.startswith('light_') or pid == 'light_page':
            continue
        idx = 0
        for w in p['widgets']:
            b = w.get('button')
            if not b or not str(b.get('id', '')).startswith('hcp_btn_'):
                continue
            k = int(str(b['id']).split('_')[-1])
            tall = (b.get('width'), b.get('height')) == (125, 372)
            # 清理旧装饰/旧扩展（三键竖卡保留顶部横线 hcp_line）
            remove_kids(b, lambda c: (objn(c) is not None and (
                                         str(objn(c).get('id', '')).startswith('v2_bar_') or
                                         (not tall and str(objn(c).get('id', '')).startswith('hcp_line_'))))
                                     or (lbl(c) is not None and str(lbl(c).get('id', '')).startswith('v2_power_')))
            kids = b.get('widgets') or []
            icon = next(c['label'] for c in kids if lbl(c) and lbl(c).get('id') == 'hcp_icon_%d' % k)
            name = next(c['label'] for c in kids if lbl(c) and str(lbl(c).get('id', '')).startswith(('lg_', 'light_room_name_')))
            if tall:
                icon.update({'align': 'TOP_MID', 'x': 0, 'y': 84})
                name.update({'align': 'TOP_MID', 'x': 0, 'y': 176, 'text_font': 'ui_font_song_sm'})
                kids.append({'label': {
                    'id': 'v2_power_%d' % k, 'text': chr(0xF0425), 'align': 'TOP_MID',
                    'x': 0, 'y': 240, 'text_font': 'mdi_icons_44', 'text_color': Hex(0x8AA6C8)}})
            else:
                if (b.get('width'), b.get('height')) == (200, 174):
                    b.update({'width': 200, 'height': 108, 'y': 82 if idx < 2 else 214})
                icon.update({'align': 'TOP_MID', 'x': -25, 'y': 19})
                name.update({'align': 'BOTTOM_MID', 'x': -25, 'y': -20, 'text_font': 'ui_font_song_sm'})
                kids.append({'label': {
                    'id': 'v2_power_%d' % k, 'text': chr(0xF0425), 'align': 'RIGHT_MID',
                    'x': -28, 'y': 0, 'text_font': 'mdi_icons_44', 'text_color': Hex(0x8AA6C8)}})
                kids.append(bar_obj(k, 18, 0, 3, 72))
            b['widgets'] = kids
            idx += 1
    L.dump(path, d, header='# HCP page_light — 灯光二级(6房间)+三级灯格页（v2 改版 2026-12-25 已落地，自动生成勿手改）')


def land_climate():
    # R62：空调二级房间选择页已删除，顶部 4 房间胶囊直接切换，无需二级英文副标题
    return
    path = os.path.join(UI, 'page_climate.yaml')
    d = L.load(path)
    p = L.pages(d)['climate_page']
    for w in p['widgets']:
        b = w.get('button')
        if not b or (b.get('width'), b.get('height')) != (200, 174):
            continue
        ids = [lbl(c).get('id', '') for c in (b.get('widgets') or []) if lbl(c)]
        if not any(x.startswith('ac_name_') for x in ids):
            continue
        i = int(next(x for x in ids if x.startswith('ac_name_')).split('_')[-1])
        remove_kids(b, lambda c: lbl(c) is not None and str(lbl(c).get('id', '')).startswith('v2_ac_en_'))
        kids = b.get('widgets') or []
        kids.append({'label': {
            'id': 'v2_ac_en_%d' % i, 'text': AC_ROOMS[i], 'align': 'CENTER',
            'y': 56, 'text_font': 'ui_font_small', 'text_color': Hex(0x8AA6C8)}})
        b['widgets'] = kids
    L.dump(path, d, header='# HCP page_climate — 空调二级(4)+三级圆环（v2 改版落地中 2026-12-25，自动生成勿手改）')


if __name__ == '__main__':
    land_scene()
    land_light()
    land_climate()
    print('batch2 landed')
