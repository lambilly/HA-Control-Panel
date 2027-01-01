// ==========================================================
// HCP 面板配置运行时（单通道下发 + 本机 NVS 持久化）
//   2026-12-22 新方案：ESPHome 侧不再暴露 98 个 cfg_* text 实体。
//   HA 侧一份 yaml 配置（packages/hcp_config_push.yaml）在面板上线时把
//   整台 51 键配置打包成一条字符串，调用 API action `set_panel_config`
//   一次下发；固件解析进 cfg_names / cfg_entities，并分块存进本机 NVS，
//   以后每次开机自动读回（HA 不在线也能按上次配置显示）。
//
//   payload 格式（v1，UTF-8）：
//     v1|<槽位0名>|<槽位0实体>;<槽位1名>|<槽位1实体>;...  最多 51 段
//     - 段内 name 为空：该槽位沿用内置默认名（HCP_CFG_DEFAULT_NAME）
//     - entity 为空：未绑定（UI 画虚线格）
//     - 段数不足 51：其余槽位保持内置默认表
//   NVS 限制：ESP-IDF NVS 单条 blob ≤ 1984 字节，这里按 1024 字节分块
//   （最多 4 块 = 4096 字节；实测 51 键 payload 约 1905 字节 = 2 块）。
// ==========================================================
#pragma once

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

#include "esphome/core/helpers.h"
#include "esphome/core/log.h"
#include "esphome/core/preferences.h"

#include "hcp_config.h"

namespace hcp_cfg {

inline const char *payload_tag() { return "hcp_cfg"; }

static constexpr size_t CHUNK_SIZE = 1024;
static constexpr uint8_t MAX_CHUNKS = 4;

struct CfgChunk {
  uint16_t total;  // 整个 payload 总长度（每块都写同一值，便于校验）
  uint16_t off;    // 本块在 payload 中的字节偏移
  uint16_t len;    // 本块有效字节数
  char data[CHUNK_SIZE];
};

inline uint32_t chunk_key(uint8_t idx) {
  switch (idx) {
    case 0:
      return esphome::fnv1_hash("hcp_cfg_chunk0");
    case 1:
      return esphome::fnv1_hash("hcp_cfg_chunk1");
    case 2:
      return esphome::fnv1_hash("hcp_cfg_chunk2");
    default:
      return esphome::fnv1_hash("hcp_cfg_chunk3");
  }
}

// 解析 payload → names/entities；成功返回 true（失败时不动原数组）
inline bool apply_payload(const std::string &payload, std::vector<std::string> &names,
                          std::vector<std::string> &entities) {
  if (names.size() < CFG_COUNT)
    names.resize(CFG_COUNT);
  if (entities.size() < CFG_COUNT)
    entities.resize(CFG_COUNT);

  size_t pos = 0;
  if (payload.compare(0, 3, "v1|") == 0) {
    pos = 3;
  }
  if (pos >= payload.size())
    return false;

  std::vector<std::string> new_names;
  std::vector<std::string> new_entities;
  new_names.reserve(CFG_COUNT);
  new_entities.reserve(CFG_COUNT);

  size_t start = pos;
  while (new_names.size() < CFG_COUNT) {
    size_t end = payload.find(';', start);
    std::string seg =
        payload.substr(start, end == std::string::npos ? std::string::npos : end - start);
    size_t bar = seg.find('|');
    if (bar == std::string::npos)
      return false;
    std::string nm = seg.substr(0, bar);
    std::string en = seg.substr(bar + 1);
    size_t idx = new_names.size();
    new_names.push_back(nm.empty() ? std::string(HCP_CFG_DEFAULT_NAME[idx]) : nm);
    new_entities.push_back(en);
    if (end == std::string::npos)
      break;
    start = end + 1;
  }
  if (new_names.empty())
    return false;
  // 剩余槽位保持内置默认表
  for (size_t i = new_names.size(); i < CFG_COUNT; i++) {
    new_names.emplace_back(HCP_CFG_DEFAULT_NAME[i]);
    new_entities.emplace_back(HCP_CFG_DEFAULT_ENTITY[i]);
  }
  names = std::move(new_names);
  entities = std::move(new_entities);
  return true;
}

// 分块写进本机 NVS（失败只告警，不影响本次 RAM 生效）
inline bool save_payload(const std::string &payload) {
  if (payload.empty() || payload.size() > CHUNK_SIZE * MAX_CHUNKS) {
    ESP_LOGW(payload_tag(), "payload size %u out of range, not saved", (unsigned) payload.size());
    return false;
  }
  static CfgChunk chunk;  // static：避免 1KB 结构体压在任务栈上
  size_t n = (payload.size() + CHUNK_SIZE - 1) / CHUNK_SIZE;
  bool ok = true;
  for (size_t i = 0; i < n; i++) {
    size_t off = i * CHUNK_SIZE;
    size_t len = std::min(CHUNK_SIZE, payload.size() - off);
    std::memset(&chunk, 0, sizeof(chunk));
    chunk.total = static_cast<uint16_t>(payload.size());
    chunk.off = static_cast<uint16_t>(off);
    chunk.len = static_cast<uint16_t>(len);
    std::memcpy(chunk.data, payload.data() + off, len);
    auto pref = global_preferences->make_preference<CfgChunk>(chunk_key(static_cast<uint8_t>(i)));
    if (!pref.save(&chunk)) {
      ok = false;
      break;
    }
  }
  if (ok)
    ok = global_preferences->sync();
  return ok;
}

// 从本机 NVS 读回整条 payload；无有效记录返回 false
inline bool load_payload(std::string &out) {
  static CfgChunk chunk;
  out.clear();
  uint16_t total = 0;
  for (uint8_t i = 0; i < MAX_CHUNKS; i++) {
    auto pref = global_preferences->make_preference<CfgChunk>(chunk_key(i));
    std::memset(&chunk, 0, sizeof(chunk));
    if (!pref.load(&chunk))
      return false;
    if (i == 0)
      total = chunk.total;
    if (chunk.total != total || chunk.off != out.size() || chunk.len > CHUNK_SIZE)
      return false;
    out.append(chunk.data, chunk.len);
    if (out.size() >= total)
      break;
  }
  return total > 0 && out.size() == total;
}

// 清除本机 NVS 中保存的 51 键配置（恢复内置默认表）
// ESPHome 2026.12 的 ESPPreferenceObject 没有 erase()，改为写入全零块使 load_payload() 校验失败。
inline void clear_saved() {
  static const CfgChunk blank{};
  for (uint8_t i = 0; i < MAX_CHUNKS; i++) {
    auto pref = global_preferences->make_preference<CfgChunk>(chunk_key(i));
    pref.save(&blank);
  }
  global_preferences->sync();
}

}  // namespace hcp_cfg
