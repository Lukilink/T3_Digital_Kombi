# Firmware Kombi-Display

Fünf Seiten nach `design/design_erzeugen.py`, bedient mit dem Drehknopf. Stand 29.12.2026: **Vorführung**.
Alle Werte sind DEMO, nur die Bordspannung auf der Motorseite ist echt. CAN und SSM wertet die Firmware nicht aus, sie sendet nichts.

Bedienung: [docs/BEDIENUNG.md](../../docs/BEDIENUNG.md)

Gespeichert werden Helligkeit, Nacht, Warnschwelle und Ansicht. „Nacht automatisch“ dimmt bei Kl. 58. Warnschwelle und openpilot-Ansicht haben noch keine Wirkung.

- `./flashen.sh` übersetzt und spielt auf, `./flashen.sh grafik` schreibt auch `assets.bin`.
- `werkzeug/assets_erzeugen.py` baut `assets.bin` (Hintergründe, Schriften) mit Chrome aus dem Design.
- `werkzeug/bildschirmfoto.py` holt Bildschirmfotos über USB (921600 Baud) und kann den Knopf simulieren.
- Python-Pakete für die Werkzeuge: `numpy pillow pyserial`.
- Bildrate: Retro etwa 26, openpilot etwa 14 bis 16 Bilder/s.
