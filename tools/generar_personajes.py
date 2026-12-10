"""Genera las hojas de personajes de assets/personajes (pixel art anime, 4 vistas x 3 cuadros).

Uso:  python tools/generar_personajes.py
Cada hoja tiene 4 filas (frente, izquierda, espalda, derecha) y 3 columnas (quieto, paso 1, paso 2);
las de «_camina» tienen 8 columnas con el ciclo completo de la caminata.
"""
import math
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import numpy as np  # noqa: E402
import pygame  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "assets", "personajes")
VISTAS = ("frente", "izquierda", "espalda", "derecha")

DW, DH, PAD = 26, 54, 4
W, H = DW + 2 * PAD, DH + 2 * PAD
EJE = 13.0
OUT = np.array((18, 16, 22))
OJO, MARCO = (34, 30, 40), (26, 24, 30)
BLANCO_ROPA = (240, 240, 236)
GUINDA = (132, 26, 44)
LUZ = np.array((-0.45, -0.6, 0.66))
LUZ = LUZ / np.linalg.norm(LUZ)

YY, XX = np.mgrid[0:H, 0:W].astype(float)
XX += 0.5 - PAD
YY += 0.5 - PAD


def tonos(c):
    c = np.array(c, float)
    hi = c * 0.62 + np.array((255, 252, 248)) * 0.38
    sh = c * 0.74 + np.array((20, 18, 34)) * 0.26
    sh2 = c * 0.48 + np.array((14, 12, 22)) * 0.52
    return [np.clip(t, 0, 255) for t in (sh2, sh, c, hi)]


def sim(x):
    return 2 * EJE - x


def elipse(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1


def caja(x0, y0, x1, y1, r=0):
    m = (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
    if r:
        cx = np.clip(XX, x0 + r, x1 - r)
        cy = np.clip(YY, y0 + r, y1 - r)
        m &= (XX - cx) ** 2 + (YY - cy) ** 2 <= r * r
    return m


def vecinos(a):
    p = np.pad(a, 1)
    return p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]


def poligono(pts):
    s = pygame.Surface((W, H), pygame.SRCALPHA)
    pygame.draw.polygon(s, (255, 255, 255), [(x + PAD, y + PAD) for x, y in pts])
    return pygame.surfarray.array_alpha(s).T > 0


def trazo(x0, y0, x1, y1):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    return [(round(x0 + (x1 - x0) * i / max(n - 1, 1)), round(y0 + (y1 - y0) * i / max(n - 1, 1)))
            for i in range(n)]


class Lienzo:
    def __init__(self):
        self.rgb = np.zeros((H, W, 3), float)
        self.a = np.zeros((H, W), bool)
        self.pelo = np.zeros((H, W), bool)
        self.piel = np.zeros((H, W), bool)

    def pintar(self, m, color, forma=None, borde=True, capa=None):
        idx = np.full((H, W), 2)
        if forma:
            if forma[0] == "esfera":
                _, cx, cy, rx, ry = forma
                nx, ny = (XX - cx) / rx, (YY - cy) / ry
                nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
            else:
                _, cx, rx = forma
                nx = np.clip((XX - cx) / rx, -1, 1)
                ny = np.full_like(nx, -0.15)
                nz = np.sqrt(np.clip(1 - nx * nx, 0, 1))
            n = np.stack([nx, ny, nz])
            n = n / np.maximum(np.linalg.norm(n, axis=0), 1e-6)
            d = (n * LUZ[:, None, None]).sum(0)
            idx = np.select([d > 0.86, d > 0.5, d > 0.18], [3, 2, 1], 0)
            if forma[0] == "cil":
                idx = np.maximum(idx, 1)
        if borde == "abajo":
            debajo = np.zeros_like(m)
            debajo[:-1, :] = ~m[1:, :]
            idx = np.where(m & debajo & self.a, 0, idx)
        elif borde:
            idx = np.where(m & vecinos(~m), 0, idx)
        self.rgb[m] = np.stack(tonos(color))[idx[m]]
        self.a |= m
        self.pelo = self.pelo | m if capa == "pelo" else self.pelo & ~m
        self.piel = self.piel | m if capa == "piel" else self.piel & ~m

    def px(self, x, y, color):
        x, y = int(x) + PAD, int(y) + PAD
        if 0 <= x < W and 0 <= y < H:
            self.rgb[y, x] = color
            self.a[y, x] = True

    def mechon(self, x, y, color):
        self.px(x, y, color)
        self.pelo[int(y) + PAD, int(x) + PAD] = True

    def superficie(self):
        a = self.a.copy()
        rgb = self.rgb.copy()
        o = vecinos(a) & ~a
        rgb[o] = OUT
        a |= o
        s = pygame.Surface((W, H), pygame.SRCALPHA)
        pygame.surfarray.pixels3d(s)[:] = rgb.astype(np.uint8).transpose(1, 0, 2)
        pygame.surfarray.pixels_alpha(s)[:] = (a * 255).astype(np.uint8).T
        return s


# ---------------------------------------------------------------- pelo
def resombrear(lz, c, cx, cy, r):
    m = lz.pelo
    nx, ny = (XX - cx) / r, (YY - cy) / r * 0.5
    nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0.05, 1))
    n = np.stack([nx, ny, nz])
    n = n / np.linalg.norm(n, axis=0)
    d = (n * LUZ[:, None, None]).sum(0)
    lz.rgb[m] = np.stack(tonos(c))[np.select([d > 0.5, d > 0.2], [2, 1], 1)[m]]
    lz.rgb[m & vecinos(~m) & (YY > cy)] = tonos(c)[0]
    p = np.pad(m, 1).astype(int)
    sueltos = lz.piel & (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:] >= 3)
    lz.rgb[sueltos] = tonos(c)[1]
    lz.pelo |= sueltos
    lz.piel &= ~sueltos


def punta(lz, c, x, y, ang, largo, ancho, borde=False):
    dx, dy = math.sin(ang), -math.cos(ang)
    bx, by = x - dx * largo * 0.25, y - dy * largo * 0.25
    tx, ty = x + dx * largo * 0.75, y + dy * largo * 0.75
    nx, ny = -dy * ancho, dx * ancho
    lz.pintar(poligono([(bx + nx, by + ny), (tx, ty), (bx - nx, by - ny)]), c, borde=borde, capa="pelo")


def linea(lz, c, pts, k):
    t = tonos(c)[k]
    if k == 3 and sum(c) < 330:
        t = tonos(c)[2] * 0.55 + tonos(c)[3] * 0.45
    for x, y in pts:
        lz.px(x, y, t)


def melena(lz, c, d, est):
    grande = est in ("anime", "largo")
    vol = 1 if est == "anime" else 0
    if d == "frente":
        cx, cy, rx, ry = 13.5, 8.6 - vol * 0.4, (11 if grande else 10) + vol, (8.4 if grande else 7.4) + vol * 0.6
        lz.pintar(elipse(cx, cy, rx, ry), c, borde=False, capa="pelo")
        for a in range(0, 360, 30):
            r = math.radians(a)
            ex, ey = cx + math.cos(r) * rx * 0.92, cy + math.sin(r) * ry * 0.92
            if ey < cy + 3:
                lz.pintar(elipse(ex, ey, 1.7, 1.6), c, borde=False, capa="pelo")
        if est == "largo":
            lz.pintar(caja(2.5, 8, 7.5, 31, 2.5), c, borde=False, capa="pelo")
            lz.pintar(caja(sim(7.5), 8, sim(2.5), 31, 2.5), c, borde=False, capa="pelo")
    elif d == "espalda":
        cx, cy, rx, ry = 13, 10 - vol * 0.4, (11 if grande else 10) + vol, (10.6 if grande else 9.6) + vol * 0.6
        lz.pintar(elipse(cx, cy, rx, ry), c, borde=False, capa="pelo")
        for a in range(0, 360, 30):
            r = math.radians(a)
            lz.pintar(elipse(cx + math.cos(r) * rx * 0.92, cy + math.sin(r) * ry * 0.92, 1.7, 1.6), c,
                      borde=False, capa="pelo")
        if est == "largo":
            lz.pintar(caja(3, 8, 23, 32, 4), c, borde=False, capa="pelo")
    else:
        cx, cy, rx, ry = 14.2, 8.8 - vol * 0.4, (10.6 if grande else 9.6) + vol, (8.6 if grande else 7.6) + vol * 0.6
        lz.pintar(elipse(cx, cy, rx, ry), c, borde=False, capa="pelo")
        for a in range(-150, 150, 30):
            r = math.radians(a)
            lz.pintar(elipse(cx + math.cos(r) * rx * 0.92, cy + math.sin(r) * ry * 0.92, 1.7, 1.6), c,
                      borde=False, capa="pelo")
        lz.pintar(caja(15, 10, 22.5, 18.5 if grande else 16.5, 3), c, borde=False, capa="pelo")
        if est == "largo":
            lz.pintar(caja(14, 10, 22, 32, 3.5), c, borde=False, capa="pelo")


def puntas_arriba(lz, c, d):
    if d == "frente":
        cx, cy, rx, ry, angs = 13.5, 8.6, 12, 9, (-168, -146, -120, -62, -36, -12)
    elif d == "espalda":
        cx, cy, rx, ry, angs = 13, 10, 12, 11.2, (-168, -146, -120, -62, -36, -12, 18, 162)
    else:
        cx, cy, rx, ry, angs = 14.2, 8.8, 11.6, 9.2, (-160, -132, -104, -62, -34, -8, 20, 44)
    for a in angs:
        r = math.radians(a)
        punta(lz, c, cx + math.cos(r) * rx * 0.86, cy + math.sin(r) * ry * 0.86,
              math.atan2(math.cos(r), -math.sin(r)), 3.2, 1.8)


def flequillo(lz, c, d, est, largo=1.0):
    if d == "frente":
        for x, y, ang, l in ((4.6, 12, 3.35, 6.4), (7.2, 12.6, 3.25, 6.8), (9.6, 12.9, 3.12, 6.2),
                             (12.2, 13.1, 3.2, 7), (14.8, 13, 3.05, 6.4), (17.4, 12.7, 3.1, 6.8),
                             (20.2, 12.2, 2.95, 6.4)):
            punta(lz, c, x, y, ang, l * largo, 1.35, borde="abajo")
        if est in ("anime", "largo"):
            punta(lz, c, 3.4, 15.5, 3.02, 6, 1.5, borde="abajo")
            punta(lz, c, sim(3.4), 15.5, -3.02, 6, 1.5, borde="abajo")
    elif d == "lado":
        for x, y, ang, l in ((4.4, 11.4, 3.55, 5), (6.8, 11.8, 3.4, 5.4), (9.2, 12, 3.25, 5),
                             (11.6, 12, 3.15, 4.6), (14, 11.8, 3.1, 4)):
            punta(lz, c, x, y, ang, l * largo, 1.35, borde="abajo")
        if est in ("anime", "largo"):
            punta(lz, c, 17, 16.5, 3.0, 5.4, 1.5, borde="abajo")


MECHAS = {
    "frente": ((10, 3, 7, 8), (13, 2, 12, 7), (15, 3, 17, 8), (19, 4, 21, 8), (7, 6, 5, 10), (12, 9, 10, 12),
               (17, 9, 19, 11), (6, 11, 6, 14), (20, 11, 20, 14), (9, 11, 8, 13), (16, 11, 17, 13)),
    "espalda": ((9, 3, 6, 9), (13, 2, 12, 9), (17, 3, 20, 9), (8, 11, 7, 16), (13, 11, 13, 17), (18, 11, 19, 16),
                (10, 17, 11, 20), (16, 17, 15, 20)),
    "lado": ((11, 2, 8, 7), (15, 2, 15, 8), (19, 3, 21, 8), (22, 9, 22, 13), (18, 10, 19, 14), (8, 9, 6, 11)),
}
BRILLOS = {
    "frente": ((4, 10, 5, 9), (7, 8, 9, 8), (11, 7, 12, 7), (14, 7, 15, 7), (17, 8, 19, 8), (21, 9, 22, 10),
               (8, 9, 8, 10), (13, 8, 13, 9), (18, 9, 18, 10), (10, 4, 10, 4), (16, 4, 17, 4)),
    "espalda": ((5, 9, 6, 8), (8, 8, 10, 7), (12, 7, 14, 7), (16, 7, 18, 8), (20, 8, 21, 9), (9, 9, 9, 10),
                (15, 8, 15, 9), (11, 4, 11, 4), (16, 4, 16, 4)),
    "lado": ((5, 9, 6, 8), (8, 8, 10, 7), (12, 7, 14, 7), (16, 7, 18, 8), (20, 8, 21, 9), (10, 8, 10, 9),
             (17, 9, 17, 10), (12, 4, 13, 4)),
}


def mechas(lz, c, d):
    for seg in MECHAS[d]:
        linea(lz, c, trazo(*seg), 0)
    for seg in BRILLOS[d]:
        linea(lz, c, trazo(*seg), 3)


def ahoge(lz, c, d):
    x = 11 if d != "lado" else 13
    for dx, y in ((0, -1), (0, -2), (1, -3), (2, -3)):
        lz.mechon(x + dx, y, tonos(c)[1])


def malla(lz, d):
    m = lz.pelo & (YY < (13 if d == "espalda" else 10.5))
    lz.pintar(m, (232, 232, 236), ("esfera", 11, 2, 12, 9), borde="abajo")
    lz.rgb[m & ((XX + YY) % 3 < 1)] = tonos((232, 232, 236))[1]


def gorra(lz, d):
    if d == "frente":
        lz.pintar(elipse(13, 5.6, 9.8, 5.8), GUINDA, ("esfera", 10, 3, 10, 8))
        lz.pintar(caja(2.8, 8.6, 23.2, 10.6, 1), GUINDA, ("cil", 12, 12))
        lz.px(12, 3, (240, 238, 230)); lz.px(13, 3, (240, 238, 230))
    elif d == "espalda":
        lz.pintar(elipse(13, 6.2, 9.8, 6.4), GUINDA, ("esfera", 10, 3, 10, 8))
        lz.pintar(caja(10, 10.5, 16, 12, 0.5), (90, 20, 34), borde=False)
    else:
        lz.pintar(elipse(14, 5.6, 9.2, 5.8), GUINDA, ("esfera", 10, 3, 10, 8))
        lz.pintar(caja(0.5, 8.6, 9, 10.6, 1), GUINDA, ("cil", 5, 6))


def sombrero(lz, d, pluma):
    gris = (62, 62, 70)
    cx = 13 if d != "lado" else 13.6
    lz.pintar(elipse(cx, 6.4, 12.4, 2), gris, ("esfera", cx - 2, 5, 13, 5))
    lz.pintar(caja(cx - 6.5, -1.5, cx + 6.5, 6, 2.5), gris, ("cil", cx - 1, 8))
    lz.pintar(caja(cx - 6.5, 3.6, cx + 6.5, 5.4), (30, 30, 36), borde=False)
    if pluma and d != "espalda":
        x = int(cx) + 3
        lz.px(x, 3, (60, 120, 200)); lz.px(x + 1, 3, (60, 120, 200)); lz.px(x + 1, 2, (200, 60, 120))


def pelo_completo(lz, p, d):
    c, est = p["pelo"], p["peinado"]
    if est == "gorra":
        melena(lz, c, d, "corto")
        flequillo(lz, c, d, "corto", 0.7)
        resombrear(lz, c, 11, 4, 12)
        gorra(lz, d)
        return
    if est == "atras":                                   # engominado hacia atrás: frente despejada
        if d == "frente":
            lz.pintar(elipse(13, 6.2, 9.6, 5.4), c, borde=False, capa="pelo")
            lz.pintar(caja(3.4, 6, 5.8, 12.5, 1.2), c, borde=False, capa="pelo")
            lz.pintar(caja(sim(5.8), 6, sim(3.4), 12.5, 1.2), c, borde=False, capa="pelo")
        elif d == "espalda":
            lz.pintar(elipse(13, 9.4, 9.8, 9.2), c, borde=False, capa="pelo")
        else:
            lz.pintar(elipse(15, 6.6, 9, 5.6), c, borde=False, capa="pelo")
            lz.pintar(caja(15, 8, 21.5, 15, 3), c, borde=False, capa="pelo")
        resombrear(lz, c, 11, 4, 12)
        for seg in (((8, 3, 16, 3), (7, 5, 18, 5)) if d != "espalda" else ((9, 4, 8, 10), (13, 3, 13, 11))):
            linea(lz, c, trazo(*seg), 0)
        return
    if est == "peinado":
        if d == "frente":
            lz.pintar(elipse(13, 8.2, 9.6, 7), c, borde=False, capa="pelo")
            lz.pintar(caja(3.6, 9, 6.6, 15, 1.5), c, borde=False, capa="pelo")
            lz.pintar(caja(sim(6.6), 9, sim(3.6), 15, 1.5), c, borde=False, capa="pelo")
            punta(lz, c, 9, 9.5, 2.2, 7, 2.4, borde="abajo")
            punta(lz, c, 15.5, 9, 1.9, 9, 2.6, borde="abajo")
        elif d == "espalda":
            lz.pintar(elipse(13, 9.4, 9.8, 9.2), c, borde=False, capa="pelo")
        else:
            lz.pintar(elipse(14, 8.4, 9.4, 7.2), c, borde=False, capa="pelo")
            lz.pintar(caja(15, 10, 21.5, 16, 3), c, borde=False, capa="pelo")
            punta(lz, c, 8, 9.5, 2.5, 6, 2.2, borde="abajo")
        resombrear(lz, c, 11, 4, 12)
        segs = ((10, 3, 9, 7), (15, 3, 16, 7)) if d != "espalda" else ((9, 4, 8, 10), (13, 3, 13, 11), (17, 4, 18, 10))
        for seg in segs:
            linea(lz, c, trazo(*seg), 0)
        if p.get("sombrero"):
            sombrero(lz, d, p.get("pluma"))
        return
    melena(lz, c, d, est)
    if est == "anime":
        puntas_arriba(lz, c, d)
    if d != "espalda":
        flequillo(lz, c, d, est)
    resombrear(lz, c, 11, 3.5, 12.5 if d != "espalda" else 13.5)
    mechas(lz, c, d)
    if est == "anime":
        ahoge(lz, c, d)
    if p.get("malla"):
        malla(lz, d)
    if p.get("sombrero"):
        arriba = lz.pelo & (YY < 5)
        lz.a &= ~arriba
        lz.pelo &= ~arriba
        sombrero(lz, d, p.get("pluma"))


# ---------------------------------------------------------------- cara
def cara(lz, p, d):
    piel = p["piel"]
    if d == "frente":
        lz.pintar(elipse(4.6, 18.5, 1.4, 1.9), piel, capa="piel")
        lz.pintar(elipse(sim(4.6), 18.5, 1.4, 1.9), piel, capa="piel")
        m = caja(4.9, 11, 21.1, 23.6, 6.5) if p.get("redonda") else caja(5.6, 11, 20.4, 23, 5)
        lz.pintar(m, piel, borde=False, capa="piel")
        der = np.zeros_like(m)
        der[:, :-1] = ~m[:, 1:]
        lz.rgb[m & der] = tonos(piel)[1]
    elif d == "lado":
        lz.pintar(caja(4.6, 11, 16.5, 23, 4.5) | elipse(12, 15, 6.6, 6.6), piel, borde=False, capa="piel")
        lz.px(4, 19, piel)
        lz.pintar(elipse(16.4, 18.4, 1.3, 1.8), piel, capa="piel")
    else:
        lz.pintar(elipse(3.6, 17.5, 1.3, 1.8), piel, capa="piel")
        lz.pintar(elipse(sim(3.6), 17.5, 1.3, 1.8), piel, capa="piel")


def bigote(lz, p, d):
    c = tonos(p["pelo"])[1]
    pts = {"frente": ((10, 21), (11, 21), (12, 21), (13, 21), (14, 21), (15, 21), (10, 22), (15, 22)),
           "lado": ((5, 21), (6, 21), (7, 21), (5, 22))}[d]
    for x, y in pts:
        lz.px(x, y, c)


def ojos(lz, p, d):
    bajo = np.zeros_like(lz.pelo)
    bajo[1:, :] = lz.pelo[:-1, :]
    lz.rgb[bajo & lz.piel] = tonos(p["piel"])[1]
    y0, iris, iris_bajo = 16, (64, 60, 78), (128, 124, 142)
    if d == "frente":
        for x0 in (6, 14):
            for x in range(x0 + 1, x0 + 5):
                lz.px(x, y0, OUT)
                lz.px(x, y0 + 1, OJO); lz.px(x, y0 + 2, OJO)
                lz.px(x, y0 + 3, iris); lz.px(x, y0 + 4, iris_bajo)
            lz.px(x0 + 3, y0 + 1, (255, 255, 255)); lz.px(x0 + 3, y0 + 2, (214, 214, 224))
            lz.px(x0 + 2, y0 + 3, (150, 146, 164))
            if p.get("duerme"):
                for x in range(x0 + 1, x0 + 5):
                    for y in range(y0, y0 + 5):
                        lz.px(x, y, p["piel"])
                    lz.px(x, y0 + 3, OUT)
                lz.px(x0 + 1, y0 + 2, OUT); lz.px(x0 + 4, y0 + 2, OUT)
            elif p.get("celular") or p.get("laptop") or p.get("lee"):     # mirada hacia abajo
                for x in range(x0 + 1, x0 + 5):
                    lz.px(x, y0, tonos(p["piel"])[1]); lz.px(x, y0 + 1, OUT)
                lz.px(x0 + 3, y0 + 2, (255, 255, 255))
        if p.get("lentes"):
            for x0 in (6, 14):
                for x in range(x0, x0 + 6):
                    lz.px(x, y0 - 1, MARCO); lz.px(x, y0 + 5, MARCO)
                for y in range(y0 - 1, y0 + 6):
                    lz.px(x0, y, MARCO); lz.px(x0 + 5, y, MARCO)
            for x in (5, 12, 13, 20):
                lz.px(x, y0, MARCO)
    elif d == "lado":
        for x in (5, 6, 7):
            lz.px(x, y0, OUT)
            lz.px(x, y0 + 1, OJO); lz.px(x, y0 + 2, OJO)
            lz.px(x, y0 + 3, iris); lz.px(x, y0 + 4, iris_bajo)
        lz.px(7, y0 + 1, (255, 255, 255)); lz.px(7, y0 + 2, (214, 214, 224))
        if p.get("celular"):
            for x in (5, 6, 7):
                lz.px(x, y0, tonos(p["piel"])[1]); lz.px(x, y0 + 1, OUT)
            lz.px(6, y0 + 2, (255, 255, 255))
        if p.get("lentes"):
            for x in range(4, 10):
                lz.px(x, y0 - 1, MARCO); lz.px(x, y0 + 5, MARCO)
            for y in range(y0 - 1, y0 + 6):
                lz.px(4, y, MARCO); lz.px(9, y, MARCO)
            for x in range(10, 16):
                lz.px(x, y0, MARCO)
    if p.get("cara"):
        cara_gesto(lz, p, d, y0)
    if p["peinado"] == "anime":
        t = tonos(p["pelo"])
        pts = {"frente": ((9, 15, 2), (9, 16, 1), (12, 15, 2), (12, 16, 1), (16, 15, 2), (16, 16, 1), (19, 15, 1)),
               "lado": ((5, 15, 2), (5, 16, 1), (8, 15, 1))}[d]
        for x, y, k in pts:
            lz.mechon(x, y, t[k])


def cara_gesto(lz, p, d, y0):
    """Ojos con emoción: «susto» (abiertos de golpe), «dolor» (apretados) o «cansado» (párpados caídos)."""
    ojos_x = ((7, 10), (15, 18)) if d == "frente" else ((5, 7),)
    piel = p["piel"]
    for k, (xa, xb) in enumerate(ojos_x):
        for x in range(xa, xb + 1):
            for y in range(y0, y0 + 5):
                lz.px(x, y, piel)
        if p["cara"] == "susto":
            for x in range(xa, xb + 1):
                for y in range(y0, y0 + 5):
                    lz.px(x, y, (250, 250, 250))
                lz.px(x, y0 - 1, OUT)
                lz.px(x, y0 + 5, OUT)
            for y in range(y0, y0 + 5):
                lz.px(xa - 1, y, OUT)
                lz.px(xb + 1, y, OUT)
            c = (xa + xb) / 2
            lz.px(c, y0 + 2, OUT)
            lz.px(c, y0 + 3, OUT)
        elif p["cara"] == "dolor":                     # «> <»
            hacia = 1 if (d == "frente" and k == 0) or d == "lado" else -1
            a, b = (xa, xb) if hacia > 0 else (xb, xa)
            for x, y in trazo(a, y0, b, y0 + 2) + trazo(b, y0 + 2, a, y0 + 4):
                lz.px(x, y, OUT)
        else:                                          # cansado: el párpado pesa, mira hacia abajo
            for x in range(xa, xb + 1):
                lz.px(x, y0 + 2, OUT)
                lz.px(x, y0 + 3, OJO)
                lz.px(x, y0 + 4, (64, 60, 78))
            lz.px(xa, y0 + 1, OUT)
            lz.px(xb, y0 + 1, OUT)


# ---------------------------------------------------------------- cuerpo
def piernas(lz, p, f, d):
    pa, za = p["pantalon"], p.get("zapato", (30, 30, 36))
    if d == "lado":
        z = (0, 3.5, -3.5)[f]
        for dx, k in ((z, 0.78), (-z, 1.0)):
            c = tuple(int(v * k) for v in pa)
            zc = tuple(int(v * k) for v in za)
            lz.pintar(poligono([(10, 38), (15.5, 38), (15.5 + dx, 46.5), (10 + dx, 46.5)]), c, ("cil", 12 + dx, 4))
            if p.get("short"):
                for y0, y1, col in ((41.5, 44.2, p["piel"]), (44.2, 46.5, p["medias"])):
                    a, b = dx * (y0 - 38) / 8.5, dx * (y1 - 38) / 8.5
                    col = tuple(int(v * k) for v in col)
                    lz.pintar(poligono([(10 + a, y0), (15.5 + a, y0), (15.5 + b, y1), (10 + b, y1)]), col,
                              ("cil", 12 + dx, 4), borde=False)
            lz.pintar(caja(6.8 + dx, 46, 15.2 + dx, 51.5, 1.8), zc, ("cil", 11 + dx, 6))
            for x in range(int(7.5 + dx), int(15 + dx)):
                lz.px(x, 49, (236, 236, 236) if k == 1.0 else (180, 180, 184))
        return
    sube = ((0, 0), (2, 0), (0, 2))[f]
    lz.pintar(caja(6.5, 37, 19.5, 41.5, 1.5), pa, ("cil", 12, 9))
    for (x0, x1), s in zip(((6.8, 11.8), (14.2, 19.2)), sube):
        lz.pintar(caja(x0, 40, x1, 46.5 - s, 1), pa, ("cil", (x0 + x1) / 2 - 0.5, 4))
        if p.get("short"):
            lz.pintar(caja(x0 + 0.3, 41.8, x1 - 0.3, 44.2 - s), p["piel"], ("cil", (x0 + x1) / 2 - 0.5, 4), borde=False)
            lz.pintar(caja(x0 + 0.3, 44.2 - s, x1 - 0.3, 46.5 - s), p["medias"], ("cil", (x0 + x1) / 2 - 0.5, 4),
                      borde=False)
        lz.pintar(caja(x0 - 2, 46 - s, x1 + 0.4 if x0 < 12 else x1 + 2, 51.5 - s, 1.8), za,
                  ("cil", (x0 + x1) / 2, 6))
        for x in range(int(x0 - 1), int(x1 + 1)):
            lz.px(x, 49 - s, (236, 236, 236))
        if d == "frente":
            lz.px(int((x0 + x1) / 2), 47 - s, (226, 226, 230))


# rodilla y pie de la pierna que patea en cada cuadro: preparar (atrás), golpe, seguir de largo
PATADA = {"lado": (((13.5, 44.5), (19.5, 45.5)), ((9.5, 44), (5, 47.5)), ((8.5, 42), (3.5, 38.5))),
          "frente": (((17, 45), (17.3, 47.5)), ((17, 44.5), (17.5, 47.5)), ((17, 43), (17.5, 41.5))),
          "espalda": (((17, 45), (17.5, 46.5)), ((17, 44.5), (17.5, 43.5)), ((17, 43), (17.5, 40)))}
SUELA = {"frente": (0, 1, 1), "espalda": (1, 0, 0)}           # cuándo se ve la suela (pie hacia la cámara)


def patada(lz, p, f, d):
    """Una pierna firme y la otra se echa atrás, golpea el balón y sigue de largo."""
    pa, za = p["pantalon"], p.get("zapato", (30, 30, 36))
    if d == "lado":
        lz.pintar(poligono([(10, 38), (15.5, 38), (16, 46.5), (10.5, 46.5)]), pa, ("cil", 12.5, 4))
        if p.get("short"):
            lz.pintar(poligono([(10.3, 41.5), (15.6, 41.5), (15.8, 44.2), (10.5, 44.2)]), p["piel"], borde=False)
            lz.pintar(poligono([(10.5, 44.2), (15.8, 44.2), (16, 46.5), (10.7, 46.5)]), p["medias"], borde=False)
        lz.pintar(caja(7.3, 46, 15.7, 51.5, 1.8), za, ("cil", 11.5, 6))
        for x in range(8, 15):
            lz.px(x, 49, (236, 236, 236))
        cadera = (12.5, 39.5)
    else:
        x0, x1 = 6.8, 11.8
        lz.pintar(caja(6.5, 37, 19.5, 41.5, 1.5), pa, ("cil", 12, 9))
        lz.pintar(caja(x0, 40, x1, 46.5), pa, ("cil", 9, 4))
        if p.get("short"):
            lz.pintar(caja(x0 + 0.3, 41.8, x1 - 0.3, 44.2), p["piel"], ("cil", 9, 4), borde=False)
            lz.pintar(caja(x0 + 0.3, 44.2, x1 - 0.3, 46.5), p["medias"], ("cil", 9, 4), borde=False)
        lz.pintar(caja(x0 - 2, 46, x1 + 0.4, 51.5, 1.8), za, ("cil", 9, 6))
        for x in range(int(x0 - 1), int(x1 + 1)):
            lz.px(x, 49, (236, 236, 236))
        cadera = (16.7, 40.5)
    rodilla, pie = PATADA[d][f]
    suela = d == "lado" or SUELA[d][f]
    if not suela:                                       # el pie se aleja: queda detrás de la pierna
        lz.pintar(elipse(pie[0], pie[1], 2.6, 2), za)
    pierna = tramo(cadera, rodilla, 2.7) | tramo(rodilla, pie, 2.4) | elipse(rodilla[0], rodilla[1], 2.5, 2.5)
    cil = ("cil", (cadera[0] + pie[0]) / 2, 4)
    lz.pintar(pierna, p["piel"] if p.get("short") else pa, cil)        # una sola pieza, un solo contorno
    if p.get("short"):
        muslo = (cadera[0] + (rodilla[0] - cadera[0]) * 0.55, cadera[1] + (rodilla[1] - cadera[1]) * 0.55)
        tobillo = (rodilla[0] + (pie[0] - rodilla[0]) * 0.4, rodilla[1] + (pie[1] - rodilla[1]) * 0.4)
        lz.pintar(pierna & (tramo(cadera, muslo, 3.2) | elipse(cadera[0], cadera[1], 3.2, 2.5)), pa, cil, borde=False)
        lz.pintar(pierna & tramo(tobillo, pie, 3.2), p["medias"], cil, borde=False)
    if d == "lado":
        lz.pintar(elipse(pie[0] - 1, pie[1] + 1, 3.6, 2.3), za)
        lz.px(int(pie[0] - 1), int(pie[1] + 2), (236, 236, 236))
    elif suela:
        lz.pintar(elipse(pie[0], pie[1], 3.3, 2.8), za)
        lz.pintar(elipse(pie[0], pie[1], 2.1, 1.7), (224, 224, 228), borde=False)


# piernas al montar al Tigre (de perfil, mirando a la izquierda): cadera, rodilla, pie; la de lejos y la de cerca
MONTA_PIERNAS = (((13.5, 39.5), (9.5, 42), (16, 45.5)), ((12.5, 39.5), (6, 40.5), (11, 47))), \
                (((13.5, 39.5), (9.5, 46), (18.5, 49.5)), ((12.5, 39.5), (6.5, 45.5), (16, 49.5))), \
                (((13.5, 39.5), (9, 46), (18.5, 49.5)), ((12.5, 39.5), (6, 45.5), (16, 49.5)))
# brazos (hombro, codo, mano), lejos y cerca: con el chute en alto al saltar y montado; abajo al clavarlo
MONTA_BRAZOS = (((14, 25), (8, 19), (2.5, 9.5)), ((12.5, 25), (4, 19.5), (0, 9.5))), \
               (((14, 25), (8.5, 18.5), (3, 8.5)), ((12.5, 25), (4.5, 19), (0.5, 8.5))), \
               (((14, 25), (11, 31), (9.5, 38.5)), ((12.5, 25), (7.5, 30.5), (8, 38.5)))


def montado(lz, p, f):
    """Piernas de rodillas sobre el lomo del Tigre (o recogidas en el salto, f=0)."""
    pa, za = p["pantalon"], p.get("zapato", (30, 30, 36))
    for k, (cadera, rodilla, pie) in enumerate(MONTA_PIERNAS[f]):
        tono = 0.78 if k == 0 else 1.0
        col = tuple(int(c * tono) for c in (p["piel"] if p.get("short") else pa))
        pierna = tramo(cadera, rodilla, 2.7) | tramo(rodilla, pie, 2.4) | elipse(rodilla[0], rodilla[1], 2.5, 2.5)
        lz.pintar(pierna, col, ("cil", (cadera[0] + pie[0]) / 2, 4))
        if p.get("short"):
            lz.pintar(pierna & tramo(cadera, rodilla, 3.2), tuple(int(c * tono) for c in pa), borde=False)
        lz.pintar(elipse(pie[0] + 1, pie[1], 2.8, 2.0), tuple(int(c * tono) for c in za))


MONTA_FRENTE = (((5.1, 25.5), (1, 15), (11, 2.5)), ((20.9, 25.5), (25, 15), (15, 2.5))), \
               (((5.1, 25.5), (1.5, 14.5), (11.2, 2)), ((20.9, 25.5), (24.5, 14.5), (14.8, 2))), \
               (((5.1, 25.5), (2.5, 31.5), (11.4, 37)), ((20.9, 25.5), (23.5, 31.5), (14.6, 37)))


def montado_frente(lz, p, f):
    """De frente: de rodillas sobre el lomo (las piernas se acortan hacia ti) o recogidas en el salto."""
    pa, za = p["pantalon"], p.get("zapato", (30, 30, 36))
    for x in (9.2, 16.8):
        rodilla = (x + (x - 13) * 0.15, 45.5 if f else 43)
        pierna = tramo((x, 38.5), rodilla, 3.0) | elipse(rodilla[0], rodilla[1], 3.0, 2.6)
        lz.pintar(pierna, p["piel"] if p.get("short") else pa, ("cil", x - 0.5, 4))
        if not f:
            lz.pintar(elipse(rodilla[0], rodilla[1] + 4, 2.8, 2.0), za)


def monta(nombre):
    """De perfil: 0 salta con el chute en alto, 1 montado alzándolo, 2 montado clavándolo (las dos manos)."""
    p = REPARTO[nombre]
    manga = p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"]
    cuadros = []
    for f in range(3):
        lejos, cerca = MONTA_BRAZOS[f]
        atras = Lienzo()
        sombra = tuple(int(c * 0.78) for c in p["ropa"])
        brazo(atras, sombra, lejos[0], lejos[1], 1.8)
        brazo(atras, tuple(int(c * 0.78) for c in manga), lejos[1], lejos[2], 1.7)
        cuerpo = sprite(dict(p, monta=f, sin_brazo=True), "izquierda")
        frente = Lienzo()
        brazo(frente, p["ropa"], cerca[0], cerca[1], 1.8)
        brazo(frente, manga, cerca[1], cerca[2], 1.7)
        frente.pintar(elipse(cerca[2][0], cerca[2][1], 2.2, 2.0), p["piel"])
        s = atras.superficie()
        s.blit(cuerpo, (0, 0))
        s.blit(frente.superficie(), (0, 0))
        cuadros.append(s)
    volteados = [pygame.transform.flip(s, True, False) for s in cuadros]
    frente = []
    for f in range(3):                                   # de frente: montado detrás de la cabeza del Tigre
        brazos = MONTA_FRENTE[f]
        s = sprite(dict(p, monta=f, alza=["izq", "der"]), "frente")
        lz = Lienzo()
        for hombro, codo, mano in brazos:
            brazo(lz, p["ropa"], hombro, codo, 1.8)
            brazo(lz, manga, codo, mano, 1.7)
            lz.pintar(elipse(mano[0], mano[1], 2.1, 1.9), p["piel"])
        s.blit(lz.superficie(), (0, 0))
        frente.append(s)
    return frente + cuadros + cuadros + volteados       # filas: frente, izquierda, espalda, derecha


DUELE_BRAZOS = (((14, 25), (10, 19), (6, 13)), ((12.5, 25), (5, 21), (1, 15))), \
               (((14, 25), (11, 33), (8.5, 41)), ((12.5, 25), (8, 34), (5, 41.5))), \
               (((14, 25), (11, 33.5), (9, 41.5)), ((12.5, 25), (8.5, 34.5), (5.5, 42)))


DUELE_FRENTE = (((5.1, 25.5), (0, 19), (-2, 11)), ((20.9, 25.5), (26, 19), (28, 11))), \
               (((5.1, 25.5), (2.5, 35), (4, 45.5)), ((20.9, 25.5), (23.5, 35), (22, 45.5))), \
               (((5.1, 25.5), (2, 35.5), (3.5, 46)), ((20.9, 25.5), (24, 35.5), (22.5, 46)))


# ---------------------------------------------------------------- caídas (el clímax: el Tigre los bota)
def cae_nombres():
    return (["bryan", "tesista", "willy", "darcy", "chais", "crackpi"] + [f"estudiante_{v:02d}" for v in range(N_ESTUDIANTES)]
            + [f"futbol_0_{v}" for v in range(5)] + ["clase_" + c for c in CLASE])


def _pieza(lz, p, puntos, radios, tono=1.0):
    """Una pierna (cadera, rodilla, pie) de un solo trazo, con el zapato."""
    col = tuple(int(c * tono) for c in (p["piel"] if p.get("short") else p["pantalon"]))
    a, b, c = puntos
    m = tramo(a, b, radios[0]) | tramo(b, c, radios[1]) | elipse(b[0], b[1], radios[0], radios[0])
    lz.pintar(m, col, ("cil", (a[0] + c[0]) / 2, 4))
    if p.get("short"):
        lz.pintar(m & (tramo(a, b, radios[0] + 0.5)), tuple(int(v * tono) for v in p["pantalon"]), borde=False)


def _zapato(lz, p, x, y, tono=1.0, suela=False):
    za = tuple(int(c * tono) for c in p.get("zapato", (30, 30, 36)))
    if suela:                                             # la planta, vista de frente
        lz.pintar(elipse(x, y, 2.9, 2.6), za)
        lz.pintar(elipse(x, y + 0.3, 1.8, 1.5), (210, 210, 214), borde=False)
    else:
        lz.pintar(elipse(x, y, 2.9, 2.0), za)


def _brazos(lz, p, manga, brazos, tono=1.0):
    ropa = tuple(int(c * tono) for c in p["ropa"])
    mg = tuple(int(c * tono) for c in manga)
    for hombro, codo, mano in brazos:
        brazo(lz, ropa, hombro, codo, 1.8)
        brazo(lz, mg, codo, mano, 1.7)
        lz.pintar(elipse(mano[0], mano[1], 2.1, 1.9), tuple(int(c * (0.88 if tono < 1 else 1)) for c in p["piel"]))


def _cae_cuadro(p, manga, v, f):
    """v: frente / lado (mirando a la izquierda) / espalda.  f: 0 en el aire, 1 cae sentado, 2 en una rodilla."""
    dy = (0, 8, 5)[f]
    flags = dict(p, sin_piernas=True, cara=("susto", "dolor", "cansado")[f] if v != "espalda" else None)
    if v == "lado":
        flags["sin_brazo"] = True
    else:
        flags["alza"] = ["izq", "der"]
    cuerpo = sprite(flags, "izquierda" if v == "lado" else v)
    atras, piernas, adelante = Lienzo(), Lienzo(), Lienzo()
    hy = 39.5 + dy                                        # la cadera baja cuando se sienta o se arrodilla
    if v == "lado":
        if f == 0:                                        # encogido en el aire, brazos al aire
            _pieza(piernas, p, ((13.5, hy), (9.5, 42), (16, 45.5)), (2.7, 2.4), 0.8)
            _zapato(piernas, p, 17, 45.5, 0.8)
            _pieza(piernas, p, ((12.5, hy), (6, 40.5), (11, 47)), (2.7, 2.4))
            _zapato(piernas, p, 12, 47)
            _brazos(atras, p, manga, [((14, 25), (12, 17), (14, 10))], 0.78)
            _brazos(adelante, p, manga, [((12.5, 25), (5, 20), (0, 13))])
        elif f == 1:                                      # sentado de golpe: piernas adelante, manos atrás
            _pieza(piernas, p, ((13.5, hy), (7, 45.5), (0.5, 49.5)), (2.7, 2.4), 0.8)
            _zapato(piernas, p, -0.5, 49.5, 0.8)
            _pieza(piernas, p, ((12.5, hy), (5.5, 46.5), (-1.5, 51)), (2.7, 2.4))
            _zapato(piernas, p, -2.5, 51)
            _brazos(atras, p, manga, [((14, 25 + dy), (18.5, 39), (21, 46.5))], 0.78)
            _brazos(adelante, p, manga, [((12.5, 25 + dy), (16.5, 40), (19, 48))])
        else:                                             # una rodilla en el piso, la otra pierna adelante
            _pieza(piernas, p, ((13.5, hy), (13, 51), (20, 51.5)), (2.7, 2.4), 0.8)
            _zapato(piernas, p, 21, 51, 0.8)
            _pieza(piernas, p, ((12.5, hy), (5.5, 44), (5.5, 51)), (2.7, 2.4))
            _zapato(piernas, p, 4.5, 51.5)
            _brazos(atras, p, manga, [((14, 25 + dy), (15.5, 36), (16, 42))], 0.78)
            _brazos(adelante, p, manga, [((12.5, 25 + dy), (8, 34), (6, 41))])
    else:
        frente = v == "frente"
        if f == 0:                                        # en el aire: piernas recogidas, brazos arriba
            for x in (9.2, 16.8):
                rod = (x + (x - 13) * 0.15, 43)
                _pieza(piernas, p, ((x, 38.5), rod, rod), (3.0, 3.0))
                _zapato(piernas, p, rod[0], rod[1] + 4.5)
            _brazos(adelante, p, manga, [((5.1, 25.5), (0, 19), (-2, 11)), ((20.9, 25.5), (26, 19), (28, 11))])
        elif f == 1:                                      # sentado: manos apoyadas atrás
            if frente:
                for x, sx in ((9, 6.5), (17, 19.5)):      # las piernas vienen hacia ti: se ven las suelas
                    _pieza(piernas, p, ((x, hy), (sx, hy + 3), (sx, hy + 4)), (3.2, 3.0))
                    _zapato(piernas, p, sx, hy + 5, suela=True)
            _brazos(atras, p, manga, [((5.1, 25.5 + dy), (1, 40), (0, 47)), ((20.9, 25.5 + dy), (25, 40), (26, 47))])
        else:                                             # en una rodilla
            if frente:
                _pieza(piernas, p, ((9, hy), (8, hy + 3), (8, hy + 7)), (3.0, 2.6))
                _zapato(piernas, p, 8, hy + 8)
                _pieza(piernas, p, ((17, hy), (18, hy + 6), (18, hy + 6.5)), (3.0, 2.8))
            else:
                _pieza(piernas, p, ((9, hy), (8, hy + 5), (8, hy + 7)), (3.0, 2.6))
                _zapato(piernas, p, 8, hy + 8)
                _zapato(piernas, p, 18, hy + 7, suela=True)
            _brazos(adelante, p, manga, [((5.1, 25.5 + dy), (2.5, 34), (7, 42)), ((20.9, 25.5 + dy), (23.5, 34), (19, 43))])
    s = atras.superficie()
    s.blit(piernas.superficie(), (0, 0))
    s.blit(cuerpo, (0, dy))
    s.blit(adelante.superficie(), (0, 0))
    return s


def cae(nombre):
    """Hoja de caída: filas frente, izquierda, espalda, derecha; cuadros en el aire, sentado de golpe, en una rodilla."""
    p = REPARTO[nombre]
    manga = p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"]
    filas = {v: [_cae_cuadro(p, manga, v, f) for f in range(3)] for v in ("frente", "lado", "espalda")}
    der = [pygame.transform.flip(s, True, False) for s in filas["lado"]]
    return filas["frente"] + filas["lado"] + filas["espalda"] + der


def duele(nombre):
    """El zarpazo del Tigre Supremo, de perfil: 0 sale volando (susto), 1 y 2 a gatas sin poder pararse."""
    p = REPARTO[nombre]
    manga = p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"]
    cuadros = []
    for f, cara in enumerate(("susto", "cansado", "dolor")):
        lejos, cerca = DUELE_BRAZOS[f]
        atras = Lienzo()
        brazo(atras, tuple(int(c * 0.78) for c in p["ropa"]), lejos[0], lejos[1], 1.8)
        brazo(atras, tuple(int(c * 0.78) for c in manga), lejos[1], lejos[2], 1.7)
        atras.pintar(elipse(lejos[2][0], lejos[2][1], 2.0, 1.8), tuple(int(c * 0.85) for c in p["piel"]))
        cuerpo = sprite(dict(p, monta=0 if f == 0 else 1, sin_brazo=True, cara=cara), "izquierda")
        frente = Lienzo()
        brazo(frente, p["ropa"], cerca[0], cerca[1], 1.8)
        brazo(frente, manga, cerca[1], cerca[2], 1.7)
        frente.pintar(elipse(cerca[2][0], cerca[2][1], 2.2, 2.0), p["piel"])
        s = atras.superficie()
        s.blit(cuerpo, (0, 0))
        s.blit(frente.superficie(), (0, 0))
        cuadros.append(s)
    volteados = [pygame.transform.flip(s, True, False) for s in cuadros]
    frente = []
    for f, cara in enumerate(("susto", "cansado", "dolor")):     # de frente: vuela hacia ti, luego a gatas
        s = sprite(dict(p, monta=0 if f == 0 else 1, alza=["izq", "der"], cara=cara), "frente")
        lz = Lienzo()
        for hombro, codo, mano in DUELE_FRENTE[f]:
            brazo(lz, p["ropa"], hombro, codo, 1.8)
            brazo(lz, manga, codo, mano, 1.7)
            lz.pintar(elipse(mano[0], mano[1], 2.2, 1.8), p["piel"])
        s.blit(lz.superficie(), (0, 0))
        frente.append(s)
    return frente + cuadros + cuadros + volteados


def tramo(a, b, r):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1
    nx, ny = -dy / n * r, dx / n * r
    return poligono([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)])


def en_mano(lz, p, hx, hy):
    if p.get("libro"):
        lz.pintar(caja(hx - 2.6, hy - 5.5, hx + 2.6, hy + 1, 0.6), (150, 40, 40), ("cil", hx - 1, 3))
        for y in range(int(hy - 4.5), int(hy + 1)):
            lz.px(hx - 2, y, (240, 230, 210))
    if p.get("micro"):
        lz.pintar(caja(hx - 0.8, hy - 4.5, hx + 0.8, hy - 0.5), (40, 40, 46), borde=False)
        lz.pintar(caja(hx - 1.7, hy - 7.2, hx + 1.7, hy - 4.2), (200, 40, 50), borde=False)
        lz.px(hx - 1, hy - 6, (250, 240, 240))
        lz.pintar(elipse(hx, hy - 8.6, 2.1, 1.9), (176, 176, 184), borde=False)
        lz.px(hx - 1, hy - 9.5, (240, 240, 246))
    if p.get("planchas"):
        lz.pintar(caja(hx - 3.6, hy - 6.2, hx + 2.8, hy + 1.8, 0.4), (250, 250, 246))
        for y in (hy - 4, hy - 2, hy):
            for x in range(int(hx - 2), int(hx + 2)):
                lz.px(x, y, (150, 150, 166))
        lz.px(hx - 2, hy - 5, GUINDA)
        lz.px(hx - 1, hy - 5, GUINDA)
    lz.pintar(elipse(hx, hy, 1.7, 1.4), p["piel"])


def brazo(lz, color, a, b, r=1.7):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1
    nx, ny = -dy / n * r, dx / n * r
    lz.pintar(poligono([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)]),
              color, ("cil", (a[0] + b[0]) / 2, 3))


def celular(lz, p, d):
    """Brazos doblados sosteniendo el celular frente al pecho."""
    ropa, negro = p["ropa"], (46, 48, 62)
    if d == "frente":
        for ex, hx in ((5.1, 11.4), (20.9, 14.6)):
            brazo(lz, ropa, (ex, 31), (hx, 32.4))
        lz.pintar(caja(10.2, 26.2, 15.8, 32.8, 0.8), negro)
        for x in range(11, 15):
            lz.px(x, 26, (150, 220, 232))
        lz.px(11, 27, (130, 132, 148))
        for hx in (11.1, 14.9):
            lz.pintar(elipse(hx, 32.4, 1.6, 1.3), p["piel"])
    else:
        brazo(lz, ropa, (13, 25), (12.4, 31.5))
        brazo(lz, ropa, (12.4, 31.5), (7.2, 29.4))
        lz.pintar(caja(4.4, 25, 6.8, 30.4, 0.5), negro)
        for y in range(26, 30):
            lz.px(6, y, (150, 220, 232))
        lz.pintar(elipse(6.8, 29.4, 1.6, 1.4), p["piel"])


def torso(lz, p, f, d, brazos=None):
    ropa = p["ropa"]
    t = tonos(ropa)
    if d == "lado":
        if p.get("mochila"):
            lz.pintar(caja(16, 26, 21.8, 36.5, 2.2), p["mochila"], ("cil", 18, 5))
        if p.get("tubo"):
            brazo(lz, TUBO, (15, 37), (19.5, 17.5), 1.9)
        if p.get("capucha"):
            lz.pintar(caja(13.5, 22, 19.5, 28, 2.2), t[1], ("cil", 16, 4))
        lz.pintar(caja(8.5, 23.5, 17.5, 38, 2.5), ropa, ("cil", 11, 8))
        if p.get("chaleco"):
            lz.pintar(caja(8.7, 24.5, 17.3, 38, 2.2), p["chaleco"], ("cil", 11, 8))
            for y in (31, 34):
                for x in range(9, 17):
                    lz.px(x, y, REFLEJO)
        if p.get("abierta"):
            lz.pintar(caja(8.3, 24, 10.3, 36.5), p.get("interior", BLANCO_ROPA), borde=False)
            if p.get("corbata"):
                for y in range(25, 32):
                    lz.px(8, y, p["corbata"])
            for y in range(24, 37):
                lz.px(10, y, t[0])
        if p.get("terno"):
            lz.pintar(poligono([(8.5, 23.5), (12, 23.5), (9.5, 30)]), p.get("camisa", BLANCO_ROPA), borde=False)
            if p.get("corbata", GUINDA):
                for y in range(25, 31):
                    lz.px(8, y, p.get("corbata", GUINDA))
        if p.get("mandil"):
            lz.pintar(caja(7.5, 27, 10.5, 45, 1), BLANCO_ROPA, borde=False)
        if p.get("mochila"):
            for y in range(24, 31):
                lz.px(13, y, tonos(p["mochila"])[1])
        if p.get("celular"):
            celular(lz, p, d)
            lz.pintar(caja(10.5, 21.5, 15, 24), tonos(p["piel"])[1], borde=False)
            return
        if p.get("audifonos"):
            lz.pintar(elipse(11.5, 23.4, 1.6, 1.3), p["audifonos"])
        if p.get("sin_brazo"):                            # los brazos los pone quien arma la pose
            lz.pintar(caja(10.5, 21.5, 15, 24), tonos(p["piel"])[1], borde=False)
            return
        ang = 1.3 if p.get("jala") else -1.5 if p.get("empuja") else brazos[1] if brazos else (0, -0.45, 0.45)[f]
        hx, hy = 13, 25
        ex, ey = hx + math.sin(ang) * 11.5, hy + math.cos(ang) * 11.5
        nx, ny = math.cos(ang) * 1.9, -math.sin(ang) * 1.9
        lz.pintar(poligono([(hx - nx, hy - ny), (hx + nx, hy + ny), (ex + nx, ey + ny), (ex - nx, ey - ny)]),
                  ropa, ("cil", 12, 3))
        if (p.get("camiseta") or p.get("polo")):
            mx, my = hx + (ex - hx) * 0.4, hy + (ey - hy) * 0.4
            lz.pintar(poligono([(mx - nx, my - ny), (mx + nx, my + ny), (ex + nx, ey + ny), (ex - nx, ey - ny)]),
                      p["piel"], ("cil", 12, 3), borde=False)
            lz.pintar(poligono([(hx - nx, hy - ny), (hx + nx, hy + ny), (mx + nx, my + ny), (mx - nx, my - ny)]),
                      p["detalle"], borde=False)
            for y in range(int(hy) - 1, int(hy) + 12):
                lz.px(9, y, p["detalle"])
        lz.pintar(elipse(ex, ey + 1, 1.7, 1.6), p["piel"])
        if p.get("libro") or p.get("micro") or p.get("planchas"):
            en_mano(lz, p, ex, ey + 1)
        lz.pintar(caja(10.5, 21.5, 15, 24), tonos(p["piel"])[1], borde=False)
        return
    sw = brazos[0] if brazos else ((0, 0), (1, -1), (-1, 1))[f] if not (p.get("habla") or p.get("sentado")) else (0, 0)
    if p.get("saluda") and d == "frente":
        hx, hy = ((23.5, 13), (25.5, 14), (21.5, 13.5))[f]
        lz.pintar(poligono([(19.4, 26), (22.6, 24.5), (hx + 1.6, hy + 1), (hx - 1.6, hy + 1)]), ropa, ("cil", 21, 3))
        lz.pintar(elipse(hx, hy, 1.9, 1.9), p["piel"])
        sw = ((0, 0), (0, 0), (0, 0))[f]
    for (x0, x1), dy in zip(((3.4, 6.8), (19.2, 22.6)), sw):
        if d in ("espalda", "frente") and ("izq" if x0 < 10 else "der") in p.get("alza", ()):
            continue
        if p.get("saluda") and d == "frente" and x0 > 10:
            continue
        if d == "frente" and (p.get("laptop") or p.get("lee") or p.get("pose") or (p.get("habla") and f and x0 < 10)
                              or (p.get("bebe") and x0 > 10)):
            continue
        if p.get("celular"):
            lz.pintar(caja(x0, 24.5, x1, 32, 1.6), ropa, ("cil", (x0 + x1) / 2 - 0.5, 3))
            continue
        lz.pintar(caja(x0, 24.5 + dy, x1, 37 + dy, 1.6), ropa, ("cil", (x0 + x1) / 2 - 0.5, 3))
        if (p.get("camiseta") or p.get("polo")):
            lz.pintar(caja(x0 + 0.3, 29.5 + dy, x1 - 0.3, 37 + dy), p["piel"], ("cil", (x0 + x1) / 2 - 0.5, 3),
                      borde=False)
            for x in range(int(x0 + 0.5), int(x1)):
                lz.px(x, int(29 + dy), p["detalle"])
        lz.pintar(caja(x0 + 0.4, 36.5 + dy, x1 - 0.4, 38.8 + dy, 0.8), p["piel"])
    if d == "espalda":
        tp = tonos(p["piel"])
        lz.pintar(caja(10, 16, 16, 24), tp[1], borde=False)
        for y in range(16, 24):
            lz.px(10, y, tp[0]); lz.px(15, y, tp[0])
    lz.pintar(caja(5.5, 23, 20.5, 38, 2.5), ropa, ("cil", 12, 10))
    if d == "espalda":
        for x in range(9, 17):
            lz.px(x, 23, t[1])
        lz.px(8, 23, t[0]); lz.px(17, 23, t[0])
        if p.get("terno"):
            for x in range(10, 16):
                lz.px(x, 22, p.get("camisa", BLANCO_ROPA))
        if p.get("capucha"):
            lz.pintar(caja(7.5, 22, 18.5, 29, 3), t[1], ("cil", 12, 7))
        if p.get("camiseta"):
            for x0 in (10, 14):
                lz.pintar(caja(x0, 26, x0 + 2, 33), p["detalle"], borde=False)
            for x in range(9, 17):
                lz.px(x, 23, p["detalle"])
        if p.get("chaleco"):
            lz.pintar(caja(6, 24, 20, 38, 2.4), p["chaleco"], ("cil", 12, 10))
            for y in (30, 33):
                for x in range(7, 19):
                    lz.px(x, y, REFLEJO)
        if p.get("audifonos"):
            for x in range(9, 17):
                lz.px(x, 23, (40, 40, 46))
        if p.get("mochila"):
            m = p["mochila"]
            lz.pintar(caja(7.5, 28, 18.5, 37, 2), m, ("cil", 12, 7))
            for x in range(10, 16):
                lz.px(x, 32, tonos(m)[3])
        if p.get("tubo"):
            brazo(lz, TUBO, (5.5, 37), (19.5, 17), 2.0)
            lz.pintar(elipse(19.5, 17, 2.2, 1.6), tonos(TUBO)[3], borde=False)
        if p.get("mandil"):
            for x in range(8, 18):
                lz.px(x, 31, BLANCO_ROPA)
        if p.get("libro") or p.get("planchas"):
            en_mano(lz, p, 5.1, 37.6 + sw[0])
        return
    if p.get("abierta"):
        lz.pintar(caja(10.6, 23, 15.4, 37.5), p.get("interior", BLANCO_ROPA), borde=False)
        for y in range(24, 38):
            lz.px(10, y, t[0]); lz.px(15, y, t[0])
        if p.get("corbata"):
            lz.pintar(poligono([(12, 23.5), (14, 23.5), (14.2, 32), (13, 33.6), (11.8, 32)]), p["corbata"],
                      borde=False)
        for x in (7, 8, 9, 16, 17, 18):
            lz.px(x, 33, t[0])
        if p.get("cruz"):
            crucecita(lz)
    elif p.get("terno"):
        lz.pintar(poligono([(9.5, 23), (16.5, 23), (13, 31)]), p.get("camisa", BLANCO_ROPA), borde=False)
        if p.get("corbata", GUINDA):
            lz.pintar(poligono([(12.2, 24), (13.8, 24), (14.2, 30), (13, 32), (11.8, 30)]),
                      p.get("corbata", GUINDA), borde=False)
        else:
            lz.px(11, 23, tonos(p.get("camisa", BLANCO_ROPA))[1]); lz.px(14, 23, tonos(p.get("camisa", BLANCO_ROPA))[1])
        if p.get("cruz"):
            crucecita(lz)
        for i in range(8):
            lz.px(9 + i // 2, 24 + i, t[0]); lz.px(16 - i // 2, 24 + i, t[0])
    elif p.get("polo"):                      # cuello de polo y tapeta con botones
        cuello = tonos(ropa)[0] if sum(ropa) > 200 else tuple(min(255, c + 46) for c in ropa)
        for i in range(3):
            lz.px(10 + i, 23 + i, cuello); lz.px(15 - i, 23 + i, cuello)
            lz.px(10 + i, 24 + i, cuello); lz.px(15 - i, 24 + i, cuello)
        for y in range(25, 30):
            lz.px(12, y, cuello)
        for y in (26, 28):
            lz.px(13, y, (200, 200, 206))
    elif p.get("camiseta"):
        dt = p["detalle"]
        for i in range(4):
            lz.px(10 + i // 2 + (i > 1), 23 + i, dt); lz.px(15 - i // 2 - (i > 1), 23 + i, dt)
        lz.pintar(caja(15.2, 26.5, 18.6, 30.8, 1), BLANCO_ROPA, borde=False)
        lz.pintar(caja(15.8, 27.2, 18, 30, 0.5), (196, 32, 44), borde=False)
        lz.px(16, 28, BLANCO_ROPA); lz.px(17, 28, BLANCO_ROPA)
        for y in range(25, 38):
            lz.px(6, y, dt); lz.px(19, y, dt)
    elif p.get("botones"):
        for y in range(24, 37):
            lz.px(13, y, t[0])
        for y in (26, 30, 34):
            lz.px(12, y, t[3])
    else:
        for x in range(10, 16):
            lz.px(x, 24, t[0])
    if p.get("chaleco"):
        lz.pintar(caja(5.7, 24, 20.3, 38, 2.4) & ~caja(11.6, 22, 14.4, 39), p["chaleco"], ("cil", 12, 10))
        for y in (31, 34):
            for x in list(range(6, 11)) + list(range(15, 20)):
                lz.px(x, y, REFLEJO)
    if p.get("estampa"):
        e = p["estampa"]
        lz.pintar(elipse(13, 29.5, 2.4, 2.2), e, borde=False)
        lz.px(12, 29, tonos(e)[3]); lz.px(13, 30, tonos(e)[0]); lz.px(14, 29, tonos(e)[3])
    if p.get("tubo"):
        for i in range(12):
            lz.px(7 + i, 24 + i, (44, 44, 52))
    if p.get("capucha"):
        lz.pintar(caja(6.4, 21.6, 19.6, 25.4, 2.2), t[1], ("cil", 12, 8))
        if not p.get("abierta"):
            lz.pintar(caja(8.5, 31, 17.5, 36, 1.5), t[1], borde=False)
        for y in range(25, 31):
            lz.px(8, y, (230, 230, 234)); lz.px(17, y, (230, 230, 234))
    if p.get("mandil"):
        lz.pintar(caja(7.6, 27, 18.4, 45, 1.5), BLANCO_ROPA, ("cil", 12, 8))
        for y in (24, 25, 26):
            lz.px(8, y, BLANCO_ROPA); lz.px(17, y, BLANCO_ROPA)
    if p.get("mochila") and not p.get("capucha"):
        for x in (7, 18):
            for y in range(24, 31):
                lz.px(x, y, tonos(p["mochila"])[1])
    if p.get("libro") or p.get("micro") or p.get("planchas"):
        en_mano(lz, p, 20.9, 37.6 + sw[1])
    if p.get("celular"):
        celular(lz, p, d)
    if d == "frente" and p.get("habla") and f:
        gesto(lz, p, f)
    if d == "frente" and p.get("laptop"):
        laptop(lz, p)
    if d == "frente" and p.get("lee"):
        libro_abierto(lz, p)
    lz.pintar(caja(10.5, 21, 15.5, 23.6), tonos(p["piel"])[1], borde=False)


def audifonos(lz, p):
    """Al cuello, debajo de la barbilla (se pinta después de la cabeza)."""
    for x in range(9, 18):
        lz.px(x, 24, (40, 40, 46))
    for cx in (8.6, 17.4):
        lz.pintar(elipse(cx, 24.2, 1.7, 1.5), p["audifonos"])


def crucecita(lz):
    for i in range(5):
        lz.px(11 + i // 3, 23 + i, (40, 34, 30)); lz.px(14 - i // 3, 23 + i, (40, 34, 30))
    for y in range(27, 32):
        lz.px(12, y, (132, 88, 52)); lz.px(13, y, (132, 88, 52))
    for x in range(11, 15):
        lz.px(x, 28, (132, 88, 52))


def estampar(lz, p):
    """Cuadros o franja sobre la ropa ya pintada, respetando su sombreado."""
    if not (p.get("cuadros") or p.get("franja")):
        return
    xi, yi = np.floor(XX).astype(int), np.floor(YY).astype(int)
    base = tonos(p["ropa"])
    for k in (1, 2, 3):
        m = lz.a & np.all(np.abs(lz.rgb - base[k]) < 0.5, axis=2)
        if p.get("cuadros"):
            c = tonos(p["cuadros"])
            v, h = m & (xi % 4 == 0), m & (yi % 4 == 2)
            lz.rgb[v | h] = c[k]
            lz.rgb[v & h] = c[max(0, k - 1)]
        if p.get("franja"):
            lz.rgb[m & ((yi == 28) | (yi == 29))] = tonos(p["franja"])[k]


# (codo, mano) del brazo izquierdo de la imagen; el derecho es el espejo (salvo que se indique)
POSES = {
    "celebra": [((1.5, 19), (-0.6, 11)), ((2.2, 17.5), (0.6, 8.6)), ((1.5, 19), (-0.6, 11), (24.6, 30.5), (22.8, 24.4))],
    "arquero": [((0.4, 27.5), (-2.6, 22.5)), ((0.6, 30), (-2.4, 33)), ((1.0, 21.5), (-1.4, 14.5))],
    "lamenta": [((1.2, 20.5), (4.4, 13.6))] * 3,
}


def pose_brazos(lz, p, f):
    """Brazos de la pose (celebrar, atajar, lamentarse) pintados encima del pelo."""
    q = POSES[p["pose"]][f]
    izq = q[:2]
    der = q[2:] if len(q) > 2 else ((sim(q[0][0]), q[0][1]), (sim(q[1][0]), q[1][1]))
    for hombro, (codo, mano) in (((5.1, 25.5), izq), ((20.9, 25.5), der)):
        brazo(lz, p["ropa"], hombro, codo, 1.8)
        brazo(lz, p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"], codo, mano, 1.7)
        lz.pintar(elipse(mano[0], mano[1], 1.9, 1.8), p["piel"])


def gesto(lz, p, f):
    """Mano que acompaña lo que dice: al pecho (1) o abierta al costado (2)."""
    codo, mano = {1: ((3.4, 32.5), (8.8, 29.2)), 2: ((2.2, 30.5), (1.4, 23.8))}[f]
    brazo(lz, p["ropa"], (5.1, 25.5), codo, 1.8)
    brazo(lz, p["ropa"], codo, mano, 1.7)
    lz.pintar(elipse(mano[0], mano[1], 1.9, 1.8), p["piel"])


def laptop(lz, p):
    sube = {1: (1.4, 0.0), 2: (0.0, 1.4)}.get(p.get("teclea", 0), (0.0, 0.0))     # tecleo: una mano y luego la otra
    for (a, b, c), s in zip((((5.1, 25), (4.2, 31.5), (7.4, 35.6)), ((20.9, 25), (21.8, 31.5), (18.6, 35.6))), sube):
        brazo(lz, p["ropa"], a, b, 1.8)
        brazo(lz, p["ropa"], b, (c[0], c[1] - s), 1.7)
    lz.pintar(caja(6.8, 29.2, 19.2, 37.6, 0.8), (178, 180, 190))
    lz.pintar(caja(6.4, 37.2, 19.6, 38.8, 0.5), (120, 122, 134), borde=False)
    lz.pintar(elipse(13, 33.2, 1.4, 1.4), (236, 236, 242), borde=False)
    for hx, s in zip((7.2, 18.8), sube):
        lz.pintar(elipse(hx, 36.6 - s, 1.6, 1.3), p["piel"])


def libro_abierto(lz, p):
    for a, b, c in (((5.1, 25), (4.6, 31.5), (8.2, 33.4)), ((20.9, 25), (21.4, 31.5), (17.8, 33.4))):
        brazo(lz, p["ropa"], a, b, 1.8)
        brazo(lz, p["ropa"], b, c, 1.7)
    tapa = p.get("tapa", (150, 40, 40))
    lz.pintar(caja(6.6, 26.4, 19.4, 34, 0.6), tapa)
    lz.pintar(caja(7.4, 26.8, 12.7, 33.2), (244, 236, 216), borde=False)
    lz.pintar(caja(13.3, 26.8, 18.6, 33.2), (232, 224, 204), borde=False)
    for y in (28, 30, 32):
        for x in list(range(8, 12)) + list(range(14, 18)):
            lz.px(x, y, (168, 160, 150))
    for hx in (8.2, 17.8):
        lz.pintar(elipse(hx, 33.6, 1.6, 1.3), p["piel"])


def piernas_cruzadas(lz, p):
    pa, za = p["pantalon"], p.get("zapato", (30, 30, 36))
    lz.pintar(caja(6.5, 37, 19.5, 41.5, 1.5), pa, ("cil", 12, 9))
    lz.pintar(caja(1.2, 39.5, 24.8, 44.6, 2.4), pa, ("cil", 13, 12))
    for x in range(5, 21):
        lz.px(x, 41, tonos(pa)[2])
    for zx in (9.4, 16.6):
        lz.pintar(elipse(zx, 44, 2.6, 1.5), za)


def boca(lz, p):
    y = 22 if p.get("bigote") else 21
    for x in (12, 13):
        lz.px(x, y, (96, 36, 44)); lz.px(x, y + 1, (176, 84, 92))


GESTOS = {        # (ojo izquierdo, ojo derecho) en una grilla de 4x5 dentro de cada ojo
    "dolor": (((0, 0), (1, 1), (2, 2), (3, 2), (1, 3), (0, 4)), ((3, 0), (2, 1), (1, 2), (0, 2), (2, 3), (3, 4))),
    "feliz": (((0, 3), (1, 2), (2, 2), (3, 3)),) * 2,
    "parpadeo": (((0, 3), (1, 3), (2, 3), (3, 3)),) * 2,
    "mareado": (((1, 0), (2, 0), (0, 1), (3, 1), (0, 2), (3, 2), (1, 3), (2, 3), (1, 1)),
                ((1, 0), (2, 0), (0, 1), (3, 1), (0, 2), (3, 2), (1, 3), (2, 3), (2, 2))),
    "mareado2": (((1, 0), (2, 0), (0, 1), (3, 1), (0, 2), (3, 2), (1, 3), (2, 3), (2, 2)),
                 ((1, 0), (2, 0), (0, 1), (3, 1), (0, 2), (3, 2), (1, 3), (2, 3), (1, 1))),
}
BOCAS = {"dolor": ((11, 21), (12, 21), (13, 21), (14, 21), (11, 22), (14, 22), (12, 22), (13, 22)),
         "feliz": ((10, 20), (11, 21), (12, 21), (13, 21), (14, 21), (15, 20)),
         "cansado": ((11, 22), (12, 22), (13, 22), (14, 22)),
         "mareado": ((10, 22), (11, 21), (12, 22), (13, 21), (14, 22), (15, 21))}


def expresion(lz, p, gesto):
    """Ojos y boca de la carita del HUD (sólo de frente)."""
    piel, y0 = p["piel"], 16
    base = gesto.rstrip("2")
    for x0, ojo in zip((7, 15), GESTOS.get(gesto, ((),) * 2) if gesto != "cansado" else ((), ())):
        if gesto == "cansado":
            continue
        for x in range(x0, x0 + 4):
            for y in range(y0, y0 + 5):
                lz.px(x, y, piel)
        for dx, dy in ojo:
            lz.px(x0 + dx, y0 + dy, OUT)
    if gesto == "cansado":                      # párpados a media asta y una gota de sudor
        for x0 in (7, 15):
            for x in range(x0, x0 + 4):
                lz.px(x, y0, piel); lz.px(x, y0 + 1, piel); lz.px(x, y0 + 2, OUT)
        for x, y in ((21, 12), (21, 13), (20, 13), (21, 14)):
            lz.px(x, y, (150, 210, 255))
    for x, y in BOCAS.get(base, ()):
        lz.px(x, y, (96, 36, 44))
    if base == "dolor":
        for x in (12, 13):
            lz.px(x, 22, (176, 84, 92))


def sprite(p, d, f=0, abierta=0):
    lz = Lienzo()
    vista = "lado" if d in ("izquierda", "derecha") else d
    if p.get("sentado") and vista == "frente":
        piernas_cruzadas(lz, p)
    elif p.get("patea"):
        patada(lz, p, f, vista)
    elif p.get("monta") is not None:
        montado(lz, p, p["monta"]) if vista == "lado" else montado_frente(lz, p, p["monta"])
    elif p.get("sin_piernas"):
        pass
    else:
        piernas(lz, p, 0 if p.get("habla") or p.get("sentado") else f, vista)
    if p.get("empuja") and vista == "lado":            # el otro brazo, detrás, también empuja
        lejos = tuple(int(v * 0.78) for v in p["ropa"])
        brazo(lz, lejos, (12.5, 25.5), (1.5, 28.5), 1.8)
        lz.pintar(elipse(1.5, 29.5, 1.7, 1.6), tuple(int(v * 0.85) for v in p["piel"]))
    torso(lz, p, f, vista)
    estampar(lz, p)
    cara(lz, p, vista)
    pelo_completo(lz, p, vista)
    if vista != "espalda":
        ojos(lz, p, vista)
        if p.get("bigote"):
            bigote(lz, p, vista)
        if abierta and vista == "frente":
            boca(lz, p)
        if p.get("gesto") and vista == "frente":
            expresion(lz, p, p["gesto"])
    if p.get("audifonos") and vista == "frente" and not p.get("celular"):
        audifonos(lz, p)
    if p.get("pose") and vista == "frente":
        pose_brazos(lz, p, f)
    s = lz.superficie()
    return pygame.transform.flip(s, True, False) if d == "derecha" else s


# ---------------------------------------------------------------- caminata (8 cuadros por vista)
# (muslo, flexión de rodilla) en grados: contacto, baja, pasa, sube y lo mismo con la otra pierna
CICLO = ((30, 4), (18, 16), (2, 6), (-16, 4), (-30, 8), (-14, 44), (14, 64), (30, 24))
BOB = (0, 1, 0, -1, 0, 1, 0, -1)                 # el cuerpo baja al pisar y sube al cruzar
MUSLO = CANILLA = 5.2
CADERA = 51.5 - MUSLO - CANILLA - 2.2


def _pierna(i, hy):
    t, b = (math.radians(v) for v in CICLO[i % 8])
    hx = 12.75
    k = (hx - math.sin(t) * MUSLO, hy + math.cos(t) * MUSLO)
    return (hx, hy), k, (k[0] - math.sin(t - b) * CANILLA, k[1] + math.cos(t - b) * CANILLA)


def _apoyo(i):
    return 51.5 - max(_pierna(j, CADERA)[2][1] + 2.2 for j in (i, i + 4))


def _rodar(lz, dx, dy):
    for n in ("rgb", "a", "pelo", "piel"):
        setattr(lz, n, np.roll(np.roll(getattr(lz, n), dy, 0), dx, 1))


def _encima(base, capa):
    m = capa.a
    base.rgb[m] = capa.rgb[m]
    base.a |= m
    base.pelo = (base.pelo & ~m) | capa.pelo
    base.piel = (base.piel & ~m) | capa.piel


def _piernas_lado(lz, p, i, cuerpo):
    pa, za = p["pantalon"], p.get("zapato", (30, 30, 36))
    off = _apoyo(i)
    for j, k in ((i + 4, 0.66), (i, 1.0)):
        c, zc = tuple(int(v * k) for v in pa), tuple(int(v * k) for v in za)
        h, rod, pie = _pierna(j, CADERA + off)
        lz.pintar(tramo(h, rod, 2.1) | elipse(*rod, 2.0, 2.0) | elipse(h[0], h[1], 2.3, 2.0), c, ("cil", rod[0], 4))
        lz.pintar(tramo(rod, pie, 1.9) | elipse(*rod, 1.9, 1.9), c, ("cil", pie[0], 4))
        if p.get("short"):
            piel, medias = tuple(int(v * k) for v in p["piel"]), tuple(int(v * k) for v in p["medias"])
            m = (h[0] + (rod[0] - h[0]) * 0.6, h[1] + (rod[1] - h[1]) * 0.6)
            n = (rod[0] + (pie[0] - rod[0]) * 0.35, rod[1] + (pie[1] - rod[1]) * 0.35)
            lz.pintar(tramo(m, rod, 1.9) | elipse(*rod, 1.9, 1.9) | tramo(rod, n, 1.8), piel, ("cil", rod[0], 4),
                      borde=False)
            lz.pintar(tramo(n, pie, 1.8), medias, ("cil", pie[0], 4), borde=False)
        lz.pintar(caja(pie[0] - 4.6, pie[1] - 1.0, pie[0] + 2.4, pie[1] + 2.2, 1.5), zc, ("cil", pie[0] - 1, 5))
        for x in range(int(pie[0] - 4), int(pie[0] + 2)):
            lz.px(x, pie[1] + 1.2, (236, 236, 236) if k == 1.0 else (180, 180, 184))
    cuerpo.pintar(caja(9.6, 36.5, 15.8, 40.5, 1.5), pa, ("cil", 12, 4))


def _piernas_frente(lz, p, i, off, d):
    pa, za = p["pantalon"], p.get("zapato", (30, 30, 36))
    suelo = max(_pierna(j, CADERA)[2][1] for j in (i, i + 4))
    lz.pintar(caja(6.5, 37 + off, 19.5, 41.5 + off, 1.5), pa, ("cil", 12, 9))
    for (x0, x1), j in zip(((6.8, 11.8), (14.2, 19.2)), (i, i + 4)):
        t = math.radians(CICLO[j % 8][0])
        alto = suelo - _pierna(j, CADERA)[2][1]
        fw = math.sin(t) * 2.0 * (1 if d == "frente" else -1)
        y = min(0, round(-alto * 0.9 + fw))
        lz.pintar(caja(x0, 40 + off, x1, 46.5 + y, 1), pa, ("cil", (x0 + x1) / 2 - 0.5, 4))
        if p.get("short"):
            lz.pintar(caja(x0 + 0.3, 41.8 + off, x1 - 0.3, 44.2 + y), p["piel"], ("cil", (x0 + x1) / 2 - 0.5, 4),
                      borde=False)
            lz.pintar(caja(x0 + 0.3, 44.2 + y, x1 - 0.3, 46.5 + y), p["medias"], ("cil", (x0 + x1) / 2 - 0.5, 4),
                      borde=False)
        elif alto > 1.2 and d == "frente":
            for x in range(int(x0 + 1), int(x1)):
                lz.px(x, 42 + off + y * 0.5, tonos(pa)[1])
        gr = 0.5 if fw > 0.6 else 0
        lz.pintar(caja(x0 - 2 - gr, 46 + y, (x1 + 0.4 if x0 < 12 else x1 + 2) + gr, 51.5 + y, 1.8), za,
                  ("cil", (x0 + x1) / 2, 6))
        for x in range(int(x0 - 1), int(x1 + 1)):
            lz.px(x, 49 + y, (236, 236, 236))
            if d == "espalda" and alto > 1.2:
                lz.px(x, 50 + y, (200, 200, 204))
        if d == "frente":
            lz.px(int((x0 + x1) / 2), 47 + y, (226, 226, 230))


def camina(p, d, i):
    """Cuadro i (0..7) de la caminata: zancada con rodilla, brazos opuestos a las piernas y rebote del cuerpo."""
    vista = "lado" if d in ("izquierda", "derecha") else d
    off = BOB[i % 8]
    patas, cuerpo, cab = Lienzo(), Lienzo(), Lienzo()
    tn, tf = (math.radians(CICLO[j % 8][0]) for j in (i, i + 4))
    if vista == "lado":
        _piernas_lado(patas, p, i, cuerpo)
        if not p.get("celular") and not p.get("sin_brazo"):
            a = tf * 1.7
            ex, ey = 13 + math.sin(a) * 11.5, 25 + math.cos(a) * 11.5
            brazo(cuerpo, tuple(int(v * 0.74) for v in p["ropa"]), (13, 25), (ex, ey), 1.8)
            cuerpo.pintar(elipse(ex, ey + 1, 1.6, 1.5), tuple(int(v * 0.82) for v in p["piel"]))
        torso(cuerpo, p, 0, vista, ((0, 0), tn * 1.7))
    else:
        _piernas_frente(patas, p, i, off, vista)
        s = 1 if vista == "frente" else -1
        torso(cuerpo, p, 0, vista, ((round(math.sin(tf) * 2 * s), round(math.sin(tn) * 2 * s)), 0))
    estampar(cuerpo, p)
    cara(cab, p, vista)
    pelo_completo(cab, p, vista)
    if vista != "espalda":
        ojos(cab, p, vista)
        if p.get("bigote"):
            bigote(cab, p, vista)
    if p.get("audifonos") and vista == "frente" and not p.get("celular"):
        audifonos(cab, p)
    dx = -1 if vista == "lado" else 0
    _rodar(cuerpo, dx, off)
    _rodar(cab, dx, BOB[(i - 1) % 8] if i % 4 == 2 else off)     # la cabeza llega un cuadro tarde, una vez por paso
    _encima(patas, cuerpo)
    _encima(patas, cab)
    sup = patas.superficie()
    return pygame.transform.flip(sup, True, False) if d == "derecha" else sup


# ---------------------------------------------------------------- festejo: salto con los brazos arriba
# por cuadro (se agacha, despega, en el aire, aterriza): cuánto baja el cuerpo, (muslo, rodilla) de cada pierna
# de costado y cuánto suben los pies de frente
SALTO = ((2, ((48, 92), (56, 100)), 0), (-1, ((-6, 0), (-14, 4)), 0), (-1, ((58, 108), (36, 84)), 3),
         (1, ((30, 60), (40, 70)), 0))
# brazos de frente (codo, mano) del lado izquierdo; el derecho es su espejo
SALTO_BRAZOS = (((3.2, 31.5), (5.4, 36.5)), ((3.6, 18), (4.8, 10.5)), ((1.4, 19), (-0.8, 11.2)),
                ((0.6, 28), (-2.2, 24.5)))
SALTO_LADO = ((0.55, 0.35), (math.pi + 0.5, math.pi + 0.2), (math.pi + 0.8, math.pi + 0.4), (-0.95, 0.95))


def _pierna_angulos(t, b, hy):
    t, b = math.radians(t), math.radians(b)
    hx = 12.75
    k = (hx - math.sin(t) * MUSLO, hy + math.cos(t) * MUSLO)
    return (hx, hy), k, (k[0] - math.sin(t - b) * CANILLA, k[1] + math.cos(t - b) * CANILLA)


def _brazo_recto(lz, p, ang, k):
    ex, ey = 13 + math.sin(ang) * 11.5, 25 + math.cos(ang) * 11.5
    brazo(lz, tuple(int(v * k) for v in p["ropa"]), (13, 25), (ex, ey), 1.8)
    lz.pintar(elipse(ex, ey + (1 if math.cos(ang) > 0 else -0.6), 1.7, 1.6), tuple(int(v * min(1, k + 0.1)) for v in p["piel"]))


def festeja(p, d, f):
    """Cuadro f del salto de celebración (0 se agacha, 1 despega, 2 en el aire, 3 aterriza)."""
    vista = "lado" if d in ("izquierda", "derecha") else d
    baja, angs, sube = SALTO[f]
    patas, cuerpo, cab, brazos = Lienzo(), Lienzo(), Lienzo(), Lienzo()
    pa, za = p["pantalon"], p.get("zapato", (30, 30, 36))
    q = dict(p, alza=("izq", "der"), sin_brazo=True, celular=False, libro=False, micro=False, planchas=False)
    if vista == "lado":
        geos = [_pierna_angulos(t, b, CADERA) for t, b in angs]
        off = 51.5 - max(g[2][1] + 2.2 for g in geos) if f != 2 else -1
        for (h, rod, pie), k in zip(reversed([_pierna_angulos(t, b, CADERA + off) for t, b in angs]), (0.66, 1.0)):
            c, zc = tuple(int(v * k) for v in pa), tuple(int(v * k) for v in za)
            patas.pintar(tramo(h, rod, 2.1) | elipse(*rod, 2.0, 2.0) | elipse(h[0], h[1], 2.3, 2.0), c, ("cil", rod[0], 4))
            patas.pintar(tramo(rod, pie, 1.9) | elipse(*rod, 1.9, 1.9), c, ("cil", pie[0], 4))
            if p.get("short"):
                m = (h[0] + (rod[0] - h[0]) * 0.6, h[1] + (rod[1] - h[1]) * 0.6)
                n = (rod[0] + (pie[0] - rod[0]) * 0.35, rod[1] + (pie[1] - rod[1]) * 0.35)
                patas.pintar(tramo(m, rod, 1.9) | elipse(*rod, 1.9, 1.9) | tramo(rod, n, 1.8),
                             tuple(int(v * k) for v in p["piel"]), ("cil", rod[0], 4), borde=False)
                patas.pintar(tramo(n, pie, 1.8), tuple(int(v * k) for v in p["medias"]), ("cil", pie[0], 4), borde=False)
            patas.pintar(caja(pie[0] - 4.6, pie[1] - 1.0, pie[0] + 2.4, pie[1] + 2.2, 1.5), zc, ("cil", pie[0] - 1, 5))
            for x in range(int(pie[0] - 4), int(pie[0] + 2)):
                patas.px(x, pie[1] + 1.2, (236, 236, 236) if k == 1.0 else (180, 180, 184))
        cuerpo_y = round(off)
        lejos, cerca = SALTO_LADO[f][1], SALTO_LADO[f][0]
        _brazo_recto(cuerpo, p, lejos, 0.74)
        cuerpo.pintar(caja(9.6, 36.5, 15.8, 40.5, 1.5), pa, ("cil", 12, 4))
        torso(cuerpo, q, 0, vista)
        _brazo_recto(brazos, p, cerca, 1.0)
    else:
        cuerpo_y = baja
        patas.pintar(caja(6.5, 37 + baja, 19.5, 41.5 + baja, 1.5), pa, ("cil", 12, 9))
        for (x0, x1), lado in (((6.8, 11.8), -1), ((14.2, 19.2), 1)):
            xc = (x0 + x1) / 2
            pie = 46.5 - sube - (0.6 if f == 1 else 0)
            rod = (xc + lado * (1.6 if f in (0, 2, 3) else 0.2), (40 + baja + pie) / 2 - (1.2 if f == 2 else 0))
            patas.pintar(tramo((xc, 40 + baja), rod, 2.5) | tramo(rod, (xc, pie), 2.4) | elipse(*rod, 2.5, 2.5), pa,
                         ("cil", xc - 0.5, 4))
            if p.get("short"):
                patas.pintar(tramo(rod, (xc, pie), 2.2) | elipse(*rod, 2.2, 2.2), p["piel"], ("cil", xc - 0.5, 4),
                             borde=False)
                patas.pintar(caja(x0 + 0.3, pie - 2.3, x1 - 0.3, pie), p["medias"], ("cil", xc - 0.5, 4), borde=False)
            if f in (0, 3):
                for x in range(int(x0 + 1), int(x1)):
                    patas.px(x, rod[1], tonos(pa)[1])
            punta = 0.8 if f == 1 else 0
            patas.pintar(caja(x0 - 2 + punta, pie - 0.5, (x1 + 0.4 if x0 < 12 else x1 + 2) - punta, pie + 5, 1.8), za,
                         ("cil", xc, 6))
            for x in range(int(x0 - 1), int(x1 + 1)):
                patas.px(x, pie + 2.5, (236, 236, 236))
                if vista == "espalda" and f == 2:
                    patas.px(x, pie + 3.5, (200, 200, 204))
        torso(cuerpo, q, 0, vista)
        codo, mano = SALTO_BRAZOS[f]
        for hombro, c, m in (((5.1, 25.5), codo, mano), ((20.9, 25.5), (sim(codo[0]), codo[1]), (sim(mano[0]), mano[1]))):
            brazo(brazos, p["ropa"], hombro, c, 1.8)
            brazo(brazos, p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"], c, m, 1.7)
            brazos.pintar(elipse(m[0], m[1], 1.9, 1.8), p["piel"])
    estampar(cuerpo, p)
    cara(cab, p, vista)
    pelo_completo(cab, p, vista)
    if vista != "espalda":
        ojos(cab, q, vista)
        if p.get("bigote"):
            bigote(cab, p, vista)
        if vista == "frente":
            expresion(cab, p, "feliz")
    if p.get("audifonos") and vista == "frente":
        audifonos(cab, p)
    dx = -1 if vista == "lado" and f in (1, 2) else 0
    for capa in (cuerpo, cab, brazos):
        _rodar(capa, dx, cuerpo_y)
    if f == 0 and vista != "lado":
        _rodar(cab, 0, 1)                                # la cabeza se hunde un poco más al agacharse
    for capa in (cuerpo, cab, brazos):
        _encima(patas, capa)
    sup = patas.superficie()
    return pygame.transform.flip(sup, True, False) if d == "derecha" else sup


# ---------------------------------------------------------------- patada (6 cuadros por vista)
# apoya, carga atrás, impacta, sigue de largo arriba, recoge y se asienta:
# (muslo, rodilla) de la pierna que patea y de la de apoyo, ángulo del brazo de cerca y del de lejos, inclinación
PATEA = (((-20, 30), (10, 10), -0.6, 0.6, 0), ((-42, 100), (8, 16), -1.2, 0.9, 1), ((26, 8), (2, 12), 0.9, -0.9, 0),
         ((72, 14), (-6, 6), 1.4, -1.2, 1), ((38, 70), (0, 8), 0.5, -0.5, 0), ((10, 22), (0, 6), 0.15, -0.15, 0))
PATEA_CUADROS = 6


def _pata(lz, p, h, rod, pie, k=1.0, lado=True, suela=False):
    """Una pierna de cadera a pie (con short y medias si las lleva) y su zapatilla."""
    pa, za = tuple(int(v * k) for v in p["pantalon"]), tuple(int(v * k) for v in p.get("zapato", (30, 30, 36)))
    pierna = tramo(h, rod, 2.1) | elipse(*rod, 2.0, 2.0) | elipse(h[0], h[1], 2.3, 2.0) | tramo(rod, pie, 1.9)
    lz.pintar(pierna, pa, ("cil", rod[0], 4))
    if p.get("short"):
        m = (h[0] + (rod[0] - h[0]) * 0.6, h[1] + (rod[1] - h[1]) * 0.6)
        n = (rod[0] + (pie[0] - rod[0]) * 0.35, rod[1] + (pie[1] - rod[1]) * 0.35)
        lz.pintar(tramo(m, rod, 1.9) | elipse(*rod, 1.9, 1.9) | tramo(rod, n, 1.8), tuple(int(v * k) for v in p["piel"]),
                  ("cil", rod[0], 4), borde=False)
        lz.pintar(tramo(n, pie, 1.8), tuple(int(v * k) for v in p["medias"]), ("cil", pie[0], 4), borde=False)
    if lado:
        lz.pintar(caja(pie[0] - 4.6, pie[1] - 1.0, pie[0] + 2.4, pie[1] + 2.2, 1.5), za, ("cil", pie[0] - 1, 5))
        for x in range(int(pie[0] - 4), int(pie[0] + 2)):
            lz.px(x, pie[1] + 1.2, (236, 236, 236) if k == 1.0 else (180, 180, 184))
    elif suela:
        lz.pintar(elipse(pie[0], pie[1] + 0.5, 3.3, 2.8), za)
        lz.pintar(elipse(pie[0], pie[1] + 0.5, 2.1, 1.7), (224, 224, 228), borde=False)
    else:
        lz.pintar(caja(pie[0] - 3, pie[1] - 0.5, pie[0] + 3, pie[1] + 3.5, 1.6), za, ("cil", pie[0], 5))
        for x in range(int(pie[0] - 2.5), int(pie[0] + 3)):
            lz.px(x, pie[1] + 2, (236, 236, 236))


def patea(p, d, f):
    """Cuadro f de la patada: la pierna de cerca (de costado) o la derecha (de frente) le pega al balón."""
    vista = "lado" if d in ("izquierda", "derecha") else d
    (tk, bk), (ts, bs), cerca, lejos, inclina = PATEA[f]
    atras, patas, cuerpo, cab, delante = Lienzo(), Lienzo(), Lienzo(), Lienzo(), Lienzo()
    apoyo = _pierna_angulos(ts, bs, CADERA)
    off = 51.5 - (apoyo[2][1] + 2.2)
    sube = round(off)
    if vista == "lado":
        _pata(patas, p, *_pierna_angulos(ts, bs, CADERA + off), k=0.66)
        _pata(patas, p, *_pierna_angulos(tk, bk, CADERA + off))
        _brazo_recto(cuerpo, p, lejos, 0.74)
        cuerpo.pintar(caja(9.6, 36.5, 15.8, 40.5, 1.5), p["pantalon"], ("cil", 12, 4))
        torso(cuerpo, dict(p, libro=False, micro=False, planchas=False), 0, vista, ((0, 0), cerca))
        dx = inclina
    else:
        s = 1 if vista == "frente" else -1
        h0, k0, f0 = _pierna_angulos(tk, bk, CADERA)
        hx, hy = 16.7, 40.5
        proy = lambda q: (hx + (h0[0] - q[0]) * 0.12 * s, hy + (q[1] - h0[1]) * 0.85 + (h0[0] - q[0]) * 0.4 * s)
        rod, pie = proy(k0), proy(f0)
        rod = (rod[0] + 0.8, rod[1])
        adelante = (h0[0] - f0[0]) * s
        patas.pintar(caja(6.5, 37 + sube, 19.5, 41.5 + sube, 1.5), p["pantalon"], ("cil", 12, 9))
        _pata(patas, p, (9.3, 40 + sube), (9.0, 44 + sube), (9.3, 47.5), lado=False)
        capa = delante if adelante > -1 else atras
        _pata(capa, p, (hx, hy + sube), (rod[0], rod[1] + sube * 0.5), pie, lado=False, suela=adelante > 2)
        torso(cuerpo, p, 0, vista, ((round(math.sin(lejos) * 2 * s), round(math.sin(cerca) * 2 * s)), 0))
        dx = 0
    estampar(cuerpo, p)
    cara(cab, p, vista)
    pelo_completo(cab, p, vista)
    if vista != "espalda":
        ojos(cab, p, vista)
    for capa in (cuerpo, cab):
        _rodar(capa, dx if vista == "lado" else 0, sube)
    base = atras
    for capa in (patas, cuerpo, cab, delante):
        _encima(base, capa)
    sup = base.superficie()
    return pygame.transform.flip(sup, True, False) if d == "derecha" else sup


PATEAN = ["bryan"] + [f"futbol_{e}_{v}" for e in (0, 1) for v in range(5)]


NO_CAMINAN = ("habla", "sentado", "pose", "saluda", "jala", "lee", "patea", "laptop")


def caminantes():
    return [n for n, p in REPARTO.items() if not any(p.get(k) for k in NO_CAMINAN)]


# ---------------------------------------------------------------- reparto
PELOS = [(40, 28, 24), (20, 16, 14), (90, 60, 30), (60, 40, 30)]
PIELES = [(236, 190, 156), (214, 160, 120), (194, 140, 104), (242, 204, 178)]
PANTALONES = [(52, 62, 104), (48, 52, 86), (62, 62, 74), (40, 44, 60)]


TUBO = (58, 62, 74)
REFLEJO = (232, 232, 222)
NARANJA_CAMPO = (240, 120, 30)
JEAN = (92, 128, 176)
UNI = (142, 28, 46)
N_ESTUDIANTES = 16
# ropa de cada variante: chompa UNI, cuadros, casaca, mandil, chaleco de campo, estampado, polera...
ROPAS = [
    dict(ropa=UNI, franja=BLANCO_ROPA, mochila=(40, 40, 48)),
    dict(ropa=(176, 44, 40), cuadros=(36, 30, 34), pantalon=JEAN),
    dict(ropa=(38, 46, 78), abierta=True, interior=BLANCO_ROPA, mochila=(90, 60, 50)),
    dict(ropa=(110, 110, 116), mandil=True, libro=True),
    dict(ropa=(70, 110, 170), chaleco=NARANJA_CAMPO, pantalon=(62, 62, 74)),
    dict(ropa=(60, 140, 120), estampa=(250, 205, 50), pantalon=JEAN, audifonos=(220, 60, 70)),
    dict(ropa=(130, 70, 150), capucha=True, mochila=(64, 64, 76)),
    dict(ropa=UNI, franja=BLANCO_ROPA, tubo=True),
    dict(ropa=(60, 100, 170), cuadros=(232, 232, 236)),
    dict(ropa=(236, 236, 230), estampa=(60, 120, 200), pantalon=JEAN, mochila=(150, 50, 60)),
    dict(ropa=(96, 104, 60), abierta=True, interior=(40, 40, 46), mochila=(40, 40, 48)),
    dict(ropa=(214, 180, 70), tubo=True),
    dict(ropa=(90, 90, 95), chaleco=(230, 210, 40), pantalon=(62, 62, 74)),
    dict(ropa=(120, 120, 128), capucha=True, audifonos=(70, 170, 230), pantalon=JEAN),
    dict(ropa=(214, 120, 150), estampa=BLANCO_ROPA, mochila=(60, 90, 140)),
    dict(ropa=(52, 120, 90), mandil=True, mochila=(64, 64, 76)),
]


def estudiante(v):
    base = dict(piel=PIELES[v % 4], pelo=PELOS[(v // 3) % 4], peinado="largo" if v % 3 == 1 else "corto",
                pantalon=PANTALONES[(v // 2) % 4], lentes=v % 5 == 3)
    return dict(base, **ROPAS[v])


def comedor(ropa, pelo, piel, peinado, bigote=False):
    return dict(piel=piel, pelo=pelo, peinado=peinado, malla=True, ropa=ropa, pantalon=(66, 60, 70), mandil=True,
                bigote=bigote)


REPARTO = {
    "chais": dict(piel=(242, 204, 178), pelo=(132, 130, 140), peinado="anime", lentes=True, ropa=(146, 198, 232),
                  abierta=True, interior=BLANCO_ROPA, corbata=(34, 34, 44), capucha=True,
                  pantalon=(52, 62, 104), mochila=(48, 48, 58)),
    "cientifico": dict(piel=(228, 180, 146), pelo=(170, 170, 176), peinado="peinado", sombrero=True, pluma=True,
                       ropa=(46, 60, 102), pantalon=(44, 52, 86), botones=True, libro=True),
    "willy": dict(piel=(216, 162, 122), pelo=(36, 28, 26), peinado="gorra", ropa=(76, 128, 88),
                  pantalon=(62, 62, 74), mandil=True),
    "rector": dict(piel=(238, 196, 166), pelo=(210, 210, 216), peinado="peinado", lentes=True,
                   ropa=(44, 46, 60), pantalon=(38, 40, 52), terno=True, zapato=(44, 32, 30)),
    "profe": dict(piel=(222, 172, 134), pelo=(70, 60, 50), peinado="peinado", ropa=(120, 92, 64),
                  pantalon=(60, 55, 50), botones=True, libro=True, zapato=(52, 38, 30)),
    "montoya": dict(piel=(232, 186, 150), pelo=(186, 186, 194), peinado="peinado", sombrero=True, lentes=True,
                    ropa=(92, 98, 120),
                    pantalon=(45, 45, 55), terno=True, corbata=(150, 30, 40), micro=True),
    "secretaria": dict(piel=(236, 190, 156), pelo=(45, 30, 25), peinado="largo", ropa=(170, 60, 80),
                       pantalon=(50, 45, 60)),
    "comedor_senor_0": comedor((90, 140, 175), (36, 28, 24), (198, 142, 106), "corto", bigote=True),
    "comedor_senora": comedor((210, 120, 135), (30, 24, 20), (214, 160, 120), "largo"),
    "comedor_senor_1": comedor((140, 165, 105), (110, 108, 114), (228, 180, 142), "corto"),
}
REPARTO["isaac"] = dict(piel=(238, 198, 168), pelo=(52, 48, 62), peinado="anime", lentes=True, ropa=(34, 42, 78),
                       terno=True, camisa=(170, 206, 234), corbata=None, cruz=True, pantalon=(32, 40, 74),
                       mochila=(30, 30, 36), zapato=(28, 24, 24))
REPARTO["sebas"] = dict(piel=(240, 206, 178), pelo=(58, 44, 36), peinado="peinado", redonda=True,
                       ropa=(40, 40, 50), terno=True, camisa=BLANCO_ROPA, corbata=GUINDA, pantalon=(36, 36, 46),
                       zapato=(28, 24, 24))
for _n in ("isaac", "sebas"):
    REPARTO[_n + "_saluda"] = dict(REPARTO[_n], saluda=True)
    REPARTO[_n + "_jala"] = dict(REPARTO[_n], jala=True)
REPARTO["chais_planchas"] = dict(REPARTO["chais"], planchas=True)
# menú: Chais lee y saluda; el J2 (Crackpi) llega a acompañarlo
REPARTO["chais_lee"] = dict(REPARTO["chais"], lee=True, tapa=(150, 40, 40))
REPARTO["chais_saluda"] = dict(REPARTO["chais"], saluda=True)
REPARTO["crackpi"] = dict(piel=(120, 82, 58), pelo=(16, 14, 12), peinado="corto", ropa=(36, 36, 42), camiseta=True,
                          detalle=(70, 70, 80), pantalon=(40, 54, 112), zapato=(28, 26, 30))
REPARTO["crackpi_saluda"] = dict(REPARTO["crackpi"], saluda=True)
REPARTO["crackpi_celebra"] = dict(REPARTO["crackpi"], pose="celebra")
# Darcy, el apostador del trilero (amigo de los autores): polo negro, algo moreno, pelo negro y lentes
REPARTO["darcy"] = dict(piel=(200, 150, 112), pelo=(22, 20, 20), peinado="peinado", lentes=True, ropa=(32, 32, 36),
                        polo=True, detalle=(40, 40, 46), pantalon=(48, 52, 86), zapato=(30, 28, 30))
MENU = {"chais_lee", "chais_saluda", "crackpi", "crackpi_saluda"}
REPARTO.update({f"estudiante_{v:02d}": estudiante(v) for v in range(N_ESTUDIANTES)})
# el grupo secreto: cada uno con su ropa
CLASE = {
    "rydel": dict(piel=(214, 160, 120), pelo=(24, 20, 18), peinado="gorra", ropa=UNI, franja=BLANCO_ROPA,
                  pantalon=(48, 52, 86), mochila=(40, 40, 48)),
    "dylan": dict(piel=(244, 214, 192), pelo=(112, 78, 48), peinado="corto", ropa=BLANCO_ROPA, pantalon=JEAN),
    "cesar": dict(piel=(132, 90, 64), pelo=(18, 14, 12), peinado="corto", ropa=(150, 198, 232), botones=True,
                  pantalon=(40, 54, 112)),
    "yisak": dict(piel=(238, 198, 168), pelo=(52, 48, 62), peinado="anime", lentes=True, ropa=(34, 42, 78),
                  abierta=True, interior=(170, 206, 234), cruz=True, pantalon=(32, 40, 74), mochila=(30, 30, 36)),
    "shordi": dict(piel=(236, 194, 160), pelo=(96, 62, 38), peinado="anime", ropa=(206, 156, 60), abierta=True,
                   interior=(36, 36, 42), capucha=True, audifonos=(230, 70, 80), pantalon=(52, 62, 104),
                   mochila=(70, 110, 80)),
}
REPARTO.update({"clase_" + n: p for n, p in CLASE.items()})
REPARTO["celular_0"] = dict(estudiante(4), celular=True)
REPARTO["celular_1"] = dict(estudiante(5), celular=True)
REPARTO["copias"] = dict(piel=(214, 160, 120), pelo=(84, 80, 80), peinado="corto", lentes=True, ropa=(60, 96, 150),
                         pantalon=(50, 50, 60), botones=True, mandil=True)


ROJO_UNI = (200, 36, 48)


def futbolista(v, equipo):
    rojo, blanco = ROJO_UNI, BLANCO_ROPA
    camiseta, detalle, short, medias = (rojo, blanco, blanco, rojo) if equipo == 0 else (blanco, rojo, rojo, blanco)
    return dict(piel=PIELES[(v + equipo * 2) % 4], pelo=PELOS[(v + equipo) % 4], peinado="corto", ropa=camiseta,
                camiseta=True, detalle=detalle, short=True, pantalon=short, medias=medias, zapato=(28, 28, 32))


REPARTO.update({f"futbol_{e}_{v}": futbolista(v, e) for e in (0, 1) for v in range(5)})

# misiones secundarias
REPARTO["bryan"] = dict(futbolista(1, 0), piel=(204, 150, 112), pelo=(24, 20, 18), peinado="anime", zapato=(240, 240, 236))
REPARTO["tesista"] = dict(piel=(240, 200, 170), pelo=(70, 40, 30), peinado="largo", lentes=True, ropa=(96, 150, 140),
                          abierta=True, interior=(244, 236, 222), pantalon=(58, 60, 90), planchas=True,
                          mochila=(150, 90, 70))

# poses de acción: Bryan en el arco y la gente que celebra en el final verdadero
for _pose in ("arquero", "celebra", "lamenta"):
    REPARTO["bryan_" + _pose] = dict(REPARTO["bryan"], pose=_pose)
REPARTO["chais_celebra"] = dict(REPARTO["chais"], pose="celebra")
for _n in ("willy", "darcy"):
    REPARTO[_n + "_celebra"] = dict(REPARTO[_n], pose="celebra")
for _pose in ("celebra", "lamenta"):
    REPARTO["tesista_" + _pose] = dict(REPARTO["tesista"], pose=_pose, planchas=False)
REPARTO.update({f"estudiante_{v:02d}_celebra": dict(estudiante(v), pose="celebra") for v in range(N_ESTUDIANTES)})

# en los parques: sentados con laptop o leyendo (solo se usa la vista de frente)
for _i, _v in enumerate((2, 7, 11)):
    REPARTO[f"parque_laptop_{_i}"] = dict(estudiante(_v), mochila=None, capucha=False, tubo=False, libro=False, sentado=True, laptop=True)
for _i, (_v, _t) in enumerate(((3, (150, 40, 40)), (8, (40, 90, 150)), (5, (60, 120, 70)))):
    REPARTO[f"parque_libro_{_i}"] = dict(estudiante(_v), mochila=None, capucha=False, tubo=False, libro=False, sentado=True, lee=True,
                                            tapa=_t)

# retratos que hablan en los diálogos
HABLAN = ["bryan", "tesista", "darcy", "chais", "crackpi", "cientifico", "willy", "rector", "profe", "montoya", "secretaria", "copias", "sebas", "isaac"]
HABLAN += [f"estudiante_{v:02d}" for v in range(N_ESTUDIANTES)] + ["clase_" + n for n in CLASE]
for _n in HABLAN:
    REPARTO[_n + "_habla"] = dict(REPARTO[_n], habla=True)


def _mover_cabeza(s, dx, dy):
    """Baja (y ladea) la cabeza: cabecear de sueño."""
    cuello = PAD + 24
    cabeza = s.subsurface((0, 0, W, cuello)).copy()
    s = s.copy()
    s.fill((0, 0, 0, 0), (0, 0, W, cuello))
    s.blit(cabeza, (dx, dy))
    return s


def _fondo(s):
    a = pygame.surfarray.array_alpha(s)
    filas = np.nonzero(a.any(0))[0]
    return filas[-1] if len(filas) else H - 1


def _al_suelo(s, fondo):
    """Todos los cuadros apoyados en el mismo suelo (sentado queda más bajo que de pie)."""
    d = fondo - _fondo(s)
    if not d:
        return s
    t = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    t.blit(s, (0, d))
    return t


def sueno(nombre="chais"):
    """Quedándose dormido: de pie con los ojos cerrados, cabecea, se sienta y se duerme sentado."""
    base = dict(REPARTO[nombre], duerme=True)
    sentado = dict(base, sentado=True)
    de_pie = sprite(base, "frente")
    cuadros = [de_pie, _mover_cabeza(de_pie, 0, 2), sprite(sentado, "frente"),
               _mover_cabeza(sprite(sentado, "frente"), 0, 2), _mover_cabeza(sprite(sentado, "frente"), 1, 4),
               _mover_cabeza(sprite(sentado, "frente"), 1, 5)]
    fondo = _fondo(de_pie)
    cuadros = [_al_suelo(c, fondo) for c in cuadros]
    return cuadros + cuadros


# tomando Hey Fit: (tapa, ángulo de la tapa hacia la base, codo, cabeza atrás, cuánto queda)
SORBOS = (((19, 23), 90, (23.6, 31.5), 0, 1.0), ((15.6, 24), 14, (25, 31), 0, 1.0),
          ((13.4, 21.8), -20, (25.2, 27), 0, 0.8), ((13.4, 21.2), -46, (25.4, 23.5), -1, 0.55),
          ((13.4, 20.8), -56, (25.4, 22), -2, 0.3), ((19, 24.5), 90, (23.6, 32), 0, 0.12))
HEYFIT = {False: ((250, 176, 196), (226, 36, 74), (238, 70, 96), (214, 236, 60)),
          True: ((250, 196, 30), (40, 72, 190), (34, 62, 168), (255, 214, 40))}


def botella(lz, tapa_en, ang, nivel, dorado):
    liquido, tapa, etiqueta, letra = HEYFIT[dorado]
    ux, uy = math.cos(math.radians(ang)), math.sin(math.radians(ang))

    def tramo(a, b, r, color, borde=True):
        lz.pintar(poligono([(tapa_en[0] + ux * s - uy * k, tapa_en[1] + uy * s + ux * k)
                            for s, k in ((a, -r), (b, -r), (b, r), (a, r))]), color, borde=borde)
    tramo(0, 2.2, 1.7, tapa)
    tramo(2.2, 4, 1.5, (220, 236, 242))
    tramo(4, 14, 2.9, (224, 238, 244))                       # envase vacío
    tramo(4, 4 + 10 * nivel, 2.6, liquido, borde=False)
    tramo(7, 11.5, 2.9, etiqueta, borde=False)
    tramo(8.4, 9.6, 1.6, (255, 255, 255), borde=False)
    tramo(10, 10.8, 1.6, letra, borde=False)
    return tapa_en[0] + ux * 8.5, tapa_en[1] + uy * 8.5


def bebe(nombre, dorado):
    """Toma el Hey Fit de un trago: lo sube, se lo lleva a la boca, echa la cabeza atrás y lo baja."""
    p = REPARTO[nombre]
    manga = p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"]
    cuadros = []
    for i, (tapa_en, ang, codo, atras, nivel) in enumerate(SORBOS):
        s = sprite(dict(p, bebe=True, gesto="parpadeo" if i >= 2 else None), "frente")
        if atras:                          # la cabeza sube sobre el cuerpo, sin dejar hueco en el cuello
            s.blit(s.subsurface((0, 0, W, PAD + 24)).copy(), (0, atras))
        lz = Lienzo()
        brazo(lz, p["ropa"], (20.9, 25.5), codo, 1.8)
        mano = botella(lz, tapa_en, ang, nivel, dorado)
        brazo(lz, manga, codo, mano, 1.7)
        lz.pintar(elipse(mano[0], mano[1], 2.1, 1.9), p["piel"])
        s.blit(lz.superficie(), (0, 0))
        cuadros.append(s)
    return cuadros


CARAS = ("normal", "parpadeo", "dolor", "cansado", "mareado", "mareado2", "feliz")


def caras(nombre):
    """Caritas para el HUD: la cabeza de frente con cada gesto, recortada al mismo cuadro."""
    base = {k: v for k, v in REPARTO[nombre].items() if k not in ("pose", "habla", "celular", "laptop", "lee")}
    cuadros = [sprite(dict(base, gesto=None if g == "normal" else g), "frente") for g in CARAS]
    alto = PAD + 26
    a = np.zeros((W, alto), bool)
    for c in cuadros:
        a |= pygame.surfarray.array_alpha(c)[:, :alto] > 0
    xs, ys = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]
    r = pygame.Rect(xs[0], ys[0], xs[-1] - xs[0] + 1, ys[-1] - ys[0] + 1)
    hoja = pygame.Surface((r.w * len(cuadros), r.h), pygame.SRCALPHA)
    for i, c in enumerate(cuadros):
        hoja.blit(c, (i * r.w, 0), r)
    return hoja


# (lado, hombro, codo, mano). Solo: las dos manos juntas arriba; de a dos: una mano cada uno, hacia el centro
EMPUNA = ((("izq", (5.1, 25.5), (0.8, 14.5), (11.4, 1.5)), ("der", (20.9, 25.5), (25.2, 14.5), (14.6, 1.5))),
          (("der", (20.9, 25.5), (27.2, 17), (28, 5)),),
          (("izq", (5.1, 25.5), (-1.2, 17), (-2, 2)),))
# el tajo: atrás (se prepara, manos arriba a la izquierda) y abajo (descargó, manos al pecho a la derecha)
EMPUNA_ATRAS = ((("izq", (5.1, 25.5), (-1.5, 13), (5.5, 0.5)), ("der", (20.9, 25.5), (21, 12), (8.5, -1.5))),
                (("der", (20.9, 25.5), (27.5, 15), (28, 1)),),
                (("izq", (5.1, 25.5), (-1.5, 15), (-2, -1)),))
EMPUNA_ABAJO = ((("izq", (5.1, 25.5), (8, 30), (18.5, 18.5)), ("der", (20.9, 25.5), (25.5, 26), (21.5, 16.5))),
                (("der", (20.9, 25.5), (27, 25), (28, 17)),),
                (("izq", (5.1, 25.5), (-1, 25), (-2, 16)),))


GUARDIA = {   # (lado, hombro, codo, mano) de espaldas: Chais alza las planchas, Crackpi levanta los puños
    "chais": ((("der", (20.9, 25.5), (26, 15), (23, 5)),), (("der", (20.9, 25.5), (26.5, 14), (23.5, 3.5)),)),
    "crackpi": ((("izq", (5.1, 25.5), (-2.5, 21), (-1.5, 11)), ("der", (20.9, 25.5), (28.5, 21), (27.5, 11))),
                (("izq", (5.1, 25.5), (-2.5, 21.5), (-1.5, 12.5)), ("der", (20.9, 25.5), (28.5, 21.5), (27.5, 12.5))))}


def guardia(nombre):
    """De espaldas, listo para pelear: dos cuadros que se alternan."""
    p = REPARTO[nombre]
    manga = p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"]
    cuadros = []
    for brazos in GUARDIA[nombre]:
        s = sprite(dict(p, alza=[b[0] for b in brazos]), "espalda")
        lz = Lienzo()
        for _, hombro, codo, mano in brazos:
            brazo(lz, p["ropa"], hombro, codo, 1.8)
            brazo(lz, manga, codo, mano, 1.7)
            if nombre == "chais":
                en_mano(lz, dict(p, planchas=True), mano[0], mano[1])
            else:
                lz.pintar(elipse(mano[0], mano[1], 2.3, 2.1), p["piel"])
        s.blit(lz.superficie(), (0, 0))
        cuadros.append(s)
    return cuadros


def empuna(nombre):
    """De espaldas alzando la espada: cuadro 0 solo, 1 quien está a la izquierda, 2 quien está a la derecha."""
    p = REPARTO[nombre]
    manga = p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"]
    cuadros = []
    for brazos in EMPUNA + EMPUNA_ATRAS + EMPUNA_ABAJO:
        s = sprite(dict(p, alza=[b[0] for b in brazos]), "espalda")
        lz = Lienzo()
        for _, hombro, codo, mano in brazos:
            brazo(lz, p["ropa"], hombro, codo, 1.8)
            brazo(lz, manga, codo, mano, 1.7)
            lz.pintar(elipse(mano[0], mano[1], 1.9, 1.8), p["piel"])
        s.blit(lz.superficie(), (0, 0))
        cuadros.append(s)
    return cuadros


def recorte(hojas):
    a = np.zeros((W, H), bool)
    for cuadros in hojas.values():
        for s in cuadros:
            a |= pygame.surfarray.array_alpha(s) > 0
    xs, ys = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]
    return pygame.Rect(xs[0], ys[0], xs[-1] - xs[0] + 1, ys[-1] - ys[0] + 1)


def main():
    pygame.init()
    os.makedirs(SALIDA, exist_ok=True)
    hojas = {}
    for n, p in REPARTO.items():
        if p.get("habla"):           # filas: boca cerrada / abierta; columnas: gesto
            hojas[n] = [sprite(p, "frente", g, b) for b in (0, 1, 0, 1) for g in range(3)]
        else:
            hojas[n] = [sprite(p, d, f) for d in VISTAS for f in range(3)]
    hojas["chais_sueno"] = sueno()   # 6 cuadros: los 3 de «frente» y los 3 de «izquierda»
    for n in ("crackpi", "willy", "bryan", "darcy"):
        hojas[n + "_sueno"] = sueno(n)
    for n in ("chais", "crackpi"):
        hojas[n + "_bebe"] = bebe(n, dorado=True)
        hojas[n + "_espada"] = empuna(n)
        hojas[n + "_guardia"] = guardia(n)
        hojas[n + "_empuja"] = [sprite(dict(REPARTO[n], empuja=True), d, f) for d in VISTAS for f in range(3)]
        hojas[n + "_monta"] = monta(n)
        hojas[n + "_duele"] = duele(n)
    for n in CLASE:
        hojas[f"clase_{n}_bebe"] = bebe("clase_" + n, dorado=False)
    for n in cae_nombres():
        hojas[n + "_cae"] = cae(n)
    caminan = caminantes()

    def grupo(n):                    # cada grupo con su recorte para no cambiar el tamaño de los demás
        if n.endswith("_sueno"):
            return n
        if n.endswith(("_bebe", "_espada", "_patea", "_guardia", "_empuja", "_monta", "_duele", "_cae")):
            return n.rsplit("_", 1)[1]
        if n in MENU:
            return "menu"
        return ("pose" if n.endswith(("_saluda", "_jala")) else "habla" if n.endswith("_habla")
                else "accion" if REPARTO[n].get("pose")
                else "parque" if n.startswith("parque_") else "")
    recortes = {g: recorte({n: c for n, c in hojas.items() if grupo(n) == g}) for g in {grupo(n) for n in hojas}}
    rn = recortes[""]
    eje = PAD + int(EJE)                             # centrado en el cuerpo aunque el brazo salga a un lado
    for n in caminan:                # con el recorte de su hoja base: el cuadro quieto y los de caminar calzan
        hojas[n + "_camina"] = [camina(REPARTO[n], d, i) for d in VISTAS for i in range(8)]
    for n in caminan:
        hojas[n + "_festeja"] = [festeja(REPARTO[n], d, f) for d in VISTAS for f in range(4)]
    for n in PATEAN:
        hojas[n + "_patea"] = [patea(REPARTO[n], d, f) for d in VISTAS for f in range(PATEA_CUADROS)]
    recortes["patea"] = recorte({n: c for n, c in hojas.items() if n.endswith("_patea")})
    r = recortes["patea"]
    medio = max(eje - r.left, r.right - eje)
    recortes["patea"] = pygame.Rect(eje - medio, r.y, 2 * medio, r.h)
    recortes["festeja"] = recorte({n: c for n, c in hojas.items() if n.endswith("_festeja")})
    r = recortes["festeja"]
    medio = max(eje - r.left, r.right - eje)
    recortes["festeja"] = pygame.Rect(eje - medio, r.y, 2 * medio, r.bottom - r.y)
    for g in ("bebe", "espada", "patea", "guardia", "empuja", "monta", "duele", "cae"):
        r = recortes[g]
        medio = max(eje - r.left, r.right - eje)
        recortes[g] = pygame.Rect(eje - medio, r.y, 2 * medio, r.h)
    for n, cuadros in hojas.items():
        r = recortes["festeja" if n.endswith("_festeja") else grupo(n[:-7] if n.endswith("_camina") else n)]
        k = len(cuadros) // 4 if n.endswith(("_camina", "_festeja", "_patea")) else 3
        hoja = pygame.Surface((r.w * k, r.h * 4), pygame.SRCALPHA)
        for i, s in enumerate(cuadros):
            hoja.blit(s, ((i % k) * r.w, (i // k) * r.h), r)
        pygame.image.save(hoja, os.path.join(SALIDA, n + ".png"))
    os.makedirs(os.path.join(SALIDA, "caras"), exist_ok=True)
    for n in ("chais", "crackpi", "willy", "bryan", "darcy"):
        pygame.image.save(caras(n), os.path.join(SALIDA, "caras", n + ".png"))
    print(f"{len(hojas)} hojas de {rn.w}x{rn.h} en {SALIDA}")


if __name__ == "__main__":
    main()
