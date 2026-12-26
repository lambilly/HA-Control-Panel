#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成/校验 include/hcp_lunar.h 的农历编码表（2020-2055）。

用法（在 hcp_firmware 目录下）：
    python tools/gen_lunar_table.py          # 重新生成表并逐日校验，写回 hcp_lunar.h
    python tools/gen_lunar_table.py --check  # 只按头文件现有表校验 2024-2028，不写入

依赖：pip install lunardate（仅开发机用，面板固件不依赖它，纯查表）。
"""
import argparse
import datetime
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEADER = os.path.join(ROOT, "include", "hcp_lunar.h")
Y0, Y1 = 2020, 2055


def build_table():
    from lunardate import LunarDate
    infos = []
    for y in range(Y0, Y1 + 1):
        start = LunarDate(y, 1, 1).to_solar_date()
        end = LunarDate(y + 1, 1, 1).to_solar_date()
        d, months = start, []
        while d < end:
            ld = LunarDate.from_solar_date(d.year, d.month, d.day)
            key = (ld.month, ld.isLeapMonth)
            if not months or months[-1][0] != key:
                months.append([key, 0])
            months[-1][1] += 1
            d += datetime.timedelta(days=1)
        leap = bits = leap_days = 0
        for (m, is_leap), ln in months:
            if is_leap:
                leap, leap_days = m, ln
            elif ln == 30:
                bits |= 0x10000 >> m
        infos.append(bits | (0x10000 if leap_days == 30 else 0) | leap)
    return infos


def check(table):
    from lunardate import LunarDate

    def year_days(info):
        s = sum(30 if (info & (0x10000 >> m)) else 29 for m in range(1, 13))
        return s + ((30 if (info & 0x10000) else 29) if info & 0xF else 0)

    def conv(y, m, d):
        off = (datetime.date(y, m, d) - datetime.date(2020, 1, 25)).days
        for info in table:
            yd = year_days(info)
            if off < yd:
                break
            off -= yd
        lm = info & 0xF
        mon, leap, md = 1, False, (30 if (info & (0x10000 >> 1)) else 29)
        while off >= md:
            off -= md
            if not leap and lm == mon:
                leap, md = True, (30 if (info & 0x10000) else 29)
            else:
                leap, mon, md = False, mon + 1, (30 if (info & (0x10000 >> (mon + 1))) else 29)
        return mon, off + 1, leap, info

    bad = 0
    for y in range(2024, 2029):
        d = datetime.date(y, 1, 1)
        while d.year == y:
            ld = LunarDate.from_solar_date(d.year, d.month, d.day)
            mon, day, leap, _ = conv(d.year, d.month, d.day)
            if (mon, day, leap) != (ld.month, ld.day, bool(ld.isLeapMonth)):
                bad += 1
            d += datetime.timedelta(days=1)
    print("verify 2024-2028: bad=%d" % bad)
    return bad == 0


def read_table():
    s = io.open(HEADER, encoding="utf-8").read()
    m = re.search(r"kInfo\[kYears\]\s*=\s*\{(.*?)\};", s, re.S)
    return s, [int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{1,5})", m.group(1))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        _, tab = read_table()
        sys.exit(0 if check(tab) else 1)
    table = build_table()
    assert check(table), "generated table failed verification"
    s, old = read_table()
    rows = []
    for i in range(0, len(table), 6):
        chunk = table[i:i + 6]
        rows.append("  " + " ".join("0x%05X," % v for v in chunk) +
                    "  // %d-%d" % (Y0 + i, Y0 + i + len(chunk) - 1))
    new = re.sub(r"(kInfo\[kYears\]\s*=\s*\{\n).*?(\n\};)",
                 lambda m: m.group(1) + "\n".join(rows) + m.group(2), s, flags=re.S)
    io.open(HEADER, "w", encoding="utf-8", newline="\n").write(new)
    print("OK: %s (%d years, 2020-2055)" % (HEADER, len(table)))


if __name__ == "__main__":
    main()
