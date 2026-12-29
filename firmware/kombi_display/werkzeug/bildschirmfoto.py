#!/usr/bin/env python3
"""Bildschirmfotos vom Kombi-Display ueber USB. Aufruf: bildschirmfoto.py <ordner> <schritt> ...
Schritt = Tastenfolge aus l r p h, danach wird fotografiert ("-" = nur Foto). Braucht pyserial, numpy, pillow."""
import sys, time, os, glob, serial, numpy as np
from PIL import Image
s = serial.Serial(); s.port = os.environ.get('PORT') or sorted(glob.glob('/dev/cu.usbmodem*') + glob.glob('/dev/ttyACM*'))[0]; s.baudrate = 921600; s.timeout = 1; s.dtr = s.rts = False; s.open(); time.sleep(3)  # Oeffnen startet das Display neu
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
N = 720 * 720 * 2
for i, k in enumerate(sys.argv[2:]):
    for c in k.strip('-'): s.write(c.encode()); time.sleep(.12)
    time.sleep(.5); s.write(b's'); b = b''; t = time.time()
    while time.time() - t < 25 and not (b'BILD' in b and len(b) >= b.index(b'BILD') + 8 + N): b += s.read(65536 if s.in_waiting > 65536 else max(1, s.in_waiting))
    j = b.find(b'BILD'); print(b[:max(j, 0)].decode('utf8', 'replace').strip()); a = b[j + 4:j + 4 + N]
    if j < 0 or len(a) < N: print('unvollstaendig', len(b)); continue
    a = np.frombuffer(a, '<u2').reshape(720, 720).astype(np.uint32)
    im = np.stack([(a >> 11) * 255 // 31, (a >> 5 & 63) * 255 // 63, (a & 31) * 255 // 31], -1).astype(np.uint8)
    Image.fromarray(im).save(f'{out}/{i:02d}_{k}.png')
