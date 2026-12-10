"""Escena principal de juego: une mundo, entidades, rumor, HUD y reglas."""
import math
import random
from contextlib import contextmanager
from types import SimpleNamespace

import pygame

from . import atmosfera
from .periodico import Periodico
from . import balon
from .particulas import Particulas

from . import content as C
from . import dificultad
from . import espada
from . import settings as S
from . import transiciones as TR
from . import hud_jugador as HJ
from . import ui
from . import vida
from .engine3d import Camera, blit_billboard, draw_shadow, ordenar_pintor, recorta
from .entities import (BELIEVER, CURED, Burrita, Manchas, Monster, Pickup, Plancha, Player, galope,
                       Student)
from .final import Final, en_cerco
from .guia import Guia, imagen, insignia
from .hud import MapRenderer, _clock_text, borde_objetivo, brillo_dorado, draw_hud
from .iconos import cara_manchas, icono
from .rutas import Flujo
from .avisos import Avisos
from .canchas import CANCHAS, Pichanga
from .dialogo import Dialogo
from .eventos import Eventos
from .interiores import PUERTAS, crear_cuartos
from .megafono import MegafonoCampana
from .rumor import RumorSystem
from .misiones import Misiones
from .secreto import Secreto
from .sprites import cuadro_bebe, cuadro_patada, vista, paso_de, nombre_hoja, con_lanza
from .vehiculos import dibujar_burrita
from .world import (GOAL, GOAL_RADIUS, HEYFIT_SPOTS, PLANCHA_SPOTS, POI, START, World)


APURO = 150 / 180            # 2:30 pm: suena la versión rápida


def tecla_j2(key, nombres):
    return any(key == pygame.key.key_code(n) for n in nombres)


class PlayScene:
    ESQUIVE_PERMITIDO = False          # la voltereta es sólo del modo SUSTI
    GUIA = True                        # misiones secundarias, línea de la mañana y marcas en el mapa
    NPCS_FIJOS = True
    LLOVIZNA = False                  # Willy y el profe del sombrero (de noche, en el SUSTI, no están)
    obj_icono = obj_sub = None
    def __init__(self, app, seed=None, en_aula=False, coop=False):
        self.app = app
        self.coop = coop
        dificultad.aplicar(getattr(app, "dificultad", "regular"))
        if coop:                                          # de a dos: más rumor y un Tigre más duro
            S.SEED_INTERVAL = tuple(v * 0.75 for v in S.SEED_INTERVAL)
            S.TIGER_HP = S.TIGER_HP * 1.4
        self.fonts, self.sprites, self.audio = app.fonts, app.sprites, app.audio
        self.rnd = random.Random(seed)
        self.world = World(self.fonts)
        self.cam = Camera(S.WIDTH // 2 if coop else S.WIDTH, S.HEIGHT)
        self.map_renderer = MapRenderer(self.world, self.fonts)
        self.world.flujo = Flujo(self.world)
        self.caminos_t = 0.0
        self.player = Player(*START)
        self.jugadores = [self.player]
        if coop:
            p2 = Player(*self.world.nearest_free(START[0] + 50, START[1], 14))
            p2.pj, p2.nombre = "crackpi", "CRACKPI"
            p2.sources = self.player.sources                 # las fuentes son del equipo
            self.player2 = p2
            self.jugadores.append(p2)
            self.cam2 = Camera(S.WIDTH // 2, S.HEIGHT)
            self.cam_mitad, self.cam_total = self.cam, Camera(S.WIDTH, S.HEIGHT)
            self.look2 = [0.0, 40.0]
            self.flujos = {id(self.player): self.world.flujo, id(p2): Flujo(self.world)}
            self.interact2 = None
            self._mitades = [pygame.Surface((S.WIDTH // 2, S.HEIGHT)) for _ in range(2)]
        self.students = []
        for i in range(S.N_STUDENTS):
            x, y = self.world.random_free_point(self.rnd)
            self.students.append(Student(x, y, i % S.VARIANTES_ESTUDIANTE, self.rnd))
        self.monsters = []
        self.planchas = []
        self.pickups = [Pickup("heyfit", x, y) for x, y in HEYFIT_SPOTS]
        self.pickups += [Pickup("planchas", x, y) for x, y in PLANCHA_SPOTS]
        self.pickups += [Pickup("SENAMHI", *POI["SENAMHI"], respawn=False),
                         Pickup("INDECI", *POI["INDECI"], respawn=False)]
        self.manchas = Manchas(*POI["manchas"])
        self.bus = Burrita()
        self.canchas = [Pichanga(c[:4], c[4], c[5], self.rnd) for c in CANCHAS]
        self.rumor = RumorSystem(self.rnd)
        self.time = 0.0
        self.bendicion = self.vaquita_visitada = False   # la bendición de Vaquita: te salva una vez de caer
        self.meter = 0
        self.avisos = Avisos(self.fonts)
        self.effects = []           # ondas, números flotantes, fantasma de Vaquita
        self.particulas = Particulas()
        self.big_map = False
        self.paused = False
        self._periodico, self.pausa_sel = None, 0             # la portada del periódico de la pausa
        self.salida, self._foto, self._foco = None, None, (S.WIDTH // 2, S.HEIGHT // 2)
        self.ending = None
        self.stats = {"curados": 0, "monstruos": 0, "planchas": 0, "coop": coop}
        self.look = [0.0, 40.0]
        self.shake = 0.0
        self.cd = {"willy": 0.0, "copier": 0.0, "rector": 0.0, "ammo_msg": 0.0, "hurt_snd": 0.0, "lleno": 0.0,
                   "tigre": 0.0, "puerta": 0.0, "ay": 0.0}
        self.hitstop, self.golpes_dir = 0.0, []
        self.hint = None             # (fuente, tiempo) parpadea en el minimapa
        self.board_stop = None
        self.interact = None
        self.rain = [(self.rnd.uniform(0, S.WIDTH), self.rnd.uniform(0, S.HEIGHT)) for _ in range(260)]
        self.dialogo = None                # conversación a pantalla completa
        self.eventos = Eventos(self)
        self.secreto = Secreto(self)
        self.misiones = Misiones(self)
        self.final = Final(self)             # batalla final contra el Tigre
        self.navega = Guia(self)               # ícono del objetivo, misiones secundarias, marcas del mapa
        self._lista_rect = None
        self.minijuego = None               # penales / encuesta: el mundo quieto, el reloj corre
        self.premio = None                  # objeto especial recién conseguido, mostrado en grande
        self.tipos_vistos = set()
        self._musica = [None, False]       # (pista actual, ¿ya sonó el aviso de apuro?)
        self.cuartos = crear_cuartos(self)
        self.dentro = None                 # cuarto donde está Chais (None = campus)
        self.afuera = START                # dónde se quedó Chais afuera
        self.fundido = 0.0
        self.fp = False                    # primera persona (tecla V)
        self.yaw = 0.0
        self.mirar = 0.0
        self.reloj = not en_aula           # en el aula inicial el día aún no arranca
        if en_aula:
            self.entrar("aula")
            self.toast(self.con_teclas(C.AULA_INICIO), 6, (255, 235, 180), icono=imagen(self.sprites, "planchas", 32))
        else:
            self._avisos_inicio()

    def _avisos_inicio(self):
        self.toast("Son las 12:00 pm. Examen a las 3:00 pm. Mira tu lista de objetivos y el mapa (M).", 5,
                   icono=imagen(self.sprites, "rectorado", 30))
        self.toast("SENAMHI ya publicó (Estadio). ENFEN sale a la 1:00 pm e INDECI a la 1:40 pm.", 6,
                   icono=imagen(self.sprites, "SENAMHI", 30))

    # ------------------------------------------------------------------
    # Utilidades
    # ------------------------------------------------------------------
    def con_teclas(self, texto):
        """«{lanzar}» → «[ESPACIO]» (de a dos, también la del J2): los avisos lo dibujan como tecla."""
        teclas = {"lanzar": ("ESPACIO", "J"), "verdad": ("Q", "L"), "usar": ("E", "K")}
        return texto.format(**{k: f"[{a}]/[{b}]" if self.coop else f"[{a}]" for k, (a, b) in teclas.items()})

    def toast(self, text, dur=3.0, color=(255, 245, 220), nivel="importante", icono=None):
        self.avisos.agregar(text, dur, color, nivel, self.player, icono)

    @staticmethod
    def unlock_time(name):
        """Segundo de juego en que se publica una fuente oficial."""
        m = S.SOURCE_UNLOCK_MIN[name]
        return m / (S.CLOCK_END_MIN - S.CLOCK_START_MIN) * S.PLAY_SECONDS

    def unlocked(self, name):
        return self.time >= self.unlock_time(name)

    @staticmethod
    def unlock_clock(name):
        m = S.CLOCK_START_MIN + S.SOURCE_UNLOCK_MIN[name]
        h = m // 60
        return f"{h if h <= 12 else h - 12}:{m % 60:02d} pm"

    def source_positions(self):
        return {"ENFEN": POI["cientifico"], "SENAMHI": POI["SENAMHI"], "INDECI": POI["INDECI"]}

    def objective(self):
        texto, pos, self.obj_icono = self._objetivo_con_icono()
        return texto, pos

    def _ayuda_cercana(self):
        """La misión secundaria pendiente más cercana (para cuando toca esperar una fuente)."""
        if not self.GUIA:
            return None
        p = self.player
        pend = self.navega.pendientes()
        return min(pend, key=lambda m: math.dist(m["pos"], (p.x, p.y))) if pend else None

    def _objetivo_con_icono(self):
        """(texto, lugar, ícono): el ícono es lo que flota sobre el objetivo y va en el panel. Si toca esperar
        una fuente, abajo (obj_sub) se sugiere ayudar a alguien del campus."""
        self.obj_sub = None
        if self.dentro:
            return (*self.dentro.objetivo(), None)
        if self.final.activa:
            texto, pos = self.final.objetivo()
            return texto, pos, "rectorado" if pos == GOAL else "tigre"
        p = self.player
        missing = [n for n in ("ENFEN", "SENAMHI", "INDECI") if n not in p.sources]
        if not missing:
            return "¡Lleva las 3 fuentes al RECTORADO!", GOAL, "rectorado"
        if p.ammo <= 0:
            return (*self.recarga(), "planchas")
        where = {"ENFEN": "Biblioteca", "SENAMHI": "Estadio UNI",
                 "INDECI": "Coliseo"}
        pos = self.source_positions()
        ready = [n for n in missing if self.unlocked(n)]
        if ready:
            n = min(ready, key=lambda k: math.dist(pos[k], (p.x, p.y)))
            if n == "ENFEN":
                return "Habla con el profe del sombrero: tiene el ENFEN (Biblioteca)", pos[n], n
            return f"Recoge el comunicado {n} — {where[n]}", pos[n], n
        n = min(missing, key=self.unlock_time)
        ayuda = self._ayuda_cercana()
        if self.monsters:
            m = min(self.monsters, key=lambda m: math.hypot(m.x - p.x, m.y - p.y))
            if ayuda:
                d = int(math.dist(ayuda["pos"], (p.x, p.y)) / 10)
                tarea = ayuda["texto"][0].lower() + ayuda["texto"][1:]
                self.obj_sub = (f"Mientras sale {n}: {tarea} · {d} m", ayuda["clave"])
            else:
                self.obj_sub = (f"{n} sale a la {self.unlock_clock(n)} ({where[n]})", n)
            return "¡Detén a los monstruos antes de que lleguen al rector!", (m.x, m.y), "monstruo"
        if ayuda:
            self.obj_sub = (f"{n} sale a la {self.unlock_clock(n)} ({where[n]}): mientras, ayuda en el campus", n)
            return f"{ayuda['texto']} ({ayuda['lugar']})", ayuda["pos"], ayuda["clave"]
        return f"Desmiente el rumor. {n} publica a la {self.unlock_clock(n)} ({where[n]})", pos[n], n

    def recarga(self):
        """Lo más cercano para recargar: la fotocopiadora o un paquete de planchas en el suelo."""
        p = self.player
        lugares = [("¡Sin planchas! Ve a la Fotocopiadora", POI["copiadora"])]
        lugares += [("¡Sin planchas! Recoge el paquete de planchas", (k.x, k.y)) for k in self.pickups
                    if k.kind == "planchas" and k.active]
        return min(lugares, key=lambda l: math.dist(l[1], (p.x, p.y)))

    # ------------------------------------------------------------------
    # Entrada
    # ------------------------------------------------------------------
    def handle_event(self, ev):
        if self.salida:
            if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                self._terminar_salida()
            return
        if self.ending:
            return
        if self.final.activa and self.final.handle_event(ev):
            return
        if self.dialogo:
            self.dialogo.handle_event(ev)
            if not self.dialogo.vivo:
                self.dialogo = None
            return
        if self.eventos.entrevista:
            self.eventos.handle_event(ev)
            return
        if self.minijuego and not self.paused and not (ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_p)):
            self.minijuego.handle_event(ev)
            return
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_ESCAPE, pygame.K_p):
                self.paused = not self.paused
                self._periodico, self.pausa_sel = None, 0
            elif self.paused and ev.key in (pygame.K_UP, pygame.K_w, pygame.K_DOWN, pygame.K_s):
                self.pausa_sel = (self.pausa_sel + (1 if ev.key in (pygame.K_DOWN, pygame.K_s) else -1)) % 3
                self.app.audio.play("pickup", 0.3)
            elif self.paused and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                if self.pausa_sel == 0:
                    self.paused = False
                else:
                    tipo = "rebobinar" if self.pausa_sel == 1 else "iris"
                    self.salida = {"tipo": tipo, "t": 0.0}
                    self.app.audio.play(tipo)
            elif self.paused and ev.key in (pygame.K_m, pygame.K_r):
                tipo = "iris" if ev.key == pygame.K_m else "rebobinar"
                self.salida = {"tipo": tipo, "t": 0.0}
                self.app.audio.play(tipo)
            elif self.paused:
                return
            elif self.coop and tecla_j2(ev.key, S.J2_LANZAR):
                with self._como(self.player2):
                    self.shoot()
            elif self.coop and tecla_j2(ev.key, S.J2_USAR):
                self._interactuar_j2()
            elif self.coop and tecla_j2(ev.key, S.J2_EXTRA) and S.ESQUIVE and self.ESQUIVE_PERMITIDO:
                if self.player2.caido <= 0 and self.player2.esquivar():
                    self.audio.play("esquive")
            elif self.coop and tecla_j2(ev.key, S.J2_PODER) and self.player2.caido <= 0:
                with self._como(self.player2):
                    self.wave()
            elif ev.key == pygame.K_SPACE:
                self.shoot()
            elif ev.key == pygame.K_e:
                self.do_interact()
            elif ev.key == pygame.K_q:
                self.wave()
            elif ev.key in (pygame.K_m, pygame.K_TAB):
                self.big_map = not self.big_map
            elif ev.key == pygame.K_v:
                self.alternar_fp()
            elif (ev.key in (pygame.K_LSHIFT, pygame.K_RSHIFT) and S.ESQUIVE and self.ESQUIVE_PERMITIDO
                  and not self.dentro):
                if self.player.esquivar():
                    self.audio.play("esquive")
                    self.effects.append({"type": "polvo", "x": self.player.x, "y": self.player.y, "t": 0.0})
        elif ev.type == pygame.MOUSEMOTION and self._raton:
            self.yaw = (self.yaw + ev.rel[0] * S.MOUSE_SENS) % math.tau
            self.mirar = min(S.MIRAR_ARRIBA, max(-S.MIRAR_ABAJO, self.mirar - ev.rel[1] * S.MIRAR_SENS))
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and not self.paused:
            if self.cam.fp:                          # en primera persona sale hacia la mira
                p = self.player
                self.shoot(target=(p.x + p.facing[0] * 100, p.y + p.facing[1] * 100))
                return
            g = self.cam.unproject_ground(*ev.pos)
            if g:
                self.shoot(target=g)

    @contextmanager
    def _como(self, jugador, camara=None, look=None):
        """Mientras dura, el juego trata a `jugador` como «el jugador» (cooperativo)."""
        antes = (self.player, self.cam, self.look, self.world.flujo)
        self.player = jugador
        if camara is not None:
            self.cam, self.look = camara, look
        if self.coop:
            self.world.flujo = self.flujos[id(jugador)]
        try:
            yield
        finally:
            self.player, self.cam, self.look, self.world.flujo = antes

    def otro(self, q):
        return self.jugadores[1] if q is self.jugadores[0] else self.jugadores[0]

    def move_vector2(self):
        k = pygame.key.get_pressed()
        return k[pygame.K_RIGHT] - k[pygame.K_LEFT], k[pygame.K_DOWN] - k[pygame.K_UP]

    def move_vector(self):
        k = pygame.key.get_pressed()
        if self.coop:                                     # J1 sólo WASD: las flechas son del J2
            return k[pygame.K_d] - k[pygame.K_a], k[pygame.K_s] - k[pygame.K_w]
        fp = self.fp and not self.dentro          # en primera persona las flechas giran
        mx = (k[pygame.K_d] or (k[pygame.K_RIGHT] and not fp)) - (k[pygame.K_a] or (k[pygame.K_LEFT] and not fp))
        my = (k[pygame.K_s] or k[pygame.K_DOWN]) - (k[pygame.K_w] or k[pygame.K_UP])
        return mx, my

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------
    def shoot(self, target=None):
        p = self.player
        if p.riding or p.shoot_cd > 0 or p.caido > 0:
            return
        if p.ammo <= 0 and p.dorado <= 0:
            if self.cd["ammo_msg"] <= 0:
                aviso = "¡Sin planchas! Ve a la fotocopiadora" if self.dentro else self.recarga()[0]
                self.toast(aviso, 2.5, (255, 160, 160), nivel="personal")
                self.cd["ammo_msg"] = 2.5
            return
        if target is None:
            best = self.objetivo_auto()
            target = (best.x, best.y) if best else (p.x + p.facing[0], p.y + p.facing[1])
        dx, dy = target[0] - p.x, target[1] - p.y
        d = math.hypot(dx, dy) or 1
        dx, dy = dx / d, dy / d
        p.mira = (dx, dy)
        pl = Plancha(p.x + dx * 16, p.y + dy * 16, dx, dy)
        self.planchas.append(pl)
        if p.dorado > 0:
            pl.oro, p.shoot_cd = True, S.SHOOT_COOLDOWN * S.DORADO_CADENCIA
        else:
            p.ammo -= 1
            p.shoot_cd = S.SHOOT_COOLDOWN
        self.stats["planchas"] += 1
        self.audio.play("shoot")

    def objetivo_auto(self):
        """A quién le caería la plancha si se pulsa ESPACIO."""
        p = self.player
        best, best_d = None, S.AUTOAIM_RANGE
        gente = self.dentro.gente if self.dentro else [] if self.final.activa else self.students
        cono = self.fp and not self.dentro
        for e in [s for s in gente if s.state == BELIEVER] + ([] if self.dentro else self.monsters):
            d = math.hypot(e.x - p.x, e.y - p.y)
            if cono and (e.x - p.x) * p.facing[0] + (e.y - p.y) * p.facing[1] < 0.85 * d:
                continue                       # en primera persona sólo lo que está adelante
            if d < best_d:
                best, best_d = e, d
        return best

    def wave(self):
        p = self.player
        if p.wave_charges <= 0:
            self.toast("Q sin carga: consigue fuentes oficiales", 2.2, (200, 220, 255), nivel="personal")
            return
        p.wave_charges -= 1
        self.effects.append({"type": "wave", "x": p.x, "y": p.y, "t": 0.0})
        self.audio.play("wave")
        for s in self.dentro.gente if self.dentro else self.students:
            if s.state == BELIEVER and math.hypot(s.x - p.x, s.y - p.y) < S.WAVE_RADIUS:
                s.cure()
                self.stats["curados"] += 1
        for m in [] if self.dentro else self.monsters:
            if math.hypot(m.x - p.x, m.y - p.y) < S.WAVE_RADIUS + m.radius:
                m.hit(S.WAVE_DAMAGE, stun=1.5)
                self.float_text(m.x, m.y, m.height, f"-{S.WAVE_DAMAGE}", (150, 200, 255))
        p.say("¡Fuentes oficiales, causa!", "curado", 1.6)

    def desbloquear(self, pj, nombre):
        """Ayudar a alguien en la campaña lo deja jugable en el Modo SUSTI."""
        if self.app.guardado.desbloquear(pj):
            self.toast(f"¡{nombre} desbloqueado para el Modo SUSTI!", 3.5, (255, 214, 90))

    def dorar(self, q, seg):
        """Hey Fit dorado: planchas doradas, más seguidas, sin gastar y con más daño."""
        if not any(o.dorado > 0 for o in self.jugadores):
            self.audio.play("aura_sube", 0.85)              # se enciende el aura: un solo sonido, aunque sean dos
        q.dorado = q.dorado_max = seg

    def float_text(self, x, y, z, text, color):
        self.effects.append({"type": "text", "x": x, "y": y, "z": z, "text": text, "color": color, "t": 0.0})

    def tomar_heyfit(self, p):
        p.heal(S.HEYFIT_HEAL)
        p.boost_t = S.HEYFIT_BOOST_TIME
        self.effects.append({"type": "heyfit", "p": p, "x": p.x, "y": p.y, "t": 0.0})

    def _interactuar_j2(self):
        with self._como(self.player2):
            self.do_interact()

    def find_interaction(self):
        p = self.player
        if p.riding or p.caido > 0:
            return None
        if self.final.activa:
            return self.final.interaccion(p)
        if self.dentro:
            return self.dentro.interaccion()
        R = S.INTERACT_RANGE
        near = lambda pos, r=R: math.hypot(pos[0] - p.x, pos[1] - p.y) < r
        if near(POI["lapida_vaquita"]):
            return ("Visitar la lápida de Vaquita", "vaquita")
        if not self.manchas.following and near((self.manchas.x, self.manchas.y)):
            return ("Llamar a Manchas", "manchas")
        secreto = self.secreto.interaccion() or self.misiones.interaccion()
        if secreto:
            return secreto
        if near(POI["cientifico"]) and self.NPCS_FIJOS:
            return ("Hablar con el profe del sombrero", "cientifico")
        if near(POI["willy"]) and self.NPCS_FIJOS:
            return ("Entrar Donde Willy", "willy")
        if near(POI["copiadora"]):
            return ("Sacar copias de planchas", "copier")
        if self.bus.stopped and near((self.bus.x, self.bus.y), 100):
            return ("Subir a la Burrita", "bus")
        for clave, (pos, texto) in PUERTAS.items():
            if near(pos, 70):
                return (texto, "puerta", clave)
        if self.coop:
            o = self.otro(p)
            if near((o.x, o.y), 70) and o.caido <= 0 and p.ammo >= 6 and o.ammo < S.PLAYER_MAX_AMMO:
                return (f"Pasarle 5 planchas a {o.nombre.title()}", "pasar")
        return None

    def do_interact(self):
        it = self.find_interaction()
        if not it:
            return
        kind, p = it[1], self.player
        if kind == "fuente_final":
            self.final.reproducir(p)
            return
        if self.dentro:
            self.salir() if kind == "salir" else self.dentro.interactuar(kind)
            return
        if kind == "pasar":
            o = self.otro(p)
            n = min(5, S.PLAYER_MAX_AMMO - o.ammo)
            p.ammo -= n
            o.ammo += n
            self.audio.play("pickup")
            self.toast(f"¡{p.nombre.title()} le pasó {n} planchas a {o.nombre.title()}!", 2.0, (200, 230, 255),
                       nivel="personal")
            return
        if kind == "puerta":
            self._puerta(it[2])
        elif kind == "vaquita":
            self.toast(C.VAQUITA_TEXT, 5, (255, 220, 220))
            if not self.vaquita_visitada:                  # una vez por partida (en coop, protege a los dos)
                self.vaquita_visitada = self.bendicion = True
                quien = "a los dos" if self.coop else ""
                self.mostrar_premio(self.sprites.vaquita, "Vaquita te cuida",
                                    f"Te salvará {quien} una vez de caer".replace("  ", " "), (255, 190, 205), False)
                self.audio.play("source")
            self.effects.append({"type": "vaquita", "x": POI["lapida_vaquita"][0],
                                 "y": POI["lapida_vaquita"][1], "t": 0.0})
        elif kind == "manchas":
            self.manchas.following = True
            self.manchas.dueno = p
            self.manchas.say("¡GUAU! ¡GUAU!", "normal", 1.5)
            self.toast("¡Manchas se une! Ladra y espanta el rumor cerca de ti.", 4, (255, 255, 255))
            self.audio.play("bark")
        elif kind == "cientifico":
            sp = "cientifico"
            if not self.unlocked("ENFEN"):
                self.hablar("Profe del sombrero", [sp], [f"El ENFEN publica su comunicado a la "
                            f"{self.unlock_clock('ENFEN')}. La ciencia verifica; el chisme no espera."])
            elif "ENFEN" not in p.sources:
                self.hablar("Profe del sombrero", [sp], [C.quitar_nombre(t) for t in C.SCIENTIST_LINES[:2]],
                            al_cerrar=lambda: self.gain_source("ENFEN"))
            else:
                self.hablar("Profe del sombrero", [sp], [C.quitar_nombre(self.rnd.choice(C.SCIENTIST_LINES))])
        elif kind == "fijas":
            self.secreto.interactuar()
        elif kind in ("bryan", "tesista", "darcy"):
            self.misiones.interactuar(kind)
        elif kind == "willy":
            if self.secreto.willy():
                return
            if self.cd["willy"] > 0:
                self.toast(f"Willy está atendiendo... {int(self.cd['willy']) + 1} s", 2.0, nivel="personal")
                return
            self.cd["willy"] = S.WILLY_COOLDOWN
            missing = [n for n in ("SENAMHI", "ENFEN", "INDECI") if n not in p.sources and self.unlocked(n)]
            tips = {"SENAMHI": C.WILLY_TIPS[0], "ENFEN": C.WILLY_TIPS[1], "INDECI": C.WILLY_TIPS[2]}
            if missing:
                tip = tips[missing[0]]
                self.hint = (missing[0], 10.0)
            else:
                tip = self.rnd.choice(C.WILLY_TIPS[3:])

            def tomar():
                self.tomar_heyfit(p)
                self.audio.play("pickup")
            self.hablar("Willy", ["willy"], [C.quitar_nombre(tip), "Toma, un Hey Fit pa'l camino."],
                        al_cerrar=tomar)
        elif kind == "copier":
            if p.ammo >= S.PLAYER_MAX_AMMO:
                self.toast(f"Ya tienes las planchas al máximo ({S.PLAYER_MAX_AMMO})", 2.0, nivel="personal")
                return
            if self.cd["copier"] > 0:
                self.toast(f"Fotocopiadora calentando... {int(self.cd['copier']) + 1} s", 2.0, nivel="personal")
                return
            self.cd["copier"] = S.COPIER_COOLDOWN
            self.world.copiando = 2.5
            p.ammo = min(S.PLAYER_MAX_AMMO, p.ammo + 12)
            self.toast("+12 planchas", 2.2, (255, 255, 255), nivel="personal")
            self.audio.play("pickup")
        elif kind == "bus":
            p.riding = self.bus
            p.board_stop = self.bus.stop_i
            self.toast("¡A bordo! Bajas en el siguiente paradero", 2.4, nivel="personal")
            self.audio.play("honk")

    def mostrar_premio(self, img, texto, sub, color=(255, 220, 90), brillo=True):
        self.premio = {"img": img, "texto": texto, "sub": sub, "t": 0.0, "color": color, "brillo": brillo}

    def _draw_premio(self, surf):
        pr = self.premio
        if not pr:
            return
        t = pr["t"]
        if t > 2.4:
            self.premio = None
            return
        k = min(1.0, t / 0.25) * min(1.0, (2.4 - t) / 0.3)
        cx, cy, R = S.WIDTH // 2, 345, 135
        rayos = pygame.Surface((2 * R, 2 * R), pygame.SRCALPHA)
        for i in range(12):
            a = t * 0.9 + i * math.tau / 12
            pts = [(R, R), (R + math.cos(a - 0.12) * R, R + math.sin(a - 0.12) * R),
                   (R + math.cos(a + 0.12) * R, R + math.sin(a + 0.12) * R)]
            pygame.draw.polygon(rayos, (*pr["color"], int(90 * k)), pts)
        surf.blit(rayos, (cx - R, cy - R))
        z = 150 / pr["img"].get_height() * k
        img = pygame.transform.scale(pr["img"], (int(pr["img"].get_width() * z) or 1, int(pr["img"].get_height() * z) or 1))
        if pr["brillo"]:
            brillo_dorado(img, t + 1.0)
        surf.blit(img, img.get_rect(center=(cx, cy - 10 + 4 * math.sin(t * 4))))
        if k > 0.6:
            ui.text(surf, self.app.fonts_menu, pr["texto"], (cx, cy + 100), 34, pr["color"], True, "center")
            ui.text(surf, self.app.fonts_menu, pr["sub"], (cx, cy + 135), 20, (255, 255, 255), True, "center")

    def _en_nombre_de(self, fn):
        """En cooperativo, lo que pasa después (al cerrar una charla o terminar un minijuego) es para quien empezó."""
        actor = self.player
        if fn is None or not self.coop or actor is self.jugadores[0]:
            return fn

        def hecho(*args):
            with self._como(actor):
                return fn(*args)
        return hecho

    def jugar(self, minijuego):
        minijuego.al_terminar = self._en_nombre_de(minijuego.al_terminar)
        self.minijuego = minijuego

    def hablar(self, nombre, retratos, lineas, opciones=None, al_cerrar=None, nombres=None, turnos=None):
        """retratos: nombres de personaje (assets/personajes/<n>_habla.png); nombres: quién es cada uno."""
        opciones = [(t, self._en_nombre_de(fn)) for t, fn in opciones] if opciones else opciones
        self.dialogo = Dialogo(self, nombre, retratos, lineas, opciones, self._en_nombre_de(al_cerrar), nombres,
                               turnos)

    def gain_source(self, name):
        p = self.player
        p.sources.add(name)
        for q in self.jugadores:                       # en cooperativo, la verdad se carga para los dos
            q.wave_charges += 1
        self.toast(C.SOURCE_INFO[name], 4.5, (200, 230, 255), icono=imagen(self.sprites, name, 32))
        self.toast(f"+1 VERDAD [Q]  ({len(p.sources)}/3 fuentes)", 2.6, (150, 200, 255), nivel="personal")
        self.audio.play("source")
        if len(p.sources) == 3:
            self.toast("¡Tienes las 3 fuentes! Corre al RECTORADO.", 5, (255, 230, 120))

    # ------------------------------------------------------------------
    # Actualización
    # ------------------------------------------------------------------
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
        self._t_anim = getattr(self, "_t_anim", 0.0) + dt
        if self.final.activa:
            dt = self.final.escala_tiempo(dt)
        self.avisos.update(dt)
        self.navega.update(dt)
        if self.premio:
            self.premio["t"] += dt
        self._update_effects(dt)
        if self.hitstop > 0 and not self.ending:
            self.hitstop -= dt
            self.update_camera(dt)
            return
        if self.ending:
            self.ending["t"] += dt
            if self.ending["t"] > 3.0:
                self.app.go_end(self.ending["win"], self.ending["reason"], self.stats, self.time)
            self.update_camera(dt)
            return
        if self.dialogo and not self.dialogo.vivo:
            self.dialogo = None
        if self.dialogo:                 # conversando: el mundo y el reloj se detienen
            self.dialogo.update(dt)
            self.update_camera(dt)
            return
        if self.eventos.entrevista:
            self.eventos.update_entrevista(dt)
            self.update_camera(dt)
            return
        if self.final.cine:                # cinemática: sólo se mueve lo que el guion anima
            self.final.update(dt)
            self.update_camera(dt)
            return

        if not self.reloj:
            self._update_tutorial(dt)
            return
        if self.minijuego:
            self._reloj(dt)
            self.minijuego.update(dt)
            if not self.minijuego.vivo:
                self.minijuego = None
            if self.time >= S.PLAY_SECONDS:
                self.minijuego = None
                self._check_lose()
            self.update_camera(dt)
            return
        frac = self._reloj(dt)

        p = self.player
        mv = self.move_vector() if p.caido <= 0 else (0, 0)
        fp = self.fp and not self.dentro
        if fp:
            mv = self._mover_fp(dt, mv)
        p.update(dt, mv, self.zona)
        if fp:
            p.facing = (math.sin(self.yaw), -math.cos(self.yaw))
        if self.coop:
            self._update_j2(dt)
        if self.dentro:
            self.dentro.update(dt)
            if self.dentro.debe_salir():
                self.salir()
        com = self.cuartos["comedor"]
        if self.eventos.almuerzo == 2 and not com.vaciado and self.dentro is not com:
            com.vaciar()
        obj = self._afuera() if self.dentro else p
        self.world.update(dt)
        final = self.final.activa                # en la batalla final el campus espera
        if not final:
            self._update_bus(dt)
            self.eventos.update(dt)
            self.secreto.update(dt)
            self.misiones.update(dt)
        for c in self.canchas:
            c.update(dt)
        for s in [] if final else self.students:
            s.update(dt, self.world)
        if not final:
            self.rumor.update(dt, frac, self.students, self.monsters, obj, self.world)
            self._handle_rumor_events()
            if self.final.vigilar():
                self.update_camera(dt)
                return
        self.students = [s for s in self.students if s.alive]
        self.caminos_t -= dt
        if self.caminos_t <= 0 and any(m.chasing for m in self.monsters):
            self.caminos_t = 0.35
            self.world.flujo.actualizar(obj.x, obj.y)
            if self.coop:
                self.flujos[id(self.player2)].actualizar(self.player2.x, self.player2.y)
        self._update_monsters(dt, obj)
        self.salvar_con_vaquita()
        if self.coop:
            self._coop_caidos(dt)
        self._update_planchas(dt)
        if final or self.final.quiebre:
            self.final.update(dt)
        self._update_pickups(dt)
        self._update_manchas(dt, obj)
        self.interact = self.find_interaction()
        self._check_goal()
        self._check_lose()
        if self.ending:
            self.eventos.entrevista = None
        self.update_camera(dt)

    def _update_j2(self, dt):
        p2 = self.player2
        p2.update(dt, self.move_vector2() if p2.caido <= 0 and not self._quieto(p2) else (0, 0), self.zona)
        with self._como(p2):
            self._update_pickups(dt)
            self.interact2 = self.find_interaction()

    def salvar_con_vaquita(self):
        """La bendición de Vaquita: una vez por partida, a quien iba a caer lo deja en pie (en coop, al primero)."""
        if not self.bendicion or self.final.estado == "decide":
            return
        for q in self.jugadores:
            if q.hp <= 0 and q.caido <= 0:
                self.bendicion = False
                q.hp, q.invul = q.max_hp * 0.3, 1.6
                self.effects.append({"type": "espiritu", "x": q.x, "y": q.y, "t": 0.0, "q": q})
                self.toast("¡Vaquita te protegió! Su bendición ya se usó.", 3.2, (255, 190, 205))
                self.audio.play("bark")
                self.audio.play("cure")
                self.shake = max(self.shake, 0.3)
                return

    def _coop_caidos(self, dt):
        """Rendido no es perder: despierta solo, o mucho antes si su pata se le para al lado."""
        for q in self.jugadores:
            o = self.otro(q)
            if q.caido <= 0 and q.hp <= 0:
                q.caido, q.hp = S.COOP_REVIVIR, 0.0
                self.audio.play("lose")
                self.toast(f"¡{q.nombre.title()} cayó rendido! {o.nombre.title()}: párate a su lado para despertarlo.",
                           3.5, (255, 170, 120))
            elif q.caido > 0:
                cerca = o.caido <= 0 and math.hypot(o.x - q.x, o.y - q.y) < 75
                q.caido -= dt * (4 if cerca else 1)
                if q.caido <= 0:
                    q.caido, q.hp, q.invul = 0.0, q.max_hp * 0.5, 1.5
                    self.audio.play("source")
                    self.toast(f"¡{q.nombre.title()} se despertó!", 2.2, (170, 255, 190), nivel="personal")

    @property
    def anim(self):
        """Reloj de las animaciones: corre siempre (el del examen se congela con el rector y en la batalla final)."""
        return getattr(self, "_t_anim", self.time)

    def _reloj(self, dt):
        """Avanza la hora del examen con sus avisos. Devuelve la fracción del día."""
        before = self.time
        if not self.reunido and not self.final.activa:    # con el rector o en la batalla final, el reloj no corre
            self.time += dt
        frac = self.time / S.PLAY_SECONDS
        if before < APURO * S.PLAY_SECONDS <= self.time:
            self.toast("2:30 pm — ¡Media hora para el examen! ¡Apúrate!", 4, (255, 150, 120))
        self._elegir_musica(frac)
        for name in ("ENFEN", "INDECI"):
            if before < self.unlock_time(name) <= self.time:
                if name == "ENFEN":
                    txt = "¡ENFEN publicó! Lo tiene el profe del sombrero: habla con él frente a la Biblioteca."
                else:
                    txt = "¡INDECI publicó su comunicado! Recógelo en el Coliseo."
                self.toast(f"{self.unlock_clock(name)} — {txt}", 5, (200, 230, 255),
                           icono=imagen(self.sprites, name, 32))
                self.audio.play("source")
                self.hint = (name, 8.0)
        for k in self.cd:
            self.cd[k] = max(0.0, self.cd[k] - dt)
        if self.hint:
            self.hint = (self.hint[0], self.hint[1] - dt) if self.hint[1] > dt else None
        return frac

    # ------------------------------------------------------------------
    # Primera persona
    # ------------------------------------------------------------------
    def alternar_fp(self):
        if self.final.activa:
            return
        if self.coop:
            self.toast("En cooperativo no hay primera persona", 2.0, nivel="personal")
            return
        self.fp = not self.fp
        p = self.player
        if self.fp:
            self.yaw = math.atan2(p.facing[0], -p.facing[1])
            self.mirar = 0.0
            msg = ("Primera persona al salir: adentro la cámara es fija" if self.dentro
                   else "Primera persona: mouse para mirar (también arriba y abajo), WASD para moverte, V para volver")
        else:
            msg = "Tercera persona (V: primera persona)"
        self.toast(msg, 2.6, nivel="personal")

    @property
    def _raton(self):
        """¿El mouse mueve la vista? Sólo en primera persona y jugando en el campus."""
        return (self.fp and not self.dentro and not self.paused and not self.ending
                and not self.eventos.entrevista and not self.big_map and not self.dialogo and not self.minijuego)

    def _capturar_mouse(self):
        quiero = self._raton and not getattr(self.app, "headless", False)
        if quiero != pygame.event.get_grab():
            pygame.event.set_grab(quiero)
            pygame.mouse.set_visible(not quiero)

    def giro_flechas(self):
        k = pygame.key.get_pressed()
        return k[pygame.K_RIGHT] - k[pygame.K_LEFT]

    def _mover_fp(self, dt, mv):
        """El mouse (o las flechas) gira; W/S avanzan y A/D van de costado."""
        self.yaw = (self.yaw + self.giro_flechas() * S.GIRO * dt) % math.tau
        lado, paso = mv[0], -mv[1]
        if not (lado or paso):
            return (0, 0)
        s, c = math.sin(self.yaw), math.cos(self.yaw)
        return (s * paso + c * lado, -c * paso + s * lado)

    def _relativo(self, x, y):
        """(costado, adelante) de un punto respecto de hacia dónde mira Chais."""
        p, s, c = self.player, math.sin(self.yaw), math.cos(self.yaw)
        dx, dy = x - p.x, y - p.y
        return dx * c + dy * s, dx * s - dy * c

    def _draw_golpes_dir(self, surf):
        """Arcos rojos en el borde: desde dónde te están pegando (arriba = adelante)."""
        r = 270
        capa = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        for x, y, t in self.golpes_dir:
            lado, frente = self._relativo(x, y)
            a = math.atan2(lado, frente)
            alfa = int(220 * min(1.0, t / 0.5))
            for w, extra in ((16, 0.0), (6, 0.12)):
                pygame.draw.arc(capa, (230, 30, 40, alfa), (0, 0, 2 * r, 2 * r),
                                math.pi / 2 - a - 0.38 - extra, math.pi / 2 - a + 0.38 + extra, w)
        surf.blit(capa, (S.WIDTH // 2 - r, S.HEIGHT // 2 - r))

    def _draw_fp(self, surf):
        cam, p = self.cam, self.player
        cx, cy = S.WIDTH // 2, S.HEIGHT - 158
        # brújula al objetivo (arriba = hacia donde miras)
        _, (tx, ty) = self.objective()
        ui.panel(surf, (cx - 34, cy - 34, 68, 68), alpha=150, border=S.AMARILLO, radius=34)
        lado, frente = self._relativo(p.x, p.y - 1000)
        n = math.atan2(lado, frente)
        ui.text(surf, self.fonts, "N", (cx + math.sin(n) * 26, cy - math.cos(n) * 26), 13, (255, 255, 255), True,
                "center")
        lado, frente = self._relativo(tx, ty)
        if math.hypot(lado, frente) > 60:
            a = math.atan2(lado, frente)
            pts = [(cx + math.sin(a + da) * r, cy - math.cos(a + da) * r) for da, r in ((0, 33), (0.32, 22),
                                                                                         (-0.32, 22))]
            pygame.draw.polygon(surf, S.AMARILLO, pts)
            pygame.draw.polygon(surf, (60, 30, 20), pts, 2)
        img = imagen(self.sprites, self.obj_icono, 22)
        surf.blit(img, img.get_rect(center=(cx, cy)))
        # mira fija y la mano con la plancha
        my = int(cam.cy + 70)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pygame.draw.line(surf, (255, 255, 255), (cx + dx * 4, my + dy * 4), (cx + dx * 10, my + dy * 10), 2)
        if S.ESQUIVE and p.esquive_cd > 0:
            k = 1 - p.esquive_cd / S.ESQUIVE_CD
            pygame.draw.arc(surf, (120, 190, 255), (cx - 18, my - 18, 36, 36), math.pi / 2, math.pi / 2 + k * math.tau, 3)
        if p.speech:
            ui.bubble(surf, self.fonts, p.speech[0], cx, int(S.HEIGHT * 0.58), p.speech[1])
        if p.hurt_t > 0:                       # en primera persona no se ve parpadear a Chais
            if not hasattr(self, "_golpe"):
                self._golpe = pygame.Surface((S.WIDTH, S.HEIGHT))
                self._golpe.fill((200, 20, 30))
            self._golpe.set_alpha(int((110 if S.DESTELLOS else 35) * min(1.0, p.hurt_t / 0.25)))
            surf.blit(self._golpe, (0, 0))
        if p.riding or p.ammo <= 0:
            return
        bob = math.sin(p.anim_t * 9) * 6 if p.moving else 0
        tiro = p.shoot_cd / S.SHOOT_COOLDOWN
        clave = p.pj if p.pj in self.sprites.manos_fp else "chais"
        if getattr(p, "poder_t", 0) > 0 and p.pj in ("edy", "darcy"):     # en su poder: el balón o las cartas
            clave = {"edy": "edy_balon", "darcy": "darcy_cartas"}[p.pj]
        if getattr(self, "_mano_de", None) != clave:
            m = self.sprites.manos_fp[clave]
            self._mano, self._mano_de = pygame.transform.scale(m, (m.get_width() * 5, m.get_height() * 5)), clave
        k = 1 - tiro if tiro > 0 else 1.0
        arco = math.sin(math.pi * min(1.0, k / 0.45)) if k < 0.45 else 0.0
        vuelta = (1 - (k - 0.45) / 0.55) * 0.35 if k >= 0.45 and tiro > 0 else 0.0
        papel = clave in self.sprites.manos_lanza
        saca = math.sin(math.pi * (k - 0.45) / 0.55) if papel and k >= 0.45 and tiro > 0 else 0.0
        mano = self._mano
        if papel:                                    # derecha: una hoja; la suelta y saca otra del paquete
            self._paquete_fp(surf, p, bob, saca)
            cual = "vacia" if tiro > 0 and 0.16 < k < 0.72 else "hoja"
            clave_m = (clave, cual)
            if getattr(self, "_mano_l_de", None) != clave_m:
                m = self.sprites.manos_lanza[clave][cual]
                self._mano_l, self._mano_l_de = pygame.transform.scale(m, (m.get_width() * 5, m.get_height() * 5)), clave_m
            mano = self._mano_l
        img = pygame.transform.rotate(mano, 34 * arco - 10 * vuelta + 18 * saca) if tiro > 0 else mano
        surf.blit(img, img.get_rect(bottomright=(S.WIDTH - 250 + bob - 150 * arco - 330 * saca,
                                                 S.HEIGHT + 22 + abs(bob) - 110 * arco + 60 * vuelta + 40 * saca)))

    def _paquete_fp(self, surf, p, bob, saca):
        """La otra mano sostiene el paquete de planchas (más alto mientras más quedan)."""
        if getattr(self, "_izq_de", None) != self._mano_de:
            self._izq, self._izq_de = pygame.transform.flip(self._mano, True, False), self._mano_de
        x, y = 120 - bob * 0.6, S.HEIGHT + 30 + abs(bob) * 0.6 - 14 * saca
        r = self._izq.get_rect(bottomleft=(x, y))
        capas = min(5, 1 + p.ammo // 4)
        for i in range(capas, 0, -1):                  # hojas apiladas sobre la que ya tiene en la mano
            ox, oy = r.x + 46 - i * 2, r.y + 18 - i * 7
            pts = [(ox, oy + 26), (ox + 92, oy), (ox + 130, oy + 52), (ox + 38, oy + 78)]
            pygame.draw.polygon(surf, (246, 244, 236) if i % 2 else (232, 230, 222), pts)
            pygame.draw.polygon(surf, (40, 34, 44), pts, 3)
        surf.blit(self._izq, r)

    def _update_tutorial(self, dt):
        """Aula inicial: el reloj y el campus esperan a que Chais salga."""
        self._elegir_musica(0.0)
        for k in self.cd:
            self.cd[k] = max(0.0, self.cd[k] - dt)
        self.player.update(dt, self.move_vector(), self.zona)
        if self.coop:
            self._update_j2(dt)
        self.dentro.update(dt)
        if self.dentro.debe_salir():
            self.salir()
        self._update_planchas(dt)
        self.interact = self.find_interaction()
        self.update_camera(dt)

    def _elegir_musica(self, frac):
        """Prioridad: rectorado > aula (salvo apuro) > Hey Fit dorado > apuro > fase 3 / Tigre cerca > fase."""
        if self.final.activa:
            return
        p = self.player
        r = 800 if self._musica[0] == "tigre" else 550
        tigre = any(m.tiger and math.hypot(m.x - p.x, m.y - p.y) < r for m in self.monsters)
        fase = RumorSystem.phase(frac)
        sala = self.dentro.nombre if self.dentro else None
        if sala == "rectorado":
            n = "rectorado"
        elif sala == "aula" and frac < APURO:
            n = "aula"
        elif p.dorado > 0 and S.MUSICA_DORADO:
            n = "dorado"
        elif frac >= APURO:
            n = "apuro" if not self._musica[1] or self._musica[0] == "apuro" else "apuro2"
            self._musica[1] = True
        elif tigre or fase == 2:          # la recta final es el tema del jefe
            n = "tigre"
        else:
            n = ("fase1", "fase2")[fase]
        self._musica[0] = n
        self.app.musica.poner(n)

    def update_camera(self, dt):
        if self.final.activa and not self.dentro:      # batalla final: una sola cámara sobre la plaza
            self.fundido = max(0.0, self.fundido - dt)
            sx = sy = 0.0
            if self.shake > 0:
                self.shake -= dt
                sx, sy = self.rnd.uniform(-8, 8), self.rnd.uniform(-8, 8)
            x, y = self.final.camara()
            self.cam.look_at(x + sx, min(self.final.tope_camara, y) + sy)
            return
        if self.coop and self.cam is not getattr(self, "cam2", None):
            with self._como(self.player2, self.cam2, self.look2):
                self.update_camera(dt)
        p = self.player
        self.fundido = max(0.0, self.fundido - dt)
        if self.dentro:
            sx = sy = 0.0
            if self.shake > 0:
                self.shake -= dt
                sx, sy = self.rnd.uniform(-6, 6), self.rnd.uniform(-6, 6)
            self.cam.look_at(self.dentro.cx + sx, self.dentro.cy + self.dentro.mirar + sy)
            return
        if self.fp:
            sx = sy = 0.0
            if self.shake > 0:
                self.shake -= dt
                sx, sy = self.rnd.uniform(-4, 4), self.rnd.uniform(-4, 4)
            z = (S.OJO + 22) if p.riding else S.OJO + (math.sin(p.anim_t * 9) * 1.6 if p.moving else 0)
            self.cam.primera(p.x + sx, p.y + sy, self.yaw, z, self.mirar)
            return
        if p.moving:
            tx, ty = p.facing[0] * S.CAM_LOOKAHEAD, p.facing[1] * S.CAM_LOOKAHEAD
        else:
            tx, ty = self.look[0], self.look[1]
        k = min(1.0, dt * 2.5)
        self.look[0] += (tx - self.look[0]) * k
        self.look[1] += (ty - self.look[1]) * k
        sx = sy = 0.0
        if self.shake > 0:
            self.shake -= dt
            sx, sy = self.rnd.uniform(-8, 8), self.rnd.uniform(-8, 8)
        ty = min(3540.0, p.y + self.look[1])     # no mostrar el vacío al sur del mapa
        self.cam.look_at(p.x + self.look[0] + sx, ty + sy)

    def _update_bus(self, dt):
        was_stopped = self.bus.stopped
        self.bus.update(dt)
        if not was_stopped and self.bus.stopped and abs(self.bus.y - self.player.y) < 600:
            self.audio.play("honk")
            self.bus.say(self.bus.stop_name(), "normal", 2.5)
        for p in self.jugadores:
            if p.riding and self.bus.stopped and self.bus.stop_i != getattr(p, "board_stop", None):
                with self._como(p):
                    self._bajar_del_bus(p)

    def _bajar_del_bus(self, p):
        p.riding = None
        ang = self.bus.ang + math.pi / 2
        for side in (1, -1):
            x = self.bus.x + math.cos(ang) * 50 * side
            y = self.bus.y + math.sin(ang) * 50 * side
            if not self.world.blocked(x, y, p.radius):
                p.x, p.y = x, y
                break
        self.toast(f"Bajaste en {self.bus.stop_name()}", 2.2, nivel="personal")

    def _handle_rumor_events(self):
        for kind, data in self.rumor.events:
            if kind == "seed":
                if hasattr(data, "x"):
                    self.sonar("seed", data.x, data.y)
                else:
                    self.audio.play("seed")
                self.toast("Alguien reenvió el audio...", 2.5, (180, 255, 190), nivel="ambiente")
            elif kind == "monster":
                if hasattr(data, "x"):
                    self.sonar("monster", data.x, data.y)
                else:
                    self.audio.play("monster")
                self.toast("Se formó un monstruo del rumor", 3.5, (255, 150, 150), nivel="ambiente")
                data.say("¡CIERRAN LA UNI!", "monstruo", 2.0)
                if data.tipo in C.TIPO_AVISO and data.tipo not in self.tipos_vistos:
                    self.tipos_vistos.add(data.tipo)
                    self.toast(C.TIPO_AVISO[data.tipo], 5, (180, 255, 200))
            elif kind == "altavoz":
                self.effects.append({"type": "altavoz", "x": data.x, "y": data.y, "t": 0.0})
                if abs(data.y - self.player.y) < 600:
                    self.sonar("seed", data.x, data.y)
            elif kind == "megafono":
                self.soltar_megafono()
        self.rumor.events.clear()

    def soltar_megafono(self):
        """2:00 pm: se oye al Tigre a lo lejos y aparece el Megáfono donde haya más gente."""
        libres = [s for s in self.students if s.state != BELIEVER
                  and math.hypot(s.x - GOAL[0], s.y - GOAL[1]) > 700
                  and all(math.hypot(s.x - q.x, s.y - q.y) > 450 for q in self.jugadores)]
        if libres:
            s = max(libres, key=lambda a: sum(math.hypot(a.x - b.x, a.y - b.y) < 250 for b in libres))
            x, y = s.x, s.y
        else:
            x, y = self.player.x, self.player.y - 600
        x, y = self.world.nearest_free(x, y, 30)
        self.monsters.append(MegafonoCampana(x, y, lambda: self.students, 1.4 if self.coop else 1.0))
        self.audio.play("tiger")
        self.shake = 0.8
        self.toast("2:00 pm — Algo grande se está juntando en el Rectorado...", 4, (255, 180, 80))
        self.toast("¡Un MEGÁFONO grita el audio! Búscalo en el mapa y cállalo.", 5, (255, 150, 130),
                   icono=imagen(self.sprites, "monstruo", 30))

    def _grito_campana(self, m, tipo):
        """El Megáfono golpea a todo el que esté en el cono (o cerca) y convence a unos pocos."""
        self.sonar("seed" if tipo == "grito" else "wave", m.x, m.y)
        if tipo == "grito":
            self.shake = max(self.shake, 0.3)
            oyen = [s for s in self.students if s.state != BELIEVER and s.immune <= 0 and m.en_cono(s.x, s.y)]
            for s in oyen[:S.CAMP_MEGA_CONVENCE]:
                s.believe()
        else:
            self.effects.append({"type": "altavoz", "x": m.x, "y": m.y, "t": 0.0})
        for q in self.jugadores:
            dx, dy = q.x - m.x, q.y - m.y
            d = math.hypot(dx, dy) or 1
            dentro = m.en_cono(q.x, q.y) if tipo == "grito" else d < S.PULSO_RADIO + q.radius
            if self.dentro or q.riding or q.caido > 0 or not dentro:
                continue
            dano = S.CAMP_MEGA_GRITO if tipo == "grito" else S.CAMP_MEGA_PULSO
            q.damage(dano)
            with self._como(q):
                self._golpe_desde(m.x, m.y)
                self._empujar(dx / d, dy / d, 60 if tipo == "grito" else 100)
            self.audio.play("hurt")
            self.float_text(q.x, q.y, 70, f"-{dano}", (255, 130, 80))

    def _objetivo(self, m):
        en_pie = [q for q in self.jugadores if q.caido <= 0 and not self._quieto(q)] or self.jugadores
        return min(en_pie, key=lambda q: math.hypot(q.x - m.x, q.y - m.y))

    def _update_monsters(self, dt, obj):
        self._tigres_medianos(dt)
        for m in self.monsters:
            if not m.alive:
                self._monster_defeated(m)
                continue
            if self.coop:
                q = self._objetivo(m)
                with self._como(q):
                    self._procesar_monstruo(m, dt, q)
            else:
                self._procesar_monstruo(m, dt, obj)
        self.monsters = [m for m in self.monsters if m.alive]
        if self.coop:
            for q in self.jugadores:
                with self._como(q):
                    self._ondas_rugido()
        else:
            self._ondas_rugido()

    def _procesar_monstruo(self, m, dt, obj):
        p = self.player
        m.update(dt, self.world, obj)
        a = m.ataque
        if m.tiger and a and a["tipo"] == "embestida":       # raspa el suelo, levanta polvo y derrapa
            cada = {"aviso": 0.22, "carga": 0.1, "frena": 0.07}.get(a["fase"])
            if cada and int(a["t"] / cada) != int(max(0.0, a["t"] - dt) / cada):
                self.effects.append({"type": "polvito", "x": m.x - m.mira[0] * 34, "y": m.y - m.mira[1] * 20 + 6,
                                     "t": 0.0, "u": m.mira})
        if m.rugido:
            m.rugido = False
            self.sonar("tiger", m.x, m.y)
        for tipo, dato in m.golpes:
            self._golpe_tigre(m, tipo, dato)
        m.golpes.clear()
        m.mordida_cd = max(0.0, m.mordida_cd - dt)
        m.muerde = max(0.0, m.muerde - dt)
        d, eje = (1e9, None) if self.dentro else m.contacto(p.x, p.y)
        toca = d < m.alcance(p.radius)
        if m.tiger and toca and not p.riding:
            self._empujon_tigre(m, d, eje)
        elif toca and m.stun <= 0 and m.mordida_cd <= 0 and not isinstance(m, MegafonoCampana):
            m.mordida_cd, m.muerde = S.MORDIDA_CADA, S.MORDIDA_DUR
            p.damage(S.MONSTER_DAMAGE_PER_SEC * S.MORDIDA_CADA)
            if p.hurt_t > 0:
                self.particulas.mordida(p.x, p.y, p.height * 0.55)
            self.audio.play("mordida")
            self._golpe_desde(m.x, m.y)
        if not m.warned and not m.guard and math.hypot(m.x - GOAL[0], m.y - GOAL[1]) < 700:
            m.warned = True
            self.toast("¡Un monstruo va al Rectorado! ¡Detenlo!", 3.5, (255, 140, 120),
                       icono=imagen(self.sprites, "monstruo", 30))
        if m.reached and self.reunido:
            m.reached = False                    # se queda en la puerta: el rector está reunido
            if not m.toco:
                m.toco = True
                self.audio.play("toc")
                self.toast("¡Toc, toc! Un monstruo golpea, pero el rector está reunido contigo.", 3.5,
                           (255, 200, 150), icono=imagen(self.sprites, "rectorado", 30))
        elif m.reached:
            m.alive = False
            self.meter += self.misiones.absorber(2 if m.tiger and not m.mediano else 1)
            self.shake = 0.6
            self.audio.play("gong")
            who = "¡EL TIGRE" if m.tiger else "¡Un monstruo"
            self.toast(f"{who} le contó el rumor al rector! ({min(self.meter, 3)}/3)", 4, (255, 120, 120),
                       icono=imagen(self.sprites, "tigre" if m.tiger else "monstruo", 30))

    def _empujar(self, ux, uy, dist):
        p = self.player
        for _ in range(max(1, int(dist // 8))):
            p.x, p.y = self.world.move(p.x, p.y, ux * 8, uy * 8, p.radius)

    def _golpe_tigre(self, m, tipo, dato):
        """Efecto de los ataques del Tigre sobre Chais (zarpazo, embestida, choque contra pared, rugido)."""
        p = self.player
        if tipo == "embiste":                                  # la captura de pantalla te embiste
            if not p.riding:
                dano = S.EMBISTE_DANO_CAMPANA
                p.damage(dano)
                self.particulas.impacto(p.x, p.y, p.height * 0.5, (255, 140, 110), 10)
                self._golpe_desde(m.x, m.y)
                self._empujar(*dato, 90)
                self.audio.play("hurt")
                self.float_text(p.x, p.y, 70, f"-{dano}", (255, 130, 80))
            return
        if tipo in ("grito", "pulso"):
            self._grito_campana(m, tipo)
            return
        if tipo == "rugido":
            self.effects.append({"type": "rugido", "x": dato[0], "y": dato[1], "t": 0.0, "pego": False,
                                 "k": self._dano_tigre(m)})
            self.shake = max(self.shake, 0.35)
            return
        if tipo == "choque":
            self.shake = max(self.shake, 0.5)
            self.audio.play("gong")
            self.effects.append({"type": "polvo", "x": dato[0], "y": dato[1], "t": 0.0})
            self.float_text(dato[0], dato[1], 60, "¡ATURDIDO!", S.AMARILLO)
            if self.final.en_arena:
                self.final.arena.choque(*dato)
            return
        if self.dentro or p.riding:
            return
        if tipo == "zarpazo":
            dano, (ux, uy), dist = S.ZARPAZO_DANO, dato, 50
        else:
            ux, uy = dato
            lado = 1 if (p.x - m.x) * -uy + (p.y - m.y) * ux >= 0 else -1
            dano, (ux, uy), dist = S.EMBESTIDA_DANO, (-uy * lado * 0.8 + ux * 0.6, ux * lado * 0.8 + uy * 0.6), 90
        dano = round(dano * self._dano_tigre(m))
        p.damage(dano)
        self.particulas.impacto(p.x, p.y, p.height * 0.5, (255, 170, 90), 12)
        self._golpe_desde(m.x, m.y)
        self._empujar(ux, uy, dist)
        self.cd["tigre"] = S.TIGRE_GOLPE_CD
        self.shake = max(self.shake, 0.35)
        self.audio.play("hurt")
        self.float_text(p.x, p.y, 70, f"-{dano}", (255, 130, 80))

    def _dano_tigre(self, m):
        """Cuánto pegan los golpes de este Tigre (la arena de la campaña los ajusta; enfurecido ataca más
        seguido, así que cada golpe duele un poco menos)."""
        return self.final.dano(m) * (S.FURIA_DANO_CAMPANA if m.furia else 1.0)

    def _ondas_rugido(self):
        p = self.player
        for e in self.effects:
            if e["type"] != "rugido" or e["pego"] or self.dentro or p.riding:
                continue
            r = S.RUGIDO_RADIO * min(1.0, e["t"] / 0.55)
            d = math.hypot(p.x - e["x"], p.y - e["y"])
            if r - 34 < d < r + p.radius:
                if self.final.en_arena and self.final.arena.cubre(e["x"], e["y"], p.x, p.y):
                    if p not in e.setdefault("cubiertos", []):
                        e["cubiertos"].append(p)
                        self.float_text(p.x, p.y, 70, "¡Cubierto!", (150, 230, 255))
                    continue
                e["pego"] = True
                dano = round(S.RUGIDO_DANO * e.get("k", self.final.dano()))
                p.damage(dano)
                self.particulas.impacto(p.x, p.y, p.height * 0.5, (255, 150, 60), 10)
                self._golpe_desde(e["x"], e["y"])
                self._empujar((p.x - e["x"]) / (d or 1), (p.y - e["y"]) / (d or 1), 70)
                self.audio.play("hurt")
                self.float_text(p.x, p.y, 70, f"-{dano}", (255, 130, 80))

    def _tigres_medianos(self, dt):
        """A media vida el Tigre se parte en 3 medianos (zarpazo, embestida, rugido); a los 20 s se juntan."""
        for m in [m for m in self.monsters if m.dividir and m.alive]:
            m.dividir = False
            self.monsters.remove(m)
            final = self.final.activa                  # en la batalla final no se vuelven a juntar solos
            g = {"tigres": [], "t": 1e9 if final else S.TIGRE_DIVIDIDO, "max": m.max_hp, "guard": m.guard,
                 "punto": None, "caza": m.caza}
            base = math.atan2(m.mira[1], m.mira[0])
            for i, tipo in enumerate(("zarpazo", "embestida", "rugido")):
                a = base + (i - 1) * 2.1
                x, y = self.world.nearest_free(m.x + math.cos(a) * 110, m.y + math.sin(a) * 110, 20)
                guard = (m.guard[0] + math.cos(a) * 90, m.guard[1] + math.sin(a) * 90) if m.guard else None
                t = Monster(x, y, 2, tiger=True, guard=guard, mediano=tipo)
                t.max_hp = t.hp = m.hp / 3
                t.route_i, t.grupo, t.mira = m.route_i, g, (math.cos(a), math.sin(a))
                t.espera, t.pausa = 0.1, 0.12 * i          # atacan al toque, apenas escalonados
                t.caza = t.warned = True                   # divididos te cazan: no se van al Rectorado
                g["tigres"].append(t)
                self.monsters.append(t)
            self.effects.append({"type": "polvo", "x": m.x, "y": m.y, "t": 0.0})
            self.sonar("tiger", m.x, m.y)
            self.shake = 0.6
            self.toast("¡EL TIGRE SE PARTIÓ EN TRES! Derrota a los tres." if final else
                       f"¡EL TIGRE SE PARTIÓ EN TRES! Derrótalos antes de {int(S.TIGRE_DIVIDIDO)} s "
                       "o se vuelven a juntar.", 4.5, (255, 180, 80))
        grupos = {id(m.grupo): m.grupo for m in self.monsters if m.grupo and m.alive}
        for g in grupos.values():
            vivos = [t for t in g["tigres"] if t.alive]
            g["t"] -= dt
            if g["t"] > 0:
                continue
            if g["punto"] is None:
                cx, cy = sum(t.x for t in vivos) / len(vivos), sum(t.y for t in vivos) / len(vivos)
                g["punto"] = self.world.nearest_free(cx, cy, 20)
                for t in vivos:
                    t.reunion, t.ataque = g["punto"], None
            cx, cy = g["punto"]
            if g["t"] > -4 and any(math.hypot(t.x - cx, t.y - cy) > 40 for t in vivos):
                continue
            tigre = Monster(cx, cy, 6, tiger=True, guard=g["guard"])
            tigre.caza = g.get("caza", False)
            tigre.dividido, tigre.max_hp, tigre.hp = True, g["max"], sum(t.hp for t in vivos)
            tigre.route_i, tigre.espera = vivos[0].route_i, 0.6
            for t in vivos:
                self.monsters.remove(t)
            self.monsters.append(tigre)
            self.effects.append({"type": "polvo", "x": cx, "y": cy, "t": 0.0})
            self.sonar("tiger", cx, cy)
            self.shake = 0.6
            self.toast("¡Los tigres se volvieron a juntar!", 3.5, (255, 180, 80))

    def _empujon_tigre(self, m, d, eje):
        """El Tigre es sólido: saca a Chais de encima y, si no está aturdido, le pega.
        Si una pared no deja empujarlo hacia afuera, lo saca por el costado."""
        p = self.player
        if d > 1e-6:
            ux, uy = (p.x - eje[0]) / d, (p.y - eje[1]) / d
        else:
            ux, uy = -p.facing[0], -p.facing[1]
        golpe = m.stun <= 0 and self.cd["tigre"] <= 0
        falta = m.alcance(p.radius) - d + (S.TIGRE_EMPUJE if golpe else 1)
        for vx, vy in ((ux, uy), (-uy, ux), (uy, -ux), (m.mira[0], m.mira[1]), (-m.mira[0], -m.mira[1])):
            pasos = max(1, int(falta // 8) + 1)
            for _ in range(pasos):
                p.x, p.y = self.world.move(p.x, p.y, vx * falta / pasos, vy * falta / pasos, p.radius)
            d, _ = m.contacto(p.x, p.y)
            falta = m.alcance(p.radius) - d + 1
            if falta <= 1:
                break
        if golpe:
            self.cd["tigre"] = S.TIGRE_GOLPE_CD
            dano = round(S.TIGRE_GOLPE * self.final.dano(m))
            p.damage(dano)
            self._golpe_desde(m.x, m.y)
            self.shake = max(self.shake, 0.25)
            self.audio.play("hurt")
            self.float_text(p.x, p.y, 70, f"-{dano}", (255, 130, 80))

    def _monster_defeated(self, m):
        self.hitstop = S.HITSTOP_JEFE if m.tiger else S.HITSTOP
        if not m.tiger:
            self.particulas.desmentido(m.x, m.y, m.height)
        self.stats["monstruos"] += 1
        self.sonar("cure", m.x, m.y)
        if self.final.activa and self.final.al_derrotar(m):
            return
        mega = isinstance(m, MegafonoCampana)
        n = (2 if m.mediano else 6) if m.tiger else 4 if mega else m.members
        for i in range(n):
            ang = i / n * math.tau
            x, y = m.x + math.cos(ang) * 30, m.y + math.sin(ang) * 30
            if self.world.blocked(x, y, 10):
                x, y = m.x, m.y
            s = Student(x, y, self.rnd.randrange(S.VARIANTES_ESTUDIANTE), self.rnd)
            s.cure()
            if i >= (2 if m.tiger else 1):          # sólo uno (o dos) gritan al liberarse: si no, se amontonan
                s.speech = None
            self.students.append(s)
        quedan = sum(t.alive for t in m.grupo["tigres"]) if m.grupo else 0
        if mega:                                          # premio por callarlo
            for tipo, dx in (("planchas", -30), ("heyfit", 30)):
                x, y = self.world.nearest_free(m.x + dx, m.y + 20, 12)
                self.pickups.append(Pickup(tipo, x, y, respawn=False))
            self.toast("¡Callaste al MEGÁFONO! Dejó planchas y un Hey Fit.", 4, (255, 230, 120))
            self.shake = 0.5
        elif quedan:
            self.toast(f"¡Cayó un tigre! Queda{'n' if quedan > 1 else ''} {quedan}.", 3, (255, 230, 120))
        elif m.tiger:
            self.toast("¡EL TIGRE SE DESHIZO! Eran solo audios sin fuente.", 4, (255, 230, 120))
            self.shake = 0.5
        else:
            self.toast("Monstruo desmentido", 2.5, (160, 210, 255), nivel="ambiente")

    def _update_planchas(self, dt):
        for pl in self.planchas:
            pl.update(dt, self.zona)
            if not pl.alive:
                continue
            for m in [] if self.dentro else self.monsters:
                if m.contacto(pl.x, pl.y)[0] < m.alcance(14 if m.tiger else 6):
                    oro = getattr(pl, "oro", False)
                    dano = round(S.PLANCHA_DAMAGE * (S.DORADO_DANO if oro else 1))
                    m.hit(dano)
                    self.particulas.impacto(pl.x, pl.y, m.height * 0.5, (255, 220, 90) if oro else (230, 245, 255))
                    self.float_text(m.x, m.y, m.height, f"-{dano}", (255, 220, 90) if oro else (255, 255, 255))
                    self.sonar("hit", m.x, m.y)
                    pl.alive = False
                    break
            if not pl.alive:
                continue
            for s in self.dentro.gente if self.dentro else self.students:
                if s.state == BELIEVER and math.hypot(s.x - pl.x, s.y - pl.y) < s.radius + 8:
                    s.cure()
                    self.stats["curados"] += 1
                    self.sonar("cure", s.x, s.y)
                    pl.alive = False
                    break
        self.planchas = [pl for pl in self.planchas if pl.alive]

    def _update_pickups(self, dt):
        p = self.player
        for it in self.pickups:
            it.update(dt)
            if (not it.active or p.riding or math.hypot(it.x - p.x, it.y - p.y) > 30 or
                    (it.kind in S.SOURCE_UNLOCK_MIN and not self.unlocked(it.kind))):
                continue
            if it.kind == "heyfit":
                self.tomar_heyfit(p)
                self.audio.play("pickup")
            elif it.kind == "planchas":
                if p.ammo >= S.PLAYER_MAX_AMMO:
                    if self.cd["lleno"] <= 0:
                        self.cd["lleno"] = 2.0
                        self.float_text(p.x, p.y, 70, f"Planchas al máximo ({S.PLAYER_MAX_AMMO})", (255, 240, 180))
                    continue
                p.ammo = min(S.PLAYER_MAX_AMMO, p.ammo + S.PLANCHA_PACK)
                self.toast(f"+{S.PLANCHA_PACK} planchas", 2.0, nivel="personal")
                self.audio.play("pickup")
            else:
                self.gain_source(it.kind)
            it.take()
        self.pickups = [it for it in self.pickups if it.alive]

    def _update_manchas(self, dt, obj):
        m, p = self.manchas, self.player
        if self.coop and m.following and getattr(m, "dueno", None) is not None:
            p = obj = m.dueno
        if p.riding and m.following:
            m.x, m.y = p.x, p.y
        m.update(dt, self.world, obj)
        if not m.following or m.bark_cd > 0 or p.riding:
            return
        R = S.MANCHAS_BARK_RADIUS
        targets = [s for s in self.students if s.state == BELIEVER and math.hypot(s.x - m.x, s.y - m.y) < R]
        mons = [mo for mo in self.monsters if math.hypot(mo.x - m.x, mo.y - m.y) < R + mo.radius]
        if not targets and not mons:
            return
        m.bark_cd = S.MANCHAS_BARK_COOLDOWN
        m.say("¡GUAU GUAU!", "normal", 1.2)
        self.audio.play("bark")
        self.effects.append({"type": "bark", "x": m.x, "y": m.y, "t": 0.0})
        for s in targets:
            s.cure()
            self.stats["curados"] += 1
        for mo in mons:
            mo.hit(10, stun=2.0)
            self.float_text(mo.x, mo.y, mo.height, "¡Guau!", (255, 255, 255))

    def _check_goal(self):
        if self.final.activa or (self.final.estado is None and any(len(q.sources) == 3 for q in self.jugadores)):
            return                                   # con las 3 fuentes, primero hay que vencer al Tigre
        if self.coop:
            for q in self.jugadores:
                if q.caido <= 0 and math.hypot(q.x - GOAL[0], q.y - GOAL[1]) < GOAL_RADIUS:
                    if len(q.sources) == 3:
                        juntos = [q] + [o for o in self.jugadores if o is not q and o.caido <= 0
                                        and math.hypot(o.x - GOAL[0], o.y - GOAL[1]) < 320]
                        if not self.final.entrar_rectorado(juntos):
                            self.toast("¡El rector recibió las 3 fuentes del equipo!", 4, (255, 240, 150))
                            self.ganar()
                    elif self.cd["rector"] <= 0:
                        self.cd["rector"] = 4.0
                        faltan = ", ".join(n for n in ("ENFEN", "SENAMHI", "INDECI") if n not in q.sources)
                        self.toast(f"Rector: «Sin fuentes oficiales no puedo decidir. Tráiganme: {faltan}»", 4,
                                   (255, 220, 180))
                    return
            return
        p = self.player
        if self.dentro or math.hypot(p.x - GOAL[0], p.y - GOAL[1]) > GOAL_RADIUS:
            return
        if len(p.sources) == 3:
            if self.cd["puerta"] <= 0 and not self.final.entrar_rectorado([p]):
                self.entrar("rectorado")
                self.toast("El rector te atiende: entrégale las 3 fuentes. El reloj se detuvo.", 4,
                           (255, 240, 150))
        elif self.cd["rector"] <= 0:
            self.cd["rector"] = 4.0
            faltan = ", ".join(n for n in ("ENFEN", "SENAMHI", "INDECI") if n not in p.sources)
            self.toast(f"Rector: «Sin fuentes oficiales no puedo decidir. Tráeme: {faltan}»", 4, (255, 220, 180))

    def ganar(self):
        if self.ending:
            return
        self.ending = {"win": True, "reason": "rector", "t": 0.0}
        self.stats["clase"] = self.secreto.ayudo
        self.stats["verdadero"] = self.misiones.completas
        self.app.musica.parar(600)
        self.audio.play("win")
        self.toast("El rector lee los comunicados oficiales: «La UNI sigue abierta. ¡Al examen!»", 4,
                   (255, 240, 150))

    # ------------------------------------------------------------------
    # Interiores
    # ------------------------------------------------------------------
    @property
    def zona(self):
        """Lo que choca con Chais: el campus o el cuarto donde está."""
        return self.dentro or self.world

    @property
    def reunido(self):
        """Chais está en el despacho con las 3 fuentes: el rector lo atiende y no recibe a nadie más."""
        return self.dentro is self.cuartos["rectorado"] and len(self.player.sources) == 3

    def pos_mapa(self):
        return self.afuera if self.dentro else (self.player.x, self.player.y)

    def _afuera(self):
        """Chais «visto desde afuera»: en la puerta y fuera del alcance de los monstruos."""
        p = self.player
        return SimpleNamespace(x=self.afuera[0], y=self.afuera[1], facing=(0.0, 1.0), riding=True, hp=p.hp,
                               sources=p.sources, radius=p.radius)

    def entrar(self, clave):
        p, c = self.player, self.cuartos[clave]
        if not self.dentro:
            self.afuera = c.salida
        self.dentro = c
        p.x, p.y = c.entrada
        p.facing = (0.0, -1.0)
        if self.coop:
            for i, q in enumerate(self.jugadores):
                q.x, q.y = c.entrada[0] + (i * 2 - 1) * 26, c.entrada[1]
                q.facing, q.riding, q.caido = (0.0, -1.0), None, 0.0
                q.hp = max(q.hp, 1)
            self.cam = self.cam_total
        self.planchas.clear()
        self.fundido = 0.45
        self.audio.play("pickup")
        c.al_entrar()

    def salir(self):
        p, c = self.player, self.dentro
        self.dentro = None
        p.x, p.y = c.salida
        p.facing = (0.0, 1.0)
        if self.coop:
            for i, q in enumerate(self.jugadores):
                q.x, q.y = self.world.nearest_free(c.salida[0] + (i * 2 - 1) * 26, c.salida[1], 14)
                q.facing = (0.0, 1.0)
            self.cam = self.cam_mitad
        self.planchas.clear()
        self.fundido = 0.45
        self.look = [0.0, 40.0]
        self.yaw = math.pi
        self.cd["puerta"] = 1.5
        if not self.reloj:                 # fin del tutorial: arsenal base
            self.reloj = True
            p.ammo, p.wave_charges = S.PLAYER_START_AMMO, 0
            self._avisos_inicio()
            self.toast("Afuera, la verdad [Q] se carga con cada fuente oficial.", 4, (200, 220, 255))

    def _puerta(self, clave):
        if clave == "comedor":
            estado = self.eventos.almuerzo
            if estado != 1:
                self.toast("El comedor abre a las 12:30 pm" if estado == 0 else "Se acabó el almuerzo: el comedor cerró",
                           2.6, nivel="personal")
                return
            cola = [s for s in self.eventos.cola if s.alive and s.state != BELIEVER and not s.speech]
            if cola:
                self.rnd.choice(cola).say(self.rnd.choice(C.COMEDOR_COLADO), "normal", 2.2)
        self.entrar(clave)

    def _check_lose(self):
        reason = None
        if self.meter >= S.RECTOR_METER_MAX:
            reason = "cierre"
        elif (all(q.caido > 0 for q in self.jugadores) if self.coop else self.player.hp <= 0):
            reason = "desmayo"
        elif self.time >= S.PLAY_SECONDS:
            reason = "hora"
        if reason == "desmayo" and self.final.pelea:
            self.final.caer()                  # perder contra el Tigre: reintentar la pelea o rendirse
            return
        if reason:
            self.perder(reason)

    def perder(self, reason, directo=False):
        self.ending = {"win": False, "reason": reason, "t": 0.0}
        self.stats.update(fuentes=sorted(self.player.sources), llegaron=min(self.meter, S.RECTOR_METER_MAX),
                          ayudo=self.secreto.ayudo, hora=_clock_text(self)[0])
        self.app.musica.parar(600)
        if directo:                                    # sin cartel: a la pantalla final con un iris
            self.app.go_end(False, reason, self.stats, self.time, TR.Entrada("iris", 0.8))
            return
        self.audio.play("lose")

    def _update_effects(self, dt):
        for e in self.effects:
            if e["type"] == "polvo" and e["t"] == 0.0:
                self.particulas.polvo(e["x"], e["y"])
            e["t"] += dt
        self.particulas.update(dt)
        life = {"wave": 0.7, "text": 1.0, "bark": 0.5, "vaquita": 3.0, "espiritu": 1.8, "altavoz": 0.6, "rugido": 0.7, "polvo": 0.6, "heyfit": 1.6,
                "polvito": 0.45}
        self.effects = [e for e in self.effects if e["t"] < life[e["type"]]]
        for g in self.golpes_dir:
            g[2] -= dt
        self.golpes_dir = [g for g in self.golpes_dir if g[2] > 0]

    def sonar(self, nombre, x, y):
        """Suena más bajo si está lejos y del lado en que ocurre."""
        p = self.player
        d = math.hypot(x - p.x, y - p.y)
        lado = self._relativo(x, y)[0] if self.cam.fp else x - p.x
        self.audio.play(nombre, max(0.12, min(1.0, 1.15 - d / 800)), max(-0.8, min(0.8, lado / 500)))

    def _golpe_desde(self, x, y):
        """Chais recibió un golpe desde (x, y): marca de dirección en primera persona y un «¡Ay!»."""
        p = self.player
        self.golpes_dir = self.golpes_dir[-3:] + [[x, y, 0.9]]
        if self.cd["ay"] <= 0 and p.hurt_t > 0:
            self.cd["ay"] = 2.5
            p.say(self.rnd.choice(("¡Ay!", "¡Auch!", "¡Asu!", "¡Oe!")), "normal", 0.8)

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def _terminar_salida(self):
        if self.salida["tipo"] == "rebobinar":
            self.app.start_game(TR.Entrada("destello", 0.4), prueba=False)
        else:
            self.app.go_title(TR.Entrada("iris", 0.6))

    def draw(self, surf):
        s = self.salida
        if self._foto is not None:
            surf.blit(self._foto, (0, 0))
        else:
            self._draw_juego(surf)
            if s:
                self._foto = surf.copy()
                p = self.player
                pr = None if self.cam.fp else self.cam.project(p.x, p.y, p.height * 0.8)
                self._foco = (int(pr[0]), int(pr[1])) if pr else (S.WIDTH // 2, S.HEIGHT // 2)
        if s and s["tipo"] == "rebobinar":
            TR.vhs(surf, self.fonts, s["t"], s["t"] / TR.REBOBINAR, TR.minutos_de(self.time))
            TR.destello(surf, (s["t"] - TR.REBOBINAR) / TR.DESTELLO)
        elif s:
            TR.iris(surf, self._foco, TR.radio_cierre(s["t"], TR.radio_max(surf, self._foco)))

    def _draw_juego(self, surf):
        if self.coop:
            self._draw_coop(surf)
            return
        if self.dentro:
            self._draw_dentro(surf)
        else:
            self._draw_campus(surf)
        self._post_mundo(surf)
        if self.final.cine and not self.dentro:
            self.final.draw_overlay(surf)
            if self.paused and not self.salida:
                self._draw_pause(surf)
            if self.fundido > 0:
                velo = pygame.Surface((S.WIDTH, S.HEIGHT))
                velo.set_alpha(int(255 * min(1.0, self.fundido / 0.45)))
                surf.blit(velo, (0, 0))
            return
        if self.cam.fp and self.golpes_dir:
            self._draw_golpes_dir(surf)
        self._draw_vida_baja(surf)
        self._hud(surf)
        self._draw_flechas_borde(surf)
        self.avisos.draw(surf, self.cam, self.player)
        self.misiones.draw_hud(surf)
        self._draw_reloj_tigres(surf)
        self.final.draw_overlay(surf)
        self._draw_premio(surf)
        if self.interact and not self.dialogo:
            txt = f"[E] {self.interact[0]}"
            w = max(380, ui.ancho_teclas(self.fonts, txt, 19) + 40)
            ui.panel(surf, (S.WIDTH // 2 - w // 2, S.HEIGHT - 110, w, 40), border=S.AMARILLO)
            ui.texto_teclas(surf, self.fonts, txt, (S.WIDTH // 2, S.HEIGHT - 90), 19, S.AMARILLO, True, "center")
        elif self.player.riding:
            ui.panel(surf, (S.WIDTH // 2 - 190, S.HEIGHT - 110, 380, 40), border=S.AMARILLO)
            ui.text(surf, self.fonts, "Viajando en la Burrita...", (S.WIDTH // 2, S.HEIGHT - 100), 19,
                    S.AMARILLO, True, "midtop")
        if self.big_map:
            h = S.HEIGHT - 60
            w = int(S.WORLD_W * h / S.WORLD_H)
            self.map_renderer.draw(surf, self, (S.WIDTH // 2 - w // 2, 30, w, h), labels=True)
        self.eventos.draw_overlay(surf)
        if self.dialogo:
            self.dialogo.draw(surf)
        if self.minijuego:
            self.minijuego.draw(surf)
        if self.paused and not self.salida:
            self._draw_pause(surf)
        if self.ending:
            self._draw_ending_banner(surf)
        if self.fundido > 0:
            velo = pygame.Surface((S.WIDTH, S.HEIGHT))
            velo.set_alpha(int(255 * min(1.0, self.fundido / 0.45)))
            surf.blit(velo, (0, 0))

    def _draw_coop(self, surf):
        """Pantalla partida: Chais a la izquierda y Crackpi a la derecha, cada uno con su cámara.
        Adentro de un edificio están juntos: una sola pantalla."""
        mitad = S.WIDTH // 2
        if self.final.activa and not self.dentro:        # batalla final: los dos en una sola pantalla
            self._draw_campus(surf)
            if not self.final.cine:
                self._hud_coop(surf, junto=True)
                self.avisos.draw(surf, self.cam, self.player)
            self.final.draw_overlay(surf)
            self._draw_premio(surf)
            if self.paused and not self.salida:
                self._draw_pause(surf)
            if self.ending:
                self._draw_ending_banner(surf)
            return
        if self.dentro:
            self._draw_dentro(surf)
            self._hud_coop(surf, junto=True)
            self.avisos.draw(surf, self.cam, self.player)
            self._draw_premio(surf)
            if self.dialogo:
                self.dialogo.draw(surf)
            if self.minijuego:
                self.minijuego.draw(surf)
            if self.paused and not self.salida:
                self._draw_pause(surf)
            if self.ending:
                self._draw_ending_banner(surf)
            if self.fundido > 0:
                velo = pygame.Surface((S.WIDTH, S.HEIGHT))
                velo.set_alpha(int(255 * min(1.0, self.fundido / 0.45)))
                surf.blit(velo, (0, 0))
            return
        for i, (q, cam, look) in enumerate(((self.player, self.cam, self.look), (self.player2, self.cam2, self.look2))):
            lienzo = self._mitades[i]
            with self._como(q, cam, look):
                self._draw_campus(lienzo)
                self._post_mundo(lienzo)
                self._flecha_pata(lienzo, q, cam, i)
                self._sobre_mitad(lienzo, q)
                self.avisos.sobre(lienzo, cam, q, solo=True)
                if q.hp < q.max_hp * 0.3 and q.caido <= 0:
                    a = int(120 + 100 * math.sin(self.anim * 6))
                    borde = pygame.Surface((mitad, S.HEIGHT), pygame.SRCALPHA)
                    pygame.draw.rect(borde, (220, 20, 30, max(0, a)), borde.get_rect(), 14)
                    lienzo.blit(borde, (0, 0))
            surf.blit(lienzo, (i * mitad, 0))
        pygame.draw.rect(surf, (20, 10, 16), (mitad - 3, 0, 6, S.HEIGHT))
        pygame.draw.line(surf, (236, 190, 70), (mitad, 0), (mitad, S.HEIGHT), 2)
        self._hud_coop(surf)
        self.avisos.draw(surf, self.cam, self.player, personales=False)
        self._draw_premio(surf)
        self.final.draw_overlay(surf)
        self.eventos.draw_overlay(surf)
        if self.dialogo:
            self.dialogo.draw(surf)
        if self.minijuego:
            self.minijuego.draw(surf)
        if self.paused and not self.salida:
            self._draw_pause(surf)
        if self.ending:
            self._draw_ending_banner(surf)

    def _sobre_mitad(self, lienzo, q):
        pass

    def _quieto(self, q):
        return False

    def _flecha_pata(self, surf, q, cam, i):
        """Si tu pata no está en tu mitad, una flecha en el borde te dice dónde anda."""
        o = self.otro(q)
        pr = cam.project(o.x, o.y, 40)
        if pr and 30 < pr[0] < cam.w - 30 and 80 < pr[1] < cam.h - 100:
            return
        a = math.atan2(o.y - q.y, o.x - q.x)
        cx, cy = cam.w / 2, cam.h / 2
        ax, ay = math.cos(a), math.sin(a)
        k = min((cx - 40) / abs(ax) if ax else 1e9, (cy - 120) / abs(ay) if ay else 1e9)
        x, y = cx + ax * k, cy + ay * k
        col = (255, 150, 160) if o is self.jugadores[0] else (130, 200, 255)
        pts = [(x + math.cos(a) * 18, y + math.sin(a) * 18), (x + math.cos(a + 2.5) * 13, y + math.sin(a + 2.5) * 13),
               (x + math.cos(a - 2.5) * 13, y + math.sin(a - 2.5) * 13)]
        pygame.draw.polygon(surf, col, pts)
        pygame.draw.polygon(surf, (20, 14, 20), pts, 2)
        d = int(math.hypot(o.x - q.x, o.y - q.y) / 10)
        txt = f"{o.nombre.title()} {d} m" + (" ¡zzz!" if o.caido > 0 else "")
        ui.text(surf, self.fonts, txt, (x - math.cos(a) * 34, y - math.sin(a) * 26), 13, col, True, "center")

    def _hud_coop(self, surf, junto=False):
        f, mitad = self.fonts, S.WIDTH // 2
        hora, _ = _clock_text(self)
        caja = pygame.Rect(mitad - 170, 8, 340, 86)
        if self.final.pelea or self.final.estado == "fuente":     # el reloj está congelado: va la barra del Tigre
            self.final.draw_barra(surf, f, pygame.Rect(mitad - 170, 12, 340, 58))
        else:
            ui.panel(surf, caja)
            ui.text(surf, f, hora, (caja.x + 14, caja.y + 4), 26, (255, 255, 255), True)
            ui.text(surf, f, "Examen 3:00 pm", (caja.x + 14, caja.y + 34), 13, (230, 210, 160))
            self.navega.draw_rector(surf, pygame.Rect(caja.right - 156, caja.y + 6, 146, 44), compacto=True)
            self.navega.draw_linea(surf, caja.x + 24, caja.right - 24, caja.y + 66, tam=18, etiquetas=False)
        if not junto:
            fondo = self.navega.draw_lista(surf, 12, 12, 290, alto=26, letra=14, lugares=False)
            self._lista_rect = pygame.Rect(12, 12, 290, fondo - 12) if fondo > 12 else None
            self.avisos.y_amb = max(196, fondo + 8)
        for i, q in enumerate(self.jugadores):
            x = 12 if i == 0 else S.WIDTH - 284
            panel = pygame.Rect(x, S.HEIGHT - 100, 272, 88)
            col = (255, 150, 160) if q is self.jugadores[0] else (130, 200, 255)
            ui.panel(surf, panel, border=col)
            HJ.carita(surf, self.sprites, q, pygame.Rect(panel.x + 8, panel.y + 8, 72, 72), col, q.boost_t > 0)
            ui.text(surf, f, q.nombre, (panel.x + 90, panel.y + 6), 17, col, True)
            if self.manchas.following and getattr(self.manchas, "dueno", None) is q:
                cara_manchas(surf, self.sprites, pygame.Rect(panel.right - 92, panel.y + 4, 26, 24))
                ui.text(surf, f, "Manchas", (panel.right - 62, panel.y + 16), 13, (240, 240, 240), True, "midleft")
            if q.caido > 0:
                ui.text(surf, f, f"¡Dormido! {int(q.caido) + 1} s", (panel.x + 90, panel.y + 34), 16,
                        (255, 170, 120), True)
            else:
                HJ.barra_hp(surf, f, q, pygame.Rect(panel.x + 90, panel.y + 32, 172, 16))
            HJ.planchas(surf, f, self.sprites, q, (panel.x + 90, panel.y + 68), tam=15)
            HJ.verdad(surf, f, q, (panel.x + 172, panel.y + 68), "Q" if i == 0 else "L", 15)
            it = self.interact if i == 0 else self.interact2
            if it and not self.dialogo:
                tecla = "E" if i == 0 else "K"
                txt = f"[{tecla}] {it[0]}"
                w = ui.ancho_teclas(f, txt, 16) + 24
                r = pygame.Rect(x if i == 0 else S.WIDTH - 12 - w, S.HEIGHT - 140, w, 30)
                ui.panel(surf, r, border=S.AMARILLO)
                ui.texto_teclas(surf, f, txt, r.center, 16, S.AMARILLO, True, "center")
        obj, icono, sub, partes = self._objetivo_de_a_dos()
        ancho_sub = self.navega.ancho_reparto(partes, 13) if partes else             (f.get(13, True).size(sub[0])[0] + 30 if sub else 0)
        dos_lineas = bool(sub or partes)
        w = min(700, max(ui.ancho_teclas(f, obj, 16), ancho_sub) + 62)
        r = pygame.Rect(S.WIDTH // 2 - w // 2, S.HEIGHT - (64 if dos_lineas else 46), w, 52 if dos_lineas else 34)
        ui.panel(surf, r, border=borde_objetivo(self, obj))
        img = imagen(self.sprites, icono, 24)
        y = r.y + 17
        surf.blit(img, img.get_rect(center=(r.x + 20, y)))
        ui.texto_teclas(surf, f, obj, (r.centerx + 16, y), 16, (255, 240, 200), True, "center")
        if partes:
            self.navega.draw_reparto(surf, r.centerx + 8, r.bottom - 13, partes, 13)
        elif sub:
            self.navega.draw_sub(surf, r.centerx + 8, r.bottom - 13, sub, 13)

    def _objetivo_de(self, q):
        with self._como(q):
            texto, _ = self.objective()
            return texto, self.obj_icono, self.obj_sub, self._ayuda_cercana()

    def _objetivo_de_a_dos(self):
        """Objetivo del panel de abajo de a dos. Si cada uno tiene más cerca una misión distinta, la línea de
        abajo muestra la de cada uno («Chais: penales con Edy · Crackpi: trilero con Darcy»)."""
        (oa, ia, sa, ma), (ob, ib, sb, mb) = (self._objetivo_de(q) for q in self.jugadores)
        self.objective()                              # el resto del HUD sigue con los datos de Chais
        misiones = ("edy", "danna", "darcy")
        sugiere = ia in misiones or (sa and sa[1] in misiones)
        if not (ma and mb and ma["clave"] != mb["clave"] and sugiere):
            return oa, ia, sa, None
        partes = [(q, m) for q, m in zip(self.jugadores, (ma, mb))]
        if ia in misiones:                            # sin monstruos: toca esperar la fuente y ayudar
            n = sa[1] if sa and sa[1] in ("ENFEN", "SENAMHI", "INDECI") else None
            obj = f"Mientras sale {n} ({self.unlock_clock(n)}): ayuden en el campus" if n else "Ayuden en el campus"
            return obj, n, None, partes
        return oa, ia, None, partes

    def _post_mundo(self, surf):
        pass

    def _hud(self, surf):
        draw_hud(surf, self, self.fonts)

    def _draw_arena(self, surf):
        """La batalla final se dibuja en la arena: solo la plaza, sin el resto del campus."""
        cam, ar = self.cam, self.final.arena
        surf.fill((14, 12, 18))
        ar.draw_ground(surf, cam)
        for e in self.effects:
            if e["type"] in ("wave", "bark", "altavoz", "rugido", "polvo", "polvito"):
                self._draw_ring(surf, e)
        self.final.draw_suelo(surf, cam)
        for m in self.monsters:
            if m.tiger and m.ataque:
                self._draw_aviso_tigre(surf, m)
            elif m.ataque and hasattr(m, "dibujar_aviso"):
                m.dibujar_aviso(self, surf)
        items = []
        ar.drawables(items)
        for it in self.pickups:
            if it.active and en_cerco(it.x, it.y):
                items.append((it.x, it.y, lambda s, c, it=it: self._draw_pickup(s, c, it)))
        for m in self.monsters:
            items.append((m.x, m.y, lambda s, c, m=m: self._draw_monster(s, c, m)))
        if self.manchas.following:
            items.append((self.manchas.x, self.manchas.y, lambda s, c: self._draw_manchas(s, c)))
        items.append((self.player.x, self.player.y, lambda s, c: self._draw_player(s, c)))
        for q in self.jugadores:
            if q is not self.player:
                items.append((q.x, q.y, lambda s, c, q=q: self._dibujar_otro(s, c, q)))
        for pl in self.planchas:
            items.append((pl.x, pl.y, lambda s, c, pl=pl: self._draw_plancha(s, c, pl)))
        for b in self.misiones.pelotas:
            items.append((b[0], b[1], lambda s, c, b=b: self.misiones._draw_pelota(s, c, b)))
        self.final.drawables(items)
        self._auras(items)
        ordenar_pintor(items, cam)
        for *_, fn in items:
            fn(surf, cam)
        ar.draw_oscuro(surf)
        ar.draw_top(surf, cam)
        self.final.draw_top(surf, cam)
        self._draw_bubbles(surf)
        self._draw_effects_top(surf)
        if not self.final.cine:
            self._draw_mira(surf)
        self._draw_rain(surf)

    def _draw_campus(self, surf):
        if self.final.en_arena:
            self._draw_arena(surf)
            return
        cam, sp = self.cam, self.sprites
        focus = (cam.tx, cam.ty)
        surf.fill(S.SUELO)
        self.world.draw_ground(surf, cam, focus)
        for e in self.effects:
            if e["type"] in ("wave", "bark", "altavoz", "rugido", "polvo", "polvito"):
                self._draw_ring(surf, e)
        self.final.draw_suelo(surf, cam)
        for m in self.monsters:
            if m.tiger and m.ataque:
                self._draw_aviso_tigre(surf, m)
            elif m.ataque and hasattr(m, "dibujar_aviso"):
                m.dibujar_aviso(self, surf)
        self.eventos.draw_suelo(surf, cam)

        items = []
        self.world.jugador = (self.player.x, self.player.y)
        self.world.collect_drawables(cam, focus, sp, items)
        if cam.fp:
            vis = lambda e: abs(e.x - cam.x) + abs(e.y - cam.y) < 1500
        else:
            vis = lambda e: abs(e.x - focus[0]) < 1100 and -800 < e.y - focus[1] < 420
        # NPCs fijos
        lx, ly = POI["lapida_vaquita"]
        items.append((lx, ly, lambda s, c: blit_billboard(s, c, sp.tombstone, lx, ly, 0, 40)))
        if self.NPCS_FIJOS:
            sx_, sy_ = POI["cientifico"]
            items.append((sx_, sy_, lambda s, c: self._draw_npc(s, c, sp.scientist, sx_, sy_)))
            wx, wy = POI["willy"]
            items.append((wx, wy, lambda s, c: self._draw_npc(s, c, sp.willy, wx, wy)))
        for it in self.pickups:
            if it.active and vis(it) and not (it.kind in S.SOURCE_UNLOCK_MIN and not self.unlocked(it.kind)):
                items.append((it.x, it.y, lambda s, c, it=it: self._draw_pickup(s, c, it)))
        for st in self.students:
            if vis(st):
                items.append((st.x, st.y, lambda s, c, st=st: self._draw_student(s, c, st)))
        for m in self.monsters:
            if vis(m):
                items.append((m.x, m.y, lambda s, c, m=m: self._draw_monster(s, c, m)))
        if vis(self.manchas) and not (self.player.riding and self.manchas.following):
            items.append((self.manchas.x, self.manchas.y, lambda s, c: self._draw_manchas(s, c)))
        if vis(self.bus) and not (cam.fp and self.player.riding) and not self.final.oculta(self.bus):
            items.append((self.bus.x, self.bus.y + 30, lambda s, c: self._draw_bus(s, c)))
        if not self.player.riding and not cam.fp:
            items.append((self.player.x, self.player.y, lambda s, c: self._draw_player(s, c)))
        for q in self.jugadores:
            if q is not self.player and not q.riding:
                items.append((q.x, q.y, lambda s, c, q=q: self._dibujar_otro(s, c, q)))
        for pl in self.planchas:
            items.append((pl.x, pl.y, lambda s, c, pl=pl: self._draw_plancha(s, c, pl)))
        self.eventos.drawables(items)
        self.secreto.drawables(items, vis)
        self.misiones.drawables(items, vis)
        self.final.drawables(items)
        self._auras(items)
        for c in self.canchas:
            c.drawables(items, vis, sp)
        ordenar_pintor(items, cam)
        for *_, fn in items:
            fn(surf, cam)
        if S.ATMOSFERA and not cam.fp:
            atmosfera.dibujar(surf, cam, self.anim, getattr(self.world, "noche", False),
                              hora=min(1.0, self.time / S.PLAY_SECONDS))
        if self.LLOVIZNA and S.ATMOSFERA and not cam.fp:
            atmosfera.llovizna(surf, self.anim)

        self.world.draw_zone_labels(surf, cam, focus)
        self.world.draw_labels(surf, cam, focus)
        self.final.draw_top(surf, cam)
        self._draw_bubbles(surf)
        self.secreto.draw_top(surf, cam)
        self.misiones.draw_top(surf, cam)
        self.eventos.draw_top(surf, cam)
        cerca = lambda e: math.hypot(e.x - self.player.x, e.y - self.player.y) < 650
        for c in self.canchas:
            c.draw_top(surf, cam, self.fonts, cerca)
        self._draw_effects_top(surf)
        if not self.final.cine:
            if self.GUIA:
                self.navega.draw_fuentes(surf, cam)
            self.navega.draw_objetivo(surf, cam, self._caja_guia(cam), self._zonas_hud())
        if cam.fp:
            self._draw_fp(surf)
        if not self.final.cine:
            self._draw_mira(surf)
        self._draw_rain(surf)

    def _draw_dentro(self, surf):
        cam, c, p = self.cam, self.dentro, self.player
        surf.fill((22, 18, 20))
        c.draw_ground(surf, cam)
        for e in self.effects:
            if e["type"] == "wave":
                self._draw_ring(surf, e)
        items = []
        c.drawables(items, self._draw_persona)
        items.append((p.x, p.y, lambda s, cm: self._draw_player(s, cm)))
        for q in self.jugadores:
            if q is not p:
                items.append((q.x, q.y, lambda s, cm, q=q: self._dibujar_otro(s, cm, q)))
        for pl in self.planchas:
            items.append((pl.x, pl.y, lambda s, cm, pl=pl: self._draw_plancha(s, cm, pl)))
        ordenar_pintor(items, cam)
        for *_, fn in items:
            fn(surf, cam)
        if S.ATMOSFERA:
            atmosfera.dibujar(surf, cam, self.anim, nubes_ok=False)
        c.draw_top(surf, cam)
        self._draw_bubbles(surf)
        self._draw_effects_top(surf)
        self.navega.draw_objetivo(surf, cam, self._caja_guia(cam), self._zonas_hud())
        self._draw_mira(surf)

    def _caja_guia(self, cam):
        """Hasta dónde puede ir la insignia del objetivo sin tapar el HUD."""
        if self.coop:
            return 36, 112, cam.w - 36, cam.h - 170
        return 40, 100, cam.w - 220, cam.h - (205 if cam.fp else 140)

    def _zonas_hud(self):
        """Paneles que la insignia del borde no debe tapar (en coordenadas de la mitad que se dibuja)."""
        zonas = []
        aviso = self.avisos.caja_ult
        if self.coop:
            ox = 0 if self.player is self.jugadores[0] else S.WIDTH // 2
            zonas.append(pygame.Rect(S.WIDTH // 2 - 170 - ox, 8, 340, 88))
            if aviso:
                zonas.append(aviso.move(-ox, 0))
            if self._lista_rect and ox == 0:
                zonas.append(self._lista_rect)
            return zonas
        zonas.append(pygame.Rect(12, 12, 330, (self._lista_rect.bottom if self._lista_rect else 182) - 12))
        zonas.append(pygame.Rect(S.WIDTH // 2 - 170, 12, 340, 62))
        if aviso:
            zonas.append(aviso)
        return zonas

    def _draw_persona(self, surf, cam, g):
        if g.img is None:
            self._draw_student(surf, cam, g)
            return
        draw_shadow(surf, cam, g.x, g.y, 11)
        if getattr(g, "teclea", None):                    # sentada tecleando
            img = g.teclea[(0, 1, 0, 2)[int(self.anim * 7) % 4]]
            g._rect = blit_billboard(surf, cam, img, g.x, g.y, 0, 56 * img.get_height() / g.img["frente"][0].get_height(),
                                     cache=True)
            g._rect_cam = cam
            return
        mira = g.mira if getattr(g, "ocupado", False) or g.andando else vida.mirada(g.x, g.y, g.mira, self.jugadores)
        img = paso_de(g.img[vista(cam, g.x, g.y, mira)], g.paso)
        z = 0.0 if g.andando else vida.gesto(g)
        g._rect = blit_billboard(surf, cam, img, g.x, g.y, z, 56 if g.andando else vida.respira(56, g.x, g.y), cache=True)
        g._rect_cam = cam

    # --- piezas de dibujo --------------------------------------------------
    def _draw_npc(self, surf, cam, frames, x, y):
        draw_shadow(surf, cam, x, y, 12)
        img = frames[vista(cam, x, y, vida.mirada(x, y, (0.0, 1.0), self.jugadores))][0]
        blit_billboard(surf, cam, img, x, y, 0, vida.respira(56, x, y), cache=True)

    def _draw_bebiendo(self, surf, cam, e, quien, normal, agranda=0.0):
        """Cuadro de tomar Hey Fit, a la misma escala que el personaje de pie. `agranda`: crece mientras bebe."""
        k = max(0.0, min(1.0, min(e.bebe, 1 - e.bebe) * 6))
        if agranda and k:
            self._circulo(e.x, e.y, 14 + 16 * k, (255, 140, 180), 3, surf)
        img = self.sprites.bebe[quien][cuadro_bebe(e.bebe)]
        return blit_billboard(surf, cam, img, e.x, e.y, 0,
                              e.height * (1 + agranda * k) * img.get_height() / normal.get_height())

    def _draw_student(self, surf, cam, st):
        draw_shadow(surf, cam, st.x, st.y, 10)
        mira, alto = st.mira, st.height
        if getattr(st, "bebe", None) is not None:
            self._draw_bebiendo(surf, cam, st, "clase_" + st.nombre.lower(),
                                self.sprites.students[st.variant]["frente"][0], 0.7)
            return
        if not st.andando and not getattr(st, "ayudante", False):                                # quieto: respira y, si no chismea, te mira al pasar
            alto = vida.respira(alto, st.x, st.y, 0.018)
            if st.state != BELIEVER and not getattr(st, "ocupado", False):
                mira = vida.mirada(st.x, st.y, mira, self.jugadores)
        v = vista(cam, st.x, st.y, mira)
        img = paso_de(self.sprites.students[st.variant][v], st.paso)
        img, alto = self.sprites.festejo(nombre_hoja(st), v, img, alto, getattr(st, "festeja_f", None))
        img, alto = con_lanza(self.sprites, st, v, img, alto, self.anim)
        r = st._rect = blit_billboard(surf, cam, img, st.x, st.y, getattr(st, "brinco", 0.0), alto, cache=True)
        st._rect_cam = cam
        if r and st.state == BELIEVER and not st.speech:
            w = max(10, r.width)
            b = pygame.Rect(0, 0, w, int(w * 0.6))
            b.midbottom = (r.centerx, r.top - 3)
            pygame.draw.ellipse(surf, S.CHAT, b)
            pygame.draw.polygon(surf, S.CHAT, [(b.left + 3, b.bottom - 4), (b.left, b.bottom + 3),
                                                (b.left + 8, b.bottom - 2)])
            for i in range(3):
                pygame.draw.circle(surf, (255, 255, 255), (b.centerx - w // 4 + i * w // 4, b.centery), max(1, w // 10))
        elif r and st.state == CURED and not st.speech:
            pygame.draw.circle(surf, S.CURADO, (r.centerx, r.top - 6), max(3, r.width // 4))
            pygame.draw.lines(surf, (255, 255, 255), False,
                              [(r.centerx - 3, r.top - 6), (r.centerx - 1, r.top - 3), (r.centerx + 4, r.top - 9)], 2)

    def _gesto_tigre(self, m, mareado):
        """Cara del Tigre: dolor al recibir un golpe grande, rendido de rodillas, mareado o con furia."""
        f = self.final
        if m.dolor > 0 or (m is f.tigre and f.grieta):
            return "dolor"
        if m.rendido:
            return "rendido"
        if mareado:
            return "mareado"
        return "furia" if m.furia else None

    def _draw_monster(self, surf, cam, m):
        draw_shadow(surf, cam, m.x, m.y, m.radius * m.escala)
        hoja = getattr(self.sprites, m.hoja)
        mareado = m.tiger and m.stun > 0.25 and self.final.estado in (None, "fin", "pelea", "rendido", "fuente",
                                                                       "techo")
        cuadro = m.frame
        if m.tiger:
            gesto = self._gesto_tigre(m, mareado)
            a = m.ataque
            if m.rendido or mareado:                  # aturdido o rendido: sentado, mirándote
                cara = "dolor" if m.dolor > 0 else "rendido" if m.rendido else "mareado"
                hoja, cuadro = self.sprites.tiger_poses["sentado_" + cara], int(self.anim * 2.5) % 2
            elif m.salto or m.alza or getattr(m, "vuelo", 0.0) > 12 or getattr(m, "aterriza", 0.0) > 0:
                en_aire = getattr(m, "vuelo", 0.0) > 12 or (m.salto and m.salto["fase"] == "salto")
                hoja, cuadro = self.sprites.tiger_poses["salta"], 0 if en_aire else 1     # agazapado al saltar o caer
            elif self.final.riendo is m and self.final.carcajada() is not None:     # sentado, la panza y a reír
                hoja, cuadro = self.sprites.tiger_poses["risa"], int(self.anim * 12) % 2
            elif getattr(m, "manotazo", 0.0) > 0:      # barre a alguien: alza la garra y la descarga
                hoja, cuadro = (self.sprites.tiger_poses["garra"], 0) if m.manotazo > 0.25 else \
                    (self.sprites.tiger_poses["embiste"], 0)
            elif m.garra or (a and a["tipo"] == "zarpazo" and a["fase"] == "aviso"):
                hoja, cuadro = self.sprites.tiger_poses["garra"], 0
            elif a and a["tipo"] == "zarpazo" and a["t"] < 0.2:          # descarga el manotazo hacia adelante
                hoja, cuadro = self.sprites.tiger_poses["embiste"], 0
            elif a and a["tipo"] == "embestida":
                hoja = self.sprites.tiger_poses["embiste"]
                cuadro = (0 if galope(a["t"])[1] else 1) if a["fase"] == "carga" else 1
            elif a and a["tipo"] == "rugido":
                hoja, cuadro = self.sprites.tiger_poses["ruge"], 0
            elif gesto:
                hoja = self.sprites.tiger_gestos[gesto]
        lado = self._vista_estable(cam, m) if m.tiger else vista(cam, m.x, m.y, m.mira)
        e = self.final.estocada if m is self.final.tigre and self.final.estado == "fuente" else None
        if e is not None:                               # se echa (de frente o de costado): se le suben al lomo
            hoja, cuadro = self.sprites.tiger_poses["echado"], 1 if m.dolor > 0 else 0
            lado = "frente" if e["frente"] else "izquierda" if e["lado"] > 0 else "derecha"
        viral = getattr(m, "viral", False) or m.viral_final
        if viral and hoja is self.sprites.monster:          # el audio viral tiene su propia capucha dorada
            hoja = self.sprites.monster_viral
            viral = False
        img = cuadro_base = hoja[lado][cuadro]
        if viral:                                           # se dora el cuadro de la hoja, antes de escalarlo
            img = self._dorada(img)
        sx, sy, z = (getattr(m, "suave", None) or m.forma) if m.tiger else (1, 1, 0)
        z += getattr(m, "vuelo", 0.0)
        if (sx, sy) != (1, 1):
            img = pygame.transform.scale(img, (max(1, round(img.get_width() * sx)), max(1, round(img.get_height() * sy))))
        if m.furia and not (getattr(m, "viral", False) or m.viral_final):     # enfurecido en la batalla final
            img = img.copy()
            img.fill((255, 120, 110), special_flags=pygame.BLEND_RGB_MULT)
        dx = dy = 0.0
        fh = 1.0
        if m.muerde > 0:
            k = math.sin(math.pi * (1 - m.muerde / S.MORDIDA_DUR))
            p = self.player
            d = math.hypot(p.x - m.x, p.y - m.y) or 1
            dx, dy = (p.x - m.x) / d * 16 * k, (p.y - m.y) / d * 16 * k
            fh = 1 - 0.1 * k
            img = pygame.transform.scale(img, (int(img.get_width() * (1 + 0.2 * k)), int(img.get_height() * fh)))
        if m.flash > 0:                                 # el destello del golpe se apaga de a poco, no de golpe
            k = min(1.0, m.flash / 0.15) if m.tiger else 1.0
            img = img.copy()
            img.fill(tuple(int(c * k) for c in ((255, 255, 255) if m.blanco > 0 else (150, 150, 150))),
                     special_flags=pygame.BLEND_RGB_ADD)
        brillo = getattr(m, "brillo", 0.0)
        if brillo > 0:                                  # se ilumina parejo (sin destellos que parezcan fallas)
            img = img.copy()
            img.fill(tuple(int(c * brillo) for c in m.tinte_brillo), special_flags=pygame.BLEND_RGB_ADD)
        if (m.tiger and m.avisando) or getattr(m, "parpadeo", False):
            k = 0.5 + 0.5 * math.sin(self.anim * 12)
            img = img.copy()
            img.fill((int(80 * k), int(26 * k), 0), special_flags=pygame.BLEND_RGB_ADD)
        fijo = img is cuadro_base                       # sin efectos: sus deformaciones se pueden reusar
        alto = m.height * sy * fh * m.escala
        giro = 0.0                                      # grados; se gira alrededor de los pies
        flota = m.hoja in ("monster", "eslabon", "cadena_cabeza")
        if flota and not m.tiger and m.muerde <= 0:    # fantasma y cadena: flotan, se mecen y respiran
            fase = m.anim_t * 2.2 * math.pi + m.x * 0.013
            quieto = m.stun > 0
            z += (9 + math.sin(fase) * (2 if quieto else 5)) * m.escala        # altura real: también en 1ra persona
            giro += math.sin(fase * 0.5) * (2 if quieto else 6)
            if getattr(m, "andando", True) and not quieto:
                dx += math.sin(fase * 0.5) * 3 * m.escala
            estira = round((1 + 0.05 * math.sin(fase)) / 0.03) * 0.03
            img = self._deformado(img, estira, fijo)
            alto *= estira
        elif not m.tiger and m.muerde <= 0:            # da saltitos al andar: se estira, cae y se aplasta
            if getattr(m, "andando", True) and m.stun <= 0:
                fase = m.anim_t * 3 * math.pi
                salto = abs(math.sin(fase))
                dy -= salto * 7 * m.escala
                giro += math.sin(fase) * 5
                ap = max(0.0, 1 - salto * 3)
                estira = round((1 + 0.12 * (salto - ap)) / 0.03) * 0.03
                img = self._deformado(img, estira, fijo)
                alto *= estira
                paso = int(m.anim_t * 3)
                if paso != getattr(m, "_paso_polvo", paso):
                    self.particulas.pasito(m.x, m.y)
                m._paso_polvo = paso
            else:
                alto *= 1 + 0.03 * math.sin(self.anim * 3 + m.x * 0.01)
        if m.tiger and m.respingo > 0:                  # acusa el golpe: se echa para atrás y se ladea
            k = min(1.0, m.respingo / 0.2)
            u = m.golpe_dir
            if u is None:
                p = self.player
                d = math.hypot(m.x - p.x, m.y - p.y) or 1.0
                u = ((m.x - p.x) / d, (m.y - p.y) / d)
            fuerte = 1.0 if m.dolor > 0 or m.blanco > 0 else 0.5     # los golpes chicos apenas lo mueven
            dx += u[0] * 10 * k * fuerte
            dy += u[1] * 5 * k * fuerte
            giro -= u[0] * 8 * k * fuerte
        if m.tiger:                                     # el vaivén entra y sale de a poco, sin cortes
            meta = 1.0 if mareado else 0.0
            m._mareo = getattr(m, "_mareo", meta) + (meta - getattr(m, "_mareo", meta)) * 0.15
            meta = 1.0 if m.andando and not m.ataque and not mareado and not m.rendido else 0.0
            m._paso = getattr(m, "_paso", meta) + (meta - getattr(m, "_paso", meta)) * 0.2
            giro += math.sin(self.anim * 4.5) * (2 if m.rendido else 3.5) * m._mareo     # sutil: sentado no se ladea
            fase = m.anim_t * 10 * math.pi / 2
            giro += math.sin(fase) * 2.2 * m._paso
            dy -= abs(math.sin(fase)) * 2.5 * m._paso
        a = m.ataque if m.tiger else None
        if a and a["tipo"] == "embestida":
            if a["fase"] == "aviso":                    # se echa atrás para tomar impulso
                k = min(1.0, a["t"] / S.EMBESTIDA_AVISO)
                dx -= m.mira[0] * 12 * k
                dy -= m.mira[1] * 7 * k
            elif a["fase"] == "carga" and abs(m.mira[0]) > 0.5:      # de perfil: la nariz sube en el salto
                u, aire = galope(a["t"])
                nariz = 1 if m.mira[0] > 0 else -1
                giro += nariz * (6 * math.sin(math.pi * u) if aire else -3 * math.sin(math.pi * u))
            elif a["fase"] == "frena":
                giro += (1 if m.mira[0] > 0 else -1) * -5 * max(0.0, 1 - a["t"] / 0.4)
        if a and a["tipo"] == "rugido" and a["fase"] != "aviso":     # el rugido lo sacude entero
            dx += math.sin(self.anim * 70) * 1.6
        temblor = getattr(m, "temblor", 0.0)
        if temblor > 0:                                 # a punto de pararse o de deshacerse
            dx += math.sin(self.anim * 57) * 5 * temblor
            dy += math.cos(self.anim * 43) * 2 * temblor
        if getattr(m, "glitch", 0.0) > 0:
            img, fijo = self._glitch(img, m.glitch), False
        recto = img
        if abs(giro) > 0.05:
            img, pie = self._girar_al_pie(img, round(giro), fijo)
            r = blit_billboard(surf, cam, img, m.x + dx, m.y + dy, z, alto * img.get_height() / recto.get_height(),
                               cache=fijo, pivote=pie)
        else:
            r = blit_billboard(surf, cam, img, m.x + dx, m.y + dy, z, alto, cache=fijo)
        if not r:
            return
        m._img, m._rect = recto, r
        if a and a["tipo"] == "embestida" and a["fase"] == "carga":       # líneas de velocidad detrás
            ux, uy = m.mira[0], m.mira[1] * 0.7
            for i, (dy_, largo) in enumerate(((-0.25, 0.5), (0.05, 0.8), (0.32, 0.55))):
                x0 = r.centerx - ux * r.w * 0.45
                y0 = r.y + r.h * (0.5 + dy_)
                k = (self.anim * 6 + i * 0.3) % 1.0
                L = r.w * largo * (0.6 + 0.4 * k)
                pygame.draw.line(surf, (255, 246, 220), (x0 - ux * r.w * 0.1 * k, y0 - uy * 20 * k),
                                 (x0 - ux * L, y0 - uy * L * 0.3), 3)
        if m.barra and not self.final.cine:
            bar = pygame.Rect(0, 0, max(40, r.width * 0.8), 7)
            bar.midbottom = (r.centerx, r.top - 4)
            ui.bar(surf, bar, max(0.0, m.hp) / m.max_hp, m.color_barra, border=(0, 0, 0))
            img = self.fonts.get(14, True).render(m.etiqueta, True, (255, 255, 255))
            surf.blit(img, img.get_rect(midbottom=(bar.centerx, bar.top - 1)))
        if mareado:
            self._estrellas(surf, r, m)
        elif m.stun > 0 and not m.tiger:
            for i in range(3):
                a = self.anim * 6 + i * 2.1
                pygame.draw.circle(surf, S.AMARILLO, (int(r.centerx + math.cos(a) * 14), int(r.top + 8 + math.sin(a) * 4)), 3)

    @staticmethod
    def _vista_estable(cam, m):
        """Como vista(), pero al girar cerca de la diagonal no salta de frente a perfil y vuelta en cada cuadro."""
        nueva = vista(cam, m.x, m.y, m.mira)
        antes = getattr(m, "_vista", None)
        if antes and nueva != antes and (nueva in ("frente", "espalda")) != (antes in ("frente", "espalda")):
            vx, vy = (m.x - cam.x, m.y - cam.y) if cam.fp else (0.0, -1.0)
            adelante = abs(m.mira[0] * vx + m.mira[1] * vy)
            lado = abs(m.mira[1] * vx - m.mira[0] * vy)
            if (lado < adelante * 1.35) if nueva in ("izquierda", "derecha") else (adelante < lado * 1.35):
                return antes
        m._vista = nueva
        return nueva

    _deformados = {}                                    # cuadros de monstruo ya estirados o girados

    def _deformado(self, img, estira, fijo):
        """Estira el cuadro (y lo angosta); si es un cuadro de la hoja, lo guarda para no rehacerlo."""
        clave = (img, estira, None)
        if fijo and clave in self._deformados:
            return self._deformados[clave]
        out = pygame.transform.scale(img, (max(1, round(img.get_width() * (2 - estira))),
                                           max(1, round(img.get_height() * estira))))
        if fijo:
            if len(self._deformados) > 2500:
                self._deformados.clear()
            self._deformados[clave] = out
        return out

    def _girar_al_pie(self, img, ang, fijo=False):
        """Gira el sprite y devuelve también dónde le quedaron los pies (abajo al centro), para apoyarlo ahí."""
        clave = (img, 0, ang)
        girada = self._deformados.get(clave) if fijo else None
        if girada is None:
            girada = pygame.transform.rotate(img, ang)
            if fijo:
                if len(self._deformados) > 2500:
                    self._deformados.clear()
                self._deformados[clave] = girada
        w, h = img.get_size()
        a = math.radians(ang)
        return girada, (girada.get_width() / 2 + h / 2 * math.sin(a), girada.get_height() / 2 + h / 2 * math.cos(a))

    def _glitch(self, img, g):
        """Se deshace el rumor: se tiñe de verde audio y se corre en franjas."""
        out = img.copy()
        out.fill((int(255 - 140 * g), 255, int(255 - 90 * g)), special_flags=pygame.BLEND_RGB_MULT)
        out.fill((0, int(50 * g), int(26 * g)), special_flags=pygame.BLEND_RGB_ADD)
        rnd = random.Random(int(self.anim * 24))
        w, h = out.get_size()
        base = out.copy()
        for y in range(0, h, 4):
            if rnd.random() < 0.45 * g:
                d = rnd.randint(-8, 8)
                out.fill((0, 0, 0, 0), (0, y, w, 4))
                out.blit(base, (d, y), (0, y, w, 4))
        return out

    def _estrellas(self, surf, r, m):
        """Aturdido: estrellas que giran sobre la cabeza (las de atrás, más chicas y oscuras)."""
        n = 3 if m.mediano else 5
        cx, cy = r.centerx, r.top + r.height * 0.06
        rx, ry = max(20.0, r.width * 0.4), max(6.0, r.width * 0.11)
        base = max(5.0, r.width * 0.07)
        for i in range(n):
            a = self.anim * 4.2 + i * math.tau / n
            x, y = cx + math.cos(a) * rx, cy + math.sin(a) * ry
            k = 0.7 + 0.3 * math.sin(a)
            tam = base * k
            giro = self.anim * 5 + i
            pts = [(x + math.cos(giro + j * math.pi / 5) * tam * (1 if j % 2 == 0 else 0.45),
                    y + math.sin(giro + j * math.pi / 5) * tam * (1 if j % 2 == 0 else 0.45)) for j in range(10)]
            col = (255, 226, 80) if k > 0.75 else (200, 160, 50)
            pygame.draw.polygon(surf, col, pts)
            pygame.draw.polygon(surf, (90, 56, 0), pts, 2)
        if not m.rendido:                               # espiral de mareo
            pts = [(cx + math.cos(self.anim * 9 + j * 0.5) * j * 0.9, cy - 14 + math.sin(self.anim * 9 + j * 0.5) * j * 0.45)
                   for j in range(18)]
            pygame.draw.lines(surf, (255, 255, 255), False, pts, 2)

    def _auras(self, items):
        """El aura va un paso atrás: así nunca tapa al compañero."""
        for q in self.jugadores:
            if q.dorado > 0 and q.bebe is None and q.caido <= 0:
                items.append((q.x, q.y - 3, lambda s, c, q=q: self._aura(s, c, q)))

    def _aura(self, surf, cam, q):
        pie = cam.project(q.x, q.y, q.pose.get("z", 0.0) if q.pose else 0.0)
        if pie:
            base = self.sprites.de(q.pj)[0]["frente"][0]
            h = max(2, int(q.height * pie[2]))
            cuerpo = pygame.Rect(0, 0, max(2, h * base.get_width() // base.get_height()), h)
            cuerpo.midbottom = (int(pie[0]), int(pie[1]))
            espada.aura(surf, cuerpo, self.anim + q.x, min(1.0, q.dorado))

    def _dibujar_otro(self, surf, cam, q):
        with self._como(q):
            self._draw_player(surf, cam)

    def _draw_rendido(self, surf, cam, p):
        cuadros = self.sprites.de(p.pj)[2]
        img = cuadros[4 + int(self.anim * 1.8) % 2]
        r = blit_billboard(surf, cam, img, p.x, p.y, 0, p.height)
        k = 1 - p.caido / S.COOP_REVIVIR
        pts = [cam.project(p.x + math.cos(-math.pi / 2 + a / 24 * math.tau) * 26,
                           p.y + math.sin(-math.pi / 2 + a / 24 * math.tau) * 26, 1) for a in range(int(24 * k) + 1)]
        pts = [q[:2] for q in pts if q]
        if len(pts) > 1:
            pygame.draw.lines(surf, (140, 230, 160), False, pts, 4)
        if r:
            z = self.fonts.get(16, True).render("z z", True, (220, 220, 255))
            surf.blit(z, (r.right - 6, r.y - 6 - int(math.sin(self.anim * 3) * 4)))

    def _draw_player(self, surf, cam):
        p = self.player
        pose = p.pose
        draw_shadow(surf, cam, p.x, p.y, 12 * (1 - min(0.5, pose.get("z", 0.0) / 300)) if pose else 12)
        if p.caido > 0:
            self._draw_rendido(surf, cam, p)
            return
        if p.bebe is not None:
            p._rect = self._draw_bebiendo(surf, cam, p, p.pj, self.sprites.de(p.pj)[0]["frente"][0])
            return
        self._anillo_esquive(surf, cam, p)
        if p.pj == "chais":
            hoja = self.sprites.chais_planchas if p.ammo > 0 and not p.riding else self.sprites.chais
        else:
            hoja = self.sprites.de(p.pj)[0]
        img = paso_de(hoja[vista(cam, p.x, p.y, p.mira)], p.paso)
        alto = p.height
        if pose and pose.get("sueno") is not None:       # en el piso, sentándose o recién de pie
            img = self.sprites.de(p.pj)[2][pose["sueno"]]
            alto *= img.get_height() / hoja["frente"][0].get_height()
        elif pose and pose.get("monta") is not None and p.pj in self.sprites.monta:     # montado en el Tigre
            fila = "frente" if pose.get("lado", 1) == 0 else "izquierda" if pose.get("lado", 1) > 0 else "derecha"
            img = self.sprites.monta[p.pj][fila][pose["monta"]]
            alto *= img.get_height() / hoja["frente"][0].get_height()
        elif pose and pose.get("duele") is not None and p.pj in self.sprites.duele:     # el zarpazo lo bota
            fila = "frente" if pose.get("lado", 1) == 0 else "izquierda" if pose.get("lado", 1) > 0 else "derecha"
            img = self.sprites.duele[p.pj][fila][pose["duele"]]
            alto *= img.get_height() / hoja["frente"][0].get_height()
        elif pose and pose.get("festeja") is not None:                                 # salta de alegría
            img, alto = self.sprites.festejo(p.pj, vista(cam, p.x, p.y, p.mira), img, alto, pose["festeja"])
        elif pose and pose.get("empuja") and p.pj in self.sprites.empuja:
            img = self.sprites.empuja[p.pj][vista(cam, p.x, p.y, p.mira)][pose.get("paso", 1)]
            alto *= img.get_height() / hoja["frente"][0].get_height()
        if p.pj in self.sprites.lanza and p.shoot_cd > 0 and not p.riding and not pose:     # lanza una plancha
            k = 1 - p.shoot_cd / S.SHOOT_COOLDOWN
            img = self.sprites.lanza[p.pj][vista(cam, p.x, p.y, p.mira)][1 if k < 0.4 else 2]
            alto *= img.get_height() / hoja["frente"][0].get_height()
        if p.pj == "darcy" and getattr(p, "deja_caja", 0.0) > 0 and self.sprites.cae("darcy"):   # deja la caja
            img = self.sprites.cae("darcy")[vista(cam, p.x, p.y, p.mira)][2]
            alto *= img.get_height() / hoja["frente"][0].get_height()
        if p.pj == "edy" and p.patada is not None:     # Edy pateando
            img = self.sprites.bryan_patea[vista(cam, p.x, p.y, p.mira)][cuadro_patada(p.patada)]
            alto *= img.get_height() / hoja["frente"][0].get_height()
        empuna = self.final.empuna
        g = self.final.guardia_t
        if g is not None and p.pj in self.sprites.guardia and not empuna:       # listos para pelear
            img = self.sprites.guardia[p.pj][int(self.anim * 3) % 2]
            alto *= img.get_height() / hoja["frente"][0].get_height()
            if g < 0.35 and not pose:
                pose = {"z": math.sin(math.pi * g / 0.35) * 16}
        if empuna:                                    # de espaldas, alzando la espada
            k = 0 if not self.coop else (1 if p is self.jugadores[0] else 2)
            img = self.sprites.espada[p.pj][self.final.pose_espada][k]
            alto *= img.get_height() / hoja["frente"][0].get_height()
        if p.esquive > 0 and not p.riding and not pose:            # voltereta: se encoge y rueda hacia donde va
            k = 1 - p.esquive / S.ESQUIVE_DUR
            v = vista(cam, p.x, p.y, p.esquive_dir)
            caida = self.sprites.cae("bryan" if p.pj == "edy" else p.pj)
            u = min(1.0, max(0.0, (k - 0.15) / 0.7))                  # se agacha, rueda y cae agachado
            if caida and (k < 0.15 or k > 0.85):
                img = caida[v][2]
                pose = {"sx": 1.1, "sy": 0.9}
            elif v in ("frente", "espalda"):                           # rueda hacia la cámara o alejándose
                a = math.tau * TR.suave(u)
                c = math.cos(a)
                otra = "espalda" if v == "frente" else "frente"
                img = (caida[v if c >= 0 else otra][0]) if caida else img
                if c < 0:
                    img = pygame.transform.flip(img, False, True)
                pose = {"sy": max(0.3, abs(c)), "z": math.sin(math.pi * u) * 14}
            else:
                img = caida[v][0] if caida else img
                pose = {"ang": (-1 if v == "derecha" else 1) * 360 * TR.suave(u), "z": math.sin(math.pi * u) * 12}
            alto = p.height * 0.86 * img.get_height() / hoja["frente"][0].get_height()
        for i, (x, y) in enumerate(p.estela):
            fantasma = img.copy()
            fantasma.fill((120, 180, 255), special_flags=pygame.BLEND_RGB_MULT)
            fantasma.set_alpha(40 + 30 * i)
            blit_billboard(surf, cam, fantasma, x, y, 0, p.height)
        if p.hurt_t > 0 and not empuna:
            img, alto = self._herido(img, p.hurt_t / S.HURT_DUR, p.hurt_t), p.height
            alto *= img.get_height() / hoja["frente"][0].get_height()
        z = 0.0
        if pose:
            img, alto, z = self._posar(img, alto, pose)
        if p.alfa < 255:
            img = img.copy()
            img.set_alpha(max(0, int(p.alfa)))
        if getattr(p, "se_acaba", False):                   # se le acaba el poder
            img = img.copy()
            img.fill((170, 170, 170), special_flags=pygame.BLEND_RGB_ADD)
        r = p._rect = blit_billboard(surf, cam, img, p.x, p.y, z, alto)
        p._rect_cam = cam
        if r and not pose and p.alfa >= 255 and self.final.estado != "entrada" and not self.final.con_espada:
            t = self.fonts.get(13, True).render(p.nombre, True, (255, 255, 255))
            bg = t.get_rect(midbottom=(r.centerx, r.top - 2)).inflate(6, 2)
            pygame.draw.rect(surf, S.GUINDA if p is self.jugadores[0] else (40, 90, 160), bg, border_radius=4)
            surf.blit(t, t.get_rect(center=bg.center))

    @staticmethod
    def _posar(img, alto, pose):
        """Salto, estirón y giro del jugador en una cinemática (la estocada al Tigre)."""
        sx, sy = pose.get("sx", 1.0), pose.get("sy", 1.0)
        if (sx, sy) != (1.0, 1.0):
            img = pygame.transform.scale(img, (max(1, round(img.get_width() * sx)), max(1, round(img.get_height() * sy))))
            alto *= sy
        if pose.get("ang"):
            h = img.get_height()
            img = pygame.transform.rotate(img, pose["ang"])
            alto *= img.get_height() / h
        return img, alto, pose.get("z", 0.0)

    def _anillo_esquive(self, surf, cam, p):
        """Anillo en el suelo: se llena mientras el esquive se recarga y destella cuando está listo."""
        if not S.ESQUIVE or (p.esquive_cd <= 0 and p.esquive_listo <= 0):
            return
        listo = p.esquive_cd <= 0
        k = 1.0 if listo else 1 - p.esquive_cd / S.ESQUIVE_CD
        n = max(2, int(28 * k))
        pts = [cam.project(p.x + math.cos(-math.pi / 2 + a / 28 * math.tau) * 22,
                           p.y + math.sin(-math.pi / 2 + a / 28 * math.tau) * 22, 1) for a in range(n + 1)]
        pts = [q[:2] for q in pts if q]
        if len(pts) > 1:
            pygame.draw.lines(surf, (255, 255, 255) if listo else (120, 190, 255), listo, pts, 4 if listo else 3)

    def _herido(self, img, k, t):
        """Chais (o quien sea) al recibir un golpe: se pone rojo y se sacude."""
        img = img.copy()
        img.fill((255, 150, 150), special_flags=pygame.BLEND_RGB_MULT)
        img.fill((int(110 * k), 0, 0), special_flags=pygame.BLEND_RGB_ADD)
        return pygame.transform.rotate(img, math.sin(t * 45) * 12 * k)

    def _dorada(self, img):
        """Versión dorada de un cuadro de la hoja. Se guarda junto al original: si solo se guardara su id, una
        imagen nueva podía heredar el id de otra ya borrada y salía el dorado de otra pose (parpadeaba)."""
        cache = self.__dict__.setdefault("_cache_dorado", {})
        guardado = cache.get(id(img))
        if guardado is None or guardado[0] is not img:
            d = img.copy()
            d.fill((110, 80, 0), special_flags=pygame.BLEND_RGB_ADD)
            guardado = cache[id(img)] = (img, d)
        return guardado[1]

    def _draw_manchas(self, surf, cam):
        m = self.manchas
        draw_shadow(surf, cam, m.x, m.y, 9)
        img = paso_de(self.sprites.manchas[vista(cam, m.x, m.y, m.mira)], m.paso)
        r = blit_billboard(surf, cam, img, m.x, m.y, 0, m.height)
        if r and not m.following:
            t = self.fonts.get(13, True).render("Manchas", True, (30, 30, 30))
            surf.blit(t, t.get_rect(midbottom=(r.centerx, r.top - 2)))

    def _draw_pickup(self, surf, cam, it):
        bob = 6 + math.sin(it.anim_t * 4) * 4
        draw_shadow(surf, cam, it.x, it.y, 8)
        if it.kind == "heyfit":
            blit_billboard(surf, cam, self.sprites.heyfit, it.x, it.y, bob, 30)
        elif it.kind == "planchas":
            blit_billboard(surf, cam, self.sprites.plancha_pack, it.x, it.y, bob, 18)
        else:
            r = blit_billboard(surf, cam, self.sprites.sources[it.kind], it.x, it.y, bob + 4, 30)
            if r:
                pygame.draw.circle(surf, (255, 255, 200), r.center, r.width, 2)
                t = self.fonts.get(14, True).render(it.kind, True, (255, 255, 255))
                bg = t.get_rect(midbottom=(r.centerx, r.top - 4)).inflate(6, 2)
                pygame.draw.rect(surf, (40, 60, 120), bg, border_radius=4)
                surf.blit(t, t.get_rect(center=bg.center))

    def _draw_plancha(self, surf, cam, pl):
        if getattr(pl, "pelota", False):
            q = cam.project(pl.x, pl.y, 22)
            if q:
                draw_shadow(surf, cam, pl.x, pl.y, 7)
                balon.dibujar(surf, q, max(5, int(11 * q[2])), math.radians(pl.spin))
            return
        base = self.sprites.plancha
        if getattr(pl, "carta", False):
            base = self.__dict__.get("_carta")
            if base is None:
                base = self._carta = pygame.Surface((9, 12), pygame.SRCALPHA)
                pygame.draw.rect(base, (170, 30, 50), base.get_rect(), border_radius=2)
                pygame.draw.rect(base, (236, 190, 70), base.get_rect(), 1, border_radius=2)
        elif getattr(pl, "oro", False):
            base = self.__dict__.get("_plancha_oro")
            if base is None:
                base = self._plancha_oro = self.sprites.plancha.copy()
                base.fill((255, 205, 60), special_flags=pygame.BLEND_RGB_MULT)
        img = pygame.transform.rotate(base, pl.spin % 360)
        blit_billboard(surf, cam, img, pl.x, pl.y, 22, 14, anchor="center")

    def _draw_bus(self, surf, cam):
        b = self.bus
        dibujar_burrita(surf, cam, b)
        p = cam.project(b.x, b.y, b.h + 22)
        if p and cam.on_screen(p[0], p[1]):
            t = self.fonts.get(13, True).render("LA BURRITA", True, S.GUINDA)
            bg = t.get_rect(center=(p[0], p[1])).inflate(8, 4)
            pygame.draw.rect(surf, S.AMARILLO, bg, border_radius=4)
            surf.blit(t, t.get_rect(center=bg.center))

    def _draw_ring(self, surf, e):
        cam = self.cam
        if e["type"] == "wave":
            r = S.WAVE_RADIUS * min(1.0, e["t"] / 0.5)
            col = (120, 180, 255)
        elif e["type"] == "altavoz":
            r = S.ALTAVOZ_RADIO * min(1.0, e["t"] / 0.45)
            col = S.CHAT
        elif e["type"] == "rugido":
            u = min(1.0, e["t"] / 0.55)
            r = S.RUGIDO_RADIO * (1 - (1 - u) ** 2)
            self._onda(surf, e["x"], e["y"], r, max(8.0, 46 * (1 - u)), (255, 150, 60), int(150 * (1 - u * 0.7)))
            for k, col in ((0, (255, 110, 30)), (16, (255, 200, 90)), (30, (200, 60, 20))):
                if r > k:
                    self._circulo(e["x"], e["y"], r - k, col, 6 if k == 0 else 3, surf)
            n = int(e["t"] / 0.05)
            if n != e.get("_polvo", -1) and u < 1:          # la onda levanta tierra a su paso
                e["_polvo"] = n
                for i in range(6):
                    a = (i + n * 0.37) / 6 * math.tau
                    self.particulas._nueva("humo", e["x"] + math.cos(a) * r, e["y"] + math.sin(a) * r, 6,
                                           math.cos(a) * 120, math.sin(a) * 120, 20, 0.45, 12, (220, 190, 150))
            return
        elif e["type"] == "polvito":                      # polvareda chica que queda atrás al galopar
            k = min(1.0, e["t"] / 0.45)
            ux, uy = e.get("u", (0.0, 0.0))
            for i, (lx, ly) in enumerate(((-6, 0), (4, -4), (8, 5))):
                x = e["x"] + lx - ux * 26 * k
                y = e["y"] + ly - uy * 14 * k
                self._circulo(x, y, (7 + 3 * i) * (1 - 0.5 * k) + 3 * k, (215, 200, 170), 0, surf)
            return
        elif e["type"] == "polvo":                        # lo dibujan las partículas (humo suave)
            return
        else:
            r = S.MANCHAS_BARK_RADIUS * min(1.0, e["t"] / 0.35)
            col = (255, 255, 255)
        pts = [(e["x"] + math.cos(a / 24 * math.tau) * r, e["y"] + math.sin(a / 24 * math.tau) * r, 1)
               for a in range(24)]
        sp = cam.poly(pts)
        if len(sp) > 2:
            pygame.draw.polygon(surf, col, sp, 4)

    def _onda(self, surf, x, y, r, ancho, col, alfa, n=36):
        """Anillo relleno y translúcido en el suelo (la onda expansiva)."""
        fuera = self.cam.poly([(x + math.cos(a / n * math.tau) * r, y + math.sin(a / n * math.tau) * r, 1) for a in range(n)])
        dentro = self.cam.poly([(x + math.cos(a / n * math.tau) * max(0.0, r - ancho),
                                 y + math.sin(a / n * math.tau) * max(0.0, r - ancho), 1) for a in range(n)])
        if len(fuera) < 3:
            return
        caja = pygame.Rect(0, 0, 0, 0).unionall([pygame.Rect(px, py, 1, 1) for px, py in fuera]).clip(surf.get_rect())
        if caja.w < 2 or caja.h < 2:
            return
        capa = pygame.Surface(caja.size, pygame.SRCALPHA)
        pygame.draw.polygon(capa, (*col, alfa), [(px - caja.x, py - caja.y) for px, py in fuera])
        if len(dentro) > 2:
            pygame.draw.polygon(capa, (0, 0, 0, 0), [(px - caja.x, py - caja.y) for px, py in dentro])
        surf.blit(capa, caja)

    def _circulo(self, x, y, r, col, ancho, surf, n=24):
        sp = self.cam.poly([(x + math.cos(a / n * math.tau) * r, y + math.sin(a / n * math.tau) * r, 1)
                            for a in range(n)])
        if sp and self.cam.cerca < 300:                # pegado a la cámara: coordenadas gigantes, se recortan
            sp = recorta(sp, self.cam.w, self.cam.h)
        if len(sp) > 2:
            pygame.draw.polygon(surf, col, sp, ancho)

    def _draw_aviso_tigre(self, surf, m):
        """Marca en el suelo dónde va a pegar el Tigre, para que se pueda esquivar."""
        a, cam = m.ataque, self.cam
        parpadeo = int(a["t"] * 12) % 2
        rojo = (255, 60, 40) if parpadeo else (255, 160, 60)
        if a["tipo"] == "zarpazo" and a["fase"] == "aviso":
            hx, hy = m.cabeza()
            self._circulo(hx, hy, S.ZARPAZO_ALCANCE, rojo, 4, surf)
        elif a["tipo"] == "embestida" and a["fase"] == "aviso":
            largo = m.carril(self.world)
            ux, uy = m.mira
            w = m.cuerpo[1]
            x0, y0 = m.x, m.y
            pts = [(x0 - uy * w, y0 + ux * w, 1), (x0 + ux * largo - uy * w, y0 + uy * largo + ux * w, 1),
                   (x0 + ux * largo + uy * w, y0 + uy * largo - ux * w, 1), (x0 + uy * w, y0 - ux * w, 1)]
            sp = cam.poly(pts)
            if len(sp) > 2:
                pygame.draw.polygon(surf, (255, 200, 60) if a["t"] > S.EMBESTIDA_AVISO * 0.7 else rojo, sp, 3)
            for d in range(60, int(largo), 70):
                cx, cy = x0 + ux * d, y0 + uy * d
                sp = cam.poly([(cx - uy * w * 0.6 - ux * 14, cy + ux * w * 0.6 - uy * 14, 1), (cx + ux * 14, cy + uy * 14, 1),
                               (cx + uy * w * 0.6 - ux * 14, cy - ux * w * 0.6 - uy * 14, 1)])
                if len(sp) > 1:
                    pygame.draw.lines(surf, rojo, False, sp, 3)
        elif a["tipo"] == "rugido" and a["fase"] == "aviso":
            k = min(1.0, a["t"] / S.RUGIDO_AVISO)
            self._circulo(m.x, m.y, S.RUGIDO_RADIO, rojo, 2, surf, 40)
            self._circulo(m.x, m.y, S.RUGIDO_RADIO * k, (255, 140, 50), 2, surf, 40)

    def _draw_reloj_tigres(self, surf):
        g = next((m.grupo for m in self.monsters if m.grupo), None)
        if not g or self.final.activa:
            return
        caja = pygame.Rect(12, S.HEIGHT - 112, 230, 46)
        ui.panel(surf, caja, color=(60, 26, 10), alpha=220, border=S.NARANJA, radius=10)
        txt = f"Se juntan en {int(g['t']) + 1} s" if g["t"] > 0 else "¡Se están juntando!"
        ui.text(surf, self.fonts, txt, (caja.x + 14, caja.y + 4), 18, (255, 236, 210), True)
        ui.bar(surf, pygame.Rect(caja.x + 14, caja.y + 30, caja.w - 28, 8), max(0.0, g["t"]) / S.TIGRE_DIVIDIDO,
               S.NARANJA)

    def _draw_zarpazos(self, surf):
        """Tres arañazos de luz que cruzan delante de la cabeza del Tigre."""
        for m in self.monsters:
            a = m.ataque
            if not (m.tiger and a and a["tipo"] == "zarpazo" and a["fase"] == "golpe"):
                continue
            hx, hy = m.cabeza(S.ZARPAZO_ALCANCE * 0.4)
            c = self.cam.project(hx, hy, m.height * 0.4)
            if c:
                espada.garras(surf, c, min(120, c[2] * 46), a["t"], m.mira[0] < 0, dur=0.32)

    def _draw_effects_top(self, surf):
        cam = self.cam
        self.particulas.draw(surf, cam)
        self._draw_zarpazos(surf)
        for e in self.effects:
            if e["type"] == "text":
                p = cam.project_sprite(e["x"], e["y"], e["z"] + e["t"] * 50)
                if p:
                    ui.text(surf, self.fonts, e["text"], (p[0], p[1]), 18, e["color"], True, "center")
            elif e["type"] == "heyfit":
                self._draw_heyfit(surf, e)
            elif e["type"] == "vaquita":
                r = blit_billboard(surf, cam, self.sprites.vaquita, e["x"] + 6 * math.sin(e["t"] * 3), e["y"],
                                   30 + e["t"] * 25, 38)
                if r:
                    ui.corazon(surf, r.centerx, r.top - 14, 7, (255, 120, 140))
            elif e["type"] == "espiritu":
                self._draw_espiritu(surf, cam, e)

    def _draw_espiritu(self, surf, cam, e):
        """El espíritu de Vaquita aparece junto a quien iba a caer, lo cubre con un halo y se va flotando."""
        q, t = e.get("q"), e["t"]
        x, y = (q.x, q.y) if q is not None else (e["x"], e["y"])
        alfa = int(255 * min(1.0, t / 0.2, (1.8 - t) / 0.5))
        if alfa <= 0:
            return
        pie = cam.project(x, y, 0)
        if pie:
            halo = pygame.Surface((160, 90), pygame.SRCALPHA)
            r = 40 + 26 * min(1.0, t / 0.35)
            pygame.draw.ellipse(halo, (255, 200, 215, int(alfa * 0.35)), (80 - r, 45 - r * 0.45, 2 * r, r * 0.9))
            pygame.draw.ellipse(halo, (255, 255, 255, int(alfa * 0.7)), (80 - r, 45 - r * 0.45, 2 * r, r * 0.9), 3)
            surf.blit(halo, halo.get_rect(center=(int(pie[0]), int(pie[1]))))
        img = self.sprites.vaquita.copy()
        img.fill((90, 60, 80), special_flags=pygame.BLEND_RGB_ADD)
        img.set_alpha(alfa)
        r = blit_billboard(surf, cam, img, x + 26 + 6 * math.sin(t * 5), y - 4, 26 + t * 30, 40)
        if r:
            ui.corazon(surf, r.centerx, r.top - 14 - int(t * 10), 8, (255, 140, 165))

    def _draw_heyfit(self, surf, e):
        """Corazón (vida) y zapatilla (velocidad) que suben a los lados del jugador."""
        p, t = e["p"], e["t"]
        pr = self.cam.project_sprite(p.x, p.y, 34)
        if not pr or not self.cam.on_screen(pr[0], pr[1], 0):
            return
        crece = min(1.0, t / 0.18)
        tam = max(8, int(40 * (crece + 0.35 * math.sin(crece * math.pi))))
        alfa = int(255 * min(1.0, (1.6 - t) / 0.4))
        sube = 34 * (1 - (1 - min(1.0, t / 1.2)) ** 2)
        for lado, nombre in ((-1, "corazon"), (1, "zapatilla")):
            img = icono(nombre, tam).copy()
            img.set_alpha(alfa)
            surf.blit(img, img.get_rect(center=(pr[0] + lado * 38, pr[1] - sube)))
        for i in range(3):                           # corazoncitos que salen detrás
            k = (t * 1.3 + i / 3) % 1
            img = icono("corazon", 14).copy()
            img.set_alpha(int(alfa * (1 - k)))
            surf.blit(img, img.get_rect(center=(pr[0] - 38 + math.sin(k * 6 + i) * 14, pr[1] + 18 - k * 30 - sube)))
        if alfa > 120:
            ui.text(surf, self.fonts, f"+{S.HEYFIT_HEAL}", (pr[0] - 38, pr[1] - sube - 30), 17, (120, 255, 150), True,
                    "center")

    def _draw_bubbles(self, surf):
        cam, p = self.cam, self.player
        if self.dentro:
            ents = [g for g in self.dentro.gente if g.speech] + ([p] if p.speech else [])
        elif self.final.en_arena:
            ents = [m for m in self.monsters if m.speech and not self.final.calla(m)]
            ents += [q for q in self.jugadores if q.speech] + self.final.hablantes()
        else:
            ents = [s for s in self.students if s.speech]
            ents += [m for m in self.monsters if m.speech and not self.final.calla(m)]
            ents += [e for e in (p, self.manchas, self.bus) if e.speech]
            ents += [q for q in self.jugadores if q is not p and q.speech] + self.final.hablantes()
        visibles = []
        ref = (cam.tx, cam.ty) if self.final.activa else (p.x, p.y)
        for e in ents:
            if math.hypot(e.x - ref[0], e.y - ref[1]) > 650:
                continue
            alto = 104 if getattr(e, "capi", 0) > 0 else getattr(e, "height", 50)
            r = getattr(e, "_rect", None) if isinstance(e, Monster) else None
            if r is not None and e.tiger and self.final.estado == "decide":    # al costado: arriba va el título
                pr = (r.right + 14, r.top + r.h * 0.3, 1.0)
            elif r is not None and e.tiger:                   # encima del dibujo real (crece, se estira al reír)
                pr = (r.centerx, r.top - 2, 1.0)
            else:
                pr = cam.project_sprite(e.x, e.y, alto + (34 if isinstance(e, Monster) else 6))
                r = getattr(e, "_rect", None) if getattr(e, "_rect_cam", None) is cam else None
                if pr and r and not isinstance(e, Monster) and abs(r.centerx - pr[0]) < 30 and r.top - 6 < pr[1]:
                    pr = (r.centerx, r.top - 6, pr[2])                 # sobre la cabeza que se dibujó, sin taparla
            if pr and cam.on_screen(pr[0], pr[1], 0):
                visibles.append((pr, e))
        ocupados = []
        prioridad = lambda v: (0 if v[1] is p else 1 if isinstance(v[1], Monster) else 2, -v[0][1])
        for pr, e in sorted(visibles, key=prioridad):
            ui.bubble(surf, self.fonts, e.speech[0], pr[0], pr[1], e.speech[1], ocupados=ocupados)

    def _draw_rain(self, surf):
        believers = sum(1 for s in self.students if s.state == BELIEVER) + sum(m.members for m in self.monsters)
        n = int(30 + min(230, believers * 6))
        dt = 1 / 60
        col = (150, 170, 200)
        for i in range(n):
            x, y = self.rain[i]
            y = (y + 900 * dt) % S.HEIGHT
            x = (x - 200 * dt) % S.WIDTH
            self.rain[i] = (x, y)
            pygame.draw.line(surf, col, (x, y), (x - 4, y + 12), 1)
        if self.meter:
            tint = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
            tint.fill((40, 60, 40, 25 * self.meter))
            surf.blit(tint, (0, 0))

    def _draw_mira(self, surf):
        p = self.player
        if p.riding or p.ammo <= 0 or self.ending:
            return
        e = self.objetivo_auto()
        if not e:
            return
        pr = self.cam.project_sprite(e.x, e.y, getattr(e, "height", 50) * 0.5)
        if not pr:
            return
        r = int(max(12, getattr(e, "radius", 10) * pr[2] * 1.3)) + int(math.sin(self.anim * 8) * 2)
        x, y = int(pr[0]), int(pr[1])
        pygame.draw.circle(surf, S.AMARILLO, (x, y), r, 2)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            pygame.draw.line(surf, S.AMARILLO, (x + dx * (r - 4), y + dy * (r - 4)), (x + dx * (r + 6), y + dy * (r + 6)), 2)

    def _draw_vida_baja(self, surf):
        p = self.player
        frac = p.hp / p.max_hp
        if frac >= 0.3 or p.hp <= 0:
            return
        if not hasattr(self, "_borde_rojo"):
            b = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
            for i in range(28):
                a = int(150 * (1 - i / 28) ** 2)
                pygame.draw.rect(b, (200, 20, 30, a), (i, i, S.WIDTH - 2 * i, S.HEIGHT - 2 * i), 1)
            self._borde_rojo = b
        k = (0.55 + 0.45 * math.sin(self.time * (6 if frac < 0.15 else 3.5))) * (1.3 - frac * 2)
        self._borde_rojo.set_alpha(int(255 * max(0.0, min(1.0, k))))
        surf.blit(self._borde_rojo, (0, 0))

    def _draw_flechas_borde(self, surf):
        """Insignias rojas en el borde para los monstruos que no se ven; los de una misma dirección van juntos."""
        p, cam = self.player, self.cam
        if self.ending or self.dentro:
            return
        caja, zonas = self._caja_guia(cam), self._zonas_hud()
        grupos = []
        for m in self.monsters:
            if m.guard:
                continue
            pr = cam.project_sprite(m.x, m.y, m.height * 0.5)
            if pr and 0 <= pr[0] <= cam.w and 0 <= pr[1] <= cam.h:
                continue
            dx, dy = (lambda a: (a[0], -a[1]))(self._relativo(m.x, m.y)) if cam.fp else (m.x - p.x, (m.y - p.y) * 0.8)
            ang = math.atan2(dy, dx)
            g = next((g for g in grupos if abs((g["ang"] - ang + math.pi) % math.tau - math.pi) < 0.35), None)
            if g:
                g["n"] += 1
                g["tigre"] = g["tigre"] or m.tiger
                if math.hypot(m.x - p.x, m.y - p.y) < g["d"]:
                    g["m"], g["d"] = m, math.hypot(m.x - p.x, m.y - p.y)
            else:
                grupos.append({"ang": ang, "n": 1, "tigre": m.tiger, "m": m, "d": math.hypot(m.x - p.x, m.y - p.y)})
        for g in grupos:
            punto, ang = self.navega._borde(cam, caja, g["m"].x, g["m"].y, zonas)
            if punto is None:
                continue
            col = S.NARANJA if g["tigre"] else (232, 64, 56)
            img = imagen(self.sprites, "tigre" if g["tigre"] else "monstruo", 26)
            insignia(surf, self.fonts, punto[0], punto[1], img, self.anim, 0.9, 1.0, ang, int(g["d"] / 10), col)
            if g["n"] > 1:
                ui.text(surf, self.fonts, f"×{g['n']}", (punto[0] + 22, punto[1]), 15, (255, 255, 255), True,
                        "midleft")

    def _draw_pause(self, surf):
        """La pausa es la portada de «El Rumor de Hoy» (se arma una vez al pausar)."""
        if self._periodico is None:
            self._periodico = Periodico(self, surf.copy())
        self._periodico.draw(surf, self.pausa_sel)

    def _draw_ending_banner(self, surf):
        win = self.ending["win"]
        msg = {"rector": "¡LA UNI SIGUE ABIERTA!", "cierre": "EL RECTOR CERRÓ LA UNI",
               "desmayo": "CHAIS SE DESMAYÓ", "hora": "¡SON LAS 3:00 PM!", "tigre": "EL TIGRE GANÓ"}[self.ending["reason"]]
        t, f, cy = self.ending["t"], self.fonts, S.HEIGHT // 2
        if not win:                                  # el mundo se apaga en rojo
            velo = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
            velo.fill((60, 0, 10, int(110 * min(1.0, t / 0.8))))
            surf.blit(velo, (0, 0))
        if win:                                      # lluvia de planchas
            rnd = random.Random(7)
            for i in range(40):
                x = (rnd.uniform(0, S.WIDTH) + math.sin(t * 2 + i) * 30) % S.WIDTH
                y = (rnd.uniform(-S.HEIGHT, 0) + t * rnd.uniform(160, 260)) % (S.HEIGHT + 40) - 20
                ang = (t * rnd.uniform(90, 240) + i * 40) % 360
                hoja = pygame.Surface((14, 18), pygame.SRCALPHA)
                hoja.fill((250, 248, 240))
                pygame.draw.line(hoja, (150, 150, 170), (3, 6), (11, 6))
                pygame.draw.line(hoja, (150, 150, 170), (3, 10), (11, 10))
                pygame.draw.rect(hoja, (40, 30, 40), hoja.get_rect(), 1)
                hoja = pygame.transform.rotate(hoja, ang)
                surf.blit(hoja, hoja.get_rect(center=(int(x), int(y))))
        k = min(1.0, t / 0.35)
        k = 1 - (1 - k) ** 3
        alto = 150
        band = pygame.Surface((S.WIDTH, alto), pygame.SRCALPHA)
        band.fill((18, 70, 36, 228) if win else (96, 10, 22, 228))
        for i in range(-2, S.WIDTH // 40 + 3):          # franjas que corren por los bordes
            x = i * 40 + (t * 90) % 40
            col = (255, 214, 90, 120) if win else (20, 4, 8, 150)
            for y0 in (0, alto - 10):
                pygame.draw.polygon(band, col, [(x, y0), (x + 20, y0), (x + 30, y0 + 10), (x + 10, y0 + 10)])
        w = int(S.WIDTH * k)
        surf.blit(band, (0, cy - alto // 2), pygame.Rect(0, 0, w // 2, alto))
        surf.blit(band, (S.WIDTH - w // 2, cy - alto // 2), pygame.Rect(S.WIDTH - w // 2, 0, w // 2, alto))
        fuente = f.get(54, True)
        x0 = S.WIDTH // 2 - fuente.size(msg)[0] // 2
        sacude = (math.sin(t * 50) * 6 * max(0.0, 1 - (t - 0.9) / 0.4)) if not win and t > 0.9 else 0
        for i, ch in enumerate(msg):                  # las letras caen una a una y rebotan
            u = (t - 0.3 - i * 0.035) / 0.22
            if u <= 0 or ch == " ":
                continue
            u = min(1.0, u)
            dy = -(1 - u) ** 2 * 120 + (math.sin(u * math.pi) * 10 if u < 1 else 0)
            if win and u >= 1:
                dy += math.sin(t * 5 + i * 0.4) * 2
            col = (255, 255, 255) if not win else (255, 240, 150) if (int(t * 8) + i) % 9 == 0 else (255, 255, 255)
            ui.text(surf, f, ch, (x0 + fuente.size(msg[:i])[0] + sacude, cy - 30 + dy), 54, col, True)
        sub = "¡Al examen!" if win else {"cierre": "El rumor llenó el Rectorado.", "desmayo": "Demasiados golpes por hoy.",
                                         "hora": "Se acabó el tiempo.", "tigre": "El rumor se volvió verdad."}.get(self.ending["reason"], "")
        if sub and t > 0.3 + len(msg) * 0.035 + 0.2:
            a = min(1.0, (t - 0.3 - len(msg) * 0.035 - 0.2) / 0.3)
            img = f.get(20).render(sub, True, (255, 236, 200))
            img.set_alpha(int(255 * a))
            surf.blit(img, img.get_rect(center=(S.WIDTH // 2, cy + 46)))
