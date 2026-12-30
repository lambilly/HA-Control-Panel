#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HCP 发行版固件生成器
=====================================================================
从自用主配置 ha-control-panel.yaml 派生一份「发行版」配置，供对外
发布、终端用户刷机使用。

2026-12-29 起自用版与发行版的连接层已完全一致（都不预置 !secret /
WiFi 凭证 / API key，都带 AP 配网 + Improv 蓝牙配网 + 首次接入引导页 +
Factory Reset 按钮），自用版那份一字不动，派生只加「发行版标记」：
  1) 头部加 GENERATED 说明
  2) esphome.project 元数据（hcp.hcp86）→ HA 识别
  3) dashboard_import 指向本仓库 main 分支，ESPHome Dashboard 可一键导入

输出：
  ha-control-panel-release.yaml        发行版主配置

用法：python tools/gen_release_firmware.py
"""
import io
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "ha-control-panel.yaml")
OUT = os.path.join(ROOT, "ha-control-panel-release.yaml")

BANNER = (
    "# ==========================================================\n"
    "# HCP 发行版固件（GENERATED — 勿手改，改自用版后重跑本脚本）\n"
    "#   来源：ha-control-panel.yaml · 生成：tools/gen_release_firmware.py\n"
    "#   面向终端用户：出厂无凭证、无 key；配网 → HA 采用 → 后台配置下发。\n"
    "#   详见 release/README.md\n"
    "# ==========================================================\n"
)

PROJECT_BLOCK = (
    "  project:\n"
    "    name: \"hcp.hcp86\"\n"
    "    version: \"1.0.0\"\n"
)

DASHBOARD_IMPORT_BLOCK = (
    "\n# dashboard_import：ESPHome Dashboard 可直接从本仓库导入发行版配置\n"
    "#   package_import_url 格式 github://owner/repo/path.yaml@ref（本仓库源码在 hcp_firmware/ 子目录）\n"
    "dashboard_import:\n"
    "  package_import_url: github://lambilly/HA-Control-Panel/hcp_firmware/ha-control-panel-release.yaml@main\n"
    "  import_full_config: false\n"
)

ANCHOR = "  name_add_mac_suffix: true     # 一份固件刷多台：自动加 -xxxxxx（MAC 后 3 字节）区分\n"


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

    # ---- 1) esphome 块：加 project 元数据 ----
    text = must_replace(text, ANCHOR, ANCHOR + PROJECT_BLOCK, "project 元数据")

    # ---- 2) 末尾追加 dashboard_import ----
    text = text.rstrip("\n") + "\n" + DASHBOARD_IMPORT_BLOCK

    # ---- 3) 头部加发行版标记 ----
    text = BANNER + text

    # ---- 4) 校验：发行版不得残留 !secret；引导页 / 恢复出厂 / 蓝牙配网必须在 ----
    leftovers = [ln for ln in text.splitlines() if "!secret" in ln]
    if leftovers:
        print("FAIL: 发行版仍有 !secret 残留：\n" + "\n".join(leftovers), file=sys.stderr)
        sys.exit(1)
    for need, label in (
        ("page_provision: !include ui_ha_control_panel/page_provision.yaml", "首次接入引导页 include"),
        ("platform: factory_reset", "Factory Reset 按钮"),
        ("improv_ble:", "Improv BLE 配网"),
    ):
        if need not in text:
            print(f"FAIL: 发行版缺少 [{label}]（{need}）", file=sys.stderr)
            sys.exit(1)

    io.open(OUT, "w", encoding="utf-8", newline="\n").write(text)
    print(f"OK: {OUT} (无 !secret / 引导页 / Factory Reset / Improv / dashboard_import)")


if __name__ == "__main__":
    main()
