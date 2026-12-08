"""Modo SUSTI: elegir personaje. Chais y Crackpi siempre; Willy, Edy y Darcy se desbloquean ayudándolos
en la campaña. De a dos, cada uno elige con sus teclas y no pueden repetir."""
import math
import random

import pygame

from . import settings as S
from . import transiciones as TR
from . import ui
from .demo_poder import DemoPoder
from .sprites import a_alto
from .susti import PERSONAJES

ORDEN = ("chais", "crackpi", "willy", "edy", "darcy")
PISTAS = {"willy": "Ayuda al grupo de Rydel y habla con Willy", "edy": "Gánale los penales a Edy",
          "darcy": "Gánale el trilero a Darcy"}
TECLA_PODER = ("Q", "L")
COLORES = ((255, 150, 160), (130, 200, 255))
TECLAS = (((pygame.K_a,), (pygame.K_d,), (pygame.K_e, pygame.K_SPACE)),
          ((pygame.K_LEFT,), (pygame.K_RIGHT,), (pygame.K_k, pygame.K_j, pygame.K_RETURN, pygame.K_KP_ENTER)))


class ElegirScene:
    def __init__(self, app, modo, jugadores=1):
        self.app, self.modo, self.n, self.t = app, modo, jugadores, 0.0
        self.fonts = app.fonts_menu
        self.libres = {"chais", "crackpi"} | set(app.guardado.personajes)
        self.cursor = [0, 1][:jugadores]
        self.listo = [False] * jugadores
        self.temblor, self.aviso, self.saliendo = {}, None, None
        rnd = random.Random(3)
        self.estrellas = [(rnd.randrange(S.WIDTH), rnd.randrange(S.HEIGHT), rnd.random() * 6) for _ in range(80)]
        w, h, gap, y = (110, 140, 12, 474) if jugadores == 1 else (100, 124, 12, 496)
        x0 = (641 if jugadores == 1 else S.WIDTH // 2 - (len(ORDEN) * (w + gap) - gap) // 2)
        self._rects = [pygame.Rect(x0 + i * (w + gap), y, w, h) for i in range(len(ORDEN))]
        self.demos, self._cache = {}, {}

    # --- entrada ----------------------------------------------------------------
    def handle_event(self, ev):
        if self.saliendo:
            return
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and self.n == 1:
            for i, r in enumerate(self._rects):
                if r.collidepoint(ev.pos):
                    if self.cursor[0] == i:
                        self._confirmar(0)
                    else:
                        self.cursor[0] = i
                        self.app.audio.play("blip")
            return
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key == pygame.K_ESCAPE:
            if any(self.listo):
                self.listo = [False] * self.n
            else:
                self._volver()
            return
        teclas = TECLAS if self.n == 2 else ((TECLAS[0][0] + TECLAS[1][0], TECLAS[0][1] + TECLAS[1][1],
                                               TECLAS[0][2] + TECLAS[1][2]),)
        for j, (izq, der, ok) in enumerate(teclas):
            if ev.key in izq and not self.listo[j]:
                self._mover(j, -1)
            elif ev.key in der and not self.listo[j]:
                self._mover(j, 1)
            elif ev.key in ok:
                if self.listo[j]:
                    self.listo[j] = False
                else:
                    self._confirmar(j)

    def _mover(self, j, d):
        self.cursor[j] = (self.cursor[j] + d) % len(ORDEN)
        self.app.audio.play("blip")

    def _confirmar(self, j):
        pj = ORDEN[self.cursor[j]]
        if pj not in self.libres:
            self.temblor[pj], self.aviso = 0.35, (f"Bloqueado: {PISTAS[pj]} en la campaña.", 2.6)
            self.app.audio.play("hurt")
            return
        otro = [ORDEN[self.cursor[k]] for k in range(self.n) if k != j and self.listo[k]]
        if pj in otro:
            self.temblor[pj], self.aviso = 0.35, ("Ese ya lo eligió tu pata.", 2.0)
            self.app.audio.play("hurt")
            return
        self.listo[j] = True
        self.app.audio.play("pickup")
        if all(self.listo):
            self.saliendo = 0.0

    def _volver(self):
        from .menu import TitleScene
        t = TitleScene(self.app)
        t.ir("susti", 1 if self.modo == "meta" else 2)
        t.susti_jugadores = self.n
        self.app.change(t)

    # --- lógica -----------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        for k in list(self.temblor):
            self.temblor[k] -= dt
            if self.temblor[k] <= 0:
                del self.temblor[k]
        if self.aviso:
            self.aviso = (self.aviso[0], self.aviso[1] - dt) if self.aviso[1] > dt else None
        for j in range(self.n):
            pj = ORDEN[self.cursor[j]]
            d = self.demos.get(j)
            if pj in self.libres and (d is None or d.pj != pj):
                d = self.demos[j] = DemoPoder(self.app.sprites, pj, *self._demo_rect(j).size)
            if d is not None and d.pj == pj:
                d.update(dt)
        if self.saliendo is not None:
            self.saliendo += dt
            if self.saliendo > 0.7:
                from .susti import SustiScene
                pjs = tuple(ORDEN[c] for c in self.cursor)
                self.app.change(SustiScene(self.app, self.modo, jugadores=self.n, personajes=pjs),
                                TR.Entrada("iris", 0.6))

    # --- dibujo -----------------------------------------------------------------
    def _demo_rect(self, j):
        return pygame.Rect(640, 104, 600, 322) if self.n == 1 else pygame.Rect(290 + 640 * j, 252, 320, 200)

    def _alto(self, img, h):
        k = (id(img), h)
        if k not in self._cache:
            self._cache[k] = a_alto(img, h)
        return self._cache[k]

    def draw(self, surf):
        f = self.fonts
        surf.fill((14, 12, 32))
        for x, y, fase in self.estrellas:
            b = int(110 + 100 * (0.5 + 0.5 * math.sin(self.t * 2 + fase)))
            pygame.draw.circle(surf, (b, b, min(255, b + 20)), (x, y), 1)
        if self.n == 1:
            ui.text(surf, f, "Elige tu personaje", (40, 22), 34, (255, 236, 160), True)
            self._ficha(surf, 0, pygame.Rect(0, 0, S.WIDTH, S.HEIGHT))
            pista = "A / D o flechas: elegir      ENTER: confirmar      ESC: volver"
        else:
            ui.text(surf, f, "Elijan sus personajes", (S.WIDTH // 2, 18), 34, (255, 236, 160), True, "midtop")
            pygame.draw.line(surf, (90, 84, 120), (S.WIDTH // 2, 92), (S.WIDTH // 2, 460), 2)
            for j in range(2):
                self._ficha(surf, j, pygame.Rect(640 * j, 0, 640, S.HEIGHT))
            pista = "J1: A / D y E      J2: flechas y K      ESC: volver"
        for i, pj in enumerate(ORDEN):
            self._miniatura(surf, i, pj)
        if self.aviso:
            ui.text(surf, f, self.aviso[0], (S.WIDTH // 2, 642), 20, (255, 170, 150), True, "midtop")
        elif all(self.listo):
            ui.text(surf, f, "¡A darle!", (S.WIDTH // 2, 636), 30, (150, 255, 180), True, "midtop")
        ui.text(surf, f, pista, (S.WIDTH // 2, 690), 17, (190, 184, 214), False, "midtop")
        if self.saliendo:
            velo = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
            velo.fill((0, 0, 0, int(255 * min(1.0, self.saliendo / 0.7))))
            surf.blit(velo, (0, 0))

    def _ficha(self, surf, j, area):
        f, sp = self.fonts, self.app.sprites
        pj = ORDEN[self.cursor[j]]
        libre = pj in self.libres
        nombre, poder, col, desc = PERSONAJES[pj]
        hoja, celebra, _ = sp.de(pj)
        solo = self.n == 1
        cx, base, alto = (area.x + 420, 612, 470) if solo else (area.x + 150, 470, 320)
        d = alto if solo else int(alto * 0.84)
        luz = pygame.Surface((d, d), pygame.SRCALPHA)
        for k in range(6):
            pygame.draw.circle(luz, (*(col if libre else (90, 84, 120)), 10), (d // 2, d // 2), d // 2 - k * d // 14)
        surf.blit(luz, luz.get_rect(center=(cx, base - alto // 2)))
        pygame.draw.ellipse(surf, (6, 6, 14), (cx - alto // 5, base - 12, 2 * alto // 5, 24))
        if self.listo[j]:
            img, dy = self._alto(celebra[(0, 1, 0, 2)[int(self.t * 6) % 4]], alto), 0
        else:
            img, dy = self._alto(hoja["frente"][0], alto), round(math.sin(self.t * 2.2) * 3)
        if not libre:
            img = img.copy()
            img.fill((30, 26, 50), special_flags=pygame.BLEND_RGB_MIN)
        if pj in self.temblor:
            cx += int(math.sin(self.temblor[pj] * 60) * 8)
        surf.blit(img, img.get_rect(midbottom=(cx, base + dy)))
        if solo:
            tx, ty, ancho, t_nombre = area.x + 48, 236, 250, 60
        else:
            tx, ty, ancho, t_nombre = area.x + 290, 86, 320, 40
            etq = f.get(15, True).render(f"J{j + 1}" + ("  LISTO" if self.listo[j] else ""), True, (20, 16, 30))
            bg = etq.get_rect(topleft=(tx, ty)).inflate(14, 6)
            bg.topleft = (tx, ty)
            pygame.draw.rect(surf, COLORES[j], bg, border_radius=8)
            surf.blit(etq, etq.get_rect(center=bg.center))
            ty += 28
        if solo:
            ui.text(surf, f, "PERSONAJE", (tx, ty), 16, (190, 184, 214), True)
            ty += 22
        ui.text(surf, f, nombre if libre else "???", (tx, ty), t_nombre, (255, 255, 255) if libre else (130, 124, 160), True)
        ty += t_nombre + (16 if solo else 8)
        ui.text(surf, f, poder if libre else "BLOQUEADO", (tx, ty), 22 if solo else 19, col if libre else (200, 150, 150), True)
        ty += 34 if solo else 28
        txt = desc if libre else PISTAS[pj] + " en la campaña."
        for ln in ui.wrap(txt, f.get(17 if solo else 15), ancho)[:4 if solo else 3]:
            ui.text(surf, f, ln, (tx, ty), 17 if solo else 15, (226, 222, 240) if libre else (170, 164, 196), False)
            ty += 23 if solo else 19
        if solo and self.listo[0]:
            ui.text(surf, f, "¡LISTO!", (tx, ty + 12), 26, (150, 255, 180), True)
        self._vitrina(surf, j, pj, libre, col)

    def _vitrina(self, surf, j, pj, libre, col):
        f = self.fonts
        r = self._demo_rect(j)
        marco = r.inflate(16, 16)
        if self.n == 1:
            marco.y -= 30
            marco.h += 30
        ui.panel(surf, marco, color=(26, 22, 40), alpha=250, border=col if libre else (90, 84, 120), radius=12)
        if self.n == 1:
            ui.text(surf, f, "PODER" + (f":  {PERSONAJES[pj][1]}" if libre else ""), (marco.x + 16, marco.y + 8), 18,
                    (255, 236, 160), True)
            if libre:
                ui.text(surf, f, f"tecla {TECLA_PODER[0]}", (marco.right - 16, marco.y + 10), 16, (190, 184, 214),
                        False, "topright")
        d = self.demos.get(j)
        if libre and d is not None and d.pj == pj:
            d.draw(surf, r, self.app.sprites.de(pj)[0])
            if d.activo and self.n == 1:
                ui.text(surf, f, "¡" + PERSONAJES[pj][1] + "!", (r.x + 14, r.y + 10), 20, col, True)
        else:
            pygame.draw.rect(surf, (16, 14, 26), r)
            c = (r.centerx, r.centery - 14)
            pygame.draw.arc(surf, (120, 114, 150), (c[0] - 18, c[1] - 34, 36, 40), 0, math.pi, 5)
            pygame.draw.rect(surf, (120, 114, 150), (c[0] - 26, c[1] - 14, 52, 40), border_radius=6)
            ui.text(surf, f, "Desbloquéalo en la campaña", (r.centerx, c[1] + 40), 17, (170, 164, 196), False, "midtop")

    def _miniatura(self, surf, i, pj):
        f, sp = self.fonts, self.app.sprites
        r = self._rects[i].copy()
        libre = pj in self.libres
        quienes = [j for j in range(self.n) if self.cursor[j] == i]
        if quienes:
            r.y -= 8
        borde = COLORES[quienes[0]] if len(quienes) == 1 else (255, 236, 160) if quienes else (70, 64, 96)
        ui.panel(surf, r, color=(34, 30, 60) if quienes else (22, 20, 38), alpha=240, border=borde, radius=10)
        if len(quienes) == 2:
            pygame.draw.rect(surf, COLORES[1], r.inflate(8, 8), 3, border_radius=12)
        img = self._alto(sp.de(pj)[0]["frente"][0], r.h - 40)
        if not libre:
            img = img.copy()
            img.fill((30, 26, 50), special_flags=pygame.BLEND_RGB_MIN)
        surf.blit(img, img.get_rect(midbottom=(r.centerx, r.bottom - 24)))
        ui.text(surf, f, PERSONAJES[pj][0] if libre else "???", (r.centerx, r.bottom - 22), 15,
                (255, 255, 255) if libre else (130, 124, 160), True, "midtop")
        for k, j in enumerate(quienes):
            if self.n == 1:
                break
            t = f.get(13, True).render(f"J{j + 1}", True, (20, 16, 30))
            bg = t.get_rect(center=(r.centerx + (k - (len(quienes) - 1) / 2) * 34, r.y - 4)).inflate(10, 4)
            pygame.draw.rect(surf, COLORES[j], bg, border_radius=6)
            surf.blit(t, t.get_rect(center=bg.center))
