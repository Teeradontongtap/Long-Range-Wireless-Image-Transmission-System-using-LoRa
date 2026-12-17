#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SCREEN_WIDTH 128
#define SCREEN_HEIGHT 64
#define OLED_RESET -1
Adafruit_SSD1306 display(SCREEN_WIDTH, SCREEN_HEIGHT, &Wire, OLED_RESET);

unsigned long lastReceivedTime = 0;
const unsigned long TIMEOUT_LIMIT = 5000; // หากเกิน 5 วินาทีไม่ได้ข้อมูล จะขึ้น OFFLINE
bool isOnline = false;

String lastTemp = "--.-";
String lastHum = "--.-";
String lastMotionStatus = "Unknown";
String lastRSSI = "0";

void setup() {
  Serial.begin(115200);
  Serial2.begin(115200, SERIAL_8N1, 16, 17); // LoRa RX2=16, TX2=17

  Wire.begin(21, 22); // บังคับเปิดขา I2C (SDA=21, SCL=22)

  if(!display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println(F("OLED allocation failed"));
    for(;;);
  }
  
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(10, 20);
  display.println("LoRa Receiver Ready");
  display.display();
  delay(2000);

  // ตั้งค่า LoRa โหมดส่งไกลพิเศษ
  Serial2.println("AT+ADDRESS=1");
  delay(200);
  Serial2.println("AT+NETWORKID=18");
  delay(200);
  Serial2.println("AT+BAND=923000000");
  delay(200);
  Serial2.println("AT+CRFOP=22");
  delay(200);
  Serial2.println("AT+PARAMETER=12,7,1,4");
  delay(200);

  lastReceivedTime = millis();
}

void loop() {
  if (Serial2.available()) {
    String incoming = Serial2.readStringUntil('\n');
    incoming.trim();
    
    if (incoming.startsWith("+RCV=")) {
      incoming.replace("+RCV=", "");
      
      lastReceivedTime = millis();
      isOnline = true;
      
      // ดึงค่าจากข้อมูล LoRa
      lastTemp = getValue(incoming, ',', 2);
      lastHum = getValue(incoming, ',', 3);
      String motion = getValue(incoming, ',', 4);
      lastMotionStatus = (motion == "1") ? "DETECTED!" : "Normal";
      lastRSSI = getValue(incoming, ',', 5);
      
      // 1. อัปเดตหน้าจอ OLED
      updateDisplay();

      // 2. ส่งข้อมูลรูปแบบ CSV ออกทาง USB Serial ให้ LabVIEW (จบบรรทัดด้วย \n)
      Serial.print(lastTemp);
      Serial.print(",");
      Serial.print(lastHum);
      Serial.print(",");
      Serial.print(lastMotionStatus);
      Serial.print(",");
      Serial.println(lastRSSI);
    }
  }

  // เช็คว่าสัญญาณขาดหายหรือไม่
  if (isOnline && (millis() - lastReceivedTime > TIMEOUT_LIMIT)) {
    isOnline = false;
    updateDisplay();
  }
}

void updateDisplay() {
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  
  display.setCursor(0, 0);
  display.println("    LORA MONITOR ");
  display.println(isOnline ? "      [ONLINE]" : "     [OFFLINE]");
  display.println("--------------------");
  
  display.print("Temp: "); display.print(lastTemp); display.println(" C");
  display.print("Hum : "); display.print(lastHum); display.println(" %");
  display.print("PIR : "); display.println(lastMotionStatus);
  display.println("--------------------");
  
  if (isOnline) {
    display.print("Signal: "); display.print(lastRSSI); display.println(" dBm");
  } else {
    display.println("Signal: LOST");
  }
  display.display();
}

String getValue(String data, char separator, int index) {
  int found = 0;
  int strIndex[] = {0, -1};
  int maxIndex = data.length() - 1;

  for (int i = 0; i <= maxIndex && found <= index; i++) {
    if (data.charAt(i) == separator || i == maxIndex) {
      found++;
      strIndex[0] = strIndex[1] + 1;
      strIndex[1] = (i == maxIndex) ? i + 1 : i;
    }
  }
  return found > index ? data.substring(strIndex[0], strIndex[1]) : "";
}
