#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HCP 发行版固件生成器
=====================================================================
从自用主配置 ha-control-panel.yaml 派生一份「发行版」配置，供对外
发布、终端用户刷机使用。自用的那份一字不动。

两份配置的关系：
  - 页面 / LVGL / 槽位 / 背景 / 本机设置 / 全部 API action 等全部复用同样的
    ui_ha_control_panel/*.yaml、include/*.h → 改 UI 只改自用版，重跑本脚本，
    发行版自动同步，不会漂移。
  - 只在「连接层 / 凭证层 / 首次接入引导」做差异化（下方精确替换）：
      1) 去掉全部 !secret（api key / ota key / wifi / ap 密码）
      2) api 不预置 key   → HA 采用设备时自动生成并下发，每台独立
      3) ota 不预置 key   → 用户采用到自己的 ESPHome 后重编译写入自己的 key
      4) wifi 不预置凭证  → 出厂开机进 AP + captive portal + 蓝牙 Improv 配网
      5) web_server 开启（固定密码 admin/hcp12345）→ 引导页显示设备 IP 供浏览器访问
      6) 加 project 元数据 → HA 识别（dashboard_import 留注释模板，发布到自己的 GitHub 仓库后再启用）
      7) 加 improv_ble / improv_serial 蓝牙配网 + factory_reset 恢复出厂按钮
      8) 首次接入引导：page_provision 引导页 + hcp_adopted 标志 +
         on_boot 未 adopt 显示引导页 + api.on_client_synced(仅 HA) 首次 adopt 切首页 +
         wifi.on_connect 刷新引导页 IP（通信仍走 Native API，不照搬 AVATTO 的 REST）
  - ★ 2026-12-23：ESPHome 侧已零配置 text 实体。49 键配置/状态/天气/空调详情
    全部走 Native API action（set_panel_config / set_panel_states /
    set_panel_weather / set_panel_climate），NVS 持久化 + HA 按设备下发。

输出：
  ha-control-panel-release.yaml        发行版主配置

用法：python tools/gen_release_firmware.py
"""
import io, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "ha-control-panel.yaml")
OUT = os.path.join(ROOT, "ha-control-panel-release.yaml")


def must_replace(text, old, new, label):
    if old not in text:
        print(f"FAIL: 找不到待替换段 [{label}]，源配置可能已改动", file=sys.stderr)
        sys.exit(1)
    if text.count(old) != 1:
        print(f"FAIL: 待替换段 [{label}] 出现 {text.count(old)} 次，不唯一", file=sys.stderr)
        sys.exit(1)
    return text.replace(old, new, 1)


def main():
    text = io.open(SRC, encoding="utf-8").read()

    # ---- 1) 头部注释：加发行版标识 ----
    banner = (
        "# ==========================================================\n"
        "# HCP 发行版固件（GENERATED — 勿手改，改自用版后重跑本脚本）\n"
        "#   来源：ha-control-panel.yaml · 生成：tools/gen_release_firmware.py\n"
        "#   面向终端用户：出厂无凭证、无 key；配网 → HA 采用 → 后台配置下发。\n"
        "#   详见 release/README.md\n"
        "# ==========================================================\n"
    )
    text = banner + text

    # ---- 1b) packages 加首次接入引导页（仅发行版；自用版不加载）----
    old = "  page_settings: !include ui_ha_control_panel/page_settings.yaml\n"
    new = old + "  page_provision: !include ui_ha_control_panel/page_provision.yaml\n"
    text = must_replace(text, old, new, "page_provision include")

    # ---- 2) esphome 块：加 project + dashboard_import 元数据 ----
    old = ("  name_add_mac_suffix: true     # 一份固件刷多台：自动加 -xxxxxx（MAC 后 3 字节）区分\n")
    new = (old
           + "  project:\n"
           + "    name: \"hcp.hcp86\"\n"
           + "    version: \"1.0.0\"\n")
    text = must_replace(text, old, new, "project 元数据")

    # ---- 3) api：去掉预置 key（HA 采用时自动生成下发）----
    old = ("api:\n"
           "  encryption:\n"
           "    key: !secret api_key\n"
           "  reboot_timeout: 0s\n")
    new = ("api:\n"
           "  # 发行版：不预置 key。HA 采用设备时自动生成并下发，每台独立，存设备 NVS。\n"
           "  reboot_timeout: 0s\n")
    text = must_replace(text, old, new, "api key")

    # ---- 3a) api.on_client_synced：合并「首次 adopt」与「开机加载页」为单一块 ----
    #   YAML 同一层不允许重复 on_client_synced 键；首次 adopt 分支先把 hcp_boot_loading
    #   置 false，避免紧随其后的 1.2s 加载页分支重复切页。
    old = ("  # 开机加载页：HA 已订阅并就绪后，至少展示 1.2s 加载动画再切首页\n"
           "  on_client_synced:\n"
           "    - if:\n"
           "        condition:\n"
           "          lambda: 'return client_info.starts_with(\"Home Assistant\") && id(hcp_boot_loading);'\n"
           "        then:\n"
           "          - delay: 1.2s\n"
           "          - if:\n"
           "              condition:\n"
           "                lambda: 'return id(hcp_boot_loading);'\n"
           "              then:\n"
           "                - lambda: 'id(hcp_boot_loading) = false;'\n"
           "                - lvgl.page.show: home_page\n")
    new = ("  # 首次接入 + 开机加载页：用 client_info 过滤，仅 HA 客户端触发；\n"
           "  # 未 adopt 先记住状态、切首页、重发上线事件触发配置下发；\n"
           "  # 已 adopt 且仍在加载页时，至少展示 1.2s 加载动画再切首页。\n"
           "  on_client_synced:\n"
           "    - if:\n"
           "        condition:\n"
           "          lambda: 'return !id(hcp_adopted) && client_info.starts_with(\"Home Assistant\");'\n"
           "        then:\n"
           "          - lambda: 'id(hcp_adopted) = true; id(hcp_boot_loading) = false;'\n"
           "          - lvgl.page.show: home_page\n"
           "          - homeassistant.event:\n"
           "              event: esphome.hcp_panel_online\n"
           "    - if:\n"
           "        condition:\n"
           "          lambda: 'return client_info.starts_with(\"Home Assistant\") && id(hcp_boot_loading);'\n"
           "        then:\n"
           "          - delay: 1.2s\n"
           "          - if:\n"
           "              condition:\n"
           "                lambda: 'return id(hcp_boot_loading);'\n"
           "              then:\n"
           "                - lambda: 'id(hcp_boot_loading) = false;'\n"
           "                - lvgl.page.show: home_page\n")
    text = must_replace(text, old, new, "api.on_client_synced 合并首次 adopt 与加载页")

    # ---- 3b) globals 加首次接入标志 hcp_adopted ----
    old = ("  - id: hcp_cfg_dirty\n"
           "    type: bool\n"
           "    restore_value: false\n"
           "    initial_value: 'true'   # 上电先按配置重绘一次\n")
    new = (old
           + "  # 发行版：是否已被 HA 采用（true=不再显示首次接入引导页，存 NVS）\n"
           + "  - id: hcp_adopted\n"
           + "    type: bool\n"
           + "    restore_value: true\n"
           + "    initial_value: 'false'\n")
    text = must_replace(text, old, new, "hcp_adopted global")

    # ---- 4) ota：去掉预置 key ----
    old = ("ota:\n"
           "  - platform: esphome\n"
           "    encryption:\n"
           "      key: !secret api_key\n")
    new = ("ota:\n"
           "  - platform: esphome\n"
           "    # 发行版：不预置 OTA password/key；用户采用设备后用自己的配置重编译写入。\n")
    text = must_replace(text, old, new, "ota key")

    # ---- 5) wifi + captive portal + web_server：改配网、去凭证 ----
    old = ("wifi:\n"
           "  ssid: !secret wifi_ssid\n"
           "  password: !secret wifi_password\n"
           "  # 2026-12-21：三色条 TEST 证明底层 RGB 时序/PSRAM/帧缓冲/通道全干净、静止不跳；\n"
           "  # 整屏上下漂只来自上层负载。light 省电使 WiFi modem 周期性休眠唤醒，瞬间抢占\n"
           "  # PSRAM 带宽卡住 RGB DMA 扫描 → 整屏漂移（乐鑫官方 FAQ：ESP32-S3 RGB 屏头号现场故障）。\n"
           "  # 改 none 让 WiFi 常驻不休眠，把带宽稳定让给 RGB 扫描；面板常插电，功耗无所谓。\n"
           "  power_save_mode: none\n"
           "  ap:\n"
           "    ssid: \"HCP Fallback\"\n"
           "    password: !secret ap_password\n"
           "\n"
           "captive_portal:\n")
    new = ("wifi:\n"
           "  # 发行版：出厂无凭证。首次开机进 AP，手机/浏览器连热点后填自家 WiFi，\n"
           "  # 凭证存设备 NVS；也可用蓝牙 Improv 配网。\n"
           "  power_save_mode: none\n"
           "  ap:\n"
           "    ssid: \"HCP Setup\"\n"
           "    password: \"hcp12345\"   # 配网热点固定密码，用户照说明连接\n"
           "\n"
           "captive_portal:\n"
           "\n"
           "# 蓝牙配网（新版 ESPHome 组件名 improv_ble；esp-idf 框架，板级已确认支持）\n"
           "improv_ble:\n"
           "  authorizer: none\n"
           "improv_serial:\n"
           "\n"
           "# 发行版：开启 web_server（固定密码），供首次接入时用浏览器访问设备 IP 查看/配置。\n"
           "# 自用版已关闭 web_server 给 RGB 补数让出余量；出厂无 key 场景需要网页引导。\n"
           "web_server:\n"
           "  port: 80\n"
           "  version: 3\n"
           "  auth:\n"
           "    type: digest\n"
           "    username: admin\n"
           "    password: hcp12345\n"
           "\n"
           "# dashboard_import：ESPHome Dashboard 可直接从本仓库导入发行版配置\n"
           "#   package_import_url 格式 github://owner/repo/path.yaml@ref\n"
           "dashboard_import:\n"
           "  package_import_url: github://lambilly/HA-Control-Panel/hcp_firmware/ha-control-panel-release.yaml@main\n"
           "  import_full_config: false\n")
    text = must_replace(text, old, new, "wifi/配网")

    # ---- 5b) on_boot：按 adopt 状态选择开机加载页 / 首次接入引导页 ----
    old = ("      - script.execute: hcp_apply_theme\n"
           "      - script.execute: hcp_apply_wallpaper\n"
           "      # 先显示开机加载页，再开背光，保证亮屏第一帧就是 \"Connecting to Home Assistant...\"（HA 就绪后切首页）\n"
           "      - lvgl.page.show: boot_page\n")
    new = ("      - script.execute: hcp_apply_theme\n"
           "      - script.execute: hcp_apply_wallpaper\n"
           "      # 发行版：已 adopt → 先显示开机加载页（等 HA 就绪切首页）；未 adopt → 首次接入引导页\n"
           "      - if:\n"
           "          condition:\n"
           "            lambda: return id(hcp_adopted);\n"
           "          then:\n"
           "            - lvgl.page.show: boot_page\n"
           "          else:\n"
           "            - lvgl.page.show: provision_page\n")
    text = must_replace(text, old, new, "on_boot 引导页判断")

    # ---- 6) button 段：加恢复出厂按钮（插在 sensor: 前）----
    old = "\nsensor:\n  - platform: uptime\n"
    new = ("\n  # 恢复出厂：清空 NVS（WiFi 凭证 + 运行时配置），重启回到配网模式\n"
           "  - platform: factory_reset\n"
           "    name: \"Factory Reset\"\n"
           "    icon: mdi:restore\n"
           "    entity_category: config\n"
           "\n"
           "sensor:\n  - platform: uptime\n")
    text = must_replace(text, old, new, "factory_reset 按钮")

    # ---- 7) 校验：发行版不得残留 !secret ----
    leftovers = [ln for ln in text.splitlines() if "!secret" in ln]
    if leftovers:
        print("FAIL: 发行版仍有 !secret 残留：\n" + "\n".join(leftovers), file=sys.stderr)
        sys.exit(1)

    io.open(OUT, "w", encoding="utf-8", newline="\n").write(text)
    print(f"OK: {OUT} (无 !secret / 配网 / factory_reset / 零配置 text 实体 / 全 API action)")


if __name__ == "__main__":
    main()
