"""Avisos en tres niveles para no tapar la pantalla.

importante: una sola caja arriba al centro; si llegan varios, hacen cola.
personal:   texto corto que flota sobre Chais (+8 planchas, Hey Fit...).
ambiente:   lista pequeña a la izquierda, bajo el panel de vida (máx. 3).
"""
import pygame

from . import settings as S
from . import ui


class Avisos:
    def __init__(self, fonts):
        self.fonts = fonts
        self.cola = []
        self.personales = []
        self.ambiente = []
        self.arena = False                      # batalla final: un aviso a la vez, bajo la barra del Tigre
        self.y_amb = 196                        # los de ambiente van debajo de las misiones secundarias
        self.caja_ult = None                    # dónde quedó el aviso importante (para no taparlo)

    def agregar(self, texto, dur=3.0, color=(255, 245, 220), nivel="importante", quien=None, icono=None):
        if nivel == "personal":
            if any(p[0] == texto and p[4] is quien for p in self.personales):
                return
            self.personales.append([texto, min(2.6, max(1.6, dur)), color, 0.0, quien])
            self.personales = self.personales[-3:]
        elif nivel == "ambiente":
            for a in self.ambiente:
                if a[0] == texto:
                    a[1], a[3] = 4.0, a[3] + 1
                    return
            self.ambiente.append([texto, 4.0, color, 1])
            self.ambiente = self.ambiente[-3:]
        elif self.arena:
            if self.cola and self.cola[0][0] == texto:
                self.cola[0][1] = max(self.cola[0][1], dur)
                return
            self.cola = [[texto, dur, color, 0.0, icono]]
        else:
            if any(c[0] == texto for c in self.cola):
                return
            self.cola.append([texto, dur, color, 0.0, icono])

    def update(self, dt):
        for c in self.cola[1:]:
            c[3] -= dt
        self.cola = self.cola[:1] + [c for c in self.cola[1:] if c[3] > -10]
        if self.cola:
            actual = self.cola[0]
            actual[3] = max(0.0, actual[3]) + dt
            if len(self.cola) > 1:
                actual[1] = min(actual[1], 2.4)
            actual[1] -= dt * (1 + 0.3 * (len(self.cola) - 1))
            if actual[1] <= 0:
                self.cola.pop(0)
        for p in self.personales:
            p[1] -= dt
            p[3] += dt
        self.personales = [p for p in self.personales if p[1] > 0]
        for a in self.ambiente:
            a[1] -= dt
        self.ambiente = [a for a in self.ambiente if a[1] > 0]

    # ------------------------------------------------------------------
    def draw(self, surf, cam, player, personales=True):
        self._importante(surf)
        if personales:
            self.sobre(surf, cam, player)
        self._ambiente(surf)

    def _importante(self, surf):
        self.caja_ult = None
        if not self.cola:
            return
        texto, t, color, edad, icono = self.cola[0]
        edad = max(0.0, edad)
        lado = 44 if icono else 0
        lineas = ui.wrap_teclas(texto, self.fonts, 18, 560 - lado)
        h = max(14 + 24 * len(lineas), 46 if icono else 0)
        if self.arena:                                  # angosta y sin deslizarse sobre la barra del Tigre
            w = min(660, max(ui.ancho_teclas(self.fonts, ln, 18) for ln in lineas) + 56)
            caja = pygame.Rect(S.WIDTH // 2 - w // 2, 80, w, h)
        else:
            caja = pygame.Rect(S.WIDTH // 2 - 290, 100, 580, h)
            caja.y += int(max(0.0, 0.18 - edad) * 120)
        alfa = max(0, int(215 * min(1.0, t * 2, edad * 6)))
        ui.panel(surf, caja, alpha=alfa, border=color)
        self.caja_ult = caja.copy()
        pygame.draw.rect(surf, color, (caja.x + 6, caja.y + 7, 5, h - 14), border_radius=2)
        if icono:
            img = icono.copy()
            img.set_alpha(alfa + 40)
            surf.blit(img, img.get_rect(center=(caja.x + 36, caja.centery)))
        y = caja.centery - 12 * len(lineas)
        for i, ln in enumerate(lineas):
            ui.texto_teclas(surf, self.fonts, ln, (S.WIDTH // 2 + 4 + lado // 2, y + i * 24), 18, color, True, "midtop")
        if len(self.cola) > 1:
            ui.text(surf, self.fonts, f"+{len(self.cola) - 1}", (caja.right - 10, caja.bottom - 18), 13,
                    (200, 200, 200), True, "topright")

    def sobre(self, surf, cam, player, solo=False):
        """Textos personales sobre quien los provocó (con solo=True, únicamente los de `player`)."""
        pila = {}
        for texto, t, color, edad, quien in reversed(self.personales):
            q = quien or player
            if solo and q is not player:
                continue
            p = (cam.w / 2, cam.h * 0.66) if cam.fp else cam.project(q.x, q.y, q.height + 30)
            if not p:
                continue
            i = pila.get(id(q), 0)
            pila[id(q)] = i + 1
            y = p[1] - 34 - i * 22 - edad * 14
            img = self.fonts.get(16, True).render(texto, True, color)
            img.set_alpha(int(255 * min(1.0, t * 2)))
            sombra = self.fonts.get(16, True).render(texto, True, (0, 0, 0))
            sombra.set_alpha(int(200 * min(1.0, t * 2)))
            r = img.get_rect(center=(p[0], y))
            surf.blit(sombra, r.move(1, 1))
            surf.blit(img, r)

    def _ambiente(self, surf):
        y = 116 if self.arena else self.y_amb
        font = self.fonts.get(14, True)
        for texto, t, color, n in self.ambiente:
            if n > 1:
                texto = f"{texto}  x{n}"
            lineas = ui.wrap(texto, font, 316)
            h = 6 + 18 * len(lineas)
            ui.panel(surf, (12, y, 330, h), alpha=int(150 * min(1.0, t)), border=None, radius=6)
            for i, ln in enumerate(lineas):
                img = font.render(ln, True, color)
                img.set_alpha(int(255 * min(1.0, t)))
                surf.blit(img, (20, y + 3 + i * 18))
            y += h + 4
