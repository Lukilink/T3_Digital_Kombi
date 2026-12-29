// Testprogramm fuer die Kombi-Display-Platine am Waveshare ESP32-P4 4C.
// Ausgabe: UART0 (Buchse "USB TO UART"), 115200 Baud. Sendet nichts auf den CAN-Bus.
#include <Wire.h>

const int SDA_P = 7, SCL_P = 8, CAN_RX = 21, SSM_RX = 22, SSM_TX = 20;
const int ENC_A = 28, ENC_B = 5, ENC_SW = 4;
const uint8_t ADS = 0x49;

int encPos = 0, encPress = 0;
uint8_t encLast = 3;
bool swLast = true;
uint32_t swT = 0;

float adsRead(int ch) {  // PGA 4,096 V, 128 SPS, einmalig
  Wire.beginTransmission(ADS);
  Wire.write(1); Wire.write(0xC3 + (ch << 4)); Wire.write(0x83);
  if (Wire.endTransmission()) return NAN;
  delay(10);
  Wire.beginTransmission(ADS); Wire.write(0);
  if (Wire.endTransmission()) return NAN;
  if (Wire.requestFrom((int)ADS, 2) != 2) return NAN;
  int16_t v = Wire.read() << 8; v |= Wire.read();
  return v * 0.000125f;
}

void encPoll() {
  static const int8_t T[16] = {0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0};
  uint8_t s = digitalRead(ENC_A) << 1 | digitalRead(ENC_B);
  if (s != encLast) {
    encPos += T[encLast << 2 | s]; encLast = s;
    Serial.printf("DREH A=%d B=%d pos=%d\n", s >> 1, s & 1, encPos);
  }
  bool b = digitalRead(ENC_SW);
  if (b != swLast && millis() - swT > 20) {
    swLast = b; swT = millis();
    if (!b) encPress++;
    Serial.printf("TASTE %s (%d)\n", b ? "los" : "gedrueckt", encPress);
  }
}

void waitPoll(uint32_t ms) { for (uint32_t t = millis(); millis() - t < ms;) { encPoll(); delayMicroseconds(300); } }

// Jede Leitung kurz auf 0 ziehen (Open-Drain) und schauen, ob andere mitgehen
void shortTest() {
  const int p[] = {ENC_A, ENC_B, ENC_SW, SSM_RX, SSM_TX};
  const char *n[] = {"ENC_A", "ENC_B", "ENC_SW", "SSM_RX", "SSM_TX"};
  for (int i = 0; i < 5; i++) pinMode(p[i], INPUT);
  delay(5);
  Serial.print("RUHE  ");
  bool idle[5];
  for (int i = 0; i < 5; i++) { idle[i] = digitalRead(p[i]); Serial.printf("%s=%d ", n[i], idle[i]); }
  Serial.println();
  for (int i = 0; i < 5; i++) {
    pinMode(p[i], OUTPUT_OPEN_DRAIN); digitalWrite(p[i], LOW); delay(30);
    Serial.printf("ZIEH  %s:", n[i]);
    for (int k = 0; k < 5; k++) if (k != i && idle[k] && !digitalRead(p[k])) Serial.printf(" nimmt %s mit", n[k]);
    Serial.println(" fertig");
    pinMode(p[i], INPUT); delay(30);
  }
  // CAN RX: treibt der Transceiver die Leitung?
  pinMode(CAN_RX, INPUT_PULLDOWN); delay(2); int d = digitalRead(CAN_RX);
  pinMode(CAN_RX, INPUT_PULLUP); delay(2); int u = digitalRead(CAN_RX);
  Serial.printf("CANRX pulldown=%d pullup=%d -> %s\n", d, u,
                d && u ? "Transceiver treibt HIGH (ok)" : (!d && !u ? "haengt auf LOW" : "offen, kein Transceiver"));
  pinMode(CAN_RX, INPUT);
}

void ssmLoop() {
  while (Serial1.available()) Serial1.read();
  const uint8_t tx[4] = {0x55, 0x78, 0xA3, 0x00};
  Serial1.write(tx, 4); Serial1.flush(); waitPoll(30);
  Serial.print("SSM   empfangen:");
  int n = 0, ok = 0;
  while (Serial1.available()) { int c = Serial1.read(); Serial.printf(" %02X", c); if (n < 4 && c == tx[n]) ok++; n++; }
  Serial.println(ok == 4 && n == 4 ? " -> Schleife ok" : (n ? " -> falsch" : " nichts"));
}

void setup() {
  Serial.begin(115200); delay(500);
  Serial.println("\n=== Platinen-Test ===");
  Wire.begin(SDA_P, SCL_P, 100000);
  shortTest();
  encLast = digitalRead(ENC_A) << 1 | digitalRead(ENC_B); swLast = digitalRead(ENC_SW);
  Serial1.begin(1953, SERIAL_8E1, SSM_RX, SSM_TX);
}

void loop() {
  static int r = 0;
  if (r++ % 5 == 0) {
    Serial.print("I2C  ");
    for (int a = 8; a < 0x78; a++) { Wire.beginTransmission(a); if (!Wire.endTransmission()) Serial.printf(" 0x%02X", a); }
    Serial.println();
  }
  float v[4];
  for (int i = 0; i < 4; i++) { v[i] = adsRead(i); encPoll(); }
  Serial.printf("ADS   A0=%.3f V  A1=%.3f V  A2=%.3f V  A3=%.3f V | Bord=%.2f V  Kl58=%.2f V", v[0], v[1], v[2], v[3], v[1] * 5.7f, v[2] * 5.7f);
  if (v[0] < 3.0f) Serial.printf("  Tank=%.0f Ohm", 1000.0f * v[0] / (5.0f - v[0]));
  Serial.printf(" | A%d B%d SW%d CAN%d\n", digitalRead(ENC_A), digitalRead(ENC_B), digitalRead(ENC_SW), digitalRead(CAN_RX));
  ssmLoop();
  waitPoll(900);
}
