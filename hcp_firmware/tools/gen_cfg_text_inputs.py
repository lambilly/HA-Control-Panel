#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HCP 方案 A：从 ha/hcp_input_text.yaml 的 98 个 (slug, 默认值) 生成固件侧
两个文件（主配置用 !include 引入，避免手写 98 项）：

  1) ui_ha_control_panel/cfg_text_inputs.yaml  —— text: 段的完整内容（Room Name + 98 本机配置实体）
  2) ui_ha_control_panel/cfg_boot_sync.yaml    —— on_boot 用的一条 lambda action，
     把开机已恢复的本机配置 text.state 同步回运行时 cfg 数组

机制（A 档 / 每台独立）：
  - ★ ESPHome 没有 text_input 组件！正确的是 text 平台（platform: template），
    HA 侧实体前缀是 text.*（不是 text_input.*）。
  - 固件暴露 98 个本机 text 实体，entity_id 自动带 MAC 后缀 → 每台面板天然隔离。
  - HA 按设备名把该面板 49 组 name/entity 下发到对应 text；on_value 写 cfg 数组 + 标脏重绘。
  - restore_value: true → 配置存本机 NVS，重启不丢、不依赖 HA 在线。
  - text.state 是真相源（含"留空=未绑定"）；开机 sync 把 state 灌回数组。

用法：python tools/gen_cfg_text_inputs.py
"""
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "ha", "hcp_input_text.yaml")
OUT_INPUTS = os.path.join(ROOT, "ui_ha_control_panel", "cfg_text_inputs.yaml")
OUT_SYNC = os.path.join(ROOT, "ui_ha_control_panel", "cfg_boot_sync.yaml")


def parse():
    text = io.open(SRC, encoding="utf-8").read()
    items = re.findall(
        r'^  hcp_(\w+):\s*\n    name: "([^"]*)"\s*\n    initial: "([^"]*)"',
        text, re.M)
    return items  # [(slug, label, initial), ...] 共 98，顺序 = 槽位顺序


def check(items):
    assert len(items) == 98, f"期望 98 个 input_text，实际 {len(items)}"
    for i in range(0, 98, 2):
        sn, se = items[i][0], items[i + 1][0]
        assert sn.endswith("_name") and se.endswith("_entity"), f"第{i}对顺序异常: {sn}/{se}"
        assert sn[:-5] == se[:-7], f"第{i}对 slug 不匹配: {sn}/{se}"


def gen_inputs(items):
    L = [
        "# HCP 方案 A — 本机配置实体（自动生成，勿手改）",
        "# 生成源：ha/hcp_input_text.yaml · 脚本：tools/gen_cfg_text_inputs.py",
        "# ★ ESPHome 无 text_input 组件；用 text 平台（template）。",
        "# 98 个本机 text 实体，entity_id 带 MAC 后缀 → 四台面板天然隔离。",
        "# HA 按设备名下发到对应 text；on_value → cfg 数组 + 标脏重绘；",
        "# restore_value: true → 配置存本机 NVS，重启不丢。",
        "",
        "# 屏幕端中文房间名（本机 preferences）",
        '  - platform: template',
        '    name: "Room Name"',
        '    id: hcp_room_name_input',
        '    icon: mdi:tag',
        '    entity_category: config',
        '    mode: text',
        '    optimistic: true',
        '    restore_value: true',
        '    initial_value: "HA控制面板"',
        '    set_action:',
        '      - lambda: id(hcp_room_name) = x;',
        '',
        "# ---- 显示名（49）----",
    ]
    for i in range(0, 98, 2):
        slug, label, default = items[i]
        slot = i // 2
        L += [
            '  - platform: template',
            f'    name: "cfg_{slug}"',
            f'    id: cfg_ti_{slug}',
            '    entity_category: config',
            '    mode: text',
            '    optimistic: true',
            '    restore_value: true',
            f'    initial_value: "{default}"',
            '    set_action:',
            '      - lambda: |-',
            f'          if (id(cfg_names).size() > {slot}) id(cfg_names)[{slot}] = x;',
            '          id(hcp_cfg_dirty) = true;',
            '',
        ]
    L.append("# ---- 关联实体（49）----")
    for i in range(1, 98, 2):
        slug, label, default = items[i]
        slot = i // 2
        L += [
            '  - platform: template',
            f'    name: "cfg_{slug}"',
            f'    id: cfg_ti_{slug}',
            '    entity_category: config',
            '    mode: text',
            '    optimistic: true',
            '    restore_value: true',
            f'    initial_value: "{default}"',
            '    set_action:',
            '      - lambda: |-',
            f'          if (id(cfg_entities).size() > {slot}) id(cfg_entities)[{slot}] = x;',
            '          id(hcp_cfg_dirty) = true;',
            '',
        ]
    # 49 槽位 HA 实体状态串（HA 侧 hcp_state_push 下发，驱动 HPH 全套状态联动配色）
    L += [
        "# ---- 49 槽位 HA 实体状态串（HA 侧 hcp_state_push 下发，驱动 HPH 全套状态联动配色）----",
        "  - platform: template",
        '    name: "cfg_states"',
        "    id: cfg_ti_states",
        "    entity_category: config",
        "    mode: text",
        "    optimistic: true",
        "    restore_value: false",
        '    initial_value: "---------------------------------"',
        "    set_action:",
        "      - lambda: |-",
        "          id(hcp_cfg_states) = x;",
        "          id(hcp_state_dirty) = true;",
        "",
    ]
    # 首页顶栏天气（HA 侧 hcp_state_push 下发 "<cond>|<temp>"，如 sunny|18）
    L += [
        "# ---- 首页顶栏天气（HA 侧 hcp_state_push 下发 \"<cond>|<temp>\"）----",
        "  - platform: template",
        '    name: "cfg_weather"',
        "    id: cfg_ti_weather",
        "    entity_category: config",
        "    mode: text",
        "    optimistic: true",
        "    restore_value: false",
        '    initial_value: "sunny|--"',
        "    set_action:",
        "      - lambda: |-",
        "          id(hcp_cfg_weather) = x;",
        "",
    ]
    io.open(OUT_INPUTS, "w", encoding="utf-8").write("\n".join(L) + "\n")


def gen_sync(items):
    L = [
        "lambda: |-",
        "  // 开机把已恢复的本机配置 text.state 同步回运行时数组。",
        "  // text.state 是真相源（含留空=未绑定），保证重启后配置不丢。",
        "  if (id(cfg_names).size() < 49) id(cfg_names).resize(49);",
        "  if (id(cfg_entities).size() < 49) id(cfg_entities).resize(49);",
    ]
    for i in range(0, 98, 2):
        slug = items[i][0]
        L.append(f'  id(cfg_names)[{i//2}] = id(cfg_ti_{slug}).state;')
    for i in range(1, 98, 2):
        slug = items[i][0]
        L.append(f'  id(cfg_entities)[{i//2}] = id(cfg_ti_{slug}).state;')
    L.append("  id(hcp_cfg_dirty) = true;")
    io.open(OUT_SYNC, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main():
    items = parse()
    check(items)
    gen_inputs(items)
    gen_sync(items)
    print(f"OK: {OUT_INPUTS} (Room Name + 98)")
    print(f"OK: {OUT_SYNC} (49 name + 49 entity sync)")


if __name__ == "__main__":
    main()
