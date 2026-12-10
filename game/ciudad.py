"""Barrios alrededor del campus: manzanas de casas de ladrillo, casas pintadas y tiendas.

Cada manzana entra a la lista del pintor como un edificio más (con su caja), y por
dentro dibuja sus lotes de lo lejano a lo cercano. Las paredes que dan a la calle
llevan ventanas y tiendas; las medianeras quedan de ladrillo, como en Lima.
"""
import math
import random

import pygame

from . import settings as S
from .engine3d import draw_poly, shade, wall_quad

PISO = 24
LADRILLO = [(168, 92, 66), (178, 104, 74), (156, 86, 64), (172, 98, 72)]
PINTURA = [(226, 214, 186), (232, 200, 120), (150, 180, 200), (214, 160, 140), (180, 200, 160),
           (236, 232, 222), (200, 120, 110), (190, 170, 210), (240, 226, 150)]
LETRERO = [(220, 40, 40), (250, 200, 40), (40, 90, 170), (30, 140, 80), (240, 240, 235), (240, 120, 30)]
LOSA, TECHO, VIDRIO, REJA = (156, 154, 148), (150, 146, 140), (50, 56, 68), (128, 130, 134)
TANQUE = (34, 34, 38)
TECHOS = [(150, 146, 140), (162, 156, 146), (138, 136, 134), (170, 160, 142), (146, 150, 156)]
ROPA = [(230, 70, 90), (250, 210, 70), (70, 130, 220), (240, 240, 235), (120, 200, 120), (236, 140, 60)]
FIERRO = (110, 70, 52)
CALIDA = (255, 206, 120)
from .textures import grado_color  # noqa: E402
LADRILLO, PINTURA, TECHOS = ([grado_color(c) for c in L] for L in (LADRILLO, PINTURA, TECHOS))
LUZ = {"w": 0.86, "e": 0.6, "s": 0.9, "n": 0.8}
DETALLE = 750


def _bruma(color, f):
    return tuple(int(c + (h - c) * f) for c, h in zip(color, S.CIELO))


class Lote:
    __slots__ = ("x0", "y0", "x1", "y1", "z1", "pisos", "color", "medianera", "ladrillo", "tienda",
                 "letrero", "frente", "tanque", "cx", "cy", "techo", "obra", "tendedero", "antena", "macetas",
                 "prendidas")

    def __init__(self, rng, x0, y0, x1, y1, frente):
        self.x0, self.y0, self.x1, self.y1 = x0, y0, x1, y1
        self.cx, self.cy = (x0 + x1) / 2, (y0 + y1) / 2
        self.pisos = rng.choices((1, 2, 3, 4, 5), (15, 35, 30, 15, 5))[0]
        self.z1 = self.pisos * PISO + (3 if rng.random() < 0.5 else 0)
        self.ladrillo = rng.random() < 0.45
        self.medianera = rng.choice(LADRILLO)
        self.color = self.medianera if self.ladrillo else rng.choice(PINTURA)
        self.tienda = rng.random() < 0.55
        self.letrero = rng.choice(LETRERO)
        self.frente = frente
        self.tanque = None
        if rng.random() < 0.7:
            self.tanque = (x0 + 9 + rng.random() * (x1 - x0 - 18), y0 + 9 + rng.random() * (y1 - y0 - 18))
        self.techo = rng.choice(TECHOS)
        self.obra = rng.random() < 0.3                     # último piso a medio hacer: fierros al aire
        self.tendedero = rng.random() < 0.4
        self.antena = rng.random() < 0.35
        self.macetas = rng.random() < 0.25
        self.prendidas = [rng.random() < S.VENTANAS_PRENDIDAS for _ in range(self.pisos * 2)]


def _fila(rng, a, b, hacer):
    """Parte el tramo [a, b] en lotes de 45 a 80 de frente."""
    cortes = [a]
    while b - cortes[-1] > 110:
        cortes.append(cortes[-1] + rng.uniform(45, 80))
    cortes.append(b)
    n = len(cortes) - 1
    return [hacer(cortes[i], cortes[i + 1], i == 0, i == n - 1) for i in range(n)]


def _manzana(rng, x0, y0, x1, y1):
    lotes = []
    if y1 - y0 > x1 - x0:
        m = (x0 + x1) / 2
        for a, b, cara in ((x0, m, "w"), (m, x1, "e")):
            lotes += _fila(rng, y0, y1, lambda p, q, pri, ult, a=a, b=b, cara=cara: Lote(
                rng, a, p, b, q, {cara} | ({"n"} if pri else set()) | ({"s"} if ult else set())))
    else:
        m = (y0 + y1) / 2
        for a, b, cara in ((y0, m, "n"), (m, y1, "s")):
            lotes += _fila(rng, x0, x1, lambda p, q, pri, ult, a=a, b=b, cara=cara: Lote(
                rng, p, a, q, b, {cara} | ({"w"} if pri else set()) | ({"e"} if ult else set())))
    return (x0, y0, x1, y1, max(L.z1 for L in lotes), lotes)


class Ciudad:
    noche, luces = False, []

    def __init__(self, seed=31):
        rng = random.Random(seed)
        self.manzanas = []
        for x0, x1 in ((-330, -30), (-760, -420)):
            y = -790.0
            while y < 4760:
                self.manzanas.append(_manzana(rng, x0, y, x1, min(y + 420, 4760)))
                y += 490
        for y0, y1 in ((-300, 20), (-760, -380), (3920, 4280), (4360, 4720)):
            x = 170.0
            while x < 1490:
                self.manzanas.append(_manzana(rng, x, y0, min(x + 400, 1520), y1))
                x += 470

    def sombras(self):
        return [(L.x0, L.y0, L.x1, L.y1, 0, L.z1) for m in self.manzanas for L in m[5]]

    def collect(self, cam, focus, out):
        fx, fy = focus
        R = S.VIEW_RADIUS
        for m in self.manzanas:
            x0, y0, x1, y1, h, _ = m
            if x1 < fx - R or x0 > fx + R or y1 < fy - R or y0 > fy + R * 0.8:
                continue
            if not self._en_pantalla(cam, m):
                continue
            px, py = (min(max(cam.x, x0), x1), min(max(cam.y, y0), y1)) if cam.fp else (x0, y1)
            out.append((px, py, (x0, y0, x1, y1), lambda s, c, m=m: self.draw_manzana(s, c, m)))

    @staticmethod
    def _en_pantalla(cam, m):
        x0, y0, x1, y1, h, _ = m
        pts = [cam.project(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (0, h + 12)]
        pts = [p for p in pts if p]
        if len(pts) < 8:
            return bool(pts)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return max(xs) > -10 and min(xs) < cam.w + 10 and max(ys) > -10 and min(ys) < cam.h + 10

    # ------------------------------------------------------------------
    def draw_manzana(self, surf, cam, m):
        lejos = S.VISTA_FP + 100
        lotes = []
        for L in m[5]:
            d = math.hypot(L.cx - cam.x, L.cy - cam.y)
            if cam.fp and (d > lejos or cam.depth(L.cx, L.cy) < -90):
                continue
            p = cam.project(L.cx, L.cy, L.z1 * 0.5)
            if p:
                r = (max(L.x1 - L.x0, L.y1 - L.y0) * 0.75 + L.z1 * cam.zk) * p[2]
                if p[0] + r < 0 or p[0] - r > cam.w or p[1] + r < 0 or p[1] - r > cam.h:
                    continue
            lotes.append((d, L))
        lotes.sort(key=lambda t: -t[0])
        for d, L in lotes:
            f = min(1.0, max(0.0, (d - 250) / (S.VISTA_FP - 250))) ** 0.8 * 0.88 if cam.fp else 0.0
            self._lote(surf, cam, L, f, d < DETALLE or not cam.fp)

    @staticmethod
    def _caras(cam, L):
        caras = []
        if cam.x < L.x0:
            caras.append(("w", L.x0 - 0.4, L.y1, L.x0 - 0.4, L.y0))
        elif cam.x > L.x1:
            caras.append(("e", L.x1 + 0.4, L.y0, L.x1 + 0.4, L.y1))
        if cam.y > L.y1:
            caras.append(("s", L.x0, L.y1 + 0.4, L.x1, L.y1 + 0.4))
        elif cam.y < L.y0:
            caras.append(("n", L.x1, L.y0 - 0.4, L.x0, L.y0 - 0.4))
        return caras

    def _lote(self, surf, cam, L, f, detalle):
        z1 = L.z1
        for cara, ax, ay, bx, by in self._caras(cam, L):
            frente = cara in L.frente
            col = _bruma(shade(L.color if frente else L.medianera, LUZ[cara]), f)
            draw_poly(surf, cam, wall_quad(ax, ay, bx, by, 0, z1), col, shade(col, 0.6) if f < 0.4 else None)
            if detalle and frente:
                self._fachada(surf, cam, L, LUZ[cara], ax, ay, bx, by, f)
        if cam.z <= z1 * cam.zk:
            return
        draw_poly(surf, cam, [(L.x0, L.y0, z1), (L.x1, L.y0, z1), (L.x1, L.y1, z1), (L.x0, L.y1, z1)],
                  _bruma(L.techo, f), shade(L.techo, 0.7) if f < 0.4 else None)
        if not detalle:
            return
        self._azotea(surf, cam, L, z1)
        if L.ladrillo:
            for x, y in ((L.x0 + 3, L.y1 - 3), (L.x1 - 3, L.y1 - 3)):
                a, b = cam.project(x, y, z1), cam.project(x, y, z1 + 8)
                if a and b:
                    pygame.draw.line(surf, (96, 76, 66), a[:2], b[:2])
        if L.tanque:
            a, b = cam.project(L.tanque[0], L.tanque[1], z1 + 9), cam.project(L.tanque[0], L.tanque[1], z1)
            if a and b:
                r = max(1, int(5 * a[2]))
                pygame.draw.rect(surf, TANQUE, (a[0] - r, a[1], 2 * r, max(1, b[1] - a[1])))
                pygame.draw.ellipse(surf, (58, 58, 64), (a[0] - r, a[1] - r * 0.4, 2 * r, max(1, r * 0.8)))

    def _brillo(self, cam, prendida, ax, ay, bx, by, t, z):
        if self.noche and prendida:
            q = cam.project(ax + (bx - ax) * t, ay + (by - ay) * t, z)
            if q:
                self.luces.append((q[0], q[1], 13 * q[2] + 3, CALIDA))

    @staticmethod
    def _azotea(surf, cam, L, z1):
        """Lo de arriba de una casa limeña: fierros de la obra, tendedero con ropa, antena y macetas."""
        def P(x, y, z):
            return cam.project(x, y, z)

        if L.obra:
            for x, y in ((L.x0 + 3, L.y0 + 3), (L.x1 - 3, L.y0 + 3), (L.x0 + 3, L.y1 - 3), (L.x1 - 3, L.y1 - 3),
                         (L.cx, L.y1 - 3)):
                a, b = P(x, y, z1), P(x, y, z1 + 18)
                if a and b:
                    pygame.draw.line(surf, FIERRO, a[:2], b[:2], max(1, int(a[2] * 1.5)))
                    pygame.draw.line(surf, (150, 96, 70), (b[0] - 1, b[1]), (b[0] + 1, b[1]))
        if L.tendedero:
            ya = L.y0 + (L.y1 - L.y0) * 0.35
            a, b = P(L.x0 + 6, ya, z1 + 9), P(L.x1 - 6, ya, z1 + 9)
            if a and b:
                pygame.draw.line(surf, (60, 60, 66), a[:2], b[:2])
                for i in range(4):
                    t = (i + 0.6) / 4.4
                    x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                    w = max(3, int(7 * a[2]))
                    pygame.draw.rect(surf, ROPA[(i + int(L.cx)) % len(ROPA)], (x - w / 2, y, w, max(2, int(w * 1.3))))
        if L.antena:
            a, b = P(L.x1 - 8, L.y0 + 8, z1), P(L.x1 - 8, L.y0 + 8, z1 + 22)
            if a and b:
                pygame.draw.line(surf, (70, 72, 80), a[:2], b[:2])
                for k in (0.3, 0.55):
                    y = a[1] + (b[1] - a[1]) * (1 - k)
                    pygame.draw.line(surf, (70, 72, 80), (b[0] - 4, y), (b[0] + 4, y))
        if L.macetas:
            for i in range(3):
                q = P(L.x0 + 8 + i * 9, L.y1 - 5, z1 + 2)
                if q:
                    r = max(2, int(3 * q[2]))
                    pygame.draw.rect(surf, (176, 96, 66), (q[0] - r, q[1], 2 * r, r))
                    pygame.draw.circle(surf, (64, 140, 70), (int(q[0]), int(q[1])), r)

    def _fachada(self, surf, cam, L, k, ax, ay, bx, by, f):
        """Ventanas por piso, vigas de concreto en las casas de ladrillo y tienda abajo."""
        def tramo(t0, t1, z0, z1, color):
            draw_poly(surf, cam, wall_quad(ax + (bx - ax) * t0, ay + (by - ay) * t0,
                                           ax + (bx - ax) * t1, ay + (by - ay) * t1, z0, z1), color)

        ancho = abs(bx - ax) + abs(by - ay)
        vidrio = _bruma(shade(VIDRIO, k * 1.1), f)
        calida = _bruma(shade(CALIDA, k), f)
        for p in range(L.pisos):
            luz = calida if L.prendidas[p * 2] else vidrio
            luz2 = calida if L.prendidas[p * 2 + 1] else vidrio
            z = p * PISO
            if p == 0 and L.tienda:
                tramo(0.1, 0.9, 1, 15, _bruma(shade(REJA, k), f))
                tramo(0.05, 0.95, 16, 21, _bruma(shade(L.letrero, k * 1.1), f))
            elif ancho < 58:
                tramo(0.25, 0.75, z + 8, z + 18, luz)
                self._brillo(cam, L.prendidas[p * 2], ax, ay, bx, by, 0.5, z + 13)
            else:
                tramo(0.14, 0.44, z + 8, z + 18, luz)
                tramo(0.56, 0.86, z + 8, z + 18, luz2)
                self._brillo(cam, L.prendidas[p * 2], ax, ay, bx, by, 0.29, z + 13)
                self._brillo(cam, L.prendidas[p * 2 + 1], ax, ay, bx, by, 0.71, z + 13)
            if L.ladrillo and p:
                tramo(0, 1, z - 2, z + 1, _bruma(shade(LOSA, k), f))
