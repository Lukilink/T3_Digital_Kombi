#pragma once
#include <stdint.h>
bool panelBegin();
uint16_t *panelBack();        // Puffer, in den gezeichnet wird
void panelShow();             // fertigen Puffer anzeigen und auf den Wechsel warten
void panelLight(float v);     // 0..1
