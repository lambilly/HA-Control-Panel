#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成 HCP 设置中心 ui_ha_control_panel/page_settings.yaml。

配色严格按 preview/index.html：
  --bg #0A0F18 / card rgba(20,42,72,.78)≈#142A48 / border rgba(138,170,210,.20)≈#2C4464
  --txt #EAF2FF / --sub #93A9C4 / .sec #8FB6E6 / .ic #204A78 + #BFE0FF
  slider #4FC3F7 / track #1A2B42 / switch.on #2BD98B / seg.sel #2A5A8C
  .save #2BD98B + #04140C / .btn2.danger #7A2C38 + #A34553
2026-12-23：显示与亮度页完成（无光感，去掉自动亮度；亮度滑杆 + 夜间模式 + 自动夜间降亮）。
"""
import io, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "ui_ha_control_panel", "page_settings.yaml")

# ⚠ 2026-12-23：生成器当前按「相对缩进」（w(L, 0/2/...)）写，和产物页的绝对缩进不同步；
#   直接重跑会产出非法 YAML。写文件前用 check_ui_yaml 守卫，不合法直接拒绝写入。


def _guard(content):
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from check_ui_yaml import check_text
    errs = check_text(content)
    if errs:
        raise SystemExit("生成结果缩进不合法，已放弃写入：\n  " + "\n  ".join(errs[:10]))

BG = "0x0A0F18"
CARD = "0x142A48"
BORDER = "0x2C4464"
TXT = "0xEAF2FF"
SUB = "0x93A9C4"
SEC = "0x8FB6E6"
TILE = "0x204A78"
TILE_ICON = "0xBFE0FF"
ACCENT = "0x4FC3F7"
TRACK = "0x1A2B42"
GREEN = "0x2BD98B"
DARK_GREEN = "0x04140C"
DANGER = "0x7A2C38"
DANGER_BORDER = "0xA34553"
BTN_BG = "0x1B3A5E"
VAL_BG = "0x1D4372"
SW_OFF = "0x33445E"
WHITE = "0xFFFFFF"


def w(L, indent, text):
    L.append(" " * indent + text)


def header(L, title, back_to):
    w(L, 0, "- button:")
    w(L, 4, "x: 16")
    w(L, 4, "y: 8")
    w(L, 4, "width: 56")
    w(L, 4, "height: 40")
    w(L, 4, "bg_color: " + BTN_BG)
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
    w(L, 10, "text_color: " + WHITE)
    w(L, 0, "- label:")
    w(L, 4, 'text: "' + title + '"')
    w(L, 4, "align: TOP_MID")
    w(L, 4, "y: 12")
    w(L, 4, "text_font: ui_font_large")
    w(L, 4, "text_color: " + WHITE)


def sec(L, text, y):
    w(L, 0, "- label:")
    w(L, 4, 'text: "' + text + '"')
    w(L, 4, "x: 17")
    w(L, 4, "y: " + str(y))
    w(L, 4, "text_font: ui_font_small")
    w(L, 4, "text_color: " + SEC)


def card(L, x, y, width, height, radius=14):
    w(L, 0, "- obj:")
    w(L, 4, "x: " + str(x))
    w(L, 4, "y: " + str(y))
    w(L, 4, "width: " + str(width))
    w(L, 4, "height: " + str(height))
    w(L, 4, "bg_color: " + CARD)
    w(L, 4, "border_width: 1")
    w(L, 4, "border_color: " + BORDER)
    w(L, 4, "outline_width: 0")
    w(L, 4, "radius: " + str(radius))


def label(L, text, x, y, font="ui_font_song_sm", color=TXT, width=None, lid=None, align_center=False):
    w(L, 0, "- label:")
    if lid:
        w(L, 4, "id: " + lid)
    w(L, 4, 'text: "' + text + '"')
    w(L, 4, "x: " + str(x))
    w(L, 4, "y: " + str(y))
    if width:
        w(L, 4, "width: " + str(width))
    if align_center:
        w(L, 4, "text_align: CENTER")
    w(L, 4, "text_font: " + font)
    w(L, 4, "text_color: " + color)


def menu_row(L, y, icon, name, target):
    w(L, 0, "- button:")
    w(L, 4, "x: 17")
    w(L, 4, "y: " + str(y))
    w(L, 4, "width: 446")
    w(L, 4, "height: 50")
    w(L, 4, "bg_color: " + CARD)
    w(L, 4, "border_width: 1")
    w(L, 4, "border_color: " + BORDER)
    w(L, 4, "outline_width: 0")
    w(L, 4, "radius: 10")
    w(L, 4, "on_press:")
    w(L, 6, "- lvgl.page.show: " + target)
    w(L, 4, "widgets:")
    w(L, 6, "- obj:")
    w(L, 10, "x: 10")
    w(L, 10, "align: LEFT_MID")
    w(L, 10, "width: 34")
    w(L, 10, "height: 34")
    w(L, 10, "bg_color: " + TILE)
    w(L, 10, "border_width: 0")
    w(L, 10, "outline_width: 0")
    w(L, 10, "radius: 9")
    w(L, 6, "- label:")
    w(L, 10, "text: \"" + icon + "\"")
    w(L, 10, "x: 27")
    w(L, 10, "align: LEFT_MID")
    w(L, 10, "text_font: mdi_icons_20")
    w(L, 10, "text_color: " + TILE_ICON)
    w(L, 6, "- label:")
    w(L, 10, 'text: "' + name + '"')
    w(L, 10, "x: 56")
    w(L, 10, "align: LEFT_MID")
    w(L, 10, "text_font: ui_font_song_sm")
    w(L, 10, "text_color: " + TXT)
    w(L, 6, "- label:")
    w(L, 10, 'text: "›"')
    w(L, 10, "x: -14")
    w(L, 10, "align: RIGHT_MID")
    w(L, 10, "text_font: ui_font_large")
    w(L, 10, "text_color: " + SUB)


def toggle_row(L, y, icon, title, desc, btn_id, state_expr):
    """开关行：卡片 + 右侧状态按钮；颜色/文案在 on_load 与 on_press 里用 LVGL C++ API 更新"""
    card(L, 17, y, 446, 62, 14)
    w(L, 4, "widgets:")
    w(L, 6, "- obj:")
    w(L, 10, "x: 12")
    w(L, 10, "align: LEFT_MID")
    w(L, 10, "width: 30")
    w(L, 10, "height: 30")
    w(L, 10, "bg_color: " + TILE)
    w(L, 10, "border_width: 0")
    w(L, 10, "radius: 9")
    w(L, 6, "- label:")
    w(L, 10, "text: \"" + icon + "\"")
    w(L, 10, "x: 27")
    w(L, 10, "align: LEFT_MID")
    w(L, 10, "text_font: mdi_icons_20")
    w(L, 10, "text_color: " + TILE_ICON)
    w(L, 6, "- label:")
    w(L, 10, 'text: "' + title + '"')
    w(L, 10, "x: 52")
    w(L, 10, "y: 11")
    w(L, 10, "text_font: ui_font_song_sm")
    w(L, 10, "text_color: " + TXT)
    w(L, 6, "- label:")
    w(L, 10, 'text: "' + desc + '"')
    w(L, 10, "x: 52")
    w(L, 10, "y: 34")
    w(L, 10, "text_font: ui_font_small")
    w(L, 10, "text_color: " + SUB)
    w(L, 0, "- button:")
    w(L, 4, "id: " + btn_id)
    w(L, 4, "x: 397")
    w(L, 4, "y: " + str(y + 17))
    w(L, 4, "width: 54")
    w(L, 4, "height: 28")
    w(L, 4, "bg_color: " + SW_OFF)
    w(L, 4, "border_width: 0")
    w(L, 4, "outline_width: 0")
    w(L, 4, "radius: 14")
    w(L, 4, "on_press:")
    w(L, 6, "- lambda: |-")
    w(L, 10, state_expr + " = !" + state_expr + ";")
    w(L, 10, "bool on = " + state_expr + ";")
    w(L, 10, "lv_obj_set_style_bg_color(id(" + btn_id + "), lv_color_hex(on ? 0x2BD98B : 0x33445E), 0);")
    w(L, 10, "lv_label_set_text(id(" + btn_id + "_lbl), on ? \"开\" : \"关\");")
    w(L, 4, "widgets:")
    w(L, 6, "- label:")
    w(L, 10, "id: " + btn_id + "_lbl")
    w(L, 10, 'text: "关"')
    w(L, 10, "align: CENTER")
    w(L, 10, "text_font: ui_font_small")
    w(L, 10, "text_color: " + WHITE)


def toggle_on_load(L, btn_id, state_expr):
    w(L, 0, "- lambda: |-")
    w(L, 4, "bool on = " + state_expr + ";")
    w(L, 4, "lv_obj_set_style_bg_color(id(" + btn_id + "), lv_color_hex(on ? 0x2BD98B : 0x33445E), 0);")
    w(L, 4, "lv_label_set_text(id(" + btn_id + "_lbl), on ? \"开\" : \"关\");")


def action_btn(L, y, icon, title, press, x=17, width=446, height=56, color=TXT, bg=CARD, border=BORDER):
    w(L, 4, "- button:")
    w(L, 4, "x: " + str(x))
    w(L, 4, "y: " + str(y))
    w(L, 4, "width: " + str(width))
    w(L, 4, "height: " + str(height))
    w(L, 4, "bg_color: " + bg)
    w(L, 4, "border_width: 1")
    w(L, 4, "border_color: " + border)
    w(L, 4, "outline_width: 0")
    w(L, 4, "radius: 12")
    w(L, 4, "on_press:")
    for line in press:
        w(L, 4, line)
    w(L, 4, "widgets:")
    w(L, 4, "- label:")
    w(L, 4, "text: \"" + icon + "\"")
    w(L, 4, "x: 14")
    w(L, 4, "align: LEFT_MID")
    w(L, 4, "text_font: mdi_icons_36")
    w(L, 4, "text_color: " + (DANGER_BORDER if bg == DANGER else TILE_ICON))
    w(L, 4, "- label:")
    w(L, 4, 'text: "' + title + '"')
    w(L, 4, "x: 60")
    w(L, 4, "align: LEFT_MID")
    w(L, 4, "text_font: ui_font_song_sm")
    w(L, 4, "text_color: " + color)


def info_row(L, y, icon, key, val_id):
    w(L, 4, "- obj:")
    w(L, 4, "x: 17")
    w(L, 4, "y: " + str(y))
    w(L, 4, "width: 446")
    w(L, 4, "height: 40")
    w(L, 4, "bg_color: " + CARD)
    w(L, 4, "border_width: 1")
    w(L, 4, "border_color: " + BORDER)
    w(L, 4, "outline_width: 0")
    w(L, 4, "radius: 8")
    w(L, 4, "widgets:")
    w(L, 4, "- label:")
    w(L, 4, "text: \"" + icon + "\"")
    w(L, 4, "x: 12")
    w(L, 4, "align: LEFT_MID")
    w(L, 4, "text_font: mdi_icons_20")
    w(L, 4, "text_color: " + TILE_ICON)
    w(L, 4, "- label:")
    w(L, 4, 'text: "' + key + '"')
    w(L, 4, "x: 44")
    w(L, 4, "align: LEFT_MID")
    w(L, 4, "text_font: ui_font_small")
    w(L, 4, "text_color: " + SUB)
    w(L, 4, "- label:")
    w(L, 4, "id: " + val_id)
    w(L, 4, 'text: "--"')
    w(L, 4, "x: -12")
    w(L, 4, "align: RIGHT_MID")
    w(L, 4, "text_font: ui_font_small")
    w(L, 4, "text_color: 0xDCECFF")


def page(L, pid):
    w(L, 4, "- id: " + pid)
    w(L, 6, "bg_color: " + BG)
    w(L, 6, "bg_opa: cover")
    w(L, 6, "scrollable: false")
    w(L, 6, "scrollbar_mode: \"OFF\"")


def main():
    L = [
        "# HCP 设置中心（自动生成，勿手改；源 tools/gen_settings_page.py）",
        "# 配色按 preview/index.html：卡片 #142A48 / 边框 #2C4464 / 图标 #204A78+#BFE0FF",
        "#   / 强调 #4FC3F7 / 开关 #2BD98B / 文字 #EAF2FF+#93A9C4",
        "# 2026-12-23：本面板无光感 → 删除自动亮度，显示与亮度页全部完成（滑杆 + 夜间模式）。",
        "lvgl:",
        "  pages:",
    ]

    # ---------------- 设置主页 ----------------
    page(L, "settings_page")
    w(L, 6, "widgets:")
    header(L, "设置", "home_page")
    sec(L, "显示", 52)
    menu_row(L, 72, "\\U000F05DA", "显示与亮度", "settings_display")
    menu_row(L, 128, "\\U000F0594", "待机与屏保", "settings_standby")
    menu_row(L, 184, "\\U000F0E25", "个性化", "settings_personal")
    sec(L, "系统", 242)
    menu_row(L, 262, "\\U000F057E", "声音", "settings_sound")
    menu_row(L, 318, "\\U000F02FD", "系统信息", "settings_system")
    menu_row(L, 374, "\\U000F062E", "高级", "settings_advanced")
    w(L, 8, "- button:")
    w(L, 12, "x: 17")
    w(L, 12, "y: 432")
    w(L, 12, "width: 446")
    w(L, 12, "height: 40")
    w(L, 12, "bg_color: " + GREEN)
    w(L, 12, "border_width: 0")
    w(L, 12, "outline_width: 0")
    w(L, 12, "radius: 20")
    w(L, 12, "on_press:")
    w(L, 14, "- lvgl.page.show: home_page")
    w(L, 12, "widgets:")
    w(L, 14, "- label:")
    w(L, 18, 'text: "保存并退出"')
    w(L, 18, "align: CENTER")
    w(L, 18, "text_font: ui_font_song_sm")
    w(L, 18, "text_color: " + DARK_GREEN)

    # ---------------- 显示与亮度 ----------------
    page(L, "settings_display")
    w(L, 6, "on_load:")
    w(L, 8, "- lambda: id(hcp_current_page) = 6;")
    w(L, 8, "- lambda: |-")
    w(L, 12, "char b[16]; snprintf(b, sizeof(b), \"%d%%\", id(hcp_brightness));")
    w(L, 12, "lv_label_set_text(id(disp_bright_val), b);")
    w(L, 12, "lv_slider_set_value(id(disp_brightness_slider), id(hcp_brightness), LV_ANIM_OFF);")
    toggle_on_load(L, "disp_night_btn", "id(hcp_night_mode)")
    toggle_on_load(L, "disp_autonight_btn", "id(hcp_auto_night)")
    w(L, 6, "widgets:")
    header(L, "显示与亮度", "settings_page")
    sec(L, "屏幕", 54)
    card(L, 17, 74, 446, 112, 14)
    label(L, "屏幕亮度", 33, 88, "ui_font_song_sm", TXT)
    w(L, 8, "- obj:")
    w(L, 12, "x: 356")
    w(L, 12, "y: 84")
    w(L, 12, "width: 86")
    w(L, 12, "height: 30")
    w(L, 12, "bg_color: " + VAL_BG)
    w(L, 12, "border_width: 1")
    w(L, 12, "border_color: 0x2A5A8C")
    w(L, 12, "radius: 12")
    label(L, "80%", 356, 89, "ui_font_song_sm", WHITE, width=86, lid="disp_bright_val", align_center=True)
    w(L, 8, "- slider:")
    w(L, 12, "id: disp_brightness_slider")
    w(L, 12, "x: 33")
    w(L, 12, "y: 134")
    w(L, 12, "width: 414")
    w(L, 12, "height: 28")
    w(L, 12, "min_value: 10")
    w(L, 12, "max_value: 100")
    w(L, 12, "value: 80")
    w(L, 12, "bg_color: " + TRACK)
    w(L, 12, "border_width: 0")
    w(L, 12, "outline_width: 0")
    w(L, 12, "radius: 14")
    w(L, 12, "indicator:")
    w(L, 14, "bg_color: " + ACCENT)
    w(L, 14, "radius: 14")
    w(L, 12, "knob:")
    w(L, 14, "bg_color: " + WHITE)
    w(L, 14, "radius: 12")
    w(L, 12, "on_value:")
    w(L, 14, "- lambda: |-")
    w(L, 18, "int v = (int) x;")
    w(L, 18, "if (v < 10) v = 10;")
    w(L, 18, "if (v > 100) v = 100;")
    w(L, 18, "id(hcp_brightness) = v;")
    w(L, 18, "char b[16]; snprintf(b, sizeof(b), \"%d%%\", v);")
    w(L, 18, "lv_label_set_text(id(disp_bright_val), b);")
    w(L, 18, "if (!id(hcp_screen_off)) {")
    w(L, 18, "auto call = id(lcd_backlight).make_call();")
    w(L, 18, "call.set_brightness(v / 100.0f);")
    w(L, 18, "call.perform();")
    w(L, 18, "}")
    toggle_row(L, 198, "\\U000F0594", "夜间模式", "手动降亮至 50%", "disp_night_btn", "id(hcp_night_mode)")
    toggle_row(L, 270, "\\U000F05DA", "自动夜间降亮", "22:00–6:00 按系统时间生效", "disp_autonight_btn", "id(hcp_auto_night)")
    label(L, "本面板无光感硬件，不支持自动亮度调节", 20, 348, "ui_font_small", SUB)
    card(L, 17, 386, 446, 70, 10)
    label(L, "亮度滑杆直接控制背光 PWM；夜间模式将亮度压至 50%，", 29, 400, "ui_font_small", "0x9FB2CC", width=422)
    label(L, "息屏超时在「待机与屏保」中独立设置。", 29, 422, "ui_font_small", "0x9FB2CC", width=422)

    # ---------------- 待机与屏保 ----------------
    page(L, "settings_standby")
    w(L, 6, "on_load:")
    w(L, 8, "- lambda: id(hcp_current_page) = 7;")
    w(L, 8, "- lambda: |-")
    w(L, 12, "char b[16]; snprintf(b, sizeof(b), \"%ds\", id(hcp_sleep_timeout));")
    w(L, 12, "lv_label_set_text(id(standby_timeout_val), b);")
    toggle_on_load(L, "standby_auto_btn", "id(hcp_auto_sleep)")
    w(L, 6, "widgets:")
    header(L, "待机与屏保", "settings_page")
    toggle_row(L, 62, "\\U000F04CB", "自动熄屏", "无操作后自动进入待机与熄屏", "standby_auto_btn", "id(hcp_auto_sleep)")
    sec(L, "熄屏超时", 140)
    card(L, 17, 162, 446, 62, 14)
    label(L, "超时时间", 33, 182, "ui_font_song_sm", TXT)
    label(L, "60s", 356, 178, "ui_font_song_sm", WHITE, width=86, lid="standby_timeout_val", align_center=True)
    action_btn(L, 238, "\\U000F0187", "超时 −",
               ["- lambda: |-",
                "    id(hcp_sleep_timeout) = std::max(15, id(hcp_sleep_timeout) - 5);",
                "    char b[16]; snprintf(b, sizeof(b), \"%ds\", id(hcp_sleep_timeout));",
                "    lv_label_set_text(id(standby_timeout_val), b);"],
               x=17, width=217, height=58)
    action_btn(L, 238, "\\U000F0188", "超时 +",
               ["- lambda: |-",
                "    id(hcp_sleep_timeout) = std::min(900, id(hcp_sleep_timeout) + 5);",
                "    char b[16]; snprintf(b, sizeof(b), \"%ds\", id(hcp_sleep_timeout));",
                "    lv_label_set_text(id(standby_timeout_val), b);"],
               x=246, width=217, height=58)
    action_btn(L, 312, "\\U000F0E23", "立即熄屏", ["- script.execute: sleep_screen"])
    label(L, "触摸屏幕或语音唤醒词均可亮屏返回", 20, 390, "ui_font_small", SUB)

    # ---------------- 声音 ----------------
    page(L, "settings_sound")
    w(L, 6, "on_load:")
    w(L, 8, "- lambda: id(hcp_current_page) = 8;")
    w(L, 6, "widgets:")
    header(L, "声音", "settings_page")
    sec(L, "音量", 54)
    card(L, 17, 74, 446, 100, 14)
    label(L, "提示音音量", 33, 108, "ui_font_song_sm", TXT)
    label(L, "60%", 356, 104, "ui_font_song_sm", WHITE, width=86, lid="sound_vol_val", align_center=True)
    action_btn(L, 190, "\\U000F035D", "提示音音量 +", ["- lambda: id(hcp_cfg_dirty) = true;"])
    action_btn(L, 256, "\\U000F035E", "提示音音量 −", ["- lambda: id(hcp_cfg_dirty) = true;"])
    action_btn(L, 322, "\\U000F0C24", "触摸反馈音", ["- lambda: id(hcp_cfg_dirty) = true;"])
    action_btn(L, 388, "\\U000F0C74", "语音识别提示音", ["- lambda: id(hcp_cfg_dirty) = true;"])

    # ---------------- 个性化 ----------------
    page(L, "settings_personal")
    w(L, 6, "on_load:")
    w(L, 8, "- lambda: id(hcp_current_page) = 9;")
    for idx in range(3):
        w(L, 8, "- lambda: |-")
        w(L, 12, "lv_obj_set_style_border_color(id(wp_btn_" + str(idx) + "),")
        w(L, 12, "lv_color_hex(id(hcp_wallpaper) == " + str(idx) + " ? 0x4FC3F7 : 0x2C4464), 0);")
    w(L, 6, "widgets:")
    header(L, "个性化", "settings_page")
    sec(L, "首页背景图", 58)
    label(L, "深蓝主题 · 3 款深色壁纸", 20, 88, "ui_font_small", SUB)
    thumbs = [(0, "星空", 17, 120, "0x59D98B"), (1, "山水", 169, 120, "0x59D98B"), (2, "几何", 321, 120, "0x59D98B")]
    for idx, name, x, y, col in thumbs:
        w(L, 8, "- button:")
        w(L, 12, "id: wp_btn_" + str(idx))
        w(L, 12, "x: " + str(x))
        w(L, 12, "y: " + str(y))
        w(L, 12, "width: 142")
        w(L, 12, "height: 130")
        w(L, 12, "bg_color: " + CARD)
        w(L, 12, "border_width: 2")
        w(L, 12, "border_color: " + BORDER)
        w(L, 12, "outline_width: 0")
        w(L, 12, "radius: 12")
        w(L, 12, "on_press:")
        w(L, 14, "- lambda: |-")
        w(L, 18, "id(hcp_wallpaper) = " + str(idx) + ";")
        for j in range(3):
            w(L, 18, "lv_obj_set_style_border_color(id(wp_btn_" + str(j) + "), lv_color_hex(id(hcp_wallpaper) == " + str(j) + " ? 0x4FC3F7 : 0x2C4464), 0);")
        w(L, 18, "- script.execute: hcp_apply_wallpaper")
        w(L, 12, "widgets:")
        w(L, 14, "- label:")
        w(L, 18, 'text: "' + name + '"')
        w(L, 18, "align: CENTER")
        w(L, 18, "text_font: ui_font_song_sm")
        w(L, 18, "text_color: " + col)
    label(L, "壁纸即时切换，无需重编译；渲染资源固定 3 张", 20, 272, "ui_font_small", SUB)

    # ---------------- 系统信息 ----------------
    page(L, "settings_system")
    w(L, 6, "on_load:")
    w(L, 8, "- lambda: id(hcp_current_page) = 10;")
    for lid, expr in [
        ("sys_ip", "return id(diag_ip).state;"),
        ("sys_uptime",
         "float u = id(diag_uptime).state; int s = (int)u; int d=s/86400; int h=(s%86400)/3600; "
         "int m=(s%3600)/60; char b[32]; if(d>0) snprintf(b,sizeof(b),\"%dd%dh%dm\",d,h,m); "
         "else snprintf(b,sizeof(b),\"%dh%dm%ds\",h,m,s%60); return std::string(b);"),
        ("sys_loop", "char b[24]; snprintf(b,sizeof(b),\"%.0f ms\",id(diag_loop).state); return std::string(b);"),
        ("sys_mac", "return id(diag_mac).state;"),
        ("sys_reset", "return id(diag_reset).state;"),
        ("sys_ssid", "return id(diag_ssid).state;"),
        ("sys_bssid", "return id(diag_bssid).state;"),
        ("sys_wifi", "char b[24]; snprintf(b,sizeof(b),\"%.0f dBm\",id(diag_rssi).state); return std::string(b);"),
    ]:
        w(L, 8, "- lvgl.label.update:")
        w(L, 12, "id: " + lid)
        w(L, 12, "text: !lambda |-")
        w(L, 14, expr)
    w(L, 6, "widgets:")
    header(L, "系统信息", "settings_page")
    sec(L, "设备与网络", 52)
    rows = [
        (72, "\\U000F0A5F", "IP 地址", "sys_ip"),
        (116, "\\U000F0FA8", "运行时长", "sys_uptime"),
        (160, "\\U000F04C5", "Loop 时间", "sys_loop"),
        (204, "\\U000F1087", "MAC 地址", "sys_mac"),
        (248, "\\U000F1BF6", "重启原因", "sys_reset"),
        (292, "\\U000F05A9", "WiFi SSID", "sys_ssid"),
        (336, "\\U000F0002", "WiFi BSSID", "sys_bssid"),
        (380, "\\U000F05A9", "WiFi 信号", "sys_wifi"),
    ]
    for y, icon, key, lid in rows:
        info_row(L, y, icon, key, lid)
    action_btn(L, 430, "\\U000F0425", "重新启动设备",
               ["- lambda: esp_restart();"], height=42)

    # ---------------- 高级 ----------------
    page(L, "settings_advanced")
    w(L, 6, "on_load:")
    w(L, 8, "- lambda: id(hcp_current_page) = 11;")
    toggle_on_load(L, "adv_24h_btn", "id(hcp_24h)")
    w(L, 6, "widgets:")
    header(L, "高级", "settings_page")
    sec(L, "常规", 54)
    toggle_row(L, 74, "\\U000F0150", "24 小时制", "关闭则使用 12 小时制", "adv_24h_btn", "id(hcp_24h)")
    sec(L, "维护", 150)
    action_btn(L, 172, "\\U000F0E23", "清除本机配置",
               ["- lambda: |-",
                "    hcp_cfg::clear_saved();",
                "    hcp_cfg_init_defaults(id(cfg_names), id(cfg_entities));",
                "    id(hcp_cfg_dirty) = true;"])
    action_btn(L, 240, "\\U000F0425", "恢复出厂设置（清空配置并重启）",
               ["- lambda: |-",
                "    hcp_cfg::clear_saved();",
                "    esp_restart();"],
               bg=DANGER, border=DANGER_BORDER, color=WHITE)
    label(L, "恢复出厂仅清除本机按键配置，Wi-Fi 配网信息保留", 20, 316, "ui_font_small", SUB)

    content = "\n".join(L) + "\n"
    _guard(content)
    io.open(OUT, "w", encoding="utf-8", newline="\n").write(content)
    print("OK:", OUT, len(L), "lines")


if __name__ == "__main__":
    main()
