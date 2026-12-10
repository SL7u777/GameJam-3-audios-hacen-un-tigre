"""Intro al abrir el juego: Sebastian e Isaac (los autores) saludan frente al telón y lo abren jalándolo hacia los lados."""
import math
import threading

import pygame

from . import settings as S
from . import textures
from . import ui
from .menu import TitleScene
from .sprites import a_alto, caminando

ENTRA, LLEGAN, SALUDAN, VAN, JALAN, FIN = 0.5, 1.6, 2.9, 3.3, 4.8, 5.3
ROJO = (150, 20, 36)
ORO = (226, 178, 70)
ALTO, PISO, CX = 260, S.HEIGHT - 36, S.WIDTH // 2


def _suave(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def _telon(w, h):
    """Mitad del telón: pliegues verticales sombreados y ribete dorado abajo."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(w):
        k = 0.55 + 0.45 * math.cos(x * math.tau / 46) ** 2
        pygame.draw.line(s, tuple(int(v * k) for v in ROJO), (x, 0), (x, h))
    for x in range(0, w, 46):
        pygame.draw.line(s, (90, 10, 22), (x + 23, 0), (x + 23, h), 2)
    pygame.draw.rect(s, ORO, (0, h - 18, w, 6))
    for x in range(0, w, 10):
        pygame.draw.line(s, (196, 146, 50), (x, h - 12), (x + 3, h), 2)
    return s


def _cenefa(w):
    """Bambalina de arriba con ondas y flecos dorados."""
    s = pygame.Surface((w, 96), pygame.SRCALPHA)
    pygame.draw.rect(s, (120, 14, 30), (0, 0, w, 62))
    for x in range(-40, w + 80, 80):
        pygame.draw.ellipse(s, (120, 14, 30), (x, 30, 80, 56))
        pygame.draw.arc(s, ORO, (x, 30, 80, 56), math.pi, math.tau, 4)
    for x in range(0, w, 7):
        y = 58 + 22 * abs(math.sin((x + 40) * math.pi / 80))
        pygame.draw.line(s, (196, 146, 50), (x, y - 4), (x, y + 6), 2)
    pygame.draw.rect(s, ORO, (0, 58, w, 4))
    return s


def _foco(w, h):
    """Luz que se suma al telón: más intensa al centro, sobre donde saludan."""
    capas = pygame.Surface((w, h), pygame.SRCALPHA)
    for r in range(400, 20, -20):
        pygame.draw.ellipse(capas, (255, 222, 160, 11), (CX - r, PISO - 270 - r * 0.7, 2 * r, r * 1.4))
    s = pygame.Surface((w, h))
    s.blit(capas, (0, 0))
    return s


class PresentacionScene:
    def __init__(self, app):
        self.app, self.fonts, self.t = app, app.fonts_menu, 0.0
        self.menu = TitleScene(app)
        self.menu.retraso = JALAN - VAN - 0.3            # el título cae cuando el telón ya se abrió
        self.telon = _telon(S.WIDTH // 2 + 40, S.HEIGHT)
        self.cenefa = _cenefa(S.WIDTH)
        self.foco = _foco(S.WIDTH, S.HEIGHT)
        self.bordes = (CX + 30, CX - 30)
        self.listo, self.espera = threading.Event(), 0.0      # el campus se prepara mientras saludan
        threading.Thread(target=self._precargar, daemon=True).start()

    def _precargar(self):
        try:
            textures.precargar(self.menu.world)
        finally:
            self.listo.set()

    def handle_event(self, ev):
        if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.terminar()

    def terminar(self):
        self.listo.wait(30)                       # si saltan la intro, que termine de preparar el campus
        self.app.change(self.menu)

    def update(self, dt):
        self.t += dt
        if self.t > VAN - 0.05 and not self.listo.is_set() and self.espera < 30:
            self.t, self.espera = VAN - 0.05, self.espera + dt    # el telón no se abre hasta que todo esté listo
        if self.t >= VAN:
            self.menu.update(dt)
        if self.t >= FIN:
            self.terminar()

    def _avatar(self, i):
        """Posición, imagen y mano de Sebastian (i = 0, izquierda) o Isaac (i = 1, derecha)."""
        poses, t, lado = self.app.sprites.avatares[("sebas", "isaac")[i]], self.t, (-1, 1)[i]
        hacia_centro = "derecha" if i == 0 else "izquierda"
        hacia_afuera = "izquierda" if i == 0 else "derecha"
        if t < LLEGAN:
            k = _suave((t - ENTRA * 0.4) / (LLEGAN - ENTRA * 0.4))
            x = CX + lado * (S.WIDTH * 0.62 - (S.WIDTH * 0.62 - 170) * k)
            img = caminando(poses["base"][hacia_centro], t)
        elif t < SALUDAN:
            x = CX + lado * 170
            img = poses["saluda"]["frente"][(0, 1, 0, 2)[int((t + i * 0.25) * 6) % 4]]
        elif t < VAN:
            k = _suave((t - SALUDAN) / (VAN - SALUDAN))
            x = CX + lado * (170 - 120 * k)
            img = caminando(poses["base"][hacia_centro], t)
        else:
            k = (t - VAN) / (JALAN - VAN)
            x = CX + lado * (50 + (S.WIDTH * 0.62 - 50) * k ** 1.15)
            img = caminando(poses["jala"][hacia_afuera], t, 7)
        img = a_alto(img, ALTO)
        mano = x - lado * img.get_width() * 0.42
        return x, img, mano

    def draw(self, surf):
        if self.t >= VAN:
            self.menu.draw(surf)
        else:
            surf.fill((10, 6, 10))
        avatares = [self._avatar(i) for i in (0, 1)]
        if self.t >= VAN:
            self.bordes = (min(self.bordes[0], avatares[0][2]), max(self.bordes[1], avatares[1][2]))
        izq, der = self.bordes
        w = self.telon.get_width()
        if izq > 0:
            mitad = pygame.transform.scale(self.telon, (int(min(w, izq)), S.HEIGHT))
            surf.blit(mitad, (0, 0))
        if der < S.WIDTH:
            mitad = pygame.transform.scale(self.telon, (int(min(w, S.WIDTH - der)), S.HEIGHT))
            surf.blit(pygame.transform.flip(mitad, True, False), (int(der), 0))
        luz = 1 - _suave((self.t - VAN) / 0.6)
        if luz > 0:
            foco = self.foco
            if luz < 1:
                foco = self.foco.copy()
                foco.fill((int(255 * luz),) * 3, special_flags=pygame.BLEND_RGB_MULT)
            surf.blit(foco, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        texto = 1 - _suave((self.t - SALUDAN) / (VAN - SALUDAN))
        tt = self.t - (LLEGAN + 0.1)
        if tt > 0 and texto > 0:
            img = self.fonts.get(64, True).render("SEBASTIAN E ISAAC"[: int(tt * 20)], True, ORO)
            img.set_alpha(int(255 * texto))
            surf.blit(img, img.get_rect(midtop=(CX, 130)))
            if tt > 0.7:
                img = self.fonts.get(34, True).render("presentan", True, (250, 240, 228))
                img.set_alpha(int(255 * texto * _suave((tt - 0.7) / 0.4)))
                surf.blit(img, img.get_rect(midtop=(CX, 210)))
        for x, img, _ in avatares:
            if -120 < x < S.WIDTH + 120:
                sh = pygame.Surface((120, 22), pygame.SRCALPHA)
                pygame.draw.ellipse(sh, (0, 0, 0, 120), sh.get_rect())
                surf.blit(sh, sh.get_rect(center=(x, PISO - 4)))
                surf.blit(img, img.get_rect(midbottom=(x, PISO)))
        surf.blit(self.cenefa, (0, -int(110 * _suave((self.t - JALAN + 0.5) / 0.6))))
        if self.t < ENTRA:
            velo = pygame.Surface((S.WIDTH, S.HEIGHT))
            velo.set_alpha(int(255 * (1 - self.t / ENTRA)))
            surf.blit(velo, (0, 0))
        if self.espera > 0 and not self.listo.is_set():
            puntos = "." * (1 + int(self.espera * 3) % 3)
            ui.text(surf, self.fonts, "preparando el campus" + puntos, (20, S.HEIGHT - 10), 15, (200, 170, 160), False,
                    "bottomleft")
        if self.t < VAN:
            ui.text(surf, self.fonts, "cualquier tecla para saltar", (S.WIDTH - 20, S.HEIGHT - 10), 15,
                    (200, 170, 160), False, "bottomright")
