// SafeNode room node (bench prototype, not certified equipment)
#include <WiFi.h>
#include <HTTPClient.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include "secrets.h"   // copy secrets.example.h to secrets.h and edit it

const int TEMP_PIN = 4, SMOKE_PIN = 34, CALL_PIN = 33, BUZZER_PIN = 26;
const float HEAT_LIMIT_C = 57.0, RISE_LIMIT_C = 8.0;   // placeholders
const int SMOKE_LIMIT = 2000;                          // calibrate
const unsigned long WARMUP_MS = 60000;                 // MQ-2 warm-up
const int HISTORY = 30;                                // 30 samples x 2 s = 1 minute

OneWire wire(TEMP_PIN);
DallasTemperature sensors(&wire);
float history[HISTORY];
int count = 0, head = 0;
bool alarmOn = false;                                  // latched until reset
unsigned long lastWifiTry = 0;

// The alarm never depends on Wi-Fi. This only reports readings to the dashboard.
void keepWifiAlive() {
  if (WiFi.status() == WL_CONNECTED) return;
  if (millis() - lastWifiTry < 10000 && lastWifiTry != 0) return;
  lastWifiTry = millis();
  WiFi.disconnect();
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);                // returns at once, no waiting
}

void sendReading(const String &json) {
  if (WiFi.status() != WL_CONNECTED) return;
  HTTPClient http;
  http.setTimeout(1500);                               // never hold up the loop for long
  if (!http.begin(SERVER_URL)) return;
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-SafeNode-Key", API_KEY);
  int code = http.POST(json);
  if (code != 200) Serial.printf("dashboard report failed: %d\n", code);
  http.end();
}

void setup() {
  Serial.begin(115200);
  pinMode(CALL_PIN, INPUT_PULLUP);                     // normally closed to GND
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);
  sensors.begin();
  WiFi.mode(WIFI_STA);
  keepWifiAlive();
}

void loop() {
  sensors.requestTemperatures();
  float t = sensors.getTempCByIndex(0);
  bool tempOk = t != DEVICE_DISCONNECTED_C;
  float rise = 0;
  if (tempOk) {
    if (count > 0) {
      float oldest = history[count < HISTORY ? 0 : head];
      rise = t - oldest;
    }
    history[head] = t;
    head = (head + 1) % HISTORY;
    if (count < HISTORY) count++;
  }

  int smoke = analogRead(SMOKE_PIN);
  bool call = digitalRead(CALL_PIN) == HIGH;           // open circuit = alarm
  bool smokeHigh = millis() > WARMUP_MS && smoke >= SMOKE_LIMIT;
  bool hot = tempOk && (t >= HEAT_LIMIT_C || rise >= RISE_LIMIT_C);

  if (call || smokeHigh || hot) alarmOn = true;
  digitalWrite(BUZZER_PIN, alarmOn ? HIGH : LOW);

  String json = String("{\"zone\":\"") + ZONE_NAME + "\",\"temp_c\":" +
                (tempOk ? String(t, 1) : String("null")) +
                ",\"temp_rise_c\":" + String(rise, 1) +
                ",\"smoke_raw\":" + String(smoke) +
                ",\"call_point\":" + (call ? "true" : "false") +
                ",\"alarm\":" + (alarmOn ? "true" : "false") + "}";
  Serial.println(json);

  keepWifiAlive();
  sendReading(json);                                   // after the buzzer is already set

  // Poll the call point often between samples so a press is not missed.
  for (int i = 0; i < 25; i++) {
    if (digitalRead(CALL_PIN) == HIGH) { alarmOn = true; digitalWrite(BUZZER_PIN, HIGH); }
    delay(50);
  }
}
