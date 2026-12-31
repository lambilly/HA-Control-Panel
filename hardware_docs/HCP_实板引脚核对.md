# HCP 实板引脚核对（2026-12-20 硬件到货）

## 核对依据（三方印证）

1. **实板照片**：主控丝印 `ESP32-S3-WROOM-1` / `N16R8`（16MB flash + 8MB octal PSRAM）；屏排线 `YDP395BT009-V1`；板上丝印 `Yuyu LCD 20200312 V0.5`。
2. **厂家原理图**：`hardware_docs/repo/docs/YuYue LCD_V1.0.pdf`（标题 YDP395BT009 V1.0，与板上丝印同款）。ESPHome 原理图总览 `repo/images/schematic-overview.jpg` 上每个 GPIO 旁直接标注了信号名。
3. **厂家 demo 源码**：`repo/examples/esp32s3-idf5_st7701-rgb_lvgl9-lottie-player/components/hw_init/lcd/lcd_init_rgb.c`（GPIO 宏定义）+ `repo/docs/BOE3.95_480x480_ST7701S_init.txt`（初始化序列）。

结论：原 `board_hcp.yaml` 里的 RGB/同步/背光脚全部是通用 example 占位值，**与实板不符**，已按上述三方权威值全部改正，并去掉所有 `[待核对]` 标注。

## ESP32-S3 GPIO → 信号完整映射（原理图权威）

### LCD 接口 CN1（34 脚）

| 信号 | GPIO | 信号 | GPIO |
|---|---|---|---|
| LCD-CS | IO45 | LCD-SCK | IO38 |
| LCD-MOSI | IO39 | LCD-PCLK | IO48 |
| LCD-DE | IO47 | LCD-VSYNC | IO21 |
| LCD-HSYNC | IO14 | LCD-BK（背光） | IO13 |
| LCD-DB1 | IO0 | LCD-DB2 | IO12 |
| LCD-DB3 | IO11 | LCD-DB4 | IO10 |
| LCD-DB5 | IO9 | LCD-DB6 | IO46 |
| LCD-DB7 | IO3 | LCD-DB8 | IO20 |
| LCD-DB9 | IO19 | LCD-DB10 | IO8 |
| LCD-DB11 | IO18 | LCD-DB12 | NC（不接） |
| LCD-DB13 | IO17 | LCD-DB14 | IO16 |
| LCD-DB15 | IO15 | LCD-DB16 | IO7 |
| LCD-DB17 | IO6 | LCD-RST | RC 自动复位，不接 GPIO |

### 其它板上资源

| 信号 | GPIO | 说明 |
|---|---|---|
| I2C-SCL | IO4 | 触摸 FT6336U |
| I2C-SDA | IO5 | 触摸 FT6336U，地址 0x38 |
| TP-INT | NC | 原理图未接 ESP32 |
| TP-RST | RC 复位 | 上拉 10K + 0.1uF，不接 GPIO |
| UART1-TX | IO2 | **经 R14(0R) 接 RS485 收发器 U4(DI)**；接 ASRPRO 前须拆 R14 |
| UART1-RX | IO1 | **经 R9(0R) 接 RS485 收发器 U4(RO)**；接 ASRPRO 前须拆 R9 |
| ESP32-TX | IO43 (TXD0) | 经 R20(22R) 接 USB 转串口 CH340K |
| ESP32-RX | IO44 (RXD0) | 经 R21(22R) 接 USB 转串口 CH340K |
| BUZZER | IO42 | 蜂鸣器 + 功放 NS4150B 输入（同一路 PWM，见下） |
| ON/OFF1 | IO40 | 经 R2(22R)→P1→电源板 ULN2001→继电器 1 |
| ON/OFF2 | IO41 | 经 R1(22R)→P1→电源板 ULN2001→继电器 2 |
| 空闲 | IO35/36/37 | NC（模块内部 octal PSRAM 占用，不可用） |

### 连接器 / 板载电路（2026-12-21 对照主板+电源板原理图补充）

| 器件 | 定义 |
|---|---|
| J1 | Type-C（CH340K，D+/D- 走 USB） |
| J2 | ZX-MX1.25-4PWT：1=+3V3、2=GND、3=IO4(I2C-SCL)、4=IO5(I2C-SDA) —— **I2C 扩展口**，与触摸/RTC 同一总线，**不能当 UART** |
| J3 | 2.54mm 2P：NS4150B 功放输出 SPEAKER_P / SPEAKER_N（接喇叭） |
| J4 | 2.0mm 2P：BAT+ / GND（TP4057 充电，70mAh 备用电池） |
| P1 | 2.0mm 2x8 排针 → 对插电源板 J1：Relay1/Relay2、RS485_A/B、24Vin、GND |
| K1 | 复位键（CHIP_PU） |
| K2 | BOOT 键（IO0） |
| U4 | THVD1406DR RS485 收发器：RO→R9→IO1，DI←R14←IO2；R13 5.1K 上拉 + Q1 2N7002 + R16 2K 做**自动收发方向**（无 DE 控制脚） |
| U8 | NS4150B 功放：IN+ ← C31(0.1uF)+R29(75K) ← **IO42 PWM**；IN- 经 C28+R27 接地；STD 脚经 R30 10K 上拉到 VIN_5V（常使能） |
| U10 | TLV62569 buck：VIN_5V → **+3V3**（L3 2.2uH，C42/C43 22uF） |
| U7 | TPS54302 buck：24Vin → **+5V**（L2 4.7uH，C23~C25 22uF） |
| U9 | LM66200 电源多路复用：VBUS(USB 5V) / +5V(24V buck) → **VIN_5V**（系统 5V，C45 22uF） |
| U2 | SY7200 背光升压：VIN_5V → VLED+ 约 12V，恒流 40mA（RS1 5.1R，FB 200mV）；**EN=IO13**（R3 10K 下拉） |
| CN1 | 屏：1=LEDA(VLED+)、2/3=LEDK1/2(VLED-)、5/39=VCI(+3V3)、6=LCD_RST(RC)、9=SDA(IO39)、10=SCL(IO38)、11=CS(IO45)、12=PCLK、13=DE、14=VSYNC、15=HSYNC、16=DB0(NC)、17~27=DB1~DB11、28=DB12(NC)、29~33=DB13~DB17、35=TP_INT(仅上拉)、36=TP_SDA、37=TP_SCL、38=TP_RST(RC) |

> 注：U7/U9/U10 说明 3V3 来自独立 buck（3 颗 22uF），背光是独立恒流升压（40mA），继电器由 24V 经电源板 ULN2001 驱动——**3V3 不与继电器/背光直接共载**，此前"LDO 带继电器导致跌落"的猜测已被原理图推翻。

## ESPHome mipi_rgb 配置要点（已落实到 board_hcp.yaml）

- **platform**：用 `mipi_rgb` + `model: ST7701S`（官方推荐；旧的 `st7701s` 平台已标记冗余、将来移除）。
- **RGB565 拆位**：屏接 16 根数据线（DB1~DB11 + DB13~DB17，DB12 空），厂家 demo 的 `DATA0..15` 即这 16 根，按 LSB→MSB 拆成 red[5]/green[6]/blue[5]：

  ```
  red   = [IO0, IO12, IO11, IO10, IO9]        # DATA0..4  → R0..R4
  green = [IO46, IO3, IO20, IO19, IO8, IO18]  # DATA5..10 → G0..G5
  blue  = [IO17, IO16, IO15, IO7, IO6]        # DATA11..15 → B0..B4
  ```

- **同步脚**：DE=IO47 / PCLK=IO48 / HSYNC=IO14 / VSYNC=IO21；`pclk_inverted: false`（厂家 demo `pclk_active_neg = false`）。
- **时序**：pclk 18MHz；HSYNC pulse/back/front = 10/10/20；VSYNC pulse/back/front = 10/10/10。
- **CS**：IO45 是 strapping pin，已加 `ignore_strapping_warning: true`。
- **初始化序列**：用厂家 BOE3.95 的全套序列（与 `lcd_init_rgb.c` 一致），SLPOUT/DISPON 由 ESPHome 自动追加、不写进 init_sequence。**原来的通用序列已废弃**。
- **PSRAM**：octal 80MHz（N16R8 的 8MB PSRAM 是 octal 模式），帧缓冲放 PSRAM。

## ASRPRO 接线（2026-12-21 对照原理图修正）

**板上前提**：主板上**没有** ASRPRO 专用插座/封装。J2 是 I2C 扩展口、J3 是喇叭、J4 是电池，均不能用来接 ASRPRO 的 UART。唯一可用的是 **UART1（IO1/IO2）**，但原理图上这两个脚经 **R9 / R14（0Ω）** 接到了 RS485 收发器 U4（THVD1406）：
- `UART1_RX (IO1) —R9— RS485_RO`：RO 是 U4 的输出，**不拆 R9 会与 ASRPRO 的 TX 抢电平**（必须拆）；
- `UART1_TX (IO2) —R14— RS485_DI`：DI 是高阻输入，不拆也能通，但 RS485 总线上会跟着发 ASR 的串口数据，建议一并拆；
- IO2 上另有 R16(2K)/Q1/R13 自动方向电路，对 UART 本身无影响（高阻栅极），不用动。

**飞线方案（拆 R9、R14 后，焊在 ESP 侧焊盘 / 或 U1 第 38、39 脚）**：

| ESP32-S3 | 板上焊点 | ASRPRO 核心板 V1.1 |
|---|---|---|
| IO2 / UART1_TX（U1 pin 38） | R14 靠 ESP 一侧焊盘 | **15 脚 PB6（UART0_RX）** |
| IO1 / UART1_RX（U1 pin 39） | R9 靠 ESP 一侧焊盘 | **16 脚 PB5（UART0_TX）** |
| GND | 任意 GND 过孔 / C45 负极 | 18 脚 GND |
| VIN_5V（5V） | C45(22uF)/C40/C41/C34/C35 正极、U9 VOUT、U8 pin6 | 17 脚 5V |

（交叉接法：ESP TX → ASR RX(PB6)，ESP RX ← ASR TX(PB5)。）

要点：
- **共地必须接**；电平都是 3.3V TTL，直接连，无需电平转换。
- 供电取 **VIN_5V**（USB 或 24V 任意一路存在就有 5V），不要取 +3V3（除非核心板明确是 3.3V 版本）、更不要碰 24Vin。
- 仅用 USB 供电时 VBUS 只有 500mA，面板本身 + ASRPRO 峰值可能吃紧，建议调试用 24V 或 5V/2A 电源。
- **给 ASRPRO 烧录程序时**（STC-Link 走 PB5/PB6）要断开 ESP32 侧的 TX/RX 飞线，避免抢总线。
- 如果要保留 RS485 功能：UART1 不能给 ASRPRO 用；板上其余脚全被屏/触摸/继电器/蜂鸣器占满（IO35~37 是 PSRAM），只能改板引脚。
- 语音拾音：ASRPRO 另接红黑两线到 **6027L MIC**（离线语音拾音）。
- 语音播报：本板无 I2S/无麦；按当前"ASRPRO 不接喇叭、提示音走蜂鸣器"的约定，ESP ↔ ASRPRO **只接 4 根线（5V/GND/TX/RX）**。若要 ASR 的提示音走面板喇叭，需改 U8 输入（拆 R29/C31，把 ASR 音频经 0.1uF+75K 送入 PA_INL+），或拆 U8、用 ASR 自带功放直接接 J3。

## 显示问题核对结论（2026-12-21，对照两份原理图）

- **颜色**：数据线映射与厂家 demo 逐根一致（DB0/DB12 NC → 16bit RGB565；R=DB1~5、G=DB6~11、B=DB13~17）。实板已证 `color_order: rgb` 会蓝红互换 → 必须 `bgr`（写 MADCTL 0x08）。若在 bgr 下仍觉偏色，用 `tests/test_3color.yaml` 三色条+白块判定是通道/位序还是面板 gamma/背光白平衡问题。
- **18-bit / 24-bit 位深核查（2026-12-22，查 ST7701S_SPEC_V1.3 + YDP395BT003-V4 规格书）**：
  - 模组规格写 `RGB18BIT Interface`，驱动 ST7701S 支持 16/18/24-bit RGB 并口；但主板 DB0/DB12 悬空，只接 16 根线，厂家 demo 明确 `HW_LCD_DATA_WIDTH=16` / `HW_LCD_BIT_PER_PIXEL=16`（LVGL RGB565），我们固件同样是 16-bit RGB565 帧缓冲，不存在「24-bit 驱动 18-bit 屏」。
  - 唯一寄存器差异：厂家 demo 给 ST7701S 写 `COLMOD(0x3A)=0x66`（VIPF=110，18-bit/pixel），而 ESPHome `mipi_rgb` 不写 0x3A，ST7701S 保持规格书 Power-On 默认 `0x70`（VIPF=111，24-bit/pixel）。
  - **更正（2026-12-22 晚，查全 Table 12 后）**：`COLMOD(3Ah)` 的 `VIPF[2:0]` 规格书 12.2.30 明确定义为 **Pixel Format for RGB Interface**（101=16bit / 110=18bit / 111=24bit），上电默认 `0x70`=24-bit。Table 12 显示 24-bit 配置（DB23..16=R、DB15..8=G、DB7..0=B）与 18-bit 配置（DB21..16=R、DB13..8=G、DB5..0=B）在模组引出的 18 根线上**位定义并不相同**，所以「默认 0x70 不造成位错位」的旧结论不成立：用 24-bit 解析去解释 16 根线的 RGB565 会错位/丢位，是偏色的一个软件层原因。已在 `board_hcp.yaml` 与 `tests/test_3color.yaml` 的 `init_sequence` 首行补 `[0x3A, 0x66]`（与厂家 demo 一致，18-bit 屏 DB0/DB12 各通道 LSB 悬空、送 5/6/5 有效位），刷入这版后再判断剩余色差。
  - RGB565 相对 24-bit 真彩仅是每通道 5/6/5 bit 量化（R/B 最大误差 7/255≈2.7%，G 3/255≈1.2%），属均匀阶梯而非偏色。剩余可见色差应归因于面板物理层：8 颗白光 LED 色温、BOE3.95 gamma 寄存器（0xB0/0xB1/0xE1~E8）与 osptek YDP395 液晶曲线的匹配度、以及与 HPH(ST77922) 不同屏的对比基准。
- **跳动**：原理图确认 3V3 是独立 buck（3×22uF）、背光为独立恒流升压 40mA、继电器走 24V/ULN2001，电源无共载跌落路径 → 支持"单帧缓冲 + PSRAM 带宽竞争"结论（ESPHome `mipi_rgb.cpp` 写死 `num_fbs=1`、bounce 10 行；厂家 demo 是多帧缓冲 + 20 行 bounce）。
- **待验证**：`tests/test_3color.yaml` 纯色条是否稳定；若稳定，治理方向是外部组件改 `num_fbs=2`/bounce 20 行，而不是改时序或加 XIP（XIP 曾导致按键异常）。
- 编译由用户本人完成；本文件只做静态核对，未接 USB 上电。

## 新资料核对：3.95寸 ST7102-MIPI（2026-12-22 20:20）

**结论：不是本板（HCP）的资料，不能拿来改 HCP 固件。**

| 项 | 新资料 | HCP 实板 |
|---|---|---|
| 模组型号 | YDP395B007-V4 | YDP395BT009-V1（规格书正文为 YDP395BT003-V4） |
| 驱动 IC | ST7102（Sitronix，299 页 Datasheet V0.22） | ST7701S（Sitronix，308 页 SPEC V1.3） |
| 主接口 | **MIPI DSI 2-lane**（D0±/D1±/CLK±，30pin FPC） | **RGB 并口 18-bit**，CN1 34 脚，DB0~DB17（DB0/DB12 悬空=16 根） |
| 初始化 | CODE.txt 的 DCS 命令（0x99/0xB0/0xC8/0xC9 gamma 等） | 3 线 SPI 写 0xFF 0x77 0x01 0x00 0x00 0x13 开始的 ST7701S 命令表 |
| 时序 | PCLK 30MHz、HBP140/HFP120/HSW2、VBP8/VFP200/VSW4、`lane_bit_rate=620Mbps` | PCLK 18MHz、HBP10/HFP20/HSW10、VBP10/VFP10/VSW10 |
| 平台 | ESP32-**P4** / 树莓派5 / 海思（转接板名为「海思MIPI屏幕转接板」） | ESP32-**S3**（无 MIPI DSI host） |

- 两块屏同为 osptek 3.95" 480×480、8 颗白光 LED、350cd/m²，很可能共用同类液晶玻璃/背光，但驱动 IC 与接口完全不同；CODE.txt 的 `0xC8/0xC9` gamma 表、`0xBF` VCOM 等寄存器在 ST7701S 上含义不同，**严禁照抄**，写了会白屏/乱码。
- 资料对偏色的价值（间接证据）：
  - ST7102 示例代码 `esp_lcd_st7102_mipi.c` 明确按 `bits_per_pixel` 写 COLMOD：`16→0x55`、`18→0x66`、`24→0x77`，`color_space` 决定 MADCTL 的 BGR 位；ST7701S 规格书 12.2.30 同样定义 VIPF 101/110/111。证明 **COLMOD/VIPF 必须与并口实际位宽一致**，与上面「更正」条呼应。
  - ST7102 内置 **CE2.0 色域扩展 / WB / CABC / 独立 RGB 数字 gamma**，且 gamma 与 color enhancement 参数存于 IC 内 NVM；说明同尺寸玻璃换驱动 IC 后 gamma/饱和度会完全不同。HCP 的 ST7701S 目前用的是 BOE3.95 的 gamma 表（0xB0/0xB1/0xE1~E8），若补完 `[0x3A,0x66]` 后中间调仍偏，根源就在这里。
  - HCP 屏规格书 5. OPTICAL CHARACTERISTICS 定量给出 **Color Gamut NTSC CIE1931 = 65%(Typ)/70%**、白点 **Wx=0.302±0.03 / Wy=0.337+0.03**、对比度 1200、8 White LED 350cd/m²。与 HPH 的 ST77922 TDDI 屏不是同一块面板，色域/白点不同 → 同一 hex 值观感必然不同，这部分属物理层，改位深无解。
- 新增 `tests/test_color_gamma.yaml`（16 级灰阶 + 六原色 + 中性混合色 + 原三色条参照），改 `init_sequence` 首行 `[0x3A, ...]` 为 0x70/0x66/0x55 刷三次做 A/B，可直接判定偏色来自 VIPF 位映射、gamma 曲线还是背光白点。


## 2026-12-22 晚（第三次定位，最终结论）：COLMOD 写不进去是因为 Command2 页没收回

对照厂家官方驱动 `espressif/esp_lcd_st7701` 2.0.2（`esp_lcd_st7701_rgb.c`）源码：

- `panel_st7701_send_init_cmds()` 在发**厂家序列之前**先发 `0xFF 77 01 00 00 00`（第 5 字节 bit4=0 → **Command2 关闭，即 Bank0**），再写 `MADCTL(0x36)` 和 `COLMOD(0x3A)`（18bit 写 `0x60`，16bit `0x50`，低 4 位为 don't care，所以 ESPHome 的 0x66/0x55 等价）。
- 驱动还把 `0xFF 77 01 00 00 xx` 的第 5 字节 bit4 当作 Command2 开关：`0x10/0x11/0x13` = Command2 **开启**（BK0/BK1/BK3），`0x00` = 关闭。
- 我们的厂家序列结尾是 `0xFF 77 01 00 00 11`，面板停在 **Command2 BK1**。而 ESPHome `mipi_rgb` 在自定义序列之后追加的 `PIXFMT(0x3A)`、`MADCTL(0x36)` 都写进了 BK1：`0x3A` 在 BK1 不是 COLMOD（无效地址被丢弃）→ 像素格式永远没写进去 → `pixel_mode: 16bit/18bit` 画面完全一样；`0x36` 同理（BGR 之前"看似生效"存疑）。之前把 `0x3A` 挪到自定义序列第一行也一样，因为 ESPHome 内置 ST7701S 模型会先发一段自己的默认序列，最后一条正好是 `0xFF 77 01 00 00 10`（Command2 开启）。

**修正做法（已写入 4 个配置）**：
1. 自定义 `init_sequence` 开头：`[0x01]` SWRESET + `delay 120ms`（清掉 ESPHome 默认序列残留）→ `[0xFF,0x77,0x01,0x00,0x00,0x00]` → `[0x36,0x08]` → `[0x3A,0x66]`（16bit 版 0x55）；
2. 厂家序列照旧；
3. 序列**末尾**再加 `[0xFF,0x77,0x01,0x00,0x00,0x00]`，让 ESPHome 之后追加的 `PIXFMT/MADCTL/SLPOUT/DISPON` 落在 Bank0。

接口映射（规格书 Table 12，已核对原图第 73 页）：18bit 下 `MDT=1` 为 R=DB[17:12]/G=DB[11:6]/B=DB[5:0]，与本模组 DB1~5=R0~R4、DB6~11=G0~G5、DB13~17=B0~B4 的接法正好对齐（R/B 左移一位、G 原样）→ 厂家 demo 才用 18bit；16bit(VIPF=101) 和 18bit MDT=0 都对不上本板线序。ESPHome 内置默认序列（480x864 面板）与厂家序列叠加是干扰变量，若本次仍异常可考虑去掉默认序列（新增空序列模型）。

诊断固件 `tests/test_color_gamma.yaml`(18bit) / `test_color_gamma_55.yaml`(16bit) 右下角新增 28×28 标记块：**绿色=18bit 构建、蓝色=16bit 构建**，用于确认新固件真的刷进去了。


## ASRPRO 落地教程（2026-12-24，R10 固件已配套）

### 1. 硬件接线（4 根线，沿用上文「飞线方案」）

| 步骤 | 操作 |
|---|---|
| 1 | **断电**，拆主板 `R9`（0Ω，IO1←RS485_RO，**必拆**）与 `R14`（0Ω，IO2→RS485_DI，建议拆） |
| 2 | ESP `IO2`（R14 靠 ESP 侧焊盘 / U1 pin38，UART1_TX）→ ASRPRO **PB6**（15 脚，UART0_RX） |
| 3 | ESP `IO1`（R9 靠 ESP 侧焊盘 / U1 pin39，UART1_RX）← ASRPRO **PB5**（16 脚，UART0_TX） |
| 4 | 共地：任意 GND 过孔 / C45 负极 ↔ ASRPRO **18 脚 GND** |
| 5 | 供电：主板 **VIN_5V**（C45 正极 / U9 VOUT）→ ASRPRO **17 脚 5V**；建议 24V 或 5V/2A 供电（USB 500mA 可能吃紧） |
| 6 | 烧录 ASRPRO 时（STC-Link 走 PB5/PB6）**先拔掉 ESP 侧 TX/RX 飞线**，否则抢总线 |

> 电平同为 3.3V TTL 直连；J2 是 I2C、J3 是喇叭口，均不能接 ASRPRO UART。

### 2. 天问 Block 侧（ASR-PRO 核心板）

1. 串口初始化积木：**串口 0，波特率 115200**（默认 9600，必须改）。
2. 每个识别词绑定「串口 0 输出字符串（换行）」积木，指令以 `\r` 结尾；词表见
   `D:/HA Smart Remote/hardware/天问ASR-PRO接入方案.md` §5.2：
   `LISTEN` / `listening`（唤醒词）、`PAGE_HOME`、`SCREEN_SLEEP`、`LIGHT_ON/OFF`、
   `CURTAIN_OPEN/CLOSE/STOP`、`AC_ON/OFF` 等。
3. 只改命令词/回复词要点「生成模型」，只改逻辑不用重新生成。
4. 单模块先验证：ASRPRO 不接 ESP32，PB5 接 USB-TTL 的 RX，串口助手 115200 文本模式，逐条念词核对输出。

### 3. 固件侧（R10 已落地）

- `board/board_hcp.yaml`：`uart: asr_uart`（TX=GPIO2 / RX=GPIO1，115200）。
- `components/uart_read_line_sensor/`（本地组件，已适配 ESPHome 2026.12 移除 `readline()` 的 API）：
  按 `\r`/`\n` 收整行，暴露 `text_sensor.ha_control_panel_<mac>_asr_cmd`（Native API，HA 可见）。
- `ha-control-panel.yaml`：`hcp_asr_cmd` 的 `on_value` → `hcp_asr_dispatch`：
  - 非 `idle` 行统一响面板侧合成 ding（`hcp_voice_sound` / `hcp_alert_vol` 控制）；
  - `LISTEN`/`listening`/`PAGE_HOME` → 熄屏亮屏；`PAGE_HOME` → 切首页；`SCREEN_SLEEP` → 熄屏；
  - 其余控制/查询指令由 HA 订阅 `text_sensor.ha_control_panel_<mac>_asr_cmd` 的 state 变化分发（与 HPH/HSR 一致，固件不写死实体 ID）。
- 旧的 `event.platform: uart`（只匹配 3 个关键词、internal 不可见）已移除，避免同一 UART 双读取者打架。

### 4. 语音反馈 ding.wav 的两条路径

**A. 推荐（真实 ding.wav，无需改板）**：由 ASRPRO 核心板自带功放 + 独立 4Ω 小喇叭播放
- 音源：`D:/HA Home Portal/sounds/hph_ding.wav`（与 `D:/HA Smart Remote/sounds/ding.wav` 相同，
  48kHz / mono / 16bit PCM / 0.34s，已垫 150ms 静音避开功放起播爆音）。
- 按天问 Block 音频积木要求转码（一般 16kHz/8kHz、单声道 16bit WAV，放入模型资源后生成模型下载），
  在识别词命中的分支里加「播放音频 ding.wav」。
- **不要**把 ASRPRO 的 SPK+/SPK− 并到主板 NS4150B 输出 J3 上（两路功放互顶）；
  若一定要让 ding.wav 走面板喇叭，需拆 R29/C31，把 ASRPRO 音频经 0.1uF+75K 送入 U8 PA_INL+，
  或拆 U8 用 ASRPRO 自带功放直驱 J3。

**B. 面板侧即时代替音（R10 已实现，无 WAV 解码）**：
- `IO42` LEDC 变频 PWM → 板载蜂鸣器 + NS4150B（J3 喇叭），`rtttl` 组件播短音符：
  - 触控反馈音 `hcp_touch_beep`（250ms 去抖，受 `hcp_touch_sound` / `hcp_alert_vol` 控制）
  - ASR 反馈音 `hcp_asr_ding`（模拟 ding 的 `c,e,g` 三连短音，受 `hcp_voice_sound` / `hcp_alert_vol` 控制）
- 限制：HCP 板载**无 I2S 总线 / 无音频 DAC / 无麦**，因此**不能直接驱动 ESPHome
  `media_player: platform: speaker` 播放 WAV 或 HA TTS**；要播真正 WAV/TTS 需外加
  I2S 功放（如 MAX98357A，占 3~4 个空闲 GPIO，或改板）或走上面的 ASRPRO 路径。
