"""Mapa simplificado de la Ciudad Universitaria de la UNI (Rímac, Lima).

La ruta sigue el recorrido del mapa de referencia: sale de la Facultad de
Ciencias (Pabellón R, junto a la Puerta 5), baja por la avenida central
pasando el Estadio, la FIEECS, Admisión, la FIGMM, la Biblioteca y el
Coliseo, y termina en el Rectorado frente a la puerta principal.

Las medidas no son exactas: es un mapa de videojuego, no un plano.
"""
import colorsys
import math
import os
import random
from dataclasses import dataclass, field

import pygame

from . import settings as S
from . import vida
from .cerro import Cerro
from .ciudad import Ciudad
from .ui import Fonts
from .engine3d import LADO, blit_billboard, draw_box, draw_poly, draw_tank, shade, wall_quad, windows_south
from .sprites import vista
from .textures import TANQUE, Suelo, texturas_edificios, texturas_lados
from .vehiculos import dibujar_auto

# Ruta Ciencias -> Rectorado (la línea verde del mapa de referencia)
ROUTE = [(400, 425), (760, 425), (760, 3000), (950, 3200), (950, 3530), (1300, 3530)]

GOAL = (1300, 3500)          # entrada del Rectorado
GOAL_RADIUS = 115
START = (400, 450)            # puerta del Pabellón R (Facultad de Ciencias)

_FUENTES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fuentes")
LETRERO = Fonts(os.path.join(_FUENTES, "Silkscreen-Bold.ttf"), os.path.join(_FUENTES, "Silkscreen-Regular.ttf"), (0.62, 0.72))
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
PLANCHA_SPOTS = [(440, 500), (760, 1600), (1160, 1910), (600, 2920), (1120, 3452), (300, 1320)]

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


def _vivo(c, sat=1.35, luz=1.05):
    """Colores de edificio más saturados y claros (paleta anime)."""
    h, s, v = colorsys.rgb_to_hsv(*(x / 255 for x in c))
    return tuple(int(x * 255) for x in colorsys.hsv_to_rgb(h, min(1, s * sat), min(1, v * luz)))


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
        B("Fotocopiadora", 615, 1925, 700, 1975, 70, "copias", (90, 120, 170)),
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
    (330, 2180), (980, 2150), (720, 2480), (1000, 2480), (1250, 2620), 
    (850, 2880), (1050, 2860), (240, 3100), (720, 3120), (850, 3380), (880, 3640),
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
    # parques
    (160, 1170, 560, 1290), (300, 1895, 590, 1990), (1090, 1700, 1240, 1990), (160, 2450, 690, 2555),
    (1080, 2770, 1235, 2930), (1390, 1450, 1530, 1900), (1390, 600, 1530, 1000),
]
HILLS = [(1560, -200, 1950, 900, 300), (1540, 850, 1950, 2000, 360),
         (1560, 1950, 1950, 3100, 320), (1590, 3050, 1950, 4000, 260)]

# alto en el mundo, radio y altura de la sombra, ¿crece en primera persona?
DECO = {"arbol_0": (70, 22, 45, True), "arbol_1": (70, 20, 45, True), "arbol_2": (74, 27, 45, True),
        "arbol_3": (76, 23, 50, True), "palmera": (85, 18, 80, True), "arbusto": (20, 11, 8, False),
        "flores": (19, 11, 8, False), "roca": (16, 9, 6, False)}
DECO.update({f"parque_{t}_{i}": (40, 12, 4, False) for t in ("laptop", "libro") for i in range(3)})
COLA_COMEDOR = (300, 2380, 730, 2600)      # sin árboles: ahí se forma la cola y caminan los de la cola


def _parques(buildings):
    """Árboles, arbustos y flores repartidos en jardines y veredas sin tapar pistas, canchas ni objetivos."""
    from .canchas import CANCHAS
    rnd = random.Random(21)
    puestos = [(x, y) for x, y in TREE_POSITIONS + PALM_POSITIONS]
    evitar = list(POI.values()) + HEYFIT_SPOTS + PLANCHA_SPOTS + BUS_STOP_POINTS + [GOAL, START]
    cajas = [(b.x0 - 30, b.y0 - 30, b.x1 + 30, b.y1 + 45) for b in buildings]
    cajas += [(x0 - 22, y0 - 22, x1 + 22, y1 + 22) for x0, y0, x1, y1 in ROADS]
    cajas += [(x0 - 40, y0 - 40, x1 + 40, y1 + 40) for x0, y0, x1, y1, *_ in CANCHAS]
    cajas += [(230, 560, 660, 1160), (990, 3400, 1610, 3600)]       # estadio y plaza del Rectorado
    cajas.append(COLA_COMEDOR)

    def libre(x, y, sep):
        if not (160 < x < 1530 and 130 < y < 3670):
            return False
        if any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in cajas):
            return False
        if any(math.hypot(x - a, y - b) < 70 for a, b in evitar):
            return False
        return all(math.hypot(x - a, y - b) >= sep for a, b in puestos)

    out = []

    def poner(x, y, nombre, sep):
        if libre(x, y, sep):
            puestos.append((x, y))
            out.append((x, y, nombre))

    arboles = ("arbol_0", "arbol_0", "arbol_2", "arbol_2", "arbol_3", "arbol_1")
    for g in GRASS:
        x0, y0, x1, y1 = min(g[0], g[2]), min(g[1], g[3]), max(g[0], g[2]), max(g[1], g[3])
        borde = [(x, y) for x in range(x0 + 22, x1 - 10, 62) for y in (y0 + 20, y1 - 16)]
        borde += [(x, y) for y in range(y0 + 70, y1 - 50, 62) for x in (x0 + 18, x1 - 18)]
        for x, y in borde:
            if rnd.random() < 0.7:
                poner(x + rnd.uniform(-8, 8), y + rnd.uniform(-6, 6), rnd.choice(arboles), 52)
        for _ in range(int((x1 - x0) * (y1 - y0) / 9000)):
            poner(rnd.uniform(x0 + 30, x1 - 30), rnd.uniform(y0 + 30, y1 - 30), rnd.choice(arboles), 60)
        for _ in range(int((x1 - x0 + y1 - y0) / 45)):
            lado = rnd.random()
            x = rnd.uniform(x0 + 10, x1 - 10) if lado < 0.5 else rnd.choice((x0 + 9, x1 - 9))
            y = rnd.choice((y0 + 9, y1 - 7)) if lado < 0.5 else rnd.uniform(y0 + 10, y1 - 10)
            poner(x, y, rnd.choice(("arbusto", "arbusto", "flores")), 24)
    gente = [f"parque_{t}_{i}" for t in ("laptop", "libro") for i in range(3)]
    rnd.shuffle(gente)
    for g in GRASS:                                        # en los jardines: gente sentada con laptop o libro
        x0, y0, x1, y1 = min(g[0], g[2]), min(g[1], g[3]), max(g[0], g[2]), max(g[1], g[3])
        if x1 - x0 < 100 or y1 - y0 < 80:
            continue
        for _ in range(max(1, min(4, int((x1 - x0) * (y1 - y0) / 16000)))):
            for _ in range(25):
                n0 = len(out)
                poner(rnd.uniform(x0 + 40, x1 - 40), rnd.uniform(y0 + 35, y1 - 25), gente[len(out) % len(gente)], 45)
                if len(out) > n0:
                    break
    for x in (688, 832, 1228, 1372):                       # alamedas a los costados de las pistas
        for y in range(520, 3000, 95):
            poner(x + rnd.uniform(-5, 5), y + rnd.uniform(-10, 10), rnd.choice(arboles[:4]), 60)
    for _ in range(140):                                   # sueltos en los terrales
        poner(rnd.uniform(170, 1520), rnd.uniform(140, 3660), rnd.choice(arboles + ("arbusto",)), 95)
    return out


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
        self.arena = None            # batalla final: la arena manda en las colisiones
        self.buildings = _buildings()
        for b in self.buildings:
            b.color = _vivo(b.color)
        self.solids = [b for b in self.buildings if b.solid]
        self.jugador = None                # dónde está Chais: los árboles que lo tapan se aclaran
        x0, y0, x1, y1 = COLA_COMEDOR
        self.deco = [(x, y, ("arbol_0", "arbol_1")[(int(x) // 7) % 2]) for x, y in TREE_POSITIONS
                     if not (x0 < x < x1 and y0 < y < y1)]
        self.deco += [(x, y, "palmera") for x, y in PALM_POSITIONS] + _parques(self.buildings)
        self.fonts = fonts
        self._text_cache = {}
        rnd = random.Random(7)
        self.cars = [{"x": rnd.choice((40, 95)), "y": rnd.uniform(0, S.WORLD_H),
                      "col": rnd.choice([(200, 40, 40), (240, 240, 240), (60, 90, 160), (230, 190, 40)])}
                     for _ in range(10)]
        for c in self.cars:
            c["v"] = 200 if c["x"] < 70 else -200
        self.arrows = self._route_arrows()
        self.tex = texturas_edificios(self.buildings)
        self.lados = texturas_lados(self.buildings, self.tex)
        self.cerro = Cerro()
        self.ciudad = Ciudad()
        self.noche, self.luces = False, []
        self._viento = {}          # de noche (SUSTI) cada luz que se dibuja se anota aquí
        self.postes = self._postes()
        self.mobiliario = self._mobiliario()
        self.deco += self._deco_cerro()
        self.deco += [(68, y, "arbusto") for y in range(-680, 3660, 95)]          # berma de la Túpac
        self._suelo = None
        self.flujo = None            # mapa de caminos hacia Chais (lo actualiza la partida)
        self.t, self.copiando, self._sprites = 0.0, 0.0, None

    # ------------------------------------------------------------------
    # Colisiones
    # ------------------------------------------------------------------
    def blocked(self, x, y, r):
        if self.arena is not None:
            return self.arena.blocked(x, y, r)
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

    def sombras(self):
        """Cajas (x0, y0, x1, y1, z0, z1) y copas (x, y, radio, altura) que dan sombra al suelo."""
        cajas = []
        for b in self.buildings:
            cajas.append((b.x0, b.y0, b.x1, b.y1, 0, b.h + (30 if b.style == "coliseo" else 0)))
            if b.style == "ciencias":
                x1, y1 = b.x1, b.y1
                px0, px1 = x1 - 120, x1 - 72
                cajas += [(x1 - 70, b.y0 + 20, x1, y1 + 10, 0, b.h * 0.85), (px0, y1, px0 + 8, y1 + 45, 0, 90),
                          (px1 - 8, y1, px1, y1 + 45, 0, 90), (px0, y1, px1, y1 + 45, 90, 108)]
            elif b.style == "rectorado":
                cx = (b.x0 + b.x1) / 2
                cajas.append((cx - 80, b.y0 + 20, cx + 80, b.y1 + 25, 0, b.h + 45))
            az = b.extra.get("azotea")
            if az:
                cajas += [(x0, y0, x1, y1, b.h, b.h + hh) for x0, y0, x1, y1, hh in az["casetas"]]
                cajas += [(x - r, y - r, x + r, y + r, b.h + z0, b.h + z0 + hh) for x, y, r, z0, hh in az["tanques"]]
        cajas += self.ciudad.sombras()
        cajas += [(x - 1.5, y - 1.5, x + 1.5, y + 1.5, 0, 92) for x, y, _, _ in self.postes]
        cajas += [(x - w, y - d, x + w, y + d, 0, h) for _, x, y, w, d, h in self.mobiliario]
        copas = [(x, y, DECO[n][1], DECO[n][2]) for x, y, n in self.deco]
        return cajas, copas

    def update(self, dt):
        self.t += dt
        self.copiando = max(0.0, self.copiando - dt)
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

    def draw_ground(self, surf, cam, focus=None):
        if self._suelo is None:
            self._suelo = Suelo(self, cam)
        self._suelo.draw(surf, cam)

    def collect_drawables(self, cam, focus, sprites, out):
        """Agrega edificios, árboles y cerros a la lista ordenada por profundidad."""
        fx, fy = focus
        R = S.VIEW_RADIUS
        self._sprites = sprites
        self.luces = []
        for zona in (self.cerro, self.ciudad):
            zona.noche, zona.luces = self.noche, self.luces
        out.append((None, -1e12, self.cerro.draw))
        self.ciudad.collect(cam, focus, out)
        for b in self.buildings:
            if b.x1 < fx - R or b.x0 > fx + R or b.y1 < fy - R or b.y0 > fy + R * 0.8:
                continue
            if not self._en_pantalla(cam, b):
                continue
            px, py = (min(max(cam.x, b.x0), b.x1), min(max(cam.y, b.y0), b.y1)) if cam.fp else (b.x0, b.y1)
            out.append((px, py, (b.x0, b.y0, b.x1, b.y1), lambda s, c, b=b: self.draw_building(s, c, b)))
        jx, jy = self.jugador or focus
        delante = cam.delante
        for (x, y, nombre) in self.deco:
            if abs(x - fx) < R and -R < y - fy < R * 0.8 and delante(x, y):
                h, _, _, crece = DECO[nombre]
                tapa = not cam.fp and crece and 0 < y - jy < 100 and abs(x - jx) < 48
                img = self._translucido(sprites.deco[nombre]) if tapa else sprites.deco[nombre]
                if crece and not tapa:
                    img = self._mecido(nombre, img, x)
                if nombre.startswith("parque_"):            # los que estudian en el parque respiran
                    out.append((x, y, lambda s, c, x=x, y=y, img=img, h=h:
                                self._billboard(s, c, img, x, y, vida.respira(h, x, y, 0.025))))
                    continue
                out.append((x, y, lambda s, c, x=x, y=y, img=img, h=h, k=crece:
                            self._billboard(s, c, img, x, y, h * (c.zk if k else 1))))
        for poste in self.postes:
            x, y = poste[0], poste[1]
            if abs(x - fx) < R and -R < y - fy < R * 0.8 and delante(x, y):
                out.append((x, y, lambda s, c, poste=poste: self._draw_poste(s, c, poste)))
        for m in self.mobiliario:
            if abs(m[1] - fx) < R and -R < m[2] - fy < R * 0.8 and delante(m[1], m[2]):
                out.append((m[1], m[2], lambda s, c, m=m: self._draw_mueble(s, c, m)))
        for car in self.cars:
            if abs(car["y"] - fy) < R and delante(car["x"], car["y"], 260):
                out.append((car["x"], car["y"] + 20, lambda s, c, car=car: self._draw_car(s, c, car)))

    def _deco_cerro(self):
        """Pinos, árboles redondos y rocas sobre las terrazas, lejos de los bordes de las paredes."""
        import numpy as np
        rnd = random.Random(52)
        out = []
        for _ in range(900):
            x, y = rnd.uniform(S.TERRAZA_X + 70, 2600), rnd.uniform(-600, 3640)
            pts = np.array([(x, y), (x, y - 50), (x + 24, y), (x, y + 14), (x - 14, y)], np.float32)
            t = self.cerro.terraza(pts[:, 0], pts[:, 1])
            if t[0] == 0 or (t != t[0]).any():
                continue
            if any(math.hypot(x - a, y - b) < 46 for a, b, _ in out):
                continue
            out.append((x, y, rnd.choices(("arbol_1", "arbol_0", "roca", "arbusto"), (4, 2, 3, 2))[0]))
            if len(out) > 220:
                break
        for _ in range(2500):                                   # rocas apoyadas en el borde de arriba de las paredes
            x, y = rnd.uniform(S.TERRAZA_X + 40, 2600), rnd.uniform(-600, 3640)
            t = self.cerro.terraza(np.array([x, x - 34, x, x + 20], np.float32), np.array([y, y, y - 30, y], np.float32))
            if t[0] == 0 or t[1] >= t[0] or t[2] != t[0] or t[3] != t[0]:
                continue
            if any(math.hypot(x - a, y - b) < 30 for a, b, _ in out):
                continue
            out.append((x + 8, y, "roca"))
            if len(out) > 330:
                break
        return out

    def _mecido(self, nombre, img, x):
        """El árbol se mece con el viento: la copa se corre y el pie queda quieto (cuadros guardados)."""
        cuadros = self._viento.get(nombre)
        if cuadros is None:
            w, h = img.get_size()
            cuadros = []
            for k in range(S.VIENTO_CUADROS):
                corre = math.sin(k / S.VIENTO_CUADROS * math.tau) * w * 0.035
                s = pygame.Surface((w + 4, h), pygame.SRCALPHA)
                for y in range(h):
                    dx = corre * (1 - y / h) ** 1.6
                    s.blit(img, (2 + round(dx), y), (0, y, w, 1))
                cuadros.append(s)
            self._viento[nombre] = cuadros
        fase = pygame.time.get_ticks() / 1000 * S.VIENTO_VEL + x * 0.011
        return cuadros[int(fase * S.VIENTO_CUADROS) % S.VIENTO_CUADROS]

    def _mobiliario(self):
        """Bancas, tachos y conos a los costados de las pistas (decoración: no estorban el paso)."""
        rnd = random.Random(44)
        out = []
        for x0, y0, x1, y1 in ROADS:
            vertical = y1 - y0 > x1 - x0
            largo = (y1 - y0) if vertical else (x1 - x0)
            for i in range(int(largo // 150)):
                t = (i + 0.3 + rnd.random() * 0.4) * largo / int(largo // 150)
                lado = rnd.choice((-1, 1))
                if vertical:
                    x, y = (x0 - 22 if lado < 0 else x1 + 22), y0 + t
                else:
                    x, y = x0 + t, (y0 - 22 if lado < 0 else y1 + 22)
                cruce = any(rx0 - 50 < x < rx1 + 50 and ry0 - 50 < y < ry1 + 50
                            for rx0, ry0, rx1, ry1 in ROADS if (rx0, ry0, rx1, ry1) != (x0, y0, x1, y1))
                if cruce or self.blocked(x, y, 14) or not (160 < x < 1530 and 130 < y < 3670):
                    continue
                tipo = rnd.choices(("banca", "tacho", "cono"), (5, 4, 1))[0]
                w, d, h = {"banca": (13, 4, 9) if not vertical else (4, 13, 9), "tacho": (4, 4, 12),
                           "cono": (3, 3, 8)}[tipo]
                out.append((tipo, x, y, w, d, h))
                if tipo == "banca" and rnd.random() < 0.6:          # tacho al lado de la banca
                    dx, dy = (0, 20) if vertical else (20, 0)
                    out.append(("tacho", x + dx, y + dy, 4, 4, 12))
        return out

    @staticmethod
    def _draw_mueble(surf, cam, m):
        tipo, x, y, w, d, h = m
        if tipo == "banca":                                       # asiento y respaldar (pocas caras: no pesa)
            draw_box(surf, cam, x - w, y - d, x + w, y + d, 6, (168, 108, 62), outline=False)
            if w > d:
                draw_box(surf, cam, x - w, y - d, x + w, y - d + 1.5, 6, (140, 88, 50), z0=6, outline=False)
            else:
                draw_box(surf, cam, x + w - 1.5, y - d, x + w, y + d, 6, (140, 88, 50), z0=6, outline=False)
        elif tipo == "tacho":
            draw_box(surf, cam, x - w, y - d, x + w, y + d, h, (46, 120, 70))
        else:
            draw_box(surf, cam, x - w * 0.7, y - d * 0.7, x + w * 0.7, y + d * 0.7, h, (246, 132, 52), outline=False)

    def _postes(self):
        """Postes de alumbrado cada ~260 a un costado de cada pista, lejos de los cruces."""
        out = []
        for x0, y0, x1, y1 in ROADS:
            vertical = y1 - y0 > x1 - x0
            largo = (y1 - y0) if vertical else (x1 - x0)
            for i in range(int(largo // 260)):
                t = (i + 0.5) * largo / int(largo // 260)
                x, y = (x1 + 9, y0 + t) if vertical else (x0 + t, y0 - 9)
                dx, dy = (-1, 0) if vertical else (0, 1)
                cruce = any(rx0 - 40 < x < rx1 + 40 and ry0 - 40 < y < ry1 + 40
                            for rx0, ry0, rx1, ry1 in ROADS if (rx0, ry0, rx1, ry1) != (x0, y0, x1, y1))
                if cruce or self.blocked(x, y, 6) or not (160 < x < 1530 and 130 < y < 3670):
                    continue
                out.append((x, y, dx, dy))
        return out

    def _draw_poste(self, surf, cam, poste):
        x, y, dx, dy = poste
        gris = (156, 156, 152)
        draw_box(surf, cam, x - 1.5, y - 1.5, x + 1.5, y + 1.5, 92, gris, outline=False)
        ax, ay = x + dx * 24, y + dy * 24
        draw_box(surf, cam, min(x, ax) - 1, min(y, ay) - 1, max(x, ax) + 1, max(y, ay) + 1, 2, gris, z0=89,
                 outline=False)
        draw_box(surf, cam, ax - 4, ay - 2.5, ax + 4, ay + 2.5, 3, (70, 72, 76), z0=86, outline=False)
        a = cam.project(ax, ay, 86)
        if a and self.noche:
            self.luces.append((a[0], a[1], 26 * a[2] + 6, (255, 214, 140)))
            piso = cam.project(ax, ay, 0)
            if piso:
                self.luces.append((piso[0], piso[1], 70 * piso[2], None))
        if a and not cam.fp:
            return
        if a:
            pygame.draw.ellipse(surf, (255, 226, 150), (a[0] - 4 * a[2], a[1] - 1.2 * a[2], 8 * a[2], 2.4 * a[2]))

    @staticmethod
    def _en_pantalla(cam, b):
        """¿Alguna parte del edificio (con pórticos, astas y tanques) cae en la pantalla?"""
        pts = [cam.project(x, y, z) for x in (b.x0, b.x1) for y in (b.y0, b.y1 + 90) for z in (0, b.h + 60)]
        pts = [p for p in pts if p]
        if len(pts) < 8:
            return bool(pts)
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return max(xs) > -10 and min(xs) < cam.w + 10 and max(ys) > -10 and min(ys) < cam.h + 10

    def _translucido(self, img):
        """Versión semitransparente del árbol que tapa a Chais."""
        cache = self.__dict__.setdefault("_trans", {})
        if img not in cache:
            t = img.copy()
            t.fill((255, 255, 255, 110), special_flags=pygame.BLEND_RGBA_MULT)
            cache[img] = t
        return cache[img]

    def _billboard(self, surf, cam, img, x, y, h):
        from .engine3d import blit_billboard
        blit_billboard(surf, cam, img, x, y, 0, h, cache=True)

    def _draw_car(self, surf, cam, car):
        dibujar_auto(surf, cam, car["x"], car["y"], math.pi / 2 if car["v"] > 0 else -math.pi / 2, car["col"])

    # ------------------------------------------------------------------
    def text(self, txt, size, color):
        key = (txt, size, color)
        if key not in self._text_cache:
            self._text_cache[key] = self.fonts.get(size, bold=True).render(txt, True, color)
        return self._text_cache[key]

    def draw_building(self, surf, cam, b):
        style = b.style
        tex, tex_top = self.tex.get(id(b), (None, None))
        lados = self.lados.get(id(b))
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
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color, top=(130, 130, 140), tex=tex, lados=lados, tex_top=tex_top)
            return
        if style == "coliseo":
            draw_box(surf, cam, x0, y0, x1, y1, h, (205, 200, 190), tex=tex, lados=lados)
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
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color, south_decor=awning, tex=tex, lados=lados, tex_top=tex_top)
            return
        if style == "copias":
            self._draw_copias(surf, cam, b, tex_top)
            return
        if style == "comedor":
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color, tex=tex, lados=lados, tex_top=tex_top, side_decor=self._lado(b, 1, 0))
            self._azotea(surf, cam, b)
            return
        if style == "biblioteca":
            def deco(s, c):
                for i in range(6):
                    px = x0 + 20 + i * (x1 - x0 - 40) / 5
                    draw_poly(s, c, wall_quad(px - 5, y1 + 6, px + 5, y1 + 6, 0, h), (235, 232, 225))
            draw_box(surf, cam, x0, y0, x1, y1, h, b.color, south_decor=deco, tex=tex, lados=lados, tex_top=tex_top,
                     side_decor=self._lado(b, 2, 10, (80, 110, 140)))
            self._azotea(surf, cam, b)
            return
        draw_box(surf, cam, x0, y0, x1, y1, h, b.color, tex=tex, lados=lados, tex_top=tex_top,
                 side_decor=self._lado(b, max(2, int(h / 30)), 8, (70, 85, 105) if style == "ladrillo" else (80, 95, 115)))
        self._azotea(surf, cam, b)

    def _draw_copias(self, surf, cam, b, tex_top):
        """Kiosko abierto al frente: fotocopiadora, el señor que atiende y el mostrador bajo el techo."""
        x0, y0, x1, y1, h, col = b.x0, b.y0, b.x1, b.y1, b.h, b.color
        yb, zt = y1 - 24, h - 9
        e = 1 / cam.zk                  # los muebles a escala humana aunque la primera persona estire los edificios
        activo = self.copiando > 0 or self.t % 8 < 2.5
        pared = shade((232, 226, 210), 0.8)

        def interior(s, c):
            draw_poly(s, c, wall_quad(x0 + 4, yb + 0.4, x1 - 4, yb + 0.4, 0, zt), pared)
            draw_poly(s, c, wall_quad(x0 + 10, yb + 0.6, x0 + 30, yb + 0.6, 34 * e, 50 * e), (250, 248, 238))
            for z in (38, 42, 46):
                draw_poly(s, c, wall_quad(x0 + 13, yb + 0.7, x0 + 27, yb + 0.7, z * e, (z + 1.2) * e), (60, 90, 150))
            for z in (28, 42):
                draw_poly(s, c, wall_quad(x1 - 38, yb + 0.6, x1 - 8, yb + 0.6, (z - 1.5) * e, z * e), (130, 96, 62))
                for i in range(4):
                    xa = x1 - 36 + i * 7
                    draw_poly(s, c, wall_quad(xa, yb + 0.7, xa + 6, yb + 0.7, z * e, (z + 5) * e),
                              (250, 250, 244) if i % 2 == 0 else (236, 214, 140))

        def franja(s, c, lado):
            x = x0 - 0.5 if lado == "w" else x1 + 0.5
            k = LADO[lado]
            draw_poly(s, c, wall_quad(x, yb, x, y0, zt * 0.5, zt * 0.72), shade((248, 246, 238), k))
            draw_poly(s, c, wall_quad(x, yb, x, y0, zt * 0.55, zt * 0.62), shade((30, 60, 140), k))

        def piso(s, c):
            draw_poly(s, c, [(x0 + 4, yb, 0.3), (x1 - 4, yb, 0.3), (x1 - 4, y1, 0.3), (x0 + 4, y1, 0.3)], (176, 168, 150))

        def fondo(s, c):
            draw_box(s, c, x0, y0, x1, yb, zt, col, south_decor=interior, side_decor=franja,
                     tex_top=None if c.fp else tex_top)

        def bajo_techo(s, c):
            draw_poly(s, c, [(x0, yb, zt), (x1, yb, zt), (x1, y1 + 12, zt), (x0, y1 + 12, zt)], shade(col, 0.45))

        def muro(xa, xb):
            def deco(s, c, lado):
                x = xa - 0.5 if lado == "w" else xb + 0.5
                k = LADO[lado]
                draw_poly(s, c, wall_quad(x, y1, x, yb, zt * 0.5, zt * 0.72), shade((248, 246, 238), k))
                draw_poly(s, c, wall_quad(x, y1, x, yb, zt * 0.55, zt * 0.62), shade((30, 60, 140), k))
            return lambda s, c: draw_box(s, c, xa, yb, xb, y1, zt, col, side_decor=deco)

        mx0, mx1, my0, my1 = x0 + 8, x0 + 32, y1 - 20, y1 - 8

        def maquina(s, c):
            def frente(s2, c2):
                for za in (4, 9):
                    draw_poly(s2, c2, wall_quad(mx0 + 2, my1 + 0.3, mx1 - 2, my1 + 0.3, za * e, (za + 3) * e),
                              (96, 98, 108))
                draw_poly(s2, c2, wall_quad(mx1 - 8, my1 + 0.3, mx1 - 3, my1 + 0.3, 16 * e, 20 * e), (40, 64, 96))
                luz = (120, 245, 150) if activo and int(self.t * 4) % 2 else (40, 120, 60)
                draw_poly(s2, c2, wall_quad(mx0 + 3, my1 + 0.3, mx0 + 5, my1 + 0.3, 17 * e, 19 * e), luz)
                if activo:
                    xs = mx0 + 2 + (mx1 - mx0 - 6) * ((self.t * 1.2) % 1)
                    draw_poly(s2, c2, wall_quad(xs, my1 + 0.35, xs + 3, my1 + 0.35, 21 * e, 22.6 * e), (225, 255, 240))
            draw_box(s, c, mx0, my0, mx1, my1, 23 * e, (224, 224, 218), top=(176, 176, 182), south_decor=frente)
            draw_box(s, c, mx0 + 1, my0 + 1, mx1 - 1, my1 - 1, 2 * e, (70, 72, 82), z0=23 * e)
            salida = (self.t * 1.2) % 1 if activo else 1.0
            draw_box(s, c, mx1, my0 + 3, mx1 + 2 + 4 * salida, my1 - 3, e, (250, 250, 246), z0=12 * e)

        ax, ay = x0 + 58, y1 - 14

        def persona(s, c):
            if not self._sprites:
                return
            mira = (-1.0, 0.0) if activo else (0.0, 1.0)
            blit_billboard(s, c, self._sprites.copias[vista(c, ax, ay, mira)][0], ax, ay, 0, 56)

        def mostrador(s, c):
            def frente(s2, c2):
                draw_poly(s2, c2, wall_quad(x0 + 36, y1 + 0.3, x1 - 4, y1 + 0.3, 6 * e, 10 * e), (30, 60, 140))
            draw_box(s, c, x0 + 36, y1 - 7, x1 - 4, y1, 18 * e, (242, 240, 230), top=(166, 122, 80), south_decor=frente)
            draw_box(s, c, x0 + 42, y1 - 5, x0 + 52, y1 - 2, e, (252, 252, 248), z0=18 * e)

        def techo(s, c):
            if not c.fp:                # desde arriba: toldo al frente y el interior a la vista
                w = (x1 - x0 + 4) / 7
                for i in range(7):
                    xa = x0 - 2 + i * w
                    draw_poly(s, c, [(xa, y1, zt), (xa + w, y1, zt), (xa + w, y1 + 6, zt - 6), (xa, y1 + 6, zt - 6)],
                              (40, 80, 170) if i % 2 == 0 else (250, 250, 245))
                self._sign(s, c, (x0 + x1) / 2, yb + 1, zt + 9, "COPIAS", (250, 250, 245), (30, 60, 140))
                return
            draw_box(s, c, x0 - 3, y0 - 2, x1 + 3, y1 + 12, 9, col, z0=zt,
                     south_decor=lambda s2, c2: draw_poly(s2, c2, wall_quad(x0 - 3, y1 + 12.3, x1 + 3, y1 + 12.3,
                                                                            zt + 2, zt + 4), (250, 250, 245)))
            self._sign(s, c, (x0 + x1) / 2, y1 + 12, h + 6, "COPIAS", (250, 250, 245), (30, 60, 140))

        atras = cam.y < yb
        pasos = [piso] if atras else [piso, fondo] + ([bajo_techo] if cam.z < zt * cam.zk else [])
        cerca = [m for m, n in ((muro(x0, x0 + 4), cam.x < x0 + 2), (muro(x1 - 4, x1), cam.x > x1 - 2)) if n]
        lejos = [m for m, n in ((muro(x0, x0 + 4), cam.x >= x0 + 2), (muro(x1 - 4, x1), cam.x <= x1 - 2)) if n]
        dentro = sorted(((maquina, (mx0 + mx1) / 2, (my0 + my1) / 2), (persona, ax, ay)),
                        key=lambda t: -math.hypot(t[1] - cam.x, t[2] - cam.y))
        pasos += lejos + [d[0] for d in dentro] + [mostrador] + cerca + ([fondo] if atras else []) + [techo]
        for paso in pasos:
            paso(surf, cam)

    def _lado(self, b, filas, z0, vidrio=(80, 95, 115)):
        """Ventanas, zócalo y cornisa en la cara este u oeste (sin textura, con polígonos)."""
        def deco(s, c, lado):
            x = b.x0 - 0.6 if lado == "w" else b.x1 + 0.6
            k, y0, y1, h = LADO[lado], b.y0, b.y1, b.h
            draw_poly(s, c, wall_quad(x, y1, x, y0, 0, 7), shade(b.color, k * 0.68))
            if b.style == "rectorado":
                n, rojo = 9, (171, 36, 36)
                w = (y1 - y0) / n
                for i in range(0, n, 2):
                    draw_poly(s, c, wall_quad(x, y0 + (i + 1) * w, x, y0 + i * w, 6, h - 6), shade(rojo, k))
                draw_poly(s, c, wall_quad(x, y1, x, y0, h - 6, h), shade(rojo, k))
                return
            tramos = max(1, int((y1 - y0) / 75))
            largo = (y1 - y0 - 12) / tramos
            col = shade(vidrio, 1.05 if lado == "w" else 0.72)
            hg = (h - z0) / filas
            for f in range(filas):
                za, zb = z0 + f * hg + hg * 0.25, z0 + (f + 1) * hg - hg * 0.18
                for t in range(tramos):
                    ya = y0 + 11 + t * largo
                    draw_poly(s, c, wall_quad(x, ya + largo - 10, x, ya, za, zb), col)
            draw_poly(s, c, wall_quad(x, y1, x, y0, h - 4, h), shade(b.color, k * 1.14))
        return deco

    def _azotea(self, surf, cam, b):
        """Caseta de escalera y tanques negros sobre el techo."""
        az = b.extra.get("azotea")
        if not az:
            return
        h = b.h
        for x0, y0, x1, y1, hh in az["casetas"]:
            m = (x0 + x1) / 2
            draw_box(surf, cam, x0, y0, x1, y1, hh, shade(b.color, 0.97), z0=h,
                     south_decor=lambda s, c, m=m, y1=y1: draw_poly(
                         s, c, wall_quad(m - 5, y1 + 0.4, m + 5, y1 + 0.4, h, h + 14), (70, 62, 58)))
        for x, y, r, z0, hh in sorted(az["tanques"], key=lambda t: t[3]):
            draw_tank(surf, cam, x, y, h + z0, r, hh, TANQUE)

    def _sign(self, surf, cam, x, y, z, text, bg, fg, scale=1.0):
        """Letrero plano con texto (tipografía de títulos del juego), pegado a una fachada sur."""
        p = cam.project(x, y, z)
        if not p:
            return
        sx, sy, k = p
        clave = ("letrero", text, bg, fg, round(k * scale, 2))
        img = self._text_cache.get(clave)
        if img is None:
            letra = LETRERO.get(int(30 * k * scale * 0.42) + 6, True).render(text, True, fg)
            borde = tuple(int(c * 0.6) for c in bg)
            img = pygame.Surface((letra.get_width() + 14, letra.get_height() + 4), pygame.SRCALPHA)
            pygame.draw.rect(img, borde, img.get_rect(), border_radius=3)
            pygame.draw.rect(img, bg, img.get_rect().inflate(-4, -4), border_radius=2)
            sombra = LETRERO.get(int(30 * k * scale * 0.42) + 6, True).render(text, True, borde)
            img.blit(sombra, (8, 3))
            img.blit(letra, (7, 2))
            self._text_cache[clave] = img
        if img.get_width() > 600:
            return
        surf.blit(img, img.get_rect(center=(sx, sy)))

    def _draw_ciencias(self, surf, cam, b):
        """Pabellón R: concreto gris, bloque de ladrillo y pórtico con la R."""
        x0, y0, x1, y1, h = b.x0, b.y0, b.x1, b.y1, b.h

        tex, tex_top = self.tex.get(id(b), (None, None))
        lados = self.lados.get(id(b))

        def deco(s, c):
            self._sign(s, c, (x0 + x1 - 70) / 2, y1 + 1, 40, "FACULTAD DE CIENCIAS", (196, 196, 190),
                       (150, 50, 50), 0.6)
        draw_box(surf, cam, x0, y0, x1, y1, h, b.color, south_decor=deco, tex=tex, lados=lados, tex_top=tex_top,
                 side_decor=self._lado(b, 3, 8))
        self._azotea(surf, cam, b)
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

        tex, tex_top = self.tex.get(id(b), (None, None))
        lados = self.lados.get(id(b))
        draw_box(surf, cam, x0, y0, x1, y1, h, cream, top=(225, 215, 195), tex=tex, lados=lados, tex_top=tex_top,
                 side_decor=self._lado(b, 1, 0))
        self._azotea(surf, cam, b)
        # cuerpo central adelantado
        cx0, cx1 = (x0 + x1) / 2 - 80, (x0 + x1) / 2 + 80
        draw_box(surf, cam, cx0, y0 + 20, cx1, y1 + 25, h + 45, red,
                 south_decor=lambda s, c: (
                     draw_poly(s, c, wall_quad(cx0 + 40, y1 + 25.5, cx1 - 40, y1 + 25.5, 0, h + 10), cream),
                     [draw_poly(s, c, wall_quad(cx0 + 46 + i * 14, y1 + 26, cx0 + 52 + i * 14, y1 + 26, 10, h),
                                (205, 195, 175)) for i in range(5)],
                     draw_poly(s, c, wall_quad(cx0 + 62, y1 + 26.2, cx1 - 62, y1 + 26.2, 0, 38), (60, 40, 35)),
                     None if getattr(self, "sin_letrero", False) else
                     self._sign(s, c, (cx0 + cx1) / 2, y1 + 26, h + 27, "RECTORADO UNI", (178, 30, 34),
                                (255, 248, 236), 1.0)))
        # ventanas altas y oscuras en lo rojo de la torre, a cada lado del pórtico crema
        for xa in (cx0 + 10, cx0 + 24, cx1 - 34, cx1 - 20):
            for za in (16, 56, 96):
                draw_poly(surf, cam, wall_quad(xa, y1 + 25.8, xa + 9, y1 + 25.8, za, za + 26), (40, 46, 58))
                draw_poly(surf, cam, wall_quad(xa + 4, y1 + 26, xa + 5, y1 + 26, za, za + 26), (196, 190, 180))
        # escalinata de tres gradas
        for k, (a, b) in enumerate(((10, 70), (20, 58), (30, 46))):
            draw_box(surf, cam, cx0 + a, y1 + 25, cx1 - a, y1 + b, 3 + k * 3, (118, 118, 124) if k % 2 else (132, 132, 138))
        # faroles a los costados de la plaza
        for lx in (x0 + 140, x1 - 140):
            draw_box(surf, cam, lx - 1.5, y1 + 58, lx + 1.5, y1 + 61, 110, (70, 72, 80), outline=False)
            draw_box(surf, cam, lx - 5, y1 + 56, lx + 5, y1 + 63, 4, (236, 230, 200), z0=108, outline=False)

    def draw_zone_labels(self, surf, cam, focus):
        if cam.fp:
            return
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
            if cam.fp and math.hypot(min(max(cam.x, b.x0), b.x1) - cam.x, min(max(cam.y, b.y0), b.y1) - cam.y) > 450:
                continue
            p = cam.project(bx, b.y1, b.h + 55)
            if not p or not cam.on_screen(p[0], p[1], 0):
                continue
            if b.style in ("rectorado", "bodega"):        # ya llevan su letrero (torre, toldo)
                continue
            clave = ("placa", b.name)
            img = self._text_cache.get(clave)
            if img is None:
                letra = LETRERO.get(17, True).render(b.name, True, (255, 244, 220))
                img = pygame.Surface((letra.get_width() + 18, letra.get_height() + 6), pygame.SRCALPHA)
                pygame.draw.rect(img, (24, 10, 14, 120), img.get_rect().move(0, 2), border_radius=7)
                pygame.draw.rect(img, (120, 26, 40, 235), img.get_rect().inflate(0, -2), border_radius=7)
                pygame.draw.rect(img, (232, 186, 84), img.get_rect().inflate(0, -2), 2, border_radius=7)
                img.blit(letra, (9, 2))
                self._text_cache[clave] = img
            surf.blit(img, img.get_rect(center=(p[0], p[1])))
