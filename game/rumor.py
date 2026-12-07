"""Sistema del rumor: contagio, «audios reenviados» y fusión en monstruos.

Es el corazón de la frase «Tres personas hacen un tigre»:
  * Un creyente contagia a los que tiene cerca. Mientras más creyentes
    rodean a alguien, más probable es que también lo crea (presión social).
  * Los creyentes se buscan entre sí para contarse el chisme.
  * Cuando 3 o más se juntan el tiempo suficiente, se fusionan en un
    Monstruo del Rumor que marcha al Rectorado.
"""
import math
import random

from . import settings as S
from .entities import BELIEVER, NEUTRAL, Monster


class RumorSystem:
    def __init__(self, rnd=None):
        self.rnd = rnd or random.Random()
        self.seed_t = S.PRIMER_AUDIO
        self.infect_t = 0.0
        self.seek_t = 0.0
        self.tiger_spawned = False
        self.foco = None
        self.aura = True         # los monstruos contagian a los que pasan cerca (en SUSTI no)
        self.events = []         # (tipo, datos) para sonidos y mensajes

    @staticmethod
    def phase(frac):
        return 0 if frac < 1 / 3 else (1 if frac < 2 / 3 else 2)

    def emit(self, kind, data=None):
        self.events.append((kind, data))

    # ------------------------------------------------------------------
    def update(self, dt, frac, students, monsters, player, world=None):
        self.world = world
        ph = self.phase(frac)
        self._seed(dt, ph, students, player)
        self.infect_t -= dt
        if self.infect_t <= 0:
            self.infect_t = S.INFECT_TICK
            self._infect(students, monsters, S.VIRAL_MULT[ph])
        self.seek_t -= dt
        if self.seek_t <= 0:
            self.seek_t = 0.25
            self._assign_seek(students)
        self._fuse(dt, students, monsters, ph)
        self._altavoz(dt, students, monsters)
        if not self.tiger_spawned and len(player.sources) == 3:
            # el rumor se defiende: el Tigre bloquea la bajada al Rectorado
            self.tiger_spawned = True
            monsters.append(Monster(950, 3330, 6, tiger=True, guard=(950, 3330)))
            self.emit("tiger_guard")
        elif not self.tiger_spawned and frac >= 2 / 3:
            self.tiger_spawned = True
            monsters.append(Monster(760, max(600, min(2200, player.y - 900)), 6, tiger=True))
            self.emit("tiger")

    def _seed(self, dt, ph, students, player):
        """Cada cierto tiempo alguien recibe el audio reenviado."""
        self.seed_t -= dt
        if self.seed_t > 0:
            return
        self.seed_t = S.SEED_INTERVAL[ph]
        # el audio aparece lejos de Chais y lejos del Rectorado (para que sea justo)
        pool = [s for s in students if s.state == NEUTRAL and s.immune <= 0 and s.y < 2700 and
                math.hypot(s.x - player.x, s.y - player.y) > 350]
        if not pool:
            return
        first = self.rnd.choice(pool)
        first.believe()
        # el audio llega a un grupo: también a 1-2 personas cercanas
        near = sorted(pool, key=lambda s: (s.x - first.x) ** 2 + (s.y - first.y) ** 2)[1:1 + ph + 1]
        for s in near:
            s.believe()
        self.emit("seed", first)

    def _infect(self, students, monsters, viral):
        believers = [s for s in students if s.state == BELIEVER]
        r2 = S.INFECT_RADIUS ** 2
        for b in believers:
            for s in students:
                if s.state != NEUTRAL or s.immune > 0:
                    continue
                if (s.x - b.x) ** 2 + (s.y - b.y) ** 2 > r2:
                    continue
                crowd = sum(1 for o in believers if (o.x - s.x) ** 2 + (o.y - s.y) ** 2 < 120 ** 2)
                p = S.INFECT_BASE * viral * (1 + 0.3 * (crowd - 1))
                if self.foco and self.foco.collidepoint(s.x, s.y):
                    p *= 2
                if self.rnd.random() < p:
                    s.believe()
        # el aura de los monstruos contagia y absorbe
        for m in monsters:
            if m.tiger:
                continue
            for s in students:
                d2 = (s.x - m.x) ** 2 + (s.y - m.y) ** 2
                if self.aura and s.state == NEUTRAL and s.immune <= 0 and d2 < 95 ** 2 and self.rnd.random() < 0.25:
                    s.believe()
                elif s.state == BELIEVER and d2 < (m.radius + 30) ** 2 and m.members < S.MONSTER_MAX_MEMBERS:
                    s.alive = False
                    m.grow()
                    self.emit("absorb", m)

    def _assign_seek(self, students):
        believers = [s for s in students if s.state == BELIEVER]
        rng2 = S.BELIEVER_SEEK_RANGE ** 2
        for b in believers:
            best, best_d = None, rng2
            for o in believers:
                if o is b:
                    continue
                d2 = (o.x - b.x) ** 2 + (o.y - b.y) ** 2
                if d2 < best_d:
                    best, best_d = o, d2
            b.seek = best
        for s in students:
            if s.state != BELIEVER:
                s.seek = None

    def _tipo(self, ph, monsters):
        voz, captura = S.PROB_VOZ[ph], S.PROB_CAPTURA[ph]
        r = self.rnd.random()
        if r < voz:
            return "audio" if any(m.tipo == "voz" for m in monsters) else "voz"
        if r < voz + captura:
            return "captura"
        return "audio"

    def _altavoz(self, dt, students, monsters):
        """La nota de voz suena en altavoz: convence a UNA persona dentro de la onda."""
        for m in monsters:
            if m.tipo != "voz" or m.stun > 0:
                continue
            m.pulso -= dt
            if not m.aviso and m.pulso < 1.2:
                m.aviso = True
                m.say("¡Pongan altavoz!", "monstruo", 1.2)
            if m.pulso > 0:
                continue
            m.pulso, m.aviso = S.ALTAVOZ_CADA, False
            r2 = S.ALTAVOZ_RADIO ** 2
            cerca = [s for s in students if s.state == NEUTRAL and s.immune <= 0 and
                     (s.x - m.x) ** 2 + (s.y - m.y) ** 2 < r2]
            if cerca:
                min(cerca, key=lambda s: (s.x - m.x) ** 2 + (s.y - m.y) ** 2).believe()
            self.emit("altavoz", m)

    def _fuse(self, dt, students, monsters, ph=0):
        believers = [s for s in students if s.state == BELIEVER and s.alive]
        r2 = S.HUDDLE_RADIUS ** 2
        for b in believers:
            n = sum(1 for o in believers if o is not b and (o.x - b.x) ** 2 + (o.y - b.y) ** 2 < r2)
            b.huddle = b.huddle + dt if n >= 2 else max(0.0, b.huddle - dt)
        for b in believers:
            if not b.alive or b.huddle < S.HUDDLE_TIME:
                continue
            group = [o for o in believers if o.alive and (o.x - b.x) ** 2 + (o.y - b.y) ** 2 < (S.HUDDLE_RADIUS + 15) ** 2]
            if len(group) < 3:
                continue
            cx = sum(o.x for o in group) / len(group)
            cy = sum(o.y for o in group) / len(group)
            for o in group:
                o.alive = False
            if getattr(self, "world", None):
                cx, cy = self.world.nearest_free(cx, cy, 14)
            m = Monster(cx, cy, min(len(group), S.MONSTER_MAX_MEMBERS), tipo=self._tipo(ph, monsters))
            monsters.append(m)
            self.emit("monster", m)
