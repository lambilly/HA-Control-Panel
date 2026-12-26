# -*- coding: utf-8 -*-
"""落地空调三级页（圆环版，按模拟页 _v2_ac_detail 1:1）到设备端 page_climate.yaml。

每台空调（ac_0..3_page）：
  无框无返回无时间（左上透明返回热区 + 中部下滑返回由页面热区兜底），标题居中；
  左上当前温度 / 右上当前湿度；中部 270° 可拖拽大圆环（270° 弧 + 白点 + 环内模式状态 / 设定温度 / ℃ / -+ 圆键 / 提示音+屏显纯图标小键）；
  下排四键 2×2（117×49：模式 / 风速 / 睡眠 / 电源），激活只变图标与数值色，外框固定 #3A404C 1px。
"""
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import landlib as L
from landlib import Hex, Tagged

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
PATH = os.path.join(ROOT, 'ui_ha_control_panel', 'page_climate.yaml')

AC_NAMES = ('客厅空调', '主卧空调', '次卧空调', '书房空调')
HEADER = '# HCP page_climate — 空调二级(4)+三级圆环（v2 改版 2026-12-25 已落地，自动生成勿手改）'


def lb(text, font, color, **kw):
    d = {'text': text, 'text_font': font, 'text_color': Hex(color)}
    d.update(kw)
    return {'label': d}


def btn(**kw):
    return {'button': kw}


def obj(**kw):
    return {'obj': kw}


def ev_action(slot, action, extra=None):
    data = {'slot': str(slot), 'entity': Tagged('return id(cfg_entities)[%d];' % slot, '!lambda'),
            'action': action}
    if extra:
        data.update(extra)
    return {'homeassistant.event': {'event': 'esphome.hcp_scene_press', 'data': data}}


KEY_SPEC = {
    'mode': ('模式', '\U000F0717', 'mode_cycle', '关闭'),
    'fan': ('风速', '\U000F0210', 'fan_cycle', '自动'),
    'sleep': ('睡眠', '\U000F04B2', 'sleep_toggle', '关'),
    'power': ('电源', '\U000F0425', 'power_toggle', '关'),
}


def build_page(i, old):
    s = str(i)
    slot = 18 + i

    def hot(id_):
        return btn(id=id_, pad_all=0, scrollable=False, scrollbar_mode='OFF', x=8, y=8, width=56, height=48,
                   bg_opa='0%', border_width=0, outline_width=0, radius=0,
                   on_press=[{'lvgl.page.show': 'climate_page'}])

    def key(kind, x, y):
        lbl_txt, icon, ev, val = KEY_SPEC[kind]
        return btn(id='v2ac_%s_btn_%s' % (kind, s), pad_all=0, scrollable=False, scrollbar_mode='OFF',
                   x=x, y=y, width=117, height=49, bg_color=Hex(0x232426), bg_opa='cover',
                   radius=6, border_width=1, border_color=Hex(0x3A404C), outline_width=0,
                   on_press=[ev_action(slot, ev)],
                   widgets=[
                       lb(icon, 'mdi_icons_28', 0x8AA6C8, id='v2ac_%s_icon_%s' % (kind, s), x=10, align='LEFT_MID'),
                       lb(lbl_txt, 'ui_font_small', 0xFFFFFF, x=42, align='LEFT_MID'),
                       lb(val, 'ui_font_small', 0x8AA6C8, id='v2ac_%s_val_%s' % (kind, s), x=-10, align='RIGHT_MID'),
                   ])

    def round_key(kind, x, icon, ev):
        return btn(id='v2ac_%s_%s' % (kind, s), pad_all=0, scrollable=False, scrollbar_mode='OFF',
                   x=x, y=288, width=48, height=48, bg_color=Hex(0x262728), bg_opa='cover', radius=24,
                   border_width=1, border_color=Hex(0x5A6472), outline_width=0,
                   on_press=[ev_action(slot, ev)],
                   widgets=[lb(icon, 'mdi_icons_28', 0xFFFFFF, align='CENTER')])

    arc = {'arc': {
        'id': 'v2ac_arc_' + s,
        'x': 120, 'y': 104, 'width': 240, 'height': 240,
        'value': 62, 'min_value': 0, 'max_value': 100,
        'start_angle': 135, 'end_angle': 45,
        'adjustable': True,
        'arc_width': 14, 'arc_color': Hex(0x2A2B2E), 'radius': 7,
        'indicator': {'arc_color': Hex(0xFFA726), 'arc_width': 14, 'radius': 7},
        'knob': {'bg_opa': '0%', 'border_width': 0, 'outline_width': 0, 'pad_all': 0},
        'on_value': [{'lambda':
            'if (hcp_ac::syncing) return;\n'
            'int i = %d;\n'
            'int t = 16 + (int) lroundf(x / 100.0f * 16.0f);\n'
            'if (t < 16) t = 16; if (t > 32) t = 32;\n'
            'hcp_ac::arc_val[i] = t;\n'
            'char b[8]; snprintf(b, sizeof(b), "%%d", t);\n'
            'lv_label_set_text(id(v2ac_settemp_%s), b);' % (i, s)}],
        'on_release': [{
            'homeassistant.event': {
                'event': 'esphome.hcp_scene_press',
                'data': {
                    'slot': str(slot),
                    'entity': Tagged('return id(cfg_entities)[%d];' % slot, '!lambda'),
                    'action': 'temp_arc',
                    'value': Tagged('return std::to_string(hcp_ac::arc_val[%d]);' % i, '!lambda'),
                }}}],
    }}

    widgets = [
        hot('v2ac_back_hot_' + s),
        lb(AC_NAMES[i], 'ui_font_large', 0xFFFFFF, id='v2ac_title_' + s, x=0, y=12, align='TOP_MID'),
        # 左上：当前温度
        lb('当前温度', 'ui_font_small', 0x8AA6C8, x=48, y=62),
        lb('--℃', 'ui_font_large', 0xFFFFFF, id='v2ac_room_' + s, x=48, y=82),
        # 右上：当前湿度
        lb('当前湿度', 'ui_font_small', 0x8AA6C8, x=-48, y=62, align='TOP_RIGHT'),
        lb('--%', 'ui_font_large', 0xFFFFFF, id='v2ac_hum_' + s, x=-48, y=82, align='TOP_RIGHT'),
        arc,
        # 圆环上的白点（由刷新脚本按角度摆放）
        obj(id='v2ac_kn_' + s, x=292, y=120, width=18, height=18, bg_color=Hex(0xFFFFFF), bg_opa='cover', radius=9),
        lb('关闭', 'ui_font_large', 0x8AA6C8, id='v2ac_state_' + s, x=0, y=166, align='TOP_MID'),
        lb('--', 'ui_font_temp_big', 0xFFFFFF, id='v2ac_settemp_' + s, x=0, y=196, width=160, height=80,
           align='TOP_MID', text_align='CENTER'),
        lb('℃', 'ui_font_large', 0xFFFFFF, x=286, y=208),
        round_key('down', 172, '\U000F0374', 'temp_down'),
        round_key('up', 260, '\U000F0415', 'temp_up'),
        key('mode', 116, 352),
        key('fan', 247, 352),
        key('sleep', 116, 409),
        key('power', 247, 409),
        # 圆环内模式字左右两个纯图标小键（无底色无外圈 18×18）
        btn(id='v2ac_beep_btn_' + s, pad_all=0, scrollable=False, scrollbar_mode='OFF', x=186, y=170,
            width=18, height=18, bg_opa='0%', border_width=0, outline_width=0, radius=0,
            on_press=[ev_action(slot, 'beep_toggle')],
            widgets=[lb('\U000F075F', 'mdi_icons', 0x8AA6C8, id='v2ac_beep_icon_' + s, align='CENTER')]),
        btn(id='v2ac_disp_btn_' + s, pad_all=0, scrollable=False, scrollbar_mode='OFF', x=276, y=170,
            width=18, height=18, bg_opa='0%', border_width=0, outline_width=0, radius=0,
            on_press=[ev_action(slot, 'disp_toggle')],
            widgets=[lb('\U000F032E', 'mdi_icons', 0x8AA6C8, id='v2ac_disp_icon_' + s, align='CENTER')]),
    ]
    old['widgets'] = widgets
    old['on_load'] = [
        {'lambda': 'id(hcp_current_page) = 4;'},
        {'lvgl.label.update': {'id': 'v2ac_title_%s' % s,
                               'text': Tagged('return std::string(id(cfg_names)[%d]) + "空调";' % slot, '!lambda')}},
        {'script.execute': 'hcp_ac_detail_refresh'},
    ]
    return old


def main():
    d = L.load(PATH)
    ps = L.pages(d)
    for i in range(4):
        build_page(i, ps['ac_%d_page' % i])
    L.dump(PATH, d, header=HEADER)
    print('ac detail pages landed')


if __name__ == '__main__':
    main()
