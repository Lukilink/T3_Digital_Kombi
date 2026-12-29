# T3 Digital Kombi

Rundes Digitaldisplay (4", 720 × 720) für das Kombiinstrument eines VW T3 mit Subaru EJ22. Es sitzt an der Stelle der rechten Rundanzeige und wird mit einem Drehknopf bedient.

| Retro | openpilot | Motor | Einstellungen |
|---|---|---|---|
| ![Retro](docs/bilder/seite_retro.png) | ![openpilot](docs/bilder/seite_openpilot_aktiv.png) | ![Motor](docs/bilder/seite_motor.png) | ![Einstellungen](docs/bilder/seite_einstellungen.png) |

Die Bilder sind Bildschirmfotos aus dem Gerät.

## Stand 29.12.2026

- Platine gebaut und am Tisch getestet, noch nicht im Auto.
- Fünf Menüseiten laufen auf dem Display. Die Werte sind **Demo-Werte**, nur die Bordspannung wird gemessen.
- CAN-Bus und Motorsteuergerät (SSM1) sind auf der Platine angeschlossen. Die Display-Firmware wertet sie noch nicht aus.

## Inhalt

| Ordner | Was |
|---|---|
| [docs/VERKABELUNG.md](docs/VERKABELUNG.md) | Klemmen, Stecker, Kabelfarben, USB-Regel |
| [docs/PLATINE.md](docs/PLATINE.md) | Schaltung, Bauteile, Aufbau, Messwerte |
| [docs/BEDIENUNG.md](docs/BEDIENUNG.md) | Seiten und Drehknopf |
| [firmware/kombi_display](firmware/kombi_display) | Display-Firmware (Arduino, ESP32-P4) |
| [firmware/platinen_test](firmware/platinen_test) | Testprogramm für die Platine |
| [hardware](hardware) | Lochraster-Plan und das Skript, das ihn erzeugt und prüft |
| [design](design) | Entwurf der Seiten, daraus entstehen die Grafikdaten |

## Hardware

- Waveshare **ESP32-P4-WIFI6-Touch-LCD-4C**, im Folgenden „4C“
- eigene Lochraster-Platine, 36 × 31 Löcher
- Drehgeber STEC12E08 mit Taster

## Aufspielen

Gebraucht werden `arduino-cli` und der Core `esp32:esp32` (getestet mit 4.0.0). USB-Kabel in die Buchse **„USB TO UART“**.
**Vorher die 5-V-Kabel J1.1 und J1.2 abziehen**, siehe [Verkabelung](docs/VERKABELUNG.md#usb-und-12-v).

```bash
arduino-cli core install esp32:esp32
```
```bash
./firmware/kombi_display/flashen.sh grafik
```

`grafik` schreibt auch die Grafikdaten und ist beim ersten Mal nötig. Danach reicht `flashen.sh` ohne Zusatz.
Das Aufspielen überschreibt die Werksfirmware. Wer sie behalten will, liest vorher den ganzen Flash aus.

## Fremdes Material

- `panel_init.h`: Startsequenz des Panels aus [waveshareteam/ESP32-P4-WIFI6-Touch-LCD-XC](https://github.com/waveshareteam/ESP32-P4-WIFI6-Touch-LCD-XC) (Apache-2.0)
- Schriften Inter, Michroma und Questrial (SIL Open Font License), als Bilddaten in `assets.bin`
