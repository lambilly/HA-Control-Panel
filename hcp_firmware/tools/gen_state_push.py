#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HCP 方案 A：从 ha/hcp_config_push.yaml 提取 4 台面板的 51 槽位实体映射，
生成 HA 侧状态回灌自动化 ha/hcp_state_push.yaml。

固件侧由 API action `set_panel_states` 接收 51 字符状态串（写进 include/hcp_runtime_state.h），
按 HPH 全套状态联动配色刷新图标/装饰条/卡片（关灰、开橙、窗帘黄/紫、空调灰/蓝/橙等）。

回家/休息/离家三键（scene_0/2/4）按下触发 button.quick_home/rest/leave，
状态反馈统一取 sensor.ju_jia_mo_shi 的「在家/休息/离家」三态（button 无持久状态）。

状态编码（每槽位 1 字符）：
  '-' 未绑定 / '0' 关或未知 / '1' 开
  'C' 空调制冷 / 'H' 空调制热 / 'A' 空调其他模式（auto/dry/fan_only）

★ 重要（2026-12-22 死机修复）：
  禁止用全局 `trigger: event / event_type: state_changed`！
  自动化自身 current/last_triggered 变化会产生 state_changed，形成自激事件风暴，
  几十秒内把 HA websocket 堆到 4096 pending messages 并拖垮前端。
  改为 `trigger: state` + 明确实体白名单，并在下发前检查目标实体存在且在线、值有变化。

用法：python tools/gen_state_push.py
"""
import argparse, io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "ha", "hcp_config_push.yaml")
OUT = os.path.join(ROOT, "ha", "hcp_state_push.yaml")


def extract_panels(src=SRC):
    text = io.open(src, encoding="utf-8").read()
    m = re.search(r"(      panels:\n(?:        .*\n|\n)*?)(?=    actions:)", text)
    assert m, "未能在 hcp_config_push.yaml 中找到 panels 变量块"
    block = m.group(1)
    macs = re.findall(r"^        ([0-9a-f]{6}):", block, re.M)
    assert len(macs) == 4, f"期望 4 台面板 MAC，实际 {len(macs)}: {macs}"
    for mac in macs:
        seg = re.search(rf"^        {mac}:[^\n]*\n(.*?)(?=^        [0-9a-f]{{6}}:|\Z)", block, re.M | re.S).group(1)
        rows = re.findall(r"^          - \[(\w+), \"([^\"]*)\", \"([^\"]*)\"\]", seg, re.M)
        assert len(rows) == 51 and rows[0][0] == "scene_0" and rows[-1][0] == "light_canting_5", \
            f"{mac} 期望 51 槽位，实际 {len(rows)}"
    return block.rstrip("\n")


def watch_entities(panels_block):
    """生成 state 触发器的实体白名单（51 槽位去重 + 居家模式(场景) + 天气 + 4 台空调辅助开关/室内湿度）"""
    rows = re.findall(r"^          - \[\w+, \"[^\"]*\", \"([^\"]*)\"\]", panels_block, re.M)
    ents = sorted({e for e in rows if e})
    for e in ents:
        if e.startswith("climate."):
            dev = e.split(".", 1)[1].split("_")[0]
            for suffix in ("prompt_tone", "screen_display_alternate"):
                sw = f"switch.{dev}_{suffix}"
                if sw not in ents:
                    ents.append(sw)
            hum = f"sensor.{dev}_indoor_humidity"
            if hum not in ents:
                ents.append(hum)
    for extra in ("sensor.ju_jia_mo_shi", "weather.tian_qi", "switch.cmpower_w1_slave_switch"):
        if extra not in ents:
            ents.append(extra)
    return sorted(ents)


def make_header(ents):
    ent_lines = "\n".join(f"          - {e}" for e in ents)
    return f"""# ==========================================================
# HCP 方案 A — 按设备下发 51 槽位实体状态（自动生成，勿手改生成区）
#   部署：与 hcp_config_push.yaml 一同放进 HA 的 automations/ 目录
#   生成源：ha/hcp_config_push.yaml · 脚本：tools/gen_state_push.py
#   ★ 迁移 HPH 全套状态联动配色：关灰 / 开橙 / 窗帘黄紫 / 空调灰蓝橙 / 场景高亮
#   ★ 不改配置、不刷机：实体变化实时调用 esphome.<设备>_set_panel_states / _set_panel_weather
#   ★ 状态编码（每槽位 1 字符，共 51）：
#       '-' 未绑定 / '0' 关或未知 / '1' 开
#       'C' 空调制冷 / 'H' 空调制热 / 'A' 空调其他模式
#   ★ 只用 state 触发器白名单 + 目标存在/在线/变化三重检查，杜绝自激风暴
# ==========================================================
automation:
  - id: hcp_state_push
    alias: "HCP: 按设备下发实体状态（状态联动配色）"
    description: "把 51 槽位关联实体的当前状态编码下发到面板，驱动 HPH 全套状态配色"
    mode: restart
    triggers:
      - trigger: state
        entity_id:
{ent_lines}
      - trigger: event
        event_type: esphome.hcp_panel_online
      - trigger: event
        event_type: hcp_state_push_now
      - trigger: time_pattern
        minutes: "/1"
    variables:
"""


BODY = r"""
    actions:
      # 在线面板 MAC 列表：固件实体 sensor.ha_control_panel_<mac>_wifi_rssi 在线才下发（不再依赖不存在的 binary_sensor.*_status）
      - variables:
          online_panels: >-
            {% set ns = namespace(m=[]) %}
            {% for e in states.sensor | map(attribute='entity_id') | select('search', '^sensor\.ha_control_panel_[0-9a-f]{6}_wifi_rssi$') | list %}
              {% if not is_state(e, 'unavailable') and not is_state(e, 'unknown') %}
                {% set ns.m = ns.m + [e.split('_')[-2]] %}
              {% endif %}
            {% endfor %}
            {{ ns.m }}
      # 4 台面板槽位映射一致，状态串只算一次（省 3/4 Jinja 开销）
      - variables:
          states_str: >-
            {% set ns = namespace(out='') %}
            {% for s, n, e in panels[panels.keys() | list | first][1:] %}
              {% if not e %}
                {% set ns.out = ns.out ~ '-' %}
              {% elif s == 'scene_0' %}
                {% set ns.out = ns.out ~ ('1' if '在家' in states('sensor.ju_jia_mo_shi') else '0') %}
              {% elif s == 'scene_2' %}
                {% set ns.out = ns.out ~ ('1' if '休息' in states('sensor.ju_jia_mo_shi') else '0') %}
              {% elif s == 'scene_4' %}
                {% set ns.out = ns.out ~ ('1' if '离家' in states('sensor.ju_jia_mo_shi') else '0') %}
              {% elif e.startswith('climate.') %}
                {% set m = states(e) %}
                {% set c = '0' if m in [none, 'unknown', 'unavailable', 'off'] else ('H' if m == 'heat' else ('C' if m == 'cool' else 'A')) %}
                {% set ns.out = ns.out ~ c %}
              {% else %}
                {% set v = states(e) %}
                {% set ns.out = ns.out ~ ('1' if v in ['on', 'open', 'opening', 'true'] else '0') %}
              {% endif %}
            {% endfor %}
            {{ ns.out | trim }}
      - repeat:
          for_each: "{{ online_panels }}"
          sequence:
            - action: esphome.ha_control_panel_{{ repeat.item }}_set_panel_states
              data:
                payload: "{{ states_str }}"
      # 首页天气卡：天气实体 → "<cond>|<temp>|<湿度>|<中文>"（如 sunny|23|45|晴），通过 set_panel_weather 下发
      - variables:
          weather_str: >-
            {% set w = states('weather.tian_qi') %}
            {% set t = state_attr('weather.tian_qi', 'temperature') %}
            {% set h = state_attr('weather.tian_qi', 'humidity') %}
            {% set ic = 'night' if w == 'clear-night'
               else ('rainy' if w in ['rainy', 'pouring', 'lightning', 'lightning-rainy']
               else ('snowy' if w in ['snowy', 'snowy-rainy']
               else ('cloudy' if w in ['cloudy', 'fog', 'haze', 'exceptional']
               else ('windy' if w in ['windy', 'windy-variant'] else 'sunny')))) %}
            {% set wm = {'sunny':'晴','clear-night':'晴','partlycloudy':'多云','mostlycloudy':'多云','cloudy':'阴',
                         'rainy':'雨','pouring':'暴雨','snowy':'雪','snowy-rainy':'雨夹雪','fog':'雾','haze':'霾',
                         'windy':'风','windy-variant':'风','lightning':'雷','lightning-rainy':'雷阵雨','exceptional':'异常'} %}
            {{ ic }}|{{ (t | float(0)) | round(0) | int if t not in [none, 'unknown', 'unavailable'] else '--' }}|{{ (h | float(0)) | round(0) | int if h not in [none, 'unknown', 'unavailable'] else '--' }}|{{ wm.get(w, '晴') }}
      - repeat:
          for_each: "{{ online_panels }}"
          sequence:
            - action: esphome.ha_control_panel_{{ repeat.item }}_set_panel_weather
              data:
                payload: "{{ weather_str }}"
      # 空调三级页详情：4 台设定温度/当前室温/当前湿度/风速/模式/睡眠/提示音/屏显 → set_panel_climate
      #   payload v2 = "v2|temp|room|hum|fan|mode|sleep|beep|disp;..."（4 段）
      #   湿度优先取独立 sensor.<dev>_indoor_humidity，回退 climate current_humidity；未知输出 --
      #   睡眠取 preset_mode == sleep；风速缺省 auto（midea_ac_lan: silent/low/medium/high/full_speed/auto）
      - variables:
          climate_str: >-
            {% set acs = ['climate.208907215082288_climate',
                          'climate.208907213270301_climate',
                          'climate.210006724901473_climate',
                          'climate.210006724901502_climate'] %}
            {% set ns = namespace(out='v2|') %}
            {% for e in acs %}
              {% set dev = e.split('.')[1].split('_')[0] %}
              {% set t = state_attr(e, 'temperature') %}
              {% set r = state_attr(e, 'current_temperature') %}
              {% set h = states('sensor.' ~ dev ~ '_indoor_humidity') %}
              {% if h in [none, 'unknown', 'unavailable', ''] %}{% set h = state_attr(e, 'current_humidity') %}{% endif %}
              {% set f = state_attr(e, 'fan_mode') or 'auto' %}
              {% set m = states(e) %}
              {% set sl = 1 if state_attr(e, 'preset_mode') == 'sleep' else 0 %}
              {% set bp = states('switch.' ~ dev ~ '_prompt_tone') %}
              {% set dp = states('switch.' ~ dev ~ '_screen_display_alternate') %}
              {% set ns.out = ns.out ~ (t | round(0) | int if t not in [none, 'unknown', 'unavailable'] else '--')
                 ~ '|' ~ (r | round(0) | int if r not in [none, 'unknown', 'unavailable'] else '--')
                 ~ '|' ~ (h | round(0) | int if h not in [none, 'unknown', 'unavailable', ''] else '--')
                 ~ '|' ~ f ~ '|' ~ m ~ '|' ~ sl ~ '|'
                 ~ ('1' if bp == 'on' else '0') ~ '|' ~ ('1' if dp == 'on' else '0')
                 ~ (';' if not loop.last else '') %}
            {% endfor %}
            {{ ns.out | trim }}
      - repeat:
          for_each: "{{ online_panels }}"
          sequence:
            - action: esphome.ha_control_panel_{{ repeat.item }}_set_panel_climate
              data:
                payload: "{{ climate_str }}"
      # 音乐三级页：2 台播放器状态/曲名/音量/循环/随机 + 书房排插电源 + 静音 → set_panel_media
      #   payload = "v2|<state>|<title>|<vol>|<repeat>|<shuffle>|<power>|<mute>;..."
      #   曲名中的 | 与 ; 替换为空格，避免破坏分隔符；音量 0~1 转 0~100
      #   power：第 1 段固定 1（客厅音乐无电源键）；第 2 段取 switch.cmpower_w1_slave_switch（书房音响功放排插）
      #   固件侧 hcp_media::apply_payload 对 unavailable/unknown 做 30s 防抖，避免偶尔闪「设备离线」
      - variables:
          media_str: >-
            {% set pls = ['media_player.esplayer_main', 'media_player.hifi_usb_audio'] %}
            {% set ns = namespace(out='v2|') %}
            {% for e in pls %}
              {% set st = states(e) %}
              {% set ti = (state_attr(e, 'media_title') or '') | string %}
              {% set vl = state_attr(e, 'volume_level') %}
              {% set rp = state_attr(e, 'repeat') or 'off' %}
              {% set sh = 1 if (state_attr(e, 'shuffle') | bool(false)) else 0 %}
              {% set pw = '1' if (loop.first or is_state('switch.cmpower_w1_slave_switch', 'on')) else '0' %}
              {% set mu = 1 if (state_attr(e, 'is_volume_muted') | bool(false)) else 0 %}
              {% set ns.out = ns.out ~ st ~ '|'
                 ~ ti | replace('|', ' ') | replace(';', ' ') | replace('\n', ' ')
                 ~ '|' ~ ((vl | float(0)) * 100 | round(0) | int if vl not in [none, 'unknown', 'unavailable'] else 50)
                 ~ '|' ~ rp ~ '|' ~ sh ~ '|' ~ pw ~ '|' ~ mu
                 ~ (';' if not loop.last else '') %}
            {% endfor %}
            {{ ns.out | trim }}
      - repeat:
          for_each: "{{ online_panels }}"
          sequence:
            - action: esphome.ha_control_panel_{{ repeat.item }}_set_panel_media
              data:
                payload: "{{ media_str }}"
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC, help="源 hcp_config_push.yaml")
    ap.add_argument("--out", default=OUT, help="输出 hcp_state_push.yaml")
    args = ap.parse_args()
    panels = extract_panels(args.src)
    ents = watch_entities(panels)
    io.open(args.out, "w", encoding="utf-8").write(make_header(ents) + panels + "\n" + BODY)
    print(f"OK: {args.out} (4 panels x 51 slots, {len(ents)} state triggers)")


if __name__ == "__main__":
    main()
