# Verkabelung

Klemmen- und Pin-Nummern beziehen sich auf den [Lochraster-Plan](PLATINE.md).

## Klemmen auf der Platine

Die Klemmen sitzen am linken Rand, X1 ist oben.

| Klemme | oben | unten | Anmerkung |
|---|---|---|---|
| **X1** Versorgung | +12 V (Kl. 15, Zündungsplus) | Masse | nur über eine Sicherung mit **2 A** |
| **X2** CAN | CAN-H | CAN-L | 500 kbit/s, verdrillt, kein Abschlusswiderstand auf dem Modul |
| **X3** Tankgeber | Geber | Masse | Die Platine speist den Geber selbst mit 5 V über 1 kΩ. Keine andere Spannung anlegen |
| **X4** Beleuchtung | Kl. 58 | frei | Dimmspannung der Instrumente |
| **X5** SSM1 | ECU-TX | ECU-RX | 5-V-Pegel, 1953 Baud, 8E1 |
| **X6** Masse | Masse | Masse | Bezugsmasse für SSM |

## J1: Platine ↔ Display

Dupontkabel **Stift/Stift**, denn J1 und die 40-polige Leiste am 4C sind beide Buchsen. Pin 1 von J1 ist oben.
Bei Signalen ist auf dem 4C die GPIO-Nummer aufgedruckt.

| J1 | Farbe | Signal | Aufdruck am 4C | 4C-Pin | Richtung |
|---|---|---|---|---|---|
| 1 | rot | 5 V | 5V | 2 | Platine → 4C |
| 2 | orange | 5 V | 5V | 4 | Platine → 4C |
| 3 | gelb | 3,3 V | 3V3 | 1 | 4C → Platine |
| 4 | grün | Masse | GND | 6 | – |
| 5 | blau | I2C SDA | SDA (GPIO7) | 3 | beide |
| 6 | lila | I2C SCL | SCL (GPIO8) | 5 | 4C → Platine |
| 7 | grau | CAN-RX | 21 | 11 | Platine → 4C |
| 8 | weiß | SSM-RX | 22 | 12 | Platine → 4C |
| 9 | schwarz | SSM-TX | 20 | 13 | 4C → Platine |
| 10 | braun | Masse | GND | 14 | – |
| 11 | rot | Drehgeber A | 28 | 15 | Platine → 4C |
| 12 | orange | Drehgeber B | 5 | 16 | Platine → 4C |
| 13 | gelb | Drehgeber Taster | 4 | 18 | Platine → 4C |

**Achtung bei den Farben:**
- Rot, orange und gelb gibt es **zweimal**. Pin 1 und 2 führen 5 V, Pin 11 und 12 sind Signale. Vertauscht kann das 4C kaputtgehen.
- Schwarz ist hier **nicht Masse**, sondern SSM-TX. Masse ist grün und braun.

## J2: Drehgeber

| J2 | Drehgeber STEC12E08 |
|---|---|
| A | A (links) |
| B | B (rechts) |
| SW | Taster, Pin 1 |
| GND | C (Mitte) **und** Taster, Pin 2 |

Pull-ups und Entprellung sitzen auf der Platine. Eine Raste sind vier Flanken, rechts herum fällt A zuerst.

## USB und 12 V

**Steckt USB am Display, müssen J1.1 (rot) und J1.2 (orange) abgezogen sein.**

Die 5-V-Pins hängen direkt am 5-V-Netz des 4C. USB würde sonst rückwärts in die Platine einspeisen, und bei ausgeschalteter Zündung möglicherweise bis ins Bordnetz.

| Betrieb | J1.1 / J1.2 | Versorgung |
|---|---|---|
| Flashen und Testen am Rechner | abgezogen | Display über USB, 3,3 V der Platine vom 4C |
| ohne Rechner | gesteckt, USB ab | 12 V über X1 |

Vor dem Umstecken immer 12 V ausschalten.
