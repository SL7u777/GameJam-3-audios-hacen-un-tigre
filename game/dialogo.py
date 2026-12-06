"""Diálogo a pantalla completa estilo novela visual: el mundo se congela y el NPC habla en grande."""
import pygame

from . import settings as S
from . import ui
from .sprites import a_alto

CAJA = pygame.Rect(60, 452, S.WIDTH - 120, 238)
DORADO = (236, 190, 70)
_VELO = {}


def velo(surf):
    """Oscurece el juego congelado, más hacia abajo para que se lea la caja."""
    if "v" not in _VELO:
        v = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        for y in range(S.HEIGHT):
            pygame.draw.line(v, (12, 6, 12, int(150 + 80 * y / S.HEIGHT)), (0, y), (S.WIDTH, y))
        _VELO["v"] = v
    surf.blit(_VELO["v"], (0, 0))


def marco(surf, fonts, retratos, nombre, t, alto=320):
    """Retrato(s) grandes sobre la caja y la caja con el nombre. Devuelve el área para el texto."""
    velo(surf)
    n = len(retratos)
    alto = alto if n == 1 else 250
    paso = 150 if n > 1 else 0
    x0 = 210
    for i, img in enumerate(retratos):
        im = a_alto(img, alto)
        bote = int(3 * abs(((t * 1.6 + i * 0.37) % 2) - 1))
        surf.blit(im, im.get_rect(midbottom=(x0 + i * paso, CAJA.y - 6 - bote)))
    ui.panel(surf, CAJA, color=(28, 16, 26), alpha=242, border=DORADO, radius=14)
    placa = pygame.Rect(CAJA.x + 26, CAJA.y - 22, fonts.get(26, True).size(nombre)[0] + 40, 42)
    pygame.draw.rect(surf, S.GUINDA, placa, border_radius=10)
    pygame.draw.rect(surf, DORADO, placa, 2, border_radius=10)
    ui.text(surf, fonts, nombre, placa.center, 26, (255, 240, 210), True, "center")
    return pygame.Rect(CAJA.x + 32, CAJA.y + 34, CAJA.w - 64, CAJA.h - 60)


class Dialogo:
    """lineas: textos que se pasan con E/ENTER. opciones: [(texto, función)] al final; la última es «no»."""

    def __init__(self, play, nombre, retratos, lineas, opciones=None, al_cerrar=None):
        self.play, self.fonts = play, play.app.fonts_menu
        self.nombre, self.retratos, self.lineas = nombre, retratos, list(lineas)
        self.opciones, self.al_cerrar = opciones or [], al_cerrar
        self.i, self.chars, self.t, self.sel = 0, 0.0, 0.0, 0
        self.vivo = True
        self.rects = []
        play.audio.play("blip")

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
        self.chars = min(len(self.linea), self.chars + dt * 60)

    def avanzar(self):
        if not self.completa:
            self.chars = len(self.linea)
        elif self.eligiendo:
            self.elegir(self.sel)
        elif self.i < len(self.lineas) - 1:
            self.i, self.chars = self.i + 1, 0.0
            self.play.audio.play("blip")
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
            elif k in (pygame.K_e, pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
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
        area = marco(surf, f, self.retratos, self.nombre, self.t)
        y = area.y
        for ln in ui.wrap(self.linea[: int(self.chars)], f.get(25), area.w):
            ui.text(surf, f, ln, (area.x, y), 25, (248, 242, 232), False)
            y += 34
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
