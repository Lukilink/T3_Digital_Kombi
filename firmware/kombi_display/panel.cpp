#include <Arduino.h>
#include <esp_lcd_mipi_dsi.h>
#include <esp_lcd_panel_ops.h>
#include <esp_lcd_panel_io.h>
#include <esp_ldo_regulator.h>
#include "panel.h"
#include "panel_init.h"
static const int LCD_RST = 27, LCD_BL = 26;
static esp_lcd_panel_handle_t panel;
static uint16_t *bufs[2]; static int back = 1;
static SemaphoreHandle_t done;
static bool IRAM_ATTR onDone(esp_lcd_panel_handle_t, esp_lcd_dpi_panel_event_data_t *, void *) {
  BaseType_t w = pdFALSE; xSemaphoreGiveFromISR(done, &w); return w;
}
#define TRY(x) do { esp_err_t e = (x); if (e) { Serial.printf("Panel-Fehler %s: %s\n", #x, esp_err_to_name(e)); return false; } } while (0)

void panelLight(float v) {  // Hintergrundlicht ist invertiert: LOW = hell
  v = constrain(v, 0.f, 1.f); ledcWrite(LCD_BL, 1023 - (int)(v * 1023));
}
bool panelBegin() {
  done = xSemaphoreCreateBinary();
  ledcAttach(LCD_BL, 5000, 10); panelLight(0);
  pinMode(LCD_RST, OUTPUT); digitalWrite(LCD_RST, HIGH); delay(5); digitalWrite(LCD_RST, LOW); delay(10); digitalWrite(LCD_RST, HIGH); delay(120);
  esp_ldo_channel_handle_t ldo; esp_ldo_channel_config_t lc = {}; lc.chan_id = 3; lc.voltage_mv = 2500;
  TRY(esp_ldo_acquire_channel(&lc, &ldo));
  esp_lcd_dsi_bus_handle_t bus; esp_lcd_dsi_bus_config_t bc = {}; bc.num_data_lanes = 2; bc.lane_bit_rate_mbps = 1500;
  TRY(esp_lcd_new_dsi_bus(&bc, &bus));
  esp_lcd_panel_io_handle_t io; esp_lcd_dbi_io_config_t ic = {}; ic.lcd_cmd_bits = 8; ic.lcd_param_bits = 8;
  TRY(esp_lcd_new_panel_io_dbi(bus, &ic, &io));
  esp_lcd_dpi_panel_config_t dc = {};
  dc.dpi_clk_src = MIPI_DSI_DPI_CLK_SRC_DEFAULT; dc.dpi_clock_freq_mhz = 80;
  dc.in_color_format = LCD_COLOR_FMT_RGB565; dc.out_color_format = LCD_COLOR_FMT_RGB565; dc.num_fbs = 2;
  auto &t = dc.video_timing; t.h_size = 720; t.v_size = 720;
  t.hsync_pulse_width = 20; t.hsync_back_porch = 20; t.hsync_front_porch = 40;
  t.vsync_pulse_width = 4; t.vsync_back_porch = 12; t.vsync_front_porch = 24;
  TRY(esp_lcd_new_panel_dpi(bus, &dc, &panel));
  for (auto &c : vendor_specific_init_default) {
    TRY(esp_lcd_panel_io_tx_param(io, c.cmd, c.data, c.data_bytes));
    if (c.delay_ms) delay(c.delay_ms);
  }
  TRY(esp_lcd_panel_init(panel));
  esp_lcd_dpi_panel_event_callbacks_t cb = {}; cb.on_frame_buf_complete = onDone;
  TRY(esp_lcd_dpi_panel_register_event_callbacks(panel, &cb, nullptr));
  TRY(esp_lcd_dpi_panel_get_frame_buffer(panel, 2, (void **)&bufs[0], (void **)&bufs[1]));
  return true;
}
uint16_t *panelBack() { return bufs[back]; }
void panelShow() {
  xSemaphoreTake(done, 0);
  esp_lcd_panel_draw_bitmap(panel, 0, 0, 720, 720, bufs[back]);
  xSemaphoreTake(done, pdMS_TO_TICKS(100));
  back ^= 1;
}
