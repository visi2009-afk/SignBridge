// =============================================================
//  SignBridge - firmware hub (hub.ino)
//  MCU: ESP32-S3
//  Intrare 1: ESP-NOW de la cele două mănuși (struct GloveMsg, 39 de octeți)
//             -> le trimite pe USB Serial ca CSV: hand,t,f1..f5,ax,ay,az,gx,gy,gz
//  Intrare 2: USB Serial, comenzi de la laptop:
//             WORD:<cuvânt>  -> afișează cuvântul
//             LANG:<limbaj>  -> afișează limbajul activ (ex. LANG:ASL, LANG:CSL)
//  E-paper: DIN=GPIO1, CLK=GPIO2, CS=42, DC=41, RST=40, BUSY=39
// =============================================================

// 1 = test în Wokwi (fără ESP-NOW și fără e-paper, ecranul apare în Serial)
// 0 = placa reală
#define SIM_WOKWI 1

#include <Arduino.h>
#include <string.h>

#if !SIM_WOKWI
  #include <WiFi.h>
  #include <esp_now.h>
  #include <SPI.h>
  #include <GxEPD2_BW.h>
  #include <Fonts/FreeMonoBold9pt7b.h>
  #include <Fonts/FreeMonoBold18pt7b.h>
#endif

// ---------- Pinii e-paper ----------
const uint8_t EPD_DIN  = 1;
const uint8_t EPD_CLK  = 2;
const uint8_t EPD_CS   = 42;
const uint8_t EPD_DC   = 41;
const uint8_t EPD_RST  = 40;
const uint8_t EPD_BUSY = 39;

// ---------- Același struct ca în glove.ino (trebuie să fie identic) ----------
typedef struct __attribute__((packed)) {
  uint8_t  hand;      // 0 = stânga, 1 = dreapta
  uint32_t t_ms;
  uint16_t flex[5];
  float    ax, ay, az;
  float    gx, gy, gz;
} GloveMsg;           // 39 de octeți

static_assert(sizeof(GloveMsg) == 39, "GloveMsg trebuie sa aiba 39 de octeti, ca in glove.ino");

#if !SIM_WOKWI
// Modelul 4.2" (400x300). Dacă ecranul rămâne alb, încearcă
// GxEPD2_420_GDEY042T81 în loc de GxEPD2_420 (în ambele locuri de pe rând).
GxEPD2_BW<GxEPD2_420, GxEPD2_420::HEIGHT> display(
    GxEPD2_420(EPD_CS, EPD_DC, EPD_RST, EPD_BUSY));
#endif

String inBuf;
String currentWord = "SignBridge";
String currentLang = "ASL";

// Ultimul cadru de la fiecare mănușă (index = hand: 0 stânga, 1 dreapta).
// Callback-ul ESP-NOW scrie aici, loop() citește. Lacătul (mux) împiedică
// citirea unui cadru pe jumătate scris.
GloveMsg latestFrame[2];
volatile bool newFrame[2] = {false, false};
portMUX_TYPE frameMux = portMUX_INITIALIZER_UNLOCKED;

// ---------------------------------------------------------------
void printCsv(const GloveMsg &m) {
  Serial.printf("%u,%lu,%u,%u,%u,%u,%u,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f\n",
                m.hand,
                (unsigned long)m.t_ms,
                m.flex[0], m.flex[1], m.flex[2], m.flex[3], m.flex[4],
                m.ax, m.ay, m.az, m.gx, m.gy, m.gz);
}

// Desenează ecranul: limbajul sus (mic), cuvântul în centru (mare).
// Fontul nu are diacritice și nici caractere chinezești: etichetele
// se scriu fără diacritice, iar semnele chinezești în engleză sau pinyin.
void drawScreen() {
#if SIM_WOKWI
  Serial.print("# afisez pe e-paper: [");
  Serial.print(currentLang);
  Serial.print("] ");
  Serial.println(currentWord);
#else
  display.setRotation(0);   // 0 = orizontal (400x300)
  display.setFullWindow();
  display.firstPage();
  do {
    display.fillScreen(GxEPD_WHITE);
    display.setTextColor(GxEPD_BLACK);

    // Sus, mic: limbajul activ
    display.setFont(&FreeMonoBold9pt7b);
    display.setCursor(10, 25);
    display.print(currentLang);

    // Centru, mare: cuvântul
    display.setFont(&FreeMonoBold18pt7b);
    int16_t x1, y1;
    uint16_t tw, th;
    display.getTextBounds(currentWord, 0, 0, &x1, &y1, &tw, &th);
    display.setCursor((display.width() - tw) / 2 - x1,
                      (display.height() + th) / 2);
    display.print(currentWord);
  } while (display.nextPage());
#endif
}

// Linie primită de pe USB
void handleLine(String line) {
  line.trim();
  if (line.startsWith("WORD:")) {
    currentWord = line.substring(5);
    currentWord.replace("_", " ");          // buna_dimineata -> buna dimineata
    drawScreen();
  } else if (line.startsWith("LANG:")) {
    currentLang = line.substring(5);
    currentLang.toUpperCase();              // asl -> ASL
    drawScreen();
  }
}

#if !SIM_WOKWI
// Callback-ul rămâne scurt: copiază cadrul și ridică flag-ul mâinii lui.
// Core ESP32 3.x are alt semnătură pentru callback decât 2.x
#if ESP_ARDUINO_VERSION_MAJOR >= 3
void onRecv(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
#else
void onRecv(const uint8_t *mac, const uint8_t *data, int len) {
#endif
  if (len != sizeof(GloveMsg)) return;   // cadru necunoscut, îl ignor

  uint8_t hand = data[0];                // primul câmp din struct
  if (hand > 1) return;

  portENTER_CRITICAL(&frameMux);
  memcpy(&latestFrame[hand], data, sizeof(GloveMsg));
  newFrame[hand] = true;
  portEXIT_CRITICAL(&frameMux);
}

void initEspNow() {
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();

  if (esp_now_init() != ESP_OK) {
    Serial.println("# EROARE: esp_now_init");
    while (true) delay(1000);
  }
  esp_now_register_recv_cb(onRecv);

  Serial.print("# MAC hub: ");
  Serial.println(WiFi.macAddress());
}
#endif

// ---------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(300);

#if SIM_WOKWI
  Serial.println("# hub in simulare. Scrie WORD:salut sau LANG:CSL si apasa Enter.");
#else
  SPI.begin(EPD_CLK, -1, EPD_DIN, EPD_CS);
  display.init(0);
  drawScreen();
  initEspNow();
#endif

  Serial.println("hand,t,f1,f2,f3,f4,f5,ax,ay,az,gx,gy,gz");
}

// ---------------------------------------------------------------
void loop() {
  // 1. Cadre noi de la mănuși -> CSV pe Serial (stânga, apoi dreapta)
  for (uint8_t h = 0; h < 2; h++) {
    bool have = false;
    GloveMsg m;

    portENTER_CRITICAL(&frameMux);
    if (newFrame[h]) {
      m = latestFrame[h];
      newFrame[h] = false;
      have = true;
    }
    portEXIT_CRITICAL(&frameMux);

    if (have) printCsv(m);
  }

  // 2. Comenzi de la laptop, caracter cu caracter
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      handleLine(inBuf);
      inBuf = "";
    } else if (c != '\r') {
      inBuf += c;
      if (inBuf.length() > 64) inBuf = "";   // protecție la linii prea lungi
    }
  }
}
