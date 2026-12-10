"""Hoja «secretaria_teclea»: la secretaria del Rectorado sentada tecleando en su laptop (3 cuadros, vista de frente)."""
import os
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_personajes as G  # noqa: E402


def main():
    pygame.init()
    base = dict(G.REPARTO["secretaria"], sentado=True, laptop=True)
    cuadros = [G.sprite(dict(base, teclea=k), "frente") for k in (0, 1, 2)]
    r = G.recorte({"secretaria_teclea": cuadros})
    hoja = pygame.Surface((r.w * 3, r.h * 4), pygame.SRCALPHA)
    for fila in range(4):
        for i, s in enumerate(cuadros):
            hoja.blit(s, (i * r.w, fila * r.h), r)
    pygame.image.save(hoja, os.path.join(G.SALIDA, "secretaria_teclea.png"))
    print("ok")


if __name__ == "__main__":
    main()
