"""Diálogo a pantalla completa estilo novela visual: el mundo se congela y el NPC habla en grande."""
import pygame

from . import settings as S
from . import ui
from .sprites import a_alto

CAJA = pygame.Rect(60, 452, S.WIDTH - 120, 238)
DORADO = (236, 190, 70)
_VELO = {}
LETRAS_POR_SEG = 42
# tono de voz (Hz) de cada personaje: más grave los mayores
VOCES = {"montoya": 150, "rector": 120, "cientifico": 170, "willy": 200, "profe": 180, "secretaria": 330,
         "copias": 220, "bryan": 225, "darcy": 240, "tesista": 315, "chais": 260, "crackpi": 205, "sebas": 215, "isaac": 235,
         "clase_rydel": 230, "clase_dylan": 250, "clase_cesar": 195, "clase_yisak": 240, "clase_shordi": 270}


def tono(nombre):
    if nombre.startswith("estudiante_"):
        v = int(nombre[-2:])
        return 340 if v % 3 == 1 else 225 + 14 * (v % 4)
    return VOCES.get(nombre, 240)


class Boca:
    """Mueve la boca, gesticula y suena la voz de un personaje mientras habla."""
    GESTOS = (1, 0, 2, 2, 0, 1, 1, 0)

    def __init__(self, play, nombre):
        self.audio, self.nombre = play.audio, nombre
        self.cuadros = play.sprites.voz(nombre)
        self.abierta, self.t, self.hablando = 0.0, 0.0, False

    def letra(self, c, i):
        if c.isalnum() and i % 2 == 0:
            self.abierta = 0.075
            self.audio.voz(tono(self.nombre))

    def update(self, dt, hablando):
        self.t += dt
        self.abierta -= dt
        self.hablando = hablando

    def imagen(self):
        g = self.GESTOS[int(self.t * 1.6) % len(self.GESTOS)] if self.hablando else 0
        return self.cuadros[1 if self.hablando and self.abierta > 0 else 0][g]


def velo(surf):
    """Oscurece el juego congelado, más hacia abajo para que se lea la caja."""
    if "v" not in _VELO:
        v = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        for y in range(S.HEIGHT):
            pygame.draw.line(v, (12, 6, 12, int(150 + 80 * y / S.HEIGHT)), (0, y), (S.WIDTH, y))
        _VELO["v"] = v
    surf.blit(_VELO["v"], (0, 0))


def escribir(surf, fonts, texto, n, pos, ancho, size, color, bold, salto):
    """Escribe las primeras n letras ya cortadas en líneas (las palabras no saltan de línea al escribirse).
    Devuelve la y siguiente."""
    x, y = pos
    for ln in ui.wrap(texto, fonts.get(size, bold), ancho):
        if n > 0:
            ui.text(surf, fonts, ln[:n], (x, y), size, color, bold)
        n -= len(ln) + 1
        y += salto
    return y


def marco(surf, fonts, retratos, nombre, t, alto=320, activo=None, entra=1.0):
    """Retrato(s) grandes sobre la caja y la caja con el nombre. Devuelve el área para el texto.
    activo: quién habla (los demás se ven más oscuros). entra: segundos desde que se abrió."""
    velo(surf)
    n = len(retratos)
    alto = alto if n == 1 else 250
    paso = 150 if n > 1 else 0
    x0 = 210
    k = min(1.0, entra / 0.28)
    for i, img in enumerate(retratos):
        im = a_alto(img, alto + (8 if i == activo else 0))
        if activo is not None and i != activo:
            im.fill((140, 130, 140), special_flags=pygame.BLEND_RGB_MULT)
        bote = int(3 * abs(((t * 1.6 + i * 0.37) % 2) - 1))
        x = x0 + i * paso - int((1 - k) ** 2 * 140)
        surf.blit(im, im.get_rect(midbottom=(x, CAJA.y - 6 - bote)))
    ui.panel(surf, CAJA, color=(28, 16, 26), alpha=242, border=DORADO, radius=14)
    placa = pygame.Rect(CAJA.x + 26, CAJA.y - 22, fonts.get(26, True).size(nombre)[0] + 40, 42)
    pygame.draw.rect(surf, S.GUINDA, placa, border_radius=10)
    pygame.draw.rect(surf, DORADO, placa, 2, border_radius=10)
    ui.text(surf, fonts, nombre, placa.center, 26, (255, 240, 210), True, "center")
    return pygame.Rect(CAJA.x + 32, CAJA.y + 34, CAJA.w - 64, CAJA.h - 60)


class Dialogo:
    """lineas: textos que se pasan con E/ENTER. opciones: [(texto, función)] al final; la última es «no».
    retratos: personajes que aparecen; si son varios, hablan por turnos (línea i → retrato i)
    o en el orden de turnos (línea i → retrato turnos[i])."""

    def __init__(self, play, nombre, retratos, lineas, opciones=None, al_cerrar=None, nombres=None, turnos=None):
        self.play, self.fonts = play, play.app.fonts_menu
        self.nombre, self.lineas, self.nombres, self.turnos = nombre, list(lineas), nombres, turnos
        self.bocas = [Boca(play, r) for r in retratos]
        self.opciones, self.al_cerrar = opciones or [], al_cerrar
        self.i, self.chars, self.t, self.sel = 0, 0.0, 0.0, 0
        self.vivo = True
        self.rects = []

    @property
    def habla(self):
        return self.turnos[self.i] if self.turnos else self.i % len(self.bocas)

    @property
    def linea(self):
        return self.lineas[self.i]

    @property
    def completa(self):
        return self.chars >= len(self.linea)

    @property
    def eligiendo(self):
        return self.opciones and self.i == len(self.lineas) - 1 and self.completa

    def update(self, dt):
        self.t += dt
        antes = int(self.chars)
        self.chars = min(len(self.linea), self.chars + dt * LETRAS_POR_SEG)
        boca = self.bocas[self.habla]
        for k in range(antes, int(self.chars)):
            boca.letra(self.linea[k], k)
        for j, b in enumerate(self.bocas):
            b.update(dt, j == self.habla and not self.completa)

    def avanzar(self):
        if not self.completa:
            self.chars = len(self.linea)
        elif self.eligiendo:
            self.elegir(self.sel)
        elif self.i < len(self.lineas) - 1:
            self.i, self.chars = self.i + 1, 0.0
        else:
            self.cerrar()

    def elegir(self, k):
        fn = self.opciones[k][1]
        self.opciones = []
        self.cerrar()
        if fn:
            fn()

    def cerrar(self):
        self.vivo = False
        if self.al_cerrar:
            self.al_cerrar()

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            k = ev.key
            if self.eligiendo and k in (pygame.K_LEFT, pygame.K_a, pygame.K_UP, pygame.K_w):
                self.sel = (self.sel - 1) % len(self.opciones)
            elif self.eligiendo and k in (pygame.K_RIGHT, pygame.K_d, pygame.K_DOWN, pygame.K_s):
                self.sel = (self.sel + 1) % len(self.opciones)
            elif self.eligiendo and pygame.K_1 <= k < pygame.K_1 + len(self.opciones):
                self.elegir(k - pygame.K_1)
            elif ui.confirma(k):                            # el J2 también, con su botón de interactuar
                self.avanzar()
            elif k == pygame.K_ESCAPE:
                if self.eligiendo:
                    self.elegir(len(self.opciones) - 1)
                elif not self.opciones:
                    self.cerrar()
        elif ev.type == pygame.MOUSEMOTION and self.eligiendo:
            for i, r in enumerate(self.rects):
                if r.collidepoint(ev.pos):
                    self.sel = i
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if self.eligiendo:
                for i, r in enumerate(self.rects):
                    if r.collidepoint(ev.pos):
                        self.elegir(i)
                        return
            else:
                self.avanzar()

    def draw(self, surf):
        f = self.fonts
        varios = len(self.bocas) > 1
        nombre = self.nombres[self.habla] if self.nombres else self.nombre
        area = marco(surf, f, [b.imagen() for b in self.bocas], nombre, self.t,
                     activo=self.habla if varios else None, entra=self.t)
        escribir(surf, self.play.app.fonts_dialogo, self.linea, int(self.chars), area.topleft, area.w, 26,
                 (248, 242, 232), False, 34)
        self.rects = []
        if self.eligiendo:
            x = area.right
            for i in reversed(range(len(self.opciones))):
                txt = f"[{i + 1}] {self.opciones[i][0]}"
                w = f.get(22, True).size(txt)[0] + 40
                r = pygame.Rect(x - w, CAJA.bottom - 62, w, 44)
                x -= w + 16
                self.rects.insert(0, r)
            for i, r in enumerate(self.rects):
                elegido = i == self.sel
                pygame.draw.rect(surf, S.GUINDA if elegido else (60, 42, 50), r, border_radius=10)
                pygame.draw.rect(surf, DORADO if elegido else (150, 130, 130), r, 2, border_radius=10)
                ui.text(surf, f, f"[{i + 1}] {self.opciones[i][0]}", r.center, 22,
                        (255, 236, 160) if elegido else (235, 228, 220), True, "center")
        elif self.completa and int(self.t * 2.5) % 2 == 0:
            pygame.draw.polygon(surf, DORADO, [(CAJA.right - 44, CAJA.bottom - 36), (CAJA.right - 28, CAJA.bottom - 36),
                                               (CAJA.right - 36, CAJA.bottom - 26)])
        if not self.eligiendo:
            ui.text(surf, f, "E / ENTER: continuar", (CAJA.right - 56, CAJA.bottom - 14), 15, (190, 176, 168),
                    False, "bottomright")
        else:
            ui.text(surf, f, "El reloj se detiene mientras conversas", (area.x, CAJA.bottom - 30), 15,
                    (190, 176, 168), False, "midleft")
