#include <HardwareSerial.h>

HardwareSerial LoRa(2); // RX2 = GPIO 16, TX2 = GPIO 17

void setup() {
  Serial.begin(115200);                   // พอร์ต USB เชื่อมต่อกับคอมพิวเตอร์
  LoRa.begin(115200, SERIAL_8N1, 16, 17); // พอร์ต UART เชื่อมต่อกับ RYLR998
  delay(1000);
}

void loop() {
  // อ่านข้อมูลจาก USB (คอมพิวเตอร์) แล้วส่งต่อไปยัง RYLR998
  if (Serial.available()) {
    LoRa.write(Serial.read());
  }

  // อ่านข้อมูลจาก RYLR998 แล้วส่งต่อไปยัง USB (คอมพิวเตอร์)
  if (LoRa.available()) {
    Serial.write(LoRa.read());
  }
}
