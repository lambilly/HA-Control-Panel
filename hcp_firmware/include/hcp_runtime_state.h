// ==========================================================
// HCP 面板运行时状态（零 ESPHome 配置 text 实体 / 零配置 globals）
//   2026-12-23：cfg_fixed.yaml 的 3 个 text 实体（Room Name / cfg_states /
//   cfg_weather）全部移除，改由 Native API action 直接写入 C++ 运行时状态：
//     - esphome.<device>_set_panel_states  (payload: 51 字符状态串)
//     - esphome.<device>_set_panel_weather (payload: "<cond>|<temp>|<湿度>|<天气中文>")
//   状态串驱动 state_refresh.yaml 的 HPH 全套状态联动配色；
//   天气串驱动 home_status_refresh.yaml 的首页顶栏天气。
//   两者均不写 NVS，掉电即失效，由 HA 侧 hcp_state_push.yaml 实时推送。
// ==========================================================
#pragma once

#include <cstdint>
#include <string>

namespace hcp_rt {

// 每槽位 1 字符：'-' 未绑定 / '0' 关或未知 / '1' 开 / 'C' 制冷 / 'H' 制热 / 'A' 其他模式
inline std::string states = "---------------------------------------------------";
inline bool state_dirty = true;

// 首页天气卡 "<cond>|<temp>|<湿度>|<天气中文>"，如 sunny|23|45|晴
//   兼容旧的两段式 "sunny|18"：缺省字段按 -- / 由 cond 映射中文 处理
inline std::string weather = "sunny|--|--|晴";

// 首页语音助手状态（ASRPRO 回调写入）：等待语音指令 / 聆听中 / 执行中
inline std::string voice = "等待语音指令";
inline uint32_t voice_ms = 0;   // 最近一次状态变化时刻（millis），「执行中」3 秒后回落「等待语音指令」

}  // namespace hcp_rt
