"""Batalla final de la campaña, en la puerta del Rectorado.

Con las 3 fuentes, los monstruos del rumor tapan la puerta; el Tigre les cae encima, se los traga
y la pantalla se raja y se rompe (game/quiebre.py): la pelea es en la arena (game/arena.py), la misma
plaza convertida en otro espacio, con un cerco de audios. Tres audios hacen un tigre: con planchas le
rompes la guardia y con cada fuente oficial (una estocada) le quitas un audio. Hay tres cierres:
normal (las fuentes lo espantan), secreto (grupo de Rydel: decisiones y escapa malherido) y verdadero
(todas las misiones: Tigre Supremo, testimonios y la Espada de la Verdad completa).
Al volver al mapa, quien llega a la puerta entra al Rectorado en una última escena.
"""
import math
import random
from types import SimpleNamespace

import pygame

from . import content as C
from . import settings as S
from . import transiciones as TR
from . import ui
from .arena import Arena
from .decisiones import HOGAR, Decisiones, mezcla
from .engine3d import Camera, blit_billboard, draw_poly, draw_shadow, wall_quad
from .entities import Monster, Pickup, Student
from .misiones import NPC
from .quiebre import Quiebre
from .sprites import SOURCE_COLORS
from .world import GOAL

CENTRO = (1300, 3600)
RX, RY = 290, 190
PUERTA = (1300, 3470)
INICIO = (1300, 3730)
VISTA_PUERTA = (1300, 3480)
VISTA_PELEA = (1300, 3540)
VISTA_CINE = (1300, 3565)
FUENTES = ("ENFEN", "SENAMHI", "INDECI")
TITULARES = ("¡CIERRAN LA UNI!", "¡Ya es oficial!", "¡Me lo pasó mi tía!", "¡Reenvíalo a todos!")
CINE = ("bloqueo", "cae", "cerco", "fuente", "escapa", "levanta", "viral", "decide", "remate", "caido", "rebobina",
        "vuelta", "entrada")
SALTABLES = ("bloqueo", "cae", "cerco", "escapa", "levanta", "viral", "remate", "entrada")
DUR = {"bloqueo": 3.4, "cae": 3.6, "cerco": 2.9, "fuente": 1.5, "escapa": 6.6, "levanta": 3.8, "viral": 6.6,
       "remate": 7.2}
REVIENTA = 0.8                    # en el remate: cuándo empieza a deshacerse
SALTOS_HUYE = ((2.4, 0.5, (1470, 3520), 90), (3.0, 0.5, (1660, 3520), 110), (3.6, 0.6, (2100, 3500), 200))
SALTOS_HERIDO = ((2.0, 0.6, (1410, 3530), 40), (2.9, 0.6, (1520, 3525), 36), (3.9, 0.7, (2100, 3500), 210))
DESMIENTE = 1.8                   # tras estallar, cuándo sale el cartel ¡DESMENTIDO!
ALIADOS = (("bryan", (1105, 3578)), ("tesista", (1495, 3578)), ("willy", (1130, 3695)),
           ("clase", (1088, 3505)), ("clase", (1512, 3505)), ("clase", (1068, 3645)),
           ("darcy", (1470, 3695)), ("oyente", (1532, 3645)), ("oyente", (1185, 3470)))
LLEGADA = ((3.5, "lucia", "¡Traje a los encuestados!"), (4.2, "clase", "¡El grupo secreto, presente!"),
           (4.9, "darcy", "¡Apuesto por ustedes!"), (5.6, "willy", "¡Nadie se rinde!"))
HUECOS = (math.pi, 0.0)           # por dónde entran los aliados
RAJA = 0.55                       # lo que tarda en rajarse la pantalla antes de romperse
AGACHA, IMPACTO, SACA, RETIRO = 0.16, 0.5, 0.95, 1.3      # la estocada con la fuente
BARRAS = 64                       # barras de audio que forman el cerco
VERDE, CLARO = (70, 225, 160), (200, 255, 225)
ESCALAS = {1: 1.2, 2: 1.1, 3: 1.0}  # el cerco es más grande al empezar y se achica con cada fase
_K = [1.0]                          # escala actual del cerco
REBOBINA = 1.4                      # al reintentar: la pelea se rebobina
GRABA = 1 / 30                      # cada cuánto se graba la cinta para el rebobinado
PELEAN = ("pelea", "rendido", "techo")
AGONIA, ESTALLA = (0.6, 1.05, 1.5), 1.9   # al caer: salen los tres audios y luego estalla
SELLO = 0.45                              # cuándo le cae el sello DESMENTIDO a cada audio
VIDA_BURBUJA = 2.2
RISA0, RISA = 0.3, 2.3               # la carcajada del Tigre al ganar: empieza a los 0.3 s y dura 2.3 s
ELIGE = RISA0 + RISA + 0.5           # recién ahí aparecen las opciones


def suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


class _Libre:
    """Para cruzar la puerta del Rectorado: nada detiene a quien entra."""

    @staticmethod
    def move(x, y, dx, dy, r):
        return x + dx, y + dy


def radios():
    return RX * _K[0], RY * _K[0]


def en_cerco(x, y, margen=0.0):
    rx, ry = radios()
    return ((x - CENTRO[0]) / (rx - margen)) ** 2 + ((y - CENTRO[1]) / (ry - margen)) ** 2 <= 1.0


def al_borde(x, y, margen=0.0):
    """Punto del cerco en la dirección de (x, y); margen positivo hacia adentro, negativo hacia afuera."""
    rx, ry = radios()
    rx, ry = rx - margen, ry - margen
    dx, dy = (x - CENTRO[0]) / rx, (y - CENTRO[1]) / ry
    k = math.hypot(dx, dy) or 1.0
    return CENTRO[0] + dx / k * rx, CENTRO[1] + dy / k * ry


class Final:
    def __init__(self, play):
        self.play = play
        self.estado, self.t, self.t_ant = None, 0.0, 0.0
        self.tigre, self.fase, self.usadas = None, 0, []
        self.muralla, self.publico, self.aliados = [], [], []
        self.fragmentos, self.burbujas, self.vuelos, self.confeti = [], [], [], []
        self.cerco, self.huecos = 0.0, ()
        self.barras, self.flash = 0.0, 0.0
        self.cartel, self.subtitulo = None, None
        self.cam, self.rector = None, None
        self.verdadero, self.incompleta, self.en_decide, self.oscuro = False, False, False, 0.0
        self.herido, self.desde_escapa, self.x_tigre = False, [], HOGAR
        self.deci = Decisiones(self)
        self.grieta, self.ondas, self._sello = None, [], None
        self.pilar, self.estallidos = None, []
        self._giros, self.reponer_t, self.avisado = {}, 0.0, False
        self.arena, self.en_arena, self.cam_arena, self._cam_previa = None, False, None, None
        self.zoom, self.lento = 1.0, 0.0
        self.quiebre, self.estocada, self.congela, self.tajo = None, None, 0.0, None
        self.quienes, self.puestos, self.sub, self.t_sub = [], [], None, 0.0
        self.puerta, self.negro, self.entro = 0.0, 0.0, False
        self.saltos, self.pixeles, self.cinta, self.grabar_t = [], [], [], 0.0
        self.rodillas, self.rodillas_max, self.aviso_rodillas = 0.0, 1.0, False
        self.en_techo, self.minis, self.techo_t, self.bajando, self.burla_t = False, 0, 0.0, None, 0.0
        self.publico_t, self.subidos = 0.0, 0
        self.derrotas, self.riendo, self.risa_t, self.rio, self.tribuna = 0, None, 0.0, False, None
        _K[0] = 1.0

    # ------------------------------------------------------------------ estado
    @property
    def activa(self):
        return self.estado not in (None, "fin")

    @property
    def cine(self):
        return self.estado in CINE

    @property
    def pelea(self):
        return self.estado in PELEAN

    @property
    def intentos(self):
        return max(0, S.FINAL_INTENTOS - self.derrotas)

    @property
    def siguiente(self):
        return FUENTES[min(len(self.usadas), 2)]

    def _cambiar(self, estado):
        if self.estocada and estado != "fuente":
            self.estocada["p"].pose = None
            self.estocada = None
        self.estado, self.t, self.t_ant = estado, 0.0, 0.0

    def _en(self, hito):
        return self.t_ant < hito <= self.t

    def oculta(self, e):
        """Lo que queda dentro del cerco y no participa (la Burrita estacionada) no se dibuja."""
        return self.activa and en_cerco(e.x, e.y, -60)

    def vigilar(self):
        """Empieza al acercarse al Rectorado con las 3 fuentes. Devuelve True si empezó."""
        play = self.play
        if self.estado is not None or play.dentro:
            return False
        for q in play.jugadores:
            if (len(q.sources) == 3 and not q.riding and q.caido <= 0
                    and math.hypot(q.x - GOAL[0], q.y - GOAL[1]) < S.FINAL_RADIO):
                self._empezar()
                return True
        return False

    def _empezar(self):
        play = self.play
        self.verdadero = play.misiones.completas
        self.incompleta = play.secreto.ayudo and not self.verdadero      # final secreto
        _K[0] = ESCALAS[1]
        self._cambiar("bloqueo")
        self.cam = (play.cam.tx, play.cam.ty)
        play.fp = play.big_map = False
        play.eventos.entrevista = None
        play.avisos.cola.clear()                       # lo pendiente ya no importa: empieza el final
        play.misiones.ayuda, play.misiones.pelotas = None, []
        if play.coop:
            play.cam = play.cam_total
        self.publico = []
        for m in play.monsters:
            if m.tiger or getattr(m, "es_jefe", False):
                continue                       # el Megáfono se calla cuando cae el Tigre
            if en_cerco(m.x, m.y, -70):
                m.x, m.y = play.world.nearest_free(*al_borde(m.x, m.y, -90), m.radius)
            m.ataque = None
            self.publico.append(m)
        for s in play.students:
            if en_cerco(s.x, s.y, -30):
                s.x, s.y = play.world.nearest_free(*al_borde(s.x, s.y, -50), 12)
        self.muralla = []
        for i in range(8):
            x, y = PUERTA[0] + (i - 3.5) * 56, PUERTA[1] + 40 + abs(i - 3.5) * 12
            m = Monster(*play.world.nearest_free(x, y, 16), 3 + i % 3)
            m.mira, m.warned, m.caza = (0.0, 1.0), True, True
            self.muralla.append(m)
        play.monsters = list(self.muralla)
        play.planchas.clear()
        play.shake = 0.3
        play.audio.play("monster")
        play.app.musica.poner("tigre")
        self.subtitulo = "Los monstruos del rumor tapan la puerta del Rectorado..."
        if self.arena is None:
            self.arena = Arena(play)                   # se arma (y se hornea su piso) mientras dura la escena

    # ------------------------------------------------------------------ actualización
    def update(self, dt):
        if self.quiebre:
            self.quiebre.update(dt)
            if not self.quiebre.vivo:
                self.quiebre = None
        self.play.avisos.arena = self.activa and self.en_arena
        if not self.activa:
            return
        self.t_ant, self.t = self.t, self.t + dt
        self.flash = max(0.0, self.flash - dt)
        if self.cine:                                   # los monstruos están quietos: el destello igual se apaga
            for m in self.play.monsters:
                m.flash = max(0.0, m.flash - dt)
        meta = 1.0 if self.cine and self.estado not in ("fuente", "caido") else 0.0
        self.barras += (meta - self.barras) * min(1.0, dt * 6)
        if self.cartel:
            self.cartel[2] += dt
            if self.cartel[2] > 2.6:
                self.cartel = None
        if self.cine:
            for e in self.play.monsters + ([] if self.estado in ("bloqueo", "cae") else self.play.jugadores):
                e.tick_speech(dt)
        for a in self.aliados:
            a["e"].tick_speech(dt)
        if self.rector:
            self.rector.tick_speech(dt)
        self._particulas(dt)
        negro = (self.estado == "decide" or (self.estado == "viral" and self.t > 1.2)
                 or (self.estado == "remate" and self.t < REVIENTA + ESTALLA)
                 or (self.estado == "caido" and self.en_decide))
        meta = (1.0 if self.verdadero else 0.55) if negro else 0.0
        self.oscuro += (meta - self.oscuro) * min(1.0, dt * 3)
        if self.estado in PELEAN:
            self._grabar(dt)
        getattr(self, "_" + self.estado)(dt)
        if self.en_arena:
            meta = ESCALAS.get(self.fase, ESCALAS[1])
            if abs(_K[0] - meta) > 1e-3:
                _K[0] += (meta - _K[0]) * min(1.0, dt * 1.3)
        if self.en_arena and self.activa:
            meta = {"fuente": 1.42, "rendido": 1.32, "escapa": 1.4, "levanta": 1.55, "caido": 1.4, "techo": 0.9,
                    "viral": 1.55, "decide": 1.7, "remate": 1.6}.get(self.estado, 1.18)
            if self.brindis:
                meta = 3.5
            self.zoom += (meta - self.zoom) * min(1.0, dt * (5.0 if meta > 2 else 2.2))
            self.cam_arena.focal = S.CAM_FOCAL * self.zoom
            self.arena.update(dt, self.usadas, self.fase, self.estado, self.tigre)
            self._animar_tigres(dt)

    def escala_tiempo(self, dt):
        """Cámara lenta corta cuando se rompe un tercio y cuando revienta el Tigre; casi congelado al clavarle la fuente."""
        if self.congela > 0:
            self.congela -= dt
            return dt * 0.04
        if self.lento <= 0:
            return dt
        self.lento -= dt
        return dt * 0.3

    def _animar_tigres(self, dt):
        """Respira quieto, se agazapa antes de atacar, acusa los golpes y se arrodilla sin saltos."""
        play = self.play
        for m in play.monsters:
            if not m.tiger:
                continue
            sx, sy, z = m.forma
            if m.rendido:
                m._rodilla_t = getattr(m, "_rodilla_t", 9.0) + dt
                c = m._rodilla_t
                if c < 0.4:                                 # cae de rodillas: se aplasta y rebota
                    k = math.sin(math.pi * c / 0.4)
                    sx, sy = sx * (1 + 0.16 * k), sy * (1 - 0.22 * k)
                r = math.sin(play.time * 4.6)               # jadea
                sx, sy = sx * (1 - 0.02 * r), sy * (1 + 0.045 * r)
            if m is self.riendo and self.carcajada() is not None:   # una carcajada larga, de villano
                sx, sy = self._risa_escala(sx, sy)
            k = getattr(m, "aplasta", 0.0)
            sx, sy = sx * (1 + 0.1 * k), sy * (1 - 0.16 * k)
            if m.avisando:
                sx, sy = sx * 1.06, sy * 0.9
            elif not (m.rendido or m.salto or m.ataque):
                r = math.sin(play.time * 3.2 + id(m) % 7)
                sx, sy = sx * (1 - 0.012 * r), sy * (1 + 0.026 * r)
            if m.hp < getattr(m, "_hp_ant", m.hp):
                m._golpe = 0.12
            m._hp_ant = m.hp
            if getattr(m, "_golpe", 0.0) > 0:
                m._golpe -= dt
                sx, sy = sx * 1.07, sy * 0.93
            a = getattr(m, "suave", None) or (sx, sy, z)
            k = min(1.0, dt * 12)
            m.suave = (a[0] + (sx - a[0]) * k, a[1] + (sy - a[1]) * k, z)
            if getattr(m, "_en_aire", False) and not m.salto:          # aterriza: polvo y temblor
                play.effects.append({"type": "polvo", "x": m.x, "y": m.y, "t": 0.0})
                play.shake = max(play.shake, 0.2)
            m._en_aire = bool(m.salto)

    def _foco(self):
        """La cámara sigue la pelea: entre los jugadores y el Tigre, sin salirse de la arena."""
        play, t = self.play, self.tigre
        qs = [q for q in play.jugadores if q.caido <= 0] or play.jugadores
        px, py = sum(q.x for q in qs) / len(qs), sum(q.y for q in qs) / len(qs)
        if t is not None and t in play.monsters:
            peso = 0.5 if self.estado in ("rendido", "fuente") else 0.4
            px, py = px * (1 - peso) + t.x * peso, py * (1 - peso) + t.y * peso
        return (VISTA_PELEA[0] + max(-70.0, min(70.0, px - CENTRO[0])),
                VISTA_PELEA[1] + max(-40.0, min(30.0, py - CENTRO[1])))

    def _a_arena(self):
        """Se carga la arena: la misma plaza, pero como un espacio aparte."""
        play = self.play
        if self.en_arena:
            return
        if self.arena is None:
            self.arena = Arena(play)
        if self.cam_arena is None:
            self.cam_arena = Camera(S.WIDTH, S.HEIGHT)
        self.en_arena, self.zoom = True, 1.0
        play.world.arena = self.arena
        self._cam_previa = play.cam
        play.cam = self.cam_arena
        self.cam_arena.focal = S.CAM_FOCAL
        self.cam = VISTA_PELEA
        self._entrar_jugadores()
        play.effects = [e for e in play.effects if e["type"] == "text"]

    def _salir_arena(self):
        play = self.play
        if not self.en_arena:
            return
        self.en_arena = False
        play.world.arena = None
        play.cam = play.cam_total if play.coop else self._cam_previa

    def _fin(self):
        self.estado = "fin"
        if self.play.coop:
            self.play.cam = self.play.cam_mitad

    def dano(self, m=None):
        """En la arena los golpes del Tigre duelen más (los de un minitigre, menos)."""
        k = S.FINAL_DANO if self.en_arena else 1.0
        if self.en_arena and not self.play.coop:
            k *= S.SOLO_FINAL_DANO
        return k * S.MINI_DANO if m is not None and m.mini else k

    def _en_pantalla(self, e):
        pr = self.play.cam.project(e.x, e.y, e.height * 0.6) if e is not None else None
        return (pr[0], pr[1]) if pr else (S.WIDTH / 2, S.HEIGHT / 2)

    def _tecla(self):
        return "E/K" if self.play.coop else "E"

    def _mirar(self, destino, dt, vel):
        k = min(1.0, dt * vel)
        self.cam = (self.cam[0] + (destino[0] - self.cam[0]) * k, self.cam[1] + (destino[1] - self.cam[1]) * k)

    @property
    def brindis(self):
        """Primer plano de Chais (y Crackpi) tomándose el Hey Fit dorado."""
        return self.estado == "decide" and self.deci.paso == "atrapa" and self.deci.fase == "bien"

    @property
    def con_espada(self):
        return self.estado == "remate" or (self.estado == "decide" and self.deci.i >= 3)

    @property
    def empuna(self):
        """Los jugadores tienen los brazos en alto con la espada."""
        if self.estado == "decide":
            return self.deci.empunada
        return self.estado == "remate" and self.t < REVIENTA + ESTALLA

    @property
    def tope_camara(self):
        return 3680.0 if self.brindis else 3540.0

    def camara(self):
        return self.cam or VISTA_PELEA

    def _puesto(self, i):
        return (INICIO[0] + (i * 2 - 1) * 40, INICIO[1]) if self.play.coop else INICIO

    def _acercar_jugadores(self, dt):
        """Mientras la cámara mira la puerta, los jugadores bajan solos a la plaza."""
        play = self.play
        for i, q in enumerate(play.jugadores):
            tx, ty = self._puesto(i)
            if q.y < 3470 and not 1000 < q.x < 1600:
                tx, ty = (950 if q.x < 1300 else 1650), 3530
            d = math.hypot(tx - q.x, ty - q.y)
            q.update(dt, ((tx - q.x) / d, (ty - q.y) / d) if d > 12 and q.caido <= 0 else (0, 0), play.world)

    def _entrar_jugadores(self):
        play = self.play
        for i, q in enumerate(play.jugadores):
            x, y = self._puesto(i)
            if math.hypot(q.x - x, q.y - y) > 40:
                q.x, q.y = play.world.nearest_free(x, y, q.radius)
                if i == 1:
                    play.toast(f"¡{q.nombre.title()} llegó corriendo!", 2.5, (130, 200, 255), nivel="personal")
            q.facing = q.mira = (0.0, -1.0)
            q.riding = None
        if play.manchas.following:
            play.manchas.x, play.manchas.y = play.world.nearest_free(INICIO[0] - 70, INICIO[1], 12)

    def _nuevo_tigre(self, escala):
        play = self.play
        x, y = play.world.nearest_free(*PUERTA, 40)
        t = Monster(x, y, 6, tiger=True)
        t.max_hp = t.hp = self._vida()
        t.mira, t.caza, t.warned, t.dividido = (0.0, 1.0), True, True, True
        t.stun, t.barra, t.escala = 1e9, False, escala
        self.tigre = t
        return t

    def _vida(self):
        return S.TIGER_HP * S.FINAL_VIDA * (S.COOP_FINAL_VIDA if self.play.coop else S.SOLO_FINAL_VIDA)

    def _bloqueo(self, dt):
        self._mirar(VISTA_PUERTA, dt, 2.0)
        for m in self.muralla:
            m.anim_t += dt
        for i, linea in enumerate(TITULARES):
            if self._en(0.4 + i * 0.45):
                self.muralla[(i * 3 + 1) % len(self.muralla)].say(linea, "monstruo", 1.8)
        if self._en(2.2):
            self.subtitulo = f"{self.play.player.nombre.title()}: «¿Y ahora cómo entro...?»"
        self._acercar_jugadores(dt)
        if self.t >= DUR["bloqueo"]:
            self._cambiar("cae")
            self.subtitulo = "¿Qué es esa sombra...?"

    def _cae(self, dt):
        play = self.play
        self._mirar(VISTA_PUERTA, dt, 2.0)
        self._acercar_jugadores(dt)
        for m in self.muralla:
            m.anim_t += dt
        if self._en(0.7):
            for m in self.muralla[::2]:
                m.say("¿?", "monstruo", 0.9)
        if self._en(1.6):
            self._impacto()
        if self._en(2.9):
            t = self.tigre
            t.say("¡¡GRRRAAAH!!", "tigre", 1.5)
            play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": True})
            play.audio.play("tiger")
            play.shake = max(play.shake, 0.6)
            self.cartel = ["EL TIGRE", "Hecho de tres audios sin fuente", 0.0]
        if self.t >= DUR["cae"]:
            self._cambiar("cerco")
            self.quiebre = Quiebre(self._en_pantalla(self.tigre), RAJA)
            play.audio.play("raja")
            self.subtitulo = None

    def _impacto(self):
        """El Tigre cae sobre la muralla: los monstruos se deshacen en audios que lo agrandan."""
        play = self.play
        t = self._nuevo_tigre(0.85)
        for i, m in enumerate(self.muralla):
            self.fragmentos.append({"x": m.x, "y": m.y, "t": -0.15 - i * 0.07})
        self.muralla = []
        play.monsters = [t]
        for k in range(3):
            play.effects.append({"type": "polvo", "x": t.x + (k - 1) * 60, "y": t.y + 20, "t": 0.0})
        play.shake, self.flash = 0.9, 0.25
        play.audio.play("gong")
        play.audio.play("tiger")
        self.subtitulo = "¡El Tigre se los traga! Cada audio lo hace más grande."

    def _cerco(self, dt):
        play = self.play
        if self._en(RAJA):                        # se rompe la realidad: detrás está la arena
            if self.quiebre:
                self.quiebre.romper()
            self._a_arena()
            self.subtitulo = "¡La realidad se rompe! Un cerco de audios encierra la plaza."
            play.audio.play("vidrio")
            play.audio.play("wave")
            play.shake = max(play.shake, 0.4)
        if self.en_arena:
            self.cerco = suave((self.t - RAJA - 0.45) / 1.2)
            self._mirar(VISTA_PELEA, dt, 1.8)
        if self.t >= DUR["cerco"]:
            self._a_pelea()

    def _foto_tribuna(self):
        """Quiénes miran desde afuera al empezar la fase: si pierdes, vuelven a su sitio."""
        self.tribuna = list(self.arena.gente) if self.arena else None

    def _a_pelea(self):
        play, t = self.play, self.tigre
        self._foto_tribuna()
        self.cerco, self.fase, self.subtitulo = 1.0, 1, None
        t.stun, t.piso = 0.6, t.max_hp * 2 / 3
        for q in play.jugadores:
            q.ammo = max(q.ammo, S.PLAYER_MAX_AMMO)
        self._cambiar("pelea")

    # ------------------------------------------------------------------ pelea
    def _pelea(self, dt):
        play, t = self.play, self.tigre
        self._mirar(self._foco() if self.en_arena else VISTA_PELEA, dt, 2.5)
        self._contener()
        self._reponer(dt)
        if self.fase == 2 and any(m.mediano for m in play.monsters):      # del público saltan al ring
            self.publico_t -= dt
            if self.publico_t <= 0 and self.subidos < (5 if play.coop else 3):
                self.subidos += self._subir_publico(2 if self.subidos == 0 else 1)
                self.publico_t = 8.0
        if t not in play.monsters:
            return
        if self.fase == 3 and not t.rendido:            # enfurecido: ataca más seguido
            for k in t.cds:
                t.cds[k] = max(0.0, t.cds[k] - dt * 0.7)
            t.pausa = max(0.0, t.pausa - dt * 0.7)
        if t.rendido:
            self._de_rodillas()

    def _reponer(self, dt):
        """Desde afuera, los estudiantes tiran paquetes de planchas al cerco: nadie se queda sin balas."""
        play = self.play
        self.reponer_t -= dt
        sueltos = sum(1 for k in play.pickups if k.kind == "planchas" and not k.respawn and k.active
                      and en_cerco(k.x, k.y)) + sum(1 for v in self.vuelos if v.get("suelta"))
        if self.reponer_t > 0 or sueltos >= 2 or all(q.ammo >= 10 for q in play.jugadores):
            return
        self.reponer_t = S.FINAL_REPONER
        a = play.rnd.uniform(0, math.tau)
        rx, ry = radios()
        x, y = play.world.nearest_free(CENTRO[0] + math.cos(a) * rx * 0.55, CENTRO[1] + math.sin(a) * ry * 0.55, 14)
        b = play.rnd.uniform(0, math.tau)
        x0, y0 = CENTRO[0] + math.cos(b) * (rx + 70), CENTRO[1] + math.sin(b) * (ry + 70)
        self.vuelos.append({"img": play.sprites.plancha_pack, "x0": x0, "y0": y0, "a": SimpleNamespace(x=x, y=y),
                            "t": 0.0, "dur": 0.8, "alto": 18, "suelta": (x, y)})
        if not self.avisado:
            self.avisado = True
            play.toast("¡Desde afuera te tiran planchas! Recógelas.", 3, (200, 230, 255))

    def _rendido(self, dt):
        play, t = self.play, self.tigre
        self._mirar(self._foco() if self.en_arena else VISTA_PELEA, dt, 2.5)
        self._contener()
        t.stun = 1e9
        self.rodillas -= dt
        t.temblor = max(0.0, 1 - self.rodillas / 2.2)
        if self.rodillas < 2.2 and not self.aviso_rodillas:
            self.aviso_rodillas = True
            t.say("¡GRRR...!", "tigre", 1.4)
            play.toast(f"¡Se está levantando! ¡Rápido, {self.siguiente}!", 2.2, (255, 150, 100))
        if self.rodillas <= 0:
            self._levantarse()

    def _levantarse(self):
        """No le clavaste la fuente a tiempo: se para rugiendo y recupera la vida de esta fase."""
        play, t = self.play, self.tigre
        t.rendido, t.stun, t.temblor, t.pausa = False, 0.0, 0.0, 0.6
        t.hp = t.max_hp if self.fase == 1 else t.max_hp / 3
        if self.fase == 1:
            t.piso = t.max_hp * 2 / 3
        elif self.fase == 2:                          # los tres se vuelven a separar, con toda su vida
            t.piso, t.dividido, t.dividir = None, False, True
        else:
            t.piso = 1.0
        t.say("¡GRRRAAAH!", "tigre", 1.4)
        play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": False, "k": self.dano()})
        play.effects.append({"type": "polvo", "x": t.x, "y": t.y, "t": 0.0})
        play.audio.play("tiger")
        play.shake = max(play.shake, 0.6)
        self._cambiar("pelea")
        play.toast("¡Se levantó y recuperó su vida! Rómpele la guardia otra vez.", 3.5, (255, 150, 100))

    def _de_rodillas(self):
        play, t = self.play, self.tigre
        t.stun, t.ataque, t.salto = 1e9, None, None
        t._rodilla_t, t.temblor = 0.0, 0.0
        self.rodillas = self.rodillas_max = S.FINAL_RODILLAS
        self.aviso_rodillas = False
        self._cambiar("rendido")
        self.lento = 0.7
        if self.arena:
            self.arena.alentar(3.0)
            self.arena._grieta(t.x, t.y + 10, 5, 40)
        play.effects.append({"type": "polvo", "x": t.x, "y": t.y, "t": 0.0})
        play.audio.play("gong")
        play.shake = max(play.shake, 0.5)
        t.say("¡GRR... RR...!", "tigre", 1.4)
        for dx in (-140, 140):
            x, y = play.world.nearest_free(CENTRO[0] + dx, CENTRO[1] + 90, 14)
            play.pickups.append(Pickup("planchas", x, y, respawn=False))
        if any(q.hp < q.max_hp * 0.5 for q in play.jugadores):
            x, y = play.world.nearest_free(CENTRO[0], CENTRO[1] + 140, 14)
            play.pickups.append(Pickup("heyfit", x, y, respawn=False))
        play.toast("¡CAYÓ DE RODILLAS!", 2.5, (255, 230, 120))

    def _contener(self):
        """Nadie cruza el cerco; si el Tigre embiste contra él, se aturde como contra una pared."""
        play = self.play
        for q in play.jugadores:
            if not en_cerco(q.x, q.y, q.radius + 6):
                q.x, q.y = al_borde(q.x, q.y, q.radius + 6)
        for m in play.monsters:
            margen = (m.cuerpo[1] if m.tiger else m.radius) + 4
            if en_cerco(m.x, m.y, margen):
                continue
            m.x, m.y = al_borde(m.x, m.y, margen)
            a = m.ataque
            if m.tiger and a and a["tipo"] == "embestida" and a["fase"] == "carga":
                m.golpes.append(("choque", m.cabeza(0)))
                m.say("¡PUM!", "tigre", 1.0)
                m._fin(a, S.EMBESTIDA_CD)
                m.stun = S.EMBESTIDA_ATONTA
        mc = play.manchas
        if mc.following and not en_cerco(mc.x, mc.y, 20):
            mc.x, mc.y = al_borde(mc.x, mc.y, 20)
        for pl in play.planchas:
            if pl.alive and not en_cerco(pl.x, pl.y, 4):
                pl.alive = False

    def calla(self, m):
        """El Tigre no habla de rodillas ni mientras suena una fuente."""
        if self.activa and (m.mini or getattr(m, "del_publico", False)):     # en el ring pelean callados
            return True
        return self.activa and m.tiger and (m.rendido or self.estado == "fuente")

    def interaccion(self, p):
        if self.estado != "rendido" or p.caido > 0:
            return None
        t = self.tigre
        if t.contacto(p.x, p.y)[0] < t.alcance(p.radius) + 70:
            return (f"Reproducir {self.siguiente}: ¡comunicado oficial!", "fuente_final")
        return None

    def reproducir(self, p):
        """La fuente se vuelve una espada de luz: salta, se la clava al Tigre y vuelve de una voltereta."""
        if self.estado != "rendido":
            return
        play, n, t = self.play, self.siguiente, self.tigre
        dx, dy = t.x - p.x, t.y - p.y
        d = math.hypot(dx, dy) or 1.0
        ux, uy = dx / d, dy / d
        lejos = t.alcance(p.radius)
        x2, y2 = play.world.nearest_free(t.x - ux * (lejos + 100), t.y - uy * (lejos + 100), p.radius)
        if not en_cerco(x2, y2, p.radius + 8):
            x2, y2 = al_borde(x2, y2, p.radius + 8)
        self.estocada = {"p": p, "n": n, "x0": p.x, "y0": p.y, "x1": t.x - ux * (lejos - 6), "y1": t.y - uy * (lejos - 6),
                         "x2": x2, "y2": y2, "lado": 1 if ux >= 0 else -1, "rastro": []}
        p.mira = p.facing = (ux, uy)
        for q in play.jugadores:                         # la verdad da aire: cada fuente cura un poco
            q.hp = min(q.max_hp, q.hp + q.max_hp * 0.25)
        if self.arena:
            self.arena.alentar(2.5)
        play.audio.play("source")
        self._cambiar("fuente")

    def _fuente(self, dt):
        play, t = self.play, self.tigre
        self._mirar(self._foco() if self.en_arena else VISTA_PELEA, dt, 3.0)
        if self.estocada:
            self._animar_estocada()
        if self._en(IMPACTO):                      # se la clava: casi se congela todo
            n = self.siguiente
            self.usadas.append(n)
            self.tajo = {"x": t.x, "y": t.y, "z": t.height * t.escala * 0.45, "col": SOURCE_COLORS[n], "t": 0.0}
            self.flash, self.congela, play.shake = 0.06, 0.12, 0.55
            t.flash, t._golpe = 0.12, 0.3
            t.escala = max(0.7, t.escala - 0.1)
            self.burbujas.append({"x": t.x, "y": t.y, "t": 0.0, "n": len(self.usadas), "roto": True})
            play.effects.append({"type": "polvo", "x": t.x, "y": t.y, "t": 0.0})
            play.float_text(t.x, t.y, t.height + 40, "¡-1 AUDIO!", (140, 230, 255))
            play.audio.play("estocada")
            play.audio.play("cure")
            if self.arena:
                self.arena._grieta(t.x, t.y + 16, 4, 34)
        if self._en(RETIRO + 0.1) and self.estocada:
            self.estocada["p"].say(f"¡{self.estocada['n']}: comunicado oficial!", "curado", 1.6)
        if self.t < DUR["fuente"]:
            return
        n = len(self.usadas)
        if n == 1:                                     # fase 2: se parte en tres medianos
            t.rendido, t.piso, t.stun = False, None, 0.0
            t.hp, t.dividido, t.dividir = t.max_hp / 3, False, True
            self.fase = 2
            self.publico_t, self.subidos = 2.5, 0
            self._foto_tribuna()
            self._achicar()
            self._cambiar("pelea")
        elif n == 2:                                   # fase 3: enfurecido, se sube al Rectorado
            t.rendido, t.piso, t.furia, t.stun = False, 1.0, True, 0.0
            self.fase = 3
            self._foto_tribuna()
            self._achicar()
            self._al_techo()
        elif self.verdadero:
            self._cambiar("viral")
        elif self.incompleta:
            self.subtitulo = "¿Se levanta otra vez...?"
            self._cambiar("levanta")
        else:
            self._a_escapa(False)

    def _animar_estocada(self):
        """Se agacha, salta con la espada de luz en alto, la clava y vuelve hacia atrás de una voltereta."""
        e, tt = self.estocada, self.t
        p = e["p"]
        if tt < AGACHA:
            k = tt / AGACHA
            p.x, p.y = e["x0"], e["y0"]
            p.pose = {"z": 0.0, "sx": 1 + 0.1 * k, "sy": 1 - 0.16 * k}
        elif tt < IMPACTO:
            k = (tt - AGACHA) / (IMPACTO - AGACHA)
            s = suave(k)
            p.x, p.y = e["x0"] + (e["x1"] - e["x0"]) * s, e["y0"] + (e["y1"] - e["y0"]) * s
            p.pose = {"z": 34 * k + 150 * math.sin(math.pi * k), "sx": 0.92, "sy": 1.1,
                      "ang": -8 * e["lado"] * math.sin(math.pi * k)}
        elif tt < SACA:
            k = (tt - IMPACTO) / (SACA - IMPACTO)
            p.x, p.y = e["x1"], e["y1"]
            p.pose = {"z": 34 - 6 * k, "sx": 1.0, "sy": 1.0}
        elif tt < RETIRO:
            k = (tt - SACA) / (RETIRO - SACA)
            s = suave(k)
            p.x, p.y = e["x1"] + (e["x2"] - e["x1"]) * s, e["y1"] + (e["y2"] - e["y1"]) * s
            p.pose = {"z": 28 * (1 - k) + 110 * math.sin(math.pi * k), "ang": 360 * s * e["lado"]}
        elif tt < RETIRO + 0.14:
            k = (tt - RETIRO) / 0.14
            p.x, p.y = e["x2"], e["y2"]
            p.pose = {"z": 0.0, "sx": 1 + 0.12 * (1 - k), "sy": 1 - 0.16 * (1 - k)}
        else:
            p.pose = None
        if p.pose and p.pose.get("z", 0) > 4:
            e["rastro"] = (e["rastro"] + [(p.x, p.y, p.pose["z"])])[-9:]
        elif e["rastro"]:
            e["rastro"] = e["rastro"][1:]

    def _achicar(self):
        play = self.play
        play.toast("¡El cerco se cierra!", 2.2, (160, 255, 200), nivel="personal")
        play.audio.play("wave")
        play.audio.play("derrumbe")
        play.shake = max(play.shake, 0.35)

    # ------------------------------------------------------------------ fase final: el Tigre en el techo
    def _techo_pos(self):
        b = self.arena.edificio if self.arena else None
        return (CENTRO[0], (b.y1 - 6) if b else 3404.0, (b.h + 45) if b else 160.0)

    def _al_techo(self):
        """Se sube al techo del Rectorado y manda minitigres; el público que queda salta al ring."""
        play, t = self.play, self.tigre
        if t in play.monsters:
            play.monsters.remove(t)
        t.ataque = t.salto = None
        t.stun, t.temblor = 0.0, 0.0
        self.en_techo, self.bajando = False, None
        self.minis = S.FINAL_MINIS + (1 if play.coop else 0)
        self.techo_t, self.burla_t = 1.6, 2.5
        tx, ty, tz = self._techo_pos()
        t.say("¡¡AUDIO DE 8 MINUTOS!!", "tigre", 1.6)
        self._saltar(t, (t.x, t.y, 0.0), (tx, ty, tz), 0.9, 160, self._en_el_techo)
        play.audio.play("tiger")
        play.toast("¡EL TIGRE SE ENFURECIÓ! Se subió al Rectorado y manda refuerzos.", 3.5, (255, 120, 90))
        self._cambiar("techo")

    def _en_el_techo(self):
        play = self.play
        self.en_techo = True
        play.shake = max(play.shake, 0.5)
        play.audio.play("gong")
        self.tigre.x, self.tigre.y = self._techo_pos()[:2]
        self._subir_publico(7 if play.coop else 5, espera=0.5)

    def _techo(self, dt):
        play, t = self.play, self.tigre
        self._mirar(self._foco_techo(), dt, 2.2)
        self._contener()
        self._reponer(dt)
        if not self.en_techo or self.bajando:
            return
        self.techo_t -= dt
        if self.minis > 0 and self.techo_t <= 0:
            self.minis -= 1
            self.techo_t = 1.3
            self._tirar_mini()
        self.burla_t -= dt
        if self.burla_t <= 0:
            self.burla_t = 3.2
            t.say(play.rnd.choice(("¡MÁS AUDIOS!", "¡REENVÍENLO!", "¡JA! ¡SUBAN!", "¡YA ES OFICIAL!")), "tigre", 1.3)
        quedan = [m for m in play.monsters if m.mini or getattr(m, "del_publico", False)]
        if self.minis <= 0 and not quedan and not any(s.get("ring") for s in self.saltos):
            self._bajar()

    def _foco_techo(self):
        play = self.play
        qs = [q for q in play.jugadores if q.caido <= 0] or play.jugadores
        px = sum(q.x for q in qs) / len(qs)
        return VISTA_PELEA[0] + max(-60.0, min(60.0, (px - CENTRO[0]) * 0.5)), VISTA_PELEA[1] - 120

    def _tirar_mini(self):
        play, t = self.play, self.tigre
        rx, ry = radios()
        a = play.rnd.uniform(0.15, math.pi - 0.15)
        x, y = play.world.nearest_free(CENTRO[0] + math.cos(a) * rx * 0.55, CENTRO[1] + math.sin(a) * ry * 0.4, 30)
        t.say(play.rnd.choice(("¡VAN!", "¡TOMA!", "¡UNO MÁS!")), "tigre", 0.9)
        tx, ty, tz = self._techo_pos()
        self._saltar(None, (tx, ty, tz), (x, y, 0.0), 0.75, 120, lambda: self._aterriza_mini(x, y), ring=True,
                     img=("tiger", 70))
        play.audio.play("shoot")

    def _aterriza_mini(self, x, y):
        play = self.play
        m = Monster(x, y, 2, tiger=True)
        m.mini, m.dividido, m.escala = True, True, 0.72
        m.max_hp = m.hp = S.TIGER_HP * S.MINI_VIDA * (1.3 if play.coop else 1.0)
        m.caza = m.warned = True
        m.stun, m.pausa, m.furia = 0.4, 0.5, True
        m.mira = (0.0, 1.0)
        play.monsters.append(m)
        play.effects.append({"type": "polvo", "x": x, "y": y, "t": 0.0})
        play.sonar("tiger", x, y)
        play.shake = max(play.shake, 0.25)

    def _bajar(self):
        """Ya no le quedan refuerzos: baja de un salto al centro y la onda empuja a todos."""
        play, t = self.play, self.tigre
        x, y = play.world.nearest_free(CENTRO[0], CENTRO[1] - 30, 46)
        self.bajando = (x, y)
        t.say("¡¡SUFICIENTE!!", "tigre", 1.4)
        tx, ty, tz = self._techo_pos()
        self._saltar(t, (tx, ty, tz), (x, y, 0.0), 1.1, 150, self._aterriza_tigre)
        self.en_techo = False

    def _aterriza_tigre(self):
        play, t = self.play, self.tigre
        t.x, t.y = self.bajando
        self.bajando = None
        t.stun, t.pausa = 0.5, 0.8
        play.monsters.append(t)
        play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": False, "k": self.dano()})
        for k in range(3):
            play.effects.append({"type": "polvo", "x": t.x + (k - 1) * 60, "y": t.y + 20, "t": 0.0})
        if self.arena:
            self.arena._grieta(t.x, t.y + 16, 6, 50)
            self.arena.alentar(1.0)
        play.audio.play("gong")
        play.audio.play("derrumbe")
        play.shake, self.flash = 0.9, 0.08
        self._cambiar("pelea")
        play.toast("¡Bajó! Rómpele la guardia por última vez.", 3, (255, 120, 90))

    # ------------------------------------------------------------------ saltos (del techo, del público)
    def _saltar(self, e, p0, p1, dur, arco, al_caer, ring=False, img=None, espera=0.0):
        self.saltos.append({"e": e, "p0": p0, "p1": p1, "t": -espera, "dur": dur, "arco": arco, "al_caer": al_caer,
                            "ring": ring, "img": img})

    def _subir_publico(self, n, espera=0.0):
        """Monstruos de la tribuna saltan el cerco y entran a pelear."""
        if not self.arena:
            return 0
        play = self.play
        gs = self.arena.sacar_monstruos(n)
        for i, g in enumerate(gs):
            x, y = play.world.nearest_free(*al_borde(g.x, g.y, 70), 20)
            self._saltar(None, (g.x, g.y, 0.0), (x, y, 0.0), 0.7, 90, lambda x=x, y=y: self._aterriza_publico(x, y),
                         ring=True, img=("monster", 52), espera=espera + i * 0.35)
            g.say(play.rnd.choice(("¡Voy!", "¡Ya es oficial!", "¡A él!")), "monstruo", 1.0)
        if gs:
            play.audio.play("monster")
        return len(gs)

    def _aterriza_publico(self, x, y):
        play = self.play
        m = Monster(x, y, 2)
        m.del_publico, m.caza, m.warned, m.stun = True, True, True, 0.3
        play.monsters.append(m)
        play.effects.append({"type": "polvo", "x": x, "y": y, "t": 0.0})

    def al_derrotar(self, m):
        """Durante la batalla nadie suelta estudiantes. Si caen los tres medianos, se juntan de rodillas."""
        play = self.play
        if m.mini or getattr(m, "del_publico", False):
            play.effects.append({"type": "polvo", "x": m.x, "y": m.y, "t": 0.0})
            return True
        if m.mediano and m.grupo:
            vivos = [x for x in m.grupo["tigres"] if x.alive]
            if vivos:
                play.toast(f"¡Cayó uno! Queda{'n' if len(vivos) > 1 else ''} {len(vivos)}.", 2.5, (255, 230, 120))
            elif self.tigre not in play.monsters:
                self._juntar(m)
        return True

    def _juntar(self, m):
        play, viejo = self.play, self.tigre
        t = Monster(*play.world.nearest_free(m.x, m.y, 40), 6, tiger=True)
        t.max_hp, t.hp = viejo.max_hp, viejo.max_hp / 3
        t.mira, t.caza, t.warned, t.dividido = (0.0, 1.0), True, True, True
        t.barra, t.escala, t.piso, t.rendido = False, viejo.escala, t.hp, True
        self.tigre = t
        play.monsters.append(t)
        play.effects.append({"type": "polvo", "x": t.x, "y": t.y, "t": 0.0})
        play.audio.play("tiger")
        play.shake = 0.6
        play.toast("¡Los tres se volvieron a juntar... y quedó de rodillas!", 3.5, (255, 230, 120))

    # ------------------------------------------------------------------ derrota y reintento
    def caer(self):
        """Te venció: cámara lenta, quedas tendido y el Tigre se ríe. Quedan FINAL_INTENTOS en total."""
        play = self.play
        self.derrotas += 1
        self._cambiar("caido")
        self.subtitulo = None
        if self.tigre is not None:
            self.tigre.vuelo, self.tigre.aplasta, self.tigre.parpadeo = 0.0, 0.0, False
        self.lento = 1.0
        for q in play.jugadores:
            q.pose = None
            q.caido = max(q.caido, 1e6)
        t = self.tigre
        if self.en_techo or (t is not None and t in play.monsters):
            self.riendo = t
        else:
            self.riendo = next((m for m in play.monsters if m.tiger), t)
        self.risa_t, self.rio = RISA0, False
        if self.arena:
            self.arena.burla()
        play.audio.play("lose")
        play.app.musica.parar(600)

    def _caido(self, dt):
        play, t = self.play, self.riendo
        if self.en_arena and t is not None:
            self._mirar(self._sobre(t), dt, 1.6)
        self.risa_t -= dt
        if self.risa_t <= 0 and not self.rio and t is not None:
            self.rio = True
            t.say("¡GUA, JA, JA, JA, JAAA!", "tigre", RISA)
            play.audio.play("carcajada")
        if self.arena and self.t_ant < RISA0 + RISA <= self.t:      # terminó la risa: la tribuna se calla
            for g in self.arena.gente:
                g.speech = None
        if self.intentos == 0 and self.t >= RISA0 + RISA + 0.4:
            self.rendirse()                            # sin intentos: directo al final

    def carcajada(self):
        """0..1 mientras dura la carcajada (None si no se está riendo)."""
        if self.estado != "caido" or not self.rio:
            return None
        k = (self.t - RISA0) / RISA
        return k if 0 <= k < 1 else None

    def _risa_escala(self, sx, sy):
        """Se sacude con cada «JA» (cada vez más rápido) y al final echa la cabeza atrás con el «JAAA»."""
        k = self.carcajada()
        if k > 0.78:
            e = math.sin(math.pi * min(1.0, (k - 0.78) / 0.22))
            return sx * (1 - 0.06 * e), sy * (1 + 0.12 * e)
        r = abs(math.sin((self.t - RISA0) * (11 + 8 * k)))
        a = 0.5 + 0.5 * math.sin(math.pi * min(1.0, k / 0.78))
        return sx * (1 + 0.07 * r * a), sy * (1 - 0.1 * r * a + 0.03)

    def _sobre(self, e):
        if self.en_techo and e is self.tigre:
            return VISTA_PELEA[0], VISTA_PELEA[1] - 70
        return e.x, min(3560.0, e.y + 40)

    def _grabar(self, dt):
        """Graba lo último de la pelea para rebobinarlo si pierdes."""
        self.grabar_t -= dt
        if self.grabar_t > 0:
            return
        self.grabar_t = GRABA
        play = self.play
        self.cinta.append([(e, e.x, e.y) for e in play.jugadores + play.monsters])
        if len(self.cinta) > int(3.0 / GRABA):
            self.cinta.pop(0)

    def _rebobinar(self):
        play = self.play
        self._cambiar("rebobina")
        self.cinta_n = len(self.cinta)
        for q in play.jugadores:
            q.caido = 0.0
        if self.riendo is not None:
            self.riendo.say("¡AJ, AJ, AJ!", "tigre", 1.2)
        play.audio.play("rebobinar")
        play.audio.play("risa_rev")

    def _rebobina(self, dt):
        if self.cinta:
            i = int(self.cinta_n * (1 - min(1.0, self.t / REBOBINA)))
            for e, x, y in self.cinta[min(i, len(self.cinta) - 1)]:
                e.x, e.y = x, y
        if self.t >= REBOBINA:
            self.reintentar()
            self.flash = 0.3

    def reintentar(self):
        """Se repite la fase en la que caíste (las fuentes ya clavadas se quedan)."""
        play = self.play
        if self.en_decide:
            self._reintentar_decide()
            return
        play.planchas = []
        play.effects = [e for e in play.effects if e["type"] == "text"]
        play.pickups = [k for k in play.pickups if k.respawn or not en_cerco(k.x, k.y, -20)]
        self.vuelos, self.burbujas, self.fragmentos, self.saltos, self.cinta = [], [], [], [], []
        self.en_techo, self.bajando, self.riendo = False, None, None
        if self.arena and self.tribuna is not None:      # los que saltaron al ring vuelven a la tribuna
            self.arena.gente = list(self.tribuna)
            for g in self.arena.gente:
                g.speech = None
        fase = max(1, self.fase)
        self.usadas = list(FUENTES[:fase - 1])
        t = self._nuevo_tigre(max(0.8, 1.17 - 0.1 * (fase - 1)))
        play.monsters = [t]
        for i, q in enumerate(play.jugadores):
            q.hp, q.caido, q.invul, q.dorado = q.max_hp, 0.0, 1.5, 0.0
            q.x, q.y = play.world.nearest_free(*self._puesto(i), q.radius)
            q.facing = q.mira = (0.0, -1.0)
            q.ammo = max(q.ammo, S.PLAYER_MAX_AMMO)
            q.wave_charges += 1                          # cada reintento: una carga de VERDAD más
        if fase == 1:
            self._a_pelea()
            t.stun = 1.2
        elif fase == 2:
            t.hp, t.piso, t.dividido, t.dividir, t.stun = t.max_hp / 3, None, False, True, 0.0
            self.fase = 2
            self.publico_t, self.subidos = 2.5, 0
            self._cambiar("pelea")
        else:
            t.hp, t.piso, t.furia = t.max_hp / 3, 1.0, True
            self.fase = 3
            self._al_techo()
        play.toast(f"Intento {self.derrotas + 1} de {S.FINAL_INTENTOS}: vuelve a empezar esta fase. +1 VERDAD", 3,
                   (255, 200, 120))
        play.app.musica.poner("tigre", forzar=True)

    def rendirse(self):
        """Sin intentos (o te rendiste): el rumor gana y el rector cierra la UNI."""
        play = self.play
        self._salir_arena()
        self._fin()
        self.cerco, self.riendo = 0.0, None
        play.monsters = []
        for q in play.jugadores:
            q.caido, q.pose = 0.0, None
        play.stats.update(tigre=True, al_tigre=list(self.usadas), intentos=self.derrotas)
        play.perder("tigre", directo=True)

    # ------------------------------------------------------------------ desenlace
    def _a_escapa(self, herido):
        """El Tigre se va de la UNI sin morir: ahuyentado (final normal) o malherido (secreto)."""
        t = self.tigre
        self.herido, self.en_decide = herido, False
        self.desde_escapa = [(q.x, q.y) for q in self.play.jugadores]
        self.x_tigre = (t.x, t.y)
        t.rendido, t.stun, t.vuelo, t.aplasta, t.parpadeo, t.speech = False, 1e9, 0.0, 0.0, False, None
        self.subtitulo = None if herido else "Con las 3 fuentes en la mano, el Tigre ya no se atreve."
        self._cambiar("escapa")

    def _escapa(self, dt):
        play, t, herido = self.play, self.tigre, self.herido
        self._mirar((CENTRO[0] + max(-120.0, min(120.0, t.x - CENTRO[0])) * 0.5, VISTA_CINE[1]), dt, 2.0)
        self._caminar_aliados(dt)
        k = suave(self.t / 0.5)
        for i, q in enumerate(play.jugadores):
            if herido:                                 # saltan hacia atrás tras el golpe
                q.x, q.y = mezcla(self.desde_escapa[i], self.deci.puesto(i), k)
                q.pose = {"z": math.sin(math.pi * k) * 60} if k < 1 else None
                q.andando = False
            dx, dy = min(t.x, 1700) - q.x, t.y - q.y
            d = math.hypot(dx, dy) or 1.0
            q.mira = q.facing = (dx / d, dy / d)
        if t not in play.monsters:
            if self.t >= DUR["escapa"]:
                self._terminar()
            return
        saltos = SALTOS_HERIDO if herido else SALTOS_HUYE
        if self.t < saltos[0][0]:                      # retrocede
            t.x, t.y = mezcla(self.x_tigre, HOGAR, suave(self.t / 0.6))
            t.aplasta = 0.4 + 0.3 * math.sin(self.t * (26 if herido else 14))
            if herido:
                t.flash = 0.12 if int(self.t * 9) % 2 else 0.0
                t.temblor = 0.7
        if herido:
            t.glitch = 0.5 if int(self.t * 6) % 3 == 0 else 0.15
            if self.t > 1.8 and int(self.t * 5) != int(self.t_ant * 5):        # se le van cayendo audios
                self.burbujas.append({"x": t.x + random.uniform(-40, 40), "y": t.y, "t": 0.0, "n": 0, "roto": True,
                                      "cae": t.vuelo + 70})
        if self._en(0.35):
            t.say("¡AAARGH...! ¡ESTO NO SE QUEDA ASÍ!" if herido else "¿¡FUENTES OFICIALES!?", "tigre", 1.2)
            play.audio.play("tiger")
            t.escala = max(0.75, t.escala - (0.25 if herido else 0.05))
        if not herido:
            if self._en(0.1) or self._en(0.7) or self._en(1.3):
                for q in play.jugadores:
                    play.effects.append({"type": "wave", "x": q.x, "y": q.y, "t": 0.0})
                play.audio.play("wave")
            if self._en(1.6):
                t.say("Mejor me voy... por ahora.", "tigre", 1.0)
        origen = HOGAR
        for t0, dur, destino, alto in saltos:
            if self.t >= t0:
                k = min(1.0, (self.t - t0) / dur)
                t.x, t.y = mezcla(origen, destino, k)
                t.vuelo = math.sin(math.pi * k) * alto
                t.mira, t.aplasta, t.temblor = (1.0, 0.0), 0.0, 0.0
            if self._en(t0 + dur) and destino[0] < 1700:
                play.shake = max(play.shake, 0.4)
                play.audio.play("monster")
                play.effects.append({"type": "polvo", "x": destino[0], "y": destino[1], "t": 0.0})
            origen = destino
        if self.t > saltos[-1][0]:
            self.cerco = 1 - suave((self.t - saltos[-1][0]) / 1.2)
        if self.t >= saltos[-1][0] + saltos[-1][1]:     # se perdió de vista
            play.monsters.remove(t)
            if self.arena:
                self.arena.victoria = True
            self._liberar_publico()
            self.cartel = ["¡ESCAPÓ!", "Malherido y lejos de la UNI", 0.0] if herido else \
                ["¡HUYÓ!", "La UNI está a salvo... por ahora", 0.0]
            self.subtitulo = ("La verdad quedó incompleta: el rumor sigue vivo." if herido else
                              "El Tigre se retiró, pero los audios siguen por ahí.")
            play.audio.play("win")

    def _levanta(self, dt):
        """Final secreto: tras las 3 fuentes el Tigre se vuelve a parar, y llega Willy."""
        play, t = self.play, self.tigre
        self._mirar(VISTA_CINE, dt, 2.0)
        t.x, t.y = mezcla((t.x, t.y), HOGAR, min(1.0, dt * 3))
        if self.t < 0.9:
            t.temblor = 0.8
        if self._en(0.9):
            t.rendido, t.temblor, t.escala = False, 0.0, 1.2
            t.say("¡TODAVÍA NO!", "tigre", 1.1)
            self.subtitulo = "¡El Tigre se vuelve a levantar! Tres fuentes no bastaron."
            play.shake, self.flash = 0.8, 0.2
            play.audio.play("tiger")
        if self.t > 1.2:
            self._a_sus_puestos(dt)
        if self._en(1.6):
            self._crear_aliados(adentro=False)
            self.huecos = (math.pi,)
            play.audio.play("gong")
        if self.t > 1.6:
            self._caminar_aliados(dt)
        if self._en(2.4):
            self._aliado("willy").say("¡Del grupo te mandan esto!", "curado", 1.4)
        if self.t >= DUR["levanta"]:
            self._a_decide()

    def _a_sus_puestos(self, dt):
        play = self.play
        for i, q in enumerate(play.jugadores):
            tx, ty = self.deci.puesto(i)
            d = math.hypot(tx - q.x, ty - q.y)
            q.update(dt, ((tx - q.x) / d, (ty - q.y) / d) if d > 8 else (0, 0), play.world)
            if d <= 8:
                q.mira = q.facing = (0.0, -1.0)

    def _agonia(self, s0, oro):
        """Desde s0: el Tigre tiembla, se le abren grietas de luz, le salen los 3 audios (que reciben el sello
        DESMENTIDO) y estalla."""
        play, t = self.play, self.tigre
        s, s_ant = self.t - s0, self.t_ant - s0
        vivo = t in play.monsters
        if s < 0 or not vivo:
            return
        self.grieta = (s0, oro)
        if s > ESTALLA - 0.45:                          # se hincha antes de reventar
            t.escala += (s - max(s_ant, ESTALLA - 0.45)) * 1.3
        if s > 0.5 and int(s * 8) != int(s_ant * 8):     # estallidos por todo el cuerpo
            self.estallidos.append({"dx": random.uniform(-0.4, 0.4), "dy": random.uniform(-0.4, 0.4), "t": 0.0,
                                    "oro": oro})
            play.sonar("hit", t.x, t.y)
        t.temblor = min(1.0, 0.4 + s / ESTALLA)
        t.flash = 0.12 if int(s * 14) % 2 else 0.0
        for i, hito in enumerate(AGONIA):
            if s_ant < hito <= s:
                self.burbujas.append({"x": t.x, "y": t.y, "t": 0.0, "n": i + 1, "dx": (-140.0, 140.0, 0.0)[i],
                                      "roto": False})
                t.escala = max(0.5, t.escala - 0.16)
                t.glitch = 0.3 + 0.3 * i
                play.shake = max(play.shake, 0.3)
                play.sonar("seed", t.x, t.y)
        if s_ant < ESTALLA <= s:
            self.grieta = None
            self._explotar(t, oro)

    def _explotar(self, t, oro):
        play = self.play
        self._disolver(t, oro)
        if t in play.monsters:
            play.monsters.remove(t)
        self.flash, play.shake, self.lento = 0.24, 1.3, 0.8
        if self.arena:
            self.arena.victoria = True
        play.audio.play("gong")
        play.audio.play("cure")
        self.ondas = [{"x": t.x, "y": t.y, "t": -0.2 * i, "oro": oro} for i in range(3)]
        self.pilar = {"x": t.x, "y": t.y, "t": 0.0, "oro": oro}
        n = 110 if oro else 80
        for i in range(n):
            a = i / n * math.tau
            v = 120 + (i * 37) % 190
            self.confeti.append({"x": t.x, "y": t.y, "z": 60.0, "vx": math.cos(a) * v, "vy": math.sin(a) * v * 0.6,
                                 "vz": 220.0 + (i * 53) % 160, "r": i * 40, "t": 0.0, "oro": oro and i % 2 == 0})
        play.effects.append({"type": "polvo", "x": t.x, "y": t.y, "t": 0.0})

    def _disolver(self, t, oro):
        """El Tigre se deshace en píxeles que suben y se apagan (lo último que quedaba del rumor)."""
        img, r = getattr(t, "_img", None), getattr(t, "_rect", None)
        if img is None or r is None or r.w < 2 or r.h < 2:
            return
        img = pygame.transform.scale(img, r.size)
        rnd = random.Random(7)
        cx, cy = r.center
        w, h = img.get_size()
        paso = max(3, int(math.sqrt(w * h / 520)))
        for y in range(0, h, paso):
            for x in range(0, w, paso):
                c = img.get_at((x, y))
                if c.a < 120:
                    continue
                px, py = r.x + x, r.y + y
                dx, dy = px - cx, py - cy
                d = math.hypot(dx, dy) or 1.0
                v = rnd.uniform(60, 220)
                col = (255, 214, 90) if oro and rnd.random() < 0.4 else (c.r, c.g, c.b)
                self.pixeles.append([px, py, dx / d * v, dy / d * v * 0.6 - rnd.uniform(80, 220), col,
                                     rnd.uniform(0.9, 1.6), paso + 1, rnd.uniform(0, 0.25)])

    def _festejo(self):
        """Papelitos sobre la gente mientras celebran."""
        for e in [a["e"] for a in self.aliados] + self.play.jugadores:
            if random.random() < 0.4:
                self.confeti.append({"x": e.x, "y": e.y, "z": 90.0, "vx": random.uniform(-60, 60),
                                     "vy": random.uniform(-30, 30), "vz": random.uniform(80, 220),
                                     "r": random.uniform(0, 360), "t": 0.0, "oro": True})

    def _liberar_publico(self):
        """Cae el rumor: los monstruos que miraban desde afuera vuelven a ser estudiantes."""
        play = self.play
        for m in self.publico:
            for k in range(min(2, m.members)):
                x, y = play.world.nearest_free(m.x + (k - 0.5) * 24, m.y, 10)
                s = Student(x, y, play.rnd.randrange(S.VARIANTES_ESTUDIANTE), play.rnd)
                s.cure()
                if k or play.rnd.random() < 0.5:
                    s.speech = None
                play.students.append(s)
            play.stats["monstruos"] += 1
        self.publico = []
        play.monsters = [m for m in play.monsters if m is self.tigre]
        play.audio.play("cure")

    def _terminar(self):
        """La arena se raja y se rompe: detrás está el mapa de siempre, frente a la puerta."""
        if self.en_arena:
            self._cambiar("vuelta")
            self.subtitulo = None
            self.quiebre = Quiebre((S.WIDTH / 2, S.HEIGHT / 2 - 40), RAJA * 0.8)
            self.play.audio.play("raja")
        else:
            self._volver()

    def _vuelta(self, dt):
        if self._en(RAJA * 0.8):
            if self.quiebre:
                self.quiebre.romper()
            self.play.audio.play("vidrio")
            self._salir_arena()
            self._volver(listo=False)
        if self.t >= RAJA * 0.8 + 0.9:
            self._fin()

    def _volver(self, listo=True):
        play = self.play
        self._salir_arena()
        if self.publico:
            self._liberar_publico()
        play.monsters = []
        self.muralla, self.fragmentos, self.vuelos, self.aliados = [], [], [], []
        for q in play.jugadores:
            q.dorado, q.pose, q.bebe = 0.0, None, None
        self.en_decide, self.oscuro, self.estallidos = False, 0.0, []
        self.cerco, self.cartel, self.subtitulo, self.rector = 0.0, None, None, None
        play.rumor.seed_t, play.rumor.megafono_listo = 1e9, True
        p = play.player
        cerca = sorted(play.students, key=lambda s: math.hypot(s.x - p.x, s.y - p.y))[:3]
        frase0, que = (("¡Se acabó el rumor!", "¡El rumor se deshizo!") if self.verdadero else
                       ("¡Huyó malherido!", "¡El Tigre escapó malherido!") if self.incompleta else
                       ("¡Se fue!", "¡El Tigre huyó!"))
        for s, frase in zip(cerca, (frase0, "¡Bien!", "¡Gracias!")):
            s.say(frase, "curado", 2.0)
        if listo:
            self._fin()
        quien = "Entren" if play.coop else "Entra"
        play.toast(f"{que} {quien} al Rectorado: el rector espera las 3 fuentes.", 4.5, (255, 240, 150))

    # ------------------------------------------------------------------ entrada al Rectorado
    def entrar_rectorado(self, quienes):
        """Al llegar a la puerta después de la pelea: caminan hasta ella, se abre y entran (una sola vez)."""
        play = self.play
        if self.entro or not quienes:
            return False
        if play.coop:                                   # en cooperativo entran los dos: el otro llega corriendo
            for q in play.jugadores:
                if q not in quienes:
                    quienes = quienes + [q]
                if math.hypot(q.x - GOAL[0], q.y - GOAL[1]) > 300 or q.caido > 0:
                    q.x, q.y = play.world.nearest_free(GOAL[0] + (60 if q is play.player2 else -60), GOAL[1] + 230, q.radius)
                q.caido, q.hp, q.riding = 0.0, max(q.hp, 1.0), None
        self.entro, self.quienes = True, quienes
        self._cambiar("entrada")
        self.puerta, self.negro, self.sub = 0.0, 0.0, "camino"
        self.cam = (play.cam.tx, play.cam.ty)
        if play.coop:
            play.cam = play.cam_total
        play.fp = play.big_map = False
        xs = (1300,) if len(quienes) == 1 else (1288, 1312)
        self.puestos = [(x, 3482.0) for x in xs]
        nombres = " y ".join(q.nombre.title() for q in quienes)
        if len(quienes) == 2:
            self.subtitulo = f"{nombres} entran juntos al Rectorado con las 3 fuentes."
        else:
            self.subtitulo = f"{nombres} entra al Rectorado con las 3 fuentes."
        return True

    def _entrada(self, dt):
        play = self.play
        self._mirar(VISTA_PUERTA, dt, 2.2)
        if self.sub == "camino":
            listos = True
            for q, (tx, ty) in zip(self.quienes, self.puestos):
                d = math.hypot(tx - q.x, ty - q.y)
                if d > 6:
                    listos = False
                    q.update(dt, ((tx - q.x) / d, (ty - q.y) / d), play.world)
                else:
                    q.update(dt, (0, 0), play.world)
                    q.mira = q.facing = (0.0, -1.0)
            if listos or self.t > 3.2:
                for q, (tx, ty) in zip(self.quienes, self.puestos):
                    q.x, q.y = tx, ty
                    q.mira = q.facing = (0.0, -1.0)
                self.sub, self.t_sub = "puerta", self.t
                play.audio.play("source")
        elif self.sub == "puerta":
            self.puerta = min(1.0, (self.t - self.t_sub) / 0.55)
            for q in self.quienes:
                q.update(dt, (0, 0), play.world)
                q.mira = q.facing = (0.0, -1.0)
            if self.t - self.t_sub > 0.8:
                self.sub, self.t_sub = "adentro", self.t
        elif self.sub == "adentro":
            for q in self.quienes:
                if q.y > 3430:
                    lento, q.lento = q.lento, 0.35
                    q.update(dt, (0.0, -1.0), _Libre)
                    q.lento = lento
                q.alfa = 255 * max(0.0, min(1.0, (q.y - 3436) / 22))
            if self.t - self.t_sub > 1.0:
                self.sub, self.t_sub = "negro", self.t
        else:
            self.negro = min(1.0, (self.t - self.t_sub) / 0.5)
            if self.negro >= 1.0:
                self._fin_entrada()

    def _fin_entrada(self):
        play = self.play
        self.estado, self.puerta, self.negro, self.subtitulo, self.barras = "fin", 0.0, 0.0, None, 0.0
        for q in play.jugadores:
            q.pose, q.alfa = None, 255
        play.entrar("rectorado")
        quien = "los atiende" if play.coop else "te atiende"
        play.toast(f"El rector {quien}: entréguenle las 3 fuentes." if play.coop else
                   f"El rector {quien}: entrégale las 3 fuentes. El reloj se detuvo.", 4, (255, 240, 150))

    # ------------------------------------------------------------------ final verdadero
    def _viral(self, dt):
        """El Tigre se traga todo el rumor (Tigre Supremo) y llega la gente a pelear contigo."""
        play, t = self.play, self.tigre
        self._mirar(VISTA_CINE, dt, 2.0)
        if self.t < 1.2:
            t.flash = 0.15 if int(self.t * 16) % 2 else 0.0
        t.x, t.y = mezcla((t.x, t.y), HOGAR, min(1.0, dt * 3))
        t.vuelo = 0.0
        if self._en(0.05):
            for i in range(8):                          # los audios del cerco vuelan hacia él
                x, y = al_borde(CENTRO[0] + math.cos(i * math.tau / 8), CENTRO[1] + math.sin(i * math.tau / 8), 20)
                self.fragmentos.append({"x": x, "y": y, "t": -i * 0.04})
        if self._en(0.25):
            t.say("¡REENVIADO MUCHAS VECES!", "tigre", 1.6)
        if self._en(1.2):
            self._volver_viral()
            self.subtitulo = "Pero no estás solo..."
        if self.t > 1.2:
            self._a_sus_puestos(dt)
        if self._en(2.4):
            self._crear_aliados(adentro=False)
            b = self.aliados[0]["e"]
            hx, hy = al_borde(CENTRO[0] - 999, CENTRO[1], -6)
            self.vuelos.append({"pelota": True, "x0": b.x, "y0": b.y, "x1": hx, "y1": hy, "t": 0.0, "dur": 0.35})
            b.say("¡GOLAZO! ¡Ábranse!", "curado", 1.2)
            play.audio.play("shoot")
        if self._en(2.75):
            self.huecos = HUECOS
            for lado in (-999, 999):
                play.effects.append({"type": "polvo", "x": al_borde(CENTRO[0] + lado, CENTRO[1])[0], "y": CENTRO[1],
                                     "t": 0.0})
            play.audio.play("gong")
            play.shake = max(play.shake, 0.4)
        if self.t > 2.8:
            self._caminar_aliados(dt)
        for hito, rol, frase in LLEGADA:
            if self._en(hito):
                self._aliado(rol).say(frase, "curado", 1.1)
                play.audio.play("pickup")
        if self.t >= DUR["viral"]:
            self._a_decide()

    def _volver_viral(self):
        play, t = self.play, self.tigre
        if t.viral_final:
            return
        t.viral_final, t.escala, t.furia = True, 1.35, False
        t.max_hp = t.hp = self._vida() * S.VIRAL_FINAL_VIDA
        t.piso, t.rendido = 1.0, False
        self.flash, play.shake = 0.4, 0.8
        play.audio.play("tiger")
        self.cartel = ["TIGRE SUPREMO", "Se tragó todo el rumor", 0.0]

    def _aliado(self, rol):
        return next(a["e"] for a in self.aliados if a["rol"] == rol)

    def _crear_aliados(self, adentro):
        """Edy, Danna, Willy, el grupo de Rydel y Darcy con los que escucharon: entran por los huecos del cerco."""
        if self.aliados:
            return
        play = self.play
        clase = 0
        for i, (rol, dest) in enumerate(ALIADOS):
            if not self.verdadero and rol != "willy":       # en el secreto solo llega Willy
                continue
            dest = play.world.nearest_free(*dest, 12)
            if adentro:
                x, y = dest
            else:
                lado = -1 if dest[0] < CENTRO[0] else 1
                x, y = play.world.nearest_free(CENTRO[0] + lado * (370 + (i % 3) * 30), 3560 + (i % 5) * 18, 12)
            if rol == "clase":
                e = Student(x, y, S.VARIANTES_ESTUDIANTE + clase, play.rnd)
                e.nombre = C.CLASE[clase]
                clase += 1
            elif rol == "oyente":
                e = Student(x, y, (i * 5) % S.VARIANTES_ESTUDIANTE, play.rnd)
            else:
                e = NPC(x, y, rol)
            e.mira = (1.0 if x < CENTRO[0] else -1.0, 0.0)
            self.aliados.append({"e": e, "rol": "lucia" if rol == "tesista" else rol, "dest": dest})

    def _caminar_aliados(self, dt):
        t = self.tigre
        for a in self.aliados:
            e, (tx, ty) = a["e"], a["dest"]
            d = math.hypot(tx - e.x, ty - e.y)
            e.andando = d > 4
            if e.andando:
                paso = min(d, 260 * dt)
                e.x, e.y = e.x + (tx - e.x) / d * paso, e.y + (ty - e.y) / d * paso
                e.mira = ((tx - e.x) / (d or 1), (ty - e.y) / (d or 1))
                e.anim_t += dt
            elif t:
                dx, dy = t.x - e.x, t.y - e.y
                n = math.hypot(dx, dy) or 1
                e.mira = (dx / n, dy / n)

    def _dorar(self):
        play = self.play
        for q in play.jugadores:
            play.dorar(q, S.EQUIPO_DORADO)
            play.effects.append({"type": "wave", "x": q.x, "y": q.y, "t": 0.0})
        self.flash = 0.3

    def _a_decide(self):
        """Empiezan las decisiones rápidas: con todos (verdadero) o solo con Willy (secreto)."""
        play, t = self.play, self.tigre
        if self.verdadero:
            self._volver_viral()
        self._crear_aliados(adentro=True)
        for a in self.aliados:
            a["e"].x, a["e"].y = a["dest"]
            a["e"].andando, a["e"].speech = False, None
        self.huecos = HUECOS if self.verdadero else (math.pi,)
        self.vuelos, self.fragmentos, self.cinta = [], [], []
        self.cartel, t.speech = None, None
        t.x, t.y = HOGAR
        t.stun, t.ataque, t.salto, t.escala = 1e9, None, None, 1.35 if self.verdadero else 1.2
        t.rendido, t.temblor, t.aplasta = False, 0.0, 0.0
        for i, q in enumerate(play.jugadores):
            q.x, q.y = self.deci.puesto(i)
            q.pose, q.caido, q.andando = None, 0.0, False
            q.mira = q.facing = (0.0, -1.0)
        self.en_decide = True
        self._cambiar("decide")
        self.deci.empezar()

    def _decide(self, dt):
        self._mirar((VISTA_CINE[0], self.tope_camara) if self.brindis else VISTA_CINE, dt, 5.0 if self.brindis else 2.5)
        self._caminar_aliados(dt)
        self._grabar(dt)
        self.deci.update(dt)

    def _reintentar_decide(self):
        """Tras perder en las decisiones: otra vez desde la primera tecla, sin repetir la llegada."""
        play, t = self.play, self.tigre
        play.effects = [e for e in play.effects if e["type"] == "text"]
        self.vuelos, self.burbujas, self.saltos, self.cinta, self.riendo = [], [], [], [], None
        play.monsters = [t]
        t.speech = None
        for q in play.jugadores:
            q.hp, q.caido, q.dorado, q.pose = q.max_hp, 0.0, 0.0, None
        self._cambiar("decide")
        self.deci.empezar()
        play.app.musica.poner("tigre", forzar=True)

    def _a_remate(self):
        """Tras arremeter: en el secreto escapa malherido; en el verdadero se deshace."""
        t = self.tigre
        if self.incompleta:
            self._romper_espada((176, 206, 255))
            self._a_escapa(True)
            return
        self.en_decide = False
        self.desde_escapa = [(q.x, q.y) for q in self.play.jugadores]
        self.x_tigre = (t.x, t.y)
        t.vuelo, t.aplasta, t.parpadeo, t.speech = 0.0, 0.0, False, None
        self.subtitulo = "Las fuentes y los testimonios pudieron más que los audios."
        self._cambiar("remate")

    def _romper_espada(self, color):
        """La espada se deshace en astillas."""
        puntos = self.deci.dibujar_espada(pygame.Surface((S.WIDTH, S.HEIGHT)), self.play.cam)
        if not puntos:
            return
        (x0, y0), (x1, y1) = puntos
        for _ in range(70):
            k = random.random()
            self.pixeles.append([x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, random.uniform(-130, 130),
                                 random.uniform(-90, 60), color, random.uniform(0.5, 1.1), 6, 0.0])
        self.play.audio.play("vidrio")

    def _remate(self, dt):
        play, t = self.play, self.tigre
        self._mirar(VISTA_CINE, dt, 2.0)
        self._caminar_aliados(dt)
        k = suave((self.t - 0.2) / 0.5)                # saltan hacia atrás mientras se deshace
        for i, q in enumerate(play.jugadores):
            q.x, q.y = mezcla(self.desde_escapa[i], self.deci.puesto(i), k)
            q.pose = {"z": math.sin(math.pi * k) * 60} if 0 < k < 1 else None
            q.mira, q.andando = (0.0, -1.0), False
        t.x, t.y = mezcla(self.x_tigre, HOGAR, suave(self.t / REVIENTA))
        if self._en(0.05):
            play.audio.play("wave")
        if self._en(0.15):
            t.say("¡NOOO... ERAN SOLO AUDIOS!", "tigre", 1.15)
        self._agonia(REVIENTA, oro=True)
        estalla = REVIENTA + ESTALLA
        if self._en(estalla):
            self._romper_espada((255, 214, 90))
            play.audio.play("win")
        if self._en(estalla + DESMIENTE):
            self.cartel = ["¡DESMENTIDO!", "El Tigre Supremo se deshizo", 0.0]
        if self.t > estalla and int(self.t * 3) != int(self.t_ant * 3):
            self._festejo()
        if self._en(estalla + 0.7):
            self._liberar_publico()
            frases = {"bryan": "¡GOLAZO!", "lucia": "¡SE ACABÓ EL RUMOR!", "willy": "¡Bien hecho!",
                      "darcy": "¡Apuesta ganada!"}
            for a in self.aliados:
                if a["rol"] in frases:
                    a["e"].say(frases[a["rol"]], "curado", 1.8)
        if self._en(estalla + 1.4):
            self.subtitulo = "Juntos, el rumor no tuvo de dónde agarrarse."
        if self.t > estalla:
            self.cerco = 1 - suave((self.t - estalla) / 1.2)
        if self.t >= DUR["remate"]:
            self._terminar()

    # ------------------------------------------------------------------ entrada
    def handle_event(self, ev):
        """En las cinemáticas: ENTER salta (ESPACIO no, que es la tecla de disparar). Tras perder: reintentar
        o rendirse."""
        if not self.cine or self.play.paused:
            return False
        if self.estado == "decide":
            if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_p):
                return False                           # pausa
            self.deci.handle_event(ev)
            return True
        if ev.type == pygame.KEYDOWN:
            if self.estado == "caido":
                if self.t < ELIGE:                     # ENTER durante la risa: la salta (sin intentos, va al final)
                    if self.t > 0.5 and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_ESCAPE):
                        if self.intentos == 0:
                            self.rendirse()
                        else:
                            self.t = max(self.t, ELIGE - 0.5)
                            if self.riendo is not None:
                                self.riendo.speech = None
                    return True
                if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_r):
                    if self.intentos > 0:
                        self._rebobinar()
                    else:
                        self.rendirse()
                elif ev.key in (pygame.K_ESCAPE, pygame.K_m):
                    self.rendirse()
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and self.estado in SALTABLES:
                self.saltar()
        return True

    def saltar(self):
        e = self.estado
        if e == "entrada":
            self._fin_entrada()
            return
        self.quiebre = None
        if e in ("bloqueo", "cae", "cerco"):
            if self.tigre is None:
                self.play.monsters = [self._nuevo_tigre(1.17)]
            self.muralla, self.fragmentos, self.cartel = [], [], None
            self.tigre.escala = max(self.tigre.escala, 1.17)
            self._a_arena()
            self.zoom = 1.18
            self._a_pelea()
            self.flash = 0.0
        elif e in ("viral", "levanta"):
            self._a_decide()
        else:
            self._volver()

    def objetivo(self):
        play, t = self.play, self.tigre
        if self.estado == "rendido":
            return f"¡De rodillas! Reprodúcele {self.siguiente} [{self._tecla()}] antes de que se levante", (t.x, t.y)
        if self.estado == "techo":
            quedan = [m for m in play.monsters if m.mini or getattr(m, "del_publico", False)]
            if quedan:
                p = play.player
                m = min(quedan, key=lambda m: math.hypot(m.x - p.x, m.y - p.y))
                return f"¡Derrota a los refuerzos del Tigre! (quedan {len(quedan) + self.minis})", (m.x, m.y)
            return "¡El Tigre está en el techo del Rectorado!", (t.x, t.y)
        medianos = [m for m in play.monsters if m.mediano]
        if medianos:
            p = play.player
            m = min(medianos, key=lambda m: math.hypot(m.x - p.x, m.y - p.y))
            return f"¡Derrota a los {len(medianos)} tigres!", (m.x, m.y)
        if t is not None and t in play.monsters:
            return "¡Rómpele la guardia al Tigre con planchas!", (t.x, t.y)
        return "¡Al Rectorado!", GOAL

    # ------------------------------------------------------------------ partículas
    def _particulas(self, dt):
        t = self.tigre
        for f in self.fragmentos:
            f["t"] += dt
            if f["t"] >= 0.7 and t is not None:
                t.escala += 0.04
                self.play.sonar("seed", t.x, t.y)
        self.fragmentos = [f for f in self.fragmentos if f["t"] < 0.7]
        for lista in (self.burbujas, self.vuelos):
            for v in lista:
                v["t"] += dt
        for b in self.burbujas:
            if not b["roto"] and b["t"] - dt < SELLO <= b["t"]:
                self.play.audio.play("hit")
                self.play.shake = max(self.play.shake, 0.15)
        self.burbujas = [b for b in self.burbujas if b["t"] < (1.0 if b["roto"] else VIDA_BURBUJA)]
        for o in self.ondas:
            o["t"] += dt
        self.ondas = [o for o in self.ondas if o["t"] <= 0.8]
        if self.pilar:
            self.pilar["t"] += dt
            if self.pilar["t"] > 1.2:
                self.pilar = None
        for e in self.estallidos:
            e["t"] += dt
        self.estallidos = [e for e in self.estallidos if e["t"] < 0.3]
        for s in self.saltos:
            s["t"] += dt
        caen = [s for s in self.saltos if s["t"] >= s["dur"]]
        self.saltos = [s for s in self.saltos if s["t"] < s["dur"]]
        for s in caen:
            s["al_caer"]()
        for px in self.pixeles:
            if px[7] > 0:
                px[7] -= dt
                continue
            px[0] += px[2] * dt
            px[1] += px[3] * dt
            px[3] -= 40 * dt
            px[5] -= dt
        self.pixeles = [px for px in self.pixeles if px[5] > 0]
        for v in self.vuelos:
            if v.get("suelta") and v["t"] >= v["dur"]:
                self.play.pickups.append(Pickup("planchas", *v["suelta"], respawn=False))
        self.vuelos = [v for v in self.vuelos if v["t"] < v["dur"]]
        for c in self.confeti:
            c["t"] += dt
            c["x"] += c["vx"] * dt
            c["y"] += c["vy"] * dt
            c["vz"] -= 520 * dt
            c["z"] = max(0.0, c["z"] + c["vz"] * dt)
            c["r"] += 400 * dt
        self.confeti = [c for c in self.confeti if c["t"] < 2.4]
        if self.tajo:
            self.tajo["t"] += dt
            if self.tajo["t"] > 0.45:
                self.tajo = None

    # ------------------------------------------------------------------ dibujo
    def draw_suelo(self, surf, cam):
        if not self.activa:
            return
        play = self.play
        if self.oscuro > 0.02:                           # se oscurece el cielo y el piso, no la gente
            tono = tuple(int(255 - (255 - c) * self.oscuro) for c in (120, 95, 165))
            surf.fill(tono, special_flags=pygame.BLEND_RGB_MULT)
        if self.estado == "decide":
            self.deci.draw_suelo(surf, cam)
        if self.estado == "cae" and self.t < 1.6:
            k = self.t / 1.6
            draw_shadow(surf, cam, PUERTA[0], PUERTA[1], 18 + 70 * k)
            col = (255, 40, 30) if k > 0.7 and int(self.t * 14) % 2 else (255, 150, 60)
            play._circulo(PUERTA[0], PUERTA[1], 100, col, 3, surf)
        self._suelo_pelea(surf, cam)
        if self.cerco <= 0:
            return
        rx, ry = radios()
        pts = []
        for i in range(49):
            a = i / 48 * math.tau
            pr = cam.project(CENTRO[0] + rx * math.cos(a), CENTRO[1] + ry * math.sin(a), 0)
            if pr:
                pts.append((int(pr[0]), int(pr[1])))
        if len(pts) > 2:
            pygame.draw.lines(surf, VERDE, False, pts, max(1, int(3 * self.cerco)))

    def _suelo_pelea(self, surf, cam):
        """De rodillas: anillo que se vacía (lo que falta para que se levante). Al bajar del techo: dónde cae."""
        play, t = self.play, self.tigre
        if self.estado == "rendido" and t is not None:
            k = max(0.0, self.rodillas / max(0.1, self.rodillas_max))
            rojo = self.rodillas < 2.2 and int(play.time * 8) % 2
            col = (255, 70, 60) if rojo else (255, 214, 90)
            r = t.alcance(14) + 70
            pts = [cam.project(t.x + math.cos(-math.pi / 2 + a / 40 * math.tau * k) * r,
                               t.y + math.sin(-math.pi / 2 + a / 40 * math.tau * k) * r * 0.75, 1) for a in range(41)]
            pts = [p[:2] for p in pts if p]
            if len(pts) > 1:
                pygame.draw.lines(surf, (40, 20, 10), False, [(x + 2, y + 2) for x, y in pts], 6)
                pygame.draw.lines(surf, col, False, pts, 5)
        if self.bajando:
            x, y = self.bajando
            col = (255, 40, 30) if int(play.time * 12) % 2 else (255, 150, 60)
            play._circulo(x, y, S.RUGIDO_RADIO * 0.5, col, 3, surf)

    def _altura(self, i):
        a = i / BARRAS * math.tau
        if any(abs((a - h + math.pi) % math.tau - math.pi) < 0.3 for h in self.huecos):
            return 0.0
        lejos = abs(((a - math.pi / 2) + math.pi) % math.tau - math.pi) / math.pi   # 0 al sur, 1 al norte
        k = suave(self.cerco * 1.7 - lejos * 0.7)
        return 74 * k * (0.5 + 0.5 * abs(math.sin(self.play.time * 5 + i * 0.9)))

    def drawables(self, items):
        if not self.activa:
            return
        play = self.play
        if self.cerco > 0:
            rx, ry = radios()
            for i in range(BARRAS):
                h = self._altura(i)
                if h > 2:
                    a = i / BARRAS * math.tau
                    x, y = CENTRO[0] + rx * math.cos(a), CENTRO[1] + ry * math.sin(a)
                    items.append((x, y, lambda s, c, x=x, y=y, h=h: self._barra(s, c, x, y, h)))
        for a in self.aliados:
            e = a["e"]
            if isinstance(e, Student):
                items.append((e.x, e.y, lambda s, c, e=e: play._draw_student(s, c, e)))
            else:
                items.append((e.x, e.y, lambda s, c, e=e: play.misiones._draw_npc(s, c, e)))
        if self.rector:
            items.append((self.rector.x, self.rector.y, lambda s, c: play.misiones._draw_npc(s, c, self.rector)))
        if self.estado == "entrada" and self.puerta > 0:
            items.append((1300, 3436.6, lambda s, c: self._puerta(s, c)))

    def _puerta(self, surf, cam):
        """La puerta del Rectorado se abre: adentro hay luz."""
        k = suave(self.puerta)
        x0, x1, y, alto = 1281, 1319, 3436.6, 40
        draw_poly(surf, cam, wall_quad(x0, y, x1, y, 0, alto), (255, 226, 150))
        hoja = (x1 - x0) / 2 * (1 - k)
        if hoja > 0.5:
            draw_poly(surf, cam, wall_quad(x0, y + 0.1, x0 + hoja, y + 0.1, 0, alto), (60, 40, 35))
            draw_poly(surf, cam, wall_quad(x1 - hoja, y + 0.1, x1, y + 0.1, 0, alto), (60, 40, 35))
        pr = cam.poly([(x0, y + 1, 8.5), (x1, y + 1, 8.5), (x1 + 26 * k, y + 28, 8.5), (x0 - 26 * k, y + 28, 8.5)])
        if len(pr) >= 3:
            xs, ys = [p[0] for p in pr], [p[1] for p in pr]
            r = pygame.Rect(int(min(xs)), int(min(ys)), int(max(xs) - min(xs)) + 2, int(max(ys) - min(ys)) + 2)
            capa = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.polygon(capa, (255, 226, 150, int(110 * k)), [(px - r.x, py - r.y) for px, py in pr])
            surf.blit(capa, r)

    def _barra(self, surf, cam, x, y, h):
        base, tope = cam.project(x, y, 0), cam.project(x, y, h)
        if not base or not tope:
            return
        w = max(2, int(8 * base[2]))
        k = min(1.0, h / 74)
        col = tuple(int(a + (b - a) * k) for a, b in zip(VERDE, CLARO))
        pygame.draw.line(surf, col, base[:2], tope[:2], w)
        pygame.draw.circle(surf, (255, 255, 255), (int(tope[0]), int(tope[1])), max(1, w // 2))

    def _glifo(self, surf, x, y, esc, alfa=255, texto=None):
        """Burbuja de nota de voz: ▶ y ondas (o un texto adentro)."""
        w, h = int(46 * esc), int(26 * esc)
        if w < 6:
            return
        g = pygame.Surface((w + 4, h + 8), pygame.SRCALPHA)
        pygame.draw.rect(g, (240, 255, 245, alfa), (2, 2, w, h), border_radius=max(2, h // 3))
        pygame.draw.polygon(g, (240, 255, 245, alfa), [(8, h), (4, h + 7), (16, h)])
        pygame.draw.polygon(g, (40, 150, 90, alfa), [(w * 0.15, h * 0.3), (w * 0.15, h * 0.75), (w * 0.32, h * 0.52)])
        for j in range(5):
            alto = h * (0.25 + 0.3 * abs(math.sin(j * 1.7 + self.play.time * 8)))
            bx = int(w * (0.42 + j * 0.1))
            pygame.draw.line(g, (40, 150, 90, alfa), (bx, int(h / 2 + 2 - alto / 2)), (bx, int(h / 2 + 2 + alto / 2)),
                             max(1, int(2 * esc)))
        surf.blit(g, g.get_rect(center=(int(x), int(y))))
        if texto:
            ui.text(surf, self.play.fonts, texto, (int(x), int(y) - h), max(10, int(13 * esc)), (255, 255, 255), True,
                    "midbottom")

    def _sellar(self, surf, x, y, esc, k):
        """Sello rojo DESMENTIDO que cae de golpe sobre el audio."""
        if self._sello is None:
            t = self.play.fonts.get(15, True).render("DESMENTIDO", True, (255, 240, 240))
            s = pygame.Surface((t.get_width() + 14, t.get_height() + 8), pygame.SRCALPHA)
            pygame.draw.rect(s, (200, 30, 40), s.get_rect(), border_radius=5)
            pygame.draw.rect(s, (255, 220, 220), s.get_rect().inflate(-4, -4), 2, border_radius=4)
            s.blit(t, (7, 4))
            self._sello = pygame.transform.rotate(s, 14)
        k = min(1.0, k)
        z = esc * (2.6 - 1.6 * suave(k))
        img = pygame.transform.smoothscale(self._sello, (max(2, int(self._sello.get_width() * z)),
                                                         max(2, int(self._sello.get_height() * z))))
        img.set_alpha(int(255 * min(1.0, k * 1.5)))
        surf.blit(img, img.get_rect(center=(int(x), int(y + 6 * esc))))

    def _grietas(self, surf, t):
        """Rayos de luz que salen del Tigre mientras se deshace: uno más con cada audio que pierde."""
        r = getattr(t, "_rect", None) if t is not None else None
        if not self.grieta or r is None or t not in self.play.monsters:
            return
        s0, oro = self.grieta
        s = self.t - s0
        n = 5 + 4 * sum(1 for h in AGONIA if s >= h)
        largo = r.h * (0.45 + 0.5 * min(1.0, s / ESTALLA))
        col = (255, 226, 120) if oro else (215, 255, 235)
        capa = pygame.Surface((int(largo * 2) + 4, int(largo * 2) + 4), pygame.SRCALPHA)
        c = largo + 2
        for i in range(n):
            a = i * 2.39996 + s0 * 3
            ancho = 0.05 + 0.03 * math.sin(i * 1.7 + self.t * 9)
            l = largo * (0.6 + 0.4 * abs(math.sin(i * 3.1)))
            pts = [(c, c), (c + math.cos(a - ancho) * l, c + math.sin(a - ancho) * l),
                   (c + math.cos(a + ancho) * l, c + math.sin(a + ancho) * l)]
            pygame.draw.polygon(capa, (*col, 150), pts)
        pygame.draw.circle(capa, (*col, 120), (int(c), int(c)), int(largo * 0.18))
        surf.blit(capa, capa.get_rect(center=r.center), special_flags=pygame.BLEND_RGBA_ADD)

    def _pilar(self, surf, cam):
        """Columna de luz que sube de donde estaba el Tigre."""
        p = self.pilar
        pr = cam.project(p["x"], p["y"], 0) if p else None
        if not pr:
            return
        k = p["t"] / 1.2
        col = (255, 220, 110) if p["oro"] else (200, 255, 230)
        ancho = 190 * pr[2] * (0.35 + 0.65 * suave(min(1.0, k * 5))) * (1 - suave((k - 0.45) / 0.55))
        if ancho < 2:
            return
        capa = pygame.Surface((int(ancho) + 2, max(2, int(pr[1]))))     # lo negro no suma nada
        for parte, luz in ((1.0, 0.18), (0.6, 0.35), (0.25, 0.7)):
            pygame.draw.rect(capa, [int(c * luz) for c in col],
                             (ancho * (1 - parte) / 2, 0, ancho * parte, capa.get_height()))
        x = int(pr[0] - ancho / 2)
        surf.blit(capa, (x, 0), special_flags=pygame.BLEND_RGB_ADD)
        pygame.draw.ellipse(surf, col, (x, int(pr[1] - ancho * 0.13), int(ancho), max(2, int(ancho * 0.26))), 3)

    def _estallidos(self, surf):
        r = getattr(self.tigre, "_rect", None) if self.tigre else None
        if r is None or self.tigre not in self.play.monsters:
            return
        for e in self.estallidos:
            k = e["t"] / 0.3
            c = (r.centerx + e["dx"] * r.w, r.centery + e["dy"] * r.h)
            rad = 8 + 34 * suave(k)
            col = (255, 226, 120) if e["oro"] else (220, 255, 240)
            for i in range(8):
                a = i * math.tau / 8
                pygame.draw.line(surf, col, (c[0] + math.cos(a) * rad * 0.4, c[1] + math.sin(a) * rad * 0.4),
                                 (c[0] + math.cos(a) * rad, c[1] + math.sin(a) * rad), max(1, int(5 * (1 - k))))
            pygame.draw.circle(surf, (255, 255, 255), (int(c[0]), int(c[1])), max(1, int(10 * (1 - k))))

    def _onda(self, surf, cam, o):
        """Anillo de choque en el piso cuando el Tigre estalla."""
        if o["t"] < 0:
            return
        k = suave(min(1.0, o["t"] / 0.7))
        radio = 40 + 520 * k
        pts = [cam.project(o["x"] + math.cos(a / 40 * math.tau) * radio, o["y"] + math.sin(a / 40 * math.tau) * radio, 2)
               for a in range(41)]
        pts = [p[:2] for p in pts if p]
        if len(pts) > 2:
            col = (255, 220, 110) if o["oro"] else (220, 255, 240)
            pygame.draw.lines(surf, col, False, pts, max(1, int(9 * (1 - k))))

    def _plancha(self, ang):
        k = int(ang) // 45 % 8
        if k not in self._giros:
            self._giros[k] = pygame.transform.rotate(self.play.sprites.plancha, k * 45)
        return self._giros[k]

    def draw_top(self, surf, cam):
        if not self.activa and not self.confeti and not self.burbujas and not self.pixeles:
            return
        play, t = self.play, self.tigre
        sp = play.sprites
        self._estocada_top(surf, cam)
        self._saltos_top(surf, cam)
        for x, y, _, _, col, vida, tam, espera in self.pixeles:
            lado = max(1, int(tam * min(1.0, vida / 0.6)))
            pygame.draw.rect(surf, col, (int(x), int(y), lado, lado))
        if self.estado == "rendido" and t is not None:
            self._sudor(surf, cam, t)
        if self.estado == "cae" and 1.15 <= self.t < 1.6:
            k = (self.t - 1.15) / 0.45
            blit_billboard(surf, cam, sp.tiger["frente"][1], PUERTA[0], PUERTA[1], 560 * (1 - k) ** 2, 102)
        for f in self.fragmentos:
            if f["t"] < 0 or t is None:
                continue
            k = suave(f["t"] / 0.7)
            x, y = f["x"] + (t.x - f["x"]) * k, f["y"] + (t.y - f["y"]) * k
            pr = cam.project(x, y, 50 + math.sin(math.pi * k) * 90)
            if pr:
                self._glifo(surf, pr[0], pr[1], 0.8 * pr[2])
        if self.estado == "viral" and self.t < 1.2 and t:
            for i in range(3):
                a = self.t * 7 + i * math.tau / 3
                pr = cam.project(t.x + math.cos(a) * 80, t.y + math.sin(a) * 50, 90)
                if pr:
                    self._glifo(surf, pr[0], pr[1], 1.3 * pr[2], texto=f"Audio {i + 1}")
        self._pilar(surf, cam)
        self._grietas(surf, t)
        self._estallidos(surf)
        for o in self.ondas:
            self._onda(surf, cam, o)
        if self.estado == "decide":
            self.deci.draw_mundo(surf, cam)
        elif self.estado == "remate" and self.t < REVIENTA + ESTALLA:
            self.deci.dibujar_espada(surf, cam)
        elif self.estado == "escapa" and self.herido and t in play.monsters:
            self._heridas(surf, t)
        elif self.estado == "escapa" and not self.herido and self.t < 2.2:
            self._escudo_fuentes(surf)
        for b in self.burbujas:
            k = b["t"] / (1.0 if b["roto"] else VIDA_BURBUJA)
            if "cae" in b:
                pr = cam.project(b["x"], b["y"], max(4.0, b["cae"] * (1 - k * k)))
                if pr:
                    self._glifo(surf, pr[0], pr[1], 0.6 * pr[2], int(255 * (1 - k)))
                continue
            z = 80 + 160 * suave(min(1.0, k * 1.6))
            pr = cam.project(b["x"] + b.get("dx", 0) * suave(min(1.0, k * 2.5)), b["y"], z)   # primero se separan
            if not pr:
                continue
            if k < 0.8:
                alfa = 255 if not b["roto"] else int(255 * (1 - k))
                self._glifo(surf, pr[0], pr[1], 1.5 * pr[2], alfa, f"Audio {b['n']}")
                if not b["roto"] and b["t"] >= SELLO:
                    self._sellar(surf, pr[0], pr[1], pr[2], (b["t"] - SELLO) / 0.14)
            else:
                r = int((k - 0.8) / 0.2 * 40 * pr[2]) + 4
                pygame.draw.circle(surf, CLARO, (int(pr[0]), int(pr[1])), r, 3)
        for v in self.vuelos:
            k = suave(v["t"] / v["dur"])
            if v.get("pelota"):
                x, y = v["x0"] + (v["x1"] - v["x0"]) * k, v["y0"] + (v["y1"] - v["y0"]) * k
                play.misiones._bola(surf, cam, x, y, 10 + math.sin(math.pi * k) * 30, 7)
                continue
            a = v["a"]
            x, y = v["x0"] + (a.x - v["x0"]) * k, v["y0"] + (a.y - v["y0"]) * k
            img = pygame.transform.rotate(v["img"], -v["t"] * 720) if v.get("gira") else v["img"]
            blit_billboard(surf, cam, img, x, y, 40 + math.sin(math.pi * k) * 110, v["alto"] * img.get_height()
                           / v["img"].get_height())
        for c in self.confeti:
            pr = cam.project(c["x"], c["y"], c["z"])
            if not pr:
                continue
            if c["oro"]:
                pygame.draw.circle(surf, (255, 215, 70), (int(pr[0]), int(pr[1])), max(2, int(5 * pr[2])))
            else:
                img = self._plancha(c["r"])
                img = pygame.transform.scale(img, (max(2, int(img.get_width() * pr[2] * 0.8)),
                                                   max(2, int(img.get_height() * pr[2] * 0.8))))
                surf.blit(img, img.get_rect(center=(int(pr[0]), int(pr[1]))))
        if self.estado == "rendido" and t:
            pr = cam.project_sprite(t.x, t.y, t.height * 0.8 + 70)
            if pr:
                y = pr[1] - 8 * abs(math.sin(play.time * 4))
                img = sp.sources[self.siguiente]
                r = surf.blit(img, img.get_rect(midbottom=(int(pr[0]), int(y))))
                ui.text(surf, play.fonts, f"[{self._tecla()}] {self.siguiente}", (r.centerx, r.top - 2), 16,
                        SOURCE_COLORS[self.siguiente], True, "midbottom")

    def _heridas(self, surf, t):
        """Los tajos de la espada siguen brillando sobre el Tigre."""
        r = getattr(t, "_rect", None)
        if r is None:
            return
        brilla = 0.7 + 0.3 * math.sin(self.play.time * 14)
        for (ax, ay), (bx, by) in (((0.28, 0.34), (0.72, 0.72)), ((0.68, 0.30), (0.40, 0.62)),
                                   ((0.34, 0.60), (0.60, 0.84))):
            a, b = (r.x + r.w * ax, r.y + r.h * ay), (r.x + r.w * bx, r.y + r.h * by)
            pygame.draw.line(surf, (190, 20, 30), a, b, max(3, r.w // 14))
            pygame.draw.line(surf, (255, int(230 * brilla), int(150 * brilla)), a, b, max(1, r.w // 40))

    def _escudo_fuentes(self, surf):
        """Final normal: las 3 fuentes en alto espantan al Tigre."""
        rects = [q._rect for q in self.play.jugadores if getattr(q, "_rect", None)]
        if not rects:
            return
        cx = sum(r.centerx for r in rects) / len(rects)
        y, h = min(r.y for r in rects), rects[0].h
        sube = suave(self.t / 0.35)
        for j, nombre in enumerate(FUENTES):
            x = cx + (j - 1) * h * 0.9
            z = y + h * 0.2 - sube * h * (1.0 + 0.35 * (j == 1)) + math.sin(self.play.time * 6 + j) * 3
            col = SOURCE_COLORS[nombre]
            halo = pygame.Surface((90, 90), pygame.SRCALPHA)
            pulso = 0.5 + 0.5 * math.sin(self.play.time * 11 + j)
            pygame.draw.circle(halo, (*col, 70), (45, 45), int(30 + 12 * pulso))
            pygame.draw.circle(halo, (*col, 120), (45, 45), 22)
            surf.blit(halo, halo.get_rect(center=(int(x), int(z))))
            img = pygame.transform.scale_by(self.play.sprites.sources[nombre], 1.7)
            surf.blit(img, img.get_rect(center=(int(x), int(z))))

    def _tigre_img(self, t, cam, x, y):
        sp = self.play.sprites
        hoja = sp.tiger
        img = hoja["frente"][int(self.play.time * 4) % 2]
        if t.furia:
            img = img.copy()
            img.fill((255, 120, 110), special_flags=pygame.BLEND_RGB_MULT)
        return img

    def _saltos_top(self, surf, cam):
        """El Tigre subiendo o bajando del techo, minitigres que lanza y monstruos del público saltando el cerco."""
        sp = self.play.sprites
        t = self.tigre
        if self.en_techo and t is not None and not self.bajando:
            tx, ty, tz = self._techo_pos()
            pts = cam.poly([(tx + math.cos(a / 12 * math.tau) * 46, ty + math.sin(a / 12 * math.tau) * 22, tz)
                            for a in range(12)])
            if len(pts) >= 3:
                capa = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
                pygame.draw.polygon(capa, (0, 0, 0, 90), pts)
                surf.blit(capa, (0, 0))
            img = self._tigre_img(t, cam, tx, ty)
            if self.riendo is t and self.carcajada() is not None:
                sx, sy = self._risa_escala(1.0, 1.0)
                img = pygame.transform.scale(img, (int(img.get_width() * sx), int(img.get_height() * sy)))
            blit_billboard(surf, cam, img, tx, ty, tz, t.height * t.escala * 0.9)
        for s in self.saltos:
            if s["t"] < 0:
                continue
            k = min(1.0, s["t"] / s["dur"])
            (x0, y0, z0), (x1, y1, z1) = s["p0"], s["p1"]
            x, y = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
            z = z0 + (z1 - z0) * k + math.sin(math.pi * k) * s["arco"]
            if s["e"] is not None:
                e = s["e"]
                img, alto = self._tigre_img(e, cam, x, y), e.height * e.escala * 0.9
            else:
                hoja, alto = s["img"]
                img = getattr(sp, hoja)["frente"][int(s["t"] * 8) % 2]
                if hoja == "tiger":
                    img = img.copy()
                    img.fill((255, 120, 110), special_flags=pygame.BLEND_RGB_MULT)
            draw_shadow(surf, cam, x, y, 10 + 14 * k)
            blit_billboard(surf, cam, img, x, y, z, alto)

    def _sudor(self, surf, cam, t):
        """Gotas de sudor que le saltan de la cabeza mientras está de rodillas."""
        pr = cam.project(t.x, t.y, t.height * t.escala * 0.62)
        if not pr:
            return
        for i in range(3):
            ph = (self.play.time * 1.4 + i / 3) % 1.0
            lado = 1 if i % 2 else -1
            x = pr[0] + lado * (18 + 34 * ph) * pr[2]
            y = pr[1] - 26 * pr[2] + (-24 * ph + 70 * ph * ph) * pr[2]
            a = int(255 * (1 - ph))
            gota = pygame.Surface((10, 14), pygame.SRCALPHA)
            pygame.draw.circle(gota, (150, 210, 255, a), (5, 9), 4)
            pygame.draw.polygon(gota, (150, 210, 255, a), [(1, 8), (9, 8), (5, 0)])
            surf.blit(gota, (int(x) - 5, int(y) - 7))

    def _estocada_top(self, surf, cam):
        """La espada de luz (la fuente en la empuñadura), el rastro del salto y el tajo al clavarla."""
        e, play = self.estocada, self.play
        if e and self.estado == "fuente":
            p, t, tt = e["p"], self.tigre, self.t
            col = SOURCE_COLORS[e["n"]]
            pts = [cam.project(x, y, z + p.height * 0.5) for x, y, z in e["rastro"]]
            pts = [q[:2] for q in pts if q]
            for i in range(1, len(pts)):
                pygame.draw.line(surf, col, pts[i - 1], pts[i], i)
            z = (p.pose or {}).get("z", 0.0)
            mano = cam.project(p.x, p.y, z + p.height * 0.8)
            herida = cam.project(t.x, t.y, t.height * t.escala * 0.45)
            if mano and herida and tt < SACA + 0.18:
                if tt < IMPACTO:
                    arriba = cam.project(p.x, p.y, z + p.height * 1.05 + 72 * min(1.0, tt / AGACHA))
                    g = suave((tt - (IMPACTO - 0.13)) / 0.13)
                    punta = (arriba[0] + (herida[0] - arriba[0]) * g, arriba[1] + (herida[1] - arriba[1]) * g) if arriba else herida
                else:
                    g = max(0.0, (tt - SACA) / 0.18)
                    punta = (herida[0] + (mano[0] - herida[0]) * g, herida[1] + (mano[1] - herida[1]) * g)
                self._hoja(surf, mano[:2], punta, col)
                img = play.sprites.sources[e["n"]]
                img = pygame.transform.smoothscale(img, (max(4, int(img.get_width() * 0.6)), max(4, int(img.get_height() * 0.6))))
                surf.blit(img, img.get_rect(center=(int(mano[0]), int(mano[1]))))
                if IMPACTO <= tt < SACA:                 # se escapa la luz por la herida
                    for i in range(8):
                        a = i * math.tau / 8 + tt * 3
                        largo = 18 + 14 * math.sin(tt * 30 + i)
                        pygame.draw.line(surf, (255, 255, 255), herida[:2],
                                         (herida[0] + math.cos(a) * largo, herida[1] + math.sin(a) * largo * 0.7), 2)
        tj = self.tajo
        if tj:
            c = cam.project(tj["x"], tj["y"], tj["z"])
            if c:
                k = tj["t"] / 0.45
                largo = 60 + 220 * suave(min(1.0, k * 2.5))
                ancho = max(1, int(12 * (1 - k)))
                for ang in (-0.55, 0.95):
                    dx, dy = math.cos(ang) * largo, math.sin(ang) * largo * 0.7
                    pygame.draw.line(surf, tj["col"], (c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy), ancho + 6)
                    pygame.draw.line(surf, (255, 255, 255), (c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy), ancho)
                pygame.draw.circle(surf, (255, 255, 255), (int(c[0]), int(c[1])), int(20 + 90 * k), max(1, int(6 * (1 - k))))

    @staticmethod
    def _hoja(surf, a, b, col):
        pygame.draw.line(surf, tuple(v // 2 for v in col), a, b, 13)
        pygame.draw.line(surf, col, a, b, 8)
        pygame.draw.line(surf, (255, 255, 255), a, b, 3)
        pygame.draw.circle(surf, (255, 255, 255), (int(b[0]), int(b[1])), 5)

    def hablantes(self):
        """Aliados y rector con globo: los dibuja play junto a los demás para que no se encimen."""
        gente = [a["e"] for a in self.aliados if a["e"].speech] + ([self.rector] if self.rector and self.rector.speech
                                                                   else [])
        return gente + (self.arena.hablantes() if self.en_arena else [])

    def draw_barra(self, surf, fonts, rect):
        """Vida del Tigre en tres tercios y las fuentes ya reproducidas."""
        t = self.tigre
        if t is None:
            return
        ui.panel(surf, rect, border=(255, 214, 90) if t.viral_final else S.NARANJA)
        nombre = "TIGRE VIRAL" if t.viral_final else "EL TIGRE"
        ui.text(surf, fonts, nombre, (rect.x + 12, rect.y + 6), 16, (255, 214, 90) if t.viral_final else S.NARANJA, True)
        for i, n in enumerate(FUENTES):
            r = pygame.Rect(rect.right - 172 + i * 54, rect.y + 6, 50, 17)
            pygame.draw.rect(surf, SOURCE_COLORS[n] if n in self.usadas else (60, 52, 56), r, border_radius=4)
            ui.text(surf, fonts, n[:3], r.center, 11, (255, 255, 255) if n in self.usadas else (150, 140, 140), True,
                    "center")
        medianos = [m for m in self.play.monsters if m.mediano]
        vida = (t.max_hp / 3 + sum(m.hp for m in medianos)) if medianos else t.hp
        barra = pygame.Rect(rect.x + 12, rect.y + 30, rect.w - 24, 18)
        ui.bar(surf, barra, max(0.0, vida) / t.max_hp, (255, 214, 90) if t.viral_final else S.NARANJA)
        if not t.viral_final:
            for k in (1, 2):
                x = barra.x + barra.w * k // 3
                pygame.draw.line(surf, (255, 255, 255), (x, barra.y + 2), (x, barra.bottom - 3), 2)

    def _pantalla_derrota(self, surf, f, W, H):
        """Primero se ve al Tigre riéndose; luego el velo con los intentos que quedan."""
        k = suave((self.t - RISA0 - RISA) / 0.5)
        if k <= 0 or self.intentos == 0:
            return
        velo = pygame.Surface((W, H), pygame.SRCALPHA)
        velo.fill((40, 0, 8, int(160 * k)))
        surf.blit(velo, (0, 0))
        if k < 0.5:
            return
        cy, los = int(H * 0.68), self.play.coop                # abajo: arriba se sigue viendo al Tigre reírse
        franja = pygame.Surface((W, 232), pygame.SRCALPHA)
        franja.fill((18, 0, 6, int(190 * k)))
        surf.blit(franja, (0, cy - 116))
        ui.text(surf, f, "EL TIGRE LOS VENCIÓ" if los else "EL TIGRE TE VENCIÓ", (W // 2, cy - 70), 58, (255, 120, 100),
                True, "center")
        n = S.FINAL_INTENTOS
        for i in range(n):
            x = W // 2 + (i - (n - 1) / 2) * 44
            lleno = i < self.intentos
            pygame.draw.circle(surf, (255, 214, 90) if lleno else (70, 40, 44), (int(x), cy), 14)
            pygame.draw.circle(surf, (255, 255, 255), (int(x), cy), 14, 2)
        quedan = self.intentos
        txt = (f"{'Les' if los else 'Te'} queda{'n' if quedan > 1 else ''} {quedan} intento{'s' if quedan > 1 else ''}"
               if quedan else "No quedan intentos: el rumor gana")
        ui.text(surf, f, txt, (W // 2, cy + 34), 22, (240, 236, 226), False, "center")
        if self.t > ELIGE:
            que = "Volver a las teclas" if self.en_decide else "Reintentar esta fase"
            opciones = f"[ENTER] {que}      [ESC] Rendirse"
            ui.text(surf, f, opciones, (W // 2, cy + 78), 24, (255, 240, 210), True, "center")

    def draw_overlay(self, surf):
        if not self.activa and self.flash <= 0 and not self.quiebre:
            return
        f, W, H = self.play.app.fonts_menu, S.WIDTH, S.HEIGHT
        alto = int(64 * self.barras) if self.activa else 0
        if alto > 0:
            pygame.draw.rect(surf, (0, 0, 0), (0, 0, W, alto))
            pygame.draw.rect(surf, (0, 0, 0), (0, H - alto, W, alto))
            if self.barras > 0.6 and self.subtitulo:
                con_barra = self.estado == "decide" and self.deci.con_barra
                ui.text(surf, f, self.subtitulo, (W // 2, H - (17 if con_barra else alto // 2)), 20 if con_barra else 22,
                        (240, 236, 226), False, "center")
            if self.barras > 0.6 and self.estado in SALTABLES:
                ui.text(surf, self.play.fonts, "[ENTER] saltar", (W - 16, H - alto // 2), 13, (150, 150, 150), False,
                        "midright")
        if self.estado == "decide":
            self.deci.draw_hud(surf)
        if self.cartel:
            titulo, sub, t = self.cartel
            k = suave(t / 0.35) * min(1.0, (2.6 - t) / 0.4)
            if k > 0.02:
                banda = pygame.Surface((W, 128), pygame.SRCALPHA)
                banda.fill((12, 6, 4, int(175 * min(suave(t / 0.35), (2.6 - t) / 0.25, 1.0))))
                surf.blit(banda, (0, 72))
                tam = int(76 * (1.4 - 0.4 * suave(t / 0.35)))
                oro = any(p in titulo for p in ("SUPREMO", "DESMENTIDO"))
                col = (255, 214, 90) if oro else (255, 150, 70)
                ui.text(surf, f, titulo, (W // 2, 124), tam, col, True, "center")
                if k > 0.6:
                    ui.text(surf, f, sub, (W // 2, 178), 24, (240, 236, 226), False, "center")
        if self.estado == "caido":
            self._pantalla_derrota(surf, f, W, H)
        if self.estado == "rebobina":
            k = min(1.0, self.t / REBOBINA)
            surf.fill((255, 175, 175), special_flags=pygame.BLEND_RGB_MULT)
            TR.vhs(surf, self.play.fonts, self.t, k, 0)
            pygame.draw.rect(surf, (0, 0, 0), (W - 330, 0, 330, 40))
            ui.text(surf, self.play.fonts, f"INTENTO {self.derrotas + 1}/{S.FINAL_INTENTOS}", (W - 24, 6), 26,
                    (255, 140, 120), True, "topright")
        if self.negro > 0:
            velo = pygame.Surface((W, H))
            velo.set_alpha(int(255 * self.negro))
            surf.blit(velo, (0, 0))
        if self.quiebre:
            self.quiebre.dibujar(surf)
        if self.flash > 0:
            velo = pygame.Surface((W, H), pygame.SRCALPHA)
            velo.fill((255, 255, 255, int(255 * min(1.0, self.flash / 0.3))))
            surf.blit(velo, (0, 0))
