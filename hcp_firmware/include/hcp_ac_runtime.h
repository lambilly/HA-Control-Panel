#pragma once
#include <string>

// HCP 空调三级页运行时数据（HA 侧 hcp_state_push.yaml 实时推送，不写 NVS）
//   payload v2：v2|设定温度|当前室温|当前湿度|风速|模式|睡眠|提示音|屏显;...（4 段，对应 4 台空调）
//   兼容 v1（6 字段）：v1|设定温度|当前室温|风速|模式|提示音|屏显
//   风速：auto / silent / low / medium / high；模式：off / cool / heat / dry / fan_only / auto / ...
//   睡眠/提示音/屏显："1"=开 / "0"=关 / "-"=未知
namespace hcp_ac {

struct AcState {
  std::string temp = "--";
  std::string room = "--";
  std::string hum = "--";
  std::string fan = "auto";
  std::string mode = "off";
  std::string sleep = "0";
  std::string beep = "0";
  std::string disp = "0";
};

inline AcState ac[4];
inline bool dirty = true;
// 刷新脚本回写圆环时置 true，屏蔽 arc on_value 回调（避免把程序写入当成用户拖动）
inline bool syncing = false;
// 圆环拖动中的目标温度（℃），on_release 时提交给 HA（temp_arc）
inline int arc_val[4] = {26, 26, 26, 26};

inline void split_fields(const std::string &seg, std::string *out, int n) {
  size_t pos = 0;
  for (int k = 0; k < n; k++) {
    size_t bar = seg.find('|', pos);
    if (bar == std::string::npos) {
      out[k] = (pos <= seg.size()) ? seg.substr(pos) : std::string();
      pos = seg.size() + 1;
    } else {
      out[k] = seg.substr(pos, bar - pos);
      pos = bar + 1;
    }
  }
}

// 解析 HA 下发串；成功返回 true。仅解析前 4 段，不足字段保持默认。
inline bool apply_payload(const std::string &p) {
  bool v2 = (p.compare(0, 3, "v2|") == 0);
  if (!v2 && p.compare(0, 3, "v1|") != 0) return false;
  size_t start = 3;
  for (int i = 0; i < 4; i++) {
    size_t end = p.find(';', start);
    if (end == std::string::npos) end = p.size();
    std::string seg = p.substr(start, end - start);
    if (!seg.empty()) {
      if (v2) {
        std::string f[9];
        split_fields(seg, f, 9);
        if (!f[0].empty()) ac[i].temp = f[0];
        if (!f[1].empty()) ac[i].room = f[1];
        if (!f[2].empty()) ac[i].hum = f[2];
        if (!f[3].empty()) ac[i].fan = f[3];
        if (!f[4].empty()) ac[i].mode = f[4];
        if (!f[5].empty()) ac[i].sleep = f[5];
        if (!f[6].empty()) ac[i].beep = f[6];
        if (!f[7].empty()) ac[i].disp = f[7];
      } else {
        std::string f[6];
        split_fields(seg, f, 6);
        if (!f[0].empty()) ac[i].temp = f[0];
        if (!f[1].empty()) ac[i].room = f[1];
        if (!f[2].empty()) ac[i].fan = f[2];
        if (!f[3].empty()) ac[i].mode = f[3];
        if (!f[4].empty()) ac[i].beep = f[4];
        if (!f[5].empty()) ac[i].disp = f[5];
      }
    }
    start = end + 1;
    if (start >= p.size()) break;
  }
  dirty = true;
  return true;
}

}  // namespace hcp_ac
