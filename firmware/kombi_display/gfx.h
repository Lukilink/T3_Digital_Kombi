// Kleiner Software-Renderer (RGB565, Kantenglaettung) fuer 720x720.
#pragma once
#include <Arduino.h>
#include <math.h>
#include <algorithm>
#include <array>
constexpr int W = 720, H = 720;
// Gezeichnet wird streifenweise auf beiden Kernen im schnellen internen RAM, danach wird der Streifen ins Bild kopiert.
// fb ist so verschoben, dass fb[y * W + x] fuer y0 <= y < y1 gueltig ist.
struct Band { uint16_t *fb; int y0, y1; };
extern Band bands[2];
#define BAND Band &B_ = bands[xPortGetCoreID()]; uint16_t *fb = B_.fb; const int CY0 = B_.y0, CY1 = B_.y1
bool renderBegin(void (*draw)());
void render(uint16_t *target);

constexpr uint16_t RGB(uint32_t c) { return ((c >> 19) & 31) << 11 | ((c >> 10) & 63) << 5 | ((c >> 3) & 31); }
const uint32_t CREAM = 0xecebe4, NEEDLE = 0xd9cd9a, GREEN = 0x1f8b3b, RED = 0xff4b24, WHITE = 0xffffff;
const uint32_t OP_ENGAGED = 0x178644, OP_DISENGAGED = 0x173349, OP_WARNING = 0xDA6F25, OP_CRITICAL = 0xC92231;

static inline void blend(uint16_t &d, uint16_t s, int a) {  // a 0..256
  if (a >= 252) { d = s; return; }
  if (a <= 3) return;
  uint32_t a5 = (a + 4) >> 3;
  uint32_t D = (d | (uint32_t)d << 16) & 0x07E0F81F, S = (s | (uint32_t)s << 16) & 0x07E0F81F;
  D = (D + (((S - D) * a5) >> 5)) & 0x07E0F81F;
  d = D | D >> 16;
}
struct Pt { float x, y; };
inline Pt pol(float r, float deg) { float t = deg * DEG_TO_RAD; return {360 + r * cosf(t), 360 - r * sinf(t)}; }

struct Shape { std::array<float, 5> key; int n; Pt p[120]; };
Shape &shape(std::array<float, 5> key);   // n == 0: muss noch berechnet werden

// Farbe je Zeile: einfarbig oder senkrechter Verlauf mit drei Stuetzstellen (oben, Mitte, unten)
struct Paint { uint32_t c[3]; float a[3]; bool grad; };
inline Paint solid(uint32_t c, float a = 1) { return {{c, c, c}, {a, a, a}, false}; }

void poly(const Pt *p, int n, const Paint &paint);
void ring(float cx, float cy, float r0, float r1, uint32_t col, float al = 1);
inline void disc(float cx, float cy, float r, uint32_t col, float al = 1) { ring(cx, cy, -9, r, col, al); }
void line(Pt a, Pt b, float w, uint32_t col, float al = 1, bool caps = true);
void rrect(float x, float y, float w, float h, float r, uint32_t col, float al = 1, float stroke = 0);
void arcStroke(float r, float a0, float a1, float w, uint32_t col, float al = 1, bool caps = true);

struct Asset { char name[16]; uint16_t kind, w, h, res; uint32_t off, len; };
struct Glyph { uint32_t cp; uint16_t w, h; float adv; uint32_t off; };
bool assetsLoad();
const Asset *asset(const char *name);
const uint8_t *adata(const Asset *a);
void background(const char *name);
float textW(const char *font, const char *s);
// anchor: -1 links, 0 Mitte, 1 rechts; y ist die Zeilenmitte
float text(float x, float y, const char *s, const char *font, uint32_t col = CREAM, int anchor = 0, float al = 1);
void sprite(const char *name, float x, float y, float scale = 1, float al = 1);  // x/y = linke obere Ecke
