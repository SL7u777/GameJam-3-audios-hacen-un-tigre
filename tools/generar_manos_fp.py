"""Manos de primera persona para lanzar: con una sola hoja y vacía (después de soltarla)."""
import os
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_criaturas as GC  # noqa: E402


def main():
    pygame.init()
    for pj, (manga, piel, corta) in GC.MANOS.items():
        for objeto in ("hoja", "vacia"):
            s = GC.mano_fp(manga, piel, corta, objeto).superficie()
            pygame.image.save(s, os.path.join(GC.SALIDA, f"mano_fp_{objeto}_{pj}.png"))
    print("ok")


if __name__ == "__main__":
    main()
