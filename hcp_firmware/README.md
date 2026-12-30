# HCP 固件工程（HA Control Panel · 86 型面板）

ESP32-S3-WROOM-1-N16R8 + 480×480 RGB 屏（ST7701S / FT6336），ESPHome + LVGL 9，480×480 全触控；**全部走 Native API（无 MQTT）**。

> 当前固件版本：**20261229-R20**（`HCP_BUILD=20261229-R20 RGB=12MHz/B10/F1 WDT=30s`）。
> 终端用户文档见 `release/使用说明.md`；对外发布见 `release/README.md`。
> 全部 31 个页面的模拟器截图见仓库根 [`README.md`](../README.md#界面预览)（`docs/screenshots/`，由 `node tools/capture_screens.mjs` 生成）。

## 目录结构

```
hcp_firmware/
├── ha-control-panel.yaml            自用主配置（预置 WiFi/key；设备名 ha-control-panel）
├── ha-control-panel-release.yaml    发行版主配置（GENERATED：无凭证/无 key/配网/恢复出厂/引导页）
├── board/board_hcp.yaml             板级配置（RGB 屏/触摸/背光/UART1=ASRPRO/蜂鸣器/继电器）
├── components/                      自定义组件
│   ├── mipi_rgb/                    RGB 屏驱动稳定补丁（bounce 10 行 / 去掉每圈 restart）
│   ├── uart_read_line_sensor/       ASR 串口按行接收（text_sensor hcp_asr_cmd）
│   └── st77922_hph/                 （HCP 不用，留档）
├── ui_ha_control_panel/             LVGL 页面 + 刷新脚本 + 字体表（共 21 个 yaml）
│   ├── ui_common.yaml               bottom_layer 全局壁纸、公共样式
│   ├── page_boot.yaml               开机加载页（仿 XS01：HA 图标 + Connecting + 旋转弧 + 品牌框）
│   ├── page_home.yaml               首页（R14 仿参考图：状态条+大时钟/农历+天气卡+语音条+4 方键+音乐/设置 2 大卡）
│   ├── page_scene.yaml              场景二级 6 键
│   ├── page_light.yaml              灯光二级 6 房间 + 三级 25 灯
│   ├── page_curtain.yaml            窗帘二级 6 房间 + 三级控制（大图标）
│   ├── page_climate.yaml            空调三级圆环（顶部 4 房间胶囊直接切换，默认主卧；设定/室温/风速/模式/提示音/屏显/关机）
│   ├── page_music.yaml              音乐二级 2 键 + 客厅音乐/书房音响三级播放页
│   ├── page_settings.yaml           设置首页 + 显示/待机/声音/个性化/系统信息/硬件信息 6 个二级页
│   ├── page_env.yaml                待机/屏保画面（三种待机样式）
│   ├── page_provision.yaml          首次接入引导页（仅发行版加载）
│   ├── fonts.yaml                   字体表（NotoSansSC-SemiBold + materialdesignicons）
│   ├── state_refresh.yaml           49 槽位状态联动配色（生成自 tools/gen_state_refresh.py）
│   ├── ac_detail_refresh.yaml       空调三级页刷新
│   ├── media_detail_refresh.yaml    音乐三级页刷新
│   ├── home_status_refresh.yaml     首页全量刷新（时钟/农历/天气卡/语音条/WiFi/校时/音乐卡/亮度）
│   ├── standby_refresh.yaml         待机画面刷新
│   ├── page_audio.yaml              空壳（音乐页已并入 page_music.yaml）
│   ├── cfg_text_inputs.yaml / cfg_boot_sync.yaml   旧方案 A（已弃用，保留可切回）
│   └── cfg_text_inputs_release.yaml 旧方案发行版（已弃用，仅留档）
├── include/                         运行时头文件
│   ├── hcp_config.h                 49 槽位表 + 默认名/默认实体（HCP_CFG_DEFAULT_NAME/ENTITY）
│   ├── hcp_cfg_runtime.h            单通道 set_panel_config 解析 + NVS 分块持久化
│   ├── hcp_runtime_state.h          状态/天气/语音状态/空调/音乐运行时数据
│   ├── hcp_lunar.h                  农历查表（2020-2055，首页「冬月十六」）
│   ├── hcp_ac_runtime.h / hcp_media_runtime.h
│   ├── hcp_prefs.h / hcp_charset.h
├── fonts/                           TTF 字体文件（2 个）
├── assets/backgrounds/              4 张 480×480 壁纸 + 生成脚本
├── ha/                              HA 侧自动化（自用部署，放 W:/packages/）
│   ├── hcp_config_push.yaml         按设备下发 49 键配置（set_panel_config）
│   ├── hcp_state_push.yaml          状态/天气/空调/音乐下发（set_panel_states 等）
│   ├── hcp_scene_dispatch.yaml      场景键事件按实体 domain 分派服务
│   └── hcp_input_text.yaml          默认值基线（生成脚本输入）
├── release/                         对外发布包
│   ├── README.md                    发布者/终端用户完整流程 + 文件清单
│   ├── 使用说明.md                   终端用户手册（配网/屏幕操作/设置/改配置/FAQ）
│   └── config-builder.html          配置生成器：填 MAC + 49 键名/实体 → 导出 HA 自动化（含状态联动）
├── tools/                           生成器与校验脚本
│   ├── gen_release_firmware.py      从自用配置派生发行版
│   ├── gen_preview.py               从 ui_ha_control_panel/*.yaml 生成浏览器 1:1 模拟器
│   ├── preview_template.html        模拟器模板
│   ├── gen_config_push.py           自用 4 台配置下发自动化
│   ├── gen_state_push.py            自用状态联动自动化
│   ├── gen_state_refresh.py         状态联动配色 C++（含模拟器配色基线）
│   ├── check_ui_yaml.py             静态校验（YAML/坐标/ID/字库）
│   ├── gen_cfg_text_inputs.py / gen_climate_page.py / gen_music_page.py / gen_settings_page.py / gen_state_ids.py
│   └── hcp_rgb_tune.py
├── preview/index.html               浏览器 1:1 硬件 UI 模拟器（31 页，可点击交互 + 配置后台）
└── hardware_docs 在仓库上级目录：HCP_实板引脚核对.md / ASRPRO接线大图/
```

## 当前状态（2026-12-24 R15）

- **34 个页面全部实现**，界面坐标/配色/图标 1:1 以 `ui_ha_control_panel/*.yaml` 为唯一来源；`preview/index.html` 由 `tools/gen_preview.py` 直接从 YAML 生成（含 MDI 图标字体），改完 UI 重跑一次即可同步模拟器。
- **RGB 屏稳定性**（2026-12-23 定稿）：`pclk=12MHz`、`pixel_mode 18bit (0x3A=0x66)`、`num_fbs=1`、`bounce=10 行`、`loop()` 去掉每圈 restart、`lvgl buffer_size=6%`、自用版关闭 `web_server`、`watchdog_timeout: 30s`；静止不跳、触摸偶发轻微闪影属当前硬件极限。
- **配置/状态下发**：ESPHome 侧零 `text` 配置实体，全部走 5 个 API action（`set_panel_config` / `set_panel_states` / `set_panel_weather` / `set_panel_climate` / `set_panel_media`），数据存本机 NVS。
- **HA 侧**：`ha/hcp_config_push.yaml`（配置）、`ha/hcp_state_push.yaml`（状态/天气/空调/音乐）、`ha/hcp_scene_dispatch.yaml`（场景键分派）→ 部署到 `W:/packages/`。
- **ASRPRO 语音**：UART1（IO2=TX / IO1=RX，115200）+ `uart_read_line_sensor` → `text_sensor.ha_control_panel_<mac>_asr_cmd`；接法/拆 R9 R14 见 `hardware_docs/ASRPRO接线大图/index.html`。
- **触屏反馈音**：GPIO42 LEDC + rtttl，默认关闭；ASR 提示音 `hcp_asr_ding`。
- 自用四台（客厅 a93720 / 主卧 / 次卧 / 书房）共用一份通用固件，`name_add_mac_suffix: true` 按 MAC 自动区分。

## 通用固件（一份 bin 刷所有设备）

```bash
esphome compile ha-control-panel.yaml    # 编译一次（R13 自用版）
esphome upload ha-control-panel.yaml     # 逐台 USB 刷，固件完全相同
```

- 设备名 `ha-control-panel-xxxxxx`，实体 `sensor.ha_control_panel_xxxxxx_wifi` 等自动带 MAC 后缀。
- 中文房间名只存本机偏好（设置→系统信息→设备名称），不影响 HA 实体 ID。

## 自用版 vs 发行版

- 自用版 `ha-control-panel.yaml`：预置 WiFi/key，自己刷自己用。
- 发行版 `ha-control-panel-release.yaml`：给别人刷，无凭证无 key → 开热点 `HCP Hotspot XXXXXX`（XXXXXX=MAC 末 6 位）/`hcp12345`、192.168.4.1（页面无需账号和密码）配网 → HA 采用自动生成独立 key → 屏幕进主界面 → `release/config-builder.html` 生成配置+状态两段自动化 → 下发。改 UI 只改自用版，然后 `python tools/gen_release_firmware.py` 重新派生。详见 `release/README.md` 与 `release/使用说明.md`。

## 浏览器模拟器（与硬件 UI 1:1）

```bash
cd hcp_firmware && python tools/gen_preview.py
# 打开 preview/index.html（双击即可；字体引用 ../fonts/，整目录一起用）
```

- 支持 `index.html#ac_0_page` 这类深链直接打开指定页面；右侧配置后台可改 51 键名称/实体并即时预览（灯光三级按房间分段，餐厅含槽位 49/50 两键）；可切壁纸/主题/待机样式。
- 状态配色逻辑与 `state_refresh.yaml` / `ac_detail_refresh.yaml` / `media_detail_refresh.yaml` / `standby_refresh.yaml` 一致。

## 校验与生成命令

```bash
python tools/check_ui_yaml.py            # UI YAML 静态校验（ID 唯一/坐标/字库覆盖）
python tools/gen_release_firmware.py     # 自用版 → 发行版
python tools/gen_preview.py              # UI YAML → 模拟器
python tools/gen_config_push.py          # 4 台配置下发自动化
python tools/gen_state_push.py           # 状态联动自动化
python tools/gen_state_refresh.py        # 状态配色 C++ 头
```

## 背景图转 C 数组

ESPHome `image:` 编译时自动把 PNG 转 RGB565 C 数组，无需手工转换；重生成图片：`python assets/backgrounds/gen_backgrounds.py`（需 Pillow）。
