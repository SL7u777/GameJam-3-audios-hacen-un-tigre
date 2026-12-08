"""El Megáfono: jefe pequeño de SUSTI y, más débil, el evento de las 2:00 pm en la campaña."""
import math

import pygame

from . import settings as S
from .entities import NEUTRAL, Monster


class Megafono(Monster):
    """Grita en cono: lastima a Chais y hace creer a los estudiantes. Cada tanto llama refuerzos."""
    radius, valor, es_jefe = 30, 12, True
    etiqueta = "MEGÁFONO"
    color_barra = (230, 70, 70)

    def __init__(self, x, y, mult=1.0):
        super().__init__(x, y, 12, tipo="megafono")
        self.max_hp = self.hp = S.MEGAFONO_HP * mult
        self.grito_t, self.llama_t, self.pulso_t = 2.5, S.MEGAFONO_LLAMA_CADA, 1.0
        self.largo, self.aviso, self.cada = S.MEGAFONO_ALCANCE, S.MEGAFONO_AVISO, S.MEGAFONO_GRITO_CADA

    height = 96
    hoja = "megafono"
    llama, plantado = True, False

    @property
    def speed(self):
        return 30

    def update(self, dt, world, player):
        self.tick_speech(dt)
        self.flash = max(0.0, self.flash - dt)
        self.anim_t += dt * 0.7
        if self.stun > 0:
            self.stun -= dt
            self.ataque = None
            return
        a = self.ataque
        self.pulso_t -= dt
        if a and a["tipo"] == "pulso":
            a["t"] += dt
            if a["t"] >= S.PULSO_AVISO:
                self.golpes.append(("pulso", None))
                self.ataque, self.pulso_t = None, S.PULSO_CD
            return
        if a:
            a["t"] += dt
            if a["fase"] == "aviso" and a["t"] >= self.aviso:
                a["fase"], a["t"] = "grita", 0.0
                self.golpes.append(("grito", a["u"]))
            elif a["fase"] == "grita" and a["t"] >= 0.5:
                self.ataque, self.grito_t = None, self.cada
            return
        dx, dy = player.x - self.x, player.y - self.y
        d = math.hypot(dx, dy) or 1
        self._girar(dx, dy, min(1.0, dt * 4))
        self.grito_t -= dt
        self.llama_t -= dt
        if d < S.PULSO_RADIO + 20 and self.pulso_t <= 0 and not player.riding:
            self.ataque = {"tipo": "pulso", "fase": "aviso", "t": 0.0, "u": (dx / d, dy / d)}
            self.say("¡FUERA DE AQUÍ!", "tigre", 0.8)
            return
        if self.llama_t <= 0 and self.llama:
            self.llama_t = S.MEGAFONO_LLAMA_CADA
            self.golpes.append(("llamar", None))
            self.say("¡REENVÍEN A TODOS!", "tigre", 1.4)
        u = self._apunta(player) if self.grito_t <= 0 else None
        if u:
            self.ataque = {"tipo": "grito", "fase": "aviso", "t": 0.0, "u": u}
            self.say("¡¡ATENCIÓN!!", "tigre", 1.0)
            return
        k = 0 if self.plantado else 1 if d > 300 else -1 if d < 180 else 0
        if k:
            paso = self.speed * dt * k
            self.x, self.y = world.move(self.x, self.y, dx / d * paso, dy / d * paso, 10)
            self.andando = True

    def _apunta(self, player):
        """Hacia dónde gritar (None: no hay a quién)."""
        dx, dy = player.x - self.x, player.y - self.y
        d = math.hypot(dx, dy) or 1
        return (dx / d, dy / d) if d < self.largo + 60 and not player.riding else None

    def en_cono(self, x, y):
        u = self.ataque["u"] if self.ataque else self.mira
        dx, dy = x - self.x, y - self.y
        d = math.hypot(dx, dy)
        return 0 < d < self.largo and (dx * u[0] + dy * u[1]) / d > math.cos(math.radians(32))

    def dibujar_aviso(self, play, surf):
        a = self.ataque
        if a["tipo"] == "pulso":
            col = (255, 60, 40) if int(a["t"] * 14) % 2 else (255, 200, 90)
            play._circulo(self.x, self.y, S.PULSO_RADIO, col, 4, surf)
            return
        ux, uy = a["u"]
        base = math.atan2(uy, ux)
        r = self.largo
        if a["fase"] == "aviso":
            col = (255, 60, 40) if int(a["t"] * 12) % 2 else (255, 170, 60)
            pts = [(self.x, self.y, 1)] + [(self.x + math.cos(base + k) * r, self.y + math.sin(base + k) * r, 1)
                                           for k in [math.radians(v) for v in range(-32, 33, 8)]]
            sp = play.cam.poly(pts)
            if len(sp) > 2:
                pygame.draw.polygon(surf, col, sp, 3)
            return
        for j in range(3):
            rr = r * min(1.0, a["t"] / 0.4) - j * 40
            if rr <= 20:
                continue
            pts = [play.cam.project(self.x + math.cos(base + k) * rr, self.y + math.sin(base + k) * rr, 2)
                   for k in [math.radians(v) for v in range(-32, 33, 8)]]
            pts = [q[:2] for q in pts if q]
            if len(pts) > 1:
                pygame.draw.lines(surf, (255, 200 - j * 50, 80), False, pts, 5 - j)


class MegafonoCampana(Megafono):
    """No se mueve de su sitio ni llama refuerzos: grita al jugador cercano o a los estudiantes."""
    llama, plantado = False, True

    def __init__(self, x, y, oyentes, mult=1.0):
        super().__init__(x, y)
        self.max_hp = self.hp = S.CAMP_MEGA_HP * mult
        self.largo, self.aviso, self.cada = S.CAMP_MEGA_ALCANCE, S.CAMP_MEGA_AVISO, S.CAMP_MEGA_CADA
        self.oyentes = oyentes             # función que da los estudiantes del campus
        self.warned = True

    def _apunta(self, player):
        u = super()._apunta(player)
        if u:
            return u
        cerca = [(math.hypot(s.x - self.x, s.y - self.y), s) for s in self.oyentes() if s.state == NEUTRAL]
        d, s = min(cerca, key=lambda c: c[0], default=(1e9, None))
        if d >= self.largo or d <= 0:
            return None
        u = (s.x - self.x) / d, (s.y - self.y) / d
        self._girar(u[0], u[1], 1.0)
        return u
