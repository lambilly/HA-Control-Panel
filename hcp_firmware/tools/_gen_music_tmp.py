# -*- coding: utf-8 -*-
def label(ind, text, tid=None, font="ui_font_song_sm", color="0xFFFFFF", **kw):
    L=[]
    L.append(" "*ind+"- label:")
    if tid: L.append(" "*(ind+4)+f"id: {tid}")
    L.append(" "*(ind+4)+f'text: "{text}"')
    for k,v in kw.items():
        L.append(" "*(ind+4)+f"{k}: {v}")
    L.append(" "*(ind+4)+f"text_font: {font}")
    L.append(" "*(ind+4)+f"text_color: {color}")
    return L

def obj(ind, tid, x=None, y=None, w=None, h=None, bg=None, radius=None, bgo="cover", kids=None):
    L=[]
    L.append(" "*ind+"- obj:")
    L.append(" "*(ind+4)+f"id: {tid}")
    if x is not None: L.append(" "*(ind+4)+f"x: {x}")
    if y is not None: L.append(" "*(ind+4)+f"y: {y}")
    L.append(" "*(ind+4)+f"width: {w}")
    L.append(" "*(ind+4)+f"height: {h}")
    L.append(" "*(ind+4)+"pad_all: 0")
    L.append(" "*(ind+4)+"scrollable: false")
    L.append(" "*(ind+4)+'scrollbar_mode: "OFF"')
    if bg: L.append(" "*(ind+4)+f"bg_color: {bg}")
    if bgo: L.append(" "*(ind+4)+f"bg_opa: {bgo}")
    if radius is not None: L.append(" "*(ind+4)+f"radius: {radius}")
    L.append(" "*(ind+4)+"border_width: 0")
    L.append(" "*(ind+4)+"outline_width: 0")
    if kids:
        L.append(" "*(ind+4)+"widgets:")
        for k in kids: L += k
    return L

def btn(ind, tid, x=None, y=None, w=None, h=None, bg=None, radius=0, bgo="cover",
        actions=None, kids=None, align=None):
    L=[]
    L.append(" "*ind+"- button:")
    L.append(" "*(ind+4)+f"id: {tid}")
    L.append(" "*(ind+4)+"pad_all: 0")
    L.append(" "*(ind+4)+"scrollable: false")
    L.append(" "*(ind+4)+'scrollbar_mode: "OFF"')
    if align: L.append(" "*(ind+4)+f"align: {align}")
    if x is not None: L.append(" "*(ind+4)+f"x: {x}")
    if y is not None: L.append(" "*(ind+4)+f"y: {y}")
    L.append(" "*(ind+4)+f"width: {w}")
    L.append(" "*(ind+4)+f"height: {h}")
    if bg: L.append(" "*(ind+4)+f"bg_color: {bg}")
    L.append(" "*(ind+4)+f"bg_opa: {bgo}")
    L.append(" "*(ind+4)+"border_width: 0")
    L.append(" "*(ind+4)+"outline_width: 0")
    L.append(" "*(ind+4)+f"radius: {radius}")
    if actions:
        for ak, av in actions:
            L.append(" "*(ind+4)+ak+":")
            for a in av: L.append(" "*(ind+6)+a)
    if kids:
        L.append(" "*(ind+4)+"widgets:")
        for k in kids: L += k
    return L

def ev(ent_expr, action, slot="'47'"):
    return ["- homeassistant.event:", "    event: esphome.hcp_scene_press", "    data:",
            f"      slot: {slot}", f"      entity: !lambda '{ent_expr}'", f"      action: {action}"]

CUR = "return id(cfg_entities)[47 + id(hcp_media_zone)];"

def zone_ev(val):
    return [("on_press", ["- lambda: |-",
                          f"    id(hcp_media_zone) = {val};",
                          "    hcp_media::dirty = true;",
                          "- script.execute: hcp_media_detail_refresh"])]

def vol_actions(idx):
    return [
        ("on_press", ["- lambda: |-",
            "    int v = (int) lroundf((160.0f - point.y) * 100.0f / 150.0f);",
            "    if (v < 0) v = 0; if (v > 100) v = 100;",
            f"    hcp_media::players[{idx}].vol = v;",
            f"    id(hcp_media_zone) = {idx};",
            "    hcp_media::dirty = true;"]),
        ("on_pressing", ["- lambda: |-",
            "    int v = (int) lroundf((160.0f - point.y) * 100.0f / 150.0f);",
            "    if (v < 0) v = 0; if (v > 100) v = 100;",
            f"    hcp_media::players[{idx}].vol = v;",
            f"    id(hcp_media_zone) = {idx};",
            "    hcp_media::dirty = true;"]),
        ("on_release", ["- lambda: |-",
            f"    int v = hcp_media::players[{idx}].vol;",
            "    hcp_media::dirty = true;",
            "- homeassistant.event:",
            "    event: esphome.hcp_scene_press",
            "    data:",
            f"      slot: '{47+idx}'",
            f"      entity: !lambda 'return id(cfg_entities)[{47+idx}];'",
            "      action: vol_set",
            f"      value: !lambda 'return std::to_string(hcp_media::players[{idx}].vol);'"]),
    ]

lines=[]
A=lines.append
A("# HCP 音乐（2026-12-25 沉浸式改版落地；原 music_page 音乐二级 / player_audio_page 书房音响三级并入本页）")
A("#   · 全屏无外框：左上透明返回热区下移到 y=56（原太靠上），整页空白处可下滑返回首页（v2mp_swipe_bg 手势）")
A("#   · 顶部条：Zone1 客厅 / Zone2 书房胶囊 + 右上 playlist 圆键（仅切换当前 Zone；槽位 47/48）")
A("#   · 左右竖音量条 = Zone1 / Zone2 音量（点按/拖动实时改本地缓存，松手 commit vol_set）；当前 Zone 高亮绿/粉")
A("#   · 中部 200px 三层圆封面（随 Zone 绿/粉、播放亮/暂停暗，点按播放暂停）；信息行循环/顺序播放/书房排插电源")
A("#   · 曲名 16px 全字库 ui_font_song_sm 超长跑马灯；底部进度条 + 上一首/播放暂停/下一首")
A("#   · 运行时 hcp_media::players[0..1] + hcp_media_zone（默认 0 客厅）由 media_detail_refresh 刷新")
A("")
A("lvgl:")
A("  pages:")
A("    - id: player_music_page")
A("      bg_color: 0x0A0F18")
A("      bg_opa: 0%   # 透出 bottom_layer 全局壁纸（所有页面共用）")
A('      scrollbar_mode: "OFF"')
A("      on_load:")
A("        - lambda: |-")
A("            id(hcp_current_page) = 5;")
A("            hcp_media::dirty = true;")
A("        - script.execute: hcp_media_detail_refresh")
A("      widgets:")

# 整页空白下滑返回首页（底层透明按钮，仅空白处命中；纵向 >70px 且横向 <90px 触发）
lines += btn(8, "v2mp_swipe_bg", x=0, y=0, w=480, h=480, bgo="0%",
             actions=[
    ("on_press", ["- lambda: |-",
        "    id(hcp_swipe_x0) = (int) point.x;",
        "    id(hcp_swipe_y0) = (int) point.y;"]),
    ("on_pressing", ["- lambda: |-",
        "    if (id(hcp_swipe_y0) < 0) return;",
        "    int dy = (int) point.y - id(hcp_swipe_y0);",
        "    int dx = (int) point.x - id(hcp_swipe_x0);",
        "    if (dx < 0) dx = -dx;",
        "    if (dy > 70 && dx < 90) {",
        "      id(hcp_swipe_y0) = -1;",
        "      id(hcp_music_swipe_back).execute();",
        "    }"]),
    ("on_release", ["- lambda: |-",
        "    id(hcp_swipe_y0) = 0;"]),
])
# 返回热区（下移至 y=56，避开顶部贴边；比原 56x48 更大更好点）
lines += btn(8, "v2mp_back_hot", x=8, y=56, w=64, h=64, bgo="0%",
             actions=[("on_press", ["- lvgl.page.show: home_page"])])

# 顶部 Zone1 / Zone2 胶囊 + 右上 playlist 键（R36：去掉原来的长外框 v2mp_src_bar，直接摊在壁纸上）
lines += btn(8, "v2mp_zone1", x=148, y=26, w=104, h=36, bg="0x28311E", radius=18,
    actions=zone_ev(0), kids=[
        label(12, "\U000F0387", tid="v2mp_zone1_icon", font="mdi_icons_20", color="0xC6E85A", x=10, y=10),
        label(12, "客厅", tid="v2mp_zone1_lbl", font="ui_font_song_sm", color="0xC6E85A", x=38, y=10),
    ])
lines += btn(8, "v2mp_zone2", x=262, y=26, w=104, h=36, bg="0x252A33", radius=18,
    actions=zone_ev(1), kids=[
        label(12, "\U000F04C3", tid="v2mp_zone2_icon", font="mdi_icons_20", color="0x8AA6C8", x=10, y=10),
        label(12, "书房", tid="v2mp_zone2_lbl", font="ui_font_song_sm", color="0x8AA6C8", x=38, y=10),
    ])
lines += btn(8, "v2mp_src_btn", x=408, y=20, w=48, h=48, bgo="0%",
    actions=[("on_press", [
        "- lambda: |-",
        "    id(hcp_media_zone) = (id(hcp_media_zone) == 0) ? 1 : 0;",
        "    hcp_media::dirty = true;",
        "- script.execute: hcp_media_detail_refresh"])],
    kids=[label(12, "\U000F0CB8", tid="v2mp_src_icon", font="mdi_icons_28", color="0xC6E85A", align="CENTER")])

lines += label(8, "\U000F057E", tid="v2mp_vl_icon", font="mdi_icons_28", color="0xFFFFFF", x=24, y=96)
lines += label(8, "80", tid="v2mp_vl_val", font="ui_font_large", color="0xFFFFFF", x=28, y=134)
lines += obj(8, "v2mp_vl_trk", x=36, y=180, w=8, h=150, bg="0x2A303C", radius=4)
lines += obj(8, "v2mp_vl_fill", x=36, y=210, w=8, h=120, bg="0x59D98B", radius=4)
lines += obj(8, "v2mp_vl_kn", x=24, y=194, w=32, h=32, bg="0xFFFFFF", radius=16)
lines += btn(8, "v2mp_vl_hot", x=12, y=170, w=56, h=170, bgo="0%", actions=vol_actions(0))

lines += label(8, "\U000F057E", tid="v2mp_vr_icon", font="mdi_icons_28", color="0x8AA6C8", x=-24, y=96, align="TOP_RIGHT")
lines += label(8, "50", tid="v2mp_vr_val", font="ui_font_large", color="0x8AA6C8", x=-28, y=134, align="TOP_RIGHT")
lines += obj(8, "v2mp_vr_trk", x=436, y=180, w=8, h=150, bg="0x2A303C", radius=4)
lines += obj(8, "v2mp_vr_fill", x=436, y=255, w=8, h=75, bg="0x8AA6C8", radius=4)
lines += obj(8, "v2mp_vr_kn", x=424, y=239, w=32, h=32, bg="0xFFFFFF", radius=16)
lines += btn(8, "v2mp_vr_hot", x=412, y=170, w=56, h=170, bgo="0%", actions=vol_actions(1))

cover_kids = [
    obj(16, "v2mp_cover2", x=14, y=14, w=172, h=172, bg="0x3F9263", radius=86, kids=[
        obj(20, "v2mp_cover3", x=14, y=14, w=144, h=144, bg="0x59D98B", radius=72, kids=[
            label(24, "\U000F0387", tid="v2mp_cover_icon", font="mdi_icons_72", color="0xFFFFFF", align="CENTER"),
        ]),
    ]),
]
lines += btn(8, "v2mp_cover", x=140, y=112, w=200, h=200, bg="0x2C6B48", radius=100,
             actions=[("on_press", ev(CUR, "play_pause"))], kids=cover_kids)

lines += btn(8, "v2mp_repeat_btn", x=72, y=352, w=44, h=44, bgo="0%",
             actions=[("on_press", ev(CUR, "repeat_all"))], kids=[
    label(16, "\U000F0456", tid="v2mp_repeat_icon", font="mdi_icons_28", color="0xFFFFFF", align="CENTER")])
lines += btn(8, "v2mp_shuffle_btn", x=116, y=352, w=44, h=44, bgo="0%",
             actions=[("on_press", ev(CUR, "shuffle_toggle"))], kids=[
    label(16, "\U000F049E", tid="v2mp_shuffle_icon", font="mdi_icons_28", color="0x8AA6C8", align="CENTER")])
lines += label(8, "Without You", tid="v2mp_song", font="ui_font_song_sm", color="0xFFFFFF",
               x=0, y=365, width=200, align="TOP_MID", text_align="CENTER", long_mode="SCROLL_CIRCULAR")
lines += btn(8, "v2mp_power_btn", x=364, y=352, w=44, h=44, bgo="0%",
             actions=[("on_press", ev("return id(cfg_entities)[48];", "audio_power", "'48'"))], kids=[
    label(16, "\U000F0425", tid="v2mp_power_icon", font="mdi_icons_28", color="0x8AA6C8", align="CENTER")])

lines += obj(8, "v2mp_prog_bg", x=16, y=404, w=448, h=3, bg="0x3A404C", radius=2)
lines += obj(8, "v2mp_prog_fg", x=16, y=404, w=224, h=3, bg="0x59D98B", radius=2)
lines += btn(8, "v2mp_prog_hot", x=16, y=396, w=448, h=20, bgo="0%")

lines += btn(8, "v2mp_prev_btn", x=64, y=414, w=96, h=58, bgo="0%",
             actions=[("on_press", ev(CUR, "previous"))], kids=[
    label(16, "\U000F04AE", font="mdi_icons_44", color="0xFFFFFF", align="CENTER")])
lines += btn(8, "v2mp_play_btn", x=192, y=414, w=96, h=58, bgo="0%",
             actions=[("on_press", ev(CUR, "play_pause"))], kids=[
    label(16, "\U000F040A", tid="v2mp_play_icon", font="mdi_icons_44", color="0xFFFFFF", align="CENTER")])
lines += btn(8, "v2mp_next_btn", x=320, y=414, w=96, h=58, bgo="0%",
             actions=[("on_press", ev(CUR, "next"))], kids=[
    label(16, "\U000F04AD", font="mdi_icons_44", color="0xFFFFFF", align="CENTER")])

open("ui_ha_control_panel/page_music.yaml","w",encoding="utf-8",newline="\n").write("\n".join(lines)+"\n")
print("written", len(lines))
