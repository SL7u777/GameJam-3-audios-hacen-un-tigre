"""Entidades del juego: Chais, estudiantes, monstruos, objetos, Manchas y la Burrita."""
import math
import random

import pygame

from . import settings as S
from . import content as C
from .world import ROUTE, BUS_STOP_POINTS, nearest_route_index, point_on_route, route_length
from .sprites import PATADA

NEUTRAL, BELIEVER, CURED = "neutral", "believer", "cured"


def dist(a, b):
    return math.hypot(a.x - b.x, a.y - b.y)


class Entity:
    radius = 12
    height = 50

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.alive = True
        self.speech = None          # (texto, tipo)
        self.speech_t = 0.0
        self.anim_t = random.random()
        self.flip = False
        self.mira = (0.0, 1.0)       # hacia dónde mira (elige la vista del sprite)
        self.andando = False

    def say(self, text, kind="normal", dur=2.2):
        self.speech = (text, kind)
        self.speech_t = dur

    def tick_speech(self, dt):
        if self.speech_t > 0:
            self.speech_t -= dt
            if self.speech_t <= 0:
                self.speech = None

    @property
    def frame(self):
        return int(self.anim_t * 6) % 2

    @property
    def paso(self):
        """0 quieto; 1..8 el cuadro del ciclo de caminar (las hojas de 3 cuadros lo traducen solas)."""
        return 1 + int(self.anim_t * 16) % 8 if self.andando else 0


# ----------------------------------------------------------------------------
class Player(Entity):
    radius = S.PLAYER_RADIUS
    height = 56

    def __init__(self, x, y):
        super().__init__(x, y)
        self.hp = S.PLAYER_MAX_HP
        self.max_hp = S.PLAYER_MAX_HP
        self.ammo = S.PLAYER_START_AMMO
        self.facing = (0.0, 1.0)
        self.moving = False
        self.rumbo = (0.0, 0.0)        # hacia dónde se mueve de verdad (en primera persona no es facing)
        self.boost_t = 0.0
        self.shoot_cd = 0.0
        self.hurt_t = 0.0
        self.sources = set()
        self.wave_charges = 0
        self.riding = None
        self.lento = 1.0
        self.dorado = self.dorado_max = 0.0   # Hey Fit dorado activo (segundos): tiro rápido
        self.perdida = 0             # vida máxima sacrificada (se ve gris en la barra)
        self.sacrificio_t = 0.0      # animación del sacrificio
        self.esquive, self.esquive_cd, self.invul = 0.0, 0.0, 0.0
        self.caido, self.pj, self.nombre = 0.0, "chais", "CHAIS"     # cooperativo: rendido hasta que lo despierten
        self.capi = self.capi_barra = self.capi_cd = 0.0             # SUSTI: modo capibara de Crackpi
        self.capi_trans = self.capi_salto = self.capi_aplasta = 0.0
        self.esquive_dir, self.estela, self.esquive_listo = (0.0, 1.0), [], 0.0
        self.pose, self.alfa = None, 255     # cinemáticas: salto/giro/estirón y transparencia
        self.bebe = None                     # avance (0..1) mientras toma un Hey Fit
        self.patada = None                   # Edy: tiempo desde que le pegó al balón

    def update(self, dt, move, world):
        self.tick_speech(dt)
        if self.patada is not None:
            self.patada = self.patada + dt if self.patada + dt < PATADA else None
        self.shoot_cd = max(0.0, self.shoot_cd - dt)
        self.hurt_t = max(0.0, self.hurt_t - dt)
        self.boost_t = max(0.0, self.boost_t - dt)
        self.dorado = max(0.0, self.dorado - dt)
        self.sacrificio_t = max(0.0, self.sacrificio_t - dt)
        if self.esquive_cd > 0 and self.esquive_cd - dt <= 0:
            self.esquive_listo = 0.35
        self.esquive_cd = max(0.0, self.esquive_cd - dt)
        self.esquive_listo = max(0.0, getattr(self, "esquive_listo", 0.0) - dt)
        self.invul = max(0.0, self.invul - dt)
        if self.esquive > 0 and not self.riding:
            self.esquive -= dt
            self.estela = (self.estela + [(self.x, self.y)])[-4:]
            ex, ey = self.esquive_dir
            v = S.PLAYER_SPEED * S.ESQUIVE_VEL * self.lento
            self.x, self.y = world.move(self.x, self.y, ex * v * dt, ey * v * dt, self.radius)
            self.moving = self.andando = True
            self.anim_t += dt * 2
            return
        if self.estela:
            self.estela = self.estela[1:]
        if self.riding:
            self.x, self.y = self.riding.x, self.riding.y
            self.moving = self.andando = False
            self.rumbo = (0.0, 0.0)
            return
        mx, my = move
        self.moving = self.andando = bool(mx or my)
        self.rumbo = (0.0, 0.0)
        if self.moving:
            n = math.hypot(mx, my)
            mx, my = mx / n, my / n
            self.facing = self.mira = self.rumbo = (mx, my)
            mult = S.DORADO_VEL if self.dorado > 0 else (S.HEYFIT_BOOST_MULT if self.boost_t > 0 else 1.0)
            speed = S.PLAYER_SPEED * mult * self.lento
            self.x, self.y = world.move(self.x, self.y, mx * speed * dt, my * speed * dt, self.radius)
            self.anim_t += dt * (1.6 if mult > 1 else 1.0)

    def esquivar(self):
        if self.riding or self.esquive_cd > 0 or self.esquive > 0:
            return False
        rx, ry = self.rumbo
        self.esquive_dir = (rx, ry) if (rx or ry) else (-self.facing[0], -self.facing[1])
        self.esquive, self.esquive_cd, self.invul = S.ESQUIVE_DUR, S.ESQUIVE_CD, S.ESQUIVE_INVUL
        return True

    def damage(self, amount):
        if self.riding or self.invul > 0 or self.caido > 0 or self.capi > 0:
            return
        self.hp = max(0.0, self.hp - amount)
        self.hurt_t = S.HURT_DUR

    def heal(self, amount):
        self.hp = min(self.max_hp, self.hp + amount)


# ----------------------------------------------------------------------------
class Student(Entity):
    radius = 10
    height = 52

    def __init__(self, x, y, variant, rnd):
        super().__init__(x, y)
        self.variant = variant
        self.state = NEUTRAL
        self.immune = 0.0
        self.huddle = 0.0
        self.rnd = rnd
        self.target = (x, y)
        self.wait = rnd.uniform(0, 2)
        self.seek = None
        self.speed = S.STUDENT_SPEED * rnd.uniform(0.8, 1.2)
        self.chat_t = rnd.uniform(2, 6)
        self.atasco = 0.0
        self.sin_buscar = 0.0
        self.oyente = None       # (x, y) de quien está escuchando (Darcy contando las fuentes)

    def _nuevo_destino(self, world):
        """Destino al azar que no quede dentro de un edificio ni detrás de una pared."""
        for _ in range(8):
            ang = self.rnd.uniform(0, math.tau)
            r = self.rnd.uniform(60, 260)
            tx, ty = self.x + math.cos(ang) * r, self.y + math.sin(ang) * r
            if not any(world.blocked(self.x + (tx - self.x) * k / 4, self.y + (ty - self.y) * k / 4, self.radius)
                       for k in range(1, 5)):
                self.target = (tx, ty)
                return
        self.target = (self.x, self.y)

    def _choco(self, world):
        """Se dio contra una pared: se da la vuelta, espera un rato y busca otro camino."""
        self.mira = (-self.mira[0], -self.mira[1])
        self.atasco = 0.0
        self.wait = self.rnd.uniform(0.4, 1.4)
        self._nuevo_destino(world)
        if self.state == BELIEVER:
            self.sin_buscar = 3.0

    def believe(self):
        if self.state == BELIEVER or self.immune > 0:
            return False
        self.state = BELIEVER
        self.huddle = 0.0
        self.say(self.rnd.choice(C.RUMOR_LINES), "rumor", 2.0)
        return True

    def cure(self):
        self.state = CURED
        self.immune = S.IMMUNE_TIME
        self.huddle = 0.0
        self.say(self.rnd.choice(C.CURED_LINES), "curado", 2.2)

    def update(self, dt, world):
        self.tick_speech(dt)
        self.andando = False
        if self.immune > 0:
            self.immune -= dt
            if self.immune <= 0 and self.state == CURED:
                self.state = NEUTRAL
        if self.oyente:
            dx, dy = self.oyente[0] - self.x, self.oyente[1] - self.y
            d = math.hypot(dx, dy) or 1
            self.mira = (dx / d, dy / d)
            return
        if self.state == BELIEVER:
            self.chat_t -= dt
            if self.chat_t <= 0:
                self.chat_t = self.rnd.uniform(3, 7)
                self.say(self.rnd.choice(C.RUMOR_LINES), "rumor", 1.8)
        self.sin_buscar = max(0.0, self.sin_buscar - dt)
        # creyentes buscan a otros creyentes para contarse el chisme
        if self.state == BELIEVER and self.seek is not None and self.sin_buscar <= 0:
            tx, ty = self.seek.x, self.seek.y
            speed = self.speed * 1.35
            if math.hypot(tx - self.x, ty - self.y) < 22:
                return
        else:
            if self.wait > 0:
                self.wait -= dt
                return
            tx, ty = self.target
            speed = self.speed
            if math.hypot(tx - self.x, ty - self.y) < 8:
                self.wait = self.rnd.uniform(0.5, 3.0)
                self._nuevo_destino(world)
                return
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy) or 1
        paso = speed * dt
        nx, ny = world.move(self.x, self.y, dx / d * paso, dy / d * paso, self.radius)
        self.mira = (dx / d, dy / d)
        if math.hypot(nx - self.x, ny - self.y) < paso * 0.35:
            self.atasco += dt
            if (nx, ny) == (self.x, self.y) or self.atasco > 0.6:
                self._choco(world)
                return
        else:
            self.atasco = 0.0
        self.andando = True
        self.x, self.y = nx, ny
        self.anim_t += dt


# ----------------------------------------------------------------------------
GALOPE = 7.0                     # cuadros por segundo del galope de la embestida


def galope(t):
    """(avance dentro del cuadro, ¿va por el aire?): el cuadro estirado es el salto, el recogido el apoyo."""
    p = t * GALOPE
    return p % 1.0, int(p) % 2 == 0


class Monster(Entity):
    """Grupo de creyentes fusionados. Camina hacia el Rectorado."""

    def __init__(self, x, y, members, tiger=False, guard=None, tipo="audio", mediano=None):
        super().__init__(x, y)
        self.tiger = tiger
        self.mediano = mediano   # Tigre mediano: nombre de su único ataque
        self.tipo = "tigre" if tiger else tipo
        self.pulso = S.ALTAVOZ_CADA
        self.aviso = False
        self.guard = guard       # si tiene un punto de guardia, no camina al rector
        self.members = members
        self.max_hp = S.TIGER_HP if tiger else members * S.MONSTER_HP_PER_MEMBER
        self.hp = self.max_hp
        self.route_i = nearest_route_index(x, y)
        self.stun = 0.0
        self.flash = 0.0
        self.taunt_t = random.uniform(0.5, 2.0)
        self.reached = False
        self.toco = False        # ya golpeó la puerta del rector mientras atendía a Chais
        self.chasing = False
        self.warned = False
        self.ignore_t = 0.0      # tiempo sin perseguir (si se atascó en una pared)
        self.stuck_t = 0.0
        self.salto = None        # Tigre: {fase: aviso|salto, t, ...}
        self.salto_cd = 0.0
        self.rugido = False
        self.ataque = None       # Tigre: {tipo: zarpazo|embestida|rugido, fase, t, ...}
        self.pausa = 1.0
        self.cds = {}
        self.golpes = []         # lo que play resuelve contra Chais: (tipo, dato)
        self.dividido = bool(mediano)
        self.dividir = False
        self.grupo = None        # medianos: datos compartidos para volver a juntarse
        self.reunion = None
        self.caza = False        # modo SUSTI: siempre va por Chais, no al Rectorado
        self.mordida_cd, self.muerde = 0.0, 0.0
        self.piso, self.rendido = None, False          # batalla final: no baja de piso, queda de rodillas
        self.escala, self.furia, self.viral_final = 1.0, False, False
        self.dolor = self.respingo = self.blanco = 0.0     # Tigre: cara de dolor, sacudón y cuadro blanco al golpe
        self.golpe_dir, self._ux, self._uy = None, x, y
        self.garra = False                   # decisiones del final: alza la garra antes del zarpazo
        self.espera = 0.0                    # quieto un momento (al empezar o al aterrizar) sin verse mareado
        self.alza = False                    # decisiones del final: se alza antes de tirarse encima
        self.suave = None                    # forma (ancho, alto, elevación) suavizada para dibujar
        self.brillo, self.tinte_brillo = 0.0, (255, 220, 120)     # resplandor parejo (0..1) en las cinemáticas
        self.manotazo = 0.0                  # final verdadero: se saca a alguien de encima de un zarpazo
        self.mini = False        # batalla final: minitigre (todo el arsenal, menos vida y daño)

    HOJAS = {"tigre": "tiger", "captura": "captura", "voz": "nota_voz"}
    barra = True

    @property
    def hoja(self):
        return self.HOJAS.get(self.tipo, "monster")

    @property
    def etiqueta(self):
        if self.mediano:
            return self.mediano.upper()
        if self.mini:
            return getattr(self, "apodo", "MINI TIGRE")
        return "EL TIGRE" if self.tiger else f"x{self.members}"

    @property
    def color_barra(self):
        return S.NARANJA if self.tiger else S.CHAT

    @property
    def valor(self):
        """Personas que vuelven a la verdad al desmentirlo (puntaje del modo SUSTI)."""
        return (6 if self.mediano or self.mini else 20) if self.tiger else self.members

    @property
    def radius(self):
        if self.tiger:
            return 32 if self.mediano or self.mini else 46
        return 16 + 3 * self.members

    @property
    def height(self):
        if self.tiger:
            return 86 if self.mediano or self.mini else 120
        return 44 + 7 * self.members

    @property
    def speed(self):
        if self.tiger:
            return S.TIGER_SPEED * (1.5 if self.mediano else 1.25 if self.mini else 1.0) * (1.3 if self.furia else 1.0)
        return S.MONSTER_SPEED * (1.0 + 0.04 * (6 - min(6, self.members)))

    CUERPO_TIGRE = (36, 38)        # medio largo del lomo y grosor: el cuerpo es una cápsula, no un círculo
    CUERPO_MEDIANO = (25, 27)

    @property
    def cuerpo(self):
        return self.CUERPO_MEDIANO if self.mediano or self.mini else self.CUERPO_TIGRE

    @property
    def avisando(self):
        a = self.salto or self.ataque
        return bool(a) and a["fase"] == "aviso"

    def cabeza(self, extra=10):
        L = self.cuerpo[0] + extra
        return self.x + self.mira[0] * L, self.y + self.mira[1] * L

    def contacto(self, x, y):
        """(distancia al cuerpo, punto más cercano del eje). El Tigre es alargado en la dirección en que camina."""
        if not self.tiger:
            return math.hypot(x - self.x, y - self.y), (self.x, self.y)
        L = self.cuerpo[0]
        ax, ay = self.mira
        t = max(-L, min(L, (x - self.x) * ax + (y - self.y) * ay))
        cx, cy = self.x + ax * t, self.y + ay * t
        return math.hypot(x - cx, y - cy), (cx, cy)

    def alcance(self, r):
        return (self.cuerpo[1] if self.tiger else self.radius) + r

    @property
    def forma(self):
        """(ancho, alto, elevación) del sprite: se agacha antes de saltar, se estira en el aire y amortigua al caer."""
        if self.rendido:                     # la hoja ya lo muestra sentado
            return 1.02, 0.97, 0.0
        a = self.ataque
        if a:
            return self._forma_ataque(a)
        s = self.salto
        if s is None:
            k = max(0.0, (self.salto_cd - (S.TIGRE_SALTO_CD - 0.18)) / 0.18)
            return 1 + 0.06 * k, 1 - 0.08 * k, 0.0
        if s["fase"] == "aviso":                     # se alza, más grande, antes de saltar
            k = math.sin(min(1.0, s["t"] / S.TIGRE_SALTO_AVISO) * math.pi / 2)
            return 1 + 0.05 * k, 1 + 0.1 * k, 4 * k
        p = min(1.0, s["t"] / S.TIGRE_SALTO_DUR)
        e, c = math.sin(math.pi * p), max(0.0, 1 - p * 5)
        return 1 + 0.08 * c - 0.05 * e * (1 - c), 1 - 0.12 * c + 0.06 * e * (1 - c), 16 * e

    def _forma_ataque(self, a):
        f, t = a["fase"], a["t"]
        if a["tipo"] == "zarpazo":
            if f == "aviso":
                k = min(1.0, t / S.ZARPAZO_AVISO)
                return 1 - 0.06 * k, 1 + 0.09 * k, 0.0
            k = max(0.0, 1 - t / 0.3)
            return 1 + 0.14 * k, 1 - 0.08 * k, 0.0
        if a["tipo"] == "embestida":
            if f == "aviso":                         # se agacha de a poco, tenso, tomando impulso
                k = min(1.0, t / S.EMBESTIDA_AVISO)
                k = k * k * (3 - 2 * k)
                return 1 + 0.1 * k, 1 - 0.15 * k, 0.0
            if f == "carga":                         # galope: en el cuadro estirado va por el aire
                u, aire = galope(t)
                if aire:
                    return 1.05, 0.96, 12 * math.sin(math.pi * u)
                return 1.1 - 0.06 * math.sin(math.pi * u), 0.9 + 0.06 * math.sin(math.pi * u), 0.0
            k = max(0.0, 1 - t / 0.4)                # frena derrapando
            return 1 + 0.12 * k, 1 - 0.1 * k, 0.0
        if f == "aviso":
            k = min(1.0, t / S.RUGIDO_AVISO)
            return 1 - 0.05 * k, 1 + 0.16 * k, 6 * k
        k = max(0.0, 1 - t / 0.5)
        return 1 + 0.1 * k + 0.03 * math.sin(t * 40), 1 + 0.06 * k, 0.0

    def _despejado(self, world, x, y):
        d = math.hypot(x - self.x, y - self.y)
        n = max(1, int(d // 24))
        return not any(world.blocked(self.x + (x - self.x) * i / n, self.y + (y - self.y) * i / n, 10)
                       for i in range(1, n))

    def carril(self, world):
        """Hasta dónde llegaría la embestida en la dirección en que mira (se corta en la primera pared)."""
        largo = 0
        while largo < S.EMBESTIDA_VEL * S.EMBESTIDA_DUR:
            nx, ny = self.x + self.mira[0] * (largo + 20), self.y + self.mira[1] * (largo + 20)
            if world.blocked(nx, ny, 10):
                break
            largo += 20
        return largo

    def _atacar(self, dt, world, player):
        """Zarpazo, embestida o rugido. Todos avisan antes para que se puedan esquivar."""
        for k in self.cds:
            self.cds[k] = max(0.0, self.cds[k] - dt)
        self.pausa = max(0.0, self.pausa - dt)
        a = self.ataque
        if a is None:
            tipo = self._elegir(world, player)
            if not tipo:
                return False
            self.ataque = {"tipo": tipo, "fase": "aviso", "t": 0.0}
            if tipo == "embestida":
                self.say("¡REENVIADO MUCHAS VECES!", "tigre", 1.2)
            return True
        a["t"] += dt
        {"zarpazo": self._zarpazo, "embestida": self._embestida, "rugido": self._rugido}[a["tipo"]](a, dt, world,
                                                                                                    player)
        return True

    def _elegir(self, world, player):
        if self.pausa > 0 or self.salto or player.riding or player.hp <= 0:
            return None
        listos = [k for k in ((self.mediano,) if self.mediano else S.TIGRE_ATAQUES) if self.cds.get(k, 0) <= 0]
        d = math.hypot(player.x - self.x, player.y - self.y)
        if "zarpazo" in listos and d < self.cuerpo[0] + S.ZARPAZO_ALCANCE + player.radius + 16:
            return "zarpazo"
        if "rugido" in listos and d < S.RUGIDO_RADIO * (0.95 if self.mediano else 0.7):
            return "rugido"
        cerca, lejos = (60, 540) if self.mediano else (90, 500) if self.mini else (150, 470)
        if "embestida" in listos and cerca < d < lejos and self._despejado(world, player.x, player.y):
            return "embestida"
        return None

    def _fin(self, a, cd):
        furia = (S.FURIA_CD, S.FURIA_PAUSA) if self.furia else (1.0, 1.0)      # enfurecido: ataca más seguido
        self.cds[a["tipo"]] = S.MEDIANO_CD[a["tipo"]] if self.mediano else cd * (1.4 if self.mini else 1.0) * furia[0]
        self.pausa = S.MEDIANO_PAUSA if self.mediano else S.TIGRE_PAUSA * (1.3 if self.mini else 1.0) * furia[1]
        self.ataque = None

    def _zarpazo(self, a, dt, world, player):
        if a["fase"] == "aviso":
            self._girar(player.x - self.x, player.y - self.y, min(1.0, dt * 8))
            if a["t"] >= S.ZARPAZO_AVISO:
                a["fase"], a["t"] = "golpe", 0.0
                hx, hy = self.cabeza()
                if math.hypot(player.x - hx, player.y - hy) < S.ZARPAZO_ALCANCE + player.radius:
                    self.golpes.append(("zarpazo", self.mira))
        elif a["t"] >= 0.3:
            self._fin(a, S.ZARPAZO_CD)

    def _embestida(self, a, dt, world, player):
        if a["fase"] == "aviso":
            if a["t"] < S.EMBESTIDA_AVISO * 0.7:
                self._girar(player.x - self.x, player.y - self.y, min(1.0, dt * 10))
            if a["t"] >= S.EMBESTIDA_AVISO:
                a.update(fase="carga", t=0.0, u=self.mira, pego=False)
        elif a["fase"] == "carga":
            ux, uy = a["u"]
            paso = S.EMBESTIDA_VEL * dt
            ox, oy = self.x, self.y
            self.x, self.y = world.move(self.x, self.y, ux * paso, uy * paso, 10)
            self.anim_t += dt * 3
            if not a["pego"] and self.contacto(player.x, player.y)[0] < self.alcance(player.radius) + 6:
                a["pego"] = True
                self.golpes.append(("embestida", a["u"]))
            if math.hypot(self.x - ox, self.y - oy) < paso * 0.5:      # de frente contra una pared
                self.golpes.append(("choque", self.cabeza(0)))
                self.say("¡PUM!", "tigre", 1.0)
                self._fin(a, S.EMBESTIDA_CD)
                self.stun = S.EMBESTIDA_ATONTA
            elif a["t"] >= S.EMBESTIDA_DUR:
                a["fase"], a["t"] = "frena", 0.0
        elif a["t"] >= 0.4:
            self._fin(a, S.EMBESTIDA_CD)

    def _rugido(self, a, dt, world, player):
        if a["fase"] == "aviso":
            if a["t"] >= S.RUGIDO_AVISO:
                a["fase"], a["t"] = "ruge", 0.0
                self.rugido = True
                self.golpes.append(("rugido", (self.x, self.y)))
                self.say("¡¡AUDIO DE 8 MINUTOS!!", "tigre", 1.2)
        elif a["t"] >= 0.6:
            self._fin(a, S.RUGIDO_CD)

    def _ir(self, dt, world, tx, ty, k=1.0):
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d < 4:
            return
        step = min(d, self.speed * k * dt)
        self.x, self.y = world.move(self.x, self.y, dx / d * step, dy / d * step, 10)
        self._girar(dx, dy, min(1.0, dt * 6))
        self.anim_t += dt
        self.andando = True

    def _girar(self, dx, dy, k):
        d = math.hypot(dx, dy)
        if d < 1e-6:
            return
        mx, my = self.mira[0] + (dx / d - self.mira[0]) * k, self.mira[1] + (dy / d - self.mira[1]) * k
        n = math.hypot(mx, my) or 1
        self.mira = (mx / n, my / n)

    def _saltar(self, dt, world, player):
        """Si Chais intenta rodear al Tigre, este se agacha, ruge y salta a cortarle el paso.
        El salto acelera y frena suave (curva coseno). Devuelve True mientras dure."""
        self.salto_cd = max(0.0, self.salto_cd - dt)
        s = self.salto
        if s is None:
            if self.salto_cd > 0 or player.riding or player.hp <= 0 or not player.moving:
                return False
            dx, dy = player.x - self.x, player.y - self.y
            d = math.hypot(dx, dy)
            if not self.alcance(player.radius) < d < S.TIGRE_SALTO_RANGO:
                return False
            fx, fy = player.rumbo
            if abs(dx / d * fy - dy / d * fx) < 0.55:      # sólo si se mueve de costado: lo está rodeando
                return False
            self.salto = {"fase": "aviso", "t": 0.0}
            self.rugido = True
            self.say("¡GRRR!", "tigre", 0.9)
            return True
        s["t"] += dt
        if s["fase"] == "aviso":
            self._girar(player.x - self.x, player.y - self.y, min(1.0, dt * 10))
            if s["t"] >= S.TIGRE_SALTO_AVISO:
                tx, ty = player.x + player.rumbo[0] * 70, player.y + player.rumbo[1] * 70
                dx, dy = tx - self.x, ty - self.y
                d = math.hypot(dx, dy) or 1
                self.salto = {"fase": "salto", "t": 0.0, "u": (dx / d, dy / d), "largo": min(d, S.TIGRE_SALTO_LARGO)}
            return True
        T = S.TIGRE_SALTO_DUR
        t0, t1 = min(T, s["t"] - dt), min(T, s["t"])
        avance = s["largo"] * (math.cos(math.pi * t0 / T) - math.cos(math.pi * t1 / T)) / 2
        self._girar(*s["u"], min(1.0, dt * 14))
        self.x, self.y = world.move(self.x, self.y, s["u"][0] * avance, s["u"][1] * avance, 10)
        self.anim_t += dt * 2
        if s["t"] >= T:
            self.salto, self.salto_cd = None, S.TIGRE_SALTO_CD
        return True

    def grow(self):
        if not self.tiger and self.members < S.MONSTER_MAX_MEMBERS:
            self.members += 1
            self.max_hp += S.MONSTER_HP_PER_MEMBER
            self.hp += S.MONSTER_HP_PER_MEMBER

    @property
    def frame(self):
        if self.tiger:
            return int(self.anim_t * 10) % 4 if self.andando else 0
        return int(self.anim_t * 6) % 2

    def reaccion(self, dt):
        self.dolor = max(0.0, self.dolor - dt)
        self.respingo = max(0.0, self.respingo - dt)
        self.blanco = max(0.0, self.blanco - dt)

    def hit(self, dmg, stun=0.0):
        self.hp -= dmg
        self.flash = 0.15
        self.stun = max(self.stun, stun)
        if self.tiger and dmg > 0:
            self.respingo = max(self.respingo, 0.2)
            if dmg >= 60 or stun >= 1.0:
                self.dolor = max(self.dolor, 0.45)
        if self.piso is not None and self.hp <= self.piso:
            self.hp, self.rendido = self.piso, True
            return
        if self.hp <= 0:
            self.alive = False
        elif self.tiger and not self.dividido and S.TIGRE_SE_DIVIDE and self.hp <= self.max_hp / 2:
            self.dividido = self.dividir = True

    def update(self, dt, world, player):
        self.tick_speech(dt)
        self.flash = max(0.0, self.flash - dt)
        self.anim_t += dt * 0.7
        if self.tiger:
            if math.hypot(self.x - self._ux, self.y - self._uy) > 0.4:      # camina; si se traba un instante, no
                self.andando, self._quieto = True, 0.0                     # alterna cuadros (se veía parpadear)
            else:
                self._quieto = getattr(self, "_quieto", 0.0) + dt
                self.andando = self.andando and self._quieto < 0.15
            self._ux, self._uy = self.x, self.y
            self.reaccion(dt)
            a = self.suave or self.forma                                   # la forma cambia suave, sin saltos
            f, k = self.forma, min(1.0, dt * 14)
            self.suave = (a[0] + (f[0] - a[0]) * k, a[1] + (f[1] - a[1]) * k, f[2])
        self.taunt_t -= dt
        if self.taunt_t <= 0 and not self.mediano:
            self.taunt_t = random.uniform(2.0, 4.0)
            lines = {"tigre": C.TIGER_TAUNTS, "captura": C.CAPTURA_TAUNTS,
                     "voz": C.VOZ_TAUNTS}.get(self.tipo, C.MONSTER_TAUNTS)
            self.say(random.choice(lines), "tigre" if self.tiger else "monstruo", 1.8)
        if self.espera > 0:
            self.espera -= dt
            self.salto = self.ataque = None
            return
        if self.stun > 0:
            self.stun -= dt
            self.salto = self.ataque = None
            return
        if self.reunion:
            self._ir(dt, world, *self.reunion, 1.8)
            return
        if self.tiger and (self._atacar(dt, world, player) or (not self.mediano and self._saltar(dt, world, player))):
            return
        pd = math.hypot(player.x - self.x, player.y - self.y)
        chase_range = S.MONSTER_CHASE_RANGE * (1.3 if self.tiger else 1.0)
        self.ignore_t = max(0.0, self.ignore_t - dt)
        if (pd < chase_range or self.caza) and not player.riding and player.hp > 0 and self.ignore_t <= 0:
            tx, ty = player.x, player.y
            if world.flujo and pd > 70:
                tx, ty = world.flujo.siguiente(self.x, self.y, tx, ty)
            self.chasing = True
        else:
            if self.chasing:
                self.route_i = nearest_route_index(self.x, self.y)
                self.chasing = False
            tx, ty = self.guard or ROUTE[min(self.route_i, len(ROUTE) - 1)]
            if self.guard and math.hypot(tx - self.x, ty - self.y) < 20:
                return
            if math.hypot(tx - self.x, ty - self.y) < 20:
                if self.route_i >= len(ROUTE) - 1:
                    if self.caza:
                        self.ignore_t = 0.0
                        return
                    self.reached = True
                    return
                self.route_i += 1
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy) or 1
        step = self.speed * dt
        ox, oy = self.x, self.y
        self.x, self.y = world.move(self.x, self.y, dx / d * step, dy / d * step, 10)
        self.flip = dx < 0
        if d > 4:                                  # gira de a pocos para que no tiemble
            self._girar(dx, dy, min(1.0, dt * 6))
        self.andando = True
        if self.chasing and math.hypot(self.x - ox, self.y - oy) < step * 0.3:
            self.stuck_t += dt
            if self.stuck_t > 1.2:
                self.ignore_t, self.stuck_t = 4.0, 0.0
        else:
            self.stuck_t = 0.0


class Embestidora(Monster):
    """Captura de pantalla: parpadea, marca su carril y se lanza. Si no te alcanza, queda aturdida."""

    def __init__(self, x, y, members):
        super().__init__(x, y, members, tipo="captura")
        self.embiste_t = random.uniform(1.5, 3.0)

    @property
    def parpadeo(self):
        return bool(self.ataque and self.ataque["fase"] == "aviso")

    def update(self, dt, world, player):
        a = self.ataque
        if not a:
            if self.stun <= 0 and self.espera <= 0 and not self.reunion and player.hp > 0:
                self.embiste_t -= dt
                dx, dy = player.x - self.x, player.y - self.y
                d = math.hypot(dx, dy) or 1
                if self.embiste_t <= 0 and 110 < d < 330 and not player.riding:
                    self.ataque = {"tipo": "embiste", "fase": "aviso", "t": 0.0, "u": (dx / d, dy / d)}
                    return
            super().update(dt, world, player)
            return
        self.tick_speech(dt)
        self.flash = max(0.0, self.flash - dt)
        self.anim_t += dt * 2
        a["t"] += dt
        if a["fase"] == "aviso":
            if a["t"] < S.EMBISTE_AVISO * 0.6:
                dx, dy = player.x - self.x, player.y - self.y
                d = math.hypot(dx, dy) or 1
                a["u"] = (dx / d, dy / d)
            self._girar(*a["u"], min(1.0, dt * 10))
            if a["t"] >= S.EMBISTE_AVISO:
                a["fase"], a["t"] = "corre", 0.0
            return
        ux, uy = a["u"]
        paso = S.EMBISTE_VEL * dt
        nx, ny = world.move(self.x, self.y, ux * paso, uy * paso, 10)
        choco = math.hypot(nx - self.x, ny - self.y) < paso * 0.5
        self.x, self.y, self.andando = nx, ny, True
        if not a.get("pego") and math.hypot(player.x - self.x, player.y - self.y) < self.radius + player.radius + 4:
            a["pego"] = True
            self.golpes.append(("embiste", a["u"]))
        if choco or a["t"] >= S.EMBISTE_DUR:
            self.ataque, self.embiste_t = None, S.EMBISTE_CD
            if not a.get("pego"):
                self.stun = S.EMBISTE_ATURDE * (1.4 if choco else 1.0)

    def dibujar_aviso(self, play, surf):
        a = self.ataque
        if a["fase"] != "aviso":
            return
        ux, uy = a["u"]
        px, py = -uy * self.radius, ux * self.radius
        largo = S.EMBISTE_VEL * S.EMBISTE_DUR
        x1, y1 = self.x + ux * largo, self.y + uy * largo
        sp = play.cam.poly([(self.x + px, self.y + py, 1), (x1 + px, y1 + py, 1),
                            (x1 - px, y1 - py, 1), (self.x - px, self.y - py, 1)])
        if len(sp) > 2:
            col = (255, 60, 40) if int(a["t"] * 12) % 2 else (255, 170, 60)
            pygame.draw.polygon(surf, col, sp, 3)


# ----------------------------------------------------------------------------
class Plancha(Entity):
    """Proyectil: hoja de examen pasado."""

    def __init__(self, x, y, dx, dy):
        super().__init__(x, y)
        self.vx, self.vy = dx * S.PLANCHA_SPEED, dy * S.PLANCHA_SPEED
        self.travel = 0.0
        self.spin = 0.0

    def update(self, dt, world):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.travel += S.PLANCHA_SPEED * dt
        self.spin += dt * 900
        choca = getattr(world, "bloquea_plancha", world.blocked)
        if self.travel > S.PLANCHA_RANGE or choca(self.x, self.y, 2):
            self.alive = False


class Pickup(Entity):
    def __init__(self, kind, x, y, respawn=True):
        super().__init__(x, y)
        self.kind = kind
        self.active = True
        self.respawn = respawn
        self.timer = 0.0

    def take(self):
        self.active = False
        self.timer = S.PICKUP_RESPAWN
        if not self.respawn:
            self.alive = False

    def update(self, dt):
        self.anim_t += dt
        if not self.active and self.respawn:
            self.timer -= dt
            if self.timer <= 0:
                self.active = True


# ----------------------------------------------------------------------------
class Manchas(Entity):
    radius = 8
    height = 22

    def __init__(self, x, y):
        super().__init__(x, y)
        self.following = False
        self.bark_cd = 0.0
        self.woof_t = 2.0

    def update(self, dt, world, player):
        self.tick_speech(dt)
        self.bark_cd = max(0.0, self.bark_cd - dt)
        self.andando = False
        if not self.following:
            self.woof_t -= dt
            self.anim_t += dt * 0.5
            if self.woof_t <= 0:
                self.woof_t = random.uniform(3, 5)
                self.say("¡Guau!", "normal", 1.2)
            return
        tx = player.x - player.facing[0] * 40 - 18
        ty = player.y - player.facing[1] * 40 + 10
        d = math.hypot(tx - self.x, ty - self.y)
        if d > 300:
            self.x, self.y = tx, ty   # se teletransporta si se quedó muy atrás
        elif d > 12:
            sp = min(320, d * 4)
            self.mira = ((tx - self.x) / d, (ty - self.y) / d)
            self.x += self.mira[0] * sp * dt
            self.y += self.mira[1] * sp * dt
            self.andando = True
            self.anim_t += dt * min(2.0, sp / 120)
        else:
            self.mira = player.facing


# ----------------------------------------------------------------------------
def _route_dist_of(point):
    best, best_d, acc = 1e18, 0.0, 0.0
    for i in range(len(ROUTE) - 1):
        a, b = ROUTE[i], ROUTE[i + 1]
        abx, aby = b[0] - a[0], b[1] - a[1]
        seg = math.hypot(abx, aby)
        t = max(0, min(1, ((point[0] - a[0]) * abx + (point[1] - a[1]) * aby) / (seg * seg)))
        px, py = a[0] + abx * t, a[1] + aby * t
        d = math.hypot(px - point[0], py - point[1])
        if d < best:
            best, best_d = d, acc + seg * t
        acc += seg
    return best_d


class Burrita(Entity):
    """El bus de la UNI: recorre la ruta de ida y vuelta y para en paraderos."""

    length, width, h = 130, 36, 44

    def __init__(self):
        self.stops = sorted(_route_dist_of(p) for p in BUS_STOP_POINTS)
        self.total = route_length()
        self.d = self.stops[0]
        (x, y), self.ang = point_on_route(self.d)
        super().__init__(x, y)
        self.dir = 1
        self.stop_i = 0
        self.wait = S.BUS_STOP_TIME

    @property
    def stopped(self):
        return self.wait > 0

    def update(self, dt):
        self.tick_speech(dt)
        if self.wait > 0:
            self.wait -= dt
            if self.wait <= 0:
                nxt = self.stop_i + self.dir
                if not 0 <= nxt < len(self.stops):
                    self.dir *= -1
                    nxt = self.stop_i + self.dir
                self.target_i = nxt
            return
        target = self.stops[self.target_i]
        step = S.BUS_SPEED * dt * self.dir
        self.d += step
        if (self.dir > 0 and self.d >= target) or (self.dir < 0 and self.d <= target):
            self.d = target
            self.stop_i = self.target_i
            self.wait = S.BUS_STOP_TIME
        (self.x, self.y), ang = point_on_route(self.d)
        self.ang = ang if self.dir > 0 else ang + math.pi

    def stop_name(self):
        from .world import BUS_STOPS
        return BUS_STOPS.get(self.stop_i, "Paradero")
