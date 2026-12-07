"""Sprites pixel-art: las personas salen de las hojas de assets/personajes y el resto se dibuja por código.

Cada sprite está a baja resolución y se escala sin suavizado,
lo que da el look pixel-art que contrasta con los edificios 3D.
"""
import math
import os

import pygame

from . import content as C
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
def _estrella(s, x, y, r, col):
    pygame.draw.line(s, col, (x - r, y), (x + r, y))
    pygame.draw.line(s, col, (x, y - r), (x, y + r))
    s.set_at((x, y), (255, 255, 255))


def vaquita_ghost():
    """Vaquita como espíritu chibi: cabezona, ojos brillantes, aureola y chompita roja; la cola es un hilo de luz."""
    s = _canvas(52, 44)
    canas, gris, oscuro = (236, 234, 228), (196, 192, 186), (70, 62, 60)
    chompa, chompa_os, oro = (214, 44, 52), (150, 26, 36), (250, 206, 70)
    # estela de fantasma en vez de patas traseras
    for i in range(9):
        pygame.draw.circle(s, (210, 232, 255), (14 - i, 30 + int(3 * math.sin(i * 0.9))), max(1, 5 - i // 2))
    # cuerpo con chompa
    pygame.draw.ellipse(s, gris, (10, 22, 24, 14))
    pygame.draw.ellipse(s, chompa, (11, 21, 22, 12))
    pygame.draw.line(s, chompa_os, (12, 30), (31, 30), 2)
    for x in (16, 21, 26):
        pygame.draw.line(s, oro, (x, 25), (x + 2, 25))
    # patitas delanteras
    for x in (25, 30):
        pygame.draw.rect(s, canas, (x, 33, 4, 6), border_radius=2)
        pygame.draw.line(s, gris, (x, 38), (x + 3, 38))
    # cabeza grande (chibi)
    pygame.draw.circle(s, canas, (35, 17), 12)
    pygame.draw.ellipse(s, gris, (24, 18, 10, 9))
    pygame.draw.ellipse(s, oscuro, (24, 9, 6, 11))          # oreja de atrás
    pygame.draw.ellipse(s, oscuro, (37, 4, 9, 14))          # oreja de adelante, caída
    pygame.draw.ellipse(s, (255, 255, 255), (38, 16, 13, 10))   # hocico
    pygame.draw.ellipse(s, OUTLINE, (47, 17, 4, 3))          # nariz
    s.set_at((48, 17), (150, 150, 160))
    # ojo grande estilo anime
    pygame.draw.ellipse(s, (40, 30, 44), (33, 11, 6, 8))
    pygame.draw.ellipse(s, (96, 76, 140), (34, 15, 4, 3))
    pygame.draw.rect(s, (255, 255, 255), (34, 12, 2, 2))
    s.set_at((37, 17), (255, 255, 255))
    pygame.draw.ellipse(s, (255, 150, 170), (39, 21, 5, 3))  # rubor
    pygame.draw.arc(s, OUTLINE, (42, 20, 6, 5), math.pi, math.tau)   # sonrisa
    # aureola
    pygame.draw.ellipse(s, oro, (27, 0, 18, 6), 2)
    pygame.draw.line(s, (255, 244, 190), (30, 1), (34, 1))
    _outline(s, (255, 255, 255))
    for x, y in ((6, 8), (48, 34), (4, 22)):
        _estrella(s, x, y, 2, (255, 236, 160))
    brillo = _canvas(52, 44)
    pygame.draw.ellipse(brillo, (190, 220, 255, 70), (0, 2, 52, 42))
    brillo.blit(s, (0, 0))
    brillo.set_alpha(225)
    return brillo


def tombstone():
    """Tumba de Vaquita: lápida redondeada con su huellita, su chompita roja encima, velas, flores y su platito."""
    s = _canvas(44, 42)
    piedra, luz, sombra = (168, 170, 182), (206, 208, 218), (118, 120, 134)
    pygame.draw.ellipse(s, (92, 150, 72), (1, 32, 42, 10))           # pasto
    pygame.draw.rect(s, sombra, (10, 10, 24, 26), border_radius=10)
    pygame.draw.rect(s, piedra, (10, 8, 22, 26), border_radius=10)
    pygame.draw.rect(s, luz, (12, 10, 4, 18), border_radius=2)
    pygame.draw.rect(s, (138, 140, 152), (8, 32, 28, 5), border_radius=2)   # base
    # huellita grabada y corazón
    pygame.draw.circle(s, sombra, (21, 21), 3)
    for x, y in ((17, 17), (20, 15), (23, 15), (26, 17)):
        pygame.draw.circle(s, sombra, (x, y), 1)
    for x, y in ((19, 27), (23, 27)):
        pygame.draw.circle(s, (230, 90, 110), (x, y), 2)
    pygame.draw.polygon(s, (230, 90, 110), [(17, 28), (25, 28), (21, 32)])
    # chompita roja sobre la esquina
    pygame.draw.polygon(s, (214, 44, 52), [(22, 7), (33, 9), (34, 17), (29, 15), (24, 11)])
    pygame.draw.line(s, (250, 206, 70), (25, 9), (31, 11))
    # velas
    for x in (4, 39):
        pygame.draw.rect(s, (250, 244, 226), (x - 1, 30, 3, 6))
        pygame.draw.ellipse(s, (255, 190, 60), (x - 1, 26, 3, 5))
        s.set_at((x, 28), (255, 250, 200))
    # flores
    for x, col in ((7, (240, 80, 100)), (11, (255, 210, 70)), (33, (250, 140, 190)), (36, (170, 120, 240))):
        pygame.draw.line(s, (60, 130, 60), (x, 38), (x, 33))
        pygame.draw.circle(s, col, (x, 33), 2)
        s.set_at((x, 33), (255, 250, 220))
    # platito de comida
    pygame.draw.ellipse(s, (70, 120, 200), (16, 36, 12, 5))
    pygame.draw.ellipse(s, (170, 110, 60), (18, 36, 8, 2))
    return _outline(s)


# ----------------------------------------------------------------------------
# Objetos y decoración
# ----------------------------------------------------------------------------
def heyfit(dorado=False):
    """Botella de Hey Fit: tapa, cuello, etiqueta con rayo y el líquido que se ve."""
    s = _canvas(14, 30)
    if dorado:
        liquido, tapa, etiqueta, raya = (250, 200, 60), (255, 236, 150), (190, 130, 20), (255, 250, 210)
    else:
        liquido, tapa, etiqueta, raya = (60, 210, 130), (240, 240, 244), (24, 28, 36), (250, 220, 60)
    pygame.draw.rect(s, tapa, (4, 0, 6, 4), border_radius=1)
    pygame.draw.line(s, tuple(int(v * 0.75) for v in tapa), (4, 3), (9, 3))
    pygame.draw.rect(s, (214, 236, 240), (5, 4, 4, 3))                   # cuello transparente
    pygame.draw.polygon(s, liquido, [(5, 7), (8, 7), (12, 11), (12, 27), (1, 27), (1, 11)])
    pygame.draw.rect(s, liquido, (1, 11, 12, 17), border_radius=3)
    pygame.draw.rect(s, etiqueta, (1, 14, 12, 8))
    pygame.draw.polygon(s, raya, [(8, 15), (5, 18), (7, 18), (5, 21), (9, 17), (7, 17)])
    pygame.draw.line(s, (255, 255, 255), (3, 11), (3, 13))               # brillo del plástico
    pygame.draw.line(s, (255, 255, 255), (3, 23), (3, 25))
    pygame.draw.line(s, tuple(int(v * 0.7) for v in liquido), (11, 23), (11, 26))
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
    """Estudiantes sentados en los parques con su laptop o leyendo."""
    out = {}
    for t in ("laptop", "libro"):
        for i in range(3):
            img = personaje(f"parque_{t}_{i}")["frente"][0]
            img = img.subsurface(img.get_bounding_rect()).copy()
            out[f"parque_{t}_{i}"] = img
    return out


class SpriteBank:
    """Crea una sola vez todos los sprites del juego."""

    def __init__(self):
        self.chais = personaje("chais")
        self.chais_planchas = personaje("chais_planchas")
        self.chais_lee = personaje("chais_lee")["frente"]
        self.chais_saluda = personaje("chais_saluda")["frente"]
        self.crackpi = personaje("crackpi")
        self.crackpi_saluda = personaje("crackpi_saluda")["frente"]
        self.crackpi_celebra = personaje("crackpi_celebra")["frente"]
        _s = personaje("crackpi_sueno")
        self.crackpi_sueno = _s["frente"] + _s["izquierda"]
        self.avatares = {n: {pose: personaje(n + suf) for pose, suf in (("base", ""), ("saluda", "_saluda"), ("jala", "_jala"))}
                         for n in ("sebas", "isaac")}
        self.mano_fp = pygame.image.load(os.path.join(ASSETS, "criaturas", "mano_fp.png"))
        self.students = [personaje(f"estudiante_{v:02d}") for v in range(S.VARIANTES_ESTUDIANTE)]
        self.students += [personaje("clase_" + n.lower()) for n in C.CLASE]
        self.habla = {}
        self.futbol = [[personaje(f"futbol_{e}_{v}") for v in range(5)] for e in (0, 1)]
        self.scientist = personaje("cientifico")
        self.willy = personaje("willy")
        self.bryan = personaje("bryan")
        self.tesista = personaje("tesista")
        self.bryan_pose = {k: personaje("bryan_" + k)["frente"] for k in ("arquero", "celebra", "lamenta")}
        self.celebran = [personaje(f"estudiante_{v:02d}_celebra")["frente"] for v in range(S.VARIANTES_ESTUDIANTE)]
        self.chais_celebra = personaje("chais_celebra")["frente"]
        _s = personaje("chais_sueno")
        self.chais_sueno = _s["frente"] + _s["izquierda"]     # de pie, cabecea, sentado, cabecea, dormido x2
        self.tesista_pose = {k: personaje("tesista_" + k)["frente"] for k in ("celebra", "lamenta")}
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
        self.eslabon = criatura("eslabon")          # minijefes del modo SUSTI
        self.cadena_cabeza = criatura("cadena_cabeza")
        self.megafono = criatura("megafono")
        self.heyfit = heyfit()
        self.heyfit_dorado = heyfit(True)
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
