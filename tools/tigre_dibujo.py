"""El Tigre del rumor (lo usa tools/generar_criaturas.py): felino en cuatro patas, ojos verdes, la marca de
«reenviado» en la frente y rayas como barras de audio. De perfil mira a la izquierda."""
import math

import generar_criaturas as GC
import generar_personajes as G

NAR, NAR2 = (246, 138, 36), (210, 104, 30)
CREMA, RAYA = (252, 230, 186), (44, 30, 32)
VERDE = (37, 211, 102)
BORDE_CREMA = (176, 112, 62)


def dentado(cx, cy, rx, ry, picos, amp, fase=0.0, desde=0.0, hasta=math.tau):
    """Elipse con el borde en picos (mechones de pelo)."""
    pts = []
    n = picos * 2
    for i in range(n + 1):
        a = desde + (hasta - desde) * i / n
        k = 1 + (amp if i % 2 == 0 else 0)
        pts.append((cx + math.cos(a + fase) * rx * k, cy + math.sin(a + fase) * ry * k))
    if hasta - desde < math.tau - 1e-3:
        pts.append((cx, cy))
    return G.poligono(pts)


def ojo(lz, cx, cy, lado, iris=VERDE, pdx=0.0, pdy=0.0, ceja=0.0):
    """Ojo felino grande: almendra inclinada hacia la nariz, pupila de rendija y ceño grueso."""
    pts = [(cx - 4.8, cy - 1.6), (cx - 1.5, cy - 3.2), (cx + 2.5, cy - 2.4), (cx + 4.8, cy + 1.0), (cx + 1.5, cy + 2.6),
           (cx - 2.5, cy + 1.8)]
    pts = [(cx + (x - cx) * lado, y) for x, y in pts]
    m = G.poligono(pts)
    lz.rgb[m] = iris
    lz.a |= m
    lz.rgb[m & (G.YY > cy + 1)] = G.tonos(iris)[1]
    lz.rgb[m & G.vecinos(~m)] = G.OUT
    brillo = cx - 1.6 * lado if not pdx else cx + 2.2 * lado
    lz.px(brillo, cy - 1.4, (255, 255, 255))
    lz.px(brillo, cy - 0.4, (255, 255, 255))
    for y in (cy - 2, cy - 1, cy, cy + 1):
        for dx in ((0,) if not pdx else (0, 1)):
            x = cx + 0.3 * lado + pdx + dx
            if m[int(y + pdy) + G.PAD, int(x) + G.PAD]:
                lz.px(x, y + pdy, G.OUT)
    for d in (0, 1):                                    # ceño (ceja > 0: más arriba y menos fruncida)
        for x, y in G.trazo(cx - 5.4 * lado, cy - 4.6 - ceja * 0.4 + d, cx + 4.6 * lado, cy - 2.0 - ceja + d):
            lz.px(x, y, G.OUT)


def reenvio(lz, cx, cy):
    """Las dos flechitas de «reenviado» en la frente, como raya."""
    for dx in (-3.5, 1.5):
        for i in range(3):
            for g in (0, 1):
                lz.px(cx + dx + i + g, cy - 2 + i, RAYA)
                lz.px(cx + dx + i + g, cy + 2 - i, RAYA)


def mechones(cx, cy, lado, e):
    """Pelo de las mejillas que sale en puntas hacia afuera."""
    pts = [(cx + lado * 8 * e, cy - 3 * e), (cx + lado * 17 * e, cy - 2 * e), (cx + lado * 14.5 * e, cy + 1 * e),
           (cx + lado * 19 * e, cy + 3.5 * e), (cx + lado * 14 * e, cy + 5.5 * e), (cx + lado * 17 * e, cy + 9 * e),
           (cx + lado * 11 * e, cy + 9.5 * e), (cx + lado * 11.5 * e, cy + 13 * e), (cx + lado * 6 * e, cy + 11 * e)]
    return G.poligono(pts)


def ojo_gesto(lz, cx, cy, lado, gesto):
    """Ojos según cómo está, siempre fieros: bravo, rojo, apretado de dolor, pupila en espiral, cansado o villano."""
    if gesto in ("normal", "furia", "ruge"):
        ojo(lz, cx, cy, lado, (236, 48, 36) if gesto != "normal" else VERDE)
        return
    if gesto == "dolor":                                   # lo aprieta: párpado grueso y ceño hundido
        for d in (0, 1):
            for x, y in G.trazo(cx - 4.6 * lado, cy - 0.5 + d, cx + 4.4 * lado, cy + 1.2 + d):
                lz.px(x, y, G.OUT)
            for x, y in G.trazo(cx - 5 * lado, cy - 5 + d, cx + 4.4 * lado, cy - 1.6 + d):
                lz.px(x, y, G.OUT)
        for x, y in G.trazo(cx + 4.4 * lado, cy + 1.2, cx + 5.4 * lado, cy + 3):
            lz.px(x, y, G.OUT)
        return
    if gesto == "risa":                                    # entrecerrados, pupila roja, ceño fuerte
        m = G.poligono([(cx - 4.6 * lado, cy), (cx, cy - 1.8), (cx + 4.4 * lado, cy + 0.6), (cx, cy + 1.6)])
        lz.rgb[m] = (255, 226, 96)
        lz.a |= m
        lz.rgb[m & G.vecinos(~m)] = G.OUT
        lz.px(cx, cy, (210, 30, 26))
        lz.px(cx, cy - 1, (210, 30, 26))
        for d in (0, 1):
            for x, y in G.trazo(cx - 5.4 * lado, cy - 4.4 + d, cx + 4.6 * lado, cy - 1.2 + d):
                lz.px(x, y, G.OUT)
        return
    if gesto == "mareado":                                 # bizco: cada pupila para su lado, una ceja alzada
        ojo(lz, cx, cy, lado, pdx=-2.2 * lado, pdy=-0.5 * lado, ceja=1.8 if lado > 0 else -0.6)
        return
    ojo(lz, cx, cy, lado)                                  # rendido: el párpado pesa, pero sigue mirándote
    tapa = G.elipse(cx, cy - 2.6, 5.4, 2.6)
    lz.rgb[tapa & lz.a & (G.YY < cy - 0.4)] = NAR2
    for x in range(int(cx - 4.5), int(cx + 5)):
        lz.px(x, cy - 0.6 + (x - cx) * 0.12 * lado, G.OUT)


def gota(lz, x, y, col):
    for dx, dy in ((0, 0), (0, 1), (-1, 2), (0, 2), (1, 2), (-1, 3), (0, 3), (1, 3), (0, 4)):
        lz.px(x + dx, y + dy, col)
    lz.px(x, y + 2, (255, 255, 255))


def cabeza(lz, cx, cy, boca="cerrada", esc=1.0, gesto="normal"):
    e = esc
    if gesto in ("furia", "ruge", "risa"):
        boca = "abierta"
    elif gesto in ("mareado", "rendido", "dolor"):
        boca = "dientes"
    for lado in (-1, 1):                                  # orejas
        x = cx + lado * 11 * e
        ore = G.poligono([(x - 5.5 * e, cy - 6 * e), (x + lado * 2 * e, cy - 17 * e), (x + 5.5 * e, cy - 6 * e)])
        lz.pintar(ore, NAR, ("cil", x, 5))
        raya_ore = ore & ((G.XX - x) * lado > 2.2 * e)
        lz.rgb[raya_ore] = RAYA
        lz.pintar(G.poligono([(x - 2.8 * e, cy - 7 * e), (x + lado * 1.2 * e, cy - 14 * e), (x + 2.2 * e, cy - 7 * e)]),
                  CREMA, borde=False)
    cara = G.elipse(cx, cy, 15.5 * e, 12.5 * e)
    GC.bola(lz, cara, NAR, cx - 3, cy - 4, 15.5 * e, 12.5 * e)
    for lado in (-1, 1):                                  # rayas de las sienes
        for k, dy in enumerate((-4, -0.5)):
            x0 = cx + lado * 15 * e
            GC.gruesa(lz, x0, cy + dy * e, x0 - lado * (5 - k) * e, cy + (dy + 1.2) * e, RAYA, cara)
    for lado in (-1, 1):
        m = mechones(cx, cy, lado, e)
        lz.pintar(m, CREMA)
        lz.rgb[m & (G.YY > cy + 8 * e) & ~G.vecinos(~m)] = G.tonos(CREMA)[1]
        lz.rgb[m & G.vecinos(~m)] = BORDE_CREMA
    reenvio(lz, cx, cy - 7.5 * e)
    hocico = G.elipse(cx, cy + 6.5 * e, 6.2 * e, 4.6 * e)
    lz.pintar(hocico, CREMA)
    lz.rgb[hocico & G.vecinos(~hocico)] = BORDE_CREMA
    lz.pintar(G.poligono([(cx - 2.6 * e, cy + 3.2 * e), (cx + 2.6 * e, cy + 3.2 * e), (cx, cy + 5.6 * e)]),
              (170, 80, 90), borde=False)
    ojo_gesto(lz, cx - 7 * e, cy + 0.2 * e, 1, gesto)
    ojo_gesto(lz, cx + 7 * e, cy + 0.2 * e, -1, gesto)
    if gesto == "rendido":
        gota(lz, cx + 15 * e, cy - 10 * e, (150, 210, 255))
        gota(lz, cx - 17 * e, cy - 6 * e, (150, 210, 255))
    if boca == "dientes":                                  # gruñe con los dientes apretados y los colmillos
        abre = {"rendido": 1.0, "dolor": 0.4}.get(gesto, 0.6)
        m = G.elipse(cx, cy + 9 * e, 5 * e, (2.2 + abre) * e)
        lz.pintar(m, (120, 20, 34))
        lz.pintar(m & (abs(G.YY - (cy + 9 * e)) > abre * e), (244, 240, 230), borde=False)
        for lado in (-1, 1):
            x = cx + lado * 3 * e
            lz.pintar(G.poligono([(x - 1.1, cy + 6.8 * e), (x + 1.1, cy + 6.8 * e), (x, cy + 9.8 * e)]), (252, 250, 244),
                      borde=False)
    elif boca == "cerrada":
        lz.px(cx, cy + 6.4 * e, G.OUT)
        for x, y in G.trazo(cx - 3 * e, cy + 8.6 * e, cx, cy + 7.4 * e) + G.trazo(cx, cy + 7.4 * e, cx + 3 * e, cy + 8.6 * e):
            lz.px(x, y, G.OUT)
    else:                                                  # rugiendo: boca abierta con colmillos
        m = G.elipse(cx, cy + 9.5 * e, 5 * e, 4.4 * e)
        lz.pintar(m, (120, 20, 34))
        lz.pintar(G.elipse(cx, cy + 12 * e, 3 * e, 1.6 * e) & m, (230, 100, 120), borde=False)
        for lado in (-1, 1):
            x = cx + lado * 3 * e
            lz.pintar(G.poligono([(x - 1.2, cy + 6.5 * e), (x + 1.2, cy + 6.5 * e), (x, cy + 10 * e)]), (252, 250, 244),
                      borde=False)
            lz.pintar(G.poligono([(x - 1, cy + 13.4 * e), (x + 1, cy + 13.4 * e), (x, cy + 11 * e)]), (252, 250, 244),
                      borde=False)


def lomo(lz, cx, cy, rx, ry, rayas=6):
    m = G.elipse(cx, cy, rx, ry)
    GC.bola(lz, m, NAR2, cx - 3, cy - 4, rx, ry)
    for i in range(rayas):                                  # rayas como ondas de audio: largos distintos
        x = cx - rx * 0.7 + i * rx * 1.4 / (rayas - 1)
        largo = (0.5, 0.85, 0.6, 1.0, 0.7, 0.5)[i % 6] * ry * 0.9
        GC.gruesa(lz, x, cy - largo, x + 0.6, cy + largo * 0.4, RAYA, m)
    return m


def borde_crema(lz, m):
    lz.rgb[m & G.vecinos(~m)] = BORDE_CREMA


def mano(lz, x, y, r, k=1.0, unas=False):
    """Zarpa grande de frente: almohadilla crema redonda con tres dedos marcados."""
    cr = CREMA if k == 1 else G.tonos(CREMA)[1]
    pie = G.elipse(x, y, r, r * 0.62)
    lz.pintar(pie, cr)
    borde_crema(lz, pie)
    for d in (-0.36, 0.0, 0.36):
        for dy in (0.1, 0.4):
            lz.px(x + d * r * 1.25, y + dy * r, BORDE_CREMA)
    if unas:
        for d in (-0.6, -0.2, 0.2, 0.6):
            xx = x + d * r
            lz.pintar(G.poligono([(xx - 0.9, y + r * 0.45), (xx + 0.9, y + r * 0.45), (xx + d * 1.6, y + r * 0.45 + 4)]),
                      (252, 250, 244))


def tramo(a, b, r):
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n * r, dx / n * r
    return (G.poligono([(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny)])
            | G.elipse(a[0], a[1], r, r) | G.elipse(b[0], b[1], r, r))


def pierna(lz, hombro, codo, pie, r0, r1, k=1.0):
    """Pata de frente: gruesa en el hombro, se afina hacia la muñeca; rayas en V por fuera."""
    c = tuple(int(t * k) for t in NAR)
    m = tramo(hombro, codo, r0) | tramo(codo, pie, r1)
    lz.pintar(m, c, ("cil", (hombro[0] + codo[0] + pie[0]) / 3 - 1.5, r0 + 1.5))
    lado = 1 if pie[0] > 42 else -1
    for u in (0.25, 0.5, 0.75):
        a, b = (hombro, codo) if u < 0.5 else (codo, pie)
        v = (u * 2) % 1.0 if u != 0.5 else 0.0
        x, y = a[0] + (b[0] - a[0]) * v, a[1] + (b[1] - a[1]) * v
        r = r0 if u < 0.5 else r1
        GC.raya(lz, G.trazo(x + lado * r, y - 1.5, x + lado * r * 0.2, y + 0.5), RAYA, m)
    return m


def hombro(lz, cx, cy, rx, ry, lado):
    h = G.elipse(cx, cy, rx, ry)
    GC.bola(lz, h, NAR, cx - 3, cy - 3, rx, ry)
    GC.gruesa(lz, cx + lado * rx * 0.1, cy - ry * 0.7, cx + lado * rx * 0.8, cy - ry * 0.1, RAYA, h)
    GC.gruesa(lz, cx + lado * rx * 0.3, cy + ry * 0.1, cx + lado * rx * 0.9, cy + ry * 0.5, RAYA, h)
    return h


def agazapado():
    lz = GC.lienzo(84, 60)
    lomo(lz, 42, 19, 19, 10, 6)                              # el lomo se ve detrás, arqueado
    for lado in (-1, 1):                                    # omóplatos redondos, más altos que la cabeza
        hombro(lz, 42 + lado * 17, 25, 8, 9.5, lado)
        pierna(lz, (42 + lado * 19, 30), (42 + lado * 28, 42), (42 + lado * 21, 53), 6.0, 4.8)
        codo = dentado(42 + lado * 29, 44, 3, 3, 3, 0.5, 0.3, 0.0 if lado > 0 else 1.6, 1.6 if lado > 0 else 3.2)
        lz.pintar(codo, CREMA)
        borde_crema(lz, codo)
        mano(lz, 42 + lado * 21, 55.5, 6.6)
    cabeza(lz, 42, 38, esc=1.04)
    return lz


def se_lanza():
    lz = GC.lienzo(84, 60)
    cola = [(56, 18), (64, 9), (71, 4), (77, 2), (79, 6), (73, 8), (66, 13), (59, 22)]
    m = G.poligono(cola)
    lz.pintar(m, NAR, ("cil", 67, 4))
    for x, y in ((64, 11), (70, 6)):
        GC.raya(lz, G.trazo(x - 1, y - 2, x + 1, y + 2), RAYA, m)
    lz.pintar(G.elipse(78, 4, 2.6, 2.6) & m, RAYA, borde=False)
    lomo(lz, 42, 17, 21, 11, 6)                              # el lomo arqueado en el aire
    for lado in (-1, 1):                                    # codo afuera, antebrazo hacia ti, zarpa con uñas
        hombro(lz, 42 + lado * 18, 30, 8, 8, lado)
        pierna(lz, (42 + lado * 20, 31), (42 + lado * 29, 40), (42 + lado * 21, 48), 5.8, 4.6)
        codo = dentado(42 + lado * 30, 42, 3, 3, 3, 0.5, 0.3, 0.0 if lado > 0 else 1.6, 1.6 if lado > 0 else 3.2)
        lz.pintar(codo, CREMA)
        borde_crema(lz, codo)
        GC.bola(lz, G.elipse(42 + lado * 21, 49, 7.2, 5.4), NAR, 42 + lado * 21 - 1, 47, 7.2, 5.4)
        mano(lz, 42 + lado * 21, 51, 6.6, unas=True)
    cabeza(lz, 42, 29, boca="abierta", esc=1.04)
    return lz


PASO = ((3, 0), (1, 1), (0, 3), (1, 1))      # cuánto se levanta cada diagonal
BOTE = (0, -1, 0, -1)
COLA = (0.0, 0.15, 0.0, -0.15)
# perfil: avance de cada pata (cerca adelante, lejos adelante, cerca atrás, lejos atrás) por cuadro
ZANCADA = ((5, -4, -4, 5), (1, 0, 0, 1), (-4, 5, 5, -4), (0, 1, 1, 0))
ALZA = ((0, 3, 3, 0), (0, 1, 1, 0), (3, 0, 0, 3), (1, 0, 0, 1))


def de_frente(f, gesto="normal"):
    lz = GC.lienzo(84, 60)
    a, b = PASO[f]
    bo = BOTE[f]
    for lado, s in ((-1, b), (1, a)):
        pierna(lz, (42 + lado * 17, 45 + bo), (42 + lado * 19, 50 - s * 0.5), (42 + lado * 20, 54 - s), 4.6, 4.0, 0.8)
        mano(lz, 42 + lado * 20.5, 56.4 - s, 4.8)
    lomo(lz, 42, 38 + bo, 18, 10)
    pecho = dentado(42, 42 + bo, 8, 10, 5, 0.16)
    lz.pintar(pecho, CREMA)
    borde_crema(lz, pecho)
    for lado, s in ((-1, a), (1, b)):
        hombro(lz, 42 + lado * 13, 37 + bo, 8.5, 8, lado)
        pierna(lz, (42 + lado * 13, 39 + bo), (42 + lado * 13.5, 48 - s * 0.6), (42 + lado * 12, 54 - s), 6.0, 4.6)
        mano(lz, 42 + lado * 12, 56 - s, 6.4)
    cabeza(lz, 42, 21 + bo, esc=1.12, gesto=gesto)
    return lz


def pata_lado(lz, x, y0, avance, alza, k, delantera):
    """De perfil: la de adelante casi recta; la de atrás con muslo grande y el corvejón hacia atrás."""
    c = tuple(int(t * k) for t in NAR)
    pie = (x + avance, 54.5 - alza)
    if delantera:
        codo = (x + avance * 0.3 + 1, 44 - alza * 0.3)
        m = tramo((x, y0), codo, 4.6) | tramo(codo, pie, 3.6)
    else:
        muslo = G.elipse(x + 1, y0 + 2, 8, 9)
        corvejon = (x + avance * 0.5 + 4, 47 - alza * 0.5)
        m = muslo | tramo((x + 1, y0 + 4), corvejon, 4.2) | tramo(corvejon, pie, 3.4)
    lz.pintar(m, c, ("cil", x - 1, 7))
    for u in (0.4, 0.62):
        yy = y0 + (pie[1] - y0) * u
        xx = x + (pie[0] - x) * u
        GC.raya(lz, G.trazo(xx - 3, yy - 1, xx + 1, yy + 1), RAYA, m)
    if not delantera:
        GC.gruesa(lz, x - 4, y0 - 2, x + 3, y0 + 2, RAYA, m)
    cr = CREMA if k == 1 else G.tonos(CREMA)[1]
    p = G.elipse(pie[0] - 1.5, pie[1] + 1.6, 5.2, 2.8)
    lz.pintar(p, cr)
    borde_crema(lz, p)
    for d in (-4, -2):
        lz.px(pie[0] + d, pie[1] + 2.4, BORDE_CREMA)


def cabeza_lado(lz, cx, cy, boca="cerrada", gesto="normal"):
    ore = G.poligono([(cx + 1, cy - 8), (cx + 5, cy - 19), (cx + 10, cy - 7)])
    lz.pintar(ore, NAR, ("cil", cx + 5, 4))
    lz.rgb[ore & (G.XX > cx + 6.5)] = RAYA
    lz.pintar(G.poligono([(cx + 3, cy - 8), (cx + 5, cy - 15), (cx + 7, cy - 8)]), CREMA, borde=False)
    craneo = G.elipse(cx, cy, 12.5, 11)
    GC.bola(lz, craneo, NAR, cx - 4, cy - 4, 12.5, 11)
    for k, (x0, y0) in enumerate(((cx + 3, cy - 9), (cx + 7, cy - 7), (cx + 10, cy - 3))):
        GC.gruesa(lz, x0, y0, x0 + 1.5, y0 + 4, RAYA, craneo)
    melena = G.poligono([(cx + 2, cy + 1), (cx + 12, cy - 2), (cx + 10, cy + 2), (cx + 15, cy + 4), (cx + 10, cy + 6),
                         (cx + 13, cy + 10), (cx + 7, cy + 9), (cx + 6, cy + 13), (cx + 1, cy + 9)])
    lz.pintar(melena, CREMA)
    borde_crema(lz, melena)
    hocico = G.elipse(cx - 9, cy + 4, 7, 5)
    lz.pintar(hocico, CREMA)
    borde_crema(lz, hocico)
    lz.pintar(G.elipse(cx - 15, cy + 1.5, 2, 1.6), (150, 70, 80), borde=False)
    ojo_gesto(lz, cx - 3, cy - 1, -1, gesto)
    if gesto in ("furia", "ruge", "risa"):
        boca = "abierta"
    reenvio(lz, cx - 1, cy - 7)
    if boca == "cerrada":
        for x, y in G.trazo(cx - 14, cy + 6, cx - 6, cy + 7):
            lz.px(x, y, G.OUT)
    else:
        m = G.poligono([(cx - 15, cy + 5), (cx - 4, cy + 6), (cx - 12, cy + 12)])
        lz.pintar(m, (120, 20, 34))
        lz.pintar(G.poligono([(cx - 12, cy + 5.5), (cx - 10.5, cy + 5.5), (cx - 11.4, cy + 9)]), (252, 250, 244), borde=False)


def de_perfil(f, gesto="normal"):
    lz = GC.lienzo(84, 60)
    bo = BOTE[f]
    av, al = ZANCADA[f], ALZA[f]
    pata_lado(lz, 34, 36 + bo, av[1], al[1], 0.78, True)          # las de lejos, más oscuras
    pata_lado(lz, 58, 34 + bo, av[3], al[3], 0.78, False)
    cola = [(68, 30), (75, 24), (79, 14), (80, 6), (84, 6), (83, 15), (79, 26), (71, 35)]
    cola = GC._girar(cola, 70, 32, COLA[f])
    m = G.poligono([(x, y + bo) for x, y in cola])
    lz.pintar(m, NAR, ("cil", 78, 4))
    for t in (0.35, 0.6):
        x, y = cola[2][0] * t + cola[0][0] * (1 - t), cola[2][1] * t + cola[0][1] * (1 - t)
        GC.gruesa(lz, x - 2, y + bo, x + 3, y + 1 + bo, RAYA, m)
    lz.pintar(G.elipse(cola[3][0] + 2, cola[3][1] + 1 + bo, 2.8, 3) & m, RAYA, borde=False)
    cuerpo = G.elipse(47, 33 + bo, 25, 11)
    GC.bola(lz, cuerpo, NAR, 42, 27 + bo, 25, 11)
    for i in range(7):                                         # rayas = barras de audio
        x = 30 + i * 6
        largo = (5, 8, 6, 9, 7, 5, 4)[i]
        GC.gruesa(lz, x, 23 + bo, x + 1.5, 23 + largo + bo, RAYA, cuerpo)
    panza = G.elipse(46, 41 + bo, 17, 4)
    lz.pintar(panza & cuerpo, CREMA, borde=False)
    pata_lado(lz, 30, 36 + bo, av[0], al[0], 1.0, True)
    pata_lado(lz, 62, 34 + bo, av[2], al[2], 1.0, False)
    cabeza_lado(lz, 19, 22 + bo, gesto=gesto)
    return lz


def de_espalda(f):
    lz = GC.lienzo(84, 60)
    a, b = PASO[f]
    bo = BOTE[f]
    for lado, s_ in ((-1, a), (1, b)):                         # las de adelante asoman por los costados
        pierna(lz, (42 + lado * 13, 30 + bo), (42 + lado * 16, 44 - s_ * 0.5), (42 + lado * 18, 54 - s_), 4.2, 3.6, 0.75)
        mano(lz, 42 + lado * 18.5, 56.4 - s_, 4.4, 0.75)
    for lado in (-1, 1):                                       # cabeza de atrás: orejas y mechones
        x = 42 + lado * 11
        ore = G.poligono([(x - 5.5, 12 + bo), (x + lado * 2, 1 + bo), (x + 5.5, 12 + bo)])
        lz.pintar(ore, NAR, ("cil", x, 5))
        lz.rgb[ore & ~G.vecinos(~ore) & (G.YY > 4 + bo)] = RAYA
        m = mechones(42, 19 + bo, lado, 1.0)
        lz.pintar(m, CREMA)
        borde_crema(lz, m)
    nuca = G.elipse(42, 16 + bo, 14, 10)
    GC.bola(lz, nuca, NAR, 39, 11 + bo, 14, 10)
    for x0 in (37, 42, 47):
        GC.gruesa(lz, x0, 8 + bo, x0 + (x0 - 42) * 0.3, 14 + bo, RAYA, nuca)
    hombros = G.elipse(42, 26 + bo, 16, 8)
    cintura = G.elipse(42, 35 + bo, 11.5, 9)
    torso = hombros | cintura
    lz.pintar(torso, NAR, ("esfera", 38, 24 + bo, 16, 16))
    for y in (22, 28, 34):                                     # rayas en V a lo largo de la columna
        for lado in (-1, 1):
            GC.gruesa(lz, 42 + lado * 15, y + bo, 42 + lado * 3, y + 4 + bo, RAYA, torso)
    for y, largo in ((19, 2), (25, 3), (31, 2), (37, 3)):      # la columna: barras de audio cortas
        GC.gruesa(lz, 42, y + bo, 42, y + largo + bo, RAYA, torso)
    for lado, s_ in ((-1, b), (1, a)):                         # ancas y patas de atrás
        anca = G.elipse(42 + lado * 9, 43 + bo, 9.5, 9)
        GC.bola(lz, anca, NAR, 42 + lado * 9 - 3, 40 + bo, 9.5, 9)
        GC.gruesa(lz, 42 + lado * 17, 40 + bo, 42 + lado * 11, 44 + bo, RAYA, anca)
        GC.gruesa(lz, 42 + lado * 17, 46 + bo, 42 + lado * 12, 48 + bo, RAYA, anca)
        pierna(lz, (42 + lado * 11, 47 + bo), (42 + lado * 12, 51 - s_ * 0.5), (42 + lado * 11, 54 - s_), 5.2, 4.2)
        mano(lz, 42 + lado * 11, 56.5 - s_, 5.4)
    cola = GC._girar([(40, 40), (44, 40), (45, 50), (44, 56), (40, 57), (39, 50)], 42, 40, COLA[f] * 1.6)
    m = G.poligono([(x, y + bo) for x, y in cola])
    lz.pintar(m, NAR, ("cil", 42, 3))
    for t in (0.3, 0.6):
        x, y = cola[2][0] * t + cola[0][0] * (1 - t), cola[2][1] * t + cola[0][1] * (1 - t)
        GC.gruesa(lz, x - 3, y + bo, x + 1, y + bo, RAYA, m)
    lz.pintar(m & (G.YY > 53 + bo), RAYA, borde=False)
    return lz


BLANCO_U = (252, 250, 244)


def pata_libre(lz, pts, r0, r1, k=1.0, pie_dir=-1, unas=False):
    """Pata de perfil con puntos libres (hombro/cadera, codo/rodilla, pie); el pie apunta hacia pie_dir."""
    c = tuple(int(t * k) for t in NAR)
    m = tramo(pts[0], pts[1], r0) | tramo(pts[1], pts[2], r1)
    lz.pintar(m, c, ("cil", (pts[0][0] + pts[2][0]) / 2, r0 + 3))
    for u in (0.4, 0.65):
        a, b = pts[0], pts[2]
        x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
        GC.raya(lz, G.trazo(x - 2, y - 2, x + 1, y + 1), RAYA, m)
    cr = CREMA if k == 1 else G.tonos(CREMA)[1]
    x, y = pts[2]
    p = G.elipse(x + pie_dir * 1.5, y, 5, 3)
    lz.pintar(p, cr)
    borde_crema(lz, p)
    if unas:
        for dy in (-1.5, 0.5, 2.5):
            xx = x + pie_dir * 6
            lz.pintar(G.poligono([(xx, y + dy - 0.8), (xx, y + dy + 0.8), (xx + pie_dir * 3, y + dy + 0.5)]), BLANCO_U)


def zarpa_alta(lz, x, y, r):
    """La mano en alto, de frente: almohadillas rosadas y las uñas afuera hacia arriba."""
    GC.bola(lz, G.elipse(x, y, r, r * 0.95), NAR, x - 1, y - 1, r, r * 0.95)
    lz.pintar(G.elipse(x, y + r * 0.25, r * 0.5, r * 0.4), (236, 150, 160), borde=False)
    for ang in (-2.35, -1.85, -1.3, -0.8):
        cx, cy = x + math.cos(ang) * r * 0.62, y + math.sin(ang) * r * 0.62
        lz.pintar(G.elipse(cx, cy, r * 0.2, r * 0.2), (236, 150, 160), borde=False)
        ux, uy = math.cos(ang), math.sin(ang)
        bx, by = x + ux * r * 0.95, y + uy * r * 0.95
        nx, ny = -uy, ux
        lz.pintar(G.poligono([(bx + nx * 1.2, by + ny * 1.2), (bx - nx * 1.2, by - ny * 1.2),
                              (bx + ux * 4, by + uy * 4)]), BLANCO_U)


def garra_frente(f):
    """Zarpazo: en tres patas, la garra derecha bien arriba y echada atrás."""
    lz = GC.lienzo(84, 60)
    sube = f
    for lado in (-1, 1):
        pierna(lz, (42 + lado * 17, 45), (42 + lado * 19, 50), (42 + lado * 20, 54), 4.6, 4.0, 0.8)
        mano(lz, 42 + lado * 20.5, 56.4, 4.8)
    lomo(lz, 41, 38, 18, 10)
    pecho = dentado(41, 42, 8, 10, 5, 0.16)
    lz.pintar(pecho, CREMA)
    borde_crema(lz, pecho)
    hombro(lz, 29, 38, 8.5, 8, -1)                          # se apoya en la izquierda
    pierna(lz, (29, 40), (30, 48), (31, 54), 6.0, 4.8)
    mano(lz, 31, 56, 6.6)
    cabeza(lz, 40, 22, boca="abierta", esc=1.1)
    hombro(lz, 55, 34, 9, 8.5, 1)                           # y alza la derecha
    pierna(lz, (57, 34), (71, 28 - sube), (67, 15 - sube), 6.0, 5.0)
    zarpa_alta(lz, 66, 11 - sube, 7.2)
    return lz


def garra_lado(f):
    lz = GC.lienzo(84, 60)
    sube = f
    pata_lado(lz, 34, 36, -2, 0, 0.78, True)
    pata_lado(lz, 58, 34, 2, 0, 0.78, False)
    cola = [(68, 30), (75, 22), (78, 12), (77, 4), (81, 4), (82, 13), (79, 24), (71, 35)]
    m = G.poligono(cola)
    lz.pintar(m, NAR, ("cil", 77, 4))
    lz.pintar(G.elipse(79, 5, 2.8, 3) & m, RAYA, borde=False)
    cuerpo = G.elipse(48, 31, 25, 11)                         # el cuerpo se echa atrás
    GC.bola(lz, cuerpo, NAR, 43, 25, 25, 11)
    for i in range(7):
        x = 31 + i * 6
        GC.gruesa(lz, x, 21, x + 1.5, 21 + (5, 8, 6, 9, 7, 5, 4)[i], RAYA, cuerpo)
    lz.pintar(G.elipse(47, 39, 17, 4) & cuerpo, CREMA, borde=False)
    pata_lado(lz, 62, 34, 0, 0, 1.0, False)
    cabeza_lado(lz, 21, 20, boca="abierta")
    pata_libre(lz, [(32, 33), (25, 42 - sube), (9, 38 - sube * 2)], 5.4, 4.4, unas=True)
    return lz


def embiste_frente(f):
    """Corre hacia ti: cabeza baja rugiendo, una mano adelante (alterna) y la otra apoyada."""
    lz = GC.lienzo(84, 60)
    adelante = 1 if f == 0 else -1
    lomo(lz, 42, 20, 19, 10, 6)
    for lado in (-1, 1):
        hombro(lz, 42 + lado * 17, 28, 8.5, 9, lado)
    apoyo = -adelante
    pierna(lz, (42 + apoyo * 19, 32), (42 + apoyo * 23, 44), (42 + apoyo * 22, 54), 6.0, 4.8)
    mano(lz, 42 + apoyo * 22, 56, 6.6)
    cabeza(lz, 42, 33, boca="abierta", esc=1.06)
    pierna(lz, (42 + adelante * 19, 33), (42 + adelante * 25, 44), (42 + adelante * 13, 47), 6.0, 5.0)
    GC.bola(lz, G.elipse(42 + adelante * 13, 48, 7.4, 5.6), NAR, 42 + adelante * 13 - 1, 46, 7.4, 5.6)
    mano(lz, 42 + adelante * 13, 50, 6.8, unas=True)
    return lz


def corre_lado(f):
    """De perfil al galope: 0 estirado (manos adelante, patas atrás), 1 recogido (las cuatro bajo el cuerpo)."""
    lz = GC.lienzo(84, 60)
    if f == 0:
        cuerpo_c, delanteras, traseras = (44, 31), ([(30, 34), (19, 42), (6, 46)], [(34, 34), (24, 44), (12, 50)]), \
            ([(62, 33), (72, 42), (82, 46)], [(58, 34), (66, 45), (76, 51)])
    else:
        cuerpo_c, delanteras, traseras = (44, 29), ([(30, 34), (31, 44), (34, 53)], [(34, 34), (35, 44), (38, 55)]), \
            ([(62, 33), (58, 44), (54, 53)], [(58, 34), (55, 45), (50, 55)])
    pata_libre(lz, delanteras[0], 4.6, 3.6, 0.78)
    pata_libre(lz, traseras[0], 5.6, 3.6, 0.78, pie_dir=1 if f == 0 else -1)
    cola = [(68, 28), (78, 24), (84, 20), (84, 17), (78, 20), (68, 24)]
    m = G.poligono(cola)
    lz.pintar(m, NAR, ("cil", 76, 3))
    lz.pintar(G.elipse(83, 18.5, 2.5, 2.5) & m, RAYA, borde=False)
    cuerpo = G.elipse(cuerpo_c[0], cuerpo_c[1], 27, 10)
    GC.bola(lz, cuerpo, NAR, cuerpo_c[0] - 5, cuerpo_c[1] - 6, 27, 10)
    for i in range(7):
        x = 28 + i * 6
        GC.gruesa(lz, x, cuerpo_c[1] - 9, x + 2, cuerpo_c[1] - 9 + (5, 8, 6, 9, 7, 5, 4)[i], RAYA, cuerpo)
    lz.pintar(G.elipse(cuerpo_c[0] - 2, cuerpo_c[1] + 7, 17, 3.5) & cuerpo, CREMA, borde=False)
    pata_libre(lz, delanteras[1], 4.8, 3.8)
    pata_libre(lz, traseras[1], 6.0, 3.8, pie_dir=1 if f == 0 else -1)
    cabeza_lado(lz, 17, cuerpo_c[1] - 4, boca="abierta" if f == 0 else "cerrada")
    return lz


def sentado(f, gesto, risa=False):
    """Sentado como gato, de frente: ancas en el piso, las manos juntas adelante y la cola enroscada."""
    lz = GC.lienzo(84, 60)
    sube = f if risa else 0
    for lado in (-1, 1):
        anca = G.elipse(42 + lado * 13, 48, 11, 9)
        GC.bola(lz, anca, NAR, 42 + lado * 13 - 3, 44, 11, 9)
        for y0 in (43, 48):
            GC.gruesa(lz, 42 + lado * 22, y0, 42 + lado * 15, y0 + 2, RAYA, anca)
        mano(lz, 42 + lado * 20, 56.5, 4.8)
    torso = G.elipse(42, 38 - sube, 13, 13)
    GC.bola(lz, torso, NAR, 39, 33 - sube, 13, 13)
    pecho = dentado(42, 40 - sube, 8, 11, 5, 0.16)
    lz.pintar(pecho, CREMA)
    borde_crema(lz, pecho)
    if risa:                                              # una mano en la panza, la otra apoyada
        pierna(lz, (35, 38 - sube), (35.5, 47), (35, 54), 4.8, 4.0)
        mano(lz, 35, 56, 5.4)
        pierna(lz, (52, 33 - sube), (58, 42 - sube), (45, 43 - sube), 5.0, 4.2)
        GC.bola(lz, G.elipse(44, 43 - sube, 5.6, 4.4), NAR, 43, 41 - sube, 5.6, 4.4)
        mano(lz, 43, 45 - sube, 4.6)
    else:
        for lado in (-1, 1):
            pierna(lz, (42 + lado * 8.5, 38), (42 + lado * 9, 48), (42 + lado * 8.5, 54), 4.6, 3.8)
            mano(lz, 42 + lado * 8.5, 56, 5.2)
    cola = G.poligono([(54, 54), (64, 57), (74, 56), (79, 51), (76, 49), (72, 53), (63, 54), (55, 51)])
    lz.pintar(cola, NAR, ("cil", 68, 4))
    lz.pintar(G.elipse(78, 50.5, 2.5, 2.5) & cola, RAYA, borde=False)
    for x in (62, 69):
        GC.raya(lz, G.trazo(x, 53, x + 1, 57), RAYA, cola)
    if risa:
        cabeza(lz, 42, 17 - sube * 2, esc=1.08, gesto="risa")
    else:
        cabeza(lz, 42 + (f * 2 - 1) * (1 if gesto == "mareado" else 0), 20 + f, esc=1.08, gesto=gesto)
    return lz


def echado_frente(f):
    """Rendido de frente: echado con la cabeza baja y el lomo a la vista (para que se le suban encima)."""
    lz = GC.lienzo(84, 60)
    lomo(lz, 42, 22, 19, 9, 6)
    for lado in (-1, 1):
        hombro(lz, 42 + lado * 17, 30, 8, 8.5, lado)
        pierna(lz, (42 + lado * 19, 34), (42 + lado * 26, 46), (42 + lado * 18, 54), 5.8, 4.6)
        mano(lz, 42 + lado * 17, 56, 6.6)
    cabeza(lz, 42, 40, esc=1.04, gesto="dolor" if f else "rendido")
    return lz


def echado(f):
    """Rendido, echado de perfil (mirando a la izquierda) para que se le puedan subir al lomo.
    f=0 jadeando; f=1 cuando le clavan el chute (gruñe de dolor)."""
    lz = GC.lienzo(84, 60)
    cola = [(66, 48), (74, 52), (82, 51), (84, 48), (80, 47), (74, 49), (66, 44)]
    m = G.poligono(cola)
    lz.pintar(m, NAR, ("cil", 75, 3))
    lz.pintar(G.elipse(83, 49, 2.4, 2.4) & m, RAYA, borde=False)
    pata_libre(lz, [(58, 42), (50, 51), (44, 54)], 5.4, 3.8, 0.78)              # la de atrás, de lejos
    pata_libre(lz, [(30, 42), (20, 50), (12, 54)], 4.4, 3.6, 0.78)
    cuerpo = G.elipse(46, 40, 26, 10.5)
    GC.bola(lz, cuerpo, NAR, 41, 34, 26, 10.5)
    for i in range(7):                                       # rayas = barras de audio
        x = 29 + i * 6
        GC.gruesa(lz, x, 31, x + 1.5, 31 + (5, 8, 6, 9, 7, 5, 4)[i], RAYA, cuerpo)
    lz.pintar(G.elipse(45, 47.5, 17, 3) & cuerpo, CREMA, borde=False)
    anca = G.elipse(60, 43, 9, 8)                            # el muslo recogido
    GC.bola(lz, anca, NAR, 57, 40, 9, 8)
    GC.gruesa(lz, 55, 39, 62, 43, RAYA, anca)
    pata_libre(lz, [(62, 47), (55, 53), (49, 55)], 4.0, 3.4)
    pata_libre(lz, [(32, 44), (22, 52), (8, 54)], 4.6, 3.8)                     # la mano estirada adelante
    cabeza_lado(lz, 19, 36 + f, gesto="dolor" if f else "rendido")
    return lz


def tigre(v, f, gesto="normal"):
    """Caminata (4 cuadros) con la cara según el gesto."""
    if v == "frente":
        return de_frente(f, gesto)
    if v == "lado":
        return de_perfil(f, gesto)
    return de_espalda(f)


def garra(v, f):
    if v == "frente":
        return garra_frente(f)
    return garra_lado(f) if v == "lado" else de_espalda(0)


def embiste(v, f):
    if v == "frente":
        return embiste_frente(f)
    return corre_lado(f) if v == "lado" else de_espalda((0, 2)[f])


def salta(v, f):
    """0 = en el aire, se te tira encima; 1 = se agazapa para saltar."""
    if v == "frente":
        return se_lanza() if f == 0 else agazapado()
    return corre_lado(0 if f == 0 else 1) if v == "lado" else de_espalda(0)


def risa(f):
    return sentado(f, None, True)
