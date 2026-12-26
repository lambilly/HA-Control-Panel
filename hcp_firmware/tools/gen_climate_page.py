#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HCP page_climate.yaml 生成器
=====================================================================
二级页 4 键（slot 18-21，状态联动配色由 state_refresh.yaml 负责）保持不变；
三级页按 HPH 空调详情补全全套控件：
  - 设定温度 48px + ℃ + −/+ 键
  - 当前室温（HA 侧取 climate 实体 current_temperature 属性）
  - 提示音 / 屏显 小开关键（HA 侧 switch.<dev>_prompt_tone /
    switch.<dev>_screen_display_alternate）
  - 底部四键：制冷 / 制热 / 风速循环 / 关机
  - 所有控件状态由 HA 侧 set_panel_climate action 实时回灌，
    经 script hcp_ac_detail_refresh 刷新标签、图标与高亮色。

用法：python tools/gen_climate_page.py
"""
import io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ui_ha_control_panel", "page_climate.yaml")
MARK = "    - id: ac_0_page"

# ⚠ 2026-12-23：生成器当前按「相对缩进」（w(L, 0/2/...)）写，和产物页的绝对缩进不同步；
#   直接重跑会产出非法 YAML。写文件前用 check_ui_yaml 守卫，不合法直接拒绝写入，
#   避免覆盖已修复的 page_climate.yaml。要再用生成器，须先把各块缩进改成绝对层级。


def _guard(content):
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from check_ui_yaml import check_text
    errs = check_text(content)
    if errs:
        raise SystemExit("生成结果缩进不合法，已放弃写入：\n  " + "\n  ".join(errs[:10]))

TEMP_DOWN = "\U000F0374"
TEMP_UP = "\U000F0415"
BEEP = "\U000F075F"
DISP = "\U000F032C"
COOL = "\U000F0717"
HEAT = "\U000F0238"
FAN = "\U000F1A3A"
OFF = "\U000F0425"


def w(L, n, s=""):
    L.append(" " * n + s)


def event(L, indent, slot, action):
    w(L, indent, "- homeassistant.event:")
    w(L, indent + 2, "event: esphome.hcp_scene_press")
    w(L, indent + 2, "data:")
    w(L, indent + 4, f'slot: "{slot}"')
    w(L, indent + 4, f"entity: !lambda return id(cfg_entities)[{slot}];")
    w(L, indent + 4, f"action: {action}")


def detail_page(L, i):
    slot = 18 + i
    name = ["客厅", "主卧", "次卧", "书房"][i]
    w(L, 0, f"- id: ac_{i}_page")
    w(L, 2, "bg_color: 0x0A0F18")
    w(L, 2, "bg_opa: cover")
    w(L, 2, "scrollable: false")
    w(L, 2, 'scrollbar_mode: "OFF"')
    w(L, 2, "on_load:")
    w(L, 4, f"- lambda: id(hcp_current_page) = {4 + i};")
    w(L, 4, "- lvgl.label.update:")
    w(L, 8, f"id: ac_detail_name_{i}")
    w(L, 8, f"text: !lambda return id(cfg_names)[{slot}];")
    w(L, 4, "- script.execute: hcp_ac_detail_refresh")
    w(L, 2, "widgets:")

    # 顶栏：白色返回箭头 + 居中白色标题
    w(L, 4, "- button:")
    w(L, 8, "x: 16")
    w(L, 8, "y: 8")
    w(L, 8, "width: 56")
    w(L, 8, "height: 40")
    w(L, 8, "bg_color: 0x1B3A5E")
    w(L, 8, "border_width: 0")
    w(L, 8, "outline_width: 0")
    w(L, 8, "radius: 10")
    w(L, 8, "on_press:")
    w(L, 10, "- lvgl.page.show: climate_page")
    w(L, 8, "widgets:")
    w(L, 10, "- label:")
    w(L, 14, 'text: "\\U000F0141"')
    w(L, 14, "align: CENTER")
    w(L, 14, "text_font: mdi_icons_36")
    w(L, 14, "text_color: 0xFFFFFF")
    w(L, 4, "- label:")
    w(L, 8, f"id: ac_detail_name_{i}")
    w(L, 8, f'text: "{name}空调"')
    w(L, 8, "y: 12")
    w(L, 8, "align: TOP_MID")
    w(L, 8, "text_font: ui_font_song_sm")
    w(L, 8, "text_color: 0xFFFFFF")

    # 信息卡片底框
    w(L, 4, "- obj:")
    w(L, 8, "x: 8")
    w(L, 8, "y: 58")
    w(L, 8, "width: 464")
    w(L, 8, "height: 166")
    w(L, 8, "bg_color: 0x0F2233")
    w(L, 8, "border_width: 1")
    w(L, 8, "border_color: 0x2F6F8C")
    w(L, 8, "outline_width: 0")
    w(L, 8, "radius: 14")

    # 提示音 / 屏显 开关键（34×34，卡片右上）
    for key, ic, act, x in (("beep", BEEP, "beep_toggle", 384), ("disp", DISP, "disp_toggle", 426)):
        w(L, 4, "- button:")
        w(L, 8, f"id: ac_{i}_{key}_btn")
        w(L, 8, "x: " + str(x))
        w(L, 8, "y: 64")
        w(L, 8, "width: 34")
        w(L, 8, "height: 34")
        w(L, 8, "bg_color: 0x0E2036")
        w(L, 8, "border_width: 1")
        w(L, 8, "border_color: 0x8AA6C8")
        w(L, 8, "outline_width: 0")
        w(L, 8, "radius: 8")
        w(L, 8, "on_press:")
        event(L, 12, slot, act)
        w(L, 8, "widgets:")
        w(L, 10, "- label:")
        w(L, 14, f"id: ac_{i}_{key}_icon")
        w(L, 14, "align: CENTER")
        w(L, 14, f'text: "{ic}"')
        w(L, 14, "text_font: mdi_icons_20")
        w(L, 14, "text_color: 0x8AA6C8")

    # 温度 − 键
    w(L, 4, "- button:")
    w(L, 8, "x: 26")
    w(L, 8, "y: 94")
    w(L, 8, "width: 72")
    w(L, 8, "height: 72")
    w(L, 8, "bg_color: 0x16344A")
    w(L, 8, "border_width: 0")
    w(L, 8, "outline_width: 0")
    w(L, 8, "radius: 12")
    w(L, 8, "on_press:")
    event(L, 12, slot, "temp_down")
    w(L, 8, "widgets:")
    w(L, 10, "- label:")
    w(L, 14, "align: CENTER")
    w(L, 14, f'text: "{TEMP_DOWN}"')
    w(L, 14, "text_font: mdi_icons_36")
    w(L, 14, "text_color: 0x4FC3F7")

    # 设定温度数字 + ℃
    w(L, 4, "- label:")
    w(L, 8, f"id: ac_settemp_{i}")
    w(L, 8, "x: 108")
    w(L, 8, "y: 84")
    w(L, 8, "width: 150")
    w(L, 8, "height: 64")
    w(L, 8, "align: TOP_LEFT")
    w(L, 8, "text_align: CENTER")
    w(L, 8, 'text: "--"')
    w(L, 8, "text_font: ui_font_temp_mid")
    w(L, 8, "text_color: 0xFFFFFF")
    w(L, 4, "- label:")
    w(L, 8, "x: 258")
    w(L, 8, "y: 92")
    w(L, 8, "text: \"℃\"")
    w(L, 8, "text_font: ui_font_large")
    w(L, 8, "text_color: 0xFFFFFF")

    # 温度 + 键
    w(L, 4, "- button:")
    w(L, 8, "x: 382")
    w(L, 8, "y: 94")
    w(L, 8, "width: 72")
    w(L, 8, "height: 72")
    w(L, 8, "bg_color: 0x16344A")
    w(L, 8, "border_width: 0")
    w(L, 8, "outline_width: 0")
    w(L, 8, "radius: 12")
    w(L, 8, "on_press:")
    event(L, 12, slot, "temp_up")
    w(L, 8, "widgets:")
    w(L, 10, "- label:")
    w(L, 14, "align: CENTER")
    w(L, 14, f'text: "{TEMP_UP}"')
    w(L, 14, "text_font: mdi_icons_36")
    w(L, 14, "text_color: 0x4FC3F7")

    # 当前室温
    w(L, 4, "- label:")
    w(L, 8, f"id: ac_roomtemp_{i}")
    w(L, 8, "x: 100")
    w(L, 8, "y: 172")
    w(L, 8, "width: 280")
    w(L, 8, "height: 32")
    w(L, 8, "align: TOP_LEFT")
    w(L, 8, "text_align: CENTER")
    w(L, 8, 'text: "当前室温 --℃"')
    w(L, 8, "text_font: ui_font_song_sm")
    w(L, 8, "text_color: 0x8AA6C8")

    # 底部四键（2×2）：制冷 / 制热 / 风速 / 关机
    btns = [
        ("cool", COOL, "制冷", "mode_cool", 10, 236, 0x00B0FF),
        ("heat", HEAT, "制热", "mode_heat", 245, 236, 0xFFA726),
        ("fan", FAN, "风速", "fan_cycle", 10, 342, 0x8AA6C8),
        ("off", OFF, "关机", "turn_off", 245, 342, 0xFF7A7A),
    ]
    for key, ic, txt, act, x, y, color in btns:
        w(L, 4, "- button:")
        w(L, 8, f"id: ac_{i}_{key}_btn")
        w(L, 8, f"x: {x}")
        w(L, 8, f"y: {y}")
        w(L, 8, "width: 225")
        w(L, 8, "height: 90")
        w(L, 8, "bg_color: 0x16345C")
        w(L, 8, "border_width: 1")
        w(L, 8, "border_color: 0x2A5A8C")
        w(L, 8, "outline_width: 0")
        w(L, 8, "radius: 14")
        w(L, 8, "on_press:")
        event(L, 12, slot, act)
        w(L, 8, "widgets:")
        w(L, 10, "- obj:")
        w(L, 14, f"id: ac_{i}_{key}_line")
        w(L, 14, "align: TOP_MID")
        w(L, 14, "y: 5")
        w(L, 14, "width: 195")
        w(L, 14, "height: 4")
        w(L, 14, "radius: 4")
        w(L, 14, f"bg_color: {hex(color).replace('0x', '0x').upper().replace('0X', '0x')}")
        w(L, 10, "- label:")
        w(L, 14, f"id: ac_{i}_{key}_icon")
        w(L, 14, "align: CENTER")
        w(L, 14, "y: -10")
        w(L, 14, f'text: "{ic}"')
        w(L, 14, "text_font: mdi_icons_44")
        w(L, 14, f"text_color: {hex(color).upper().replace('0X', '0x')}")
        w(L, 10, "- label:")
        w(L, 14, f"id: ac_{i}_{key}_txt")
        w(L, 14, "align: CENTER")
        w(L, 14, "y: 32")
        w(L, 14, f'text: "{txt}"')
        w(L, 14, "text_font: ui_font_large")
        w(L, 14, "text_color: 0xFFFFFF")


def main():
    s = io.open(OUT, encoding="utf-8").read().replace("\r\n", "\n")
    idx = s.find(MARK)
    assert idx > 0, "找不到三级页起点"
    head = s[:idx].rstrip("\n") + "\n"
    L = []
    for i in range(4):
        detail_page(L, i)
    content = head + "\n".join(L) + "\n"
    _guard(content)
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(content)
    print("OK:", OUT, "二级页 4 键 + 三级页 4 页全控件")


if __name__ == "__main__":
    main()
