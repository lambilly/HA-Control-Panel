# HCP 发行版固件交付包 · 20270101-R24

> 本目录是**成品交付包**：只放编译好的 `factory.bin` / `ota.bin` 固件、使用与配置说明/工具、HA 侧模板，不含源码与编译依赖，无需在本目录编译。
>
> 固件一份通刷所有 HCP 86 型面板（`name_add_mac_suffix: true` 按 MAC 自动区分设备名 `ha-control-panel-xxxxxx`）。

## 文件清单

```
release/
├── ha-control-panel-firmware.factory.bin   # 发行版固件（R24，7,087,696 字节），USB 线刷/首次刷入，一份通刷所有面板
├── ha-control-panel-firmware.ota.bin       # 同版本 OTA 固件（R24，7,022,160 字节），HA / WiFi OTA 升级用
├── 使用说明.md                              # 终端用户手册：刷机、配网、屏幕操作、设置、常见问题
├── README.md                                # 本文件：交付清单、部署与 HA 侧模板说明
├── config-builder.html                      # 按键配置生成器（双击离线打开，导出 HA 自动化）
├── preview/index.html + preview/bg/         # 1:1 浏览器 UI 模拟器（480×480，6 主题 6 壁纸，可交互）
├── ASRPRO接线大图/                           # 语音模块拆电阻 / 飞线分步大图（index.html + 4 张 PNG）
├── HCP_实板引脚核对.md                       # 实板 GPIO 映射 + ASRPRO 落地教程
└── ha/                                      # HA 侧模板（见下文「HA 侧模板」）
    ├── hcp_scene_dispatch.yaml              # 通用按键事件分派（无需修改，必装）
    ├── hcp_config_push.yaml                 # 51 键配置下发（作者自用示例，供格式参考）
    └── hcp_state_push.yaml                  # 实体状态/天气/空调/音乐联动（作者自用示例）
```

## 刷机与首次使用

1. **刷固件**：Type-C 线接电脑，用浏览器打开 `https://web.esphome.io` → **ESPHome Web** → `Connect` → `Install` → 选择本目录的 `ha-control-panel-firmware.factory.bin`（选 **Factory** 分区方式）。USB 线刷最稳，不建议 WiFi OTA 首次刷入；已刷过旧版固件的面板可在 HA 设备页或 ESPHome Web 选择 `ha-control-panel-firmware.ota.bin` 直接 OTA 升级。
2. **配网**：首次开机显示引导页，面板开热点 **`HCP Hotspot XXXXXX`**（XXXXXX 为设备 MAC 末 6 位，密码 `hcp12345`）。手机连热点后自动弹出配网页或打开 `192.168.4.1` 填自家 **2.4G** WiFi（页面无需账号和密码）；也支持蓝牙 Improv。
3. **HA 采用设备**：设置 → 设备与服务 → ESPHome → 发现 `ha-control-panel-xxxxxx` → 添加/采用，HA 自动生成独立 key 下发（屏幕自动进主界面）。设备名后 6 位即 **MAC 后缀**，后续配置要用。
4. **配按键**：浏览器双击打开 `config-builder.html` → 填 MAC 后 6 位 → 改显示名、填自己 HA 里的实体 ID → 导出 YAML 放进 HA 的 `automations/` → 重载自动化。配置存面板 NVS，**改配置不用刷机**。

> 网页查看设备信息：浏览器打开面板 IP（配网阶段即 `192.168.4.1`），页面无需账号和密码（采用后建议自行关闭 `web_server`）。
> 恢复出厂：设置 → 系统信息 → 恢复出厂设置（二次确认后清空 WiFi 配网及全部界面偏好并重启，回到首次接入引导页），效果等同 HA 设备页的 `Factory Reset` 按钮。

## HA 侧模板说明

| 文件 | 是否必装 | 用途与改法 |
|---|---|---|
| `ha/hcp_scene_dispatch.yaml` | **必装，无需修改** | 通用按键分派：面板按键发 `esphome.hcp_scene_press`（带实体名 + action），按 domain 自动选服务（灯/开关 toggle、button press、cover 开停关、空调调温/风速/模式、播放器控制等）。放到 HA 的 `packages/`（package 自动合并）或 `automations/`。 |
| `ha/hcp_config_push.yaml` | 参考模板 | 作者自用的按设备配置下发包，含真实 MAC `a93720` 与全屋实体 ID。**终端用户推荐用 `config-builder.html` 按自己的实体生成**，只保留其 `variables.panels` / action 调用格式作参考。 |
| `ha/hcp_state_push.yaml` | 参考模板 | 作者自用的状态联动包，把实体状态实时推给面板驱动配色（灯开橙/关灰、窗帘黄紫、空调灰蓝橙、音乐状态等）。同样建议用 `config-builder.html` 勾选「同时生成状态联动」自动生成。 |

> HA 术语：新版界面中「应用 / App」即过去的加载项，「Marketplace / 市场」即过去的 HACS。重载自动化可在「设置 → 应用 → 自动化」或开发者工具中执行，无需重启 HA。

## 固件能力摘要（R24）

- **31 个页面**：首次接入引导、开机加载页、首页（顶栏 WiFi/校时/日期、大时钟+农历、天气卡含温度/天气中文/湿度、语音状态条、场景/灯光/窗帘/空调 4 方键、音乐/设置 2 大卡）、场景 6 键、灯光 6 房间 + 27 键（阳台含晾衣架三步循环：上升/下降/暂停）、窗帘 6 路、空调 4 房间圆环控制、音乐（客厅音乐绿色 / 书房音响粉色，双 Zone 音量）、设置 7 页、待机/屏保。
- **六主题六壁纸**：主题 深蓝（默认）/ 灰黑 / 墨绿 / 暮紫 / 琥珀 / 酒红；壁纸 星空（默认）/ 山水 / 极光 / 深海 / 夜幕 / 黎明；按钮/卡片/二级英文/缩略图边框随主题联动，卡片透明度可调，夜间模式手动降亮至 75%。
- **界面截图**：全部 31 个页面的模拟器截图见仓库根 [`README.md`](../../README.md#界面预览)（`docs/screenshots/`）。
- **通信全部走 ESPHome Native API**（无 MQTT）。5 个单通道 API action 下发并把配置存本机 NVS：

| action | 作用 | payload 格式 |
|---|---|---|
| `esphome.<设备>_set_panel_config` | 51 键显示名 + 关联实体 | `v1|名|实体;名|实体;...`（名空＝默认名，实体空＝未绑定） |
| `esphome.<设备>_set_panel_states` | 51 字符状态串驱动配色 | `-` 未绑定 / `0` 关 / `1` 开 / `C` 制冷 / `H` 制热 / `A` 其他 |
| `esphome.<设备>_set_panel_weather` | 首页天气卡 | `cond|温度|湿度|天气中文`（兼容旧两段 `cond|温度`） |
| `esphome.<设备>_set_panel_climate` | 空调三级页详情 ×4 | `v2|设定|室温|湿度|风速|模式|睡眠|提示音|屏显;...`（兼容 v1） |
| `esphome.<设备>_set_panel_media` | 音乐三级页 ×2 | `v2|状态|曲名|音量|循环|随机|电源;...` |

- **ASRPRO 语音模块（可选）**：预留 UART1（IO2=TX / IO1=RX，115200），拆 R9/R14 后接 4 根线，详见 `ASRPRO接线大图/index.html` 与 `HCP_实板引脚核对.md`。指令走 `text_sensor.ha_control_panel_<mac>_asr_cmd`；不接不影响其它功能。
- **HA 诊断实体**：`Uptime`、`WiFi RSSI`、`Last Reset Reason`、`IP Address`、`MAC Address`、`WiFi SSID`（`sensor.ha_control_panel_<mac>_wifi_rssi` 等，不再暴露 Loop Time 与 WiFi BSSID）。
- **待机/熄屏**：设置内提供「自动熄屏」开关，关闭后到时只进待机屏保、不熄屏；待机保持当前亮度。

## 已知限制

- RGB 屏 `pclk=12MHz` / `bounce=10 行` / 单帧缓冲 / 18bit，静止稳定，触摸偶发极轻闪影属 ESP32-S3 RGB 并口硬件极限。
- 首次接入的 `web_server` 不设页面账号和密码（配网热点 `HCP Hotspot XXXXXX` / `hcp12345` / `192.168.4.1`），采用后建议自行关闭。
- 一块 HA 多块面板：实体 ID 与自动化均带 MAC 后缀，天然隔离，同一份 bin 通刷所有设备。
