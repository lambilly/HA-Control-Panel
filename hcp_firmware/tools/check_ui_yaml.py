#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验 ui_ha_control_panel/*.yaml 的 LVGL 结构 + 主配置 !include 结构：

1. 每个 widget 必须是单 key 字典（- button: 下属性需缩进到子层）；
2. 每个 action 项必须是单 key 字典（- lvgl.label.update: 下 id/text 需缩进到子层）；
3. 主配置里以列表项形式 `- !include xxx.yaml` 引入的文件必须是映射（否则 list 套 list -> expected a dictionary）。

用法：python tools/check_ui_yaml.py [目录]
退出码 0 = 通过；1 = 有违规。
"""
import glob
import os
import re
import sys

import yaml


class _Loader(yaml.SafeLoader):
    pass


def _multi(loader, suffix, node):
    if isinstance(node, yaml.ScalarNode):
        return loader.construct_yaml_str(node)
    if isinstance(node, yaml.SequenceNode):
        return loader.construct_sequence(node)
    return loader.construct_mapping(node)


_Loader.add_multi_constructor("!", _multi)

ACTION_PREFIXES = (
    "lvgl.", "homeassistant.", "script.", "lambda", "if", "delay", "esphome.",
    "globals.", "logger.", "wait_until", "while", "return", "break",
)
ACTION_LINE_RE = re.compile(
    r"^-\s+(?:lambda|script\.[\w]+|homeassistant\.[\w]+|lvgl\.[\w]+|if|delay|"
    r"esphome\.[\w]+|globals\.[\w]+|logger\.[\w]+|wait_until|while|return|break)\s*:"
)
BLOCK_SCALAR_RE = re.compile(r"^(?:-\s+)?[\w.]+\s*:\s*[|>][-+]?\s*(?:#.*)?$")


def check_literal_boundaries(text):
    """发现被 lambda: |- 等块标量吞进的 YAML 动作行（编译时会变成非法 C++）。"""
    problems = []
    literal_indent = None
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        indent = len(line) - len(line.lstrip(" "))
        if literal_indent is not None:
            if stripped and indent > literal_indent and ACTION_LINE_RE.match(stripped):
                problems.append(f"第 {lineno} 行动作被块标量吞并: {stripped}")
            if stripped and indent <= literal_indent:
                literal_indent = None
        if stripped and BLOCK_SCALAR_RE.match(stripped):
            literal_indent = indent
    return problems


def check_file(path):
    return check_text(open(path, encoding="utf-8").read())


def check_text(text):
    problems = check_literal_boundaries(text)
    try:
        doc = yaml.load(text, Loader=_Loader)
    except Exception as exc:  # noqa: BLE001
        return [f"PARSE ERROR: {str(exc).splitlines()[0]}"]
    if doc is None:
        return problems

    def walk(node, where):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "widgets" and isinstance(value, list):
                    for idx, item in enumerate(value):
                        if isinstance(item, dict) and len(item) > 1:
                            problems.append(
                                f"{where}/widgets[{idx}] 多 key: {list(item.keys())}"
                            )
                walk(value, f"{where}/{key}")
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                if isinstance(item, dict):
                    actions = [
                        k for k in item
                        if isinstance(k, str) and k.startswith(ACTION_PREFIXES)
                    ]
                    legal = actions == ["if"] and set(item) <= {"if", "then", "else"}
                    if actions and len(item) > 1 and not legal:
                        problems.append(
                            f"{where}[{idx}] action 多 key: {list(item.keys())}"
                        )
                walk(item, f"{where}[{idx}]")

    walk(doc, "")
    return problems


def _make_inc_loader(base):
    class _IncLoader(yaml.SafeLoader):
        pass

    def _inc(loader, node):
        target = os.path.join(base, loader.construct_scalar(node))
        with open(target, encoding="utf-8") as fh:
            return yaml.load(fh, Loader=_make_inc_loader(os.path.dirname(target)))

    _IncLoader.add_constructor("!include", _inc)
    _IncLoader.add_multi_constructor("!", _multi)
    return _IncLoader


def check_includes(fw_dir):
    """主配置 !include 结构校验：列表项 include 的目标必须是映射，不能是列表。"""
    problems = []
    for name in ("ha-control-panel.yaml", "ha-control-panel-release.yaml"):
        path = os.path.join(fw_dir, name)
        if not os.path.exists(path):
            continue
        base = os.path.dirname(path)
        try:
            doc = yaml.load(open(path, encoding="utf-8").read(), Loader=_make_inc_loader(base))
        except Exception as exc:  # noqa: BLE001
            problems.append(f"{name} include 解析失败: {str(exc).splitlines()[0]}")
            continue
        for i, item in enumerate(doc.get("script", []) or []):
            if not isinstance(item, dict):
                problems.append(f"{name} script[{i}] 不是字典（检查 - !include 目标是否误写成列表）")
        for i, itv in enumerate(doc.get("interval", []) or []):
            for j, act in enumerate((itv or {}).get("then", []) or []):
                if not isinstance(act, dict):
                    problems.append(f"{name} interval[{i}].then[{j}] 不是字典")
    return problems


def main():
    fw_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join(fw_dir, "ui_ha_control_panel")
    files = sorted(glob.glob(os.path.join(target, "*.yaml")))
    total = 0
    for path in files:
        problems = check_file(path)
        if problems:
            print(f"[FAIL] {os.path.basename(path)}: {len(problems)} 处")
            for item in problems[:20]:
                print("   ", item)
            total += len(problems)
    for item in check_includes(fw_dir):
        print("[FAIL]", item)
        total += 1
    print("OK" if total == 0 else f"FAILED: {total} 处违规")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
