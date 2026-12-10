"""SUSTI: a media vida el Tigre se enfurece y encierra a un jugador con sus cachorros en un círculo de rumor.

Solo: el Tigre da vueltas por fuera rugiendo; al caer el último cachorro salta adentro y sigue la pelea.
Cooperativo: encierra al más cercano y va a cazar al otro por separado; al caer los cachorros se abre el círculo.
"""
import math

import pygame

from . import settings as S
from .engine3d import blit_billboard
from .entities import Monster

APARECE, SE_VA = 0.5, 0.45            # el círculo se arma y se deshace globo por globo
GLOBOS = 30
_GLOBO = {}


def _globo():
    """Globo verde del rumor (como los del contagio): la pared del círculo."""
    if "g" not in _GLOBO:
        s = pygame.Surface((26, 22), pygame.SRCALPHA)
        pygame.draw.ellipse(s, (14, 70, 36), (0, 0, 26, 17))
        pygame.draw.ellipse(s, S.CHAT, (1, 1, 24, 15))
        pygame.draw.polygon(s, S.CHAT, [(5, 13), (2, 21), (11, 15)])
        for i in range(3):
            pygame.draw.circle(s, (255, 255, 255), (7 + i * 6, 8), 2)
        _GLOBO["g"] = s
    return _GLOBO["g"]


class Encierro:
    def __init__(self, play, tigre, encerrado):
        self.play, self.tigre, self.encerrado = play, tigre, encerrado
        self.otro = next((q for q in play.jugadores if q is not encerrado), None)
        self.cx, self.cy = encerrado.x, encerrado.y
        self.r = S.ENCIERRO_RADIO
        self.t, self.fin, self.saltos = 0.0, None, []
        self.vivo = True
        self.ang = math.atan2(tigre.y - self.cy, tigre.x - self.cx)
        tigre.furia, tigre.ataque, tigre.salto = True, None, None
        tigre.say("¡¡NADIE SALE!!", "tigre", 1.6)
        self.hijos = []
        n = S.ENCIERRO_HIJOS + (1 if play.coop else 0)
        for i in range(n):                         # caen del cielo repartidos por el borde, no encima de ti
            a = self.ang + math.pi + (i - (n - 1) / 2) * 0.9
            x, y = play.world.nearest_free(self.cx + math.cos(a) * self.r * 0.7, self.cy + math.sin(a) * self.r * 0.7, 26)
            h = Monster(x, y, 2, tiger=True)
            h.mini, h.dividido, h.escala, h.furia, h.apodo = True, True, 0.72, True, "CACHORRO"
            h.max_hp = h.hp = tigre.max_hp * S.ENCIERRO_VIDA
            h.caza = h.warned = True
            h.espera, h.pausa, h.vuelo = 0.9 + i * 0.15, 0.6, 320.0
            h.mira = (0.0, 1.0)
            self.hijos.append(h)
            play.monsters.append(h)
        # el Tigre sale del círculo de un salto (en coop, hacia el que va a cazar)
        if self.otro is not None and self.otro.caido <= 0:
            a = math.atan2(self.otro.y - self.cy, self.otro.x - self.cx)
        else:
            a = self.ang
        self.ang = a
        self._saltar(tigre, self._afuera(a), 0.6, 150)
        nombre = encerrado.nombre.title()
        sub = "Derrota a sus cachorros para salir"
        if self.otro is not None:
            sub = f"¡Y ahora va por {self.otro.nombre.title()}!"
        play.cartel = (f"¡EL TIGRE ENCERRÓ A {nombre.upper()}!", sub, (255, 110, 90), 0.0)
        with play._como(encerrado):
            play.toast("Derrota a los cachorros para salir del círculo", 3.0, (255, 170, 150), nivel="personal")
        if self.otro is not None:
            with play._como(self.otro):
                play.toast(f"¡VA POR TI, {self.otro.nombre}!", 3.0, (255, 120, 100), nivel="personal")
        play.audio.play("tiger")
        play.shake = max(play.shake, 0.6)

    # ------------------------------------------------------------------
    def _afuera(self, a, extra=110):
        return self.play.world.nearest_free(self.cx + math.cos(a) * (self.r + extra),
                                            self.cy + math.sin(a) * (self.r + extra), 46)

    def _saltar(self, m, destino, dur, alto, al_caer=None):
        self.saltos.append({"m": m, "x0": m.x, "y0": m.y, "x1": destino[0], "y1": destino[1], "t": 0.0,
                            "dur": dur, "alto": alto, "al_caer": al_caer})
        m.ataque = m.salto = None

    def controla(self, m):
        """Lo que el encierro mueve a mano (saltos, y el Tigre rondando por fuera)."""
        return any(s["m"] is m for s in self.saltos) or (m is self.tigre and self._ronda())

    def _ronda(self):
        """Solo, o si el otro cayó: el Tigre da vueltas por fuera esperando a que acaben los cachorros."""
        return self.fin is None and (self.otro is None or self.otro.caido > 0)

    def objetivo(self, m):
        """En coop: los cachorros van por el encerrado y el Tigre por el otro."""
        if m in self.hijos:
            return self.encerrado
        if m is self.tigre and self.otro is not None and self.otro.caido <= 0:
            return self.otro
        return None

    # ------------------------------------------------------------------
    def update(self, dt):
        play, t = self.play, self.tigre
        self.t += dt
        for s in list(self.saltos):
            s["t"] += dt
            k = min(1.0, s["t"] / s["dur"])
            m = s["m"]
            m.x, m.y = s["x0"] + (s["x1"] - s["x0"]) * k, s["y0"] + (s["y1"] - s["y0"]) * k
            m.vuelo = math.sin(math.pi * k) * s["alto"]
            m.anim_t += dt
            if k >= 1:
                m.vuelo = 0.0
                self.saltos.remove(s)
                play.effects.append({"type": "polvo", "x": m.x, "y": m.y, "t": 0.0})
                play.shake = max(play.shake, 0.45)
                if s["al_caer"]:
                    s["al_caer"]()
        for h in self.hijos:                               # los cachorros caen del cielo
            if getattr(h, "vuelo", 0.0) > 0 and not any(s["m"] is h for s in self.saltos):
                h.vuelo = max(0.0, h.vuelo - dt * 700)
                if h.vuelo <= 0:
                    play.effects.append({"type": "polvo", "x": h.x, "y": h.y, "t": 0.0})
                    play.sonar("tiger", h.x, h.y)
        if self.fin is not None:
            self.fin += dt
            if self.fin >= SE_VA and not self.saltos:
                self.vivo = False
            return
        if self._ronda() and not any(s["m"] is t for s in self.saltos):
            self.ang += dt * 0.55                          # ronda por fuera, mirando al encerrado
            x, y = self._afuera(self.ang)
            dx, dy = x - t.x, y - t.y
            t.x, t.y = t.x + dx * min(1.0, dt * 4), t.y + dy * min(1.0, dt * 4)
            t.mira = (self.cx - t.x, self.cy - t.y)
            n = math.hypot(*t.mira) or 1
            t.mira, t.andando = (t.mira[0] / n, t.mira[1] / n), True
            t.anim_t += dt
            if int(self.t / 2.6) != int((self.t - dt) / 2.6):
                t.say(play.rnd.choice(("¡GRRR!", "¡NO HAY SALIDA!", "¡MIS CACHORROS TE TIENEN!", "¡APÚRATE!")),
                      "tigre", 1.2)
        self._contener()
        vivos = [h for h in self.hijos if h.alive]
        for h in [h for h in vivos if h.speech][1:]:     # habla uno a la vez: los globos no se pisan
            h.speech = None
        if not vivos or self.t > S.ENCIERRO_MAX or self.encerrado.caido > 0:
            self._abrir()

    def _contener(self):
        """El encerrado y los cachorros no salen; el otro jugador y la horda no entran."""
        play, cx, cy, r = self.play, self.cx, self.cy, self.r
        adentro = [self.encerrado] + [h for h in self.hijos if h.alive]
        afuera = [q for q in play.jugadores if q is not self.encerrado] + \
            [m for m in play.monsters if m not in self.hijos and m is not self.tigre]
        for e in adentro:
            d = math.hypot(e.x - cx, e.y - cy)
            if d > r - e.radius:
                k = (r - e.radius) / (d or 1)
                e.x, e.y = cx + (e.x - cx) * k, cy + (e.y - cy) * k
        for e in afuera:
            d = math.hypot(e.x - cx, e.y - cy)
            if d < r + e.radius:
                k = (r + e.radius) / (d or 1)
                x, y = cx + (e.x - cx) * k, cy + (e.y - cy) * k
                if not play.world.blocked(x, y, e.radius):
                    e.x, e.y = x, y

    def _abrir(self):
        play, t = self.play, self.tigre
        rondaba = self._ronda()
        self.fin = 0.0
        play.audio.play("wave")
        if rondaba and t.alive:                            # solo: salta adentro y sigue la pelea
            x, y = play.world.nearest_free(self.cx, self.cy, 46)
            t.say("¡¡AHORA YO!!", "tigre", 1.4)
            self._saltar(t, (x, y), 0.75, 190, lambda: play.audio.play("gong"))
        else:
            play.toast("¡Se abrió el círculo!", 2.0, (170, 255, 190))

    # ------------------------------------------------------------------
    def draw(self, surf):
        play, cam = self.play, self.play.cam
        if self.fin is None:
            n = int(GLOBOS * min(1.0, self.t / APARECE))
        else:
            n = int(GLOBOS * max(0.0, 1 - self.fin / SE_VA))
        if n <= 0:
            return
        pulso = 0.5 + 0.5 * math.sin(self.t * 5)
        col = (int(60 + 80 * pulso), 220, int(110 + 60 * pulso))
        play._circulo(self.cx, self.cy, self.r, col, 3, surf, 48)
        img = _globo()
        for i in range(n):
            a = i / GLOBOS * math.tau + self.t * 0.25
            z = 16 + math.sin(self.t * 3 + i) * 5
            blit_billboard(surf, cam, img, self.cx + math.cos(a) * self.r, self.cy + math.sin(a) * self.r, z, 20,
                           anchor="center", cache=True)
