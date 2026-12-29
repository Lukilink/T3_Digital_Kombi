// T3 Kombi-Display: fuenf Menueseiten auf dem Waveshare ESP32-P4-WIFI6-Touch-LCD-4C, bedient mit dem Drehknopf.
// Stand: Vorfuehrung. Alle Werte sind DEMO, ausser der Bordspannung (ADS1115 auf der eigenen Platine).
// Sendet nichts: CAN und SSM werden in dieser Fassung gar nicht angefasst.
//
//   drehen          Seite wechseln, in den Einstellungen: Zeile waehlen / Wert aendern
//   kurz druecken   Aktion der Seite (siehe press())
//   lang (0,8 s)    zu den Einstellungen und wieder zurueck
//
// Serielle Testbefehle (921600 Baud): l r = drehen, p = kurz, h = lang, s = Bildschirmfoto
#ifndef BOARD_HAS_PSRAM
#error "PSRAM=enabled fehlt im FQBN"
#endif
#include <Wire.h>
#include <Preferences.h>
#include <esp_timer.h>
#include "gfx.h"
#include "panel.h"

const int ENC_A = 28, ENC_B = 5, ENC_SW = 4;
const uint8_t ADS = 0x49;
enum { RETRO, OP, MOTOR, RETROFIT, SETTINGS, PAGES };
int page = RETRO, lastPage = RETRO;

// ------------------------------------------------------------ Drehknopf (eigener 0,5-ms-Takt, unabhaengig vom Zeichnen)
QueueHandle_t evq;
void ev(char c) { xQueueSend(evq, &c, 0); }
void knobTick(void *) {
  static const int8_t T[16] = {0, -1, 1, 0, 1, 0, 0, -1, -1, 0, 0, 1, 0, 1, -1, 0};
  static uint8_t last = 255, cand; static int acc = 0;
  uint8_t s = digitalRead(ENC_A) << 1 | digitalRead(ENC_B);
  if (last == 255) { last = cand = s; if (s == 2) acc = -1; }
  if (s == cand && s != last) {            // zwei gleiche Messungen = gueltig
    acc += T[last << 2 | s]; last = s;
    // Eine Raste = 4 Flanken. Ab 3 zaehlen, weil B in Ruhe nahe an seiner Schaltkante steht.
    if (acc >= 3) { acc -= 4; ev('r'); } else if (acc <= -3) { acc += 4; ev('l'); }
  }
  cand = s;
  static int low = 0, high = 100; static bool down = false, held = false;
  if (!digitalRead(ENC_SW)) { low++; high = 0; } else { high++; if (high > 20) low = 0; }
  if (!down && low == 20) { down = true; held = false; }
  if (down && !held && low > 1600) { held = true; ev('h'); }
  if (down && high > 20) { down = false; if (!held) ev('p'); }
}

// ------------------------------------------------------------ Messwerte
volatile float vBord = NAN, vKl58 = NAN;
float adsRead(int ch) {
  Wire.beginTransmission(ADS); Wire.write(1); Wire.write(0xC3 + (ch << 4)); Wire.write(0x83);
  if (Wire.endTransmission()) return NAN;
  delay(10);
  Wire.beginTransmission(ADS); Wire.write(0);
  if (Wire.endTransmission() || Wire.requestFrom((int)ADS, 2) != 2) return NAN;
  int16_t v = Wire.read() << 8; v |= Wire.read();
  return v * 0.000125f;
}
void sensorTask(void *) { for (;;) { vBord = adsRead(1) * 5.7f; vKl58 = adsRead(2) * 5.7f; delay(200); } }

struct { float rpm = 0, temp = .55f, fuel = .62f, speed = 72, lead = 26, curve = .0019f, bord = NAN; } d;
uint32_t revUntil = 0, bootAt = 0;
void demo(float dt) {
  d.bord = vBord;
  float t = millis() / 1000.f, target = 2.4f + .55f * sinf(t * .45f) + .12f * sinf(t * 1.7f);
  uint32_t up = millis() - bootAt;
  if (up < 900) target = 7; else if (up < 1700) target = 0;          // Zeigertest beim Start
  if (millis() < revUntil) target = 5.9f;                            // Gasstoss
  d.rpm += (target - d.rpm) * std::min(1.f, dt * (up < 1700 ? 6 : 3.2f));
  d.speed = 72 + 3 * sinf(t * .3f); d.lead = 26 + 6 * sinf(t * .37f); d.curve = .0019f * sinf(t * .22f + 1);
}

// ------------------------------------------------------------ Einstellungen
Preferences prefs;
int bright = 70, warnT = 105; bool night = false, opAuto = true;
int sel = 0; bool inList = false, editing = false;
const int ROWS = 5;
void applyLight() {
  float b = .04f + .96f * bright / 100;
  if (night && vKl58 > 4) b *= .35f;
  static float now = -1; if (now != b) { now = b; panelLight(b); }
}
void save() { prefs.putInt("hell", bright); prefs.putInt("warn", warnT); prefs.putBool("nacht", night); prefs.putBool("opauto", opAuto); }

int opView = 0;           // 0 aktiv, 1 uebernehmen, 2 bremsen, 3 bereit (Menue)
bool codes = false;       // Fehlercode-Ansicht auf der Motorseite

void turn(int s) {
  if (page == SETTINGS && editing) {
    if (sel == 0) bright = constrain(bright + 5 * s, 5, 100);
    if (sel == 2) warnT = constrain(warnT + s, 95, 115);
  } else if (page == SETTINGS && inList) sel = constrain(sel + s, 0, ROWS - 1);
  else { page = (page + s + PAGES) % PAGES; codes = false; }
}
void press() {
  switch (page) {
    case RETRO: revUntil = millis() + 700; break;
    case OP: opView = (opView + 1) % 4; break;
    case MOTOR: codes = !codes; break;
    case SETTINGS:
      if (!inList) { inList = true; break; }
      if (sel == 0 || sel == 2) editing = !editing;
      if (sel == 1) night = !night;
      if (sel == 3) opAuto = !opAuto;
      if (!editing) save();
  }
}
void hold() {
  if (page != SETTINGS) { lastPage = page; page = SETTINGS; inList = true; sel = 0; codes = false; return; }
  if (editing) save();
  if (inList) { inList = editing = false; page = lastPage; } else page = lastPage;
}

// ------------------------------------------------------------ Zeichnen
void dots(int active, float y = 682) {
  for (int i = 0; i < PAGES; i++) {
    float x = 360 + (i - 2) * 20;
    if (i == active) rrect(x - 9, y - 4, 18, 8, 4, CREAM); else disc(x, y, 3.5f, CREAM, .35f);
  }
}
char bufs[2][64];   // je Kern einer, draw() laeuft auf beiden
#define F(...) (snprintf(bufs[xPortGetCoreID()], 64, __VA_ARGS__), bufs[xPortGetCoreID()])

void drawRetro() {
  background("retro");
  float ta = 251 + (213 - 251) * d.temp, fa = 289 + (327 - 289) * d.fuel;
  line(pol(284, ta), pol(336, ta), 10, NEEDLE); line(pol(284, fa), pol(336, fa), 10, NEEDLE);
  text(236, 632, F("%d°", (int)(60 + d.temp * 60)), "i24"); text(484, 632, F("%d L", (int)(d.fuel * 70)), "i24");
  rrect(284, 398, 152, 36, 18, 0, .55f); rrect(284, 398, 152, 36, 18, OP_DISENGAGED, 1, 2);
  sprite("wheelS", 294, 404); text(374, 416, "openpilot bereit", "i15", 0xc9d3dc);
  float a = 195 - d.rpm * 30, t = a * DEG_TO_RAD, nx = -sinf(t), ny = -cosf(t);
  Pt p = pol(322, a), q = pol(-38, a);
  Pt n[4] = {{p.x + nx * 1.6f, p.y + ny * 1.6f}, {q.x + nx * 6.5f, q.y + ny * 6.5f}, {q.x - nx * 6.5f, q.y - ny * 6.5f}, {p.x - nx * 1.6f, p.y - ny * 1.6f}}, s[4];
  for (int i = 0; i < 4; i++) s[i] = {n[i].x + 3, n[i].y + 5};
  poly(s, 4, solid(0, .35f)); poly(n, 4, solid(NEEDLE));
  disc(360, 360, 28, 0x2c2d2d); disc(360, 360, 26, 0x0d0e0e);
  dots(RETRO);
}

Pt proj(float x, float y) { float z = x + 6; return {360 + 600 * y / z, 250 + 1800 / z}; }
void strip(float off, float hw, const Paint &P, float x1 = 90) {
  const int N = 40; auto &S = shape({off, hw, x1, d.curve, -1}); Pt *p = S.p;
  if (!S.n) for (int i = 0; i <= N; i++) {
    float x = -2.5f + (x1 + 2.5f) * powf((float)i / N, 1.4f), y = d.curve * x * x + off;
    p[i] = proj(x, y - hw); p[2 * N + 1 - i] = proj(x, y + hw);
  }
  S.n = 2 * N + 2; poly(p, S.n, P);
}
void rim(float lo, float hi, float v, float r0, float r1) {  // Randbogen, roter Bereich r0..r1
  arcStroke(331, lo, hi, 10, WHITE, .13f);
  arcStroke(331, lo + (hi - lo) * r0, lo + (hi - lo) * r1, 10, RED, .55f, false);
  float a = lo + (hi - lo) * v; arcStroke(331, lo, a, 10, NEEDLE); line(pol(317, a), pol(340, a), 4, WHITE);
}
void drawHud() {
  background("op");
  bool warn = opView == 1, crit = opView == 2;
  uint32_t col = crit ? OP_CRITICAL : warn ? OP_WARNING : OP_ENGAGED;
  float lead = crit ? 14 : warn ? 19 : d.lead, spd = crit ? 64 : warn ? 78 : d.speed;
  strip(-1.5f, 4.8f, solid(0x1e2228)); strip(-6.3f, .06f, solid(0xff2d2d, .55f)); strip(3.3f, .06f, solid(0xff2d2d, .75f));
  strip(-5.25f, .05f, solid(WHITE, .35f)); strip(-1.75f, .05f, solid(WHITE, .95f)); strip(1.75f, .05f, solid(WHITE, .9f));
  Paint path = {{0x72ff5c, 0x72ff5c, 0x0df87a}, {0, .4f, .55f}, true};
  if (crit) path = {{WHITE, WHITE, WHITE}, {0, .17f, .35f}, true};
  strip(0, .5f, path, lead - 3);
  Pt g = proj(lead, d.curve * lead * lead); float w = constrain(1.85f * 600 / (lead + 6) * 2.4f, 80.f, 120.f), s = w / 200;
  sprite(crit ? "t3brake" : warn ? "t3close" : "t3", g.x - 150 * s, g.y - 230 * s, s);
  rrect(g.x + w / 2 + 10, g.y - 44, 62, 28, 14, 0, .55f);
  text(g.x + w / 2 + 41, g.y - 30, F("%d m", (int)lroundf(lead)), "i16", crit ? 0xff6a5f : warn ? OP_WARNING : WHITE);
  rim(132, 48, std::min(1.f, d.rpm / 7), 6 / 7.f, 1); rim(232, 150, d.temp, .85f, 1); rim(-52, 30, d.fuel, 0, .12f);
  text(360, 50, F("%d", (int)(d.rpm * 100) * 10), "i20");
  Pt c = pol(292, 191), f = pol(292, -11);
  sprite("coolant", c.x - 20, c.y - 30); text(c.x, c.y + 26, F("%d°", (int)(60 + d.temp * 60)), "i18");
  sprite("fuel", f.x - 20, f.y - 28); text(f.x, f.y + 26, F("%d L", (int)(d.fuel * 70)), "i18");
  text(220, 180, "80", "i44", WHITE); text(360, 140, F("%d", (int)lroundf(spd)), "i92", WHITE);
  disc(500, 162, 46, col, .95f); sprite("wheel", 470, 132);
  if (warn || crit) {
    rrect(160, 528, 400, 108, 30, col, .94f);
    text(360, 566, crit ? "BREMSEN!" : "Lenkrad übernehmen", "i34", WHITE);
    text(360, 606, crit ? "Kollisionsgefahr" : "Kurve über dem Lenk-Limit", "i20", WHITE, 0, .9f);
  }
  text(360, 652, "DEMO", "i14", NEEDLE, 0, .8f);
  ring(360, 360, 348, 360, col); dots(OP, 672);
}

void drawMotor() {
  background("motor");
  struct { const char *u; float v, frac; int dec; } T[6] = {
    {"%", 14 + d.rpm * 8, (14 + d.rpm * 8) / 100, 0}, {"%", 6 + d.rpm * 5, (6 + d.rpm * 5) / 100, 0}, {"°C", 60 + d.temp * 60, d.temp, 0},
    {"V", d.bord, constrain((d.bord - 10) / 5.f, 0.f, 1.f), 1}, {"km/h", d.speed - 1, -1, 0}, {"km/h", d.speed, -1, 0}};
  for (int i = 0; i < 6; i++) {
    float x = i & 1 ? 372 : 148, y = 140 + i / 2 * 140; bool ok = !isnan(T[i].v) && (i != 3 || T[i].v > 3);
    char v[16]; snprintf(v, sizeof v, "%.*f", T[i].dec, T[i].v); for (char *p = v; *p; p++) if (*p == '.') *p = ',';
    float e = text(x + 18, y + 70, ok ? v : "–", "i38", WHITE, -1); text(e + 6, y + 75, T[i].u, "i18", CREAM, -1, .7f);
    if (ok && T[i].frac > 0) rrect(x + 18, y + 102, 164 * std::min(1.f, T[i].frac), 6, 3, NEEDLE);
  }
  disc(552, 306, 4, 0x3fcf74); text(542, 306, "live", "i14", 0x7fe0a0, 1);   // Bordspannung ist echt
  if (codes) {
    rrect(140, 236, 440, 250, 26, 0x1b1d1d); rrect(140, 236, 440, 250, 26, NEEDLE, 1, 2);
    text(360, 282, "Fehlercodes EJ22", "i24"); disc(360, 348, 26, GREEN);
    line({348, 349}, {357, 358}, 5, WHITE); line({357, 358}, {373, 339}, 5, WHITE);
    text(360, 408, "keine gespeichert", "i21"); text(360, 450, "drücken: schließen", "i14", CREAM, 0, .55f);
  }
  dots(MOTOR);
}

void drawSettings() {
  background("settings");
  const char *L[ROWS] = {"Helligkeit", "Nacht automatisch", "Warnung Kühlmittel", "openpilot-Ansicht", "Tank kalibrieren"};
  const char *S[ROWS] = {nullptr, "über Kl. 58 (Instrumentenlicht)", nullptr, "bei CRUISE_ACTIVE", "erst im Auto möglich"};
  for (int i = 0; i < ROWS; i++) {
    float y = 172 + 72 * i; bool f = inList && sel == i, e = f && editing;
    if (f) { rrect(136, y - 31, 448, 62, 16, e ? NEEDLE : WHITE, e ? .2f : .07f); rrect(136, y - 31, 448, 62, 16, NEEDLE, 1, e ? 4 : 2); }
    else rrect(150, y + 34, 420, 1.5f, .5f, WHITE, .08f);
    text(150, y - (S[i] ? 9 : 0), L[i], "i20", CREAM, -1, .85f);
    if (S[i]) text(150, y + 15, S[i], "i14", CREAM, -1, .5f);
    if (i == 0) {
      float w = 200.f * bright / 100;
      rrect(300, y - 4, 200, 8, 4, WHITE, .15f); rrect(300, y - 4, w, 8, 4, NEEDLE); disc(300 + w, y, 11, WHITE);
      text(570, y, F("%d %%", bright), "i18", CREAM, 1);
    }
    if (i == 1) text(570, y, night ? "an" : "aus", "i21", CREAM, 1);
    if (i == 2) text(570, y, F("%d °C", warnT), "i21", CREAM, 1);
    if (i == 3) text(570, y, opAuto ? "automatisch" : "manuell", "i21", CREAM, 1);
    if (i == 4) text(570, y, "–", "i21", CREAM, 1);
  }
  const char *h1 = !inList ? "drücken: Liste öffnen" : editing ? "drehen: ändern" : "drehen: wählen · drücken: ändern";
  const char *h2 = !inList ? "drehen: nächste Seite" : editing ? "drücken: fertig" : "lang drücken: zurück";
  text(360, 580, h1, "i15", CREAM, 0, .65f); text(360, 604, h2, "i15", CREAM, 0, .65f);
  dots(SETTINGS);
}

void draw() {
  switch (page) {
    case RETRO: drawRetro(); break;
    case OP: if (opView < 3) drawHud(); else { background("opmenu"); dots(OP); } break;
    case MOTOR: drawMotor(); break;
    case RETROFIT: background("retrofit"); dots(RETROFIT); break;
    case SETTINGS: drawSettings(); break;
  }
}

void shot() {  // RGB565, Zeilen direkt nacheinander
  Serial.print("\nBILD"); Serial.write((uint8_t *)panelBack(), W * H * 2); Serial.println("ENDE");
}
void halt(const char *m) { for (;;) { Serial.println(m); delay(1000); } }

void setup() {
  Serial.setTxBufferSize(4096); Serial.begin(921600);
  Serial.printf("\nKombi-Display %s %s, PSRAM %u kB\n", __DATE__, __TIME__, (unsigned)(ESP.getPsramSize() / 1024));
  prefs.begin("kombi"); bright = prefs.getInt("hell", 70); warnT = prefs.getInt("warn", 105);
  night = prefs.getBool("nacht", false); opAuto = prefs.getBool("opauto", true);
  for (int p : {ENC_A, ENC_B, ENC_SW}) pinMode(p, INPUT);  // Pull-ups sitzen auf der Platine
  if (!assetsLoad()) halt("Grafikdaten fehlen (Partition assets)");
  if (!panelBegin()) halt("Panel startet nicht");
  if (!renderBegin(draw)) halt("zu wenig interner Speicher");
  evq = xQueueCreate(32, 1);
  Wire.begin(7, 8, 100000); Wire.setTimeOut(50);
  xTaskCreatePinnedToCore(sensorTask, "sensor", 4096, nullptr, 1, nullptr, 0);
  esp_timer_create_args_t ta = {}; ta.callback = knobTick; ta.name = "knopf"; esp_timer_handle_t th;
  esp_timer_create(&ta, &th); esp_timer_start_periodic(th, 500);
  bootAt = millis(); render(panelBack()); panelShow(); applyLight();
  Serial.println("bereit");
}

void loop() {
  static uint32_t last = millis(), stat = 0, frames = 0, drawUs = 0; static bool wantShot = false;
  char c;
  while (Serial.available()) { c = Serial.read(); if (strchr("lrph", c)) ev(c); else if (c == 's') wantShot = true; }
  while (xQueueReceive(evq, &c, 0)) {
    if (c == 'r') turn(1); else if (c == 'l') turn(-1); else if (c == 'p') press(); else hold();
    Serial.printf("Knopf %c -> Seite %d, Zeile %d, Bearbeiten %d\n", c, page + 1, sel + 1, editing);
  }
  uint32_t now = millis(); demo((now - last) / 1000.f); last = now;
  applyLight();
  uint32_t t = micros(); render(panelBack()); drawUs += micros() - t; frames++;
  if (wantShot) { wantShot = false; shot(); }
  panelShow();
  if (now - stat > 5000) {
    Serial.printf("%.1f Bilder/s, %.1f ms je Bild, Seite %d, Bord %.2f V, Kl58 %.2f V\n", frames * 1000.f / (now - stat), drawUs / 1000.f / frames, page + 1, vBord, vKl58);
    stat = now; frames = drawUs = 0;
  }
}
