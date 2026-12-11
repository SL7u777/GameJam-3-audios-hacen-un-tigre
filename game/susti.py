"""Modo SUSTI sin piedad: la amanecida antes del examen.

De noche, sin gente y contra reloj: cada monstruo derrotado suma tiempo y alarga el combo.
«Meta»: 150 monstruos contados (300 en cooperativo), el último es el Tigre. «Infinito»: hasta que se acabe el reloj.
Minijefes: Cadena Reenviada, Megáfono y Captura Viral. Especiales: VIRAL dorado, captura que embiste, voz que jala.
"""
import math
import random

import pygame

from . import dificultad
from . import settings as S
from . import transiciones as TR
from . import hud_jugador as HJ
from . import ui
from .avisos import Avisos
from .encierro import Encierro
from .engine3d import blit_billboard, draw_shadow
from .entities import Embestidora, Monster, Pickup, Plancha
from .guardado import NOTAS
from .hud import dibujar_minimapa
from .megafono import Megafono
from .play import PlayScene, tecla_j2
from .poderes import VARIANTES as GRUPO, Poderes
from .sprites import a_alto, vista
from .susti_mejoras import MEJORAS, Eleccion, Mejoras, dibujar_formulario, hoja_formulario, EQUIPO
from .world import POI

NOCHE = (40, 46, 96)
ALBA = (255, 214, 176)
FINALES = {"meta": ("¡MISIÓN CUMPLIDA!", "{d}/{m} desmentidos: la UNI amanece en paz"),
           "tiempo": ("¡SE ACABÓ EL TIEMPO!", "{d} derrotados"),
           "sueño": ("TE VENCIÓ EL SUEÑO...", "{d} derrotados")}
COLOR_JUGADOR = ((255, 150, 160), (130, 200, 255))
# personaje: (nombre, poder, color del poder, qué hace)
PERSONAJES = {
    "chais": ("Chais", "AMANECIDA", (255, 170, 60), "Planchas sin límite, disparo rápido y puntos ×2."),
    "crackpi": ("Crackpi", "CAPIBARA", (130, 200, 255), "Capibara: nada le hace daño, aplasta en área. Puntos ×1.5."),
    "willy": ("Willy", "LLEGÓ EL GRUPO", (255, 214, 70), "Su grupo lanza planchas a tu lado y te cura. Puntos ×1.5."),
    "edy": ("Edy", "MODO GOLAZO", (120, 230, 140), "Patea pelotas que llueven sobre los monstruos. Puntos ×1.5."),
    "darcy": ("Darcy", "CAJA SORPRESA", (240, 120, 160), "Cajas que revientan: bombazo, cartas o racimo. Puntos ×1.5."),
}
FIN_DUR = {"meta": 4.4, "tiempo": 3.8, "sueño": 4.6}
AVISO_FIN = 1.6     # últimos segundos del poder: el personaje parpadea
BANNER_Y = int(S.HEIGHT * 0.7)
FIN_BANNER = {"meta": 1.0, "tiempo": 1.3, "sueño": 2.2}
VOZ_FIN = {"meta": "voz_mision", "tiempo": "voz_tiempo", "sueño": "voz_sueno"}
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
    """Globo de la Cadena Reenviada. Sólo la cabeza (el primero vivo) recibe daño.
    La cabeza dispara 3 mensajes en abanico (Reenvío) o rodea a Chais (Enrosque)."""
    radius, valor, es_jefe = 18, 3, True

    def __init__(self, x, y, cadena, mult=1.0):
        super().__init__(x, y, 3, tipo="eslabon")
        self.est = cadena[0].est if cadena else {"cd": S.CADENA_CD * 0.7, "modo": None, "t": 0.0, "ang": 0.0}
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
    color_barra = (70, 140, 240)

    @property
    def parpadeo(self):
        return self.cabeza and self.est["modo"] == "reenvio"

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
            if self._habilidad(dt, world, player):
                return
            self.ondula += dt
            tx, ty = player.x, player.y
            if world.flujo and math.hypot(tx - self.x, ty - self.y) > 120:
                tx, ty = world.flujo.siguiente(self.x, self.y, tx, ty)
            dx, dy = tx - self.x, ty - self.y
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

    def _habilidad(self, dt, world, player):
        e = self.est
        dx, dy = player.x - self.x, player.y - self.y
        d = math.hypot(dx, dy) or 1
        if e["modo"] is None:
            e["cd"] -= dt
            if e["cd"] > 0 or player.riding:
                return False
            if d < 280:
                e.update(modo="enrosque", t=0.0, ang=math.atan2(self.y - player.y, self.x - player.x))
                self.say("¡REENVÍALO A 10 CONTACTOS!", "tigre", 1.4)
            elif d < 560:
                e.update(modo="reenvio", t=0.0)
                self.ataque = {"tipo": "reenvio", "fase": "aviso", "t": 0.0, "u": (dx / d, dy / d)}
            else:
                return False
        e["t"] += dt
        if e["modo"] == "reenvio":
            if not self.ataque:                       # la cabeza anterior cayó a mitad del aviso
                self.ataque = {"tipo": "reenvio", "fase": "aviso", "t": 0.0, "u": (dx / d, dy / d)}
            self.ataque["t"] = e["t"]
            if e["t"] < S.REENVIO_AVISO * 0.6:
                self.ataque["u"] = (dx / d, dy / d)
            self._girar(*self.ataque["u"], min(1.0, dt * 10))
            if e["t"] >= S.REENVIO_AVISO:
                self.golpes.append(("reenvio", self.ataque["u"]))
                self.ataque = None
                e.update(modo=None, cd=S.CADENA_CD)
            return True
        e["ang"] += S.ENROSQUE_GIRO * dt
        tx = player.x + math.cos(e["ang"]) * S.ENROSQUE_RADIO
        ty = player.y + math.sin(e["ang"]) * S.ENROSQUE_RADIO
        vx, vy = tx - self.x, ty - self.y
        n = math.hypot(vx, vy) or 1
        paso = min(n, S.CADENA_VEL * 2.8 * dt)
        self.x, self.y = world.move(self.x, self.y, vx / n * paso, vy / n * paso, 10)
        self._girar(vx, vy, min(1.0, dt * 8))
        if e["t"] >= S.ENROSQUE_DUR:
            e.update(modo=None, cd=S.CADENA_CD)
        return True

    def dibujar_aviso(self, play, surf):
        a = self.ataque
        if not a or a["tipo"] != "reenvio":
            return
        base = math.atan2(a["u"][1], a["u"][0])
        col = (255, 60, 40) if int(a["t"] * 12) % 2 else (120, 255, 150)
        for k in (-1, 0, 1):
            ang = base + math.radians(S.REENVIO_ABANICO) * k
            pts = [play.cam.project(self.x + math.cos(ang) * r, self.y + math.sin(ang) * r, 2) for r in (40, 300)]
            if all(pts):
                pygame.draw.line(surf, col, pts[0][:2], pts[1][:2], 3)


class CapturaViral(Monster):
    """Al caer se parte en dos copias más chicas (nivel 3 → 2 → 1)."""
    es_jefe = True
    ALTO, RADIO, VEL = {3: 150, 2: 104, 1: 70}, {3: 40, 2: 28, 1: 19}, {3: 38, 2: 56, 1: 80}
    color_barra = (230, 70, 70)

    def __init__(self, x, y, nivel=3, mult=1.0):
        super().__init__(x, y, nivel * 2, tipo="captura")
        self.nivel, self.familia = nivel, [self]
        self.max_hp = self.hp = S.CAPTURA_VIRAL_HP[nivel] * mult
        self.lluvia_t = random.uniform(1.5, 3.0)
        self.flash_t = S.FLASH_CD * 0.6

    def update(self, dt, world, player):
        if self.stun <= 0 and not player.riding and self.nivel > 1:
            d = math.hypot(player.x - self.x, player.y - self.y)
            self.lluvia_t -= dt
            self.flash_t -= dt
            if self.lluvia_t <= 0 and d < 620:
                self.lluvia_t = S.LLUVIA_CD * (1.0 if self.nivel == 3 else 1.5)
                self.golpes.append(("lluvia", 5 if self.nivel == 3 else 3))
                self.say("¡PÁSALO AL GRUPO!", "tigre", 1.2)
            if self.nivel == 3 and self.flash_t <= 0 and d < 480:
                self.flash_t = S.FLASH_CD
                self.golpes.append(("flash", None))
        super().update(dt, world, player)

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


# ---------------------------------------------------------------------- especiales
class Viral(Monster):
    """Dorado: aguanta más y al caer da tiempo extra y muchos puntos."""
    viral = True
    etiqueta = "¡VIRAL!"
    color_barra = (255, 210, 60)

    def __init__(self, x, y, members, mult=1.0):
        super().__init__(x, y, members)
        self.max_hp = self.hp = self.max_hp * S.VIRAL_VIDA * mult

    @property
    def speed(self):
        return S.MONSTER_SPEED * 1.15


class Atrayente(Monster):
    """Nota de voz: se planta y te jala hacia ella con un «escucha esto». Si le pegas, se corta."""

    def __init__(self, x, y, members):
        super().__init__(x, y, members, tipo="voz")
        self.jala_t = random.uniform(2.5, 4.5)

    def hit(self, dmg, stun=0.0):
        super().hit(dmg, stun)
        if self.ataque:
            self.ataque, self.jala_t = None, S.ATRAE_CD

    def update(self, dt, world, player):
        a = self.ataque
        if not a:
            if self.stun <= 0:
                self.jala_t -= dt
                d = math.hypot(player.x - self.x, player.y - self.y)
                if self.jala_t <= 0 and 120 < d < S.ATRAE_ALCANCE - 60 and not player.riding:
                    self.ataque = {"tipo": "atrae", "fase": "aviso", "t": 0.0}
                    return
            super().update(dt, world, player)
            return
        self.tick_speech(dt)
        self.flash = max(0.0, self.flash - dt)
        self.anim_t += dt * 1.5
        self._girar(player.x - self.x, player.y - self.y, min(1.0, dt * 6))
        a["t"] += dt
        if a["fase"] == "aviso" and a["t"] >= S.ATRAE_AVISO:
            a["fase"], a["t"] = "jala", 0.0
        elif a["fase"] == "jala" and a["t"] >= S.ATRAE_DUR:
            self.ataque, self.jala_t = None, S.ATRAE_CD

    def dibujar_aviso(self, play, surf):
        a = self.ataque
        col = (200, 130, 255)
        if a["fase"] == "aviso":
            radios = [S.ATRAE_ALCANCE] if int(a["t"] * 10) % 2 else []
        else:
            radios = [S.ATRAE_ALCANCE * (1 - ((a["t"] * 1.4 + j / 3) % 1)) for j in range(3)]
        for r in radios:
            if r < self.radius + 6:
                continue
            sp = play.cam.poly([(self.x + math.cos(k * math.tau / 28) * r, self.y + math.sin(k * math.tau / 28) * r, 1)
                                for k in range(28)])
            if len(sp) > 2:
                pygame.draw.polygon(surf, col, sp, 3)


# ---------------------------------------------------------------------- la partida
class SustiScene(PlayScene):
    ESQUIVE_PERMITIDO = True
    GUIA = False
    NPCS_FIJOS = False
    LLOVIZNA = True
    def __init__(self, app, modo="meta", seed=None, jugadores=1, personajes=None):
        super().__init__(app, seed=seed, coop=jugadores == 2)
        self.personajes = tuple(personajes or ("chais", "crackpi")[:jugadores])
        for i, (q, pj) in enumerate(zip(self.jugadores, self.personajes)):
            q.pj, q.nombre, q.slot = pj, PERSONAJES[pj][0].upper(), i
        dificultad.aplicar("susti")
        self.modo, self.n_jugadores = modo, jugadores
        self.meta = S.SUSTI_META * jugadores
        self.world.noche = True
        self.world.deco = [d for d in self.world.deco if not d[2].startswith("parque_")]
        self.avisos = Avisos(self.fonts)
        self.misiones = Ausente()
        self.secreto = Poderes(self)
        for q in self.jugadores:
            q.poder_t = q.poder_max = q.lluvia_cd = q.caja_cd = 0.0
        self.students, self.canchas = [], []
        self.manchas.x = self.manchas.y = -9999
        self.pickups = [it for it in self.pickups if it.kind in ("heyfit", "planchas")]
        self.rumor.seed_t, self.rumor.megafono_listo, self.rumor.aura = 1e9, True, False
        self.player.ammo = S.PLAYER_MAX_AMMO
        self.player.x, self.player.y = self.world.nearest_free(*S.SUSTI_INICIO, 20)
        if self.coop:
            self.player2.ammo = S.PLAYER_MAX_AMMO
            self.player2.x, self.player2.y = self.world.nearest_free(S.SUSTI_INICIO[0] + 60, S.SUSTI_INICIO[1], 20)
        self.mult_jefe = S.COOP_JEFES if self.coop else 1.0
        self.derrotados, self.puntos, self.mult = 0, 0, 1.0
        self.aparece_t, self.primeros, self.desde = 0.3, 6, 0
        self.amanecida, self.amanece, self.luz = 0.0, 0.0, 0.0
        self.jefe, self.cartel, self.aviso_cabeza = None, None, 0.0
        self.encierro, self.encierro_usado = None, False
        self.reloj, self.mas_tiempo = float(S.SUSTI_TIEMPO), None
        self.combo, self.combo_t, self.mejor_combo = 0, 0.0, 0
        self.listos, self.viral_t, self.tigre_salio = 0.0, S.VIRAL_CADA * 0.6, False
        self.guia = S.SUSTI_GUIA
        if modo == "meta":
            self.bolsa = self.por_salir = self.meta - len(S.SUSTI_JEFES_META) - 1
            self.pendientes = [(k, round(f * self.meta)) for k, f in S.SUSTI_JEFES_META]
        else:
            self.bolsa = self.por_salir = None
            self.pendientes = [("cadena", S.SUSTI_JEFE_CADA * self.n_jugadores)]
        self.lejos_t = 2.0
        self._mascara = pygame.Surface((S.WIDTH, S.HEIGHT))
        self._halo = _halo(440, 320, 225)
        self._ojo = _halo(130, 96, 150)
        self._ojo_oro = _halo(220, 160, 255)
        self._ojo_oro.fill((255, 200, 80), special_flags=pygame.BLEND_RGB_MULT)
        self._vineta = _vineta()
        self._ojo_celeste = _halo(180, 130, 255)
        self._ojo_celeste.fill((140, 230, 255), special_flags=pygame.BLEND_RGB_MULT)
        self._hoja, self._captura_img = hoja_formulario(), _captura_img()
        self.mejoras, self.eleccion = Mejoras(self.rnd), None
        self.elecciones = {}                              # de a dos: quién está eligiendo su mejora
        self.amanece_dur = S.AMANECIDA_DUR
        for q in self.jugadores:
            q.mejoras = self.mejoras if q is self.jugadores[0] else Mejoras(self.rnd)
        self.formularios, self.prox_formulario = [], S.FORMULARIO_CADA
        self.balas, self.ecos, self.caidas, self.ondas, self.pisotones = [], [], [], [], []
        self.encandila, self.confeti, self.ultimo = 0.0, [], (self.player.x, self.player.y)

    # --- datos -------------------------------------------------------------------
    @property
    def record(self):
        g = self.app.guardado
        return g.record_meta if self.modo == "meta" else g.record_susti

    @property
    def ventana(self):
        return S.COMBO_VENTANA + 1.5 * self._equipo("racha")

    def _mej(self, k, p=None):
        """Nivel de la mejora k de un jugador (en solo, la del único jugador)."""
        p = p or self.player
        return getattr(p, "mejoras", self.mejoras)[k]

    def _equipo(self, k):
        """Mejoras de equipo (tiempo y combo): las dos tienen el mismo nivel."""
        return max(getattr(q, "mejoras", self.mejoras)[k] for q in self.jugadores)

    def _quieto(self, q):
        return id(q) in self.elecciones

    def _elegir_mejora(self, q, k):
        q.mejoras.aplicar(k, self, q if self.coop else None)
        self.elecciones.pop(id(q), None)
        self.audio.play("source")
        equipo = k in EQUIPO
        for j in self.jugadores if equipo else [q]:
            with self._como(j):
                self.toast(f"{MEJORAS[k][0]} · nivel {q.mejoras[k]}" + (" · para los 2" if equipo else ""), 2.0,
                           (140, 230, 255), nivel="personal")

    @property
    def _raton(self):
        return PlayScene._raton.fget(self) and not self.eleccion

    @property
    def quedan(self):
        return max(0, self.meta - self.derrotados)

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
        virales = [m for m in self.monsters if getattr(m, "viral", False)]
        if virales:
            return f"¡Un VIRAL dorado! Derríbalo: +{S.VIRAL_TIEMPO} s", (virales[0].x, virales[0].y)
        if self.formularios:
            fo = self.formularios[0]
            return "¡Un FORMULARIO! Recógelo y elige una mejora", (fo["x"], fo["y"])
        sig = self.siguiente
        if sig:
            txt = f"{JEFES[sig[0]]} llega en {max(0, sig[1] - self.derrotados)} derrotados"
        elif self.modo == "meta" and not self.tigre_salio:
            txt = f"Quedan {self.quedan}: al final llega EL TIGRE"
        else:
            txt = f"¡Quedan {self.quedan}! Acaba con todos" if self.modo == "meta" else "¡Aguanta!"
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
        if self.guia > 0 and ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
            self.guia = 0.0
            return
        for q in [q for q in self.jugadores if id(q) in self.elecciones]:
            k = self.elecciones[id(q)].handle_mitad(ev)
            if k:
                self._elegir_mejora(q, k)
                return
        if self.eleccion:
            k = self.eleccion.handle_event(ev)
            if k:
                self.mejoras.aplicar(k, self)
                self.eleccion = None
                self.audio.play("source")
                self.toast(f"{MEJORAS[k][0]} · nivel {self.mejoras[k]}", 2.0, (140, 230, 255), nivel="personal")
            return
        libre = ev.type == pygame.KEYDOWN and not self.paused and not self.ending and not self.salida
        if libre and ev.key == pygame.K_q:
            self.usar_poder(self.jugadores[0])
            return
        if libre and self.coop and tecla_j2(ev.key, S.J2_PODER):
            self.usar_poder(self.jugadores[1])
            return
        super().handle_event(ev)

    # --- poderes de cada personaje ------------------------------------------------
    @property
    def chais_q(self):
        return next((q for q in self.jugadores if q.pj == "chais"), None)

    def poder_activo(self, q):
        if q.pj == "chais":
            return self.amanece > 0
        return q.capi > 0 if q.pj == "crackpi" else q.poder_t > 0

    def _parpadea(self, q):
        """Últimos segundos del poder: el personaje parpadea, cada vez más rápido."""
        if q.pj == "chais":
            resta = self.amanece
        elif q.pj == "crackpi":
            resta = q.capi if q.capi_trans <= 0 else 0.0
        else:
            resta = q.poder_t
        if not 0 < resta < AVISO_FIN:
            return False
        return int(self.time * (5 + (AVISO_FIN - resta) * 7)) % 2 == 0

    def barra_poder(self, q):
        """(fracción, activo): cuánto lleva cargado o cuánto le queda."""
        if q.pj == "chais":
            return (self.amanece / self.amanece_dur, True) if self.amanece > 0 else (self.amanecida, False)
        if q.capi > 0:
            return min(1.0, q.capi / getattr(q, "capi_dur", S.CAPI_DUR)), True
        if q.poder_t > 0:
            return q.poder_t / (q.poder_max or 1), True
        return q.capi_barra, False

    def tecla_poder(self, q):
        return "Q" if q is self.jugadores[0] else "L"

    def usar_poder(self, q):
        if q.caido > 0 or self.listos < S.SUSTI_LISTOS:
            return
        if q.pj == "chais":
            self.amanecer(q)
            return
        if self.poder_activo(q):
            return
        if q.capi_barra < 1:
            with self._como(q):
                self.toast(f"Barra de CAOS al {int(q.capi_barra * 100)} %: derrota más monstruos", 2.0,
                           PERSONAJES[q.pj][2], nivel="personal")
            return
        q.capi_barra = 0.0
        if q.pj == "crackpi":
            self.capibara(q)
        else:
            self.secreto.activar(q)

    def amanecer(self, chais=None):
        chais = chais or self.chais_q or self.player
        p = chais
        if self.amanece > 0 or self.listos < S.SUSTI_LISTOS:
            return
        if self.amanecida < 1:
            with self._como(p):
                self.toast(f"Barra de CAOS al {int(self.amanecida * 100)} %: derrota más monstruos", 2.0, (255, 200, 120),
                           nivel="personal")
            return
        self.amanece_dur = S.AMANECIDA_DUR + 2 * self._mej("amanecida_larga", chais)
        self.amanecida, self.amanece = 0.0, self.amanece_dur
        if self._mej("segundo_aire", chais):
            chais.heal(25 * self._mej("segundo_aire", chais))
        self.cartel = ("¡AMANECIDA!", "Planchas sin límite, disparo rápido y puntos ×2", (255, 196, 90), 0.0)
        p.say("¡Café y a darle!", "curado", 1.6)
        self.audio.play("source")

    def capibara(self, p):
        """Crackpi se convierte en un capibara gigante: intocable y aplasta en área."""
        p.capi_dur = S.CAPI_DUR + 2 * self._mej("capi_terco", p)
        p.capi, p.capi_barra, p.capi_trans = p.capi_dur + S.CAPI_TRANS, 0.0, S.CAPI_TRANS
        p.say("¡OÑOOO!", "tigre", 1.8)
        self.effects.append({"type": "polvo", "x": p.x, "y": p.y, "t": 0.0})
        tecla = "ESPACIO" if p is self.jugadores[0] else "J"
        self.cartel = ("¡MODO CAPIBARA!", f"Aplasta en área con {tecla}, nada le hace daño y puntos ×1.5", (130, 200, 255), 0.0)
        self.shake = 0.4
        self.audio.play("monster")

    def _pisoton(self, p):
        if p.capi_cd > 0 or p.capi_trans > 0 or p.capi_salto > 0:
            return
        p.capi_cd, p.capi_salto = S.CAPI_CD, S.CAPI_SALTO

    def _aterriza(self, p):
        p.capi_aplasta = 0.14
        self.effects.append({"type": "polvo", "x": p.x, "y": p.y, "t": 0.0})
        radio = S.CAPI_RADIO + 35 * self._mej("capi_grande", p)
        self.pisotones.append({"x": p.x, "y": p.y, "t": 0.0, "r": radio})
        self.shake = max(self.shake, 0.25)
        self.sonar("wave", p.x, p.y)
        for m in self.monsters:
            dx, dy = m.x - p.x, m.y - p.y
            d = math.hypot(dx, dy) or 1
            if d > radio + m.radius:
                continue
            m.ultimo = p
            if getattr(m, "inmune", False):
                m.hit(0)
                continue
            m.hit(S.CAPI_DANO)
            self.float_text(m.x, m.y, m.height, f"-{S.CAPI_DANO}", (130, 200, 255))
            if not (m.tiger or getattr(m, "es_jefe", False)):
                m.x, m.y = self.world.move(m.x, m.y, dx / d * 60, dy / d * 60, 10)
                m.stun = max(m.stun, 0.5)

    def shoot(self, target=None):
        p = self.player
        if self.listos < S.SUSTI_LISTOS or self._quieto(p):
            return
        if p.capi > 0:
            self._pisoton(p)
            return
        if target is None:
            target = self._adelantar(self.objetivo_auto())
        antes = len(self.planchas)
        golazo = p.pj == "edy" and p.poder_t > 0
        if (self.amanece <= 0 or p is not self.chais_q) and not golazo:
            super().shoot(target)
        else:
            municion = p.ammo
            p.ammo = max(1, p.ammo)
            super().shoot(target)
            p.ammo = municion
            if len(self.planchas) > antes and not golazo:
                p.shoot_cd = S.SHOOT_COOLDOWN * S.AMANECIDA_CADENCIA
        if len(self.planchas) <= antes:
            return
        pl = self.planchas[-1]
        pl.dueno = p
        if golazo:
            pl.pelota, pl.atraviesa, pl.perfora, pl.dano_x = True, set(), 1, S.EDY_PELOTA
            v = math.hypot(pl.vx, pl.vy) or 1
            p.mira, p.patada = (pl.vx / v, pl.vy / v), 0.0
        elif self.amanece > 0 and p is self.chais_q:
            pl.atraviesa = set()
        elif self._mej("grapas"):
            pl.atraviesa, pl.perfora = set(), self._mej("grapas")
        n = self._mej("doble")
        if n:
            ang0 = math.atan2(pl.vy, pl.vx)
            for i in range(n + 1):
                a = ang0 + math.radians(12) * (i - n / 2)
                q = pl if i == 0 else Plancha(p.x + math.cos(a) * 16, p.y + math.sin(a) * 16, 0, 0)
                q.vx, q.vy = math.cos(a) * S.PLANCHA_SPEED, math.sin(a) * S.PLANCHA_SPEED
                if q is not pl:
                    q.dueno = p
                    if hasattr(pl, "atraviesa"):
                        q.atraviesa = set()
                    if hasattr(pl, "perfora"):
                        q.perfora = pl.perfora
                    self.planchas.append(q)

    def _rebote(self, pl, pasa):
        """La pelota de Edy rebota una vez hacia otro monstruo cercano."""
        otros = [m for m in self.monsters if id(m) not in pasa and not getattr(m, "inmune", False)
                 and math.hypot(m.x - pl.x, m.y - pl.y) < 320]
        if not otros:
            return
        m = min(otros, key=lambda m: math.hypot(m.x - pl.x, m.y - pl.y))
        dx, dy = m.x - pl.x, m.y - pl.y
        d = math.hypot(dx, dy) or 1
        pl.vx, pl.vy = dx / d * S.PLANCHA_SPEED, dy / d * S.PLANCHA_SPEED
        pl.travel = 0.0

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
        """Con un poder de disparo (AMANECIDA, dorado, TODO O NADA) basta mantener la tecla o el clic."""
        k = pygame.key.get_pressed()
        for i, q in enumerate(self.jugadores):
            rapido = (q is self.chais_q and self.amanece > 0) or q.dorado > 0
            if not rapido or q.shoot_cd > 0 or q.capi > 0:
                continue
            if i == 1:
                if k[pygame.K_j]:
                    with self._como(q):
                        self.shoot()
            elif k[pygame.K_SPACE]:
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
            fin = self.ending["fin"]
            if self.ending["t"] - dt < FIN_BANNER[fin] <= self.ending["t"]:
                self.audio.play(VOZ_FIN[fin])
            self._animar_final(dt)
            if self.ending["t"] > FIN_DUR[self.ending["fin"]]:
                self.app.change(SustiFinScene(self.app, self.resultado), TR.Entrada("iris", 0.6))
            self.update_camera(dt)
            return
        if self.eleccion:
            self.eleccion.t += dt
            return
        if self.hitstop > 0:
            self.hitstop -= dt
            self.update_camera(dt)
            return
        if self.guia > 0:
            self.guia -= dt
            self._elegir_musica(0.0)
            self.update_camera(dt)
            return
        antes = self.listos
        self.listos += dt
        if self.listos < S.SUSTI_LISTOS:
            if antes == 0.0:
                self.audio.play("blip")
                self.audio.play("voz_listos")
            self._elegir_musica(0.0)
            self.update_camera(dt)
            return
        if antes < S.SUSTI_LISTOS:
            self.audio.play("gong")
            self.audio.play("voz_adelante")
        self.time += dt
        self._t_anim = getattr(self, "_t_anim", 0.0) + dt
        self._reloj(dt)
        if self.ending:
            return
        for k in self.cd:
            self.cd[k] = max(0.0, self.cd[k] - dt)
        self.amanece = max(0.0, self.amanece - dt)
        self.aviso_cabeza = max(0.0, self.aviso_cabeza - dt)
        self.luz += ((1.0 if self.amanece > 0 else 0.0) - self.luz) * min(1.0, dt * 3)
        self._elegir_musica(0.0)
        p = self.player
        mv = self.move_vector() if p.caido <= 0 and not self._quieto(p) else (0, 0)
        fp = self.fp and not self.dentro
        if fp:
            mv = self._mover_fp(dt, mv)
        for q in self.jugadores:
            with self._como(q):
                q.lento = (1 + 0.12 * self._mej("zapatillas")) * (S.ECO_LENTO if self._en_eco() else 1.0)
        p.update(dt, mv, self.zona)
        if self.coop:
            self._update_j2(dt)
        if fp:
            p.facing = (math.sin(self.yaw), -math.cos(self.yaw))
        self.world.update(dt)
        for m in self.monsters:
            m.caza = m.warned = True
        self._horda(dt)
        self._update_monsters(dt, p)
        self._encerrar(dt)
        for q in self.jugadores:
            with self._como(q):
                self._jalones(dt)
                self._iman(dt)
        self._peligros(dt)
        self._formularios(dt)
        for m in self.monsters:
            if not (m.tiger or getattr(m, "es_jefe", False)):
                m.speech = None
        self._update_planchas(dt)
        self._update_pickups(dt)
        self._auto_fuego()
        self.interact = self.find_interaction()
        self.salvar_con_vaquita()
        if self.coop:
            self._coop_caidos(dt)
            if all(q.caido > 0 for q in self.jugadores):
                self._terminar(False, "sueño")
        elif p.hp <= 0:
            self._terminar(False, "sueño")
        self.update_camera(dt)

    def _reloj(self, dt):
        antes = self.reloj
        self.reloj -= dt * S.SUSTI_RELOJ_VEL
        if self.mas_tiempo:
            self.mas_tiempo[1] -= dt
            if self.mas_tiempo[1] <= 0:
                self.mas_tiempo = None
        if self.reloj < 10 and int(antes) != int(self.reloj):
            self.audio.play("blip")
        if self.reloj <= 0:
            self.reloj = 0.0
            self._terminar(False, "tiempo")
            return
        self.combo_t -= dt
        if self.combo_t <= 0:
            self.combo = 0

    def sumar_tiempo(self, s):
        self.reloj = min(S.SUSTI_RELOJ_TOPE, self.reloj + s)
        n = self.mas_tiempo[0] + s if self.mas_tiempo else s
        self.mas_tiempo = [n, 1.2]

    def _jalones(self, dt):
        """Las notas de voz que están jalando arrastran a Chais hacia ellas."""
        p = self.player
        if p.riding:
            return
        for m in self.monsters:
            a = m.ataque
            if isinstance(m, Atrayente) and a and a["fase"] == "jala":
                dx, dy = m.x - p.x, m.y - p.y
                d = math.hypot(dx, dy) or 1
                if m.radius + 18 < d < S.ATRAE_ALCANCE:
                    k = S.ATRAE_FUERZA * dt
                    p.x, p.y = self.world.move(p.x, p.y, dx / d * k, dy / d * k, p.radius)

    def _en_eco(self):
        p = self.player
        return any(math.hypot(e["x"] - p.x, e["y"] - p.y) < S.ECO_RADIO for e in self.ecos)

    def _peligros(self, dt):
        """Mensajes de la Cadena, ecos del Megáfono, lluvia de capturas y destello."""
        for b in self.balas:
            b["t"] += dt
            b["x"] += b["vx"] * dt
            b["y"] += b["vy"] * dt
            if b["t"] > 2.2 or self.world.blocked(b["x"], b["y"], 4):
                b["vivo"] = False
                continue
            for q in self.jugadores:
                if q.caido <= 0 and math.hypot(b["x"] - q.x, b["y"] - q.y) < 14 + q.radius:
                    b["vivo"] = False
                    if not q.riding:
                        with self._como(q):
                            self._herir(S.REENVIO_DANO, b["x"] - b["vx"], b["y"] - b["vy"])
                    break
        self.balas = [b for b in self.balas if b.get("vivo", True)]
        for e in self.ecos:
            e["t"] -= dt
        self.ecos = [e for e in self.ecos if e["t"] > 0]
        for c in self.caidas:
            c["t"] -= dt
            if c["t"] <= 0:
                self.effects.append({"type": "polvo", "x": c["x"], "y": c["y"], "t": 0.0})
                self.sonar("hit", c["x"], c["y"])
                for q in self.jugadores:
                    if (q.caido <= 0 and not q.riding
                            and math.hypot(c["x"] - q.x, c["y"] - q.y) < S.LLUVIA_RADIO + q.radius):
                        with self._como(q):
                            self._herir(S.LLUVIA_DANO, c["x"], c["y"])
        self.caidas = [c for c in self.caidas if c["t"] > 0]
        for o in self.ondas + self.pisotones:
            o["t"] += dt
        self.ondas = [o for o in self.ondas if o["t"] < 0.5]
        self.pisotones = [o for o in self.pisotones if o["t"] < 0.4]
        self.secreto.update(dt)
        for q in self.jugadores:
            q.capi_cd = max(0.0, q.capi_cd - dt)
            q.capi_aplasta = max(0.0, q.capi_aplasta - dt)
            if q.capi_trans > 0:
                antes = q.capi_trans
                q.capi_trans = max(0.0, q.capi_trans - dt)
                if antes > S.CAPI_TRANS / 2 >= q.capi_trans:       # ¡puf!: nube de humo y aparece el capibara
                    self.particulas.nube(q.x, q.y, 100)
                    self.shake = max(self.shake, 0.5)
                    self.audio.play("tiger")
            if q.capi_salto > 0:
                q.capi_salto = max(0.0, q.capi_salto - dt)
                if q.capi_salto == 0:
                    self._aterriza(q)
            if q.capi > 0:
                q.capi = max(0.0, q.capi - dt)
                if q.capi == 0:
                    self.particulas.nube(q.x, q.y, 80)
                    self.audio.play("toc")
            q.se_acaba = self._parpadea(q)
        self.encandila = max(0.0, self.encandila - dt)

    def _herir(self, n, x=None, y=None):
        p = self.player
        p.damage(n)
        if x is not None:
            self._golpe_desde(x, y)
        self.audio.play("hurt")
        self.float_text(p.x, p.y, 70, f"-{n}", (255, 130, 80))

    def _formularios(self, dt):
        for fo in self.formularios:
            fo["t"] += dt
        if self.derrotados >= self.prox_formulario:
            self.prox_formulario += S.FORMULARIO_CADA
            if len(self.formularios) < 2:
                x, y = self._punto_lejos(110, 230)
                self.formularios.append({"x": x, "y": y, "t": 0.0})
                self.toast("¡Apareció un FORMULARIO! Recógelo y elige una mejora", 3, (140, 230, 255))
                self.audio.play("source")
        for fo in self.formularios:
            quien = next((q for q in self.jugadores if q.caido <= 0 and not q.riding and not self._quieto(q)
                          and math.hypot(fo["x"] - q.x, fo["y"] - q.y) < 36), None)
            if quien:
                self.formularios.remove(fo)
                oferta = quien.mejoras.ofrecer(quien.pj)
                if oferta and self.coop:
                    self.elecciones[id(quien)] = Eleccion(self, oferta, quien.mejoras, quien)
                elif oferta:
                    self.eleccion = Eleccion(self, oferta)
                self.audio.play("pickup")
                break
        for q in self.jugadores:
            e = self.elecciones.get(id(q))
            if e:
                e.t += dt
                q.invul = max(q.invul, 0.2)                # en su burbuja nada le hace daño
                if e.t >= S.ELECCION_TIEMPO:
                    self._elegir_mejora(q, e.oferta[e.sel])

    def _iman(self, dt):
        n = self._mej("iman")
        if not n:
            return
        p, r = self.player, 70 + 90 * n
        for it in self.pickups:
            d = math.hypot(it.x - p.x, it.y - p.y)
            if it.active and it.kind in ("heyfit", "planchas") and 24 < d < r:
                paso = min(d, 380 * dt)
                it.x += (p.x - it.x) / d * paso
                it.y += (p.y - it.y) / d * paso

    def _animar_final(self, dt):
        e, p = self.ending, self.player
        if e["fin"] == "meta":
            self.luz += (1.0 - self.luz) * min(1.0, dt * 1.2)
            for q in self.confeti:
                q["vz"] -= 520 * dt
                q["x"] += q["vx"] * dt
                q["y"] += q["vy"] * dt
                q["z"] = max(0.0, q["z"] + q["vz"] * dt)
                q["giro"] += q["w"] * dt
        elif e["fin"] == "sueño":
            if e["t"] - dt < SUENO_SIENTA <= e["t"]:
                self.effects.append({"type": "polvo", "x": p.x, "y": p.y, "t": 0.0})
                self.audio.play("toc")
            for m in self.monsters:
                dx, dy = p.x - m.x, p.y - m.y
                d = math.hypot(dx, dy) or 1
                m.anim_t += dt * 0.7
                if d > m.radius + 60:
                    paso = m.speed * 0.6 * dt
                    m.x, m.y = m.x + dx / d * paso, m.y + dy / d * paso
                    m.andando = True
                    m._girar(dx, dy, min(1.0, dt * 6))

    def _elegir_musica(self, frac):
        poder = any(self.poder_activo(q) or q.dorado > 0 for q in self.jugadores)
        jefe = ("tigre" if self.jefe == "tigre" else "susti_jefe") if self.partes_jefe() else "susti"
        n = "poder" if poder else jefe
        self._musica[0] = n
        self.app.musica.poner(n)

    def _ritmo(self):
        """Cada cuánto aparece un monstruo y cuántos puede haber a la vez: sube con el tiempo."""
        k = min(1.0, self.time / S.SUSTI_RAMPA)
        cada = S.SUSTI_CADA[0] + (S.SUSTI_CADA[1] - S.SUSTI_CADA[0]) * k
        tope = int(S.SUSTI_TOPE[0] + (S.SUSTI_TOPE[1] - S.SUSTI_TOPE[0]) * k)
        if self.coop:
            cada, tope = cada / S.COOP_HORDA, int(tope * S.COOP_HORDA)
        return cada, tope

    def _horda(self, dt):
        if self.modo == "meta" and self.derrotados >= self.meta:
            self._terminar(True, "meta")
            return
        if self.jefe and not self.partes_jefe():
            self._jefe_caido()
        sig = self.siguiente
        agotada = self.modo == "meta" and self.por_salir <= 0
        if sig and not self.jefe and (self.derrotados >= sig[1] or agotada):
            self._llega_jefe(self.pendientes.pop(0)[0])
            return
        if agotada and not self.pendientes and not self.jefe and not self.tigre_salio:
            self.tigre_salio = True
            self._llega_jefe("tigre")
            return
        if self.monsters:
            self._acercar(dt)
            self._caminos(dt)
        self.viral_t -= dt
        cada, tope = self._ritmo()
        self.aparece_t -= dt
        if self.aparece_t > 0 or agotada:
            return
        self.aparece_t = 0.2 if self.primeros > 0 else cada
        self.primeros -= 1
        normales = sum(1 for m in self.monsters if not (m.tiger or getattr(m, "es_jefe", False)))
        if normales < tope:
            viral = self.viral_t <= 0 and not any(getattr(m, "viral", False) for m in self.monsters)
            self._aparecer(("viral" if viral else "monstruo", self._miembros()))
            if viral:
                self.viral_t = S.VIRAL_CADA
            if self.por_salir is not None:
                self.por_salir -= 1

    def _llega_jefe(self, jefe):
        self.jefe = jefe
        self._aparecer(("jefe", jefe))
        self.cartel = (JEFES[jefe], SUB_JEFE[jefe], (255, 120, 100), 0.0)
        self.audio.play("gong")

    def _jefe_caido(self):
        bono = 500 if self.jefe == "tigre" else 300
        self.puntos += bono
        self.sumar_tiempo(S.SUSTI_TIEMPO_JEFE)
        self.toast(f"¡{JEFES[self.jefe]} cayó! +{bono} puntos  +{S.SUSTI_TIEMPO_JEFE} s  ¡CAOS lleno!", 3, (170, 255, 190))
        self._llenar_caos()
        if self.modo == "infinito":
            orden = ["cadena", "megafono", "captura", "tigre"]
            nuevo = orden[(orden.index(self.jefe) + 1) % 4]
            if self.jefe == "tigre":
                self.mult += S.SUSTI_SUBE_VIDA
            self.pendientes.append((nuevo, self.derrotados + S.SUSTI_JEFE_CADA * self.n_jugadores))
        self.jefe, self.desde = None, self.derrotados
        for it in self.pickups:
            it.active = True

    def _llenar_caos(self):
        """Premio por bajar a un jefe: la barra de CAOS de todos queda llena."""
        for q in self.jugadores:
            if self.poder_activo(q) or self.barra_poder(q)[0] >= 1:
                continue
            if q.pj == "chais":
                self.amanecida = 1.0
            else:
                q.capi_barra = 1.0
            q.caos_desde = self.time
        self.audio.play("pickup")

    def _acercar(self, dt):
        """Último recurso: si un monstruo lleva rato sin acercarse (atascado) y no se ve en pantalla,
        reaparece por otro lado, también fuera de la vista."""
        self.lejos_t -= dt
        if self.lejos_t > 0:
            return
        self.lejos_t = 2.0
        for m in self.monsters:
            if isinstance(m, (Megafono,)) or (isinstance(m, Eslabon) and not m.cabeza):
                continue
            d = min(math.hypot(m.x - q.x, m.y - q.y) for q in self.jugadores)
            if d < getattr(m, "mejor_d", 1e9) - 40 or d < 200:
                m.mejor_d, m.sin_avance = d, 0.0
            else:
                m.sin_avance = getattr(m, "sin_avance", 0.0) + 2.0
            if (m.sin_avance >= S.SUSTI_ATASCO or d > 1100) and not self._en_vista(m.x, m.y):
                x, y = self._punto_oculto()
                if x is None:
                    continue
                if isinstance(m, Eslabon):
                    for e in m.cadena:
                        e.x, e.y = x, y
                m.x, m.y, m.sin_avance, m.mejor_d = x, y, 0.0, 1e9

    def _caminos(self, dt):
        self.caminos_t = getattr(self, "caminos_t", 0.0) - dt
        if self.caminos_t <= 0:
            self.caminos_t = 0.35
            self.world.flujo.actualizar(self.player.x, self.player.y)
            if self.coop:
                self.flujos[id(self.player2)].actualizar(self.player2.x, self.player2.y)

    def _en_vista(self, x, y):
        for cam in ([self.cam, self.cam2] if self.coop else [self.cam]):
            q = cam.project(x, y, 30)
            if q and -60 < q[0] < cam.w + 60 and -60 < q[1] < cam.h + 60:
                return True
        return False

    def _punto_oculto(self):
        for _ in range(12):
            x, y = self._punto_lejos(*S.SUSTI_APARECE)
            if not self._en_vista(x, y):
                return x, y
        return None, None

    def _miembros(self):
        t, r = self.time, self.rnd.random()
        tipo = "voz" if t > 45 and r < 0.15 else "captura" if t > 15 and r < 0.4 else "audio"
        return self.rnd.randint(3, min(6, 3 + int(t // 60))), tipo

    def _punto_lejos(self, cerca=420, lejos=700):
        p = self.player
        if self.coop:
            p = self.rnd.choice([q for q in self.jugadores if q.caido <= 0] or self.jugadores)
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
        if tipo == "viral":
            nuevos = [Viral(x, y, dato[0], self.mult * S.SUSTI_VIDA_NORMAL)]
            self.toast("¡Apareció un VIRAL dorado!", 2.5, (255, 220, 90))
        elif tipo == "monstruo":
            clase = {"captura": Embestidora, "voz": Atrayente}.get(dato[1], Monster)
            m = clase(x, y, dato[0])
            m.max_hp = m.hp = m.max_hp * self.mult * S.SUSTI_VIDA_NORMAL
            nuevos = [m]
        elif dato == "cadena":
            cadena = []
            nuevos = [Eslabon(x, y + i * 4, cadena, self.mult * self.mult_jefe) for i in range(S.ESLABONES)]
        elif dato == "megafono":
            nuevos = [Megafono(x, y, self.mult * self.mult_jefe)]
        elif dato == "captura":
            nuevos = [CapturaViral(x, y, 3, self.mult * self.mult_jefe)]
        else:
            t = Monster(x, y, 6, tiger=True)
            t.max_hp = t.hp = t.max_hp * self.mult * self.mult_jefe
            nuevos = [t]
        if tipo == "jefe":
            self.audio.play("tiger")
            self.shake = 0.6
        for m in nuevos:
            m.caza = m.warned = True
            self.monsters.append(m)
        self.effects.append({"type": "altavoz", "x": x, "y": y, "t": 0.0})

    def _encerrar(self, dt):
        """A media vida, el Tigre enfurece y encierra al jugador más cercano con sus cachorros (una vez por pelea)."""
        if self.encierro is not None:
            self.encierro.update(dt)
            if not self.encierro.vivo:
                self.encierro = None
            return
        if self.jefe != "tigre" or self.encierro_usado:
            return
        t = next((m for m in self.monsters if m.tiger and not m.mini and m.alive), None)
        en_pie = [q for q in self.jugadores if q.caido <= 0]
        if t is None or not en_pie or t.hp > t.max_hp * S.ENCIERRO_UMBRAL:
            return
        self.encierro_usado = True
        quien = min(en_pie, key=lambda q: math.hypot(q.x - t.x, q.y - t.y))
        self.encierro = Encierro(self, t, quien)

    def _objetivo(self, m):
        if self.encierro is not None:
            o = self.encierro.objetivo(m)
            if o is not None:
                return o
        return super()._objetivo(m)

    def _procesar_monstruo(self, m, dt, obj):
        if self.encierro is not None and self.encierro.controla(m):     # saltando o rondando el círculo
            m.tick_speech(dt)
            m.flash = max(0.0, m.flash - dt)
            return
        if self.encierro is not None and not self.coop:
            obj = self.encierro.objetivo(m) or obj
        super()._procesar_monstruo(m, dt, obj)

    def _dano_tigre(self, m):
        """En el SUSTI, el Tigre enfurecido (y sus cachorros) pega un poco más fuerte."""
        return self.final.dano(m) * (S.FURIA_DANO if m.furia else 1.0)

    def _golpe_tigre(self, m, tipo, dato):
        p = self.player
        if tipo == "grito":
            self._grito(m)
            if math.hypot(p.x - m.x, p.y - m.y) < S.MEGAFONO_ALCANCE + 80:
                self.ecos.append({"x": p.x, "y": p.y, "t": S.ECO_DUR})
            else:
                self.ecos.append({"x": m.x + dato[0] * 240, "y": m.y + dato[1] * 240, "t": S.ECO_DUR})
        elif tipo == "reenvio":
            base = math.atan2(dato[1], dato[0])
            for k in (-1, 0, 1):
                a = base + math.radians(S.REENVIO_ABANICO) * k
                self.balas.append({"x": m.x + math.cos(a) * 20, "y": m.y + math.sin(a) * 20, "t": 0.0,
                                   "vx": math.cos(a) * S.REENVIO_VEL, "vy": math.sin(a) * S.REENVIO_VEL})
            self.sonar("seed", m.x, m.y)
        elif tipo == "pulso":
            self.ondas.append({"x": m.x, "y": m.y, "t": 0.0})
            self.sonar("wave", m.x, m.y)
            dx, dy = p.x - m.x, p.y - m.y
            d = math.hypot(dx, dy) or 1
            if d < S.PULSO_RADIO + p.radius and not p.riding:
                self._herir(S.PULSO_DANO, m.x, m.y)
                self._empujar(dx / d, dy / d, 140)
        elif tipo == "lluvia":
            puntos = [(p.x, p.y)]
            a0 = self.rnd.uniform(0, math.tau)
            for i in range(dato - 1):
                a = a0 + i * math.tau / (dato - 1)
                r = self.rnd.uniform(80, 190)
                puntos.append((p.x + math.cos(a) * r, p.y + math.sin(a) * r))
            for x, y in puntos:
                if not self.world.blocked(x, y, 8):
                    self.caidas.append({"x": x, "y": y, "t": S.LLUVIA_AVISO})
        elif tipo == "flash":
            self.encandila = S.FLASH_DUR
            self.sonar("obturador", m.x, m.y)
            self.float_text(m.x, m.y, m.height + 10, "¡CLIC!", (255, 255, 255))
        elif tipo == "embiste":
            p = self.player
            if not p.riding:
                p.damage(S.EMBISTE_DANO)
                self.particulas.impacto(p.x, p.y, p.height * 0.5, (255, 140, 110), 10)
                self._golpe_desde(m.x, m.y)
                self._empujar(*dato, 90)
                self.audio.play("hurt")
                self.float_text(p.x, p.y, 70, f"-{S.EMBISTE_DANO}", (255, 130, 80))
        elif tipo == "llamar" and len(self.monsters) < 14 and (self.por_salir is None or self.por_salir > 0):
            for lado in (-1, 1):
                if self.por_salir is not None:
                    if self.por_salir <= 0:
                        break
                    self.por_salir -= 1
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
        self.particulas.grito(m.x, m.y, m.ataque["u"], S.MEGAFONO_ALCANCE)
        self.sonar("seed", m.x, m.y)
        self.shake = max(self.shake, 0.3)
        if m.en_cono(p.x, p.y) and not p.riding:
            p.damage(S.MEGAFONO_DANO)
            self.particulas.impacto(p.x, p.y, p.height * 0.5, (255, 200, 120), 10)
            self._golpe_desde(m.x, m.y)
            self._empujar(*m.ataque["u"], 80)
            self.audio.play("hurt")
            self.float_text(p.x, p.y, 70, f"-{S.MEGAFONO_DANO}", (255, 130, 80))

    def _update_planchas(self, dt):
        """Como siempre, pero en la AMANECIDA (o con grapas) las planchas atraviesan."""
        for pl in self.planchas:
            dueno = getattr(pl, "dueno", None) or self.player
            dano = S.PLANCHA_DAMAGE * (1 + 0.3 * self._mej("bond", dueno)) * (S.DORADO_DANO if getattr(pl, "oro", False) else 1) * getattr(pl, "dano_x", 1)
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
                    m.hit(dano)
                    m.ultimo = getattr(pl, "dueno", None)
                    self.float_text(m.x, m.y, m.height, f"-{int(dano)}", (255, 255, 255))
                    self.sonar("hit", m.x, m.y)
                    n = self._mej("pesada", dueno)
                    if n and not (m.tiger or getattr(m, "es_jefe", False)):
                        v = math.hypot(pl.vx, pl.vy) or 1
                        m.x, m.y = self.world.move(m.x, m.y, pl.vx / v * 22 * n, pl.vy / v * 22 * n, 10)
                        m.stun = max(m.stun, 0.12 * n)
                if pasa is None:
                    pl.alive = False
                    break
                pasa.add(id(m))
                if getattr(pl, "pelota", False):
                    self._rebote(pl, pasa)
                if hasattr(pl, "perfora"):
                    pl.perfora -= 1
                    if pl.perfora < 0:
                        pl.alive = False
                        break
        self.planchas = [pl for pl in self.planchas if pl.alive]

    @property
    def multiplicador(self):
        """Puntos: el combo suma 10 % por derrota seguida (tope ×3); la AMANECIDA duplica y los demás poderes,
        mientras duran, dan ×1.5 (si hay dos activos vale el mayor)."""
        k = min(S.COMBO_TOPE, 1 + 0.1 * max(0, self.combo - 1))
        poder = 2.0 if self.amanece > 0 else 1.0
        if any(q.pj != "chais" and self.poder_activo(q) for q in self.jugadores):
            poder = max(poder, S.PODER_PUNTOS)
        return k * poder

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
        if not m.tiger:
            self.particulas.desmentido(m.x, m.y, m.height, (255, 220, 110) if getattr(m, "viral", False) else (140, 220, 255))
        self.sonar("cure", m.x, m.y)
        n = self._cuenta(m)
        self.hitstop = S.HITSTOP_JEFE if n and (m.tiger or getattr(m, "es_jefe", False)) else S.HITSTOP
        self.derrotados += n
        viral = getattr(m, "viral", False)
        if n:
            self.combo = self.combo + 1 if self.combo_t > 0 else 1
            self.combo_t = self.ventana
            self.ultimo = (m.x, m.y)
            self.mejor_combo = max(self.mejor_combo, self.combo)
            pts = int((S.VIRAL_PUNTOS if viral else m.valor * 10) * self.multiplicador)
            self.puntos += pts
            gana = S.SUSTI_TIEMPO_KILL * (S.COOP_TIEMPO_KILL if self.coop else 1) + 0.3 * self._equipo("reloj")
            if self.modo == "infinito":
                gana *= max(0.3, 1 - self.derrotados / 500)
            self.sumar_tiempo(S.VIRAL_TIEMPO if viral else round(gana, 1))
            if self.combo % 10 == 0:
                self.sumar_tiempo(S.COMBO_TIEMPO)
                self.toast(f"¡COMBO x{self.combo}! +{S.COMBO_TIEMPO} s", 1.6, (255, 220, 120), nivel="personal")
            self.float_text(m.x, m.y, m.height * 0.6, f"+{pts}", (255, 220, 90) if viral else (160, 230, 255))
        quien = getattr(m, "ultimo", None)
        if quien not in self.jugadores:
            quien = self.player if self.player in self.jugadores else self.jugadores[0]
        if n and not self.poder_activo(quien):
            extra = n / S.AMANECIDA_LLENA * (1 + 0.3 * self._mej("cafe", quien))
            if quien.pj == "chais":
                lleno = self.amanecida >= 1
                self.amanecida = min(1.0, self.amanecida + extra)
                listo = self.amanecida >= 1 and not lleno
            else:
                lleno = quien.capi_barra >= 1
                quien.capi_barra = min(1.0, quien.capi_barra + extra)
                listo = quien.capi_barra >= 1 and not lleno
            if listo:
                quien.caos_desde = self.time
                self.audio.play("pickup")
        self.effects.append({"type": "polvo", "x": m.x, "y": m.y, "t": 0.0})
        r = self.rnd.random()
        if r < S.SUSTI_SUELTA_PLANCHAS:
            self.pickups.append(Pickup("planchas", m.x, m.y, respawn=False))
        elif r < S.SUSTI_SUELTA_PLANCHAS + 0.08:
            self.pickups.append(Pickup("heyfit", m.x, m.y, respawn=False))
        if isinstance(m, CapturaViral) and m.nivel > 1:
            for lado in (-1, 1):
                x, y = self.world.nearest_free(m.x + lado * m.radius, m.y, 16)
                c = CapturaViral(x, y, m.nivel - 1, self.mult * self.mult_jefe)
                c.familia = m.familia
                m.familia.append(c)
                c.caza = c.warned = True
                c.stun = 0.4
                self.monsters.append(c)
            self.float_text(m.x, m.y, m.height, "¡SE VIRALIZÓ!", (255, 120, 120))
        if m.tiger and n:
            self.shake = 0.5

    def _terminar(self, gano, causa="meta"):
        if self.ending:
            return
        bono = int(self.reloj * S.SUSTI_BONO_TIEMPO) if gano else 0
        self.puntos += bono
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
                          "jugadores": self.n_jugadores, "personajes": self.personajes, "causa": causa, "combo": self.mejor_combo, "bono": bono}
        self.ending = {"win": gano, "reason": "susti", "t": 0.0, "causa": causa, "fin": "meta" if gano else causa}
        self.shake = 0.6
        self.fp, self.eleccion, self.elecciones = False, None, {}
        self.balas, self.caidas, self.encandila = [], [], 0.0
        if causa == "tiempo":
            self.audio.play("alarma")
        if gano:
            x, y = self.ultimo
            self.confeti = [{"x": x, "y": y, "z": 40.0, "vx": self.rnd.uniform(-170, 170),
                             "vy": self.rnd.uniform(-170, 170), "vz": self.rnd.uniform(280, 560),
                             "giro": self.rnd.uniform(0, 360), "w": self.rnd.uniform(-720, 720)} for _ in range(60)]
        self.app.musica.parar(600)
        if causa != "tiempo":
            self.audio.play("win" if gano else "lose")

    def _terminar_salida(self):
        if self.salida["tipo"] == "rebobinar":
            self.app.change(SustiScene(self.app, self.modo, jugadores=self.n_jugadores, personajes=self.personajes), TR.Entrada("destello", 0.4))
        else:
            self.app.go_title(TR.Entrada("iris", 0.6), "susti")

    def _update_bus(self, dt):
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
        if self.eleccion:
            self.eleccion.draw(surf)

    def _draw_player(self, surf, cam):
        self._dibujar_jugador(surf, cam)
        p = self.player
        if self._quieto(p) and not self.ending:          # burbuja mientras elige su mejora
            alto = 110 if p.capi > 0 else p.height + 20
            pie, cabeza = cam.project(p.x, p.y, -6), cam.project(p.x, p.y, alto)
            if pie and cabeza:
                h = max(8, int(pie[1] - cabeza[1]))
                w = int(h * 0.8)
                pulso = 1 + 0.04 * math.sin(self.time * 6)
                burbuja = pygame.Surface((int(w * pulso), int(h * pulso)), pygame.SRCALPHA)
                pygame.draw.ellipse(burbuja, (140, 230, 255, 75), burbuja.get_rect())
                pygame.draw.ellipse(burbuja, (220, 250, 255, 235), burbuja.get_rect(), 3)
                pygame.draw.ellipse(burbuja, (255, 255, 255, 150),
                                    (burbuja.get_width() * 0.2, burbuja.get_height() * 0.12, w * 0.18, h * 0.1))
                surf.blit(burbuja, burbuja.get_rect(center=(int(pie[0]), int((pie[1] + cabeza[1]) / 2))))

    def _dibujar_jugador(self, surf, cam):
        e = self.ending
        p = self.player
        if p.capi > 0 and not e:
            k_trans = 1 - p.capi_trans / S.CAPI_TRANS if p.capi_trans > 0 else 1.0
            if k_trans < 0.5:                                  # Crackpi gira y se infla antes del ¡puf!
                k = k_trans / 0.5
                base = self.sprites.crackpi["frente"][0]
                img = pygame.transform.rotate(base, math.sin(k * 18) * 25 * k)
                img = img.copy()
                img.fill((int(140 * k), int(140 * k), int(160 * k)), special_flags=pygame.BLEND_RGB_ADD)
                draw_shadow(surf, cam, p.x, p.y, 14 + 16 * k)
                blit_billboard(surf, cam, img, p.x, p.y, 0, p.height * (1 + 0.6 * k))
                return
            draw_shadow(surf, cam, p.x, p.y, 30)
            hoja = self.sprites.capibara[vista(cam, p.x, p.y, p.mira)]
            if p.capi_salto > 0:
                img = hoja[1 + int(p.capi_salto * 40) % 2]         # pataleando en el aire
            elif p.moving:
                img = hoja[1 + int(p.anim_t * 8) % 2]
            else:
                img = hoja[int(self.time * 3) % 3 if p.capi_cd > 0 else 0]
            alto = 100
            if k_trans < 1:                                    # sale de la nube creciendo y se pasa un poco
                g = (k_trans - 0.5) / 0.5
                alto *= 0.3 + 0.7 * g + 0.3 * math.sin(g * math.pi)
            if getattr(p, "se_acaba", False):
                img = img.copy()
                img.fill((170, 170, 170), special_flags=pygame.BLEND_RGB_ADD)
            if p.capi_aplasta > 0:
                img = pygame.transform.scale(img, (int(img.get_width() * 1.25), int(img.get_height() * 0.8)))
                alto *= 0.8
            z = math.sin(math.pi * (1 - p.capi_salto / S.CAPI_SALTO)) * 46 if p.capi_salto > 0 else 0
            r = blit_billboard(surf, cam, img, p.x, p.y, z, alto)
            if r and p.speech_t <= 0:                          # el globo de diálogo va en ese mismo lugar
                t = self.fonts.get(13, True).render("¡CAPIBARA!", True, (255, 255, 255))
                bg = t.get_rect(midbottom=(r.centerx, r.top - 2)).inflate(6, 2)
                pygame.draw.rect(surf, (40, 90, 160), bg, border_radius=4)
                surf.blit(t, t.get_rect(center=bg.center))
            return
        if not e or e["fin"] == "tiempo":
            return super()._draw_player(surf, cam)
        p = self.player
        draw_shadow(surf, cam, p.x, p.y, 12)
        _, celebra, sueno = self.sprites.de(p.pj)
        if e["fin"] == "meta":
            blit_billboard(surf, cam, celebra[int(e["t"] * 6) % len(celebra)], p.x, p.y, 0, p.height)
            return
        img, dx = cuadro_sueno(sueno, e["t"])
        r = blit_billboard(surf, cam, img, p.x + dx, p.y, 0, p.height)
        self._rects_sueno = getattr(self, "_rects_sueno", {})
        self._rects_sueno[id(p)] = r

    def _brillo(self, r, color=None):
        """Halo de una luz (gris para la máscara de la noche; de color para sumarlo encima), en caché."""
        r = max(3, min(120, int(r)))
        clave = (r, color)
        if not hasattr(self, "_brillos"):
            self._brillos = {}
        if clave not in self._brillos:
            s = pygame.Surface((2 * r, 2 * r))
            tope = (210, 200, 180) if color is None else tuple(int(c * 0.55) for c in color)
            for i in range(min(r, 32), 0, -1):
                k = i / min(r, 32)
                pygame.draw.circle(s, tuple(int(c * (1 - k) ** 1.6) for c in tope), (r, r), max(1, int(r * k)))
            self._brillos[clave] = s
        return self._brillos[clave]

    def _post_mundo(self, surf):
        """Noche cerrada: sólo se ve cerca de Chais y el brillo de los monstruos; la AMANECIDA trae el alba."""
        k = self.luz
        base = tuple(int(a + (b - a) * k) for a, b in zip(NOCHE, ALBA))
        if self._mascara.get_size() != surf.get_size():
            self._mascara = pygame.Surface(surf.get_size())
            self._vineta = _vineta(surf.get_size())
        m = self._mascara
        m.fill(base)
        if k < 0.9:
            m.blit(self._vineta, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        cam, p = self.cam, self.player
        for mo in self.monsters:
            q = cam.project(mo.x, mo.y, mo.height * 0.5)
            if q and -120 < q[0] < S.WIDTH + 120 and -120 < q[1] < S.HEIGHT + 120:
                ojo = self._ojo_oro if getattr(mo, "viral", False) else self._ojo
                m.blit(ojo, ojo.get_rect(center=(int(q[0]), int(q[1]))), special_flags=pygame.BLEND_RGB_MAX)
        for fo in self.formularios:
            q = cam.project(fo["x"], fo["y"], 20)
            if q:
                m.blit(self._ojo_celeste, self._ojo_celeste.get_rect(center=(int(q[0]), int(q[1]))),
                       special_flags=pygame.BLEND_RGB_MAX)
        c = (S.WIDTH // 2, int(S.HEIGHT * 0.62)) if cam.fp else cam.project(p.x, p.y, 30)
        if c:
            m.blit(self._halo, self._halo.get_rect(center=(int(c[0]), int(c[1]))), special_flags=pygame.BLEND_RGB_MAX)
        for x, y, r, color in self.world.luces:              # ventanas, faroles y escaleras encendidas
            g = self._brillo(r * 2.2)
            m.blit(g, g.get_rect(center=(int(x), int(y))), special_flags=pygame.BLEND_RGB_MAX)
        surf.blit(m, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        for x, y, r, color in self.world.luces:
            if color is not None:
                g = self._brillo(r, color)
                surf.blit(g, g.get_rect(center=(int(x), int(y))), special_flags=pygame.BLEND_RGB_ADD)
        self._draw_peligros(surf)
        if self.encierro is not None:
            self.encierro.draw(surf)
        for fo in self.formularios:
            dibujar_formulario(self, surf, fo, self._hoja)
        if self.encandila > 0 and S.DESTELLOS:
            blanco = pygame.Surface((S.WIDTH, S.HEIGHT))
            blanco.fill((255, 255, 255))
            blanco.set_alpha(int(210 * self.encandila / S.FLASH_DUR))
            surf.blit(blanco, (0, 0))
        if self.ending:
            self._efectos_final(surf)

    def _draw_peligros(self, surf):
        cam = self.cam
        for e in self.ecos:
            a = min(1.0, e["t"] / 0.5)
            self._circulo(e["x"], e["y"], S.ECO_RADIO, (int(255 * a), int(170 * a), int(60 * a)), 3, surf)
            self._circulo(e["x"], e["y"], S.ECO_RADIO * (0.3 + 0.6 * ((self.time * 1.3) % 1)), (255, 200, 120), 2,
                          surf)
        for c in self.caidas:
            k = c["t"] / S.LLUVIA_AVISO
            col = (255, 60, 60) if int(c["t"] * 10) % 2 else (255, 255, 255)
            self._circulo(c["x"], c["y"], S.LLUVIA_RADIO, col, 3, surf)
            if k < 1:
                self._circulo(c["x"], c["y"], max(4, S.LLUVIA_RADIO * (1 - k)), (255, 160, 160), 2, surf)
            if c["t"] < 0.35:
                blit_billboard(surf, cam, self._captura_img, c["x"], c["y"], 260 * c["t"] / 0.35, 40)
        for o in self.ondas:
            r = S.PULSO_RADIO * min(1.0, o["t"] / 0.25)
            self._circulo(o["x"], o["y"], r, (255, 220, 120), 5, surf)
        self.secreto.draw_post(surf)
        for o in self.pisotones:
            k = min(1.0, o["t"] / 0.2)
            self._circulo(o["x"], o["y"], o["r"] * k, (130, 200, 255), 6, surf)
            self._circulo(o["x"], o["y"], o["r"] * k * 0.7, (220, 240, 255), 3, surf)
        for b in self.balas:                              # audios reenviados de la Cadena: globo con play y onda
            cuadro = int(b["t"] * 10) % 2
            vuela = math.sin(b["t"] * 14) * 3
            for k, atras in enumerate((0.09, 0.05)):        # estela: el mismo globo, más tenue, donde estuvo
                img = _bala(cuadro, 70 + 50 * k)
                blit_billboard(surf, cam, img, b["x"] - b["vx"] * atras, b["y"] - b["vy"] * atras, 22, 22, anchor="center",
                               cache=True)
            draw_shadow(surf, cam, b["x"], b["y"], 9)
            blit_billboard(surf, cam, _bala(cuadro), b["x"], b["y"], 22 + vuela, 26, anchor="center", cache=True)

    def _efectos_final(self, surf):
        e, cam, p = self.ending, self.cam, self.player
        t = e["t"]
        q = cam.project(p.x, p.y, 30)
        if e["fin"] == "meta":
            if not hasattr(self, "_sol"):
                self._sol = _sol()
            self._sol.set_alpha(int(255 * min(1.0, t / 2.2)))
            surf.blit(self._sol, self._sol.get_rect(center=(int(S.WIDTH * 0.86), -40 + int(60 * min(1.0, t / 3)))))
            for c in self.confeti:
                img = pygame.transform.rotate(self.sprites.plancha, c["giro"])
                blit_billboard(surf, cam, img, c["x"], c["y"], c["z"], 12, anchor="center")
        elif e["fin"] == "sueño" and q:
            k = min(1.0, max(0.0, (t - 0.3) / 2.0))
            radio = int(760 - 620 * k)
            velo = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
            alfa = int(240 * min(1.0, t / 0.5))
            velo.fill((0, 0, 0, alfa))
            centro = (int(q[0]), int(q[1]))
            for i in range(6, -1, -1):
                pygame.draw.circle(velo, (0, 0, 0, int(alfa * i / 7)), centro, radio + i * 14)
            surf.blit(velo, (0, 0))
            for r in getattr(self, "_rects_sueno", {}).values():
                if r and t > SUENO_DORMIDO:
                    zetas(surf, self.fonts, (r.centerx + r.w // 3, r.top + r.h // 4), t - SUENO_DORMIDO, r.h / 60)
                    moco(surf, (r.x + int(r.w * 0.56), r.y + int(r.h * 0.6)), t - SUENO_DORMIDO, r.h / 60)
        elif e["fin"] == "tiempo":
            k = min(1.0, max(0.0, (t - 0.6) / 0.9))
            if k > 0:
                gris = pygame.transform.grayscale(surf)
                gris.set_alpha(int(255 * k))
                surf.blit(gris, (0, 0))

    def _hud(self, surf):
        f, p = self.fonts, self.player
        ui.panel(surf, (12, 12, 330, 176))
        t = math.ceil(self.reloj)
        apuro = self.reloj < 15
        col = (255, 90, 80) if apuro and int(self.time * 4) % 2 else (255, 214, 120) if apuro else (255, 255, 255)
        ui.text(surf, f, f"{t // 60}:{t % 60:02d}", (24, 16), 32, col, True)
        if self.mas_tiempo:
            ui.text(surf, f, f"+{self.mas_tiempo[0]:g} s", (108, 24), 17, (140, 255, 160), True)
        cuenta = str(self.quedan) if self.modo == "meta" else str(self.derrotados)
        ui.text(surf, f, cuenta, (330, 16), 24, S.CHAT, True, "topright")
        ui.text(surf, f, "quedan" if self.modo == "meta" else "derrotados", (330, 44), 12, (200, 220, 200), False,
                "topright")
        frac, activo = self.barra_poder(p)
        col = PERSONAJES[p.pj][2]
        HJ.carita(surf, self.sprites, p, pygame.Rect(22, 62, 72, 72), COLOR_JUGADOR[0], activo or frac >= 1)
        HJ.barra_hp(surf, f, p, pygame.Rect(104, 64, 226, 18))
        HJ.planchas(surf, f, self.sprites, p, (104, 98), self._sin_limite(p))
        HJ.barra_caos(surf, f, self.sprites, p.pj, pygame.Rect(104, 116, 226, 20), frac, activo, col, "Q", self.time)
        ui.text(surf, f, f"{self.puntos} pts  ·  Récord: {self.record}", (24, 158), 14, (210, 200, 230))
        self._hud_centro(surf)
        obj, _ = self.objective()
        ui.panel(surf, (12, S.HEIGHT - 52, 560, 40))
        ui.text(surf, f, obj, (24, S.HEIGHT - 32), 17, (255, 240, 200), True, "midleft")
        dibujar_minimapa(surf, self, f)
        self._draw_combo(surf)
        self._draw_mejoras(surf)
        self._avisos_caos(surf)
        self._draw_cartel(surf)
        if self.guia > 0:
            self._draw_guia(surf)
        else:
            self._draw_listos(surf)

    def _avisos_caos(self, surf):
        """Al llenarse la barra de CAOS, su tecla parpadea unos segundos en la esquina (y vuelve si no la usa)."""
        visible = False
        for i, q in enumerate(self.jugadores):
            frac, activo = self.barra_poder(q)
            desde = getattr(q, "caos_desde", None)
            if desde is None or frac < 1 or activo or q.caido > 0 or id(q) in self.elecciones:
                continue
            e = (self.time - desde) % HJ.AVISO_CADA
            if e >= HJ.AVISO_CAOS:
                continue
            visible = True
            x, y = (12, 198) if not self.coop else (10 if i == 0 else S.WIDTH - 10 - HJ.AVISO_W, 10)
            HJ.aviso_caos(surf, self.fonts, self.sprites, q.pj, self.tecla_poder(q), PERSONAJES[q.pj][2],
                          COLOR_JUGADOR[i], self.time, x, y, e)
        if not self.coop:
            self.avisos.y_amb = 198 + HJ.AVISO_H + 14 if visible else 196

    def _sin_limite(self, q):
        return (self.amanece > 0 and q is self.chais_q) or q.dorado > 0 or q.pj == "edy" and q.poder_t > 0

    def _sobre_mitad(self, lienzo, q):
        e = self.elecciones.get(id(q))
        if e:
            e.draw_mitad(lienzo)
        elif id(self.otro(q)) in self.elecciones:
            ui.text(lienzo, self.fonts, f"{self.otro(q).nombre.title()} está eligiendo una mejora...",
                    (lienzo.get_width() // 2, 110), 15, (140, 230, 255), True, "midtop")

    def _hud_coop(self, surf, junto=False):
        """SUSTI de a dos: arriba lo del equipo (reloj, quedan, combo, AMANECIDA y jefe); abajo, cada uno."""
        f, cx = self.fonts, S.WIDTH // 2
        caja = pygame.Rect(cx - 240, 8, 480, 86)
        ui.panel(surf, caja)
        t = math.ceil(self.reloj)
        apuro = self.reloj < 15
        col = (255, 90, 80) if apuro and int(self.time * 4) % 2 else (255, 214, 120) if apuro else (255, 255, 255)
        ui.text(surf, f, f"{t // 60}:{t % 60:02d}", (caja.x + 14, caja.y + 6), 30, col, True)
        cuenta = str(self.quedan) if self.modo == "meta" else str(self.derrotados)
        ui.text(surf, f, cuenta, (caja.right - 14, caja.y + 4), 24, S.CHAT, True, "topright")
        ui.text(surf, f, "quedan" if self.modo == "meta" else "derrotados", (caja.right - 14, caja.y + 30), 12,
                (200, 220, 200), False, "topright")
        if self.combo >= 2:
            ui.text(surf, f, f"COMBO x{self.combo}  ×{self.multiplicador:.1f}", (cx, caja.y + 8), 16, (255, 214, 120),
                    True, "midtop")
            ui.bar(surf, pygame.Rect(cx - 100, caja.y + 32, 200, 8), max(0.0, self.combo_t) / self.ventana,
                   (255, 170, 60))
        partes = self.partes_jefe()
        if partes:
            vida = sum(max(0.0, m.hp) for m in partes)
            tope = max(vida, sum(m.max_hp for m in partes))
            ui.text(surf, f, JEFES[self.jefe], (caja.x + 14, caja.y + 58), 14, (255, 150, 130), True)
            ui.bar(surf, pygame.Rect(caja.x + 170, caja.y + 60, caja.w - 184, 14), vida / tope if tope else 0, (230, 70, 70))
        elif self.siguiente:
            sig = self.siguiente
            ui.text(surf, f, f"Se acerca: {JEFES[sig[0]]}", (caja.x + 14, caja.y + 58), 14, (255, 190, 160), True)
            frac = (self.derrotados - self.desde) / max(1, sig[1] - self.desde)
            ui.bar(surf, pygame.Rect(caja.x + 250, caja.y + 61, caja.w - 264, 10), max(0.0, min(1.0, frac)),
                   (240, 150, 90))
        for i, q in enumerate(self.jugadores):
            x = 12 if i == 0 else S.WIDTH - 284
            panel = pygame.Rect(x, S.HEIGHT - 112, 272, 100)
            ui.panel(surf, panel, border=COLOR_JUGADOR[i])
            frac, activo = self.barra_poder(q)
            HJ.carita(surf, self.sprites, q, pygame.Rect(panel.x + 8, panel.y + 14, 72, 72), COLOR_JUGADOR[i],
                      activo or frac >= 1)
            ui.text(surf, f, q.nombre, (panel.x + 90, panel.y + 4), 17, COLOR_JUGADOR[i], True)
            if q.caido > 0:
                ui.text(surf, f, f"¡Dormido! {int(q.caido) + 1} s", (panel.x + 90, panel.y + 28), 15,
                        (255, 170, 120), True)
            else:
                HJ.barra_hp(surf, f, q, pygame.Rect(panel.x + 90, panel.y + 28, 172, 16))
            HJ.planchas(surf, f, self.sprites, q, (panel.x + 90, panel.y + 58), self._sin_limite(q), 15)
            HJ.barra_caos(surf, f, self.sprites, q.pj, pygame.Rect(panel.x + 90, panel.y + 74, 172, 18), frac, activo,
                          PERSONAJES[q.pj][2], self.tecla_poder(q), self.time)
        obj, _ = self.objective()
        w = min(680, f.get(16, True).size(obj)[0] + 30)
        r = pygame.Rect(S.WIDTH // 2 - w // 2, S.HEIGHT - 46, w, 34)
        ui.panel(surf, r)
        ui.text(surf, f, obj, r.center, 16, (255, 240, 200), True, "center")
        self._avisos_caos(surf)
        self._draw_cartel(surf)
        if self.guia > 0:
            self._draw_guia(surf)
        else:
            self._draw_listos(surf)

    def _draw_combo(self, surf):
        if self.combo < 2 and self.amanece <= 0:
            return
        f = self.fonts
        caja = pygame.Rect(S.WIDTH - 232, 44, 220, 74)
        ui.panel(surf, caja)
        if self.combo >= 2:
            ui.text(surf, f, "COMBO", (caja.x + 12, caja.y + 8), 14, (255, 214, 120), True)
            ui.text(surf, f, f"x{self.combo}", (caja.x + 12, caja.y + 24), 28, (255, 255, 255), True)
            ui.bar(surf, pygame.Rect(caja.x + 12, caja.bottom - 14, caja.w - 24, 7),
                   max(0.0, self.combo_t) / self.ventana, (255, 170, 60))
        ui.text(surf, f, f"×{self.multiplicador:.1f}", (caja.right - 12, caja.y + 10), 22,
                (255, 236, 160) if self.amanece > 0 else (200, 230, 255), True, "topright")
        ui.text(surf, f, "puntos" + (" (AMANECIDA)" if self.amanece > 0 else ""), (caja.right - 12, caja.y + 36),
                12, (210, 200, 230), False, "topright")

    def _draw_mejoras(self, surf):
        tomadas = self.mejoras.tomadas
        if not tomadas:
            return
        caja = pygame.Rect(S.WIDTH - 232, 126, 220, 8 + 17 * len(tomadas))
        ui.panel(surf, caja)
        for i, (nombre, n) in enumerate(tomadas):
            y = caja.y + 4 + i * 17
            ui.text(surf, self.fonts, nombre, (caja.x + 10, y), 13, (190, 230, 255), True)
            ui.text(surf, self.fonts, f"Nv {n}", (caja.right - 10, y), 13, (255, 214, 120), True, "topright")

    def _draw_guia(self, surf):
        """Lo nuevo de SUSTI en 3 cartas que aparecen al toque; cualquier tecla empieza ya."""
        f, t = self.app.fonts_menu, S.SUSTI_GUIA - self.guia
        a = min(1.0, self.guia / 0.3, t / 0.15)
        velo = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        velo.fill((8, 6, 20, int(160 * a)))
        surf.blit(velo, (0, 0))
        cartas = []
        for q in self.jugadores:
            nombre, poder, _, desc = PERSONAJES[q.pj]
            tecla = self.tecla_poder(q) + (f" · {nombre}" if self.coop else "")
            cartas.append((tecla, poder, ("Llena tu barra de CAOS derrotando monstruos. " if not self.coop else "") + desc, q.pj))
        cartas.append(("cada 25", "FORMULARIO", "Aparece una hoja celeste: tómala y elige una mejora entre 3.", "form"))
        if S.ESQUIVE:
            cartas.append(("SHIFT", "VOLTERETA", "Rueda para esquivar: un instante eres intocable.", "volteo"))
        w, gap = (300, 30) if len(cartas) <= 3 else (270, 18)
        x0 = S.WIDTH // 2 - (len(cartas) * w + (len(cartas) - 1) * gap) // 2
        titulo = f.get(30, True).render("Lo nuevo de esta amanecida", True, (255, 236, 160))
        titulo.set_alpha(int(255 * a))
        surf.blit(titulo, titulo.get_rect(midtop=(S.WIDTH // 2, 180)))
        for i, (tecla, nombre, desc, icono) in enumerate(cartas):
            k = min(1.0, max(0.0, (t - 0.1 - 0.15 * i) / 0.25))
            if k <= 0:
                continue
            caja = pygame.Rect(x0 + i * (w + gap), 236 + int(40 * (1 - k) ** 2), w, 230)
            capa = pygame.Surface(caja.size, pygame.SRCALPHA)
            ui.panel(capa, capa.get_rect(), color=(24, 20, 48), alpha=240, border=(150, 130, 220), radius=14)
            self._icono_guia(capa, icono, (w // 2, 58), t)
            ui.text(capa, f, tecla, (w - 14, 12), 16, (255, 214, 120), True, "topright")
            ui.text(capa, f, nombre, (w // 2, 104), 26 if len(nombre) < 12 else 21, (255, 255, 255), True, "midtop")
            y = 144
            for ln in ui.wrap(desc, f.get(18), w - 36):
                ui.text(capa, f, ln, (w // 2, y), 18, (226, 222, 240), False, "midtop")
                y += 24
            capa.set_alpha(int(255 * min(a, k)))
            surf.blit(capa, caja)
        pie = f.get(18).render("Cualquier tecla: empezar ya", True, (210, 204, 230))
        pie.set_alpha(int(255 * a))
        surf.blit(pie, pie.get_rect(midtop=(S.WIDTH // 2, 486)))

    def _icono_guia(self, surf, i, c, t):
        if i == "willy":
            for j in range(3):
                img = a_alto(self.sprites.students[GRUPO[j]]["frente"][0], 62)
                surf.blit(img, img.get_rect(midbottom=(c[0] + (j - 1) * 34, c[1] + 30 - abs(math.sin(t * 5 + j)) * 8)))
        elif i == "edy":
            x = c[0] + math.sin(t * 3) * 34
            y = c[1] + 10 - abs(math.sin(t * 6)) * 30
            pygame.draw.circle(surf, (250, 250, 250), (int(x), int(y)), 14)
            pygame.draw.circle(surf, (30, 30, 30), (int(x), int(y)), 14, 2)
            pygame.draw.circle(surf, (30, 30, 30), (int(x + 4), int(y - 3)), 4)
        elif i == "darcy":
            img = pygame.transform.rotate(pygame.transform.scale(self.secreto.img_caja, (50, 50)), math.sin(t * 9) * 8)
            surf.blit(img, img.get_rect(center=c))
        elif i == "chais":
            for j in range(8):
                ang = t * 1.5 + j * math.tau / 8
                pygame.draw.line(surf, (255, 200, 110), (c[0] + math.cos(ang) * 30, c[1] + math.sin(ang) * 30),
                                 (c[0] + math.cos(ang) * 42, c[1] + math.sin(ang) * 42), 4)
            pygame.draw.circle(surf, (255, 196, 90), c, 24)
            pygame.draw.circle(surf, (255, 236, 170), c, 14)
        elif i == "form":
            pygame.draw.circle(surf, (60, 110, 150), c, 40)
            hoja = pygame.transform.scale(self._hoja, (52, 64))
            surf.blit(hoja, hoja.get_rect(center=(c[0], c[1] + int(math.sin(t * 4) * 4))))
        elif i == "crackpi":
            capi = a_alto(self.sprites.capibara["derecha"][1 + int(t * 6) % 2], 64)
            surf.blit(capi, capi.get_rect(center=(c[0], c[1] + 6)))
        else:
            chais = a_alto(self.sprites.de(self.jugadores[0].pj)[0]["frente"][0], 74)
            for j in (2, 1):
                fantasma = chais.copy()
                fantasma.fill((120, 180, 255), special_flags=pygame.BLEND_RGB_MULT)
                fantasma.set_alpha(60 + 40 * (2 - j))
                surf.blit(fantasma, fantasma.get_rect(center=(c[0] - 22 * j, c[1] + 6)))
            surf.blit(chais, chais.get_rect(center=(c[0] + 10, c[1] + 6)))

    def _draw_listos(self, surf):
        t = self.listos
        fin = S.SUSTI_LISTOS + 0.9
        if t >= fin:
            return
        listo = t < S.SUSTI_LISTOS
        texto = "¿LISTOS?" if listo else "¡COMIENCEN!"
        k = (t / S.SUSTI_LISTOS) if listo else (t - S.SUSTI_LISTOS) / 0.9
        escala = 1.0 + max(0.0, 0.25 - k) * 2.4
        alfa = 255 if listo else int(255 * min(1.0, (1 - k) * 3))
        img = self.app.fonts_menu.get(int(96 * escala), True).render(texto, True,
                                                                   (255, 236, 160) if listo else (255, 110, 90))
        sombra = self.app.fonts_menu.get(int(96 * escala), True).render(texto, True, (20, 8, 16))
        for im in (sombra, img):
            im.set_alpha(alfa)
        r = img.get_rect(center=(S.WIDTH // 2, S.HEIGHT // 2 - 40))
        surf.blit(sombra, r.move(4, 5))
        surf.blit(img, r)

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
        if not sig and self.modo == "meta" and not self.tigre_salio:
            ui.text(surf, f, "Al final: EL TIGRE", (cx, 16), 16, (255, 190, 160), True, "midtop")
            frac = 1 - self.por_salir / max(1, self.bolsa)
            ui.bar(surf, pygame.Rect(cx - 180, 42, 360, 14), max(0.0, min(1.0, frac)), (240, 150, 90))
            return
        if not sig:
            ui.text(surf, f, f"¡Quedan {self.quedan}!" if self.modo == "meta" else "¡Aguanta!", (cx, 26), 20,
                    (255, 255, 255), True, "midtop")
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
        win, t = self.ending["win"], self.ending["t"]
        causa = self.ending.get("causa")
        fin = self.ending["fin"]
        if fin == "tiempo" and t < FIN_BANNER["tiempo"] + 0.2:
            fm = self.app.fonts_menu
            dx = int(math.sin(t * 70) * 8 * max(0.0, 1 - t / 1.4))
            img = fm.get(170, True).render("0:00", True, (255, 80, 70))
            r = img.get_rect(center=(S.WIDTH // 2 + dx, S.HEIGHT // 2 - 30))
            surf.blit(fm.get(170, True).render("0:00", True, (20, 6, 8)), r.move(5, 6))
            surf.blit(img, r)
            ui.text(surf, fm, "¡RIIIIING!", (S.WIDTH // 2 - dx, r.top - 10), 40, (255, 230, 120), True, "midbottom")
        t -= FIN_BANNER[fin]
        if t < 0:
            if win and self.ending["t"] < 0.25 and S.DESTELLOS:
                blanco = pygame.Surface((S.WIDTH, S.HEIGHT))
                blanco.fill((255, 255, 255))
                blanco.set_alpha(int(255 * (1 - self.ending["t"] / 0.25)))
                surf.blit(blanco, (0, 0))
            return
        a = min(1.0, t / 0.3)
        band = pygame.Surface((S.WIDTH, 190), pygame.SRCALPHA)
        band.fill((60, 40, 0, int(230 * a)) if win else (70, 10, 20, int(230 * a)) if causa == "tiempo"
                  else (40, 20, 70, int(230 * a)))
        surf.blit(band, (0, BANNER_Y - 95))
        titulo, sub = FINALES[causa if not win else "meta"]
        escala = 1.0 + max(0.0, 0.3 - t) * 3
        fm = self.app.fonts_menu
        col = (255, 214, 90) if win else (255, 110, 100) if causa == "tiempo" else (200, 190, 255)
        img = fm.get(int(80 * escala), True).render(titulo, True, col)
        sombra = fm.get(int(80 * escala), True).render(titulo, True, (10, 6, 10))
        r = img.get_rect(center=(S.WIDTH // 2, BANNER_Y - 18))
        surf.blit(sombra, r.move(4, 5))
        surf.blit(img, r)
        if t > 0.4:
            sub = sub.format(d=self.derrotados, m=self.meta)
            ui.text(surf, fm, sub, (S.WIDTH // 2, BANNER_Y + 48), 26, (240, 234, 240), False, "center")


def _halo(w, h, tope):
    s = pygame.Surface((w, h))
    for i in range(40, 0, -1):
        k = i / 40
        v = int(tope * (1 - k) ** 0.8)
        pygame.draw.ellipse(s, (v, v, min(255, v + 6)), (w / 2 - w / 2 * k, h / 2 - h / 2 * k, w * k, h * k))
    return s


SUENO_SIENTA, SUENO_DORMIDO = 1.1, 1.9


def cuadro_sueno(cuadros, t):
    """Chais se queda dormido: se tambalea con los ojos cerrados, cabecea, se sienta de golpe,
    cabecea sentado y al final duerme respirando. Devuelve (imagen, corrimiento lateral)."""
    if t < 0.75:
        k = t / 0.75
        img = cuadros[0]
        ang = math.sin(t * 7) * 6 * (0.4 + k)
        return pygame.transform.rotate(img, ang), math.sin(t * 7) * 3
    if t < SUENO_SIENTA:
        img = cuadros[1]
        k = (t - 0.75) / (SUENO_SIENTA - 0.75)
        alto = int(img.get_height() * (1 - 0.12 * k))
        return pygame.transform.scale(img, (int(img.get_width() * (1 + 0.06 * k)), alto)), 0
    if t < SUENO_DORMIDO:
        golpe = max(0.0, 1 - (t - SUENO_SIENTA) / 0.15)
        img = cuadros[2 + int((t - SUENO_SIENTA) * 3.5) % 2]
        if golpe:
            img = pygame.transform.scale(img, (int(img.get_width() * (1 + 0.12 * golpe)),
                                               int(img.get_height() * (1 - 0.1 * golpe))))
        return img, 0
    respira = (t - SUENO_DORMIDO) * 0.9
    img = cuadros[4 + int(respira * 2) % 2]
    k = 1 + 0.025 * math.sin(respira * math.pi * 2)
    return pygame.transform.scale(img, (img.get_width(), int(img.get_height() * k))), 0


def zetas(surf, fonts, base, t, esc=1.0):
    """Zzz que suben, crecen y se desvanecen."""
    for i in range(3):
        k = (t * 0.55 + i / 3) % 1
        img = fonts.get(max(8, int((14 + 14 * k) * esc)), True).render("z", True, (220, 220, 255))
        img.set_alpha(int(255 * min(1.0, (1 - k) * 2.5)))
        surf.blit(img, img.get_rect(center=(base[0] + int((10 + 26 * k + math.sin(t * 3 + i) * 5) * esc),
                                           base[1] - int(70 * k * esc))))


def moco(surf, pos, t, esc=1.0):
    """Burbuja de sueño que se infla y se desinfla con la respiración (y a veces revienta)."""
    ciclo = t % 3.2
    if ciclo > 2.9:
        return
    r = max(1, int((2 + 7 * abs(math.sin(ciclo * math.pi / 1.45))) * esc))
    capa = pygame.Surface((2 * r + 4, 2 * r + 4), pygame.SRCALPHA)
    pygame.draw.circle(capa, (170, 220, 255, 150), (r + 2, r + 2), r)
    pygame.draw.circle(capa, (230, 250, 255, 220), (r + 2, r + 2), r, max(1, int(esc)))
    pygame.draw.circle(capa, (255, 255, 255, 240), (r + 2 - r // 3, r + 2 - r // 3), max(1, r // 4))
    surf.blit(capa, (pos[0] - 2, pos[1] - r - 2))


def _captura_img():
    """Pantallazo que cae en la Lluvia de capturas."""
    s = pygame.Surface((20, 34), pygame.SRCALPHA)
    pygame.draw.rect(s, (30, 30, 36), (0, 0, 20, 34), border_radius=4)
    pygame.draw.rect(s, (240, 244, 250), (2, 4, 16, 26))
    pygame.draw.rect(s, S.CHAT, (2, 4, 16, 5))
    for y in (13, 18, 23):
        pygame.draw.line(s, (120, 130, 150), (4, y), (15, y), 1)
    return s


_BALAS = {}


def _bala(cuadro, alfa=255):
    """Globo de audio reenviado (azul como la Cadena): play, onda que late y la flechita de «reenviado»."""
    clave = (cuadro, alfa)
    if clave not in _BALAS:
        s = pygame.Surface((30, 24), pygame.SRCALPHA)
        azul, claro, oscuro = (52, 124, 232), (150, 200, 255), (16, 40, 96)
        pygame.draw.rect(s, oscuro, (1, 1, 28, 18), border_radius=8)
        pygame.draw.rect(s, azul, (2, 2, 26, 16), border_radius=7)
        pygame.draw.polygon(s, oscuro, [(5, 16), (2, 23), (11, 17)])
        pygame.draw.polygon(s, azul, [(6, 16), (4, 21), (10, 17)])
        pygame.draw.line(s, claro, (6, 3), (22, 3))                      # brillo arriba
        pygame.draw.circle(s, (250, 250, 250), (8, 10), 4)
        pygame.draw.polygon(s, azul, [(7, 8), (7, 12), (10, 10)])
        for i, h in enumerate((2, 4, 3, 5, 2) if cuadro else (4, 2, 5, 3, 4)):
            pygame.draw.line(s, (240, 248, 255), (14 + i * 2.6, 10 - h // 2 - 1), (14 + i * 2.6, 10 + h // 2))
        for x, y in ((21, 5), (22, 4), (23, 4), (24, 5), (24, 6)):     # flechita de reenviado
            s.set_at((x, y), (255, 255, 255))
        s.set_at((25, 5), (255, 255, 255))
        if alfa < 255:
            s.set_alpha(alfa)
            t = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            t.blit(s, (0, 0))
            s = t
        _BALAS[clave] = s
    return _BALAS[clave]


def _sol():
    s = pygame.Surface((520, 520), pygame.SRCALPHA)
    for i in range(26, 0, -1):
        k = i / 26
        pygame.draw.circle(s, (255, int(200 + 40 * (1 - k)), int(120 + 80 * (1 - k)), int(150 * (1 - k) ** 1.5)),
                           (260, 260), int(260 * k))
    pygame.draw.circle(s, (255, 236, 170), (260, 260), 70)
    return s


def _vineta(tam=(S.WIDTH, S.HEIGHT)):
    """Bordes más negros que el centro."""
    W, H = tam
    s = pygame.Surface(tam)
    s.fill((150, 150, 150))
    for i in range(30, 0, -1):
        k = i / 30
        v = int(150 + 105 * (1 - k))
        w, h = W * 1.5 * k, H * 1.5 * k
        pygame.draw.ellipse(s, (v, v, v), (W / 2 - w / 2, H / 2 - h / 2, w, h))
    return s


# ---------------------------------------------------------------------- resultados
class SustiFinScene:
    """Resultados de la partida y ranking local (los 5 mejores, con iniciales estilo arcade)."""
    LETRAS = "ABCDEFGHIJKLMNÑOPQRSTUVWXYZ"

    def __init__(self, app, r):
        self.app, self.r, self.t = app, r, 0.0
        self.fonts = app.fonts_menu
        self.estrellas = [((i * 97) % S.WIDTH, (i * 53) % 420, 1 + i % 3) for i in range(70)]
        g = app.guardado
        self.puesto = g.puesto(r["modo"], r["puntos"])
        self.ini = list((g.iniciales + "AAA")[:3])
        self.cursor, self.anotado = 0, None
        self.fondo = FondoFin(app, "meta" if r["gano"] else r["causa"], r.get("jugadores", 1) == 2, r.get("personajes"))
        self.nota = calificar(r)
        self.mejor = g.notas.get(r["modo"])               # la mejor de antes de esta partida
        self.nota_nueva = g.nota(r["modo"], self.nota) and self.mejor is not None

    @property
    def escribiendo(self):
        return self.puesto is not None and self.anotado is None

    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN or self.t < 0.6:
            return
        k = ev.key
        if self.escribiendo:
            letra = ev.unicode.upper() if ev.unicode else ""
            if letra and letra in self.LETRAS:
                self.ini[self.cursor] = letra
                self.cursor = min(2, self.cursor + 1)
                self.app.audio.play("blip")
            elif k in (pygame.K_UP, pygame.K_DOWN):
                i = self.LETRAS.index(self.ini[self.cursor]) if self.ini[self.cursor] in self.LETRAS else 0
                self.ini[self.cursor] = self.LETRAS[(i + (1 if k == pygame.K_UP else -1)) % len(self.LETRAS)]
            elif k in (pygame.K_LEFT, pygame.K_BACKSPACE):
                self.cursor = max(0, self.cursor - 1)
            elif k == pygame.K_RIGHT:
                self.cursor = min(2, self.cursor + 1)
            elif k in (pygame.K_RETURN, pygame.K_KP_ENTER):
                r = self.r
                self.anotado = self.app.guardado.anotar(r["modo"], "".join(self.ini), r["puntos"], r["derrotados"],
                                                        r["tiempo"])
                self.app.audio.play("source")
            return
        if k == pygame.K_r:
            self.app.change(SustiScene(self.app, self.r["modo"], jugadores=self.r["jugadores"],
                                       personajes=self.r.get("personajes")),
                            TR.Entrada("destello", 0.4))
        elif k in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.app.go_title(TR.Entrada("iris", 0.6), "susti")

    def _tabla(self):
        """Ranking a mostrar: con la entrada nueva metida en su lugar mientras se escribe."""
        lista = [dict(x) for x in self.app.guardado.ranking[self.r["modo"]]]
        if self.escribiendo:
            lista.insert(self.puesto, {"ini": "".join(self.ini), "pts": self.r["puntos"], "nuevo": True})
        elif self.anotado is not None:
            lista[self.anotado]["nuevo"] = True
        return lista[:5]

    def _filas(self):
        r = self.r
        filas = [("Derrotados", r["derrotados"], (lambda v: f"{v}/{r['meta']}") if r["modo"] == "meta" else str),
                 ("Tiempo jugado", int(r["tiempo"]), lambda v: f"{v // 60}:{v % 60:02d}"),
                 ("Mejor combo", r["combo"], lambda v: f"x{v}")]
        if r["bono"]:
            filas.append(("Bono de tiempo", r["bono"], lambda v: f"+{v}"))
        filas.append(("Puntaje", r["puntos"], str))
        return filas

    def _draw_nota(self, surf, dt):
        """Tarjeta con la calificación: la letra cae como un sello y queda brillando."""
        if dt < -0.25:
            return
        f, caja, nota = self.fonts, NOTA_CAJA, self.nota
        ui.panel(surf, caja, color=(24, 20, 48), alpha=215, border=(150, 130, 220), radius=14)
        ui.text(surf, f, "CALIFICACIÓN", (caja.x + 18, caja.y + 14), 20, (255, 236, 180), True)
        if self.mejor:
            txt = "¡Tu nueva mejor!" if self.nota_nueva else f"Tu mejor: {self.mejor}"
            ui.text(surf, f, txt, (caja.x + 18, caja.y + 46), 18,
                    (255, 214, 90) if self.nota_nueva else (200, 196, 225), self.nota_nueva)
        if dt < 0:
            return
        if dt > 0.4:
            y = caja.y + (78 if self.mejor else 52)
            for ln in ui.wrap(FRASES_NOTA[nota], f.get(20), 200)[:2]:
                ui.text(surf, f, ln, (caja.x + 18, y), 20, COLOR_NOTA[nota], True)
                y += 26
        centro = (caja.right - 96, caja.centery + 4)
        if nota.startswith("S") and dt > 0.18:
            halo = pygame.Surface((180, 180), pygame.SRCALPHA)
            a = int(70 + 40 * math.sin(self.t * 4))
            for r, k in ((86, 0.35), (66, 0.6), (48, 1.0)):
                pygame.draw.circle(halo, (*COLOR_NOTA[nota], int(a * k)), (90, 90), r)
            surf.blit(halo, halo.get_rect(center=centro))
        img = _letra(f, nota, 104, self.t)
        k = min(1.0, dt / 0.18)
        img = pygame.transform.rotozoom(img, -8 * (1 - k), 1 + 2.2 * (1 - k) ** 2)
        if k < 1:
            img.set_alpha(int(255 * k))
        surf.blit(img, img.get_rect(center=centro))
        golpe = dt - 0.18
        if 0 <= golpe < 0.35:                        # anillo del sellazo
            r = int(50 + 120 * golpe)
            pygame.draw.circle(surf, COLOR_NOTA[nota], centro, r, max(1, int(6 * (1 - golpe / 0.35))))

    def _titulo(self, surf, titulo, color, causa):
        """Letras que caen una por una: ondean si ganaste, tiemblan si se acabó el tiempo, cabecean de sueño."""
        f, t = self.fonts.get(52, True), self.t
        cache = self.__dict__.setdefault("_letras", {})
        if titulo not in cache:
            letras = []
            for ch in titulo:
                base, borde = f.render(ch, True, color), f.render(ch, True, (24, 16, 36))
                img = pygame.Surface((base.get_width() + 8, base.get_height() + 10), pygame.SRCALPHA)
                for dx, dy in ((0, 6), (4, 6), (8, 6), (0, 0), (8, 0), (4, 0), (0, 3), (8, 3)):
                    img.blit(borde, (dx, dy))
                img.blit(base, (4, 3))
                letras.append(img)
            cache[titulo] = letras
        letras = cache[titulo]
        x = S.WIDTH // 2 - sum(l.get_width() - 6 for l in letras) / 2
        for i, l in enumerate(letras):
            k = (t - i * 0.035) / 0.45
            if k > 0:
                if k < 1:
                    dy = -(1 - _rebote(k)) * 120
                elif causa == "meta":
                    dy = math.sin(t * 4 - i * 0.45) * 5
                elif causa == "tiempo":
                    dy = math.sin(t * 40 + i) * 1.5 if int(t * 1.2) % 3 == 0 else 0
                else:
                    dy = max(0.0, math.sin(t * 1.3 - i * 0.2)) * 8
                surf.blit(l, l.get_rect(midtop=(int(x + l.get_width() / 2), int(40 + dy))))
            x += l.get_width() - 6

    def update(self, dt):
        antes, self.t = self.t, self.t + dt
        n = len(self._filas())
        for i in range(n):
            if antes < FILA_T0 + i * FILA_PASO <= self.t:
                self.app.audio.play("blip")
        sello = FILA_T0 + n * FILA_PASO + NOTA_T
        if antes < sello <= self.t:
            self.app.audio.play("sello")
        if self.r["nuevo"] and antes < sello + 0.6 <= self.t:
            self.app.audio.play("source")
        self.fondo.update(dt)

    def draw(self, surf):
        r, f, t = self.r, self.fonts, self.t
        self.fondo.draw(surf, t)
        titulo = {"meta": "¡Misión cumplida!", "tiempo": "Se acabó el tiempo",
                  "sueño": "Te venció el sueño..."}[r["causa"] if not r["gano"] else "meta"]
        color = (255, 214, 120) if r["gano"] else (255, 140, 110) if r["causa"] == "tiempo" else (190, 180, 255)
        self._titulo(surf, titulo, color, r["causa"] if not r["gano"] else "meta")
        if t > 0.35:
            modo = f"Clásico · {r['meta']} enemigos" if r["modo"] == "meta" else "Infinito"
            ui.text(surf, f, f"Modo SUSTI · {modo}", (S.WIDTH // 2, 112), 22, (240, 232, 246), False, "midtop")
        self.fondo.chais(surf, t)
        filas = self._filas()
        if t > FILA_T0 - 0.2:
            e = _suave(min(1.0, (t - FILA_T0 + 0.2) / 0.3))
            panel = pygame.Rect(286, 176, 428, len(filas) * 50 + 14)
            panel.x -= int(80 * (1 - e))
            ui.panel(surf, panel, color=(20, 16, 40), alpha=int(200 * e), border=(150, 130, 220), radius=14)
        for i, (k, valor, fmt) in enumerate(filas):
            t0 = FILA_T0 + i * FILA_PASO
            if t < t0:
                continue
            e = min(1.0, (t - t0) / 0.3)
            x = int(310 - 60 * (1 - e) ** 2)
            y = 190 + i * 50
            cuenta = min(1.0, (t - t0) / 0.7)
            v = int(round(valor * (1 - (1 - cuenta) ** 3)))
            col = COLOR_FILA[-1] if k == "Puntaje" else COLOR_FILA[i % 4]
            pygame.draw.circle(surf, col, (x + 2, y + 13), 6)
            pygame.draw.circle(surf, (20, 16, 40), (x + 2, y + 13), 6, 2)
            ui.text(surf, f, k, (x + 18, y), 24, (236, 230, 246), False)
            ui.text(surf, f, fmt(v), (690 - int(60 * (1 - e) ** 2), y), 27, col, True, "topright")
            if i < len(filas) - 1:
                pygame.draw.line(surf, (70, 60, 110), (306, y + 40), (694, y + 40), 1)
        sello = FILA_T0 + len(filas) * FILA_PASO + NOTA_T
        self._draw_nota(surf, t - sello)
        if r["nuevo"] and t > sello + 0.6:
            k = max(0.0, 0.22 - (t - sello - 0.6)) / 0.22
            img = f.get(24, True).render("¡NUEVO RÉCORD!", True, (255, 214, 90))
            img = pygame.transform.rotozoom(img, 5 * math.sin(t * 3), 1 + 0.4 * k)
            surf.blit(img, img.get_rect(center=(NOTA_CAJA.x + 112, NOTA_CAJA.bottom - 26)))
        entra = _suave(min(1.0, max(0.0, (t - 0.9) / 0.45)))
        caja = pygame.Rect(760 + int(560 * (1 - entra)), 180, 440, 300)
        ui.panel(surf, caja, color=(24, 20, 48), alpha=235, border=(150, 130, 220), radius=14)
        ui.text(surf, f, "MEJORES 5", (caja.centerx, caja.y + 14), 26, (255, 214, 120), True, "midtop")
        tabla = self._tabla()
        for i in range(5):
            y = caja.y + 62 + i * 44
            e = tabla[i] if i < len(tabla) else None
            nuevo = e and e.get("nuevo")
            if nuevo:                                            # tu fila brilla
                brillo = pygame.Surface((caja.w - 24, 38), pygame.SRCALPHA)
                brillo.fill((255, 214, 90, int(40 + 30 * math.sin(t * 5))))
                surf.blit(brillo, (caja.x + 12, y - 6))
            if i < 3:
                pygame.draw.circle(surf, MEDALLAS[i], (caja.x + 36, y + 12), 15)
                pygame.draw.circle(surf, (40, 30, 50), (caja.x + 36, y + 12), 15, 2)
                ui.text(surf, f, str(i + 1), (caja.x + 36, y + 13), 18, (40, 30, 50), True, "center", shadow=False)
            else:
                ui.text(surf, f, f"{i + 1}.", (caja.x + 26, y), 24, (200, 194, 225), True)
            if e is None:
                ui.text(surf, f, "---", (caja.x + 72, y), 26, (110, 104, 140), True)
                ui.text(surf, f, "-- pts", (caja.right - 24, y + 2), 24, (110, 104, 140), False, "topright")
                continue
            col = (255, 214, 90) if nuevo else (230, 226, 245)
            if nuevo and self.escribiendo:
                for j, letra in enumerate(self.ini):
                    x = caja.x + 72 + j * 30
                    ui.text(surf, f, letra, (x + 12, y), 28, col, True, "midtop")
                    if j == self.cursor and int(t * 3) % 2:
                        pygame.draw.line(surf, col, (x, y + 34), (x + 24, y + 34), 3)
            else:
                ui.text(surf, f, e["ini"], (caja.x + 72, y), 26, col, True)
            ui.text(surf, f, f"{e['pts']} pts", (caja.right - 24, y + 2), 24, col, nuevo, "topright")
        if t > 1.2:
            pie = ("¡Entraste al ranking! Escribe tus 3 iniciales y pulsa ENTER" if self.escribiendo
                   else "R: otra vez      ENTER: menú")
            ui.text(surf, f, pie, (S.WIDTH // 2, S.HEIGHT - 35), 22, (236, 230, 246), False, "center")


FILA_T0, FILA_PASO, NOTA_T = 0.7, 0.2, 0.35
FRASES_NOTA = {"D": "Toca practicar más...", "C": "Nada mal, cachimbo.", "B": "¡Buen nivel!", "A": "¡Crack del campus!",
               "S": "¡Leyenda de la UNI!", "S+": "¡Ni tres audios pueden contigo!"}
COLOR_FILA = ((130, 230, 150), (150, 200, 255), (255, 150, 150), (255, 214, 110), (255, 236, 180))
MEDALLAS = ((255, 205, 60), (210, 216, 230), (214, 140, 80))
NOTA_CAJA = pygame.Rect(310, 456, 380, 160)
COLOR_NOTA = {"D": (150, 160, 185), "C": (120, 210, 130), "B": (110, 170, 255), "A": (255, 130, 90),
              "S": (255, 205, 60), "S+": (226, 232, 244)}


def calificar(r):
    """Letra D..S+ según puntaje y tiempo. En Clásico, S y S+ sólo si ganaste."""
    if r["modo"] == "meta":
        k = r["puntos"] / (r["meta"] * 200)
        if r["gano"]:
            k += 0.2 + 0.3 * max(0.0, 1 - r["tiempo"] / 300)
    else:
        k = r["puntos"] / (36000 * r.get("jugadores", 1)) + r["tiempo"] / 600
    i = sum(k >= c for c in (0.35, 0.6, 0.85, 1.15, 1.6))
    if r["modo"] == "meta" and not r["gano"]:
        i = min(i, 3)
    return NOTAS[i]


def _letra(fonts, nota, tam, t):
    """La letra con borde; la S dorada y la S+ plateada con un destello que la recorre."""
    f = fonts.get(tam, True)
    col = COLOR_NOTA[nota]
    blanca = f.render(nota[0], True, (255, 255, 255))
    if nota.startswith("S"):
        claro, oscuro = ((255, 255, 255), (150, 160, 180)) if nota == "S+" else ((255, 244, 170), (215, 140, 20))
        grad = pygame.Surface(blanca.get_size(), pygame.SRCALPHA)
        h = grad.get_height()
        for y in range(h):
            u = abs(y / h - 0.45) * 2
            grad.fill(tuple(int(claro[j] + (oscuro[j] - claro[j]) * u) for j in range(3)) + (255,), (0, y, grad.get_width(), 1))
        letra = blanca.copy()
        letra.blit(grad, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        brillo = pygame.Surface(blanca.get_size(), pygame.SRCALPHA)
        w = brillo.get_width()
        x = (t * 90) % (w * 3) - w
        pygame.draw.polygon(brillo, (255, 255, 255, 210), [(x, h), (x + 30, 0), (x + 52, 0), (x + 22, h)])
        brillo.blit(blanca, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        letra.blit(brillo, (0, 0))
    else:
        letra = f.render(nota, True, col)
    borde = f.render(nota[0], True, (24, 16, 36))
    out = pygame.Surface((letra.get_width() + 12, letra.get_height() + 12), pygame.SRCALPHA)
    for dx in (-5, 0, 5):
        for dy in (-5, 0, 5):
            out.blit(borde, (6 + dx, 6 + dy))
    out.blit(letra, (6, 6))
    if nota == "S+":                                   # el «+» más chico, arriba a la derecha
        signo = fonts.get(tam // 2, True)
        big = pygame.Surface((out.get_width() + signo.size("+")[0] // 2 + 6, out.get_height()), pygame.SRCALPHA)
        big.blit(out, (0, 0))
        borde_m, mas_m = signo.render("+", True, (24, 16, 36)), signo.render("+", True, (240, 244, 255))
        x0 = out.get_width() - mas_m.get_width() // 2 - 4
        for dx in (-3, 0, 3):
            for dy in (-3, 0, 3):
                big.blit(borde_m, (x0 + dx, 4 + dy))
        big.blit(mas_m, (x0, 4))
        out = big
    return out


def _suave(k):
    return k * k * (3 - 2 * k)


def _rebote(k):
    """Cae y rebota un poco al llegar."""
    if k < 0.7:
        return (k / 0.7) ** 2
    return 1 + math.sin((k - 0.7) / 0.3 * math.pi) * 0.08 * (1 - k) / 0.3


def _degradado(colores):
    s = pygame.Surface((1, S.HEIGHT))
    n = len(colores) - 1
    for y in range(S.HEIGHT):
        k = y / (S.HEIGHT - 1) * n
        i = min(n - 1, int(k))
        a, b = colores[i], colores[i + 1]
        u = k - i
        s.set_at((0, y), tuple(int(a[j] + (b[j] - a[j]) * u) for j in range(3)))
    return pygame.transform.scale(s, (S.WIDTH, S.HEIGHT))


def _siluetas(color, semilla):
    """Edificios del campus a contraluz, con algunas ventanas encendidas."""
    import random as _r
    rnd = _r.Random(semilla)
    s = pygame.Surface((S.WIDTH, 220), pygame.SRCALPHA)
    x = -20
    while x < S.WIDTH:
        w, h = rnd.randint(60, 150), rnd.randint(60, 180)
        pygame.draw.rect(s, color, (x, 220 - h, w, h))
        for wy in range(220 - h + 12, 210, 18):
            for wx in range(x + 8, x + w - 10, 16):
                if rnd.random() < 0.18:
                    pygame.draw.rect(s, (255, 214, 130), (wx, wy, 6, 8))
        x += w + rnd.randint(-10, 12)
    return s


class FondoFin:
    """Fondo animado de la pantalla de resultados, distinto para cada final."""

    def __init__(self, app, fin, dos=False, pjs=None):
        self.app, self.fin, self.t, self.dos, self.pjs = app, fin, 0.0, dos, pjs
        self.rnd = random.Random(7)
        sp = app.sprites
        if fin == "meta":
            self.cielo = _degradado([(34, 36, 96), (120, 70, 130), (240, 130, 90), (255, 206, 140)])
            self.edificios = _siluetas((56, 34, 70), 3)
            self.confeti = [self._papel(True) for _ in range(70)]
            self.plancha = sp.plancha
        elif fin == "sueño":
            self.cielo = _degradado([(8, 8, 26), (20, 18, 52), (44, 34, 86)])
            self.edificios = _siluetas((14, 12, 30), 5)
        else:
            self.cielo = _degradado([(40, 8, 20), (96, 24, 30), (150, 60, 40)])
            self.edificios = _siluetas((36, 10, 18), 9)
        self.estrellas = [(self.rnd.randrange(S.WIDTH), self.rnd.randrange(420), self.rnd.random() * 6)
                          for _ in range(90)]

    def _papel(self, arriba=False):
        r = self.rnd
        return {"x": r.uniform(0, S.WIDTH), "y": r.uniform(-S.HEIGHT, 0) if arriba else -20, "vy": r.uniform(60, 140),
                "vx": r.uniform(-30, 30), "giro": r.uniform(0, 360), "w": r.uniform(-240, 240),
                "col": r.choice([(255, 214, 90), (120, 200, 255), (255, 120, 140), (150, 240, 160), None])}

    def update(self, dt):
        self.t += dt
        if self.fin == "meta":
            for c in self.confeti:
                c["y"] += c["vy"] * dt
                c["x"] += (c["vx"] + math.sin(self.t * 2 + c["giro"]) * 30) * dt
                c["giro"] += c["w"] * dt
                if c["y"] > S.HEIGHT + 20:
                    c.update(self._papel())

    def draw(self, surf, t):
        surf.blit(self.cielo, (0, 0))
        if self.fin == "meta":
            sube = _suave(min(1.0, t / 2.5))
            sol = (S.WIDTH // 2, int(S.HEIGHT - 60 - 150 * sube))
            rayos = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
            for i in range(14):
                a = self.t * 0.15 + i * math.tau / 14
                pts = [sol, (sol[0] + math.cos(a - 0.08) * 900, sol[1] + math.sin(a - 0.08) * 900),
                       (sol[0] + math.cos(a + 0.08) * 900, sol[1] + math.sin(a + 0.08) * 900)]
                pygame.draw.polygon(rayos, (255, 236, 170, 40), pts)
            surf.blit(rayos, (0, 0))
            for r, a in ((150, 50), (110, 90), (80, 255)):
                capa = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
                pygame.draw.circle(capa, (255, 230, 150, a), (r, r), r)
                surf.blit(capa, (sol[0] - r, sol[1] - r))
        else:
            for x, y, fase in self.estrellas:
                b = 0.5 + 0.5 * math.sin(self.t * 2.2 + fase)
                c = int(140 + 115 * b)
                pygame.draw.circle(surf, (c, c, min(255, c + 20)), (x, y), 1 if fase < 4 else 2)
        if self.fin == "sueño":
            luna = (S.WIDTH - 170, 120)
            pygame.draw.circle(surf, (250, 244, 214), luna, 48)
            pygame.draw.circle(surf, (8, 8, 26), (luna[0] + 22, luna[1] - 12), 44)
        surf.blit(self.edificios, (0, S.HEIGHT - 220))
        piso = pygame.Surface((S.WIDTH, 70), pygame.SRCALPHA)
        piso.fill((6, 4, 12, 225))
        surf.blit(piso, (0, S.HEIGHT - 70))
        if self.fin == "tiempo":
            self._reloj(surf, t)
        if self.fin == "meta":
            for c in self.confeti:
                if c["col"] is None:
                    img = pygame.transform.rotate(self.plancha, c["giro"])
                else:
                    pap = pygame.Surface((8, 12), pygame.SRCALPHA)
                    pap.fill(c["col"])
                    img = pygame.transform.rotate(pap, c["giro"])
                surf.blit(img, img.get_rect(center=(int(c["x"]), int(c["y"]))))

    def _reloj(self, surf, t):
        """Despertador gigante que suena a ratos."""
        suena = t < 2.0 or (t % 4.0) < 1.0
        dx = int(math.sin(t * 60) * 5) if suena else 0
        cx, cy, r = 170 + dx, 300, 92
        for lado in (-1, 1):
            pygame.draw.circle(surf, (200, 60, 50), (cx + lado * 62, cy - 78), 30)
            pygame.draw.circle(surf, (120, 30, 30), (cx + lado * 62, cy - 78), 30, 4)
        for lado in (-1, 1):
            pygame.draw.line(surf, (60, 20, 20), (cx + lado * 50, cy + 80), (cx + lado * 70, cy + 112), 8)
        pygame.draw.circle(surf, (220, 70, 60), (cx, cy), r + 10)
        pygame.draw.circle(surf, (250, 246, 236), (cx, cy), r)
        for i in range(12):
            a = i * math.tau / 12
            pygame.draw.circle(surf, (60, 50, 50), (int(cx + math.cos(a) * (r - 14)), int(cy + math.sin(a) * (r - 14))), 4)
        pygame.draw.line(surf, (40, 30, 30), (cx, cy), (cx, cy - r + 22), 6)
        pygame.draw.line(surf, (40, 30, 30), (cx, cy), (cx, cy - r + 40), 8)
        pygame.draw.circle(surf, (40, 30, 30), (cx, cy), 8)
        if suena:
            for i in range(3):
                a = -math.pi / 2 + (i - 1) * 0.5
                for lado in (-1, 1):
                    x0 = cx + lado * math.cos(a) * (r + 36)
                    y0 = cy + math.sin(a) * (r + 36)
                    pygame.draw.line(surf, (255, 230, 120), (x0, y0),
                                     (x0 + lado * math.cos(a) * 24, y0 + math.sin(a) * 24), 5)
            ui.text(surf, self.app.fonts_menu, "¡RIIIING!", (cx + dx, cy + r + 40), 30, (255, 230, 120), True, "midtop")

    def chais(self, surf, t):
        pjs = self.pjs or (("chais", "crackpi") if self.dos else ("chais",))
        if len(pjs) == 2:
            self._personaje(surf, t, pjs[0], 80)
            self._personaje(surf, t + 0.37, pjs[1], 215)
            return
        self._personaje(surf, t, pjs[0], 170)

    def _personaje(self, surf, t, quien, x):
        sp, suelo = self.app.sprites, S.HEIGHT - 70
        hoja, celebra, sueno = sp.de(quien)
        quieto = hoja["frente"][0]
        if self.fin == "meta":
            salto = abs(math.sin(t * 4.2)) * 34
            aplasta = 1 - 0.08 * max(0.0, 1 - salto / 8)
            img = a_alto(celebra[int(t * 6) % len(celebra)], 200)
            img = pygame.transform.scale(img, (int(img.get_width() * (2 - aplasta)), int(img.get_height() * aplasta)))
            sombra = pygame.Surface((120, 24), pygame.SRCALPHA)
            pygame.draw.ellipse(sombra, (0, 0, 0, int(110 - salto * 1.5)), (0, 0, 120, 24))
            surf.blit(sombra, sombra.get_rect(center=(x, suelo)))
            surf.blit(img, img.get_rect(midbottom=(x, suelo - salto)))
        elif self.fin == "sueño":
            img, _ = cuadro_sueno(sueno, SUENO_DORMIDO + t)
            img = a_alto(img, 200 * img.get_height() / sueno[4].get_height())
            r = img.get_rect(midbottom=(x, suelo))
            surf.blit(img, r)
            plancha = pygame.transform.scale(sp.plancha, (40, 32))
            for i, (px, ang) in enumerate(((-90, 20), (80, -35), (110, 70))):
                p = pygame.transform.rotate(plancha, ang)
                surf.blit(p, p.get_rect(center=(x + px, suelo - 10 - i * 4)))
            zetas(surf, self.app.fonts_menu, (r.centerx + r.w // 4, r.top + r.h // 5), t, 1.5)
            moco(surf, (r.x + int(r.w * 0.56), r.y + int(r.h * 0.6)), t, 2.5)
        else:
            img = a_alto(quieto, 190)
            temblor = int(math.sin(t * 30) * 2)
            r = img.get_rect(midbottom=(x + (0 if self.dos else 20) + temblor, suelo))
            surf.blit(img, r)
            ui.bubble(surf, self.app.fonts_menu, "¡¿Ya?!", r.centerx, r.top - 6, "normal", 22)
            gota = (r.right - 20, r.top + 40 + int((t * 40) % 30))
            pygame.draw.circle(surf, (150, 210, 255), gota, 7)
            pygame.draw.polygon(surf, (150, 210, 255), [(gota[0] - 6, gota[1] - 2), (gota[0] + 6, gota[1] - 2),
                                                        (gota[0], gota[1] - 14)])
