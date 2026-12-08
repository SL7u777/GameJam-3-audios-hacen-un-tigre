"""La Espada de la Verdad y el aura del Hey Fit dorado (final de la campaña)."""
import math

import pygame

from .sprites import SOURCE_COLORS

ORO, ACERO, TINTA = (255, 206, 74), (168, 200, 250), (18, 16, 22)
# en píxeles del sprite: separación de a dos y altura de las manos sobre los pies (solo, de a dos)
SEPARA, MANOS = 30, (50.5, 48.5)
LETRAS = ("x.x x.x x.x x.x .x.", "xxx x.. xx. x.. xxx", "xx. x.x xx. x.x x.x", "xx. x.x x.x x.x xx.",
          ".x. x.x xxx x.x x.x", "xx. x.x x.x x.x xx.")                      # V E R D A D


def aura(surf, r, t, fuerza=1.0):
    """Llamaradas doradas que suben alrededor del cuerpo. Se pinta antes que el personaje."""
    alto, ancho = r.h * 1.85, r.w * 2.8
    capa = pygame.Surface((int(ancho * 1.4), int(alto * 1.4)), pygame.SRCALPHA)
    cx, pie = capa.get_width() / 2, capa.get_height() - r.h * 0.22
    for escala, color, alfa, fase in ((1.0, (255, 170, 20), 150, 0.0), (0.78, (255, 218, 45), 200, 1.9),
                                      (0.54, (255, 250, 180), 215, 3.7)):
        w, h = ancho * escala / 2, alto * escala
        pts = [(cx - w * 0.45, pie)]
        n = 14
        for i in range(n + 1):
            a = math.pi * (1 - i / n)
            lengua = (i % 2) * (0.16 + 0.12 * math.sin(t * 19 + i * 2.3 + fase))
            alza = math.sin(a)
            pts.append((cx + math.cos(a) * w * (1 + lengua * 0.8),
                        pie - alza * h * (0.72 + lengua * 1.1) - h * 0.1))
        pts.append((cx + w * 0.45, pie))
        pygame.draw.polygon(capa, (*color, int(alfa * fuerza)), pts)
        if escala == 1.0:                            # borde encendido de la llamarada
            pygame.draw.lines(capa, (255, 238, 110, int(240 * fuerza)), False, pts, max(2, r.w // 16))
    pygame.draw.ellipse(capa, (255, 220, 90, int(110 * fuerza)), (cx - ancho * 0.45, pie - r.h * 0.1, ancho * 0.9,
                                                                  r.h * 0.22))
    for i in range(7):                               # chispas alargadas que suben
        k = (t * 1.7 + i * 0.37) % 1.0
        x = cx + math.sin(i * 2.4) * ancho * 0.4
        y = pie - k * alto
        pygame.draw.line(capa, (255, 250, 200, int(230 * (1 - k) * fuerza)), (x, y), (x, y - r.h * 0.16),
                         max(2, r.w // 14))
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
