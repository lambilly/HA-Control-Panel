# HCP · HA Control Panel（86 型智能控制面板）

基于 **ESPHome 2026.12 + LVGL 9** 的 86 型墙面控制面板固件，适配 OSPTEK `devkit-touch_lcd_4-220v`（ESP32-S3-N16R8 / ST7701S 480×480 RGB 屏 / FT6336U 触摸 / 24V→5V+3V3 供电）。通信全部走 **ESPHome Native API**，无 MQTT；一份固件通刷所有面板，按 MAC 后缀自动区分设备与实体。

当前发行版：**20261226-R61** · 仓库 `https://github.com/lambilly/HA-Control-Panel`
固件工程根目录为 [`hcp_firmware/`](hcp_firmware/)，成品交付包为 [`hcp_firmware/release/`](hcp_firmware/release/)。

## 快速开始（终端用户）

1. 下载成品固件 [`hcp_firmware/release/ha-control-panel-firmware.factory.bin`](hcp_firmware/release/ha-control-panel-firmware.factory.bin)。
2. Type-C 线接电脑，用 [ESPHome Web](https://web.esphome.io) 选 **Install → Factory** 刷入（详见 [`hcp_firmware/release/使用说明.md`](hcp_firmware/release/使用说明.md)）。
3. 首次开机连热点 `HCP Setup`（密码 `hcp12345`），浏览器打开 `192.168.4.1` 填自家 2.4G WiFi。
4. HA → **设置 → 设备与服务 → ESPHome** → 采用 `ha-control-panel-xxxxxx`，HA 自动生成独立 key。
5. 双击打开离线网页 [`hcp_firmware/release/config-builder.html`](hcp_firmware/release/config-builder.html)，填 MAC 后 6 位、改按键名并填自己 HA 的实体，导出 YAML 放入 HA `automations/` 并重载自动化 —— **改配置不用刷机**。
6. HA 侧必装通用按键分派模板 [`hcp_firmware/release/ha/hcp_scene_dispatch.yaml`](hcp_firmware/release/ha/hcp_scene_dispatch.yaml)（放 `packages/` 或 `automations/`）。

> [`hcp_firmware/release/preview/index.html`](hcp_firmware/release/preview/index.html) 是 1:1 浏览器 UI 模拟器；[`hcp_firmware/release/ASRPRO接线大图/index.html`](hcp_firmware/release/ASRPRO接线大图/index.html) 是可选语音模块的拆电阻/飞线教程。

## ESPHome Dashboard 导入（开发者）

发行版主配置 [`hcp_firmware/ha-control-panel-release.yaml`](hcp_firmware/ha-control-panel-release.yaml) 已启用 `dashboard_import`，指向本仓库内的实际路径：

```yaml
dashboard_import:
  package_import_url: github://lambilly/HA-Control-Panel/hcp_firmware/ha-control-panel-release.yaml@main
  import_full_config: false
```

Dashboard 会按相对路径从 `hcp_firmware/` 拉取 `board/`、`components/`、`ui_ha_control_panel/`、`include/`、`fonts/`、`assets/` 等全部依赖。也可本地编译：

```bash
cd hcp_firmware
python tools/check_ui_yaml.py
esphome compile ha-control-panel-release.yaml
```

自用版 `hcp_firmware/ha-control-panel.yaml`（预置 WiFi / API key）保持独立，发行版由 `python tools/gen_release_firmware.py` 派生，不直接编辑发行版配置。

## 目录结构

| 路径 | 说明 |
|---|---|
| `hcp_firmware/release/` | **成品交付包**：factory.bin、使用说明、配置生成器、UI 模拟器、ASRPRO 接线大图、HA 侧模板（不含源码） |
| `hcp_firmware/ha-control-panel-release.yaml` | 发行版主配置（无 `!secret`，配网 + 首次接入引导 + dashboard_import） |
| `hcp_firmware/ha-control-panel.yaml` | 自用版主配置（来源配置，由生成器派生发行版） |
| `hcp_firmware/board/` | 板级定义：RGB 屏、触摸、背光、UART |
| `hcp_firmware/components/` | 自定义组件：`mipi_rgb`（RGB 屏稳定补丁）、`uart_read_line_sensor`（ASRPRO 串口收行） |
| `hcp_firmware/ui_ha_control_panel/` | 全部 LVGL 页面、刷新脚本与字库配置 |
| `hcp_firmware/include/` | 运行时 C++ 头文件：配置槽位/NVS/状态/主题/空调/音乐/农历 |
| `hcp_firmware/fonts/`、`hcp_firmware/assets/` | 字体、壁纸、缩略图、窗帘插画 |
| `hcp_firmware/ha/` | 作者自用 HA 下发包（含真实 MAC 与实体，仅作格式参考；终端用户用 `config-builder.html` 生成） |
| `hcp_firmware/tools/` | 生成器与静态校验脚本 |
| `hardware_docs/` | 实板引脚核对、ASRPRO 接线大图、页面排版规范 |
| `HCP_固件开发实录_论坛帖.md` | 开发过程实录（另有可一键复制网页版） |

## 功能与通信协议

- **32 个页面**：首页（时钟/农历/天气含湿度/语音状态条/4 方键 + 音乐、设置大卡）、场景、灯光（6 房间 + 25 灯）、窗帘（6 房间）、空调（4 房间 + 详情控制）、音乐（客厅音乐绿色 / 书房音响粉色）、设置 6 页、待机/屏保、首次接入引导。
- **四主题四壁纸**：深蓝（默认）/ 灰黑 / 墨绿 / 暮紫；星空（默认）/ 山水 / 极光 / 深海；按钮、卡片、二级英文、缩略图边框随主题联动，卡片透明度可调，夜间亮度 50%。
- **5 个 Native API action**（配置存面板 NVS，断电不丢）：

| action | 作用 | payload |
|---|---|---|
| `esphome.<设备>_set_panel_config` | 49 键名称 + 实体 | `v1|名|实体;名|实体;...` |
| `esphome.<设备>_set_panel_states` | 49 字符状态串驱动配色 | `-`/`0`/`1`/`C`/`H`/`A` |
| `esphome.<设备>_set_panel_weather` | 首页天气卡 | `cond|温度|湿度|天气中文` |
| `esphome.<设备>_set_panel_climate` | 空调详情 ×4 | `v2|设定|室温|湿度|风速|模式|睡眠|提示音|屏显;...` |
| `esphome.<设备>_set_panel_media` | 音乐详情 ×2 | `v2|状态|曲名|音量|循环|随机|电源;...` |

- **ASRPRO 语音模块（可选）**：UART1（IO2=TX / IO1=RX，115200），拆 R9/R14 后接 4 根线；指令走 `text_sensor.ha_control_panel_<mac>_asr_cmd`。

## 注意事项

- RGB 屏定稿参数 `pclk=12MHz` / `bounce=10 行` / 单帧缓冲 / 18bit；静止稳定，触摸偶发极轻闪影属 ESP32-S3 并口硬件极限。
- 首次接入 `web_server` 账号密码固定 `admin` / `hcp12345`，采用后建议关闭或修改。
- 本项目简称 **HCP**，与参考项目 HPH（大屏门户）、HSR（小屏遥控）各自独立；按键名称与关联实体基线以 HPH 源码为准。
