"""Genera monstruos, Manchas y la mano de primera persona (assets/criaturas) y árboles (assets/decoracion).

Uso:  python tools/generar_criaturas.py
Filas: frente, izquierda, espalda, derecha. Monstruos: 2 cuadros; Manchas y el capibara: quieto + 2 pasos.
"""
import math
import os

import numpy as np
import pygame

import generar_personajes as G

SALIDA = os.path.join(G.RAIZ, "assets", "criaturas")
VISTAS = G.VISTAS
PAL = dict(cuerpo=(37, 211, 102), oscuro=(18, 140, 70), raya=(14, 70, 36), boca=(110, 16, 30),
           tigre=(240, 140, 40), raya_t=(30, 22, 22), pecho=(250, 240, 220), tel=(44, 48, 58),
           pantalla=(225, 245, 228), dorso=(160, 164, 174), check=(52, 183, 241))


def lienzo(w, h, pad=2):
    G.DW, G.DH, G.PAD = w, h, pad
    G.W, G.H = w + 2 * pad, h + 2 * pad
    G.YY, G.XX = np.mgrid[0:G.H, 0:G.W].astype(float)
    G.XX += 0.5 - pad
    G.YY += 0.5 - pad
    return G.Lienzo()


def bola(lz, m, c, cx, cy, rx, ry):
    lz.pintar(m, c, ("esfera", cx, cy, rx, ry), borde=False)
    t = G.tonos(c)
    lz.rgb[m & (lz.rgb == t[0]).all(-1)] = t[1]


CHECK = ("......#", ".....##", "#...##.", "##.##..", ".###...", "..#....")


def checks(lz, x0, y0):
    for ox in (0, 6):
        for j, fila in enumerate(CHECK):
            for i, ch in enumerate(fila):
                if ch == "#":
                    lz.px(x0 + ox + i, y0 + j, PAL["check"])


def raya(lz, pts, color, mascara=None):
    for x, y in pts:
        if mascara is None or mascara[int(y) + G.PAD, int(x) + G.PAD]:
            lz.px(x, y, color)


def gruesa(lz, x0, y0, x1, y1, color, mascara=None):
    raya(lz, G.trazo(x0, y0, x1, y1), color, mascara)
    raya(lz, G.trazo(x0, y0 + 1, x1, y1 + 1), color, mascara)


def ojo(lz, cx, cy, lado, piel):
    """Ojo bravo: lado=+1 si el ceño baja hacia la derecha (ojo izquierdo de la cara)."""
    m = G.elipse(cx, cy, 3.3, 3.5)
    lz.rgb[m] = (250, 250, 248)
    lz.a |= m
    lz.rgb[m & G.vecinos(~m)] = G.OUT
    corte = m & (G.YY < cy - 0.8 + lado * (G.XX - cx) * 0.55)
    lz.rgb[corte] = G.tonos(piel)[1]
    pu = G.elipse(cx + lado * 0.9, cy + 0.8, 1.5, 2.1) & m & ~corte
    lz.rgb[pu] = G.OJO
    lz.px(cx + lado * 0.9 - 0.4, cy, (255, 255, 255))
    for x in range(int(cx - 3.5), int(cx + 4)):
        y = cy - 1.6 + lado * (x - cx) * 0.55
        lz.px(x, y, G.OUT)
        lz.px(x, y - 1, G.OUT)


def boca(lz, x0, x1, y, alto):
    y = int(y)
    m = G.caja(x0, y, x1, y + alto - 0.01, 1)
    lz.pintar(m, PAL["boca"], borde=False)
    lz.rgb[G.vecinos(m) & ~m] = G.OUT
    lz.a |= G.vecinos(m)
    for i, x in enumerate(range(int(x0) + 1, int(x1))):
        lz.px(x, y, (250, 250, 246))
        lz.px(x, y + alto - 1, (250, 250, 246))
        if i % 2 == 0:
            lz.px(x, y + 1, (250, 250, 246))
        elif alto > 3:
            lz.px(x, y + alto - 2, (250, 250, 246))


def patas(lz, xs, y0, y1, color, f, lado=False):
    sube = (0, 2) if f else (2, 0)
    for i, x in enumerate(xs):
        s = sube[i % 2]
        dx = (1.5 if (i % 2) == f else -1.5) if lado else 0
        lz.pintar(G.caja(x - 2.6 + dx, y0, x + 2.6 + dx, y1 - s, 1.4), color, ("cil", x - 1 + dx, 3))


# ---------------------------------------------------------------- monstruo del audio
def audio(v, f):
    c = PAL["cuerpo"]
    lz = lienzo(46, 44)
    bob = f
    if v == "lado":
        patas(lz, (17, 28), 30, 43, PAL["oscuro"], f, lado=True)
        for cx, cy, r in ((31, 24 + bob, 10), (20, 19 + bob, 13), (14, 28 + bob, 9)):
            bola(lz, G.elipse(cx, cy, r, r * 0.95), c, cx - 3, cy - 4, r, r)
        cuerpo = lz.a.copy()
        for x0 in (22, 29, 36):
            gruesa(lz, x0, 22 + bob, x0 + 3, 32 + bob, PAL["raya"], cuerpo)
        lz.pintar(G.poligono([(36, 30 + bob), (44, 36 + bob), (34, 34 + bob)]), c, borde=False)
        ojo(lz, 13, 15 + bob, 1, c)
        boca(lz, 6, 16, 24 + bob, 4)
        return lz
    patas(lz, (16, 30), 35, 43, PAL["oscuro"], f)
    for cx, cy, r in ((11, 24 + bob, 9.5), (35, 24 + bob, 9.5), (23, 28 + bob, 11), (23, 15 + bob, 12)):
        bola(lz, G.elipse(cx, cy, r, r * 0.95), c, cx - 3, cy - 4, r, r)
    cuerpo = lz.a.copy()
    cola = (4, 33 + bob), (-1, 40 + bob), (10, 35 + bob)
    if v == "espalda":
        cola = tuple((46 - x, y) for x, y in cola)
    lz.pintar(G.poligono(cola), c, borde=False)
    arriba = G.elipse(23, 15 + bob, 12, 11.4)
    lz.rgb[arriba & G.vecinos(~arriba) & (G.YY > 18 + bob) & cuerpo] = G.tonos(c)[0]
    for x0 in (8, 15, 26, 33):
        gruesa(lz, x0, 25 + bob, x0 + 3, 36 + bob, PAL["raya"], cuerpo & ~arriba if v == "frente" else cuerpo)
    if v == "espalda":
        checks(lz, 16, 12 + bob)
        return lz
    ojo(lz, 17, 14 + bob, 1, c)
    ojo(lz, 29, 14 + bob, -1, c)
    boca(lz, 15, 31, 23 + bob, 5)
    return lz


# ---------------------------------------------------------------- captura de pantalla
def captura(v, f):
    lz = lienzo(36, 52)
    bob = f
    patas(lz, (12, 24), 44, 52, PAL["tel"], f, lado=v == "lado")
    if v == "lado":
        lz.pintar(G.caja(6, 2 + bob, 26, 45 + bob, 4), PAL["tel"], ("cil", 12, 12))
        lz.pintar(G.caja(22, 4 + bob, 28, 43 + bob, 2.5), PAL["dorso"], ("cil", 25, 3))
        lz.pintar(G.caja(8.5, 7 + bob, 22.5, 37 + bob), PAL["pantalla"], borde=False)
        lz.pintar(G.caja(8.5, 7 + bob, 22.5, 11 + bob), PAL["cuerpo"], borde=False)
        for i in range(3):
            lz.pintar(G.caja(10 if i % 2 else 13, 13 + i * 4 + bob, 18 if i % 2 else 21, 15 + i * 4 + bob),
                      (255, 255, 255) if i % 2 else (196, 240, 176), borde=False)
        for y in (14, 19):
            lz.px(28, y + bob, G.OUT)
            lz.px(28, y + 1 + bob, G.OUT)
        ojo(lz, 13, 28 + bob, 1, PAL["pantalla"])
        boca(lz, 9, 17, 33 + bob, 4)
        return lz
    if v == "espalda":
        lz.pintar(G.caja(3, 2 + bob, 33, 45 + bob, 5), PAL["dorso"], ("cil", 14, 16))
        lz.pintar(G.caja(6, 5 + bob, 17, 16 + bob, 3), PAL["tel"], borde=False)
        for cx, cy in ((9.5, 8.5), (13.5, 8.5), (9.5, 12.5)):
            lz.pintar(G.elipse(cx, cy + bob, 1.9, 1.9), (20, 20, 26), borde=False)
            lz.px(cx - 1, cy - 1 + bob, (200, 210, 230))
        lz.pintar(G.elipse(18, 28 + bob, 3.5, 3.5), G.tonos(PAL["dorso"])[1], borde=False)
        return lz
    lz.pintar(G.caja(3, 2 + bob, 33, 45 + bob, 5), PAL["tel"], ("cil", 14, 16))
    lz.pintar(G.caja(6, 7 + bob, 30, 39 + bob), PAL["pantalla"], borde=False)
    lz.pintar(G.caja(6, 7 + bob, 30, 11 + bob), PAL["cuerpo"], borde=False)
    for i, (x0, x1) in enumerate(((8, 22), (14, 28), (8, 20))):
        lz.pintar(G.caja(x0, 13 + i * 4 + bob, x1, 15 + i * 4 + bob, 0.8),
                  (255, 255, 255) if i % 2 == 0 else (196, 240, 176), borde=False)
    for x in range(4, 33):
        lz.px(x, 2 + bob, (230, 50, 50))
    ojo(lz, 12, 28 + bob, 1, PAL["pantalla"])
    ojo(lz, 24, 28 + bob, -1, PAL["pantalla"])
    boca(lz, 12, 24, 33 + bob, 4)
    return lz


# ---------------------------------------------------------------- nota de voz
def nota_voz(v, f):
    c = PAL["cuerpo"]
    lz = lienzo(50, 42)
    bob = f
    alturas = (3, 6, 9, 5, 10, 7, 4, 8, 5) if f else (5, 9, 4, 8, 6, 10, 5, 3, 7)
    if v == "lado":
        patas(lz, (19, 30), 33, 42, PAL["oscuro"], f, lado=True)
        lz.pintar(G.caja(11, 5 + bob, 39, 31 + bob, 10), c, ("cil", 20, 14))
        lz.pintar(G.poligono([(33, 28 + bob), (41, 36 + bob), (28, 30 + bob)]), c, borde=False)
        lz.pintar(G.caja(11, 13 + bob, 15, 27 + bob, 2), G.tonos(c)[1], borde=False)
        for i, h in enumerate(alturas[:5]):
            raya(lz, G.trazo(12 + i * 2, 21 - h // 2 + bob, 12 + i * 2, 21 + h // 2 + bob), PAL["raya"])
        ojo(lz, 15, 11 + bob, 1, c)
        return lz
    patas(lz, (17, 33), 33, 42, PAL["oscuro"], f)
    lz.pintar(G.caja(2, 5 + bob, 48, 31 + bob, 12), c, ("cil", 20, 24))
    cola = [(8, 28 + bob), (2, 37 + bob), (15, 30 + bob)]
    if v == "espalda":
        cola = [(50 - x, y) for x, y in cola]
    lz.pintar(G.poligono(cola), c, borde=False)
    if v == "espalda":
        checks(lz, 19, 14 + bob)
        return lz
    lz.pintar(G.elipse(10, 18 + bob, 5.5, 5.5), (250, 250, 248))
    lz.pintar(G.poligono([(8, 15 + bob), (8, 21 + bob), (13, 18 + bob)]), PAL["oscuro"], borde=False)
    for i, h in enumerate(alturas):
        x = 20 + i * 2.6
        raya(lz, G.trazo(x, 22 - h // 2 + bob, x, 22 + h // 2 + bob), PAL["raya"])
    ojo(lz, 24, 11 + bob, 1, c)
    ojo(lz, 38, 11 + bob, -1, c)
    return lz


# ---------------------------------------------------------------- tigre
def ojo_tigre(lz, cx, cy, lado):
    m = G.elipse(cx, cy, 3.4, 3)
    lz.rgb[m] = PAL["cuerpo"]
    lz.a |= m
    lz.rgb[m & G.vecinos(~m)] = G.OUT
    for y in range(int(cy - 2), int(cy + 3)):
        lz.px(cx, y, G.OUT)
    lz.px(cx - 1, cy - 1, (255, 255, 255))
    for x in range(int(cx - 4), int(cx + 4)):
        lz.px(x, cy - 3 + lado * (x - cx) * 0.4, G.OUT)


def tigre(v, f):
    c, r, b = PAL["tigre"], PAL["raya_t"], PAL["pecho"]
    lz = lienzo(84, 60)
    if v == "lado":
        pasos = (3, 0, 3, 0) if f else (0, 3, 0, 3)
        for (x, s), k in zip(zip((52, 60, 24, 32), pasos), (0.8, 1, 0.8, 1)):
            col = tuple(int(t * k) for t in c)
            lz.pintar(G.caja(x - 3.4, 38, x + 3.4, 57 - s, 2), col, ("cil", x - 1, 4))
            lz.pintar(G.caja(x - 4, 53 - s, x + 4.6, 57.5 - s, 2), b if k == 1 else G.tonos(b)[1], borde=False)
        lz.pintar(G.poligono([(70, 32), (80, 20), (83, 8), (80, 7), (76, 19), (66, 28)]), c, ("cil", 76, 5))
        bola(lz, G.elipse(46, 33, 27, 13), c, 40, 26, 27, 13)
        cuerpo = lz.a.copy()
        for x0 in range(28, 70, 8):
            gruesa(lz, x0, 22, x0 + 4, 34, r, cuerpo)
        lz.pintar(G.elipse(44, 41, 18, 5), b, borde=False)
        for cx, cy in ((36, 38), (50, 39), (62, 36)):
            lz.pintar(G.elipse(cx, cy, 4.6, 4), PAL["cuerpo"], ("esfera", cx - 1, cy - 1, 4.6, 4))
            for wx in (-2, 0, 2):
                raya(lz, G.trazo(cx + wx, cy - 1.5, cx + wx, cy + 1), (255, 255, 255))
        lz.pintar(G.poligono([(10, 10), (12, 0), (18, 7)]), c, ("cil", 12, 4))
        lz.pintar(G.poligono([(22, 8), (27, 0), (29, 10)]), c, ("cil", 26, 4))
        bola(lz, G.elipse(18, 20, 14, 13), c, 14, 15, 14, 13)
        lz.pintar(G.elipse(10, 25, 8, 5.5), b, ("esfera", 8, 23, 8, 5.5))
        for x0, y0 in ((18, 8), (22, 9), (26, 12)):
            gruesa(lz, x0, y0, x0 + 2, y0 + 5, r)
        lz.pintar(G.elipse(4, 22, 2, 1.6), (40, 24, 24), borde=False)
        boca(lz, 3, 14, 26, 4)
        ojo_tigre(lz, 13, 16, 1)
        return lz
    if v == "espalda":
        lz.pintar(G.poligono([(29, 12), (30, 1), (37, 8)]), c, ("cil", 31, 4))
        lz.pintar(G.poligono([(47, 8), (54, 1), (55, 12)]), c, ("cil", 53, 4))
        bola(lz, G.elipse(42, 15, 13, 12), c, 38, 10, 13, 12)
        cabeza = G.elipse(42, 15, 13, 12)
        for x0, y0, x1, y1 in ((36, 5, 37, 12), (42, 4, 42, 12), (48, 5, 47, 12)):
            gruesa(lz, x0, y0, x1, y1, r, cabeza)
        for x, s in zip((31, 53), (0, 3) if f else (3, 0)):
            lz.pintar(G.caja(x - 4.6, 38, x + 4.6, 57 - s, 2), c, ("cil", x - 1, 5))
            lz.pintar(G.caja(x - 5, 53 - s, x + 5, 57.5 - s, 2), b, borde=False)
        bola(lz, G.elipse(42, 36, 19, 14), c, 38, 30, 19, 14)
        cuerpo = G.elipse(42, 36, 19, 14)
        lz.rgb[cuerpo & G.vecinos(~cuerpo) & (G.YY < 30)] = G.tonos(c)[0]
        for x0 in (28, 35, 49, 56):
            gruesa(lz, x0, 25, x0 + (2 if x0 < 42 else -2), 44, r, cuerpo)
        lz.pintar(G.poligono([(40, 30), (44, 30), (47, 14), (52, 6), (55, 8), (50, 15), (46, 32)]), c,
                  ("cil", 47, 4))
        for x0, y0 in ((46, 18), (48, 13), (51, 9)):
            raya(lz, G.trazo(x0, y0, x0 + 2, y0), r)
        return lz
    for x, s in zip((32, 52), (0, 3) if f else (3, 0)):
        lz.pintar(G.caja(x - 4.6, 36, x + 4.6, 57 - s, 2), c, ("cil", x - 1, 5))
        lz.pintar(G.caja(x - 5.4, 53 - s, x + 5.4, 57.5 - s, 2), b, borde=False)
    bola(lz, G.elipse(42, 38, 20, 12), c, 38, 32, 20, 12)
    lz.pintar(G.elipse(42, 41, 9, 8), b, borde=False)
    lz.pintar(G.poligono([(27, 12), (28, 0), (36, 7)]), c, ("cil", 30, 4))
    lz.pintar(G.poligono([(48, 7), (56, 0), (57, 12)]), c, ("cil", 54, 4))
    bola(lz, G.elipse(42, 20, 16, 14), c, 38, 15, 16, 14)
    cara = G.elipse(42, 20, 16, 14)
    for x0, y0, x1, y1 in ((38, 7, 39, 12), (42, 6, 42, 11), (46, 7, 45, 12), (27, 18, 32, 19), (27, 22, 32, 22),
                           (57, 18, 52, 19), (57, 22, 52, 22)):
        gruesa(lz, x0, y0, x1, y1, r, cara)
    lz.pintar(G.elipse(42, 27, 9, 6), b, ("esfera", 40, 25, 9, 6))
    lz.pintar(G.elipse(42, 23.5, 2.6, 1.8), (40, 24, 24), borde=False)
    boca(lz, 35, 49, 28, 4)
    ojo_tigre(lz, 35, 17, 1)
    ojo_tigre(lz, 49, 17, -1)
    return lz


# ---------------------------------------------------------------- Manchas
BLANCO, NEGRO, LENGUA = (246, 244, 238), (40, 38, 44), (236, 120, 130)


def blanco(lz, m, forma, c=BLANCO):
    """Pelaje blanco: sombras gris azuladas suaves y línea interior gris."""
    lz.pintar(m, c, forma, borde=False)
    t = G.tonos(c)
    for i, nuevo in ((0, (188, 190, 206)), (1, (216, 218, 230))):
        lz.rgb[m & (lz.rgb == t[i]).all(-1)] = nuevo
    lz.rgb[m & G.vecinos(~m)] = (100, 98, 112)


def manchas(v, f):
    """Perrito blanco con manchas negras; f = 0 quieto, 1 y 2 pasos."""
    lz = lienzo(30, 24)
    paso = (0, 1, -1)[f]
    cola = (0, 1.5, -1.5)[f]
    if v == "lado":                                       # mira a la izquierda
        for x, s in ((10, paso), (13, -paso), (20, -paso), (23, paso)):
            blanco(lz, G.caja(x - 1.3 + s * 0.8, 16, x + 1.3 + s * 0.8, 22.5 - abs(s), 0.8), ("cil", x - 0.5, 2),
                   BLANCO if x in (10, 20) else (214, 214, 222))
        blanco(lz, G.poligono([(24, 12), (29 + cola, 5), (28 + cola, 4), (23, 10)]), ("cil", 26, 2))
        blanco(lz, G.elipse(17, 13.5, 8.5, 5), ("esfera", 15, 11, 8.5, 5))
        cuerpo = G.elipse(17, 13.5, 8.5, 5)
        lz.rgb[cuerpo & G.elipse(19, 11.5, 3.2, 2.4)] = NEGRO
        lz.rgb[cuerpo & G.elipse(13.5, 15.5, 2, 1.6)] = NEGRO
        blanco(lz, G.elipse(7, 8, 5.2, 4.8), ("esfera", 6, 6, 5.2, 4.8))
        blanco(lz, G.elipse(2.5, 10, 3, 2.2), ("esfera", 2, 9, 3, 2.2))
        lz.pintar(G.elipse(9.5, 7.5, 2.2, 3.4), NEGRO, ("cil", 9, 2))
        lz.px(0, 9, NEGRO)
        lz.px(5, 7, G.OJO)
        lz.px(5, 8, G.OJO)
        lz.px(3, 12, LENGUA)
        return lz
    blanco(lz, G.elipse(15, 15, 6.5, 5.5), ("esfera", 14, 13, 6.5, 5.5))
    for x, s in ((11.5, paso), (18.5, -paso)):
        blanco(lz, G.caja(x - 1.5, 17, x + 1.5, 22.5 - max(0, s), 0.8), ("cil", x - 0.5, 2))
    if v == "espalda":
        cuerpo = G.elipse(15, 15, 6.5, 5.5)
        lz.rgb[cuerpo & G.elipse(13, 14, 2.6, 2)] = NEGRO
        blanco(lz, G.elipse(15, 7.5, 5, 4.5), ("esfera", 14, 6, 5, 4.5))
        lz.pintar(G.elipse(19.5, 6.5, 2, 3.2), NEGRO, ("cil", 19, 2))
        blanco(lz, G.elipse(10.5, 6.5, 2, 3), ("cil", 10, 2))
        blanco(lz, G.poligono([(14, 13), (16, 13), (16 + cola, 6), (14.5 + cola, 6)]), ("cil", 15, 2))
        return lz
    blanco(lz, G.elipse(15, 8.5, 6, 5.5), ("esfera", 13.5, 6.5, 6, 5.5))
    lz.pintar(G.elipse(20.8, 7.5, 2.2, 3.6), NEGRO, ("cil", 20, 2))
    blanco(lz, G.elipse(9.2, 7.5, 2.2, 3.4), ("cil", 9, 2))
    lz.px(8, 9, NEGRO)
    lz.px(9, 10, NEGRO)
    cara = G.elipse(15, 8.5, 6, 5.5)
    lz.rgb[cara & G.elipse(17.5, 6.5, 2.2, 2)] = NEGRO
    for x in (12, 17):
        lz.px(x, 8, G.OJO)
        lz.px(x, 9, G.OJO)
    lz.px(17, 8, (230, 230, 240))
    lz.pintar(G.elipse(14.5, 11.5, 2.4, 1.6), G.tonos(BLANCO)[3], borde=False)
    lz.px(14, 10, NEGRO)
    lz.px(15, 10, NEGRO)
    lz.px(14, 12, LENGUA)
    return lz


# ---------------------------------------------------------------- capibara
PELO_C, HOCICO_C, OREJA_C = (186, 134, 86), (146, 102, 64), (120, 82, 52)


def capibara(v, f):
    """El capibara tranquilo del final; f = 0 quieto, 1 y 2 pasos."""
    lz = lienzo(34, 22)
    paso = (0, 1, -1)[f]
    if v == "lado":                                       # mira a la izquierda
        for x, s in ((11, paso), (14, -paso), (23, -paso), (26, paso)):
            lz.pintar(G.caja(x - 1.4 + s * 0.8, 15, x + 1.4 + s * 0.8, 20.5 - abs(s), 0.8),
                      PELO_C if x in (11, 23) else G.tonos(PELO_C)[1], ("cil", x - 0.5, 2))
        bola(lz, G.elipse(19.5, 11.5, 11, 6.2), PELO_C, 17, 9, 11, 6.2)
        bola(lz, G.caja(1.5, 4, 13, 13, 3.2), PELO_C, 6, 6, 7, 6)
        lz.pintar(G.caja(1.5, 8, 6, 13, 1.6), HOCICO_C, ("esfera", 3, 9, 3, 3), borde=False)
        lz.pintar(G.elipse(11, 3.6, 1.8, 1.6), OREJA_C, ("esfera", 10.5, 3, 1.8, 1.6))
        lz.px(2, 9, G.OUT)
        for x in (6, 7, 8):
            lz.px(x, 6, G.OUT)
        lz.px(7, 7, G.OJO)
        lz.px(8, 7, G.OJO)
        for x in (3, 4, 5):
            lz.px(x, 12, G.tonos(HOCICO_C)[0])
        return lz
    for x, s in ((12.5, paso), (21.5, -paso)):
        lz.pintar(G.caja(x - 1.8, 15, x + 1.8, 20.5 - max(0, s), 0.8), PELO_C, ("cil", x - 0.5, 2))
    bola(lz, G.elipse(17, 12.5, 9, 6.5), PELO_C, 15, 10, 9, 6.5)
    if v == "espalda":
        bola(lz, G.elipse(17, 6.5, 6, 4.8), PELO_C, 16, 5, 6, 4.8)
        for x in (11.5, 22.5):
            lz.pintar(G.elipse(x, 3, 1.8, 1.6), OREJA_C, ("esfera", x, 2.5, 1.8, 1.6))
        return lz
    bola(lz, G.caja(10, 2.5, 24, 15, 4.2), PELO_C, 15.5, 5, 8, 7)
    for x in (10.5, 23.5):
        lz.pintar(G.elipse(x, 3, 1.8, 1.6), OREJA_C, ("esfera", x, 2.5, 1.8, 1.6))
    lz.pintar(G.caja(12.5, 9, 21.5, 15, 3), HOCICO_C, ("esfera", 16, 10, 5, 4), borde=False)
    for x0 in (12, 20):
        for x in (x0, x0 + 1, x0 + 2):
            lz.px(x, 6, G.OUT)
        lz.px(x0 + 1, 7, G.OJO)
        lz.px(x0 + 2 if x0 == 12 else x0, 7, G.OJO)
    for x in (15, 18):
        lz.px(x, 11, G.OUT)
    for x in (15, 16, 17, 18):
        lz.px(x, 13, G.tonos(HOCICO_C)[0])
    return lz


# ---------------------------------------------------------------- la Burrita del final
B_BLANCO, B_GUINDA, B_ORO = (238, 238, 232), (128, 24, 40), (226, 180, 52)
B_VIDRIO, B_BRILLO = (124, 168, 208), (214, 236, 250)
B_VENTANAS = [3 + i * 9.8 for i in range(6)]


def vidrio(lz, m, x0, x1, y0, y1):
    lz.pintar(m, B_VIDRIO)
    t = G.tonos(B_VIDRIO)
    for x in range(int(x0) + 1, int(x1)):
        lz.px(x, y0 + 1, t[3])
    for d in (0, 1):
        for x, y in G.trazo(x0 + 1.5 + d, y1 - 1.5, x0 + 4.5 + d, y0 + 1.5):
            if m[int(y) + G.PAD, int(x) + G.PAD]:
                lz.px(x, y, B_BRILLO)


def burrita(f):
    """Bus de la UNI de costado (mira a la derecha); f = giro de las ruedas."""
    lz = lienzo(80, 25)
    cuerpo = G.poligono([(1, 3), (72, 3), (78.5, 11.5), (78.5, 20.5), (1, 20.5)])
    lz.pintar(cuerpo, B_BLANCO)
    lz.pintar(G.caja(2, 3, 72, 4) & cuerpo, G.tonos(B_BLANCO)[3], borde=False)
    lz.pintar(G.caja(34, 0.4, 50, 3, 0.6), (200, 202, 208))
    for x in range(36, 49, 3):
        lz.px(x, 1, (150, 152, 158))
    for x in B_VENTANAS:
        vidrio(lz, G.caja(x, 5, x + 8, 13.6, 0.5), x, x + 8, 5, 13.6)
    lz.pintar(G.caja(63.5, 7.6, 71, 20, 0.4), (44, 44, 50))
    for xa, xb in ((64.2, 67), (67.6, 70.3)):
        vidrio(lz, G.caja(xa, 8.4, xb, 19.2), xa, xb, 8.4, 19.2)
    vidrio(lz, G.poligono([(71.8, 4.6), (73, 4.6), (77.8, 11), (77.8, 13.6), (71.8, 13.6)]), 71.8, 77.8, 4.6, 13.6)
    lz.pintar(G.caja(1, 14.2, 78.5, 15) & cuerpo, B_ORO, borde=False)
    lz.pintar(G.caja(1, 15, 78.5, 19.6) & cuerpo, B_GUINDA, borde=False)
    lz.pintar(G.caja(1, 19.6, 78.5, 20.5) & cuerpo, (62, 62, 68), borde=False)
    lz.pintar(G.caja(77, 16.2, 78.6, 18.2), (255, 246, 196), borde=False)
    lz.pintar(G.caja(1, 16, 2.4, 18.6), (205, 30, 34), borde=False)
    for cx in (15, 58):
        lz.rgb[G.elipse(cx, 21.2, 4.8, 4.8) & cuerpo] = (26, 24, 26)
        lz.pintar(G.elipse(cx, 21.5, 3.5, 3.5), (34, 30, 30))
        lz.pintar(G.elipse(cx, 21.5, 1.6, 1.6), (150, 152, 158), borde=False)
        for k in range(3):
            a = f * math.tau / 9 + k * math.tau / 3
            lz.px(cx + math.cos(a) * 2.6, 21.5 + math.sin(a) * 2.6, (120, 120, 128))
    return lz


# ---------------------------------------------------------------- mano de Chais en primera persona
def mano_fp():
    """Antebrazo con la manga celeste de Chais sosteniendo el paquete de planchas."""
    lz = lienzo(48, 40)
    manga, piel = (146, 198, 232), (242, 204, 178)
    lz.pintar(G.poligono([(30, 41), (50, 41), (50, 30), (27, 19), (18, 29)]), manga, ("cil", 30, 14))
    lz.pintar(G.poligono([(17, 30), (27, 20), (30, 23), (20, 33)]), G.tonos(manga)[1], borde=False)
    for x, y in G.trazo(30, 40, 42, 28):
        lz.px(x, y, G.tonos(manga)[3])
    for k in range(3):
        o = 2 - k
        lz.pintar(G.poligono([(1 + o, 7 + o), (25 + o, 1 + o), (30 + o, 15 + o), (6 + o, 21 + o)]),
                  (250, 250, 246) if k == 2 else (214, 214, 222))
    for i in range(4):
        raya(lz, G.trazo(8 + i * 0.6, 10 + i * 2.6, 24 + i * 0.6, 6 + i * 2.6), (150, 150, 166))
    lz.pintar(G.caja(4, 6, 8, 9, 0.5), G.GUINDA, borde=False)
    for m, (cx, cy, rx, ry) in ((G.elipse(17, 22, 6.5, 6), (15, 19, 6.5, 6)), (G.elipse(23, 15, 3, 2.4), (22, 14, 3, 2.4))):
        bola(lz, m, piel, cx, cy, rx, ry)
        lz.rgb[m & G.vecinos(~m)] = G.tonos(piel)[0]
    return lz


# ---------------------------------------------------------------- árboles y palmera (decoración)
def copa(lz, bolas, c):
    union = np.zeros((G.H, G.W), bool)
    for cx, cy, r in bolas:
        union |= G.elipse(cx, cy, r, r * 0.92)
    lz.pintar(union, c, ("esfera", 11, 7, 14, 13), borde=False)
    t = G.tonos(c)
    for cx, cy, r in bolas:
        m = G.elipse(cx, cy, r, r * 0.92)
        abajo = np.zeros_like(m)
        abajo[:-1] = ~m[1:]
        lz.rgb[m & abajo & union & (G.YY > cy)] = t[0]
        lz.rgb[G.elipse(cx - r * 0.35, cy - r * 0.4, r * 0.32, r * 0.22) & union] = t[3]


def arbol(variante):
    """0 = copa redonda en racimos; 1 = pino de tres pisos; 2 = ficus de copa ancha; 3 = jacarandá lila."""
    if variante == 2:
        lz = lienzo(36, 34, 1)
        lz.pintar(G.caja(16, 18, 20, 34, 1), (110, 80, 56), ("cil", 17, 3))
        lz.pintar(G.caja(14, 31.5, 22, 34, 1), (110, 80, 56), ("cil", 17, 4))
        copa(lz, ((18, 12, 10), (8, 15, 7), (28, 15, 7), (12, 7, 6.5), (24, 7, 6.5), (18, 18, 7)), (58, 138, 78))
        return lz
    if variante == 3:
        lz = lienzo(30, 38, 1)
        tronco = (104, 78, 66)
        lz.pintar(G.caja(13, 22, 17, 38, 1), tronco, ("cil", 14, 3))
        for x, y in G.trazo(15, 26, 8, 18):
            lz.px(x, y, tronco)
        copa(lz, ((15, 12, 9.5), (7, 16, 6), (23, 16, 6), (10, 7, 5.5), (20, 7, 5.5), (15, 18, 6)), (172, 132, 214))
        for i in range(14):
            lz.px(4 + (i * 7) % 22, 5 + (i * 5) % 15, (236, 214, 250))
        return lz
    lz = lienzo(28, 36, 1)
    tronco = (122, 86, 58)
    lz.pintar(G.caja(12, 20, 16, 36, 1), tronco, ("cil", 13, 3))
    lz.pintar(G.caja(10.5, 33.5, 17.5, 36, 1), tronco, ("cil", 13, 4))
    if variante:
        for y0, y1, ancho in ((16, 30, 13), (8, 22, 10.5), (0, 14, 7.5)):
            lz.pintar(G.poligono([(14, y0), (14 + ancho, y1), (14 - ancho, y1)]), (70, 150, 92), ("cil", 11, ancho),
                      borde="abajo")
        return lz
    copa(lz, ((14, 13, 10.5), (6.5, 17, 6.2), (21.5, 17, 6.2), (9.5, 8, 6), (18.5, 8, 6), (14, 20, 6.5)), (92, 170, 84))
    return lz


def arbusto(flores=False):
    lz = lienzo(24, 13, 1)
    copa(lz, ((12, 7.5, 5.5), (6, 8.5, 4.2), (18, 8.5, 4.2), (9, 5, 3.8), (15, 5, 3.8)),
         (76, 150, 70) if not flores else (70, 140, 66))
    if flores:
        for i, c in enumerate(((236, 80, 96), (250, 210, 70), (250, 250, 245), (236, 120, 190)) * 3):
            x, y = 4 + (i * 7) % 16, 3 + (i * 3) % 8
            lz.px(x, y, c)
            lz.px(x + 1, y, G.tonos(c)[1])
    return lz


def palmera():
    lz = lienzo(30, 42, 1)
    tronco = (150, 112, 72)
    for i in range(14):
        y = 41 - i * 2.4
        x = 15 + math.sin(i / 13 * 1.2) * 2
        lz.pintar(G.caja(x - 1.6, y - 2.6, x + 1.6, y), tronco, ("cil", x - 0.6, 2))
        lz.px(x - 1, y - 2.4, G.tonos(tronco)[0])
    cx, cy = 16.6, 8
    for ang, largo in ((-170, 13), (-130, 12), (-90, 9), (-50, 12), (-10, 13), (30, 11), (150, 11)):
        a = math.radians(ang)
        tx, ty = cx + math.cos(a) * largo, cy + math.sin(a) * largo * 0.55 + 5
        mx, my = cx + math.cos(a) * largo * 0.5, cy + math.sin(a) * largo * 0.3 - 1.5
        nx, ny = -math.sin(a) * 1.8, math.cos(a) * 1.8
        lz.pintar(G.poligono([(cx, cy), (mx + nx, my + ny), (tx, ty), (mx - nx, my - ny)]), (82, 160, 78),
                  ("esfera", cx - 3, cy - 4, 14, 9), borde="abajo")
    lz.pintar(G.elipse(cx, cy + 1, 2.2, 1.8), (110, 84, 50), borde=False)
    return lz


# ---------------------------------------------------------------- minijefes del modo SUSTI
def flecha_reenvio(lz, x, y):
    """La flechita curva de «Reenviado»."""
    for px, py in ((0, 3), (1, 2), (2, 1), (3, 1), (4, 1), (5, 1), (6, 2), (6, 3), (6, 4)):
        lz.px(x + px, y + py, (250, 250, 248))
    for px, py in ((4, 0), (5, 0), (7, 0), (8, 1), (7, 2), (4, 2)):
        lz.px(x + px + 1, y + py - 1 + (py > 0), (250, 250, 248))


def eslabon(v, f, cabeza=False):
    """Un globo de audio reenviado de la Cadena; la cabeza es más grande y tiene cara."""
    c = PAL["cuerpo"]
    w, h = (44, 38) if cabeza else (34, 30)
    lz = lienzo(w, h)
    bob = f
    ancho = w - 4 if v != "lado" else w * 0.55
    x0 = (w - ancho) / 2
    lz.pintar(G.caja(x0, 3 + bob, x0 + ancho, h - 7 + bob, 8 if cabeza else 6), c, ("cil", w / 2 - 3, ancho / 2))
    lz.pintar(G.poligono([(x0 + 4, h - 9 + bob), (x0 - 1, h - 1 + bob), (x0 + 11, h - 8 + bob)]), c, borde=False)
    if v == "espalda":
        checks(lz, w / 2 - 6, h / 2 - 5 + bob)
        return lz
    flecha_reenvio(lz, x0 + 3, 5 + bob)
    alturas = (3, 6, 4, 7, 5, 8, 4) if f else (5, 3, 7, 4, 8, 4, 6)
    if cabeza:
        ojo(lz, w / 2 - 6, 15 + bob, 1, c)
        if v != "lado":
            ojo(lz, w / 2 + 6, 15 + bob, -1, c)
        boca(lz, w / 2 - 7, w / 2 + 7, 22 + bob, 5)
        return lz
    if v == "lado":
        for i, a in enumerate(alturas[:4]):
            raya(lz, G.trazo(x0 + 3 + i * 2.4, 16 - a // 2 + bob, x0 + 3 + i * 2.4, 16 + a // 2 + bob), PAL["raya"])
        return lz
    lz.pintar(G.elipse(x0 + 7, 16 + bob, 4.2, 4.2), (250, 250, 248))
    lz.pintar(G.poligono([(x0 + 5.5, 13.5 + bob), (x0 + 5.5, 18.5 + bob), (x0 + 9.5, 16 + bob)]), PAL["oscuro"],
              borde=False)
    for i, a in enumerate(alturas):
        x = x0 + 14 + i * 2.3
        raya(lz, G.trazo(x, 16 - a // 2 + bob, x, 16 + a // 2 + bob), PAL["raya"])
    return lz


def megafono(v, f):
    rojo, blanco, boca_c = (206, 44, 52), (238, 236, 230), (36, 26, 34)
    lz = lienzo(56, 60)
    bob = f
    patas(lz, (30, 38) if v == "lado" else (20, 36), 48, 60, (60, 60, 70), f, lado=v == "lado")
    if v == "lado":
        lz.pintar(G.caja(30, 34 + bob, 38, 50 + bob, 2), (60, 60, 70), ("cil", 33, 4))
        lz.pintar(G.poligono([(48, 20 + bob), (48, 32 + bob), (6, 46 + bob), (6, 6 + bob)]), rojo,
                  ("cil", 26, 24))
        lz.pintar(G.caja(46, 18 + bob, 54, 34 + bob, 3), (70, 70, 80), ("cil", 50, 4))
        lz.pintar(G.elipse(6, 26 + bob, 4, 20), blanco, ("esfera", 5, 22 + bob, 4, 20))
        for i in range(4):
            lz.px(18 + i * 7, 13 + bob + i * 2, G.tonos(rojo)[3])
        ojo(lz, 30, 23 + bob, 1, rojo)
        return lz
    if v == "espalda":
        lz.pintar(G.elipse(28, 26 + bob, 22, 21), G.tonos(rojo)[1], ("esfera", 24, 20 + bob, 22, 21))
        lz.pintar(G.elipse(28, 26 + bob, 9, 9), (70, 70, 80), ("esfera", 26, 24 + bob, 9, 9))
        lz.pintar(G.caja(24, 36 + bob, 32, 50 + bob, 2), (60, 60, 70), ("cil", 27, 4))
        return lz
    lz.pintar(G.caja(24, 36 + bob, 32, 50 + bob, 2), (60, 60, 70), ("cil", 27, 4))
    lz.pintar(G.elipse(28, 25 + bob, 24, 23), rojo, ("esfera", 23, 18 + bob, 24, 23))
    lz.pintar(G.elipse(28, 25 + bob, 18.5, 17.5), blanco, ("esfera", 25, 21 + bob, 18, 17), borde=False)
    lz.pintar(G.elipse(28, 25 + bob, 13.5, 12.8), boca_c, borde=False)
    for cx, lado in ((22, 1), (34, -1)):
        m = G.elipse(cx, 22 + bob, 3.4, 3.2)
        lz.rgb[m] = (255, 214, 60)
        for x in range(int(cx - 3.5), int(cx + 4)):
            lz.px(x, 19.5 + bob + lado * (x - cx) * 0.6, boca_c)
            lz.px(x, 18.5 + bob + lado * (x - cx) * 0.6, boca_c)
        lz.px(cx + lado, 22 + bob, (120, 60, 20))
    for i, x in enumerate(range(21, 36)):
        lz.px(x, 31 + bob + (i % 2 if f else (i + 1) % 2), (250, 250, 246))
    for x in range(10, 47, 3):
        lz.px(x, 6 + bob + abs(x - 28) * 0.18, G.tonos(rojo)[3])
    return lz


CRIATURAS = {"audio": (audio, 2), "captura": (captura, 2), "voz": (nota_voz, 2), "tigre": (tigre, 2),
             "manchas": (manchas, 3), "capibara": (capibara, 3), "eslabon": (eslabon, 2),
             "cadena_cabeza": (lambda v, f: eslabon(v, f, True), 2), "megafono": (megafono, 2)}


def sprite(nombre, d, f):
    v = "lado" if d in ("izquierda", "derecha") else d
    s = CRIATURAS[nombre][0](v, f).superficie()
    return pygame.transform.flip(s, True, False) if d == "derecha" else s


def main():
    pygame.init()
    os.makedirs(SALIDA, exist_ok=True)
    for nombre, (_, n) in CRIATURAS.items():
        cuadros = [sprite(nombre, d, f) for d in VISTAS for f in range(n)]
        a = np.zeros(cuadros[0].get_size(), bool)
        for s in cuadros:
            a |= pygame.surfarray.array_alpha(s) > 0
        xs, ys = np.nonzero(a.any(1))[0], np.nonzero(a.any(0))[0]
        r = pygame.Rect(xs[0], ys[0], xs[-1] - xs[0] + 1, ys[-1] - ys[0] + 1)
        hoja = pygame.Surface((r.w * n, r.h * 4), pygame.SRCALPHA)
        for i, s in enumerate(cuadros):
            hoja.blit(s, ((i % n) * r.w, (i // n) * r.h), r)
        pygame.image.save(hoja, os.path.join(SALIDA, nombre + ".png"))
    pygame.image.save(mano_fp().superficie(), os.path.join(SALIDA, "mano_fp.png"))
    cuadros = [burrita(f).superficie() for f in range(3)]
    hoja = pygame.Surface((cuadros[0].get_width() * 3, cuadros[0].get_height()), pygame.SRCALPHA)
    for i, s in enumerate(cuadros):
        hoja.blit(s, (i * s.get_width(), 0))
    pygame.image.save(hoja, os.path.join(SALIDA, "burrita.png"))
    deco = os.path.join(G.RAIZ, "assets", "decoracion")
    os.makedirs(deco, exist_ok=True)
    piezas = [(f"arbol_{v}", lambda v=v: arbol(v)) for v in range(4)]
    piezas += [("palmera", palmera), ("arbusto", arbusto), ("flores", lambda: arbusto(True))]
    for nombre, hacer in piezas:
        pygame.image.save(hacer().superficie(), os.path.join(deco, nombre + ".png"))
    print(f"{len(CRIATURAS)} hojas, la mano y la decoración en assets/")


if __name__ == "__main__":
    main()
