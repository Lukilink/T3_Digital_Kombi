#pragma GCC optimize("O3")
#include "gfx.h"
#include <esp_partition.h>
#include <atomic>
Band bands[2];
static const int BH = 60;
static uint16_t *bandBuf[2], *target; static void (*drawFn)(); static std::atomic<int> nextBand;
static TaskHandle_t helper; static SemaphoreHandle_t helperDone;
static void work() {
  int c = xPortGetCoreID();
  for (int i; (i = nextBand++) < H / BH;) {
    bands[c] = {bandBuf[c] - i * BH * W, i * BH, (i + 1) * BH};
    drawFn(); memcpy(target + i * BH * W, bandBuf[c], BH * W * 2);
  }
}
static void helperTask(void *) { for (;;) { ulTaskNotifyTake(pdTRUE, portMAX_DELAY); work(); xSemaphoreGive(helperDone); } }
bool renderBegin(void (*fn)()) {
  drawFn = fn; helperDone = xSemaphoreCreateBinary();
  for (auto &b : bandBuf) if (!(b = (uint16_t *)heap_caps_aligned_alloc(64, BH * W * 2, MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT))) return false;
  return xTaskCreatePinnedToCore(helperTask, "zeichnen", 8192, nullptr, 1, &helper, 0) == pdPASS;  // loop() laeuft auf Kern 1
}
void render(uint16_t *t) { target = t; nextBand = 0; xTaskNotifyGive(helper); work(); xSemaphoreTake(helperDone, portMAX_DELAY); }

static uint8_t *blob;

static uint32_t mix(uint32_t a, uint32_t b, float t) {
  uint32_t r = 0;
  for (int s = 0; s < 24; s += 8) { int x = (a >> s) & 255, y = (b >> s) & 255; r |= (uint32_t)(x + (y - x) * t) << s; }
  return r;
}

void poly(const Pt *p, int n, const Paint &P) {
  BAND; const int core = xPortGetCoreID();
  float ylo = 1e9, yhi = -1e9;
  for (int i = 0; i < n; i++) { ylo = std::min(ylo, p[i].y); yhi = std::max(yhi, p[i].y); }
  int y0 = std::max(CY0, (int)floorf(ylo)), y1 = std::min(CY1 - 1, (int)ceilf(yhi));
  static float accs[2][W + 2]; float *acc = accs[core];
  const int SS = 4;
  for (int y = y0; y <= y1; y++) {
    int mn = W, mx = -1;
    static uint16_t acts[2][256]; uint16_t *act = acts[core]; int na = 0;   // nur Kanten, die diese Zeile beruehren
    for (int i = 0, j = n - 1; i < n; j = i++)
      if (std::min(p[i].y, p[j].y) < y + 1 && std::max(p[i].y, p[j].y) > y && na < 256) act[na++] = i;
    for (int s = 0; s < SS; s++) {
      float yy = y + (s + .5f) / SS, xs[16]; int k = 0;
      for (int e = 0; e < na; e++) {
        int i = act[e], j = i ? i - 1 : n - 1;
        if ((p[i].y > yy) != (p[j].y > yy) && k < 16) xs[k++] = p[j].x + (yy - p[j].y) * (p[i].x - p[j].x) / (p[i].y - p[j].y);
      }
      std::sort(xs, xs + k);
      for (int q = 0; q + 1 < k; q += 2) {
        float a = std::max(0.f, xs[q]), b = std::min((float)W, xs[q + 1]);
        if (b <= a) continue;
        // acc ist die Ableitung der Flaechendeckung entlang der Zeile
        auto edge = [&](float x, float sg) { int i = (int)x; float f = x - i; acc[i] += sg * (1 - f); acc[i + 1] += sg * f; };
        edge(a, 1); edge(b, -1);
        mn = std::min(mn, (int)a); mx = std::max(mx, std::min(W, (int)b + 1));
      }
    }
    if (mx < 0) continue;
    uint32_t c = P.c[0]; float al = P.a[0];
    if (P.grad) {
      float t = (y - ylo) / std::max(1.f, yhi - ylo) * 2; int i = t >= 1; t = std::min(1.f, t - i);
      c = mix(P.c[i], P.c[i + 1], t); al = P.a[i] + (P.a[i + 1] - P.a[i]) * t;
    }
    uint16_t c5 = RGB(c); uint16_t *row = fb + y * W; float sum = 0, k = al * 256 / SS;
    static const uint8_t D4[4][4] = {{0, 4, 1, 5}, {6, 2, 7, 3}, {1, 5, 0, 4}, {7, 3, 6, 2}};
    const uint8_t *dz = D4[y & 3]; int A = 0;
    for (int x = mn; x <= mx; x++) {
      if (acc[x] == 0 && !P.grad && (A <= 3 || A >= 252)) {   // leere und volle Stuecke am Stueck
        int e = x; while (e < mx && e < W && acc[e] == 0) e++;
        if (e > x) { if (A >= 252) std::fill(row + x, row + e, c5); x = e - 1; continue; }
      }
      if (acc[x] != 0) { sum += acc[x]; acc[x] = 0; A = (int)(sum * k + .01f); }
      if (x < W && A > 0) blend(row[x], c5, P.grad ? A + dz[x & 3] - 4 : A);   // Verlauf gerastert gegen Farbstufen
    }
  }
}

void ring(float cx, float cy, float r0, float r1, uint32_t col, float al) {
  BAND; uint16_t c = RGB(col);
  int y0 = std::max(CY0, (int)(cy - r1 - 1)), y1 = std::min(CY1 - 1, (int)(cy + r1 + 1));
  for (int y = y0; y <= y1; y++) {
    float dy = y + .5f - cy, o = (r1 + 1) * (r1 + 1) - dy * dy;
    if (o <= 0) continue;
    o = sqrtf(o); float in = r0 > 1 ? (r0 - 1) * (r0 - 1) - dy * dy : 0; in = in > 0 ? sqrtf(in) : 0;
    auto run = [&](float a, float b) {
      for (int x = std::max(0, (int)a), e = std::min(W - 1, (int)b); x <= e; x++) {
        float dx = x + .5f - cx, d = sqrtf(dx * dx + dy * dy);
        float cov = std::min(1.f, r1 + .5f - d); if (r0 > 0) cov = std::min(cov, d - r0 + .5f);
        if (cov > 0) blend(fb[y * W + x], c, (int)(cov * al * 256));
      }
    };
    if (in > 1) { run(cx - o, cx - in); run(std::max(cx + in, (float)((int)(cx - in) + 1)), cx + o); } else run(cx - o, cx + o);
  }
}

void line(Pt a, Pt b, float w, uint32_t col, float al, bool caps) {
  // Abstand zur Strecke: runde Enden ohne Doppeldeckung
  float r = w / 2, dx = b.x - a.x, dy = b.y - a.y, L2 = std::max(1e-4f, dx * dx + dy * dy);
  if (!caps) {
    float L = sqrtf(L2), nx = -dy / L * r, ny = dx / L * r;
    Pt q[4] = {{a.x + nx, a.y + ny}, {b.x + nx, b.y + ny}, {b.x - nx, b.y - ny}, {a.x - nx, a.y - ny}};
    poly(q, 4, solid(col, al)); return;
  }
  BAND; uint16_t c = RGB(col);
  int x0 = std::max(0.f, std::min(a.x, b.x) - r - 1), x1 = std::min(W - 1.f, std::max(a.x, b.x) + r + 1);
  int y0 = std::max((float)CY0, std::min(a.y, b.y) - r - 1), y1 = std::min(CY1 - 1.f, std::max(a.y, b.y) + r + 1);
  for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
    float ux = x + .5f - a.x, uy = y + .5f - a.y, t = std::clamp((ux * dx + uy * dy) / L2, 0.f, 1.f);
    ux -= t * dx; uy -= t * dy; float d = r + .5f - sqrtf(ux * ux + uy * uy);
    if (d > 0) blend(fb[y * W + x], c, (int)(std::min(d, 1.f) * al * 256));
  }
}

void rrect(float x, float y, float w, float h, float r, uint32_t col, float al, float st) {
  BAND; uint16_t c = RGB(col); float hx = w / 2, hy = h / 2, cx = x + hx, cy = y + hy, e = st / 2 + 1;
  for (int j = std::max((float)CY0, y - e); j <= std::min(CY1 - 1.f, y + h + e); j++)
    for (int i = std::max(0.f, x - e); i <= std::min(W - 1.f, x + w + e); i++) {
      float qx = fabsf(i + .5f - cx) - hx + r, qy = fabsf(j + .5f - cy) - hy + r, d;
      if (qx > 0 && qy > 0) d = sqrtf(qx * qx + qy * qy) - r; else d = std::max(qx, qy) - r;
      float cov = st > 0 ? st / 2 + .5f - fabsf(d) : .5f - d;
      if (cov > 0) blend(fb[j * W + i], c, (int)(std::min(cov, 1.f) * al * 256));
    }
}

// Formen je Kern merken: jede wird pro Bild in bis zu 12 Streifen gebraucht, aber nur einmal berechnet
Shape &shape(std::array<float, 5> key) {
  static Shape S[2][24]; static int next[2]; int c = xPortGetCoreID();
  for (auto &x : S[c]) if (x.n && x.key == key) return x;
  Shape &x = S[c][next[c]]; next[c] = (next[c] + 1) % 24; x.key = key; x.n = 0; return x;
}

void arcStroke(float r, float a0, float a1, float w, uint32_t col, float al, bool caps) {
  int n = std::clamp((int)(fabsf(a1 - a0) / 2), 1, 50); int k = 0;
  auto &S = shape({r, a0, a1, w, caps ? 1.f : 0.f}); Pt *p = S.p;
  if (S.n) { poly(p, S.n, solid(col, al)); return; }
  for (int i = 0; i <= n; i++) p[k++] = pol(r + w / 2, a0 + (a1 - a0) * i / n);
  auto cap = [&](float a, float s) {  // Halbkreis in Laufrichtung
    Pt m = pol(r, a); float t = a * DEG_TO_RAD;
    for (int i = 1; i < 8; i++) { float f = i * PI / 8, u = cosf(f) * w / 2, v = sinf(f) * w / 2 * s;
      p[k++] = {m.x + u * cosf(t) - v * sinf(t), m.y - u * sinf(t) - v * cosf(t)}; }
  };
  float dir = a1 > a0 ? 1 : -1;
  if (caps) cap(a1, dir);
  for (int i = n; i >= 0; i--) p[k++] = pol(r - w / 2, a0 + (a1 - a0) * i / n);
  if (caps) { int s = k; cap(a0, -dir); std::reverse(p + s, p + k); }
  S.n = k; poly(p, k, solid(col, al));
}

bool assetsLoad() {
  const esp_partition_t *p = esp_partition_find_first(ESP_PARTITION_TYPE_DATA, (esp_partition_subtype_t)0x40, "assets");
  uint32_t h[4];
  if (!p || esp_partition_read(p, 0, h, 16) || memcmp(h, "T3AS", 4) || h[2] > p->size) return false;
  blob = (uint8_t *)heap_caps_aligned_alloc(64, h[2], MALLOC_CAP_SPIRAM);
  return blob && esp_partition_read(p, 0, blob, h[2]) == ESP_OK;
}
const Asset *asset(const char *n) {
  uint32_t k = ((uint32_t *)blob)[1]; const Asset *a = (const Asset *)(blob + 16);
  for (uint32_t i = 0; i < k; i++) if (!strncmp(a[i].name, n, 16)) return a + i;
  return a;
}
const uint8_t *adata(const Asset *a) { return blob + a->off; }
void background(const char *n) { BAND; memcpy(fb + CY0 * W, adata(asset(n)) + CY0 * W * 2, (CY1 - CY0) * W * 2); }

static uint32_t utf8(const char *&s) {
  uint8_t c = *s++;
  if (c < 0x80) return c;
  int n = c >= 0xE0 ? 2 : 1; uint32_t v = c & (n == 2 ? 15 : 31);
  while (n-- && *s) v = v << 6 | (*s++ & 63);
  return v;
}
static const Glyph *glyph(const Asset *f, uint32_t cp) {
  const Glyph *g = (const Glyph *)adata(f);
  for (int i = 0; i < f->w; i++) if (g[i].cp == cp) return g + i;
  return nullptr;
}
float textW(const char *font, const char *s) {
  const Asset *f = asset(font); float w = 0;
  while (*s) if (auto g = glyph(f, utf8(s))) w += g->adv;
  return w;
}
float text(float x, float y, const char *s, const char *font, uint32_t col, int an, float al) {
  BAND; const Asset *f = asset(font); uint16_t c = RGB(col); int A = al * 257;
  if (an >= 0) x -= textW(font, s) * (an ? 1 : .5f);
  while (*s) {
    auto g = glyph(f, utf8(s)); if (!g) continue;
    const uint8_t *b = adata(f) + g->off; int gx = lroundf(x) - 3, gy = lroundf(y - g->h / 2.f);
    for (int j = 0; j < g->h; j++, b += g->w) {
      if (gy + j < CY0 || gy + j >= CY1) continue;
      for (int i = 0; i < g->w; i++) if (b[i] && gx + i >= 0 && gx + i < W) blend(fb[(gy + j) * W + gx + i], c, b[i] * A >> 8);
    }
    x += g->adv;
  }
  return x;
}

void sprite(const char *n, float x, float y, float sc, float al) {
  BAND; const Asset *a = asset(n); const uint16_t *c = (const uint16_t *)adata(a); const uint8_t *m = adata(a) + a->w * a->h * 2;
  int w = a->w * sc, h = a->h * sc, X = lroundf(x), Y = lroundf(y); float st = 1 / sc;
  int k = std::max(1, (int)(st + .5f));  // beim Verkleinern k x k Punkte mitteln
  for (int j = std::max(0, CY0 - Y); j < std::min(h, CY1 - Y); j++) for (int i = 0; i < w; i++) {
    if (X + i < 0 || X + i >= W) continue;
    int sx = i * st, sy = j * st, r = 0, g = 0, b = 0, q = 0;
    for (int v = 0; v < k; v++) for (int u = 0; u < k; u++) {
      int o = std::min(sy + v, a->h - 1) * a->w + std::min(sx + u, a->w - 1), t = m[o];
      r += (c[o] >> 11) * t; g += (c[o] >> 5 & 63) * t; b += (c[o] & 31) * t; q += t;
    }
    if (q) blend(fb[(Y + j) * W + X + i], (r / q) << 11 | (g / q) << 5 | (b / q), (int)(q * al * 1.004f / (k * k)));
  }
}
