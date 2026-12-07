"""Modo SUSTI sin piedad: la amanecida antes del examen.

De noche y sin gente: los monstruos aparecen sin parar y van directo por Chais.
«Meta»: derrotar 150 (300 en cooperativo) y vencer al Tigre. «Infinito»: aguantar todo lo posible.
Minijefes: Cadena Reenviada, Megáfono y Captura Viral.
"""
import math

import pygame

from . import dificultad
from . import settings as S
from . import transiciones as TR
from . import ui
from .avisos import Avisos
from .entities import Monster, Pickup
from .hud import _barra_vida, _insignia_dorada, _planchas
from .play import PlayScene
from .world import POI

NOCHE = (40, 46, 96)
ALBA = (255, 214, 176)
JEFES = {"cadena": "CADENA REENVIADA", "megafono": "MEGÁFONO", "captura": "CAPTURA VIRAL", "tigre": "EL TIGRE"}
SUB_JEFE = {"cadena": "Sólo la cabeza recibe daño.", "megafono": "Acércate entre grito y grito.",
            "captura": "Cada golpe final la parte en dos.", "tigre": "Todo su repertorio."}


class Ausente:
    """Reemplaza a las misiones y al grupo secreto: en el modo SUSTI no hay ayudas."""
    ayudo = completas = False

    def interaccion(self):
        return None

    def absorber(self, n):
        return n

    def update(self, dt):
        pass

    def draw_hud(self, surf):
        pass

    def drawables(self, items, vis=None):
        pass

    def draw_top(self, surf, cam):
        pass


# ---------------------------------------------------------------------- minijefes
class Eslabon(Monster):
    """Globo de la Cadena Reenviada. Sólo la cabeza (el primero vivo) recibe daño."""
    radius, valor, es_jefe = 18, 3, True

    def __init__(self, x, y, cadena, mult=1.0):
        super().__init__(x, y, 3, tipo="eslabon")
        self.cadena = cadena
        self.max_hp = self.hp = S.ESLABON_HP * mult
        self.ondula = 0.0
        cadena.append(self)

    @property
    def cabeza(self):
        return next((e for e in self.cadena if e.alive), None) is self

    @property
    def inmune(self):
        return not self.cabeza

    @property
    def height(self):
        return 58 if self.cabeza else 44

    @property
    def hoja(self):
        return "cadena_cabeza" if self.cabeza else "eslabon"

    @property
    def barra(self):
        return self.cabeza

    etiqueta = "CADENA"
    color_barra = (230, 70, 70)

    def hit(self, dmg, stun=0.0):
        if self.cabeza:
            super().hit(dmg)
        else:
            self.flash = 0.08

    def update(self, dt, world, player):
        self.tick_speech(dt)
        self.flash = max(0.0, self.flash - dt)
        self.anim_t += dt * 0.9
        self.andando = True
        vivos = [e for e in self.cadena if e.alive]
        i = vivos.index(self)
        if i == 0:
            self.ondula += dt
            dx, dy = player.x - self.x, player.y - self.y
            d = math.hypot(dx, dy) or 1
            ux, uy = dx / d, dy / d
            w = math.sin(self.ondula * 2.4) * 0.9
            vx, vy = ux - uy * w, uy + ux * w
            n = math.hypot(vx, vy) or 1
            paso = S.CADENA_VEL * dt
            self.x, self.y = world.move(self.x, self.y, vx / n * paso, vy / n * paso, 10)
            self._girar(vx, vy, min(1.0, dt * 8))
            return
        prev = vivos[i - 1]
        dx, dy = self.x - prev.x, self.y - prev.y
        d = math.hypot(dx, dy)
        if d > 30:
            self.x, self.y = prev.x + dx * 30 / d, prev.y + dy * 30 / d
        self._girar(-dx, -dy, min(1.0, dt * 8))


class Megafono(Monster):
    """Grita en cono: lastima a Chais y hace creer a los estudiantes. Cada tanto llama refuerzos."""
    radius, valor, es_jefe = 30, 12, True
    etiqueta = "MEGÁFONO"
    color_barra = (230, 70, 70)

    def __init__(self, x, y, mult=1.0):
        super().__init__(x, y, 12, tipo="megafono")
        self.max_hp = self.hp = S.MEGAFONO_HP * mult
        self.grito_t, self.llama_t = 2.5, S.MEGAFONO_LLAMA_CADA

    height = 96
    hoja = "megafono"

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
        if a:
            a["t"] += dt
            if a["fase"] == "aviso" and a["t"] >= S.MEGAFONO_AVISO:
                a["fase"], a["t"] = "grita", 0.0
                self.golpes.append(("grito", a["u"]))
            elif a["fase"] == "grita" and a["t"] >= 0.5:
                self.ataque, self.grito_t = None, S.MEGAFONO_GRITO_CADA
            return
        dx, dy = player.x - self.x, player.y - self.y
        d = math.hypot(dx, dy) or 1
        self._girar(dx, dy, min(1.0, dt * 4))
        self.grito_t -= dt
        self.llama_t -= dt
        if self.llama_t <= 0:
            self.llama_t = S.MEGAFONO_LLAMA_CADA
            self.golpes.append(("llamar", None))
            self.say("¡REENVÍEN A TODOS!", "tigre", 1.4)
        if self.grito_t <= 0 and d < S.MEGAFONO_ALCANCE + 60 and not player.riding:
            self.ataque = {"tipo": "grito", "fase": "aviso", "t": 0.0, "u": (dx / d, dy / d)}
            self.say("¡¡ATENCIÓN!!", "tigre", 1.0)
            return
        k = 1 if d > 300 else -1 if d < 180 else 0
        if k:
            paso = self.speed * dt * k
            self.x, self.y = world.move(self.x, self.y, dx / d * paso, dy / d * paso, 10)
            self.andando = True

    def en_cono(self, x, y):
        u = self.ataque["u"] if self.ataque else self.mira
        dx, dy = x - self.x, y - self.y
        d = math.hypot(dx, dy)
        return 0 < d < S.MEGAFONO_ALCANCE and (dx * u[0] + dy * u[1]) / d > math.cos(math.radians(32))

    def dibujar_aviso(self, play, surf):
        a = self.ataque
        ux, uy = a["u"]
        base = math.atan2(uy, ux)
        r = S.MEGAFONO_ALCANCE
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


class CapturaViral(Monster):
    """Al caer se parte en dos copias más chicas (nivel 3 → 2 → 1)."""
    es_jefe = True
    ALTO, RADIO, VEL = {3: 150, 2: 104, 1: 70}, {3: 40, 2: 28, 1: 19}, {3: 38, 2: 56, 1: 80}
    color_barra = (230, 70, 70)

    def __init__(self, x, y, nivel=3, mult=1.0):
        super().__init__(x, y, nivel * 2, tipo="captura")
        self.nivel, self.familia = nivel, [self]
        self.max_hp = self.hp = S.CAPTURA_VIRAL_HP[nivel] * mult

    @property
    def height(self):
        return self.ALTO[self.nivel]

    @property
    def radius(self):
        return self.RADIO[self.nivel]

    @property
    def speed(self):
        return self.VEL[self.nivel]

    @property
    def etiqueta(self):
        return "CAPTURA VIRAL" if self.nivel == 3 else "COPIA"

    @property
    def valor(self):
        return self.nivel * 2


# ---------------------------------------------------------------------- la partida
class SustiScene(PlayScene):
    def __init__(self, app, modo="meta", seed=None, jugadores=1):
        super().__init__(app, seed=seed)
        dificultad.aplicar("susti")
        self.modo, self.jugadores = modo, jugadores
        self.meta = S.SUSTI_META * jugadores
        self.world.noche = True
        self.world.deco = [d for d in self.world.deco if not d[2].startswith("parque_")]
        self.avisos = Avisos(self.fonts)
        self.secreto = self.misiones = Ausente()
        self.students, self.canchas = [], []
        self.manchas.x = self.manchas.y = -9999
        self.pickups = [it for it in self.pickups if it.kind in ("heyfit", "planchas")]
        self.rumor.seed_t, self.rumor.tiger_spawned, self.rumor.aura = 1e9, True, False
        self.player.ammo = S.PLAYER_MAX_AMMO
        self.player.x, self.player.y = self.world.nearest_free(*S.SUSTI_INICIO, 20)
        self.derrotados, self.puntos, self.mult = 0, 0, 1.0
        self.aparece_t, self.primeros, self.desde = 1.0, 4, 0
        self.amanecida, self.amanece, self.luz = 0.0, 0.0, 0.0
        self.jefe = None
        self.cartel = ("¡SOBREVIVE!", "Los audios no paran: los monstruos vienen por ti", (255, 120, 100), 0.0)
        self.aviso_cabeza = 0.0
        if modo == "meta":
            self.pendientes = [(k, round(f * self.meta)) for k, f in S.SUSTI_JEFES_META] + [("tigre", self.meta)]
        else:
            self.pendientes = [("cadena", S.SUSTI_JEFE_CADA)]
        self.lejos_t = 2.0
        self._mascara = pygame.Surface((S.WIDTH, S.HEIGHT))
        self._halo = _halo(440, 320, 225)
        self._ojo = _halo(130, 96, 150)
        self._vineta = _vineta()

    # --- datos -------------------------------------------------------------------
    @property
    def record(self):
        g = self.app.guardado
        return g.record_meta if self.modo == "meta" else g.record_susti

    @property
    def siguiente(self):
        return self.pendientes[0] if self.pendientes else None

    def partes_jefe(self):
        if not self.jefe:
            return []
        if self.jefe == "tigre":
            return [m for m in self.monsters if m.tiger]
        return [m for m in self.monsters if getattr(m, "es_jefe", False)]

    def objective(self):
        p = self.player
        if p.ammo <= 0 and self.amanece <= 0:
            return self.recarga()
        partes = self.partes_jefe()
        if partes:
            m = min(partes, key=lambda m: math.hypot(m.x - p.x, m.y - p.y))
            return f"¡Derrota a {JEFES[self.jefe]}!", (m.x, m.y)
        sig = self.siguiente
        txt = (f"¡Sobrevive! {JEFES[sig[0]]} llega en {max(0, sig[1] - self.derrotados)} derrotados" if sig
               else "¡Sobrevive!")
        if self.monsters:
            m = min(self.monsters, key=lambda m: math.hypot(m.x - p.x, m.y - p.y))
            return txt, (m.x, m.y)
        return txt, (p.x, p.y)

    def find_interaction(self):
        p = self.player
        if not self.dentro and math.hypot(POI["copiadora"][0] - p.x, POI["copiadora"][1] - p.y) < S.INTERACT_RANGE:
            return ("Sacar copias de planchas", "copier")
        return None

    # --- entrada -------------------------------------------------------------------
    def handle_event(self, ev):
        if (ev.type == pygame.KEYDOWN and ev.key == pygame.K_q and not self.paused and not self.ending
                and not self.salida):
            self.amanecer()
            return
        super().handle_event(ev)

    def amanecer(self):
        p = self.player
        if self.amanece > 0:
            return
        if self.amanecida < 1:
            self.toast(f"AMANECIDA al {int(self.amanecida * 100)}%: derrota más monstruos", 2.0, (255, 200, 120),
                       nivel="personal")
            return
        self.amanecida, self.amanece = 0.0, S.AMANECIDA_DUR
        self.cartel = ("¡AMANECIDA!", "Planchas sin límite y disparo rápido", (255, 196, 90), 0.0)
        p.say("¡Café y a darle!", "curado", 1.6)
        self.audio.play("source")

    def shoot(self, target=None):
        p = self.player
        if target is None:
            target = self._adelantar(self.objetivo_auto())
        if self.amanece <= 0:
            return super().shoot(target)
        antes, municion = len(self.planchas), p.ammo
        p.ammo = max(1, p.ammo)
        super().shoot(target)
        p.ammo = municion
        if len(self.planchas) > antes:
            p.shoot_cd = S.SHOOT_COOLDOWN * S.AMANECIDA_CADENCIA
            self.planchas[-1].atraviesa = set()

    def _adelantar(self, m):
        """Apunta a donde estará el monstruo cuando llegue la plancha (todos vienen hacia Chais)."""
        if m is None:
            return None
        p = self.player
        dx, dy = p.x - m.x, p.y - m.y
        d = math.hypot(dx, dy) or 1
        if d < 60 or m.stun > 0 or getattr(m, "ataque", None):
            return m.x, m.y
        t = d / (S.PLANCHA_SPEED + m.speed)
        return m.x + dx / d * m.speed * t, m.y + dy / d * m.speed * t

    def objetivo_auto(self):
        """Igual que siempre, pero nunca apunta a un globo inmune de la Cadena."""
        p = self.player
        mejor, mejor_d = None, S.AUTOAIM_RANGE
        cono = self.fp and not self.dentro
        for e in self.monsters:
            if getattr(e, "inmune", False):
                continue
            d = math.hypot(e.x - p.x, e.y - p.y)
            if cono and (e.x - p.x) * p.facing[0] + (e.y - p.y) * p.facing[1] < 0.85 * d:
                continue
            if d < mejor_d:
                mejor, mejor_d = e, d
        return mejor

    def _auto_fuego(self):
        """Con la AMANECIDA basta mantener ESPACIO o el clic."""
        if self.amanece <= 0 or self.player.shoot_cd > 0:
            return
        if pygame.key.get_pressed()[pygame.K_SPACE]:
            self.shoot()
        elif pygame.mouse.get_pressed()[0] and not self.cam.fp:
            g = self.cam.unproject_ground(*pygame.mouse.get_pos())
            if g:
                self.shoot(target=g)

    # --- lógica ------------------------------------------------------------------
    def update(self, dt):
        self._capturar_mouse()
        s = self.salida
        if s:
            s["t"] += dt
            if s["t"] >= (TR.REBOBINAR + TR.DESTELLO if s["tipo"] == "rebobinar" else TR.IRIS):
                self._terminar_salida()
            return
        if self.paused:
            return
        self.avisos.update(dt)
        self._update_effects(dt)
        if self.cartel:
            self.cartel = self.cartel[:3] + (self.cartel[3] + dt,)
            if self.cartel[3] > 2.4:
                self.cartel = None
        if self.ending:
            self.ending["t"] += dt
            if self.ending["t"] > 3.0:
                self.app.change(SustiFinScene(self.app, self.resultado), TR.Entrada("iris", 0.6))
            self.update_camera(dt)
            return
        self.time += dt
        for k in self.cd:
            self.cd[k] = max(0.0, self.cd[k] - dt)
        self.amanece = max(0.0, self.amanece - dt)
        self.aviso_cabeza = max(0.0, self.aviso_cabeza - dt)
        self.luz += ((1.0 if self.amanece > 0 else 0.0) - self.luz) * min(1.0, dt * 3)
        self._elegir_musica(0.0)
        p = self.player
        mv = self.move_vector()
        fp = self.fp and not self.dentro
        if fp:
            mv = self._mover_fp(dt, mv)
        p.update(dt, mv, self.zona)
        if fp:
            p.facing = (math.sin(self.yaw), -math.cos(self.yaw))
        self.world.update(dt)
        if p.dorado > 0:
            self._toque_dorado()
        for m in self.monsters:
            m.caza = m.warned = True
        self._horda(dt)
        self._update_monsters(dt, p)
        for m in self.monsters:
            if not (m.tiger or getattr(m, "es_jefe", False)):
                m.speech = None
        self._update_planchas(dt)
        self._update_pickups(dt)
        self._auto_fuego()
        self.interact = self.find_interaction()
        if p.hp <= 0:
            self._terminar(False)
        self.update_camera(dt)

    def _elegir_musica(self, frac):
        n = ("dorado" if self.amanece > 0 or self.player.dorado > 0 else
             "susti_jefe" if self.partes_jefe() else "susti")
        self._musica[0] = n
        self.app.musica.poner(n)

    def _ritmo(self):
        """Cada cuánto aparece un monstruo y cuántos puede haber a la vez: sube con el tiempo."""
        k = min(1.0, self.time / S.SUSTI_RAMPA)
        cada = S.SUSTI_CADA[0] + (S.SUSTI_CADA[1] - S.SUSTI_CADA[0]) * k
        tope = int(S.SUSTI_TOPE[0] + (S.SUSTI_TOPE[1] - S.SUSTI_TOPE[0]) * k)
        if self.partes_jefe():
            cada, tope = cada * 1.6, max(5, tope // 2)
        return cada, tope

    def _horda(self, dt):
        if self.jefe and not self.partes_jefe():
            if self.jefe == "tigre" and self.modo == "meta":
                self._terminar(True)
                return
            self._jefe_caido()
        sig = self.siguiente
        if sig and not self.jefe and self.derrotados >= sig[1]:
            self._llega_jefe(self.pendientes.pop(0)[0])
            return
        if self.monsters:
            self._acercar(dt)
        cada, tope = self._ritmo()
        self.aparece_t -= dt
        if self.aparece_t > 0:
            return
        self.aparece_t = 0.25 if self.primeros > 0 else cada
        self.primeros -= 1
        normales = sum(1 for m in self.monsters if not (m.tiger or getattr(m, "es_jefe", False)))
        if normales < tope:
            self._aparecer(("monstruo", self._miembros()))

    def _llega_jefe(self, jefe):
        self.jefe = jefe
        self._aparecer(("jefe", jefe))
        self.cartel = (JEFES[jefe], SUB_JEFE[jefe], (255, 120, 100), 0.0)
        self.audio.play("gong")

    def _jefe_caido(self):
        bono = 500 if self.jefe == "tigre" else 300
        self.puntos += bono
        self.toast(f"¡{JEFES[self.jefe]} cayó! +{bono} puntos", 3, (170, 255, 190))
        if self.modo == "infinito":
            orden = ["cadena", "megafono", "captura", "tigre"]
            nuevo = orden[(orden.index(self.jefe) + 1) % 4]
            if self.jefe == "tigre":
                self.mult += S.SUSTI_SUBE_VIDA
            self.pendientes.append((nuevo, self.derrotados + S.SUSTI_JEFE_CADA))
        self.jefe, self.desde = None, self.derrotados
        for it in self.pickups:
            it.active = True

    def _acercar(self, dt):
        """Los que se quedaron muy lejos (atascados) vuelven a aparecer cerca de Chais."""
        self.lejos_t -= dt
        if self.lejos_t > 0:
            return
        self.lejos_t = 2.0
        p = self.player
        for m in self.monsters:
            d = math.hypot(m.x - p.x, m.y - p.y)
            m.lejos = getattr(m, "lejos", 0.0) + 2.0 if d > 160 else 0.0
            if isinstance(m, Eslabon) and not m.cabeza:
                continue
            if d > 900 or m.lejos > 10:
                x, y = self._punto_lejos(*S.SUSTI_APARECE)
                if isinstance(m, Eslabon):
                    for e in m.cadena:
                        e.x, e.y = x, y
                m.x, m.y, m.lejos = x, y, 0.0
                self.effects.append({"type": "altavoz", "x": x, "y": y, "t": 0.0})

    def _miembros(self):
        t, r = self.time, self.rnd.random()
        tipo = "voz" if t > 90 and r < 0.15 else "captura" if t > 40 and r < 0.4 else "audio"
        return self.rnd.randint(3, min(6, 3 + int(t // 60))), tipo

    def _punto_lejos(self, cerca=420, lejos=700):
        p = self.player
        mejor, medio = None, (cerca + lejos) / 2
        for _ in range(60):
            a = self.rnd.uniform(0, math.tau)
            r = self.rnd.uniform(cerca, lejos)
            x, y = p.x + math.cos(a) * r, p.y + math.sin(a) * r
            if not (40 < x < S.WORLD_W - 40 and 40 < y < S.WORLD_H - 40) or self.world.blocked(x, y, 24):
                continue
            return x, y
        for _ in range(40):
            x, y = self.world.random_free_point(self.rnd, 24)
            d = math.hypot(x - p.x, y - p.y)
            if mejor is None or abs(d - medio) < abs(mejor[2] - medio):
                mejor = (x, y, d)
        return mejor[:2]

    def _aparecer(self, spec):
        tipo, dato = spec
        x, y = self._punto_lejos(*S.SUSTI_APARECE)
        if tipo == "monstruo":
            m = Monster(x, y, dato[0], tipo=dato[1])
            m.max_hp = m.hp = m.max_hp * self.mult * S.SUSTI_VIDA_NORMAL
            nuevos = [m]
        elif dato == "cadena":
            cadena = []
            nuevos = [Eslabon(x, y + i * 4, cadena, self.mult) for i in range(S.ESLABONES)]
        elif dato == "megafono":
            nuevos = [Megafono(x, y, self.mult)]
        elif dato == "captura":
            nuevos = [CapturaViral(x, y, 3, self.mult)]
        else:
            t = Monster(x, y, 6, tiger=True)
            t.max_hp = t.hp = t.max_hp * self.mult
            nuevos = [t]
        if tipo == "jefe":
            self.audio.play("tiger")
            self.shake = 0.6
        for m in nuevos:
            m.caza = m.warned = True
            self.monsters.append(m)
        self.effects.append({"type": "altavoz", "x": x, "y": y, "t": 0.0})

    def _golpe_tigre(self, m, tipo, dato):
        if tipo == "grito":
            self._grito(m)
        elif tipo == "llamar" and len(self.monsters) < 14:
            for lado in (-1, 1):
                x, y = self.world.nearest_free(m.x - m.mira[1] * 70 * lado, m.y + m.mira[0] * 70 * lado, 16)
                h = Monster(x, y, 3)
                h.max_hp = h.hp = h.max_hp * self.mult * S.SUSTI_VIDA_NORMAL
                h.caza = h.warned = True
                self.monsters.append(h)
                self.effects.append({"type": "altavoz", "x": x, "y": y, "t": 0.0})
        elif tipo != "llamar":
            super()._golpe_tigre(m, tipo, dato)

    def _grito(self, m):
        p = self.player
        self.audio.play("seed")
        self.shake = max(self.shake, 0.3)
        if m.en_cono(p.x, p.y) and not p.riding and p.dorado <= 0:
            p.damage(S.MEGAFONO_DANO)
            self._empujar(*m.ataque["u"], 80)
            self.audio.play("hurt")
            self.float_text(p.x, p.y, 70, f"-{S.MEGAFONO_DANO}", (255, 130, 80))

    def _update_planchas(self, dt):
        """Como siempre, pero en la AMANECIDA las planchas atraviesan."""
        for pl in self.planchas:
            pl.update(dt, self.zona)
            if not pl.alive:
                continue
            pasa = getattr(pl, "atraviesa", None)
            for m in self.monsters:
                if (pasa is not None and id(m) in pasa) or m.contacto(pl.x, pl.y)[0] >= m.alcance(14 if m.tiger else 6):
                    continue
                if getattr(m, "inmune", False):
                    m.hit(0)
                    if self.aviso_cabeza <= 0:
                        self.aviso_cabeza = 1.2
                        self.float_text(m.x, m.y, m.height, "¡A la cabeza!", (255, 220, 120))
                else:
                    m.hit(S.PLANCHA_DAMAGE)
                    self.float_text(m.x, m.y, m.height, f"-{S.PLANCHA_DAMAGE}", (255, 255, 255))
                self.audio.play("hit")
                if pasa is None:
                    pl.alive = False
                    break
                pasa.add(id(m))
        self.planchas = [pl for pl in self.planchas if pl.alive]

    def _cuenta(self, m):
        """Cuántos derrotados suma: la Cadena y la Captura cuentan una sola vez, al caer la última parte."""
        grupo = m.cadena if isinstance(m, Eslabon) else m.familia if isinstance(m, CapturaViral) else None
        if grupo is not None:
            if any(o.alive for o in grupo) or getattr(grupo[0], "contado", False):
                return 0
            grupo[0].contado = True
            return 1
        if m.tiger:
            if any(t.tiger and t.alive for t in self.monsters if t is not m):
                return 0
            return int(m.grupo is None or not any(t.alive for t in m.grupo["tigres"] if t is not m))
        return 1

    def _monster_defeated(self, m):
        self.stats["monstruos"] += 1
        self.audio.play("cure")
        n = self._cuenta(m)
        self.derrotados += n
        self.puntos += m.valor * 10
        if self.amanece <= 0 and n:
            lleno = self.amanecida >= 1
            self.amanecida = min(1.0, self.amanecida + n / S.AMANECIDA_LLENA)
            if self.amanecida >= 1 and not lleno:
                self.toast("¡AMANECIDA lista! Presiona Q", 3, (255, 200, 110))
        if n:
            self.float_text(m.x, m.y, m.height * 0.6, f"+{m.valor * 10}", (160, 230, 255))
        self.effects.append({"type": "polvo", "x": m.x, "y": m.y, "t": 0.0})
        r = self.rnd.random()
        if r < S.SUSTI_SUELTA_PLANCHAS:
            self.pickups.append(Pickup("planchas", m.x, m.y, respawn=False))
        elif r < S.SUSTI_SUELTA_PLANCHAS + 0.06:
            self.pickups.append(Pickup("heyfit", m.x, m.y, respawn=False))
        if isinstance(m, CapturaViral) and m.nivel > 1:
            for lado in (-1, 1):
                x, y = self.world.nearest_free(m.x + lado * m.radius, m.y, 16)
                c = CapturaViral(x, y, m.nivel - 1, self.mult)
                c.familia = m.familia
                m.familia.append(c)
                c.caza = c.warned = True
                c.stun = 0.4
                self.monsters.append(c)
            self.float_text(m.x, m.y, m.height, "¡SE VIRALIZÓ!", (255, 120, 120))
        if m.tiger and n:
            self.shake = 0.5

    def _terminar(self, gano):
        if self.ending:
            return
        g = self.app.guardado
        nuevo = self.puntos > self.record
        if nuevo:
            if self.modo == "meta":
                g.record_meta = self.puntos
            else:
                g.record_susti = self.puntos
            g.guardar()
        self.resultado = {"modo": self.modo, "gano": gano, "derrotados": self.derrotados, "meta": self.meta,
                          "puntos": self.puntos, "tiempo": self.time, "record": self.record, "nuevo": nuevo,
                          "jugadores": self.jugadores}
        self.ending = {"win": gano, "reason": "susti", "t": 0.0}
        self.app.musica.parar(600)
        self.audio.play("win" if gano else "lose")

    def _terminar_salida(self):
        if self.salida["tipo"] == "rebobinar":
            self.app.change(SustiScene(self.app, self.modo, jugadores=self.jugadores), TR.Entrada("destello", 0.4))
        else:
            self.app.go_title(TR.Entrada("iris", 0.6), "susti")

    def _update_bus(self, dt):
        pass

    def _draw_goal_marker(self, surf):
        pass

    def _update_manchas(self, dt, obj):
        pass

    # --- dibujo ------------------------------------------------------------------
    def _draw_juego(self, surf):
        cielo = S.CIELO
        S.CIELO = S.CIELO_NOCHE
        try:
            super()._draw_juego(surf)
        finally:
            S.CIELO = cielo

    def _post_mundo(self, surf):
        """Noche cerrada: sólo se ve cerca de Chais y el brillo de los monstruos; la AMANECIDA trae el alba."""
        k = self.luz
        base = tuple(int(a + (b - a) * k) for a, b in zip(NOCHE, ALBA))
        m = self._mascara
        m.fill(base)
        if k < 0.9:
            m.blit(self._vineta, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        cam, p = self.cam, self.player
        for mo in self.monsters:
            q = cam.project(mo.x, mo.y, mo.height * 0.5)
            if q and -80 < q[0] < S.WIDTH + 80 and -80 < q[1] < S.HEIGHT + 80:
                m.blit(self._ojo, self._ojo.get_rect(center=(int(q[0]), int(q[1]))),
                       special_flags=pygame.BLEND_RGB_MAX)
        c = (S.WIDTH // 2, int(S.HEIGHT * 0.62)) if cam.fp else cam.project(p.x, p.y, 30)
        if c:
            m.blit(self._halo, self._halo.get_rect(center=(int(c[0]), int(c[1]))), special_flags=pygame.BLEND_RGB_MAX)
        surf.blit(m, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    def _hud(self, surf):
        f, p = self.fonts, self.player
        ui.panel(surf, (12, 12, 300, 150))
        t = int(self.time)
        ui.text(surf, f, f"{t // 60}:{t % 60:02d}", (24, 16), 32, (255, 255, 255), True)
        cuenta = f"{min(self.derrotados, self.meta)}/{self.meta}" if self.modo == "meta" else str(self.derrotados)
        ui.text(surf, f, cuenta, (300, 20), 19, S.CHAT, True, "topright")
        ui.text(surf, f, "derrotados", (300, 42), 12, (200, 220, 200), False, "topright")
        ui.text(surf, f, "Vida", (24, 62), 15)
        _barra_vida(surf, self, pygame.Rect(70, 62, 230, 18))
        if self.amanece > 0:
            ui.text(surf, f, "Planchas: SIN LÍMITE", (24, 88), 17, (255, 214, 120), True)
        else:
            _planchas(surf, p, f)
        lista = self.amanecida >= 1 and self.amanece <= 0
        brillo = lista and int(self.time * 3) % 2
        etiqueta = "¡AMANECIDA!" if self.amanece > 0 else "[Q] ¡LISTA!" if lista else "AMANECIDA"
        ui.text(surf, f, etiqueta, (24, 112), 15, (255, 236, 160) if brillo else (255, 196, 110), True)
        frac = self.amanece / S.AMANECIDA_DUR if self.amanece > 0 else self.amanecida
        ui.bar(surf, pygame.Rect(130, 113, 170, 14), frac, (255, 170, 60))
        ui.text(surf, f, f"{self.puntos} pts  ·  Récord: {self.record}", (24, 136), 14, (210, 200, 230))
        if p.dorado > 0 or p.dorados:
            _insignia_dorada(surf, self, f)
        self._hud_centro(surf)
        obj, _ = self.objective()
        ui.panel(surf, (12, S.HEIGHT - 52, 560, 40))
        ui.text(surf, f, obj, (24, S.HEIGHT - 32), 17, (255, 240, 200), True, "midleft")
        self.map_renderer.draw(surf, self, (S.WIDTH - 185, S.HEIGHT - 372, 170, 357))
        ui.text(surf, f, "M: mapa grande", (S.WIDTH - 100, S.HEIGHT - 398), 13, (230, 230, 230), anchor="midtop")
        self._draw_cartel(surf)

    def _hud_centro(self, surf):
        f, cx = self.fonts, S.WIDTH // 2
        partes = self.partes_jefe()
        ui.panel(surf, (cx - 200, 12, 400, 58))
        if partes:
            vida = sum(max(0.0, m.hp) for m in partes)
            tope = max(vida, sum(m.max_hp for m in partes))
            ui.text(surf, f, JEFES[self.jefe], (cx, 16), 16, (255, 150, 130), True, "midtop")
            ui.bar(surf, pygame.Rect(cx - 180, 40, 360, 18), vida / tope if tope else 0, (230, 70, 70))
            return
        sig = self.siguiente
        if not sig:
            ui.text(surf, f, "¡Sobrevive!", (cx, 30), 20, (255, 255, 255), True, "midtop")
            return
        ui.text(surf, f, f"Se acerca: {JEFES[sig[0]]}", (cx, 16), 16, (255, 190, 160), True, "midtop")
        frac = (self.derrotados - self.desde) / max(1, sig[1] - self.desde)
        ui.bar(surf, pygame.Rect(cx - 180, 42, 360, 14), max(0.0, min(1.0, frac)), (240, 150, 90))

    def _draw_cartel(self, surf):
        if not self.cartel:
            return
        titulo, sub, color, t = self.cartel
        a = min(1.0, t / 0.25, (2.4 - t) / 0.4)
        if a <= 0:
            return
        capa = pygame.Surface((760, 96), pygame.SRCALPHA)
        capa.fill((14, 10, 26, int(200 * a)))
        surf.blit(capa, (S.WIDTH // 2 - 380, 470))
        img = self.fonts.get(44, True).render(titulo, True, color)
        img.set_alpha(int(255 * a))
        surf.blit(img, img.get_rect(midtop=(S.WIDTH // 2, 476)))
        img = self.fonts.get(19, True).render(sub, True, (236, 230, 240))
        img.set_alpha(int(255 * a))
        surf.blit(img, img.get_rect(midtop=(S.WIDTH // 2, 532)))

    def _draw_ending_banner(self, surf):
        win = self.ending["win"]
        a = min(1.0, self.ending["t"] / 0.6)
        band = pygame.Surface((S.WIDTH, 140), pygame.SRCALPHA)
        band.fill((20, 60, 30, int(220 * a)) if win else (40, 20, 70, int(220 * a)))
        surf.blit(band, (0, S.HEIGHT // 2 - 70))
        msg = "¡SOBREVIVISTE LA AMANECIDA!" if win else "TE VENCIÓ EL SUEÑO..."
        ui.text(surf, self.fonts, msg, (S.WIDTH // 2, S.HEIGHT // 2), 54, (255, 255, 255), True, "center")


def _halo(w, h, tope):
    s = pygame.Surface((w, h))
    for i in range(40, 0, -1):
        k = i / 40
        v = int(tope * (1 - k) ** 0.8)
        pygame.draw.ellipse(s, (v, v, min(255, v + 6)), (w / 2 - w / 2 * k, h / 2 - h / 2 * k, w * k, h * k))
    return s


def _vineta():
    """Bordes más negros que el centro."""
    s = pygame.Surface((S.WIDTH, S.HEIGHT))
    s.fill((150, 150, 150))
    for i in range(30, 0, -1):
        k = i / 30
        v = int(150 + 105 * (1 - k))
        w, h = S.WIDTH * 1.5 * k, S.HEIGHT * 1.5 * k
        pygame.draw.ellipse(s, (v, v, v), (S.WIDTH / 2 - w / 2, S.HEIGHT / 2 - h / 2, w, h))
    return s


# ---------------------------------------------------------------------- resultados
class SustiFinScene:
    def __init__(self, app, r):
        self.app, self.r, self.t = app, r, 0.0
        self.fonts = app.fonts_menu
        self.estrellas = [((i * 97) % S.WIDTH, (i * 53) % 420, 1 + i % 3) for i in range(70)]

    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN or self.t < 0.6:
            return
        if ev.key == pygame.K_r:
            self.app.change(SustiScene(self.app, self.r["modo"], jugadores=self.r["jugadores"]),
                            TR.Entrada("destello", 0.4))
        elif ev.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.app.go_title(TR.Entrada("iris", 0.6), "susti")

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        r, f = self.r, self.fonts
        surf.fill((14, 12, 34))
        for x, y, z in self.estrellas:
            if int(self.t * 2 + x) % 7:
                pygame.draw.circle(surf, (230, 230, 255), (x, y), z // 2 + 1)
        titulo = "¡SOBREVIVISTE LA AMANECIDA!" if r["gano"] else "Te venció el sueño..."
        ui.text(surf, f, titulo, (S.WIDTH // 2, 70), 52, (255, 214, 120) if r["gano"] else (190, 180, 255), True,
                "midtop")
        modo = f"Meta: {r['meta']} enemigos" if r["modo"] == "meta" else "Infinito"
        ui.text(surf, f, f"Modo SUSTI · {modo}", (S.WIDTH // 2, 140), 22, (230, 220, 240), False, "midtop")
        sp = self.app.sprites
        chais = sp.chais_celebra[0] if r["gano"] else pygame.transform.rotate(sp.chais["frente"][0], 90)
        img = pygame.transform.scale(chais, (chais.get_width() * 4, chais.get_height() * 4))
        surf.blit(img, img.get_rect(midbottom=(330, 520)))
        if not r["gano"]:
            for i in range(3):
                ui.text(surf, f, "z", (400 + i * 26, 360 - i * 30 - int(6 * math.sin(self.t * 3 + i))), 26 + i * 6,
                        (210, 210, 255), True)
        filas = [("Derrotados", str(r["derrotados"])),
                 ("Tiempo", f"{int(r['tiempo'] // 60)}:{int(r['tiempo'] % 60):02d}"), ("Puntaje", str(r["puntos"]))]
        for i, (k, v) in enumerate(filas):
            y = 220 + i * 56
            ui.text(surf, f, k, (640, y), 28, (220, 214, 236), False)
            ui.text(surf, f, v, (1000, y), 30, (255, 255, 255), True, "topright")
        y = 220 + len(filas) * 56 + 10
        if r["nuevo"]:
            ui.text(surf, f, "¡NUEVO RÉCORD!", (640, y), 30, (255, 214, 90), True)
        else:
            ui.text(surf, f, f"Récord: {r['record']} pts", (640, y), 24, (200, 194, 220), False)
        ui.text(surf, f, "R: otra vez      ENTER: menú", (S.WIDTH // 2, S.HEIGHT - 60), 22, (230, 224, 240), False,
                "midtop")
