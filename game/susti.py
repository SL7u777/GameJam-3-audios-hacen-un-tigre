"""Modo SUSTI sin piedad: la amanecida antes del examen.

De noche, oleadas de monstruos que van directo por Chais. «Meta»: desmentir a 150
personas y vencer al Tigre. «Infinito»: aguantar todo lo que se pueda.
Minijefes: Cadena Reenviada, Megáfono y Captura Viral.
"""
import math

import pygame

from . import dificultad
from . import settings as S
from . import transiciones as TR
from . import ui
from .avisos import Avisos
from .entities import NEUTRAL, Monster, Pickup, Student
from .hud import _barra_vida, _insignia_dorada, _planchas
from .play import PlayScene
from .world import POI

NOCHE = (88, 98, 150)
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
        self.nivel = nivel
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
    def __init__(self, app, modo="meta", seed=None):
        super().__init__(app, seed=seed)
        dificultad.aplicar("apeligrado")
        self.modo = modo
        self.avisos = Avisos(self.fonts)
        self.secreto = self.misiones = Ausente()
        self.pickups = [it for it in self.pickups if it.kind in ("heyfit", "planchas")]
        self.rumor.seed_t, self.rumor.tiger_spawned, self.rumor.aura = 1e9, True, False
        self.player.ammo = S.PLAYER_MAX_AMMO
        self.oleada, self.estado, self.descanso = 0, "descanso", 3.0
        self.cola, self.aparece_t, self.mult = [], 0.0, 1.0
        self._miembros, self.puntos = 0, 0
        self.amanecida, self.amanece, self.luz = 0.0, 0.0, 0.0
        self.jefe = None                       # clave del minijefe de la oleada
        self.cartel = None                     # (título, subtítulo, color, t)
        self.aviso_cabeza = 0.0
        self.pendientes = [("cadena", 35), ("megafono", 75), ("captura", 115), ("tigre", S.SUSTI_META)]
        self.lejos_t = 2.0
        self._mascara = pygame.Surface((S.WIDTH, S.HEIGHT))
        self._halo = _halo(620, 440)
        self.toast("La amanecida antes del examen. Los audios no paran... ¡aguanta!", 4.5, (200, 210, 255))

    # --- datos -------------------------------------------------------------------
    @property
    def desmentidos(self):
        return self._miembros + self.stats["curados"]

    @property
    def record(self):
        g = self.app.guardado
        return g.record_meta if self.modo == "meta" else g.record_susti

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
        if self.monsters:
            m = min(self.monsters, key=lambda m: math.hypot(m.x - p.x, m.y - p.y))
            return f"¡Desmiente a los monstruos! Quedan {len(self.monsters) + len(self.cola)}", (m.x, m.y)
        if self.estado == "oleada":
            return f"¡Ya vienen! Quedan {len(self.cola)}", (p.x, p.y)
        return f"Respira: la oleada {self.oleada + 1} llega en {int(self.descanso) + 1} s", (p.x, p.y)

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
            self.toast(f"AMANECIDA al {int(self.amanecida * 100)}%: desmiente más audios", 2.0, (255, 200, 120),
                       nivel="personal")
            return
        self.amanecida, self.amanece = 0.0, S.AMANECIDA_DUR
        self.cartel = ("¡AMANECIDA!", "Planchas sin límite y disparo rápido", (255, 196, 90), 0.0)
        p.say("¡Café y a darle!", "curado", 1.6)
        self.audio.play("source")

    def shoot(self, target=None):
        p = self.player
        if self.amanece <= 0:
            return super().shoot(target)
        antes, municion = len(self.planchas), p.ammo
        p.ammo = max(1, p.ammo)
        super().shoot(target)
        p.ammo = municion
        if len(self.planchas) > antes:
            p.shoot_cd = S.SHOOT_COOLDOWN * S.AMANECIDA_CADENCIA
            self.planchas[-1].atraviesa = set()

    def objetivo_auto(self):
        """Igual que siempre, pero nunca apunta a un globo inmune de la Cadena."""
        p = self.player
        mejor, mejor_d = None, S.AUTOAIM_RANGE
        cono = self.fp and not self.dentro
        for e in [s for s in self.students if s.state == "believer"] + self.monsters:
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
        self._update_bus(dt)
        for c in self.canchas:
            c.update(dt)
        for st in self.students:
            st.update(dt, self.world)
        if p.dorado > 0:
            self._toque_dorado()
        self.rumor.update(dt, 0.5, self.students, self.monsters, p, self.world)
        self._handle_rumor_events()
        self.students = [st for st in self.students if st.alive]
        for m in self.monsters:
            m.caza = m.warned = True
        self._oleadas(dt)
        self._update_monsters(dt, p)
        self._update_planchas(dt)
        self._update_pickups(dt)
        self._update_manchas(dt, p)
        self._auto_fuego()
        self.interact = self.find_interaction()
        if p.hp <= 0:
            self._terminar(False)
        self.update_camera(dt)

    def _elegir_musica(self, frac):
        n = "dorado" if self.amanece > 0 or self.player.dorado > 0 else "tigre" if self.partes_jefe() else "fase2"
        self._musica[0] = n
        self.app.musica.poner(n)

    def _oleadas(self, dt):
        if self.estado == "descanso":
            self.descanso -= dt
            if self.descanso <= 0:
                self._empezar_oleada()
            return
        if self.cola:
            self.aparece_t -= dt
            if self.aparece_t <= 0:
                self.aparece_t = S.SUSTI_APARECE_CADA
                self._aparecer(self.cola.pop(0))
            return
        if self.monsters:
            self._acercar(dt)
            return
        if self.jefe == "tigre" and self.modo == "meta":
            self._terminar(True)
            return
        self.puntos += 100 * self.oleada
        self.estado, self.descanso, self.jefe = "descanso", S.SUSTI_DESCANSO, None
        for it in self.pickups:
            it.active = True
        self.toast(f"¡Oleada {self.oleada} superada! +{100 * self.oleada} puntos. Se repusieron las cosas.", 3.5,
                   (170, 255, 190))

    def _empezar_oleada(self):
        self.oleada += 1
        n = self.oleada
        if self.modo == "meta":
            jefe = None
            if self.pendientes and self.desmentidos >= self.pendientes[0][1]:
                jefe = self.pendientes.pop(0)[0]
        else:
            self.mult = 1.0 + 0.35 * ((n - 1) // 10)
            jefe = "tigre" if n % 10 == 0 else {3: "cadena", 6: "megafono", 9: "captura"}.get(n % 10)
        chicos = min(2 + n // 2, 6) if jefe else min(3 + n, 12)
        self.cola = [("monstruo", self._miembros_oleada(n)) for _ in range(chicos)]
        if jefe:
            self.cola.insert(min(2, len(self.cola)), ("jefe", jefe))
            self.cartel = (f"OLEADA {n}: {JEFES[jefe]}", SUB_JEFE[jefe], (255, 120, 100), 0.0)
        else:
            self.cartel = (f"OLEADA {n}", f"{len(self.cola)} monstruos en camino", (210, 220, 255), 0.0)
        self.estado, self.jefe, self.aparece_t = "oleada", jefe, 0.6
        self.audio.play("gong")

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
            if d > 1000 or m.lejos > 12:
                x, y = self._punto_lejos(300, 520)
                if isinstance(m, Eslabon):
                    for e in m.cadena:
                        e.x, e.y = x, y
                m.x, m.y, m.lejos = x, y, 0.0
                self.effects.append({"type": "altavoz", "x": x, "y": y, "t": 0.0})

    def _miembros_oleada(self, n):
        r = self.rnd.random()
        tipo = "voz" if n >= 4 and r < 0.15 else "captura" if n >= 2 and r < 0.4 else "audio"
        return self.rnd.randint(3, min(8, 3 + n // 2)), tipo

    def _punto_lejos(self, cerca=480, lejos=900):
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
        x, y = self._punto_lejos()
        if tipo == "monstruo":
            m = Monster(x, y, dato[0], tipo=dato[1])
            m.max_hp = m.hp = m.max_hp * self.mult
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
            self.toast(f"¡Llegó {JEFES[dato]}!", 3, (255, 150, 120))
        for m in nuevos:
            m.caza = m.warned = True
            self.monsters.append(m)
        self.effects.append({"type": "altavoz", "x": x, "y": y, "t": 0.0})

    def _golpe_tigre(self, m, tipo, dato):
        if tipo == "grito":
            self._grito(m)
        elif tipo == "llamar" and len(self.monsters) < 9:
            for lado in (-1, 1):
                x, y = self.world.nearest_free(m.x - m.mira[1] * 70 * lado, m.y + m.mira[0] * 70 * lado, 16)
                h = Monster(x, y, 3)
                h.max_hp = h.hp = h.max_hp * self.mult
                h.caza = h.warned = True
                self.monsters.append(h)
                self.effects.append({"type": "altavoz", "x": x, "y": y, "t": 0.0})
        elif tipo != "llamar":
            super()._golpe_tigre(m, tipo, dato)

    def _grito(self, m):
        p = self.player
        self.audio.play("seed")
        self.shake = max(self.shake, 0.3)
        for st in self.students:
            if st.state == NEUTRAL and st.immune <= 0 and m.en_cono(st.x, st.y):
                st.believe()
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
            if not pl.alive:
                continue
            for st in self.students:
                if st.state == "believer" and math.hypot(st.x - pl.x, st.y - pl.y) < st.radius + 8:
                    st.cure()
                    self.stats["curados"] += 1
                    self._sumar(1)
                    self.audio.play("cure")
                    if pasa is None:
                        pl.alive = False
                        break
        self.planchas = [pl for pl in self.planchas if pl.alive]

    def _sumar(self, valor):
        antes = self.desmentidos - valor
        self.puntos += valor * 10
        if self.amanece <= 0:
            lleno = self.amanecida >= 1
            self.amanecida = min(1.0, self.amanecida + valor / S.AMANECIDA_LLENA)
            if self.amanecida >= 1 and not lleno:
                self.toast("¡AMANECIDA lista! Presiona Q", 3, (255, 200, 110))
        if self.modo == "meta" and antes < S.SUSTI_META <= self.desmentidos and self.jefe != "tigre":
            self.toast(f"¡{S.SUSTI_META} desmentidos! Al terminar esta oleada llega EL TIGRE.", 4.5, (255, 180, 80))

    def _monster_defeated(self, m):
        self.stats["monstruos"] += 1
        self.audio.play("cure")
        self._miembros += m.valor
        self._sumar(m.valor)
        self.float_text(m.x, m.y, m.height * 0.6, f"+{m.valor}", (160, 230, 255))
        self.effects.append({"type": "polvo", "x": m.x, "y": m.y, "t": 0.0})
        if len(self.students) < 120:
            for i in range(min(2, m.valor)):
                x, y = self.world.nearest_free(m.x + (i * 2 - 1) * 24, m.y, 10)
                st = Student(x, y, self.rnd.randrange(S.VARIANTES_ESTUDIANTE), self.rnd)
                st.cure()
                self.students.append(st)
        r = self.rnd.random()
        if r < S.SUSTI_SUELTA_PLANCHAS:
            self.pickups.append(Pickup("planchas", m.x, m.y, respawn=False))
        elif r < S.SUSTI_SUELTA_PLANCHAS + 0.08:
            self.pickups.append(Pickup("heyfit", m.x, m.y, respawn=False))
        if isinstance(m, CapturaViral) and m.nivel > 1:
            for lado in (-1, 1):
                x, y = self.world.nearest_free(m.x + lado * m.radius, m.y, 16)
                c = CapturaViral(x, y, m.nivel - 1, self.mult)
                c.caza = c.warned = True
                c.stun = 0.4
                self.monsters.append(c)
            self.float_text(m.x, m.y, m.height, "¡SE VIRALIZÓ!", (255, 120, 120))
        if m.tiger and not any(t.tiger and t.alive for t in self.monsters if t is not m):
            if m.grupo is None or not any(t.alive for t in m.grupo["tigres"]):
                self.toast("¡EL TIGRE SE DESHIZO!", 3, (255, 230, 120))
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
        self.resultado = {"modo": self.modo, "gano": gano, "oleada": self.oleada, "desmentidos": self.desmentidos,
                          "puntos": self.puntos, "tiempo": self.time, "record": self.record, "nuevo": nuevo}
        self.ending = {"win": gano, "reason": "susti", "t": 0.0}
        self.app.musica.parar(600)
        self.audio.play("win" if gano else "lose")

    def _terminar_salida(self):
        if self.salida["tipo"] == "rebobinar":
            self.app.change(SustiScene(self.app, self.modo), TR.Entrada("destello", 0.4))
        else:
            self.app.go_title(TR.Entrada("iris", 0.6), "susti")

    # --- dibujo ------------------------------------------------------------------
    def _post_mundo(self, surf):
        """Noche: todo se oscurece salvo un halo alrededor de Chais; la AMANECIDA trae el alba."""
        k = self.luz
        base = tuple(int(a + (b - a) * k) for a, b in zip(NOCHE, ALBA))
        m = self._mascara
        m.fill(base)
        p = self.player
        c = (S.WIDTH // 2, int(S.HEIGHT * 0.62)) if self.cam.fp else self.cam.project(p.x, p.y, 30)
        if c:
            m.blit(self._halo, self._halo.get_rect(center=(int(c[0]), int(c[1]))), special_flags=pygame.BLEND_RGB_MAX)
        surf.blit(m, (0, 0), special_flags=pygame.BLEND_RGB_MULT)

    def _hud(self, surf):
        f, p = self.fonts, self.player
        ui.panel(surf, (12, 12, 300, 150))
        ui.text(surf, f, f"OLEADA {max(1, self.oleada)}", (24, 18), 30, (255, 255, 255), True)
        meta = (f"{min(self.desmentidos, S.SUSTI_META)}/{S.SUSTI_META}" if self.modo == "meta"
                else f"{self.puntos} pts")
        ui.text(surf, f, meta, (300, 22), 17, S.CHAT, True, "topright")
        ui.text(surf, f, "desmentidos" if self.modo == "meta" else "puntaje", (300, 42), 12, (200, 220, 200),
                False, "topright")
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
        ui.text(surf, f, f"Récord: {self.record} pts", (24, 136), 14, (210, 200, 230))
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
        if self.estado == "descanso":
            ui.text(surf, f, "Respira...", (cx, 16), 16, (210, 220, 255), True, "midtop")
            ui.text(surf, f, f"Oleada {self.oleada + 1} en {int(self.descanso) + 1} s", (cx, 40), 18,
                    (255, 255, 255), True, "midtop")
        else:
            ui.text(surf, f, f"Oleada {self.oleada}", (cx, 16), 16, (210, 220, 255), True, "midtop")
            ui.text(surf, f, f"Quedan {len(self.monsters) + len(self.cola)} monstruos", (cx, 40), 18,
                    (255, 255, 255), True, "midtop")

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


def _halo(w, h):
    s = pygame.Surface((w, h))
    for i in range(40, 0, -1):
        k = i / 40
        v = int(235 * (1 - k) ** 0.8)
        pygame.draw.ellipse(s, (v, v, min(255, v + 6)), (w / 2 - w / 2 * k, h / 2 - h / 2 * k, w * k, h * k))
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
            self.app.change(SustiScene(self.app, self.r["modo"]), TR.Entrada("destello", 0.4))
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
        modo = f"Meta: {S.SUSTI_META} desmentidos" if r["modo"] == "meta" else "Infinito"
        ui.text(surf, f, f"Modo SUSTI · {modo}", (S.WIDTH // 2, 140), 22, (230, 220, 240), False, "midtop")
        sp = self.app.sprites
        chais = sp.chais_celebra[0] if r["gano"] else pygame.transform.rotate(sp.chais["frente"][0], 90)
        img = pygame.transform.scale(chais, (chais.get_width() * 4, chais.get_height() * 4))
        surf.blit(img, img.get_rect(midbottom=(330, 520)))
        if not r["gano"]:
            for i in range(3):
                ui.text(surf, f, "z", (400 + i * 26, 360 - i * 30 - int(6 * math.sin(self.t * 3 + i))), 26 + i * 6,
                        (210, 210, 255), True)
        filas = [("Oleada", str(r["oleada"])), ("Desmentidos", str(r["desmentidos"])),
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
