"""Figuritas en pixel art: una por mejora de SUSTI, los efectos del Hey Fit y la cara de Manchas."""
import math

import pygame

from . import balon

LADO = 24
BORDE = (22, 16, 30)
BLANCO, PAPEL, GRIS, OSCURO = (250, 250, 245), (205, 212, 225), (130, 136, 156), (52, 50, 66)
ROJO, ORO, NARANJA, CELESTE = (230, 66, 86), (255, 210, 70), (250, 140, 50), (110, 200, 250)
VERDE, CAFE, MORADO, PIEL = (110, 210, 120), (140, 90, 56), (160, 70, 180), (236, 190, 156)
_cache = {}


def _r(s, col, *rect, radio=0):
    pygame.draw.rect(s, col, rect, border_radius=radio)


def _c(s, col, x, y, r, w=0):
    pygame.draw.circle(s, col, (x, y), r, w)


def _p(s, col, *pts):
    pygame.draw.polygon(s, col, pts)


def _l(s, col, a, b, w=2):
    pygame.draw.line(s, col, a, b, w)


def _hoja(s, x, y, w=10, h=13, col=BLANCO):
    _r(s, col, x, y, w, h)
    for i in range(3):
        _l(s, GRIS, (x + 2, y + 3 + i * 3), (x + w - 3, y + 3 + i * 3), 1)


def _corazon(s, cx=12, cy=12, r=5, col=ROJO):
    _c(s, col, cx - r + 1, cy - r // 2, r)
    _c(s, col, cx + r - 1, cy - r // 2, r)
    _p(s, col, (cx - 2 * r + 1, cy), (cx + 2 * r - 1, cy), (cx, cy + 2 * r - 1))
    _r(s, (255, 190, 200), cx - r - 1, cy - r, 3, 2)


def _zapatilla(s):
    _p(s, ROJO, (9, 6), (14, 6), (16, 11), (21, 13), (22, 17), (8, 17), (8, 9))
    _r(s, BLANCO, 8, 17, 15, 3)
    _l(s, BLANCO, (13, 10), (11, 13), 1)
    _l(s, BLANCO, (16, 12), (14, 15), 1)
    for y, x in ((9, 1), (13, 3), (17, 0)):
        _l(s, CELESTE, (x, y), (6, y), 2)


def _pelota(s, x, y, r):
    balon.dibujar(s, (x, y), r, 0.6)


def _reloj(s, x, y, r):
    _c(s, BLANCO, x, y, r)
    _c(s, ROJO, x, y, r, 2)
    _l(s, OSCURO, (x, y), (x, y - r + 3), 1)
    _l(s, OSCURO, (x, y), (x + r - 3, y), 1)


def _doble(s):
    _hoja(s, 2, 6, col=PAPEL)
    _hoja(s, 12, 6, col=PAPEL)
    _hoja(s, 7, 3)


def _grapas(s):
    _p(s, ROJO, (2, 9), (19, 3), (22, 7), (22, 11), (3, 14))
    _r(s, (255, 150, 160), 5, 10, 10, 1)
    _r(s, OSCURO, 18, 11, 4, 9)
    _r(s, GRIS, 2, 18, 20, 4, radio=1)
    _l(s, PAPEL, (4, 14), (4, 16), 1)
    _l(s, PAPEL, (9, 14), (9, 16), 1)
    _l(s, PAPEL, (4, 14), (9, 14), 1)


def _bond(s):
    for i in range(5):
        _p(s, BLANCO if i == 4 else PAPEL, (2, 17 - i * 3), (12, 12 - i * 3), (22, 17 - i * 3), (12, 22 - i * 3))
        _l(s, GRIS, (2, 18 - i * 3), (12, 22 - i * 3), 1)


def _mochila(s):
    _c(s, OSCURO, 12, 6, 4, 2)
    _r(s, (70, 120, 200), 5, 6, 14, 16, radio=5)
    _r(s, (120, 170, 240), 7, 13, 10, 7, radio=2)
    _r(s, ORO, 11, 13, 2, 3)


def _zapatillas(s):
    _zapatilla(s)


def _taper(s):
    _r(s, (190, 230, 250), 3, 11, 18, 10, radio=3)
    _c(s, NARANJA, 9, 12, 3)
    _c(s, VERDE, 15, 12, 3)
    _r(s, ROJO, 2, 7, 20, 4, radio=2)


def _cafe(s):
    _c(s, BLANCO, 17, 15, 4, 2)
    _r(s, BLANCO, 4, 10, 13, 12, radio=3)
    _r(s, CAFE, 6, 11, 9, 2)
    for x in (7, 12):
        pygame.draw.lines(s, PAPEL, False, [(x, 8), (x + 2, 6), (x, 4), (x + 2, 2)], 1)


def _racha(s):
    _p(s, NARANJA, (12, 1), (17, 8), (20, 6), (21, 15), (17, 22), (8, 22), (3, 15), (6, 8), (9, 10))
    _p(s, ORO, (12, 9), (16, 16), (14, 21), (10, 21), (8, 16))


def _reloj_adelantado(s):
    _c(s, ORO, 6, 5, 3)
    _c(s, ORO, 18, 5, 3)
    _reloj(s, 12, 13, 9)


def _iman(s):
    pygame.draw.arc(s, ROJO, (3, 3, 18, 18), 0, math.pi, 6)
    _r(s, ROJO, 3, 11, 6, 7)
    _r(s, ROJO, 15, 11, 6, 7)
    _r(s, PAPEL, 3, 18, 6, 4)
    _r(s, PAPEL, 15, 18, 6, 4)


def _pesada(s):
    _c(s, GRIS, 12, 7, 5, 3)
    _p(s, OSCURO, (7, 10), (17, 10), (21, 21), (3, 21))
    _r(s, PAPEL, 10, 13, 4, 5)


def _amanecida_larga(s):
    for i in range(5):
        a = math.pi + i * math.pi / 4
        _l(s, ORO, (12 + math.cos(a) * 8, 17 + math.sin(a) * 8), (12 + math.cos(a) * 12, 17 + math.sin(a) * 12), 2)
    _c(s, NARANJA, 12, 17, 6)
    _r(s, (0, 0, 0, 0), 0, 18, 24, 6)
    _r(s, CELESTE, 2, 18, 20, 2)


def _segundo_aire(s):
    _corazon(s, 12, 11, 6)
    _r(s, BLANCO, 10, 9, 4, 10)
    _r(s, BLANCO, 7, 12, 10, 4)


def _capibara(s):
    _c(s, CAFE, 6, 6, 2)
    _c(s, CAFE, 14, 6, 2)
    _r(s, (176, 122, 76), 4, 6, 13, 13, radio=5)
    _r(s, (150, 102, 64), 10, 11, 11, 9, radio=4)
    _r(s, OSCURO, 8, 9, 2, 2)
    _r(s, OSCURO, 18, 13, 2, 2)
    _l(s, OSCURO, (14, 17), (19, 17), 1)


def _capi_grande(s):
    _capibara(s)
    _p(s, ORO, (19, 1), (23, 7), (15, 7))
    _r(s, ORO, 18, 7, 3, 3)


def _capi_terco(s):
    _capibara(s)
    _reloj(s, 6, 18, 5)


def _grupo_grande(s):
    for x, y, ropa, pelo in ((5, 7, CELESTE, CAFE), (18, 7, NARANJA, OSCURO), (12, 12, ORO, OSCURO)):
        _r(s, BORDE, x - 6, y + 3, 12, 10, radio=4)
        _r(s, ropa, x - 5, y + 4, 10, 9, radio=3)
        _c(s, BORDE, x, y, 5)
        _c(s, PIEL, x, y, 4)
        _r(s, pelo, x - 3, y - 4, 7, 3, radio=1)
        _r(s, OSCURO, x - 2, y, 1, 2)
        _r(s, OSCURO, x + 1, y, 1, 2)


def _apuntes(s):
    _r(s, VERDE, 8, 3, 14, 18, radio=2)
    _r(s, BLANCO, 11, 5, 9, 14)
    for y in (8, 11, 14):
        _l(s, GRIS, (12, y), (18, y), 1)
    for y, x in ((7, 1), (12, 0), (17, 2)):
        _l(s, ORO, (x, y), (6, y), 2)


def _mas_lluvia(s):
    for x, y in ((6, 8), (17, 11), (9, 18)):
        _l(s, CELESTE, (x + 2, y - 8), (x + 1, y - 4), 2)
        _pelota(s, x, y, 5)


def _golazo_largo(s):
    _pelota(s, 10, 10, 8)
    _reloj(s, 17, 17, 6)


def _mecha_corta(s):
    _c(s, OSCURO, 10, 15, 8)
    _c(s, GRIS, 7, 12, 2)
    _r(s, GRIS, 13, 6, 5, 4)
    _l(s, PAPEL, (16, 7), (19, 4), 2)
    for a in range(8):
        _l(s, ORO, (19, 4), (19 + math.cos(a * math.pi / 4) * 4, 4 + math.sin(a * math.pi / 4) * 4), 1)
    _c(s, NARANJA, 19, 4, 2)


def _caja_grande(s):
    _r(s, MORADO, 4, 10, 16, 12)
    _r(s, (190, 100, 210), 3, 8, 18, 4)
    _r(s, ORO, 11, 8, 3, 14)
    _c(s, ORO, 9, 5, 3, 2)
    _c(s, ORO, 15, 5, 3, 2)


def _vaquita(s):
    """La bendición de Vaquita: su huella (almohadilla y cuatro deditos)."""
    rosa, claro = (240, 120, 150), (255, 190, 205)
    pygame.draw.ellipse(s, rosa, (6, 12, 12, 10))
    pygame.draw.ellipse(s, claro, (8, 13, 5, 3))
    for x, y in ((3.5, 10), (8.5, 4.5), (15.5, 4.5), (20.5, 10)):
        pygame.draw.ellipse(s, rosa, (x - 2.5, y - 3, 5, 6))
        _r(s, claro, x - 1, y - 2, 2, 2)


DIBUJOS = {
    "doble": _doble, "grapas": _grapas, "bond": _bond, "mochila": _mochila, "zapatillas": _zapatillas,
    "taper": _taper, "cafe": _cafe, "racha": _racha, "reloj": _reloj_adelantado, "iman": _iman,
    "pesada": _pesada, "amanecida_larga": _amanecida_larga, "segundo_aire": _segundo_aire,
    "capi_grande": _capi_grande, "capi_terco": _capi_terco, "grupo_grande": _grupo_grande, "apuntes": _apuntes,
    "mas_lluvia": _mas_lluvia, "golazo_largo": _golazo_largo, "mecha_corta": _mecha_corta,
    "caja_grande": _caja_grande, "corazon": _corazon, "zapatilla": _zapatilla, "vaquita": _vaquita,
}


def icono(nombre, tam):
    """La figurita con borde oscuro, escalada sin suavizar a tam×tam."""
    clave = (nombre, tam)
    if clave not in _cache:
        s = pygame.Surface((LADO, LADO), pygame.SRCALPHA)
        DIBUJOS[nombre](s)
        out = pygame.Surface((LADO + 2, LADO + 2), pygame.SRCALPHA)
        sombra = pygame.mask.from_surface(s).to_surface(setcolor=BORDE, unsetcolor=(0, 0, 0, 0))
        for d in ((0, 1), (2, 1), (1, 0), (1, 2)):
            out.blit(sombra, d)
        out.blit(s, (1, 1))
        _cache[clave] = pygame.transform.scale(out, (tam, tam))
    return _cache[clave]


def cara_manchas(surf, sprites, rect):
    """Retrato de Manchas en un marquito, para el HUD."""
    pygame.draw.rect(surf, (70, 90, 130), rect, border_radius=7)
    cabeza = sprites.manchas["frente"][0].subsurface((7, 0, 20, 14))
    w = rect.w - 4
    img = pygame.transform.scale(cabeza, (w, w * 14 // 20))
    surf.blit(img, img.get_rect(center=rect.center))
    pygame.draw.rect(surf, (240, 240, 245), rect, 2, border_radius=7)
