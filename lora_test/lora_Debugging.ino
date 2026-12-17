#include <HardwareSerial.h>

HardwareSerial LoRaSerial(2); // ใช้ UART2 (ขา 16=RX, 17=TX)

void setup() {
  Serial.begin(115200); // สำหรับแสดงผลบนจอคอมพิวเตอร์
  
  // เริ่มต้นการสื่อสารกับโมดูล LoRa
  LoRaSerial.begin(9600, SERIAL_8N1, 16, 17); // 16 คือ RX2, 17 คือ TX2
  
  Serial.println("LoRa Serial Started");
}

void loop() {
  // 1. ถ้ามีข้อมูลส่งมาจาก LoRa ให้เอามาแสดงบนจอคอม
  if (LoRaSerial.available()) {
    String incoming = LoRaSerial.readString();
    Serial.print("Received from LoRa: ");
    Serial.println(incoming);
  }

  // 2. ถ้าเราพิมพ์อะไรลงไปใน Serial Monitor ให้ส่งผ่าน LoRa
  if (Serial.available()) {
    String outgoing = Serial.readString();
    LoRaSerial.print(outgoing);
    Serial.print("Sent to LoRa: ");
    Serial.println(outgoing);
  }
}
