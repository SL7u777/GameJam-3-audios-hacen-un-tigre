"""Minijuegos de las misiones: penales con Edy, la encuesta de la tesista y el trilero de Darcy.

El mundo se congela pero el reloj del examen sigue corriendo.
"""
import math
import random

import pygame

from . import balon

from . import content as C
from . import settings as S
from . import ui
from .guia import rebote
from .hud import _clock_text
from .sprites import PATADA, a_alto, caminando, cuadro_patada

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
LEE = (0.58, 0.07, 0.19, 0.68, 0.16)  # Edy lee el tiro: prob. base, +por tiro, error en u, prob. en v, error en v
LIMITE_U, LIMITE_V = 0.8, 0.82  # adonde Edy puede tirarse: los ángulos le quedan lejos


def _suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


class Penales(Minijuego):
    TITULO = "Penales con Edy"

    def __init__(self, play, al_terminar):
        super().__init__(play, al_terminar)
        self.crackpi = getattr(play.player, "pj", "chais") == "crackpi"     # patea quien aceptó el reto
        self.tecla = "J o K" if self.crackpi else "ESPACIO"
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
        if rnd.random() < LEE[0] + LEE[1] * self.n:
            gu = u + rnd.uniform(-LEE[2], LEE[2])
        else:
            gu = rnd.choice((-1, 1)) * rnd.uniform(0.25, 0.8) if rnd.random() < 0.8 else rnd.uniform(-0.15, 0.15)
        gv = v + rnd.uniform(-LEE[4], LEE[4]) if rnd.random() < LEE[3] else rnd.uniform(0.1, 0.85)
        return max(-LIMITE_U, min(LIMITE_U, gu)), max(0.05, min(LIMITE_V, gv))

    def patear(self, u, v, guess=None):
        """u: -1.2 (izquierda) a 1.2; v: 0 (al ras) a 1.25. Fuera de [-1, 1] x [0, 1] no entra.
        Es atajada si la pelota toca a Edy tal como se ve cuando llega (manos, cabeza o cuerpo)."""
        gu, gv = guess or self.adivinar(u, v)
        self.tiro = {"u": u, "v": v, "res": "gol", "gu": gu, "gv": gv, "t": 0.0}
        if abs(u) > 1.03 or v > 1.03:
            res = "afuera" if abs(u) > 1.03 else "encima"
        elif abs(u) > 0.96 or v > 0.96:
            res = "poste"
        elif self._toca(u, v):
            res = "atajada"
        else:
            res = "gol"
        self.tiro["res"] = res
        self.fase, self.ft = "carrera", 0.0

    def _toca(self, u, v):
        """¿La pelota (al llegar al arco) choca con el dibujo de Edy en su estirada final?"""
        img, (x, y), ang = self._estirada(self.tiro, 1.0)
        img = self._imagen_arquero(img, ang, 1.0)
        r = img.get_rect(center=(int(x), int(y)))
        bx, by = self._punto(u, v)
        radio = 12
        bola = pygame.Surface((2 * radio, 2 * radio), pygame.SRCALPHA)
        pygame.draw.circle(bola, (255, 255, 255), (radio, radio), radio)
        off = (int(bx - radio - r.x), int(by - radio - r.y))
        return pygame.mask.from_surface(img, 60).overlap(pygame.mask.from_surface(bola), off) is not None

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
        if ev.type == pygame.KEYDOWN and (ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_e, pygame.K_KP_ENTER)
                                          or any(ev.key == pygame.key.key_code(n) for n in S.J2_LANZAR + S.J2_USAR)):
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
        img, cuerpo, ang_max = self._estirada(tr, 1.0)
        lado = -1 if tr["gu"] < -0.15 else 1 if tr["gu"] > 0.15 else 0
        if self.fase == "vuelo":
            img, pos, ang = self._estirada(tr, _suave(self.ft / 0.4))
            return img, pos, ang, 0, 1.0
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

    def _estirada(self, tr, k):
        """(imagen, centro, ángulo) de Edy a una fracción k de su estirada hacia (gu, gv)."""
        poses, alto, suelo = self.play.sprites.bryan_pose, 190, GY1 + 4
        mx, my = self._punto(tr["gu"], tr["gv"])
        lado = -1 if tr["gu"] < -0.15 else 1 if tr["gu"] > 0.15 else 0
        ang_max = -lado * min(80, 95 * abs(tr["gu"]))
        cuerpo = (mx - lado * 70, my + (40 if lado else 70))       # el cuerpo va detrás de las manos
        img = poses["arquero"][2 if tr["gv"] > 0.45 else 1]
        x = CX + (cuerpo[0] - CX) * k
        y = (suelo - alto / 2) + (cuerpo[1] - (suelo - alto / 2)) * k - math.sin(math.pi * k) * 26
        return img, (x, y), ang_max * k

    @staticmethod
    def _imagen_arquero(img, ang, aplasta):
        img = a_alto(img, 190)
        if aplasta != 1.0:
            img = pygame.transform.scale(img, (int(img.get_width() * (2 - aplasta)), int(img.get_height() * aplasta)))
        if ang:
            img = pygame.transform.rotate(img, ang)
        return img

    def _arquero(self, surf):
        img, (x, y), ang, polvo, aplasta = self._bryan()
        img = self._imagen_arquero(img, ang, aplasta)
        y += 95 * (1 - aplasta)
        surf.blit(img, img.get_rect(center=(int(x), int(y))))
        if polvo:
            for i in range(6):
                d = 30 + 50 * (1 - polvo)
                pygame.draw.circle(surf, (226, 214, 180), (int(x + math.cos(i * 1.05) * d), int(GY1 + 4 - abs(math.sin(i)) * 10)),
                                   max(1, int(12 * polvo)))

    def _pelota(self, surf, bx, by, br, giro):
        pygame.draw.ellipse(surf, (40, 70, 30), (bx - br, by + br * 0.6, 2 * br, br * 0.6))
        balon.dibujar(surf, (bx, by), br, giro)

    def _vuelo_pelota(self, k):
        """Posición y tamaño de la pelota a una fracción k del vuelo."""
        tr = self.tiro
        tx, ty = self._punto(tr["u"], tr["v"])
        if tr["res"] == "poste":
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

    def _pateador(self, surf):
        sp = self.play.sprites
        chais = (sp.crackpi if self.crackpi else sp.chais)["espalda"]
        patea = sp.patea("crackpi" if self.crackpi else "chais")["espalda"]
        escala = 240 / chais[0].get_height()
        cx, cy, img, ang = CX - 110, S.HEIGHT - 4, chais[0], 0
        if self.fase == "carrera" and self.ft > CORRIDA - 0.14:
            cx, cy, img = CX - 70, S.HEIGHT - 4, patea[cuadro_patada(self.ft - CORRIDA)]
        elif self.fase == "carrera":
            k = self.ft / CORRIDA
            e = k * k
            cx, cy, img = CX - 260 + 190 * e, S.HEIGHT + 36 - 40 * e, caminando(chais, self.ft, 16)
            ang = -6 * k
            cy -= abs(math.sin(self.ft * 22)) * 8
        elif self.fase == "vuelo" and self.ft < PATADA:
            cx, cy, img = CX - 70, S.HEIGHT - 4, patea[cuadro_patada(self.ft)]
            ang = -8 * (1 - self.ft / PATADA)
        elif self.fase == "resultado" and self.tiro["res"] == "gol":
            img = (sp.crackpi_celebra if self.crackpi else sp.chais_celebra)[(0, 1, 0, 2)[int(self.ft * 7) % 4]]
            cy -= abs(math.sin(self.ft * 9)) * 16
        elif self.fase == "resultado":
            cx += math.sin(self.ft * 10) * 3 * max(0.0, 1 - self.ft)
        img = pygame.transform.scale(img, (round(img.get_width() * escala), round(img.get_height() * escala)))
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
        self._pateador(surf)
        if not detras:
            self._dibujar_pelota_y_red(surf)
        for x, y, _, col, _ in self.papelitos:
            if y > 88:
                pygame.draw.rect(surf, col, (int(x), int(y), 6, 4))
        metidos = sum(self.goles)
        self.cabecera(surf, f"Mete {NECESITA} de {TIROS}: {self.tecla} fija la dirección y luego la altura. "
                            "Edy te lee cada vez mejor; los ángulos son difíciles... y arriesgados.")
        for i in range(TIROS):
            c = (90, 84, 96) if i >= self.n else VERDE if self.goles[i] else ROJO
            pygame.draw.circle(surf, c, (CX - 2 * 40 + i * 40, 112), 14)
            pygame.draw.circle(surf, (255, 255, 255), (CX - 2 * 40 + i * 40, 112), 14, 2)
        ui.text(surf, f, f"{metidos} gol" + ("" if metidos == 1 else "es"), (CX + 130, 112), 22, (255, 255, 255), True, "midleft")
        if self.fase in ("direccion", "altura") and self.fin is None:
            ui.text(surf, f, f"{self.tecla}: " + ("fija la dirección" if self.fase == "direccion" else "fija la altura"),
                    (S.WIDTH - 40, S.HEIGHT - 30), 24, (255, 255, 255), True, "bottomright")
        if self.fase == "resultado" and self.fin is None:
            txt = {"gol": "¡GOOOL!", "atajada": "¡LA ATAJÓ!", "poste": "¡AL POSTE!", "encima": "¡POR ENCIMA!",
                   "afuera": "¡AFUERA!"}[tr["res"]]
            self.cartel(surf, txt, VERDE if tr["res"] == "gol" else ROJO, y=186)
        if self.fin is not None:
            self.cartel(surf, "¡GANASTE!" if self.gano else "Edy ganó...", VERDE if self.gano else ROJO,
                        f"{metidos} de {self.n} penales", y=300)


# ----------------------------------------------------------------------------
# Encuesta de la tesis
# ----------------------------------------------------------------------------
TARJETAS, MAX_ERRORES = 7, 2
BIEN = ("¡Eso!", "¡Bien ahí!", "¡Exacto!", "¡Esa es!")
MAL = ("¡Nooo!", "Ay, no...", "¡Esa no era!", "¡Uy!")
CARTA = pygame.Rect(0, 0, 440, 196)
CARTA.center = (CX, 556)
CAJONES = (pygame.Rect(70, 470, 290, 200), pygame.Rect(S.WIDTH - 360, 470, 290, 200))
ESCRITORIO, CELESTE, AZUL = 430, (140, 230, 255), (40, 70, 140)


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
        self.validas = self.tacho = 0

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
            if lado == 0:
                self.validas += 1
            elif lado == 1:
                self.tacho += 1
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

    def _carta(self, surf, rect, texto, n, giro=0.0, sello=None):
        """La respuesta como hoja de formulario celeste (como los Formularios de SUSTI)."""
        f = self.fonts
        hoja = pygame.Surface(rect.size, pygame.SRCALPHA)
        r = hoja.get_rect()
        pygame.draw.rect(hoja, CELESTE, r, border_radius=12)
        pygame.draw.rect(hoja, (252, 253, 255), r.inflate(-8, -8), border_radius=9)
        pygame.draw.rect(hoja, AZUL, (4, 4, r.w - 8, 34), border_top_left_radius=9, border_top_right_radius=9)
        ui.text(hoja, f, f"Formulario de tesis  ·  Respuesta #{n}", (16, 21), 16, (255, 255, 255), True, "midleft",
                shadow=False)
        if r.w > 200:
            y = 50
            for ln in ui.wrap(texto, f.get(23, True), r.w - 40):
                ui.text(hoja, f, ln, (20, y), 23, (34, 40, 60), True, shadow=False)
                y += 30
            for ly in range(y + 8, r.h - 12, 18):
                pygame.draw.line(hoja, (196, 214, 236), (20, ly), (r.w - 20, ly), 1)
        if sello:
            txt, col = sello
            img = f.get(30, True).render(txt, True, col)
            marco = img.get_rect().inflate(22, 10)
            capa = pygame.Surface(marco.size, pygame.SRCALPHA)
            pygame.draw.rect(capa, col, capa.get_rect(), 4, border_radius=8)
            capa.blit(img, img.get_rect(center=capa.get_rect().center))
            capa = pygame.transform.rotate(capa, 14)
            hoja.blit(capa, capa.get_rect(center=(r.w * 0.62, r.h * 0.55)))
        if giro:
            hoja = pygame.transform.rotate(hoja, giro)
        surf.blit(hoja, hoja.get_rect(center=rect.center))

    def _fondo(self):
        if "e" in _FONDOS:
            return _FONDOS["e"]
        s = pygame.Surface((S.WIDTH, S.HEIGHT))
        for y in range(0, ESCRITORIO, 4):
            k = y / ESCRITORIO
            pygame.draw.rect(s, (int(44 + 20 * k), int(38 + 14 * k), int(58 + 10 * k)), (0, y, S.WIDTH, 4))
        for i, x in enumerate(range(60, S.WIDTH, 230)):
            pygame.draw.rect(s, (70, 48, 40), (x, 180, 150, 210), border_radius=4)
            for fila in range(3):
                for j in range(6):
                    col = ((150, 70, 70), (70, 110, 160), (200, 170, 90), (90, 140, 100))[(i + fila + j) % 4]
                    pygame.draw.rect(s, col, (x + 10 + j * 22, 190 + fila * 66, 16, 54), border_radius=2)
                pygame.draw.rect(s, (54, 36, 30), (x, 246 + fila * 66, 150, 8))
        pygame.draw.rect(s, (120, 80, 50), (0, ESCRITORIO, S.WIDTH, S.HEIGHT - ESCRITORIO))
        pygame.draw.rect(s, (150, 104, 66), (0, ESCRITORIO, S.WIDTH, 14))
        for x in range(-200, S.WIDTH, 90):
            pygame.draw.line(s, (110, 72, 44), (x, ESCRITORIO + 20), (x + 160, S.HEIGHT), 2)
        _FONDOS["e"] = s
        return s

    def _bandeja(self, surf, r, brillo, f):
        pygame.draw.rect(surf, (60, 110, 80), r.move(0, 6), border_radius=12)
        pygame.draw.rect(surf, (80, 150, 104) if not brillo else (110, 200, 140), r, border_radius=12)
        for i in range(min(self.validas, 7)):
            h = pygame.Rect(0, 0, 200, 120)
            h.midbottom = (r.centerx + (i % 2) * 4 - 2, r.bottom - 24 - i * 7)
            pygame.draw.rect(surf, CELESTE, h, border_radius=6)
            pygame.draw.rect(surf, (252, 253, 255), h.inflate(-6, -6), border_radius=5)
        pygame.draw.rect(surf, (50, 96, 68), (r.x, r.bottom - 34, r.w, 34), border_bottom_left_radius=12,
                         border_bottom_right_radius=12)
        ui.text(surf, f, "REAL  ·  A", (r.centerx, r.bottom - 17), 22, (230, 255, 236), True, "center")
        ui.text(surf, f, "válidas", (r.centerx, r.y + 14), 16, (230, 255, 236), False, "midtop")

    def _tacho(self, surf, r, brillo, f):
        boca = pygame.Rect(r.x + 20, r.y + 30, r.w - 40, 34)
        cuerpo = [(boca.x + 6, boca.centery), (boca.right - 6, boca.centery), (boca.right - 30, r.bottom),
                  (boca.x + 30, r.bottom)]
        pygame.draw.polygon(surf, (150, 50, 56) if not brillo else (200, 70, 76), cuerpo)
        for i in range(1, 5):
            x = boca.x + 6 + (boca.w - 12) * i / 5
            pygame.draw.line(surf, (110, 34, 40), (x, boca.centery + 10), (x + (r.centerx - x) * 0.15, r.bottom - 8), 3)
        rnd = random.Random(5)
        for i in range(min(self.tacho, 6)):
            c = (boca.x + 30 + rnd.randrange(boca.w - 60), boca.centery - 6 - (i // 3) * 10)
            pygame.draw.circle(surf, (236, 236, 226), c, 15)
            pygame.draw.circle(surf, (170, 170, 160), c, 15, 2)
        pygame.draw.ellipse(surf, (90, 26, 32), boca)
        pygame.draw.ellipse(surf, (190, 70, 76), boca, 4)
        ui.text(surf, f, "SPAM  ·  D", (r.centerx, r.bottom - 30), 22, (255, 226, 226), True, "center")

    def draw(self, surf):
        f, sp = self.fonts, self.play.sprites
        surf.blit(self._fondo(), (0, 0))
        self.cabecera(surf, f"Pregunta: «{C.ENCUESTA_PREGUNTA}»  ·  izquierda: REAL  /  derecha: SPAM")
        reac = self.reaccion
        img, dy = sp.tesista["frente"][0], math.sin(self.t * 2) * 2
        if reac and reac[0]:
            img = sp.tesista_pose["celebra"][(0, 1, 0, 2)[int(reac[1] * 8) % 4]]
            dy = abs(math.sin(reac[1] * 10)) * 10
        elif reac:
            img = sp.tesista_pose["lamenta"][0]
            dy = math.sin(reac[1] * 30) * 3
        tes = a_alto(img, 220)
        silla = pygame.Rect(CX - 82, 250, 164, 200)
        pygame.draw.rect(surf, (40, 60, 96), silla, border_top_left_radius=40, border_top_right_radius=40)
        surf.set_clip(pygame.Rect(0, 0, S.WIDTH, ESCRITORIO))
        surf.blit(tes, tes.get_rect(midbottom=(CX, ESCRITORIO + 60 - dy)))
        surf.set_clip(None)
        pygame.draw.rect(surf, (120, 80, 50), (0, ESCRITORIO, S.WIDTH, 30))
        pygame.draw.rect(surf, (150, 104, 66), (0, ESCRITORIO, S.WIDTH, 14))
        lap = pygame.Rect(CX + 150, ESCRITORIO - 84, 130, 84)
        pygame.draw.rect(surf, (50, 54, 66), lap, border_radius=6)
        pygame.draw.rect(surf, (30, 40, 60), lap.inflate(-12, -12), border_radius=4)
        for j, h in enumerate((22, 40, 30, 52)):
            pygame.draw.rect(surf, (90, 200, 140) if j != 2 else (230, 110, 110), (lap.x + 18 + j * 24, lap.bottom - 12 - h, 16, h))
        pygame.draw.rect(surf, (70, 74, 86), (lap.x - 10, lap.bottom, lap.w + 20, 10), border_radius=3)
        for k, r in enumerate(CAJONES):
            brillo = self.vuela and self.vuela[0] == k and self.vuela[1] and self.vuela[2] > 0.25
            (self._bandeja if k == 0 else self._tacho)(surf, r, brillo, f)
        if reac:
            ui.bubble(surf, self.play.fonts, reac[2], CX - 120, 300, "curado" if reac[0] else "rumor", 18)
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
            sello, giro = None, 0.0
            if ok and t < 0.25:                          # primero el sello
                sello = ("VÁLIDA", (40, 160, 80)) if lado == 0 else ("SPAM", (200, 50, 60))
                r.inflate_ip(int(16 * math.sin(min(1.0, t / 0.12) * math.pi)), 0)
                k = 0
            elif ok:
                k = min(1.0, (t - 0.25) / 0.3)
                destino = CAJONES[lado]
                r.center = (CX + (destino.centerx - CX) * k, CARTA.centery + (destino.y + 60 - CARTA.centery) * k)
                if lado == 0:
                    sello = ("VÁLIDA", (40, 160, 80))
                    r.inflate_ip(-int(240 * k), -int(76 * k))
                else:
                    r.inflate_ip(-int(400 * k), -int(160 * k))
                    giro = 540 * k
            elif t < 0.25:                               # la equivocada tiembla y luego se cae
                r.x += int(math.sin(t * 70) * 12)
                k = 0
            else:
                k = min(1.0, (t - 0.25) / 0.3)
                r.y += int(300 * k)
            if k < 1 and r.w > 10 and r.h > 10:
                self._carta(surf, r, texto, self.i, giro, sello)
            ui.text(surf, f, msg, (CX, 226), 30, VERDE if ok else ROJO, True, "center")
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
            velo = pygame.Surface((S.WIDTH, S.HEIGHT - 84), pygame.SRCALPHA)
            velo.fill((10, 6, 12, 170))
            surf.blit(velo, (0, 84))
            self.cartel(surf, "¡Datos limpios!" if self.gano else "Demasiado spam...", VERDE if self.gano else ROJO,
                        f"{self.bien} de {TARJETAS} bien clasificadas")


# ----------------------------------------------------------------------------
# Trilero de Darcy
# ----------------------------------------------------------------------------
CARTA_W, CARTA_H, MESA_Y, ARCO = 150, 206, 476, 42
BORDE_MESA, DARCY_ALTO = 316, 200
SLOTS = (CX - 230, CX, CX + 230)
RONDAS = ((4, 0.5), (6, 0.34), (8, 0.24))     # (cambios, segundos por cambio)
FALLOS = 2                                     # al tercer fallo, Darcy gana
MUESTRA, VOLTEA, REVELA = 1.8, 0.35, 1.3
GANA = ("¡Bien visto!", "¡Esa es!", "Ya, ya... suerte.")
PIERDE = ("¡La casa gana!", "¡Jajá! Audio.", "El rumor es más rápido.")


class Trilero(Minijuego):
    TITULO = "El trilero de Darcy"

    def __init__(self, play, al_terminar):
        super().__init__(play, al_terminar)
        self.ronda, self.fallos = 0, 0
        self.reaccion = None                       # (ganó, t, frase)
        self._preparar()

    def _preparar(self):
        rnd = self.play.rnd
        real, parecida = C.TRILERO_RONDAS[self.ronda]
        caras = [("real", real), ("falsa", parecida) if parecida else ("audio", rnd.choice(C.TRILERO_AUDIOS)),
                 ("audio", rnd.choice(C.TRILERO_AUDIOS))]
        rnd.shuffle(caras)
        self.cartas = [{"tipo": t, "texto": x, "slot": i, "de": i} for i, (t, x) in enumerate(caras)]
        n, dur = RONDAS[self.ronda]
        self.cambios = [tuple(rnd.sample(range(3), 2)) for _ in range(n)]
        self.dur, self.fase, self.ft, self.cursor, self.elegida = dur, "muestra", 0.0, 1, None
        self.muestra = MUESTRA + (0.8 if parecida else 0.0)

    @property
    def real(self):
        return next(c for c in self.cartas if c["tipo"] == "real")

    def _carta_en(self, slot):
        return next(c for c in self.cartas if c["slot"] == slot)

    def elegir(self, slot):
        if self.fase != "elige" or self.fin is not None:
            return
        self.elegida, self.fase, self.ft = slot, "revela", 0.0
        ok = self._carta_en(slot) is self.real
        self.reaccion = (ok, 0.0, self.play.rnd.choice(GANA if ok else PIERDE))   # Darcy reacciona a tu jugada
        if ok:
            self.play.audio.play("cure")
        else:
            self.fallos += 1
            self.play.audio.play("hurt")

    def update(self, dt):
        super().update(dt)
        if self.reaccion:
            ok, t, frase = self.reaccion
            self.reaccion = (ok, t + dt, frase) if t + dt < 1.4 else None
        if self.fin is not None:
            return
        self.ft += dt
        if self.fase == "muestra" and self.ft >= self.muestra:
            self.fase, self.ft = "voltea", 0.0
        elif self.fase == "voltea" and self.ft >= VOLTEA:
            self.fase, self.ft = "mezcla", 0.0
            self.play.audio.play("shoot")
        elif self.fase == "mezcla":
            i = int(self.ft / self.dur)
            if i >= len(self.cambios):
                for c in self.cartas:
                    c["de"] = c["slot"]
                self.fase, self.ft = "elige", 0.0
            elif self.ft - dt < i * self.dur <= self.ft or i == 0 and self.ft - dt <= 0:
                a, b = self.cambios[i]
                for c in self.cartas:
                    c["de"] = c["slot"]
                    if c["slot"] in (a, b):
                        c["slot"] = b if c["slot"] == a else a
                self.play.audio.play("shoot", 0.4)
        elif self.fase == "revela" and self.ft >= REVELA:
            if self._carta_en(self.elegida) is self.real:
                self.ronda += 1
                if self.ronda >= len(RONDAS):
                    self.terminar(True)
                    return
            elif self.fallos > FALLOS:
                self.terminar(False)
                return
            self._preparar()

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_LEFT, pygame.K_a):
                self.cursor = max(0, self.cursor - 1)
            elif ev.key in (pygame.K_RIGHT, pygame.K_d):
                self.cursor = min(2, self.cursor + 1)
            elif ev.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.elegir(ev.key - pygame.K_1)
            elif ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_e, pygame.K_KP_ENTER):
                self.elegir(self.cursor)
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for slot in range(3):
                if self._rect(slot).collidepoint(ev.pos):
                    self.elegir(slot)

    @staticmethod
    def _rect(slot, dy=0):
        r = pygame.Rect(0, 0, CARTA_W, CARTA_H)
        r.center = (SLOTS[slot], MESA_Y + dy)
        return r

    def _pos(self, c, atras=0.0):
        """Centro de la carta: mientras se mezcla va en arco de su lugar anterior al nuevo."""
        if self.fase != "mezcla" or c["de"] == c["slot"]:
            return SLOTS[c["slot"]], MESA_Y
        k = max(0.0, (self.ft % self.dur) / self.dur - atras)
        k = k * k * (3 - 2 * k)
        x0, x1 = SLOTS[c["de"]], SLOTS[c["slot"]]
        arriba = -1 if c["slot"] > c["de"] else 1
        return x0 + (x1 - x0) * k, MESA_Y + arriba * math.sin(math.pi * k) * ARCO

    def _cara(self, surf, r, c):
        f = self.fonts
        if c["tipo"] == "audio":
            ui.panel(surf, r, color=(220, 248, 214), alpha=255, border=(60, 160, 90), radius=12)
            pygame.draw.polygon(surf, (40, 150, 90), [(r.x + 22, r.y + 30), (r.x + 22, r.y + 58), (r.x + 44, r.y + 44)])
            for j in range(6):
                alto = 10 + 16 * abs(math.sin(j * 1.9 + self.t * 6))
                pygame.draw.line(surf, (40, 150, 90), (r.x + 58 + j * 12, r.y + 44 - alto / 2),
                                 (r.x + 58 + j * 12, r.y + 44 + alto / 2), 4)
            col = (40, 90, 60)
        else:
            ui.panel(surf, r, color=(250, 248, 240), alpha=255, border=(40, 70, 140), radius=12)
            pygame.draw.rect(surf, (40, 70, 140), (r.x + 6, r.y + 6, r.w - 12, 34), border_radius=8)
            titulo = "COMUNICADO OFICIAL" if c["tipo"] == "real" else "COMUNICAD0 OFlCIAL"
            ui.text(surf, f, titulo, (r.centerx, r.y + 23), 12, (255, 255, 255), True, "center", shadow=False)
            sello = (60, 160, 90) if c["tipo"] == "real" else (150, 60, 60)
            pygame.draw.circle(surf, sello, (r.right - 26, r.bottom - 26), 16, 3)
            col = (40, 36, 44)
        y = r.y + (78 if c["tipo"] == "audio" else 52)
        for ln in ui.wrap(c["texto"], f.get(18, True), r.w - 24):
            ui.text(surf, f, ln, (r.x + 12, y), 18, col, True, shadow=False)
            y += 24

    @staticmethod
    def _dorso(surf, r):
        ui.panel(surf, r, color=(132, 26, 44), alpha=255, border=(236, 190, 70), radius=12)
        pygame.draw.rect(surf, (236, 190, 70), r.inflate(-22, -22), 2, border_radius=8)
        for i in range(4):
            pygame.draw.circle(surf, (170, 50, 66), (r.centerx, r.centery), 12 + i * 14, 2)

    def _fondo_mesa(self):
        if "t" in _FONDOS:
            return _FONDOS["t"]
        s = pygame.Surface((S.WIDTH, S.HEIGHT))
        s.fill((30, 24, 30))
        luz = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        for i in range(8):
            k = i / 8
            pygame.draw.polygon(luz, (255, 220, 150, 7), [(CX - 40 - 60 * k, 84), (CX + 40 + 60 * k, 84),
                                                          (CX + 420 + 200 * k, 700), (CX - 420 - 200 * k, 700)])
        s.blit(luz, (0, 0))
        respaldo = pygame.Rect(CX - 84, 150, 168, 170)
        pygame.draw.rect(s, (96, 20, 36), respaldo, border_top_left_radius=60, border_top_right_radius=60)
        pygame.draw.rect(s, ORO, respaldo, 3, border_top_left_radius=60, border_top_right_radius=60)
        _FONDOS["t"] = s
        return s

    def _mesa(self, surf):
        pygame.draw.ellipse(surf, (70, 40, 26), (78, BORDE_MESA - 14, S.WIDTH - 156, 404))
        pygame.draw.ellipse(surf, (24, 92, 60), (90, BORDE_MESA, S.WIDTH - 180, 376))
        pygame.draw.ellipse(surf, (36, 118, 78), (110, BORDE_MESA + 16, S.WIDTH - 220, 344))
        pygame.draw.ellipse(surf, (60, 140, 96), (CX - 330, MESA_Y - 130, 660, 260), 2)

    def draw(self, surf):
        f, sp = self.fonts, self.play.sprites
        surf.blit(self._fondo_mesa(), (0, 0))
        self.cabecera(surf, "Sigue el COMUNICADO OFICIAL  ·  A/D o flechas y ENTER (o 1, 2, 3)")
        reac = self.reaccion
        img, dy, dx = sp.darcy["frente"][0], math.sin(self.t * 2) * 2, 0.0
        if self.fase == "mezcla":                    # se mece con las manos sobre las cartas
            dx = math.sin(self.t * 9) * 7
        if reac and not reac[0]:                     # fallaste: Darcy celebra
            img = sp.darcy_celebra[(0, 1, 0, 2)[int(reac[1] * 8) % 4]]
            dy = abs(math.sin(reac[1] * 10)) * 8
        elif reac:                                   # acertaste: niega con la cabeza y suda
            dx = math.sin(reac[1] * 30) * 6 * max(0.0, 1 - reac[1] / 0.8)
        darcy = a_alto(img, DARCY_ALTO)
        rd = darcy.get_rect(midbottom=(CX + int(dx), BORDE_MESA + int(DARCY_ALTO * 0.27) - dy))
        surf.blit(darcy, rd)
        if reac and reac[0] and reac[1] < 1.2:
            k = reac[1] / 1.2
            gx, gy = rd.right - 40, rd.y + 30 + int(26 * k)
            pygame.draw.circle(surf, (170, 220, 255), (gx, gy), 7)
            pygame.draw.polygon(surf, (170, 220, 255), [(gx - 6, gy - 2), (gx + 6, gy - 2), (gx, gy - 14)])
        self._mesa(surf)
        if reac:
            ui.bubble(surf, self.play.fonts, reac[2], CX + 130, 176, "rumor" if not reac[0] else "normal", 18)
        if self.fase == "mezcla":                    # estela de las cartas que vuelan
            for c in self.cartas:
                if c["de"] == c["slot"]:
                    continue
                for j, alfa in ((2, 50), (1, 100)):
                    x, y = self._pos(c, 0.07 * j)
                    capa = pygame.Surface((CARTA_W, CARTA_H), pygame.SRCALPHA)
                    self._dorso(capa, capa.get_rect())
                    capa.set_alpha(alfa)
                    surf.blit(capa, capa.get_rect(center=(int(x), int(y))))
        for c in sorted(self.cartas, key=lambda c: self._pos(c)[1]):
            x, y = self._pos(c)
            r = pygame.Rect(0, 0, CARTA_W, CARTA_H)
            r.center = (int(x), int(y))
            if self.fase == "voltea":
                k = abs(1 - 2 * self.ft / VOLTEA)
                r.inflate_ip(-int(CARTA_W * (1 - k)), 0)
                (self._cara if self.ft < VOLTEA / 2 else lambda s, rr, cc: self._dorso(s, rr))(surf, r, c)
            elif self.fase == "revela":              # la elegida se voltea primero; las otras, después
                elegida = c["slot"] == self.elegida
                k = (self.ft if elegida else self.ft - 0.45) / 0.28
                if elegida and self.ft < 0.5:
                    ok = c is self.real
                    if ok:
                        r.y -= int(math.sin(math.pi * min(1.0, self.ft / 0.4)) * 26)
                    else:
                        r.x += int(math.sin(self.ft * 60) * 6 * max(0.0, 1 - self.ft / 0.45))
                if k <= 0:
                    self._dorso(surf, r)
                elif k < 1:
                    r.inflate_ip(-int(CARTA_W * (1 - abs(1 - 2 * k))), 0)
                    (self._dorso if k < 0.5 else lambda s, rr: self._cara(s, rr, c))(surf, r)
                else:
                    self._cara(surf, r, c)
            elif self.fase == "muestra":
                self._cara(surf, r, c)
            else:
                self._dorso(surf, r)
        if self.fase == "elige":
            r = self._rect(self.cursor).inflate(16, 16)
            pygame.draw.rect(surf, ORO, r, 4, border_radius=14)
            pygame.draw.polygon(surf, ORO, [(r.centerx - 12, r.bottom + 10), (r.centerx + 12, r.bottom + 10),
                                            (r.centerx, r.bottom - 2)])
            ui.text(surf, f, "¿Dónde está el comunicado oficial?", (CX, 612), 26, (255, 245, 230), True, "center")
        elif self.fase == "muestra":
            ui.text(surf, f, "¡Fíjate bien cuál es el oficial!" if self.ronda < 2 else
                    "Ojo: una se le parece. ¡Fíjate en la fuente!", (CX, 612), 24, (255, 245, 230), True, "center")
        if self.fase == "revela" and self.elegida is not None and self.ft > 0.28:
            ok = self._carta_en(self.elegida) is self.real
            r = self._rect(self.elegida)
            pygame.draw.rect(surf, VERDE if ok else ROJO, r.inflate(16, 16), 5, border_radius=14)
            k = min(1.0, (self.ft - 0.28) / 0.35)
            if ok:                                   # destello de acierto
                for i in range(12):
                    a = i * math.tau / 12 + self.ft
                    r0, r1 = 70 + 50 * k, 90 + 90 * k
                    if k < 1:
                        pygame.draw.line(surf, (255, 236, 140), (r.centerx + math.cos(a) * r0, r.centery + math.sin(a) * r0),
                                         (r.centerx + math.cos(a) * r1, r.centery + math.sin(a) * r1), 4)
            else:                                    # cruz roja sobre la carta equivocada
                e = rebote(k)
                for s1, s2 in (((-1, -1), (1, 1)), ((1, -1), (-1, 1))):
                    a = (r.centerx + s1[0] * 46 * e, r.centery + s1[1] * 46 * e)
                    b = (r.centerx + s2[0] * 46 * e, r.centery + s2[1] * 46 * e)
                    pygame.draw.line(surf, (60, 10, 10), a, b, 16)
                    pygame.draw.line(surf, ROJO, a, b, 10)
        ui.text(surf, f, f"Ronda {min(self.ronda + 1, len(RONDAS))}/{len(RONDAS)}", (CX - 420, 112), 24,
                (255, 255, 255), True, "center")
        for e in range(FALLOS + 1):
            pygame.draw.circle(surf, ROJO if e < self.fallos else (80, 70, 86), (CX - 330 + e * 30, 112), 10)
        ui.text(surf, f, "fallos", (CX - 330 + FALLOS * 30 + 18, 112), 16, (220, 205, 190), False, "midleft")
        if self.fin is not None:
            velo = pygame.Surface((S.WIDTH, S.HEIGHT - 84), pygame.SRCALPHA)
            velo.fill((10, 6, 12, 170))
            surf.blit(velo, (0, 84))
            self.cartel(surf, "¡Le ganaste!" if self.gano else "La casa gana...", VERDE if self.gano else ROJO,
                        "Darcy apostará por la verdad" if self.gano else "Puedes pedirle la revancha", y=360)
