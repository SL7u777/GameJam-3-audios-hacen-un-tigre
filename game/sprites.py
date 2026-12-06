"""Sprites pixel-art: las personas salen de las hojas de assets/personajes y el resto se dibuja por código.

Cada sprite está a baja resolución y se escala sin suavizado,
lo que da el look pixel-art que contrasta con los edificios 3D.
"""
import os

import pygame

from . import settings as S

OUTLINE = (28, 22, 30)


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


# ----------------------------------------------------------------------------
# Personas: hojas de assets/personajes (las genera tools/generar_personajes.py)
# ----------------------------------------------------------------------------
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
CARPETA_PJ = os.path.join(ASSETS, "personajes")
VISTAS = ("frente", "izquierda", "espalda", "derecha")
PASOS = (1, 0, 2, 0)


def _hoja(ruta, n):
    hoja = pygame.image.load(ruta)
    if pygame.display.get_surface():
        hoja = hoja.convert_alpha()
    w, h = hoja.get_width() // n, hoja.get_height() // 4
    return {v: [hoja.subsurface((f * w, i * h, w, h)) for f in range(n)] for i, v in enumerate(VISTAS)}


def personaje(nombre):
    """{vista: [quieto, paso 1, paso 2]} recortado de la hoja del personaje."""
    return _hoja(os.path.join(CARPETA_PJ, nombre + ".png"), 3)


def criatura(nombre, n=2):
    """Monstruos (2 cuadros) y Manchas (3) de assets/criaturas (los genera tools/generar_criaturas.py)."""
    return _hoja(os.path.join(ASSETS, "criaturas", nombre + ".png"), n)


def vista(cam, x, y, mira):
    """Qué lado del personaje ve la cámara, según hacia dónde mira."""
    vx, vy = (x - cam.x, y - cam.y) if cam.fp else (0.0, -1.0)
    adelante = mira[0] * vx + mira[1] * vy
    lado = mira[1] * vx - mira[0] * vy
    if abs(lado) > abs(adelante):
        return "derecha" if lado > 0 else "izquierda"
    return "espalda" if adelante > 0 else "frente"


def caminando(frames, t, ritmo=8):
    return frames[PASOS[int(t * ritmo) % 4]]


def a_alto(img, h):
    return pygame.transform.scale(img, (round(img.get_width() * h / img.get_height()), h))


# ----------------------------------------------------------------------------
# Vaquita
# ----------------------------------------------------------------------------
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


def burrita_lado():
    """La Burrita de costado en 3 cuadros (giro de ruedas) para la pantalla final."""
    hoja = pygame.image.load(os.path.join(ASSETS, "criaturas", "burrita.png"))
    if pygame.display.get_surface():
        hoja = hoja.convert_alpha()
    w = hoja.get_width() // 3
    return [hoja.subsurface((f * w, 0, w, hoja.get_height())) for f in range(3)]


def decoracion(nombre):
    img = pygame.image.load(os.path.join(ASSETS, "decoracion", nombre + ".png"))
    return img.convert_alpha() if pygame.display.get_surface() else img


def gente_parque():
    """Estudiantes en los parques: echados sobre una manta, con laptop o leyendo."""
    out = {}
    mantas = [(196, 70, 64), (70, 120, 170), (226, 184, 70)]
    for t in ("echado", "laptop", "libro"):
        for i in range(3):
            img = personaje(f"parque_{t}_{i}")["frente"][0]
            img = img.subsurface(img.get_bounding_rect()).copy()
            if t == "echado":
                img = pygame.transform.rotate(img, 90 if i % 2 else -90)
                manta = pygame.Surface((img.get_width() + 8, img.get_height() + 6), pygame.SRCALPHA)
                c = mantas[i]
                pygame.draw.rect(manta, c, manta.get_rect(), border_radius=2)
                for x in range(2, manta.get_width(), 6):
                    pygame.draw.line(manta, tuple(int(v * 0.8) for v in c), (x, 0), (x, manta.get_height()), 2)
                manta.blit(img, (4, 1))
                img = manta
            out[f"parque_{t}_{i}"] = img
    return out


class SpriteBank:
    """Crea una sola vez todos los sprites del juego."""

    def __init__(self):
        self.chais = personaje("chais")
        self.chais_planchas = personaje("chais_planchas")
        self.avatares = {n: {pose: personaje(n + suf) for pose, suf in (("base", ""), ("saluda", "_saluda"), ("jala", "_jala"))}
                         for n in ("sebas", "isaac")}
        self.mano_fp = pygame.image.load(os.path.join(ASSETS, "criaturas", "mano_fp.png"))
        self.students = [personaje(f"estudiante_{v:02d}") for v in range(12)]
        self.habla = {}
        self.futbol = [[personaje(f"futbol_{e}_{v}") for v in range(5)] for e in (0, 1)]
        self.scientist = personaje("cientifico")
        self.willy = personaje("willy")
        self.rector = personaje("rector")
        self.profe = personaje("profe")
        self.comedor = [personaje(n) for n in ("comedor_senor_0", "comedor_senora", "comedor_senor_1")]
        self.secretaria = personaje("secretaria")
        self.celular = [personaje("celular_0"), personaje("celular_1")]
        self.copias = personaje("copias")
        self.montoya = personaje("montoya")
        self.manchas = criatura("manchas", 3)
        self.vaquita = vaquita_ghost()
        self.tombstone = tombstone()
        self.monster = criatura("audio")
        self.captura = criatura("captura")
        self.nota_voz = criatura("voz")
        self.capibara = criatura("capibara", 3)
        self.burrita = [pygame.transform.scale(s, (s.get_width() * 3, s.get_height() * 3)) for s in burrita_lado()]
        self.tiger = criatura("tigre")
        self.heyfit = heyfit()
        self.plancha_pack = plancha_pack()
        self.plancha = plancha_projectile()
        self.sources = {k: source_doc(k) for k in SOURCE_COLORS}
        self.trees = [decoracion("arbol_0"), decoracion("arbol_1")]
        self.palm = decoracion("palmera")
        self.deco = {n: decoracion(n) for n in ("arbol_0", "arbol_1", "arbol_2", "arbol_3", "palmera", "arbusto",
                                                 "flores")}
        self.deco.update(gente_parque())

    def voz(self, nombre):
        """Cuadros para hablar: (boca cerrada, boca abierta), cada uno con 3 gestos."""
        if nombre not in self.habla:
            h = personaje(nombre + "_habla")
            self.habla[nombre] = (h["frente"], h["izquierda"])
        return self.habla[nombre]

    @staticmethod
    def flipped(img, flip):
        return pygame.transform.flip(img, True, False) if flip else img
