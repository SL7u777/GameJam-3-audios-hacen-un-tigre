"""Poses de las fotos de «El Rumor de Hoy» (la pausa): cada personaje en su momento vergonzoso.

Uso:  python tools/generar_fotos.py   ->  assets/personajes/fotos/<nombre>.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_personajes as G  # noqa: E402
import pygame  # noqa: E402

SALIDA = os.path.join(G.RAIZ, "assets", "personajes", "fotos")
BOCA, LENGUA, BABA = (96, 36, 44), (200, 96, 104), (170, 220, 250)


def _manga(p):
    return p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"]


def _boca(lz, pts, lengua=()):
    for x, y in pts:
        lz.px(x, y, BOCA)
    for x, y in lengua:
        lz.px(x, y, LENGUA)


def _capas(*lienzos):
    s = pygame.Surface((G.W, G.H), pygame.SRCALPHA)
    for lz in lienzos:
        s.blit(lz if isinstance(lz, pygame.Surface) else lz.superficie(), (0, 0))
    return s


def chais():
    """Tirado en el césped boca arriba: manos en la nuca, piernas cruzadas, la boca abierta y babeando."""
    p = dict(G.REPARTO["chais"], duerme=True, mochila=None, alza=["izq", "der"], sin_piernas=True)
    atras, piernas = G.Lienzo(), G.Lienzo()
    G._brazos(atras, p, _manga(p), [((5.1, 25.5), (-0.5, 17), (7, 12)), ((20.9, 25.5), (26.5, 17), (19, 12))])
    G._pieza(piernas, p, ((9, 38.5), (10.5, 45), (15.5, 51)), (2.7, 2.4), 0.85)
    G._zapato(piernas, p, 16.5, 51.5, 0.85, suela=True)
    G._pieza(piernas, p, ((17, 38.5), (15.5, 45), (10, 51)), (2.7, 2.4))
    G._zapato(piernas, p, 9, 51.5, suela=True)
    cuerpo = G.sprite(p, "frente")
    cara = G.Lienzo()
    _boca(cara, ((12, 21), (13, 21), (12, 22), (13, 22)))
    for y in (22, 23, 24):
        cara.px(14, y, BABA)
    s = _capas(atras, piernas, cuerpo, cara)
    return pygame.transform.rotate(s, 90)                # la cabeza a la izquierda, echado en el pasto


def edy():
    """El pelotazo en la cara: ojos apretados, boca abierta, brazos al aire y una pierna que se levanta."""
    p = dict(G.REPARTO["bryan"], cara="dolor", alza=["izq", "der"], sin_piernas=True)
    piernas, brazos = G.Lienzo(), G.Lienzo()
    G._pieza(piernas, p, ((9, 38.5), (8, 45), (7, 51)), (2.7, 2.4))
    G._zapato(piernas, p, 6.5, 51.5)
    G._pieza(piernas, p, ((17, 38.5), (21, 43), (24, 42)), (2.7, 2.4), 0.85)
    G._zapato(piernas, p, 25, 42, 0.85, suela=True)
    G._brazos(brazos, p, _manga(p), [((5.1, 25.5), (-0.5, 20), (-3, 13)), ((20.9, 25.5), (26.5, 21), (29.5, 16))])
    cuerpo = G.sprite(p, "frente")
    cara = G.Lienzo()
    _boca(cara, ((11, 21), (12, 21), (13, 21), (14, 21), (11, 22), (14, 22), (11, 23), (14, 23), (12, 23), (13, 23)),
          ((12, 22), (13, 22)))
    return _capas(piernas, cuerpo, brazos, cara)


def crackpi(paso=0):
    """Corriendo de Manchas: zancada larga, ojos de susto, gritando y con los brazos al aire."""
    p = dict(G.REPARTO["crackpi"], cara="susto", sin_brazo=True)
    s = G.camina(p, "izquierda", paso)
    lz = G.Lienzo()
    G._brazos(lz, p, _manga(p), [((12.5, 25), (7, 23), (1.5, 20))])
    _boca(lz, ((4, 21), (5, 21), (4, 22), (5, 22), (4, 23)), ((5, 22),))
    s.blit(lz.superficie(), (0, 0))
    atras = G.Lienzo()
    G._brazos(atras, p, _manga(p), [((14, 25), (19, 20), (23, 14))], 0.78)
    t = atras.superficie()
    t.blit(s, (0, 0))
    return pygame.transform.rotate(t, 8)                 # inclinado hacia adelante, huyendo


def darcy():
    """Sentado a la mesa de apuestas: empuja sus planchas al centro, con los ojos como platos y la boca temblando."""
    p = dict(G.REPARTO["darcy"], cara="susto", alza=["izq", "der"], sin_piernas=True)
    brazos = G.Lienzo()
    G._brazos(brazos, p, _manga(p), [((5.1, 25.5), (0.5, 32), (5, 37)), ((20.9, 25.5), (26, 31), (23, 37))])
    cuerpo = G.sprite(p, "frente")
    cara = G.Lienzo()
    _boca(cara, ((10, 22), (11, 21), (12, 22), (13, 21), (14, 22), (15, 21)))
    return _capas(cuerpo, brazos, cara)


DANNA = dict(piel=(236, 194, 160), pelo=(70, 40, 28), peinado="largo", ropa=(222, 110, 140), estampa=(250, 240, 240),
             pantalon=(48, 52, 86), zapato=(240, 240, 236))


def gilea():
    """Rydel le ofrece una flor a Danna, ojitos felices y cachetes rojos; ella, de espaldas, en su celular."""
    p = dict(G.CLASE["rydel"], mochila=None, empuja=True)
    lz = G.Lienzo()
    for x in range(4, 9):
        for y in range(16, 21):
            lz.px(x, y, p["piel"])
    for x, y in ((5, 18), (6, 17), (7, 18)):
        lz.px(x, y, G.OUT)
    lz.px(6, 20, (236, 120, 130)); lz.px(7, 20, (236, 120, 130))
    s = G.sprite(p, "izquierda")
    s.blit(lz.superficie(), (0, 0))
    return {"rydel": pygame.transform.flip(s, True, False),
            "danna": G.sprite(dict(DANNA, celular=True), "derecha")}


def main():
    pygame.init()
    os.makedirs(SALIDA, exist_ok=True)
    fotos = {fn.__name__: fn() for fn in (chais, edy, crackpi, darcy)}
    fotos["crackpi_1"] = crackpi(4)
    fotos.update(gilea())
    for nombre, s in fotos.items():
        r = s.get_bounding_rect()
        pygame.image.save(s.subsurface(r).copy(), os.path.join(SALIDA, nombre + ".png"))
    print("fotos en", SALIDA)


if __name__ == "__main__":
    main()
