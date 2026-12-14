#pragma once

// ---------------------------------------------------------------------------
// Jojo 6-channel 18650 charger — board / user config
// Hardware: ESP32-C3 Super Mini + this PCB (see README for the pin map)
// ---------------------------------------------------------------------------

// I2C (ESP32-C3 Super Mini default I2C pins; 4.7k pull-ups to 3V3 on the PCB)
static const int PIN_SDA = 8;
static const int PIN_SCL = 9;

// 4051 mux (TC74HC4051AF, CD4051B pinout) COM -> ESP32 GPIO0 (ADC1_CH0); 1 nF C0G on COM
static const int PIN_ADC = 0;

// Mux select: 4051 A/B/C = GPIO1 / GPIO3 / GPIO4
static const int PIN_MUX_A = 1;
static const int PIN_MUX_B = 3;
static const int PIN_MUX_C = 4;

// 4051 Y0–Y5 = SENSE1–SENSE6, so channel N uses ABC = N-1
// Y6 and Y7 are tied to GND on this board (unused)

// PCF8574T, A0=A1=A2=GND => 7-bit address 0x20 (not the PCF8574A 0x38)
static const uint8_t PCF8574_ADDR = 0x20;

// PCF8574 port bits (P0–P5 drive TP4056 CE1–CE6, active HIGH = charge)
// P6 = SW1 SELECT, P7 = SW2 SET (both active-low to GND; must be written HIGH)
static const uint8_t PCF_CE_BITS[6] = {0, 1, 2, 3, 4, 5};
static const uint8_t PCF_BTN_SELECT = 6;
static const uint8_t PCF_BTN_SET    = 7;
static const uint8_t PCF_BUTTON_MASK = 0xC0;  // always keep P6/P7 high when writing

// OLED SSD1306 128x64 I2C
static const uint8_t OLED_ADDR = 0x3C;
static const int OLED_W = 128;
static const int OLED_H = 64;

// 100k/100k divider on each cell => Vcell = Vadc * 2 * cal
static const float DIVIDER_GAIN = 2.0f;

// Per-cell default calibration (1.00 = no correction). Override in NVS
// after measuring with a DMM, or via the web/serial cal command.
static const float CAL_DEFAULT[6] = {1.00f, 1.00f, 1.00f, 1.00f, 1.00f, 1.00f};

// Stop voltage
static const float STOP_MIN = 3.5f;
static const float STOP_MAX = 4.2f;
static const float STOP_STEP = 0.1f;
static const float STOP_DEFAULT = 4.2f;
static const float STOP_HYST = 0.08f;      // resume charge this far below the stop
static const float EMPTY_V = 0.45f;        // below this = empty / isolated / reversed

// Timing
static const uint32_t MEASURE_PERIOD_MS = 800;
static const uint32_t CE_OFF_SETTLE_MS  = 40;
static const uint32_t MUX_SETTLE_MS     = 10;   // 50k divider x 1nF on COM: tau ~51 us, 10 ms = huge margin
static const int      ADC_SAMPLES       = 10;
static const uint32_t BTN_DEBOUNCE_MS   = 40;
static const uint32_t BTN_REPEAT_MS     = 350;  // long-press auto-repeat for SET
static const uint32_t OLED_SPLASH_MS    = 2500;

// Wi-Fi. Leave WIFI_STA_SSID empty to stay in AP-only mode.
// AP password must be 8+ characters for WPA2, or empty for an open AP.
#define WIFI_AP_SSID  "Jojo-Charger"
#define WIFI_AP_PASS  "jojocharge"

#define WIFI_STA_SSID  ""
#define WIFI_STA_PASS  ""
