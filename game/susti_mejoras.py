"""Mejoras del modo SUSTI: cada tanto aparece un Formulario y eliges 1 de 3 (hasta nivel 3 cada una)."""
import math

import pygame

from . import settings as S
from . import ui

TOPE = 3
MEJORAS = {
    "doble": ("Plancha doble", lambda n: f"Lanzas {n + 1} plancha{'s' if n else ''} extra en abanico."),
    "grapas": ("Grapas", lambda n: f"Cada plancha atraviesa {n + 1} monstruo{'s' if n else ''} más."),
    "bond": ("Papel bond grueso", lambda n: f"+30 % de daño (en total +{30 * (n + 1)} %)."),
    "mochila": ("Mochila grande", lambda n: "+10 planchas máximas y te llena 10."),
    "zapatillas": ("Zapatillas", lambda n: f"Caminas {12 * (n + 1)} % más rápido."),
    "taper": ("Taper del comedor", lambda n: "+25 de vida máxima y te cura 40."),
    "cafe": ("Café cargado", lambda n: "La AMANECIDA se llena 30 % más rápido."),
    "racha": ("Racha", lambda n: "El combo aguanta 1.5 s más."),
    "reloj": ("Reloj adelantado", lambda n: "Cada derrota da 0.4 s más de tiempo."),
    "iman": ("Imán", lambda n: "Atraes paquetes y Hey Fit desde más lejos."),
    "pesada": ("Plancha pesada", lambda n: "Cada plancha empuja hacia atrás y frena un instante al monstruo."),
}


class Mejoras:
    def __init__(self, rnd):
        self.rnd = rnd
        self.nivel = {k: 0 for k in MEJORAS}
        self.ultima = set()

    def __getitem__(self, k):
        return self.nivel[k]

    def ofrecer(self):
        """3 mejoras distintas; si alcanza, ninguna de la oferta anterior."""
        libres = [k for k in MEJORAS if self.nivel[k] < TOPE]
        nuevas = [k for k in libres if k not in self.ultima]
        base = nuevas if len(nuevas) >= 3 else libres
        oferta = self.rnd.sample(base, min(3, len(base)))
        self.ultima = set(oferta)
        return oferta

    def aplicar(self, k, play):
        self.nivel[k] += 1
        if k == "mochila":
            S.PLAYER_MAX_AMMO += 10
        for p in play.jugadores:                     # en cooperativo la mejora es del equipo
            if k == "mochila":
                p.ammo = min(S.PLAYER_MAX_AMMO, p.ammo + 10)
            elif k == "taper":
                p.max_hp += 25
                p.heal(40)

    @property
    def tomadas(self):
        return [(MEJORAS[k][0], n) for k, n in self.nivel.items() if n]


class Eleccion:
    """Pantalla de las 3 cartas (el juego queda en pausa)."""
    W, H, GAP = 300, 210, 30

    def __init__(self, play, oferta):
        self.play, self.oferta, self.sel, self.t = play, oferta, 0, 0.0

    def rects(self):
        total = len(self.oferta) * self.W + (len(self.oferta) - 1) * self.GAP
        x0 = S.WIDTH // 2 - total // 2
        return [pygame.Rect(x0 + i * (self.W + self.GAP), 250, self.W, self.H) for i in range(len(self.oferta))]

    def handle_event(self, ev):
        """Devuelve la clave elegida o None."""
        if self.t < 0.35:
            return None
        if ev.type == pygame.KEYDOWN:
            k = ev.key
            if k in (pygame.K_LEFT, pygame.K_a):
                self.sel = (self.sel - 1) % len(self.oferta)
            elif k in (pygame.K_RIGHT, pygame.K_d):
                self.sel = (self.sel + 1) % len(self.oferta)
            elif pygame.K_1 <= k < pygame.K_1 + len(self.oferta):
                return self.oferta[k - pygame.K_1]
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_e):
                return self.oferta[self.sel]
        elif ev.type == pygame.MOUSEMOTION:
            for i, r in enumerate(self.rects()):
                if r.collidepoint(ev.pos):
                    self.sel = i
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for i, r in enumerate(self.rects()):
                if r.collidepoint(ev.pos):
                    return self.oferta[i]
        return None

    def draw(self, surf):
        play, f = self.play, self.play.app.fonts_menu
        velo = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        velo.fill((6, 10, 24, int(170 * min(1.0, self.t / 0.2))))
        surf.blit(velo, (0, 0))
        ui.text(surf, f, "¡FORMULARIO!", (S.WIDTH // 2, 150), 48, (140, 230, 255), True, "midtop")
        ui.text(surf, f, "Elige una mejora", (S.WIDTH // 2, 206), 22, (230, 236, 245), False, "midtop")
        for i, (k, r) in enumerate(zip(self.oferta, self.rects())):
            elegida = i == self.sel
            r = r.move(0, -8 if elegida else 0)
            ui.panel(surf, r, color=(20, 30, 52), alpha=245, border=(140, 230, 255) if elegida else (90, 110, 140),
                     radius=14)
            nombre, desc = MEJORAS[k]
            n = play.mejoras[k]
            ui.text(surf, f, f"[{i + 1}]", (r.x + 14, r.y + 12), 18, (170, 190, 220), True)
            ui.text(surf, f, "NUEVA" if n == 0 else f"Nivel {n + 1}", (r.right - 14, r.y + 14), 16,
                    (255, 214, 120), True, "topright")
            ui.text(surf, f, nombre, (r.centerx, r.y + 48), 28, (255, 255, 255), True, "midtop")
            y = r.y + 100
            for ln in ui.wrap(desc(n), f.get(19), r.w - 36):
                ui.text(surf, f, ln, (r.centerx, y), 19, (220, 228, 240), False, "midtop")
                y += 26
            for j in range(TOPE):
                c = (140, 230, 255) if j < n else (255, 214, 120) if j == n else (60, 70, 90)
                pygame.draw.circle(surf, c, (r.centerx + (j - 1) * 22, r.bottom - 22), 7)
        ui.text(surf, f, "1 / 2 / 3, flechas + ENTER o clic", (S.WIDTH // 2, 490), 17, (190, 200, 220), False,
                "midtop")


def hoja_formulario():
    """Sprite del Formulario: hoja de fórmulas que brilla celeste."""
    s = pygame.Surface((26, 32), pygame.SRCALPHA)
    pygame.draw.rect(s, (140, 230, 255), (0, 0, 26, 32), border_radius=4)
    pygame.draw.rect(s, (250, 252, 255), (2, 2, 22, 28), border_radius=3)
    for y in (9, 14, 19, 24):
        pygame.draw.line(s, (150, 180, 220), (6, y), (20, y), 1)
    pygame.draw.lines(s, (30, 60, 140), False, [(17, 5), (8, 5), (13, 11), (8, 17), (17, 17)], 2)
    return s


def dibujar_formulario(play, surf, fo, img):
    from .engine3d import blit_billboard
    bob = 10 + math.sin(fo["t"] * 3) * 5
    cam = play.cam
    base, alto = cam.project(fo["x"], fo["y"], 0), cam.project(fo["x"], fo["y"], 140)
    if base and alto:
        a = int(110 + 60 * math.sin(fo["t"] * 4))
        haz = pygame.Surface((10, max(1, int(base[1] - alto[1]))), pygame.SRCALPHA)
        haz.fill((140, 230, 255, a // 2))
        surf.blit(haz, (int(base[0]) - 5, int(alto[1])))
    blit_billboard(surf, cam, img, fo["x"], fo["y"], bob, 30)
