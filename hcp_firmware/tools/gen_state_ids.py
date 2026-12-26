#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HCP 状态联动配色：为需要动态变色的 LVGL 控件幂等补 id。

只给 HPH 明确有状态联动的控件加 id，不虚构/不改动排版与事件：
  - 灯光二级 6 房间 / 三级 25 灯格：装饰线 + 图标（三级另加卡片本身）
  - 窗帘二级 6 房间：装饰线 + 图标；三级 6 页大状态图标
  - 空调二级 4 房间：装饰线 + 图标
  - 场景页 6 键：卡片 + 装饰线 + 图标

命名：hcp_line_<slot> / hcp_icon_<slot> / hcp_btn_<slot> / hcp_cab_icon_<slot>
（同一 slot 在多个页面复用同一 id，因为同一时刻只显示一页。）

用法：python tools/gen_state_ids.py
"""
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI = os.path.join(ROOT, "ui_ha_control_panel")
FILES = ["page_light.yaml", "page_curtain.yaml", "page_climate.yaml", "page_scene.yaml"]

HEAD = re.compile(r"^(\s*)- (button|obj|label):(.*)$")
PAGE = re.compile(r"^    - id: (\w+)")
SLOT = re.compile(r'slot:\s*"(\d+)"')


def parse_nodes(lines):
    """把 YAML 行解析成节点列表：{start, end, indent, kind, page, slot, text_font, has_id, children}"""
    nodes = []
    cur_page = None
    for i, line in enumerate(lines):
        m = PAGE.match(line)
        if m:
            cur_page = m.group(1)
        m = HEAD.match(line)
        if m:
            nodes.append({
                "start": i, "end": i, "indent": len(m.group(1)),
                "kind": m.group(2), "page": cur_page, "slot": None,
                "text_font": None, "has_id": False, "parent": None,
            })
        elif nodes:
            n = nodes[-1]
            n["end"] = i
            if not line.strip() or line.lstrip().startswith("#"):
                pass
            elif SLOT.search(line) and n["slot"] is None:
                n["slot"] = SLOT.search(line).group(1)
            elif re.match(r"^\s+text_font:\s*(\S+)", line):
                n["text_font"] = re.match(r"^\s+text_font:\s*(\S+)", line).group(1)
            elif re.match(r"^\s+id:\s*\S+", line):
                n["has_id"] = True

    # 建立父子关系：最近的缩进更浅节点（且中间没有更浅的页面节点）
    stack = []
    for n in nodes:
        while stack and stack[-1]["indent"] >= n["indent"]:
            stack.pop()
        n["parent"] = stack[-1] if stack else None
        stack.append(n)
    return nodes


def infer_slots(nodes, lines):
    """二级页房间按钮无 slot 字段：按房间按钮出现顺序推导（与 include/hcp_config.h 一致）"""
    for page, base in [("light_page", 6), ("curtain_page", 12), ("climate_page", 18)]:
        seq = 0
        for n in nodes:
            if n["page"] == page and n["kind"] == "button" and n["indent"] == 8:
                has_obj = any(c["parent"] is n and c["kind"] == "obj" for c in nodes)
                if has_obj:
                    n["slot"] = str(base + seq)
                    seq += 1
    # 窗帘三级页大状态 obj：按 cab_N_page 推导 slot=12+N
    for n in nodes:
        if n["page"] and n["page"].startswith("cab_") and n["kind"] == "obj" and n["indent"] == 8:
            if any(c["parent"] is n and c["text_font"] == "mdi_icons_120" for c in nodes):
                n["slot"] = str(12 + int(n["page"].split("_")[1]))


def decide(nodes, lines):
    """返回 [(line_index, id_string), ...]，按目标控件决定需补的 id"""
    inserts = []
    for n in nodes:
        p = n["page"] or ""
        parent = n["parent"]
        btn = n if n["kind"] == "button" else (parent if parent and parent["kind"] == "button" else None)
        slot = n["slot"] or (parent["slot"] if parent else None) or (btn["slot"] if btn else None)
        if slot is None:
            continue

        def add(target, new_id):
            if not target["has_id"]:
                # "- obj:" 的 indent 含 "- " 两字符，属性需再缩进 4 空格对齐
                inserts.append((target["start"] + 1, " " * (target["indent"] + 4) + f"id: {new_id}"))
                target["has_id"] = True

        # 1) 灯光二级 6 房间（slot 6..11）
        if p == "light_page" and 6 <= int(slot) <= 11:
            if n["kind"] == "obj" and parent and parent["kind"] == "button":
                add(n, f"hcp_line_{slot}")
            elif n["kind"] == "label" and n["text_font"] and n["text_font"].startswith("mdi_icons"):
                add(n, f"hcp_icon_{slot}")
        # 2) 灯光三级 25 灯格（slot 22..46）
        elif p.startswith("light_") and p != "light_page" and 22 <= int(slot) <= 46:
            if n["kind"] == "button":
                add(n, f"hcp_btn_{slot}")
            elif n["kind"] == "obj" and parent and parent["kind"] == "button":
                add(n, f"hcp_line_{slot}")
            elif n["kind"] == "label" and n["text_font"] and n["text_font"].startswith("mdi_icons"):
                add(n, f"hcp_icon_{slot}")
        # 3) 窗帘二级 6 房间（slot 12..17）
        elif p == "curtain_page" and 12 <= int(slot) <= 17:
            if n["kind"] == "obj" and parent and parent["kind"] == "button":
                add(n, f"hcp_line_{slot}")
            elif n["kind"] == "label" and n["text_font"] and n["text_font"].startswith("mdi_icons"):
                add(n, f"hcp_icon_{slot}")
        # 4) 窗帘三级 6 页：大状态图标（缩进 8 的 obj 内 mdi_icons_120 图标）
        elif p.startswith("cab_") and 12 <= int(slot) <= 17:
            if (n["kind"] == "label" and n["text_font"] == "mdi_icons_120"
                    and parent and parent["kind"] == "obj" and parent["indent"] == 8):
                add(n, f"hcp_cab_icon_{slot}")
        # 5) 空调二级 4 房间（slot 18..21）
        elif p == "climate_page" and 18 <= int(slot) <= 21:
            if n["kind"] == "obj" and parent and parent["kind"] == "button":
                add(n, f"hcp_line_{slot}")
            elif n["kind"] == "label" and n["text_font"] and n["text_font"].startswith("mdi_icons"):
                add(n, f"hcp_icon_{slot}")
        # 6) 场景页 6 键（slot 0..5）
        elif p == "scene_page" and 0 <= int(slot) <= 5:
            if n["kind"] == "button" and n["indent"] == 8:
                add(n, f"hcp_btn_{slot}")
            elif n["kind"] == "obj" and parent and parent["kind"] == "button":
                add(n, f"hcp_line_{slot}")
            elif n["kind"] == "label" and n["text_font"] and n["text_font"].startswith("mdi_icons"):
                add(n, f"hcp_icon_{slot}")
    return inserts


def main():
    total = 0
    for fn in FILES:
        path = os.path.join(UI, fn)
        lines = io.open(path, encoding="utf-8").read().splitlines()
        nodes = parse_nodes(lines)
        infer_slots(nodes, lines)
        inserts = decide(nodes, lines)
        for idx, text in sorted(inserts, reverse=True):
            lines.insert(idx, text)
        io.open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"OK: {fn} +{len(inserts)} ids")
        total += len(inserts)
    print("TOTAL +", total)


if __name__ == "__main__":
    main()
