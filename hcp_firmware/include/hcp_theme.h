// ==========================================================
// HCP 个性化六主题（2026-12-29 同步 HMP 加琥珀/酒红；命名空间用 hcp_pal 避免与 globals id `hcp_theme` 生成的 C++ 变量同名）
//   0 深蓝（默认，原版蓝系卡片 + 冷蓝轻染壁纸）
//   1 灰黑（去饱和压暗卡片 + 壁纸重压灰黑）
//   2 墨绿（原深绿：墨绿系卡片 + 壁纸绿染）
//   3 暮紫（暗紫系卡片 + 壁纸紫染）
//   4 琥珀（暖棕系卡片 + 壁纸琥珀染，同步 HMP）
//   5 酒红（暗红棕系卡片 + 壁纸酒红染，同步 HMP）
//   纯 C++ 常量与颜色映射（不依赖 LVGL，可在 YAML lambda 中直接调用）。
//   映射规则与 tools/gen_preview.py 的 _v2_gray/_v2_green/_v2_purple 完全一致：
//     · 仅对「蓝主导且非高饱和」的底色（b>=r、b>=g、b-r>=8、sat<0.9）重映射，
//       按亮度压到对应主题暗色系；语义色（紫/绿/粉/橙/红/白灰）保持不变。
//     · 0=深蓝时原样返回（不做任何改动）。
// ==========================================================
#pragma once

#include <algorithm>
#include <cstdint>
#include <utility>
#include <vector>

namespace hcp_pal {

struct Pal {
  uint32_t tint;    // 壁纸重着色 tint
  uint8_t opa;      // 壁纸重着色不透明度 0..255
  uint32_t bg;      // 壁纸底层背景色
  uint32_t edge;    // 第一层卡片 1px 极淡描边色
  uint32_t sel;     // 选项选中底色（个性化主题 / 待机屏保选项 / 音乐页当前 Zone 胶囊）
  uint32_t unsel;   // 选项未选底色（同上，未激活胶囊）
  uint32_t accent;  // 强调色（设置页三个滑块进度条指示色）
  uint32_t ac_key;  // 空调三级下排四键底色（模式/风速/睡眠/电源）
  uint32_t ac_pm;   // 空调三级环内 ± 圆键底色
};

inline const Pal &pal(int t) {
  static const Pal P[6] = {
      // tint,     opa, bg,       edge,     sel,      unsel,    accent,   ac_key,   ac_pm
      {0x1A3A66, 45, 0x060911, 0x34557A, 0x2A5A8C, 0x0F2038, 0x4FC3F7, 0x16345C, 0x1D4372},   // 0 深蓝
      {0x000000, 190, 0x05070A, 0x363D48, 0x3D4552, 0x1B2026, 0x8AA6C8, 0x232426, 0x2C2F33},  // 1 灰黑
      {0x1F5C45, 110, 0x06110C, 0x2C5040, 0x2C5A44, 0x142B21, 0x59D98B, 0x1D2F23, 0x254131},  // 2 墨绿
      {0x4A2F7A, 110, 0x0A0716, 0x4E3868, 0x5B3E86, 0x211632, 0xB89CFF, 0x281E32, 0x332744},  // 3 暮紫
      {0xC07820, 90, 0x161008, 0x6B4E22, 0x6B4A1E, 0x241809, 0xFFB74D, 0x33240F, 0x3D2C14},   // 4 琥珀（同步 HMP）
      {0x9C2A4A, 90, 0x160A0F, 0x6E3348, 0x6E2E45, 0x251017, 0xFF7E9C, 0x31161F, 0x3D1D28},   // 5 酒红（同步 HMP）
  };
  return P[(t >= 0 && t < 6) ? t : 0];
}

// 蓝系卡片底色 → 当前主题配色（语义色/非蓝系原样返回）
inline uint32_t map(int th, uint32_t c) {
  if (th <= 0 || th > 5) return c & 0xFFFFFF;
  int r = (int) ((c >> 16) & 0xFF);
  int g = (int) ((c >> 8) & 0xFF);
  int b = (int) (c & 0xFF);
  int mx = std::max(r, std::max(g, b));
  int mn = std::min(r, std::min(g, b));
  float sat = (float) (mx - mn) / (float) (mx > 0 ? mx : 1);
  if (!(b >= r && b >= g && (b - r) >= 8 && sat < 0.9f)) return c & 0xFFFFFF;
  float lum = 0.299f * r + 0.587f * g + 0.114f * b;
  int v;
  if (th == 1) {  // 灰黑
    v = (int) (0x10 + lum * 0.42f);
    v = std::max(0x12, std::min(0x34, v));
    return ((uint32_t) v << 16) | ((uint32_t) (v + 1) << 8) | (uint32_t) (v + 3);
  }
  if (th == 2) {  // 墨绿
    v = (int) (0x0A + lum * 0.40f);
    v = std::max(0x0E, std::min(0x32, v));
    uint32_t gg = (uint32_t) std::min(255, v + 18);
    uint32_t bb = (uint32_t) std::min(255, v + 6);
    return ((uint32_t) v << 16) | (gg << 8) | bb;
  }
  if (th == 4) {  // 琥珀：暖棕系（r > g > b）
    v = (int) (0x0E + lum * 0.40f);
    v = std::max(0x12, std::min(0x32, v));
    uint32_t rr = (uint32_t) std::min(255, v + 14);
    uint32_t gg = (uint32_t) std::min(255, v + 2);
    uint32_t bb = (uint32_t) std::max(6, v - 12);
    return (rr << 16) | (gg << 8) | bb;
  }
  if (th == 5) {  // 酒红：暗红棕系（r 高、g 低、b 略高于 g）
    v = (int) (0x0C + lum * 0.38f);
    v = std::max(0x10, std::min(0x30, v));
    uint32_t rr = (uint32_t) std::min(255, v + 16);
    uint32_t gg = (uint32_t) std::max(6, v - 4);
    uint32_t bb = (uint32_t) std::min(255, v + 4);
    return (rr << 16) | (gg << 8) | bb;
  }
  // 深紫 / 暮紫
  v = (int) (0x0C + lum * 0.38f);
  v = std::max(0x10, std::min(0x30, v));
  uint32_t rr = (uint32_t) std::min(255, v + 10);
  uint32_t bb = (uint32_t) std::min(255, v + 20);
  return (rr << 16) | ((uint32_t) v << 8) | bb;
}

}  // namespace hcp_pal
