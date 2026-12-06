"""Minijuegos de las misiones: penales con Bryan H. y la encuesta de la tesista.

El mundo se congela pero el reloj del examen sigue corriendo.
"""
import math

import pygame

from . import content as C
from . import settings as S
from . import ui
from .hud import _clock_text
from .sprites import a_alto, caminando

VERDE, ROJO, ORO = (90, 210, 120), (230, 70, 70), (236, 190, 70)
_FONDOS = {}


class Minijuego:
    TITULO = ""

    def __init__(self, play, al_terminar):
        self.play, self.fonts, self.al_terminar = play, play.app.fonts_menu, al_terminar
        self.t, self.vivo, self.fin, self.gano = 0.0, True, None, False

    def terminar(self, gano):
        self.fin, self.gano = 0.0, gano

    def update(self, dt):
        self.t += dt
        if self.fin is not None:
            self.fin += dt
            if self.fin > 2.2:
                self.vivo = False
                self.al_terminar(self.gano)

    def cabecera(self, surf, sub):
        f = self.fonts
        ui.panel(surf, pygame.Rect(0, 0, S.WIDTH, 84), color=(24, 14, 22), alpha=225, border=ORO, radius=0)
        ui.text(surf, f, self.TITULO, (28, 8), 32, (255, 240, 210), True)
        ui.text(surf, f, sub, (30, 64), 16, (220, 205, 190), False, "midleft")
        reloj = _clock_text(self.play)[0]
        ui.text(surf, f, reloj, (S.WIDTH - 28, 8), 30, (255, 255, 255), True, "topright")
        ui.text(surf, f, "el reloj sigue corriendo", (S.WIDTH - 28, 64), 15, (255, 190, 150), False, "midright")

    def cartel(self, surf, texto, color, sub=None, y=330):
        f = self.fonts
        img = f.get(72, True).render(texto, True, color)
        r = img.get_rect(center=(S.WIDTH // 2, y))
        ui.panel(surf, r.inflate(60, 24 + (50 if sub else 0)).move(0, 25 if sub else 0), color=(20, 12, 20),
                 alpha=200, border=color, radius=16)
        surf.blit(img, r)
        if sub:
            ui.text(surf, f, sub, (S.WIDTH // 2, y + 62), 24, (255, 245, 230), True, "center")


# ----------------------------------------------------------------------------
# Penales
# ----------------------------------------------------------------------------
CX, GX, GY0, GY1 = S.WIDTH // 2, 260, 250, 452      # centro, medio ancho del arco, travesaño y suelo
TIROS, NECESITA = 5, 3
MITAD = 0.5                     # arriba / abajo


def _fondo_penales():
    if "p" in _FONDOS:
        return _FONDOS["p"]
    s = pygame.Surface((S.WIDTH, S.HEIGHT))
    for y in range(300):
        k = y / 300
        pygame.draw.line(s, (int(120 + 70 * k), int(176 + 40 * k), int(230 - 10 * k)), (0, y), (S.WIDTH, y))
    pygame.draw.rect(s, (92, 88, 96), (0, 166, S.WIDTH, 124))
    for fila in range(5):
        pygame.draw.line(s, (70, 66, 74), (0, 196 + fila * 22), (S.WIDTH, 196 + fila * 22), 3)
    for i, y in enumerate(range(290, S.HEIGHT, 36)):
        pygame.draw.rect(s, (96, 160, 74) if i % 2 else (84, 148, 66), (0, y, S.WIDTH, 36))
    pygame.draw.line(s, (240, 240, 236), (0, GY1), (S.WIDTH, GY1), 3)
    pygame.draw.ellipse(s, (240, 240, 236), (CX - 8, 600, 16, 8))
    _FONDOS["p"] = s
    return s


def _arco(surf):
    if "arco" not in _FONDOS:
        red = pygame.Surface((2 * GX + 60, GY1 - GY0 + 30), pygame.SRCALPHA)
        for x in range(0, red.get_width(), 16):
            pygame.draw.line(red, (230, 230, 230, 120), (x, 0), (x + 20, red.get_height()), 1)
        for y in range(0, red.get_height(), 16):
            pygame.draw.line(red, (230, 230, 230, 120), (0, y), (red.get_width(), y), 1)
        _FONDOS["arco"] = red
    surf.blit(_FONDOS["arco"], (CX - GX - 30, GY0 - 20))


def _palos(surf):
    for x in (CX - GX, CX + GX):
        pygame.draw.rect(surf, (250, 250, 250), (x - 6, GY0 - 6, 12, GY1 - GY0 + 6))
    pygame.draw.rect(surf, (250, 250, 250), (CX - GX - 6, GY0 - 8, 2 * GX + 12, 12))


PIELES = ((236, 190, 156), (214, 160, 120), (194, 140, 104), (160, 112, 80))
ROPAS = ((200, 40, 50), (240, 240, 236), (60, 60, 70), (230, 190, 70), (200, 40, 50), (70, 110, 170))
CORRIDA = 0.35


class Penales(Minijuego):
    TITULO = "Penales con Bryan H."

    def __init__(self, play, al_terminar):
        super().__init__(play, al_terminar)
        self.goles = []
        self.euforia = 0.0
        self.papelitos = []
        rnd = play.rnd
        self.hinchas = [(x + rnd.uniform(-3, 3), 186 + fila * 22, rnd.choice(PIELES), rnd.choice(ROPAS),
                         rnd.uniform(0, 6.3)) for fila in range(5) for x in range(10 + fila * 7, S.WIDTH, 21)
                        if rnd.random() < 0.85]
        self._nuevo_tiro()

    def _nuevo_tiro(self):
        self.fase, self.ft = "direccion", 0.0
        self.u, self.v = 0.0, 0.35
        self.tiro = None
        self.papelitos = []

    @property
    def n(self):
        return len(self.goles)

    def accion(self):
        if self.fin is not None:
            return
        if self.fase == "direccion":
            self.fase, self.ft = "altura", 0.0
        elif self.fase == "altura":
            self.patear(self.u, self.v)

    def patear(self, u, v):
        """u: -1.2 (izquierda) a 1.2; v: 0 (al ras) a 1.25. Fuera de [-1, 1] x [0, 1] no entra."""
        rnd = self.play.rnd
        zona = -1 if u < -0.33 else 1 if u > 0.33 else 0
        arriba = v > MITAD
        adivina = zona if rnd.random() < 0.45 else rnd.choice((-1, 0, 1))
        salta = arriba if rnd.random() < 0.55 else not arriba      # Bryan se tira arriba o abajo
        if abs(u) > 1.03 or v > 1.03:
            res = "afuera" if abs(u) > 1.03 else "encima"
        elif abs(u) > 0.96 or v > 0.96:
            res = "poste"
        elif adivina == zona and (salta == arriba or (zona == 0 and v < 0.3)) and not (abs(u) > 0.75 and v > 0.72):
            res = "atajada"
        else:
            res = "gol"
        self.tiro = {"u": u, "v": v, "res": res, "adivina": adivina, "zona": zona, "salta": salta, "t": 0.0}
        self.fase, self.ft = "carrera", 0.0

    def update(self, dt):
        super().update(dt)
        self.ft += dt
        self.euforia = max(0.0, self.euforia - dt * 0.45)
        for pp in self.papelitos:
            pp[0] += math.sin(self.t * 3 + pp[4]) * 30 * dt
            pp[1] += pp[2] * dt
        self.papelitos = [pp for pp in self.papelitos if pp[1] < S.HEIGHT]
        w = 2.3 + 0.35 * self.n
        if self.fase == "direccion":
            self.u = 1.2 * math.sin(self.ft * w)
        elif self.fase == "altura":
            self.v = 0.625 - 0.625 * math.cos(self.ft * (w + 0.4))
        elif self.fase == "carrera" and self.ft > CORRIDA:
            self.fase, self.ft = "vuelo", 0.0
            self.play.audio.play("shoot")
        elif self.fase == "vuelo":
            self.tiro["t"] = min(self.ft, 0.55)
        if self.fase == "vuelo" and self.ft > 0.55:
            gol = self.tiro["res"] == "gol"
            self.goles.append(gol)
            self.fase, self.ft = "resultado", 0.0
            self.play.audio.play("win" if gol else "hurt")
            self.euforia = 1.0 if gol else 0.45
            if gol:
                rnd = self.play.rnd
                self.papelitos = [[rnd.uniform(0, S.WIDTH), rnd.uniform(-200, 60), rnd.uniform(90, 200),
                                   rnd.choice(((220, 40, 50), (250, 250, 250), ORO)), rnd.uniform(0, 6.3)]
                                  for _ in range(90)]
        elif self.fase == "resultado" and self.ft > 1.4 and self.fin is None:
            metidos = sum(self.goles)
            if metidos >= NECESITA:
                self.terminar(True)
            elif metidos + TIROS - self.n < NECESITA:
                self.terminar(False)
            else:
                self._nuevo_tiro()

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_e, pygame.K_KP_ENTER):
            self.accion()
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            self.accion()

    @staticmethod
    def _punto(u, v):
        return CX + u * GX, GY1 - v * (GY1 - GY0)

    # --- dibujo -------------------------------------------------------------
    def _tribuna(self, surf):
        e = self.euforia
        for x, y, piel, ropa, fase in self.hinchas:
            salto = abs(math.sin(self.t * 9 + fase)) * 9 * e + math.sin(self.t * 1.5 + fase) * 0.8
            y = y - salto
            pygame.draw.rect(surf, ropa, (x - 5, y + 2, 10, 9), border_radius=3)
            pygame.draw.circle(surf, piel, (int(x), int(y - 1)), 4)
            if e > 0.3 and math.sin(fase * 3) > -0.2:
                pygame.draw.line(surf, piel, (x - 4, y + 3), (x - 7, y - 6), 2)
                pygame.draw.line(surf, piel, (x + 4, y + 3), (x + 7, y - 6), 2)

    def _arquero(self, surf):
        poses = self.play.sprites.bryan_pose
        tr, alto, ang = self.tiro, 190, 0
        x, dy = CX + 40 * math.sin(self.t * 1.8), 0
        img = poses["arquero"][(0, 1)[int(self.t * 3) % 2]]
        if self.fase == "carrera":
            x, img = CX + 40 * math.sin((self.t - self.ft) * 1.8), poses["arquero"][1]
        elif tr and self.fase in ("vuelo", "resultado"):
            z = tr["adivina"]
            lejos = 170 if tr["res"] == "atajada" or z != tr["zona"] else 110
            if self.fase == "vuelo" or self.ft < 0.35:
                k = min(1.0, (tr["t"] if self.fase == "vuelo" else 0.55) / 0.4)
                alto_salto = (GY1 - GY0) * 0.24 if tr["salta"] else 0
                if z:
                    x, ang = CX + z * lejos * k, -z * (62 if tr["salta"] else 86) * k
                    dy = alto_salto * math.sin(min(1.0, k) * math.pi / 2)
                else:
                    x, dy = CX, alto_salto * math.sin(min(1.0, k) * math.pi / 2)
                img = poses["arquero"][2 if tr["salta"] else 1]
            else:
                x = CX + z * lejos
                if tr["res"] == "gol":
                    img = poses["lamenta"][0]
                else:
                    img = poses["celebra"][(0, 1, 0, 2)[int(self.ft * 7) % 4]]
                    dy = abs(math.sin(self.ft * 9)) * 14
        img = a_alto(img, alto)
        if ang:
            img = pygame.transform.rotate(img, ang)
        surf.blit(img, img.get_rect(midbottom=(x, GY1 + 4 - abs(ang) * 0.4 - dy)))

    def _pelota(self, surf, bx, by, br, giro):
        pygame.draw.ellipse(surf, (40, 70, 30), (bx - br, by + br * 0.6, 2 * br, br * 0.6))
        pygame.draw.circle(surf, (250, 250, 250), (int(bx), int(by)), int(br))
        for k in range(3):
            a = giro + k * 2.1
            px, py = bx + math.cos(a) * br * 0.55, by + math.sin(a) * br * 0.55
            if math.cos(a) > -0.6:
                pygame.draw.circle(surf, (30, 30, 30), (int(px), int(py)), max(1, int(br * 0.28)))
        pygame.draw.circle(surf, (30, 30, 30), (int(bx), int(by)), int(br), 2)

    def draw(self, surf):
        f, sp = self.fonts, self.play.sprites
        surf.blit(_fondo_penales(), (0, 0))
        self._tribuna(surf)
        _arco(surf)
        tr = self.tiro
        bx, by, br, giro = CX, 650, 26, 0.0
        if tr and self.fase != "carrera":
            k = min(1.0, tr["t"] / 0.55)
            tx, ty = self._punto(tr["u"], tr["v"])
            if tr["res"] == "atajada":
                tx = CX + tr["adivina"] * 150
            bx = CX + (tx - CX) * k
            by = 650 + (ty - 650) * k - math.sin(math.pi * k) * 70
            br, giro = 26 - 14 * k, tr["t"] * 30
            if self.fase == "resultado":
                if tr["res"] == "atajada":
                    bx += self.ft * 260 * (1 if tr["adivina"] >= 0 else -1)
                    by += self.ft * 200
                elif tr["res"] == "poste":
                    bx -= self.ft * 160 * (1 if tr["u"] > 0 else -1)
                    by += self.ft * 120
                elif tr["res"] == "gol" and self.ft < 0.6:
                    for i in range(3):
                        r = 10 + (self.ft * 80 + i * 14) % 50
                        pygame.draw.ellipse(surf, (245, 245, 245), (tx - r, ty - r * 0.7, 2 * r, 1.4 * r), 2)
        detras = tr and self.fase == "resultado" and tr["res"] == "gol"
        if detras:
            self._pelota(surf, bx, by, br, giro)
        self._arquero(surf)
        _palos(surf)
        if self.fase in ("direccion", "altura"):
            x, y = self._punto(self.u, self.v)
            col = ORO if self.fase == "direccion" else (255, 120, 90)
            pygame.draw.circle(surf, col, (int(x), int(y)), 22, 4)
            pygame.draw.line(surf, col, (x - 30, y), (x + 30, y), 3)
            pygame.draw.line(surf, col, (x, y - 30), (x, y + 30), 3)
            if self.fase == "altura":
                pygame.draw.line(surf, (255, 255, 255), (x, GY0 - 30), (x, GY1), 1)
                ym = self._punto(0, MITAD)[1]
                for xx in range(CX - GX + 8, CX + GX - 8, 24):
                    pygame.draw.line(surf, (255, 236, 160), (xx, ym), (xx + 12, ym), 2)
                ui.text(surf, f, "ARRIBA", (CX + GX + 16, ym - 28), 18, (255, 236, 160), True, "midleft")
                ui.text(surf, f, "ABAJO", (CX + GX + 16, ym + 28), 18, (255, 236, 160), True, "midleft")
        chais = sp.chais["espalda"]
        cx, cy, img = CX - 110, S.HEIGHT + 30, chais[0]
        if self.fase == "carrera":
            k = self.ft / CORRIDA
            cx, cy, img = CX - 240 + 150 * k, S.HEIGHT + 50 - 20 * k, caminando(chais, self.ft, 14)
        elif self.fase == "vuelo" and self.ft < 0.2:
            cx, cy, img = CX - 90, S.HEIGHT + 22, chais[1]
        elif self.fase == "resultado" and tr["res"] == "gol":
            img = sp.chais_celebra[(0, 1, 0, 2)[int(self.ft * 7) % 4]]
            cy -= abs(math.sin(self.ft * 9)) * 16
        img = a_alto(img, 240)
        surf.blit(img, img.get_rect(midbottom=(cx, cy)))
        if not detras:
            self._pelota(surf, bx, by, br, giro)
        for x, y, _, col, _ in self.papelitos:
            if y > 88:
                pygame.draw.rect(surf, col, (int(x), int(y), 6, 4))
        metidos = sum(self.goles)
        self.cabecera(surf, f"Mete {NECESITA} de {TIROS}: ESPACIO fija la dirección y luego la altura. Bryan se tira arriba o abajo: engáñalo.")
        for i in range(TIROS):
            c = (90, 84, 96) if i >= self.n else VERDE if self.goles[i] else ROJO
            pygame.draw.circle(surf, c, (CX - 2 * 40 + i * 40, 112), 14)
            pygame.draw.circle(surf, (255, 255, 255), (CX - 2 * 40 + i * 40, 112), 14, 2)
        ui.text(surf, f, f"{metidos} gol" + ("" if metidos == 1 else "es"), (CX + 130, 112), 22, (255, 255, 255), True, "midleft")
        if self.fase in ("direccion", "altura") and self.fin is None:
            ui.text(surf, f, "ESPACIO: " + ("fija la dirección" if self.fase == "direccion" else "fija la altura"),
                    (S.WIDTH - 40, S.HEIGHT - 30), 24, (255, 255, 255), True, "bottomright")
        if self.fase == "resultado" and self.fin is None:
            txt = {"gol": "¡GOOOL!", "atajada": "¡LA ATAJÓ!", "poste": "¡AL POSTE!", "encima": "¡POR ENCIMA!",
                   "afuera": "¡AFUERA!"}[tr["res"]]
            self.cartel(surf, txt, VERDE if tr["res"] == "gol" else ROJO, y=186)
        if self.fin is not None:
            self.cartel(surf, "¡GANASTE!" if self.gano else "Bryan ganó...", VERDE if self.gano else ROJO,
                        f"{metidos} de {self.n} penales", y=300)


# ----------------------------------------------------------------------------
# Encuesta de la tesis
# ----------------------------------------------------------------------------
TARJETAS, MAX_ERRORES = 7, 2
BIEN = ("¡Eso!", "¡Bien ahí!", "¡Exacto!", "¡Esa es!")
MAL = ("¡Nooo!", "Ay, no...", "¡Esa no era!", "¡Uy!")
CARTA = pygame.Rect(0, 0, 440, 190)
CARTA.center = (CX, 360)
CAJONES = (pygame.Rect(60, 250, 300, 230), pygame.Rect(S.WIDTH - 360, 250, 300, 230))


class Encuesta(Minijuego):
    TITULO = "Encuesta de la tesis"

    def __init__(self, play, al_terminar):
        super().__init__(play, al_terminar)
        rnd = play.rnd
        n_reales = rnd.choice((TARJETAS // 2, TARJETAS - TARJETAS // 2))
        reales = rnd.sample(C.ENCUESTA_REALES, n_reales)
        spam = rnd.sample(C.ENCUESTA_SPAM, TARJETAS - n_reales)
        self.cartas = [(t, True) for t in reales] + [(t, False) for t in spam]
        rnd.shuffle(self.cartas)
        self.i, self.errores, self.bien = 0, 0, 0
        self.ct = 0.0                   # tiempo de la carta actual
        self.vuela = None               # (lado, acertó, t, texto)
        self.reaccion = None            # (acertó, t, frase)
        self.chispas = []               # [x, y, vx, vy, vida]

    @property
    def limite(self):
        return 5.0 - 1.6 * self.i / TARJETAS

    def elegir(self, real):
        if self.fin is not None or self.vuela or self.i >= TARJETAS:
            return
        texto, es_real = self.cartas[self.i]
        ok = real == es_real
        self.vuela = (0 if real else 1, ok, 0.0, texto)
        self._contar(ok, 0 if real else 1)

    def _contar(self, ok, lado=None):
        rnd = self.play.rnd
        self.reaccion = (ok, 0.0, rnd.choice(BIEN if ok else MAL))
        if ok:
            self.bien += 1
            self.play.audio.play("cure")
            cx, cy = CAJONES[lado].center if lado is not None else (CX, 360)
            for _ in range(18):
                a, v = rnd.uniform(0, 6.3), rnd.uniform(120, 260)
                self.chispas.append([cx, cy, math.cos(a) * v, math.sin(a) * v, 0.6])
        else:
            self.errores += 1
            self.play.audio.play("hurt")
        self.i += 1
        self.ct = 0.0
        if self.errores > MAX_ERRORES:
            self.terminar(False)
        elif self.i >= TARJETAS:
            self.terminar(True)

    def update(self, dt):
        super().update(dt)
        if self.reaccion:
            ok, t, frase = self.reaccion
            self.reaccion = (ok, t + dt, frase) if t + dt < 1.0 else None
        for c in self.chispas:
            c[0] += c[2] * dt
            c[1] += c[3] * dt
            c[3] += 300 * dt
            c[4] -= dt
        self.chispas = [c for c in self.chispas if c[4] > 0]
        if self.vuela:
            lado, ok, t, texto = self.vuela
            self.vuela = (lado, ok, t + dt, texto) if t + dt < 0.6 else None
        if self.fin is None and not self.vuela:
            self.ct += dt
            if self.ct > self.limite:            # se acabó el tiempo de la carta: cuenta como error
                self.vuela = (None, False, 0.0, self.cartas[self.i][0])
                self._contar(False)

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_LEFT, pygame.K_a, pygame.K_1):
                self.elegir(True)
            elif ev.key in (pygame.K_RIGHT, pygame.K_d, pygame.K_2):
                self.elegir(False)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for k, r in enumerate(CAJONES):
                if r.collidepoint(ev.pos):
                    self.elegir(k == 0)

    def _carta(self, surf, rect, texto, n):
        f = self.fonts
        ui.panel(surf, rect, color=(250, 248, 240), alpha=255, border=(120, 110, 100), radius=14)
        ui.text(surf, f, f"Respuesta #{n}", (rect.x + 20, rect.y + 14), 17, (110, 100, 96), True, shadow=False)
        y = rect.y + 48
        for ln in ui.wrap(texto, f.get(24, True), rect.w - 40):
            ui.text(surf, f, ln, (rect.x + 20, y), 24, (40, 36, 44), True, shadow=False)
            y += 32

    def draw(self, surf):
        f, sp = self.fonts, self.play.sprites
        surf.fill((36, 30, 44))
        for y in range(0, S.HEIGHT, 40):
            pygame.draw.line(surf, (44, 38, 54), (0, y), (S.WIDTH, y))
        self.cabecera(surf, f"Pregunta: «{C.ENCUESTA_PREGUNTA}»  ·  izquierda: REAL  /  derecha: SPAM")
        for k, (r, nombre, col) in enumerate(zip(CAJONES, ("REAL", "SPAM"), (VERDE, ROJO))):
            brillo = self.vuela and self.vuela[0] == k and self.vuela[2] < 0.35
            ui.panel(surf, r, color=tuple(int(c * 0.35) for c in col), alpha=255 if brillo else 200,
                     border=col, radius=16)
            ui.text(surf, f, nombre, (r.centerx, r.centery - 18), 48, col, True, "center")
            ui.text(surf, f, ("tecla A o izquierda" if k == 0 else "tecla D o derecha"), (r.centerx, r.centery + 34), 20,
                    (230, 224, 216), False, "center")
        reac = self.reaccion
        img, dy = sp.tesista["frente"][0], math.sin(self.t * 2) * 2
        if reac and reac[0]:
            img = sp.tesista_pose["celebra"][(0, 1, 0, 2)[int(reac[1] * 8) % 4]]
            dy = abs(math.sin(reac[1] * 10)) * 16
        elif reac:
            img = sp.tesista_pose["lamenta"][0]
            dy = math.sin(reac[1] * 30) * 3
        tes = a_alto(img, 190)
        surf.blit(tes, tes.get_rect(midbottom=(CX, S.HEIGHT - 6 - dy)))
        if reac:
            ui.bubble(surf, self.play.fonts, reac[2], CX + 130, S.HEIGHT - 150, "curado" if reac[0] else "rumor", 18)
        for x, y, _, _, vida in self.chispas:
            pygame.draw.circle(surf, (255, 236, 140) if vida > 0.3 else VERDE, (int(x), int(y)), 4)
        if reac and not reac[0] and reac[1] < 0.35:
            borde = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
            pygame.draw.rect(borde, (230, 50, 50, int(160 * (1 - reac[1] / 0.35))), borde.get_rect(), 14)
            surf.blit(borde, (0, 0))
        if self.vuela:
            lado, ok, t, texto = self.vuela
            k = min(1.0, t / 0.3)
            r = CARTA.copy()
            msg = "¡Bien!" if ok else ("¡Se acabó el tiempo!" if lado is None else "¡No era así!")
            if ok:
                r.center = (CX + (CAJONES[lado].centerx - CX) * k, CARTA.centery + 20 * k)
                r.inflate_ip(-int(260 * k), -int(110 * k))
            elif t < 0.25:                               # la equivocada tiembla y luego se cae
                r.x += int(math.sin(t * 70) * 12)
                k = 0
            else:
                k = min(1.0, (t - 0.25) / 0.3)
                r.y += int(300 * k)
            if k < 1:
                self._carta(surf, r, texto, self.i)
            ui.text(surf, f, msg, (CX, 220), 30, VERDE if ok else ROJO, True, "center")
        elif self.fin is None and self.i < TARJETAS:
            self._carta(surf, CARTA, self.cartas[self.i][0], self.i + 1)
            frac = max(0.0, 1 - self.ct / self.limite)
            ui.bar(surf, pygame.Rect(CARTA.x, CARTA.bottom + 14, CARTA.w, 12), frac,
                   VERDE if frac > 0.4 else (ROJO if frac < 0.2 else ORO))
        ui.text(surf, f, f"{min(self.i + 1, TARJETAS)}/{TARJETAS}", (CX, 112), 24, (255, 255, 255), True, "center")
        for e in range(MAX_ERRORES + 1):
            c = ROJO if e < self.errores else (80, 70, 86)
            pygame.draw.circle(surf, c, (CX - 45 + e * 30, 148), 10)
        ui.text(surf, f, "errores", (CX + 80, 148), 16, (220, 205, 190), False, "midleft")
        if self.fin is not None:
            self.cartel(surf, "¡Datos limpios!" if self.gano else "Demasiado spam...", VERDE if self.gano else ROJO,
                        f"{self.bien} de {TARJETAS} bien clasificadas")
