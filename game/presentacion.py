"""Intro al abrir el juego: telón rojo, Sebas e Isaac en el escenario y el telón se abre sobre el menú."""
import math

import pygame

from . import settings as S
from . import ui
from .menu import TitleScene
from .sprites import a_alto, caminando

ENTRA, ABRE1, TEXTO, ABRE2, FIN = 0.6, 1.6, 1.4, 3.9, 5.1
ROJO = (150, 20, 36)
ORO = (226, 178, 70)


def _suave(k):
    k = min(1.0, max(0.0, k))
    return k * k * (3 - 2 * k)


def _telon(w, h):
    """Mitad del telón: pliegues verticales sombreados y ribete dorado abajo."""
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    for x in range(w):
        k = 0.55 + 0.45 * math.cos(x * math.tau / 46) ** 2
        c = tuple(int(v * k) for v in ROJO)
        pygame.draw.line(s, c, (x, 0), (x, h))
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


class PresentacionScene:
    def __init__(self, app):
        self.app, self.fonts, self.t = app, app.fonts, 0.0
        self.menu = TitleScene(app)
        self.telon = _telon(S.WIDTH // 2 + 60, S.HEIGHT)
        self.cenefa = _cenefa(S.WIDTH)

    def handle_event(self, ev):
        if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.terminar()

    def terminar(self):
        self.app.change(self.menu)

    def update(self, dt):
        self.t += dt
        if self.t >= ABRE2:
            self.menu.update(dt)
        if self.t >= FIN:
            self.terminar()

    def _escenario(self, surf):
        """Tablas, foco de luz y los dos avatares saludando."""
        surf.fill((10, 6, 10))
        piso = S.HEIGHT - 170
        for i, y in enumerate(range(piso, S.HEIGHT, 18)):
            c = (70 + i * 4, 44 + i * 3, 30 + i * 2)
            pygame.draw.rect(surf, c, (0, y, S.WIDTH, 18))
            pygame.draw.line(surf, (40, 24, 18), (0, y), (S.WIDTH, y))
        foco = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        cx = S.WIDTH // 2
        pygame.draw.polygon(foco, (255, 240, 200, 36), [(cx - 70, 0), (cx + 70, 0), (cx + 300, piso + 60),
                                                         (cx - 300, piso + 60)])
        for r in range(260, 40, -20):
            pygame.draw.ellipse(foco, (255, 236, 190, 10), (cx - r, piso + 40 - r * 0.18, 2 * r, r * 0.36))
        surf.blit(foco, (0, 0))
        sp = self.app.sprites
        k = _suave((self.t - ABRE1 + 0.2) / 0.5)
        for i, (hoja, nombre) in enumerate(((sp.sebas, "Sebas"), (sp.isaac, "Isaac"))):
            x = cx + (-120 if i == 0 else 120)
            bote = abs(math.sin(self.t * 4 + i * 1.3)) * 10 * k
            img = a_alto(caminando(hoja["frente"], self.t + i * 0.3, 6) if self.t < ABRE2 else hoja["frente"][0], 230)
            img.set_alpha(int(255 * k))
            sh = pygame.Surface((130, 24), pygame.SRCALPHA)
            pygame.draw.ellipse(sh, (0, 0, 0, int(140 * k)), sh.get_rect())
            surf.blit(sh, sh.get_rect(center=(x, piso + 66)))
            surf.blit(img, img.get_rect(midbottom=(x, piso + 70 - bote)))
            if k > 0.5:
                ui.text(surf, self.fonts, nombre, (x, piso + 82), 22, (255, 236, 190), True, "midtop")
        tt = self.t - TEXTO
        if tt > 0:
            nombre = "SEBAS E ISAAC"
            vis = nombre[: int(tt * 18)]
            ui.text(surf, self.fonts, vis, (cx, 96), 60, ORO, True, "midtop")
            if tt > 1.0:
                a = _suave((tt - 1.0) / 0.5)
                img = self.fonts.get(30).render("presentan", True, (246, 238, 226))
                img.set_alpha(int(255 * a))
                surf.blit(img, img.get_rect(midtop=(cx, 170)))

    def draw(self, surf):
        abre1 = _suave((self.t - ABRE1) / 0.9) * 0.6
        abre2 = _suave((self.t - ABRE2) / (FIN - ABRE2))
        k = abre1 + (1 - abre1) * abre2
        if self.t >= ABRE2:
            self.menu.draw(surf)
        else:
            self._escenario(surf)
            apagon = _suave((self.t - (ABRE2 - 0.45)) / 0.4)
            if apagon > 0:
                velo = pygame.Surface((S.WIDTH, S.HEIGHT))
                velo.set_alpha(int(255 * apagon))
                surf.blit(velo, (0, 0))
        w = self.telon.get_width()
        ancho = int(w * (1 - 0.35 * k))
        mitad = pygame.transform.scale(self.telon, (ancho, S.HEIGHT))
        dx = int((S.WIDTH // 2 + 60) * k)
        surf.blit(mitad, (S.WIDTH // 2 - ancho + 30 - dx, 0))
        surf.blit(pygame.transform.flip(mitad, True, False), (S.WIDTH // 2 - 30 + dx, 0))
        surf.blit(self.cenefa, (0, -int(110 * abre2)))
        if self.t < ENTRA:
            velo = pygame.Surface((S.WIDTH, S.HEIGHT))
            velo.set_alpha(int(255 * (1 - self.t / ENTRA)))
            surf.blit(velo, (0, 0))
        if self.t < ABRE2:
            ui.text(surf, self.fonts, "cualquier tecla para saltar", (S.WIDTH - 20, S.HEIGHT - 12), 14,
                    (200, 170, 160), False, "bottomright")
