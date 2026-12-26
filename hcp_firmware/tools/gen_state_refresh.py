#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HCP 状态联动配色：从 UI 页面自动提取已补的控件 id，生成
ui_ha_control_panel/state_refresh.yaml（1s 巡检内的一条 lambda action）。

配色与逻辑完整迁移自 HPH ui_common.yaml（不含通知页/ding.wav）：
  - 场景页 6 键：回家/电视/休息/离家开=激活，语音/感应关=激活，整卡高亮+线/图标反白
  - 灯光二级 6 房间：开=橙 0xFFA726 / 关=灰 0x8AA6C8
  - 灯光三级 25 格：开橙卡/黄字 / 关灰卡/浅蓝字（图标、装饰线、卡片、名称、边框）
  - 窗帘二级 6 房间 + 三级大图标：开=黄 0xFFD54F / 关=紫 0xB39DFF + 帘型图标形态
  - 空调二级 4 房间：关灰 0x8AA6C8 / 制热橙 0xFFA726 / 制冷及其他亮蓝 0x00B0FF

用法：python tools/gen_state_refresh.py
"""
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, "ui_ha_control_panel")
OUT = os.path.join(UI, "state_refresh.yaml")


def read(name):
    return io.open(os.path.join(UI, name), encoding="utf-8").read()


def main():
    texts = [read(f) for f in
             ("page_light.yaml", "page_curtain.yaml", "page_climate.yaml", "page_scene.yaml")]
    all_text = "\n".join(texts)

    def collect(prefix):
        found = {}
        for m in re.finditer(r"id: (" + prefix + r"_(\d+))", all_text):
            found[int(m.group(2))] = m.group(1)
        return found

    IC = collect("hcp_icon")
    LN = collect("hcp_line")
    BTN = collect("hcp_btn")
    CAB = collect("hcp_cab_icon")
    # 窗帘三级大图标下方状态文字（id: cab_detail_name_0..5）
    ST = {}
    for m in re.finditer(r"id: (cab_detail_name_(\d+))", texts[1]):
        ST[int(m.group(2))] = m.group(1)
    assert sorted(ST) == list(range(6)), f"窗帘状态 label 缺: {sorted(ST)}"
    assert sorted(IC) == list(range(47)), f"hcp_icon 缺槽位: {sorted(set(range(47)) - set(IC))}"
    assert sorted(LN) == list(range(47)), f"hcp_line 缺槽位: {sorted(set(range(47)) - set(LN))}"
    assert all(k in BTN for k in list(range(6)) + list(range(22, 47))), "hcp_btn 缺槽位"
    assert sorted(CAB) == list(range(12, 18)), f"hcp_cab_icon 缺槽位: {sorted(CAB)}"

    # 25 个灯格名称 label：从 page_light.yaml 的 on_load 中提取 slot -> label id 映射
    light = texts[0]
    nm = {}
    for m in re.finditer(r"id: (lg_\w+)\s*\n\s*text: !lambda return id\(cfg_names\)\[(\d+)\];", light):
        nm[int(m.group(2))] = m.group(1)
    assert sorted(nm) == list(range(22, 47)), f"灯格名称 id 缺槽位: {sorted(nm)}"

    def arr(ids):
        return ", ".join("id(" + ids[k] + ")" for k in sorted(ids))

    L = []
    L.append("# HPH 全套状态联动配色（自动生成，勿手改；源 tools/gen_state_refresh.py）")
    L.append("#   作为主配置 interval 1s 巡检内的一条 lambda action 引入。")
    L.append("#   状态串由 HA 侧 hcp_state_push.yaml 调用 esphome.<设备>_set_panel_states 下发：")
    L.append("#   '-' 未绑定 / '0' 关或未知 / '1' 开 / 'C' 制冷 / 'H' 制热 / 'A' 其他模式")
    L.append("#   签名缓存：状态不变则 0 次 LVGL 写操作；全 '-'（HA 未推送）保持静态主题色。")
    L.append("lambda: |-")
    L.append("  // ---- HPH 状态联动配色（迁移自 HPH ui_common.yaml）----")
    L.append("  if (lv_display_get_default() == nullptr) return;")
    L.append("  static std::string last_sig;")
    L.append("  const std::string &sig = hcp_rt::states;")
    L.append("  if (!hcp_rt::state_dirty && sig == last_sig) return;")
    L.append("  last_sig = sig;")
    L.append("  hcp_rt::state_dirty = false;")
    L.append("  if (sig.size() < 47) return;")
    L.append("  if (sig.find_first_of(\"01CHA\") == std::string::npos) return;")
    L.append("")
    L.append("  auto rgb = [](uint32_t c) { return lv_color_hex(c); };")
    L.append("  static lv_obj_t* IC[47] = {" + arr(IC) + "};")
    L.append("  static lv_obj_t* LN[47] = {" + arr(LN) + "};")
    L.append("  static lv_obj_t* BTN_SC[6] = {" + arr({k: BTN[k] for k in range(6)}) + "};")
    L.append("  static lv_obj_t* BTN_LT[25] = {" + arr({k: BTN[k] for k in range(22, 47)}) + "};")
    L.append("  static lv_obj_t* NM_LT[25] = {" + arr(nm) + "};")
    L.append("  static lv_obj_t* CAB[6] = {" + arr(CAB) + "};")
    L.append("  static lv_obj_t* CAB_ST[6] = {" + ", ".join("id(" + ST[k] + ")" for k in range(6)) + "};")
    L.append("")
    L.append("  // 1) 场景页 6 键（回家/电视/休息/离家开=激活；语音/感应关=激活，整卡高亮+线/图标反白）")
    L.append("  const uint32_t SC_COL[6] = {0xFFA726, 0x59D98B, 0xB39DFF, 0x4FD8FA, 0xFF5252, 0xFFD54F};")
    L.append("  for (int k = 0; k < 6; k++) {")
    L.append("    if (sig[k] == '-') continue;")
    L.append("    bool on = (sig[k] == '1');")
    L.append("    bool act = (k == 3 || k == 5) ? !on : on;")
    L.append("    uint32_t col = SC_COL[k];")
    L.append("    lv_obj_set_style_bg_color(BTN_SC[k], rgb(act ? col : 0x16345C), 0);")
    L.append("    lv_obj_set_style_border_color(BTN_SC[k], rgb(act ? col : 0x2A5A8C), 0);")
    L.append("    lv_obj_set_style_bg_color(LN[k], rgb(act ? 0xFFFFFF : col), 0);")
    L.append("    lv_obj_set_style_text_color(IC[k], rgb(act ? 0xFFFFFF : col), 0);")
    L.append("    if (k == 1) lv_label_set_text(IC[k], on ? \"\\U000F0502\" : \"\\U000F083B\");")
    L.append("    if (k == 3) lv_label_set_text(IC[k], on ? \"\\U000F00E6\" : \"\\U000F0581\");")
    L.append("    if (k == 5) lv_label_set_text(IC[k], on ? \"\\U000F0D91\" : \"\\U000F1435\");")
    L.append("  }")
    L.append("")
    L.append("  // 2) 灯光二级 6 房间：开=橙 / 关=灰（图标与顶部装饰条同色；每房图标固定为 HPH 对应款，不改字形）")
    L.append("  for (int k = 6; k < 12; k++) {")
    L.append("    if (sig[k] == '-') continue;")
    L.append("    uint32_t col = (sig[k] == '1') ? 0xFFA726 : 0x8AA6C8;")
    L.append("    lv_obj_set_style_text_color(IC[k], rgb(col), 0);")
    L.append("    lv_obj_set_style_bg_color(LN[k], rgb(col), 0);")
    L.append("  }")
    L.append("")
    L.append("  // 3) 窗帘二级 6 房间 + 三级大图标：开=黄 / 关=紫 + 帘型图标形态")
    L.append("  for (int k = 12; k < 18; k++) {")
    L.append("    if (sig[k] == '-') continue;")
    L.append("    bool on = (sig[k] == '1');")
    L.append("    // 餐厅/主卧/阳台左/阳台右=对开布帘；书房/次卧=横向百叶")
    L.append("    bool cloth = (k == 12 || k == 14 || k == 16 || k == 17);")
    L.append("    const char* ico = cloth ? (on ? \"\\U000F1846\" : \"\\U000F1847\")")
    L.append("                           : (on ? \"\\U000F1A2B\" : \"\\U000F1A2C\");")
    L.append("    uint32_t col = on ? 0xFFD54F : 0xB39DFF;")
    L.append("    lv_obj_set_style_text_color(IC[k], rgb(col), 0);")
    L.append("    lv_obj_set_style_bg_color(LN[k], rgb(col), 0);")
    L.append("    lv_label_set_text(IC[k], ico);")
    L.append("    lv_obj_set_style_text_color(CAB[k - 12], rgb(col), 0);")
    L.append("    lv_label_set_text(CAB[k - 12], ico);")
    L.append("    lv_label_set_text(CAB_ST[k - 12], on ? \"已打开\" : \"已关闭\");")
    L.append("  }")
    L.append("")
    L.append("  // 4) 空调二级 4 房间：关=灰 / 制热=橙 / 制冷及其他=亮蓝")
    L.append("  for (int k = 18; k < 22; k++) {")
    L.append("    if (sig[k] == '-') continue;")
    L.append("    uint32_t col = 0x8AA6C8;")
    L.append("    if (sig[k] == 'H') col = 0xFFA726;")
    L.append("    else if (sig[k] == 'C' || sig[k] == 'A') col = 0x00B0FF;")
    L.append("    lv_obj_set_style_text_color(IC[k], rgb(col), 0);")
    L.append("    lv_obj_set_style_bg_color(LN[k], rgb(col), 0);")
    L.append("  }")
    L.append("")
    L.append("  // 5) 灯光三级 25 格：开=橙图标/线+黄名+橙边深橙底；关=灰图标/线+浅蓝名+蓝边深蓝底")
    L.append("  for (int k = 22; k < 47; k++) {")
    L.append("    if (sig[k] == '-') continue;")
    L.append("    bool on = (sig[k] == '1');")
    L.append("    int j = k - 22;")
    L.append("    uint32_t fc = on ? 0xFFA726 : 0x8AA6C8;")
    L.append("    lv_obj_set_style_text_color(IC[k], rgb(fc), 0);")
    L.append("    lv_obj_set_style_text_color(NM_LT[j], rgb(on ? 0xFFD54F : 0xD5E4F5), 0);")
    L.append("    lv_obj_set_style_bg_color(BTN_LT[j], rgb(on ? 0x33270F : 0x16345C), 0);")
    L.append("    lv_obj_set_style_border_color(BTN_LT[j], rgb(on ? 0xFFA726 : 0x2A5A8C), 0);")
    L.append("    lv_obj_set_style_bg_color(LN[k], rgb(fc), 0);")
    L.append("  }")
    L.append("")
    io.open(OUT, "w", encoding="utf-8").write("\n".join(L))
    print(f"OK: {OUT} ({len(L)} lines, IC/LN 47 + BTN_LT/NM_LT 25 + BTN_SC/CAB 6)")


if __name__ == "__main__":
    main()
