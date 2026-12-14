// Jojo 6-channel 18650 charger firmware
// Board: ESP32-C3 Super Mini on the Jojo charger PCB
// Pin map taken from ESP32_6ch_charger.kicad_pcb (see config.h / README)

#include <Wire.h>
#include <WiFi.h>
#include <WebServer.h>
#include <Preferences.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "config.h"
#include "webpage.h"

Adafruit_SSD1306 oled(OLED_W, OLED_H, &Wire, -1);
WebServer server(80);
Preferences prefs;

enum CellStatus : uint8_t { ST_EMPTY, ST_REVERSED, ST_CHARGING, ST_DONE };

struct Cell {
  float volts;       // filtered cell voltage, or NAN if empty
  float raw;         // last CE-off measurement
  float stop;        // 3.5 .. 4.2
  float cal;         // multiplier on (adc_mV/1000 * 2)
  CellStatus status;
  bool ceOn;         // desired CE pin state
  uint8_t presentCount;
  uint8_t emptyCount;
};

Cell cells[6];
int selected = 0;            // 0..5
uint8_t pcfOut = 0xFF;       // last byte written to the PCF8574
uint32_t lastMeasure = 0;
uint32_t bootMs = 0;
bool splashDone = false;
String staIp;

// Button state (active low on P6/P7)
bool selDown = false, setDown = false;
uint32_t selAt = 0, setAt = 0, setRepeatAt = 0;

// ---- PCF8574 (Wire, no library) ------------------------------------------
bool pcfWrite(uint8_t value) {
  // Always leave P6/P7 high so the buttons can pull them low.
  value |= PCF_BUTTON_MASK;
  Wire.beginTransmission(PCF8574_ADDR);
  Wire.write(value);
  if (Wire.endTransmission() != 0) return false;
  pcfOut = value;
  return true;
}

uint8_t pcfRead() {
  if (Wire.requestFrom((int)PCF8574_ADDR, 1) != 1) return 0xFF;
  return Wire.read();
}

void applyCE() {
  uint8_t v = PCF_BUTTON_MASK;
  for (int i = 0; i < 6; i++) {
    if (cells[i].ceOn) v |= (1 << PCF_CE_BITS[i]);
  }
  pcfWrite(v);
}

void setAllCE(bool on) {
  uint8_t v = PCF_BUTTON_MASK;
  if (on) v |= 0x3F;
  pcfWrite(v);
}

// ---- Mux + ADC ------------------------------------------------------------
void muxSelect(int ch) {
  // ch 0..5 → CD4051 Y0..Y5 → SENSE1..SENSE6
  digitalWrite(PIN_MUX_A, (ch & 1) ? HIGH : LOW);
  digitalWrite(PIN_MUX_B, (ch & 2) ? HIGH : LOW);
  digitalWrite(PIN_MUX_C, (ch & 4) ? HIGH : LOW);
}

float readAdcVolts(int ch) {
  muxSelect(ch);
  delay(MUX_SETTLE_MS);
  // Discard min/max, average the rest. analogReadMilliVolts is calibrated
  // in the ESP32 Arduino core (millivolts at GPIO0, before the divider).
  int32_t acc = 0, mn = 100000, mx = -100000;
  for (int i = 0; i < ADC_SAMPLES; i++) {
    int32_t mv = analogReadMilliVolts(PIN_ADC);
    acc += mv;
    if (mv < mn) mn = mv;
    if (mv > mx) mx = mv;
    delayMicroseconds(250);
  }
  if (ADC_SAMPLES >= 4) acc -= (mn + mx);
  int n = (ADC_SAMPLES >= 4) ? (ADC_SAMPLES - 2) : ADC_SAMPLES;
  float vadc = (acc / (float)n) / 1000.0f;
  return vadc * DIVIDER_GAIN * cells[ch].cal;
}

// 18650 remaining-capacity estimate from resting-ish voltage (optimistic
// while charging). Used only on the web page; the OLED shows voltage only.
int voltageToPercent(float v) {
  static const float tV[] = {3.00, 3.20, 3.40, 3.50, 3.60, 3.70, 3.80, 3.90, 4.00, 4.10, 4.20};
  static const int   tP[] = {   0,    5,   12,   20,   32,   45,   58,   70,   82,   92,  100};
  if (v <= tV[0]) return 0;
  if (v >= tV[10]) return 100;
  for (int i = 0; i < 10; i++) {
    if (v <= tV[i + 1]) {
      float f = (v - tV[i]) / (tV[i + 1] - tV[i]);
      return (int)(tP[i] + f * (tP[i + 1] - tP[i]) + 0.5f);
    }
  }
  return 100;
}

const char *statusName(CellStatus s) {
  switch (s) {
    case ST_CHARGING: return "charging";
    case ST_DONE:     return "done";
    case ST_REVERSED: return "reversed";
    default:          return "empty";
  }
}

// ---- Measurement + charge control ----------------------------------------
void updateCellState(int i, float v) {
  Cell &c = cells[i];
  c.raw = v;

  bool emptyish = (v < EMPTY_V);
  if (emptyish) {
    if (c.emptyCount < 5) c.emptyCount++;
    c.presentCount = 0;
  } else {
    if (c.presentCount < 5) c.presentCount++;
    c.emptyCount = 0;
  }

  if (c.emptyCount >= 2) {
    c.volts = NAN;
    c.status = ST_EMPTY;
    c.ceOn = true;          // keep CE armed so a newly inserted cell starts charging
    return;
  }
  if (c.presentCount < 2 && c.status == ST_EMPTY) {
    return;                 // wait for a second confirmation before leaving empty
  }

  // Light EMA so a single noisy sample doesn't trip the stop.
  if (isnan(c.volts)) c.volts = v;
  else c.volts = 0.45f * v + 0.55f * c.volts;

  if (c.volts >= c.stop) {
    c.status = ST_DONE;
    c.ceOn = false;
  } else if (c.status == ST_DONE && c.volts > c.stop - STOP_HYST) {
    c.status = ST_DONE;
    c.ceOn = false;
  } else {
    c.status = ST_CHARGING;
    c.ceOn = true;
  }
}

void measureAll() {
  // Brief CE-off so we read the cell, not the TP4056 charge voltage.
  uint8_t saved = pcfOut;
  setAllCE(false);
  delay(CE_OFF_SETTLE_MS);
  for (int i = 0; i < 6; i++) {
    updateCellState(i, readAdcVolts(i));
  }
  // Restore desired CE from the just-updated state (not the stale saved byte).
  applyCE();
  (void)saved;
}

// ---- NVS ------------------------------------------------------------------
void loadSettings() {
  prefs.begin("jojochg", true);
  for (int i = 0; i < 6; i++) {
    int stopT = prefs.getUChar((String("s") + i).c_str(), (uint8_t)lroundf(STOP_DEFAULT * 10));
    if (stopT < 35) stopT = 35;
    if (stopT > 42) stopT = 42;
    cells[i].stop = stopT / 10.0f;
    int calT = prefs.getUShort((String("c") + i).c_str(), (uint16_t)lroundf(CAL_DEFAULT[i] * 1000));
    if (calT < 800) calT = 800;
    if (calT > 1250) calT = 1250;
    cells[i].cal = calT / 1000.0f;
  }
  prefs.end();
}

void saveStop(int i) {
  prefs.begin("jojochg", false);
  uint8_t t = (uint8_t)lroundf(cells[i].stop * 10);
  prefs.putUChar((String("s") + i).c_str(), t);
  prefs.end();
}

void saveCal(int i) {
  prefs.begin("jojochg", false);
  uint16_t t = (uint16_t)lroundf(cells[i].cal * 1000);
  prefs.putUShort((String("c") + i).c_str(), t);
  prefs.end();
}

void stepStop(int i, int dir) {
  int t = (int)lroundf(cells[i].stop * 10) + dir;
  if (t > 42) t = 35;
  if (t < 35) t = 42;
  cells[i].stop = t / 10.0f;
  saveStop(i);
}

void setStopValue(int i, float v) {
  int t = (int)lroundf(v * 10);
  if (t < 35) t = 35;
  if (t > 42) t = 42;
  cells[i].stop = t / 10.0f;
  saveStop(i);
}

// ---- Buttons (on PCF8574 P6/P7, active low) -------------------------------
void pollButtons() {
  uint8_t r = pcfRead();
  bool sel = ((r >> PCF_BTN_SELECT) & 1) == 0;
  bool set = ((r >> PCF_BTN_SET) & 1) == 0;
  uint32_t now = millis();

  if (sel && !selDown && (now - selAt >= BTN_DEBOUNCE_MS)) {
    selected = (selected + 1) % 6;
    selAt = now;
  }
  if (!sel) selAt = now;
  selDown = sel;

  if (set && !setDown && (now - setAt >= BTN_DEBOUNCE_MS)) {
    stepStop(selected, +1);
    setAt = now;
    setRepeatAt = now;
  } else if (set && setDown && (now - setAt >= 650) && (now - setRepeatAt >= BTN_REPEAT_MS)) {
    // Long-press SET: auto-repeat the 0.1 V step
    stepStop(selected, +1);
    setRepeatAt = now;
  }
  if (!set) setAt = now;
  setDown = set;
}

// ---- OLED -----------------------------------------------------------------
void drawSplash() {
  oled.clearDisplay();
  oled.setTextColor(SSD1306_WHITE);
  oled.setTextSize(1);
  oled.setCursor(22, 8);
  oled.print("JOJO CHARGER");
  oled.setCursor(10, 24);
  oled.print("6-ch 18650");
  oled.setCursor(10, 38);
  oled.print("AP ");
  oled.print(WIFI_AP_SSID);
  oled.setCursor(10, 50);
  oled.print(WiFi.softAPIP());
  oled.display();
}

void drawGrid() {
  oled.clearDisplay();
  oled.setTextColor(SSD1306_WHITE);
  oled.setTextSize(1);

  for (int i = 0; i < 6; i++) {
    int col = (i / 3) * 64;
    int row = (i % 3) * 18;
    if (i == selected) {
      oled.drawRect(col, row, 64, 18, SSD1306_WHITE);
    }
    oled.setCursor(col + 3, row + 1);
    oled.print("CH");
    oled.print(i + 1);

    const char *mark = " ";
    if (cells[i].status == ST_CHARGING) mark = "+";
    else if (cells[i].status == ST_DONE) mark = "*";
    oled.setCursor(col + 54, row + 1);
    oled.print(mark);

    oled.setCursor(col + 3, row + 9);
    if (cells[i].status == ST_EMPTY || cells[i].status == ST_REVERSED || isnan(cells[i].volts)) {
      oled.print("--");
    } else {
      oled.print(cells[i].volts, 2);
      oled.print("V");
    }
  }

  // Footer: selected cell's stop voltage
  oled.drawFastHLine(0, 54, 128, SSD1306_WHITE);
  oled.setCursor(2, 56);
  oled.print("CH");
  oled.print(selected + 1);
  oled.print(" STOP ");
  oled.print(cells[selected].stop, 1);
  oled.print("V");
  oled.display();
}

// ---- Web ------------------------------------------------------------------
void sendStatus() {
  String j = "{\"selected\":";
  j += (selected + 1);
  j += ",\"cells\":[";
  for (int i = 0; i < 6; i++) {
    if (i) j += ',';
    bool shown = (cells[i].status == ST_CHARGING || cells[i].status == ST_DONE) && !isnan(cells[i].volts);
    j += "{\"ch\":";
    j += (i + 1);
    j += ",\"stop\":";
    j += String(cells[i].stop, 1);
    j += ",\"status\":\"";
    j += statusName(cells[i].status);
    j += "\"";
    if (shown) {
      j += ",\"v\":";
      j += String(cells[i].volts, 2);
      j += ",\"pct\":";
      j += voltageToPercent(cells[i].volts);
    } else {
      j += ",\"v\":null,\"pct\":null";
    }
    j += '}';
  }
  j += "]}";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", j);
}

int argChannel() {
  if (!server.hasArg("ch")) return -1;
  int ch = server.arg("ch").toInt();
  if (ch < 1 || ch > 6) return -1;
  return ch - 1;
}

void handleStop() {
  int i = argChannel();
  if (i < 0 || !server.hasArg("v")) {
    server.send(400, "text/plain", "need ch=1..6 and v");
    return;
  }
  setStopValue(i, server.arg("v").toFloat());
  server.send(200, "text/plain", "ok");
}

void handleSelect() {
  int i = argChannel();
  if (i < 0) {
    server.send(400, "text/plain", "need ch=1..6");
    return;
  }
  selected = i;
  server.send(200, "text/plain", "ok");
}

void handleCal() {
  int i = argChannel();
  if (i < 0 || !server.hasArg("v")) {
    server.send(400, "text/plain", "need ch=1..6 and v=<DMM volts>");
    return;
  }
  float measured = server.arg("v").toFloat();
  float current = isnan(cells[i].raw) ? cells[i].volts : cells[i].raw;
  if (measured < 2.5f || measured > 4.35f || isnan(current) || current < 1.0f) {
    server.send(400, "text/plain", "cell must be present; DMM voltage 2.5-4.35");
    return;
  }
  // New cal so (adc*2*oldCal) * (new/old) = measured
  float uncal = current / cells[i].cal;
  if (uncal < 0.5f) {
    server.send(400, "text/plain", "bad reading");
    return;
  }
  cells[i].cal = measured / uncal;
  if (cells[i].cal < 0.80f) cells[i].cal = 0.80f;
  if (cells[i].cal > 1.25f) cells[i].cal = 1.25f;
  cells[i].volts = measured;
  cells[i].raw = measured;
  saveCal(i);
  server.send(200, "text/plain", "ok");
}

void handleRoot() {
  server.sendHeader("Cache-Control", "no-store");
  server.send_P(200, "text/html", PAGE_HTML);
}

void setupWeb() {
  server.on("/", HTTP_GET, handleRoot);
  server.on("/api/status", HTTP_GET, sendStatus);
  server.on("/api/stop", HTTP_POST, handleStop);
  server.on("/api/stop", HTTP_GET, handleStop);
  server.on("/api/select", HTTP_POST, handleSelect);
  server.on("/api/select", HTTP_GET, handleSelect);
  server.on("/api/cal", HTTP_POST, handleCal);
  server.on("/api/cal", HTTP_GET, handleCal);
  server.begin();
}

void setupWiFi() {
  const char *apPass = WIFI_AP_PASS;
  if (apPass && apPass[0] && strlen(apPass) < 8) apPass = NULL;

  bool haveSta = (WIFI_STA_SSID[0] != '\0');
  WiFi.mode(haveSta ? WIFI_AP_STA : WIFI_AP);
  WiFi.setHostname("jojo-charger");
  WiFi.softAP(WIFI_AP_SSID, (apPass && apPass[0]) ? apPass : NULL);

  if (haveSta) {
    WiFi.begin(WIFI_STA_SSID, WIFI_STA_PASS);
    uint32_t t0 = millis();
    while (WiFi.status() != WL_CONNECTED && millis() - t0 < 8000) {
      delay(200);
    }
    if (WiFi.status() == WL_CONNECTED) staIp = WiFi.localIP().toString();
  }
}

// ---- Serial helpers -------------------------------------------------------
void printStatus() {
  Serial.println(F("--- Jojo Charger ---"));
  for (int i = 0; i < 6; i++) {
    Serial.print(i == selected ? '>' : ' ');
    Serial.print(F("CH"));
    Serial.print(i + 1);
    Serial.print(' ');
    if (isnan(cells[i].volts)) Serial.print(F("--    "));
    else Serial.printf("%5.2fV", cells[i].volts);
    Serial.print(F("  stop "));
    Serial.print(cells[i].stop, 1);
    Serial.print(F("  "));
    Serial.print(statusName(cells[i].status));
    Serial.print(F("  cal "));
    Serial.println(cells[i].cal, 3);
  }
  Serial.print(F("AP http://"));
  Serial.println(WiFi.softAPIP());
  if (staIp.length()) {
    Serial.print(F("STA http://"));
    Serial.println(staIp);
  }
}

void handleSerial() {
  if (!Serial.available()) return;
  String line = Serial.readStringUntil('\n');
  line.trim();
  if (line.length() == 0) return;
  if (line == "status" || line == "s") {
    printStatus();
    return;
  }
  // cal <ch> <DMM volts>   e.g.  cal 1 4.12
  if (line.startsWith("cal ")) {
    int ch = 0;
    float v = 0;
    if (sscanf(line.c_str(), "cal %d %f", &ch, &v) == 2 && ch >= 1 && ch <= 6) {
      int i = ch - 1;
      float current = isnan(cells[i].raw) ? cells[i].volts : cells[i].raw;
      if (isnan(current) || current < 1.0f) {
        Serial.println(F("insert a cell first"));
        return;
      }
      float uncal = current / cells[i].cal;
      cells[i].cal = v / uncal;
      if (cells[i].cal < 0.80f) cells[i].cal = 0.80f;
      if (cells[i].cal > 1.25f) cells[i].cal = 1.25f;
      cells[i].volts = v;
      cells[i].raw = v;
      saveCal(i);
      Serial.printf("CH%d cal=%.3f\n", ch, cells[i].cal);
    } else {
      Serial.println(F("usage: cal <1-6> <DMM volts>"));
    }
    return;
  }
  if (line.startsWith("stop ")) {
    int ch = 0;
    float v = 0;
    if (sscanf(line.c_str(), "stop %d %f", &ch, &v) == 2 && ch >= 1 && ch <= 6) {
      setStopValue(ch - 1, v);
      Serial.printf("CH%d stop=%.1f\n", ch, cells[ch - 1].stop);
    }
    return;
  }
  Serial.println(F("commands: status | cal <ch> <volts> | stop <ch> <volts>"));
}

// ---- Arduino --------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(200);
  Serial.println(F("\nJojo 6-ch 18650 charger"));

  for (int i = 0; i < 6; i++) {
    cells[i].volts = NAN;
    cells[i].raw = NAN;
    cells[i].stop = STOP_DEFAULT;
    cells[i].cal = CAL_DEFAULT[i];
    cells[i].status = ST_EMPTY;
    cells[i].ceOn = true;
    cells[i].presentCount = 0;
    cells[i].emptyCount = 5;
  }
  loadSettings();

  pinMode(PIN_MUX_A, OUTPUT);
  pinMode(PIN_MUX_B, OUTPUT);
  pinMode(PIN_MUX_C, OUTPUT);
  muxSelect(0);
  analogSetPinAttenuation(PIN_ADC, ADC_11db);

  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(400000);
  pcfWrite(0xFF);   // all CE enabled, button pull-ups on

  if (!oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR)) {
    Serial.println(F("SSD1306 not found at 0x3C"));
  } else {
    oled.clearDisplay();
    oled.display();
  }

  setupWiFi();
  setupWeb();
  bootMs = millis();
  if (oled.width()) drawSplash();

  Serial.print(F("AP SSID "));
  Serial.print(WIFI_AP_SSID);
  Serial.print(F("  http://"));
  Serial.println(WiFi.softAPIP());
  if (staIp.length()) {
    Serial.print(F("STA http://"));
    Serial.println(staIp);
  }
  Serial.println(F("Type 'status' or 'cal 1 4.12'"));
}

void loop() {
  server.handleClient();
  pollButtons();
  handleSerial();

  uint32_t now = millis();
  if (!splashDone) {
    if (now - bootMs >= OLED_SPLASH_MS) {
      splashDone = true;
      lastMeasure = 0;   // measure immediately after the splash
    } else {
      return;
    }
  }

  if (lastMeasure == 0 || now - lastMeasure >= MEASURE_PERIOD_MS) {
    lastMeasure = now;
    measureAll();
    drawGrid();
  }
}
