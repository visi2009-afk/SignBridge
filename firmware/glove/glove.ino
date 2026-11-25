// SignBridge - glove board (ESP32-S3)
// Current status: reads the 5 flex sensors (GPIO1-5) and outputs the values
// ​​to the Serial monitor
// TODO: read LSM6DS3TR-C IMU via I2C (SDA=GPIO8, SCL=GPIO9, INT=GPIO10)
// TODO: transmit flex sensor + IMU data to the hub using ESP-NOW
// TODO: hub - sign recognition + display the word on an e-paper screen

int flexPins[5] = {1, 2, 3, 4, 5};

void setup() {
  Serial.begin(115200);
  Serial.println("Hello, ESP32-S3!");
}

void loop() {
  for (int i = 0; i < 5; i++) {
    int valoare = analogRead(flexPins[i]);
    Serial.print(valoare);
    if (i < 4) {
      Serial.print(",");
    }
  }
  Serial.println();
  delay(50);
}