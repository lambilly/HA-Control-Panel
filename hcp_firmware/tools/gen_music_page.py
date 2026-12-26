#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 HCP 音乐二级菜单 + 客厅音乐/书房音响三级播放器 ui_ha_control_panel/page_music.yaml。

与 HPH 一致：
  - 二级两键不同图标：客厅音乐 = \\U000F075A（音符），书房音响 = \\U000F04C3（喇叭）
  - 客厅音乐绿 0x59D98B（封面 0x1A3328 / 边框 0x2E6B4A / 小字 0x8FE8B8）
  - 书房音响粉 0xFF7EB3（封面 0x3A1E2E / 边框 0x7E3D5E / 小字 0xFFB8D4）
  - 三级补齐：封面块 + 曲名/状态 + 音量滑杆(0..100) + −/+ + 实体名 + 三键播控
  - 书房音响另有排插电源键（switch.cmpower_w1_slave_switch，同 HPH）
"""
import io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ui_ha_control_panel", "page_music.yaml")

# ⚠ 2026-12-23：生成器当前按「相对缩进」（w(L, 0/2/...)）写，和产物页的绝对缩进不同步；
#   直接重跑会产出非法 YAML。写文件前用 check_ui_yaml 守卫，不合法直接拒绝写入。


def _guard(content):
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from check_ui_yaml import check_text
    errs = check_text(content)
    if errs:
        raise SystemExit("生成结果缩进不合法，已放弃写入：\n  " + "\n  ".join(errs[:10]))


def w(L, indent, text):
    L.append(" " * indent + text)


def header(L, title, back_to, color, title_id=None):
    w(L, 0, "- button:")
    w(L, 4, "x: 16")
    w(L, 4, "y: 8")
    w(L, 4, "width: 56")
    w(L, 4, "height: 40")
    w(L, 4, "bg_color: 0x1B3A5E")
    w(L, 4, "border_width: 0")
    w(L, 4, "outline_width: 0")
    w(L, 4, "radius: 10")
    w(L, 4, "on_press:")
    w(L, 6, "- lvgl.page.show: " + back_to)
    w(L, 4, "widgets:")
    w(L, 6, "- label:")
    w(L, 10, 'text: "\\U000F0141"')
    w(L, 10, "align: CENTER")
    w(L, 10, "text_font: mdi_icons_36")
    w(L, 10, "text_color: 0xFFFFFF")
    w(L, 0, "- label:")
    if title_id:
        w(L, 4, "id: " + title_id)
    w(L, 4, 'text: "' + title + '"')
    w(L, 4, "align: TOP_MID")
    w(L, 4, "y: 12")
    w(L, 4, "text_font: ui_font_large")
    w(L, 4, "text_color: 0xFFFFFF")


def player_page(L, kind, slot, title, icon, theme, cover, bd, sub, tag, glob_vol, has_power=False):
    pid = "player_" + kind + "_page"
    w(L, 0, "- id: " + pid)
    w(L, 2, "bg_color: 0x0A0F18")
    w(L, 2, "bg_opa: cover")
    w(L, 2, "scrollable: false")
    w(L, 2, "scrollbar_mode: \"OFF\"")
    w(L, 2, "on_load:")
    w(L, 4, "- lambda: id(hcp_current_page) = 5;")
    w(L, 4, "- lvgl.label.update:")
    w(L, 8, "id: " + kind + "_title_lbl")
    w(L, 8, "text: !lambda return id(cfg_names)[" + str(slot) + "];")
    w(L, 4, "- lvgl.label.update:")
    w(L, 8, "id: " + kind + "_entity_lbl")
    w(L, 8, "text: !lambda return id(cfg_entities)[" + str(slot) + "];")
    w(L, 4, "- lambda: |-")
    w(L, 8, "char b[16]; snprintf(b, sizeof(b), \"%d%%\", id(" + glob_vol + "));")
    w(L, 8, "lv_label_set_text(id(" + kind + "_vol_lbl), b);")
    w(L, 8, "lv_slider_set_value(id(" + kind + "_vol_slider), id(" + glob_vol + "), LV_ANIM_OFF);")
    w(L, 2, "widgets:")
    header(L, title, "music_page", theme, title_id=kind + "_title_lbl")

    # 主卡：封面 / 曲名 / 状态 / 音量滑杆
    w(L, 4, "- obj:")
    w(L, 8, "x: 10")
    w(L, 8, "y: 60")
    w(L, 8, "width: 460")
    w(L, 8, "height: 222")
    w(L, 8, "bg_color: 0x16345C")
    w(L, 8, "border_width: 1")
    w(L, 8, "border_color: 0x2A5A8C")
    w(L, 8, "outline_width: 0")
    w(L, 8, "radius: 14")
    w(L, 8, "pad_all: 0")
    w(L, 8, "widgets:")
    # 左封面块（绝对坐标子控件，pad_all=0）
    w(L, 10, "- obj:")
    w(L, 14, "x: 14")
    w(L, 14, "y: 14")
    w(L, 14, "width: 128")
    w(L, 14, "height: 194")
    w(L, 14, "bg_color: " + cover)
    w(L, 14, "border_width: 1")
    w(L, 14, "border_color: " + bd)
    w(L, 14, "outline_width: 0")
    w(L, 14, "radius: 12")
    w(L, 14, "widgets:")
    w(L, 16, "- label:")
    w(L, 20, "text: \"" + icon + "\"")
    w(L, 20, "align: CENTER")
    w(L, 20, "y: -18")
    w(L, 20, "text_font: mdi_icons_72")
    w(L, 20, "text_color: " + theme)
    w(L, 16, "- label:")
    w(L, 20, "text: \"" + tag + "\"")
    w(L, 20, "align: CENTER")
    w(L, 20, "y: 46")
    w(L, 20, "text_font: ui_font_small")
    w(L, 20, "text_color: " + sub)

    # 曲名 / 状态
    def lbl(text, x, y, width, font, color, lid=None, center=False):
        w(L, 10, "- label:")
        if lid:
            w(L, 14, "id: " + lid)
        w(L, 14, "text: \"" + text + "\"")
        w(L, 14, "x: " + str(x))
        w(L, 14, "y: " + str(y))
        w(L, 14, "width: " + str(width))
        w(L, 14, "long_mode: CLIP")
        if center:
            w(L, 14, "text_align: CENTER")
        w(L, 14, "text_font: " + font)
        w(L, 14, "text_color: " + color)

    lbl("客厅电视", 154, 12, 236 if has_power else 290, "ui_font_song_sm", "0xFFFFFF", kind + "_song_lbl")
    lbl("已暂停", 154, 44, 236 if has_power else 290, "ui_font_small", theme, kind + "_state_lbl")

    # 书房音响右上角电源开关（排插）
    if has_power:
        w(L, 10, "- button:")
        w(L, 14, "id: audio_power_btn")
        w(L, 14, "x: 406")
        w(L, 14, "y: 12")
        w(L, 14, "width: 34")
        w(L, 14, "height: 34")
        w(L, 14, "bg_color: 0x0E2036")
        w(L, 14, "border_width: 1")
        w(L, 14, "border_color: 0x8AA6C8")
        w(L, 14, "outline_width: 0")
        w(L, 14, "radius: 8")
        w(L, 14, "on_press:")
        w(L, 16, "- homeassistant.event:")
        w(L, 20, "event: esphome.hcp_scene_press")
        w(L, 20, "data:")
        w(L, 22, "slot: \"48\"")
        w(L, 22, "entity: \"switch.cmpower_w1_slave_switch\"")
        w(L, 22, "action: audio_power")
        w(L, 14, "widgets:")
        w(L, 16, "- label:")
        w(L, 20, "text: \"\\U000F0425\"")
        w(L, 20, "align: CENTER")
        w(L, 20, "text_font: mdi_icons_20")
        w(L, 20, "text_color: 0x8AA6C8")

    # 音量行：喇叭 + 音量 + − 数值 +
    lbl("\\U000F057E", 154, 82, 24, "mdi_icons_20", theme)
    lbl("音量", 182, 84, 48, "ui_font_small", "0x93A9C4")

    def vol_btn(x, icon, delta):
        w(L, 10, "- button:")
        w(L, 14, "x: " + str(x))
        w(L, 14, "y: 74")
        w(L, 14, "width: 42")
        w(L, 14, "height: 38")
        w(L, 14, "bg_color: 0x1B3A5E")
        w(L, 14, "border_width: 0")
        w(L, 14, "outline_width: 0")
        w(L, 14, "radius: 8")
        w(L, 14, "on_press:")
        w(L, 16, "- lambda: |-")
        w(L, 20, "int v = id(" + glob_vol + ") + (" + str(delta) + ");")
        w(L, 20, "if (v < 0) v = 0; if (v > 100) v = 100;")
        w(L, 20, "id(" + glob_vol + ") = v;")
        w(L, 20, "lv_slider_set_value(id(" + kind + "_vol_slider), v, LV_ANIM_OFF);")
        w(L, 20, "char b[16]; snprintf(b, sizeof(b), \"%d%%\", v);")
        w(L, 20, "lv_label_set_text(id(" + kind + "_vol_lbl), b);")
        w(L, 20, "- homeassistant.event:")
        w(L, 20, "event: esphome.hcp_scene_press")
        w(L, 20, "data:")
        w(L, 20, "slot: \"" + str(slot) + "\"")
        w(L, 20, "entity: !lambda return id(cfg_entities)[" + str(slot) + "];")
        w(L, 20, "action: " + ("vol_down" if delta < 0 else "vol_up"))
        w(L, 14, "widgets:")
        w(L, 16, "- label:")
        w(L, 20, "text: \"" + icon + "\"")
        w(L, 20, "align: CENTER")
        w(L, 20, "text_font: mdi_icons_20")
        w(L, 20, "text_color: " + theme)

    vol_btn(234, "\\U000F0374", -5)
    lbl("50%", 280, 80, 58, "ui_font_song_sm", "0xFFFFFF", kind + "_vol_lbl", center=True)
    vol_btn(342, "\\U000F0415", 5)

    # 音量滑块（0..100，拖动直接 volume_set）
    w(L, 10, "- slider:")
    w(L, 14, "id: " + kind + "_vol_slider")
    w(L, 14, "x: 154")
    w(L, 14, "y: 130")
    w(L, 14, "width: 290")
    w(L, 14, "height: 22")
    w(L, 14, "min_value: 0")
    w(L, 14, "max_value: 100")
    w(L, 14, "value: 50")
    w(L, 14, "bg_color: 0x0E2036")
    w(L, 14, "border_width: 0")
    w(L, 14, "outline_width: 0")
    w(L, 14, "radius: 11")
    w(L, 14, "indicator:")
    w(L, 16, "bg_color: " + theme)
    w(L, 16, "radius: 11")
    w(L, 14, "knob:")
    w(L, 16, "bg_color: 0xFFFFFF")
    w(L, 16, "radius: 10")
    w(L, 14, "on_value:")
    w(L, 16, "- lambda: |-")
    w(L, 20, "int v = (int) x;")
    w(L, 20, "if (v < 0) v = 0; if (v > 100) v = 100;")
    w(L, 20, "id(" + glob_vol + ") = v;")
    w(L, 20, "char b[16]; snprintf(b, sizeof(b), \"%d%%\", v);")
    w(L, 20, "lv_label_set_text(id(" + kind + "_vol_lbl), b);")
    w(L, 20, "- homeassistant.event:")
    w(L, 20, "event: esphome.hcp_scene_press")
    w(L, 20, "data:")
    w(L, 20, "slot: \"" + str(slot) + "\"")
    w(L, 20, "entity: !lambda return id(cfg_entities)[" + str(slot) + "];")
    w(L, 20, "action: vol_set")
    w(L, 20, "value: !lambda return std::to_string((int) x);")

    # 关联实体
    lbl("--", 154, 170, 290, "mdi_icons_12", "0x8AA6C8", kind + "_entity_lbl")

    # 底部三键播控
    ctrls = [("\\U000F04D8", "上一首", "previous", 10),
             ("\\U000F040E", "播放", "play_pause", 163),
             ("\\U000F04D9", "下一首", "next", 316)]
    for ico, name, act, x in ctrls:
        w(L, 4, "- button:")
        w(L, 8, "x: " + str(x))
        w(L, 8, "y: 300")
        w(L, 8, "width: 143")
        w(L, 8, "height: 150")
        w(L, 8, "bg_color: 0x16345C")
        w(L, 8, "border_width: 1")
        w(L, 8, "border_color: 0x2A5A8C")
        w(L, 8, "outline_width: 0")
        w(L, 8, "radius: 14")
        w(L, 8, "on_press:")
        w(L, 10, "- homeassistant.event:")
        w(L, 14, "event: esphome.hcp_scene_press")
        w(L, 14, "data:")
        w(L, 16, "slot: \"" + str(slot) + "\"")
        w(L, 16, "entity: !lambda return id(cfg_entities)[" + str(slot) + "];")
        w(L, 16, "action: " + act)
        w(L, 8, "widgets:")
        w(L, 10, "- label:")
        w(L, 14, "text: \"" + ico + "\"")
        w(L, 14, "align: CENTER")
        w(L, 14, "y: -20")
        w(L, 14, "text_font: mdi_icons_44")
        w(L, 14, "text_color: " + theme)
        w(L, 10, "- label:")
        w(L, 14, "text: \"" + name + "\"")
        w(L, 14, "align: CENTER")
        w(L, 14, "y: 38")
        w(L, 14, "text_font: ui_font_song_sm")
        w(L, 14, "text_color: 0xFFFFFF")


def main():
    L = [
        "# HCP 音乐（自动生成，勿手改；源 tools/gen_music_page.py）",
        "# 二级 2 键：客厅音乐 \\U000F075A(音符·绿) / 书房音响 \\U000F04C3(喇叭·粉)，同 HPH",
        "# 三级播放器：封面块 + 曲名/状态 + 音量滑杆/± + 三键播控；音响另有排插电源键。",
        "lvgl:",
        "  pages:",
    ]
    # 二级菜单
    w(L, 0, "- id: music_page")
    w(L, 2, "bg_color: 0x0A0F18")
    w(L, 2, "bg_opa: cover")
    w(L, 2, "scrollable: false")
    w(L, 2, "scrollbar_mode: \"OFF\"")
    w(L, 2, "on_load:")
    w(L, 4, "- lambda: id(hcp_current_page) = 5;")
    w(L, 4, "- lvgl.label.update:")
    w(L, 8, "id: music_name_0")
    w(L, 8, "text: !lambda return id(cfg_names)[47];")
    w(L, 4, "- lvgl.label.update:")
    w(L, 8, "id: music_name_1")
    w(L, 8, "text: !lambda return id(cfg_names)[48];")
    w(L, 2, "widgets:")
    header(L, "音乐", "home_page", "0x59D98B")
    for idx, name, target, x, icon, theme in [
        (0, "客厅音乐", "player_music_page", 10, "\\U000F075A", "0x59D98B"),
        (1, "书房音响", "player_audio_page", 245, "\\U000F04C3", "0xFF7EB3"),
    ]:
        w(L, 4, "- button:")
        w(L, 8, "x: " + str(x))
        w(L, 8, "y: 70")
        w(L, 8, "width: 225")
        w(L, 8, "height: 360")
        w(L, 8, "bg_color: 0x16345C")
        w(L, 8, "border_width: 1")
        w(L, 8, "border_color: 0x2A5A8C")
        w(L, 8, "outline_width: 0")
        w(L, 8, "radius: 16")
        w(L, 8, "on_press:")
        w(L, 10, "- lvgl.page.show: " + target)
        w(L, 8, "widgets:")
        w(L, 10, "- obj:")
        w(L, 14, "align: TOP_MID")
        w(L, 14, "y: 10")
        w(L, 14, "width: 190")
        w(L, 14, "height: 5")
        w(L, 14, "radius: 4")
        w(L, 14, "bg_color: " + theme)
        w(L, 10, "- label:")
        w(L, 14, "text: \"" + icon + "\"")
        w(L, 14, "align: CENTER")
        w(L, 14, "y: -50")
        w(L, 14, "text_font: mdi_icons_120")
        w(L, 14, "text_color: " + theme)
        w(L, 10, "- label:")
        w(L, 14, "id: music_name_" + str(idx))
        w(L, 14, "text: \"" + name + "\"")
        w(L, 14, "align: CENTER")
        w(L, 14, "y: 70")
        w(L, 14, "text_font: ui_font_large")
        w(L, 14, "text_color: 0xFFFFFF")

    player_page(L, "music", 47, "客厅音乐", "\\U000F075A", "0x59D98B",
                "0x1A3328", "0x2E6B4A", "0x8FE8B8", "MUSIC", "hcp_media_vol")
    player_page(L, "audio", 48, "书房音响", "\\U000F04C3", "0xFF7EB3",
                "0x3A1E2E", "0x7E3D5E", "0xFFB8D4", "AUDIO", "hcp_media2_vol", has_power=True)

    content = "\n".join(L) + "\n"
    _guard(content)
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(content)
    print("OK:", OUT, len(L), "lines")


if __name__ == "__main__":
    main()
