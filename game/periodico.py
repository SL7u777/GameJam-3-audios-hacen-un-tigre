"""Pausa como portada de periódico: «El Rumor de Hoy» con una noticia graciosa del personaje que juegas,
noticias cortas al costado, un sello de PAUSA y las opciones como avisos clasificados.
La portada se arma una vez al pausar; por cuadro solo se pegan la portada y las opciones."""
import math
import os
import random

import pygame

from . import settings as S
from .sprites import ASSETS, SOURCE_COLORS

PAPEL, TINTA, ROJO = (240, 234, 218), (34, 30, 30), (176, 28, 34)
GIRO, SELLO = 0.6, 0.68                  # la portada gira hasta GIRO; el sello cae en SELLO
OPCIONES = (("ESC", "Continuar"), ("R", "Reiniciar el día"), ("M", "Volver al menú"))
TITULARES = {
    "chais": ("¡ENCUENTRAN A CHAIS DORMIDO EN EL CÉSPED!",
              "Asegura que solo «descansaba los ojos» antes del examen."),
    "crackpi": ("¡UN PERRO PERSIGUE A CRACKPI POR TODA LA UNI!",
                "Testigos dicen que el perro solo quería jugar."),
    "willy": ("¡EL PIE DE MANZANA DE WILLY CONQUISTA LA UNI!",
              "La cola ya llega hasta el Rectorado."),
    "edy": ("¡EDY ATAJA UN PENAL... CON LA CARA!",
            "«Fue a propósito», declaró después."),
    "darcy": ("¡DARCY APUESTA SUS PLANCHAS Y LAS PIERDE!",
              "«La próxima sí», insiste."),
    "rydel": ("¡RYDEL GILEA A DANNA EN VEZ DE ESTUDIAR!",
              "Ella ni lo miró. Él asegura que «fue un avance»."),
}
BREVES = (                       # (de quién habla, sección, texto)
    ("willy", "GASTRONOMÍA", "El pie de manzana de Willy, elegido el más rico del campus por tercer año seguido."),
    ("rydel", "ACADÉMICO", "El grupo de Rydel jura que esta vez sí estudió. Nadie les cree."),
    ("edy", "DEPORTES", "Edy promete patear pelotas solo a los monstruos. «Bueno, casi siempre»."),
    ("crackpi", "MASCOTAS", "Manchas sigue invicto como el perro más querido de la UNI."),
    ("darcy", "APUESTAS", "Darcy apostó a que el Tigre no existía. Perdió."),
    ("", "ENCUESTA", "9 de cada 10 estudiantes reenviaron el audio sin escucharlo entero."),
)


def _sepia(img):
    img = img.copy()
    img.fill((236, 214, 176), special_flags=pygame.BLEND_RGB_MULT)
    return img


_POSES = {}


def _pose(nombre):
    """Pose propia de la foto (assets/personajes/fotos, las genera tools/generar_fotos.py)."""
    if nombre not in _POSES:
        _POSES[nombre] = pygame.image.load(os.path.join(ASSETS, "personajes", "fotos", nombre + ".png"))
    return _POSES[nombre]


def _gota(s, x, y, c=(150, 210, 250)):
    pygame.draw.polygon(s, c, [(x, y - 3), (x - 2, y + 1), (x + 2, y + 1)])
    pygame.draw.circle(s, c, (x, y + 1), 2)
    s.set_at((x - 1, y), (240, 250, 255))


def _pasto(s, rnd, y0=0):
    w, h = s.get_size()
    s.fill((98, 150, 70), (0, y0, w, h - y0))
    for _ in range((h - y0) * w // 12):
        x, y = rnd.randrange(w), rnd.randrange(y0, h)
        c = rnd.choice(((80, 128, 58), (120, 172, 86), (88, 138, 62)))
        s.fill(c, (x, y, 1, 2))


def _pelota(s, cx, cy, rx, ry):
    caja = pygame.Rect(0, 0, 2 * rx + 1, 2 * ry + 1)
    caja.center = (cx, cy)
    pygame.draw.ellipse(s, (250, 250, 246), caja)
    pygame.draw.ellipse(s, TINTA, caja, 1)
    pygame.draw.polygon(s, TINTA, [(cx, cy - 2), (cx + 2, cy - 1), (cx + 1, cy + 2), (cx - 1, cy + 2), (cx - 2, cy - 1)])
    for dx, dy in ((0, -ry), (rx, -1), (-rx, 0), (rx - 2, ry - 1), (-rx + 2, ry - 1)):
        x, y = cx + dx * 0.8, cy + dy * 0.8
        pygame.draw.circle(s, TINTA, (round(x), round(y)), 1)
    s.fill((200, 200, 196), (cx - rx + 2, cy + 1, 2, ry - 2))


def _girado(img, ang, punto):
    """Dónde cae un punto (x, y) de img cuando se gira ang grados (como pygame.transform.rotate)."""
    r = math.radians(ang)
    cx, cy = img.get_width() / 2, img.get_height() / 2
    x, y = punto[0] - cx, punto[1] - cy
    g = pygame.transform.rotate(img, ang)
    return g, (x * math.cos(r) + y * math.sin(r) + g.get_width() / 2, -x * math.sin(r) + y * math.cos(r) + g.get_height() / 2)


def _clamp(v):
    return max(0.0, min(1.0, v))


CICLO_WILLY = 2.4                        # entrega el pie, el cliente se va feliz y la cola avanza un puesto


def _willy(s, sp, t):
    """Willy alza los brazos cuando entrega el pie; mientras espera, se balancea."""
    fase = t % CICLO_WILLY
    willy = sp.willy_celebra[0] if 0.12 < fase < 0.55 else sp.willy["frente"][0]
    s.blit(willy, willy.get_rect(midtop=(34, 46 + (int(t * 3) % 2 if fase > 1.5 else 0))))


def _cola(s, sp, t):
    """La foto de Willy está viva: el pie vuela al primero de la fila, ese se va festejando y los demás avanzan."""
    fase, n = t % CICLO_WILLY, int(t // CICLO_WILLY)
    u = _clamp((fase - 0.6) / 0.9)
    u = u * u * (3 - 2 * u)
    gente = []
    for g in range(n, n + 11):
        c = g - n - u                                                     # puesto en la fila (0 = el que compra)
        if c <= -1:
            continue
        v = (g * 5 + 3) % len(sp.students)
        if c < 0:                                                         # se va con su pie
            img = sp.celebran[v % len(sp.celebran)][0]
            gente.append((c, img, (78 + c * 34, 128 - c * 8), True))
            continue
        hoja = (sp.celular[g % 2] if g % 4 == 3 else sp.students[v])["izquierda"]
        camina = 0 < u < 1 and len(hoja) >= 9
        img = hoja[1 + int(t * 14) % 8] if camina else hoja[0]
        gente.append((c, img, (78 + c * 13, 128 - c * 7), c < 0.05 and fase > 0.55))
    for c, img, (x, y), con_pie in sorted(gente, key=lambda p: -p[0]):
        pygame.draw.ellipse(s, (170, 162, 146), (x - 9, y - 3, 18, 5))
        r = img.get_rect(midbottom=(round(x), round(y)))
        s.blit(img, r)
        if con_pie:
            pygame.draw.ellipse(s, (150, 96, 50), (r.right - 8, r.y + 22, 10, 5))
    k = _clamp((fase - 0.15) / 0.4)                                       # el pie vuela del mostrador a sus manos
    if 0 < k < 1:
        x, y = 34 + (64 - 34) * k, 80 + (100 - 80) * k - math.sin(math.pi * k) * 14
        pygame.draw.ellipse(s, (150, 96, 50), (round(x) - 5, round(y) - 2, 10, 5))
        pygame.draw.ellipse(s, (214, 160, 90), (round(x) - 4, round(y) - 3, 8, 3))


def _escena(sp, pj, F, t=0.0):
    """La foto en pixel art a tamaño nativo; se agranda a 300x279 y se le ponen los textos."""
    s = pygame.Surface({"chais": (75, 70), "willy": (150, 140)}.get(pj, (100, 93)))
    carteles = []
    rnd = random.Random(pj)
    textos = []
    if pj == "chais":                                        # echado en el césped: respira, suben las Z, pasa una mariposa
        _pasto(s, rnd)
        pygame.draw.ellipse(s, (70, 110, 52), (44, -14, 46, 28))                     # sombra del árbol
        for _ in range(7):
            x, y = rnd.randrange(4, 72), rnd.randrange(24, 68)
            s.set_at((x, y), (250, 240, 120)); s.set_at((x + 1, y), (250, 250, 250))
        cuerpo = _pose("chais")
        r = cuerpo.get_rect(center=(38, 42))
        pygame.draw.ellipse(s, (74, 118, 54), r.inflate(-4, -10).move(2, 6))
        almohada = pygame.Rect(r.x - 5, r.centery - 9, 12, 18)
        pygame.draw.rect(s, (48, 48, 58), almohada, border_radius=4)                 # la mochila de almohada
        pygame.draw.rect(s, TINTA, almohada, 1, border_radius=4)
        s.blit(cuerpo, r.move(0, -1 if t % 2.4 < 1.2 else 0))
        lib = pygame.Rect(r.right - 16, r.bottom + 2, 11, 8)                         # los apuntes, abandonados
        pygame.draw.rect(s, (246, 244, 236), lib)
        pygame.draw.rect(s, TINTA, lib, 1)
        pygame.draw.line(s, TINTA, lib.midtop, lib.midbottom)
        mx, my = 56 + math.sin(t * 0.9) * 12, 14 + math.sin(t * 1.7) * 6              # la mariposa
        ala = 2 if int(t * 10) % 2 else 1
        for dx in (-ala, ala):
            pygame.draw.ellipse(s, (250, 200, 80), (round(mx) + (dx - 2 if dx < 0 else dx), round(my) - 2, 3, 3))
        s.set_at((round(mx), round(my)), TINTA)
        for i in range(3):
            ph = (t * 0.5 + i / 3) % 1
            if ph < 0.85:
                textos.append(("z" if ph < 0.4 else "Z", int(18 + ph * 30), (r.x + 6 + ph * 18, r.y - ph * 18)))
    elif pj == "edy":                                        # el pelotazo, en bucle: llega, ¡PUM!, rebota
        a = t % 1.8
        s.fill((214, 214, 208), (0, 0, 100, 62))
        for k in range(0, 100, 5):
            pygame.draw.line(s, (180, 180, 176), (k, 6), (k, 62))
        for k in range(6, 62, 5):
            pygame.draw.line(s, (180, 180, 176), (0, k), (100, k))
        _pasto(s, rnd, 62)
        pygame.draw.rect(s, (250, 250, 246), (0, 3, 100, 4))
        pygame.draw.line(s, TINTA, (0, 7), (100, 7))
        pygame.draw.line(s, (250, 250, 246), (0, 74), (100, 74), 2)
        cuerpo, cara = _girado(_pose("edy"), 12, (19, 19))
        r = cuerpo.get_rect(midbottom=(44, 90))
        bx, by = int(r.x + cara[0] + 9), int(r.y + cara[1] - 1)
        golpe = 0.35 <= a < 1.5
        pygame.draw.ellipse(s, (74, 118, 54), (r.x + 6, r.bottom - 5, r.w - 12, 6))
        if golpe:
            s.blit(cuerpo, r.move((1 if int(t * 30) % 2 else -1) if a < 0.7 else 0, 0))
        else:                                                                         # listo para atajar
            listo = sp.bryan_pose["arquero"][1]
            s.blit(listo, listo.get_rect(midbottom=(44, 90)))
        if a < 0.35:                                                                  # viene volando
            k = a / 0.35
            x = round(112 + (bx - 112) * k)
            for j in range(3):
                pygame.draw.line(s, (120, 120, 116), (x + 9, by - 3 + j * 3), (x + 20 + j * 3, by - 3 + j * 3))
            _pelota(s, x, by, 6, 6)
        elif a < 0.95:
            k = (a - 0.35) / 0.6
            if k < 0.6:
                for g in range(0, 360, 45):                                           # el golpe
                    v = pygame.math.Vector2(1, 0).rotate(g)
                    d = 8 + k * 6
                    pygame.draw.line(s, (250, 214, 60), (bx - 5 + v.x * d, by + v.y * d), (bx - 5 + v.x * (d + 3), by + v.y * (d + 3)))
            _pelota(s, round(bx + k * 50), round(by - math.sin(k * math.pi * 0.8) * 30 - k * 10), 6, 7 if k < 0.15 else 6)
        if golpe:
            _gota(s, int(r.x + cara[0] - 9), int(r.y + cara[1] - 6 + (a - 0.35) * 8))
            textos = [("¡PUM!", int(34 + max(0.0, 0.6 - a) * 30), (bx + 12, by - 22))]
    elif pj == "crackpi":                                    # la persecución: el fondo corre, ellos también
        dx = (t * 60) % 30
        s.fill((160, 74, 60), (0, 0, 100, 44))
        for y in range(4, 44, 4):
            pygame.draw.line(s, (138, 60, 50), (0, y), (100, y))
        for x in range(-30, 100, 30):
            wx = round(x + dx)
            pygame.draw.rect(s, (170, 200, 214), (wx, 10, 20, 16))
            pygame.draw.rect(s, TINTA, (wx, 10, 20, 16), 1)
            pygame.draw.line(s, TINTA, (wx + 10, 10), (wx + 10, 25))
        s.fill((198, 188, 170), (0, 44, 100, 49))
        for x in range(-12, 112, 12):
            pygame.draw.line(s, (176, 166, 150), (round(x + dx * 0.8), 44), (round(x + dx * 0.8) - 6, 93))
        pygame.draw.line(s, TINTA, (0, 44), (100, 44))
        paso = int(t * 9) % 2
        pj_img = _pose("crackpi_1" if paso else "crackpi")
        r = pj_img.get_rect(midbottom=(32, 90 - paso))
        perro = pygame.transform.scale_by(sp.manchas["izquierda"][int(t * 10) % 3], 1.25)
        rp = perro.get_rect(midbottom=(round(78 + math.sin(t * 3) * 3), 90 - int(t * 10) % 2))
        for i in range(3):                                                            # polvo que queda atrás
            ph = (t * 2.5 + i / 3) % 1
            for e in (r, rp):
                x, y = round(e.right - 2 + ph * 14), round(e.bottom - 3 - ph * 3)
                pygame.draw.circle(s, (226, 220, 206), (x, y), round(2 + ph * 2))
        for k in range(4):
            y = r.y + 22 + k * 6
            pygame.draw.line(s, (130, 122, 110), (r.right + 3, y), (r.right + 14 - k * 2, y))
        for e in (r, rp):
            pygame.draw.ellipse(s, (150, 142, 128), (e.x + 3, e.bottom - 4, e.w - 6, 5))
        s.blit(perro, rp)
        s.blit(pj_img, r)
        for i in range(3):                                                            # el sudor salta hacia atrás
            ph = (t * 2 + i / 3) % 1
            _gota(s, round(r.right - 4 + ph * 12), round(r.y + 4 - math.sin(ph * math.pi) * 6 + ph * 10))
        textos = [("¡AUXILIO!", 26, (r.centerx + 3, 9))]
        if t % 0.8 < 0.5:
            textos.append(("¡GUAU!", 32, (76, rp.y - 11)))
    elif pj == "darcy":                                      # el trilero baraja; Darcy suda; ¡no era la del medio!
        a = t % 2.8
        s.fill((96, 76, 70))
        pygame.draw.polygon(s, (130, 108, 92), [(42, 8), (58, 8), (86, 60), (14, 60)])                 # la luz
        pygame.draw.polygon(s, (60, 56, 60), [(44, 0), (56, 0), (60, 8), (40, 8)])
        cuerpo = _pose("darcy")
        nervios = 1 if a > 1.9 and int(t * 16) % 2 else 0
        r = cuerpo.get_rect(midbottom=(50 + nervios, 64))
        s.blit(cuerpo, r)
        pygame.draw.rect(s, (54, 112, 74), (0, 60, 100, 33))                                           # paño verde
        pygame.draw.rect(s, (120, 80, 50), (0, 58, 100, 4))
        pygame.draw.line(s, TINTA, (0, 58), (100, 58))
        xs = [30, 45, 60]
        mano = (90, 78)
        for i0, (ca, cb) in enumerate(((0, 2), (0, 1), (1, 2))):                     # tres cambios de lugar
            k = _clamp((a - i0 * 0.6) / 0.5)
            if 0 < k < 1:
                xa, xb = xs[ca], xs[cb]
                xs[ca], xs[cb] = xa + (xb - xa) * k, xb + (xa - xb) * k
                mano = (round(xs[ca]) + 2, 70)
        for i, x in enumerate(xs):
            c = pygame.Rect(round(x), 72, 10, 13)
            alto = c.move(0, -3) if 0 < (a % 0.6) < 0.5 and a < 1.8 and i != 1 else c
            pygame.draw.rect(s, (250, 248, 240), alto)
            revela = i == 1 and a > 1.9
            pygame.draw.rect(s, (250, 248, 240) if revela else (176, 40, 48), alto.inflate(-4, -4))
            pygame.draw.rect(s, TINTA, alto, 1)
            if revela:                                                                # la del medio: ¡no era!
                pygame.draw.line(s, (176, 40, 48), (alto.x + 2, alto.y + 3), (alto.right - 3, alto.bottom - 4), 2)
                pygame.draw.line(s, (176, 40, 48), (alto.right - 3, alto.y + 3), (alto.x + 2, alto.bottom - 4), 2)
        for k in range(3):                                                            # sus planchas, al centro
            p = pygame.Rect(66 - k, 62 + k * 2, 18, 7)
            pygame.draw.rect(s, (214, 226, 236), p)
            pygame.draw.rect(s, TINTA, p, 1)
            pygame.draw.line(s, (120, 150, 190), (p.x + 3, p.centery), (p.right - 4, p.centery))
        for x, y in ((14, 66), (19, 68), (16, 71)):                                   # monedas
            pygame.draw.circle(s, (232, 190, 70), (x, y), 3)
            pygame.draw.circle(s, TINTA, (x, y), 3, 1)
        pygame.draw.ellipse(s, (226, 172, 132), (mano[0] - 4, mano[1] - 2, 14, 9))   # la mano del trilero
        pygame.draw.ellipse(s, TINTA, (mano[0] - 4, mano[1] - 2, 14, 9), 1)
        for i, (dx, dy) in enumerate(((-3, 6), (r.w + 2, 8), (r.w + 4, 2))):          # el sudor cae
            _gota(s, r.x + dx, round(r.y + dy + ((t * 1.5 + i / 3) % 1) * 10))
        textos = [("¡VA TODO!", 28, (22, 14))] if a < 1.9 else [("¡NOOO!", 30, (22, 14))]
    elif pj == "willy":                                      # la cola para el pie de manzana
        s.fill((150, 196, 226), (0, 0, 150, 40))
        s.fill((196, 188, 170), (0, 40, 150, 100))
        for x in range(0, 150, 14):
            pygame.draw.line(s, (178, 170, 154), (x, 40), (x - 20, 140))
        for y in (58, 84, 116):
            pygame.draw.line(s, (178, 170, 154), (0, y), (150, y))
        local = pygame.Rect(2, 14, 64, 92)
        pygame.draw.rect(s, (235, 200, 60), local)                                     # la bodega, como en el juego
        pygame.draw.rect(s, TINTA, local, 1)
        pygame.draw.rect(s, (60, 46, 40), (8, 50, 52, 36))                             # el hueco de atención
        _willy(s, sp, t)
        for i in range(9):                                                             # toldo a rayas
            pygame.draw.rect(s, (200, 40, 44) if i % 2 == 0 else (250, 240, 220), (i * 8, 38, 8, 10))
        pygame.draw.line(s, TINTA, (0, 48), (72, 48))
        pygame.draw.rect(s, (250, 230, 120), (6, 18, 56, 16))
        pygame.draw.rect(s, (180, 30, 30), (6, 18, 56, 16), 2)
        pygame.draw.rect(s, (150, 100, 60), (0, 84, 70, 8))                            # el mostrador
        pygame.draw.line(s, TINTA, (0, 84), (70, 84))
        for x in (10, 26, 50):                                                         # pies de manzana
            pygame.draw.ellipse(s, (150, 96, 50), (x, 80, 12, 6))
            pygame.draw.ellipse(s, (214, 160, 90), (x + 1, 79, 10, 4))
        pygame.draw.rect(s, (130, 86, 50), (0, 92, 70, 14))
        _cola(s, sp, t)
        carteles = [("DONDE WILLY", 17, (180, 30, 30), (34, 26))]
        fase = t % CICLO_WILLY
        textos = [("¡SIGUIENTE!", 20, (40, 7))] if fase < 0.12 or fase > 1.5 else []
    elif pj == "rydel":                                      # Rydel gilea a Danna; ella ni lo mira
        _pasto(s, rnd, 46)
        s.fill((180, 172, 160), (0, 0, 100, 46))
        for y in range(5, 46, 7):
            pygame.draw.line(s, (164, 156, 144), (0, y), (100, y))
        pygame.draw.rect(s, (120, 90, 60), (0, 24, 100, 5))                           # la baranda del jardín
        for x in range(4, 100, 12):
            pygame.draw.rect(s, (104, 76, 50), (x, 29, 3, 17))
        pygame.draw.line(s, TINTA, (0, 46), (100, 46))
        libro = pygame.Rect(4, 76, 18, 12)                                            # los apuntes, abandonados
        pygame.draw.rect(s, (60, 90, 150), libro)
        pygame.draw.rect(s, TINTA, libro, 1)
        for nombre, x in (("rydel", 40), ("danna", 74)):
            img = _pose(nombre)
            pygame.draw.ellipse(s, (74, 118, 54), (x - 11, 85, 22, 6))
            r = img.get_rect(midbottom=(x, 89 - (int(t * 2.5) % 2 if nombre == "rydel" else 0)))
            s.blit(img, r)
            if nombre == "rydel":                                                     # la flor que le ofrece
                fx, fy = r.right + 1, r.y + 30
                pygame.draw.line(s, (60, 130, 60), (fx - 4, fy + 4), (fx, fy), 1)
                pygame.draw.circle(s, (220, 40, 60), (fx + 1, fy - 1), 3)
                pygame.draw.circle(s, TINTA, (fx + 1, fy - 1), 3, 1)
                for i in range(3):                                                    # corazones que suben
                    ph = (t * 0.6 + i / 3) % 1
                    hx = round(r.centerx - 8 + i * 7 + math.sin(t * 3 + i) * 2)
                    hy = round(r.y - 2 - ph * 22)
                    if ph < 0.9:
                        pygame.draw.circle(s, (220, 60, 90), (hx - 1, hy), 2)
                        pygame.draw.circle(s, (220, 60, 90), (hx + 2, hy), 2)
                        pygame.draw.polygon(s, (220, 60, 90), [(hx - 3, hy + 1), (hx + 4, hy + 1), (hx + 1, hy + 5)])
        carteles = [("CÁLCULO II", 12, (250, 250, 250), (13, 82))]
        textos = [("¿Estudias o trabajas?", 20, (36, 9)), ("." * (1 + int(t * 1.5) % 3), 34, (88, 26))]
    k = 300 / s.get_width()
    img = pygame.transform.scale(s, (300, 279))
    for txt, n, (x, y) in textos:
        x, y = x * k, y * k
        f = F.get(n, True)
        borde = f.render(txt, True, PAPEL)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
            img.blit(borde, borde.get_rect(center=(x + dx, y + dy)))
        letra = f.render(txt, True, TINTA)
        img.blit(letra, letra.get_rect(center=(x, y)))
    for texto, n, color, (x, y) in carteles:
        c = F.get(n, True).render(texto, True, color)
        img.blit(c, c.get_rect(center=(x * k, y * k)))
    return img


ANIMADAS = ("chais", "edy", "crackpi", "darcy", "willy", "rydel")


def _foto(sp, pj, w, h, F, t=0.0):
    """La foto de la nota: el personaje en su momento vergonzoso, en tonos de periódico."""
    s = pygame.transform.scale(_escena(sp, pj, F, t), (w, h))
    s = _sepia(s)
    pygame.draw.rect(s, TINTA, s.get_rect(), 2)
    return s


def _parrafo(surf, fuente, texto, x, y, ancho, color=TINTA, interlinea=2):
    palabras, linea = texto.split(), ""
    for p in palabras:
        prueba = (linea + " " + p).strip()
        if fuente.size(prueba)[0] > ancho and linea:
            surf.blit(fuente.render(linea, True, color), (x, y))
            y += fuente.get_height() + interlinea
            linea = p
        else:
            linea = prueba
    if linea:
        surf.blit(fuente.render(linea, True, color), (x, y))
        y += fuente.get_height() + interlinea
    return y


class Periodico:
    def __init__(self, play, fondo):
        self.play = play
        F = play.app.fonts_menu
        self.F = F
        self.crudo, self.fondo = fondo, self._borroso(fondo)
        self.t0, self.sonado = pygame.time.get_ticks(), set()          # para la entrada animada
        self.rect = pygame.Rect(0, 0, 900, 650)
        self.rect.center = (S.WIDTH // 2, S.HEIGHT // 2 + 6)
        self.papel = self._portada()
        self.giro = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        self.giro.blit(self.papel, (0, 0))
        self.opciones = [pygame.Rect(self.rect.x + 560, self.rect.y + 470 + i * 52, 310, 44) for i in range(3)]

    @staticmethod
    def _borroso(fondo):
        w, h = fondo.get_size()
        s = pygame.transform.smoothscale(pygame.transform.smoothscale(fondo, (w // 8, h // 8)), (w, h))
        velo = pygame.Surface((w, h))
        velo.set_alpha(140)
        s.blit(velo, (0, 0))
        return s

    def _portada(self):
        play, F, sp = self.play, self.F, self.play.sprites
        w, h = self.rect.size
        s = pygame.Surface((w, h))
        s.fill(PAPEL)
        rnd = random.Random()                                    # cada pausa, otra portada
        for _ in range(900):                                                   # grano del papel
            s.set_at((rnd.randrange(w), rnd.randrange(h)), (228, 220, 202))
        cab = F.get(58, True).render("EL RUMOR DE HOY", True, TINTA)
        s.blit(cab, cab.get_rect(midtop=(w // 2, 12)))
        pygame.draw.line(s, TINTA, (20, 80), (w - 20, 80), 3)
        s.blit(F.get(15).render(self._fecha(), True, TINTA), (24, 86))
        pygame.draw.line(s, TINTA, (20, 108), (w - 20, 108), 1)
        quienes = rnd.sample(list(TITULARES), len(play.jugadores))           # la noticia sale al azar, de cualquiera
        self.principal = quienes[0]
        titulo, bajada = TITULARES.get(quienes[0], TITULARES["chais"])
        y = _parrafo(s, F.get(36, True), titulo, 24, 118, w - 48, ROJO, 0)
        foto = _foto(sp, quienes[0], 300, 280, F)
        s.blit(foto, (24, y + 10))
        self.vivas = [(quienes[0], (24, y + 10), None)] if quienes[0] in ANIMADAS else []
        _parrafo(s, F.get(15), bajada, 24, y + 296, 300)
        x = 350                                       # columna del medio; a la derecha, fuentes y clasificados
        ycol = y + 8
        if len(quienes) > 1:                                                     # en coop: la nota del compañero
            t2, b2 = TITULARES.get(quienes[1], TITULARES["crackpi"])
            mini = pygame.transform.smoothscale(_foto(sp, quienes[1], 300, 280, F), (190, 150))
            s.blit(mini, (x, ycol))
            if quienes[1] in ANIMADAS:
                self.vivas.append((quienes[1], (x, ycol), (190, 150)))
            ycol = _parrafo(s, F.get(16, True), t2, x, ycol + 158, 190, ROJO, 0)
            ycol = _parrafo(s, F.get(14), b2, x, ycol + 4, 190) + 12
        n = 1 if len(quienes) > 1 else 2
        breves = rnd.sample([b for b in BREVES if b[0] not in quienes], n)
        for _, seccion, texto in breves:
            s.blit(F.get(14, True).render(seccion, True, ROJO), (x, ycol))
            ycol = _parrafo(s, F.get(15), texto, x, ycol + 20, 190) + 10
        self._estado(s, x + 210, y + 8)
        pygame.draw.line(s, TINTA, (x - 12, y + 8), (x - 12, h - 20), 1)
        s.blit(F.get(18, True).render("CLASIFICADOS", True, TINTA), (560, 440))
        pygame.draw.line(s, TINTA, (560, 462), (w - 30, 462), 2)
        return s

    def _fecha(self):
        play = self.play
        if hasattr(play, "derrotados"):
            return "Lima, madrugada antes del examen · EDICIÓN PAUSA · S/ 0.50"
        minutos = S.CLOCK_START_MIN + min(1.0, play.time / S.PLAY_SECONDS) * (S.CLOCK_END_MIN - S.CLOCK_START_MIN)
        h, m = int(minutos // 60), int(minutos % 60)
        return f"Lima, martes · {h if h <= 12 else h - 12}:{m:02d} pm · Examen 3:00 pm · EDICIÓN PAUSA · S/ 0.50"

    def _estado(self, s, x, y):
        """El recuadro de la situación: fuentes conseguidas (o los derrotados en SUSTI)."""
        play, F = self.play, self.F
        caja = pygame.Rect(x, y, 300, 150)
        pygame.draw.rect(s, (230, 222, 204), caja)
        pygame.draw.rect(s, TINTA, caja, 2)
        if hasattr(play, "derrotados"):
            s.blit(F.get(16, True).render("EL MARCADOR", True, TINTA), (x + 12, y + 10))
            s.blit(F.get(34, True).render(f"{play.derrotados} derrotados", True, ROJO), (x + 12, y + 40))
            s.blit(F.get(18).render(f"{play.puntos} puntos", True, TINTA), (x + 12, y + 90))
            return
        s.blit(F.get(16, True).render("FUENTES PARA EL RECTOR", True, TINTA), (x + 12, y + 10))
        tiene = set().union(*(q.sources for q in play.jugadores))
        for i, nombre in enumerate(("ENFEN", "SENAMHI", "INDECI")):
            r = pygame.Rect(x + 20 + i * 92, y + 42, 40, 50)
            if nombre in tiene:
                pygame.draw.rect(s, (250, 248, 240), r, border_radius=3)
                pygame.draw.rect(s, SOURCE_COLORS[nombre], (r.x, r.y, r.w, 12), border_radius=3)
                for k in range(3):
                    pygame.draw.line(s, (160, 160, 170), (r.x + 6, r.y + 20 + k * 8), (r.right - 6, r.y + 20 + k * 8))
            else:
                pygame.draw.rect(s, TINTA, r, 2, border_radius=3)
                q = F.get(24, True).render("?", True, TINTA)
                s.blit(q, q.get_rect(center=r.center))
            n = F.get(13, True).render(nombre, True, TINTA)
            s.blit(n, n.get_rect(midtop=(r.centerx, r.bottom + 4)))

    def _sonar(self, nombre, cual, vol=1.0):
        if cual not in self.sonado:
            self.sonado.add(cual)
            self.play.app.audio.play(nombre, vol)

    def draw(self, surf, sel):
        """Entrada de noticiero: la portada llega girando, se estampa el sello y aparecen los clasificados."""
        e = (pygame.time.get_ticks() - self.t0) / 1000
        surf.blit(self.crudo, (0, 0))
        self.fondo.set_alpha(int(255 * min(1.0, e / 0.2)))
        surf.blit(self.fondo, (0, 0))
        if e < GIRO:                                              # gira y crece desde el centro
            self._sonar("wave", "giro", 0.6)
            k = 1 - (1 - e / GIRO) ** 3
            img = pygame.transform.rotozoom(self.giro, (1 - k) * 720, 0.06 + 0.94 * k)
            surf.blit(img, img.get_rect(center=self.rect.center))
            return
        temblor = 3 if SELLO <= e < SELLO + 0.1 else 0                # el golpe del sello sacude la hoja
        rect = self.rect.move(temblor, -temblor)
        sombra = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        sombra.fill((0, 0, 0, 120))
        surf.blit(sombra, rect.move(10, 12))
        surf.blit(self.papel, rect)
        for pj, (fx, fy), tam in self.vivas:                                  # las fotos que se mueven
            img = _foto(self.play.sprites, pj, 300, 280, self.F, e)
            surf.blit(pygame.transform.smoothscale(img, tam) if tam else img, (rect.x + fx, rect.y + fy))
        if e >= SELLO:
            self._sonar("sello", "sello")
            self._sello(surf, min(1.0, (e - SELLO) / 0.16))
        if e < SELLO + 0.12:
            return
        llega = min(1.0, (e - SELLO - 0.12) / 0.25)
        F = self.F
        for i, ((k, txt), r) in enumerate(zip(OPCIONES, self.opciones)):
            r = r.move(int((1 - max(0.0, min(1.0, llega * 1.6 - i * 0.3))) * 90), 0)
            elegido = i == sel
            pygame.draw.rect(surf, (250, 232, 200) if elegido else PAPEL, r)
            pygame.draw.rect(surf, ROJO if elegido else TINTA, r, 3 if elegido else 2)
            tec = F.get(15, True).render(k, True, TINTA)
            caja = pygame.Rect(r.x + 10, r.y + 8, max(40, tec.get_width() + 14), 28)
            pygame.draw.rect(surf, TINTA, caja, 2, border_radius=5)
            surf.blit(tec, tec.get_rect(center=caja.center))
            surf.blit(F.get(22, True).render(txt.upper(), True, ROJO if elegido else TINTA), (caja.right + 12, r.y + 9))
            if elegido:
                pygame.draw.polygon(surf, ROJO, [(r.x - 16, r.centery - 8), (r.x - 6, r.centery), (r.x - 16, r.centery + 8)])

    def _sello(self, surf, k=1.0):
        """Sello rojo de PAUSA: cae grande y se estampa bajo la foto (sin tapar nada)."""
        F = self.F
        txt = F.get(64, True).render("PAUSA", True, (200, 30, 36))
        caja = pygame.Surface((txt.get_width() + 40, txt.get_height() + 16), pygame.SRCALPHA)
        pygame.draw.rect(caja, (200, 30, 36, 255), caja.get_rect(), 6, border_radius=10)
        caja.blit(txt, (20, 8))
        caja.set_alpha(int(215 * k))
        caja = pygame.transform.rotozoom(caja, 12, 2.4 - 1.4 * k)
        surf.blit(caja, caja.get_rect(center=(self.rect.x + 170, self.rect.bottom - 80)))   # bajo la foto: no tapa nada

