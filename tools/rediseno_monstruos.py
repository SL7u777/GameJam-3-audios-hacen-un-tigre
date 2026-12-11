"""Diseño de los monstruos: audio, viral, nota de voz y Cadena (pixel art con el mismo generador que el juego).

Uso:  python tools/rediseno_monstruos.py <salida.png>   -> plantilla: antes vs ahora
      python tools/rediseno_monstruos.py --aplicar      -> escribe las hojas nuevas en assets/criaturas
Cada diseño es f(v, f) como en generar_criaturas.py (v: frente / lado / espalda; f: cuadro 0-1).
"""
import math
import os
import sys

import pygame

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generar_criaturas as GC  # noqa: E402
import generar_personajes as G  # noqa: E402

VERDE = ((37, 211, 102), (18, 140, 70))
DORADO = ((250, 196, 40), (196, 132, 20))
CARA = (16, 24, 22)
BRILLO = (200, 255, 120)
AURICULAR = (44, 44, 54)


def ojos_brillo(lz, cx, cy, lado, color=BRILLO):
    """Ojo rasgado que brilla dentro de la capucha (lado 1: ojo izquierdo)."""
    pts = [(cx - 3 * lado, cy - 1.6), (cx + 3 * lado, cy + 0.6), (cx - 2 * lado, cy + 2.2)]
    lz.pintar(G.poligono(pts), color, borde=False)


def dientes(lz, x0, x1, y, f=0):
    for x in range(int(x0), int(x1)):
        lz.px(x, y, (246, 246, 240))
        if (x + f) % 2 == 0:
            lz.px(x, y + 1, (246, 246, 240))


def ondas(lz, cx, cy, lado, color):
    """Arcos de sonido «)))» hacia un costado."""
    for r in (4.5, 7.5, 10.5):
        for a in range(-50, 51, 6):
            t = math.radians(a)
            lz.px(cx + lado * r * math.cos(t), cy + r * math.sin(t), color)


def _dobladillo(x0, x1, y_alto, y_bajo, n, f):
    pts = []
    for i in range(n + 1):
        x = x1 - (x1 - x0) * i / n
        pts.append((x, y_bajo if (i + f) % 2 == 0 else y_alto))
    return pts


class _Hecho:
    """Envuelve una superficie ya armada para que la plantilla la trate como un lienzo."""
    def __init__(self, s):
        self.s = s

    def superficie(self):
        return self.s


# ------------------------------------------------------------------ audio del rumor (capucha con audífonos)
def audio(v, f, pal=VERDE):
    c, osc = pal
    lz = GC.lienzo(46, 48)
    b = f
    if v == "lado":
        cuerpo = [(20, 0 + b), (30, 5 + b), (36, 15 + b), (38, 27 + b), (41, 41 + b)]
        cuerpo += _dobladillo(9, 41, 41 + b, 46, 6, f)
        cuerpo += [(9, 28 + b), (7, 19 + b), (11, 8 + b)]
        lz.pintar(G.poligono(cuerpo), c, ("cil", 20, 18))
        lz.pintar(G.elipse(12, 19 + b, 6, 9), osc, borde=False)
        lz.pintar(G.elipse(11, 19 + b, 4.5, 7.5), CARA, borde=False)
        ojos_brillo(lz, 11, 17 + b, 1)
        dientes(lz, 8, 15, 22 + b, f)
        GC.raya(lz, G.trazo(24, 3 + b, 24, 13 + b), AURICULAR)
        GC.raya(lz, G.trazo(25, 3 + b, 25, 13 + b), AURICULAR)
        lz.pintar(G.caja(20, 13 + b, 29, 25 + b, 3), AURICULAR, ("cil", 23, 4))
        lz.pintar(G.elipse(24.5, 19 + b, 2.6, 3.6), (240, 170, 40), borde=False)
        lz.pintar(G.elipse(8, 33 + b - f, 2.6, 2.4), osc)
        return lz
    cuerpo = [(23, 0 + b), (31, 5 + b), (36, 15 + b), (39, 27 + b), (42, 41 + b)]
    cuerpo += _dobladillo(4, 42, 41 + b, 46, 8, f)
    cuerpo += [(7, 27 + b), (10, 15 + b), (15, 5 + b)]
    lz.pintar(G.poligono(cuerpo), c, ("cil", 18, 18))
    for cx in (5, 41):                                            # garritas
        lz.pintar(G.elipse(cx, 33 + b + (f if cx < 20 else 1 - f), 2.8, 2.6), osc)
    band = [(23 + 14 * math.cos(math.radians(a)), 17 + b - 13 * math.sin(math.radians(a))) for a in range(20, 161, 4)]
    if v == "espalda":
        GC.checks(lz, 16, 24 + b)
    else:
        lz.pintar(G.elipse(23, 19 + b, 11.5, 10.5), osc, borde=False)
        lz.pintar(G.elipse(23, 19.5 + b, 9.5, 8.5), CARA, borde=False)
        ojos_brillo(lz, 19, 17 + b, 1)
        ojos_brillo(lz, 27, 17 + b, -1)
        dientes(lz, 17, 30, 22 + b, f)
        lz.pintar(G.elipse(23, 34 + b, 4.6, 4.6), (250, 250, 246))
        lz.pintar(G.poligono([(21.6, 31.6 + b), (21.6, 36.4 + b), (25.8, 34 + b)]), osc, borde=False)
    for x, y in band:
        lz.px(x, y, AURICULAR)
        lz.px(x, y + 1, AURICULAR)
    for x0 in (6, 35):
        lz.pintar(G.caja(x0, 13 + b, x0 + 6, 25 + b, 2.5), AURICULAR, ("cil", x0 + 2, 3))
        lz.pintar(G.elipse(x0 + 3, 19 + b, 1.8, 3.4), (240, 170, 40), borde=False)
    return lz


def audio_viral(v, f):
    lz = audio(v, f, DORADO)
    for x, y in ((3, 6), (42, 9), (1, 30), (44, 26)):            # destellos
        y += f * 2
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            lz.px(x + dx, y + dy, (255, 246, 170))
    return lz


# ------------------------------------------------------------------ nota de voz (modelo actual, azul, con ondas)
AZUL = dict(cuerpo=(70, 150, 240), oscuro=(32, 92, 186), raya=(18, 48, 112))


def voz(v, f):
    antes = dict(GC.PAL)
    GC.PAL.update(AZUL)
    try:
        cuerpo = GC.nota_voz(v, f).superficie()
    finally:
        GC.PAL.clear()
        GC.PAL.update(antes)
    ancho = cuerpo.get_width() + 24
    ondas_lz = GC.lienzo(ancho - 4, cuerpo.get_height() - 4)
    b = f
    if v != "espalda":
        ondas(ondas_lz, 12, 20 + b, -1, AZUL["oscuro"])
    if v != "lado":
        ondas(ondas_lz, ancho - 16, 20 + b, 1, AZUL["oscuro"])
    out = ondas_lz.superficie()
    out.blit(cuerpo, (12, 0))
    return _Hecho(out)


# ------------------------------------------------------------------ captura de pantalla (monitor con cables)
def captura(v, f):
    marco, pantalla, cable = (206, 210, 220), (18, 26, 38), (40, 40, 50)
    lz = GC.lienzo(46, 56)
    b = f
    GC.patas(lz, (18, 28), 44, 56, cable, f, lado=v == "lado")
    trapo = [(13, 28 + b), (33, 28 + b)] + _dobladillo(10, 35, 41 + b, 46 + b, 6, f)
    lz.pintar(G.poligono(trapo), (228, 228, 236), ("cil", 20, 12))
    sube = 2 * f
    if v != "lado":
        for lado in (-1, 1):                                     # brazos de cable con garras
            x0 = 23 + lado * 10
            GC.gruesa(lz, x0, 30 + b, x0 + lado * 8, 34 + b - sube, cable)
            GC.gruesa(lz, x0 + lado * 8, 34 + b - sube, x0 + lado * 9, 42 + b - sube, cable)
            lz.pintar(G.elipse(x0 + lado * 9, 43 + b - sube, 2.2, 1.8), cable)
    if v == "lado":
        lz.pintar(G.caja(12, 1 + b, 32, 27 + b, 3), marco, ("cil", 18, 8))
        lz.pintar(G.caja(28, 5 + b, 36, 23 + b, 2), G.tonos(marco)[1], ("cil", 31, 3))
        lz.pintar(G.caja(13, 4 + b, 16, 22 + b), pantalla, borde=False)
        GC.gruesa(lz, 22, 32 + b, 14, 38 + b - sube, cable)
        return lz
    lz.pintar(G.caja(5, 1 + b, 41, 27 + b, 3), marco, ("cil", 16, 16))
    lz.pintar(G.caja(19, 26 + b, 27, 30 + b), G.tonos(marco)[1], borde=False)
    if v == "espalda":
        for y in range(6, 22, 3):
            GC.raya(lz, G.trazo(14, y + b, 32, y + b), G.tonos(marco)[1])
        return lz
    lz.pintar(G.caja(8, 4 + b, 38, 23 + b), pantalla, borde=False)
    ojos_brillo(lz, 17, 11 + b, 1, (120, 255, 150))
    ojos_brillo(lz, 29, 11 + b, -1, (120, 255, 150))
    dientes(lz, 15, 32, 17 + b, f)
    for x in range(8, 38, 4):                                     # líneas de escaneo
        lz.px(x, 6 + b + (x // 4) % 3 * 5, (40, 60, 80))
    return lz


# ------------------------------------------------------------------ minijefes
def megafono(v, f):
    lz = GC.megafono(v, f)
    if v == "frente":                                             # bracitos que lo sostienen y ondas del grito
        for lado in (-1, 1):
            GC.gruesa(lz, 28 + lado * 9, 40 + f, 28 + lado * 18, 34 + f, (60, 60, 70))
            lz.pintar(G.elipse(28 + lado * 19, 33 + f, 2.4, 2.2), (60, 60, 70))
    return lz


def cadena_cabeza(v, f):
    negro, azul, ojo_c = (34, 34, 48), (52, 124, 232), (120, 220, 255)
    lz = GC.lienzo(50, 46)
    b = f
    for lado in (-1, 1):                                          # eslabones que le salen a los costados
        cx = 25 + lado * 20
        m = G.elipse(cx, 24 + b + lado * f, 4.4, 3.2) & ~G.elipse(cx, 24 + b + lado * f, 2.2, 1.2)
        lz.pintar(m, azul, ("esfera", cx - 1, 23 + b, 4, 3))
    rx = 16 if v != "lado" else 13
    esfera = G.elipse(25, 23 + b, rx, 16)
    lz.pintar(esfera, negro, ("esfera", 20, 16 + b, rx, 16))
    lz.pintar(esfera & (abs(G.YY - (24 + b)) < 2.8), azul, ("cil", 22, rx), borde=False)
    alturas = (1, 2, 3, 2, 1, 3, 2, 1) if f else (2, 1, 3, 1, 2, 2, 3, 1)
    for k, a in enumerate(alturas):                               # onda de audio en el aro
        x = 25 - rx + 4 + k * (2 * rx - 8) / 7
        GC.raya(lz, G.trazo(x, 24 + b - a, x, 24 + b + a), (220, 240, 255))
    if v == "espalda":
        GC.checks(lz, 19, 9 + b)
        return lz
    xs = (19, 31) if v != "lado" else (17,)
    for i, x in enumerate(xs):
        ojos_brillo(lz, x, 14 + b, 1 if i == 0 else -1, ojo_c)
    dientes(lz, 17 if v != "lado" else 12, 34 if v != "lado" else 24, 31 + b, f)
    return lz


def eslabon(v, f):
    azul = (52, 124, 232)
    lz = GC.lienzo(36, 28)
    b = f
    rx = 15 if v != "lado" else 7
    m = G.elipse(18, 14 + b, rx, 10) & ~G.elipse(18, 14 + b, rx - 6, 4.5)
    lz.pintar(m, azul, ("esfera", 14, 9 + b, rx, 10))
    if v != "lado":                                               # «play» abajo y onda arriba: es un audio reenviado
        lz.pintar(G.poligono([(16, 19.5 + b), (16, 23.5 + b), (20, 21.5 + b)]), (240, 248, 255), borde=False)
        alturas = (1, 2, 1, 2, 1) if f else (2, 1, 2, 1, 2)
        for k, a in enumerate(alturas):
            x = 14 + k * 2
            GC.raya(lz, G.trazo(x, 6.5 + b - a * 0.5, x, 6.5 + b + a * 0.5), (220, 240, 255))
    return lz


HOJAS = {"audio": audio, "audio_viral": audio_viral, "voz": voz, "cadena_cabeza": cadena_cabeza,
         "eslabon": eslabon}


def aplicar():
    """Escribe las hojas nuevas en assets/criaturas (filas frente, izquierda, espalda, derecha; 2 cuadros)."""
    pygame.init()
    for nombre, fn in HOJAS.items():
        cuadros = []
        for d in G.VISTAS:
            v = "lado" if d in ("izquierda", "derecha") else d
            for f in range(2):
                s = fn(v, f).superficie()
                cuadros.append(pygame.transform.flip(s, True, False) if d == "derecha" else s)
        r = cuadros[0].get_bounding_rect()
        for s in cuadros[1:]:
            r.union_ip(s.get_bounding_rect())
        hoja = pygame.Surface((r.w * 2, r.h * 4), pygame.SRCALPHA)
        for i, s in enumerate(cuadros):
            hoja.blit(s, ((i % 2) * r.w, (i // 2) * r.h), r)
        pygame.image.save(hoja, os.path.join(GC.SALIDA, nombre + ".png"))


DISENOS = (("Audio del rumor", "audio", audio), ("Audio VIRAL", "audio", audio_viral),
           ("Nota de voz", "voz", voz), ("Cadena: cabeza (rework)", "cadena_cabeza", cadena_cabeza),
           ("Cadena: eslabón (rework)", "eslabon", eslabon),
           ("Captura de pantalla", "captura", None), ("Megáfono", "megafono", None))


def plantilla(salida):
    pygame.init()
    esc, fila_h = 3, 190
    w, h = 1500, 70 + fila_h * len(DISENOS) + 230
    lienzo = pygame.Surface((w, h))
    lienzo.fill((28, 22, 38))
    f_tit = pygame.font.SysFont("arial", 30, True)
    f_txt = pygame.font.SysFont("arial", 18, True)
    lienzo.blit(f_tit.render("Rediseño de monstruos: antes vs ahora", True, (250, 200, 90)), (24, 16))
    for x, t in ((260, "ANTES"), (470, "AHORA: frente (2 cuadros), perfil y espalda")):
        lienzo.blit(f_txt.render(t, True, (200, 190, 220)), (x, 56))
    frentes = []
    for j, (titulo, actual, fn) in enumerate(DISENOS):
        y = 80 + j * fila_h
        pygame.draw.rect(lienzo, (40, 32, 54), (16, y, w - 32, fila_h - 12), border_radius=10)
        lienzo.blit(f_txt.render(titulo, True, (255, 255, 255)), (30, y + 12))
        hoja = pygame.image.load(os.path.join(GC.SALIDA, actual + ".png"))
        a = hoja.subsurface((0, 0, hoja.get_width() // 2, hoja.get_height() // 4))
        if fn is audio_viral:
            a = a.copy()
            a.fill((255, 210, 80), special_flags=pygame.BLEND_RGB_MULT)
        a = pygame.transform.scale(a, (a.get_width() * esc, a.get_height() * esc))
        lienzo.blit(a, a.get_rect(midbottom=(320, y + fila_h - 22)))
        if fn is None:
            lienzo.blit(f_txt.render("Se queda como está", True, (150, 230, 160)), (520, y + fila_h // 2 - 10))
            frentes.append(hoja.subsurface((0, 0, hoja.get_width() // 2, hoja.get_height() // 4)))
            continue
        x = 520
        for v, f, voltea in (("frente", 0, False), ("frente", 1, False), ("lado", 0, True), ("espalda", 0, False)):
            s = fn(v, f).superficie()
            if voltea:
                s = pygame.transform.flip(s, True, False)
            if v == "frente" and f == 0:
                frentes.append(s)
            s = pygame.transform.scale(s, (s.get_width() * esc, s.get_height() * esc))
            lienzo.blit(s, s.get_rect(midbottom=(x, y + fila_h - 22)))
            x += 230
    y = 80 + len(DISENOS) * fila_h
    lienzo.blit(f_txt.render("En el juego (tamaño real x2) sobre pasto y pista:", True, (200, 190, 220)), (30, y))
    for k, color in enumerate(((70, 132, 60), (96, 100, 112))):
        r = pygame.Rect(30 + k * 730, y + 30, 700, 170)
        pygame.draw.rect(lienzo, color, r, border_radius=8)
        for i, s in enumerate(frentes):
            s2 = pygame.transform.scale(s, (s.get_width() * 2, s.get_height() * 2))
            lienzo.blit(s2, s2.get_rect(midbottom=(r.x + 55 + i * 98, r.bottom - 18)))
    pygame.image.save(lienzo, salida)
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--aplicar"]:
        aplicar()
        print("ok")
    else:
        plantilla(sys.argv[1] if len(sys.argv) > 1 else "plantilla_monstruos.png")
