"""Mejoras del modo SUSTI: cada tanto aparece un Formulario y eliges 1 de 3 (hasta nivel 3 cada una)."""
import math

import pygame

from . import settings as S
from . import ui
from .iconos import icono

TOPE = 3
UNICAS = {"vaquita"}                          # no se mejoran: se toman una vez


def tope(k):
    return 1 if k in UNICAS else TOPE
MEJORAS = {
    "doble": ("Plancha doble", lambda n: f"Lanzas {n + 1} plancha{'s' if n else ''} extra en abanico."),
    "grapas": ("Grapas", lambda n: f"Cada plancha atraviesa {n + 1} monstruo{'s' if n else ''} más."),
    "bond": ("Papel bond grueso", lambda n: f"+30 % de daño (en total +{30 * (n + 1)} %)."),
    "mochila": ("Mochila grande", lambda n: "+10 planchas máximas y 10 de regalo."),
    "zapatillas": ("Zapatillas", lambda n: f"Caminas {12 * (n + 1)} % más rápido."),
    "taper": ("Taper del comedor", lambda n: "+25 de vida máxima y te cura 40."),
    "cafe": ("Café cargado", lambda n: "Tu barra de CAOS se llena 30 % más rápido."),
    "racha": ("Racha", lambda n: "El combo aguanta 1.5 s más."),
    "reloj": ("Reloj adelantado", lambda n: "Cada derrota da 0.3 s más de tiempo."),
    "iman": ("Imán", lambda n: "Atraes paquetes y Hey Fit desde más lejos."),
    "pesada": ("Plancha pesada", lambda n: "Cada plancha empuja hacia atrás y frena un instante al monstruo."),
    "amanecida_larga": ("Amanecida larga", lambda n: "Tu AMANECIDA dura 2 s más."),
    "segundo_aire": ("Segundo aire", lambda n: "Al activar la AMANECIDA te curas 25."),
    "capi_grande": ("Capibara grande", lambda n: "El pisotón del capibara llega más lejos."),
    "capi_terco": ("Capibara terco", lambda n: "El modo capibara dura 2 s más."),
    "grupo_grande": ("Grupo grande", lambda n: f"Llega{'n' if n else ''} {n + 1} compañero{'s' if n else ''} más del grupo."),
    "apuntes": ("Apuntes compartidos", lambda n: "Tu grupo lanza planchas 25 % más rápido."),
    "mas_lluvia": ("Tormenta de goles", lambda n: "Cada lluvia trae 2 pelotas más."),
    "golazo_largo": ("Tiempo extra", lambda n: "El MODO GOLAZO dura 2 s más."),
    "mecha_corta": ("Mecha corta", lambda n: "Las cajas sorpresa revientan más rápido."),
    "caja_grande": ("Caja premium", lambda n: "Sorpresas más fuertes: más radio, cartas y bombitas."),
    "vaquita": ("Bendición de Vaquita", lambda n: "Una vez te salva de caer (de a dos, al primero que caiga)."),
}
DOBLES = {"cafe", "bond", "zapatillas", "taper"}         # de a dos rinden el doble: los monstruos se adaptan el doble
EQUIPO = {"mochila", "reloj", "racha", "vaquita"} | DOBLES   # de a dos: cuentan para los dos
PROPIAS = {"amanecida_larga": "chais", "segundo_aire": "chais", "capi_grande": "crackpi", "capi_terco": "crackpi",
           "grupo_grande": "willy", "apuntes": "willy", "mas_lluvia": "edy", "golazo_largo": "edy",
           "mecha_corta": "darcy", "caja_grande": "darcy"}


class Mejoras:
    def __init__(self, rnd):
        self.rnd = rnd
        self.nivel = {k: 0 for k in MEJORAS}
        self.ultima = set()

    def __getitem__(self, k):
        return self.nivel[k]

    def ofrecer(self, pj="chais"):
        """3 mejoras distintas; si alcanza, ninguna de la oferta anterior. Las propias, sólo a su dueño."""
        libres = [k for k in MEJORAS if self.nivel[k] < tope(k) and PROPIAS.get(k, pj) == pj]
        nuevas = [k for k in libres if k not in self.ultima]
        base = nuevas if len(nuevas) >= 3 else libres
        oferta = self.rnd.sample(base, min(3, len(base)))
        self.ultima = set(oferta)
        return oferta

    def aplicar(self, k, play, quien=None):
        equipo = quien is None or k in EQUIPO
        for mej in {id(m): m for m in (getattr(q, "mejoras", self) for q in play.jugadores)}.values() \
                if equipo else [self]:
            mej.nivel[k] += 1
        play.mult += S.MEJORA_VIDA * (2 if quien is not None and k in DOBLES else 1)   # se adaptan al equipo
        if k == "mochila":
            S.PLAYER_MAX_AMMO += 10
        for p in play.jugadores if equipo else [quien]:
            if k == "mochila":
                p.ammo = min(S.PLAYER_MAX_AMMO, p.ammo + 10)
            elif k == "taper":
                p.max_hp += 25
                p.heal(40)
        if k == "vaquita":
            play.bendicion = True

    @property
    def tomadas(self):
        return [(MEJORAS[k][0], n) for k, n in self.nivel.items() if n]


class Eleccion:
    """Pantalla de las 3 cartas (el juego queda en pausa)."""
    W, H, GAP = 300, 262, 30

    TECLAS = (((pygame.K_a,), (pygame.K_d,)), ((pygame.K_LEFT,), (pygame.K_RIGHT,)))

    def __init__(self, play, oferta, mej=None, quien=None):
        self.play, self.oferta, self.sel, self.t = play, oferta, 0, 0.0
        self.mej, self.quien = mej or play.mejoras, quien

    def handle_mitad(self, ev):
        """De a dos: cada uno elige con sus teclas. Devuelve la clave elegida o None."""
        if self.t < 0.3 or ev.type != pygame.KEYDOWN:
            return None
        chais = getattr(self.quien, "slot", 0) == 0
        izq, der = self.TECLAS[0 if chais else 1]
        if ev.key in izq:
            self.sel = (self.sel - 1) % len(self.oferta)
        elif ev.key in der:
            self.sel = (self.sel + 1) % len(self.oferta)
        elif chais and pygame.K_1 <= ev.key < pygame.K_1 + len(self.oferta):
            return self.oferta[ev.key - pygame.K_1]
        elif ev.key in (pygame.K_e, pygame.K_SPACE) if chais else \
                any(ev.key == pygame.key.key_code(n) for n in S.J2_LANZAR + S.J2_USAR):
            return self.oferta[self.sel]
        return None

    def texto(self, k, n):
        return MEJORAS[k][1](n)

    def draw_mitad(self, surf):
        """Las 3 cartas en la mitad de quien recogió el Formulario (el juego sigue)."""
        f, w = self.play.app.fonts_menu, surf.get_width()
        resta = max(0.0, S.ELECCION_TIEMPO - self.t)
        ui.text(surf, f, f"¡FORMULARIO!  {int(resta) + 1} s", (w // 2, 346), 28, (140, 230, 255), True, "midtop")
        ui.bar(surf, pygame.Rect(w // 2 - 120, 381, 240, 8), resta / S.ELECCION_TIEMPO, (140, 230, 255))
        cw, gap = 186, 10
        x0 = w // 2 - (3 * cw + 2 * gap) // 2
        for i, k in enumerate(self.oferta):
            elegida = i == self.sel
            r = pygame.Rect(x0 + i * (cw + gap), 396 - (4 if elegida else 0), cw, 188)
            ui.panel(surf, r, color=(20, 30, 52), alpha=240, border=(140, 230, 255) if elegida else (90, 110, 140),
                     radius=12)
            nombre = MEJORAS[k][0]
            n = self.mej[k]
            ui.text(surf, f, "NUEVA" if n == 0 else f"Nivel {n + 1}", (r.right - 10, r.y + 8), 13, (255, 214, 120),
                    True, "topright")
            if k in EQUIPO:
                ui.text(surf, f, "PARA LOS 2", (r.x + 10, r.y + 8), 13, (170, 255, 190), True)
            surf.blit(icono(k, 44), (r.centerx - 22, r.y + 22))
            y = r.y + 68
            for ln in ui.wrap(nombre, f.get(19, True), r.w - 16):
                ui.text(surf, f, ln, (r.centerx, y), 19, (255, 255, 255), True, "midtop")
                y += 22
            y += 2
            for ln in ui.wrap(self.texto(k, n), f.get(15), r.w - 20)[:3]:
                ui.text(surf, f, ln, (r.centerx, y), 15, (232, 238, 248), False, "midtop")
                y += 19
            for j in range(tope(k)):
                c = (140, 230, 255) if j < n else (255, 214, 120) if j == n else (60, 70, 90)
                pygame.draw.circle(surf, c, (r.centerx + (j - 1) * 18, r.bottom - 10), 5)
        pista = "A / D elegir · E tomar" if getattr(self.quien, "slot", 0) == 0 else "flechas elegir · J / K tomar"
        ui.text(surf, f, pista, (w // 2, 590), 15, (200, 210, 230), False, "midtop")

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
        f = self.play.app.fonts_menu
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
            nombre = MEJORAS[k][0]
            n = self.mej[k]
            ui.text(surf, f, f"[{i + 1}]", (r.x + 14, r.y + 12), 18, (170, 190, 220), True)
            ui.text(surf, f, "NUEVA" if n == 0 else f"Nivel {n + 1}", (r.right - 14, r.y + 14), 16,
                    (255, 214, 120), True, "topright")
            pygame.draw.circle(surf, (36, 52, 84), (r.centerx, r.y + 52), 38)
            surf.blit(icono(k, 62), (r.centerx - 31, r.y + 21))
            ui.text(surf, f, nombre, (r.centerx, r.y + 98), 28, (255, 255, 255), True, "midtop")
            y = r.y + 146
            for ln in ui.wrap(self.texto(k, n), f.get(19), r.w - 36):
                ui.text(surf, f, ln, (r.centerx, y), 19, (220, 228, 240), False, "midtop")
                y += 26
            for j in range(tope(k)):
                c = (140, 230, 255) if j < n else (255, 214, 120) if j == n else (60, 70, 90)
                pygame.draw.circle(surf, c, (r.centerx + (j - 1) * 22, r.bottom - 22), 7)
        ui.text(surf, f, "1 / 2 / 3, flechas + ENTER o clic", (S.WIDTH // 2, 526), 17, (190, 200, 220), False,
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
