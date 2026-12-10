"""Hojas «_lanza» de los personajes que lanzan planchas: una mano sostiene el paquete de planchas y la otra lanza una hoja
(3 cuadros por vista: se prepara, suelta y sigue de largo)."""
import os
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_personajes as G  # noqa: E402

# (hombro, codo, mano) del brazo que lanza; None en la mano = ya soltó la hoja
BRAZO = {
    "frente": (((5.1, 25.5), (0.5, 19.5), (2.5, 12.5)), ((5.1, 25.5), (1, 26), (6.5, 29)),
               ((5.1, 25.5), (7, 30), (12, 32.5))),
    "espalda": (((20.9, 25.5), (25.5, 19.5), (23.5, 11.5)), ((20.9, 25.5), (23.5, 17), (19.5, 10)),
                ((20.9, 25.5), (22, 30), (16.5, 32))),
    "lado": (((13.5, 25), (19.5, 24), (24.5, 19)), ((13.5, 24.5), (7.5, 21), (1.5, 18.5)),
             ((13.5, 25), (8.5, 28), (3.5, 32))),
}
LIBRE = {"frente": "izq", "espalda": "der"}


def _hoja_suelta(lz, x, y):
    lz.pintar(G.caja(x - 2.4, y - 3.2, x + 2.4, y + 0.6, 0.3), (250, 250, 246))
    for xx in range(int(x - 1.5), int(x + 1.5)):
        lz.px(xx, y - 1.6, (150, 150, 166))


def cuadro(p, d, f):
    vista = "lado" if d in ("izquierda", "derecha") else d
    manga = p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"]
    q = dict(p, planchas=True, alza=[LIBRE[vista]] if vista in LIBRE else [])
    hombro, codo, mano = BRAZO[vista][f]
    lz = G.Lienzo()
    tono = 0.8 if vista == "lado" and f == 0 else 1.0
    G.brazo(lz, tuple(int(v * tono) for v in p["ropa"]), hombro, codo, 1.8)
    G.brazo(lz, tuple(int(v * tono) for v in manga), codo, mano, 1.7)
    if f == 0:
        _hoja_suelta(lz, mano[0], mano[1] - 1)
    lz.pintar(G.elipse(mano[0], mano[1], 1.9, 1.8), tuple(int(v * min(1.0, tono + 0.1)) for v in p["piel"]))
    brazo = lz.superficie()
    cuerpo = G.sprite(q, "izquierda" if vista == "lado" else d)
    if vista == "lado" and f == 0:            # se prepara: el brazo va detrás del cuerpo
        s = pygame.Surface(cuerpo.get_size(), pygame.SRCALPHA)
        s.blit(brazo, (0, 0))
        s.blit(cuerpo, (0, 0))
    else:
        s = cuerpo
        s.blit(brazo, (0, 0))
    return pygame.transform.flip(s, True, False) if d == "derecha" else s


def main():
    pygame.init()
    estudiantes = [f"estudiante_{v:02d}" for v in range(G.N_ESTUDIANTES)]
    clase = [k for k in G.REPARTO if k.startswith("clase_") and k.count("_") == 1]
    for n in ["chais", "crackpi", "willy", "bryan", "darcy"] + estudiantes + clase:
        cuadros = [cuadro(G.REPARTO[n], d, f) for d in G.VISTAS for f in range(3)]
        r = G.recorte({n: cuadros})
        eje = G.PAD + int(G.EJE)
        medio = max(eje - r.left, r.right - eje)
        r = pygame.Rect(eje - medio, r.y, 2 * medio, r.h)
        hoja = pygame.Surface((r.w * 3, r.h * 4), pygame.SRCALPHA)
        for i, s in enumerate(cuadros):
            hoja.blit(s, ((i % 3) * r.w, (i // 3) * r.h), r)
        pygame.image.save(hoja, os.path.join(G.SALIDA, n + "_lanza.png"))
    print("ok")


if __name__ == "__main__":
    main()
