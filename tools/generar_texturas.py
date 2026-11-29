"""Genera las texturas PNG de assets/texturas (mosaicos que se repiten sin costura).

Uso:  python tools/generar_texturas.py
Se pueden reemplazar por PNG dibujados a mano con el mismo nombre.
"""
import os
import sys

import numpy as np
import pygame

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SALIDA = os.path.join(RAIZ, "assets", "texturas")
rng = np.random.default_rng(2026)


def ruido(n, celdas, octavas=3):
    """Ruido de valor periódico: el borde derecho empalma con el izquierdo."""
    total = np.zeros((n, n), np.float32)
    amp, suma = 1.0, 0.0
    for _ in range(octavas):
        g = rng.random((celdas, celdas)).astype(np.float32)
        x = np.arange(n) * celdas / n
        i0 = x.astype(int) % celdas
        i1 = (i0 + 1) % celdas
        t = x - np.floor(x)
        t = t * t * (3 - 2 * t)
        fila0 = g[i0][:, i0] * (1 - t)[None, :] + g[i0][:, i1] * t[None, :]
        fila1 = g[i1][:, i0] * (1 - t)[None, :] + g[i1][:, i1] * t[None, :]
        total += amp * (fila0 * (1 - t)[:, None] + fila1 * t[:, None])
        suma += amp
        amp *= 0.5
        celdas *= 2
    return total / suma - 0.5


def color(base, n, var=0.15, celdas=4):
    arr = np.empty((n, n, 3), np.float32)
    arr[:] = base
    arr *= (1 + var * 2 * ruido(n, celdas))[..., None]
    return arr


def guardar(nombre, arr):
    surf = pygame.surfarray.make_surface(np.clip(arr, 0, 255).astype(np.uint8))
    pygame.image.save(surf, os.path.join(SALIDA, nombre + ".png"))
    print("ok", nombre)


def pasto(n=64):
    a = color((104, 146, 76), n, 0.18, 4)
    for _ in range(420):
        x, y = rng.integers(0, n, 2)
        largo = int(rng.integers(2, 5))
        k = rng.choice([0.72, 0.82, 1.18, 1.3])
        for j in range(largo):
            a[x % n, (y - j) % n] *= k
    return a


def asfalto(n=64):
    a = color((92, 92, 96), n, 0.10, 4)
    piedra = rng.random((n, n))
    a[piedra < 0.05] *= 1.2
    a[piedra > 0.96] *= 0.82
    return a


def tierra(n=64):
    a = color((201, 189, 162), n, 0.10, 3)
    for _ in range(70):
        x, y = rng.integers(0, n, 2)
        k = rng.choice([0.78, 0.86, 1.12])
        for dx, dy in ((0, 0), (1, 0), (0, 1)):
            a[(x + dx) % n, (y + dy) % n] *= k
    return a


def vereda(n=64):
    a = color((212, 206, 194), n, 0.06, 4)
    for lx in range(0, n, 32):
        for ly in range(0, n, 32):
            a[lx:lx + 32, ly:ly + 32] *= rng.uniform(0.94, 1.05)
    a[::32, :] *= 0.78
    a[:, ::32] *= 0.78
    return a


def adoquin(n=64):
    a = np.empty((n, n, 3), np.float32)
    a[:] = (140, 50, 46)
    for fila in range(0, n, 8):
        off = 0 if (fila // 8) % 2 == 0 else 8
        for col in range(-16, n, 16):
            x0 = col + off
            tono = np.array((172, 64, 56)) * rng.uniform(0.88, 1.1)
            for x in range(x0 + 1, x0 + 15):
                a[x % n, fila + 1:fila + 7] = tono
    a *= (1 + 0.1 * ruido(n, 8))[..., None]
    return a


def concreto(n=64):
    a = color((200, 198, 192), n, 0.06, 4)
    a *= (1 + 0.08 * ruido(n, 16, 2))[..., None]
    for x in rng.integers(0, n, 5):
        largo = int(rng.integers(10, 40))
        a[x, :largo] *= np.linspace(0.86, 1.0, largo)[:, None]
    a[:, 31] *= 0.93
    return a


def ladrillo(n=48):
    a = np.empty((n, n, 3), np.float32)
    a[:] = (205, 196, 182)
    for fila in range(0, n, 6):
        off = 0 if (fila // 6) % 2 == 0 else 6
        for col in range(-12, n, 12):
            tono = np.array((168, 92, 68)) * rng.uniform(0.85, 1.12)
            for x in range(col + off + 1, col + off + 12):
                a[x % n, fila + 1:fila + 6] = tono
    a *= (1 + 0.08 * ruido(n, 6))[..., None]
    return a


def techo(n=64):
    a = color((190, 188, 184), n, 0.06, 4)
    grava = rng.random((n, n))
    a[grava < 0.12] *= 0.85
    a[grava > 0.9] *= 1.1
    return a


if __name__ == "__main__":
    os.makedirs(SALIDA, exist_ok=True)
    for f in (pasto, asfalto, tierra, vereda, adoquin, concreto, ladrillo, techo):
        guardar(f.__name__, f())
    sys.exit(0)
