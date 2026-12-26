// ==========================================================
// HCP 音乐播放器运行时状态（2026-12-24 R11 / R12 扩展）
//   HA 侧 hcp_state_push.yaml 通过 Native API action
//     esphome.<device>_set_panel_media  调用本解析器
//   payload = "v2|<state>|<title>|<vol>|<repeat>|<shuffle>[|<power>[|<mute>]];..."
//   第 1 段 = 客厅音乐 media_player.esplayer_main
//   第 2 段 = 书房音响 media_player.hifi_usb_audio
//   第 6 字段 power（可选，1=开 0=关）：书房音响排插 switch.cmpower_w1_slave_switch，
//   缺省视为 1（兼容旧 5 字段 payload）；在离线判断之前解析，避免功放关掉后
//   media_player 变 unavailable 时电源状态卡在「开」。
//   第 7 字段 mute（可选，R45，1=静音 0=正常）：播放器 is_volume_muted；缺省视为 0。
//   兼容 R11 的 v1 三段格式；不写 NVS，掉电即失效。
//   R12/R17 离线防抖：播放器短暂 unavailable/unknown 时保留上次有效状态，
//   由 1s interval 调用 tick() 连续 30 秒仍离线才显示「设备离线」。
//   （esplayer_main 偶发 5~20s 瞬时失联不再闪「设备离线」）
// ==========================================================
#pragma once

#include <cmath>
#include <cstdlib>
#include <string>
#include <vector>

namespace hcp_media {

struct Player {
  std::string state = "idle";
  std::string title = "";
  int vol = 50;
  std::string repeat = "off";
  bool shuffle = false;
  bool power = true;
  bool mute = false;
  bool offline_pending = false;
  int offline_ticks = 0;
};

inline Player players[2];
inline bool dirty = true;

inline void apply_payload(const std::string &p) {
  std::string s = p;
  if (s.rfind("v2|", 0) == 0)
    s.erase(0, 3);
  else if (s.rfind("v1|", 0) == 0)
    s.erase(0, 3);
  std::vector<std::string> parts;
  size_t pos = 0;
  while (pos <= s.size()) {
    size_t bar = s.find(';', pos);
    if (bar == std::string::npos) {
      parts.push_back(s.substr(pos));
      break;
    }
    parts.push_back(s.substr(pos, bar - pos));
    pos = bar + 1;
  }
  for (size_t i = 0; i < 2 && i < parts.size(); i++) {
    std::vector<std::string> f;
    size_t q = 0;
    while (true) {
      size_t b = parts[i].find('|', q);
      if (b == std::string::npos) {
        f.push_back(parts[i].substr(q));
        break;
      }
      f.push_back(parts[i].substr(q, b - q));
      q = b + 1;
    }
    // 第 6 字段（电源）先解析：功放关掉时 media_player 可能变 unavailable，不能等离线分支
    if (f.size() >= 6 && !f[5].empty())
      players[i].power = (f[5] == "1" || f[5] == "true");
    // 第 7 字段（R45 静音）：缺省保留上次值（兼容旧 6 字段 payload）
    if (f.size() >= 7 && !f[6].empty())
      players[i].mute = (f[6] == "1" || f[6] == "true");
    bool offline = (f.empty() || f[0].empty() || f[0] == "unavailable" || f[0] == "unknown");
    if (offline) {
      // 已确认离线：不再重启计时，避免每轮都要 30s 后重复写 LVGL
      if (players[i].state == "unavailable") continue;
      if (!players[i].offline_pending) {
        players[i].offline_pending = true;
        players[i].offline_ticks = 0;
      }
      continue;  // 保留上次有效 state/title/vol，不立即显示离线
    }
    players[i].offline_pending = false;
    players[i].offline_ticks = 0;
    players[i].state = f[0];
    if (f.size() >= 2)
      players[i].title = f[1];
    if (f.size() >= 3 && !f[2].empty()) {
      int v = atoi(f[2].c_str());
      if (v < 0) v = 0;
      if (v > 100) v = 100;
      players[i].vol = v;
    }
    if (f.size() >= 4 && !f[3].empty())
      players[i].repeat = f[3];
    if (f.size() >= 5)
      players[i].shuffle = (f[4] == "1" || f[4] == "true");
  }
  dirty = true;
}

// 由主配置 1s interval 调用；连续 30 秒离线才切换显示
inline void tick() {
  for (int i = 0; i < 2; i++) {
    if (!players[i].offline_pending)
      continue;
    if (++players[i].offline_ticks >= 30) {
      players[i].offline_pending = false;
      if (players[i].state != "unavailable") {
        players[i].state = "unavailable";
        players[i].title = "";
        dirty = true;
      }
    }
  }
}

}  // namespace hcp_media
