"""Canchas del campus con una pichanga en vivo: jugadores que persiguen la pelota y meten gol."""
import math
import random

import pygame

from . import balon

from . import ui
from .engine3d import blit_billboard, draw_shadow
from .entities import Entity
from .sprites import vista, paso_de, cuadro_patada, PATADA

# (x0, y0, x1, y1, tipo, eje): el eje dice hacia dónde están los arcos
CANCHAS = [
    (900, 620, 1160, 1000, "pasto", "y"),
    (180, 2810, 540, 3040, "losa", "x"),
]
GOLES = ("¡GOOOL!", "¡Golazo!", "¡Toma!", "¡Al ángulo!")
QUEJAS = ("¡Pásala!", "¡Aquí, aquí!", "¡Mano!", "¡Juega, juega!", "¡Atrás!")
BLANCO = (240, 240, 235)


def pintar(s, R, P, k):
    """Pinta las canchas en el suelo horneado."""
    for x0, y0, x1, y1, tipo, eje in CANCHAS:
        if tipo == "pasto":
            n = 10
            for i in range(n):
                if eje == "y":
                    a, b = y0 + (y1 - y0) * i / n, y0 + (y1 - y0) * (i + 1) / n
                    r = R(x0, a, x1, b)
                else:
                    a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
                    r = R(a, y0, b, y1)
                pygame.draw.rect(s, (104, 166, 80) if i % 2 else (92, 152, 70), r)
            linea = BLANCO
        else:
            pygame.draw.rect(s, (156, 152, 146), R(x0 - 12, y0 - 12, x1 + 12, y1 + 12))
            pygame.draw.rect(s, (58, 108, 142), R(x0, y0, x1, y1))
            pygame.draw.rect(s, (176, 64, 60), R(x0 + 6, y0 + 6, x1 - 6, y1 - 6), 0)
            pygame.draw.rect(s, (62, 116, 152), R(x0 + 14, y0 + 14, x1 - 14, y1 - 14))
            linea = (245, 240, 220)
        pygame.draw.rect(s, linea, R(x0, y0, x1, y1), 1)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if eje == "y":
            pygame.draw.line(s, linea, P(x0, cy), P(x1, cy), 1)
            for yy, d in ((y0, 1), (y1, -1)):
                pygame.draw.rect(s, linea, R(cx - 85, min(yy, yy + d * 60), cx + 85, max(yy, yy + d * 60)), 1)
        else:
            pygame.draw.line(s, linea, P(cx, y0), P(cx, y1), 1)
            for xx, d in ((x0, 1), (x1, -1)):
                pygame.draw.rect(s, linea, R(min(xx, xx + d * 45), cy - 50, max(xx, xx + d * 45), cy + 50), 1)
        pygame.draw.circle(s, linea, P(cx, cy), int(32 * k), 1)


class Jugador(Entity):
    radius = 10
    height = 52

    def __init__(self, x, y, variant, equipo, casa):
        super().__init__(x, y)
        self.variant, self.equipo, self.casa = variant, equipo, casa
        self.cd = 0.0
        self.vel = random.uniform(80, 105)
        self.patada = None


class Pichanga:
    """Un partido en una cancha: dos equipos, una pelota y goles de vez en cuando."""

    def __init__(self, rect, tipo, eje, rnd, n=5):
        self.x0, self.y0, self.x1, self.y1 = rect
        self.tipo, self.eje, self.rnd = tipo, eje, rnd
        self.cx, self.cy = (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2
        self.ancho_arco = 110 if tipo == "pasto" else 76
        self.jugadores = []
        for eq in (0, 1):
            for i in range(n):
                f, l = (0.12 if i == 0 else rnd.uniform(0.22, 0.45)), (i + 0.5) / n
                casa = self._punto(f if eq == 0 else 1 - f, l)
                self.jugadores.append(Jugador(*casa, i % 5, eq, casa))
        self.pelota = [self.cx, self.cy, 0.0, 0.0, 0.0, 0.0]   # x, y, z, vx, vy, vz
        self.pausa = 0.0

    def _punto(self, largo, ancho):
        if self.eje == "y":
            return self.x0 + (self.x1 - self.x0) * ancho, self.y0 + (self.y1 - self.y0) * largo
        return self.x0 + (self.x1 - self.x0) * largo, self.y0 + (self.y1 - self.y0) * ancho

    def arco(self, equipo):
        """Centro del arco que defiende el equipo."""
        return self._punto(0.0 if equipo == 0 else 1.0, 0.5)

    def update(self, dt):
        for j in self.jugadores:
            j.tick_speech(dt)
            j.cd = max(0.0, j.cd - dt)
            if j.patada is not None:
                j.patada = j.patada + dt if j.patada + dt < PATADA else None
        b = self.pelota
        if self.pausa > 0:
            self.pausa -= dt
            if self.pausa <= 0:
                b[:] = [self.cx, self.cy, 0.0, 0.0, 0.0, 0.0]
            for j in self.jugadores:
                self._ir(j, *j.casa, dt)
            return
        b[0] += b[3] * dt
        b[1] += b[4] * dt
        b[5] -= 600 * dt
        b[2] = max(0.0, b[2] + b[5] * dt)
        if b[2] == 0.0:
            b[5] = -b[5] * 0.4 if b[5] < -60 else 0.0
            b[3] *= 1 - 1.3 * dt
            b[4] *= 1 - 1.3 * dt
        self._bordes()
        for eq in (0, 1):
            del_eq = [j for j in self.jugadores if j.equipo == eq]
            cerca = min(del_eq, key=lambda j: math.hypot(j.x - b[0], j.y - b[1]))
            for j in del_eq:
                if j is cerca:
                    self._ir(j, b[0], b[1], dt)
                else:
                    hx = j.casa[0] + (b[0] - self.cx) * 0.35
                    hy = j.casa[1] + (b[1] - self.cy) * 0.35
                    self._ir(j, hx, hy, dt * 0.8)
                if math.hypot(j.x - b[0], j.y - b[1]) < 16 and j.cd <= 0 and b[2] < 12:
                    self._patear(j)
                elif j.patada is None and j is cerca and j.cd <= 0 and b[2] < 12                         and math.hypot(j.x - b[0], j.y - b[1]) < 30:
                    j.patada = -0.14                              # llega al balón: toma impulso

    def _ir(self, j, tx, ty, dt):
        dx, dy = tx - j.x, ty - j.y
        d = math.hypot(dx, dy)
        j.andando = d > 6
        if j.andando:
            paso = min(d, j.vel * dt)
            j.x += dx / d * paso
            j.y += dy / d * paso
            j.mira = (dx / d, dy / d)
            j.anim_t += dt

    def _patear(self, j):
        b, rnd = self.pelota, self.rnd
        gx, gy = self.arco(1 - j.equipo)
        ang = math.atan2(gy - j.y, gx - j.x) + rnd.uniform(-0.5, 0.5)
        v = rnd.uniform(170, 260)
        b[3], b[4] = math.cos(ang) * v, math.sin(ang) * v
        b[5] = rnd.choice((0.0, 0.0, 160.0))
        j.cd = 0.6
        j.mira = (math.cos(ang), math.sin(ang))
        if j.patada is None or j.patada > 0:
            j.patada = 0.0
        if rnd.random() < 0.08 and not j.speech:
            j.say(rnd.choice(QUEJAS), "normal", 1.6)

    def _bordes(self):
        b = self.pelota
        i, a = (1, 0) if self.eje == "y" else (0, 1)       # i: eje de los arcos
        lo, hi = (self.y0, self.y1) if i == 1 else (self.x0, self.x1)
        alo, ahi = (self.x0, self.x1) if a == 0 else (self.y0, self.y1)
        centro = self.cx if a == 0 else self.cy
        if b[a] < alo or b[a] > ahi:
            b[a] = min(max(b[a], alo), ahi)
            b[a + 3] = -b[a + 3] * 0.7
        if b[i] < lo or b[i] > hi:
            if abs(b[a] - centro) < self.ancho_arco / 2 and b[2] < 40:
                self._gol(0 if b[i] > hi else 1)
            else:
                b[i] = min(max(b[i], lo), hi)
                b[i + 3] = -b[i + 3] * 0.7

    def _gol(self, equipo):
        self.pausa = 2.0
        self.pelota[3] = self.pelota[4] = 0.0
        autor = min((j for j in self.jugadores if j.equipo == equipo),
                    key=lambda j: math.hypot(j.x - self.pelota[0], j.y - self.pelota[1]))
        autor.say(self.rnd.choice(GOLES), "curado", 2.0)

    # --- dibujo -------------------------------------------------------------
    def drawables(self, items, vis, sprites):
        for j in self.jugadores:
            if vis(j):
                items.append((j.x, j.y, lambda s, c, j=j: self._draw_jugador(s, c, j, sprites)))
        b = self.pelota
        items.append((b[0], b[1], self._draw_pelota))
        for eq in (0, 1):
            x, y = self.arco(eq)
            items.append((x, y + (6 if self.eje == "y" and eq == 1 else 0), lambda s, c, x=x, y=y: self._draw_arco(s, c, x, y)))

    @staticmethod
    def _draw_jugador(surf, cam, j, sprites):
        draw_shadow(surf, cam, j.x, j.y, 10)
        v = vista(cam, j.x, j.y, j.mira)
        img, alto = paso_de(sprites.futbol[j.equipo][j.variant][v], j.paso), j.height
        if j.patada is not None:                                  # le pega al balón
            normal = img
            img = sprites.patea(f"futbol_{j.equipo}_{j.variant}")[v][cuadro_patada(j.patada)]
            alto *= img.get_height() / normal.get_height()
        blit_billboard(surf, cam, img, j.x, j.y, 0, alto, cache=True)

    def _draw_pelota(self, surf, cam):
        b = self.pelota
        draw_shadow(surf, cam, b[0], b[1], 5)
        p = cam.project(b[0], b[1], b[2] + 5)
        if p and cam.on_screen(p[0], p[1]):
            balon.dibujar(surf, p, max(4, int(6 * p[2])), (b[0] + b[1]) * 0.12)

    def _draw_arco(self, surf, cam, x, y):
        w, h = self.ancho_arco / 2, 66 / cam.zk
        if self.eje == "y":
            a, b = (x - w, y), (x + w, y)
        else:
            a, b = (x, y - w), (x, y + w)
        pts = [cam.project(*a, 0), cam.project(*a, h), cam.project(*b, h), cam.project(*b, 0)]
        if not all(pts) or not cam.on_screen(pts[1][0], pts[1][1], 200):
            return
        grosor = max(2, int(3 * pts[1][2]))
        red = (220, 220, 215)
        for i in range(1, 6):
            t = i / 6
            q0 = cam.project(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, 0)
            q1 = cam.project(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, h)
            if q0 and q1:
                pygame.draw.line(surf, red, q0[:2], q1[:2], 1)
        pygame.draw.lines(surf, (255, 255, 255), False, [p[:2] for p in pts], grosor)

    def draw_top(self, surf, cam, fonts, cerca):
        for j in self.jugadores:
            if j.speech and cerca(j):
                pr = cam.project_sprite(j.x, j.y, j.height + 6)
                if pr and cam.on_screen(pr[0], pr[1], 0):
                    ui.bubble(surf, fonts, j.speech[0], pr[0], pr[1], j.speech[1])
