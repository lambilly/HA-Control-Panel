<div align="center">

# HA Control Panel · HCP

**基于 ESPHome + Home Assistant 的 3.95" 方形全屋触控面板 · v1.0.0-R21**

[![Platform: ESP32-S3](https://img.shields.io/badge/Platform-ESP32--S3-red.svg)](https://www.espressif.com/en/products/socs/esp32-s3)
[![Framework: ESPHome](https://img.shields.io/badge/Framework-ESPHome%202026.12-31A8DC.svg)](https://esphome.io)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-Enabled-41BDF5.svg)](https://www.home-assistant.io)
[![Display: 480×480 RGB](https://img.shields.io/badge/Display-480%C3%97480%20RGB-blue.svg)](https://esphome.io/components/display/mipi_rgb.html)

480×480 方形 RGB 屏 · LVGL 9 · ESPHome Native API · 一份通用固件通刷任意台面板（按 MAC 后 6 位自动区分）

<img src="docs/screenshots/03_home.png" width="420" alt="HCP 首页">

</div>

---

## 项目简介

**HA Control Panel（HCP）** 是针对 OSPTEK `devkit-touch_lcd_4-220v`（ESP32-S3-N16R8 / ST7701S 480×480 RGB 屏 / FT6336U 触摸 / 24V→5V+3V3 供电）开发的**固定 86 型墙面控制面板**固件：ESPHome 2026.12 + LVGL 9 全部 UI 编译进固件，通过 **ESPHome Native API** 与 Home Assistant 双向联动，无电池、无 MQTT、无通知推屏。

> **硬件资料来源**：实板引脚核对 / 板级参数 / **ASR-PRO 语音模块**接线整理在 [`hardware_docs/HCP_实板引脚核对.md`](hardware_docs/HCP_实板引脚核对.md)，本仓库对应 `hcp_firmware/board/board_hcp.yaml`。

### 与 HMP 的定位分工

**HCP 与 [HA Mobile Panel（HMP）](https://github.com/lambilly/HA-Mobile-Panel) 是一对姊妹项目**，按安装形态与通信方式分工、各自独立维护，共同接入同一套 Home Assistant：

| 维度 | **HCP（本项目）** | **[HMP](https://github.com/lambilly/HA-Mobile-Panel)** |
|---|---|---|
| 形态 | 固定 86 型墙面面板 | 移动面板（手持 / 可挪动摆放） |
| 电池 | 无电池，墙面 24V 供电 | 有 1S 锂电池，带电量显示 |
| 通信 | 仅内网 ESPHome Native API | 可外网 MQTT |
| 通知 | 无通知推屏 | 有通知推屏链路 |

墙面固定控制点用 HCP，手持移动与消息提醒用 HMP。

### 功能一览

- **31 个页面**：首次接入引导、开机加载页、首页（时钟 / 农历 / 天气含湿度 / 语音状态条 / 场景·灯光·窗帘·空调 4 方键 + 音乐、设置大卡）、场景 6 键、灯光（6 房间 + 27 灯，阳台含晾衣架三步循环）、窗帘（6 路）、空调（4 房间圆环控制）、音乐（客厅音乐绿色 / 书房音响粉色，双 Zone 音量）、设置 7 页、待机 / 屏保
- **待机与熄屏两段式**：待机超时 `1 / 3 / 5 分钟` + 独立「自动熄屏」开关（关 = 只待机不熄屏、背光不关；开 = 待机后再等同等时长熄屏）+ 唤醒方式（触摸 / 语音）
- **六主题六壁纸**：主题深蓝（默认）/ 灰黑 / 墨绿 / 暮紫 / 琥珀 / 酒红；壁纸星空（默认）/ 山水 / 极光 / 深海 / 夜幕 / 黎明；按钮、卡片、二级英文、缩略图边框随主题联动，卡片透明度可调，夜间模式手动降亮至 75%
- **一份固件通刷**：`name_add_mac_suffix: true`，设备名 / 实体 ID 按 MAC 后 6 位自动区分，共用一份 `factory.bin`；HA 采用后自动识别
- **配网**：首次开机热点 `HCP Hotspot <mac6>`（密码 `hcp12345`）→ 浏览器 `192.168.4.1` 填 2.4G WiFi（页面无需账号和密码）；未接入 HA 前始终停留在首次接入引导页
- **51 键配置免刷机**：HA 按设备下发 51 键「显示名 + 关联实体」到面板 NVS，配一个网页 [`config-builder.html`](hcp_firmware/release/config-builder.html) 填 MAC 即可导出自动化，改按键不用重编译
- **恢复出厂**：设置 → 系统信息 → 恢复出厂设置，二次确认后清空 WiFi 配网及全部界面偏好并重启，回到首次接入引导页（等同 HA 设备页 `Factory Reset`）
- **离线语音（可选）**：天问 ASR-PRO 核心板接 UART1（IO2=TX / IO1=RX，115200），拆 R9/R14 后接 4 根线；指令走 `text_sensor.ha_control_panel_<mac>_asr_cmd`
- **RGB 屏稳定性定稿**：`pclk=12MHz` / `bounce=10 行` / 单帧缓冲 / `0x3A=0x66`（18bit），静止稳定，触摸偶发极轻闪影属 ESP32-S3 并口硬件极限

## 界面预览

无需硬件即可看完整 UI：[`hcp_firmware/release/preview/index.html`](hcp_firmware/release/preview/index.html) —— 1:1 浏览器模拟器（480×480，可点击交互，右侧有快速跳页与状态演示），内嵌子集字体与模型，直接双击打开。

> 以下截图全部由该模拟器生成：`node hcp_firmware/tools/capture_screens.mjs`（480×480，存放在 [`docs/screenshots/`](docs/screenshots/)）。

### 主界面

| 首页 | 场景 |
| :---: | :---: |
| <img src="docs/screenshots/03_home.png" width="260" alt="首页"> | <img src="docs/screenshots/04_scene.png" width="260" alt="场景"> |
| **灯光** | **灯光 · 客厅** |
| <img src="docs/screenshots/05_light.png" width="260" alt="灯光"> | <img src="docs/screenshots/06_light_living.png" width="260" alt="客厅"> |
| **灯光 · 餐厅** | **灯光 · 主卧** |
| <img src="docs/screenshots/07_light_dining.png" width="260" alt="餐厅"> | <img src="docs/screenshots/08_light_master.png" width="260" alt="主卧"> |
| **灯光 · 次卧** | **灯光 · 书房** |
| <img src="docs/screenshots/09_light_second.png" width="260" alt="次卧"> | <img src="docs/screenshots/10_light_study.png" width="260" alt="书房"> |
| **灯光 · 阳台（晾衣架）** | **窗帘** |
| <img src="docs/screenshots/11_light_balcony.png" width="260" alt="阳台"> | <img src="docs/screenshots/12_curtain.png" width="260" alt="窗帘"> |
| **窗帘 · 餐厅** | **窗帘 · 书房** |
| <img src="docs/screenshots/13_curtain_dining.png" width="260" alt="窗帘餐厅"> | <img src="docs/screenshots/14_curtain_study.png" width="260" alt="窗帘书房"> |
| **窗帘 · 主卧** | **窗帘 · 次卧** |
| <img src="docs/screenshots/15_curtain_master.png" width="260" alt="窗帘主卧"> | <img src="docs/screenshots/16_curtain_second.png" width="260" alt="窗帘次卧"> |
| **窗帘 · 阳台左** | **窗帘 · 阳台右** |
| <img src="docs/screenshots/17_curtain_balcony_l.png" width="260" alt="阳台左"> | <img src="docs/screenshots/18_curtain_balcony_r.png" width="260" alt="阳台右"> |
| **空调 · 客厅** | **空调 · 主卧** |
| <img src="docs/screenshots/19_ac_living.png" width="260" alt="空调客厅"> | <img src="docs/screenshots/20_ac_master.png" width="260" alt="空调主卧"> |
| **空调 · 次卧** | **空调 · 书房** |
| <img src="docs/screenshots/21_ac_second.png" width="260" alt="空调次卧"> | <img src="docs/screenshots/22_ac_study.png" width="260" alt="空调书房"> |

### 音乐 · 设置 · 引导 · 启动

| 音乐播放页 | 设置 |
| :---: | :---: |
| <img src="docs/screenshots/23_music.png" width="260" alt="音乐"> | <img src="docs/screenshots/24_settings.png" width="260" alt="设置"> |
| **显示与亮度** | **待机与屏保** |
| <img src="docs/screenshots/25_settings_display.png" width="260" alt="显示与亮度"> | <img src="docs/screenshots/26_settings_standby.png" width="260" alt="待机与屏保"> |
| **个性化（主题 / 壁纸）** | **声音** |
| <img src="docs/screenshots/27_settings_personal.png" width="260" alt="个性化"> | <img src="docs/screenshots/28_settings_sound.png" width="260" alt="声音"> |
| **系统信息** | **硬件信息** |
| <img src="docs/screenshots/29_settings_system.png" width="260" alt="系统信息"> | <img src="docs/screenshots/30_settings_hardware.png" width="260" alt="硬件信息"> |
| **首次接入引导** | **开机加载页** |
| <img src="docs/screenshots/01_provision.png" width="260" alt="首次接入引导"> | <img src="docs/screenshots/02_boot.png" width="260" alt="开机加载页"> |

### 待机 / 屏保

| 待机屏保（环境 / 时钟 / 背景图三种样式） |
| :---: |
| <img src="docs/screenshots/31_standby.png" width="280" alt="待机屏保"> |

## 仓库结构

| 路径 | 说明 |
|---|---|
| `docs/screenshots/` | 模拟器全部页面截图（31 张，README 画廊用，`tools/capture_screens.mjs` 生成） |
| `hcp_firmware/release/` | **成品交付包**：`factory.bin`、使用说明、`config-builder.html`、UI 模拟器、ASRPRO 接线大图、HA 侧模板（不含源码） |
| `hcp_firmware/ha-control-panel-release.yaml` | 发行版主配置（GENERATED：无凭证 + 配网 + 引导页 + `dashboard_import`，由 `gen_release_firmware.py` 派生） |
| `hcp_firmware/ha-control-panel.yaml` | 自用版主配置（与发行版连接层一致，发行版仅多 `project` / `dashboard_import` 标记） |
| `hcp_firmware/board/board_hcp.yaml` | 板级定义：ST7701S 16bit RGB 并口、FT6336U 触摸、背光、UART、ASRPRO |
| `hcp_firmware/components/` | 自定义组件：`mipi_rgb`（RGB 屏稳定补丁）、`st77922_hph`、`uart_read_line_sensor`（ASRPRO 串口收行） |
| `hcp_firmware/ui_ha_control_panel/` | 全部 LVGL 页面 YAML、状态刷新脚本与字库配置 |
| `hcp_firmware/include/` | 运行时 C++ 头文件：51 键配置槽位 / NVS / 状态 / 主题 / 空调 / 音乐 / 农历 |
| `hcp_firmware/fonts/`、`hcp_firmware/assets/` | Noto Sans SC 与 Material Design Icons 字体、6 张壁纸、缩略图、窗帘插画 |
| `hcp_firmware/ha/` | 作者自用 HA 下发包（含真实 MAC 与实体，仅作格式参考；终端用户用 `config-builder.html` 生成） |
| `hcp_firmware/preview/index.html` | 1:1 浏览器 UI 模拟器成品 |
| `hcp_firmware/tools/` | 模拟器模板 `preview_template.html`、`gen_preview.py`、截图脚本 `capture_screens.mjs` 及各类生成 / 校验脚本 |
| `hardware_docs/` | 实板引脚核对、ASRPRO 接线大图、页面排版规范、厂家原理图 |
| `HCP_固件开发实录_论坛帖.md` | 开发过程实录（另有可一键复制网页版 `HCP_固件开发实录_一键复制.html`） |

## 硬件清单

| 项 | 型号 / 参数 |
|---|---|
| 开发板 | OSPTEK `devkit-touch_lcd_4-220v`，ESP32-S3-WROOM-1 `N16R8`（16MB Flash / 8MB octal PSRAM） |
| 屏幕 | ST7701S，16bit RGB 并口（`DB0` / `DB12` 悬空），480×480 方形，MADCTL `0x08`（`bgr`）；`COLMOD(0x3A)=0x66` |
| 同步与背光 | `PCLK=IO48`（12MHz）/ `DE=IO47` / `HSYNC=IO14` / `VSYNC=IO21` / `CS=IO45` / `BK=IO13`（SY7200 恒流 40mA） |
| 触摸 | FT6336U，I2C 地址 `0x38`（`SCL=IO4` / `SDA=IO5`），RC 自动复位 |
| 供电 | 24Vin → TPS54302 5V → TLV62569 3V3；LM66200 电源复用（USB / 24V）；J4 接 70mAh 备用电池 TP4057 |
| 音频 / 继电器 | `IO42` 一路 PWM 兼蜂鸣器与 NS4150B 功放（J3 喇叭）；`IO40` / `IO41` 经电源板 ULN2001 驱动继电器 1 / 2（24V） |
| 通信接口 | J1 Type-C（CH340K）；P1 2×8 排针接电源板（继电器 / RS485 / 24Vin / GND）；U4 THVD1406DR RS485 走 UART1 |

> 完整 GPIO 映射、连接器定义与显示问题排查见 [**`hardware_docs/HCP_实板引脚核对.md`**](hardware_docs/HCP_实板引脚核对.md)；ASRPRO 接线图见 [`hardware_docs/ASRPRO接线大图/`](hardware_docs/ASRPRO接线大图/)。

### 语音模块（天问 ASR-PRO，可选）

- 主板上没有 ASRPRO 插座，唯一可用 UART 是 **UART1（IO1 / IO2）**，但这两个脚经 **R9 / R14（0Ω）** 接到 RS485 收发器 U4；**必须拆 R9**（避免与 ASRPRO TX 抢电平），建议一并拆 R14
- 飞线 4 根：ESP `IO2(TX)` → ASRPRO `PB6(RX)`、ESP `IO1(RX)` ← ASRPRO `PB5(TX)`、共地 GND、供电取 **VIN_5V**（不要取 3V3 / 24Vin）
- 固件 `uart_read_line_sensor` 按行收指令 → 上报 `text_sensor.ha_control_panel_<mac>_asr_cmd`；提示音走板载蜂鸣器（IO42），无需改喇叭功放

## 快速开始（终端用户）

### 1. 烧录成品固件

1. 下载成品固件 [`hcp_firmware/release/ha-control-panel-firmware.factory.bin`](hcp_firmware/release/ha-control-panel-firmware.factory.bin)（当前仓内 bin 为 R20，7,087,600 字节；R21 新增「自动熄屏」开关，待重编译后替换）。
2. Type-C 线接电脑，用 [ESPHome Web](https://web.esphome.io) 选 **Install → Factory** 刷入（详见 [`hcp_firmware/release/使用说明.md`](hcp_firmware/release/使用说明.md)）。

### 2. 配网与接入 HA

1. 首次开机连热点 `HCP Hotspot XXXXXX`（XXXXXX 为设备 MAC 末 6 位，密码 `hcp12345`），浏览器打开 `192.168.4.1` 填自家 2.4G WiFi（页面无需账号和密码）。
2. HA → **设置 → 设备与服务 → ESPHome** → 采用 `ha-control-panel-xxxxxx`，HA 自动识别并接管（未接入前屏幕始终停留在首次接入引导页）。
3. 设置 → 系统信息 → 恢复出厂设置：二次确认后清空 WiFi 配网及全部界面偏好并重启，回到首次接入引导页；HA 设备页的 `Factory Reset` 效果相同，`Restart` 只重启不清偏好。

### 3. 按键配置（免刷机）

双击打开离线网页 [`hcp_firmware/release/config-builder.html`](hcp_firmware/release/config-builder.html)，填 MAC 后 6 位、改按键名并填自己 HA 的实体，导出 YAML 放入 HA `automations/` 并重载自动化 —— **改配置不用刷机**。

### 4. HA 侧集成

| 文件 | 部署位置 | 作用 |
|---|---|---|
| [`hcp_firmware/release/ha/hcp_scene_dispatch.yaml`](hcp_firmware/release/ha/hcp_scene_dispatch.yaml) | `packages/` 或 `automations/` | **必装**：场景键按实体 domain 自动分派服务（含晾衣架 open/close/stop） |
| [`hcp_firmware/release/ha/hcp_config_push.yaml`](hcp_firmware/release/ha/hcp_config_push.yaml) | `automations/`（示例） | 51 键显示名 + 实体下发（作者自用 MAC / 实体，供格式参考） |
| [`hcp_firmware/release/ha/hcp_state_push.yaml`](hcp_firmware/release/ha/hcp_state_push.yaml) | `automations/`（示例） | 51 字符状态串驱动按键配色 |

## Native API action 约定

配置与状态全部走 ESPHome Native API，存在面板 NVS，断电不丢；无 MQTT。

| action | 作用 | payload |
|---|---|---|
| `esphome.<设备>_set_panel_config` | 51 键名称 + 实体 | `v1|名|实体;名|实体;...` |
| `esphome.<设备>_set_panel_states` | 51 字符状态串驱动配色 | `-`/`0`/`1`/`C`/`H`/`A` |
| `esphome.<设备>_set_panel_weather` | 首页天气卡 | `cond|温度|湿度|天气中文` |
| `esphome.<设备>_set_panel_climate` | 空调详情 ×4 | `v2|设定|室温|湿度|风速|模式|睡眠|提示音|屏显;...` |
| `esphome.<设备>_set_panel_media` | 音乐详情 ×2 | `v2|状态|曲名|音量|循环|随机|电源;...` |

## ESPHome Dashboard 导入（开发者）

发行版主配置 [`hcp_firmware/ha-control-panel-release.yaml`](hcp_firmware/ha-control-panel-release.yaml) 已启用 `dashboard_import`，指向本仓库内的实际路径：

```yaml
dashboard_import:
  package_import_url: github://lambilly/HA-Control-Panel/hcp_firmware/ha-control-panel-release.yaml@main
  import_full_config: false
```

Dashboard 会按相对路径从 `hcp_firmware/` 拉取 `board/`、`components/`、`ui_ha_control_panel/`、`include/`、`fonts/`、`assets/` 等全部依赖。也可本地静态校验与编译：

```bash
cd hcp_firmware
python tools/check_ui_yaml.py
esphome compile ha-control-panel-release.yaml
```

## 重新生成模拟器与 README 截图

```bash
python hcp_firmware/tools/gen_preview.py          # 重建 hcp_firmware/preview/index.html（按 UI YAML + 字体表）
node hcp_firmware/tools/capture_screens.mjs       # 无头 Chrome 按使用动线截 31 张 480×480 PNG → docs/screenshots/
```

- `gen_preview.py`：解析 `hcp_firmware/ui_ha_control_panel/` 的页面与字体表，渲染进 `hcp_firmware/preview/index.html`（需 `pyyaml` 与 Pillow，模板见 `hcp_firmware/tools/preview_template.html`）
- `capture_screens.mjs`：用无头 Chrome 打开模拟器逐页调用 `showPage()` 并截取 `#screen` 区域（需本机 Chrome），供 README 画廊直接引用

## 版本与沿革

- 源码当前版本 **20261230-R21**（`HCP_BUILD=20261230-R21` / `esphome.comment: "${device_model} v1.0.0-R21 — ESPHome/Native API"`）；`release/` 内成品 `factory.bin` 为 **20261229-R20**
- R21：待机超时与熄屏解耦，新增独立「自动熄屏」开关（只待机不熄屏）
- R20：按 HMP 重做首次接入引导页停留 / adopt 逻辑；热点 `HCP Hotspot XXXXXX` 免密 `192.168.4.1`；恢复出厂等同整片 NVS 擦除；晾衣架三步循环；六主题六壁纸
- 仓库地址：`https://github.com/lambilly/HA-Control-Panel`
