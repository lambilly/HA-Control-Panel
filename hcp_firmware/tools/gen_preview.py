# -*- coding: utf-8 -*-
"""从 ui_ha_control_panel/*.yaml 生成 preview/index.html（与硬件 UI 1:1 的离线模拟器）

用法（在 hcp_firmware 目录下）：
    python tools/gen_preview.py

做三件事：
1. 解析各 page_*.yaml 的 LVGL 控件树（位置/尺寸/对齐/颜色/字体/文字/图标/点击事件），
   以及 on_load 里 cfg_names[槽位] → label 的动态名称绑定；
2. 解析 fonts.yaml（字号 + 是否 MDI 图标字库）与 include/hcp_config.h（51 键默认名/实体）；
3. 套用 tools/preview_template.html 模板，输出 preview/index.html。

硬件 UI 有改动时重跑本脚本即可同步模拟器，无需手改 HTML。
"""
import io
import json
import os
import re
import copy

import base64
import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, 'ui_ha_control_panel')
PREVIEW = os.path.join(ROOT, 'preview')
TEMPLATE = os.path.join(ROOT, 'tools', 'preview_template.html')
OUT = os.path.join(PREVIEW, 'index.html')

PAGE_FILES = [
    'page_boot.yaml', 'page_home.yaml', 'page_scene.yaml', 'page_light.yaml', 'page_curtain.yaml',
    'page_climate.yaml', 'page_music.yaml', 'page_settings.yaml',
    'page_env.yaml', 'page_provision.yaml',
]
PAGE_TITLES = {
    'home_page': '首页', 'scene_page': '场景', 'light_page': '灯光', 'curtain_page': '窗帘',
    'music_page': '音乐', 'settings_page': '设置', 'env_page': '待机 / 屏保',
    'boot_page': '启动页', 'settings_hardware': '设置 · 硬件信息',
    'provision_page': '首次接入引导',
    # 灯光二级（6 个房间）
    'light_keting_page': '灯光 · 客厅', 'light_canting_page': '灯光 · 餐厅',
    'light_zhuwu_page': '灯光 · 主卧', 'light_ciwo_page': '灯光 · 次卧',
    'light_shufang_page': '灯光 · 书房', 'light_yangtai_page': '灯光 · 阳台',
    # 窗帘二级（6 路）
    'cab_0_page': '窗帘 · 餐厅', 'cab_1_page': '窗帘 · 书房',
    'cab_2_page': '窗帘 · 主卧', 'cab_3_page': '窗帘 · 次卧',
    'cab_4_page': '窗帘 · 阳台左', 'cab_5_page': '窗帘 · 阳台右',
    # 空调二级 / 三级（4 台）
    'ac_0_page': '空调 · 客厅', 'ac_1_page': '空调 · 主卧',
    'ac_2_page': '空调 · 次卧', 'ac_3_page': '空调 · 书房',
    # 音乐三级
    'player_music_page': '音乐', 'player_audio_page': '书房音响',
    # 设置二级
    'settings_display': '设置 · 显示', 'settings_standby': '设置 · 待机',
    'settings_sound': '设置 · 声音', 'settings_personal': '设置 · 个性化',
    'settings_system': '设置 · 系统信息',
}

COLOR_KEYS = {'bg_color', 'border_color', 'text_color'}
PCT_RE = re.compile(r'^(\d+(?:\.\d+)?)%$')

# ===== 改版模拟预览（仅影响 preview/index.html，不动设备 YAML；确认后再落地固件） =====
V2_PREVIEW = False  # 2026-12-25 v2 改版已全部落地设备 YAML，预览直接按 YAML 生成，不再二次套改版


def _v2_gray(c):
    """蓝系卡片背景 → 灰黑（保留深浅层次），语义色（紫/绿/粉/橙/红等）保持"""
    if not isinstance(c, str) or not c.startswith('#') or len(c) != 7:
        return c
    try:
        r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    except ValueError:
        return c
    mx, mn = max(r, g, b), min(r, g, b)
    sat = (mx - mn) / max(mx, 1)
    # 蓝色主导且非高饱和语义色 → 冷灰黑，亮度压缩到 0x12..0x34
    if b >= r and b >= g and (b - r) >= 8 and sat < 0.9:
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        v = int(max(0x12, min(0x34, 0x10 + lum * 0.42)))
        return '#%02X%02X%02X' % (v, v + 1, v + 3)
    return c


def _v2_green(c):
    """蓝系卡片背景 → 墨绿（保留深浅层次），语义色保持"""
    if not isinstance(c, str) or not c.startswith('#') or len(c) != 7:
        return c
    try:
        r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    except ValueError:
        return c
    mx, mn = max(r, g, b), min(r, g, b)
    sat = (mx - mn) / max(mx, 1)
    if b >= r and b >= g and (b - r) >= 8 and sat < 0.9:
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        v = int(max(0x0E, min(0x32, 0x0A + lum * 0.40)))
        return '#%02X%02X%02X' % (v, min(255, v + 18), min(255, v + 6))
    return c


def _v2_purple(c):
    """蓝系卡片背景 → 暗紫（保留深浅层次），语义色保持"""
    if not isinstance(c, str) or not c.startswith('#') or len(c) != 7:
        return c
    try:
        r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    except ValueError:
        return c
    mx, mn = max(r, g, b), min(r, g, b)
    sat = (mx - mn) / max(mx, 1)
    if b >= r and b >= g and (b - r) >= 8 and sat < 0.9:
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        v = int(max(0x10, min(0x30, 0x0C + lum * 0.38)))
        return '#%02X%02X%02X' % (min(255, v + 10), v, min(255, v + 20))
    return c


def _v2_amber(c):
    """蓝系卡片背景 → 琥珀暖棕（同步 HMP 主题 4，与 include/hcp_theme.h map() 一致）"""
    if not isinstance(c, str) or not c.startswith('#') or len(c) != 7:
        return c
    try:
        r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    except ValueError:
        return c
    mx, mn = max(r, g, b), min(r, g, b)
    sat = (mx - mn) / max(mx, 1)
    if b >= r and b >= g and (b - r) >= 8 and sat < 0.9:
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        v = int(max(0x12, min(0x32, 0x0E + lum * 0.40)))
        return '#%02X%02X%02X' % (min(255, v + 14), min(255, v + 2), max(6, v - 12))
    return c


def _v2_wine(c):
    """蓝系卡片背景 → 酒红（同步 HMP 主题 5，与 include/hcp_theme.h map() 一致）"""
    if not isinstance(c, str) or not c.startswith('#') or len(c) != 7:
        return c
    try:
        r, g, b = int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)
    except ValueError:
        return c
    mx, mn = max(r, g, b), min(r, g, b)
    sat = (mx - mn) / max(mx, 1)
    if b >= r and b >= g and (b - r) >= 8 and sat < 0.9:
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        v = int(max(0x10, min(0x30, 0x0C + lum * 0.38)))
        return '#%02X%02X%02X' % (min(255, v + 16), max(6, v - 4), min(255, v + 4))
    return c


def _v2_node(n, depth=0):
    if not isinstance(n, dict):
        return
    # 沉浸式音乐播放页 / 空调圆环页完全按参考图配色，不参与圆角/主题/描边映射
    if str(n.get('id', '')).startswith(('v2mp_', 'v2ac_', 'v2cab_')):
        for ch in (n.get('k') or []):
            _v2_node(ch, depth + 1)
        return
    if n.get('t') in ('button', 'obj', 'slider'):
        # 圆角缩小（>=20 视为圆形/圆点，保持圆形不变）
        if 'radius' in n and n['radius'] < 20:
            n['radius'] = max(2, int(round(n['radius'] * 0.45)))
        # 四套卡片配色：0=深蓝(原版) / 1=灰黑 / 2=墨绿 / 3=暮紫（默认灰黑）
        # 状态联动竖线 v2_bar_* 不参与主题映射，颜色由状态刷新直接控制
        if 'bg' in n and not str(n.get('id', '')).startswith(('v2_bar_', 'hcp_line_', 'home_icon_card_')):
            n['c4'] = [n['bg'], _v2_gray(n['bg']), _v2_green(n['bg']), _v2_purple(n['bg']), _v2_amber(n['bg']), _v2_wine(n['bg'])]
            n['bg'] = n['c4'][1]
        # 只替换最外层卡片容器（第一层）的原蓝框线为极淡描边，内层控件保留原边框
        if depth == 0:
            n.pop('border', None)
            n.pop('bw', None)
            n['softBd'] = True
            # 首页音乐/设置两个圆键：圆线不随主题淡描边，改由 applyHome() 与中间图标同色联动
            if n.get('id') in ('btn_music_play', 'btn_home_volume'):
                n['softBd'] = False
                n['border'] = '#3A5F86'
                n['bw'] = 1
    for ch in (n.get('k') or []):
        _v2_node(ch, depth + 1)


AC_PM_C4 = ('#1D4372', '#2C2F33', '#254131', '#332744', '#3D2C14', '#3D1D28')  # 空调三级 ± 圆键底（与 include/hcp_theme.h ac_pm 一致，六主题）


def apply_theme_meta(model):
    """主题联动元数据（落地后仍需要）：为预览每个带底色控件填 c4=[深蓝,灰黑,墨绿,暮紫,琥珀,酒红] 六套配色，
    以及首层淡描边 softBd 标记（颜色随主题 edge 变）；不改任何布局/圆角/文案。"""
    def walk(n, depth):
        if not isinstance(n, dict):
            return
        nid = str(n.get('id', ''))
        if nid.startswith(('v2mp_', 'v2cab_')):
            return
        if nid.startswith('v2ac_'):
            # 空调三级：± 圆键（AC_PM_C4）与下排四键（AC_KEY_C4）底色随主题、1px 边框走主题 edge；
            # 其余 v2ac_ 控件（圆弧/封面/文字）保持固定配色
            c4 = None
            if re.match(r'^v2ac_(?:down|up)_\d$', nid):
                c4 = AC_PM_C4
            elif re.match(r'^v2ac_(?:mode|fan|sleep|power)_btn_\d$', nid):
                c4 = AC_KEY_C4
            if c4 and n.get('t') == 'button':
                n['bg'] = c4[0]
                n['c4'] = list(c4)
                n.pop('border', None)
                n.pop('bw', None)
                n['softBd'] = True
            for ch in (n.get('k') or []):
                walk(ch, depth + 1)
            return
        if n.get('t') in ('button', 'obj', 'slider'):
            if 'bg' in n and not str(n.get('id', '')).startswith(('v2_bar_', 'hcp_line_', 'home_icon_card_')):
                n['c4'] = [n['bg'], _v2_gray(n['bg']), _v2_green(n['bg']), _v2_purple(n['bg']), _v2_amber(n['bg']), _v2_wine(n['bg'])]
            if depth == 0 and str(n.get('border', '')).upper() == '#34557A' and (n.get('bw') or 0) == 1:
                n.pop('border', None)
                n.pop('bw', None)
                n['softBd'] = True
        for ch in (n.get('k') or []):
            walk(ch, depth + 1)

    for p in model['pages']:
        for n in (p.get('k') or []):
            walk(n, 0)


def _v2_rewrite_go(n, old, new):
    if not isinstance(n, dict):
        return
    for a in (n.get('act') or []):
        if a.get('go') == old:
            a['go'] = new
    for ch in (n.get('k') or []):
        _v2_rewrite_go(ch, old, new)


def _v2_rewrite_text(n, old, new):
    if not isinstance(n, dict):
        return
    if n.get('text') == old:
        n['text'] = new
    for ch in (n.get('k') or []):
        _v2_rewrite_text(ch, old, new)


EN_ROOMS = ('Living Room', 'Dining Room', 'Main Room', 'Second Room', 'Study Room', 'Balcony')
CAB_ROOMS = ('Dining Room', 'Study Room', 'Main Room', 'Second Room', 'Balcony Left', 'Balcony Right')
AC_ROOMS = ('Living Room', 'Main Bedroom', 'Guest Bedroom', 'Study Room')
SCENE_EN = ('Back Home', 'Media Time', 'Rest Time', 'Voice Auto', 'Away Home', 'Motion Auto')


def _v2_music_player(p):
    """音乐播放页照参考图改版：全屏沉浸、无边框、无返回键（下滑手势 + 左上角透明热区）；
    顶部 Source/Zone 条、圆形封面、左右音量条、底部播控，全部与 ST.media / 实体联动"""
    if p['id'] != 'player_music_page':
        return

    def lb(text, font, color, **kw):
        return {'t': 'label', 'text': text, 'font': font, 'color': color, **kw}

    def obj(**kw):
        return {'t': 'obj', **kw}

    def hot(id_, **kw):
        return {'t': 'button', 'id': id_, **kw}

    p['k'] = [
        # 左上角透明返回热区（R36 下移至 y=56 并放大到 64x64）
        hot('v2mp_back_hot', x=16, y=8, w=56, h=40, act=[{'go': 'home_page'}]),
        # 顶部 Zone1 / Zone2 选择（R36 去掉 v2mp_src_bar 长外框，直接摊在壁纸上）
        hot('v2mp_zone1', x=136, y=26, w=94, h=36, bg='#0F2038', border='#34557A', bw=1, radius=18, k=[
            lb('\U000F0387', 'mdi_icons_20', '#8AA6C8', id='v2mp_zone1_icon', x=18, y=8),
            lb('客厅', 'ui_font_song_sm', '#8AA6C8', id='v2mp_zone1_lbl', x=42, y=8),
        ]),
        hot('v2mp_zone2', x=250, y=26, w=94, h=36, bg='#0F2038', border='#34557A', bw=1, radius=18, k=[
            lb('\U000F04C3', 'mdi_icons_20', '#8AA6C8', id='v2mp_zone2_icon', x=18, y=8),
            lb('书房', 'ui_font_song_sm', '#8AA6C8', id='v2mp_zone2_lbl', x=42, y=8),
        ]),
        hot('v2mp_src_btn', x=408, y=20, w=48, h=48, k=[
            lb('\U000F0CB8', 'mdi_icons_28', '#C6E85A', id='v2mp_src_icon', align='CENTER'),
        ]),
        # 左音量条 = Zone1（客厅音乐 esplayer_main）
        lb('\U000F057E', 'mdi_icons_28', '#FFFFFF', id='v2mp_vl_icon', x=24, y=96),
        lb('80', 'ui_font_large', '#FFFFFF', id='v2mp_vl_val', x=28, y=134),
        obj(id='v2mp_vl_trk', x=36, y=180, w=8, h=150, bg='#2A303C', radius=4),
        obj(id='v2mp_vl_fill', x=36, y=210, w=8, h=120, bg='#FF9800', radius=4),
        obj(id='v2mp_vl_kn', x=24, y=194, w=32, h=32, bg='#FFFFFF', radius=16),
        hot('v2mp_vl_hot', x=12, y=170, w=56, h=170),
        # 右音量条 = Zone2（书房音响 hifi_usb_audio）
        lb('\U000F057E', 'mdi_icons_28', '#8AA6C8', id='v2mp_vr_icon', x=-24, y=96, align='TOP_RIGHT'),
        lb('50', 'ui_font_large', '#8AA6C8', id='v2mp_vr_val', x=-28, y=134, align='TOP_RIGHT'),
        obj(id='v2mp_vr_trk', x=436, y=180, w=8, h=150, bg='#2A303C', radius=4),
        obj(id='v2mp_vr_fill', x=436, y=255, w=8, h=75, bg='#8AA6C8', radius=4),
        obj(id='v2mp_vr_kn', x=424, y=239, w=32, h=32, bg='#FFFFFF', radius=16),
        hot('v2mp_vr_hot', x=412, y=170, w=56, h=170),
        # 圆形专辑封面（缩小至 200px；三层颜色随当前 Zone 主题色联动，点按播放/暂停）
        hot('v2mp_cover', x=140, y=112, w=200, h=200, bg='#D9601E', radius=100,
            act=[{'ev': 'play_pause', 'slot': 47}], k=[
            obj(id='v2mp_cover2', x=14, y=14, w=172, h=172, bg='#EF7A28', radius=86, k=[
                obj(id='v2mp_cover3', x=14, y=14, w=144, h=144, bg='#FF9A3C', radius=72, k=[
                    lb('\U000F0387', 'mdi_icons_72', '#FFFFFF', id='v2mp_cover_icon', align='CENTER', y=0),
                ]),
            ]),
        ]),
        # 信息行：循环（含单曲循环）/ 无序顺序播放 / 超长滚动歌名 / 书房音响电源圆键
        # 循环键右移收紧与顺序播放键的间距：两键各 44 宽紧邻（中心 72 / 116，图标视觉间距 28→16px）
        hot('v2mp_repeat_btn', x=72, y=352, w=44, h=44, act=[{'ev': 'repeat_all', 'slot': 47}], k=[
            lb('\U000F0456', 'mdi_icons_28', '#FFFFFF', id='v2mp_repeat_icon', align='CENTER'),
        ]),
        hot('v2mp_shuffle_btn', x=116, y=352, w=44, h=44, act=[{'ev': 'shuffle_toggle', 'slot': 47}], k=[
            lb('\U000F049E', 'mdi_icons_28', '#8AA6C8', id='v2mp_shuffle_icon', align='CENTER'),
        ]),
        # 曲名用全字库 ui_font_song_sm（16px，与首页/设备音乐页曲名同一字库，不再新增 20px 全字库）
        lb('Without You', 'ui_font_song_sm', '#FFFFFF', id='v2mp_song',
           x=0, y=365, w=200, align='TOP_MID', ta='CENTER', lm='SCROLL_CIRCULAR'),
        # 取代原 USB 标签：圆形书房音响电源开关（关联 switch.cmpower_w1_slave_switch / media_player.hifi_usb_audio）
        # 与左侧循环键左右对称：循环键 x=50..94（中心 72）→ 镜像中心 408，电源键 x=386..430
        hot('v2mp_power_btn', x=364, y=352, w=44, h=44, k=[
            lb('\U000F0425', 'mdi_icons_28', '#8AA6C8', id='v2mp_power_icon', align='CENTER'),
        ]),
        # 底部进度条（无 SD 音源，进度对应当前 Zone 媒体实体）
        obj(id='v2mp_prog_bg', x=64, y=404, w=352, h=3, bg='#3A404C', radius=2),
        obj(id='v2mp_prog_fg', x=64, y=404, w=176, h=3, bg='#FF9800', radius=2),
        hot('v2mp_prog_hot', x=64, y=396, w=352, h=20),
        # 底部播控（无卡片背景）
        {'t': 'button', 'id': 'v2mp_prev_btn', 'x': 64, 'y': 414, 'w': 96, 'h': 58,
         'act': [{'ev': 'previous', 'slot': 47}],
         'k': [lb('\U000F04AE', 'mdi_icons_44', '#FFFFFF', align='CENTER')]},
        {'t': 'button', 'id': 'v2mp_play_btn', 'x': 192, 'y': 414, 'w': 96, 'h': 58,
         'act': [{'ev': 'play_pause', 'slot': 47}],
         'k': [lb('\U000F03E4', 'mdi_icons_44', '#FFFFFF', id='v2mp_play_icon', align='CENTER')]},
        {'t': 'button', 'id': 'v2mp_next_btn', 'x': 320, 'y': 414, 'w': 96, 'h': 58,
         'act': [{'ev': 'next', 'slot': 47}],
         'k': [lb('\U000F04AD', 'mdi_icons_44', '#FFFFFF', align='CENTER')]},
    ]


def _v2_scene_level2(p):
    """场景二级 6 键：照灯光三级排版，左竖线 + 中图标 + 右中文名与英文小字"""
    if p['id'] != 'scene_page':
        return
    for n in (p.get('k') or []):
        if n.get('t') != 'button' or n.get('w') != 200 or n.get('h') != 108:
            continue
        kids = [c for c in (n.get('k') or [])
                if not str(c.get('id', '')).startswith(('hcp_line_', 'v2_bar_'))]
        icon = next((c for c in kids if str(c.get('id', '')).startswith('hcp_icon_')), None)
        name = next((c for c in kids if str(c.get('id', '')).startswith('scene_name_')), None)
        if not icon and not name:
            continue
        idx = int(str(icon['id']).split('_')[-1]) if icon else int(str(name['id']).split('_')[-1])
        if icon:
            icon.update({'align': 'CENTER', 'x': -33, 'y': 0})
        if name:
            # R43：恢复英文副标题（中文名 y=-10，英文 y=18），与设备 YAML 一致
            name.update({'align': 'RIGHT_MID', 'x': -20, 'y': -10, 'font': 'ui_font_large'})
        kids.append({
            't': 'obj', 'id': 'v2_bar_' + str(idx),
            'x': 18, 'y': 0, 'w': 3, 'h': 72, 'align': 'LEFT_MID',
            'bg': '#8AA6C8', 'bgo': 1.0, 'bw': 0, 'radius': 2,
        })
        n['k'] = kids


def _v2_curtain_level2(p):
    """窗帘二级 6 房间卡：照灯光二级排布，去横线、左图标（与开/关联动）+ 右房间大号字与英文小字"""
    if p['id'] != 'curtain_page':
        return
    for n in (p.get('k') or []):
        if n.get('t') != 'button' or n.get('w') != 200 or n.get('h') != 108:
            continue
        kids = [c for c in (n.get('k') or [])
                if not str(c.get('id', '')).startswith(('hcp_line_', 'v2_cab_en_', 'v2_bar_'))]
        icon = next((c for c in kids if str(c.get('id', '')).startswith('hcp_icon_')), None)
        name = next((c for c in kids if str(c.get('id', '')).startswith('cab_name_')), None)
        if not icon and not name:
            continue
        idx = int(str(icon['id']).split('_')[-1]) if icon else int(str(name['id']).split('_')[-1]) + 12
        if icon:
            # 图标位置与场景二级完全一致（竖线右缘 21→图标左缘 45，间距 24）
            icon.update({'align': 'CENTER', 'x': -33, 'y': 0})
        if name:
            name.update({'align': 'LEFT_MID', 'x': 113, 'y': -10, 'font': 'ui_font_large'})
            kids.append({
                't': 'label', 'id': 'v2_cab_en_' + str(idx - 12),
                'text': '已关闭', 'font': 'ui_font_small', 'color': '#B39DFF',
                'align': 'LEFT_MID', 'x': 113, 'y': 18,
            })
        # 左侧状态竖线：位置/尺寸同场景二级，颜色由状态刷新联动
        kids.append({
            't': 'obj', 'id': 'v2_bar_' + str(idx),
            'x': 18, 'y': 0, 'w': 3, 'h': 72, 'align': 'LEFT_MID',
            'bg': '#B39DFF', 'bgo': 1.0, 'bw': 0, 'radius': 2,
        })
        n['k'] = kids


CAB_TITLES = ('餐厅窗帘', '书房窗帘', '主卧窗帘', '次卧窗帘', '阳台左窗帘', '阳台右窗帘')
CAB_CLOTH = (True, False, True, False, True, True)
# 各房窗帘插画主色（底部三键图标/文字随房同色；与 assets/curtain_icons PAL 一致）
CAB_COL = ('#6F9BF0', '#8FCB90', '#A57BEA', '#F59BB2', '#F7CE5B', '#F7CE5B')


def _v2_curtain_detail(p):
    """窗帘三级改沉浸式（同空调/音乐页）：无卡片外框、无返回键（左上透明热区 + 下滑返回）、无时间；
    居中房间标题 + 150px 状态大图标（开/关随状态变黄/紫、布帘/百叶随房型）+ 状态字；
    底部三键改无底卡片大图标（打开 / 暂停 / 关闭），保留 open_cover/stop_cover/close_cover 动作与槽位 12+i"""
    m = re.match(r'cab_(\d)_page$', p['id'])
    if not m:
        return
    i = int(m.group(1))
    s = str(i)
    slot = 12 + i

    def lb(text, font, color, **kw):
        return {'t': 'label', 'text': text, 'font': font, 'color': color, **kw}

    def btn(**kw):
        return {'t': 'button', **kw}

    ico_closed = '\U000F1847' if CAB_CLOTH[i] else '\U000F1A2C'

    def ctrl(kind, x, icon, ev, label):
        return btn(id='v2cab_' + kind + '_' + s, x=x, y=386, w=120, h=74,
                   act=[{'ev': ev, 'slot': slot}], k=[
            lb(icon, 'mdi_icons_44', CAB_COL[i], id='v2cab_' + kind + '_icon_' + s,
               align='TOP_MID', y=4),
            # 底部文字加大到与灯名同级 16px（ui_font_song_sm），并上移贴近图标（行距收紧）
            lb(label, 'ui_font_song_sm', CAB_COL[i], id='v2cab_' + kind + '_lbl_' + s,
               align='BOTTOM_MID', y=-8),
        ])

    p['k'] = [
        # 左上透明返回热区（无返回键、无边框、无底色）+ 中部下滑返回
        btn(id='v2cab_back_hot_' + s, x=8, y=8, w=56, h=48, act=[{'go': 'curtain_page'}]),
        lb(CAB_TITLES[i], 'ui_font_large', '#FFFFFF', id='cab_title_' + str(i),
           x=0, y=12, align='TOP_MID'),
        # 中部状态大插画（220×200 扁平矢量风：布帘/百叶 × 开/合 四张，见 assets/curtain_icons/）
        {'t': 'image', 'id': 'hcp_cab_icon_' + str(slot), 'x': 113, 'y': 71, 'w': 254, 'h': 230,
         'src': 'cab_%d_open' % i},
        lb('已关闭', 'ui_font_large', '#FFFFFF', id='cab_detail_name_' + s,
           x=0, y=311, align='TOP_MID'),
        # 底部三键（无底卡片，纯图标+小字）
        ctrl('open', 40, '\U000F084E', 'open_cover', '打开'),
        ctrl('stop', 180, '\U000F03E4', 'stop_cover', '暂停'),
        ctrl('close', 320, '\U000F084C', 'close_cover', '关闭'),
    ]


def _v2_climate_level2(p):
    """空调二级 4 房间卡：房间名下方增加英文小字"""
    if p['id'] != 'climate_page':
        return
    for n in (p.get('k') or []):
        if n.get('t') != 'button' or n.get('w') != 200 or n.get('h') != 174:
            continue
        name = next((c for c in (n.get('k') or []) if str(c.get('id', '')).startswith('ac_name_')), None)
        if not name:
            continue
        idx = int(str(name['id']).split('_')[-1])
        kids = [c for c in (n.get('k') or []) if not str(c.get('id', '')).startswith('v2_ac_en_')]
        kids.append({
            't': 'label', 'id': 'v2_ac_en_' + str(idx),
            'text': AC_ROOMS[idx], 'font': 'ui_font_small', 'color': '#8AA6C8',
            'align': 'CENTER', 'y': 56,
        })
        n['k'] = kids


AC_NAMES = ('客厅空调', '主卧空调', '次卧空调', '书房空调')
# 空调四键底色跟随四套主题（与沉浸式圆环固定配色区分开）
AC_KEY_C4 = ('#16345C', '#232426', '#1D2F23', '#281E32', '#33240F', '#31161F')


def _v2_ac_detail(p):
    """空调三级照参考图改版：温湿度在顶栏两侧；提示音/屏显两小圆键分列圆环内模式状态字左右（一边一个）；
    中部 270° 大圆环温控（底部 90° 缺口，弧+圆点联动设定温度与模式色）、环内 -/+ 圆键（加 1px 细外框线、激活不换色），
    下排 2×2 四键：宽 130→117、高 54→49（各缩短 10%），列间距 14 不变（整体居中 x116/x247）、行距 8 不变；
    全部单键循环、无下拉框，激活只变图标/数值颜色、外框线保持 #3A404C 1px 不变"""
    m = re.match(r'ac_(\d)_page$', p['id'])
    if not m:
        return
    i = int(m.group(1))
    s = str(i)
    slot = 18 + i

    def lb(text, font, color, **kw):
        return {'t': 'label', 'text': text, 'font': font, 'color': color, **kw}

    def obj(**kw):
        return {'t': 'obj', **kw}

    def btn(**kw):
        return {'t': 'button', **kw}

    def key(kind, x, y, icon, ev, val):
        return btn(id='v2ac_' + kind + '_btn_' + s, x=x, y=y, w=117, h=49, bg=AC_KEY_C4[1],
                   c4=list(AC_KEY_C4), bgo=1.0, radius=6, border='#3A404C', bw=1,
                   act=[{'ev': ev, 'slot': slot}], k=[
            lb(icon, 'mdi_icons_28', '#8AA6C8', id='v2ac_' + kind + '_icon_' + s, x=10, align='LEFT_MID'),
            lb({'mode': '模式', 'fan': '风速', 'sleep': '睡眠', 'power': '电源'}[kind],
               'ui_font_small', '#FFFFFF', x=42, align='LEFT_MID'),
            lb(val, 'ui_font_small', '#8AA6C8', id='v2ac_' + kind + '_val_' + s, x=-10, align='RIGHT_MID'),
        ])

    p['k'] = [
        # 同音乐页：无返回键，左上角全透明热区兜底 + 中部下滑返回
        btn(id='v2ac_back_hot_' + s, x=8, y=8, w=40, h=40, act=[{'go': 'home_page'}]),
        lb(AC_NAMES[i], 'ui_font_large', '#FFFFFF', id='v2ac_title_' + s, x=0, y=12, align='TOP_MID'),
        # 当前温度 / 当前湿度（顶栏不再放提示音/屏显/时间）
        lb('当前温度', 'ui_font_small', '#8AA6C8', x=48, y=72),
        lb('--℃', 'ui_font_large', '#FFFFFF', id='v2ac_room_' + s, x=48, y=92),
        lb('当前湿度', 'ui_font_small', '#8AA6C8', x=-48, y=72, align='TOP_RIGHT'),
        lb('--%', 'ui_font_large', '#FFFFFF', id='v2ac_hum_' + s, x=-48, y=92, align='TOP_RIGHT'),
        # 大圆环：270° 弧（底部 90° 缺口，from 225 / span 270），弧色/进度/圆点由 applyAc() 按模式与设定温度刷新
        {'t': 'arc', 'id': 'v2ac_arc_' + s, 'x': 120, 'y': 104, 'w': 240, 'h': 240,
         'val': 62, 'aw': 14, 'ind': '#FFA726', 'arc': '#2A2B2E', 'from': 225, 'span': 270},
        btn(id='v2ac_arc_hot_' + s, x=120, y=104, w=240, h=240),
        obj(id='v2ac_kn_' + s, x=320, y=200, w=18, h=18, bg='#FFFFFF', bgo=1.0, radius=9),
        # 圆环中心：模式状态 / 设定温度 / 单位 / 小数位
        lb('关闭', 'ui_font_large', '#8AA6C8', id='v2ac_state_' + s, x=0, y=166, align='TOP_MID'),
        lb('--', 'ui_font_temp_big', '#FFFFFF', id='v2ac_settemp_' + s,
           x=0, y=196, w=160, h=80, align='TOP_MID', ta='CENTER'),
        lb('℃', 'ui_font_large', '#FFFFFF', x=286, y=208),
        # 圆环内 -/+ 圆键（加 1px 细外框线，纯静态描边）
        btn(id='v2ac_down_' + s, x=172, y=288, w=48, h=48, bg='#262728', bgo=1.0, radius=24,
            border='#8AA6C8', bw=1,
            act=[{'ev': 'temp_down', 'slot': slot}], k=[
                lb('\U000F0374', 'mdi_icons_28', '#FFFFFF', align='CENTER')]),
        btn(id='v2ac_up_' + s, x=260, y=288, w=48, h=48, bg='#262728', bgo=1.0, radius=24,
            border='#8AA6C8', bw=1,
            act=[{'ev': 'temp_up', 'slot': slot}], k=[
                lb('\U000F0415', 'mdi_icons_28', '#FFFFFF', align='CENTER')]),
        # 下排四键：宽 117、高 49（130/54 各缩短 10%），列间距 26（x110 / x253 整体居中 240），行距 8（y352 / y409）
        key('mode', 110, 352, '\U000F0717', 'mode_cycle', '关闭'),
        key('fan', 253, 352, '\U000F0210', 'fan_cycle', '自动'),
        key('sleep', 110, 409, '\U000F04B2', 'sleep_toggle', '关'),
        key('power', 253, 409, '\U000F0425', 'power_toggle', '关'),
        # 提示音/屏显：纯图标小键（无外圈/底色），分列圆环内模式状态字「制冷」左右，与文字距 16px
        # 左 = 提示音 switch.<ac>_prompt_tone（x186..204）；右 = 屏显 switch.<ac>_screen_display_alternate（x276..294）
        btn(id='v2ac_beep_btn_' + s, x=186, y=170, w=18, h=18, bgo=0,
            act=[{'ev': 'beep_toggle', 'slot': slot}], k=[
                lb('\U000F057E', 'mdi_icons', '#8AA6C8', id='v2ac_beep_icon_' + s, align='CENTER')]),
        btn(id='v2ac_disp_btn_' + s, x=276, y=170, w=18, h=18, bgo=0,
            act=[{'ev': 'disp_toggle', 'slot': slot}], k=[
                lb('\U000F032C', 'mdi_icons', '#8AA6C8', id='v2ac_disp_icon_' + s, align='CENTER')]),
    ]


def _v2_light_level2(p):
    """灯光二级 6 房间卡：左图标（与灯开/关联动）+ 右房间大号字与英文小字，同一垂直中线对齐"""
    if p['id'] != 'light_page':
        return
    for n in (p.get('k') or []):
        if n.get('t') != 'button' or n.get('w') != 200 or n.get('h') != 108:
            continue
        kids = [c for c in (n.get('k') or [])
                if not str(c.get('id', '')).startswith(('hcp_line_', 'v2_power_',
                                                         'v2_light_stat_', 'v2_light_en_', 'v2_bar_'))]
        icon = next((c for c in kids if str(c.get('id', '')).startswith('hcp_icon_')), None)
        name = next((c for c in kids if str(c.get('id', '')).startswith('light_room_name_')), None)
        if not icon and not name:
            continue
        idx = int(str(icon['id']).split('_')[-1]) if icon else int(str(name['id']).split('_')[-1]) + 6
        if icon:
            # 图标/文字/竖线位置与场景二级完全一致（竖线-图标=图标-文字=24px）
            icon.update({'align': 'CENTER', 'x': -33, 'y': 0, 'color': '#8AA6C8'})
        if name:
            name.update({'align': 'LEFT_MID', 'x': 113, 'y': -10, 'font': 'ui_font_large'})
            kids.append({
                't': 'label', 'id': 'v2_light_en_' + str(idx - 6),
                'text': '全部关闭', 'font': 'ui_font_small', 'color': '#8AA6C8',
                'align': 'LEFT_MID', 'x': 113, 'y': 18,
            })
        # 左侧状态竖线：位置/尺寸同场景二级，颜色由状态刷新联动
        kids.append({
            't': 'obj', 'id': 'v2_bar_' + str(idx),
            'x': 18, 'y': 0, 'w': 3, 'h': 72, 'align': 'LEFT_MID',
            'bg': '#8AA6C8', 'bgo': 1.0, 'bw': 0, 'radius': 2,
        })
        n['k'] = kids
    # 次卧与书房图标对调（仅模拟页）
    cards = [c for n in (p.get('k') or []) for c in (n.get('k') or [])]
    ic9 = next((c for c in cards if c.get('id') == 'hcp_icon_9'), None)
    ic10 = next((c for c in cards if c.get('id') == 'hcp_icon_10'), None)
    if ic9 and ic10:
        ic9['text'], ic10['text'] = ic10['text'], ic9['text']


def _v2_light_level3(p):
    """灯光三级灯格：六键/四键去横线、左侧加联动竖线；四键按六键尺寸排（末行两格留空）；三键竖卡保留顶部横线，从上到下为灯图标、灯名、电源"""
    if not p['id'].startswith('light_') or p['id'] == 'light_page':
        return
    btns = [n for n in (p.get('k') or [])
            if n.get('t') == 'button' and str(n.get('id', '')).startswith('hcp_btn_')]
    for idx, n in enumerate(btns):
        if (n.get('w'), n.get('h')) == (200, 174):
            # 四键页按六键的 200×108 卡片与 2×3 网格排布，最后一行两个位置留空
            n.update({'w': 200, 'h': 108, 'y': 82 if idx < 2 else 214})
        size = (n.get('w'), n.get('h'))
        # (icon x,y) / (name x,y) / (power x,y)；图标与灯名同中心，字数不同也对齐
        pos = {
            (200, 108): ((-25, 19), (-25, -20), (-28, 0)),
        }.get(size)
        if not pos and size != (125, 372):
            continue
        # 三键竖卡：灯图标(44px, y84) → 灯名(16px, y176) → 电源(44px, y240)，三者边缘间距均为 48px、整体垂直居中
        ic, nm, pw = pos if pos else ((0, 84), (0, 176), (0, 240))
        tall = (size == (125, 372))
        drop = ('v2_power_', 'v2_bar_') if tall else ('hcp_line_', 'v2_power_', 'v2_bar_')
        kids = [c for c in (n.get('k') or [])
                if not str(c.get('id', '')).startswith(drop)]
        icon = next((c for c in kids if str(c.get('id', '')).startswith('hcp_icon_')), None)
        name = next((c for c in kids if str(c.get('id', '')).startswith(('lg_', 'light_room_name_'))), None)
        if icon:
            icon.update({'align': 'TOP_MID', 'x': ic[0], 'y': ic[1]})
        if name:
            name.update({'align': 'TOP_MID' if tall else 'BOTTOM_MID',
                         'x': nm[0], 'y': nm[1], 'font': 'ui_font_song_sm'})
        kids.append({
            't': 'label', 'id': 'v2_power_' + str(n['id']).split('_')[-1],
            'text': '\U000F0425', 'font': 'mdi_icons_44', 'color': '#8AA6C8',
            'align': 'TOP_MID' if tall else 'RIGHT_MID', 'x': pw[0], 'y': pw[1],
        })
        if not tall:
            # 卡片左侧竖线（距左边留 10px，与灯图标联动）
            kids.append({
                't': 'obj', 'id': 'v2_bar_' + str(n['id']).split('_')[-1],
                'x': 18, 'y': 0, 'w': 3, 'h': 72, 'align': 'LEFT_MID',
                'bg': '#8AA6C8', 'bgo': 1.0, 'bw': 0, 'radius': 2,
            })
        n['k'] = kids


def _v2_theme4(model):
    """个性化主题按钮由 3 个扩为 4 个（深蓝/灰黑/墨绿/暮紫）"""
    p = next((x for x in model['pages'] if x['id'] == 'settings_personal'), None)
    if not p:
        return
    parent = next((n for n in (p.get('k') or [])
                   if any(str(c.get('id', '')).startswith('per_theme_opt_') for c in (n.get('k') or []))), None)
    if not parent:
        return
    kids = parent.get('k') or []
    opts = [c for c in kids if str(c.get('id', '')).startswith('per_theme_opt_')]
    if len(opts) < 3 or any(str(c.get('id', '')) == 'per_theme_opt_3' for c in kids):
        return
    opt3 = copy.deepcopy(opts[2])
    opt3['id'] = 'per_theme_opt_3'
    opt3.pop('act', None)
    for c in (opt3.get('k') or []):
        if str(c.get('id', '')).startswith('per_theme_lbl_'):
            c['id'] = 'per_theme_lbl_3'
            c['text'] = '暮紫'
    kids.append(opt3)
    for i, c in enumerate([x for x in kids if str(x.get('id', '')).startswith('per_theme_opt_')]):
        c['x'] = 6 + i * 110
        c['w'] = 104
    parent['k'] = kids


def apply_v2(model):
    """模拟改版：小圆角 + 四套灰黑系卡片 + 首层淡描边 + 音乐直进二级 + 灯光二级/三级换版"""
    drop = {'music_page', 'player_audio_page'}
    model['pages'] = [p for p in model['pages'] if p['id'] not in drop]
    for pid in drop:
        model['titles'].pop(pid, None)
    model['titles']['player_music_page'] = '音乐'
    _v2_theme4(model)
    for p in model['pages']:
        if p['id'] == 'home_page':
            _v2_rewrite_go(p, 'music_page', 'player_music_page')
            # 首页音乐卡图标：mdi:music-box-multiple-outline → mdi:music (F075A)
            _v2_rewrite_text(p, '\U000F0F04', '\U000F075A')
            # 首页灯光图标：mdi:lightbulb-on-outline (F06E8) → mdi:ceiling-light-multiple (F18DD)
            _v2_rewrite_text(p, '\U000F06E8', '\U000F18DD')
        elif p['id'] == 'player_music_page':
            _v2_music_player(p)
        _v2_scene_level2(p)
        _v2_light_level2(p)
        _v2_curtain_level2(p)
        _v2_curtain_detail(p)
        _v2_climate_level2(p)
        _v2_light_level3(p)
        _v2_ac_detail(p)
        for n in (p.get('k') or []):
            _v2_node(n, 0)


class Loader(yaml.SafeLoader):
    pass


def _tag_ctor(loader, node):
    return 'TAG:' + str(loader.construct_scalar(node))


for tag in ('!include', '!secret', '!lambda', '!include_dir_merge_list',
            '!include_dir_list', '!include_dir_merge_named', '!env_var'):
    Loader.add_constructor(tag, _tag_ctor)


def color(v):
    if isinstance(v, int):
        return '#%06X' % v
    s = str(v).strip()
    if s.startswith('0x') or s.startswith('0X'):
        return '#' + s[2:].upper().zfill(6)
    return s


def opa(v):
    """LVGL 透明度 → 0..1；cover=1 transp=0"""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if s in ('cover', 'COVER'):
        return 1.0
    if s in ('transp', 'TRANSP'):
        return 0.0
    if s.endswith('%'):
        try:
            return round(float(s[:-1]) / 100.0, 3)
        except ValueError:
            pass
    return None


def parse_actions(spec):
    acts = []
    for key in ('on_press', 'on_click', 'on_value'):
        lst = spec.get(key)
        if not isinstance(lst, list):
            continue
        for item in lst:
            if not isinstance(item, dict):
                continue
            if 'lvgl.page.show' in item:
                acts.append({'go': str(item['lvgl.page.show'])})
            elif 'homeassistant.event' in item:
                ev = item['homeassistant.event'] or {}
                data = ev.get('data') or {}
                a = {'ev': str(data.get('action') or 'tap')}
                if 'slot' in data:
                    a['slot'] = int(str(data['slot']))
                if 'value' in data:
                    a['value'] = str(data['value'])
                acts.append(a)
            elif 'script.execute' in item:
                acts.append({'script': str(item['script.execute'])})
    return acts


def parse_node(w):
    if not isinstance(w, dict) or len(w) != 1:
        return None
    typ, spec = next(iter(w.items()))
    if typ not in ('label', 'obj', 'button', 'slider', 'image', 'arc'):
        return None
    if not isinstance(spec, dict):
        return None
    n = {'t': typ}
    if spec.get('hidden') is True:
        n['hid'] = True
    if 'id' in spec:
        n['id'] = str(spec['id'])
    if 'text' in spec:
        n['text'] = str(spec['text'])
    for src, dst in (('x', 'x'), ('y', 'y'), ('width', 'w'), ('height', 'h'),
                     ('align', 'align'), ('text_font', 'font'), ('text_align', 'ta'),
                     ('long_mode', 'lm'), ('min_value', 'min'), ('max_value', 'max'),
                     ('value', 'val')):
        if src in spec and spec[src] is not None:
            n[dst] = spec[src]
    if 'text_color' in spec:
        n['color'] = color(spec['text_color'])
    if 'bg_color' in spec:
        n['bg'] = color(spec['bg_color'])
    if 'bg_opa' in spec:
        n['bgo'] = opa(spec['bg_opa'])
    if 'border_color' in spec:
        n['border'] = color(spec['border_color'])
    if 'border_width' in spec:
        n['bw'] = spec['border_width']
    if 'radius' in spec:
        n['radius'] = spec['radius']
    if 'opa' in spec:
        n['opa'] = opa(spec['opa'])
    if typ == 'slider':
        ind = spec.get('indicator') or {}
        kn = spec.get('knob') or {}
        if 'bg_color' in ind:
            n['ind'] = color(ind['bg_color'])
        n['knb'] = {'bg': color(kn.get('bg_color', 0xFFFFFF)),
                    'w': kn.get('width', 16), 'h': kn.get('height', 16)}
        if 'pad_left' in spec:
            n['pl'] = spec['pad_left']
        if 'pad_right' in spec:
            n['pr'] = spec['pad_right']
    if typ == 'arc':
        n['aw'] = spec.get('arc_width', 2)
        if 'arc_color' in spec:
            n['arc'] = color(spec['arc_color'])
        ind = spec.get('indicator') or {}
        if 'arc_color' in ind:
            n['ind'] = color(ind['arc_color'])
        # LVGL start_angle/end_angle（0°=3 点钟顺时针）→ 预览 conic-gradient 的 from/span（0°=12 点钟顺时针）
        if 'start_angle' in spec or 'end_angle' in spec:
            sa = spec.get('start_angle', 135)
            ea = spec.get('end_angle', 45)
            span = (ea - sa) % 360
            n['from'] = (sa + 90) % 360
            n['span'] = span if span else 360
    if typ == 'image':
        src = str(spec.get('src', ''))
        src = src.replace('thumb_', 'bg_')
        n['src'] = src
    acts = parse_actions(spec)
    if acts:
        n['act'] = acts
    kids = []
    for ch in (spec.get('widgets') or []):
        cn = parse_node(ch)
        if cn:
            kids.append(cn)
    if kids:
        n['k'] = kids
    return n


def parse_on_load(p):
    """从 on_load 中提取 cfg_names[槽位] → label_id 绑定，以及动态标题模板"""
    binds = {}
    for item in (p.get('on_load') or []):
        if not isinstance(item, dict):
            continue
        upd = item.get('lvgl.label.update')
        if not isinstance(upd, dict):
            continue
        lid = upd.get('id')
        txt = str(upd.get('text') or '')
        # 兼容两种写法：
        #   return id(cfg_names)[12];
        #   return std::string(id(cfg_names)[12]) + "窗帘 · 控制";
        m = re.search(r'cfg_names\)\[(\d+)\]\)?\s*\+\s*"([^"]*)"', txt)
        if m and lid:
            binds[str(lid)] = {'slot': int(m.group(1)), 'suffix': m.group(2)}
            continue
        m = re.search(r'cfg_names\)\[(\d+)\]', txt)
        if m and lid:
            binds[str(lid)] = {'slot': int(m.group(1)), 'suffix': ''}
    return binds


def parse_fonts():
    d = yaml.load(io.open(os.path.join(UI, 'fonts.yaml'), encoding='utf-8'), Loader=Loader)
    out = {}
    for f in d:
        fid = f.get('id')
        if not fid:
            continue
        out[fid] = {'s': f.get('size', 16), 'mdi': 1 if 'materialdesignicons' in str(f.get('file', '')) else 0}
    return out


def parse_cfg_def():
    s = io.open(os.path.join(ROOT, 'include', 'hcp_config.h'), encoding='utf-8').read()

    def arr(name):
        m = re.search(r'HCP_CFG_DEFAULT_%s\[CFG_COUNT\]\s*=\s*\{(.*?)\};' % name, s, re.S)
        assert m, name
        return re.findall(r'"([^"]*)"', m.group(1))

    names, ents = arr('NAME'), arr('ENTITY')
    assert len(names) == len(ents) == 51, (len(names), len(ents))
    return {'names': names, 'entities': ents}



def _b64(path):
    return base64.b64encode(open(path, 'rb').read()).decode('ascii')


def build_font_faces(charset_text):
    """把 MDI 图标字体 + NotoSansSC 用到的字子集内嵌为 data URI。
    预览面板多以隔离环境加载页面，相对路径 ../fonts 取不到，必须内联；
    仅保留实际用到的字形，避免整页超过 GitHub 在线预览的体积上限。"""
    import tempfile
    mdi = os.path.join(ROOT, 'fonts', 'materialdesignicons-webfont.ttf')
    noto = os.path.join(ROOT, 'fonts', 'NotoSansSC-SemiBold.ttf')
    faces = []
    if os.path.exists(mdi):
        try:
            from fontTools import subset
            opts = subset.Options()
            opts.layout_features = []
            opts.notdef_outline = True
            opts.recalc_bounds = True
            opts.drop_tables += ['DSIG']
            font = subset.load_font(mdi, opts)
            cmap = font.getBestCmap() or {}
            unicodes = sorted(c for c in {ord(ch) for ch in charset_text} if c in cmap)
            st = subset.Subsetter(opts)
            st.populate(unicodes=unicodes)
            st.subset(font)
            tmp = tempfile.NamedTemporaryFile(suffix='.ttf', delete=False).name
            subset.save_font(font, tmp, opts)
            data = open(tmp, 'rb').read()
            os.unlink(tmp)
            faces.append("@font-face{font-family:'MDI';src:url(data:font/ttf;base64,%s) format('truetype');"
                         "font-weight:normal;font-style:normal}" % base64.b64encode(data).decode('ascii'))
            print('mdi subset: %d icons -> %.0f KB' % (len(unicodes), len(data) / 1024.0))
        except Exception as e:  # 兜底：退回完整字体
            print('mdi subset failed (%s), fallback to full font' % e)
            faces.append("@font-face{font-family:'MDI';src:url(data:font/ttf;base64,%s) format('truetype');"
                         "font-weight:normal;font-style:normal}" % _b64(mdi))
    if os.path.exists(noto):
        try:
            from fontTools import subset
            opts = subset.Options()
            opts.layout_features = []
            opts.notdef_outline = True
            opts.recalc_bounds = True
            opts.drop_tables += ['DSIG']
            font = subset.load_font(noto, opts)
            st = subset.Subsetter(opts)
            st.populate(text=charset_text)
            st.subset(font)
            tmp = tempfile.NamedTemporaryFile(suffix='.ttf', delete=False).name
            subset.save_font(font, tmp, opts)
            data = open(tmp, 'rb').read()
            os.unlink(tmp)
            faces.append("@font-face{font-family:'NotoSC';src:url(data:font/ttf;base64,%s) format('truetype');"
                         "font-weight:600;font-style:normal}" % base64.b64encode(data).decode('ascii'))
            print('noto subset: %d chars -> %.0f KB' % (len(set(charset_text)), len(data) / 1024.0))
        except Exception as e:  # 兜底：退回相对路径
            print('noto subset failed (%s), fallback to relative url' % e)
            faces.append("@font-face{font-family:'NotoSC';src:url('../fonts/NotoSansSC-SemiBold.ttf') format('truetype');"
                         "font-weight:600;font-style:normal}")
    return '\n  '.join(faces)


def parse_lunar():
    """从 include/hcp_lunar.h 提取农历编码表，注入模拟器（首页大时钟下的农历）"""
    s = io.open(os.path.join(ROOT, 'include', 'hcp_lunar.h'), encoding='utf-8').read()
    m = re.search(r'kInfo\[kYears\]\s*=\s*\{(.*?)\};', s, re.S)
    assert m, 'kInfo table not found'
    return [int(x, 16) for x in re.findall(r'0x([0-9A-Fa-f]{1,5})', m.group(1))]


def main():
    model = {'pages': [], 'titles': {}, 'names': {}}
    order = []
    for f in PAGE_FILES:
        d = yaml.load(io.open(os.path.join(UI, f), encoding='utf-8'), Loader=Loader)
        for p in (d.get('lvgl', {}).get('pages') or []):
            pid = str(p['id'])
            node = {'id': pid, 'bgo': opa(p.get('bg_opa')) if 'bg_opa' in p else 1.0,
                    'bg': color(p.get('bg_color', 0x0A0F18))}
            kids = []
            for w in (p.get('widgets') or []):
                cn = parse_node(w)
                if cn:
                    # 音乐页全屏透明下滑手势层：设备上是静默手势载体，预览里若渲染成 .btn 会让整页/首行
                    # 都出现指针与按下高亮、与左上返回热区连成一片；改渲染为非交互 .obj，
                    # 下滑返回仍由 preview_template.html 的页面级 pointerdown/up 手势处理。
                    if cn.get('id') == 'v2mp_swipe_bg':
                        cn['t'] = 'obj'
                    kids.append(cn)
            node['k'] = kids
            model['pages'].append(node)
            order.append(pid)
            model['titles'][pid] = PAGE_TITLES.get(pid, pid)
            model['names'].update(parse_on_load(p))

    if V2_PREVIEW:
        apply_v2(model)
    else:
        apply_theme_meta(model)

    fonts = parse_fonts()
    cfg = parse_cfg_def()

    tpl = io.open(TEMPLATE, encoding='utf-8').read()
    j_fonts = json.dumps(fonts, ensure_ascii=False, separators=(',', ':'))
    j_model = json.dumps(model, ensure_ascii=False, separators=(',', ':'))
    j_cfg = json.dumps(cfg, ensure_ascii=False, separators=(',', ':'))
    charset = ''.join(sorted(set(tpl + j_fonts + j_model + j_cfg +
                                 ''.join(chr(c) for c in range(32, 127)) +
                                 '0123456789:%℃°/-·（）()，。、！？—…')))
    lunar = parse_lunar()
    j_lunar = json.dumps(lunar, separators=(',', ':'))
    faces = build_font_faces(charset)
    html = (tpl.replace('/*__FONT_FACES__*/', faces)
               .replace('/*__LUNAR__*/', j_lunar)
               .replace('/*__FONTS__*/', j_fonts)
               .replace('/*__MODEL__*/', j_model)
               .replace('/*__CFG_DEF__*/', j_cfg))
    io.open(OUT, 'w', encoding='utf-8', newline='\n').write(html)

    def _cnt(n):
        return 1 + sum(_cnt(k) for k in (n.get('k') or []))

    n_nodes = sum(_cnt(k) for p in model['pages'] for k in p.get('k', []))
    print('OK preview/index.html  pages=%d widgets=%d  size=%.1f KB' %
          (len(model['pages']), n_nodes, len(html) / 1024.0))
    print('pages:', ', '.join(p['id'] for p in model['pages']))


if __name__ == '__main__':
    main()
