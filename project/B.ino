#include <HardwareSerial.h>

HardwareSerial LoRa(2); // RX2 = GPIO 16, TX2 = GPIO 17

void setup() {
  Serial.begin(115200);
  LoRa.begin(115200, SERIAL_8N1, 16, 17);
  delay(1000);

  LoRa.println("AT+ADDRESS=2");    // ตั้งค่าฝั่งรับเป็น Address 2 (ตรงกับ TARGET_ADDRESS ใน Python)
  delay(200);
  LoRa.println("AT+NETWORKID=18");
  delay(200);
}

void loop() {
  if (Serial.available()) {
    LoRa.write(Serial.read());
  }
  if (LoRa.available()) {
    Serial.write(LoRa.read());
  }
}
