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
CORRIDA, VUELO, CAE, SE_PARA = 0.45, 0.55, 0.3, 0.75
ALCANCE = 0.3                   # hasta dónde llegan las manos de Bryan (en «anchos de arco»)
LIMITE_U, LIMITE_V = 0.8, 0.82  # adonde Bryan puede tirarse: los ángulos le quedan lejos


def _suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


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

    def adivinar(self, u, v):
        """Adónde se tira Bryan. Lee cada vez mejor el tiro; los ángulos le quedan lejos."""
        rnd = self.play.rnd
        if rnd.random() < 0.4 + 0.07 * self.n:
            gu = u + rnd.uniform(-0.3, 0.3)
        else:
            gu = rnd.choice((-1, 1)) * rnd.uniform(0.25, 0.8) if rnd.random() < 0.8 else rnd.uniform(-0.15, 0.15)
        gv = v + rnd.uniform(-0.25, 0.25) if rnd.random() < 0.5 else rnd.uniform(0.1, 0.85)
        return max(-LIMITE_U, min(LIMITE_U, gu)), max(0.05, min(LIMITE_V, gv))

    def patear(self, u, v, guess=None):
        """u: -1.2 (izquierda) a 1.2; v: 0 (al ras) a 1.25. Fuera de [-1, 1] x [0, 1] no entra.
        Es atajada sólo si las manos de Bryan llegan a la pelota."""
        gu, gv = guess or self.adivinar(u, v)
        alcance = ALCANCE - 0.08 * abs(gu)
        if abs(u) > 1.03 or v > 1.03:
            res = "afuera" if abs(u) > 1.03 else "encima"
        elif abs(u) > 0.96 or v > 0.96:
            res = "poste"
        elif math.hypot(u - gu, (v - gv) * 0.85) < alcance:
            res = "atajada"
        else:
            res = "gol"
        self.tiro = {"u": u, "v": v, "res": res, "gu": gu, "gv": gv, "t": 0.0}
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
            self.tiro["t"] = min(self.ft, VUELO)
        if self.fase == "vuelo" and self.ft > VUELO:
            gol = self.tiro["res"] == "gol"
            self.goles.append(gol)
            self.fase, self.ft = "resultado", 0.0
            self.play.audio.play("win" if gol else "toc" if self.tiro["res"] == "poste" else "hurt")
            self.euforia = 1.0 if gol else 0.45
            if gol:
                rnd = self.play.rnd
                self.papelitos = [[rnd.uniform(0, S.WIDTH), rnd.uniform(-200, 60), rnd.uniform(90, 200),
                                   rnd.choice(((220, 40, 50), (250, 250, 250), ORO)), rnd.uniform(0, 6.3)]
                                  for _ in range(90)]
        elif self.fase == "resultado" and self.ft > 1.6 and self.fin is None:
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

    def _manos(self):
        """Dónde quedan las manos de Bryan al estirarse (en pantalla)."""
        tr = self.tiro
        return self._punto(tr["gu"], tr["gv"])

    def _bryan(self):
        """(imagen, centro, ángulo, polvo) de Bryan según la fase: espera, se agacha, vuela, cae y se levanta."""
        poses = self.play.sprites.bryan_pose
        tr, alto = self.tiro, 190
        quieto_x = CX + 40 * math.sin(self.t * 1.8)
        img = poses["arquero"][int(self.t * 3) % 2]
        suelo = GY1 + 4
        if self.fase in ("direccion", "altura") or not tr:
            return img, (quieto_x, suelo - alto / 2), 0, 0, 1.0
        x0 = CX + 40 * math.sin((self.t - (self.ft if self.fase == "carrera" else 0)) * 1.8)
        if self.fase == "carrera":
            k = self.ft / CORRIDA
            return poses["arquero"][1], (x0 + (CX - x0) * k, suelo - alto / 2 * (1 - 0.1 * k)), 0, 0, 1 - 0.12 * k
        mx, my = self._manos()
        lado = -1 if tr["gu"] < -0.15 else 1 if tr["gu"] > 0.15 else 0
        ang_max = -lado * min(80, 95 * abs(tr["gu"]))
        arriba = tr["gv"] > 0.45
        cuerpo = (mx - lado * 70, my + (40 if lado else 70))       # el cuerpo va detrás de las manos
        img = poses["arquero"][2 if arriba else 1]
        if self.fase == "vuelo":
            k = _suave(self.ft / 0.4)
            x = CX + (cuerpo[0] - CX) * k
            y = (suelo - alto / 2) + (cuerpo[1] - (suelo - alto / 2)) * k - math.sin(math.pi * k) * 26
            return img, (x, y), ang_max * k, 0, 1.0
        t = self.ft
        echado_y = suelo - (40 if lado else alto / 2)
        if t < CAE:
            k = (t / CAE) ** 2
            return img, (cuerpo[0], cuerpo[1] + (echado_y - cuerpo[1]) * k), ang_max, 0, 1.0
        polvo = max(0.0, 1 - (t - CAE) / 0.4)
        if t < SE_PARA:
            return img, (cuerpo[0], echado_y + math.sin(min(1.0, (t - CAE) / 0.15) * math.pi) * -6), ang_max, polvo, 1.0
        k = _suave((t - SE_PARA) / 0.3)
        if k < 1:
            return poses["arquero"][0], (cuerpo[0], echado_y + (suelo - alto / 2 - echado_y) * k), ang_max * (1 - k), polvo, 1.0
        if tr["res"] == "gol":
            return poses["lamenta"][0], (cuerpo[0], suelo - alto / 2), 0, 0, 1.0
        salto = abs(math.sin((t - SE_PARA - 0.3) * 9)) * 14
        return poses["celebra"][(0, 1, 0, 2)[int(t * 7) % 4]], (cuerpo[0], suelo - alto / 2 - salto), 0, 0, 1.0

    def _arquero(self, surf):
        img, (x, y), ang, polvo, aplasta = self._bryan()
        img = a_alto(img, 190)
        if aplasta != 1.0:
            img = pygame.transform.scale(img, (int(img.get_width() * (2 - aplasta)), int(img.get_height() * aplasta)))
            y += 95 * (1 - aplasta)
        if ang:
            img = pygame.transform.rotate(img, ang)
        surf.blit(img, img.get_rect(center=(int(x), int(y))))
        if polvo:
            for i in range(6):
                d = 30 + 50 * (1 - polvo)
                pygame.draw.circle(surf, (226, 214, 180), (int(x + math.cos(i * 1.05) * d), int(GY1 + 4 - abs(math.sin(i)) * 10)),
                                   max(1, int(12 * polvo)))

    def _pelota(self, surf, bx, by, br, giro):
        pygame.draw.ellipse(surf, (40, 70, 30), (bx - br, by + br * 0.6, 2 * br, br * 0.6))
        pygame.draw.circle(surf, (250, 250, 250), (int(bx), int(by)), int(br))
        for k in range(3):
            a = giro + k * 2.1
            px, py = bx + math.cos(a) * br * 0.55, by + math.sin(a) * br * 0.55
            if math.cos(a) > -0.6:
                pygame.draw.circle(surf, (30, 30, 30), (int(px), int(py)), max(1, int(br * 0.28)))
        pygame.draw.circle(surf, (30, 30, 30), (int(bx), int(by)), int(br), 2)

    def _vuelo_pelota(self, k):
        """Posición y tamaño de la pelota a una fracción k del vuelo."""
        tr = self.tiro
        tx, ty = self._punto(tr["u"], tr["v"])
        if tr["res"] == "atajada":
            tx, ty = self._manos()
        elif tr["res"] == "poste":
            tx = CX + GX * (1 if tr["u"] > 0 else -1) if abs(tr["u"]) > 0.96 else tx
            ty = GY0 if tr["v"] > 0.96 else ty
        elif tr["res"] in ("afuera", "encima"):
            tx, ty = self._punto(tr["u"] * 1.1, tr["v"] * 1.1)
        bx = CX + (tx - CX) * k
        by = 650 + (ty - 650) * k - math.sin(math.pi * k) * 70 * (1 - 0.4 * tr["v"])
        return bx, by, 26 - 14 * k

    def _dibujar_pelota_y_red(self, surf):
        tr = self.tiro
        if not tr or self.fase == "carrera":
            golpe = self.fase == "carrera" and self.ft > CORRIDA - 0.06
            if golpe:
                pygame.draw.ellipse(surf, (250, 250, 250), (CX - 31, 650 - 21, 62, 44))
                pygame.draw.ellipse(surf, (30, 30, 30), (CX - 31, 650 - 21, 62, 44), 2)
            else:
                self._pelota(surf, CX, 650, 26, 0.0)
            return
        k = min(1.0, tr["t"] / VUELO)
        if self.fase == "vuelo":
            for i in range(4, 0, -1):
                kk = max(0.0, k - i * 0.05)
                x, y, r = self._vuelo_pelota(kk)
                capa = pygame.Surface((2 * int(r) + 2, 2 * int(r) + 2), pygame.SRCALPHA)
                pygame.draw.circle(capa, (255, 255, 255, 50 - i * 9), (int(r) + 1, int(r) + 1), int(r))
                surf.blit(capa, (x - r, y - r))
            x, y, r = self._vuelo_pelota(k)
            self._pelota(surf, x, y, r, tr["t"] * 30)
            return
        x, y, r = self._vuelo_pelota(1.0)
        t = self.ft
        res = tr["res"]
        if res == "gol":
            hondo = min(1.0, t / 0.25)
            for i in range(3):
                rr = 14 + 26 * min(1.0, t / 0.35) + i * 10
                c = 235 - i * 30
                pygame.draw.ellipse(surf, (c, c, c), (x - rr, y - rr * 0.6, 2 * rr, 1.2 * rr), 2)
            y = min(GY1 - 8, y + max(0.0, t - 0.25) ** 2 * 900)
            self._pelota(surf, x, y, r - 3 * hondo, tr["t"] * 30)
        elif res == "atajada":
            lado = 1 if tr["gu"] >= 0 else -1
            vx, vy = lado * 300, 240
            bote = abs(math.sin(min(t, 1.2) * 5)) * 40 * max(0.0, 1 - t)
            self._pelota(surf, x + vx * t, min(640, y + vy * t) - bote, r + 8 * min(1.0, t), t * 20)
        elif res == "poste":
            lado = 1 if tr["u"] > 0 else -1
            self._pelota(surf, x - lado * 220 * t, y + 160 * t + 200 * t * t, r, t * 25)
        else:
            capa = pygame.Surface((2 * int(r) + 4, 2 * int(r) + 4), pygame.SRCALPHA)
            self._pelota(capa, r + 2, r + 2, max(2, r - 6 * t), t * 30)
            capa.set_alpha(int(255 * max(0.0, 1 - t)))
            surf.blit(capa, (x + (tr["u"] * 60) * t - r, y - 60 * t - r))

    def _chais(self, surf):
        sp = self.play.sprites
        chais = sp.chais["espalda"]
        cx, cy, img, ang = CX - 110, S.HEIGHT + 30, chais[0], 0
        if self.fase == "carrera":
            k = self.ft / CORRIDA
            e = k * k
            cx, cy, img = CX - 260 + 190 * e, S.HEIGHT + 70 - 40 * e, caminando(chais, self.ft, 16)
            ang = -6 * k
            cy -= abs(math.sin(self.ft * 22)) * 8
        elif self.fase == "vuelo" and self.ft < 0.3:
            k = self.ft / 0.3
            cx, cy, img, ang = CX - 70 + 25 * k, S.HEIGHT + 30, chais[1], -12 * (1 - k)
        elif self.fase == "resultado" and self.tiro["res"] == "gol":
            img = sp.chais_celebra[(0, 1, 0, 2)[int(self.ft * 7) % 4]]
            cy -= abs(math.sin(self.ft * 9)) * 16
        elif self.fase == "resultado":
            cx += math.sin(self.ft * 10) * 3 * max(0.0, 1 - self.ft)
        img = a_alto(img, 240)
        if ang:
            img = pygame.transform.rotate(img, ang)
        surf.blit(img, img.get_rect(midbottom=(int(cx), int(cy))))

    def draw(self, surf):
        f = self.fonts
        surf.blit(_fondo_penales(), (0, 0))
        self._tribuna(surf)
        _arco(surf)
        tr = self.tiro
        detras = tr and self.fase == "resultado" and tr["res"] == "gol"
        if detras:
            self._dibujar_pelota_y_red(surf)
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
        self._chais(surf)
        if not detras:
            self._dibujar_pelota_y_red(surf)
        for x, y, _, col, _ in self.papelitos:
            if y > 88:
                pygame.draw.rect(surf, col, (int(x), int(y), 6, 4))
        metidos = sum(self.goles)
        self.cabecera(surf, f"Mete {NECESITA} de {TIROS}: ESPACIO fija la dirección y luego la altura. "
                            "Bryan te lee cada vez mejor; los ángulos son difíciles... y arriesgados.")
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
