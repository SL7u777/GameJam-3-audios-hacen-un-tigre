"""Mapa simplificado de la Ciudad Universitaria de la UNI (Rímac, Lima).

La ruta sigue el recorrido del mapa de referencia: sale de la Facultad de
Ciencias (Pabellón R, junto a la Puerta 5), baja por la avenida central
pasando el Estadio, la FIEECS, Admisión, la FIGMM, la Biblioteca y el
Coliseo, y termina en el Rectorado frente a la puerta principal.

Las medidas no son exactas: es un mapa de videojuego, no un plano.
"""
import math
import random
from dataclasses import dataclass, field

import pygame

from . import settings as S
from .engine3d import (draw_box, draw_hill, draw_poly, ground_ellipse, ground_rect, shade,
                       wall_quad, windows_south)

# Ruta Ciencias -> Rectorado (la línea verde del mapa de referencia)
ROUTE = [(400, 425), (760, 425), (760, 3000), (950, 3200), (950, 3530), (1300, 3530)]

GOAL = (1300, 3500)          # entrada del Rectorado
GOAL_RADIUS = 115
START = (400, 450)            # puerta del Pabellón R (Facultad de Ciencias)

POI = {
    "lapida_vaquita": (505, 330),
    "manchas": (610, 1255),
    "cientifico": (930, 2030),   # fuente ENFEN
    "SENAMHI": (440, 860),       # dentro del Estadio
    "INDECI": (1120, 2470),      # frente al Coliseo
    "willy": (865, 2530),
    "copiadora": (655, 1995),
}

HEYFIT_SPOTS = [(760, 700), (520, 1330), (1010, 1760), (690, 2210), (1210, 2820),
                (900, 3120), (400, 2050), (1140, 1050)]
PLANCHA_SPOTS = [(440, 500), (760, 1600), (1160, 1910), (600, 2920), (1040, 3380), (300, 1320)]

BUS_STOPS = {0: "Paradero Ciencias", 1: "Paradero Estadio", 2: "Paradero Biblioteca",
             3: "Paradero Rectorado"}
BUS_STOP_POINTS = [(470, 425), (760, 1000), (760, 2050), (950, 3420)]


@dataclass
class Building:
    name: str
    x0: float
    y0: float
    x1: float
    y1: float
    h: float
    style: str = "concreto"
    color: tuple = (185, 180, 170)
    label: bool = True
    solid: bool = True
    extra: dict = field(default_factory=dict)

    @property
    def rect(self):
        return pygame.Rect(self.x0, self.y0, self.x1 - self.x0, self.y1 - self.y0)

    @property
    def center(self):
        return ((self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2)


def _buildings():
    B = Building
    return [
        # --- Norte: Facultad de Ciencias (Pabellón R) y alrededores ---------
        B("Facultad de Ciencias (Pab. R)", 170, 215, 440, 360, 115, "ciencias", (196, 196, 190)),
        B("FIEE - Eléctrica y Electrónica", 570, 170, 900, 330, 120, "concreto", (205, 200, 185)),
        B("Comunicaciones", 1000, 195, 1260, 340, 90, "concreto", (190, 185, 175)),
        B("Puerta 5", 120, 395, 140, 405, 70, "pilar", (150, 30, 45), label=False),
        B("", 120, 445, 140, 455, 70, "pilar", (150, 30, 45), label=False),
        # --- Estadio --------------------------------------------------------
        B("Tribuna Estadio UNI", 205, 590, 240, 1120, 45, "tribuna", (170, 170, 175), label=False),
        B("", 650, 640, 690, 1070, 30, "tribuna", (170, 170, 175), label=False),
        # --- Centro ---------------------------------------------------------
        B("FIEECS - Económica y Estadística", 840, 1140, 1090, 1290, 105, "concreto", (214, 196, 160)),
        B("Admisión UNI", 175, 1420, 420, 1560, 70, "concreto", (200, 190, 175)),
        B("FIGMM - Geológica y Minera", 1050, 1490, 1235, 1680, 110, "ladrillo", (170, 95, 70)),
        B("FIC - Civil", 300, 1690, 600, 1870, 95, "concreto", (190, 190, 185)),
        B("Biblioteca Central", 830, 1870, 1050, 1995, 95, "biblioteca", (210, 205, 195)),
        B("Fotocopiadora", 615, 1925, 700, 1975, 32, "copias", (90, 120, 170)),
        B("Coliseo Deportivo UNI", 1000, 2190, 1235, 2420, 70, "coliseo", (200, 110, 70)),
        B("Comedor Universitario", 440, 2240, 680, 2400, 60, "comedor", (205, 190, 150)),
        B("Donde Willy", 825, 2455, 905, 2505, 36, "bodega", (235, 200, 60)),
        B("FIM - Mecánica", 300, 2580, 600, 2760, 100, "concreto", (185, 180, 175)),
        B("FIIS - Sistemas", 860, 2600, 1060, 2740, 110, "ladrillo", (165, 90, 70)),
        B("FIQT - Química y Textil", 1110, 2950, 1410, 3130, 105, "concreto", (200, 195, 185)),
        B("CEPS-UNI", 420, 3160, 680, 3300, 80, "concreto", (195, 190, 180)),
        # --- Sur: Rectorado -------------------------------------------------
        B("Rectorado UNI", 1010, 3250, 1590, 3410, 140, "rectorado", (238, 228, 205)),
    ]


TREE_POSITIONS = [
    (470, 260), (540, 250), (980, 270), (300, 480), (560, 500), (950, 520), (1150, 520),
    (690, 560), (840, 640), (840, 900), (680, 1180), (300, 1280), (420, 1600),
    (980, 1400), (1200, 1400), (850, 1560), (680, 1700), (1150, 1800), (480, 2000),
    (330, 2180), (980, 2150), (720, 2480), (1000, 2480), (1250, 2620), (440, 2860),
    (850, 2880), (1050, 2860), (300, 3050), (720, 3120), (850, 3380), (880, 3640),
    (1440, 3150), (1480, 3460), (1130, 3640), (1450, 3640), (620, 3420),
]
PALM_POSITIONS = [(1060, 3470), (1540, 3470), (1180, 3600), (1420, 3600)]

ROADS = [
    (130, 380, 1520, 470),     # pista norte (Puerta 5)
    (715, 380, 805, 3020),     # avenida central
    (150, 1305, 1480, 1395),   # pista de Admisión
    (150, 2005, 1480, 2095),   # pista del Coliseo
    (905, 3180, 995, 3575),    # bajada al Rectorado
    (905, 3485, 1500, 3575),   # frente del Rectorado
    (1255, 470, 1345, 2900),   # pista este
]
GRASS = [
    (450, 230, 555, 370), (930, 360, 1240, 380), (820, 520, 1230, 1110),
    (160, 1580, 430, 1660), (845, 1410, 1060, 1820), (300, 2120, 680, 2230),
    (850, 2120, 990, 2420), (1010, 3420, 1240, 3480), (1360, 3420, 1590, 3480),
    (1010, 3590, 1590, 3680), (300, 3330, 880, 3480),
]
HILLS = [(1560, -200, 1950, 900, 300), (1540, 850, 1950, 2000, 360),
         (1560, 1950, 1950, 3100, 320), (1590, 3050, 1950, 4000, 260)]

LABEL_ZONES = [
    ("Estadio UNI", (445, 860)),
    ("Av. Túpac Amaru", (65, 1500)),
    ("Av. Túpac Amaru", (65, 2600)),
    ("Puerta principal", (1300, 3740)),
    ("Cerro", (1700, 1500)),
]


def route_length(route=ROUTE):
    return sum(math.dist(route[i], route[i + 1]) for i in range(len(route) - 1))


def point_on_route(dist, route=ROUTE):
    """Punto y ángulo a una distancia dada a lo largo de la ruta."""
    for i in range(len(route) - 1):
        a, b = route[i], route[i + 1]
        seg = math.dist(a, b)
        if dist <= seg or i == len(route) - 2:
            t = max(0.0, min(1.0, dist / seg))
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), math.atan2(b[1] - a[1], b[0] - a[0])
        dist -= seg
    return route[-1], 0.0


def nearest_route_index(x, y, route=ROUTE):
    """Índice del siguiente punto de la ruta para alguien en (x, y)."""
    best, best_i = 1e18, 0
    for i in range(len(route) - 1):
        a, b = route[i], route[i + 1]
        abx, aby = b[0] - a[0], b[1] - a[1]
        t = max(0, min(1, ((x - a[0]) * abx + (y - a[1]) * aby) / (abx * abx + aby * aby)))
        px, py = a[0] + abx * t, a[1] + aby * t
        d = (px - x) ** 2 + (py - y) ** 2
        if d < best:
            best, best_i = d, i + 1
    return best_i


class World:
    """Datos del campus + colisiones + dibujo del escenario 3D."""

    def __init__(self, fonts):
        self.buildings = _buildings()
        self.solids = [b for b in self.buildings if b.solid]
        self.fonts = fonts
        self._text_cache = {}
        rnd = random.Random(7)
        self.cars = [{"x": rnd.choice((40, 95)), "y": rnd.uniform(0, S.WORLD_H),
                      "col": rnd.choice([(200, 40, 40), (240, 240, 240), (60, 90, 160), (230, 190, 40)])}
                     for _ in range(10)]
        for c in self.cars:
            c["v"] = 200 if c["x"] < 70 else -200
        self.arrows = self._route_arrows()

    # ------------------------------------------------------------------
    # Colisiones
    # ------------------------------------------------------------------
    def blocked(self, x, y, r):
        if not (150 + r <= x <= 1540 - r and 120 + r <= y <= 3740 - r):
            return True
        for b in self.solids:
            if b.x0 - r < x < b.x1 + r and b.y0 - r < y < b.y1 + r:
                return True
        return False

    def move(self, x, y, dx, dy, r):
        """Movimiento con deslizamiento contra paredes (ejes separados)."""
        if self.blocked(x, y, r):          # si quedó dentro de un borde, dejarlo salir
            return x + dx, y + dy
        nx = x + dx
        if not self.blocked(nx, y, r):
            x = nx
        ny = y + dy
        if not self.blocked(x, ny, r):
            y = ny
        return x, y

    def nearest_free(self, x, y, r=12):
        """Punto libre más cercano (búsqueda en espiral)."""
        if not self.blocked(x, y, r):
            return x, y
        for rad in range(10, 400, 10):
            for k in range(16):
                a = k / 16 * math.tau
                px, py = x + math.cos(a) * rad, y + math.sin(a) * rad
                if not self.blocked(px, py, r):
                    return px, py
        return x, y

    def random_free_point(self, rnd, r=12):
        for _ in range(200):
            if rnd.random() < 0.7:
                rx0, ry0, rx1, ry1 = rnd.choice(ROADS)
                x, y = rnd.uniform(rx0, rx1), rnd.uniform(ry0, ry1)
            else:
                x, y = rnd.uniform(180, 1500), rnd.uniform(200, 3650)
            if not self.blocked(x, y, r):
                return x, y
        return START

    def update(self, dt):
        for c in self.cars:
            c["y"] += c["v"] * dt
            if c["y"] > S.WORLD_H + 200:
                c["y"] = -200
            elif c["y"] < -200:
                c["y"] = S.WORLD_H + 200

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def _route_arrows(self):
        arrows, d, total = [], 160.0, route_length()
        while d < total - 120:
            (x, y), ang = point_on_route(d)
            arrows.append((x, y, ang))
            d += 190
        return arrows

    def draw_ground(self, surf, cam, focus):
        fx, fy = focus
        near = lambda x0, y0, x1, y1: not (x1 < fx - S.VIEW_RADIUS or x0 > fx + S.VIEW_RADIUS or
                                           y1 < fy - S.VIEW_RADIUS or y0 > fy + S.VIEW_RADIUS)
        # Av. Túpac Amaru (fuera del campus) y vereda
        ground_rect(surf, cam, -400, fy - 1500, 130, fy + 900, (120, 118, 115))
        ground_rect(surf, cam, 63, fy - 1500, 67, fy + 900, (240, 240, 230))
        ground_rect(surf, cam, 130, fy - 1500, 150, fy + 900, S.GUINDA_DARK)   # reja
        if fy > 3000:
            ground_rect(surf, cam, -400, 3700, 2000, 3900, (120, 118, 115))
            ground_rect(surf, cam, -400, 3797, 2000, 3803, (240, 240, 230))
            ground_rect(surf, cam, 150, 3680, 1560, 3700, S.GUINDA_DARK)
        for g in GRASS:
            x0, y0, x1, y1 = min(g[0], g[2]), min(g[1], g[3]), max(g[0], g[2]), max(g[1], g[3])
            if near(x0, y0, x1, y1):
                ground_rect(surf, cam, x0, y0, x1, y1, S.CESPED)
        # Estadio: pista atlética + campo
        if near(240, 580, 650, 1140):
            ground_ellipse(surf, cam, 445, 860, 200, 285, (180, 80, 60), 32)
            ground_ellipse(surf, cam, 445, 860, 160, 240, (90, 150, 70), 32)
            ground_rect(surf, cam, 345, 720, 545, 1000, (100, 160, 78))
        for r in ROADS:
            if near(*r):
                ground_rect(surf, cam, *r, S.PISTA)
        # Plaza roja del Rectorado
        if near(1000, 3410, 1600, 3600):
            ground_rect(surf, cam, 1000, 3410, 1600, 3480, (170, 60, 55))
            ground_rect(surf, cam, 1240, 3410, 1360, 3590, (170, 60, 55))
            ground_ellipse(surf, cam, GOAL[0], GOAL[1], GOAL_RADIUS * 0.8, GOAL_RADIUS * 0.45,
                           (200, 80, 70), 24)
        # Flechas pintadas que marcan la ruta al Rectorado
        for x, y, ang in self.arrows:
            if abs(x - fx) > S.VIEW_RADIUS or abs(y - fy) > S.VIEW_RADIUS:
                continue
            ca, sa = math.cos(ang), math.sin(ang)
            tip = (x + ca * 26, y + sa * 26, 0)
            l = (x - ca * 10 - sa * 18, y - sa * 10 + ca * 18, 0)
            m = (x + ca * 2, y + sa * 2, 0)
            rr = (x - ca * 10 + sa * 18, y - sa * 10 - ca * 18, 0)
            draw_poly(surf, cam, [tip, l, m, rr], (235, 230, 200))

    def collect_drawables(self, cam, focus, sprites, out):
        """Agrega edificios, árboles y cerros a la lista ordenada por profundidad."""
        fx, fy = focus
        R = S.VIEW_RADIUS
        for hill in HILLS:
            x0, y0, x1, y1, h = hill
            if y1 > fy - R - 600 and y0 < fy + R:
                out.append((y1 - 9000, lambda s, c, hill=hill: draw_hill(s, c, *hill[:4], hill[4], (150, 120, 90))))
        for b in self.buildings:
            if b.x1 < fx - R or b.x0 > fx + R or b.y1 < fy - R or b.y0 > fy + R * 0.8:
                continue
            out.append((b.y1, lambda s, c, b=b: self.draw_building(s, c, b)))
        for (x, y) in TREE_POSITIONS:
            if abs(x - fx) < R and -R < y - fy < R * 0.8:
                img = sprites.trees[(int(x) // 7) % 2]
                out.append((y, lambda s, c, x=x, y=y, img=img: self._billboard(s, c, img, x, y, 70)))
        for (x, y) in PALM_POSITIONS:
            if abs(x - fx) < R and -R < y - fy < R * 0.8:
                out.append((y, lambda s, c, x=x, y=y: self._billboard(s, c, sprites.palm, x, y, 85)))
        for car in self.cars:
            if abs(car["y"] - fy) < R:
                out.append((car["y"] + 20, lambda s, c, car=car: self._draw_car(s, c, car)))

    def _billboard(self, surf, cam, img, x, y, h):
        from .engine3d import blit_billboard
        blit_billboard(surf, cam, img, x, y, 0, h)

    def _draw_car(self, surf, cam, car):
        x0, y0 = car["x"] - 14, car["y"] - 26
        draw_box(surf, cam, x0, y0, x0 + 28, y0 + 52, 16, car["col"])
        draw_box(surf, cam, x0 + 3, y0 + 14, x0 + 25, y0 + 38, 12, (60, 70, 85), z0=16)

    # ------------------------------------------------------------------
    def text(self, txt, size, color):
        key = (txt, size, color)
        if key not in self._text_cache:
            self._text_cache[key] = self.fonts.get(size, bold=True).render(txt, True, color)
        return self._text_cache[key]

    def draw_building(self, surf, cam, b):
        style = b.style
        x0, y0, x1, y1, h = b.x0, b.y0, b.x1, b.y1, b.h
        if style == "rectorado":
            self._draw_rectorado(surf, cam, b)
            return
        if style == "ciencias":
            self._draw_ciencias(surf, cam, b)
            return
        if style == "pilar":
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color)
            return
        if style == "tribuna":
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color, top=(130, 130, 140))
            return
        if style == "coliseo":
            draw_box(surf, cam, x0, y0, x1, y1, h, (205, 200, 190),
                     south_decor=lambda s, c: windows_south(s, c, x0, x1, y1, 0, h, 8, 1, (90, 100, 120)))
            # techo curvo (arco aproximado con tiras)
            n = 6
            for i in range(n):
                ya, yb = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
                za = h + 40 * math.sin(math.pi * i / n)
                zb = h + 40 * math.sin(math.pi * (i + 1) / n)
                draw_poly(surf, cam, [(x0, ya, za), (x1, ya, za), (x1, yb, zb), (x0, yb, zb)],
                          shade(b.color, 0.85 + 0.05 * i), shade(b.color, 0.5))
            if cam.y > y1:
                draw_poly(surf, cam, [(x0, y1, h), (x1, y1, h), (x1, y1, h + 1)], shade(b.color, 0.7))
            return
        if style == "bodega":
            def awning(s, c):
                w = (x1 - x0) / 6
                for i in range(6):
                    col = (220, 40, 40) if i % 2 == 0 else (250, 250, 245)
                    draw_poly(s, c, [(x0 + i * w, y1, h - 8), (x0 + (i + 1) * w, y1, h - 8),
                                     (x0 + (i + 1) * w, y1 + 16, h - 18), (x0 + i * w, y1 + 16, h - 18)], col)
                draw_poly(s, c, wall_quad(x0 + 25, y1 + 0.5, x1 - 25, y1 + 0.5, 0, 22), (70, 50, 40))
                self._sign(s, c, (x0 + x1) / 2, y1 + 1, h + 10, "DONDE WILLY", (180, 30, 30), (250, 230, 120))
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color, south_decor=awning)
            return
        if style == "copias":
            def deco(s, c):
                self._sign(s, c, (x0 + x1) / 2, y1 + 1, h + 8, "COPIAS", (250, 250, 245), (30, 60, 140))
                draw_poly(s, c, wall_quad(x0 + 20, y1 + 0.5, x1 - 20, y1 + 0.5, 0, 22), (40, 40, 50))
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color, south_decor=deco)
            return
        if style == "comedor":
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color,
                     south_decor=lambda s, c: windows_south(s, c, x0, x1, y1, 0, h, 7, 1, (90, 80, 70)))
            return
        if style == "ladrillo":
            def deco(s, c):
                windows_south(s, c, x0, x1, y1, 8, h, max(3, int((x1 - x0) / 32)), max(2, int(h / 30)),
                              (70, 85, 105))
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color, south_decor=deco)
            return
        if style == "biblioteca":
            def deco(s, c):
                windows_south(s, c, x0, x1, y1, 10, h, 9, 2, (80, 110, 140))
                for i in range(6):
                    px = x0 + 20 + i * (x1 - x0 - 40) / 5
                    draw_poly(s, c, wall_quad(px - 5, y1 + 6, px + 5, y1 + 6, 0, h), (235, 232, 225))
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color, south_decor=deco)
            return
        # concreto genérico con bandas de ventanas
        def deco(s, c):
            windows_south(s, c, x0, x1, y1, 8, h, max(3, int((x1 - x0) / 30)), max(2, int(h / 30)),
                          (80, 95, 115))
        draw_box(surf, cam, x0, y0, x1, y1, h, b.color, south_decor=deco)

    def _sign(self, surf, cam, x, y, z, text, bg, fg, scale=1.0):
        """Letrero plano con texto, pegado a una fachada sur."""
        p = cam.project(x, y, z)
        if not p:
            return
        sx, sy, k = p
        img = self.text(text, 28, fg)
        w = max(4, int(img.get_width() * 0.42 * k * scale))
        h = max(3, int(img.get_height() * 0.42 * k * scale))
        if w > 600:
            return
        img = pygame.transform.smoothscale(img, (w, h))
        r = img.get_rect(center=(sx, sy))
        pygame.draw.rect(surf, bg, r.inflate(8 * k, 4 * k))
        surf.blit(img, r)

    def _draw_ciencias(self, surf, cam, b):
        """Pabellón R: concreto gris, bloque de ladrillo y pórtico con la R."""
        x0, y0, x1, y1, h = b.x0, b.y0, b.x1, b.y1, b.h

        def deco(s, c):
            # bandas horizontales de ventanas (como en la foto)
            for zb in (12, 48, 82):
                draw_poly(s, c, wall_quad(x0 + 6, y1 + 0.5, x1 - 70, y1 + 0.5, zb, zb + 22), (85, 100, 115))
                for i in range(12):
                    px = x0 + 6 + i * (x1 - 76 - x0) / 11
                    draw_poly(s, c, wall_quad(px - 1, y1 + 0.6, px + 1, y1 + 0.6, zb, zb + 22), (200, 200, 195))
            self._sign(s, c, (x0 + x1 - 70) / 2, y1 + 1, 40, "FACULTAD DE CIENCIAS", (196, 196, 190),
                       (150, 50, 50), 0.6)
        draw_box(surf, cam, x0, y0, x1, y1, h, b.color, south_decor=deco)
        # bloque de ladrillo
        draw_box(surf, cam, x1 - 70, y0 + 20, x1, y1 + 10, h * 0.85, (175, 90, 65),
                 south_decor=lambda s, c: windows_south(s, c, x1 - 70, x1, y1 + 10, 10, h * 0.85, 2, 3,
                                                        (80, 95, 110)))
        # pórtico con el letrero "R"
        px0, px1 = x1 - 120, x1 - 72
        draw_box(surf, cam, px0, y1, px0 + 8, y1 + 45, 90, (190, 190, 185))
        draw_box(surf, cam, px1 - 8, y1, px1, y1 + 45, 90, (190, 190, 185))
        draw_box(surf, cam, px0, y1, px1, y1 + 45, 18, (200, 200, 195), z0=90)
        p = cam.project((px0 + px1) / 2, y1 + 45.5, 99)
        if p:
            sx, sy, k = p
            size = max(4, int(24 * k))
            pygame.draw.rect(surf, (110, 30, 30), (sx - size / 2, sy - size / 2, size, size))
            letter = self.text("R", 40, (240, 200, 60))
            letter = pygame.transform.smoothscale(letter, (max(2, int(size * 0.6)), max(2, int(size * 0.9))))
            surf.blit(letter, letter.get_rect(center=(sx, sy)))

    def _draw_rectorado(self, surf, cam, b):
        """Rectorado: franjas verticales rojas y crema, torre central y bandera."""
        x0, y0, x1, y1, h = b.x0, b.y0, b.x1, b.y1, b.h
        red = (190, 40, 40)
        cream = (238, 228, 205)

        def stripes(s, c, a, bx, y, top, n):
            w = (bx - a) / n
            for i in range(n):
                if i % 2 == 0:
                    draw_poly(s, c, wall_quad(a + i * w, y + 0.5, a + (i + 1) * w, y + 0.5, 4, top - 6), red)
            draw_poly(s, c, wall_quad(a, y + 0.6, bx, y + 0.6, top - 6, top), red)

        # alas
        draw_box(surf, cam, x0, y0, x1, y1, h, cream, top=(225, 215, 195),
                 south_decor=lambda s, c: stripes(s, c, x0, x1, y1, h, 31))
        # cuerpo central adelantado
        cx0, cx1 = (x0 + x1) / 2 - 80, (x0 + x1) / 2 + 80
        draw_box(surf, cam, cx0, y0 + 20, cx1, y1 + 25, h + 45, red,
                 south_decor=lambda s, c: (
                     draw_poly(s, c, wall_quad(cx0 + 40, y1 + 25.5, cx1 - 40, y1 + 25.5, 0, h + 10), cream),
                     [draw_poly(s, c, wall_quad(cx0 + 46 + i * 14, y1 + 26, cx0 + 52 + i * 14, y1 + 26, 10, h),
                                (205, 195, 175)) for i in range(5)],
                     draw_poly(s, c, wall_quad(cx0 + 62, y1 + 26.2, cx1 - 62, y1 + 26.2, 0, 38), (60, 40, 35)),
                     self._sign(s, c, (cx0 + cx1) / 2, y1 + 26, h + 28, "UNIVERSIDAD NACIONAL DE INGENIERÍA",
                                cream, (120, 30, 30), 0.45)))
        # escalinata
        draw_box(surf, cam, cx0 + 20, y1 + 25, cx1 - 20, y1 + 55, 8, (110, 110, 115))
        # astas y bandera del Perú
        for fxp in ((cx0 + cx1) / 2 - 30, (cx0 + cx1) / 2 + 30):
            draw_box(surf, cam, fxp - 1.5, y1 + 85, fxp + 1.5, y1 + 88, 150, (200, 200, 205), outline=False)
        fxp = (cx0 + cx1) / 2 - 30
        for i, col in enumerate(((210, 30, 40), (250, 250, 250), (210, 30, 40))):
            draw_poly(surf, cam, wall_quad(fxp + 2 + i * 12, y1 + 86, fxp + 14 + i * 12, y1 + 86, 118, 148), col)

    def draw_zone_labels(self, surf, cam, focus):
        fx, fy = focus
        for name, (x, y) in LABEL_ZONES:
            if abs(y - fy) < 700 and abs(x - fx) < 900:
                p = cam.project(x, y, 0)
                if p and cam.on_screen(p[0], p[1]):
                    img = self.text(name, 22, (90, 70, 55))
                    surf.blit(img, img.get_rect(center=(p[0], p[1])))

    def draw_labels(self, surf, cam, focus):
        """Nombres flotando sobre los edificios cercanos."""
        fx, fy = focus
        for b in self.buildings:
            if not b.label or not b.name:
                continue
            bx, by = b.center
            if abs(bx - fx) > 650 or not (-650 < by - fy < 450):
                continue
            p = cam.project(bx, b.y1, b.h + 55)
            if not p or not cam.on_screen(p[0], p[1], 0):
                continue
            img = self.text(b.name, 16, (255, 255, 255))
            r = img.get_rect(center=(p[0], p[1]))
            bg = pygame.Surface(r.inflate(12, 6).size, pygame.SRCALPHA)
            bg.fill((40, 20, 25, 170))
            surf.blit(bg, r.inflate(12, 6))
            surf.blit(img, r)
