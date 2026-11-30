// =============================================================
//  SignBridge - firmware mănușă (glove.ino)
//  MCU: ESP32-S3
//  Intrări: 5 senzori flex pe GPIO1..GPIO5 (analogRead)
//           IMU LSM6DS3TR-C pe I2C: SDA=GPIO8, SCL=GPIO9, INT=GPIO10
//  Ieșiri:  ESP-NOW broadcast (struct binar, 39 de octeți)
//           Serial CSV pentru debug: hand,t,f1..f5,ax,ay,az,gx,gy,gz
// =============================================================

// Ce mână e placa asta: 0 = stânga, 1 = dreapta.
// Încarci codul o dată cu 0 pe o placă și o dată cu 1 pe cealaltă.
#define HAND 0

// 1 = simulare în Wokwi (IMU-ul din Wokwi e MPU6050, fără ESP-NOW)
// 0 = placa reală (LSM6DS3TR-C + ESP-NOW)
#define SIM_WOKWI 1

#include <Wire.h>
#include <string.h>
#include <Adafruit_Sensor.h>

#if SIM_WOKWI
  #include <Adafruit_MPU6050.h>
  Adafruit_MPU6050 imu;
#else
  #include <WiFi.h>
  #include <esp_now.h>
  #include <Adafruit_LSM6DS3TRC.h>
  Adafruit_LSM6DS3TRC imu;
#endif

// ---------- Pinii ----------
const uint8_t FLEX_PINS[5] = {1, 2, 3, 4, 5};
const uint8_t PIN_SDA      = 8;
const uint8_t PIN_SCL      = 9;
const uint8_t PIN_IMU_INT  = 10;

// ---------- Timp ----------
const uint32_t PERIOD_MS = 20;   // 50 de cadre pe secundă

// ---------- Destinația ESP-NOW ----------
// Broadcast: hub-ul primește cadrele fără să-i scrii MAC-ul pe fiecare placă.
uint8_t HUB_MAC[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

// ---------- Cadrul trimis prin ESP-NOW ----------
// Trebuie să fie identic cu cel din hub.ino.
typedef struct __attribute__((packed)) {
  uint8_t  hand;      // 0 = stânga, 1 = dreapta
  uint32_t t_ms;
  uint16_t flex[5];
  float    ax, ay, az;
  float    gx, gy, gz;
} GloveMsg;           // 1 + 4 + 10 + 24 = 39 de octeți

static_assert(sizeof(GloveMsg) == 39, "GloveMsg trebuie sa aiba 39 de octeti");

uint32_t lastSampleMs = 0;

// ---------------------------------------------------------------
bool initIMU() {
#if SIM_WOKWI
  return imu.begin(0x68, &Wire);
#else
  if (imu.begin_I2C(0x6A, &Wire)) return true;   // adresa implicită
  return imu.begin_I2C(0x6B, &Wire);             // adresa alternativă
#endif
}

#if !SIM_WOKWI
void initEspNow() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();

  if (esp_now_init() != ESP_OK) {
    Serial.println("EROARE: esp_now_init");
    while (true) delay(1000);
  }

  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, HUB_MAC, 6);
  peer.channel = 0;          // canalul curent
  peer.encrypt = false;

  if (esp_now_add_peer(&peer) != ESP_OK) {
    Serial.println("EROARE: nu pot adăuga peer-ul ESP-NOW");
    while (true) delay(1000);
  }

  Serial.print("MAC mănușă: ");
  Serial.println(WiFi.macAddress());
}
#endif

void printCsv(const GloveMsg &m) {
  Serial.printf("%u,%lu,%u,%u,%u,%u,%u,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f\n",
                m.hand,
                (unsigned long)m.t_ms,
                m.flex[0], m.flex[1], m.flex[2], m.flex[3], m.flex[4],
                m.ax, m.ay, m.az, m.gx, m.gy, m.gz);
}

// ---------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(300);

  analogReadResolution(12);          // 0..4095
  pinMode(PIN_IMU_INT, INPUT);       // INT existent pe placă, nefolosit încă

  Wire.begin(PIN_SDA, PIN_SCL);
  if (!initIMU()) {
    Serial.println("EROARE: IMU nu răspunde (verifică I2C și adresa)");
    while (true) delay(1000);
  }

#if !SIM_WOKWI
  initEspNow();
#endif

  Serial.println("hand,t,f1,f2,f3,f4,f5,ax,ay,az,gx,gy,gz");
}

// ---------------------------------------------------------------
void loop() {
  uint32_t now = millis();
  if (now - lastSampleMs < PERIOD_MS) return;
  lastSampleMs = now;

  GloveMsg m;
  m.hand = HAND;
  m.t_ms = now;

  // 1. Flex
  for (uint8_t i = 0; i < 5; i++) {
    m.flex[i] = analogRead(FLEX_PINS[i]);
  }

  // 2. IMU (accelerație m/s², giroscop rad/s)
  sensors_event_t acc, gyr, tmp;
  imu.getEvent(&acc, &gyr, &tmp);
  m.ax = acc.acceleration.x;
  m.ay = acc.acceleration.y;
  m.az = acc.acceleration.z;
  m.gx = gyr.gyro.x;
  m.gy = gyr.gyro.y;
  m.gz = gyr.gyro.z;

  // 3. Trimite la hub
#if !SIM_WOKWI
  esp_now_send(HUB_MAC, (uint8_t *)&m, sizeof(m));
#endif

  // 4. Debug pe Serial
  printCsv(m);
}
