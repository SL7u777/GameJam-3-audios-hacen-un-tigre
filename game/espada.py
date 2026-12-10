"""La Espada de la Verdad y el aura del Hey Fit dorado (final de la campaña)."""
import math

import pygame

from .sprites import SOURCE_COLORS

ORO, ACERO, TINTA = (255, 206, 74), (168, 200, 250), (18, 16, 22)
# en píxeles del sprite: separación de a dos y altura de las manos sobre los pies (solo, de a dos)
SEPARA = 30
# dónde queda el mango en cada fila de la hoja (alto / atrás / abajo): (corrimiento en x, altura sobre los pies)
MANGO = {("frente", 1): (0, 50.5), ("izquierda", 1): (-6, 52.5), ("espalda", 1): (7, 34.5),
         ("frente", 2): (0, 48.5), ("izquierda", 2): (0, 52.0), ("espalda", 2): (0, 35.5)}
_CHUTES = {}
LETRAS = ("x.x x.x x.x x.x .x.", "xxx x.. xx. x.. xxx", "xx. x.x xx. x.x x.x", "xx. x.x x.x x.x xx.",
          ".x. x.x xxx x.x x.x", "xx. x.x x.x x.x xx.")                      # V E R D A D


def aura(surf, r, t, fuerza=1.0):
    """Llamaradas doradas que suben alrededor del cuerpo. Se pinta antes que el personaje."""
    late = 1 + 0.07 * math.sin(t * 9) + 0.04 * math.sin(t * 23)        # respira y vibra, nunca quieta
    alto, ancho = r.h * 1.32 * late, r.w * 1.9 * (2 - late)
    capa = pygame.Surface((int(ancho * 1.5), int(alto * 1.5)), pygame.SRCALPHA)
    cx, pie = capa.get_width() / 2, capa.get_height() - r.h * 0.22
    for escala, color, alfa, fase in ((1.0, (255, 170, 20), 150, 0.0), (0.78, (255, 218, 45), 200, 1.9),
                                      (0.54, (255, 250, 180), 215, 3.7)):
        w, h = ancho * escala / 2, alto * escala
        pts = [(cx - w * 0.45, pie)]
        n = 14
        mece = math.sin(t * 5 + fase) * w * 0.08                     # la llama ondea hacia los lados
        for i in range(n + 1):
            a = math.pi * (1 - i / n)
            sube = (t * 3.2 + i * 0.37 + fase) % 1.0                  # las puntas suben y se renuevan
            lengua = (i % 2) * (0.1 + 0.3 * math.sin(math.pi * sube) + 0.08 * math.sin(t * 31 + i * 2.3 + fase))
            alza = math.sin(a)
            pts.append((cx + math.cos(a) * w * (1 + lengua * 0.6) + mece * alza,
                        pie - alza * h * (0.72 + lengua * 1.1) - h * 0.1))
        pts.append((cx + w * 0.45, pie))
        pygame.draw.polygon(capa, (*color, int(alfa * fuerza)), pts)
        if escala == 1.0:                            # borde encendido de la llamarada
            pygame.draw.lines(capa, (255, 238, 110, int(240 * fuerza)), False, pts, max(2, r.w // 16))
    pygame.draw.ellipse(capa, (255, 220, 90, int(110 * fuerza)), (cx - ancho * 0.45, pie - r.h * 0.1, ancho * 0.9,
                                                                  r.h * 0.22))
    for i in range(9):                               # chispas alargadas que suben, cada una a su ritmo
        k = (t * (1.6 + 0.25 * (i % 3)) + i * 0.37) % 1.0
        x = cx + math.sin(i * 2.4 + k * 2) * ancho * 0.38
        y = pie - k * alto
        pygame.draw.line(capa, (255, 250, 200, int(230 * (1 - k) * fuerza)), (x, y), (x, y - r.h * 0.16),
                         max(2, r.w // 14))
    for i in range(4):                               # lenguas que se desprenden por arriba
        k = (t * 1.3 + i * 0.25) % 1.0
        x = cx + math.sin(i * 1.7 + t * 2) * ancho * 0.18
        y = pie - alto * (0.75 + 0.45 * k)
        rad = max(2, int(r.w * 0.12 * (1 - k)))
        pygame.draw.circle(capa, (255, 214, 60, int(170 * (1 - k) * fuerza)), (int(x), int(y)), rad)
    surf.blit(capa, (int(r.centerx - cx), int(r.bottom - pie)))


def _tono(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def _hoja(largo, t, completa, rota):
    """La espada parada, dibujada a la escala de los personajes. Devuelve (imagen, mango dentro de ella)."""
    ancho, alto = 31, largo + 24
    s = pygame.Surface((ancho, alto), pygame.SRCALPHA)
    cx, my = ancho // 2, alto - 10
    apagada = rota and int(t * 11) % 5 == 0
    base = tuple(int(a + (b - a) * completa) for a, b in zip(ACERO, ORO))
    if apagada:
        base = _tono(base, 0.6)
    w = 3 if completa < 0.5 else 4
    pie, punta = my - 6, my - 6 - largo
    if rota:
        forma = [(cx - w, pie), (cx - w, punta + 2), (cx - 1, punta), (cx, punta + 11), (cx + 2, punta + 7),
                 (cx + w, punta + 15), (cx + w, pie)]
    else:
        forma = [(cx - w, pie), (cx - w, punta + w + 2), (cx, punta), (cx + w, punta + w + 2), (cx + w, pie)]
    pulso = int(t * 6) % 2
    for grosor, alfa in ((9 + 2 * pulso, 45), (5, 90)):                       # halo
        pygame.draw.polygon(s, (*base, int(alfa * (0.5 + 0.5 * completa))), forma, grosor)
    pygame.draw.polygon(s, base, forma)
    sombra = 16 if rota else 10
    pygame.draw.rect(s, _tono(base, 0.74), (cx + 1, punta + sombra, w - 1, max(0, pie - punta - sombra)))
    pygame.draw.polygon(s, TINTA, forma, 1)
    if completa >= 1.0:
        y = punta + 12
        for letra in LETRAS:
            for j, fila in enumerate(letra.split()):
                for i, c in enumerate(fila):
                    if c == "x" and y + j < pie:
                        s.set_at((cx - 1 + i, y + j), (112, 66, 6))
            y += 6
    else:
        pygame.draw.line(s, (255, 255, 255), (cx - 1, pie - 1), (cx - 1, punta + sombra))
    if rota:                                          # rajaduras
        for y in (pie - largo // 3, pie - largo * 2 // 3):
            pygame.draw.lines(s, TINTA, False, [(cx - w, y), (cx, y + 3), (cx - 1, y + 4), (cx + w, y + 7)], 1)
    pygame.draw.rect(s, TINTA, (cx - 9, my - 7, 19, 5))                       # guarda
    pygame.draw.rect(s, (232, 178, 52), (cx - 8, my - 6, 17, 3))
    pygame.draw.rect(s, (255, 226, 130), (cx - 8, my - 6, 17, 1))
    for dx, col in zip((-7, 0, 7), SOURCE_COLORS.values()):                  # una gema por fuente oficial
        pygame.draw.rect(s, TINTA, (cx + dx - 2, my - 8, 5, 6))
        pygame.draw.rect(s, col, (cx + dx - 1, my - 7, 3, 4))
        s.set_at((cx + dx - 1, my - 7), (255, 255, 255))
    pygame.draw.rect(s, TINTA, (cx - 3, my + 3, 7, 5))                        # pomo (el mango lo tapan las manos)
    pygame.draw.rect(s, (232, 178, 52), (cx - 2, my + 4, 5, 3))
    return s, (cx, my)


def dibujar(surf, mango, ang, largo, px, t, completa=0.0, rota=False):
    """Espada con el mango en `mango`, inclinada `ang` radianes (0 = arriba). `largo` va en píxeles del sprite y
    `px` es lo que mide uno de ellos en pantalla. Devuelve la punta."""
    img, (cx, my) = _hoja(int(largo), t, completa, rota)
    dx, dy = cx + 0.5 - img.get_width() / 2, my + 0.5 - img.get_height() / 2
    if ang:
        img = pygame.transform.rotate(img, -math.degrees(ang))
        dx, dy = dx * math.cos(ang) - dy * math.sin(ang), dx * math.sin(ang) + dy * math.cos(ang)
    img = pygame.transform.scale(img, (max(1, round(img.get_width() * px)), max(1, round(img.get_height() * px))))
    centro = (mango[0] - dx * px, mango[1] - dy * px)
    surf.blit(img, img.get_rect(center=(round(centro[0]), round(centro[1]))))
    alcance = (int(largo) + 6) * px
    punta = (mango[0] + math.sin(ang) * alcance, mango[1] - math.cos(ang) * alcance)
    if completa >= 1.0 and not rota:                 # chispas cuadradas que suben por la hoja
        lado = max(2, round(px))
        for i in range(6):
            k = (t * 1.3 + i / 6) % 1.0
            s = 0.15 + 0.8 * ((i * 0.37) % 1.0)
            x = mango[0] + (punta[0] - mango[0]) * s + (9 if i % 2 else -9) * px
            y = mango[1] + (punta[1] - mango[1]) * s - k * 14 * px
            pygame.draw.rect(surf, (255, 244, 170), (int(x), int(y), lado, lado * 2))
    return punta


def chute(col):
    """El chute: un cuchillito de luz en pixel art, apuntando hacia arriba (la empuñadura abajo)."""
    if col in _CHUTES:
        return _CHUTES[col]
    s = pygame.Surface((11, 28), pygame.SRCALPHA)
    claro = tuple(min(255, int(v * 0.55 + 120)) for v in col)
    pygame.draw.polygon(s, TINTA, [(5, 0), (8, 4), (8, 18), (2, 18), (2, 4)])
    pygame.draw.polygon(s, claro, [(5, 1), (7, 4), (7, 17), (3, 17), (3, 4)])
    pygame.draw.line(s, _tono(claro, 0.8), (6, 5), (6, 17))
    pygame.draw.line(s, (255, 255, 255), (5, 2), (5, 16))
    pygame.draw.rect(s, TINTA, (0, 18, 11, 3))
    pygame.draw.rect(s, (232, 178, 52), (1, 18, 9, 2))
    pygame.draw.rect(s, col, (4, 18, 3, 2))
    pygame.draw.rect(s, TINTA, (3, 21, 5, 6))
    pygame.draw.rect(s, (130, 82, 46), (4, 21, 3, 5))
    pygame.draw.rect(s, (232, 178, 52), (4, 26, 3, 1))
    _CHUTES[col] = s
    return s


def dibujar_chute(surf, mano, u, col, esc, crece=1.0):
    """Chute con la empuñadura en `mano`, apuntando en la dirección `u` (en pantalla)."""
    if crece <= 0.02:
        return
    img = chute(col)
    k = max(1.0, 2.2 * esc) * crece
    img = pygame.transform.scale(img, (max(1, round(img.get_width() * k)), max(1, round(img.get_height() * k))))
    ang = math.atan2(u[0], -u[1])
    img = pygame.transform.rotate(img, -math.degrees(ang))
    agarre = 23.5 * k - 14 * k                 # del centro de la imagen a la empuñadura (hacia abajo)
    cx, cy = mano[0] + u[0] * agarre, mano[1] + u[1] * agarre
    halo = pygame.Surface((int(30 * k), int(30 * k)), pygame.SRCALPHA)
    pygame.draw.circle(halo, (*col, 70), (halo.get_width() // 2,) * 2, halo.get_width() // 2)
    punta = (mano[0] + u[0] * 23 * k, mano[1] + u[1] * 23 * k)
    surf.blit(halo, halo.get_rect(center=(int(punta[0]), int(punta[1]))))
    surf.blit(img, img.get_rect(center=(int(cx), int(cy))))


CORTES = (((0.30, 0.28), (0.70, 0.70), 0.18), ((0.68, 0.32), (0.36, 0.74), -0.14))


def tajos(surf, r, t, col=ORO, edad=9.0):
    """Cortes de luz en medialuna sobre el Tigre: se abren rápido, laten y sueltan chispas."""
    capa = pygame.Surface(r.size, pygame.SRCALPHA)
    ancho = max(3.0, r.w * 0.035)
    for i, (a, b, curva) in enumerate(CORTES):
        k = min(1.0, max(0.0, (edad - i * 0.08) / 0.14))
        if k <= 0:
            continue
        ax, ay, bx, by = r.w * a[0], r.h * a[1], r.w * b[0], r.h * b[1]
        dx, dy = bx - ax, by - ay
        largo = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / largo, dx / largo
        cx, cy = (ax + bx) / 2 + nx * largo * curva, (ay + by) / 2 + ny * largo * curva
        pts = []
        for j in range(17):
            u = j / 16 * k
            x = (1 - u) ** 2 * ax + 2 * u * (1 - u) * cx + u * u * bx
            y = (1 - u) ** 2 * ay + 2 * u * (1 - u) * cy + u * u * by
            pts.append((x, y, math.sin(math.pi * j / 16)))
        late = 0.85 + 0.15 * math.sin(t * 12 + i)
        for grosor, c, alfa in ((2.6, col, 70), (1.0, col, 255), (0.35, (255, 255, 255), 255)):
            arriba = [(x + nx * ancho * w * grosor, y + ny * ancho * w * grosor) for x, y, w in pts]
            abajo = [(x - nx * ancho * w * grosor, y - ny * ancho * w * grosor) for x, y, w in pts[::-1]]
            pygame.draw.polygon(capa, (*c, int(alfa * late)), arriba + abajo)
        for j in range(5):                                    # chispas que suben desde el corte
            fase = (t * 0.9 + j * 0.21 + i * 0.37) % 1.0
            x, y, _ = pts[int(2 + j * 3) % len(pts)]
            lado = max(2, int(ancho * 0.6))
            pygame.draw.rect(capa, (*col, int(255 * (1 - fase))), (int(x), int(y - fase * r.h * 0.18), lado, lado))
    surf.blit(capa, r)


def garras(surf, centro, esc, tt, espejo=False, dur=0.6):
    """Zarpazo: tres arañazos curvos que se dibujan con el barrido, brillan, sueltan chispas y se apagan."""
    if tt >= dur:
        return
    k = min(1.0, tt / 0.12)                          # el barrido
    alfa = max(0.0, 1 - max(0.0, tt - 0.18) / (dur - 0.18))
    lado = int(esc * 3.4)
    capa = pygame.Surface((lado, lado), pygame.SRCALPHA)
    o = lado / 2
    for j in (-1, 0, 1):
        ax, ay = o - esc * 1.05 + j * esc * 0.38, o - esc * 1.1 + j * esc * 0.12
        bx, by = o + esc * 0.95 + j * esc * 0.38, o + esc * 1.05 + j * esc * 0.12
        cx, cy = (ax + bx) / 2 + esc * 0.35, (ay + by) / 2 - esc * 0.3      # se curva hacia afuera
        pts = []
        for i in range(15):
            u = i / 14 * k
            x = (1 - u) ** 2 * ax + 2 * u * (1 - u) * cx + u * u * bx
            y = (1 - u) ** 2 * ay + 2 * u * (1 - u) * cy + u * u * by
            pts.append((x, y, math.sin(math.pi * i / 14)))
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / n, dx / n
        ancho = esc * 0.11 * (1 + 0.3 * (j == 0))
        for grosor, col, a in ((2.4, (200, 20, 30), 110), (1.0, (255, 110, 70), 255), (0.38, (255, 250, 236), 255)):
            arriba = [(x + nx * ancho * w * grosor, y + ny * ancho * w * grosor) for x, y, w in pts]
            abajo = [(x - nx * ancho * w * grosor, y - ny * ancho * w * grosor) for x, y, w in pts[::-1]]
            pygame.draw.polygon(capa, (*col, int(a * alfa)), arriba + abajo)
        if k >= 1:                                   # chispas que saltan del final del arañazo
            for s in range(3):
                f = min(1.0, (tt - 0.12) / 0.3 + s * 0.12)
                x, y, _ = pts[-1]
                px, py = x + (s - 1) * esc * 0.25 * f + esc * 0.3 * f, y + esc * 0.2 * f - esc * 0.4 * f * (1 - f)
                pygame.draw.rect(capa, (255, 220, 150, int(255 * alfa * (1 - f))),
                                 (int(px), int(py), max(2, int(esc * 0.08)), max(2, int(esc * 0.08))))
    if espejo:
        capa = pygame.transform.flip(capa, True, False)
    surf.blit(capa, capa.get_rect(center=(int(centro[0]), int(centro[1]))))
