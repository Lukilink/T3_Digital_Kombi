#!/usr/bin/env python3
"""Erzeugt die Design-Entwuerfe fuer das T3 Kombi-Display (720x720, rund).
Ausgabe: SVG-Strings je Bildschirm -> .dc.html (Canvas) + eine lokale HTML-Galerie."""
import math, json, sys, os, datetime

CX = CY = 360
CREAM = '#ecebe4'
NEEDLE = '#d9cd9a'
GREEN = '#1f8b3b'
RED = '#ff4b24'
INTER = "'Inter', sans-serif"
DIAL = "'Michroma', sans-serif"
LABEL = "'Questrial', sans-serif"
OP_ENGAGED = '#178644'
OP_DISENGAGED = '#173349'
OP_WARNING = '#DA6F25'
OP_CRITICAL = '#C92231'

CSS_ATTRS = {'stroke-width', 'stroke-linecap', 'stroke-linejoin', 'stroke-opacity', 'fill-opacity',
             'font-family', 'font-size', 'font-weight', 'text-anchor', 'dominant-baseline',
             'letter-spacing', 'stop-color', 'stop-opacity', 'opacity', 'clip-path', 'fill-rule',
             'stroke-dasharray', 'filter', 'mix-blend-mode'}


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def el(tag, attrs=None, *children):
    attrs = dict(attrs or {})
    style = []
    out = []
    for k, v in attrs.items():
        if v is None:
            continue
        if k in CSS_ATTRS:
            style.append(f'{k}: {v}')
        else:
            out.append(f'{k}="{v}"')
    if style:
        out.append('style="' + '; '.join(style) + '"')
    a = (' ' + ' '.join(out)) if out else ''
    inner = ''.join(children)
    return f'<{tag}{a}>{inner}</{tag}>'


def pol(r, deg):
    t = math.radians(deg)
    return CX + r * math.cos(t), CY - r * math.sin(t)


def f(v):
    return f'{v:.1f}'


def sector(r0, r1, a0, a1):
    """Kreisringsektor von Winkel a0 nach a1 (mathematisch, Grad)."""
    x0, y0 = pol(r1, a0); x1, y1 = pol(r1, a1)
    x2, y2 = pol(r0, a1); x3, y3 = pol(r0, a0)
    large = 1 if abs(a1 - a0) > 180 else 0
    sweep_outer = 1 if a1 < a0 else 0
    sweep_inner = 1 - sweep_outer
    return (f'M{f(x0)},{f(y0)} A{r1},{r1} 0 {large} {sweep_outer} {f(x1)},{f(y1)} '
            f'L{f(x2)},{f(y2)} A{r0},{r0} 0 {large} {sweep_inner} {f(x3)},{f(y3)} Z')


def arc(r, a0, a1):
    x0, y0 = pol(r, a0); x1, y1 = pol(r, a1)
    large = 1 if abs(a1 - a0) > 180 else 0
    sweep = 1 if a1 < a0 else 0
    return f'M{f(x0)},{f(y0)} A{r},{r} 0 {large} {sweep} {f(x1)},{f(y1)}'


def text(x, y, s, size, fam=INTER, fill=CREAM, weight=None, anchor='middle', ls=None, op=None):
    return el('text', {'x': f(x), 'y': f(y), 'fill': fill, 'font-family': fam, 'font-size': f'{size}px',
                       'font-weight': weight, 'text-anchor': anchor, 'letter-spacing': ls,
                       'dominant-baseline': 'central', 'opacity': op}, esc(s))


# ------------------------------------------------------------------ Icons
def icon_coolant(x, y, s=1.0, col=CREAM):
    g = []
    g.append(el('rect', {'x': f(x - 3 * s), 'y': f(y - 22 * s), 'width': f(6 * s), 'height': f(22 * s), 'rx': f(3 * s), 'fill': col}))
    for i, yy in enumerate([-18, -12, -6]):
        g.append(el('rect', {'x': f(x + 4 * s), 'y': f(y + yy * s), 'width': f(7 * s), 'height': f(2.4 * s), 'fill': col}))
    for k in (6, 12):
        d = f'M{f(x - 16 * s)},{f(y + k * s)} q{f(4 * s)},{f(-4 * s)} {f(8 * s)},0 t{f(8 * s)},0 t{f(8 * s)},0 t{f(8 * s)},0'
        g.append(el('path', {'d': d, 'fill': 'none', 'stroke': col, 'stroke-width': f(2.4 * s), 'stroke-linecap': 'round'}))
    return ''.join(g)


def icon_fuel(x, y, s=1.0, col=CREAM):
    g = []
    g.append(el('rect', {'x': f(x - 12 * s), 'y': f(y - 16 * s), 'width': f(17 * s), 'height': f(30 * s), 'rx': f(2 * s), 'fill': col}))
    g.append(el('rect', {'x': f(x - 9 * s), 'y': f(y - 13 * s), 'width': f(11 * s), 'height': f(8 * s), 'fill': '#151616'}))
    d = f'M{f(x + 5 * s)},{f(y - 8 * s)} l{f(6 * s)},{f(4 * s)} l0,{f(14 * s)} q0,{f(4 * s)} {f(3 * s)},{f(4 * s)} q{f(3 * s)},0 {f(3 * s)},{f(-4 * s)} l0,{f(-18 * s)} l{f(-4 * s)},{f(-5 * s)}'
    g.append(el('path', {'d': d, 'fill': 'none', 'stroke': col, 'stroke-width': f(2.4 * s), 'stroke-linecap': 'round', 'stroke-linejoin': 'round'}))
    return ''.join(g)


def icon_wheel(x, y, r=22, col='#ffffff', w=5):
    g = [el('circle', {'cx': f(x), 'cy': f(y), 'r': f(r), 'fill': 'none', 'stroke': col, 'stroke-width': f(w)})]
    g.append(el('circle', {'cx': f(x), 'cy': f(y), 'r': f(r * 0.28), 'fill': col}))
    for a in (180, 0, 270):
        x1, y1 = x + r * 0.25 * math.cos(math.radians(a)), y - r * 0.25 * math.sin(math.radians(a))
        x2, y2 = x + r * math.cos(math.radians(a)), y - r * math.sin(math.radians(a))
        g.append(el('line', {'x1': f(x1), 'y1': f(y1), 'x2': f(x2), 'y2': f(y2), 'stroke': col, 'stroke-width': f(w), 'stroke-linecap': 'round'}))
    return ''.join(g)


# ------------------------------------------------------------------ T3 (Heckansicht, eigene Zeichnung)
def t3_rear(cx, ground, width, state='normal', pid='a'):
    s = width / 100.0
    ox, oy = cx - 50 * s, ground - 100 * s
    P = lambda x, y: f'{f(ox + x * s)},{f(oy + y * s)}'
    brake = state == 'brake'
    outline = {'normal': 'none', 'closing': OP_WARNING, 'brake': '#ff3b30'}[state]
    g = []
    # Bodenschatten / openpilot-Glow
    glow = '#ff3b30' if brake else ('#dac925' if state != 'normal' else '#000000')
    g.append(el('ellipse', {'cx': f(cx), 'cy': f(ground + 2 * s), 'rx': f(62 * s), 'ry': f(9 * s), 'fill': glow,
                            'opacity': '0.55' if state != 'normal' else '0.6'}))
    if brake:
        g.append(el('circle', {'cx': f(ox + 10 * s), 'cy': f(oy + 63 * s), 'r': f(26 * s), 'fill': f'url(#{pid}brk)'}))
        g.append(el('circle', {'cx': f(ox + 90 * s), 'cy': f(oy + 63 * s), 'r': f(26 * s), 'fill': f'url(#{pid}brk)'}))
    # Raeder
    for wx in (10, 74):
        g.append(el('rect', {'x': f(ox + wx * s), 'y': f(oy + 90 * s), 'width': f(16 * s), 'height': f(10 * s), 'rx': f(2 * s), 'fill': '#0a0a0a'}))
    body = f'M{P(5, 92)} L{P(5, 20)} Q{P(5, 5)} {P(19, 4)} L{P(81, 4)} Q{P(95, 5)} {P(95, 20)} L{P(95, 92)} Z'
    g.append(el('path', {'d': body, 'fill': '#ebe6d8', 'stroke': outline, 'stroke-width': f(max(2.0, 3 * s))}))
    # untere Zweifarb-Lackierung
    g.append(el('path', {'d': f'M{P(5, 50)} L{P(95, 50)} L{P(95, 92)} L{P(5, 92)} Z', 'fill': '#a8946a'}))
    g.append(el('rect', {'x': f(ox + 5 * s), 'y': f(oy + 48.5 * s), 'width': f(90 * s), 'height': f(2 * s), 'fill': '#7d6c4c'}))
    # Heckscheibe
    g.append(el('rect', {'x': f(ox + 13 * s), 'y': f(oy + 12 * s), 'width': f(74 * s), 'height': f(30 * s), 'rx': f(4 * s), 'fill': '#18212b'}))
    g.append(el('path', {'d': f'M{P(18, 39)} L{P(40, 15)} L{P(50, 15)} L{P(28, 39)} Z', 'fill': '#ffffff', 'opacity': '0.08'}))
    # Ruecklichter (hoch, T3-typisch)
    tl = '#ff3b30' if brake else '#8a1f1a'
    for tx in (6.5, 86.5):
        g.append(el('rect', {'x': f(ox + tx * s), 'y': f(oy + 52 * s), 'width': f(7 * s), 'height': f(26 * s), 'rx': f(1.2 * s), 'fill': tl}))
        g.append(el('rect', {'x': f(ox + tx * s), 'y': f(oy + 72 * s), 'width': f(7 * s), 'height': f(6 * s), 'fill': '#e9a23b' if not brake else '#ff8a6a'}))
    # Griff, Kennzeichen, Stossstange
    g.append(el('rect', {'x': f(ox + 43 * s), 'y': f(oy + 55 * s), 'width': f(14 * s), 'height': f(3 * s), 'rx': f(1 * s), 'fill': '#3a3328'}))
    g.append(el('rect', {'x': f(ox + 35 * s), 'y': f(oy + 68 * s), 'width': f(30 * s), 'height': f(10 * s), 'rx': f(1 * s), 'fill': '#f2f2ee', 'stroke': '#222', 'stroke-width': f(0.8 * s)}))
    g.append(el('rect', {'x': f(ox + 2 * s), 'y': f(oy + 84 * s), 'width': f(96 * s), 'height': f(8 * s), 'rx': f(2 * s), 'fill': '#16171a'}))
    return ''.join(g)


def chevron(cx, cy, sz, fill='#c92231', glow='#dac925', op=0.9):
    g = []
    gd = f'M{f(cx)},{f(cy - sz * 1.2)} L{f(cx + sz * 1.55)},{f(cy + sz * 0.95)} L{f(cx - sz * 1.55)},{f(cy + sz * 0.95)} Z'
    g.append(el('path', {'d': gd, 'fill': glow}))
    d = f'M{f(cx)},{f(cy - sz * 0.9)} L{f(cx + sz * 1.2)},{f(cy + sz * 0.8)} L{f(cx - sz * 1.2)},{f(cy + sz * 0.8)} Z'
    g.append(el('path', {'d': d, 'fill': fill, 'opacity': op}))
    return ''.join(g)


# ------------------------------------------------------------------ Gemeinsame Teile
def defs(pid, extra=''):
    return el('defs', {},
              el('clipPath', {'id': f'{pid}clip'}, el('circle', {'cx': '360', 'cy': '360', 'r': '360'})),
              el('radialGradient', {'id': f'{pid}dial', 'cx': '0.5', 'cy': '0.45', 'r': '0.6'},
                 el('stop', {'offset': '0', 'stop-color': '#2a2b2b'}),
                 el('stop', {'offset': '1', 'stop-color': '#141515'})),
              el('radialGradient', {'id': f'{pid}brk', 'cx': '0.5', 'cy': '0.5', 'r': '0.5'},
                 el('stop', {'offset': '0', 'stop-color': '#ff3b30', 'stop-opacity': '0.75'}),
                 el('stop', {'offset': '1', 'stop-color': '#ff3b30', 'stop-opacity': '0'})),
              el('linearGradient', {'id': f'{pid}sky', 'x1': '0', 'y1': '0', 'x2': '0', 'y2': '1'},
                 el('stop', {'offset': '0', 'stop-color': '#0b1016'}),
                 el('stop', {'offset': '0.35', 'stop-color': '#1a232e'}),
                 el('stop', {'offset': '0.35', 'stop-color': '#15181c'}),
                 el('stop', {'offset': '1', 'stop-color': '#0c0d0f'})),
              el('linearGradient', {'id': f'{pid}path', 'x1': '0', 'y1': '1', 'x2': '0', 'y2': '0'},
                 el('stop', {'offset': '0', 'stop-color': 'hsl(148, 94%, 51%)', 'stop-opacity': '0.55'}),
                 el('stop', {'offset': '0.5', 'stop-color': 'hsl(112, 100%, 68%)', 'stop-opacity': '0.4'}),
                 el('stop', {'offset': '1', 'stop-color': 'hsl(112, 100%, 68%)', 'stop-opacity': '0'})),
              el('linearGradient', {'id': f'{pid}pathw', 'x1': '0', 'y1': '1', 'x2': '0', 'y2': '0'},
                 el('stop', {'offset': '0', 'stop-color': '#ffffff', 'stop-opacity': '0.35'}),
                 el('stop', {'offset': '1', 'stop-color': '#ffffff', 'stop-opacity': '0'})),
              extra)


def page_dots(active, y=682):
    g = []
    n = 5
    xs = [CX + (i - (n - 1) / 2) * 20 for i in range(n)]
    for i, x in enumerate(xs):
        if i == active:
            g.append(el('rect', {'x': f(x - 9), 'y': f(y - 4), 'width': '18', 'height': '8', 'rx': '4', 'fill': CREAM}))
        else:
            g.append(el('circle', {'cx': f(x), 'cy': f(y), 'r': '3.5', 'fill': CREAM, 'opacity': '0.35'}))
    return ''.join(g)


def wrap(pid, body, extra_defs=''):
    return el('svg', {'xmlns': 'http://www.w3.org/2000/svg', 'width': '720', 'height': '720', 'viewBox': '0 0 720 720',
                      'role': 'img', 'aria-label': 'Entwurf Kombi-Display'},
              defs(pid, extra_defs),
              el('g', {'clip-path': f'url(#{pid}clip)'}, body))


# ------------------------------------------------------------------ 1 Retro
RPM_A0, RPM_SPAN, RPM_MAX = 195.0, 210.0, 7.0


def rpm_ang(v):
    return RPM_A0 - v * RPM_SPAN / RPM_MAX


def comb(v0, v1, toward_solid_at_end, color, n=24, r0=34, r1=342):
    g = []
    pitch = (v1 - v0) / n
    for i in range(n):
        t = (i + 0.5) / n
        if not toward_solid_at_end:
            t = 1 - t
        w = pitch * (0.08 + 0.92 * t ** 1.15)
        c = v0 + (i + 0.5) * pitch
        g.append(el('path', {'d': sector(r0, r1, rpm_ang(c - w / 2), rpm_ang(c + w / 2)), 'fill': color}))
    return ''.join(g)


def retro(pid, rpm=2.4, temp=0.55, fuel=0.62, op_badge=True):
    g = [el('rect', {'x': '0', 'y': '0', 'width': '720', 'height': '720', 'fill': f'url(#{pid}dial)'})]
    # gruener Sparbereich mit Kamm-Verlauf, roter Bereich
    g.append(comb(1.35, 2.0, True, GREEN))
    g.append(el('path', {'d': sector(34, 342, rpm_ang(2.0), rpm_ang(4.0)), 'fill': GREEN}))
    g.append(comb(4.0, 4.85, False, GREEN))
    g.append(comb(5.55, 6.0, True, RED, n=16))
    g.append(el('path', {'d': sector(34, 342, rpm_ang(6.0), rpm_ang(7.0)), 'fill': RED}))
    # Kinn (unterer Bereich mit Temperatur und Tank)
    xl, yl = pol(360, 206); xr, yr = pol(360, -26)
    chin = (f'M{f(xl)},{f(yl)} L250,520 L300,548 L420,548 L470,520 L{f(xr)},{f(yr)} '
            f'A360,360 0 0 1 {f(xl)},{f(yl)} Z')
    g.append(el('path', {'d': chin, 'fill': '#121313', 'stroke': '#2e2f2f', 'stroke-width': '2'}))
    # Skalenstriche Drehzahl
    for i in range(0, int(RPM_MAX * 4) + 1):
        v = i / 4
        a = rpm_ang(v)
        if i % 4 == 0:
            r0, w0, w1 = 290, 9, 13
        elif i % 2 == 0:
            r0, w0, w1 = 300, 4.5, 5.5
        else:
            r0, w0, w1 = 306, 3, 3.5
        r1 = 334
        t = math.radians(a)
        nx, ny = -math.sin(t), -math.cos(t)
        x0, y0 = pol(r0, a); x1, y1 = pol(r1, a)
        pts = [(x0 + nx * w0 / 2, y0 + ny * w0 / 2), (x1 + nx * w1 / 2, y1 + ny * w1 / 2),
               (x1 - nx * w1 / 2, y1 - ny * w1 / 2), (x0 - nx * w0 / 2, y0 - ny * w0 / 2)]
        g.append(el('path', {'d': 'M' + ' L'.join(f'{f(px)},{f(py)}' for px, py in pts) + ' Z', 'fill': CREAM}))
    for n in range(0, 8):
        x, y = pol(250, rpm_ang(n))
        g.append(text(x, y, str(n), 46, DIAL, CREAM))
    g.append(text(360, 462, '1/min x1000', 31, LABEL, CREAM))
    # Temperatur links (kalt unten 250 deg, heiss oben 212 deg)
    t_cold, t_hot = 251, 213
    for k in range(5):
        a = t_cold + (t_hot - t_cold) * k / 4
        x0, y0 = pol(316, a); x1, y1 = pol(338, a)
        g.append(el('line', {'x1': f(x0), 'y1': f(y0), 'x2': f(x1), 'y2': f(y1), 'stroke': RED if k == 4 else CREAM,
                             'stroke-width': '5' if k in (0, 4) else '3'}))
    ta = t_cold + (t_hot - t_cold) * temp
    x0, y0 = pol(284, ta); x1, y1 = pol(336, ta)
    g.append(el('line', {'x1': f(x0), 'y1': f(y0), 'x2': f(x1), 'y2': f(y1), 'stroke': NEEDLE, 'stroke-width': '10', 'stroke-linecap': 'round'}))
    g.append(icon_coolant(236, 585, 1.05))
    g.append(text(236, 632, f'{int(60 + temp * 60)}°', 24, INTER, CREAM, 600))
    g.append(el('circle', {'cx': '178', 'cy': '622', 'r': '7', 'fill': '#4a1212', 'stroke': '#000', 'stroke-width': '1'}))
    # Tank rechts (leer unten 289 deg, voll oben 327 deg)
    f_empty, f_full = 289, 327
    for k in range(5):
        a = f_empty + (f_full - f_empty) * k / 4
        x0, y0 = pol(316, a); x1, y1 = pol(338, a)
        g.append(el('line', {'x1': f(x0), 'y1': f(y0), 'x2': f(x1), 'y2': f(y1), 'stroke': RED if k == 0 else CREAM,
                             'stroke-width': '5' if k in (0, 4) else '3'}))
    fa = f_empty + (f_full - f_empty) * fuel
    x0, y0 = pol(284, fa); x1, y1 = pol(336, fa)
    g.append(el('line', {'x1': f(x0), 'y1': f(y0), 'x2': f(x1), 'y2': f(y1), 'stroke': NEEDLE, 'stroke-width': '10', 'stroke-linecap': 'round'}))
    g.append(icon_fuel(484, 585, 1.05))
    g.append(text(484, 632, f'{int(fuel * 70)} L', 24, INTER, CREAM, 600))
    # Mitte unten
    g.append(text(360, 600, '2,2', 20, DIAL, CREAM))
    g.append(text(360, 628, 'EJ22', 16, DIAL, CREAM, ls='2px', op='0.8'))
    # openpilot-Status (modernes Element)
    if op_badge:
        g.append(el('rect', {'x': '284', 'y': '398', 'width': '152', 'height': '36', 'rx': '18', 'fill': '#000000', 'opacity': '0.55',
                             'stroke': OP_DISENGAGED, 'stroke-width': '2'}))
        g.append(icon_wheel(306, 416, 9, '#9fb3c3', 2.5))
        g.append(text(374, 416, 'openpilot bereit', 15, INTER, '#c9d3dc', 600))
    # Nadel
    a = rpm_ang(rpm)
    t = math.radians(a)
    nx, ny = -math.sin(t), -math.cos(t)
    tipx, tipy = pol(322, a); tlx, tly = pol(-38, a)
    pts = [(tipx + nx * 1.6, tipy + ny * 1.6), (tlx + nx * 6.5, tly + ny * 6.5), (tlx - nx * 6.5, tly - ny * 6.5), (tipx - nx * 1.6, tipy - ny * 1.6)]
    g.append(el('path', {'d': 'M' + ' L'.join(f'{f(px + 3)},{f(py + 5)}' for px, py in pts) + ' Z', 'fill': '#000', 'opacity': '0.35'}))
    g.append(el('path', {'d': 'M' + ' L'.join(f'{f(px)},{f(py)}' for px, py in pts) + ' Z', 'fill': NEEDLE, 'stroke': '#b4a874', 'stroke-width': '1'}))
    g.append(el('circle', {'cx': '360', 'cy': '360', 'r': '27', 'fill': '#0d0e0e', 'stroke': '#2c2d2d', 'stroke-width': '2'}))
    g.append(page_dots(0))
    return wrap(pid, ''.join(g))


# ------------------------------------------------------------------ openpilot HUD
FOC, CAMH, CAMD, HOR = 600.0, 3.0, 6.0, 250.0


def proj(x, y):
    z = x + CAMD
    return CX + FOC * y / z, HOR + FOC * CAMH / z


def curve(x):
    return 0.0019 * x * x


def strip(y_off, half_w, x0=-2.5, x1=90, n=40, center=False):
    left, right = [], []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * (i / n) ** 1.4
        yc = curve(x) + y_off
        left.append(proj(x, yc - half_w)); right.append(proj(x, yc + half_w))
    pts = left + right[::-1]
    return 'M' + ' L'.join(f'{f(px)},{f(py)}' for px, py in pts) + ' Z'


def rim_gauge(a_lo, a_hi, frac, red_from=None, red_side_hi=True, r=331):
    """Bogen am Rand: a_lo = Wert 0, a_hi = Wert 1."""
    g = [el('path', {'d': arc(r, a_lo, a_hi), 'fill': 'none', 'stroke': '#ffffff', 'stroke-opacity': '0.13', 'stroke-width': '10', 'stroke-linecap': 'round'})]
    if red_from is not None:
        if red_side_hi:
            ra0 = a_lo + (a_hi - a_lo) * red_from; ra1 = a_hi
        else:
            ra0 = a_lo; ra1 = a_lo + (a_hi - a_lo) * red_from
        g.append(el('path', {'d': arc(r, ra0, ra1), 'fill': 'none', 'stroke': RED, 'stroke-opacity': '0.55', 'stroke-width': '10'}))
    av = a_lo + (a_hi - a_lo) * frac
    g.append(el('path', {'d': arc(r, a_lo, av), 'fill': 'none', 'stroke': NEEDLE, 'stroke-width': '10', 'stroke-linecap': 'round'}))
    x0, y0 = pol(r - 14, av); x1, y1 = pol(r + 9, av)
    g.append(el('line', {'x1': f(x0), 'y1': f(y0), 'x2': f(x1), 'y2': f(y1), 'stroke': '#ffffff', 'stroke-width': '4', 'stroke-linecap': 'round'}))
    return ''.join(g)


def op_hud(pid, state='engaged', speed=72, setspeed=80, rpm=2.4, temp=0.55, fuel=0.62,
           lead_x=26.0, lead_state='normal', alert=None):
    border = {'engaged': OP_ENGAGED, 'warning': OP_WARNING, 'critical': OP_CRITICAL}[state]
    g = [el('rect', {'x': '0', 'y': '0', 'width': '720', 'height': '720', 'fill': f'url(#{pid}sky)'})]
    # Strassenflaeche
    g.append(el('path', {'d': strip(-1.5, 4.8), 'fill': '#1e2228'}))
    # Strassenraender (rot, wie openpilot road edges)
    g.append(el('path', {'d': strip(-6.3, 0.06), 'fill': '#ff2d2d', 'opacity': '0.55'}))
    g.append(el('path', {'d': strip(3.3, 0.06), 'fill': '#ff2d2d', 'opacity': '0.75'}))
    # Spurlinien (weiss, Deckkraft = Wahrscheinlichkeit)
    for yo, p in ((-5.25, 0.35), (-1.75, 0.95), (1.75, 0.9)):
        g.append(el('path', {'d': strip(yo, 0.05), 'fill': '#ffffff', 'opacity': f'{p}'}))
    # Pfad
    pend = min(lead_x - 3, 60) if lead_x else 60
    g.append(el('path', {'d': strip(0.0, 0.5, x0=-2.5, x1=pend), 'fill': f'url(#{pid}path)' if state != 'critical' else f'url(#{pid}pathw)'}))
    # Lead: openpilot-Chevron als Bodenmarke + T3
    if lead_x:
        gx, gy = proj(lead_x, curve(lead_x))
        z = lead_x + CAMD
        width = min(120.0, max(80.0, 1.85 * FOC / z * 2.4))
        g.append(t3_rear(gx, gy, width, lead_state, pid))
        dist = f'{int(round(lead_x))} m'
        tagc = {'normal': '#ffffff', 'closing': OP_WARNING, 'brake': '#ff6a5f'}[lead_state]
        g.append(el('rect', {'x': f(gx + width / 2 + 10), 'y': f(gy - 44), 'width': '62', 'height': '28', 'rx': '14', 'fill': '#000', 'opacity': '0.55'}))
        g.append(text(gx + width / 2 + 41, gy - 30, dist, 16, INTER, tagc, 700))
    # Randanzeigen: Drehzahl oben, Temperatur links, Tank rechts
    g.append(rim_gauge(132, 48, rpm / 7.0, red_from=6 / 7))
    g.append(rim_gauge(232, 150, temp, red_from=0.85))
    g.append(rim_gauge(-52, 30, fuel, red_from=0.12, red_side_hi=False))
    g.append(text(360, 50, f'{int(rpm * 1000)}', 20, INTER, CREAM, 700))
    g.append(text(360, 70, 'U/MIN', 11, INTER, CREAM, 600, ls='1.5px', op='0.6'))
    x, y = pol(292, 191)
    g.append(icon_coolant(x, y - 8, 0.75))
    g.append(text(x, y + 26, f'{int(60 + temp * 60)}°', 17, INTER, CREAM, 700))
    x, y = pol(292, -11)
    g.append(icon_fuel(x, y - 8, 0.75))
    g.append(text(x, y + 26, f'{int(fuel * 70)} L', 17, INTER, CREAM, 700))
    # Set-Speed (openpilot MAX-Box)
    g.append(el('rect', {'x': '168', 'y': '108', 'width': '104', 'height': '108', 'rx': '26', 'fill': '#000', 'opacity': '0.62'}))
    g.append(el('rect', {'x': '168', 'y': '108', 'width': '104', 'height': '108', 'rx': '26', 'fill': 'none', 'stroke': '#ffffff', 'stroke-opacity': '0.25', 'stroke-width': '3'}))
    g.append(text(220, 136, 'MAX', 18, INTER, '#a6a6a6', 600))
    g.append(text(220, 180, str(setspeed), 44, INTER, '#ffffff', 700))
    # Tempo
    g.append(text(360, 140, str(speed), 92, INTER, '#ffffff', 700))
    g.append(text(360, 198, 'km/h', 24, INTER, '#ffffff', 500, op='0.66'))
    # Engage-Symbol (Lenkrad)
    wc = {'engaged': OP_ENGAGED, 'warning': OP_WARNING, 'critical': OP_CRITICAL}[state]
    g.append(el('circle', {'cx': '500', 'cy': '162', 'r': '46', 'fill': wc, 'opacity': '0.95'}))
    g.append(icon_wheel(500, 162, 22, '#ffffff', 5.5))
    # Alert
    if alert:
        t1, t2, kind = alert
        bg = {'normal': '#151515', 'prompt': OP_WARNING, 'critical': OP_CRITICAL}[kind]
        g.append(el('rect', {'x': '160', 'y': '528', 'width': '400', 'height': '108', 'rx': '30', 'fill': bg, 'opacity': '0.94'}))
        g.append(text(360, 566, t1, 34, INTER, '#ffffff', 700))
        g.append(text(360, 606, t2, 20, INTER, '#ffffff', 500, op='0.9'))
    # Statusrand (openpilot border)
    g.append(el('circle', {'cx': '360', 'cy': '360', 'r': '354', 'fill': 'none', 'stroke': border, 'stroke-width': '12'}))
    g.append(page_dots(1, y=672))
    return wrap(pid, ''.join(g))


# ------------------------------------------------------------------ Menues
def menu_frame(pid, title, active, body):
    g = [el('rect', {'x': '0', 'y': '0', 'width': '720', 'height': '720', 'fill': f'url(#{pid}dial)'})]
    g.append(el('circle', {'cx': '360', 'cy': '360', 'r': '346', 'fill': 'none', 'stroke': '#ffffff', 'stroke-opacity': '0.06', 'stroke-width': '2'}))
    # Menuering oben: Titel zwischen zwei Bogenstuecken
    g.append(el('path', {'d': arc(330, 150, 112), 'fill': 'none', 'stroke': CREAM, 'stroke-opacity': '0.25', 'stroke-width': '3'}))
    g.append(el('path', {'d': arc(330, 68, 30), 'fill': 'none', 'stroke': CREAM, 'stroke-opacity': '0.25', 'stroke-width': '3'}))
    g.append(text(360, 92, title, 22, DIAL, CREAM, ls='3px'))
    g.append(body)
    g.append(page_dots(active))
    return wrap(pid, ''.join(g))


def row(y, label, value, x0=150, x1=570, focus=False, value_col=CREAM, sub=None, h=58):
    g = []
    if focus:
        g.append(el('rect', {'x': f(x0 - 14), 'y': f(y - h / 2), 'width': f(x1 - x0 + 28), 'height': f(h), 'rx': '16', 'fill': '#ffffff', 'fill-opacity': '0.07', 'stroke': NEEDLE, 'stroke-width': '2'}))
    else:
        g.append(el('line', {'x1': f(x0), 'y1': f(y + h / 2), 'x2': f(x1), 'y2': f(y + h / 2), 'stroke': '#ffffff', 'stroke-opacity': '0.08', 'stroke-width': '1.5'}))
    g.append(text(x0, y - (8 if sub else 0), label, 20, INTER, CREAM, 500, anchor='start', op='0.82'))
    if sub:
        g.append(text(x0, y + 15, sub, 14, INTER, CREAM, 400, anchor='start', op='0.5'))
    g.append(text(x1, y, value, 21, INTER, value_col, 700, anchor='end'))
    return ''.join(g)


def op_menu(pid):
    b = []
    # Statuskarte
    b.append(el('circle', {'cx': '360', 'cy': '178', 'r': '44', 'fill': OP_DISENGAGED}))
    b.append(icon_wheel(360, 178, 21, '#d6e2ec', 5))
    b.append(text(360, 246, 'bereit', 28, INTER, '#ffffff', 700))
    b.append(text(360, 276, 'SET drücken zum Aktivieren · ab 15 km/h', 15, INTER, CREAM, 500, op='0.6'))
    y = 326
    for lab, val, sub, col in (('Set-Speed', '80 km/h', 'zuletzt gespeichert', CREAM),
                               ('Fahrstil', 'Standard', 'Taster 4 · Entspannt / Standard / Aggressiv', CREAM),
                               ('Experimenteller Modus', 'aus', None, CREAM),
                               ('Vorausfahrzeug', '26 m · +3 km/h', 'Radar bestätigt', CREAM),
                               ('comma 3X', 'verbunden', 'WLAN · 20 Hz · 0,04 s alt', '#5fd38b')):
        b.append(row(y, lab, val, sub=sub, value_col=col))
        y += 62
    return menu_frame(pid, 'OPENPILOT', 1, ''.join(b))


def tile(x, y, w, h, label, value, unit, frac=None, warn=False):
    g = [el('rect', {'x': f(x), 'y': f(y), 'width': f(w), 'height': f(h), 'rx': '20', 'fill': '#ffffff', 'fill-opacity': '0.05', 'stroke': '#ffffff', 'stroke-opacity': '0.08', 'stroke-width': '1.5'})]
    g.append(text(x + 18, y + 26, label, 15, INTER, CREAM, 500, anchor='start', op='0.65'))
    g.append(el('text', {'x': f(x + 18), 'y': f(y + 70), 'fill': '#ffffff', 'font-family': INTER, 'font-size': '38px', 'font-weight': '700', 'dominant-baseline': 'central'},
                esc(value), el('tspan', {'font-size': '18px', 'font-weight': '500', 'fill': CREAM, 'opacity': '0.7'}, esc(' ' + unit))))
    if frac is not None:
        g.append(el('rect', {'x': f(x + 18), 'y': f(y + h - 20), 'width': f(w - 36), 'height': '6', 'rx': '3', 'fill': '#ffffff', 'fill-opacity': '0.12'}))
        g.append(el('rect', {'x': f(x + 18), 'y': f(y + h - 20), 'width': f((w - 36) * frac), 'height': '6', 'rx': '3', 'fill': RED if warn else NEEDLE}))
    return ''.join(g)


def motor_menu(pid):
    b = []
    x0, x1, y0 = 148, 372, 140
    w, h, gap = 200, 122, 18
    data = [('Last', '34', '%', 0.34), ('Drosselklappe', '18', '%', 0.18),
            ('Kühlmittel', '88', '°C', 0.47), ('Bordspannung', '14,1', 'V', 0.7),
            ('Tempo EJ22', '71', 'km/h', None), ('Tempo CAN', '72', 'km/h', None)]
    for i, (l, v, u, fr) in enumerate(data):
        cx = x0 if i % 2 == 0 else x1
        cy = y0 + (i // 2) * (h + gap)
        b.append(tile(cx, cy, w, h, l, v, u, fr))
    b.append(el('rect', {'x': '148', 'y': '556', 'width': '424', 'height': '62', 'rx': '20', 'fill': '#1f8b3b', 'fill-opacity': '0.18', 'stroke': '#1f8b3b', 'stroke-width': '1.5'}))
    b.append(text(170, 587, 'Fehlercodes', 18, INTER, CREAM, 500, anchor='start'))
    b.append(text(550, 587, 'keine  ›', 20, INTER, '#7fe0a0', 700, anchor='end'))
    return menu_frame(pid, 'MOTOR', 2, ''.join(b))


def ecu_card(y, name, ok, line1, line2):
    g = [el('rect', {'x': '140', 'y': f(y), 'width': '440', 'height': '96', 'rx': '20', 'fill': '#ffffff', 'fill-opacity': '0.05', 'stroke': '#ffffff', 'stroke-opacity': '0.08', 'stroke-width': '1.5'})]
    col = '#3fcf74' if ok == 'ok' else ('#f0a33a' if ok == 'warn' else '#ff4b4b')
    g.append(el('circle', {'cx': '172', 'cy': f(y + 30), 'r': '8', 'fill': col}))
    g.append(text(192, y + 30, name, 20, DIAL, CREAM, anchor='start'))
    g.append(text(560, y + 30, {'ok': 'OK', 'warn': 'PRÜFEN', 'err': 'FEHLER'}[ok], 16, INTER, col, 700, anchor='end', ls='1px'))
    g.append(text(162, y + 60, line1, 16, INTER, CREAM, 500, anchor='start', op='0.85'))
    g.append(text(162, y + 80, line2, 14, INTER, CREAM, 400, anchor='start', op='0.55'))
    return ''.join(g)


def retrofit_menu(pid):
    b = []
    b.append(ecu_card(132, 'MAIN', 'ok', 'Tempomat bereit · Set 80 · Kupplung los', '0x5F0/0x5F4 · TEC 0/0/0 · Loop 0,9 ms'))
    b.append(ecu_card(242, 'GAS', 'ok', 'Poti 68 · Kupplung offen · kein Fahrer-Gas', '0x5F1/0x5F5 · Anschlag 810 · TEC 0'))
    b.append(ecu_card(352, 'BRAKE', 'warn', 'Druck 7 · Aktor frei · NUR_LENKEN an', '0x5F2/0x5F6 · vor Einbau auf false stellen'))
    b.append(row(486, 'Letzter Aus-Grund', 'Bremse · 14:54', x0=150, x1=570))
    b.append(row(548, 'Bus 0', '38 % · 0 Fehler', x0=150, x1=570))
    return menu_frame(pid, 'RETROFIT', 3, ''.join(b))


def settings_menu(pid):
    b = []
    y = 160
    b.append(row(y, 'Helligkeit', '', focus=True))
    b.append(el('rect', {'x': '330', 'y': f(y - 4), 'width': '230', 'height': '8', 'rx': '4', 'fill': '#ffffff', 'fill-opacity': '0.15'}))
    b.append(el('rect', {'x': '330', 'y': f(y - 4), 'width': '161', 'height': '8', 'rx': '4', 'fill': NEEDLE}))
    b.append(el('circle', {'cx': '491', 'cy': f(y), 'r': '11', 'fill': '#ffffff'}))
    y += 66
    for lab, val, sub in (('Nacht automatisch', 'an', 'über Kl. 58 (Instrumentenlicht)'),
                          ('Tank kalibrieren', '›', 'leer · halb · voll einlernen'),
                          ('Warnung Kühlmittel', '105 °C', None),
                          ('openpilot-Ansicht', 'automatisch', 'bei CRUISE_ACTIVE'),
                          ('WLAN comma 3X', 'verbunden', None)):
        b.append(row(y, lab, val, sub=sub))
        y += 66
    b.append(text(360, 612, 'drehen: wählen · drücken: ändern · halten: zurück', 14, INTER, CREAM, 500, op='0.5'))
    return menu_frame(pid, 'EINSTELLUNGEN', 4, ''.join(b))


SCREENS = [
    # file, title, beschreibung, svg-funktion
    ('Main', 'Retro (Standard)', 'T3-WBX-Drehzahlmesser als Vorlage, Skala 0–7 für den EJ22, unten Kühlmittel und Tank. Der Chip in der Mitte zeigt den openpilot-Status.',
     lambda p: retro(p)),
    ('OpAktiv', 'openpilot aktiv', 'Erscheint automatisch bei CRUISE_ACTIVE. Grüner Statusring, Pfad, Spuren, rote Straßenränder, T3 als Vorausfahrzeug. Drehzahl, Temperatur und Tank als Bögen am Rand.',
     lambda p: op_hud(p)),
    ('OpBremsen', 'openpilot – Vorausfahrzeug bremst', 'Kritischer Alert wie im openpilot-UI: roter Ring, roter Banner. Der T3 leuchtet mit Bremslichtern.',
     lambda p: op_hud(p, state='critical', speed=64, lead_x=14.0, lead_state='brake', rpm=1.6,
                      alert=('BREMSEN!', 'Kollisionsgefahr', 'critical'))),
    ('OpUebernehmen', 'openpilot – Lenkrad übernehmen', 'Aufforderung an den Fahrer (orange). Der T3 hat einen orangen Rand: wir kommen näher.',
     lambda p: op_hud(p, state='warning', speed=78, lead_x=19.0, lead_state='closing', rpm=2.7,
                      alert=('Lenkrad übernehmen', 'Kurve über dem Lenk-Limit', 'prompt'))),
    ('MenuOpenpilot', 'Menü openpilot', 'Status, wenn openpilot nicht aktiv ist: Set-Speed, Fahrstil, Vorausfahrzeug, Verbindung zum 3X.',
     lambda p: op_menu(p)),
    ('MenuMotor', 'Menü Motor', 'Werte vom EJ22 über SSM1, dazu Bordspannung und das Tempo vom CAN zum Abgleich.',
     lambda p: motor_menu(p)),
    ('MenuRetrofit', 'Menü Retrofit', 'Diagnose 0x5F0–0x5F6 in Klartext. Ersetzt im Alltag den Laptop-Monitor.',
     lambda p: retrofit_menu(p)),
    ('MenuEinstellungen', 'Menü Einstellungen', 'Mit dem Drehgeber bedient. Der helle Rahmen ist die aktuelle Auswahl.',
     lambda p: settings_menu(p)),
]

FONT_LINK = 'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&amp;family=Michroma&amp;family=Questrial&amp;display=swap'


def dc_file(name, title, svg):
    return f'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<title>{esc(title)}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="{FONT_LINK}">
<style>
body{{margin:0}}
a{{color:#d9cd9a}}a:hover{{color:#ffffff}}
</style>
</helmet>
<div style="width: 800px; height: 800px; box-sizing: border-box; background: #232424; border-radius: 28px; display: flex; align-items: center; justify-content: center; font-family: 'Inter', sans-serif; color: #ecebe4">
<div style="width: 736px; height: 736px; border-radius: 368px; background: #070707; display: flex; align-items: center; justify-content: center">
{svg}
</div>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":800,"height":800}}}}'>
class Component extends DCLogic {{
renderVals() {{
return {{}};
}}
}}
</script>
</body>
</html>
'''


def main(canvas_root, local_html):
    rendered = []
    for i, (name, title, desc, fn) in enumerate(SCREENS):
        pid = f's{i}'
        svg = fn(pid)
        assert '{{' not in svg
        rendered.append((name, title, desc, svg))
        with open(os.path.join(canvas_root, 'project', f'{name}.dc.html'), 'w') as fh:
            fh.write(dc_file(name, title, svg))
    # canvas.json
    boards, order = {}, []
    W, G = 800, 80
    for i, (name, title, desc, _) in enumerate(rendered):
        r, c = divmod(i, 4)
        boards[f'{name}.dc.html'] = {'x': c * (W + G), 'y': r * (W + 520), 'w': W, 'h': W, 'title': title, 'radius': 28}
        order.append(f'{name}.dc.html')
    rowW = 4 * W + 3 * G
    notes = {
        'row1': {'x': 0, 'y': -300, 'text': 'Fahrbetrieb: Retro und openpilot', 'kind': 'title1', 'maxW': rowW},
        'row2': {'x': 0, 'y': W + 520 - 300, 'text': 'Menüs (Drehgeber am Kombi-Rand)', 'kind': 'title1', 'maxW': rowW},
    }
    for i, (name, title, desc, _) in enumerate(rendered):
        r, c = divmod(i, 4)
        notes[f'n{i}'] = {'x': c * (W + G), 'y': r * (W + 520) + W + 40, 'text': desc, 'w': W, 'size': 's', 'fill': 'gray'}
    canvas = {'v': 3, 'createdOnFiles': {'v': 1, 'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')},
              'title': 'T3 Kombi-Display', 'launch': {'view': 'canvas'}, 'pages': [], 'boards': boards, 'order': order,
              'notes': notes, 'designSystems': []}
    with open(os.path.join(canvas_root, 'project', 'canvas.json'), 'w') as fh:
        json.dump(canvas, fh, ensure_ascii=False, indent=1)
    # lokale Galerie
    cards = ''.join(f'''<figure><div class="bezel"><div class="ring">{svg}</div></div>
<figcaption><b>{esc(title)}</b><span>{esc(desc)}</span></figcaption></figure>''' for name, title, desc, svg in rendered)
    html = f'''<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>T3 Kombi-Display Entwurf</title>
<link rel="stylesheet" href="{FONT_LINK}">
<style>
:root{{--bg:#111212;--fg:#ecebe4;--mut:#a9a79f}}
body{{margin:0;background:var(--bg);color:var(--fg);font-family:'Inter',sans-serif}}
header{{max-width:1500px;margin:0 auto;padding:40px 24px 8px}}
h1{{font-family:'Michroma',sans-serif;font-weight:400;font-size:28px;letter-spacing:2px;margin:0 0 8px}}
header p{{color:var(--mut);max-width:70ch;line-height:1.5;margin:0}}
main{{max-width:1500px;margin:0 auto;padding:24px;display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:32px}}
figure{{margin:0}}
.bezel{{background:#232424;border-radius:22px;padding:4.5%;aspect-ratio:1}}
.ring{{background:#070707;border-radius:50%;padding:1.2%;aspect-ratio:1}}
.ring svg{{width:100%;height:auto;display:block}}
figcaption{{margin-top:12px;display:flex;flex-direction:column;gap:4px;line-height:1.45}}
figcaption span{{color:var(--mut);font-size:14px}}
</style></head><body>
<header><h1>T3 KOMBI-DISPLAY</h1><p>Entwurf 10.12.2026 für das runde 4"-Display (720×720) in der rechten Rundanzeige. Schriften: Michroma und Questrial für die Retro-Skala, Inter wie im openpilot-UI. Farben für Ring, Pfad und Alerts aus dem openpilot-UI. T3 und Symbole sind eigene Zeichnungen.</p></header>
<main>{cards}</main></body></html>'''
    with open(local_html, 'w') as fh:
        fh.write(html)
    print('ok', len(rendered))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
