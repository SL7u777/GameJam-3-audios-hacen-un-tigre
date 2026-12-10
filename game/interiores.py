"""Interiores: el aula del Pabellón R, el comedor y el Rectorado.

Cada interior es un cuarto con su propio piso en perspectiva (el mismo
«modo 7» del campus), paredes y muebles hechos con cajas y gente quieta que
conversa. La pared sur es bajita para ver adentro, como en una maqueta.
Los cuartos están lejos del campus (desde x = 6000) para que ningún sistema
de afuera los toque.
"""
import math

import numpy as np
import pygame

from . import content as C
from . import settings as S
from . import ui
from .engine3d import blit_billboard, draw_box, draw_poly, draw_tank, wall_quad
from .entities import BELIEVER, Student
from .guia import imagen
from .sprites import SOURCE_COLORS
from .textures import Suelo, _a_superficie, _oscuro, _pared, _ruido_suave, _suave, grado, grado_sup, sombra_poligono

MURO = 14
VANO = 34               # medio ancho de la puerta
OSCURO = (22, 18, 20)


class Caja:
    def __init__(self, x0, y0, x1, y1, h, color, z0=0.0, tex=None, top=None, solida=True,
                 deco=None, lado=None, orden=None):
        self.x0, self.y0, self.x1, self.y1, self.h = x0, y0, x1, y1, h
        self.color, self.z0, self.tex, self.top = color, z0, tex, top
        self.solida, self.deco, self.lado = solida, deco, lado
        self.orden = y1 if orden is None else orden

    def draw(self, surf, cam):
        draw_box(surf, cam, self.x0, self.y0, self.x1, self.y1, self.h, self.color, top=self.top, z0=self.z0,
                 tex=self.tex, south_decor=self.deco, side_decor=self.lado)


class Piso(Suelo):
    """Piso del cuarto horneado una vez, con las sombras de muebles y paredes."""

    def __init__(self, cuarto, cam):
        self.X0, self.Y0 = cuarto.x0 - 60, cuarto.y0 - 60
        self.X1, self.Y1 = cuarto.x1 + 60, cuarto.y1 + 120
        super().__init__(cuarto, cam)

    def _hornear(self, cuarto):
        k = self.ESC
        W, H = int((self.X1 - self.X0) * k), int((self.Y1 - self.Y0) * k)
        P = lambda x, y: (int((x - self.X0) * k), int((y - self.Y0) * k))
        s = pygame.Surface((W, H))
        s.fill(OSCURO)
        a, b = P(cuarto.x0, cuarto.y0), P(cuarto.x1, cuarto.y1 + MURO)
        piso = pygame.Rect(a, (b[0] - a[0], b[1] - a[1]))
        s.set_clip(piso)
        cuarto.pintar_piso(s, piso, P)
        s.set_clip(None)
        a, b = P(cuarto.puerta_x - 60, cuarto.y1 + MURO), P(cuarto.puerta_x + 60, cuarto.y1 + 90)
        pygame.draw.rect(s, (200, 196, 186), (a, (b[0] - a[0], b[1] - a[1])))
        rng = np.random.default_rng(4)
        arr = pygame.surfarray.array3d(s).astype(np.float32)
        arr *= (1 + 0.07 * _ruido_suave(W, H, 18, rng))[..., None]
        sol = pygame.Surface((W, H))
        for c in cuarto.cajas:
            pts = sombra_poligono(c.x0, c.y0, c.x1, c.y1, c.z0 * 0.5, (c.z0 + c.h) * 0.5)
            pygame.draw.polygon(sol, (255, 0, 0), [P(*p) for p in pts])
        m = _suave(pygame.surfarray.array_red(sol).astype(np.float32) / 255, 2)
        arr *= (1 - 0.3 * m)[..., None]
        luz = pygame.Surface((W, H))                                   # sol de la tarde que entra por el oeste
        n, largo = 3, (cuarto.fondo - 120) / 3
        for i in range(n):
            ya = cuarto.y0 + 60 + i * largo + 14
            yb = ya + largo - 28
            pts = [(cuarto.x0, ya), (cuarto.x0, yb), (cuarto.x0 + 230, yb + 150), (cuarto.x0 + 230, ya + 150)]
            pygame.draw.polygon(luz, (255, 0, 0), [P(*p) for p in pts])
        haz = _suave(pygame.surfarray.array_red(luz).astype(np.float32) / 255, 3) * (1 - 0.5 * m)
        piso_m = np.zeros((W, H), np.float32)
        piso_m[piso.x:piso.right, piso.y:piso.bottom] = 1
        haz *= piso_m
        arr *= (1 + haz[..., None] * np.array((0.38, 0.26, 0.04), np.float32))
        borde = np.ones((W, H), np.float32)                             # penumbra al pie de las paredes
        borde[piso.x:piso.right, piso.y:piso.bottom] = 0
        cerca = _suave(borde, 6, 2)
        arr *= (1 - 0.35 * np.clip(cerca * 2, 0, 1) * piso_m)[..., None]
        out = _a_superficie(grado(arr))
        return out.convert() if pygame.display.get_surface() else out


def _baldosas(s, rect, lado, a, b, P, junta=None):
    """Mosaico de baldosas (ajedrez si a != b) sobre el rectángulo del piso."""
    paso = max(2, int(lado * Piso.ESC))
    for i, x in enumerate(range(rect.x, rect.right, paso)):
        for j, y in enumerate(range(rect.y, rect.bottom, paso)):
            pygame.draw.rect(s, a if (i + j) % 2 == 0 else b, (x, y, paso, paso))
            if junta:
                pygame.draw.rect(s, junta, (x, y, paso, paso), 1)


class Cuarto:
    nombre, de = "", ""
    ancho, fondo, alto = 760, 420, 120
    puerta = 0.5
    color_muro = (226, 220, 205)
    lineas = ()
    mirar = -60                   # la cámara mira un poco al norte del centro: el cuarto baja en pantalla

    def __init__(self, play, origen, salida):
        self.play = play
        self.x0, self.y0 = origen
        self.x1, self.y1 = self.x0 + self.ancho, self.y0 + self.fondo
        self.cx, self.cy = (self.x0 + self.x1) / 2, (self.y0 + self.y1) / 2
        self.puerta_x = self.x0 + self.ancho * self.puerta
        self.salida = salida
        self.entrada = (self.puerta_x, self.y1 - 34)
        self.cajas, self.gente, self.extras = [], [], []
        self.habla_t = 1.5
        self.particulas, self.t = [], 0.0
        self.rng = np.random.default_rng(len(self.nombre) + 1)
        self.fuente = lambda n, b=True: play.fonts.get(n, b)
        self._paredes()
        self.construir()
        self.solidas = [c for c in self.cajas if c.solida]
        self.piso = None

    # --- geometría ----------------------------------------------------------
    def _paredes(self):
        x0, y0, x1, y1, h = self.x0, self.y0, self.x1, self.y1, self.alto
        corte = (58, 48, 50)
        self.cajas.append(Caja(x0 - MURO, y0 - MURO, x1 + MURO, y0, h, self.color_muro, tex=self._textura_final(),
                               top=corte, orden=y0 - 2000))
        for xa, xi in ((x0 - MURO, x0 + 0.6), (x1, x1 - 0.6)):
            self.cajas.append(Caja(xa, y0, xa + MURO, y1, h, self.color_muro, top=corte, orden=y0 - 1000,
                                   lado=lambda s, c, lado, xi=xi: self._ventanas(s, c, xi)))
        px = self.puerta_x
        self.cajas.append(Caja(x0 - MURO, y1, px - VANO, y1 + MURO, 24, self.color_muro, top=corte))
        self.cajas.append(Caja(px + VANO, y1, x1 + MURO, y1 + MURO, 24, self.color_muro, top=corte))

    def _ventanas(self, surf, cam, x):
        """Ventanas con luz de día en la cara interior de las paredes laterales."""
        n = 3
        largo = (self.fondo - 120) / n
        for i in range(n):
            ya = self.y0 + 60 + i * largo + 14
            draw_poly(surf, cam, wall_quad(x, ya, x, ya + largo - 28, 44, self.alto - 22), (120, 112, 104))
            draw_poly(surf, cam, wall_quad(x, ya + 3, x, ya + largo - 31, 47, self.alto - 25), (176, 208, 228))

    def fondo_tex(self):
        w, h = self.ancho + 2 * MURO, self.alto
        return _pared(w, h, _oscuro(self.color_muro, 0.95), self.rng, losas=1000)

    def _textura_final(self):
        return grado_sup(self.fondo_tex())

    def construir(self):
        pass

    def pintar_piso(self, s, rect, P):
        _baldosas(s, rect, 40, (196, 192, 184), (190, 186, 178), P, (176, 172, 165))

    def persona(self, x, y, variante=None, img=None, nombre=None, mira=(0.0, 1.0)):
        g = Student(x, y, int(self.rng.integers(12)) if variante is None else variante, self.play.rnd)
        g.img, g.nombre, g.mira = img, nombre, mira
        self.gente.append(g)
        return g

    def planta(self, x, y):
        sp = self.play.sprites
        self.extras.append((x, y, lambda s, c: blit_billboard(s, c, sp.palm, x, y, 0, 48)))
        self.cajas.append(Caja(x - 9, y - 9, x + 9, y + 2, 12, (150, 80, 50), top=(70, 50, 35)))

    # --- colisiones (misma interfaz que World) --------------------------------
    def blocked(self, x, y, r):
        if not (self.x0 + r <= x <= self.x1 - r and self.y0 + r <= y <= self.y1 + 40):
            return True
        if y > self.y1 - r and abs(x - self.puerta_x) > VANO - r:
            return True
        return any(c.x0 - r < x < c.x1 + r and c.y0 - r < y < c.y1 + r for c in self.solidas)

    def bloquea_plancha(self, x, y, r):
        """La plancha vuela por encima de carpetas y mesas (más bajas que ella)."""
        if not (self.x0 <= x <= self.x1 and self.y0 <= y <= self.y1 + 40):
            return True
        return any(c.z0 + c.h > 26 and c.x0 - r < x < c.x1 + r and c.y0 - r < y < c.y1 + r for c in self.solidas)

    def move(self, x, y, dx, dy, r):
        if self.blocked(x, y, r):
            return x + dx, y + dy
        if not self.blocked(x + dx, y, r):
            x += dx
        if not self.blocked(x, y + dy, r):
            y += dy
        return x, y

    def nearest_free(self, x, y, r=12):
        return (x, y) if not self.blocked(x, y, r) else self.entrada

    # --- lógica ---------------------------------------------------------------
    def cerca(self, pos, r=S.INTERACT_RANGE):
        p = self.play.player
        return math.hypot(pos[0] - p.x, pos[1] - p.y) < r

    def debe_salir(self):
        return self.play.player.y > self.y1 + 6

    def update(self, dt):
        rnd = self.play.rnd
        for g in self.gente:
            g.tick_speech(dt)
            g.anim_t += dt * 0.12
            if g.state == BELIEVER:
                g.chat_t -= dt
                if g.chat_t <= 0:
                    g.chat_t = rnd.uniform(3, 6)
                    g.say(rnd.choice(C.RUMOR_LINES), "rumor", 1.8)
        self.t += dt
        self._vida(dt)
        self.habla_t -= dt
        if self.habla_t <= 0:
            self.habla_t = rnd.uniform(1.6, 3.0)
            libres = [g for g in self.gente if not g.speech and g.state != BELIEVER and g.img is None]
            if libres and self.lineas:
                rnd.choice(libres).say(rnd.choice(self.lineas), "normal", 2.2)
        self.actualizar(dt)

    def actualizar(self, dt):
        pass

    # --- que la gente haga cosas ----------------------------------------------
    ACTIVIDADES = ("mira",)

    def _vida(self, dt):
        rnd = self.play.rnd
        for g in self.gente:
            if g.img is not None or g.state == BELIEVER or getattr(g, "camina", None):
                continue
            if not hasattr(g, "mira0"):
                g.mira0 = g.mira
            g.act_t = getattr(g, "act_t", rnd.uniform(0, 3)) - dt
            if g.act_t <= 0:
                g.act, g.act_t = rnd.choice(self.ACTIVIDADES), rnd.uniform(2.5, 6)
                g.festeja_f, g.brinco, g.ocupado, g.mira = None, 0.0, False, g.mira0
            act = getattr(g, "act", "mira")
            fase = self.t + g.x * 0.01
            if act == "escribe":
                g.brinco, g.ocupado = 0.8 * abs(math.sin(fase * 9)), True
                if rnd.random() < dt * 3:
                    self.particula(g.x + rnd.uniform(-5, 5), g.y + 8, 18, (60, 60, 70), 0.5, sube=2)
            elif act == "mano":
                g.festeja_f, g.ocupado = 1, True
            elif act == "duerme":
                g.ocupado = True
                if rnd.random() < dt * 1.2:
                    self.particula(g.x + 6, g.y, 58, (220, 230, 255), 1.6, sube=14, texto="z")
            elif act == "come":
                g.brinco, g.ocupado = 1.6 * max(0.0, math.sin(fase * 3.5)), False
            elif act == "charla":
                vecino = min((o for o in self.gente if o is not g), key=lambda o: abs(o.x - g.x) + abs(o.y - g.y) * 3)
                g.mira, g.ocupado = ((1.0 if vecino.x > g.x else -1.0), 0.0), True
            else:
                g.ocupado = False
        for q in self.particulas:
            q["t"] += dt
            q["z"] += q["sube"] * dt
            q["x"] += math.sin(q["t"] * 3 + q["fase"]) * 4 * dt
        self.particulas = [q for q in self.particulas if q["t"] < q["vida"]][-80:]

    def particula(self, x, y, z, color, vida, sube=8.0, texto=None, r=1.5):
        self.particulas.append({"x": x, "y": y, "z": z, "t": 0.0, "vida": vida, "sube": sube, "color": color,
                                "texto": texto, "r": r, "fase": self.play.rnd.uniform(0, 6)})

    def _dibujar_particulas(self, surf, cam):
        for q in self.particulas:
            pr = cam.project(q["x"], q["y"], q["z"])
            if not pr:
                continue
            a = max(0.0, 1 - q["t"] / q["vida"])
            if q["texto"]:
                img = self.fuente(14 + int(4 * q["t"] / q["vida"])).render(q["texto"], True, q["color"])
                img.set_alpha(int(255 * a))
                surf.blit(img, img.get_rect(center=pr[:2]))
            else:
                r = max(1, int(q["r"] * pr[2] * (1 + q["t"])))
                s = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
                pygame.draw.circle(s, (*q["color"], int(200 * a)), (r, r), r)
                surf.blit(s, (pr[0] - r, pr[1] - r))
        for k in range(14):                                       # polvo flotando en el sol de la ventana
            x = self.x0 + 30 + (k * 53 + self.t * 6) % 200
            y = self.y0 + 80 + (k * 97) % (self.fondo - 140)
            pr = cam.project(x, y, 30 + 25 * math.sin(self.t * 0.6 + k))
            if pr:
                surf.fill((255, 244, 210), (int(pr[0]), int(pr[1]), 2, 2))

    def al_entrar(self):
        pass

    def interaccion(self):
        propia = self.propia()
        if propia:
            return propia
        if self.cerca((self.puerta_x, self.y1 + 10), 40):          # no al entrar: tapaba a Chais
            return (f"Salir {self.de}", "salir")
        return None

    def propia(self):
        return None

    def interactuar(self, kind):
        pass

    def objetivo(self):
        return (f"Sal {self.de} por la puerta", (self.puerta_x, self.y1 + 30))

    # --- dibujo ---------------------------------------------------------------
    def draw_ground(self, surf, cam):
        if self.piso is None:
            self.piso = Piso(self, cam)
        self.piso.draw(surf, cam)

    def drawables(self, items, dibujar_persona):
        for c in self.cajas:
            items.append((None, c.orden, c.draw))
        for g in self.gente:
            items.append((g.x, g.y, lambda s, c, g=g: dibujar_persona(s, c, g)))
        items.extend(self.extras)

    def draw_top(self, surf, cam):
        self._dibujar_particulas(surf, cam)
        for g in self.gente:
            if not g.nombre or g.speech:
                continue
            pr = cam.project(g.x, g.y, 0)
            if pr:
                ui.text(surf, self.play.fonts, g.nombre, (pr[0], pr[1] - 56 * pr[2] - 2), 13, (255, 255, 255), True,
                        "midbottom")


# ----------------------------------------------------------------------------
def _cartel(s, fuente, rect, fondo, lineas, color, marco=None):
    if marco:
        pygame.draw.rect(s, marco, rect.inflate(8, 8))
    pygame.draw.rect(s, fondo, rect)
    y = rect.y + 5
    for texto, tam in lineas:
        img = fuente(tam).render(texto, True, color)
        s.blit(img, img.get_rect(midtop=(rect.centerx, y)))
        y += img.get_height() + 1


def _plato(surf, cam, x, y, z):
    """Arroz con pollo y un vaso de chicha morada sobre la mesa."""
    p = cam.project(x, y, z)
    if not p:
        return
    k = p[2]
    r = max(3, int(15 * k))
    pygame.draw.ellipse(surf, (236, 236, 230), (p[0] - r, p[1] - r * 0.5, 2 * r, r))
    pygame.draw.ellipse(surf, (246, 240, 214), (p[0] - r * 0.7, p[1] - r * 0.35, r * 1.2, r * 0.6))
    pygame.draw.ellipse(surf, (196, 120, 52), (p[0] + r * 0.05, p[1] - r * 0.3, r * 0.6, r * 0.45))
    v = cam.project(x + 20, y - 2, z)
    if v:
        w = max(2, int(4 * k))
        pygame.draw.rect(surf, (96, 34, 92), (v[0] - w, v[1] - 3 * w, 2 * w, 3 * w))
        pygame.draw.rect(surf, (226, 226, 236), (v[0] - w, v[1] - 3 * w, 2 * w, 3 * w), 1)


def _cuaderno(surf, cam, x, y, z):
    p = cam.project(x, y, z)
    if not p:
        return
    w, h = max(3, int(9 * p[2])), max(2, int(5 * p[2]))
    pygame.draw.rect(surf, (246, 246, 240), (p[0] - w, p[1] - h, 2 * w, h))
    pygame.draw.line(surf, (110, 120, 170), (p[0], p[1] - h), (p[0], p[1] - 1))
    pygame.draw.line(surf, (60, 60, 70), (p[0] + w * 0.3, p[1] - h * 0.4), (p[0] + w * 0.8, p[1] - h * 0.7))


class Aula(Cuarto):
    """Aula R-205 del Pabellón R: aquí empieza el día de Chais."""
    nombre, de = "aula", "del aula"
    ancho, fondo = 760, 420
    puerta = 0.16
    lineas = C.AULA_LINEAS
    ACTIVIDADES = ("escribe", "escribe", "escribe", "mira", "mano", "duerme", "charla")

    def fondo_tex(self):
        s = super().fondo_tex()
        w, h = s.get_size()
        s.fill((150, 152, 150), (0, h - 34, w, 34))
        pygame.draw.line(s, (120, 122, 120), (0, h - 35), (w, h - 35))
        r = pygame.Rect(w // 2 - 175, 16, 350, 66)
        pygame.draw.rect(s, (115, 85, 55), r.inflate(10, 10))
        pygame.draw.rect(s, (40, 72, 54), r)
        for _ in range(60):
            s.set_at((int(self.rng.integers(r.x, r.right)), int(self.rng.integers(r.y, r.bottom))), (70, 100, 82))
        for texto, tam, y in (("EXAMEN FINAL  3:00 PM", 22, 6), ("Cálculo III", 15, 32), ("f'(x) = 2x + 1", 15, 48)):
            img = self.fuente(tam).render(texto, True, (236, 240, 230))
            s.blit(img, img.get_rect(midtop=(r.centerx, r.y + y)))
        pygame.draw.rect(s, (160, 130, 95), (r.x, r.bottom + 5, r.w, 3))
        reloj = (w - 110, 36)
        pygame.draw.circle(s, (250, 250, 245), reloj, 13)
        pygame.draw.circle(s, (40, 40, 45), reloj, 13, 2)
        pygame.draw.line(s, (40, 40, 45), reloj, (reloj[0], reloj[1] - 9), 2)
        pygame.draw.line(s, (40, 40, 45), reloj, (reloj[0] + 7, reloj[1]), 2)
        _cartel(s, self.fuente, pygame.Rect(70, 26, 96, 30), (150, 30, 45), [("AULA R-205", 14)], (255, 255, 255))
        corcho = pygame.Rect(w - 230, 18, 90, 60)                     # periódico mural con avisos
        pygame.draw.rect(s, (120, 86, 56), corcho.inflate(6, 6))
        pygame.draw.rect(s, (196, 150, 98), corcho)
        for i, (c, dx, dy) in enumerate((((250, 250, 240), 6, 6), ((250, 226, 120), 40, 8), ((180, 220, 250), 14, 32),
                                          ((250, 190, 200), 52, 30))):
            pygame.draw.rect(s, c, (corcho.x + dx, corcho.y + dy, 28, 22))
            pygame.draw.circle(s, (200, 40, 40), (corcho.x + dx + 14, corcho.y + dy + 2), 2)
            for k in range(3):
                pygame.draw.line(s, (150, 150, 160), (corcho.x + dx + 4, corcho.y + dy + 8 + k * 4),
                                 (corcho.x + dx + 22, corcho.y + dy + 8 + k * 4))
        for x in range(10, w, 160):                                     # fluorescentes del techo
            pygame.draw.rect(s, (250, 250, 238), (x, 2, 70, 4))
        return s

    def construir(self):
        sp, cx = self.play.sprites, self.cx
        self.cajas.append(Caja(cx - 62, self.y0 + 62, cx + 62, self.y0 + 90, 26, (140, 98, 64), top=(166, 122, 82)))
        self.profe = self.persona(cx + 14, self.y0 + 56, img=sp.profe, nombre="Profe")
        sitios = []
        for fila in range(3):
            for col in range(5):
                x, y = self.x0 + 150 + col * 115, self.y0 + 178 + fila * 78
                self.cajas.append(Caja(x - 19, y, x + 19, y + 15, 18, (190, 165, 118), top=(214, 190, 140)))
                sitios.append((x, y - 3))
        ocupados = [0, 2, 3, 6, 7, 8, 10, 11, 13]
        for i in ocupados:
            self.persona(*sitios[i], mira=(0.0, -1.0))
            x, y = sitios[i]
            self.extras.append((None, y + 15.5, lambda s, c, x=x, y=y: _cuaderno(s, c, x, y + 10, 18)))
        self.audio = self.gente[1 + ocupados.index(7)]
        self.tres = [self.gente[1 + ocupados.index(i)] for i in (3, 6, 13)]
        # al creerse el rumor caminan por el pasillo hasta juntarse frente a la pizarra
        pasillos = [self.x0 + 207.5 + k * 115 for k in range(4)]
        ym = self.y0 + 138
        self.rutas = {}
        for g, mx in zip(self.tres, (self.cx - 50, self.cx, self.cx + 50)):
            ax = min(pasillos, key=lambda a: abs(a - g.x))
            self.rutas[id(g)] = [(ax, g.y), (ax, ym), (mx, ym)]
        self.planta(self.x1 - 30, self.y0 + 30)
        self.fase = 0                # 0: el del audio, 1: los otros tres, 2: listo
        self.juntos = False
        self.curado = False

    def al_entrar(self):
        if self.fase == 0 and self.audio.state != BELIEVER:
            self.audio.state = BELIEVER
            self.audio.say(C.AULA_AUDIO, "rumor", 4.0)

    def actualizar(self, dt):
        play = self.play
        self._profe(dt)
        if self.fase == 0 and self.audio.state != BELIEVER:
            self.fase = 1
            for g in self.tres:
                g.believe()
            play.player.wave_charges = max(1, play.player.wave_charges)     # una de práctica
            play.toast(play.con_teclas(C.AULA_TRES), 6, (180, 255, 190), icono=imagen(play.sprites, "monstruo", 32))
        elif self.fase == 1:
            creen = [g for g in self.tres if g.state == BELIEVER]
            for g in creen:
                ruta = self.rutas[id(g)]
                g.andando = bool(ruta)
                if not ruta:
                    continue
                tx, ty = ruta[0]
                dx, dy = tx - g.x, ty - g.y
                d = math.hypot(dx, dy)
                paso = 78 * dt                   # se apuran a juntarse
                if d <= paso:
                    g.x, g.y = tx, ty
                    ruta.pop(0)
                else:
                    g.x, g.y = g.x + dx / d * paso, g.y + dy / d * paso
                    g.mira = (dx, dy)
                g.anim_t += dt * 1.6
            if len(creen) == 3 and not self.juntos and not any(self.rutas[id(g)] for g in creen):
                self.juntos = True
                for g in creen:
                    g.say("¡Cierran la UNI!", "rumor", 2.5)
                play.toast(play.con_teclas(C.AULA_JUNTOS), 5, (255, 200, 150),
                           icono=imagen(play.sprites, "monstruo", 32))
            if not creen:
                for g in self.tres:
                    g.andando = False
                self.fase = 2
                self.curado = True
                play.toast(C.AULA_CURADO, 3.5, (200, 255, 200), icono=imagen(play.sprites, None, 30))

    def propia(self):
        if self.cerca((self.profe.x, self.profe.y + 50)):
            return ("Hablar con el profe", "profe")
        return None

    def interactuar(self, kind):
        if kind == "profe":
            n = len(self.play.player.sources)
            linea = (f"¿Ya tienes las fuentes? Llevas {n}/3. El rector las necesita." if n
                     else self.play.rnd.choice(C.AULA_PROFE))
            self.profe.say(linea, "curado", 3.0)

    def objetivo(self):
        p = self.play.player
        if self.fase == 0:
            return (self.play.con_teclas("Desmiente a tu compañero: {lanzar} plancha"), (self.audio.x, self.audio.y))
        creen = [g for g in self.tres if g.state == BELIEVER]
        if self.fase == 1 and creen:
            g = min(creen, key=lambda g: math.hypot(g.x - p.x, g.y - p.y))
            if self.juntos and p.wave_charges:
                return (self.play.con_teclas("¡Se juntaron! Acércate y usa la verdad {verdad}"), (g.x, g.y))
            return (f"Desmiente a los que se creyeron el rumor ({len(creen)})", (g.x, g.y))
        return super().objetivo()

    def pintar_piso(self, s, rect, P):
        _baldosas(s, rect, 40, (200, 197, 188), (194, 191, 182), P, (178, 175, 167))

    def _profe(self, dt):
        """El profe va de un lado a otro de la pizarra, escribe (cae polvo de tiza) y voltea a la clase."""
        p, rnd = self.profe, self.play.rnd
        if not hasattr(p, "plan"):
            p.plan, p.plan_t, p.destino = "escribe", 3.0, p.x
        p.plan_t -= dt
        if p.plan == "camina":
            d = p.destino - p.x
            paso = math.copysign(min(abs(d), 40 * dt), d)
            p.x += paso
            p.andando, p.mira = abs(d) > 1, (math.copysign(1.0, d), 0.0)
            p.anim_t += dt
            if abs(d) <= 1:
                p.plan, p.plan_t = "escribe", rnd.uniform(3, 5)
        elif p.plan == "escribe":
            p.andando, p.mira, p.ocupado = False, (0.0, -1.0), True
            if rnd.random() < dt * 6:
                self.particula(p.x + rnd.uniform(-8, 8), p.y - 18, 60 + rnd.uniform(0, 10), (245, 245, 240), 0.9,
                               sube=-30, r=1.2)
            if p.plan_t <= 0:
                p.plan, p.plan_t, p.ocupado = "voltea", rnd.uniform(2, 3.5), False
        elif p.plan == "voltea":
            p.andando, p.mira = False, (0.0, 1.0)
            if p.plan_t <= 0:
                p.plan, p.destino = "camina", self.cx + rnd.uniform(-150, 150)


class Comedor(Cuarto):
    """El comedor universitario: almorzar llena la vida (una vez)."""
    nombre, de = "comedor", "del comedor"
    ancho, fondo = 820, 440
    puerta = 0.86
    color_muro = (232, 226, 210)
    lineas = C.COMEDOR_LINEAS
    ACTIVIDADES = ("come", "come", "come", "charla", "mira")

    def fondo_tex(self):
        s = super().fondo_tex()
        w, h = s.get_size()
        s.fill((236, 238, 236), (0, h - 52, w, 52))
        for x in range(0, w, 12):
            pygame.draw.line(s, (200, 204, 204), (x, h - 52), (x, h))
        for y in range(h - 52, h, 12):
            pygame.draw.line(s, (200, 204, 204), (0, y), (w, y))
        pygame.draw.rect(s, (60, 54, 52), (140, h - 50, 400, 30))
        _cartel(s, self.fuente, pygame.Rect(200, 10, 180, 54), (40, 44, 42),
                [("MENÚ DEL DÍA", 15), ("Arroz con pollo", 13), ("Chicha morada", 13)], (250, 240, 200), (120, 90, 60))
        tv = pygame.Rect(600, 14, 120, 62)
        pygame.draw.rect(s, (25, 25, 28), tv.inflate(8, 8))
        pygame.draw.rect(s, (60, 90, 140), tv)
        pygame.draw.rect(s, (200, 30, 40), (tv.x, tv.bottom - 20, tv.w, 20))
        img = self.fuente(12).render("¿CIERRAN LA UNI?", True, (255, 255, 255))
        s.blit(img, img.get_rect(center=(tv.centerx, tv.bottom - 10)))
        img = self.fuente(12).render("ÚLTIMA HORA", True, (255, 230, 120))
        s.blit(img, img.get_rect(center=(tv.centerx, tv.y + 14)))
        return s

    def construir(self):
        sp, x0, y0 = self.play.sprites, self.x0, self.y0
        self.cajas.append(Caja(x0 + 140, y0 + 48, x0 + 540, y0 + 82, 32, (172, 178, 186), top=(205, 210, 216)))
        for ox in (210, 300, 400):
            self.extras.append((None, y0 + 82, lambda s, c, ox=ox: draw_tank(s, c, x0 + ox, y0 + 64, 32, 13, 11,
                                                                       (150, 152, 158))))
        self.personal = [self.persona(x0 + ox, y0 + 40, img=img, nombre=nombre)
                         for ox, img, nombre in ((230, sp.comedor[0], None), (340, sp.comedor[1], None),
                                                 (450, sp.comedor[2], "Señores del comedor"))]
        for fila in range(2):
            for col in range(3):
                x, y = x0 + 140 + col * 250, y0 + 190 + fila * 120
                self.cajas.append(Caja(x - 92, y, x + 92, y + 34, 24, (214, 214, 208), top=(234, 234, 228)))
                for k in range(3):
                    if self.rng.random() < 0.8:
                        g = self.persona(x - 60 + k * 60, y - 3)
                        self.extras.append((None, y + 34.5, lambda s, c, px=g.x, py=y: _plato(s, c, px, py + 12, 24)))
        for g in self.gente[-3:-1]:
            g.state = BELIEVER
        self.planta(x0 + 40, y0 + 30)
        self.comido = False
        self.vaciado = False

    def actualizar(self, dt):
        rnd, x0, y0 = self.play.rnd, self.x0, self.y0
        if rnd.random() < dt * 9:                                    # vapor de las ollas
            ox = rnd.choice((210, 300, 400))
            self.particula(x0 + ox + rnd.uniform(-6, 6), y0 + 64, 44, (250, 250, 250), 1.8, sube=18, r=2.4)
        for k, s in enumerate(self.personal):                         # sirven: van y vienen junto a las ollas
            base = getattr(s, "base_x", s.x)
            s.base_x = base
            dx = math.sin(self.t * 0.8 + k * 2.1) * 26
            s.andando = abs(math.cos(self.t * 0.8 + k * 2.1)) > 0.35
            s.mira = (math.copysign(1.0, math.cos(self.t * 0.8 + k * 2.1)), 0.0) if s.andando else (0.0, 1.0)
            s.x = base + dx
            s.anim_t += dt * 0.6

    def vaciar(self):
        """Fin del almuerzo: los que siguen creyendo salen al campus a contarlo."""
        self.vaciado = True
        play = self.play
        creyentes = [g for g in self.gente if g.state == BELIEVER]
        self.gente = [g for g in self.gente if g.img is not None]
        (px, py), _ = PUERTAS["comedor"]
        for i, g in enumerate(creyentes):
            x, y = play.world.nearest_free(px - 30 + i * 40, py + 40)
            s = Student(x, y, g.variant, play.rnd)
            s.believe()
            s.say(play.rnd.choice(C.RUMOR_LINES), "rumor", 2.5)
            play.students.append(s)
        if creyentes:
            play.toast(f"Salieron del comedor {len(creyentes)} que se creyeron el rumor... y lo van contando.",
                       4, (180, 255, 190), nivel="ambiente")
        return len(creyentes)

    def quien_atiende(self):
        """Quien atiende en el mostrador más cerca de Chais."""
        p = self.play.player
        return min(self.personal, key=lambda s: abs(s.x - p.x))

    def propia(self):
        if self.cerca((self.quien_atiende().x, self.y0 + 110), 90):
            return ("Ya almorzaste" if self.comido else "Almorzar (vida al máximo)", "almorzar")
        return None

    def interactuar(self, kind):
        play, p = self.play, self.play.player
        if kind != "almorzar":
            return
        if self.comido:
            self.quien_atiende().say("¡Ya comiste, joven! Deja para los demás.", "normal", 2.4)
            return
        self.comido = True
        cura = int(p.max_hp - p.hp)
        p.hp = p.max_hp
        self.quien_atiende().say(play.rnd.choice(C.COMEDOR_ATIENDE), "curado", 2.4)
        play.toast(C.COMEDOR_ALMUERZO, 3, (150, 255, 180), nivel="personal")
        play.float_text(p.x, p.y, 70, f"+{cura}", (120, 255, 150))
        play.audio.play("pickup")

    def objetivo(self):
        if not self.comido:
            return ("Almuerza en el mostrador [E]", (self.quien_atiende().x, self.y0 + 110))
        return super().objetivo()

    def pintar_piso(self, s, rect, P):
        _baldosas(s, rect, 40, (224, 212, 188), (176, 96, 74), P)


class Rectorado(Cuarto):
    """Despacho del rector: aquí se entregan las tres fuentes oficiales."""
    nombre, de = "rectorado", "del Rectorado"
    ancho, fondo, alto = 760, 470, 140
    puerta = 0.5
    color_muro = (236, 226, 204)
    mirar = -100

    def fondo_tex(self):
        s = super().fondo_tex()
        w, h = s.get_size()
        s.fill((96, 62, 42), (0, h - 54, w, 54))
        for x in range(0, w, 38):
            pygame.draw.rect(s, (110, 72, 50), (x + 4, h - 48, 30, 40), 1)
        pygame.draw.rect(s, (130, 90, 60), (0, h - 56, w, 3))
        placa = pygame.Rect(w // 2 - 160, 12, 320, 34)
        _cartel(s, self.fuente, placa, (120, 28, 40), [("UNIVERSIDAD NACIONAL DE INGENIERÍA", 15), ("Rectorado", 12)],
                (240, 210, 120), (200, 160, 70))
        for i, col in enumerate(((200, 30, 40), (250, 250, 250), (200, 30, 40))):
            s.fill(col, (w // 2 - 230 + i * 14, 20, 14, 46))
        pygame.draw.line(s, (180, 150, 90), (w // 2 - 232, 14), (w // 2 - 232, 84), 2)
        for x in (60, 150, w - 210, w - 120):
            r = pygame.Rect(x, 22, 54, 50)
            pygame.draw.rect(s, (190, 150, 70), r.inflate(8, 8))
            pygame.draw.rect(s, (60, 50, 46), r)
            pygame.draw.ellipse(s, (215, 175, 140), (r.centerx - 9, r.y + 8, 18, 22))
            pygame.draw.rect(s, (35, 35, 42), (r.centerx - 16, r.y + 32, 32, 18))
            pygame.draw.rect(s, (235, 235, 230), (r.centerx - 3, r.y + 32, 6, 8))
        return s

    def construir(self):
        sp, cx, x0, y0, x1 = self.play.sprites, self.cx, self.x0, self.y0, self.x1
        self.cajas.append(Caja(cx - 95, y0 + 86, cx + 95, y0 + 124, 30, (112, 72, 46), top=(136, 90, 58)))
        self.cajas.append(Caja(cx + 40, y0 + 92, cx + 70, y0 + 112, 2, (245, 245, 240), z0=30, solida=False,
                               top=(245, 245, 240)))
        self.rector = self.persona(cx, y0 + 78, img=sp.rector, nombre="Rector")
        for dx in (-78, 78):
            self.cajas.append(Caja(cx + dx - 16, y0 + 150, cx + dx + 16, y0 + 176, 20, (140, 36, 46),
                                   top=(160, 44, 54)))
        for xa in (x0, x1 - 28):
            self.cajas.append(Caja(xa, y0 + 40, xa + 28, y0 + 260, 96, (98, 64, 42), top=(84, 54, 36),
                                   lado=lambda s, c, lado, xa=xa: self._libros(s, c, xa)))
        self.cajas.append(Caja(x0 + 90, self.y1 - 150, x0 + 200, self.y1 - 118, 26, (120, 80, 52),
                               top=(146, 100, 66)))
        self.secretaria = self.persona(x0 + 145, self.y1 - 158, img=sp.secretaria, nombre="Secretaria")
        self.secretaria.teclea = sp.secretaria_teclea
        self.planta(x0 + 50, self.y1 - 40)
        self.planta(x1 - 50, self.y1 - 40)
        self.ingeniero = self.persona(x1 - 34, y0 + 26, img=sp.ingeniero, mira=(-1.0, 0.0))  # se asoma tras el estante
        self.ingeniero.ocupado, self.molesto, self.molesto_paso = True, 0.0, 0
        self.listo, self.entrega = False, None

    def _libros(self, surf, cam, xa):
        x = xa + 28.5 if xa < self.cx else xa - 0.5
        cols = ((118, 42, 40), (48, 66, 100), (60, 90, 62), (156, 130, 76), (88, 58, 80), (140, 120, 100))
        for z in (8, 36, 64):
            y, i = self.y0 + 48, 0
            while y < self.y0 + 250:
                largo = 14 + (i * 7) % 12
                quad = wall_quad(x, y, x, min(y + largo, self.y0 + 252), z, z + 22)
                draw_poly(surf, cam, quad, cols[(i * 7 + z) % 6])
                y += largo + 2
                i += 1

    def actualizar(self, dt):
        play = self.play
        r = self.rector
        sec = self.secretaria
        sec.ocupado, sec.mira = True, (0.0, 1.0)
        self._molesto(dt)
        if play.rnd.random() < dt * 5:                                # tecleo
            self.particula(sec.x + play.rnd.uniform(-8, 8), sec.y + 10, 30, (60, 60, 70), 0.35, sube=6, r=1)
        if not r.speech:                                              # lee y voltea las hojas
            r.ocupado, r.mira = True, ((0.0, 1.0) if int(self.t / 2.5) % 3 else (0.6, 0.8))
            if int(self.t * 2) % 9 == 0 and play.rnd.random() < dt * 4:
                self.particula(r.x + 24, r.y + 22, 34, (245, 245, 240), 0.6, sube=10, r=2)
        if self.entrega:
            self._entregar(dt)
            return
        cerca = [q for q in play.jugadores if math.hypot(r.x - q.x, r.y + 30 - q.y) < 110]
        if self.listo or play.ending or play.dialogo or not cerca:
            return
        if any(len(q.sources) == 3 for q in play.jugadores):
            self.listo = True
            self._reunion()
        elif not r.speech:
            r.say(play.rnd.choice(C.RECTOR_LINEAS), "normal", 2.5)

    FRASE = ("Cualquiera puede ser presidente del Perú...", "...¡pero no todos pueden ser ingenieros UNI!")

    def _molesto(self, dt):
        """Guiño escondido: el Ing. Espinoza Vásquez y su frase."""
        g, play = self.ingeniero, self.play
        self.molesto -= dt
        q = min(play.jugadores, key=lambda q: math.hypot(g.x - q.x, g.y - q.y))
        cerca = math.hypot(g.x - q.x, g.y - q.y) < 120
        g.nombre = "Ing. Espinoza Vásquez" if cerca else None
        g.mira = (q.x - g.x, q.y - g.y) if cerca else (-1.0, 0.0)
        n = math.hypot(*g.mira) or 1.0
        g.mira = (g.mira[0] / n, g.mira[1] / n)
        if self.molesto <= 0 and (cerca or 0 < self.molesto_paso < len(self.FRASE)) and not (play.dialogo or self.entrega):
            g.say(self.FRASE[self.molesto_paso % len(self.FRASE)], "normal", 2.6)
            self.molesto_paso = self.molesto_paso % len(self.FRASE) + 1
            self.molesto = 2.7 if self.molesto_paso < len(self.FRASE) else 10.0
        elif not cerca and self.molesto_paso >= len(self.FRASE):
            self.molesto_paso = 0

    ENTREGA_VUELO, ENTREGA_FIN = (0.7, 1.15, 1.6), 3.4

    def _reunion(self):
        """Sin charla: Chais se para frente al escritorio y le pone las tres fuentes en la mano al rector."""
        q = next(q for q in self.play.jugadores if len(q.sources) == 3)
        self.entrega = {"t": 0.0, "q": q, "x0": q.x, "y0": q.y, "fuentes": sorted(q.sources), "llego": 0}
        self.rector.speech = None
        self.play.audio.play("pickup")

    def _entregar(self, dt):
        e, play, r = self.entrega, self.play, self.rector
        e["t"] += dt
        q, t = e["q"], e["t"]
        k = min(1.0, t / 0.6)
        k = k * k * (3 - 2 * k)
        q.x = e["x0"] + (r.x - e["x0"]) * k
        q.y = e["y0"] + (r.y + 66 - e["y0"]) * k
        q.mira = q.facing = (0.0, -1.0)
        r.ocupado, r.mira = True, (0.0, 1.0)
        llegaron = sum(t >= v + 0.45 for v in self.ENTREGA_VUELO)
        while e["llego"] < llegaron:
            n = e["fuentes"][e["llego"]]
            e["llego"] += 1
            play.audio.play("source")
            for _ in range(6):
                self.particula(r.x + play.rnd.uniform(-14, 14), r.y + 14, 46, SOURCE_COLORS[n], 0.7, sube=24, r=2)
            self.particula(r.x, r.y + 10, 70, SOURCE_COLORS[n], 1.0, sube=20, texto=n)
        if llegaron == 3 and not r.speech and t < self.ENTREGA_FIN:
            r.say("¡Comunicados oficiales! La UNI sigue abierta.", "curado", 4.0)
            q.say("¡Bien!", "curado", 1.6)
        if t >= self.ENTREGA_FIN and not play.ending:
            play.ganar()

    def _docs(self, surf, cam):
        e = self.entrega
        if not e:
            return
        q, r, t = e["q"], self.rector, e["t"]
        for i, n in enumerate(e["fuentes"]):
            t0 = self.ENTREGA_VUELO[i]
            if t < t0:
                x, y, z = q.x - 6 + i * 6, q.y - 4, 40 + i * 5
            elif t < t0 + 0.45:
                k = (t - t0) / 0.45
                x = q.x + (r.x - 4 + i * 4 - q.x) * k
                y = q.y + (r.y + 16 - q.y) * k
                z = 40 + (46 - 40) * k + 40 * math.sin(math.pi * k)
            else:
                x, y, z = r.x - 4 + i * 4, r.y + 16, 46 + i * 3
            pr = cam.project(x, y, z)
            if pr:
                img = self.play.sprites.sources[n]
                img = pygame.transform.scale(img, (max(2, int(img.get_width() * 1.1 * pr[2])),
                                                   max(2, int(img.get_height() * 1.1 * pr[2]))))
                surf.blit(img, img.get_rect(center=(int(pr[0]), int(pr[1]))))

    def draw_top(self, surf, cam):
        self._docs(surf, cam)
        super().draw_top(surf, cam)

    def _saludo(self):
        return C.RECTOR_SECRETARIA_COOP if self.play.coop else C.RECTOR_SECRETARIA

    def al_entrar(self):
        self.secretaria.say(self._saludo(), "normal", 3.0)

    def propia(self):
        if self.cerca((self.secretaria.x, self.secretaria.y + 50)):
            return ("Hablar con la secretaria", "secretaria")
        return None

    def interactuar(self, kind):
        if kind == "secretaria":
            self.secretaria.say(self._saludo(), "normal", 2.6)

    def objetivo(self):
        if len(self.play.player.sources) == 3:
            return ("¡Entrégale las 3 fuentes al rector!", (self.rector.x, self.rector.y + 40))
        return super().objetivo()

    def pintar_piso(self, s, rect, P):
        paso, largo = max(2, int(12 * Piso.ESC)), max(4, int(60 * Piso.ESC))
        for i, x in enumerate(range(rect.x, rect.right, paso)):
            off = (i * largo // 3) % largo
            for y in range(rect.y - off, rect.bottom, largo):
                tono = (148, 98, 60) if (i + y // largo) % 3 else (136, 90, 56)
                pygame.draw.rect(s, tono, (x, max(rect.y, y), paso, largo))
                pygame.draw.line(s, (110, 72, 44), (x, max(rect.y, y)), (x + paso - 1, max(rect.y, y)))
        a, b = P(self.cx - 46, self.y0 + 128), P(self.cx + 46, self.y1 + MURO)
        alfombra = pygame.Rect(a, (b[0] - a[0], b[1] - a[1]))
        pygame.draw.rect(s, (160, 30, 40), alfombra)
        pygame.draw.rect(s, (210, 170, 80), alfombra, 2)


# claves, clase, origen (lejos del campus) y punto de salida afuera
CUARTOS = {
    "aula": (Aula, (6000, 6000), (344, 440)),
    "comedor": (Comedor, (8000, 6000), (650, 2490)),
    "rectorado": (Rectorado, (10000, 6000), (1300, 3640)),
}
PUERTAS = {"aula": ((344, 414), "Entrar a la Facultad de Ciencias"),
           "comedor": ((650, 2416), "Entrar al Comedor")}


def crear_cuartos(play):
    return {k: cls(play, origen, salida) for k, (cls, origen, salida) in CUARTOS.items()}
