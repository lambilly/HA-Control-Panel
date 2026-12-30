# HCP · HA Control Panel（86 型智能控制面板）

基于 **ESPHome 2026.12 + LVGL 9** 的 86 型墙面控制面板固件，适配 OSPTEK `devkit-touch_lcd_4-220v`（ESP32-S3-N16R8 / ST7701S 480×480 RGB 屏 / FT6336U 触摸 / 24V→5V+3V3 供电）。通信全部走 **ESPHome Native API**，无 MQTT；一份固件全屋通用，按 MAC 后缀自动区分设备与实体。

当前固件版本：**20261229-R20** · 仓库 `https://github.com/lambilly/HA-Control-Panel`
成品固件：[`hcp_firmware/release/ha-control-panel-firmware.factory.bin`](hcp_firmware/release/ha-control-panel-firmware.factory.bin)（R20）· 使用手册：[`hcp_firmware/release/使用说明.md`](hcp_firmware/release/使用说明.md)
固件工程根目录为 [`hcp_firmware/`](hcp_firmware/)，成品交付包为 [`hcp_firmware/release/`](hcp_firmware/release/)。
界面预览静态页：[`hcp_firmware/release/preview/index.html`](hcp_firmware/release/preview/index.html)（1:1 浏览器模拟器，可点击交互、可改配置离线预览）。

## 界面预览

以下截图均由 [`hcp_firmware/preview/index.html`](hcp_firmware/preview/index.html) 1:1 模拟器（480×480）按使用动线依次截取，可用 `node hcp_firmware/tools/capture_screens.mjs` 重新生成。

### 首次接入与启动

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/01_provision.png" width="240"><br><sub>首次接入引导（热点 / 192.168.4.1 / 免密）</sub></td>
    <td align="center"><img src="docs/screenshots/02_boot.png" width="240"><br><sub>开机加载页（等 HA 就绪）</sub></td>
  </tr>
</table>

### 首页与场景

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/03_home.png" width="240"><br><sub>首页：时钟 / 农历 / 天气 / 语音条 / 4 方键 + 音乐·设置</sub></td>
    <td align="center"><img src="docs/screenshots/04_scene.png" width="240"><br><sub>场景：回家 / 电视 / 休息 / 语音 / 离家 / 感应</sub></td>
  </tr>
</table>

### 灯光（6 房间 + 25 灯）

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/05_light.png" width="220"><br><sub>灯光总览</sub></td>
    <td align="center"><img src="docs/screenshots/06_light_living.png" width="220"><br><sub>客厅</sub></td>
    <td align="center"><img src="docs/screenshots/07_light_dining.png" width="220"><br><sub>餐厅（含 2 键）</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/08_light_master.png" width="220"><br><sub>主卧</sub></td>
    <td align="center"><img src="docs/screenshots/09_light_second.png" width="220"><br><sub>次卧</sub></td>
    <td align="center"><img src="docs/screenshots/10_light_study.png" width="220"><br><sub>书房</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/11_light_balcony.png" width="220"><br><sub>阳台（含晾衣架）</sub></td>
  </tr>
</table>

### 窗帘（6 路）

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/12_curtain.png" width="220"><br><sub>窗帘总览</sub></td>
    <td align="center"><img src="docs/screenshots/13_curtain_dining.png" width="220"><br><sub>餐厅</sub></td>
    <td align="center"><img src="docs/screenshots/14_curtain_study.png" width="220"><br><sub>书房</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/15_curtain_master.png" width="220"><br><sub>主卧</sub></td>
    <td align="center"><img src="docs/screenshots/16_curtain_second.png" width="220"><br><sub>次卧</sub></td>
    <td align="center"><img src="docs/screenshots/17_curtain_balcony_l.png" width="220"><br><sub>阳台左</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/18_curtain_balcony_r.png" width="220"><br><sub>阳台右</sub></td>
  </tr>
</table>

### 空调（4 房间，三级圆环控制）

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/19_ac_living.png" width="220"><br><sub>客厅</sub></td>
    <td align="center"><img src="docs/screenshots/20_ac_master.png" width="220"><br><sub>主卧</sub></td>
    <td align="center"><img src="docs/screenshots/21_ac_second.png" width="220"><br><sub>次卧</sub></td>
    <td align="center"><img src="docs/screenshots/22_ac_study.png" width="220"><br><sub>书房</sub></td>
  </tr>
</table>

### 音乐（客厅音乐绿色 / 书房音响粉色）

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/23_music.png" width="240"><br><sub>音乐播放页（双 Zone 音量 / 曲名 / 循环 / 随机 / 电源）</sub></td>
  </tr>
</table>

### 设置（6 个二级页）

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/24_settings.png" width="220"><br><sub>设置</sub></td>
    <td align="center"><img src="docs/screenshots/25_settings_display.png" width="220"><br><sub>显示与亮度</sub></td>
    <td align="center"><img src="docs/screenshots/26_settings_standby.png" width="220"><br><sub>待机与屏保</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/27_settings_personal.png" width="220"><br><sub>个性化（主题 / 壁纸）</sub></td>
    <td align="center"><img src="docs/screenshots/28_settings_sound.png" width="220"><br><sub>声音</sub></td>
    <td align="center"><img src="docs/screenshots/29_settings_system.png" width="220"><br><sub>系统信息</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/30_settings_hardware.png" width="220"><br><sub>硬件信息</sub></td>
  </tr>
</table>

### 待机 / 屏保

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/31_standby.png" width="240"><br><sub>待机 / 屏保（环境 / 时钟 / 背景图三种样式）</sub></td>
  </tr>
</table>

## 快速开始（终端用户）

1. 下载成品固件 [`hcp_firmware/release/ha-control-panel-firmware.factory.bin`](hcp_firmware/release/ha-control-panel-firmware.factory.bin)（R20，7,087,600 字节，一份通刷所有面板）。
2. Type-C 线接电脑，用 [ESPHome Web](https://web.esphome.io) 选 **Install → Factory** 刷入（详见 [`hcp_firmware/release/使用说明.md`](hcp_firmware/release/使用说明.md)）。
3. 首次开机连热点 `HCP Hotspot XXXXXX`（XXXXXX 为设备 MAC 末 6 位，密码 `hcp12345`），浏览器打开 `192.168.4.1` 填自家 2.4G WiFi（页面不设账号和密码）。
4. HA → **设置 → 设备与服务 → ESPHome** → 采用 `ha-control-panel-xxxxxx`，HA 自动识别并接管（未接入前屏幕始终停留在首次接入引导页）。
5. 双击打开离线网页 [`hcp_firmware/release/config-builder.html`](hcp_firmware/release/config-builder.html)，填 MAC 后 6 位、改按键名并填自己 HA 的实体，导出 YAML 放入 HA `automations/` 并重载自动化 —— **改配置不用刷机**。
6. HA 侧必装通用按键分派模板 [`hcp_firmware/release/ha/hcp_scene_dispatch.yaml`](hcp_firmware/release/ha/hcp_scene_dispatch.yaml)（放 `packages/` 或 `automations/`）。

## ESPHome Dashboard 导入（开发者）

发行版主配置 [`hcp_firmware/ha-control-panel-release.yaml`](hcp_firmware/ha-control-panel-release.yaml)（由 `python tools/gen_release_firmware.py` 从自用版派生）已启用 `dashboard_import`，指向本仓库内的实际路径：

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

## 目录结构

| 路径 | 说明 |
|---|---|
| `docs/screenshots/` | 模拟器全部页面截图（README 画廊用，`tools/capture_screens.mjs` 生成） |
| `hcp_firmware/release/` | **成品交付包**：factory.bin、使用说明、配置生成器、UI 模拟器、ASRPRO 接线大图、HA 侧模板（不含源码） |
| `hcp_firmware/ha-control-panel-release.yaml` | 发行版主配置（GENERATED：无凭证 + 配网 + 首次接入引导 + dashboard_import） |
| `hcp_firmware/ha-control-panel.yaml` | 自用版主配置（与发行版连接层一致，发行版仅多 project / dashboard_import 标记） |
| `hcp_firmware/board/` | 板级定义：RGB 屏、触摸、背光、UART |
| `hcp_firmware/components/` | 自定义组件：`mipi_rgb`（RGB 屏稳定补丁）、`uart_read_line_sensor`（ASRPRO 串口收行） |
| `hcp_firmware/ui_ha_control_panel/` | 全部 LVGL 页面、刷新脚本与字库配置 |
| `hcp_firmware/include/` | 运行时 C++ 头文件：配置槽位/NVS/状态/主题/空调/音乐/农历 |
| `hcp_firmware/fonts/`、`hcp_firmware/assets/` | 字体、壁纸、缩略图、窗帘插画 |
| `hcp_firmware/ha/` | 作者自用 HA 下发包（含真实 MAC 与实体，仅作格式参考；终端用户用 `config-builder.html` 生成） |
| `hcp_firmware/tools/` | 生成器与静态校验脚本（含 `capture_screens.mjs` 截图脚本） |
| `hardware_docs/` | 实板引脚核对、ASRPRO 接线大图、页面排版规范 |
| `HCP_固件开发实录_论坛帖.md` | 开发过程实录（另有可一键复制网页版） |

## 功能与通信协议

- **31 个页面**：首次接入引导、开机加载页、首页（时钟/农历/天气含湿度/语音状态条/4 方键 + 音乐、设置大卡）、场景（6 键）、灯光（总览 + 6 房间 + 25 灯，阳台含晾衣架三步循环）、窗帘（总览 + 6 路）、空调（4 房间圆环控制）、音乐（客厅音乐绿色 / 书房音响粉色，双 Zone）、设置 7 页、待机/屏保。
- **六主题六壁纸**：主题深蓝（默认）/ 灰黑 / 墨绿 / 暮紫 / 琥珀 / 酒红；壁纸星空（默认）/ 山水 / 极光 / 深海 / 夜幕 / 黎明；按钮、卡片、二级英文、缩略图边框随主题联动，卡片透明度可调，夜间模式手动降亮至 75%。
- **恢复出厂**：设置 → 系统信息 → 恢复出厂设置，二次确认后清空 WiFi 配网及全部界面偏好并重启，回到首次接入引导页（等同 HA 实体 `Factory Reset`）。
- **5 个 Native API action**（配置存面板 NVS，断电不丢）：

| action | 作用 | payload |
|---|---|---|
| `esphome.<设备>_set_panel_config` | 51 键名称 + 实体 | `v1|名|实体;名|实体;...` |
| `esphome.<设备>_set_panel_states` | 51 字符状态串驱动配色 | `-`/`0`/`1`/`C`/`H`/`A` |
| `esphome.<设备>_set_panel_weather` | 首页天气卡 | `cond|温度|湿度|天气中文` |
| `esphome.<设备>_set_panel_climate` | 空调详情 ×4 | `v2|设定|室温|湿度|风速|模式|睡眠|提示音|屏显;...` |
| `esphome.<设备>_set_panel_media` | 音乐详情 ×2 | `v2|状态|曲名|音量|循环|随机|电源;...` |

- **ASRPRO 语音模块（可选）**：UART1（IO2=TX / IO1=RX，115200），拆 R9/R14 后接 4 根线；指令走 `text_sensor.ha_control_panel_<mac>_asr_cmd`。

## 注意事项

- RGB 屏定稿参数 `pclk=12MHz` / `bounce=10 行` / 单帧缓冲 / 18bit；静止稳定，触摸偶发极轻闪影属 ESP32-S3 并口硬件极限。
- 配网热点 `HCP Hotspot XXXXXX`（密码 `hcp12345`，`192.168.4.1`），`web_server` 不设页面账号和密码；接入 HA 后建议关闭 `web_server` 并改热点密码。
- 本项目简称 **HCP**，与参考项目 HPH（大屏门户）、HSR（小屏遥控）各自独立；按键名称与关联实体基线以 HPH 源码为准。
