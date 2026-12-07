"""Antes del cooperativo: prueba de teclado para ver que se registren las teclas de los dos a la vez."""
import math

import pygame

from . import settings as S
from . import ui
from .sprites import a_alto, caminando

J1 = {"arriba": pygame.K_w, "izquierda": pygame.K_a, "abajo": pygame.K_s, "derecha": pygame.K_d,
      "lanzar": pygame.K_SPACE, "usar": pygame.K_e, "poder": pygame.K_q, "extra": pygame.K_f}
J2 = {"arriba": pygame.K_UP, "izquierda": pygame.K_LEFT, "abajo": pygame.K_DOWN, "derecha": pygame.K_RIGHT,
      "lanzar": pygame.K_j, "usar": pygame.K_k, "poder": pygame.K_l, "extra": pygame.K_i}
ROTULOS = {pygame.K_w: "W", pygame.K_a: "A", pygame.K_s: "S", pygame.K_d: "D", pygame.K_SPACE: "ESPACIO",
           pygame.K_e: "E", pygame.K_q: "Q", pygame.K_f: "F", pygame.K_j: "J", pygame.K_k: "K", pygame.K_l: "L",
           pygame.K_i: "I"}
FLECHAS = {pygame.K_UP: 0, pygame.K_LEFT: 1, pygame.K_DOWN: 2, pygame.K_RIGHT: 3}


class PruebaTecladoScene:
    def __init__(self, app):
        self.app, self.t = app, 0.0
        self.fonts = app.fonts_menu
        self.vistas, self.maximo = {}, 0

    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            from .play import PlayScene
            from . import transiciones as TR
            self.app.audio.play("blip")
            self.app.change(PlayScene(self.app, coop=True, en_aula=True), TR.Entrada("iris", 0.6))
        elif ev.key == pygame.K_ESCAPE:
            self.app.go_title(None, "modo")

    def update(self, dt):
        self.t += dt
        k = pygame.key.get_pressed()
        apretadas = sum(1 for tecla in list(J1.values()) + list(J2.values()) if k[tecla])
        self.maximo = max(self.maximo, apretadas)
        for tecla in list(J1.values()) + list(J2.values()):
            if k[tecla]:
                self.vistas[tecla] = self.t

    def _tecla(self, surf, tecla, rect, k):
        encendida = k[tecla]
        vista = tecla in self.vistas
        fondo = (255, 214, 90) if encendida else (70, 120, 80) if vista else (50, 44, 62)
        pygame.draw.rect(surf, (20, 16, 26), rect.move(0, 4), border_radius=8)
        pygame.draw.rect(surf, fondo, rect.move(0, 2 if encendida else 0), border_radius=8)
        pygame.draw.rect(surf, (230, 226, 240), rect.move(0, 2 if encendida else 0), 2, border_radius=8)
        col = (30, 20, 20) if encendida else (240, 236, 246)
        c = rect.move(0, 2 if encendida else 0).center
        if tecla in FLECHAS:
            a = (-math.pi / 2, math.pi, math.pi / 2, 0)[FLECHAS[tecla]]
            pts = [(c[0] + math.cos(a) * 11, c[1] + math.sin(a) * 11),
                   (c[0] + math.cos(a + 2.4) * 9, c[1] + math.sin(a + 2.4) * 9),
                   (c[0] + math.cos(a - 2.4) * 9, c[1] + math.sin(a - 2.4) * 9)]
            pygame.draw.polygon(surf, col, pts)
        else:
            ui.text(surf, self.fonts, ROTULOS[tecla], c, 18 if len(ROTULOS[tecla]) > 2 else 24, col, True, "center",
                    shadow=False)

    def _jugador(self, surf, x, nombre, teclas, k, hojas):
        f = self.fonts
        ui.text(surf, f, nombre, (x, 190), 30, (255, 236, 160), True, "midtop")
        cx = x
        u = 58
        self._tecla(surf, teclas["arriba"], pygame.Rect(cx - u // 2, 240, u - 6, u - 6), k)
        for i, n in enumerate(("izquierda", "abajo", "derecha")):
            self._tecla(surf, teclas[n], pygame.Rect(cx - u // 2 + (i - 1) * u, 240 + u, u - 6, u - 6), k)
        for j, (n, rot) in enumerate((("lanzar", "lanzar"), ("usar", "usar"), ("poder", "verdad"),
                                      ("extra", "dorado"))):
            w = 120 if teclas[n] == pygame.K_SPACE else 64
            x0 = cx - 150 + j * 76 + (0 if j == 0 or teclas["lanzar"] != pygame.K_SPACE else 56)
            self._tecla(surf, teclas[n], pygame.Rect(x0, 380, w, 46), k)
            ui.text(surf, f, rot, (x0 + w // 2, 432), 15, (210, 204, 226), False, "midtop")
        mx = k[teclas["derecha"]] - k[teclas["izquierda"]]
        my = k[teclas["abajo"]] - k[teclas["arriba"]]
        vista = "derecha" if mx > 0 else "izquierda" if mx < 0 else "espalda" if my < 0 else "frente"
        cuadro = caminando(hojas[vista], self.t, 10) if (mx or my) else hojas["frente"][0]
        img = a_alto(cuadro, 120)
        r = img.get_rect(midbottom=(cx, 600 - (abs(math.sin(self.t * 12)) * 6 if (mx or my) else 0)))
        surf.blit(img, r)
        if k[teclas["lanzar"]]:
            pl = pygame.transform.rotate(pygame.transform.scale(self.app.sprites.plancha, (30, 24)), self.t * 720)
            surf.blit(pl, pl.get_rect(center=(r.centerx + 50, r.y + 30)))

    def draw(self, surf):
        f, k = self.fonts, pygame.key.get_pressed()
        surf.fill((22, 16, 30))
        for i in range(0, S.WIDTH, 40):
            pygame.draw.line(surf, (30, 24, 40), (i, 0), (i - 200, S.HEIGHT), 1)
        ui.text(surf, f, "Con tu Capichais: prueba de teclado", (S.WIDTH // 2, 40), 40, (255, 236, 160), True, "midtop")
        ui.text(surf, f, "Muévanse y lancen los dos a la vez: cada tecla que funciona se ilumina.",
                (S.WIDTH // 2, 100), 20, (226, 222, 240), False, "midtop")
        ui.text(surf, f, "Si alguna no se prende al apretar varias juntas, ese teclado no aguanta tantas a la vez.",
                (S.WIDTH // 2, 128), 17, (190, 184, 210), False, "midtop")
        sp = self.app.sprites
        self._jugador(surf, S.WIDTH // 4, "Chais (J1)", J1, k, sp.chais)
        self._jugador(surf, 3 * S.WIDTH // 4, "Crackpi (J2)", J2, k, sp.crackpi)
        pygame.draw.line(surf, (236, 190, 70), (S.WIDTH // 2, 190), (S.WIDTH // 2, 600), 2)
        ui.text(surf, f, f"Teclas a la vez: {sum(1 for t in list(J1.values()) + list(J2.values()) if k[t])}"
                         f"   (máximo logrado: {self.maximo})", (S.WIDTH // 2, 620), 20, (255, 255, 255), True, "midtop")
        ui.text(surf, f, "ENTER: ¡a jugar!      ESC: volver", (S.WIDTH // 2, S.HEIGHT - 50), 22,
                (236, 230, 246), False, "midtop")
