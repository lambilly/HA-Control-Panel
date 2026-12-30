#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HCP RGB 屏参数逐项试验切换器（自包含模板，D 盘 + W:/esphome 同步）。

用法:
  python tools/hcp_rgb_tune.py baseline   # 恢复当前定稿 12MHz / 10 行 / num_fbs=1
  python tools/hcp_rgb_tune.py pclk14     # 仅 pclk 12 -> 14MHz
  python tools/hcp_rgb_tune.py pclk18     # 仅 pclk 12 -> 18MHz
  python tools/hcp_rgb_tune.py bounce16   # 仅 bounce 10 -> 16 行
  python tools/hcp_rgb_tune.py fbs2       # 仅 num_fbs 1 -> 2
  python tools/hcp_rgb_tune.py vendor_all # 18MHz + 16 行 + num_fbs 2（三项全对齐厂家）
  python tools/hcp_rgb_tune.py combo18_16_fbs1 # 18MHz + 16 行 + num_fbs 1（保守组合）

两份定稿模板已内嵌于 TEMPLATES，不再依赖任何外部备份目录；
每次切换都从内嵌模板重新生成，可任意顺序切换、幂等，不会叠加残留改动。
"""

import hashlib
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

FW = Path(__file__).resolve().parent.parent
W_ROOT = Path("W:/esphome")
W_SUB = "ha_control_panel"

# 当前定稿模板（2026-12-24 二次定稿：pclk 12MHz / bounce 10 行 / num_fbs=1）
TEMPLATES = {
    "board/board_hcp.yaml": r'''# ==========================================================
# HCP (HA Control Panel) 板级配置 — 86 型 3.95" 智能面板
#   主控：ESP32-S3-WROOM-1-N16R8（16MB flash + 8MB octal PSRAM）
#   屏：  YDP395BT009-V1（3.95" 480x480 ST7701S，Normally Black，RGB 垂直条纹，
#         模组原生 18-bit 并口；本板按厂家 demo 只接了 16 根数据线 → RGB565 16bit）
#         ESPHome mipi_rgb 平台；背光 8 颗白光 LED，12V / 40mA（板载驱动，BK=GPIO13 PWM）
#   触摸：FT6336U，I2C addr 0x38（SDA=GPIO5 / SCL=GPIO4）
#   背光：GPIO13 高电平点亮
#   UART1：GPIO2=TX / GPIO1=RX —— 原理图上经 R9/R14(0R) 接到 RS485 收发器 U4(THVD1406)，
#          接 ASRPRO 前须拆 R9(RO→IO1，必拆) 与 R14(DI←IO2)，再焊 ASR 侧飞线；详见 HCP_实板引脚核对.md
#   音频：IO42 一路 PWM 同时驱动蜂鸣器与 NS4150B 功放(经 C31+R29)，J3 接喇叭；板载无麦
#   供电：24V→TPS54302(+5V)→LM66200(USB/+5V→VIN_5V)→TLV62569(+3V3)；背光 SY7200 独立恒流 40mA
#
#   ★ 引脚已核对（2026-12-20 实板到货）：三方印证
#     1) 厂家原理图 YuYue LCD_V1.0.pdf / schematic-overview.jpg（CN1 34脚定义）
#     2) 厂家 demo examples/.../hw_init/lcd/lcd_init_rgb.c（GPIO 宏定义）
#     3) 实板照片（主控丝印 ESP32-S3-WROOM-1-N16R8、屏排线 YDP395BT009-V1、
#        板丝印 Yuyu LCD 20200312 V0.5 = 原理图标题 V1.0 同款）
#     以下所有引脚均为原理图原厂值，不再是通用 example 占位。
#     ESPHome 官方 mipi_rgb 支持 ST7701S 480x480，驱动层面无兼容风险。
# ==========================================================

esp32:
  board: esp32-s3-devkitc-1
  variant: ESP32S3
  flash_size: 16MB
  framework:
    type: esp-idf
    # 2026-12-21 备注：曾尝试 execute_from_psram: true（XIP on PSRAM）配合修复整屏跳动，
    #   但刷机后用户反馈「全部按键无效 + 汉字方框」。乐鑫官方警告：PSRAM 中的代码在
    #   flash 写操作（cache 禁用）时不可访问，会影响触摸 I2C 中断回调等实时路径。
    #   已回退该项；抗跳动改由 ui_common 的 buffer_size: 12%（draw buffer 进内部 RAM）承担。
    #   若跳动复现，下一步用完整 sdkconfig 三件套或 external component 改 num_fbs=2，
    #   不要单独开 execute_from_psram。
  # ★ 2026-12-23 R5（重启排查）：Task WDT 超时 5s → 30s。
  #   R4 实机每 ~8s 循环重启，Saved PC 解析到 task_wdt_isr（5s Task WDT panic）。
  #   ESPHome 在生成 setup() 一开始就把 loopTask 挂到 TWDT（arch_init），而 772 个
  #   LVGL 控件 + 12 张图片全在 setup() 里一次性创建、App.setup() 之前全程不喂狗；
  #   只要 setup 超过 5s 就会被当"卡死"直接 panic 复位。
  #   先放宽到 30s：若 R5 正常开机 → 就是启动耗时超 5s（日志里有 setup_ms）；
  #   若仍每 ~33s 重启 → 是运行期死循环，看串口最后打印的 HCP_TICK / hcp_cfg 定位。
  watchdog_timeout: 30s

# RGB 屏帧缓冲必须放 PSRAM（480x480x2 ≈ 450KB）
psram:
  mode: octal
  speed: 80MHz

# ST7701S 的配置口（3 线 SPI：CS/SCK/SDA）仅下发初始化序列；图像走 RGB 并口
# 原理图：IO45=LCD-CS, IO38=LCD-SCK, IO39=LCD-MOSI
spi:
  id: lcd_config_spi
  clk_pin: GPIO38
  mosi_pin: GPIO39
  # CS 由 mipi_rgb 用 3-wire SPI 控制，见 display.cs_pin（若有）或 init 期占用

# 触摸 I2C：原理图 IO4=I2C-SCL, IO5=I2C-SDA（CN1 pin36/37，板载 FT6336U）
i2c:
  id: touch_i2c
  sda: GPIO5
  scl: GPIO4
  frequency: 400kHz

# 背光：原理图 IO13=LCD-BK，厂家 demo EXAMPLE_PIN_NUM_BK_LIGHT=GPIO13，高电平亮
output:
  - platform: ledc
    id: lcd_backlight_pwm
    pin: GPIO13
    frequency: 20kHz
  # 蜂鸣器 + NS4150B 功放输入（IO42，经 C31+R29 → U8 PA_INL+；J3 接喇叭）
  # ESP32-S3 无 I2S 音频 DAC，故此处用 LEDC 变频 PWM 驱动音符（rtttl），不能播 WAV/TTS
  - platform: ledc
    id: hcp_buzzer_pwm
    pin: GPIO42
    frequency: 1kHz

# ASRPRO 语音模块 UART1：IO2=TX → ASR RX，IO1=RX ← ASR TX
#   原理图上 IO2/IO1 经 R9(RO→IO1)/R14(DI←IO2) 接到 RS485 收发器 U4，
#   接 ASRPRO 前须拆 R9（必拆）、建议拆 R14，再从 ESP 侧焊盘飞线到 ASR 核心板。
#   波特率 115200（天问 Block 串口输出设 115200、指令以 \r 结尾）。
#   ESP32-S3 的 UART1 默认引脚是 GPIO17/18，此处显式指定为 IO2/IO1。
uart:
  - id: asr_uart
    tx_pin: GPIO2
    rx_pin: GPIO1
    baud_rate: 115200
    parity: NONE
    stop_bits: 1

light:
  - platform: monochromatic
    id: lcd_backlight
    name: "Screen Light"
    icon: mdi:monitor
    output: lcd_backlight_pwm
    restore_mode: ALWAYS_OFF

display:
  - platform: mipi_rgb
    id: lcd_display
    model: ST7701S
    dimensions:
      width: 480
      height: 480
    # --- RGB 同步脚（原理图原厂值）---
    # 厂家 demo: VSYNC=IO21, HSYNC=IO14, DE=IO47, PCLK=IO48
    de_pin: GPIO47
    hsync_pin: GPIO14
    vsync_pin: GPIO21
    pclk_pin: GPIO48
    # GPIO45 是 ESP32-S3 strapping pin（VDD_SPI 电压选择），需显式豁免
    cs_pin:
      number: GPIO45
      ignore_strapping_warning: true
    # --- 16-bit 数据线，red[5]/green[6]/blue[5] 均为 LSB→MSB ---
    # 厂家 demo DATA0..15 → 屏 DB1..11,DB13..17（DB12 NC），按 RGB565 拆位：
    #   R0-4 = DATA0..4 = IO0,IO12,IO11,IO10,IO9
    #   G0-5 = DATA5..10 = IO46,IO3,IO20,IO19,IO8,IO18
    #   B0-4 = DATA11..15 = IO17,IO16,IO15,IO7,IO6
    data_pins:
      red:   [GPIO0, GPIO12, GPIO11, GPIO10, GPIO9]
      green: [GPIO46, GPIO3, GPIO20, GPIO19, GPIO8, GPIO18]
      blue:  [GPIO17, GPIO16, GPIO15, GPIO7, GPIO6]
    # 时序：HSYNC/HBP/HFP=10/10/20, VSYNC/VBP/VFP=10/10/10（行 520px × 帧 510 行）
    # 2026-12-24 二次定稿：pclk 12MHz（刷新约 45.3Hz），bounce 10 行，num_fbs=1（bounce 16 行单次 ISR memcpy 15.3KB，偶发整屏跳动，已回退）。S3 无 transfer buffer、FIFO 仅 16 像素、
    #   无 underrun 中断；bounce 每 10 行要在 EOF ISR 里从 PSRAM memcpy 9.6KB 进内部 RAM，
    #   16MHz 下窗口仅 325us，WiFi/触摸重绘抢 PSRAM 带宽时补数迟到 → 偶发彩线/错位。
    #   bounce*20 会把 ISR 单次工作量翻倍、超过扫描间隔而触发 Task WDT（两次实测），
    #   故保持 bounce=10，改用降 pclk 拉长窗口：18MHz(289us) → 16MHz(325us) → 12MHz(433us)，
    #   同时把 DMA 读 PSRAM 带宽从 36MB/s 压到 24MB/s。固件每秒打印 vsync/frame_complete/lost
    #   计数，可直接量化失步帧数。
    pclk_frequency: 12MHz
    pclk_inverted: false
    hsync_pulse_width: 10
    hsync_back_porch: 10
    hsync_front_porch: 20
    vsync_pulse_width: 10
    vsync_back_porch: 10
    vsync_front_porch: 10
    # 2026-12-21 实板验证：rgb → 蓝色变红（R/B 互换），说明本屏需要 bgr（写 MADCTL 0x08）。
    #   已改回 bgr；后续颜色用 tests/test_3color.yaml 纯色条单独标定，不再盲改。
    color_order: bgr
    pixel_mode: 18bit
    update_interval: never
    auto_clear_enabled: false
    # BOE3.95 480x480 ST7701S 初始化序列（厂家 BOE3.95_..._init.txt / lcd_init_rgb.c）
    # 注意：SLPOUT(0x11)/DISPON(0x29) 由 ESPHome 自动追加，此处不含
    # ★ pixel_mode: 18bit → ESPHome 自己在序列末尾追加 PIXFMT(0x3A)=0x66（16bit→0x55），
    #   值与厂家 demo 的 bits_per_pixel=18 一致。注意它追加在自定义序列之后，必须保证此时
    #   面板在 Bank0（见 init_sequence 末尾的 0xFF 77 01 00 00 00），0x3A 才会生效。
    init_sequence:
      # ★★ 2026-12-22 晚 第三次定位（对照厂家 esp_lcd_st7701 驱动源码）：
      #   厂家驱动在发整段序列「之前」先发 0xFF 77 01 00 00 00（Command2 关闭 / Bank0），
      #   再写 MADCTL(0x36)、COLMOD(0x3A)，最后才发厂家序列；而 ESPHome 的 ST7701S 模型
      #   会先塞一段它自带面板的默认序列，再发我们的序列，最后才追加 PIXFMT(0x3A)/MADCTL(0x36)。
      #   我们序列结尾停在 0xFF 77 01 00 00 0x11 → Command2 BK1，0x3A 写到 BK1 无效地址被丢弃，
      #   所以 pixel_mode 改 16bit/18bit 画面都不变。这里按厂家顺序重来一遍：
      #   SWRESET 清掉默认序列残留 → 选 Bank0 → 写 MADCTL/COLMOD → 厂家序列 → 末尾再收回 Bank0。
      - [0x01]                     # SWRESET
      - delay 120ms
      - [0xFF, 0x77, 0x01, 0x00, 0x00, 0x00]   # Command2 关闭 → Bank0
      - [0x36, 0x08]               # MADCTL：BGR（color_order: bgr）
      - [0x3A, 0x66]               # COLMOD：18bit=0x66 / 16bit=0x55（必须写在 Bank0）

      - [0xFF, 0x77, 0x01, 0x00, 0x00, 0x13]
      - [0xEF, 0x08]
      - [0xFF, 0x77, 0x01, 0x00, 0x00, 0x10]
      - [0xC0, 0x3B, 0x00]
      - [0xC1, 0x0B, 0x02]
      - [0xC2, 0x37, 0x02]
      - [0xCC, 0x10]
      - [0xB0, 0x00, 0x0F, 0x16, 0x0E, 0x11, 0x07, 0x09, 0x09, 0x08, 0x23, 0x05, 0x11, 0x0F, 0x28, 0x2D, 0x18]
      - [0xB1, 0x00, 0x0F, 0x16, 0x0E, 0x11, 0x07, 0x09, 0x08, 0x09, 0x23, 0x05, 0x11, 0x0F, 0x28, 0x2D, 0x18]
      - [0xFF, 0x77, 0x01, 0x00, 0x00, 0x11]
      - [0xB0, 0x4D]
      - [0xB1, 0x33]
      - [0xB2, 0x87]
      - [0xB5, 0x4B]
      - [0xB7, 0x8C]
      - [0xB8, 0x20]
      - [0xC1, 0x78]
      - [0xC2, 0x78]
      - [0xD0, 0x88]
      - [0xE0, 0x00, 0x00, 0x02]
      - [0xE1, 0x02, 0xF0, 0x00, 0x00, 0x03, 0xF0, 0x00, 0x00, 0x00, 0x44, 0x44]
      - [0xE2, 0x10, 0x10, 0x40, 0x40, 0xF2, 0xF0, 0x00, 0x00, 0xF2, 0xF0, 0x00, 0x00]
      - [0xE3, 0x00, 0x00, 0x11, 0x11]
      - [0xE4, 0x44, 0x44]
      - [0xE5, 0x07, 0xEF, 0xF0, 0xF0, 0x09, 0xF1, 0xF0, 0xF0, 0x03, 0xF3, 0xF0, 0xF0, 0x05, 0xED, 0xF0, 0xF0]
      - [0xE6, 0x00, 0x00, 0x11, 0x11]
      - [0xE7, 0x44, 0x44]
      - [0xE8, 0x08, 0xF0, 0xF0, 0xF0, 0x0A, 0xF2, 0xF0, 0xF0, 0x04, 0xF4, 0xF0, 0xF0, 0x06, 0xEE, 0xF0, 0xF0]
      - [0xEB, 0x00, 0x00, 0xE4, 0xE4, 0x44, 0x88, 0x40]
      - [0xEC, 0x78, 0x00]
      - [0xED, 0x20, 0xF9, 0x87, 0x76, 0x65, 0x54, 0x4F, 0xFF, 0xFF, 0xF4, 0x45, 0x56, 0x67, 0x78, 0x9F, 0x02]
      - [0xEF, 0x10, 0x0D, 0x04, 0x08, 0x3F, 0x1F]
      # ★★ 2026-12-22 晚（第三次定位）：序列最后必须把 Command2 收回 Bank0。
      #   厂家 esp_lcd_st7701 驱动写 COLMOD/MADCTL 前先发 0xFF 77 01 00 00 00（Command2 关闭），
      #   并在整个厂家序列「之前」就写好 0x3A。ESPHome 则是在我们 init_sequence 之后才追加
      #   PIXFMT(0x3A)/MADCTL(0x36)，此时 0xFF 77 01 00 00 11 让面板停在 Command2 BK1，
      #   0x3A 写到 BK1 的无效地址被丢弃 → pixel_mode 16bit/18bit 怎么改画面都不变。
      - [0xFF, 0x77, 0x01, 0x00, 0x00, 0x00]

touchscreen:
  - platform: ft63x6
    id: touch_panel
    i2c_id: touch_i2c
    address: 0x38
    display: lcd_display
    update_interval: 15ms
    on_touch:
      - lambda: |-
          id(hcp_last_touch_ms) = millis();
          id(hcp_touch_active) = true;
      - script.execute: hcp_touch_beep
      - if:
          condition:
            lambda: return id(hcp_screen_off) || id(hcp_standby);
          then:
            - globals.set:
                id: hcp_wake_suppress
                value: 'true'
            # R67：待机/熄屏唤醒时先冻结 LVGL 输入，吞掉「唤醒这一下」触摸
            - lvgl.pause:
            - script.execute: wake_screen
    on_release:
      - lambda: id(hcp_touch_active) = false;
      - if:
          condition:
            lambda: return id(hcp_wake_suppress);
          then:
            - globals.set:
                id: hcp_wake_suppress
                value: 'false'
            - lvgl.resume:

time:
  - platform: sntp
    id: system_time
    timezone: Asia/Shanghai
    servers:
      - ntp.aliyun.com
      - cn.pool.ntp.org
''',
    "components/mipi_rgb/mipi_rgb.cpp": r'''#if defined(USE_ESP32_VARIANT_ESP32S3) || defined(USE_ESP32_VARIANT_ESP32P4) || defined(USE_ESP32_VARIANT_ESP32S31)
#include "mipi_rgb.h"
#include "esphome/core/gpio.h"
#include "esphome/core/hal.h"
#include "esphome/core/helpers.h"
#include "esphome/core/log.h"

#include <algorithm>
#include <cstring>
#include <driver/gpio.h>
#include <esp_attr.h>
#include <esp_heap_caps.h>
#include <esp_lcd_panel_ops.h>
#include <span>

namespace esphome::mipi_rgb {

static const uint8_t DELAY_FLAG = 0xFF;

// HCP 诊断（2026-12-23）：IDF RGB 面板两个硬件事件计数器
//   hcp_rgb_vsync_count      —— VSYNC_END 次数（实际扫描帧数）
//   hcp_rgb_frame_done_count —— on_frame_buf_complete 次数（bounce 补数完整走完一整帧的次数）
//   两者差值 = bounce 补数迟到/丢帧而被 IDF 在 VSYNC 复位 GDMA 重发的帧数，
//   正是屏幕上「彩色细线一闪 / 偶发错位」的直接计数。
static volatile uint32_t hcp_rgb_vsync_count = 0;
static volatile uint32_t hcp_rgb_frame_done_count = 0;

static IRAM_ATTR bool hcp_rgb_on_vsync(esp_lcd_panel_handle_t panel, const esp_lcd_rgb_panel_event_data_t *edata,
                                       void *user_ctx) {
  hcp_rgb_vsync_count++;
  return false;
}

static IRAM_ATTR bool hcp_rgb_on_frame_complete(esp_lcd_panel_handle_t panel, const esp_lcd_rgb_panel_event_data_t *edata,
                                                void *user_ctx) {
  hcp_rgb_frame_done_count++;
  return false;
}

// Maximum bytes to log for init commands (truncated if larger)
static constexpr size_t MIPI_RGB_MAX_CMD_LOG_BYTES = 64;
static constexpr uint8_t MADCTL_MY = 0x80;     // Bit 7 Bottom to top
static constexpr uint8_t MADCTL_MX = 0x40;     // Bit 6 Right to left
static constexpr uint8_t MADCTL_MV = 0x20;     // Bit 5 Swap axes
static constexpr uint8_t MADCTL_ML = 0x10;     // Bit 4 Refresh bottom to top
static constexpr uint8_t MADCTL_BGR = 0x08;    // Bit 3 Blue-Green-Red pixel order
static constexpr uint8_t MADCTL_XFLIP = 0x02;  // Mirror the display horizontally
static constexpr uint8_t MADCTL_YFLIP = 0x01;  // Mirror the display vertically

void MipiRgb::setup_enables_() {
  if (!this->enable_pins_.empty()) {
    for (auto *pin : this->enable_pins_) {
      setup_output_pin(pin, true);
    }
    delay(10);
  }
  pulse_reset(this->reset_pin_, {.high_before_ms = 5, .low_ms = 5});
}

#ifdef USE_SPI
void MipiRgbSpi::setup() {
  this->setup_enables_();
  this->spi_setup();
  this->write_init_sequence_();
  if (this->is_failed())
    return;
  this->common_setup_();
}
void MipiRgbSpi::write_command_(uint8_t value) {
  this->enable();
  if (this->dc_pin_ == nullptr) {
    this->write(value, 9);
  } else {
    this->dc_pin_->digital_write(false);
    this->write_byte(value);
    this->dc_pin_->digital_write(true);
  }
  this->disable();
}

void MipiRgbSpi::write_data_(uint8_t value) {
  this->enable();
  if (this->dc_pin_ == nullptr) {
    this->write(value | 0x100, 9);
  } else {
    this->dc_pin_->digital_write(true);
    this->write_byte(value);
  }
  this->disable();
}

/**
 * this relies upon the init sequence being well-formed, which is guaranteed by the Python init code.
 */

void MipiRgbSpi::write_init_sequence_() {
  size_t index = 0;
  const uint8_t *seq = this->init_sequence_;
  const size_t len = this->init_sequence_len_;
  while (index != len) {
    if (len - index < 2) {
      this->mark_failed(LOG_STR("Malformed init sequence"));
      return;
    }
    uint8_t cmd = seq[index++];
    uint8_t x = seq[index++];
    if (x == DELAY_FLAG) {
      ESP_LOGD(TAG, "Delay %dms", cmd);
      delay(cmd);
    } else {
      uint8_t num_args = x & 0x7F;
      if (len - index < num_args) {
        this->mark_failed(LOG_STR("Malformed init sequence"));
        return;
      }
      if (cmd == SLEEP_OUT) {
        delay(120);  // NOLINT
      }
      const auto *ptr = seq + index;
      char hex_buf[format_hex_pretty_size(MIPI_RGB_MAX_CMD_LOG_BYTES)];
      ESP_LOGD(TAG, "Write command %02X, length %d, byte(s) %s", cmd, num_args,
               format_hex_pretty_to(hex_buf, ptr, num_args, '.'));
      index += num_args;
      this->write_command_(cmd);
      while (num_args-- != 0)
        this->write_data_(*ptr++);
      if (cmd == SLEEP_OUT)
        delay(10);
    }
  }
  this->spi_teardown();
  delay(10);
}

void MipiRgbSpi::dump_config() {
  MipiRgb::dump_config();
  LOG_PIN("  CS Pin: ", this->cs_);
  LOG_PIN("  DC Pin: ", this->dc_pin_);
  ESP_LOGCONFIG(TAG, "  SPI Data rate: %uMHz", (unsigned) (this->data_rate_ / 1000000));
}

#endif  // USE_SPI

void MipiRgb::setup() {
  this->setup_enables_();
  this->common_setup_();
}

#ifdef USE_ESP32_VARIANT_ESP32S3
void MipiRgb::loop() {
  static uint32_t last_ms = 0;
  static uint32_t last_vsync = 0;
  static uint32_t last_done = 0;
  uint32_t now = millis();
  if (now - last_ms < 1000)
    return;
  uint32_t vsync = hcp_rgb_vsync_count;
  uint32_t done = hcp_rgb_frame_done_count;
  uint32_t dv = vsync - last_vsync;
  uint32_t dd = done - last_done;
  last_vsync = vsync;
  last_done = done;
  last_ms = now;
  ESP_LOGI("hcp_rgb", "vsync=%u/s frame_complete=%u/s lost=%u | internal_dma_free=%u largest=%u",
           (unsigned) dv, (unsigned) dd, (unsigned) (dv > dd ? dv - dd : 0u),
           (unsigned) heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_DMA),
           (unsigned) heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_DMA));
}
#endif

void MipiRgb::common_setup_() {
  esp_lcd_rgb_panel_config_t config{};
  config.flags.fb_in_psram = 1;
  // HCP 定稿参数：pclk=12MHz，num_fbs = 1，bounce = 10 行；loop() 内做硬件丢帧计数诊断。
  config.num_fbs = 1;
  config.timings.h_res = this->width_;
  config.timings.v_res = this->height_;
  config.timings.hsync_pulse_width = this->hsync_pulse_width_;
  config.timings.hsync_back_porch = this->hsync_back_porch_;
  config.timings.hsync_front_porch = this->hsync_front_porch_;
  config.timings.vsync_pulse_width = this->vsync_pulse_width_;
  config.timings.vsync_back_porch = this->vsync_back_porch_;
  config.timings.vsync_front_porch = this->vsync_front_porch_;
  config.timings.flags.pclk_active_neg = this->pclk_inverted_;
  config.timings.pclk_hz = this->pclk_frequency_;
  config.clk_src = LCD_CLK_SRC_PLL160M;
  size_t data_pin_count = sizeof(this->data_pins_) / sizeof(this->data_pins_[0]);
  for (size_t i = 0; i != data_pin_count; i++) {
    config.data_gpio_nums[i] = static_cast<gpio_num_t>(this->data_pins_[i]->get_pin());
  }
  config.data_width = data_pin_count;
  config.disp_gpio_num = GPIO_NUM_NC;
  config.hsync_gpio_num = this->hsync_pin_ ? static_cast<gpio_num_t>(this->hsync_pin_->get_pin()) : GPIO_NUM_NC;
  config.vsync_gpio_num = this->vsync_pin_ ? static_cast<gpio_num_t>(this->vsync_pin_->get_pin()) : GPIO_NUM_NC;
  config.de_gpio_num = this->de_pin_ ? static_cast<gpio_num_t>(this->de_pin_->get_pin()) : GPIO_NUM_NC;
  config.pclk_gpio_num = static_cast<gpio_num_t>(this->pclk_pin_->get_pin());
  ESP_LOGI(TAG, "internal DMA-capable heap before RGB panel: free=%u largest=%u bytes",
           (unsigned) heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_DMA),
           (unsigned) heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_DMA));
  // HCP 定稿（2026-12-24 回退）：bounce = 10 行（16 行单次 ISR memcpy 15.3KB 过大，偶发整屏跳动）。
  //   20 行实测两次均因 EOF ISR 单次 memcpy 19.2KB + cache_msync + cache_preload 超过
  //   20 行扫描间隔（16MHz 下 650us），把 CPU/IDLE 饿死触发 Task WDT 并 OTA 回滚；
  //   降 pclk 拉长补数窗口才是正确方向，不增加单次 ISR 负载。
  config.bounce_buffer_size_px = this->width_ * 10;
  esp_err_t err = esp_lcd_new_rgb_panel(&config, &this->handle_);
  if (err == ESP_OK)
    ESP_LOGI(TAG, "RGB panel created, bounce buffer = 10 lines, num_fbs = 1, pclk = 12MHz");
  if (err == ESP_OK)
    err = esp_lcd_panel_reset(this->handle_);
  if (err == ESP_OK)
    err = esp_lcd_panel_init(this->handle_);
  if (err == ESP_OK) {
    esp_lcd_rgb_panel_event_callbacks_t cbs{};
    cbs.on_vsync = hcp_rgb_on_vsync;
    cbs.on_frame_buf_complete = hcp_rgb_on_frame_complete;
    esp_err_t cb_err = esp_lcd_rgb_panel_register_event_callbacks(this->handle_, &cbs, nullptr);
    if (cb_err != ESP_OK)
      ESP_LOGW(TAG, "register rgb event callbacks failed: %s", esp_err_to_name(cb_err));
  }
  if (err == ESP_OK) {
    void *fb = nullptr;
    err = esp_lcd_rgb_panel_get_frame_buffer(this->handle_, 1, &fb);
    if (err == ESP_OK && fb != nullptr) {
      this->fb_ = reinterpret_cast<uint16_t *>(fb);
    } else if (err == ESP_OK) {
      err = ESP_ERR_NO_MEM;
    }
  }
  if (err != ESP_OK) {
    ESP_LOGE(TAG, "lcd setup failed: %s", esp_err_to_name(err));
    this->mark_failed(LOG_STR("lcd setup failed"));
  }
  ESP_LOGCONFIG(TAG, "MipiRgb setup complete");
}

void MipiRgb::update() {
  if (this->is_failed())
    return;
  if (this->auto_clear_enabled_) {
    this->clear();
  }
  this->updating_ = true;
  if (this->show_test_card_) {
    this->test_card();
  } else if (this->page_ != nullptr) {
    this->page_->get_writer()(*this);
  } else if (this->writer_.has_value()) {
    (*this->writer_)(*this);
  } else {
    this->stop_poller();
  }
  this->updating_ = false;
  this->flush_dirty_();
}

void MipiRgb::flush_dirty_() {
  // Inside update() the one flush at its end sends everything
  if (this->updating_ || this->buffer_ == nullptr || this->x_low_ > this->x_high_ || this->y_low_ > this->y_high_)
    return;
  ESP_LOGV(TAG, "x_low %d, y_low %d, x_high %d, y_high %d", this->x_low_, this->y_low_, this->x_high_, this->y_high_);
  int w = this->x_high_ - this->x_low_ + 1;
  int h = this->y_high_ - this->y_low_ + 1;
  this->write_to_display_(this->x_low_, this->y_low_, w, h, reinterpret_cast<const uint8_t *>(this->buffer_),
                          this->x_low_, this->y_low_, this->width_ - w - this->x_low_);
  // invalidate watermarks
  this->x_low_ = this->width_;
  this->y_low_ = this->height_;
  this->x_high_ = 0;
  this->y_high_ = 0;
}

void MipiRgb::draw_pixels_internal(int x_start, int y_start, int w, int h, const uint8_t *ptr,
                                   display::ColorBitness bitness, bool big_endian, int x_offset, int y_offset,
                                   int x_pad) {
  if (w <= 0 || h <= 0 || this->is_failed())
    return;
  if (bitness != display::COLOR_BITNESS_565 || big_endian != this->big_endian_ || this->is_clipping()) {
    Display::draw_pixels_internal(x_start, y_start, w, h, ptr, bitness, big_endian, x_offset, y_offset, x_pad);
    this->mark_dirty_(x_start, y_start, w, h);
    this->flush_dirty_();
    return;
  }

  const int log_w = this->get_width();
  const int log_h = this->get_height();

  if (x_start < 0 || y_start < 0 || x_start + w > log_w || y_start + h > log_h) {
    return;
  }

  uint16_t *dst = this->buffer_ != nullptr ? this->buffer_ : this->fb_;
  const size_t stride = static_cast<size_t>(x_offset) + w + x_pad;
  const auto *src_origin =
      reinterpret_cast<const uint16_t *>(ptr) + (static_cast<size_t>(y_offset) * stride + x_offset);

  blit_rotated_565(dst, this->width_, this->height_, this->rotation_, src_origin, x_start, y_start, w, h, stride);
  if (dst == this->buffer_) {
    this->mark_dirty_(x_start, y_start, w, h);
    if (!this->updating_) {
      this->flush_dirty_();
    }
  }
}

void MipiRgb::write_to_display_(int x_start, int y_start, int w, int h, const uint8_t *ptr, int x_offset, int y_offset,
                                int x_pad) {
  esp_err_t err = ESP_OK;
  auto stride = (x_offset + w + x_pad) * 2;
  ptr += y_offset * stride + x_offset * 2;  // skip to the first pixel
  // x_ and y_offset are offsets into the source buffer, unrelated to our own offsets into the display.
  if (x_offset == 0 && x_pad == 0) {
    err = esp_lcd_panel_draw_bitmap(this->handle_, x_start, y_start, x_start + w, y_start + h, ptr);
  } else {
    // draw line by line
    for (int y = 0; y != h; y++) {
      err = esp_lcd_panel_draw_bitmap(this->handle_, x_start, y + y_start, x_start + w, y + y_start + 1, ptr);
      if (err != ESP_OK)
        break;
      ptr += stride;  // next line
    }
  }
  if (err != ESP_OK) {
    ESP_LOGE(TAG, "lcd_lcd_panel_draw_bitmap failed: %s", esp_err_to_name(err));
  }
}

bool MipiRgb::check_buffer_() {
  if (this->is_failed())
    return false;
  if (this->buffer_ != nullptr)
    return true;
  // this is dependent on the enum values.
  RAMAllocator<uint16_t> allocator;
  this->buffer_ = allocator.allocate(this->height_ * this->width_);
  if (this->buffer_ == nullptr) {
    this->mark_failed(LOG_STR("Could not allocate buffer for display!"));
    return false;
  }
  return true;
}

// Widen the dirty box to the drawn rectangle, even where the buffer already held the same values.
void MipiRgb::mark_dirty_(int x_start, int y_start, int w, int h) {
  int x1 = x_start, y1 = y_start;
  int x2 = x_start + w - 1, y2 = y_start + h - 1;
  this->rotate_(x1, y1);
  this->rotate_(x2, y2);
  const int right = static_cast<int>(this->width_) - 1;
  const int bottom = static_cast<int>(this->height_) - 1;
  const int left = std::clamp(std::min(x1, x2), 0, right);
  const int top = std::clamp(std::min(y1, y2), 0, bottom);
  x2 = std::clamp(std::max(x1, x2), 0, right);
  y2 = std::clamp(std::max(y1, y2), 0, bottom);
  // An empty box is low above high, so it is replaced rather than widened
  if (this->x_low_ > this->x_high_ || this->y_low_ > this->y_high_) {
    this->x_low_ = left;
    this->x_high_ = x2;
    this->y_low_ = top;
    this->y_high_ = y2;
    return;
  }
  this->x_low_ = std::min<int>(this->x_low_, left);
  this->x_high_ = std::max<int>(this->x_high_, x2);
  this->y_low_ = std::min<int>(this->y_low_, top);
  this->y_high_ = std::max<int>(this->y_high_, y2);
}

void MipiRgb::draw_pixel_at(int x, int y, Color color) {
  if (this->is_point_clipped(x, y) || this->is_failed())
    return;

  this->rotate_(x, y);
  if (x >= this->get_width_internal() || x < 0 || y >= this->get_height_internal() || y < 0) {
    return;
  }
  if (!this->check_buffer_())
    return;
  size_t pos = (y * this->width_) + x;
  uint16_t new_color = this->to_panel_565_(color);
  if (this->buffer_[pos] == new_color)
    return;
  this->buffer_[pos] = new_color;
  // low and high watermark may speed up drawing from buffer
  if (x < this->x_low_)
    this->x_low_ = x;
  if (y < this->y_low_)
    this->y_low_ = y;
  if (x > this->x_high_)
    this->x_high_ = x;
  if (y > this->y_high_)
    this->y_high_ = y;
}
void MipiRgb::fill(Color color) {
  if (!this->check_buffer_())
    return;

  // If clipping is active, fall back to base implementation
  if (this->get_clipping().is_set()) {
    Display::fill(color);
    return;
  }

  auto *ptr_16 = reinterpret_cast<uint16_t *>(this->buffer_);
  uint16_t new_color = this->to_panel_565_(color);
  std::fill_n(ptr_16, this->width_ * this->height_, new_color);
  this->x_low_ = 0;
  this->y_low_ = 0;
  this->x_high_ = this->width_ - 1;
  this->y_high_ = this->height_ - 1;
}

int MipiRgb::get_width() {
  switch (this->rotation_) {
    case display::DISPLAY_ROTATION_90_DEGREES:
    case display::DISPLAY_ROTATION_270_DEGREES:
      return this->get_height_internal();
    case display::DISPLAY_ROTATION_0_DEGREES:
    case display::DISPLAY_ROTATION_180_DEGREES:
    default:
      return this->get_width_internal();
  }
}

int MipiRgb::get_height() {
  switch (this->rotation_) {
    case display::DISPLAY_ROTATION_0_DEGREES:
    case display::DISPLAY_ROTATION_180_DEGREES:
      return this->get_height_internal();
    case display::DISPLAY_ROTATION_90_DEGREES:
    case display::DISPLAY_ROTATION_270_DEGREES:
    default:
      return this->get_width_internal();
  }
}

[[maybe_unused]] static const char *get_pin_name(GPIOPin *pin, std::span<char, GPIO_SUMMARY_MAX_LEN> buffer) {
  if (pin == nullptr)
    return "None";
  pin->dump_summary(buffer.data(), buffer.size());
  return buffer.data();
}

void MipiRgb::dump_pins_(uint8_t start, uint8_t end, const char *name, uint8_t offset) {
  char pin_summary[GPIO_SUMMARY_MAX_LEN];
  for (uint8_t i = start; i != end; i++) {
    this->data_pins_[i]->dump_summary(pin_summary, sizeof(pin_summary));
    ESP_LOGCONFIG(TAG, "  %s pin %d: %s", name, offset++, pin_summary);
  }
}

void MipiRgb::dump_config() {
  char reset_buf[GPIO_SUMMARY_MAX_LEN];
  char de_buf[GPIO_SUMMARY_MAX_LEN];
  char pclk_buf[GPIO_SUMMARY_MAX_LEN];
  char hsync_buf[GPIO_SUMMARY_MAX_LEN];
  char vsync_buf[GPIO_SUMMARY_MAX_LEN];
  ESP_LOGCONFIG(TAG,
                "MIPI_RGB LCD"
                "\n  Model: %s"
                "\n  Width: %u"
                "\n  Height: %u"
                "\n  Rotation: %d degrees"
                "\n  PCLK Inverted: %s"
                "\n  HSync Pulse Width: %u"
                "\n  HSync Back Porch: %u"
                "\n  HSync Front Porch: %u"
                "\n  VSync Pulse Width: %u"
                "\n  VSync Back Porch: %u"
                "\n  VSync Front Porch: %u"
                "\n  Invert Colors: %s"
                "\n  Pixel Clock: %uMHz"
                "\n  Reset Pin: %s"
                "\n  DE Pin: %s"
                "\n  PCLK Pin: %s"
                "\n  HSYNC Pin: %s"
                "\n  VSYNC Pin: %s",
                this->model_, this->width_, this->height_, this->rotation_, YESNO(this->pclk_inverted_),
                this->hsync_pulse_width_, this->hsync_back_porch_, this->hsync_front_porch_, this->vsync_pulse_width_,
                this->vsync_back_porch_, this->vsync_front_porch_, YESNO(this->invert_colors_),
                (unsigned) (this->pclk_frequency_ / 1000000), get_pin_name(this->reset_pin_, reset_buf),
                get_pin_name(this->de_pin_, de_buf), get_pin_name(this->pclk_pin_, pclk_buf),
                get_pin_name(this->hsync_pin_, hsync_buf), get_pin_name(this->vsync_pin_, vsync_buf));

  this->dump_pins_(8, 13, "Blue", 0);
  this->dump_pins_(13, 16, "Green", 0);
  this->dump_pins_(0, 3, "Green", 3);
  this->dump_pins_(3, 8, "Red", 0);
}

}  // namespace esphome::mipi_rgb
#endif  // defined(USE_ESP32_VARIANT_ESP32S3) || defined(USE_ESP32_VARIANT_ESP32P4) ||
        // defined(USE_ESP32_VARIANT_ESP32S31)
''',
}

MODES = {
    "baseline": (12, 10, 1),
    "pclk14": (14, 10, 1),
    "pclk18": (18, 10, 1),
    "bounce16": (12, 16, 1),
    "fbs2": (12, 10, 2),
    "vendor_all": (18, 16, 2),
    "combo18_16_fbs1": (18, 16, 1),
}

# 相对路径 -> (D 盘路径, [W 盘路径, ...])
# W:/esphome 已按硬件分目录，HCP 专属资源位于 W:/esphome/ha_control_panel/。
PATHS = {
    "board/board_hcp.yaml": ("board/board_hcp.yaml", ["ha_control_panel/board/board_hcp.yaml"]),
    "components/mipi_rgb/mipi_rgb.cpp": ("components/mipi_rgb/mipi_rgb.cpp", ["ha_control_panel/components/mipi_rgb/mipi_rgb.cpp"]),
}
CHECK_ONLY = [
    "components/mipi_rgb/mipi_rgb.h",
    "ui_ha_control_panel/ui_common.yaml",
]
# 两份入口在 W 盘带 ha_control_panel/ 路径前缀，MD5 天然不同，不做一致性比对
PREFIX_ONLY = [
    "ha-control-panel.yaml",
    "ha-control-panel-release.yaml",
]


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def replace_once(text: str, old: str, new: str, label: str) -> str:
    n = text.count(old)
    if n != 1:
        raise RuntimeError(f"替换失败 [{label}]: 期望唯一匹配 1 处，实际 {n} 处\n  目标片段: {old!r}")
    return text.replace(old, new, 1)


def build_board(template: str, pclk: int, bounce: int, fbs: int, mode: str) -> str:
    hz = pclk * 1000000 / (520 * 510)
    old_comment = "    # 2026-12-24 二次定稿：pclk 12MHz（刷新约 45.3Hz），bounce 10 行，num_fbs=1（bounce 16 行单次 ISR memcpy 15.3KB，偶发整屏跳动，已回退）。S3 无 transfer buffer、FIFO 仅 16 像素、"
    new_comment = f"    # 试验模式 [{mode}]：pclk {pclk}MHz（刷新 {hz:.1f}Hz），bounce {bounce} 行，num_fbs={fbs}。S3 无 transfer buffer、FIFO 仅 16 像素、"
    text = replace_once(template, old_comment, new_comment, "board pclk 注释")
    text = replace_once(text, "    pclk_frequency: 12MHz", f"    pclk_frequency: {pclk}MHz", "board pclk_frequency")
    return text


def build_cpp(template: str, pclk: int, bounce: int, fbs: int, mode: str) -> str:
    text = replace_once(
        template,
        "  // HCP 定稿参数：pclk=12MHz，num_fbs = 1，bounce = 10 行；loop() 内做硬件丢帧计数诊断。\n  config.num_fbs = 1;",
        f"  // HCP 试验模式 [{mode}]：pclk={pclk}MHz，num_fbs = {fbs}，bounce = {bounce} 行；loop() 内做硬件丢帧计数诊断。\n  config.num_fbs = {fbs};",
        "cpp num_fbs",
    )
    text = replace_once(
        text,
        "  config.bounce_buffer_size_px = this->width_ * 10;",
        f"  config.bounce_buffer_size_px = this->width_ * {bounce};",
        "cpp bounce 值",
    )
    text = replace_once(
        text,
        '    ESP_LOGI(TAG, "RGB panel created, bounce buffer = 10 lines, num_fbs = 1, pclk = 12MHz");',
        f'    ESP_LOGI(TAG, "RGB panel created, bounce buffer = {bounce} lines, num_fbs = {fbs}, pclk = {pclk}MHz");',
        "cpp 启动日志",
    )
    return text


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in MODES:
        print("用法: python tools/hcp_rgb_tune.py <" + "|".join(MODES) + ">")
        return 2
    mode = sys.argv[1]
    pclk, bounce, fbs = MODES[mode]

    if not W_ROOT.is_dir():
        raise RuntimeError(f"找不到 W:/esphome: {W_ROOT}")

    if mode == "baseline":
        outputs = {rel: TEMPLATES[rel].encode("utf-8") for rel in PATHS}
    else:
        outputs = {
            "board/board_hcp.yaml": build_board(TEMPLATES["board/board_hcp.yaml"], pclk, bounce, fbs, mode).encode("utf-8"),
            "components/mipi_rgb/mipi_rgb.cpp": build_cpp(TEMPLATES["components/mipi_rgb/mipi_rgb.cpp"], pclk, bounce, fbs, mode).encode("utf-8"),
        }

    for rel, (d_rel, w_rels) in PATHS.items():
        data = outputs[rel]
        targets = [(FW, d_rel)] + [(W_ROOT, w_rel) for w_rel in w_rels]
        for root, sub in targets:
            dst = root / sub
            dst.write_bytes(data)
            print(f"写入 {dst}  md5={md5(data)}")

    print(f"\n模式 [{mode}]：pclk={pclk}MHz / bounce={bounce}行 / num_fbs={fbs}")
    for rel in CHECK_ONLY:
        w_rel = f"{W_SUB}/{rel}"
        d_hash = md5((FW / rel).read_bytes())
        w_hash = md5((W_ROOT / w_rel).read_bytes())
        flag = "OK" if d_hash == w_hash else "!! D/W 不一致（未改动，请人工确认）"
        print(f"  {rel}: {flag}")
    for rel in PREFIX_ONLY:
        print(f"  {rel}: W 盘含 {W_SUB}/ 路径前缀，跳过 MD5 比对")

    print("\n下一步：在 W:/esphome 编译并刷写 ha-control-panel.yaml，观察静止/触摸闪影与日志 hcp_rgb 的 lost 计数。")
    print("要回退：python tools/hcp_rgb_tune.py baseline")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"错误: {exc}", file=sys.stderr)
        sys.exit(1)
