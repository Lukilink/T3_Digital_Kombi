#!/usr/bin/env python3
"""Lochraster-Layout fuer die Kombi-Display-Platine (T3).

Erzeugt platine_layout.html mit
  - Ansicht Bestueckungsseite (oben): Bauteile
  - Ansicht Loetseite (unten, gespiegelt): Silberdraht + Litze
  - Tabellen: Bauteile, Litzen, Steckerbelegung

Und prueft vorher:
  - kein Loch gehoert zu zwei Netzen
  - jedes Netz ist durchgehend verbunden
  - Silberdraht laeuft nur durch freie Loecher oder Loecher desselben Netzes

Koordinaten: (Spalte, Zeile), Spalte 1 = links (Klemmen), Zeile 1 = oben.
Raster 2,54 mm. Platine: 36 Spalten x 31 Zeilen (ca. 91 x 79 mm).
"""
import os, sys, html
from collections import defaultdict

COLS, ROWS = 36, 31

# --------------------------------------------------------------------------
# Netze und Farben
NET_COLOR = {
    'V12': '#d62828', 'V5': '#f77f00', 'V3': '#e9c46a', 'GND': '#222222',
    'CANH': '#2a9d8f', 'CANL': '#264653', 'CAN_RX': '#3a86ff',
    'TANK': '#8338ec', 'A0': '#8338ec', 'VBAT': '#d62828', 'A1': '#ff006e',
    'KL58': '#06d6a0', 'A2': '#06d6a0',
    'SSM_IN': '#118ab2', 'SSM_OUT': '#118ab2', 'SSM_RX': '#3a86ff', 'SSM_TX': '#3a86ff',
    'SDA': '#4cc9f0', 'SCL': '#4895ef',
    'ENC_A': '#7209b7', 'ENC_B': '#7209b7', 'ENC_SW': '#7209b7',
    'GPIO_A': '#560bad', 'GPIO_B': '#560bad', 'GPIO_SW': '#560bad',
    'CTX': '#e9c46a', 'NC': '#999999',
}

# --------------------------------------------------------------------------
# Bauteile: ref, Typ, Wert, Pins [(spalte, zeile, netz, pinname)], Bauform
P = []
STAGE = [0]
STAGES = {
    1: ('Netzteil', 'X1, D1, C1, U1, C3, C4 + Silberdraht. Test: 12 V an X1 → 5,0 V zwischen C4 und Masse.'),
    2: ('Schienen und Stecker J1', 'Masse-, 5-V- und 3,3-V-Schienen, J1, X6. Test: 5 V an J1.1/J1.2, kein Kurzschluss 3,3 V ↔ Masse.'),
    3: ('CAN (SN65HVD230)', 'X2, Buchse J3, Litzen zum Modul. Test: CAN-H ↔ CAN-L ca. 60 Ω, sobald am Bus.'),
    4: ('Analogteil + ADS1115', 'X3, X4, R1–R6, D2, D3, C5–C7, Buchse J4. Test: 100 Ω an X3 → A0 ≈ 0,45 V.'),
    5: ('SSM1-Pegelwandler', 'X5, Q1, Q2, R7–R10. Test (4C angeschlossen, ECU nicht): ECU-TX und ECU-RX an X5 = 5 V, J1.8 und J1.9 = 3,3 V.'),
    6: ('Drehgeber', 'R11–R16, C8–C10, Buchsen J2. Test (4C angeschlossen): J1.11–J1.13 = 3,3 V, Taste gedrückt → J1.13 = 0 V.'),
}


def stage(n):
    STAGE[0] = n


def part(ref, kind, value, pins, shape, note=''):
    P.append(dict(ref=ref, kind=kind, value=value, pins=pins, shape=shape, note=note, stage=STAGE[0]))


# Klemmen links (Schraubklemme 2-polig, RM 5)
part('X1', 'Klemme', '+12 V Kl.15 / Masse', [(2, 2, 'V12', '+12V'), (2, 4, 'GND', 'GND')], 'term')
part('X2', 'Klemme', 'CAN-H / CAN-L (Bus 0)', [(2, 7, 'CANH', 'CAN-H'), (2, 9, 'CANL', 'CAN-L')], 'term')
part('X3', 'Klemme', 'Tankgeber / Masse', [(2, 12, 'TANK', 'TANK'), (2, 14, 'GND', 'GND')], 'term')
part('X4', 'Klemme', 'Kl.58 / Reserve', [(2, 17, 'KL58', 'KL58'), (2, 19, 'NC', 'frei')], 'term')
part('X5', 'Klemme', 'SSM ECU-TX / ECU-RX', [(2, 22, 'SSM_IN', 'ECU-TX'), (2, 24, 'SSM_OUT', 'ECU-RX')], 'term')
part('X6', 'Klemme', 'Masse SSM / Masse', [(2, 27, 'GND', 'GND'), (2, 29, 'GND', 'GND')], 'term')

# Stromversorgung
part('D1', 'TVS-Diode', '1,5KE 22A', [(4, 2, 'V12', 'K'), (4, 4, 'GND', 'A')], 'diode_stand',
     'stehend: Korpus auf Loch A (4/4), Ring oben, umgebogenes Kathodenbein ins Loch K (4/2, +12 V)')
part('C1', 'Elko', '470 µF / 35 V', [(7, 2, 'V12', '+'), (7, 4, 'GND', '−')], 'elko_big', 'Minus-Streifen nach unten')
part('U1', 'DC/DC', 'TSR 2-2450', [(11, 3, 'V12', '1 Vin'), (12, 3, 'GND', '2 GND'), (13, 3, 'V5', '3 Vout')], 'tsr',
     'Pin 1 (Punkt/Beschriftung) links')
part('C3', 'Elko', '3,3 µF / 63 V', [(15, 1, 'V5', '+'), (15, 2, 'GND', '−')], 'elko_small', 'langes Bein = + nach oben')
part('C4', 'Kerko', '100 nF', [(17, 1, 'V5', ''), (17, 3, 'GND', '')], 'kerko')

# CAN-Modul (SN65HVD230) stehend in Buchsenleiste 1x4
part('J3', 'Buchse 1x4', 'SN65HVD230-Modul', [(9, 7, 'CAN_RX', 'CRX'), (9, 8, 'V3', 'CTX'), (9, 9, 'GND', 'GND'),
                                               (9, 10, 'V3', '3V3')], 'hdr_v',
     'Modul steht senkrecht. Stiftleiste auf 4 Pins kürzen und nur in 3V3, GND, CTX, CRX löten. In CANH und CANL kommen '
     'die Litzen L2/L3 direkt. 120-Ω-Widerstand auf dem Modul auslöten! CTX liegt fest auf 3,3 V = kann nie senden.')

# ADC-Modul (ADS1115) stehend in Buchsenleiste 1x10
part('J4', 'Buchse 1x10', 'ADS1115-Modul', [(18, 11, 'V3', 'VDD'), (19, 11, 'GND', 'GND'), (20, 11, 'SCL', 'SCL'),
                                             (21, 11, 'SDA', 'SDA'), (22, 11, 'V3', 'ADDR'), (23, 11, 'NC', 'ALRT'),
                                             (24, 11, 'A0', 'A0'), (25, 11, 'A1', 'A1'), (26, 11, 'A2', 'A2'),
                                             (27, 11, 'NC', 'A3')], 'hdr_h',
     'Modul steht senkrecht. ADDR an 3,3 V → I2C-Adresse 0x49.')

# Tank
part('R1', 'Widerstand', '1 kΩ', [(5, 12, 'TANK', ''), (9, 12, 'V5', '')], 'res_h', 'Speist den Tankgeber aus 5 V')
part('R2', 'Widerstand', '10 kΩ', [(5, 13, 'TANK', ''), (9, 13, 'A0', '')], 'res_h')
part('D2', 'Z-Diode', 'ZF 3,3', [(11, 13, 'A0', 'K'), (11, 14, 'GND', 'A')], 'zener_stand', 'stehend: Korpus auf Loch A (11/14), Ring oben, Kathodenbein umgebogen ins Loch K (11/13)')
part('C5', 'Elko', '3,3 µF / 63 V', [(13, 13, 'A0', '+'), (13, 14, 'GND', '−')], 'elko_small')

# Bordspannung
part('R3', 'Widerstand', '47 kΩ', [(7, 15, 'V12', ''), (11, 15, 'A1', '')], 'res_h')
part('C6', 'Elko', '3,3 µF / 63 V', [(15, 15, 'A1', '+'), (15, 14, 'GND', '−')], 'elko_small')
part('R4', 'Widerstand', '10 kΩ', [(17, 15, 'A1', ''), (17, 14, 'GND', '')], 'res_stand')

# Kl.58
part('R5', 'Widerstand', '47 kΩ', [(5, 17, 'KL58', ''), (9, 17, 'A2', '')], 'res_h')
part('D3', 'Z-Diode', 'ZF 3,3', [(11, 17, 'A2', 'K'), (11, 16, 'GND', 'A')], 'zener_stand', 'stehend: Korpus auf Loch A (11/16), Ring oben, Kathodenbein umgebogen ins Loch K (11/17)')
part('C7', 'Elko', '3,3 µF / 63 V', [(13, 17, 'A2', '+'), (13, 16, 'GND', '−')], 'elko_small')
part('R6', 'Widerstand', '10 kΩ', [(15, 17, 'A2', ''), (15, 16, 'GND', '')], 'res_stand')

# SSM1-Pegelwandler
part('R8', 'Widerstand', '10 kΩ', [(5, 22, 'SSM_IN', ''), (5, 23, 'V5', '')], 'res_stand')
part('R10', 'Widerstand', '10 kΩ', [(6, 24, 'SSM_OUT', ''), (6, 23, 'V5', '')], 'res_stand')
part('Q1', 'MOSFET', 'BS170', [(8, 21, 'SSM_IN', 'D'), (9, 21, 'V3', 'G'), (10, 21, 'SSM_RX', 'S')], 'to92',
     'flache Seite nach UNTEN (zur Zeile 22), D links (Spalte 8)')
part('Q2', 'MOSFET', 'BS170', [(8, 25, 'SSM_OUT', 'D'), (9, 25, 'V3', 'G'), (10, 25, 'SSM_TX', 'S')], 'to92',
     'flache Seite nach UNTEN (zur Zeile 26), D links – gleich wie Q1')
part('R7', 'Widerstand', '10 kΩ', [(11, 20, 'V3', ''), (11, 21, 'SSM_RX', '')], 'res_stand')
part('R9', 'Widerstand', '10 kΩ', [(11, 26, 'V3', ''), (11, 25, 'SSM_TX', '')], 'res_stand')

# Drehgeber
part('R11', 'Widerstand', '22 kΩ', [(22, 22, 'ENC_A', ''), (22, 21, 'V3', '')], 'res_stand')
part('R12', 'Widerstand', '22 kΩ', [(23, 24, 'ENC_B', ''), (23, 25, 'V3', '')], 'res_stand')
part('R13', 'Widerstand', '22 kΩ', [(22, 26, 'ENC_SW', ''), (22, 25, 'V3', '')], 'res_stand')
part('C8', 'Kerko', '100 nF', [(24, 22, 'ENC_A', ''), (24, 23, 'GND', '')], 'kerko_tight')
part('C9', 'Kerko', '100 nF', [(26, 24, 'ENC_B', ''), (26, 23, 'GND', '')], 'kerko_tight')
part('C10', 'Kerko', '100 nF', [(24, 26, 'ENC_SW', ''), (24, 27, 'GND', '')], 'kerko_tight')
part('R14', 'Widerstand', '1 kΩ', [(17, 22, 'GPIO_A', ''), (21, 22, 'ENC_A', '')], 'res_h')
part('R15', 'Widerstand', '1 kΩ', [(17, 24, 'GPIO_B', ''), (21, 24, 'ENC_B', '')], 'res_h')
part('R16', 'Widerstand', '1 kΩ', [(17, 26, 'GPIO_SW', ''), (21, 26, 'ENC_SW', '')], 'res_h')
part('J2', 'Buchse 4 x 1-pol.', 'Drehgeber', [(31, 22, 'ENC_A', 'A'), (31, 24, 'ENC_B', 'B'), (31, 26, 'ENC_SW', 'SW'),
                                             (31, 27, 'GND', 'GND')], 'hdr_single',
     '4 einzelne Buchsen (von der 1x40 abbrechen)')

# Stecker zum ESP32-P4 4C (Dupont)
J1 = [('V5', '5V', 'Aufdruck „5V“, Pin 2'), ('V5', '5V', 'Aufdruck „5V“, Pin 4'), ('V3', '3V3', 'Aufdruck „3V3“, Pin 1'), ('GND', 'GND', 'Aufdruck „GND“, Pin 6'), ('SDA', 'SDA', 'Aufdruck „SDA“, Pin 3 (GPIO7)'),
      ('SCL', 'SCL', 'Aufdruck „SCL“, Pin 5 (GPIO8)'), ('CAN_RX', 'CAN-RX', 'Aufdruck „21“, Pin 11 (GPIO21)'), ('SSM_RX', 'SSM-RX', 'Aufdruck „22“, Pin 12 (GPIO22)'),
      ('SSM_TX', 'SSM-TX', 'Aufdruck „20“, Pin 13 (GPIO20)'), ('GND', 'GND', 'Aufdruck „GND“, Pin 14'), ('GPIO_A', 'ENC-A', 'Aufdruck „28“, Pin 15 (GPIO28)'),
      ('GPIO_B', 'ENC-B', 'Aufdruck „5“, Pin 16 (GPIO5)'), ('GPIO_SW', 'ENC-SW', 'Aufdruck „4“, Pin 18 (GPIO4)')]
part('J1', 'Buchse 1x13', 'zum ESP32-P4 4C', [(35, 5 + i, n, f'{i + 1} {lab}') for i, (n, lab, _) in enumerate(J1)],
     'hdr_v', 'Dupont Stift/Stift: Die 40-Pin-Leiste am 4C ist eine Buchse')

PART_STAGE = {'X1': 1, 'D1': 1, 'C1': 1, 'U1': 1, 'C3': 1, 'C4': 1, 'J1': 2, 'X6': 2, 'X2': 3, 'J3': 3,
              'X3': 4, 'X4': 4, 'J4': 4, 'R1': 4, 'R2': 4, 'D2': 4, 'C5': 4, 'R3': 4, 'C6': 4, 'R4': 4, 'R5': 4,
              'D3': 4, 'C7': 4, 'R6': 4, 'X5': 5, 'Q1': 5, 'Q2': 5, 'R7': 5, 'R8': 5, 'R9': 5, 'R10': 5}
for _p in P:
    _p['stage'] = PART_STAGE.get(_p['ref'], 6)

# --------------------------------------------------------------------------
# Artikel (Reichelt, Module von Amazon)
# (Artikel-Nr., bestellte Menge, Aussehen/Aufdruck, verwendet fuer)
BUY = [
    ('1,5KE 22A', '4', 'TVS-Diode (Überspannungsschutz): dicke schwarze Walze, ca. 9 mm lang, dicke Drähte an beiden Enden, ein Ring. Aufdruck etwa „1.5KE22A“', ['D1']),
    ('FM-A 470U 35', '3', 'Elko, der große stehende Becher. Aufdruck „470 µF 35 V“', ['C1']),
    ('TSR 2-2450', '1', 'Spannungswandler: kleiner schwarzer Block mit 3 Beinen in einer Reihe. Aufdruck „TSR 2-2450“', ['U1']),
    ('RD1J335M05011180', '5', 'Elko, der kleine stehende Becher. Aufdruck „3.3 µF 63 V“', ['C3', 'C5', 'C6', 'C7']),
    ('KERKO 100N', '5', 'Keramikkondensator: kleine flache Scheibe, 2 Beine. Aufdruck meist „104“. Keine Polung', ['C4', 'C8', 'C9', 'C10']),
    ('METALL 1,00K', '10', 'Widerstand 1 kΩ. Ringe: braun-schwarz-schwarz-braun-braun', ['R1', 'R14', 'R15', 'R16']),
    ('METALL 10,0K', '10', 'Widerstand 10 kΩ. Ringe: braun-schwarz-schwarz-rot-braun', ['R2', 'R4', 'R6', 'R7', 'R8', 'R9', 'R10']),
    ('METALL 22,0K', '10', 'Widerstand 22 kΩ. Ringe: rot-rot-schwarz-rot-braun', ['R11', 'R12', 'R13']),
    ('METALL 47,0K', '10', 'Widerstand 47 kΩ. Ringe: gelb-violett-schwarz-rot-braun', ['R3', 'R5']),
    ('ZF 3,3', '4', 'Zenerdiode: winziges Glasröhrchen (ca. 4 mm) mit einem Ring. Aufdruck sehr klein, meist mit „3V3“', ['D2', 'D3']),
    ('BS170 ONS', '4', 'MOSFET: kleines schwarzes Gehäuse mit 3 Beinen und einer flachen Seite. Aufdruck „BS170“', ['Q1', 'Q2']),
    ('BKL 10120978', '1', 'Buchsenleiste: lange schwarze Leiste mit 40 Löchern, wird zugeschnitten', ['J1', 'J2', 'J3', 'J4']),
    ('DG301R 5,0-2', '6', 'Schraubklemme 2-polig, RM 5', ['X1', 'X2', 'X3', 'X4', 'X5', 'X6']),
]
MODULES = [
    ('Amazon: ARCELI SN65HVD-230', '5', 'Kleine blaue Platine mit 6 Löchern: 3V3, GND, CTX, CRX, CANH, CANL. Steckt in J3', ['J3']),
    ('Amazon: leruiyezs ADS1115', '3', 'Blaue Platine mit 10 Löchern in einer Reihe. Steckt in J4', ['J4']),
    ('Amazon: Waveshare ESP32-P4 4"', '1', 'Das runde Display, kommt per Dupont-Kabel an J1', ['J1']),
]
MATERIAL = [
    ('H25PR160', '1', 'Lochrasterplatine 160 × 100 mm, wird zugeschnitten', 'die Platine selbst'),
    ('SILBER 0,6MM', '1', 'Blanker Silberdraht, 10 m', 'alle Silberdraht-Verbindungen'),
    ('QUAD 23CW021', '1', 'Schwarze dünne Litze, 50-m-Spule', 'Litzen L1–L20'),
    ('CFH 52324', '1', 'Elektroniklot bleifrei, 70 g', 'Löten'),
    ('ELL STA 2,0', '1', 'Entlötlitze (Kupfergeflecht)', '120-Ω-Widerstand am CAN-Modul auslöten, Fehler korrigieren'),
    ('DELOCK 86278', '1', 'Schrumpfschlauch-Sortiment', 'Kabel isolieren'),
    ('STEC12E08', '3', 'Drehgeber mit Achse und 5 Beinen', 'wird per Kabel an J2 angeschlossen'),
    ('CLIFF CL17094', '3', 'Drehknopf Ø 14 mm', 'auf den Drehgeber'),
    ('IMAXX H7120', '2', 'Kfz-Sicherungshalter mit Kabel', 'in die +12-V-Leitung vor X1, mit 2 A'),
]
ART = {ref: (nr, look) for nr, _, look, refs in BUY for ref in refs}
assert set(ART) == {p['ref'] for p in P}, set(ART) ^ {p['ref'] for p in P}


def art_cells(ref):
    nr, look = ART[ref]
    return f'<td class="art">{html.escape(nr)}</td><td>{html.escape(look)}</td>'


# Virtuelle Modul-Pins: CAN-H/L sind die zwei letzten Loecher des SN65-Moduls, ohne Stift, Litze direkt anloeten
VIRTUAL = {'MOD_CANH': ('CANH', 'Modul CAN-H'), 'MOD_CANL': ('CANL', 'Modul CAN-L')}

# --------------------------------------------------------------------------
# Silberdraht (Loetseite), gerade Stuecke (c1,r1)-(c2,r2)
S = []


SST = []


def s(net, a, b):
    S.append((net, a, b))
    SST.append(STAGE[0])


# Stufe 1: Netzteil
stage(1)
s('V12', (2, 2), (11, 2)); s('V12', (11, 2), (11, 3))
s('GND', (2, 4), (17, 4)); s('GND', (12, 4), (12, 3)); s('GND', (15, 4), (15, 2)); s('GND', (17, 4), (17, 3))
s('V5', (13, 3), (13, 1)); s('V5', (5, 1), (34, 1))
# Stufe 2: Schienen + J1
stage(2)
s('V5', (34, 1), (34, 6)); s('V5', (34, 5), (35, 5)); s('V5', (34, 6), (35, 6))
s('GND', (2, 30), (34, 30)); s('GND', (34, 30), (34, 8)); s('GND', (34, 8), (35, 8)); s('GND', (34, 14), (35, 14))
s('GND', (2, 27), (2, 30))
s('V3', (35, 7), (33, 7)); s('V3', (33, 7), (33, 10)); s('V3', (8, 10), (33, 10))
# Stufe 3: CAN
stage(3)
s('CANH', (2, 7), (5, 7)); s('CANL', (2, 9), (5, 9))
s('V3', (9, 8), (8, 8)); s('V3', (8, 8), (8, 10))
s('GND', (9, 9), (10, 9)); s('GND', (10, 9), (10, 4))
# Stufe 4: Analog + ADS
stage(4)
s('V3', (18, 11), (18, 10)); s('V3', (22, 11), (22, 10))
s('TANK', (2, 12), (5, 12)); s('TANK', (5, 12), (5, 13))
s('A0', (9, 13), (24, 13)); s('A0', (24, 13), (24, 11))
s('GND', (2, 14), (22, 14))
s('A1', (11, 15), (25, 15)); s('A1', (25, 15), (25, 11))
s('KL58', (2, 17), (5, 17))
s('A2', (9, 17), (26, 17)); s('A2', (26, 17), (26, 11))
s('GND', (10, 16), (15, 16)); s('GND', (10, 14), (10, 16))
# Stufe 5: SSM
stage(5)
s('SSM_IN', (2, 22), (8, 22)); s('SSM_IN', (8, 22), (8, 21))
s('SSM_OUT', (2, 24), (8, 24)); s('SSM_OUT', (8, 24), (8, 25))
s('V5', (5, 23), (6, 23))
s('V3', (9, 21), (9, 20)); s('V3', (9, 20), (11, 20))
s('V3', (9, 25), (9, 26)); s('V3', (9, 26), (11, 26))
s('SSM_RX', (10, 21), (13, 21)); s('SSM_TX', (10, 25), (13, 25))
# Stufe 6: Drehgeber
stage(6)
s('ENC_A', (21, 22), (31, 22)); s('ENC_B', (21, 24), (31, 24)); s('ENC_SW', (21, 26), (31, 26))
s('V3', (22, 25), (23, 25))
s('GND', (20, 23), (26, 23)); s('GND', (20, 23), (20, 27)); s('GND', (20, 27), (34, 27))

# --------------------------------------------------------------------------
# Litze (isoliert, Loetseite, darf Silberdraht kreuzen): (net, von, nach, Hinweis)
L = []


LST = []


def l(net, a, b, note=''):
    L.append((net, a, b, note))
    LST.append(STAGE[0])


def j1(i):  # J1-Pin i (1-basiert)
    return (35, 4 + i)


stage(2)
l('GND', (16, 4), (34, 9), 'Masse Netzteil ↔ Masseschiene rechts')
stage(3)
l('CANH', 'MOD_CANH', (5, 7), 'vom CAN-H-Pin am Modul')
l('CANL', 'MOD_CANL', (5, 9), 'vom CAN-L-Pin am Modul')
l('CAN_RX', (9, 7), j1(7), 'CRX → GPIO21')
stage(4)
l('V5', (9, 1), (9, 12), 'Speisung Tankgeber (R1)')
l('V12', (8, 2), (7, 15), 'Bordspannungsmessung (R3)')
l('GND', (3, 14), (3, 4), 'Masse Analogteil ↔ Masse Netzteil')
l('GND', (19, 11), (19, 14), 'Masse ADS1115')
l('SDA', (21, 11), j1(5), 'SDA → GPIO7')
l('SCL', (20, 11), j1(6), 'SCL → GPIO8')
stage(5)
l('V5', (5, 1), (6, 23), 'Pull-ups 5-V-Seite SSM (R8/R10)')
l('V3', (14, 10), (10, 20), '3,3 V Gate Q1 / R7')
l('V3', (12, 10), (10, 26), '3,3 V Gate Q2 / R9')
l('SSM_RX', (13, 21), j1(8), 'SSM-RX → GPIO22')
l('SSM_TX', (13, 25), j1(9), 'SSM-TX → GPIO20')
stage(6)
l('V3', (28, 10), (22, 21), '3,3 V Pull-up R11')
l('V3', (29, 10), (23, 25), '3,3 V Pull-ups R12/R13')
l('GPIO_A', (17, 22), j1(11), 'ENC-A → GPIO28')
l('GPIO_B', (17, 24), j1(12), 'ENC-B → GPIO5')
l('GPIO_SW', (17, 26), j1(13), 'ENC-SW → GPIO4')


# --------------------------------------------------------------------------
# Pruefung
def holes_of_segment(a, b):
    (c1, r1), (c2, r2) = a, b
    if c1 != c2 and r1 != r2:
        raise SystemExit(f'Silberdraht nicht gerade: {a}-{b}')
    out = []
    if c1 == c2:
        for r in range(min(r1, r2), max(r1, r2) + 1):
            out.append((c1, r))
    else:
        for c in range(min(c1, c2), max(c1, c2) + 1):
            out.append((c, r1))
    return out


def check():
    errs = []
    hole_net = {}
    hole_owner = {}
    for p in P:
        for c, r, net, _ in p['pins']:
            if not (1 <= c <= COLS and 1 <= r <= ROWS):
                errs.append(f'{p["ref"]} Pin außerhalb {c},{r}')
            if (c, r) in hole_owner:
                errs.append(f'Loch {c},{r} doppelt belegt: {hole_owner[(c, r)]} und {p["ref"]}')
            hole_owner[(c, r)] = p['ref']
            hole_net[(c, r)] = net
    for net, a, b in S:
        for h in holes_of_segment(a, b):
            if h in hole_net and hole_net[h] != net:
                errs.append(f'Silberdraht {net} {a}-{b} läuft durch Loch {h} von Netz {hole_net[h]}'
                            f' ({hole_owner.get(h, "Draht")})')
            hole_net.setdefault(h, net)
    for net, a, b, _ in L:
        for e in (a, b):
            if isinstance(e, str):
                if VIRTUAL[e][0] != net:
                    errs.append(f'Litze {net} an falschem Modulpin {e}')
                continue
            if hole_net.get(e) != net:
                errs.append(f'Litze {net} endet in Loch {e} mit Netz {hole_net.get(e)}')
    # Zusammenhang je Netz
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)

    for net, a, b in S:
        hs = holes_of_segment(a, b)
        for h in hs[1:]:
            union(hs[0], h)
    for net, a, b, _ in L:
        union(a, b)
    by_net = defaultdict(set)
    for p in P:
        for c, r, net, _ in p['pins']:
            if net != 'NC':
                by_net[net].add((c, r))
    for v, (net, _) in VIRTUAL.items():
        by_net[net].add(v)
    for net, hs in by_net.items():
        roots = {find(h) for h in hs}
        if len(roots) > 1:
            groups = defaultdict(list)
            for h in hs:
                groups[find(h)].append(h)
            errs.append(f'Netz {net} nicht verbunden: {list(groups.values())}')
    return errs, hole_net


# --------------------------------------------------------------------------
# Zeichnen
G = 22  # px pro Raster
M = 30  # Rand


def xy(c, r, mirror=False):
    if mirror:
        c = COLS + 1 - c
    return M + (c - 1) * G + G / 2, M + (r - 1) * G + G / 2


def board_svg(mirror, hole_net):
    W, H = M * 2 + COLS * G, M * 2 + ROWS * G
    o = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg" '
         f'font-family="Inter,Helvetica,Arial,sans-serif">']
    o.append(f'<rect x="{M - 8}" y="{M - 8}" width="{COLS * G + 16}" height="{ROWS * G + 16}" rx="6" '
             f'fill="#e8d5a6" stroke="#b08d4a"/>')
    # Achsen
    for c in range(1, COLS + 1):
        x, _ = xy(c, 1, mirror)
        if c % 5 == 0 or c == 1:
            o.append(f'<text x="{x}" y="{M - 12}" font-size="9" text-anchor="middle" fill="#6b5a32">{c}</text>')
            o.append(f'<text x="{x}" y="{M + ROWS * G + 18}" font-size="9" text-anchor="middle" fill="#6b5a32">{c}</text>')
    for r in range(1, ROWS + 1):
        _, y = xy(1, r)
        o.append(f'<text x="{M - 14}" y="{y + 3}" font-size="9" text-anchor="end" fill="#6b5a32">{r}</text>')
        o.append(f'<text x="{M + COLS * G + 14}" y="{y + 3}" font-size="9" fill="#6b5a32">{r}</text>')
    # Loecher
    for c in range(1, COLS + 1):
        for r in range(1, ROWS + 1):
            x, y = xy(c, r, mirror)
            if mirror:
                o.append(f'<circle cx="{x}" cy="{y}" r="5.5" fill="#d9b25f" stroke="#a8823a" stroke-width="0.6"/>')
            o.append(f'<circle cx="{x}" cy="{y}" r="1.8" fill="#5b4a26"/>')
    if mirror:
        # Silberdraht
        for net, a, b in S:
            x1, y1 = xy(*a, True); x2, y2 = xy(*b, True)
            o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#6f7780" stroke-width="6" '
                     f'stroke-linecap="round"/>')
            o.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{NET_COLOR[net]}" stroke-width="2.4" '
                     f'stroke-linecap="round" opacity="0.9"/>')
        # Loetpunkte an Bauteilpins
        for p in P:
            for c, r, net, _ in p['pins']:
                x, y = xy(c, r, True)
                o.append(f'<circle cx="{x}" cy="{y}" r="4.2" fill="#c0c4c8" stroke="#555" stroke-width="0.8"/>')
        # Litze
        for i, (net, a, b, note) in enumerate(L, 1):
            if isinstance(a, str):
                ax, ay = xy(16, 6, True)
            else:
                ax, ay = xy(*a, True)
            bx, by = xy(*b, True)
            mx, my = (ax + bx) / 2 + (by - ay) * 0.12, (ay + by) / 2 - (bx - ax) * 0.12
            dash = ' stroke-dasharray="6 4"' if isinstance(a, str) else ''
            o.append(f'<path d="M{ax},{ay} Q{mx},{my} {bx},{by}" fill="none" stroke="{NET_COLOR[net]}" '
                     f'stroke-width="2.6" stroke-linecap="round" opacity="0.85"{dash}/>')
            o.append(f'<circle cx="{mx * 0.5 + (ax + bx) / 4}" cy="{my * 0.5 + (ay + by) / 4}" r="7" fill="#fff" '
                     f'stroke="{NET_COLOR[net]}" stroke-width="1.5"/>')
            o.append(f'<text x="{mx * 0.5 + (ax + bx) / 4}" y="{my * 0.5 + (ay + by) / 4 + 3}" font-size="8" '
                     f'text-anchor="middle" font-weight="700">L{i}</text>')
    else:
        for p in P:
            o.append(draw_part(p))
    o.append('</svg>')
    return '\n'.join(o)


def draw_part(p):
    pins = p['pins']
    pts = [xy(c, r) for c, r, _, _ in pins]
    xs = [x for x, _ in pts]; ys = [y for _, y in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    sh = p['shape']; ref = p['ref']
    o = []
    lab_dx, lab_dy, anchor = 0, -11, 'middle'
    if sh == 'term':
        o.append(f'<rect x="{x0 - 14}" y="{y0 - 12}" width="22" height="{y1 - y0 + 24}" rx="2" fill="#2f7fd1" '
                 f'stroke="#1b4f86"/>')
        for (x, y), (_, _, _, nm) in zip(pts, pins):
            o.append(f'<circle cx="{x - 3}" cy="{y}" r="5" fill="#cfd6dd" stroke="#555"/>')
            o.append(f'<line x1="{x - 6}" y1="{y - 3}" x2="{x}" y2="{y + 3}" stroke="#555" stroke-width="1.2"/>')
            o.append(f'<text x="{x + 12}" y="{y + 3}" font-size="8" fill="#123">{html.escape(nm)}</text>')
        lab_dx, lab_dy = 0, (y0 - 16) - (y0 + y1) / 2
    elif sh in ('res_h', 'res_stand'):
        if sh == 'res_h':
            o.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="#888" stroke-width="1.5"/>')
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            o.append(f'<rect x="{cx - 22}" y="{cy - 6}" width="44" height="12" rx="5" fill="#7fb3e6" stroke="#2b5d8f"/>')
            o.append(f'<text x="{cx}" y="{cy + 3}" font-size="7.5" text-anchor="middle" fill="#0b2540">'
                     f'{html.escape(p["value"])}</text>')
        else:
            (ax, ay), (bx, by) = pts
            o.append(f'<line x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}" stroke="#888" stroke-width="1.5"/>')
            o.append(f'<circle cx="{ax}" cy="{ay}" r="6.5" fill="#7fb3e6" stroke="#2b5d8f"/>')
            o.append(f'<text x="{ax}" y="{ay + 2.5}" font-size="5.5" text-anchor="middle" fill="#0b2540">'
                     f'{html.escape(p["value"].replace(" kΩ", "k").replace(" Ω", ""))}</text>')
            # Kennzeichnung: Kreis = Korpus, Strich = umgebogenes Bein
            lab_dx = 13 if ax >= bx else -13
            lab_dy = ay - (y0 + y1) / 2
            anchor = 'start' if lab_dx > 0 else 'end'
    elif sh in ('diode_stand', 'zener_stand'):
        (kx, ky), (ax, ay) = pts
        big = sh == 'diode_stand'
        o.append(f'<line x1="{kx}" y1="{ky}" x2="{ax}" y2="{ay}" stroke="#888" stroke-width="1.5"/>')
        o.append(f'<circle cx="{ax}" cy="{ay}" r="{8 if big else 6}" fill="{"#222" if big else "#d98c8c"}" stroke="#333"/>')
        o.append(f'<circle cx="{ax}" cy="{ay}" r="{8 if big else 6}" fill="none" stroke="#ddd" stroke-width="1.5" '
                 f'stroke-dasharray="3 2"/>')
        o.append(f'<text x="{kx}" y="{ky + 3}" font-size="7" text-anchor="middle" font-weight="700" fill="#b00">K</text>')
        lab_dx = 14 if big else -12
        anchor = 'start' if big else 'end'
        lab_dy = ay - (y0 + y1) / 2 + 3
    elif sh == 'elko_big':
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{G * 2 - 2}" fill="#243b6b" stroke="#0f1d3a" opacity="0.92"/>')
        o.append(f'<rect x="{cx - 6}" y="{cy + 10}" width="12" height="{G - 6}" fill="#cfd6e6"/>')
        o.append(f'<text x="{cx}" y="{cy - 2}" font-size="8" text-anchor="middle" fill="#fff">470µ</text>')
        o.append(f'<text x="{x0}" y="{y0 + 3}" font-size="9" text-anchor="middle" fill="#fff" font-weight="700">+</text>')
        lab_dy = -G * 2 - 4 + 2 * G
        lab_dx = G * 2 + 4
        anchor = 'start'
    elif sh == 'elko_small':
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        o.append(f'<circle cx="{cx}" cy="{cy}" r="9" fill="#243b6b" stroke="#0f1d3a"/>')
        pc, pr, _, _ = [q for q in pins if q[3] == '+'][0]
        px, py = xy(pc, pr)
        o.append(f'<text x="{px}" y="{py + 3}" font-size="8" text-anchor="middle" fill="#fff" font-weight="700">+</text>')
        lab_dx, lab_dy, anchor = 12, 0, 'start'
    elif sh in ('kerko', 'kerko_tight'):
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        o.append(f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y1}" stroke="#888" stroke-width="1.5"/>')
        o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="7" ry="5" fill="#e9a23b" stroke="#8a5a12"/>')
        lab_dx, lab_dy, anchor = 10, 0, 'start'
    elif sh == 'tsr':
        o.append(f'<rect x="{x0 - 10}" y="{y0 - 10}" width="{x1 - x0 + 20}" height="20" rx="2" fill="#333" stroke="#000"/>')
        o.append(f'<text x="{(x0 + x1) / 2}" y="{y0 - 1}" font-size="6.5" text-anchor="middle" fill="#fff">TSR 2-2450</text>')
        o.append(f'<circle cx="{x0 - 5}" cy="{y0 + 6}" r="1.6" fill="#fff"/>')
        lab_dy = -16
    elif sh == 'to92':
        cx, cy = (x0 + x1) / 2, y0
        flat_down = 'UNTEN' in p['note']
        if flat_down:
            o.append(f'<path d="M{x0 - 8},{cy + 5} L{x1 + 8},{cy + 5} A 15 15 0 0 0 {x0 - 8},{cy + 5} Z" fill="#222"/>')
        else:
            o.append(f'<path d="M{x0 - 8},{cy - 5} L{x1 + 8},{cy - 5} A 15 15 0 0 1 {x0 - 8},{cy - 5} Z" fill="#222"/>')
        for (x, y), (_, _, _, nm) in zip(pts, pins):
            o.append(f'<circle cx="{x}" cy="{y}" r="2.2" fill="#bbb"/>')
            o.append(f'<text x="{x}" y="{y + (14 if not flat_down else -8)}" font-size="7" text-anchor="middle" fill="#000">{nm}</text>')
        lab_dx, lab_dy, anchor = (x1 - x0) / 2 + 12, 0, 'start'
    elif sh in ('hdr_v', 'hdr_h', 'hdr_single'):
        for (x, y), (_, _, net, nm) in zip(pts, pins):
            o.append(f'<rect x="{x - 9}" y="{y - 9}" width="18" height="18" fill="#1d1d1d" stroke="#000"/>')
            o.append(f'<rect x="{x - 2.5}" y="{y - 2.5}" width="5" height="5" fill="#777"/>')
            if sh == 'hdr_h':
                o.append(f'<text x="{x}" y="{y + 20}" font-size="6.5" text-anchor="middle" fill="#111" '
                         f'transform="rotate(45 {x} {y + 20})">{html.escape(nm)}</text>')
            elif ref == 'J1':
                o.append(f'<text x="{x - 12}" y="{y + 3}" font-size="7.5" text-anchor="end" fill="#111">{html.escape(nm)}</text>')
            else:
                o.append(f'<text x="{x + 12}" y="{y + 3}" font-size="7.5" fill="#111">{html.escape(nm)}</text>')
        if sh == 'hdr_h':
            lab_dy = -14
        elif ref == 'J1':
            lab_dy = (y0 - 16) - (y0 + y1) / 2
        else:
            lab_dx, lab_dy, anchor = -12, (y0 - 14) - (y0 + y1) / 2, 'middle'
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    o.append(f'<text x="{cx + lab_dx}" y="{cy + lab_dy}" font-size="9" font-weight="700" text-anchor="{anchor}" '
             f'fill="#7a0b0b">{ref}</text>')
    return '\n'.join(o)


def tables():
    rows = []
    for p in P:
        pins = ', '.join(f'{nm or "·"}&nbsp;{c}/{r}' for c, r, _, nm in p['pins'])
        rows.append(f'<tr><td><b>{p["ref"]}</b></td><td>{html.escape(p["kind"])}</td><td>{html.escape(p["value"])}</td>'
                    f'{art_cells(p["ref"])}<td>{pins}</td><td>{html.escape(p["note"])}</td></tr>')
    lrows = []
    for i, (net, a, b, note) in enumerate(L, 1):
        fa = VIRTUAL[a][1] if isinstance(a, str) else f'{a[0]}/{a[1]}'
        lrows.append(f'<tr><td><b>L{i}</b></td><td><span class="dot" style="background:{NET_COLOR[net]}"></span>'
                     f'{net}</td><td>{fa}</td><td>{b[0]}/{b[1]}</td><td>{html.escape(note)}</td></tr>')
    jrows = []
    for i, (net, lab, pin4c) in enumerate(J1, 1):
        jrows.append(f'<tr><td>J1.{i}</td><td>{lab}</td><td>{pin4c}</td></tr>')
    # Bauablauf je Stufe
    st = []
    for n, (title, test) in STAGES.items():
        parts = [p for p in P if p['stage'] == n]
        prt = ''.join(f'<tr><td><b>{p["ref"]}</b></td><td>{html.escape(p["value"])}</td>{art_cells(p["ref"])}<td>'
                      + ', '.join(f'{nm or "·"}&nbsp;{c}/{r}' for c, r, _, nm in p['pins'])
                      + f'</td><td>{html.escape(p["note"])}</td></tr>' for p in parts)
        sil = ''.join(f'<li><span class="dot" style="background:{NET_COLOR[net]}"></span>{net}: '
                      f'{a[0]}/{a[1]} → {b[0]}/{b[1]}</li>'
                      for (net, a, b), k in zip(S, SST) if k == n)
        lit = ''.join(f'<li><b>L{i}</b> <span class="dot" style="background:{NET_COLOR[net]}"></span>{net}: '
                      f'{VIRTUAL[a][1] if isinstance(a, str) else f"{a[0]}/{a[1]}"} → {b[0]}/{b[1]} '
                      f'<i>({html.escape(note)})</i></li>'
                      for i, ((net, a, b, note), k) in enumerate(zip(L, LST), 1) if k == n)
        st.append(f'<div class="stage"><h3>Stufe {n}: {html.escape(title)}</h3>'
                  f'<table><tr><th>Ref</th><th>Wert</th><th>Artikel-Nr. (Label)</th><th>So sieht es aus</th><th>Pins (Spalte/Zeile)</th><th>Hinweis</th></tr>{prt}</table>'
                  f'<div class="cols"><div><b>Silberdraht</b><ul>{sil or "<li>–</li>"}</ul></div>'
                  f'<div><b>Litze</b><ul>{lit or "<li>–</li>"}</ul></div></div>'
                  f'<p class="test">✔ Prüfen, bevor es weitergeht: {html.escape(test)}</p></div>')
    buy = ''.join(f'<tr><td class="art">{html.escape(nr)}</td><td>{q}</td><td>{html.escape(look)}</td>'
                  f'<td><b>{", ".join(refs)}</b></td><td>{len(refs) if nr != "BKL 10120978" else "31 Pins"}</td></tr>'
                  for nr, q, look, refs in BUY)
    buy += ''.join(f'<tr><td class="art">{html.escape(nr)}</td><td>{q}</td><td>{html.escape(look)}</td>'
                   f'<td><b>{", ".join(refs)}</b></td><td>1</td></tr>' for nr, q, look, refs in MODULES)
    mat = ''.join(f'<tr><td class="art">{html.escape(nr)}</td><td>{q}</td><td>{html.escape(look)}</td>'
                  f'<td>{html.escape(use)}</td></tr>' for nr, q, look, use in MATERIAL)
    return '\n'.join(rows), '\n'.join(lrows), '\n'.join(jrows), '\n'.join(st), buy, mat


def main():
    errs, hole_net = check()
    if errs:
        print('FEHLER im Layout:')
        for e in errs:
            print(' -', e)
        sys.exit(1)
    top = board_svg(False, hole_net)
    bot = board_svg(True, hole_net)
    prow, lrow, jrow, stg, buy, mat = tables()
    doc = f'''<!DOCTYPE html><html lang="de"><head><meta charset="utf-8">
<title>Kombi-Display – Lochraster-Platine</title>
<style>
body{{font-family:Inter,Helvetica,Arial,sans-serif;margin:24px;color:#1a1a1a;max-width:1200px}}
h1{{font-size:22px}} h2{{font-size:17px;margin-top:28px}}
.wrap{{overflow-x:auto}} table{{border-collapse:collapse;font-size:12.5px;margin:8px 0}}
td,th{{border:1px solid #ccc;padding:4px 7px;vertical-align:top;text-align:left}}
th{{background:#f1efe8}} .dot{{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:5px}}
.stage{{border:1px solid #ddd;border-radius:8px;padding:4px 14px;margin:12px 0}}
.cols{{display:flex;gap:30px;font-size:12.5px}} .cols ul{{margin:4px 0;padding-left:18px}}
.test{{background:#e8f6ec;border-left:4px solid #2a9d5c;padding:6px 10px;font-size:13px}}
td.art{{font-weight:700;background:#eaf2ff;white-space:nowrap}}
h3{{font-size:15px;margin:10px 0 4px}}
.note{{background:#fff6e0;border-left:4px solid #e0a100;padding:8px 12px;font-size:13px}}
</style></head><body>
<h1>Kombi-Display – Lochraster-Platine (Bestückungsplan)</h1>
<p>Raster 2,54 mm, {COLS} × {ROWS} Löcher (ca. {COLS * 2.54:.0f} × {ROWS * 2.54:.0f} mm) aus der H25PR160 schneiden.
Koordinaten immer <b>Spalte/Zeile</b>, Spalte 1 = Klemmenseite links, Zeile 1 = oben.
Das Skript hat geprüft: kein Loch gehört zu zwei Netzen, jedes Netz ist durchverbunden.</p>
<h2>1. Bestückungsseite (von oben)</h2>
<div class="wrap">{top}</div>
<p class="note">Stehende Bauteile: Kreis = Korpus, Strich = umgebogenes Bein. Bei D1/D2/D3 zeigt „K“ das Loch der Kathode (Ring).
Die Module (SN65HVD230, ADS1115) stecken <b>senkrecht</b> in ihren Buchsenleisten. Im Auto mit einem Tropfen Heißkleber sichern.</p>
<h2>2. Lötseite (von unten, gespiegelt!)</h2>
<p>Grau = Silberdraht (blank). Farbige Bögen L1…L20 = isolierte Litze. Litze darf Silberdraht kreuzen.
Die Spaltenzahlen oben und unten helfen beim Orientieren: Spalte 1 ist hier <b>rechts</b>.</p>
<div class="wrap">{bot}</div>
<h2>3. Bauablauf in 6 Stufen (je Stufe löten, dann prüfen)</h2>
{stg}
<h2>4. Alle Bauteile</h2>
<table><tr><th>Ref</th><th>Teil</th><th>Wert</th><th>Artikel-Nr. (Label)</th><th>So sieht es aus</th><th>Pins (Spalte/Zeile)</th><th>Hinweis</th></tr>{prow}</table>
<h2>5. Alle Litzen (Lötseite, isoliert)</h2>
<table><tr><th>Nr.</th><th>Netz</th><th>von</th><th>nach</th><th>wofür</th></tr>{lrow}</table>
<h2>6. Dupont-Kabel J1 → ESP32-P4 4C (40-Pin-Leiste)</h2>
<table><tr><th>J1</th><th>Signal</th><th>am 4C (Aufdruck = GPIO-Nummer)</th></tr>{jrow}</table>
<h2>7. Einkaufsliste (Artikel-Nr. → Bauteil)</h2>
<p>Artikel-Nr. von Reichelt, Module von Amazon.</p>
<table><tr><th>Artikel-Nr. (Label)</th><th>Menge</th><th>So sieht es aus</th><th>gehört zu</th><th>gebraucht</th></tr>{buy}</table>
<h3>Material und Zubehör</h3>
<table><tr><th>Artikel-Nr. (Label)</th><th>Menge</th><th>Was es ist</th><th>wofür</th></tr>{mat}</table>
</body></html>'''
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'platine_layout.html')
    with open(out, 'w') as f:
        f.write(doc)
    print('OK, keine Fehler.', len(P), 'Bauteile,', len(S), 'Silberdraht-Stücke,', len(L), 'Litzen →', out)


if __name__ == '__main__':
    main()
