# -*- coding: utf-8 -*-
"""落地窗帘改版到设备端 page_curtain.yaml（以模拟页 v2 为准，2026-12-25）。

二级：去顶部横线，左图标 + 右房间名(24px) + 英文小字；图标仍按开/关联动（state_refresh）。
三级（6 房）：无框/无返回键/无时间；透明返回热区 + 居中标题 + 254x230 插画（开/合两张）+ 状态字 +
底部三键（无底卡片、图标与文字随房主色）。
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import landlib as L
from landlib import Hex, Tagged

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PATH = os.path.join(ROOT, 'ui_ha_control_panel', 'page_curtain.yaml')

TITLES = ('餐厅窗帘', '书房窗帘', '主卧窗帘', '次卧窗帘', '阳台左窗帘', '阳台右窗帘')
EN = ('Dining Room', 'Study Room', 'Main Bedroom', 'Guest Bedroom', 'Balcony Left', 'Balcony Right')
COL = ('#6F9BF0', '#8FCB90', '#A57BEA', '#F59BB2', '#F7CE5B', '#F7CE5B')
ICON_OPEN, ICON_CLOSE = 0xF1846, 0xF1847
CLOTH = (True, False, True, False, True, True)

HEADER = '''# HCP page_curtain — 窗帘二级(6)+详情（v2 改版 2026-12-25 已落地，自动生成勿手改）
# 二级 slot 12-17 点击进详情；详情三键发 slot+action(open_cover/stop_cover/close_cover)。
# 三级大图（R36 起共用 2 套）：assets/curtain_icons/cab_{cloth|blind}_{open|closed}.png（254x230，开/合由 state_refresh 切换）。'''


def make_card(i, old):
    """二级卡片重排：保留原 button 尺寸/底色/边框/跳转，只改内部控件"""
    b = old['button']
    kids = []
    icon = None
    name = None
    for w in (b.get('widgets') or []):
        if 'label' in w:
            lid = str(w['label'].get('id', ''))
            if lid == 'hcp_icon_' + str(12 + i):
                icon = w
            elif lid == 'cab_name_' + str(i):
                name = w
    icon['label'].update({'align': 'LEFT_MID', 'x': 32, 'y': 0})
    name['label'].update({'align': 'RIGHT_MID', 'x': -26, 'y': -10, 'text_font': 'ui_font_large'})
    kids.append(icon)
    kids.append(name)
    kids.append({'label': {
        'id': 'v2_cab_en_' + str(i), 'text': EN[i], 'align': 'RIGHT_MID', 'x': -26, 'y': 18,
        'text_font': 'ui_font_small', 'text_color': Hex(0x8AA6C8)}})
    b['widgets'] = kids
    return old


def ctrl_btn(i, slot, x, glyph, action, label, col):
    return {'button': {
        'pad_all': 0, 'scrollable': False, 'scrollbar_mode': 'OFF',
        'x': x, 'y': 386, 'width': 120, 'height': 74,
        'bg_opa': 'transp', 'border_width': 0, 'outline_width': 0, 'radius': 0,
        'on_press': [{'homeassistant.event': {
            'event': 'esphome.hcp_scene_press',
            'data': {'slot': str(slot), 'entity': Tagged('return id(cfg_entities)[%d];' % slot, '!lambda'),
                     'action': action}}}],
        'widgets': [
            {'label': {'id': 'v2cab_%s_icon_%d' % (action.split('_')[0], i), 'text': chr(glyph),
                       'align': 'TOP_MID', 'y': 4, 'text_font': 'mdi_icons_44',
                       'text_color': L.kw(col)}},
            {'label': {'id': 'v2cab_%s_lbl_%d' % (action.split('_')[0], i), 'text': label,
                       'align': 'BOTTOM_MID', 'y': -8, 'text_font': 'ui_font_song_sm',
                       'text_color': L.kw(col)}},
        ]}}


def build_detail(i, old):
    slot = 12 + i
    col = COL[i]
    widgets = [
        {'button': {
            'pad_all': 0, 'scrollable': False, 'scrollbar_mode': 'OFF',
            'id': 'v2cab_back_hot_%d' % i, 'x': 8, 'y': 8, 'width': 56, 'height': 48,
            'bg_opa': 'transp', 'border_width': 0, 'outline_width': 0, 'radius': 0,
            'on_press': [{'lvgl.page.show': 'curtain_page'}]}},
        {'label': {'id': 'cab_title_%d' % i, 'text': TITLES[i], 'align': 'TOP_MID', 'y': 12,
                   'text_font': 'ui_font_large', 'text_color': Hex(0xFFFFFF)}},
        {'image': {'id': 'hcp_cab_icon_%d' % slot,
                   'src': 'cab_img_%s_open' % ('blind' if i in (1, 3) else 'cloth'),
                   'x': 113, 'y': 71, 'width': 254, 'height': 230, 'clickable': False}},
        {'label': {'id': 'cab_detail_name_%d' % i, 'text': '已关闭', 'align': 'TOP_MID', 'y': 311,
                   'text_font': 'ui_font_large', 'text_color': Hex(0xFFFFFF)}},
        ctrl_btn(i, slot, 40, 0xF084E, 'open_cover', '打开', col),
        ctrl_btn(i, slot, 180, 0xF03E4, 'stop_cover', '暂停', col),
        ctrl_btn(i, slot, 320, 0xF084C, 'close_cover', '关闭', col),
    ]
    old['widgets'] = widgets
    # on_load：标题模板「房间名+窗帘」
    for act in (old.get('on_load') or []):
        upd = act.get('lvgl.label.update') if isinstance(act, dict) else None
        if upd and upd.get('id') == 'cab_title_%d' % i:
            upd['text'] = Tagged('return std::string(id(cfg_names)[%d]) + "窗帘";' % slot, '!lambda')
    return old


def main():
    d = L.load(PATH)
    ps = L.pages(d)
    curt = ps['curtain_page']
    for idx, w in enumerate(list(curt['widgets'])):
        if 'button' in w:
            b = w['button']
            if b.get('width') == 200 and b.get('height') == 108:
                kids = (b.get('widgets') or [])
                nums = [str(c['label'].get('id', '')) for c in kids if 'label' in c]
                if any(x.startswith('cab_name_') for x in nums):
                    i = int(next(x for x in nums if x.startswith('cab_name_')).split('_')[-1])
                    curt['widgets'][idx] = make_card(i, w)
    for i in range(6):
        build_detail(i, ps['cab_%d_page' % i])
    L.dump(PATH, d, header=HEADER)
    print('curtain page landed')


if __name__ == '__main__':
    main()
