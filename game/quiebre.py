"""La pantalla se raja y se rompe en pedazos: se rompe la realidad al entrar y salir de la arena.

Primero crecen grietas desde un punto (con interferencia, como una pantalla que falla); al
romperse, los pedazos de la última imagen saltan, giran y caen, y detrás ya está el otro espacio.
"""
import math
import random

import pygame

from . import settings as S

RADIOS = (60, 140, 250, 390, 560, 780, 1050, 1450)
GRAVEDAD = 1700
VIDA = 0.85


class Quiebre:
    def __init__(self, centro, raja=0.5, semilla=None):
        rnd = random.Random(semilla)
        cx = max(160, min(S.WIDTH - 160, centro[0]))
        cy = max(130, min(S.HEIGHT - 130, centro[1]))
        self.c, self.raja, self.t, self.rnd = (cx, cy), raja, 0.0, rnd
        self.foto, self.trozos, self.t_roto = None, None, 0.0
        n = 13
        angs = [(i + rnd.uniform(-0.3, 0.3)) / n * math.tau for i in range(n)]
        self.v = [[(cx + math.cos(a + rnd.uniform(-0.07, 0.07)) * r * rnd.uniform(0.85, 1.15),
                    cy + math.sin(a + rnd.uniform(-0.07, 0.07)) * r * rnd.uniform(0.85, 1.15)) for r in RADIOS]
                  for a in angs]
        self.bandas = []

    @property
    def roto(self):
        return self.trozos is not None

    @property
    def vivo(self):
        return self.trozos is None or self.t_roto < VIDA + 0.25

    def update(self, dt):
        self.t += dt
        if self.roto:
            self.t_roto += dt

    # ------------------------------------------------------------------ grietas
    def _largo(self):
        k = min(1.0, self.t / self.raja)
        return 40 + 1500 * k ** 1.7

    def _grietas(self, surf):
        L, (cx, cy) = self._largo(), self.c
        segs = []
        for fila in self.v:
            ax, ay, d0 = cx, cy, 0.0
            for bx, by in fila:
                d1 = math.hypot(bx - cx, by - cy)
                if d0 >= L:
                    break
                if d1 > L:
                    k = (L - d0) / max(1e-6, d1 - d0)
                    bx, by = ax + (bx - ax) * k, ay + (by - ay) * k
                segs.append(((ax, ay), (bx, by), max(1, 3 - int(d0 / 260))))
                ax, ay, d0 = bx, by, d1
        n = len(self.v)
        for i in range(n):
            for j in range(len(RADIOS) - 2):
                a, b = self.v[i][j], self.v[(i + 1) % n][j]
                if max(math.hypot(a[0] - cx, a[1] - cy), math.hypot(b[0] - cx, b[1] - cy)) < L * 0.85:
                    segs.append((a, b, 1))
        for a, b, w in segs:
            pygame.draw.line(surf, (20, 30, 40), (a[0] + 1, a[1] + 1), (b[0] + 1, b[1] + 1), w + 2)
        for a, b, w in segs:
            pygame.draw.line(surf, (240, 250, 255), a, b, w)
        r = int(10 + 26 * min(1.0, self.t / self.raja))
        for k in range(8):
            ang = k * math.pi / 4 + 0.3
            pygame.draw.line(surf, (255, 255, 255), (cx, cy), (cx + math.cos(ang) * r, cy + math.sin(ang) * r), 2)

    def _interferencia(self, surf):
        """Franjas corridas y teñidas: la pantalla falla justo antes de romperse."""
        k = self.t / self.raja
        if k < 0.5:
            return
        rnd = self.rnd
        if rnd.random() < 0.5 or not self.bandas:
            self.bandas = [(rnd.randrange(0, S.HEIGHT - 30), rnd.randint(6, 26), rnd.choice((-1, 1)) * rnd.randint(6, 20),
                            rnd.choice(((60, 0, 70), (0, 60, 70), (70, 70, 0)))) for _ in range(int(2 + 5 * k))]
        for y, h, dx, tinte in self.bandas:
            banda = surf.subsurface((0, y, S.WIDTH, h)).copy()
            banda.fill(tinte, special_flags=pygame.BLEND_RGB_ADD)
            surf.blit(banda, (dx, y))

    # ------------------------------------------------------------------ pedazos
    def romper(self):
        self.trozos, self.t_roto = [], 0.0
        if self.foto is None:
            return
        rnd, (cx, cy), n = self.rnd, self.c, len(self.v)
        pantalla = pygame.Rect(0, 0, S.WIDTH, S.HEIGHT)
        polis = [[self.c, self.v[i][0], self.v[(i + 1) % n][0]] for i in range(n)]
        polis += [[self.v[i][j], self.v[(i + 1) % n][j], self.v[(i + 1) % n][j + 1], self.v[i][j + 1]]
                  for i in range(n) for j in range(len(RADIOS) - 1)]
        for pts in polis:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            r = pygame.Rect(int(min(xs)), int(min(ys)), int(max(xs) - min(xs)) + 2, int(max(ys) - min(ys)) + 2).clip(pantalla)
            if r.w < 3 or r.h < 3:
                continue
            local = [(x - r.x, y - r.y) for x, y in pts]
            pieza = pygame.Surface(r.size, pygame.SRCALPHA)
            pieza.blit(self.foto, (0, 0), r)
            mascara = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.polygon(mascara, (255, 255, 255, 255), local)
            pieza.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
            pygame.draw.polygon(pieza, (235, 248, 255, 220), local, 2)
            mx, my = r.centerx - cx, r.centery - cy
            d = math.hypot(mx, my) or 1.0
            self.trozos.append({"img": pieza, "x": float(r.centerx), "y": float(r.centery),
                                "vx": mx / d * rnd.uniform(70, 260), "vy": my / d * rnd.uniform(50, 180) - rnd.uniform(140, 340),
                                "giro": rnd.uniform(-280, 280), "espera": d / 2400 + rnd.uniform(0, 0.05)})
        self.foto = None

    def dibujar(self, surf):
        if not self.roto:
            self._grietas(surf)
            self._interferencia(surf)
            self.foto = surf.copy()
            return
        tb = self.t_roto
        if tb < 0.22:                                   # el golpe: un anillo de luz donde se rompió
            k = tb / 0.22
            pygame.draw.circle(surf, (255, 255, 255), self.c, int(30 + 260 * k), max(1, int(10 * (1 - k))))
        for tr in self.trozos:
            s = tb - tr["espera"]
            if s <= 0:
                img = tr["img"]
                surf.blit(img, img.get_rect(center=(int(tr["x"]), int(tr["y"]))))
                continue
            if s > VIDA:
                continue
            x = tr["x"] + tr["vx"] * s
            y = tr["y"] + tr["vy"] * s + 0.5 * GRAVEDAD * s * s
            img = pygame.transform.rotate(tr["img"], tr["giro"] * s)
            if s > 0.1:
                k = 1 + 0.45 * s
                img = pygame.transform.scale(img, (int(img.get_width() * k), int(img.get_height() * k)))
            if s > 0.45:
                img.set_alpha(int(255 * max(0.0, 1 - (s - 0.45) / (VIDA - 0.45))))
            surf.blit(img, img.get_rect(center=(int(x), int(y))))
