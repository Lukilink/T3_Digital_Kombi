#!/usr/bin/env python3
"""Erzeugt assets.bin (Hintergruende, Schriften, Symbole) aus design_erzeugen.py.
Rendern uebernimmt Google Chrome headless. Aufruf: python3 assets_erzeugen.py <ziel.bin> [arbeitsordner]"""
import sys, os, json, base64, struct, subprocess, tempfile, re, html
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', '..', 'design'))
import design_erzeugen as d
from design_erzeugen import el, f, pol, text, CREAM, RED, GREEN, INTER, DIAL, LABEL, NEEDLE
import math
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


def nodots(*a, **k):
    return ''


def demo_tag(y=656):
    return text(360, y, 'DEMO', 11, INTER, NEEDLE, 700, ls='2px', op='0.8')


def bg_retro(p):
    g = [el('rect', {'x': '0', 'y': '0', 'width': '720', 'height': '720', 'fill': f'url(#{p}dial)'})]
    g += [d.comb(1.35, 2.0, True, GREEN), el('path', {'d': d.sector(34, 342, d.rpm_ang(2.0), d.rpm_ang(4.0)), 'fill': GREEN}),
          d.comb(4.0, 4.85, False, GREEN), d.comb(5.55, 6.0, True, RED, n=16),
          el('path', {'d': d.sector(34, 342, d.rpm_ang(6.0), d.rpm_ang(7.0)), 'fill': RED})]
    xl, yl = pol(360, 206); xr, yr = pol(360, -26)
    g.append(el('path', {'d': f'M{f(xl)},{f(yl)} L250,520 L300,548 L420,548 L470,520 L{f(xr)},{f(yr)} A360,360 0 0 1 {f(xl)},{f(yl)} Z',
                         'fill': '#121313', 'stroke': '#2e2f2f', 'stroke-width': '2'}))
    for i in range(29):
        a = d.rpm_ang(i / 4)
        r0, w0, w1 = (290, 9, 13) if i % 4 == 0 else (300, 4.5, 5.5) if i % 2 == 0 else (306, 3, 3.5)
        t = math.radians(a); nx, ny = -math.sin(t), -math.cos(t)
        x0, y0 = pol(r0, a); x1, y1 = pol(334, a)
        pts = [(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2), (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)]
        g.append(el('path', {'d': 'M' + ' L'.join(f'{f(x)},{f(y)}' for x, y in pts) + ' Z', 'fill': CREAM}))
    for n in range(8):
        x, y = pol(250, d.rpm_ang(n)); g.append(text(x, y, str(n), 46, DIAL, CREAM))
    g.append(text(360, 462, '1/min x1000', 31, LABEL, CREAM))
    for lo, hi, red in ((251, 213, 4), (289, 327, 0)):
        for k in range(5):
            a = lo + (hi - lo) * k / 4
            x0, y0 = pol(316, a); x1, y1 = pol(338, a)
            g.append(el('line', {'x1': f(x0), 'y1': f(y0), 'x2': f(x1), 'y2': f(y1), 'stroke': RED if k == red else CREAM, 'stroke-width': '5' if k in (0, 4) else '3'}))
    g += [d.icon_coolant(236, 585, 1.05), d.icon_fuel(484, 585, 1.05), text(360, 600, '2,2', 20, DIAL, CREAM),
          text(360, 628, 'EJ22', 16, DIAL, CREAM, ls='2px', op='0.8'), demo_tag()]
    return d.wrap(p, ''.join(g))


def bg_op(p):
    g = [el('rect', {'x': '0', 'y': '0', 'width': '720', 'height': '720', 'fill': f'url(#{p}sky)'}),
         text(360, 70, 'U/MIN', 11, INTER, CREAM, 600, ls='1.5px', op='0.6'),
         el('rect', {'x': '168', 'y': '108', 'width': '104', 'height': '108', 'rx': '26', 'fill': '#000', 'opacity': '0.62'}),
         el('rect', {'x': '168', 'y': '108', 'width': '104', 'height': '108', 'rx': '26', 'fill': 'none', 'stroke': '#ffffff', 'stroke-opacity': '0.25', 'stroke-width': '3'}),
         text(220, 136, 'MAX', 18, INTER, '#a6a6a6', 600), text(360, 198, 'km/h', 24, INTER, '#ffffff', 500, op='0.66')]
    return d.wrap(p, ''.join(g))


def bg_motor(p):
    b = []
    for i, l in enumerate(('Last', 'Drosselklappe', 'Kühlmittel', 'Bordspannung', 'Tempo EJ22', 'Tempo CAN')):
        x, y = 148 if i % 2 == 0 else 372, 140 + (i // 2) * 140
        b.append(d.tile(x, y, 200, 122, l, '', '', 0 if i < 4 else None))
    b.append(el('rect', {'x': '148', 'y': '556', 'width': '424', 'height': '62', 'rx': '20', 'fill': '#1f8b3b', 'fill-opacity': '0.18', 'stroke': '#1f8b3b', 'stroke-width': '1.5'}))
    b += [text(170, 587, 'Fehlercodes', 18, INTER, CREAM, 500, anchor='start'), text(550, 587, 'keine', 20, INTER, '#7fe0a0', 700, anchor='end'), demo_tag(646)]
    return d.menu_frame(p, 'MOTOR', 2, ''.join(b))


def whole(fn):
    return lambda p: fn(p).replace('</g></svg>', demo_tag(650) + '</g></svg>')


d.page_dots = nodots
BGS = [('retro', bg_retro), ('op', bg_op), ('opmenu', whole(d.op_menu)), ('motor', bg_motor), ('retrofit', whole(d.retrofit_menu)),
       ('settings', lambda p: d.menu_frame(p, 'EINSTELLUNGEN', 4, ''))]
BASE = ''.join(chr(c) for c in range(32, 127)) + 'äöüÄÖÜß°·›–'
NUM = '0123456789,.-° –'
FONTS = [('i14', 'Inter', 14, 400, BASE), ('i15', 'Inter', 15, 600, BASE), ('i16', 'Inter', 16, 700, BASE), ('i18', 'Inter', 18, 500, BASE),
         ('i20', 'Inter', 20, 500, BASE), ('i21', 'Inter', 21, 700, BASE), ('i24', 'Inter', 24, 600, BASE), ('i34', 'Inter', 34, 700, BASE),
         ('i38', 'Inter', 38, 700, NUM), ('i44', 'Inter', 44, 700, NUM), ('i92', 'Inter', 92, 700, NUM)]


def svg(body, w, h, p='q'):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{d.defs(p)}{body}</svg>'


# T3 mit Breite 200 px, Bezugspunkt (Bodenmitte) bei 150/230
SPR = [('t3', svg(d.t3_rear(150, 230, 200, 'normal', 'q'), 300, 260), 300, 260), ('t3close', svg(d.t3_rear(150, 230, 200, 'closing', 'q'), 300, 260), 300, 260),
       ('t3brake', svg(d.t3_rear(150, 230, 200, 'brake', 'q'), 300, 260), 300, 260),
       ('wheel', svg(d.icon_wheel(30, 30, 22, '#ffffff', 5.5), 60, 60), 60, 60), ('wheelS', svg(d.icon_wheel(12, 12, 9, '#9fb3c3', 2.5), 24, 24), 24, 24),
       ('coolant', svg(d.icon_coolant(20, 22, 0.75), 40, 40), 40, 40), ('fuel', svg(d.icon_fuel(20, 20, 0.75), 40, 40), 40, 40)]


def chrome(*a):
    return subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--force-device-scale-factor=1',
                           '--user-data-dir=' + os.path.join(W, 'prof'), '--virtual-time-budget=15000', *a], capture_output=True, text=True, timeout=100)


W = sys.argv[2] if len(sys.argv) > 2 else tempfile.mkdtemp()
os.makedirs(W, exist_ok=True)
head = f'<!doctype html><meta charset=utf-8><link rel="stylesheet" href="{d.FONT_LINK}"><style>body{{margin:0;background:#000}}svg{{display:block}}</style>'
p1 = os.path.join(W, 'bg.html'); open(p1, 'w').write(head + ''.join(fn(f'b{i}') for i, (_, fn) in enumerate(BGS)))
png = os.path.join(W, 'bg.png'); chrome(f'--screenshot={png}', f'--window-size=720,{720 * len(BGS) + 200}', 'file://' + p1)
js = '''<pre id=o></pre><script>
const F=%s,S=%s;
const b64=u=>{let s='';for(let i=0;i<u.length;i+=8192)s+=String.fromCharCode.apply(null,u.subarray(i,i+8192));return btoa(s)};
(async()=>{const R={ok:{},fonts:{},spr:{}};
for(const [n,fam,sz,w,ch] of F){const css=w+' '+sz+'px '+fam;await document.fonts.load(css,'Aä0');R.ok[n]=document.fonts.check(css);const G=[];
 for(const c of ch){const k=document.createElement('canvas'),x=k.getContext('2d',{willReadFrequently:true});x.font=css;const adv=x.measureText(c).width;
  k.width=Math.ceil(adv)+6;k.height=Math.ceil(sz*1.5);x.font=css;x.textBaseline='middle';x.fillStyle='#fff';x.fillText(c,3,k.height/2);
  const p=x.getImageData(0,0,k.width,k.height).data,a=new Uint8Array(k.width*k.height);for(let i=0;i<a.length;i++)a[i]=p[i*4+3];
  G.push([c.codePointAt(0),k.width,k.height,adv,b64(a)])}R.fonts[n]=G}
for(const [n,v,w,h] of S){const im=new Image();im.src='data:image/svg+xml;base64,'+btoa(unescape(encodeURIComponent(v)));await im.decode();
 const k=document.createElement('canvas');k.width=w;k.height=h;const x=k.getContext('2d');x.drawImage(im,0,0);R.spr[n]=[w,h,b64(new Uint8Array(x.getImageData(0,0,w,h).data.buffer))]}
document.getElementById('o').textContent='@@'+JSON.stringify(R)+'@@';})();</script>''' % (json.dumps(FONTS), json.dumps(SPR).replace('</', '<\\/'))
p2 = os.path.join(W, 'fonts.html'); open(p2, 'w').write(head + js)
dom = chrome('--dump-dom', 'file://' + p2).stdout
R = json.loads(html.unescape(re.search(r'@@(\{.*\})@@', dom, re.S).group(1)))
assert all(R['ok'].values()), R['ok']

BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
def rgb565(a, dither=True):
    a = a.astype(np.float32); h, w = a.shape[:2]
    t = np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w] if dither else 0.5
    q = lambda c, n: np.clip(np.floor(c / 255 * n + t), 0, n).astype(np.uint16)
    return (q(a[..., 0], 31) << 11 | q(a[..., 1], 63) << 5 | q(a[..., 2], 31)).astype('<u2')

items = []
im = np.asarray(Image.open(png).convert('RGB'))
for i, (n, _) in enumerate(BGS):
    items.append((n, 1, 720, 720, rgb565(im[i * 720:(i + 1) * 720, :720]).tobytes()))
for n, (w, h, b) in R['spr'].items():
    a = np.frombuffer(base64.b64decode(b), np.uint8).reshape(h, w, 4)
    items.append((n, 2, w, h, rgb565(a[..., :3], False).tobytes() + a[..., 3].tobytes()))
for n, gl in R['fonts'].items():
    tab, blob = b'', b''
    for cp, w, h, adv, b in gl:
        tab += struct.pack('<IHHfI', cp, w, h, adv, 16 * len(gl) + len(blob)); blob += base64.b64decode(b)
    items.append((n, 3, len(gl), gl[0][2], tab + blob))
off = (16 + 32 * len(items) + 63) & ~63
hdr = struct.pack('<4sIII', b'T3AS', len(items), 0, 0); body = b''
for n, k, w, h, data in items:
    hdr += struct.pack('<16sHHHHII', n.encode(), k, w, h, 0, off + len(body), len(data)); body += data + b'\0' * (-len(data) % 64)
out = bytearray(hdr.ljust(off, b'\0') + body); struct.pack_into('<I', out, 8, len(out))
open(sys.argv[1], 'wb').write(out)
print('ok', len(items), 'Teile', len(out), 'Bytes', W)
