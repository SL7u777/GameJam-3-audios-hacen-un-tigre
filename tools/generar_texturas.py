"""Genera las texturas PNG de assets/texturas: mosaicos planos estilo cel que se repiten sin costura.

Uso:  python tools/generar_texturas.py
Se pueden reemplazar por PNG dibujados a mano con el mismo nombre.
"""
import os
import sys

import numpy as np
import pygame

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "assets", "texturas")
rng = np.random.default_rng(7)


def lienzo(n, color):
    a = np.empty((n, n, 3), np.float32)
    a[:] = color
    return a


def guardar(nombre, a):
    pygame.image.save(pygame.surfarray.make_surface(np.clip(a, 0, 255).astype(np.uint8)),
                      os.path.join(SALIDA, nombre + ".png"))
    print("ok", nombre)


def motitas(a, colores, cuantas, forma):
    """Pinceladas de pocos píxeles (matas de pasto, piedritas) que dan detalle sin ensuciar el color."""
    n = a.shape[0]
    for _ in range(cuantas):
        x, y = int(rng.integers(n)), int(rng.integers(n))
        c = colores[int(rng.integers(len(colores)))]
        for dx, dy in forma:
            a[(x + dx) % n, (y + dy) % n] = c


def pasto():
    a = lienzo(64, (112, 176, 84))
    motitas(a, [(88, 150, 66)], 70, ((0, 0), (1, -1), (2, 0)))
    motitas(a, [(138, 198, 100)], 45, ((0, 0), (1, -1)))
    motitas(a, [(250, 240, 170), (250, 250, 250)], 3, ((0, 0),))
    return a


def asfalto():
    a = lienzo(64, (96, 100, 112))
    motitas(a, [(110, 114, 128)], 40, ((0, 0),))
    motitas(a, [(84, 88, 98)], 30, ((0, 0), (1, 0)))
    return a


def tierra():
    a = lienzo(64, (214, 194, 152))
    motitas(a, [(190, 168, 128)], 30, ((0, 0), (1, 0), (0, 1)))
    motitas(a, [(230, 214, 178)], 25, ((0, 0),))
    return a


def baldosas(n, lado, base, junta, luz):
    a = lienzo(n, base)
    for x in range(n):
        for y in range(n):
            if x % lado == lado - 1 or y % lado == lado - 1:
                a[x, y] = junta
            elif x % lado == 0 or y % lado == 0:
                a[x, y] = luz
    return a


def ladrillos(n, w, h, base, junta, luz):
    a = lienzo(n, base)
    for y in range(n):
        fila = y // h
        for x in range(n):
            xx = (x + (w // 2 if fila % 2 else 0)) % n
            if y % h == h - 1 or xx % w == w - 1:
                a[x, y] = junta
            elif y % h == 0:
                a[x, y] = luz
    return a


if __name__ == "__main__":
    pygame.init()
    os.makedirs(SALIDA, exist_ok=True)
    guardar("pasto", pasto())
    guardar("asfalto", asfalto())
    guardar("tierra", tierra())
    guardar("vereda", baldosas(64, 16, (224, 218, 206), (190, 184, 172), (236, 232, 222)))
    guardar("adoquin", ladrillos(64, 16, 8, (190, 82, 66), (150, 60, 50), (212, 106, 88)))
    guardar("concreto", lienzo(64, (200, 200, 200)))
    guardar("techo", lienzo(64, (200, 200, 200)))
    guardar("ladrillo", ladrillos(48, 12, 6, (196, 196, 196), (236, 236, 236), (214, 214, 214)))
    sys.exit(0)
