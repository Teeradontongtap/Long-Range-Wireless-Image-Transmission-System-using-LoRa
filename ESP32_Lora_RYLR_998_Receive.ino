#include "DHT.h"

#define DHTPIN 4
#define DHTTYPE DHT22
DHT dht(DHTPIN, DHTTYPE);

#define PIR_PIN 13

void setup() {
  Serial.begin(115200);
  Serial2.begin(115200, SERIAL_8N1, 16, 17); // RX=16, TX=17
  
  dht.begin();
  pinMode(PIR_PIN, INPUT);
  
  Serial.println("Transmitter Initializing...");
  delay(2000);
  
  // ตั้งค่า LoRa
// --- โซนตั้งค่า LoRa โหมดส่งไกลพิเศษ ---
  Serial2.println("AT+ADDRESS=2"); // (ตัวส่งเป็น ADDRESS=2)
  delay(200);
  Serial2.println("AT+NETWORKID=18");
  delay(200);
  Serial2.println("AT+BAND=923000000");
  delay(200);
  Serial2.println("AT+CRFOP=22");      // ดันกำลังส่งไปที่สูงสุด 22 dBm
  delay(200);
  Serial2.println("AT+PARAMETER=12,7,1,4"); // ปรับ SF เป็น 12 เพื่อระยะทางสูงสุด
  delay(200);
}

void loop() {
  float hum = dht.readHumidity();
  float temp = dht.readTemperature();
  int motion = digitalRead(PIR_PIN);
  
  if (isnan(hum) || isnan(temp)) {
    Serial.println("Failed to read from DHT sensor!");
    delay(1000);
    return;
  }

  // แพ็คข้อมูลในรูปแบบ CSV (เช่น "25.5,60.2,1")
  String payload = String(temp, 1) + "," + String(hum, 1) + "," + String(motion);
  
  // ส่งข้อมูลไปยัง Address 1 (ฝั่งรับ)
  String cmd = "AT+SEND=1," + String(payload.length()) + "," + payload;
  Serial2.println(cmd);

  Serial.println("Data Sent: " + cmd);
  
  delay(1000); // ส่งข้อมูลทุกๆ 1 วินาที
}
//AT+ADDRESS=2 +BAND=923000000 +NETWORKID=18 AT+SEND=1,3,KUY
