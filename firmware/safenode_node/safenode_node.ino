// SafeNode room node (bench prototype, not certified equipment)
#include <OneWire.h>
#include <DallasTemperature.h>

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

void setup() {
  Serial.begin(115200);
  pinMode(CALL_PIN, INPUT_PULLUP);                     // normally closed to GND
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);
  sensors.begin();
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

  Serial.printf("{\"zone\":\"Bench\",\"temp_c\":%s,\"temp_rise_c\":%.1f,\"smoke_raw\":%d,\"call_point\":%s,\"alarm\":%s}\n",
                tempOk ? String(t, 1).c_str() : "null", rise, smoke,
                call ? "true" : "false", alarmOn ? "true" : "false");

  // Poll the call point often between samples so a press is not missed.
  for (int i = 0; i < 25; i++) {
    if (digitalRead(CALL_PIN) == HIGH) { alarmOn = true; digitalWrite(BUZZER_PIN, HIGH); }
    delay(50);
  }
}
