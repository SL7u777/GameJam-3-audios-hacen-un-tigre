"""Transiciones: rebobinado VHS, iris de caricatura y destello blanco."""
import math
import random

import pygame

from . import settings as S
from . import ui

REBOBINAR = 1.2          # segundos de cinta hacia atrás
DESTELLO = 0.25          # el blanco sube antes de cambiar de escena
IRIS = 1.05
_lineas = {}


def suave(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def minutos_de(tiempo):
    frac = min(1.0, max(0.0, tiempo / S.PLAY_SECONDS))
    return S.CLOCK_START_MIN + frac * (S.CLOCK_END_MIN - S.CLOCK_START_MIN)


def reloj_txt(minutos):
    h, m = divmod(int(round(minutos)), 60)
    return f"{h if h <= 12 else h - 12}:{m:02d} pm"


def _scanlines(size):
    if size not in _lineas:
        s = pygame.Surface(size, pygame.SRCALPHA)
        for y in range(0, size[1], 3):
            pygame.draw.line(s, (0, 0, 0, 80), (0, y), (size[0], y))
        _lineas[size] = s
    return _lineas[size]


def _desfase(surf, dx):
    rojo = surf.copy()
    rojo.fill((255, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
    surf.fill((0, 255, 255), special_flags=pygame.BLEND_RGB_MULT)
    surf.blit(rojo, (dx, 0), special_flags=pygame.BLEND_RGB_ADD)


def vhs(surf, fonts, t, k, minutos):
    """Cinta rebobinando: colores corridos, rayas, banda de tracking, ◀◀ y reloj hacia las 12."""
    w, h = surf.get_size()
    rnd = random.Random(int(t * 30))
    _desfase(surf, 4 + int(4 * math.sin(t * 20)))
    for _ in range(2):
        alto = rnd.randint(18, 50)
        y = int((t * 700 + rnd.uniform(0, h)) % (h + alto)) - alto
        banda = pygame.Rect(0, max(0, y), w, alto).clip(surf.get_rect())
        if banda.h > 0:
            surf.blit(surf.subsurface(banda).copy(), (rnd.randint(-22, 22), banda.y))
    for _ in range(24):
        y = rnd.randrange(h)
        x = rnd.randrange(w)
        pygame.draw.line(surf, (235, 235, 235), (x, y), (x + rnd.randint(8, 60), y))
    for x in range(0, w, 6):
        pygame.draw.line(surf, (rnd.randint(40, 220),) * 3, (x + rnd.randint(-3, 3), h - 12), (x + 6, h - 12), 3)
    surf.blit(_scanlines((w, h)), (0, 0))
    pygame.draw.rect(surf, (0, 0, 0), (0, 0, w, 40))
    if int(t * 4) % 2 == 0:
        for dx in (0, 22):
            pygame.draw.polygon(surf, (255, 255, 255), [(24 + dx, 20), (46 + dx, 8), (46 + dx, 32)])
    ui.text(surf, fonts, "REBOBINANDO", (82, 6), 26, (255, 255, 255), True)
    hora = minutos - (minutos - S.CLOCK_START_MIN) * suave(k)
    ui.text(surf, fonts, reloj_txt(hora), (w - 24, 6), 26, (255, 255, 255), True, "topright")


def destello(surf, a):
    if not S.DESTELLOS:
        a *= 0.2
    if a <= 0:
        return
    blanco = pygame.Surface(surf.get_size())
    blanco.fill((255, 255, 255))
    blanco.set_alpha(int(255 * min(1.0, a)))
    surf.blit(blanco, (0, 0))


def radio_max(surf, centro):
    w, h = surf.get_size()
    return max(math.hypot(centro[0] - x, centro[1] - y) for x in (0, w) for y in (0, h))


def iris(surf, centro, r):
    velo = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
    velo.fill((0, 0, 0, 255))
    if r > 1:
        pygame.draw.circle(velo, (0, 0, 0, 0), centro, int(r))
        pygame.draw.circle(velo, (*S.AMARILLO, 255), centro, int(r) + 3, 4)
    surf.blit(velo, (0, 0))


def radio_cierre(t, rmax):
    """Se cierra hasta rodear al personaje, se queda un instante y termina de cerrarse."""
    if t < 0.55:
        return 70 + (rmax - 70) * (1 - suave(t / 0.55))
    if t < 0.8:
        return 70 + 4 * math.sin((t - 0.55) * 25)
    return 70 * max(0.0, 1 - (t - 0.8) / 0.15)


class Entrada:
    """Efecto sobre la escena recién puesta: el blanco se disuelve o el iris se abre."""

    def __init__(self, tipo, dur, centro=None, previa=None):
        self.tipo, self.dur, self.t = tipo, dur, 0.0
        self.centro = centro or (S.WIDTH // 2, S.HEIGHT // 2)
        self.previa = previa                     # «cruce»: la pantalla anterior se desliza y se desvanece

    @property
    def vivo(self):
        return self.t < self.dur

    def draw(self, surf, dt):
        self.t += dt
        k = min(1.0, self.t / self.dur)
        if self.tipo == "cruce":
            if self.previa is not None:
                self.previa.set_alpha(int(255 * (1 - suave(k))))
                surf.blit(self.previa, (-int(70 * suave(k)), 0))
        elif self.tipo == "destello":
            destello(surf, 1 - k)
        else:
            iris(surf, self.centro, radio_max(surf, self.centro) * suave(k))
