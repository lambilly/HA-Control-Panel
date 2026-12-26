# 86 面板固件 — 多机实例实体 ID 规范

> 背景：同一份固件要刷 3 台相同的 86 面板。ESPHome 中 `name`/`friendly_name` 与 MQTT `topic_prefix`
> 决定了 HA 里的实体 ID 与主题；若 3 台完全相同会撞名、消息互相覆盖。
> 参考基线：同源面板工程 `ha-home-portal.yaml`（`name: ha-home-portal`、`topic_root: esphome/ha-home-portal`、
> `discovery: false` 走 Native API）、HSR `ha-smart-remote.yaml`。

## 一、必须区分的 4 个标识

| 标识 | 作用 | 不区分的后果 |
|---|---|---|
| `esphome.name` | 决定 HA 实体 ID 前缀、设备注册表、API/OTA 主机名 | 2/3 台变 `xxx_2`、`xxx_3`，实体全乱 |
| `friendly_name` | HA 界面显示名 | 3 个设备都叫同一个名字，无法辨认 |
| `topic_root` / `topic_prefix` | MQTT 主题根（cmd/state/asr 都挂在其下） | 3 台消息串台，指令发错机器 |
| `api_key` | Native API 加密密钥 | 建议每台不同，便于隔离与单独配网 |

## 二、命名规则（建议）

用 **substitution 变量** 在编译时注入，主固件只维护一份，3 台各写一个"配置片段"。

```yaml
substitutions:
  node_name: panel-1        # panel-1 / panel-2 / panel-3
  node_label: 客厅          # 客厅 / 主卧 / 书房
  topic_root: esphome/${node_name}

esphome:
  name: ${node_name}
  friendly_name: "HA 86面板 ${node_label}"

mqtt:
  topic_prefix: ${topic_root}
  # cmd/state/asr 全部自动落在 ${topic_root} 下，无需逐条改
```

## 三、实体 ID 规范

ESPHome 实体 ID 由 `<设备 name>_<实体 name>` 自动生成。统一规则：

| 实体类型 | name 写法 | 生成的 entity_id 示例（panel-1） |
|---|---|---|
| sensors | 语义名，不含设备名 | `sensor.panel_1_uptime`、`sensor.panel_1_wifi_rssi` |
| binary_sensor | 语义名 | `binary_sensor.panel_1_...` |
| switch | 语义名 | `switch.panel_1_auto_sleep` |
| number | 语义名 | `number.panel_1_brightness`、`number.panel_1_sleep_timeout` |
| text_sensor（ASR） | `ASR CMD` | `text_sensor.panel_1_asr_cmd` |
| media_player | `Speaker` | `media_player.panel_1_speaker` |

**规则**：实体 `name:` 里**不要写房间/位置**（位置已在设备 name 前缀里），否则出现 `panel_1_客厅_x` 冗余。

## 四、MQTT 主题规范

统一根 `esphome/${node_name}`，子主题保持不变：

```
esphome/panel-1/cmd/...      HA → 屏（frame/notify/light/bright/sleep/wake/ack/asr）
esphome/panel-1/state/...    屏 → HA（status/logs/heartbeat/set/asr）
esphome/panel-1/asr          语音指令（与 HSR 同款）
```

HA 侧自动化订阅时，用 `node_name` 维度做选择；跨 3 台广播可对 `esphome/+/cmd/...` 订阅。

## 五、3 台部署清单

| 项 | panel-1 | panel-2 | panel-3 |
|---|---|---|---|
| node_label | 客厅 | 主卧 | 书房 |
| esphome.name | panel-1 | panel-2 | panel-3 |
| friendly_name | HA 86面板 客厅 | HA 86面板 主卧 | HA 86面板 书房 |
| topic_root | esphome/panel-1 | esphome/panel-2 | esphome/panel-3 |
| api_key | 独立生成 | 独立生成 | 独立生成 |
| OTA 主机名 | panel-1.local | panel-2.local | panel-3.local |

## 六、落地方式（两种）

**方式 A — substitution 命令行（推荐，主固件一份）**
```
esphome compile  firmware.yaml --substitution node_name=panel-1 --substitution node_label=客厅
esphome upload    firmware.yaml ...   # 刷第 1 台
# 换 node_name/node_label 重复，得到 3 个不同固件的二进制
```
优点：只维护一份 YAML；每台的固件二进制带不同 name，刷错机器也能从 HA 设备名发现。

**方式 B — 3 个薄壳 YAML**
```
panel-1.yaml:  substitutions: {node_name: panel-1, node_label: 客厅} + !include firmware.yaml
panel-2.yaml:  substitutions: {node_name: panel-2, node_label: 主卧} + !include firmware.yaml
panel-3.yaml:  substitutions: {node_name: panel-3, node_label: 书房} + !include firmware.yaml
```
优点：每台一个配置文件，ESPHome Dashboard 里直接选；缺点：substitution 需在 include 前定义，注意作用域。

## 七、刷机前检查清单

- [ ] 3 台的 `node_name` 互不相同，且与房间对应
- [ ] `friendly_name` 带位置，HA 里能一眼分辨
- [ ] MQTT 主题根按 node 区分，无硬编码 `ha-home-portal`
- [ ] 每台 `api_key` 独立，OTA 密码一致或分别管理
- [ ] ASR 指令主题改为 `esphome/panel-N/asr`，HA 自动化订阅同步更新
- [ ] 烧录后逐台核对 HA 设备注册表，确认出现 3 个独立设备
