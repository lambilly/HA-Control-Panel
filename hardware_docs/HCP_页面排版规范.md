# HCP 页面排版规范（480×480 方屏）

> HCP = HA Control Panel，`D:/HA Control Panel`，86 型智能控制面板。
> 固件走 ESPHome，通信全部走 Native API，不用 MQTT。
> 页面从参考面板的 18 页精简到 12 页，坐标从 480×320 横屏改为 480×480 方屏。

## 一、全局规范

| 项 | 值 |
|---|---|
| 画布 | 480 × 480（方屏） |
| 背景色 | `0x0A0F18`（近黑蓝） |
| 屏幕 | ST7701S 480×480 RGB（驱动需在 ESPHome 验证） |
| 触屏 | FT6336U（HCP 是 st77922 TDDI / HSR 是 ft63x6，代码不可照搬） |
| 顶栏 | 高 44；返回键 x8 y4 w52 h36；标题 x68 y12；时间 top_mid；天气 top_right |
| 内容区 | x10 y56 w460 h414 |
| **首页/宫格页两列** | **x=10/246，列宽 225，列间距 10**（首页改 2 列×3 行，解决方屏下方留白） |
| **首页/宫格页三行** | **y=56/195/334，行高 129，行间距 10** |
| **二级页铺满规则** | 只列实际存在的条目，不为凑数虚构：**6 键 = 2 列×3 行**；**4 键 = 2 列×2 行**（行高按可用高度等分，不固定 129）；**2/3 键 = 左右横排，单行占满高度**；5 键按 2×3 排且末格跨整行。任何键数都不得留空白区 |
| 详情页两列 | x=10/246，列宽 225 |
| 四列卡 | x=10/128/246/364，列宽 107 |
| 卡片圆角 | radius 12（宫格）/ 8（小卡） |
| 卡片底色 | `0x16345C`，边框 `0x2A5A8C` 1px（有背景图时改为半透明） |
| 顶色条 | 卡内 y4 w205 h4 radius4（随列宽），颜色=该键主题色 |
| **背景图** | 480×480 PNG/JPG 置于页面最底层 img；宫格卡改用半透明底色 `0x16345CCC` 叠加，保证文字可读 |

### 功能配色（顶色条 + 图标同色）

| 功能 | 色值 |
|---|---|
| 场景 | `0x59D98B` 绿 |
| 灯光 | `0xFFA726` 橙 |
| 窗帘 | `0xB39DFF` 紫 |
| 空调 | `0x4FC3F7` 蓝 |
| 音乐（客厅音乐） | `0x59D98B` 绿 |
| 设置（原音响位） | `0x90A4AE` 蓝灰（中性色，区别于功能键） |

> 注意：参考面板首页"音乐"宫格是粉色，HCP 按用户约定改为音乐绿。
> 首页第六键已由"音响"改为"设置"（2026-12-17）；书房音响收回音乐二级菜单，从音乐页进入。

### 页面清单（12 页）

| 页面 id | 来源 | 说明 |
|---|---|---|
| `home_page` | 移植 | 一级首页：顶栏 + **2列×3行** 六宫格（场景/灯光/窗帘/空调/音乐/**设置**），带背景图 |
| `scene_page` | 移植 | 场景宫格（回家/电视/休息/语音/离家/感应） |
| `light_page` | 移植 | 灯光宫格 |
| `light_detail_page` | 移植 | 灯光三级页：该房间每一盏具体灯的开关格（点击 light/toggle） |
| `curtain_page` | 移植 | 窗帘宫格 |
| `curtain_detail_page` | 移植 | 窗帘详情：开/停/关 + 开合度 |
| `climate_page` | 移植 | 空调四卡（2×2） |
| `climate_detail_page` | 移植 | 空调详情：温度/风速/模式 |
| `music_page` | 移植 | 客厅音乐页（绿）；内含客厅音乐/书房音响两个入口 |
| `audio_page` | 移植 | 书房音响页（粉）；从音乐页进入 |
| `env_page` | 移植 | 环境页，作待机画面 |
| `settings_page` | **新增** | 设置中心主页（列表式）：显示/待机/声音/个性化/系统/高级 |
| `settings_display` | **新增** | 显示与亮度：亮度滑杆/自动亮度/夜间模式/字体大小 |
| `settings_standby` | **新增** | 待机与屏保：屏保开关/待机样式/熄屏超时/唤醒方式 |
| `settings_sound` | **新增** | 声音：提示音音量/触摸音/语音提示音 |
| `settings_personal` | **新增** | 个性化：主题风格/首页背景图选择 |
| `settings_system` | **新增** | 系统信息：设备名/版本/IP/WiFi/运行时长/重启/检查更新 |

### 已砍掉的 6 页

`overview_page`（概览，用户不要）、`dashboard_page`（家居动态）、`network_page`（网络动态）、`system_page`（系统信息）、`notify_page`（通知）、`music_menu_page`（音响提到首页后取消二级菜单，音乐/音响直达三级页）。

砍掉的页里 dashboard/network/notify 都依赖 HA/MQTT 数据，HCP 走纯 Native API 后不再需要。

## 二、各页面排版

### 0. 按键名称与实体映射（HCP 原样，禁止自行生成）

来源为同源代码（参考面板工程）。下表为 HCP 必须沿用的按键名与实体；三台同机时实体 ID 前缀按 `多机固件实体ID规范.md` 处理，但**名称与实体本体不得改写**。

| 页面 | HCP 按键名 | HCP 关联实体 |
|---|---|---|
| scene | 回家 | `button.quick_home`（button/press） |
| scene | 电视 | `switch.dian_shi_kai_guan`（switch/toggle） |
| scene | 休息 | `button.quick_rest`（button/press） |
| scene | 语音 | `switch.voice_auto`（switch/toggle） |
| scene | 离家 | `button.quick_leave`（button/press） |
| scene | 感应 | `switch.motion_auto`（switch/toggle） |
| light | 客厅 / 餐厅 / 主卧 / 次卧 / 书房 / 阳台 | `light.ke_ting_deng_guang` / `light.can_ting_deng_guang` / `light.zhu_wo_deng_guang` / `light.ci_wo_deng_guang` / `light.shu_fang_deng_guang` / `light.yang_tai_deng_guang` |
| curtain | 餐厅 | `cover.sonoff_100237ed13` |
| curtain | 书房 | `cover.shufang_curtain` |
| curtain | 主卧 | `cover.lumi_hmcn02_ecb8_curtain` |
| curtain | 次卧 | `cover.ciwo_curtain` |
| curtain | 阳台左 | `cover.ronco_rc120_aef1_curtain` |
| curtain | 阳台右 | `cover.ronco_rc120_aff2_curtain` |
| climate | 客厅 / 主卧 / 次卧 / 书房 | `climate.208907215082288_climate` / `climate.208907213270301_climate` / `climate.210006724901473_climate` / `climate.210006724901502_climate` |
| music | 客厅音乐 | `media_player.esplayer_main` |
| music | 书房音响 | `media_player.hifi_usb_audio` |
| 本机设置 | 亮度 / 熄屏超时 / 自动休眠 | HCP 本机实体名 `Brightness` / `Sleep Timeout` / `Auto Sleep`（number/switch，10~100 / 15~900 / 默认开） |
| env | 室内温度 / 室内湿度 / PM2.5 / 室外温度 / 今日用电 / 在线设备 | `page_env.yaml` 六项名称；仅室内温度、今日用电接了实体，其余显示 `--` |

> 首页"设置"键是按用户要求替换原第六键"概览"，属于唯一例外；其余按键名一律以上表为准。

**场景键不用"一键一脚本"，统一按实体 domain 分派（HCP）**：面板按键经 Native API 发 `hcp_scene_press`（带 slot 0~5），HA 侧 `hcp_firmware/ha/hcp_scene_dispatch.yaml` 读取该键 `input_text` 关联的实体，按 domain 自动选服务——`switch.*`→toggle、`button.*`→press、`script.*`→turn_on、`scene.*`→turn_on、`light/cover/fan`→toggle、`media_player.*`→media_play_pause。这样后台把某键从 `script.*` 改成 `switch.*`（或反向）都自动适配，固件和自动化都不用改，真正免刷机。感应/语音因此直接用全屋实体 `switch.motion_auto` / `switch.voice_auto`，不再套 `script.hcp_scene_*`。其余场景键同样是全屋实体（`button.quick_home`、`switch.dian_shi_kai_guan`、`button.quick_rest`、`button.quick_leave`）。
>
> 注：HSR / HPH(HTH) 的脚本按各自硬件独立维护，本次调整仅限 HCP，不同步、不互改。

### 1. home_page 首页（2列×3行 + 背景图）

顶栏：天气/日期/时间/WiFi/电量。内容区 **2 列×3 行**六宫格，格子拉高填满方屏、不再下方留白：

| 位置 | 第一列 x=10 | 第二列 x=246 |
|---|---|---|
| 第一行 y=56 | 场景 绿 | 灯光 橙 |
| 第二行 y=195 | 窗帘 紫 | 空调 蓝 |
| 第三行 y=334 | 音乐 绿 | **设置 蓝灰** |

**背景图**：480×480 图片置于页面最底层，宫格卡改半透明底色叠加；设置键取代原音响位。
点任一宫格直达对应页面；音乐页内含客厅音乐/书房音响两个入口，音响不再占首页格。

> **命名与实体铁律**：所有按键名称与关联实体一律照抄同源代码，不自行产生。唯一例外是首页第六键按用户要求由"概览"换成"设置"。

### 2. scene_page 场景

顶栏 + 返回键。2 列×3 行六宫格（HCP 原名与配色）：
左列自上而下：回家（橙）/ 休息（紫）/ 离家（红）；右列自上而下：电视（绿）/ 语音（青）/ 感应（黄）。

### 3. light_page 灯光

顶栏 + 返回键。2 列×3 行六宫格，HCP 原名：客厅 / 餐厅 / 主卧 / 次卧 / 书房 / 阳台。点格子进 light_detail。

### 4. light_detail_page 灯光三级页（具体灯开关）

顶栏 + 返回（回灯光二级）+ 标题「房间 · 灯光」。**不是调光滑杆**——照抄参考工程 `page_light.yaml`，列出该房间的每一盏具体灯，每格一个开关，点击走 `light/toggle`（开=橙 `0xFFA726` / 关=灰 `0x8AA6C8`，顶部装饰线同步）。按实际灯数铺满整屏，格子数/名称/实体如下（24 个灯格 + 1 个晾衣架格）：

| 房间 | 格数 | 布局 | 灯格（名称 → 实体） |
|---|---|---|---|
| 客厅 | 6 | 2列×3行 | 客厅灯→`light.leishi_cn_694931244_eps127_s_2_light`；灯带→`light.ke_ting_deng_dai_switch`；筒灯→`light.ke_ting_tong_deng_switch`；电视柜灯→`light.giot_cn_1164944634_v8ssm_s_2_light`；橱柜灯→`light.chu_gui_deng_switch`；过道灯→`light.yeelink_cn_1080427331_light3_s_2` + `light.yeelink_cn_1080841090_light3_s_2_2`（双灯组，两盏都 toggle） |
| 餐厅 | 4 | 2列×2行 | 餐厅灯→`light.leishi_cn_675034737_eps127_s_2_light`；灯带→`light.can_ting_deng_dai_switch`；酒柜灯→`light.jiu_gui_deng_switch`；筒灯→`light.can_ting_tong_deng_switch` |
| 主卧 | 6 | 2列×3行 | 主卧灯→`light.leishi_cn_572941863_eps127_s_2_light`；灯带→`light.zhu_wo_deng_dai_switch`；筒灯→`light.zhu_wo_tong_deng_switch`；玄关灯→`light.zhu_wo_xuan_guan_deng`；床头灯→`light.tuodi_cn_1200065207_tdssd_s_2_light`；主卫灯→`light.zhu_wei_deng_guang`（按用户要求新增，取自 HA 实体注册表，别名"主卫所有的灯"） |
| 次卧 | 3 | 左右横排 | 次卧灯→`light.leishi_cn_672677652_eps127_s_2_light`；床头灯→`light.tuodi_cn_1200065230_tdssd_s_2_light`；筒灯→`light.ci_wo_tong_deng_switch` |
| 书房 | 3 | 左右横排 | 书房灯→`light.leishi_cn_672663904_eps127_s_2_light`；床头灯→`light.tuodi_cn_1200065997_tdssd_s_2_light`；台灯→`light.yeelink_cn_61869209_lamp1_s_2_light` |
| 阳台 | 3 | 左右横排 | 灯带→`light.yang_tai_deng_dai_switch`；阳台灯→`light.mrbond_m33a_a862_light`；晾衣架→`cover.mrbond_cn_648935133_m33a_s_2_airer`（非灯，短按循环 待机→上升(`open_cover`)→下降(`close_cover`)→暂停(`stop_cover`)，图标/配色随动作态：绿/粉/橙） |

- 图标类别与参考工程一致：主灯 / 筒灯 / 灯带 / 柜灯 / 床头灯 / 台灯 / 晾衣架。
- 灯态由下行数据帧 `lg0..lg23` 回灌（组灯任一盏亮即算开）；点格后本地乐观翻转，不等回程。
- 二级房间卡**短按进三级灯格页，长按关整间房灯**（`light/turn_off` 组实体 `light.<房间>_deng_guang`）。

### 5. curtain_page 窗帘

顶栏 + 返回键。2 列×3 行六宫格，原名：餐厅 / 书房 / 主卧 / 次卧 / 阳台左 / 阳台右（实际有 6 个窗帘，不是硬凑）。格子按内容区高度等分铺满。点格子进详情，详情按钮沿用"打开 / 暂停 / 关闭"。

### 6. curtain_detail_page 窗帘详情

顶栏 + 返回。方屏按上→下铺满：

1. **中心状态卡**：大号窗帘图标 + 状态文字（已打开/打开中=黄 `0xFFD54F`、已关闭/关闭中=紫 `0xB39DFF`、已暂停=灰 `0x8AA6C8`；只有图标上色、状态文字白），下方标 cover 实体与帘型。次卧/书房是上下拉百叶，其余对开布帘，图标形态不同。
2. **属性双卡**：开合度（`cover.current_position`）+ 帘状态文字。
3. **控制三键**：打开 / 暂停 / 关闭 → `cover/open_cover`、`cover/stop_cover`、`cover/close_cover`（点后本地乐观刷新状态，命令态 15s 后按数据帧回落）。
4. **环境信息 6 格**：室内温度 `sensor.miaomiaoc_cn_blt_3_1f308atcc4o01_t2_temperature_p_2_1`、室外温度 `weather.tian_qi`、室内湿度 `--`、PM2.5 `--`、今日用电 `sensor.tasmota_energy_today`、在线设备 `sensor.tplink_guard_phone_online_count`（未接实体显示 `--`），用来填满方屏下半部。

关联 cover 实体（照抄参考工程）：餐厅 `cover.sonoff_100237ed13` / 书房 `cover.shufang_curtain` / 主卧 `cover.lumi_hmcn02_ecb8_curtain` / 次卧 `cover.ciwo_curtain` / 阳台左 `cover.ronco_rc120_aef1_curtain` / 阳台右 `cover.ronco_rc120_aff2_curtain`。

### 7. climate_page 空调

顶栏 + 返回。2×2 四卡，原名：客厅 / 主卧 / 次卧 / 书房（实际只有 4 台空调，按实际条目铺满）。每卡显示当前温度。方屏上比原 4 列竖卡更舒展。

### 8. climate_detail_page 空调详情

顶栏 + 返回。方屏按上→下铺满（控件与实体全部照抄参考工程 `page_climate.yaml`）：

1. **设定温度双卡**：`−`/`+`（16~32℃）调设定温度 → `climate/set_temperature`；右侧**当前室温**（各空调自带 sensor，见下表）。
2. **风速四档**：静音 / 低档 / 中档 / 高档 → `climate/set_fan_mode`（`silent`/`low`/`medium`/`high`）。
3. **提示音 / 屏显**两个开关（该空调自带 switch，见下表）。
4. **模式四键**：制冷 / 制热 / 风速 / 关机 → `climate/set_hvac_mode`（cool/heat）/风速循环/`turn_off`。
5. **环境信息 6 格**：同窗帘详情，填满方屏下半部。

每台空调真实实体（照抄 `hph_display_push.yaml`，设备号即 climate 实体中间段）：

| 房间 | climate 实体 | 当前室温 sensor | 提示音 switch | 屏显 switch |
|---|---|---|---|---|
| 客厅 | `climate.208907215082288_climate` | `sensor.208907215082288_indoor_temperature` | `switch.208907215082288_prompt_tone` | `switch.208907215082288_screen_display_alternate` |
| 主卧 | `climate.208907213270301_climate` | `sensor.208907213270301_indoor_temperature` | `switch.208907213270301_prompt_tone` | `switch.208907213270301_screen_display_alternate` |
| 次卧 | `climate.210006724901473_climate` | `sensor.210006724901473_indoor_temperature` | `switch.210006724901473_prompt_tone` | `switch.210006724901473_screen_display_alternate` |
| 书房 | `climate.210006724901502_climate` | `sensor.210006724901502_indoor_temperature` | `switch.210006724901502_prompt_tone` | `switch.210006724901502_screen_display_alternate` |

### 9. music_page 客厅音乐（绿）

首页"音乐"进入后先到**二级菜单**（HCP `page_music_menu.yaml`）：客厅音乐（绿）/ 书房音响（粉）**左右两键横排、铺满整屏**，各占半屏宽、全高，大圆图标在上、名称在下，副标题为实体 ID。
点入口进三级播放器页（沿用 HCP `page_music.yaml` / `page_audio.yaml` 结构）：左侧封面块（喇叭图标 + `MUSIC` / `AUDIO`）+ 右侧曲名/状态/音量条 + 底部上一首/播放/下一首三键。曲名/状态默认沿用 HCP 的"客厅电视 / 已暂停"，实际由 HA 推送覆盖。

### 10. audio_page 书房音响（粉）

结构同 music_page，粉色系，封面块图标同为喇叭 F04C3。

### 11. env_page 环境（待机画面）

大字时钟 + 日期；室内温湿度双卡 + 室外天气卡；PM2.5 一行；"轻触唤醒"提示。
待机时背光压到低亮度（如 20%），触摸/语音/人体感应唤醒回首页。

### 12. 设置中心（新增，7 页）

参考量产面板（Aqara 妙控屏 / 华为中控屏 / HDL 面板 / 车机）的成熟结构：**主页为分组列表式菜单**（每行彩色圆图标 + 名称 + `>` 进二级页），而非把控件平铺一页。入口：首页"设置"宫格直达 `settings_page`。

**settings_page 设置主页**：列表 6 项（显示与亮度 / 待机与屏保 / 声音 / 个性化·背景图 / 系统信息 / 高级），底部"保存并退出"。

**settings_display 显示与亮度**：亮度滑杆 10–100%（number `Brightness`）+ 自动亮度开关（预留，需光敏硬件当前无）+ 夜间模式（22:00–6:00 降亮度，switch）+ 字体大小（标准/大）。

**settings_standby 待机与屏保**：待机屏保开关 + 待机样式（环境/时钟/背景图三选一）+ 熄屏超时（30/60/120s/从不，number `Sleep Timeout`）+ 唤醒方式（触摸/语音/人体）。

**settings_sound 声音**：提示音音量滑杆 + 触摸反馈音开关 + 语音识别提示音开关。ASRPRO 不接喇叭，提示音走本机蜂鸣器。

**settings_personal 个性化**：主题风格（深蓝/暖灰/极简）+ 首页背景图（深色 3 张：星空/山水/几何；亮丽 3 张：极光/日落/霓虹，缩略图选中置于底层、宫格半透明叠加）。

**settings_system 系统信息**：设备名/固件版本/IP/WiFi 信号/运行时长（只读 sensor）+ 重启设备 / 检查更新按钮。高级页放恢复出厂、12·24 小时制。

参数沿用同源代码（brightness 10~100 step5 初值80；sleep_timeout 15~900 step5 初值60；auto_sleep 默认开）。全部走 Native API 原生实体，无 MQTT。

## 三、状态流转

```
使用中（亮度=设置值）
  └─无操作 N 秒→ 环境待机页（亮度=待机亮度）
        └─再无操作 M 秒→ 熄屏（背光=0）
              └─触摸/语音/人体感应→ 亮屏回首页
```

## 四、Native API 实体（无 MQTT）

**通用固件直刷**：主配置 `ha-control-panel.yaml` 只编译一次，四台（客厅/主卧/次卧/书房）刷完全相同的 bin。靠 `name_add_mac_suffix: true` 用 MAC 后 3 字节自动加后缀区分：设备名 `ha-control-panel-xxxxxx`，实体 ID `sensor.ha_control_panel_xxxxxx_wifi_rssi`。中文房间名只在屏幕 UI 显示、存本机 preferences，不影响 HA 侧英文 ID。一台一个 key 与"一份固件直刷"二选一：按直刷要求四台共用一个 `api_key`。
MQTT 主题规范对 HCP 作废。ASR 语音指令也走 Native API（不再用 `esphome/ha-smart-remote/asr` 主题）。

## 四·五、运行时配置（方案 A · HA 按设备下发 · 每台独立 · 免重编译）

> 架构决策（2026-12-18）：采用 B 档能力（后台可改按键名+实体绑定）+ 配置放 HA 侧。参考 AVATTO 原生 HA 面板与 snailll2 三个项目（Konke/摩派Lite/Zero3，均为 Linux 面板、Web 后台读 JSON 配置）；HCP 是 ESPHome+RTOS，照搬不可行，改为在 ESPHome 上补一层"运行时配置"。
>
> **方案 A（2026-12-18 定稿）**：最初设计为固件用 `homeassistant` text_sensor 读一批【全局共享】`input_text.hcp_*`，四台读同一份、无法各自配置。改为反向——固件暴露【本机 text_input】（entity_id 带 MAC 后缀 → 四台天然隔离），HA 按设备名下发配置到对应面板，面板存本机 NVS。**一份通用 BIN 直刷四台、四台配置各自独立。**

- **固定项**：页面数量、按键数量、布局坐标一律编译期固定，后台**不能**改布局。
- **可配置项**：每个按键的「显示名称」与「关联实体」。重点三级页（灯光 25 格 + 音乐 2），另含二级宫格 22 项，共 **49 键 × 2 = 98** 个配置项。
- **铁律关系**：默认值 = 参考工程原名/原实体（`include/hcp_config.h` 的 `HCP_CFG_DEFAULT_*`），下发有值才覆盖。撤销覆盖即回到铁律基线。
- **未绑定规则**：某键实体被置为空串 → 该按键画灰色**虚线格**并显示"未绑定"，点击 toast 提示去后台配置，不发任何控制。
- **固件本机实体**：`ui_ha_control_panel/cfg_text_inputs.yaml`（生成）定义 98 个本机 `text_input`：`text_input.ha_control_panel_<mac>_cfg_<slug>_name/_entity`，`restore_value: true` 存 NVS、重启不丢。on_value → 写 `cfg_names/cfg_entities` + 标脏重绘；开机由 `cfg_boot_sync.yaml` 把已恢复的 state 灌回数组。槽位号与 `include/hcp_config.h` 一一对应。
- **HA 侧下发**：`ha/hcp_config_push.yaml`（生成）在 `variables.panels` 里按 MAC 后缀放四台各自 49 组配置；面板上电发 `hcp_panel_online` 事件 / HA 启动 / 手动 `hcp_config_push_now` 触发下发，逐台 `text_input.set_value` 到对应面板。**改某台只改那台一组值，重载自动化即生效，不刷机。**
- **配置源基线**：`ha/hcp_input_text.yaml` 现为默认值/槽位顺序基线（生成器输入），不再由设备直读；两台 HA 若网络隔离则各自下发互不影响，同网段双 HA 的状态同步须靠网络/VLAN 隔离（与配置下发无关）。
- **资源取舍**：98 个本机 text_input 对 ESP32-S3(PSRAM) 可行但偏重；量产可改外部组件经 Native API 一次下发整份 JSON 存 NVS（SentIO 方案），实体数最少但要写 C++ 组件。
- **模拟器**：`preview/index.html` 右侧"配置后台"可视化改这 49 键，等效某台面板的下发配置；改动存 localStorage，实时预览、可导出 YAML。

## 五、背景图规范

- 图片规格：480×480，PNG 或 JPG，存于 ESPHome `image:` 组件或文件系统
- 层级：页面最底层 `img` 控件铺满；其上放半透明遮罩（可选）；宫格卡底色 `0x16345CCC` 半透明叠加，顶色条与文字保持实色确保可读
- 背景图可选（内置 **6 张**，在 `settings_personal` 选择，选择存 globals + preferences 掉电保持）：
  - 深色低对比 3 张：`bg_starry` 星空 / `bg_mountain` 山水 / `bg_geometric` 几何（自带低对比，暗化遮罩 0.14~0.16）
  - 亮丽 3 张：`bg_aurora` 极光 / `bg_sunset` 日落 / `bg_neon` 霓虹（LVGL 上须叠半透明暗化层 0.30~0.36 保证文字可读）
- 待机屏保样式选"背景图"时，复用同一批图片，低亮度显示
- 内存：480×480 RGB565 约 450KB/张，6 张约 2.7MB，N16R8 的 PSRAM 可容纳；若放 flash 需注意 LVGL img 解码开销

## 六、待确认

- 待机时长 N / M（暂按 60s / 60s）
- 唤醒方式：仅触摸，还是加人体感应 / ASRPRO 语音（设置页已做成多选，硬件到位勾选即可）
- 自动亮度需光敏电阻，硬件当前无此器件，设置页先置灰预留
- 背景图素材已备齐 6 张（程序化生成，深色 3 + 亮丽 3）；如需美术定制再替换 `assets/backgrounds/`
- ST7701S 屏与 FT6336U 触屏在 ESPHome 下的驱动可行性（硬件回来先点屏）
