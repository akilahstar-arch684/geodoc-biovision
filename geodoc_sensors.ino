#include <Arduino.h>

const uint8_t MOISTURE_PIN = A0;
const uint8_t MQ4_PIN = A1;
const unsigned long SAMPLE_INTERVAL_MS = 1000;

void setup() {
  Serial.begin(9600);
  pinMode(MOISTURE_PIN, INPUT);
  pinMode(MQ4_PIN, INPUT);
}

void loop() {
  static unsigned long last_sample = 0;
  const unsigned long now = millis();

  if (now - last_sample >= SAMPLE_INTERVAL_MS) {
    last_sample = now;
    const int moisture_raw = analogRead(MOISTURE_PIN);
    const int mq4_raw = analogRead(MQ4_PIN);

    Serial.print(F("{\"moisture_raw\":"));
    Serial.print(moisture_raw);
    Serial.print(F(",\"mq4_raw\":"));
    Serial.print(mq4_raw);
    Serial.println(F("}"));
  }
}