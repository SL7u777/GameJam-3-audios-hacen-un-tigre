"""Hojas «<nombre>_derrumbe»: de perfil se encorva, se agacha, cae de rodillas, apoya las manos, baja la frente
y queda boca abajo. Fila 0 mirando a la izquierda, fila 1 a la derecha. Cuadros de ANCHO x 62 con el pie en X0."""
import math
import os
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_personajes as G  # noqa: E402

ANCHO, X0, SUELO = 80, 30, 56.5
CADERA, HOMBRO = (13.0, 39.5), (12.5, 25.0)
MUSLO, CANILLA, BRAZO, ANTEBRAZO = 7.5, 7.5, 7.0, 7.0
# (cadera dx, cadera alto, inclinación del torso, rodilla, pie, codo, mano) relativos a (X0, SUELO)
POSES = (
    (1, 17.5, 10, (0.5, 10), (1, 3), None, (-1, 20)),
    (4, 11, 28, (-3.5, 8.5), (1.5, 2.5), None, (-6, 4)),
    (5, 8.5, 22, (-2, 2.5), (6.5, 2), None, (-5.5, 1.5)),
    (5, 9, 48, (-2, 2.5), (6.5, 2), None, (-9.5, 1.5)),
    (6, 7.5, 68, (-1.5, 2.5), (7, 2), (-11, 1.5), (-15, 1.5)),
    (10, 4, 86, (16, 2.5), (23, 2.5), (-15, 1.5), (-20, 1.5)),
)


def _rot(px, py, cx, cy, ang):
    a = math.radians(ang)
    dx, dy = px - cx, py - cy
    return cx + dx * math.cos(a) + dy * math.sin(a), cy - dx * math.sin(a) + dy * math.cos(a)


def _codo(a, b, largo1, largo2, abajo=True):
    d = math.dist(a, b)
    d = min(d, largo1 + largo2 - 0.01)
    x = (largo1 ** 2 - largo2 ** 2 + d * d) / (2 * d)
    h = math.sqrt(max(0.0, largo1 ** 2 - x * x))
    ux, uy = (b[0] - a[0]) / (math.dist(a, b) or 1), (b[1] - a[1]) / (math.dist(a, b) or 1)
    s = 1 if abajo else -1
    return a[0] + ux * x - uy * h * s, a[1] + uy * x + ux * h * s


def _lienzo_en(big, lz, dx, dy):
    big.blit(lz.superficie(), (int(round(dx)), int(round(dy))))


def cuadro(p, manga, pose, cara):
    hx, halto, ang, rod, pie, codo, mano = pose
    big = pygame.Surface((ANCHO, 62), pygame.SRCALPHA)
    cad = (X0 + hx, SUELO - halto)
    org = (cad[0] - 17, cad[1] - 20)                      # las piernas se pintan con la cadera en (17, 20)
    lz_l = (lambda q: (q[0] - org[0], q[1] - org[1]))
    rodilla, talon = (X0 + rod[0], SUELO - rod[1]), (X0 + pie[0], SUELO - pie[1])
    if pose is POSES[-1]:
        org = (cad[0] - 3, cad[1] - 20)
        lz_l = (lambda q: (q[0] - org[0], q[1] - org[1]))
    lejos, cerca = G.Lienzo(), G.Lienzo()
    G._pieza(lejos, p, (lz_l(cad), lz_l((rodilla[0] + 1.5, rodilla[1])), lz_l((talon[0] + 1.5, talon[1]))), (2.7, 2.4), 0.8)
    G._zapato(lejos, p, *lz_l((talon[0] + 0.5, talon[1])), 0.8)
    G._pieza(cerca, p, (lz_l(cad), lz_l(rodilla), lz_l(talon)), (2.7, 2.4))
    G._zapato(cerca, p, *lz_l((talon[0] - 1, talon[1])))
    _lienzo_en(big, lejos, *org)
    _lienzo_en(big, cerca, *org)
    torso = G.sprite(dict(p, sin_piernas=True, sin_brazo=True, cara=cara, celular=False, libro=False,
                          planchas=False), "izquierda")
    rot = pygame.transform.rotate(torso, ang)
    c = _rot(torso.get_width() / 2, torso.get_height() / 2, *CADERA, ang)
    big.blit(rot, rot.get_rect(center=(int(round(cad[0] - CADERA[0] + c[0])), int(round(cad[1] - CADERA[1] + c[1])))))
    hombro = _rot(*HOMBRO, *CADERA, ang)
    hombro = (cad[0] - CADERA[0] + hombro[0], cad[1] - CADERA[1] + hombro[1])
    m = (X0 + mano[0], SUELO - mano[1])
    k = (X0 + codo[0], SUELO - codo[1]) if codo else _codo(hombro, m, BRAZO, ANTEBRAZO, abajo=False)
    o2 = (hombro[0] - 17, hombro[1] - 20)
    brazo = G.Lienzo()
    G._brazos(brazo, p, manga, [tuple((q[0] - o2[0], q[1] - o2[1]) for q in (hombro, k, m))])
    _lienzo_en(big, brazo, *o2)
    return big


def derrumbe(nombre):
    p = G.REPARTO[nombre]
    manga = p["piel"] if (p.get("camiseta") or p.get("polo")) else p["ropa"]
    caras = ("cansado", "cansado", "dolor", "dolor", "cansado", "cansado")
    fila = [cuadro(p, manga, pose, cara) for pose, cara in zip(POSES, caras)]
    hoja = pygame.Surface((ANCHO * len(fila), 124), pygame.SRCALPHA)
    for i, s in enumerate(fila):
        hoja.blit(s, (i * ANCHO, 0))
        hoja.blit(pygame.transform.flip(s, True, False), (i * ANCHO, 62))
    return hoja


def main():
    pygame.init()
    for n in sys.argv[1:] or ("chais", "crackpi"):
        pygame.image.save(derrumbe(n), os.path.join(G.SALIDA, n + "_derrumbe.png"))
    print("ok")


if __name__ == "__main__":
    main()
