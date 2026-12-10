"""Hojas de patada de Chais y Crackpi (para los penales), con el mismo formato que las de Edy."""
import os
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_personajes as G  # noqa: E402


def main():
    pygame.init()
    for n in ("chais", "crackpi"):
        cuadros = [G.patea(G.REPARTO[n], d, f) for d in G.VISTAS for f in range(G.PATEA_CUADROS)]
        r = G.recorte({n: cuadros})
        eje = G.PAD + int(G.EJE)
        medio = max(eje - r.left, r.right - eje)
        r = pygame.Rect(eje - medio, r.y, 2 * medio, r.h)
        k = G.PATEA_CUADROS
        hoja = pygame.Surface((r.w * k, r.h * 4), pygame.SRCALPHA)
        for i, s in enumerate(cuadros):
            hoja.blit(s, ((i % k) * r.w, (i // k) * r.h), r)
        pygame.image.save(hoja, os.path.join(G.SALIDA, n + "_patea.png"))
    print("ok")


if __name__ == "__main__":
    main()
