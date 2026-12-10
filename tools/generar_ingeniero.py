"""Hoja «ingeniero»: el Ing. Espinoza Vásquez (saco beige, camisa negra) escondido en el Rectorado (3 cuadros x 4 vistas)."""
import os
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_personajes as G  # noqa: E402

P = dict(piel=(196, 146, 112), pelo=(44, 38, 38), peinado="atras", lentes=True,
         ropa=(206, 188, 156), terno=True, camisa=(30, 30, 34), corbata=None, pantalon=(40, 40, 46),
         zapato=(30, 26, 26))


def main():
    pygame.init()
    cuadros = {d: [G.sprite(P, d, f) for f in range(3)] for d in G.VISTAS}
    r = G.recorte({"ingeniero": [c for d in G.VISTAS for c in cuadros[d]],
                   "rector": [G.sprite(G.REPARTO["rector"], "frente", 0)]})
    hoja = pygame.Surface((r.w * 3, r.h * 4), pygame.SRCALPHA)
    for fila, d in enumerate(G.VISTAS):
        for i, s in enumerate(cuadros[d]):
            hoja.blit(s, (i * r.w, fila * r.h), r)
    pygame.image.save(hoja, os.path.join(G.SALIDA, "ingeniero.png"))
    print("ok")


if __name__ == "__main__":
    main()
