# Platine

Lochraster, Raster 2,54 mm, 36 × 31 Löcher (ca. 91 × 79 mm). Sie versorgt das Display und passt die Signale aus dem Auto an 3,3 V an.

```
 X1  12 V ── TVS ── 470 µF ── TSR 2-2450 ── 5 V ───────────► J1.1/2
                                            3,3 V vom 4C ◄── J1.3
 X2  CAN ──────── SN65HVD230 ── CRX ───────────────────────► J1.7   GPIO21
 X3  Tankgeber ── 1 k an 5 V, 10 k + Z 3,3 V + 3,3 µF ──► A0 ┐
     12 V ─────── 47 k / 10 k + 3,3 µF ─────────────────► A1 ├ ADS1115 (I2C 0x49) ► J1.5/6
 X4  Kl. 58 ───── 47 k / 10 k + Z 3,3 V + 3,3 µF ───────► A2 ┘
 X5  ECU-TX ───── Q1 (5 V → 3,3 V) ────────────────────────► J1.8   GPIO22
     ECU-RX ◄──── Q2 (3,3 V → 5 V) ◄──────────────────────── J1.9   GPIO20
 J2  Drehgeber ── 22 k Pull-up, 100 nF, 1 k ───────────────► J1.11–13  GPIO28 / 5 / 4
```

**CAN nur zum Mithören:** Der Sendeeingang CTX des Transceivers liegt fest auf 3,3 V. Das Display kann elektrisch nicht auf den Bus senden.

## Plan

Bestückungsseite:

![Bestückungsseite](bilder/platine_bestueckungsseite.png)

Lötseite, gespiegelt:

![Lötseite](bilder/platine_loetseite.png)

Der ganze Plan mit Lochkoordinaten, Bauablauf in sechs Stufen, Litzenliste und Einkaufsliste steht in [`hardware/platine_layout.html`](../hardware/platine_layout.html) (herunterladen und im Browser öffnen). `hardware/platine_erzeugen.py` erzeugt ihn und prüft dabei auf Kurzschlüsse und offene Netze.

## Bauteile

| Ref | Teil |
|---|---|
| U1 | DC/DC-Wandler Traco TSR 2-2450 (5 V, 2 A) |
| D1 | TVS-Diode 1,5KE 22A |
| D2, D3 | Z-Diode 3,3 V |
| C1 | Elko 470 µF / 35 V |
| C3, C5, C6, C7 | Elko 3,3 µF / 63 V |
| C4, C8–C10 | Kerko 100 nF |
| R1, R14–R16 | 1 kΩ |
| R2, R4, R6–R10 | 10 kΩ |
| R11–R13 | 22 kΩ |
| R3, R5 | 47 kΩ |
| Q1 | BS170 |
| Q2 | 3-polige Sockelleiste, siehe Abweichungen |
| J3 | Modul SN65HVD230, **120-Ω-Abschluss ausgelötet** |
| J4 | Modul ADS1115, ADDR an 3,3 V = 0x49 |
| X1–X6 | Schraubklemme 2-polig, RM 5 |

## Beim Aufbau beachten

- **Polung:** Ring an D1–D3 ist die Kathode. Streifen am Elko ist Minus. Punkt am TSR ist Pin 1.
- **BS170:** Beinfolge D-G-S, flache Seite nach unten im Plan. Die Teile vertragen weder viel Hitze noch statische Ladung. Drei Stück gingen beim Bau kaputt, deshalb hat Q2 eine Sockelleiste.
- **Erst messen, dann verbinden:** an J1.1/J1.2 müssen 5,0 V anliegen, zwischen 3,3 V und Masse darf kein Durchgang sein.

## Abweichungen vom Plan

- **Q2:** In der Sockelleiste (8/25, 9/25, 10/25) steckt vorläufig eine Z-Diode ZF 3,3: Ring an 10/25, anderes Bein an 8/25. Die Übertragung lief im Test, die Pegel sind aber knapp.
- **Litze L13** geht von 9/26 nach 9/20, elektrisch gleich.

## Messwerte am Tisch (29.12.2026)

| Teil | Ergebnis |
|---|---|
| Netzteil, Bordspannung A1 | 12,29 V gemessen |
| Tankeingang A0 | reagiert. 1 kΩ zeigt 619 Ω, weil die Z-Diode Strom zieht |
| Kl. 58 A2 | reagiert. 12 V zeigen 10,2 V, gleicher Grund |
| CAN-Modul | CRX liegt in Ruhe auf HIGH. Am Bus noch nicht getestet |
| SSM | mit Brücke an X5 kommen gesendete Bytes fehlerfrei zurück. Am Steuergerät noch nicht getestet |
| Drehgeber | 10 Rasten je Richtung und Taster richtig gezählt |

Umrechnung: Bordspannung und Kl. 58 = Messwert × 5,7. Tankgeber = 1 kΩ × U / (5 V − U).

## Testprogramm

`firmware/platinen_test` prüft I2C, ADC, Drehgeber, CAN-Pegel und die SSM-Schleife (Brücke zwischen beiden Kontakten von X5) und schreibt die Ergebnisse mit 115200 Baud auf „USB TO UART“. Es sendet nichts auf den CAN-Bus. **Nicht laufen lassen, wenn X5 am Motorsteuergerät hängt**, denn der SSM-Test sendet Testbytes.
