"""Sprites pixel-art generados por código (no se necesitan imágenes externas).

Cada sprite se dibuja a baja resolución y luego se escala sin suavizado,
lo que da el look pixel-art que contrasta con los edificios 3D.
"""
import math

import pygame

from . import settings as S

OUTLINE = (28, 22, 30)
SKIN = (205, 150, 110)


def _outline(surf, color=OUTLINE):
    """Agrega un borde de 1 px alrededor de los píxeles opacos."""
    w, h = surf.get_size()
    src = surf.copy()
    for x in range(w):
        for y in range(h):
            if src.get_at((x, y)).a:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src.get_at((nx, ny)).a > 128:
                    surf.set_at((x, y), color)
                    break
    return surf


def _canvas(w, h):
    return pygame.Surface((w, h), pygame.SRCALPHA)


def _dark(c, k=0.75):
    return tuple(int(v * k) for v in c[:3])


# ----------------------------------------------------------------------------
# Personas
# ----------------------------------------------------------------------------
def person(shirt, pants=(50, 70, 120), hair=(40, 28, 24), skin=SKIN, frame=0,
           hat=None, apron=False, backpack=None, book=False, long_hair=False):
    s = _canvas(18, 31)
    # piernas (2 cuadros de animación)
    if frame == 0:
        pygame.draw.rect(s, pants, (5, 23, 3, 6))
        pygame.draw.rect(s, pants, (10, 23, 3, 6))
        pygame.draw.rect(s, (35, 35, 40), (4, 29, 4, 2))
        pygame.draw.rect(s, (35, 35, 40), (10, 29, 4, 2))
    else:
        pygame.draw.rect(s, pants, (4, 23, 3, 5))
        pygame.draw.rect(s, pants, (11, 23, 3, 6))
        pygame.draw.rect(s, (35, 35, 40), (3, 28, 4, 2))
        pygame.draw.rect(s, (35, 35, 40), (11, 29, 4, 2))
    if backpack:
        pygame.draw.rect(s, backpack, (13, 14, 4, 8))
    # cuerpo y brazos
    pygame.draw.rect(s, shirt, (4, 13, 10, 11))
    pygame.draw.rect(s, _dark(shirt), (2, 14, 2, 7))
    pygame.draw.rect(s, _dark(shirt), (14, 14, 2, 7))
    pygame.draw.rect(s, skin, (2, 21, 2, 2))
    pygame.draw.rect(s, skin, (14, 21, 2, 2))
    if apron:
        pygame.draw.rect(s, (240, 240, 235), (5, 15, 8, 9))
        pygame.draw.line(s, (240, 240, 235), (6, 13), (6, 15))
        pygame.draw.line(s, (240, 240, 235), (11, 13), (11, 15))
    if book:
        pygame.draw.rect(s, (150, 40, 40), (12, 17, 5, 5))
        pygame.draw.rect(s, (240, 230, 210), (12, 17, 1, 5))
    # cabeza
    pygame.draw.rect(s, skin, (5, 5, 8, 8))
    pygame.draw.rect(s, hair, (5, 4, 8, 3))
    pygame.draw.rect(s, hair, (5, 6, 1, 3))
    pygame.draw.rect(s, hair, (12, 6, 1, 2))
    if long_hair:
        pygame.draw.rect(s, hair, (4, 6, 2, 8))
        pygame.draw.rect(s, hair, (12, 6, 2, 8))
    s.set_at((7, 9), OUTLINE)
    s.set_at((10, 9), OUTLINE)
    if hat == "fedora":
        pygame.draw.rect(s, (55, 55, 60), (2, 4, 14, 2))
        pygame.draw.rect(s, (65, 65, 72), (5, 0, 8, 5))
        pygame.draw.rect(s, (35, 35, 40), (5, 3, 8, 1))
        s.set_at((12, 1), (60, 120, 200))   # plumita
        s.set_at((13, 1), (200, 60, 120))
    elif hat == "cap":
        pygame.draw.rect(s, S.GUINDA, (5, 3, 8, 3))
        pygame.draw.rect(s, S.GUINDA, (9, 5, 6, 1))
    return _outline(s)


def chais(frame=0):
    """Chais: casaca guinda de la UNI, mochila y zapatillas."""
    return person(S.GUINDA, pants=(45, 60, 110), hair=(30, 22, 18), frame=frame,
                  backpack=(55, 55, 65))


STUDENT_SHIRTS = [
    (70, 110, 170), (200, 170, 70), (90, 90, 95), (160, 80, 140),
    (230, 230, 225), (60, 140, 120), (200, 110, 70), (40, 40, 48),
]
STUDENT_HAIRS = [(40, 28, 24), (20, 16, 14), (90, 60, 30), (60, 40, 30)]


def student(variant, frame=0):
    shirt = STUDENT_SHIRTS[variant % len(STUDENT_SHIRTS)]
    hair = STUDENT_HAIRS[(variant // 3) % len(STUDENT_HAIRS)]
    return person(shirt, hair=hair, frame=frame, long_hair=variant % 3 == 1,
                  backpack=(70, 70, 80) if variant % 2 else None)


def scientist():
    """Homenaje: el profe del sombrero (científico de la Facultad de Ciencias)."""
    return person((40, 55, 95), pants=(40, 50, 85), hair=(170, 170, 170), hat="fedora", book=True)


def montoya():
    """El entrevistador del canal: saco, lentes, canas y micrófono."""
    s = person((52, 56, 70), pants=(45, 45, 55), hair=(200, 200, 200))
    pygame.draw.rect(s, (235, 235, 230), (7, 13, 4, 4))
    pygame.draw.line(s, (150, 30, 40), (9, 14), (9, 19))
    for x, col in ((6, OUTLINE), (7, (170, 205, 230)), (8, OUTLINE), (9, OUTLINE), (10, (170, 205, 230)),
                   (11, OUTLINE)):
        s.set_at((x, 8), col)
    pygame.draw.rect(s, (30, 30, 34), (14, 15, 2, 6))
    pygame.draw.rect(s, (60, 60, 66), (13, 12, 4, 4))
    return s


def willy():
    return person((70, 120, 80), pants=(60, 60, 70), hair=(25, 20, 18), apron=True, hat="cap")


def rector():
    """El rector: terno oscuro, camisa blanca, corbata guinda, lentes y canas."""
    s = person((42, 44, 56), pants=(36, 38, 48), hair=(205, 205, 205))
    pygame.draw.rect(s, (240, 240, 235), (7, 13, 4, 4))
    pygame.draw.line(s, S.GUINDA, (9, 14), (9, 20))
    for x, col in ((6, OUTLINE), (7, (180, 210, 230)), (8, OUTLINE), (9, OUTLINE), (10, (180, 210, 230)),
                   (11, OUTLINE)):
        s.set_at((x, 8), col)
    return s


def profe():
    return person((120, 92, 64), pants=(60, 55, 50), hair=(70, 60, 50), book=True)


def senora(blusa=(210, 120, 135), pelo=(30, 24, 20), piel=SKIN):
    """Señora del comedor: mandil y malla blanca en el pelo."""
    s = person(blusa, pants=(70, 60, 70), hair=pelo, skin=piel, apron=True, long_hair=True)
    pygame.draw.rect(s, (245, 245, 245), (5, 3, 8, 3))
    return s


def secretaria():
    return person((170, 60, 80), pants=(50, 45, 60), hair=(45, 30, 25), long_hair=True)


# ----------------------------------------------------------------------------
# Perritos
# ----------------------------------------------------------------------------
def manchas(frame=0):
    """Manchas: perrito chiquito blanco con manchas negras."""
    s = _canvas(18, 13)
    white, black = (245, 245, 240), (25, 25, 28)
    leg_off = (0, 1) if frame else (1, 0)
    for lx, off in ((4, leg_off[0]), (7, leg_off[1]), (11, leg_off[0]), (14, leg_off[1])):
        pygame.draw.rect(s, white, (lx - 1, 9 - off, 2, 3 + off))
    pygame.draw.rect(s, white, (3, 5, 12, 5))           # cuerpo
    pygame.draw.rect(s, black, (6, 5, 3, 3))             # manchas
    pygame.draw.rect(s, black, (11, 7, 2, 2))
    pygame.draw.rect(s, white, (13, 1, 5, 5))            # cabeza
    pygame.draw.rect(s, black, (16, 0, 2, 3))            # oreja negra
    pygame.draw.rect(s, black, (13, 2, 1, 2))
    s.set_at((15, 3), OUTLINE)                            # ojo
    s.set_at((17, 4), OUTLINE)                            # nariz
    pygame.draw.line(s, white, (2, 5), (0, 2 + frame))   # colita
    return _outline(s)


def vaquita_ghost():
    """Vaquita, con su chompita roja, como recuerdo luminoso."""
    s = _canvas(21, 15)
    oscuro, canas, chompa = (62, 56, 54), (228, 226, 220), (205, 40, 45)
    for lx in (4, 8, 12, 15):
        pygame.draw.rect(s, oscuro, (lx, 11, 2, 3))
        s.set_at((lx, 13), canas)
        s.set_at((lx + 1, 13), canas)
    pygame.draw.rect(s, chompa, (3, 5, 13, 7))
    pygame.draw.rect(s, (150, 25, 32), (3, 11, 13, 1))
    pygame.draw.rect(s, (240, 200, 60), (6, 7, 5, 1))
    pygame.draw.rect(s, oscuro, (14, 1, 6, 4))
    pygame.draw.rect(s, canas, (15, 3, 6, 4))
    pygame.draw.rect(s, canas, (16, 1, 2, 2))
    pygame.draw.rect(s, oscuro, (13, 0, 2, 4))
    pygame.draw.rect(s, oscuro, (19, 0, 2, 3))
    s.set_at((16, 3), OUTLINE)
    s.set_at((20, 5), OUTLINE)
    pygame.draw.line(s, oscuro, (2, 6), (0, 3))
    _outline(s, (255, 255, 255))
    s.set_alpha(200)
    return s


def tombstone():
    """Lápida de Vaquita con flores."""
    s = _canvas(22, 22)
    stone, dark = (150, 150, 155), (110, 110, 118)
    pygame.draw.rect(s, stone, (4, 6, 14, 14))
    pygame.draw.circle(s, stone, (11, 7), 7)
    pygame.draw.rect(s, dark, (4, 18, 14, 2))
    # huellita
    pygame.draw.circle(s, dark, (11, 12), 2)
    for px, py in ((8, 9), (10, 8), (12, 8), (14, 9)):
        s.set_at((px, py), dark)
    # flores
    for fx, col in ((2, (230, 60, 70)), (6, (250, 205, 50)), (16, (230, 60, 70)), (19, (250, 140, 180))):
        pygame.draw.line(s, (60, 130, 60), (fx, 21), (fx, 18))
        pygame.draw.rect(s, col, (fx - 1, 16, 3, 2))
    return _outline(s)


# ----------------------------------------------------------------------------
# Monstruos del rumor
# ----------------------------------------------------------------------------
def _chat_bubble(s, cx, cy, r, color):
    pygame.draw.circle(s, color, (cx, cy), r)
    pygame.draw.polygon(s, color, [(cx - r + 2, cy + r - 3), (cx - r - 2, cy + r + 3), (cx - r + 6, cy + r - 1)])


def monster(frame=0):
    """Monstruo hecho de globos de chat con rayas de tigre."""
    s = _canvas(44, 40)
    bob = 1 if frame else 0
    for cx, cy, r in ((12, 22, 10), (31, 22, 10), (22, 14 + bob, 12), (22, 27, 11)):
        _chat_bubble(s, cx, cy, r, S.CHAT)
    # rayas
    for x0 in (10, 18, 26, 33):
        pygame.draw.line(s, (15, 60, 30), (x0, 25), (x0 + 3, 34), 2)
    # ojos enojados
    for ex in (16, 27):
        pygame.draw.circle(s, (255, 255, 255), (ex, 15 + bob), 4)
        pygame.draw.circle(s, OUTLINE, (ex + 1, 16 + bob), 2)
    pygame.draw.line(s, OUTLINE, (12, 9 + bob), (19, 12 + bob), 2)
    pygame.draw.line(s, OUTLINE, (31, 9 + bob), (24, 12 + bob), 2)
    # boca con dientes
    pygame.draw.rect(s, (90, 10, 20), (15, 22, 14, 5))
    for tx in range(16, 29, 3):
        pygame.draw.polygon(s, (255, 255, 255), [(tx, 22), (tx + 2, 22), (tx + 1, 24)])
    # patitas
    pygame.draw.rect(s, S.CHAT_DARK, (13, 36 - bob, 5, 4))
    pygame.draw.rect(s, S.CHAT_DARK, (26, 36 - (1 - bob), 5, 4))
    return _outline(s)


def _ojos_enojados(s, xs, y):
    for ex in xs:
        pygame.draw.circle(s, (255, 255, 255), (ex, y), 4)
        pygame.draw.circle(s, OUTLINE, (ex + 1, y + 1), 2)
    pygame.draw.line(s, OUTLINE, (xs[0] - 4, y - 6), (xs[0] + 3, y - 3), 2)
    pygame.draw.line(s, OUTLINE, (xs[1] + 4, y - 6), (xs[1] - 3, y - 3), 2)


def captura(frame=0):
    """Monstruo captura de pantalla: un celular con el chat del rumor."""
    s = _canvas(34, 46)
    bob = 1 if frame else 0
    gris = (40, 44, 52)
    pygame.draw.rect(s, gris, (3, 2 + bob, 28, 38), border_radius=5)
    pygame.draw.rect(s, (225, 245, 225), (6, 7 + bob, 22, 28))
    pygame.draw.rect(s, S.CHAT, (6, 7 + bob, 22, 5))
    for i, (x, w) in enumerate(((8, 13), (13, 13))):
        pygame.draw.rect(s, (190, 240, 170) if i % 2 else (255, 255, 255), (x, 13 + i * 4 + bob, w, 3))
        pygame.draw.rect(s, (130, 160, 130), (x, 13 + i * 4 + bob, w, 3), 1)
    pygame.draw.rect(s, (230, 60, 60), (4, bob, 26, 1))
    _ojos_enojados(s, (12, 22), 26 + bob)
    pygame.draw.rect(s, (90, 10, 20), (12, 32 + bob, 10, 2))
    pygame.draw.rect(s, gris, (9, 42 - bob, 5, 4))
    pygame.draw.rect(s, gris, (20, 42 - (1 - bob), 5, 4))
    return _outline(s)


def nota_voz(frame=0):
    """Monstruo nota de voz: el audio que todos escuchan en altavoz."""
    s = _canvas(48, 40)
    bob = 1 if frame else 0
    pygame.draw.rect(s, S.CHAT, (2, 6 + bob, 44, 24), border_radius=12)
    pygame.draw.polygon(s, S.CHAT, [(8, 28 + bob), (3, 35 + bob), (14, 29 + bob)])
    pygame.draw.circle(s, (255, 255, 255), (12, 18 + bob), 6)
    pygame.draw.polygon(s, S.CHAT_DARK, [(10, 15 + bob), (10, 21 + bob), (15, 18 + bob)])
    alturas = (3, 6, 9, 5, 10, 7, 4, 8, 5, 3) if frame else (5, 9, 4, 8, 6, 10, 5, 3, 7, 4)
    for i, h in enumerate(alturas):
        x = 21 + i * 2
        pygame.draw.line(s, (15, 70, 35), (x, 18 + bob - h // 2), (x, 18 + bob + h // 2))
    _ojos_enojados(s, (20, 36), 3)
    pygame.draw.rect(s, S.CHAT_DARK, (14, 36 - bob, 5, 4))
    pygame.draw.rect(s, S.CHAT_DARK, (30, 36 - (1 - bob), 5, 4))
    return _outline(s)


def capibara(frame=0):
    """Final: el capibara que se quedó sin burrita."""
    s = _canvas(30, 19)
    pelo, oscuro, hocico = (156, 108, 66), (112, 76, 44), (92, 62, 38)
    pasos = ((5, 1), (10, 0), (18, 1), (23, 0)) if frame == 0 else ((5, 0), (10, 1), (18, 0), (23, 1))
    for lx, off in pasos:
        pygame.draw.rect(s, oscuro, (lx, 13 + off, 3, 5 - off))
    pygame.draw.rect(s, pelo, (2, 6, 21, 9), border_radius=4)
    pygame.draw.rect(s, oscuro, (3, 13, 19, 2))
    for x, y in ((6, 8), (11, 9), (15, 7), (9, 11)):
        s.set_at((x, y), oscuro)
    pygame.draw.rect(s, pelo, (19, 3, 10, 9), border_radius=2)
    pygame.draw.rect(s, hocico, (25, 6, 5, 6), border_radius=1)
    pygame.draw.rect(s, oscuro, (20, 2, 3, 2))
    s.set_at((23, 6), OUTLINE)
    s.set_at((28, 7), OUTLINE)
    pygame.draw.line(s, (60, 40, 25), (26, 10), (29, 10))
    return _outline(s)


def tiger(frame=0):
    """El Tigre: el rumor completamente formado."""
    s = _canvas(72, 48)
    body, stripe = (240, 140, 40), (25, 20, 20)
    leg = 2 if frame else 0
    for lx, off in ((14, leg), (24, 2 - leg), (44, leg), (54, 2 - leg)):
        pygame.draw.rect(s, body, (lx, 34 + off, 6, 12 - off))
    pygame.draw.ellipse(s, body, (8, 18, 52, 22))
    # cola
    pygame.draw.line(s, body, (10, 26), (2, 12 + leg), 4)
    # cabeza
    pygame.draw.circle(s, body, (58, 18), 13)
    pygame.draw.polygon(s, body, [(48, 9), (50, 0), (56, 6)])
    pygame.draw.polygon(s, body, [(62, 6), (68, 0), (69, 10)])
    pygame.draw.ellipse(s, (250, 240, 220), (52, 20, 16, 9))
    for ex in (54, 63):
        pygame.draw.circle(s, S.CHAT, (ex, 15), 3)
        pygame.draw.circle(s, OUTLINE, (ex, 15), 1)
    pygame.draw.polygon(s, (255, 255, 255), [(55, 26), (57, 31), (59, 26)])
    pygame.draw.polygon(s, (255, 255, 255), [(61, 26), (63, 31), (65, 26)])
    # rayas
    for x0 in range(16, 56, 7):
        pygame.draw.line(s, stripe, (x0, 18), (x0 + 4, 30), 3)
    # globos de chat que lo forman
    for cx, cy in ((22, 30), (36, 31), (48, 29)):
        _chat_bubble(s, cx, cy, 5, S.CHAT)
        for wx in range(-2, 3, 2):
            pygame.draw.line(s, (255, 255, 255), (cx + wx, cy - 2), (cx + wx, cy + 1))
    return _outline(s)


# ----------------------------------------------------------------------------
# Objetos y decoración
# ----------------------------------------------------------------------------
def heyfit():
    s = _canvas(10, 16)
    pygame.draw.rect(s, (200, 200, 205), (1, 0, 8, 2))
    pygame.draw.rect(s, (40, 200, 120), (1, 2, 8, 13))
    pygame.draw.rect(s, (20, 20, 25), (1, 6, 8, 4))
    pygame.draw.line(s, (250, 220, 60), (2, 8), (7, 7))
    pygame.draw.rect(s, (200, 200, 205), (1, 14, 8, 2))
    return _outline(s)


def plancha_pack():
    s = _canvas(16, 12)
    for i in range(3):
        pygame.draw.rect(s, (245, 245, 240), (1 + i, 6 - i * 2, 13, 5))
    for y in (2, 4):
        pygame.draw.line(s, (130, 130, 140), (5, y), (13, y))
    pygame.draw.rect(s, S.GUINDA, (3, 1, 3, 2))
    return _outline(s)


def plancha_projectile():
    s = _canvas(10, 8)
    pygame.draw.rect(s, (250, 250, 245), (0, 0, 10, 8))
    for y in (2, 4, 6):
        pygame.draw.line(s, (120, 120, 130), (1, y), (8, y))
    return s


SOURCE_COLORS = {
    "ENFEN": (40, 90, 170),
    "SENAMHI": (30, 160, 190),
    "INDECI": (235, 120, 30),
}


def source_doc(name):
    s = _canvas(14, 17)
    pygame.draw.rect(s, (250, 248, 240), (0, 0, 14, 17))
    pygame.draw.rect(s, SOURCE_COLORS[name], (0, 0, 14, 4))
    for y in (6, 8, 10):
        pygame.draw.line(s, (140, 140, 150), (2, y), (11, y))
    pygame.draw.circle(s, (200, 40, 40), (10, 13), 3)
    return _outline(s)


def tree(variant=0):
    s = _canvas(26, 34)
    pygame.draw.rect(s, (110, 80, 50), (11, 20, 4, 14))
    greens = [(60, 110, 60), (75, 130, 65), (95, 150, 75)]
    if variant % 2:
        pygame.draw.polygon(s, greens[0], [(13, 0), (25, 24), (1, 24)])
        pygame.draw.polygon(s, greens[1], [(13, 4), (22, 22), (4, 22)])
    else:
        pygame.draw.circle(s, greens[0], (13, 13), 12)
        pygame.draw.circle(s, greens[1], (10, 10), 7)
        pygame.draw.circle(s, greens[2], (16, 9), 5)
    return _outline(s)


def palm():
    s = _canvas(26, 40)
    pygame.draw.rect(s, (130, 100, 65), (12, 10, 3, 30))
    for ang in range(0, 360, 60):
        a = math.radians(ang)
        pygame.draw.line(s, (70, 130, 60), (13, 10), (13 + 12 * math.cos(a), 10 + 7 * math.sin(a)), 3)
    return _outline(s)


class SpriteBank:
    """Crea una sola vez todos los sprites del juego."""

    def __init__(self):
        self.chais = [chais(0), chais(1)]
        self.students = [[student(v, 0), student(v, 1)] for v in range(12)]
        self.scientist = scientist()
        self.willy = willy()
        self.rector = rector()
        self.profe = profe()
        self.senoras = [senora(), senora((90, 140, 175), (70, 50, 38), (198, 142, 106)),
                        senora((140, 165, 105), (95, 92, 96), (228, 180, 142))]
        self.senora = self.senoras[0]
        self.secretaria = secretaria()
        self.montoya = montoya()
        self.manchas = [manchas(0), manchas(1)]
        self.vaquita = vaquita_ghost()
        self.tombstone = tombstone()
        self.monster = [monster(0), monster(1)]
        self.captura = [captura(0), captura(1)]
        self.nota_voz = [nota_voz(0), nota_voz(1)]
        self.capibara = [capibara(0), capibara(1)]
        self.tiger = [tiger(0), tiger(1)]
        self.heyfit = heyfit()
        self.plancha_pack = plancha_pack()
        self.plancha = plancha_projectile()
        self.sources = {k: source_doc(k) for k in SOURCE_COLORS}
        self.trees = [tree(0), tree(1)]
        self.palm = palm()

    @staticmethod
    def flipped(img, flip):
        return pygame.transform.flip(img, True, False) if flip else img
