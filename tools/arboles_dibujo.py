"""Árboles nuevos (doble resolución): copas con volumen, 5 tonos, sombra interna, hojas sueltas y luz cálida."""
import math

import numpy as np

import generar_criaturas as GC

G = GC.G
LUZ = np.array((-0.55, -0.62, 0.56))
LUZ = LUZ / np.linalg.norm(LUZ)
VERDE = ((24, 56, 58), (34, 86, 64), (52, 120, 70), (86, 154, 76), (142, 192, 92))
FICUS = ((20, 48, 56), (30, 76, 64), (44, 108, 74), (74, 142, 86), (128, 186, 104))
PINO = ((22, 56, 58), (32, 86, 68), (50, 120, 80), (84, 156, 92), (146, 200, 122))
LILA = ((66, 46, 104), (98, 70, 146), (138, 102, 192), (180, 144, 224), (226, 202, 248))
ARBUSTO = ((26, 60, 56), (38, 94, 62), (58, 130, 68), (96, 164, 78), (152, 202, 96))
TRONCO = ((60, 40, 34), (92, 64, 46), (124, 90, 62), (158, 122, 84))
OSCURO_HOJA = (20, 40, 46)


def _pinta(lz, m, color):
    lz.rgb[m] = color
    lz.a |= m


def copa(lz, bolas, pal, semilla, hojas=1.0):
    """bolas = (cx, cy, r) de atrás hacia adelante. Cada racimo con su volumen; el de adelante hace sombra al de atrás."""
    rng = np.random.default_rng(semilla)
    X, Y = G.XX, G.YY
    union = np.zeros((G.H, G.W), bool)
    luz = np.full((G.H, G.W), -1.0)
    for cx, cy, r in bolas:
        m = ((X - cx) / r) ** 2 + ((Y - cy) / (r * 0.9)) ** 2 <= 1
        for k in range(int(r * 2.2)):                        # borde de hojas: bultitos alrededor del racimo
            a = rng.uniform(math.pi * 0.9, math.pi * 2.1) if k % 3 else rng.uniform(0, math.tau)
            bx, by = cx + math.cos(a) * r * 0.92, cy + math.sin(a) * r * 0.83
            m |= ((X - bx) ** 2 + (Y - by) ** 2) <= rng.uniform(1.2, 2.6) ** 2
        nx, ny = (X - cx) / r, (Y - cy) / (r * 0.9)
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0.05, 1))
        d = (nx * LUZ[0] + ny * LUZ[1] + nz * LUZ[2]) / np.sqrt(nx * nx + ny * ny + nz * nz)
        luz = np.where(m, d, luz)
        abajo = m & ~np.roll(m, -2, 0) & union & (Y > cy)     # el racimo nuevo sombrea lo que ya había debajo
        luz = np.where(np.roll(abajo, 1, 0) & ~m, luz - 0.5, luz)
        union |= m
    idx = np.select([luz > 0.78, luz > 0.5, luz > 0.18, luz > -0.2], [4, 3, 2, 1], 0)
    for i, c in enumerate(pal):
        _pinta(lz, union & (idx == i), c)
    n = int(union.sum() * 0.09 * hojas)                       # hojas sueltas: más claras en la luz, oscuras en la sombra
    ys, xs = np.nonzero(union)
    for j in rng.choice(len(xs), n, replace=False):
        y, x = ys[j], xs[j]
        i = idx[y, x]
        c = pal[min(4, i + 1)] if i >= 2 else pal[max(0, i - 1)]
        for dx, dy in ((0, 0), (1, 0)) if rng.random() < 0.6 else ((0, 0), (0, 1)):
            if 0 <= y + dy < G.H and 0 <= x + dx < G.W and union[y + dy, x + dx]:
                lz.rgb[y + dy, x + dx] = c
    afuera = ~union
    vec = np.zeros_like(union)
    vec[1:, 1:] = afuera[:-1, :-1]
    _pinta(lz, union & vec & (idx >= 3), (196, 222, 118))   # luz cálida en el borde de arriba-izquierda
    lz.rgb[union & np.roll(afuera, -1, 0) & (idx <= 1)] = OSCURO_HOJA
    return union


def tronco(lz, x, y0, y1, ancho, ramas=()):
    t = TRONCO
    m = G.caja(x - ancho / 2, y0, x + ancho / 2, y1, 1) | G.poligono([(x - ancho, y1), (x - ancho / 2, y1 - 3),
                                                                     (x + ancho / 2, y1 - 3), (x + ancho, y1)])
    for (ax, ay), (bx, by) in ramas:
        m |= G.tramo((ax, ay), (bx, by), 1.3)
    _pinta(lz, m, t[2])
    lz.rgb[m & (G.XX > x + ancho * 0.15)] = t[1]
    lz.rgb[m & (G.XX < x - ancho * 0.25)] = t[3]
    for k in range(int((y1 - y0) / 4)):                      # corteza
        yy = y0 + 2 + k * 4
        lz.px(x - 1 + (k % 2), yy, t[0])
        lz.px(x - 1 + (k % 2), yy + 1, t[0])
    lz.rgb[m & (G.YY < y0 + 5)] = t[0]                        # oclusión bajo la copa


def arbol(variante):
    if variante == 1:                                         # pino de tres pisos con agujas
        lz = GC.lienzo(56, 74, 2)
        tronco(lz, 28, 40, 74, 7)
        for k, (y0, y1, ancho) in enumerate(((32, 62, 26), (16, 46, 21), (0, 30, 15))):
            m = G.poligono([(28, y0), (28 + ancho, y1), (28 - ancho, y1)])
            for j in range(int(ancho)):                       # dientes del borde de abajo
                xx = 28 - ancho + j * 2 + 1
                m |= G.poligono([(xx - 2, y1 - 1), (xx, y1 + 3), (xx + 2, y1 - 1)])
            lado = (G.XX - 28) / ancho + (G.YY - y0) / (y1 - y0) * 0.3
            idx = np.select([lado < -0.55, lado < -0.15, lado < 0.3, lado < 0.7], [4, 3, 2, 1], 0)
            for i, c in enumerate(PINO):
                _pinta(lz, m & (idx == i), c)
            sombra = m & (G.YY < y0 + (y1 - y0) * 0.25 + 4) & (G.YY > y0 + (y1 - y0) * 0.2) if k < 2 else None
            rng = np.random.default_rng(40 + k)
            for _ in range(int(ancho * 3)):                   # agujas
                x = rng.uniform(28 - ancho * 0.8, 28 + ancho * 0.8)
                y = rng.uniform(y0 + (y1 - y0) * abs(x - 28) / ancho, y1)
                i = idx[int(y) + 2, int(x) + 2] if 0 <= int(y) + 2 < G.H and 0 <= int(x) + 2 < G.W else 2
                c = PINO[min(4, i + 1)]
                lz.px(x, y, c)
                lz.px(x - 1, y + 1, c)
            if sombra is not None:
                lz.rgb[sombra & (idx < 3)] = PINO[0]
        return lz
    if variante == 2:                                         # ficus de copa ancha
        lz = GC.lienzo(72, 68, 2)
        tronco(lz, 36, 36, 68, 8, (((36, 44), (26, 34)), ((36, 42), (47, 33))))
        copa(lz, ((22, 26, 13), (50, 26, 13), (36, 20, 18), (16, 16, 11), (56, 16, 11), (28, 10, 12), (44, 10, 12),
                  (36, 32, 13)), FICUS, 2)
        return lz
    if variante == 3:                                         # jacarandá lila con flores
        lz = GC.lienzo(60, 76, 2)
        tronco(lz, 30, 40, 76, 7, (((30, 50), (17, 36)), ((30, 46), (43, 36))))
        u = copa(lz, ((14, 32, 12), (46, 32, 12), (30, 24, 18), (20, 14, 11), (40, 14, 11), (30, 36, 12)), LILA, 3,
                 hojas=1.3)
        rng = np.random.default_rng(33)
        ys, xs = np.nonzero(u)
        for j in rng.choice(len(xs), 40, replace=False):
            lz.rgb[ys[j], xs[j]] = (250, 232, 255)
        return lz
    lz = GC.lienzo(56, 72, 2)                                 # copa redonda en racimos
    tronco(lz, 28, 38, 72, 8, (((28, 46), (18, 34)), ((28, 44), (39, 34))))
    copa(lz, ((13, 34, 12), (43, 34, 12), (28, 26, 20), (18, 16, 12), (38, 16, 12), (28, 38, 13)), VERDE, 0)
    return lz


def arbusto(flores=False):
    lz = GC.lienzo(48, 26, 2)
    u = copa(lz, ((10, 17, 8.5), (38, 17, 8.5), (24, 15, 11), (17, 9, 7.5), (31, 9, 7.5)), ARBUSTO, 7 + flores)
    if flores:
        rng = np.random.default_rng(8)
        ys, xs = np.nonzero(u & (G.YY < 18))
        cols = ((236, 80, 104), (250, 212, 72), (250, 250, 245), (236, 120, 196), (255, 150, 70))
        for j in rng.choice(len(xs), 26, replace=False):
            c = cols[j % len(cols)]
            lz.px(xs[j] - 2, ys[j] - 2, c)
            lz.px(xs[j] - 1, ys[j] - 2, G.tonos(c)[1])
    return lz


def palmera():
    lz = GC.lienzo(60, 84, 2)
    t = (150, 112, 72)
    for i in range(28):
        y = 83 - i * 2.4
        x = 30 + math.sin(i / 27 * 1.2) * 4
        m = G.caja(x - 3, y - 2.6, x + 3, y)
        _pinta(lz, m, G.tonos(t)[2])
        lz.rgb[m & (G.XX > x + 1)] = G.tonos(t)[1]
        lz.rgb[m & (G.XX < x - 1.5)] = G.tonos(t)[3]
        lz.px(x - 2, y - 2.4, G.tonos(t)[0]); lz.px(x - 1, y - 2.4, G.tonos(t)[0])
    cx, cy = 33, 16
    hojas = ((-170, 26), (-135, 24), (-100, 19), (-62, 22), (-25, 26), (12, 24), (45, 20), (150, 22), (120, 18))
    for ang, largo in hojas:
        a = math.radians(ang)
        tx, ty = cx + math.cos(a) * largo, cy + math.sin(a) * largo * 0.55 + 10
        mx, my = cx + math.cos(a) * largo * 0.5, cy + math.sin(a) * largo * 0.3 - 3
        nx, ny = -math.sin(a) * 3.4, math.cos(a) * 3.4
        m = G.poligono([(cx, cy), (mx + nx, my + ny), (tx, ty), (mx - nx, my - ny)])
        lado = G.poligono([(cx, cy), (mx + nx, my + ny), (tx, ty)])
        luz = math.sin(a) < 0.1
        _pinta(lz, m, VERDE[3] if luz else VERDE[2])
        lz.rgb[m & ~lado] = VERDE[2] if luz else VERDE[1]
        for k in range(1, 9):                                 # folíolos
            px, py = cx + (tx - cx) * k / 9, cy + (ty - cy) * k / 9 - math.sin(math.pi * k / 9) * 3
            lz.px(px + nx * 0.9, py + ny * 0.9, VERDE[4] if luz else VERDE[3])
            lz.px(px - nx * 0.9, py - ny * 0.9, VERDE[1])
    _pinta(lz, G.elipse(cx, cy + 2, 4, 3.4), (110, 84, 50))
    lz.px(cx - 1, cy + 1, (160, 124, 80))
    return lz


def roca():
    """Roca gris con luz arriba a la izquierda y un poco de musgo."""
    lz = GC.lienzo(36, 22, 2)
    tonos = ((70, 72, 80), (106, 108, 116), (146, 148, 154), (192, 194, 198))
    for cx, cy, rx, ry in ((14, 13, 12, 8.5), (27, 15, 7, 5.5), (8, 16, 5, 4)):
        m = ((G.XX - cx) / rx) ** 2 + ((G.YY - cy) / ry) ** 2 <= 1
        nx, ny = (G.XX - cx) / rx, (G.YY - cy) / ry
        d = -0.6 * nx - 0.7 * ny + 0.4 * np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        idx = np.select([d > 0.55, d > 0.15, d > -0.3], [3, 2, 1], 0)
        for i, c in enumerate(tonos):
            _pinta(lz, m & (idx == i), c)
    for x, y in ((10, 7), (11, 7), (12, 6), (18, 8)):
        lz.px(x, y, (96, 138, 72))
    return lz
