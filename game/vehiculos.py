"""La Burrita y los autos en 3D: mallas de caras planas con calcomanías (ventanas, franjas, luces).

Cada cara tiene su normal: si mira hacia la cámara se dibuja, se ilumina según el sol
y se ordena por profundidad (algoritmo del pintor dentro del propio bus).
"""
import math

import pygame

from . import settings as S
from .engine3d import draw_poly, shade

SOL = (-S.LUZ_DX, -S.LUZ_DY, 1.0)
_n = math.sqrt(sum(v * v for v in SOL))
SOL = tuple(v / _n for v in SOL)

BLANCO = (238, 238, 232)
GUINDA = (128, 24, 40)
ORO = (226, 180, 52)
VIDRIO = (46, 58, 74)
LLANTA = (30, 30, 34)


FAROS, STOP = (255, 246, 196), (205, 30, 34)
EMISIVOS = (FAROS, STOP, (255, 170, 40))
CUERPO = "cuerpo"          # en los autos se reemplaza por el color de cada uno


def _luz(normal, color):
    if color in EMISIVOS:
        return color
    d = max(0.0, sum(a * b for a, b in zip(normal, SOL)))
    return shade(color, 0.76 + 0.3 * d)


def _rect_lado(y, x0, x1, z0, z1):
    """Rectángulo en un costado (plano y = constante), en el orden correcto para su normal."""
    if y > 0:
        return [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    return [(x1, y, z0), (x0, y, z0), (x0, y, z1), (x1, y, z1)]


def _circulo_lado(y, cx, cz, r, n=12, desde=0.0, hasta=math.tau):
    return [(cx + r * math.cos(desde + (hasta - desde) * i / n), y, cz + r * math.sin(desde + (hasta - desde) * i / n))
            for i in range(n + 1 if hasta - desde < math.tau else n)]


class Malla:
    """Caras en coordenadas locales: x hacia adelante, y hacia la derecha, z arriba."""

    def __init__(self):
        self.caras = []          # (puntos, normal, color, calcomanías, etiqueta)

    def cara(self, pts, normal, color, deco=(), tag=None):
        self.caras.append((pts, normal, color, list(deco), tag))


def _malla_burrita():
    L, W, H = 65.0, 18.0, 43.0
    m = Malla()
    perfil = [(-L, 5), (L, 5), (L, 20), (L - 5, H), (-L, H)]
    for lado in (1, -1):
        y = W * lado
        pts = [(x, y, z) for x, z in (perfil if lado > 0 else reversed(perfil))]
        deco = [(_rect_lado(y, -L, L, 6, 15), GUINDA), (_rect_lado(y, -L, L, 15, 17), ORO),
                (_rect_lado(y, -L, L, 5, 6.5), (60, 60, 64))]
        fin = 38 if lado > 0 else 56
        x = -60.0
        while x + 12 <= fin:
            deco.append((_rect_lado(y, x, x + 12.5, 24, 40), VIDRIO))
            deco.append(([(x + 2, y, 26), (x + 5, y, 26), (x + 10, y, 38.5), (x + 7, y, 38.5)]
                         if lado > 0 else [(x + 5, y, 26), (x + 2, y, 26), (x + 7, y, 38.5), (x + 10, y, 38.5)],
                         (84, 100, 120)))
            x += 15
        if lado > 0:
            deco += [(_rect_lado(y, 42, 57, 6, 41), (40, 40, 44)), (_rect_lado(y, 43, 49, 7.5, 40), VIDRIO),
                     (_rect_lado(y, 50, 56, 7.5, 40), VIDRIO)]
        else:
            deco.append((_rect_lado(y, 44, 58, 24, 40), VIDRIO))
        for rx in (-40, 30):
            deco.append((_circulo_lado(y, rx, 8, 11.5, 8, 0, math.pi), (34, 30, 30)))
        m.cara(pts, (0, lado, 0), BLANCO, deco, tag=lado)
    # frente: panel bajo y parabrisas inclinado
    m.cara([(L, -W, 5), (L, W, 5), (L, W, 20), (L, -W, 20)], (1, 0, 0), BLANCO,
           [([(L, -W, 4), (L, W, 4), (L, W, 8.5), (L, -W, 8.5)], (52, 52, 56)),
            ([(L, -15, 10), (L, -8, 10), (L, -8, 15), (L, -15, 15)], FAROS),
            ([(L, 8, 10), (L, 15, 10), (L, 15, 15), (L, 8, 15)], FAROS),
            ([(L, -5, 9.5), (L, 5, 9.5), (L, 5, 13), (L, -5, 13)], (236, 236, 236)),
            ([(L, -W, 15), (L, W, 15), (L, W, 17), (L, -W, 17)], ORO)])
    inc = (H - 20) / 5
    nf = (1 / math.hypot(1, 1 / inc), 0, (1 / inc) / math.hypot(1, 1 / inc))
    m.cara([(L, -W, 20), (L, W, 20), (L - 5, W, H), (L - 5, -W, H)], nf, (220, 220, 214),
           [([(L - 0.4, -16, 21.5), (L - 0.4, 16, 21.5), (L - 4.1, 16, 38.5), (L - 4.1, -16, 38.5)], VIDRIO),
            ([(L - 1.2, -12, 25), (L - 1.2, -4, 25), (L - 3.6, 2, 36), (L - 3.6, -6, 36)], (84, 100, 120)),
            ([(L - 4.2, -15, 39), (L - 4.2, 15, 39), (L - 4.8, 15, 42), (L - 4.8, -15, 42)], (24, 22, 20))],
           tag="cartel")
    # atrás
    m.cara([(-L, W, 5), (-L, -W, 5), (-L, -W, H), (-L, W, H)], (-1, 0, 0), BLANCO,
           [([(-L, W, 4), (-L, -W, 4), (-L, -W, 8.5), (-L, W, 8.5)], (52, 52, 56)),
            ([(-L, 15, 25), (-L, -15, 25), (-L, -15, 40), (-L, 15, 40)], VIDRIO),
            ([(-L, 17, 10), (-L, 12, 10), (-L, 12, 18), (-L, 17, 18)], STOP),
            ([(-L, -12, 10), (-L, -17, 10), (-L, -17, 18), (-L, -12, 18)], STOP),
            ([(-L, W, 6), (-L, -W, 6), (-L, -W, 15), (-L, W, 15)], GUINDA)])
    # techo con biseles
    T, R = H + 3, W - 3
    m.cara([(-L + 2, -R, T), (L - 7, -R, T), (L - 7, R, T), (-L + 2, R, T)], (0, 0, 1), (232, 232, 226),
           [([(-30, -6, T), (-12, -6, T), (-12, 6, T), (-30, 6, T)], (205, 205, 200))])
    m.cara([(-L, W, H), (L - 5, W, H), (L - 7, R, T), (-L + 2, R, T)], (0, 0.7, 0.7), (226, 226, 220))
    m.cara([(L - 5, -W, H), (-L, -W, H), (-L + 2, -R, T), (L - 7, -R, T)], (0, -0.7, 0.7), (226, 226, 220))
    m.cara([(L - 5, W, H), (L - 5, -W, H), (L - 7, -R, T), (L - 7, R, T)], (0.7, 0, 0.7), (226, 226, 220))
    m.cara([(-L, -W, H), (-L, W, H), (-L + 2, R, T), (-L + 2, -R, T)], (-0.7, 0, 0.7), (226, 226, 220))
    # equipo de aire acondicionado
    a0, a1, ay, az = 2, 26, 9, T + 6
    for pts, n in (([(a0, -ay, T), (a1, -ay, T), (a1, -ay, az), (a0, -ay, az)], (0, -1, 0)),
                   ([(a1, ay, T), (a0, ay, T), (a0, ay, az), (a1, ay, az)], (0, 1, 0)),
                   ([(a1, -ay, T), (a1, ay, T), (a1, ay, az), (a1, -ay, az)], (1, 0, 0)),
                   ([(a0, ay, T), (a0, -ay, T), (a0, -ay, az), (a0, ay, az)], (-1, 0, 0)),
                   ([(a0, -ay, az), (a1, -ay, az), (a1, ay, az), (a0, ay, az)], (0, 0, 1))):
        m.cara(pts, n, (196, 198, 204))
    return m


def _malla_auto():
    """Sedán: carrocería baja, cabina con parabrisas inclinados, faros y luces de freno."""
    L, W, B, T = 26.0, 13.0, 13.0, 23.5
    m = Malla()
    for lado in (1, -1):
        y = W * lado
        perfil = [(-L, 4), (L, 4), (L, 11), (L - 2, B), (-L + 1, B), (-L, 11.5)]
        pts = [(x, y, z) for x, z in (perfil if lado > 0 else reversed(perfil))]
        deco = [(_rect_lado(y, -L, L, 4, 5.5), (40, 40, 44)), (_rect_lado(y, -L + 2, L - 2, 9, 9.6), (210, 210, 214))]
        for rx in (-16, 16):
            deco.append((_circulo_lado(y, rx, 5.6, 7, 8, 0, math.pi), (30, 28, 28)))
        m.cara(pts, (0, lado, 0), CUERPO, deco, tag=lado)
        yc = (W - 1.5) * lado
        cab = [(-14, B), (11, B), (5, T), (-10, T)]
        vent = [(-12.5, B + 1.2), (-1.5, B + 1.2), (-1.5, T - 1.2), (-9.2, T - 1.2)]
        vent2 = [(0, B + 1.2), (9.2, B + 1.2), (4.3, T - 1.2), (0, T - 1.2)]
        orden = (lambda q: q) if lado > 0 else (lambda q: list(reversed(q)))
        m.cara(orden([(x, yc, z) for x, z in cab]), (0, lado, 0), CUERPO,
               [(orden([(x, yc + 0.3 * lado, z) for x, z in vent]), VIDRIO),
                (orden([(x, yc + 0.3 * lado, z) for x, z in vent2]), VIDRIO)])
    ny = W - 1.5
    m.cara([(L, -W, 4), (L, W, 4), (L, W, 11), (L, -W, 11)], (1, 0, 0), CUERPO,
           [([(L + 0.3, -W, 3.5), (L + 0.3, W, 3.5), (L + 0.3, W, 6.5), (L + 0.3, -W, 6.5)], (60, 60, 64)),
            ([(L + 0.4, -11.5, 7.5), (L + 0.4, -6, 7.5), (L + 0.4, -6, 10.2), (L + 0.4, -11.5, 10.2)], FAROS),
            ([(L + 0.4, 6, 7.5), (L + 0.4, 11.5, 7.5), (L + 0.4, 11.5, 10.2), (L + 0.4, 6, 10.2)], FAROS),
            ([(L + 0.4, -4, 7.2), (L + 0.4, 4, 7.2), (L + 0.4, 4, 9.8), (L + 0.4, -4, 9.8)], (40, 40, 44))])
    m.cara([(-L, W, 4), (-L, -W, 4), (-L, -W, 11.5), (-L, W, 11.5)], (-1, 0, 0), CUERPO,
           [([(-L - 0.3, W, 3.5), (-L - 0.3, -W, 3.5), (-L - 0.3, -W, 6.5), (-L - 0.3, W, 6.5)], (60, 60, 64)),
            ([(-L - 0.4, 12, 7.5), (-L - 0.4, 7, 7.5), (-L - 0.4, 7, 10.5), (-L - 0.4, 12, 10.5)], STOP),
            ([(-L - 0.4, -7, 7.5), (-L - 0.4, -12, 7.5), (-L - 0.4, -12, 10.5), (-L - 0.4, -7, 10.5)], STOP),
            ([(-L - 0.4, 3.5, 6.8), (-L - 0.4, -3.5, 6.8), (-L - 0.4, -3.5, 9.6), (-L - 0.4, 3.5, 9.6)], (236, 236, 230))])
    m.cara([(L - 2, -W, B), (L - 2, W, B), (11, W, B), (11, -W, B)], (0.08, 0, 1), CUERPO)
    m.cara([(L, -W, 11), (L, W, 11), (L - 2, W, B), (L - 2, -W, B)], (0.7, 0, 0.7), CUERPO)
    m.cara([(-14, -W, B), (-14, W, B), (-L + 1, W, B), (-L + 1, -W, B)], (0, 0, 1), CUERPO)
    for x0, x1, n in ((11, 5, (0.86, 0, 0.5)), (-14, -10, (-0.93, 0, 0.36))):
        pts = [(x0, -ny, B), (x0, ny, B), (x1, ny, T), (x1, -ny, T)]
        if n[0] < 0:
            pts = [pts[1], pts[0], pts[3], pts[2]]
        k = 0.12
        vidrio = [(a + (x1 - x0) * k * (1 if z == B else -1), b * 0.85, z + (1 if z == B else -1)) for a, b, z in pts]
        m.cara(pts, n, CUERPO, [(vidrio, VIDRIO)])
    m.cara([(-10, -ny, T), (5, -ny, T), (5, ny, T), (-10, ny, T)], (0, 0, 1), CUERPO)
    m.cara([(-L + 1, -W, B), (-L, -W, 11.5), (-L, W, 11.5), (-L + 1, W, B)], (-0.7, 0, 0.7), CUERPO)
    return m


BURRITA = _malla_burrita()
RUEDAS = [(rx, lado * 18.6) for rx in (-40, 30) for lado in (1, -1)]
AUTO = _malla_auto()
RUEDAS_AUTO = [(rx, lado * 13.4) for rx in (-16, 16) for lado in (1, -1)]


def _hull(pts):
    pts = sorted(set(pts))
    if len(pts) < 3:
        return pts
    cruz = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    abajo, arriba = [], []
    for p in pts:
        while len(abajo) >= 2 and cruz(abajo[-2], abajo[-1], p) <= 0:
            abajo.pop()
        abajo.append(p)
    for p in reversed(pts):
        while len(arriba) >= 2 and cruz(arriba[-2], arriba[-1], p) <= 0:
            arriba.pop()
        arriba.append(p)
    return abajo[:-1] + arriba[:-1]


def _sombra(surf, cam, base, alto):
    pts = base + [(x + alto * S.LUZ_DX, y + alto * S.LUZ_DY) for x, y in base]
    scr = cam.poly([(x, y, 0.5) for x, y in _hull(pts)])
    if len(scr) < 3:
        return
    xs, ys = [p[0] for p in scr], [p[1] for p in scr]
    x0, y0 = max(0, int(min(xs))), max(0, int(min(ys)))
    x1, y1 = min(cam.w, int(max(xs)) + 1), min(cam.h, int(max(ys)) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    capa = pygame.Surface((x1 - x0, y1 - y0), pygame.SRCALPHA)
    pygame.draw.polygon(capa, (25, 25, 35, 82), [(x - x0, y - y0) for x, y in scr])
    surf.blit(capa, (x0, y0))


def _dibujar(surf, cam, malla, x, y, ang, ruedas, r, medio, alto, cuerpo=None, cartel=None):
    """Pinta una malla con su sombra: caras de frente a la cámara, de la más lejana a la más cercana."""
    ca, sa = math.cos(ang), math.sin(ang)
    mundo = lambda p: (x + p[0] * ca - p[1] * sa, y + p[0] * sa + p[1] * ca, p[2])
    giro = lambda n: (n[0] * ca - n[1] * sa, n[0] * sa + n[1] * ca, n[2])
    L, W = medio
    _sombra(surf, cam, [mundo((a, b, 0))[:2] for a, b in ((-L, -W), (L, -W), (L, W), (-L, W))], alto)
    cz_cam = cam.z / cam.zk
    ly = -(cam.x - x) * sa + (cam.y - y) * ca          # de qué costado está la cámara
    lado_visto = 1 if ly > W else -1 if ly < -W else 0
    vis = []
    for pts, n, color, deco, tag in malla.caras:
        w = [mundo(p) for p in pts]
        nw = giro(n)
        cx, cy, cz = (sum(p[i] for p in w) / len(w) for i in range(3))
        if nw[0] * (cam.x - cx) + nw[1] * (cam.y - cy) + nw[2] * (cz_cam - cz) <= 0:
            continue
        vis.append((cam.depth(cx, cy, cz), w, nw, cuerpo if color == CUERPO else color, deco, tag))
    for rx, ry in ruedas:
        if (ry > 0) != (lado_visto > 0) or not lado_visto:
            _rueda(surf, cam, mundo, rx, ry, r)
    vis.sort(key=lambda v: -v[0])
    for _, w, nw, color, deco, tag in vis:
        draw_poly(surf, cam, w, _luz(nw, color), shade(color, 0.55))
        for pts, col in deco:
            draw_poly(surf, cam, [mundo(p) for p in pts], _luz(nw, col))
        if tag in (1, -1):
            for rx, ry in ruedas:
                if (ry > 0) == (tag > 0):
                    _rueda(surf, cam, mundo, rx, ry, r)
        elif tag == "cartel" and cartel:
            _cartel(surf, cam, mundo(cartel))


def dibujar_burrita(surf, cam, b):
    _dibujar(surf, cam, BURRITA, b.x, b.y, b.ang, RUEDAS, 8.5, (65, 18), 46, cartel=(60.4, 0, 40.5))


def dibujar_auto(surf, cam, x, y, ang, color):
    _dibujar(surf, cam, AUTO, x, y, ang, RUEDAS_AUTO, 5.6, (26, 13), 24, cuerpo=color)


def _rueda(surf, cam, mundo, rx, ry, r=8.5):
    y = ry + (0.6 if ry > 0 else -0.6)
    k = r / 8.5
    draw_poly(surf, cam, [mundo(p) for p in _circulo_lado(y, rx, r, r, 12)], LLANTA)
    draw_poly(surf, cam, [mundo(p) for p in _circulo_lado(y + (0.3 if ry > 0 else -0.3), rx, r, 4.2 * k, 8)],
              (150, 152, 158))
    draw_poly(surf, cam, [mundo(p) for p in _circulo_lado(y + (0.4 if ry > 0 else -0.4), rx, r, 1.6 * k, 6)],
              (90, 92, 98))


_letrero = {}


def _cartel(surf, cam, centro):
    """Letrero de ruta en LED ámbar sobre el parabrisas."""
    p = cam.project(*centro)
    if not p:
        return
    ancho = int(30 * p[2])
    if ancho < 18 or ancho > 900:
        return
    if "img" not in _letrero:
        f = pygame.font.SysFont("arial", 30, bold=True)
        _letrero["img"] = f.render("UNI · CIUDAD UNIVERSITARIA", True, (255, 170, 40))
    img = _letrero["img"]
    img = pygame.transform.smoothscale(img, (ancho, max(2, int(img.get_height() * ancho / img.get_width()))))
    surf.blit(img, img.get_rect(center=(int(p[0]), int(p[1]))))
