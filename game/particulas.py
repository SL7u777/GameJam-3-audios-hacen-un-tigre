"""Partículas en el mundo: destellos, chispas, humo, escombros y mordidas. Todo con superficies en caché."""
import math
import random

import numpy as np
import pygame

from . import settings as S

MAX = 420
_brillos, _humos = {}, {}


BRILLO_BASE = 48
BRILLO_MAX = 900                 # más grande ya no se distingue (la cámara está encima del destello)


def _halo(col):
    """Halo de BRILLO_BASE de radio, hecho una sola vez por color con numpy."""
    clave = ("base", col)
    if clave not in _brillos:
        r = BRILLO_BASE
        y, x = np.mgrid[-r:r, -r:r].astype(np.float32)
        k = np.clip(1 - np.sqrt(x * x + y * y) / r, 0, 1) ** 1.8
        rgb = (k[..., None] * np.array(col, np.float32)).astype(np.uint8)
        _brillos[clave] = pygame.surfarray.make_surface(rgb.transpose(1, 0, 2))
    return _brillos[clave]


def _brillo(r, col):
    """Halo radial para sumar (BLEND_RGB_ADD): centro intenso que se apaga hacia el borde.
    Los tamaños van en escalones de ~8 % y salen de escalar el halo base: no se recalcula con numpy."""
    r = int(min(max(4, r), BRILLO_MAX))
    r = max(4, int(round(1.08 ** round(math.log(r, 1.08)))))
    clave = (r, col)
    if clave not in _brillos:
        if len(_brillos) > 400:
            _brillos.clear()
        base = _halo(col)
        _brillos[clave] = base if r == BRILLO_BASE else pygame.transform.smoothscale(base, (2 * r, 2 * r))
    return _brillos[clave]


def _humo(r, col, a):
    r, a = max(3, int(r) // 2 * 2), int(a) // 16 * 16
    clave = (r, col, a)
    if clave not in _humos:
        s = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        pygame.draw.circle(s, (*col, a // 2), (r, r), r)
        pygame.draw.circle(s, (*col, a), (r - r // 4, r - r // 4), int(r * 0.7))
        _humos[clave] = s
    return _humos[clave]


class Particulas:
    def __init__(self):
        self.p = []
        self.rnd = random.Random(11)

    def _nueva(self, tipo, x, y, z, vx=0.0, vy=0.0, vz=0.0, vida=0.5, tam=4.0, col=(255, 255, 255)):
        if len(self.p) < MAX:
            self.p.append({"tipo": tipo, "x": x, "y": y, "z": z, "vx": vx, "vy": vy, "vz": vz, "t": 0.0,
                           "vida": vida, "tam": tam, "col": col})

    # --- recetas -----------------------------------------------------------------------
    def explosion(self, x, y, r, col=(255, 150, 60)):
        """Destello, chispas que caen, escombros y humo que sube."""
        rnd = self.rnd
        self._nueva("destello", x, y, 20, vida=0.4, tam=r * 1.5, col=col)
        self._nueva("destello", x, y, 20, vida=0.2, tam=r * 0.8, col=(255, 250, 230))
        for _ in range(6):
            a, d = rnd.uniform(0, math.tau), rnd.uniform(0, 0.4) * r
            self._nueva("humo", x + math.cos(a) * d, y + math.sin(a) * d, 14, 0, 0, rnd.uniform(60, 120), rnd.uniform(0.25, 0.4),
                        rnd.uniform(18, 30) * r / 110, rnd.choice(((255, 190, 90), (255, 130, 70))))
        for _ in range(24):
            a, v = rnd.uniform(0, math.tau), rnd.uniform(200, 480) * r / 120
            self._nueva("chispa", x, y, 18, math.cos(a) * v, math.sin(a) * v, rnd.uniform(120, 380), rnd.uniform(0.4, 0.8),
                        4.0, rnd.choice((col, (255, 230, 140), (255, 255, 255))))
        for _ in range(7):
            a, v = rnd.uniform(0, math.tau), rnd.uniform(60, 160)
            self._nueva("escombro", x, y, 10, math.cos(a) * v, math.sin(a) * v, rnd.uniform(180, 300), rnd.uniform(0.6, 0.9),
                        rnd.uniform(3, 5), (70, 50, 60))
        for _ in range(8):
            a, d = rnd.uniform(0, math.tau), rnd.uniform(0.2, 0.7) * r
            self._nueva("humo", x + math.cos(a) * d, y + math.sin(a) * d, 10, math.cos(a) * 30, math.sin(a) * 30,
                        rnd.uniform(30, 60), rnd.uniform(0.8, 1.3), rnd.uniform(16, 26) * r / 110, (150, 136, 150))

    def impacto(self, x, y, z, col=(255, 255, 255), n=7):
        """Golpe chico: destello y chispas que saltan."""
        rnd = self.rnd
        self._nueva("destello", x, y, z, vida=0.14, tam=26, col=col)
        for _ in range(n):
            a, v = rnd.uniform(0, math.tau), rnd.uniform(120, 260)
            self._nueva("chispa", x, y, z, math.cos(a) * v, math.sin(a) * v * 0.6, rnd.uniform(60, 220), rnd.uniform(0.2, 0.4),
                        2.0, col)

    def desmentido(self, x, y, alto, col=(140, 220, 255)):
        """El monstruo revienta: destello, burbujas del chat que se dispersan y brillitos que suben."""
        rnd = self.rnd
        self._nueva("destello", x, y, alto * 0.5, vida=0.35, tam=90, col=col)
        self._nueva("aro", x, y, 0, vida=0.4, tam=70, col=col)
        for _ in range(10):
            a, v = rnd.uniform(0, math.tau), rnd.uniform(60, 180)
            self._nueva("burbuja", x, y, alto * 0.5, math.cos(a) * v, math.sin(a) * v, rnd.uniform(60, 180), rnd.uniform(0.5, 0.8),
                        rnd.uniform(6, 11), S.CHAT)
        for _ in range(8):
            self._nueva("chispa", x + rnd.uniform(-20, 20), y + rnd.uniform(-10, 10), alto * 0.3, 0, 0, rnd.uniform(90, 200),
                        rnd.uniform(0.5, 0.9), 2.0, (230, 250, 255))

    def mordida(self, x, y, z):
        """Dientes que se cierran sobre el jugador."""
        self._nueva("mordida", x, y, z, vida=0.28, tam=26, col=(255, 255, 255))
        self.impacto(x, y, z, (255, 120, 110), 5)

    def polvo(self, x, y):
        rnd = self.rnd
        for i in range(6):
            a = i / 6 * math.tau + rnd.uniform(-0.3, 0.3)
            self._nueva("humo", x, y, 4, math.cos(a) * 110, math.sin(a) * 70, rnd.uniform(10, 30), rnd.uniform(0.5, 0.75),
                        rnd.uniform(10, 16), (200, 186, 160))

    def nube(self, x, y, alto=90):
        """¡Puf!: nube de humo blanco que tapa la transformación, con estrellitas."""
        rnd = self.rnd
        self._nueva("destello", x, y, alto * 0.5, vida=0.25, tam=110, col=(200, 220, 255))
        for i in range(16):
            a = i / 16 * math.tau + rnd.uniform(-0.2, 0.2)
            v = rnd.uniform(40, 90)
            self._nueva("humo", x + math.cos(a) * 14, y + math.sin(a) * 8, rnd.uniform(5, alto), math.cos(a) * v,
                        math.sin(a) * v * 0.6, rnd.uniform(8, 30), rnd.uniform(0.7, 1.0), rnd.uniform(26, 40), (246, 246, 250))
        for i in range(8):
            a = i / 8 * math.tau
            self._nueva("chispa", x, y, alto * 0.6, math.cos(a) * 200, math.sin(a) * 120, rnd.uniform(60, 200), 0.45, 3,
                        (255, 236, 140))

    def grito(self, x, y, u, alcance=320):
        """Ondas de sonido en abanico que salen del megáfono."""
        for i in range(4):
            self._nueva("grito", x, y, 30, u[0], u[1], 0, 0.55 + i * 0.08, alcance, (255, 220, 140))
            self.p[-1]["t"] = -i * 0.08

    def pasito(self, x, y):
        for s in (-1, 1):
            self._nueva("humo", x + s * 8, y + 2, 2, s * 30, 0, 12, 0.35, 6, (190, 180, 170))

    # --- ciclo -------------------------------------------------------------------------
    def update(self, dt):
        for q in self.p:
            q["t"] += dt
            tipo = q["tipo"]
            if tipo in ("chispa", "escombro", "burbuja"):
                q["vz"] -= (900 if tipo == "escombro" else 520 if tipo == "chispa" else 160) * dt
                if q["z"] < 0 and tipo == "escombro":
                    q["z"], q["vz"], q["vx"], q["vy"] = 0.0, -q["vz"] * 0.35, q["vx"] * 0.5, q["vy"] * 0.5
            elif tipo == "humo":
                q["vx"] *= 1 - 2.5 * dt
                q["vy"] *= 1 - 2.5 * dt
            if tipo == "grito":
                continue
            q["x"] += q["vx"] * dt
            q["y"] += q["vy"] * dt
            q["z"] = max(-2.0, q["z"] + q["vz"] * dt)
        self.p = [q for q in self.p if q["t"] < q["vida"]]

    def draw(self, surf, cam):
        for q in self.p:
            k = q["t"] / q["vida"]
            pr = cam.project(q["x"], q["y"], q["z"])
            if not pr or not (-60 < pr[0] < surf.get_width() + 60 and -60 < pr[1] < surf.get_height() + 60):
                continue
            esc, tipo = pr[2], q["tipo"]
            x, y = pr[0], pr[1]
            if tipo == "destello":
                if not S.DESTELLOS and q["tam"] > 40:
                    continue
                r = q["tam"] * esc * (0.6 + 0.6 * k)
                nivel = max(1, round((1 - k) * 5)) / 5
                col = tuple(int(c * nivel) for c in q["col"])
                g = _brillo(r, col)
                surf.blit(g, g.get_rect(center=(int(x), int(y))), special_flags=pygame.BLEND_RGB_ADD)
            elif tipo == "chispa":
                largo = 0.03
                p2 = cam.project(q["x"] - q["vx"] * largo, q["y"] - q["vy"] * largo, q["z"] - q["vz"] * largo)
                if p2:
                    pygame.draw.line(surf, q["col"], (x, y), (p2[0], p2[1]), max(1, int(q["tam"] * esc * (1 - k * 0.6))))
            elif tipo == "escombro":
                r = max(1, int(q["tam"] * esc))
                pygame.draw.rect(surf, q["col"], (x - r, y - r, 2 * r, 2 * r))
            elif tipo == "humo":
                h = _humo(q["tam"] * esc * (0.7 + 0.8 * k), q["col"], 150 * (1 - k))
                surf.blit(h, h.get_rect(center=(int(x), int(y))))
            elif tipo == "burbuja":
                r = max(2, int(q["tam"] * esc * (1 - k * 0.5)))
                pygame.draw.circle(surf, q["col"], (int(x), int(y)), r)
                pygame.draw.circle(surf, (255, 255, 255), (int(x - r * 0.3), int(y - r * 0.3)), max(1, r // 3))
            elif tipo == "aro":
                r = q["tam"] * (0.3 + 0.9 * k)
                pts = cam.poly([(q["x"] + math.cos(a / 20 * math.tau) * r, q["y"] + math.sin(a / 20 * math.tau) * r, 1)
                                for a in range(20)])
                if len(pts) > 2:
                    pygame.draw.polygon(surf, q["col"], pts, max(1, int(4 * (1 - k))))
            elif tipo == "grito":
                if k < 0:
                    continue
                d = q["tam"] * k
                c = cam.project(q["x"] + q["vx"] * d, q["y"] + q["vy"] * d, q["z"])
                if c:
                    ang = math.atan2(-(c[1] - y), c[0] - x)
                    r = max(6, int(28 * c[2] * (0.6 + k)))
                    col = tuple(int(v * (1 - k * 0.6)) for v in q["col"])
                    pygame.draw.arc(surf, col, (c[0] - r, c[1] - r, 2 * r, 2 * r), ang - 0.8, ang + 0.8, max(2, int(5 * (1 - k))))
            elif tipo == "mordida":
                cierra = min(1.0, k / 0.45)
                w, h = q["tam"] * esc * 1.4, q["tam"] * esc * (1 - cierra) + 3
                for s in (-1, 1):
                    yy = y + s * h
                    dientes = [(x - w + i * w / 3, yy + (0 if i % 2 == 0 else -s * w * 0.32)) for i in range(7)]
                    pygame.draw.lines(surf, (255, 255, 255), False, dientes, 3)
