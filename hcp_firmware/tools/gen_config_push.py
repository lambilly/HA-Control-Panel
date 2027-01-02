#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HCP 面板配置下发 — 生成 HA 侧「按设备下发配置」自动化 (ha/hcp_config_push.yaml)。

★ 2026-12-22 新方案（单通道 API action）：
  - 固件不再暴露 98 个 cfg_* text 实体；只在 api.actions 暴露一个
    `set_panel_config(payload: string)`（见 ha-control-panel.yaml）。
  - 本自动化在 variables 里放 4 台面板各自 51 组配置（每台独立，出厂默认=参考工程值）。
  - 触发：HA 启动 / 面板上线（cfg_states 从 unavailable 恢复 + hcp_panel_online 事件）/ 手动；
    把整台配置打包成一条字符串 payload（"v1|名|实体;名|实体;..."）调用
    esphome.ha_control_panel_<mac>_set_panel_config 一次下发。
  - 固件解析进 cfg_names/cfg_entities，并分块存本机 NVS；下次开机自动读回，HA 不在线也能显示。
  - 改某台面板：改该文件里对应设备的一组值，重载自动化即生效，不刷固件。

四台用 token 占位 MAC 后缀（a1b2c3 等），部署时替换成实际设备 MAC 后 6 位。
用法：python tools/gen_config_push.py
"""
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "ha", "hcp_input_text.yaml")
OUT = os.path.join(ROOT, "ha", "hcp_config_push.yaml")

# 四台面板：房间名 -> MAC 后 6 位
#   客厅已接入真机 a93720；其余三台仍是占位，接入真机后把占位改成实际 MAC
#   （HA → 设置 → 应用 → ESPHome → 设备 → 设备名后缀），并把它的
#   sensor.ha_control_panel_<mac>_wifi_rssi 加进下方 ONLINE_TRIGGER_MACS。
PANELS = [
    ("客厅", "a93720"),
    ("主卧", "b2c3d4"),
    ("次卧", "c3d4e5"),
    ("书房", "d4e5f6"),
]

# 已接入真机、可用于"上线补发"触发的 MAC（占位 MAC 没有实体，不能进触发器，否则 HA 标未知实体）
ONLINE_TRIGGER_MACS = ["a93720"]


def pairs():
    t = io.open(SRC, encoding="utf-8").read()
    items = re.findall(
        r'^  hcp_(\w+):\s*\n    name: "([^"]*)"\s*\n    initial: "([^"]*)"',
        t, re.M)
    assert len(items) == 102, f"期望 102，实际 {len(items)}"
    out = []
    for i in range(0, 102, 2):
        sn, _, nv = items[i]
        se, _, ev = items[i + 1]
        assert sn[:-5] == se[:-7]
        out.append((sn[:-5], nv, ev))
    return out


def q(s):
    # YAML 双引号安全：转义反斜杠和双引号
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def main():
    P = pairs()
    L = [
        "# ==========================================================",
        "# HCP 面板配置下发 — 单通道 API action（自动生成，勿手改生成区）",
        "#   部署：把本文件放进 HA 的 automations/ 目录",
        "#         configuration.yaml: automation: !include_dir_merge_list automations/",
        "#   生成源：ha/hcp_input_text.yaml · 脚本：tools/gen_config_push.py",
        "#",
        "#   ★ 2026-12-22 新方案：固件侧不再有 98 个 cfg_* text 实体，只暴露一个",
        "#     api action `set_panel_config`（payload: string）。本自动化把整台 51 键",
        "#     配置打包成一条 payload（v1|名|实体;名|实体;...）调一次 action 下发；",
        "#     面板解析进内存并分块存本机 NVS，下次开机自动读回。",
        "#   ★ 每台面板独立的 51 组配置在 variables.panels 里，按 MAC 后缀区分。",
        "#   ★ 客厅已用真机 MAC a93720；其余占位 MAC 接入真机后替换（见脚本 PANELS/ONLINE_TRIGGER_MACS）",
        "#     （HA → 设置 → 应用 → ESPHome → 设备 → 选项里看 device_name 后缀）。",
        "#     对应 action 服务名：esphome.ha_control_panel_<mac>_set_panel_config",
        "#   ★ 改某台面板：只改那台 <mac> 下的 name/entity，重载自动化即生效，不刷机。",
        "#   ★ entity 留空 \"\" = 该键未绑定 → 屏幕显示虚线格；name 留空 = 用固件默认名。",
        "#   ★ 实体下发后按 domain 分派服务由 hcp_scene_dispatch.yaml / 页面逻辑处理。",
        "# ==========================================================",
        "automation:",
        "  - id: hcp_config_push",
        '    alias: "HCP: 按设备下发面板配置（API action）"',
        '    description: "把每台面板 51 键配置打包成一条 payload，调用 esphome.<设备>_set_panel_config 下发（面板存本机 NVS）"',
        "    mode: restart",
        "    triggers:",
        "      - trigger: homeassistant",
        "        event: start",
        "      - trigger: state",
        "        entity_id:   # 面板上线（WiFi 传感器从 unavailable 恢复）后补发配置；新面板接入后把它的 sensor.ha_control_panel_<mac>_wifi_rssi 加到这里",
    ]
    for mac in ONLINE_TRIGGER_MACS:
        L.append(f"          - sensor.ha_control_panel_{mac}_wifi_rssi")
    L += [
        "        from: unavailable",
        "      - trigger: event",
        "        event_type: esphome.hcp_panel_online   # 面板上线时由固件 on_boot 发出（可能早于 API 连接，作为补充）",
        "      - trigger: event",
        "        event_type: hcp_config_push_now  # 手动/外部触发",
        "    variables:",
        "      panels:",
    ]
    for room, mac in PANELS:
        L += [
            f"        {mac}:   # {room}",
            "          - [slug, name, entity]   # 表头（下面每组一行）",
        ]
        for base, name, ent in P:
            L.append(f"          - [{base}, {q(name)}, {q(ent)}]")
        L.append("")
    L += [
        "    actions:",
        "      # 只给当前在线（sensor.ha_control_panel_<mac>_wifi_rssi 非 unavailable/unknown）且已在 panels 里配置过的面板下发",
        "      - variables:",
        "          online_panels: >-",
        "            {% set ns = namespace(m=[]) %}",
        "            {% for e in states.sensor | map(attribute='entity_id') | select('search', '^sensor\\.ha_control_panel_[0-9a-f]{6}_wifi_rssi$') | list %}",
        "              {% if not is_state(e, 'unavailable') and not is_state(e, 'unknown') %}",
        "                {% set ns.m = ns.m + [e.split('_')[-2]] %}",
        "              {% endif %}",
        "            {% endfor %}",
        "            {{ ns.m }}",
        "      - repeat:",
        '          for_each: "{{ online_panels }}"',
        "          sequence:",
        "            - condition: template",
        '              value_template: "{{ repeat.item in panels }}"',
        '            - action: "esphome.ha_control_panel_{{ repeat.item }}_set_panel_config"',
        "              data:",
        "                payload: >-",
        "                  {% set ns = namespace(p=[]) %}{% for s, n, e in panels[repeat.item][1:] %}{% set ns.p = ns.p + [n ~ '|' ~ e] %}{% endfor %}v1|{{ ns.p | join(';') }}",
    ]
    io.open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
    print(f"OK: {OUT} ({len(PANELS)} panels x {len(P)} keys, action 单通道)")


if __name__ == "__main__":
    main()
