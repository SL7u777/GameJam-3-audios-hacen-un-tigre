"""Batalla final de la campaña, en la puerta del Rectorado.

Con las 3 fuentes, los monstruos del rumor tapan la puerta; el Tigre les cae encima, se los traga
y la pantalla se raja y se rompe (game/quiebre.py): la pelea es en la arena (game/arena.py), la misma
plaza convertida en otro espacio, con un cerco de audios. Tres audios hacen un tigre: con planchas le
rompes la guardia y con cada fuente oficial (una estocada) le quitas un audio. Hay tres cierres:
normal (las fuentes lo espantan), secreto (grupo de Rydel: decisiones y escapa malherido) y verdadero
(todas las misiones: Tigre Supremo, la gente que ayudaste entra a pelear, testimonios y la Espada completa).
Al volver al mapa, quien llega a la puerta entra al Rectorado en una última escena.
"""
import math
import random
from types import SimpleNamespace

import pygame

from . import content as C
from . import espada
from . import settings as S
from . import transiciones as TR
from . import ui
from .arena import Arena
from .decisiones import HOGAR, Decisiones, mezcla
from .engine3d import Camera, blit_billboard, draw_poly, draw_shadow, wall_quad
from .entities import Monster, Pickup, Student
from .misiones import NPC
from .quiebre import Quiebre
from .refuerzos import Hincha, Refuerzos
from .sprites import SOURCE_COLORS, salto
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
DUR = {"bloqueo": 3.4, "cae": 3.6, "cerco": 2.9, "fuente": 1.75, "escapa": 7.8, "levanta": 4.4, "viral": 10.6,
       "remate": 9.2}
REVIENTA = 0.8                    # en el remate: cuándo empieza a deshacerse
GUARDIA = 2.0                     # cuando cae el Tigre: desde cuándo se ponen en guardia
ESPERA_MAX = 5.0                  # cuánto espera la escena al compañero que viene de lejos
CARRERA, LEJISIMOS = 2.2, 1200.0   # el que viene lejos corre; si está lejísimos entra desde fuera de cuadro
SALTOS_HUYE = ((3.3, 0.5, (1470, 3520), 90), (3.9, 0.5, (1660, 3520), 110), (4.5, 0.6, (2100, 3500), 200))
ULTIMO = (0.45, 0.8, 1.25)        # final normal: se para rugiendo, salta y en el aire le estallan las 3 fuentes
PULSOS = (1.35, 1.8, 2.25)        # cada fuente le arranca un audio y lo encoge
SALTOS_HERIDO = ((2.0, 0.6, (1410, 3530), 40), (2.9, 0.6, (1520, 3525), 36), (3.9, 0.7, (2100, 3500), 210))
DESMIENTE = 1.8                   # tras estallar, cuándo sale el cartel ¡DESMENTIDO!
ALIADOS = (("bryan", (1105, 3578)), ("tesista", (1495, 3578)), ("willy", (1130, 3695)),
           ("clase", (1088, 3505)), ("clase", (1512, 3505)), ("clase", (1068, 3645)),
           ("darcy", (1470, 3695)), ("oyente", (1532, 3645)), ("oyente", (1185, 3470)))
# final verdadero: el Tigre Supremo los tumba de un rugido, se acerca y alza la garra para rematarlos; una pelota
# de Edy lo interrumpe y entra toda la gente que ayudaste. Mientras se levantan, le tiran cosas para distraerlo.
V_SUPREMO, V_CONTRA, V_EMPUJE, V_INTENTA = 1.2, 1.6, 2.15, 3.0
V_CAMINA, V_GARRA, V_PATEA, V_ENTRAN, V_LEVANTA, V_GUARDIA = 3.9, 5.2, 5.8, 6.25, 7.2, 9.0
LLEGADA = ((6.8, "lucia", "¡Traje a los encuestados!"), (7.5, "clase", "¡El grupo secreto, presente!"),
           (8.2, "darcy", "¡Apuesto por ustedes!"), (8.9, "willy", "¡Nadie se rinde!"))
FIESTA = 1.1                      # tras estallar: la gente corre a abrazarlos
HUECOS = (math.pi, 0.0)           # por dónde entran los aliados
RAJA = 0.55                       # lo que tarda en rajarse la pantalla antes de romperse
CORRE, TREPA, IMPACTO, SACA, RETIRO = 0.22, 0.5, 0.76, 1.1, 1.44   # estocada: corre, salta y cae montado,
                                                                     # canaliza el chute, lo clava y se baja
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
        self.liberados = []
        self.fragmentos, self.burbujas, self.vuelos, self.confeti = [], [], [], []
        self.cerco, self.huecos = 0.0, ()
        self.barras, self.flash = 0.0, 0.0
        self.cartel, self.subtitulo = None, None
        self.cam, self.rector = None, None
        self.verdadero, self.incompleta, self.en_decide, self.oscuro = False, False, False, 0.0
        self.herido, self.desde_escapa, self.x_tigre, self.faltan = False, [], HOGAR, []
        self.deci = Decisiones(self)
        self.ref = Refuerzos(self)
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
        self.espera = 0.0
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
        self.play.world.sin_letrero = self.activa and self.en_arena      # en la pelea mandan los carteles del rumor
        if not self.activa:
            return
        self.t_ant, self.t = self.t, self.t + dt
        self.flash = max(0.0, self.flash - dt)
        if self.tigre is not None:
            self.tigre.manotazo = max(0.0, getattr(self.tigre, "manotazo", 0.0) - dt)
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
            for e in self.play.monsters + ([] if self.estado == "bloqueo" else self.play.jugadores):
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
        if self.tigre is not None and self.estado in ("levanta", "remate"):
            self.tigre.mira = (0.0, 1.0)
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
            elif self.estado == "decide" and self.deci.foco:      # de cerca: se ve cómo se levanta o empuja
                meta = 2.4
            elif self._amenaza:                                 # se acerca a medida que el Tigre los acecha
                meta = 2.0 if self.t >= V_CAMINA + 0.5 else 1.7
            elif self.estado == "viral" and self.t >= V_ENTRAN:   # se abre para ver entrar a todos
                meta = 1.3
            elif self._fiestando:
                meta = 1.75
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
            if self.cine:                                   # en las cinemáticas no corre su update
                m.reaccion(dt)
            sx, sy, z = m.forma
            if m.rendido:
                m._rodilla_t = getattr(m, "_rodilla_t", 9.0) + dt
                c = m._rodilla_t
                if c < 0.4:                                 # cae de rodillas: se aplasta y rebota
                    k = math.sin(math.pi * c / 0.4)
                    sx, sy = sx * (1 + 0.16 * k), sy * (1 - 0.22 * k)
                r = math.sin(play.anim * 4.6)               # jadea
                sx, sy = sx * (1 - 0.02 * r), sy * (1 + 0.045 * r)
            if m is self.riendo and self.carcajada() is not None:   # una carcajada larga, de villano
                sx, sy = self._risa_escala(sx, sy)
            k = getattr(m, "aplasta", 0.0)
            sx, sy = sx * (1 + 0.1 * k), sy * (1 - 0.16 * k)
            if m.avisando:
                sx, sy = sx * 1.06, sy * 0.9
            elif not (m.rendido or m.salto or m.ataque):
                r = math.sin(play.anim * 3.2 + id(m) % 7)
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
            if getattr(m, "_en_aire", False) and not m.salto:          # aterriza: polvo, temblor y se agazapa
                play.effects.append({"type": "polvo", "x": m.x, "y": m.y, "t": 0.0})
                play.shake = max(play.shake, 0.2)
                m.aterriza = 0.3
            m.aterriza = max(0.0, getattr(m, "aterriza", 0.0) - dt)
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
    def guardia_t(self):
        """Segundos que llevan en guardia (en la escena en que cae el Tigre), o None."""
        if self.estado == "cae" and self.t >= GUARDIA:
            return self.t - GUARDIA
        if self.estado == "cerco":
            return DUR["cae"] - GUARDIA + self.t
        if self.estado == "viral" and self.t >= V_GUARDIA:
            return self.t - V_GUARDIA
        return None

    @property
    def pose_espada(self):
        """Fila de la hoja *_espada: alto, atrás (se prepara) o abajo (descargó el tajo)."""
        return self.deci.pose_espada if self.estado == "decide" else "frente"

    @property
    def empuna(self):
        """Los jugadores tienen los brazos en alto con la espada."""
        if self.estado == "decide":
            return self.deci.empunada
        return self.estado == "remate" and self.t < REVIENTA + ESTALLA

    @property
    def tope_camara(self):
        if self.brindis or (self.estado == "decide" and self.deci.foco) or self._amenaza or self._fiestando:
            return 3680.0
        return 3540.0

    @property
    def _amenaza(self):
        """El Tigre Supremo se acerca a rematarlos: la cámara se mete entre él y ustedes."""
        return self.estado == "viral" and V_EMPUJE + 0.3 <= self.t < V_ENTRAN + 0.4

    @property
    def _fiestando(self):
        return self.estado == "remate" and self.t > REVIENTA + ESTALLA + FIESTA

    def camara(self):
        return self.cam or VISTA_PELEA

    def _puesto(self, i):
        return (INICIO[0] + (i * 2 - 1) * 40, INICIO[1]) if self.play.coop else INICIO

    def _acercar_jugadores(self, dt):
        """Mientras la cámara mira la puerta, los jugadores bajan solos a la plaza; el que viene de lejos corre.
        Devuelve si ya llegaron todos."""
        play, listos = self.play, True
        for i, q in enumerate(play.jugadores):
            tx, ty = self._puesto(i)
            costado = 950 if q.x < 1300 else 1650
            if q.y < 3425 and 990 < q.x < 1610:          # detrás del Rectorado: primero lo rodea por un costado
                tx, ty = costado, q.y
            elif q.y < 3470 and not 990 < q.x < 1610:
                tx, ty = costado, 3530
            d = math.hypot(tx - q.x, ty - q.y)
            lejos = math.hypot(self._puesto(i)[0] - q.x, self._puesto(i)[1] - q.y) > 400
            lento, q.lento = q.lento, (CARRERA if lejos else 1.0)
            q.update(dt, ((tx - q.x) / d, (ty - q.y) / d) if d > 12 and q.caido <= 0 else (0, 0), play.world)
            q.lento = lento
            if lejos and q.caido <= 0 and play.rnd.random() < dt * 9:     # polvo de la carrera
                play.particulas.pasito(q.x, q.y)
            if d <= 12 and (tx, ty) == self._puesto(i):  # llegó: mira hacia la puerta (y al Tigre)
                q.mira = q.facing = (0.0, -1.0)
            elif q.caido <= 0:
                listos = False
        return listos

    def _traer_de_lejos(self):
        """Quien está lejísimos al empezar la cinemática entra corriendo desde fuera de cuadro: nunca aparece de golpe."""
        play = self.play
        for i, q in enumerate(play.jugadores):
            px, py = self._puesto(i)
            d = math.hypot(q.x - px, q.y - py)
            if d < LEJISIMOS:
                continue
            ux, uy = (q.x - px) / d, (q.y - py) / d
            for r in (900, 1050, 1200):                  # el punto más cercano a la plaza que no se vea
                x, y = play.world.nearest_free(px + ux * r, py + uy * r, q.radius)
                pr = play.cam.project(x, y, 0)
                if not pr or not (-80 < pr[0] < S.WIDTH + 80 and -80 < pr[1] < S.HEIGHT + 80):
                    q.x, q.y = x, y
                    q.riding = None
                    break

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
        if self._en(0.6):                                # la cámara ya se fue a la puerta
            self._traer_de_lejos()
        self._acercar_jugadores(dt)
        if self.t >= DUR["bloqueo"]:
            self._cambiar("cae")
            self.subtitulo = "¿Qué es esa sombra...?"

    def _cae(self, dt):
        play = self.play
        self._mirar(VISTA_PUERTA, dt, 2.0)
        if not self._acercar_jugadores(dt) and self.t >= GUARDIA - 0.05:
            self.espera += dt                            # se ponen en guardia juntos: esperan al que viene corriendo
            if self.espera < ESPERA_MAX:
                self.t = GUARDIA - 0.05
                self.t_ant = min(self.t_ant, self.t)
            else:
                self._entrar_jugadores()
        for m in self.muralla:
            m.anim_t += dt
        if self._en(0.7):
            for m in self.muralla[::2]:
                m.say("¿?", "monstruo", 0.9)
        if self._en(1.6):
            self._impacto()
        if self._en(GUARDIA):                           # cada uno se pone en guardia a su manera
            frases = {"chais": "¡Traigo las 3 fuentes!", "crackpi": "¡A darle, causa!"}
            for q in play.jugadores:
                q.mira = q.facing = (0.0, -1.0)
                if q.pj in frases:
                    q.say(frases[q.pj], "curado", 1.2)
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
        t.stun, t.espera, t.piso = 0.0, 0.6, t.max_hp * 2 / 3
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
        play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": False, "k": play._dano_tigre(t)})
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
        """Corre, salta y cae montado en el lomo del Tigre (que se echa de costado), canaliza la fuente en un
        chute (cuchillito de luz), se lo clava con las dos manos y se baja de una voltereta."""
        if self.estado != "rendido":
            return
        play, n, t = self.play, self.siguiente, self.tigre
        lado = 1 if p.x >= t.x else -1                   # el costado por el que llega
        frente = True                                    # siempre de frente: se ve mejor que montarlo de costado
        ancho = t.height * t.escala * 0.5
        alto = t.height * t.escala
        if frente:                                       # salta por encima de la cabeza y cae en el lomo
            x1, y1 = t.x + lado * 14, t.y + 74
            xm, ym = t.x, t.y + 2
            x2, y2 = play.world.nearest_free(t.x + lado * 70, t.y + 130, p.radius)
        else:
            x1, y1 = t.x + lado * (ancho + 26), t.y + 10      # despega al costado, por la cola
            xm, ym = t.x + lado * alto * 0.12, t.y + 3          # cae sobre el lomo
            x2, y2 = play.world.nearest_free(t.x + lado * (ancho + 120), t.y + 70, p.radius)
        if not en_cerco(x2, y2, p.radius + 8):
            x2, y2 = al_borde(x2, y2, p.radius + 8)
        self.estocada = {"p": p, "n": n, "x0": p.x, "y0": p.y, "x1": x1, "y1": y1, "xm": xm, "ym": ym, "x2": x2,
                         "y2": y2, "lado": lado, "frente": frente, "zc": alto * (0.6 if frente else 0.4),
                         "rastro": []}
        p.mira = p.facing = (float(-lado), 0.0)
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
        if self._en(IMPACTO):                      # se lo clava: casi se congela todo
            n = self.siguiente
            self.usadas.append(n)
            e = self.estocada
            lado = e["lado"] if e else 1
            if not e:                                  # montado, la herida brilla sola en el lomo
                self.tajo = {"x": t.x, "y": t.y + 1, "z": t.height * 0.4, "col": SOURCE_COLORS[n], "t": 0.0,
                             "chico": True}
            self.flash, self.congela, play.shake = 0.06, 0.14, 0.6
            t.flash, t._golpe = 0.12, 0.3
            t.dolor, t.blanco, t.respingo, t.golpe_dir = 1.0, 0.08, 0.45, (float(-lado), 0.0)
            t.escala = max(0.7, t.escala - 0.1)
            sale = -lado * t.height * t.escala * (0.45 if e and e["frente"] else 0.6)   # lejos de quien lo monta
            self.burbujas.append({"x": t.x + sale, "y": t.y, "t": 0.0, "n": len(self.usadas), "roto": True,
                                  "dx": sale * 0.4})
            play.effects.append({"type": "polvo", "x": t.x, "y": t.y, "t": 0.0})
            play.float_text(t.x + sale, t.y, t.height + 40, "¡-1 AUDIO!", (140, 230, 255))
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
            self.play.app.musica.poner("supremo")
        elif self.incompleta:
            self.subtitulo = "¿Se levanta otra vez...?"
            self._cambiar("levanta")
        else:
            self._a_escapa(False)

    def _animar_estocada(self):
        """Corre, salta con el chute en alto, cae montado en el lomo del Tigre echado, lo alza mientras canaliza la
        fuente, se lo clava con las dos manos y se baja de una voltereta."""
        e, tt = self.estocada, self.t
        p, lado, zc = e["p"], e["lado"], e["zc"]
        vista_monta = 0 if e["frente"] else lado          # 0: de frente (la fila «frente» de la hoja)
        p.mira = p.facing = (0.0, -1.0) if e["frente"] else (float(-lado), 0.0)
        if tt < CORRE:                                 # corre al costado
            k = suave(tt / CORRE)
            p.x, p.y = e["x0"] + (e["x1"] - e["x0"]) * k, e["y0"] + (e["y1"] - e["y0"]) * k
            p.andando = True
            p.anim_t += 1 / 30
            p.pose = {"z": 0.0, "sx": 1.04, "sy": 0.96, "ang": lado * 6}
        elif tt < TREPA:                               # salta en arco con el chute en alto
            k = (tt - CORRE) / (TREPA - CORRE)
            p.andando = False
            p.x, p.y = e["x1"] + (e["xm"] - e["x1"]) * suave(k), e["y1"] + (e["ym"] - e["y1"]) * k
            p.pose = {"monta": 0, "lado": vista_monta, "z": zc * suave(k) + 46 * math.sin(math.pi * k),
                      "ang": (0 if e["frente"] else lado * 10) * math.sin(math.pi * k)}
        elif tt < IMPACTO:                             # montado: alza el chute mientras canaliza la fuente
            k = (tt - TREPA) / (IMPACTO - TREPA)
            p.x, p.y = e["xm"], e["ym"]
            cae = max(0.0, 1 - k / 0.3)                # amortigua la caída
            p.pose = {"monta": 1, "lado": vista_monta, "z": zc - 4 * cae, "sx": 1 + 0.1 * cae, "sy": 1 - 0.12 * cae,
                      "ang": 0 if e["frente"] else -lado * 6 * suave(k)}
        elif tt < SACA:                                # se lo clava con todo el cuerpo
            k = (tt - IMPACTO) / (SACA - IMPACTO)
            p.x, p.y = e["xm"], e["ym"]
            empuje = math.sin(math.pi * min(1.0, k * 3))
            p.pose = {"monta": 2, "lado": vista_monta, "z": zc - 3 * empuje,
                      "ang": 0 if e["frente"] else lado * (14 - 6 * k), "sx": 1 + 0.06 * empuje,
                      "sy": 1 - 0.06 * empuje}
        elif tt < RETIRO:                              # se baja de una voltereta hacia atrás
            k = (tt - SACA) / (RETIRO - SACA)
            s = suave(k)
            p.x, p.y = e["xm"] + (e["x2"] - e["xm"]) * s, e["ym"] + (e["y2"] - e["ym"]) * s
            p.pose = {"z": zc * (1 - k) + 70 * math.sin(math.pi * k), "ang": -360 * s * lado}
        elif tt < RETIRO + 0.14:
            k = (tt - RETIRO) / 0.14
            p.x, p.y = e["x2"], e["y2"]
            p.pose = {"z": 0.0, "sx": 1 + 0.12 * (1 - k), "sy": 1 - 0.16 * (1 - k)}
        else:
            p.pose = None
        if p.pose and p.pose.get("z", 0) > 4 and (CORRE <= tt < TREPA or tt >= SACA):
            e["rastro"] = (e["rastro"] + [(p.x, p.y, p.pose.get("z", 0.0))])[-9:]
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
        m.espera, m.pausa, m.furia = 0.4, 0.5, True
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
        t.stun, t.espera, t.pausa = 0.0, 0.5, 0.8
        play.monsters.append(t)
        play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": False, "k": play._dano_tigre(t)})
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
        m.del_publico, m.caza, m.warned, m.espera = True, True, True, 0.3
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
            self.tigre.alza = self.tigre.garra = False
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
        return sx * (1 + 0.03 * r * a), sy * (1 - 0.04 * r * a + 0.02)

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
            t.stun, t.espera = 0.0, 1.2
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
        self.subtitulo = None
        self.faltan = [n for n, hecho in (("Edy", self.play.misiones.bryan_estado == "ayuda"),
                                          ("Danna", self.play.misiones.tesista_estado in ("camina", "listo")),
                                          ("Darcy", self.play.misiones.darcy_estado == "informa")) if not hecho]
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
        if not herido and self.t < saltos[0][0]:
            self._ultimo_ataque()
        elif self.t < saltos[0][0]:                    # retrocede
            t.x, t.y = mezcla(self.x_tigre, HOGAR, suave(self.t / 0.6))
            if herido:
                t.dolor = max(t.dolor, 0.15)
            t.aplasta = 0.4 + 0.3 * math.sin(self.t * (26 if herido else 14))
            if herido:
                t.tinte_brillo = (255, 70, 50)
                t.brillo = 0.22 + 0.18 * math.sin(self.t * 18)
                t.temblor = 0.7
        if herido:
            t.glitch = 0.3 + 0.15 * math.sin(self.t * 9)
            if self.t > 1.8 and int(self.t * 5) != int(self.t_ant * 5):        # se le van cayendo audios
                self.burbujas.append({"x": t.x + random.uniform(-40, 40), "y": t.y, "t": 0.0, "n": 0, "roto": True,
                                      "cae": t.vuelo + 70})
        if herido and self._en(0.35):
            t.say("¡AAARGH...! ¡ESTO NO SE QUEDA ASÍ!", "tigre", 1.2)
            play.audio.play("tiger")
            t.escala = max(0.75, t.escala - 0.25)
        if not herido and self._en(2.3):
            t.say("Mejor me voy... ¡pero volveré con más audios!", "tigre", 1.4)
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
            if herido and self.faltan:                  # la pista para rejugar: qué verdad faltó
                nombres = self.faltan[0] if len(self.faltan) == 1 else \
                    ", ".join(self.faltan[:-1]) + " y " + self.faltan[-1]
                self.subtitulo = f"A la espada le faltó la verdad de {nombres}: el rumor sigue vivo."
            else:
                self.subtitulo = ("La verdad quedó incompleta: el rumor sigue vivo." if herido else
                                  "El Tigre se retiró, pero los audios siguen por ahí.")
            self.ref.levantar_todos()
            for q in play.jugadores:
                q.say("¡Se fue!" if not herido else "¡Se escapó!", "curado", 1.4)
            play.audio.play("win")
        if not herido and self.t > saltos[-1][0] + saltos[-1][1] + 0.3:     # saltan de alegría
            for i, q in enumerate(play.jugadores):
                u = self.t - saltos[-1][0] - saltos[-1][1] - 0.3 - i * 0.12
                f, z = salto(u, 20)
                q.pose = {"z": z, "festeja": f} if u > 0 else None
            if int(self.t * 3) != int(self.t_ant * 3):
                self._festejo()

    def _ultimo_ataque(self):
        """Final normal: se para rugiendo y salta sobre ellos, pero las tres fuentes que le clavaron reaccionan
        juntas dentro de él: se congela en el aire, cae, y cada una le arranca un audio hasta dejarlo chiquito."""
        play, t, tt = self.play, self.tigre, self.t
        qs = play.jugadores
        cx, cy = sum(q.x for q in qs) / len(qs), sum(q.y for q in qs) / len(qs)
        cima = mezcla(self.x_tigre, (cx, cy - 72), 0.55)
        a0, a1, a2 = ULTIMO
        t.mira = (0.0, 1.0)
        if tt < a0:                                     # se para, furioso
            t.aplasta = -0.5 * suave(tt / a0)
            if self._en(0.1):
                t.say("¡NO ME VAN A GANAR!", "tigre", 1.0)
                play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": True})
                play.audio.play("tiger")
        elif tt < a1:                                   # salta sobre ellos...
            k = (tt - a0) / (a1 - a0)
            t.aplasta = 0.0
            t.x, t.y = mezcla(self.x_tigre, cima, suave(k))
            t.vuelo = math.sin(math.pi * 0.5 * k) * 80
        elif tt < a2:                                   # ...se congela en el aire y cae, retorciéndose
            k = (tt - a1) / (a2 - a1)
            t.x, t.y = cima
            t.vuelo = 80 * (1 - suave(k)) if k > 0.3 else 80
            t.temblor = 0.8
        else:
            t.vuelo, t.temblor = 0.0, max(0.0, 0.5 - (tt - a2))
            t.aplasta = 0.25 + 0.2 * math.sin(tt * 14)
        if self._en(a1):
            self.congela, self.flash, play.shake = 0.3, 0.2, 0.7
            t.dolor, t.blanco = 1.0, 0.1
            t.say("¡¿QUÉ ME PASA?!", "tigre", 1.3)
            play.audio.play("estocada")
            play.audio.play("gong")
        if self._en(a2):
            play.effects.append({"type": "polvo", "x": t.x, "y": t.y, "t": 0.0})
            play.shake = max(play.shake, 0.5)
            play.audio.play("derrumbe")
        for i, h in enumerate(PULSOS):                  # cada fuente le arranca un audio y lo encoge
            if self._en(h):
                t.escala = max(0.38, t.escala * 0.74)
                t.respingo, t.golpe_dir, t.dolor = 0.3, (0.0, -1.0), 0.6
                self.flash = 0.1
                self.burbujas.append({"x": t.x, "y": t.y, "t": 0.0, "n": i + 1, "roto": True,
                                      "dx": (-140.0, 140.0, 0.0)[i]})
                play.audio.play("cure")
                play.audio.play("hit")
        if self._en(PULSOS[-1] + 0.35):
            self.subtitulo = "Las tres fuentes que le clavaste lo desinflaron."
            t.say("¡Mejor me voy... pero volveré con más audios!", "tigre", 1.6)
            for q in qs:
                q.say("¡Se encogió!" if q is qs[0] else "¡Mira qué chiquito!", "curado", 1.2)

    def _tres_luces(self, surf):
        """Las tres fuentes reaccionan dentro del Tigre: rayos de su color que giran y laten en cada pulso."""
        tt = self.t
        base = min(1.0, (tt - ULTIMO[1]) / 0.2)
        apaga = max(0.0, min(1.0, (PULSOS[-1] + 0.6 - tt) / 0.4))
        self._rayos(surf, base, apaga, [max(0.0, 1 - abs(tt - p) / 0.2) for p in PULSOS], 0.9 + 0.3 * base)

    def _luces_absorbidas(self, surf):
        """Final secreto: las tres fuentes se le encienden, titilan y el Tigre se las traga (los rayos se retraen)."""
        tt = self.t
        base = min(1.0, (tt - 0.15) / 0.15)
        titila = 0.55 + 0.45 * math.sin(tt * 47) if tt > 0.45 else 1.0
        apaga = max(0.0, min(1.0, (0.95 - tt) / 0.5)) * titila
        self._rayos(surf, base, apaga, [0.0, 0.0, 0.0], 1.1 - 0.8 * suave((tt - 0.45) / 0.5))

    def _tarjeta_faltan(self, surf):
        """Final secreto: las caras de quienes ayudaste (encendidas) y de quienes faltaron (grises, con «?»)."""
        from .guia import imagen
        play, f = self.play, self.play.app.fonts_menu
        k = suave((self.t - SALTOS_HERIDO[-1][0] - SALTOS_HERIDO[-1][1] - 0.6) / 0.4)
        if k <= 0:
            return
        caja = pygame.Rect(0, 0, 420, 150)
        caja.center = (S.WIDTH // 2, int(S.HEIGHT * 0.6 + 20 * (1 - k)))
        capa = pygame.Surface(caja.size, pygame.SRCALPHA)
        pygame.draw.rect(capa, (16, 10, 24, int(215 * k)), capa.get_rect(), border_radius=16)
        pygame.draw.rect(capa, (176, 206, 255, int(255 * k)), capa.get_rect(), 2, border_radius=16)
        surf.blit(capa, caja)
        ui.text(surf, f, "Para la verdad completa faltó:" if self.faltan else "La verdad completa",
                (caja.centerx, caja.y + 12), 18, (220, 230, 255), True, "midtop")
        for i, (clave, nombre) in enumerate((("edy", "Edy"), ("danna", "Danna"), ("darcy", "Darcy"))):
            falta = nombre in self.faltan
            x = caja.x + 80 + i * 130
            img = imagen(play.sprites, clave, 64, gris=falta)
            if img is not None:
                img = img.copy()
                img.set_alpha(int(255 * k))
                surf.blit(img, img.get_rect(center=(x, caja.y + 76)))
            if falta:
                ui.text(surf, f, "?", (x, caja.y + 76), 40, (255, 214, 90), True, "center")
            ui.text(surf, f, nombre, (x, caja.y + 120), 16, (150, 150, 160) if falta else (180, 255, 200), True,
                    "midtop")

    def _rayos(self, surf, base, apaga, golpes, largo_k):
        t = self.tigre
        r = getattr(t, "_rect", None) if t is not None else None
        if r is None or base <= 0 or apaga <= 0:
            return
        tt = self.t
        cx, cy = r.centerx, r.centery
        largo = max(r.w, r.h) * largo_k
        capa = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        puntas = []
        for j, n in enumerate(FUENTES):
            col = SOURCE_COLORS[n]
            golpe = golpes[j]
            a = -math.pi / 2 + j * math.tau / 3 + tt * 1.8
            px, py = cx + math.cos(a) * largo * 0.62, cy + math.sin(a) * largo * 0.45
            puntas.append((px, py))
            ancho = int(6 + 10 * golpe)
            alfa = int((150 + 100 * golpe) * base * apaga)
            pygame.draw.line(capa, (*col, alfa), (cx, cy), (px, py), ancho)
            pygame.draw.line(capa, (255, 255, 255, alfa), (cx, cy), (px, py), max(1, ancho // 3))
            pygame.draw.circle(capa, (*col, alfa), (int(px), int(py)), int(10 + 14 * golpe))
        if len(puntas) == 3:
            pygame.draw.lines(capa, (255, 255, 240, int(120 * base * apaga)), True, puntas, 2)
        surf.blit(capa, (0, 0))
        for j, n in enumerate(FUENTES):                 # el logo de cada fuente en su punta
            img = pygame.transform.smoothscale(self.play.sprites.sources[n], (22, 22))
            img.set_alpha(int(255 * base * apaga))
            surf.blit(img, img.get_rect(center=(int(puntas[j][0]), int(puntas[j][1]))))

    def _levanta(self, dt):
        """Final secreto: tras las 3 fuentes el Tigre se vuelve a parar, y llega Willy."""
        play, t = self.play, self.tigre
        self._mirar(VISTA_CINE, dt, 2.0)
        t.x, t.y = mezcla((t.x, t.y), HOGAR, min(1.0, dt * 3))
        if self.t < 0.9:
            t.temblor = 0.8
        if self._en(0.15):                              # las tres fuentes se encienden en sus heridas...
            self.flash = 0.12
            play.audio.play("cure")
        if self._en(0.5):                               # ...pero las absorbe
            t.say("¡Tres fuentes no me bastan!", "tigre", 0.9)
            play.audio.play("monster")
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
            self.ref.empezar()                          # entran corriendo y se le van encima
            play.audio.play("gong")
        if self.t > 1.6:
            self.ref.update(dt)
        if self._en(2.3):
            self._aliado("clase").say("¡El grupo secreto, presente!", "curado", 1.2)
        if self._en(3.0):
            self._aliado("willy").say("¡Te cubrimos, Chais!", "curado", 1.3)
            self.subtitulo = "El grupo de Rydel vino a pelear contigo."
        if self._en(3.6):
            self.cartel = ["¡EL GRUPO SECRETO!", "Pocos, pero de verdad", 0.0]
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
        t.dolor = max(t.dolor, 0.15)
        t.tinte_brillo = (255, 214, 90) if oro else (200, 225, 255)
        t.brillo = min(0.85, 0.15 + 0.55 * s / ESTALLA + 0.12 * math.sin(s * 20))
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
                s.fest0 = self.t + 0.3 + play.rnd.uniform(0, 0.5)
                play.students.append(s)
                self.liberados.append(s)
            play.stats["monstruos"] += 1
        self.publico = []
        play.monsters = [m for m in play.monsters if m is self.tigre]
        play.audio.play("cure")

    def _festejan_liberados(self):
        """Los que eran monstruos del público saltan de alegría mirando a los héroes."""
        play = self.play
        cx = sum(q.x for q in play.jugadores) / len(play.jugadores)
        cy = sum(q.y for q in play.jugadores) / len(play.jugadores)
        for s in self.liberados:
            u = self.t - s.fest0
            s.festeja_f, s.brinco = salto(u, 12) if u > 0 else (None, 0.0)
            n = math.hypot(cx - s.x, cy - s.y) or 1
            s.mira, s.andando = ((cx - s.x) / n, (cy - s.y) / n), False

    def _terminar(self):
        """La arena se raja y se rompe: detrás está el mapa de siempre, frente a la puerta."""
        for e in self.liberados + [a["e"] for a in self.aliados]:
            e.festeja_f, e.brinco = None, 0.0
        self.liberados = []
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
        """El Tigre se traga todo el rumor (Tigre Supremo). Chais (y Crackpi) le saltan encima, pero los barre de un
        zarpazo: quedan en el piso, las piernas les fallan y el Tigre va a rematarlos. Un pelotazo de Edy lo
        interrumpe y entra toda la gente que ayudaste (y futbolistas) a pelear mientras se levantan."""
        play, t, tt = self.play, self.tigre, self.t
        if self._amenaza:                                  # de perfil: ellos en el piso y el Tigre acercándose
            cx, cy = self._caida(0)
            self._mirar((CENTRO[0], (cy + t.y) / 2 - 30), dt, 2.4)
        else:
            self._mirar(VISTA_CINE, dt, 2.0)
        if V_CONTRA <= tt < V_ENTRAN + 0.9:                # mira a quienes va a rematar
            qs = play.jugadores
            dx = sum(q.x for q in qs) / len(qs) - t.x
            dy = sum(q.y for q in qs) / len(qs) - t.y
            d = math.hypot(dx, dy) or 1.0
            t.mira = (dx / d, dy / d)
        else:
            t.mira = (0.0, 1.0)
        t.vuelo = 0.0
        if self._en(V_EMPUJE - 0.1):
            self.cartel = None
        if tt < V_SUPREMO:
            t.x, t.y = mezcla((t.x, t.y), HOGAR, min(1.0, dt * 3))
            t.brillo = 0.3 + 0.22 * math.sin(tt * 12)
        else:
            t.brillo = max(0.0, 0.7 * (1 - (tt - V_SUPREMO) / 0.5))
        if self._en(0.05):
            for i in range(8):                          # los audios del cerco vuelan hacia él
                x, y = al_borde(CENTRO[0] + math.cos(i * math.tau / 8), CENTRO[1] + math.sin(i * math.tau / 8), 20)
                self.fragmentos.append({"x": x, "y": y, "t": -i * 0.04})
        if self._en(0.25):
            t.say("¡REENVIADO MUCHAS VECES!", "tigre", 1.6)
        if self._en(V_SUPREMO):
            self._volver_viral()
            play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": True})
            play.audio.play("wave")
        if self._en(V_EMPUJE):                          # los barre de un zarpazo
            t.manotazo = 0.5
            t.say("¡APÁRTENSE!", "tigre", 1.0)
            self.flash, play.shake = 0.12, 0.8
            play.audio.play("tiger")
            play.audio.play("hit")
        self._derribados(dt)
        if V_CAMINA <= tt < V_GARRA:                    # se acerca despacio, disfrutándolo
            t.x, t.y = mezcla(HOGAR, self._acecho(), suave((tt - V_CAMINA) / (V_GARRA - V_CAMINA)))
            t.andando = True
            t.anim_t += dt * 0.7
            if int(tt * 2.2) != int(self.t_ant * 2.2):
                play.shake = max(play.shake, 0.18)
                play.audio.play("monster", 0.5)
        if self._en(V_CAMINA + 0.15):
            self.subtitulo, self.cartel = None, None
            t.say("¡SE ACABÓ, VERIFICADORES!", "tigre", 1.3)
        if self._en(V_GARRA - 0.5):
            self._crear_aliados(adentro=False)          # afuera del cerco, todavía no se ven
        if self._en(V_GARRA):                           # alza la garra para el tajo final
            t.andando, t.garra, t.parpadeo = False, True, True
            play.audio.play("tiger")
            play.shake = max(play.shake, 0.4)
        if V_GARRA <= tt < V_PATEA + 0.45:
            t.escala += (1.48 - t.escala) * min(1.0, dt * 4)
        if self._en(V_PATEA):
            self._patear_pelota()
        if self._en(V_PATEA + 0.1):                    # la pelota atraviesa el cerco y lo rompe
            self.huecos = (math.pi,)
            play.effects.append({"type": "polvo", "x": al_borde(CENTRO[0] - 999, CENTRO[1])[0], "y": CENTRO[1],
                                 "t": 0.0})
            play.audio.play("vidrio")
        if self._en(V_ENTRAN):
            self.huecos = HUECOS
            for lado in (-999, 999):
                play.effects.append({"type": "polvo", "x": al_borde(CENTRO[0] + lado, CENTRO[1])[0], "y": CENTRO[1],
                                     "t": 0.0})
            play.audio.play("gong")
            play.shake = max(play.shake, 0.4)
            self.subtitulo = "¡Pero no están solos!"
            play.app.musica.poner("rendirse")
            self.x_tigre = (t.x, t.y)
            self.ref.empezar()                          # corren a rodearlo y a pegarle
            hincha = next((a["e"] for a in self.aliados if a["rol"] == "futbolista"), None)
            if hincha:
                hincha.say("¡Vamos, equipo!", "curado", 1.2)
        if self._en(V_ENTRAN + 1.0):
            self.cartel = ["¡REFUERZOS!", "Todos los que ayudaste vienen a pelear", 0.0]
        if tt > V_ENTRAN:                               # retrocede sacudiendo la cabeza
            t.x, t.y = mezcla(self.x_tigre, HOGAR, suave((tt - V_ENTRAN) / 0.9))
            t.escala += (1.35 - t.escala) * min(1.0, dt * 3)
            self.ref.update(dt)
        for hito, rol, frase in LLEGADA:
            if self._en(hito):
                self._aliado(rol).say(frase, "curado", 1.1)
                play.audio.play("pickup")
        if self._en(V_GUARDIA):
            self.subtitulo = "¡Todos juntos contra el Tigre Supremo!"
        if self.t >= DUR["viral"]:
            self._a_decide()

    def _caida(self, i):
        """Dónde queda cada uno tras el zarpazo: delante del Tigre, de frente a la cámara."""
        n = len(self.play.jugadores)
        px, py = self.deci.puesto(i)
        return px + (i * 2 - 1) * 14 * (n - 1), py + 34

    def _acecho(self):
        """Hasta dónde se acerca el Tigre para rematarlos: justo delante de ellos, para alzar la garra."""
        qs = [self._caida(i) for i in range(len(self.play.jugadores))]
        return sum(x for x, _ in qs) / len(qs), qs[0][1] - 88

    def _derribados(self, dt):
        """Final verdadero (como el boceto de Isaac): corren a contraatacar, el zarpazo los manda volando, quedan
        boca abajo, se ponen a gatas sin poder pararse y el Tigre se acerca a rematarlos. Tras el pelotazo de Edy se
        levantan, vuelven a su sitio y se ponen en guardia."""
        play, tt, t = self.play, self.t, self.tigre
        n = len(play.jugadores)
        if self._en(V_CONTRA):
            self.desde_escapa = [(q.x, q.y) for q in play.jugadores]
            play.jugadores[0].say("¡Todavía no!" if n == 1 else "¡Juntos, Crackpi!", "curado", 0.9)
        if self._en(V_INTENTA + 0.8):
            self.subtitulo = "Ya no puede ni pararse..." if n == 1 else "Ya no pueden ni pararse..."
        if self._en(V_LEVANTA + 0.1):
            play.jugadores[0].say("¡Gracias, Edy!" if n == 1 else "¡Arriba, Crackpi!", "curado", 1.1)
        for i, q in enumerate(play.jugadores):
            px, py = self.deci.puesto(i)
            caida = self._caida(i)
            golpe = (t.x + (i - (n - 1) / 2) * 50, t.y + 66)
            q.andando = False
            if tt < V_CONTRA:                           # aguantan, mirándolo
                if tt < V_SUPREMO:
                    continue
                dx, dy = t.x - q.x, t.y - q.y
                d = math.hypot(dx, dy) or 1.0
                q.mira = q.facing = (dx / d, dy / d)
            elif tt < V_EMPUJE:                         # corren y le saltan encima
                k = (tt - V_CONTRA) / (V_EMPUJE - V_CONTRA)
                q.x, q.y = mezcla(self.desde_escapa[i], golpe, suave(k))
                q.andando = k < 0.65
                q.anim_t += dt * 1.6
                dx, dy = t.x - q.x, t.y - q.y
                d = math.hypot(dx, dy) or 1.0
                q.mira = q.facing = (dx / d, dy / d)
                q.pose = {"z": math.sin(math.pi * (k - 0.65) / 0.35) * 30} if k >= 0.65 else None
            elif tt < V_EMPUJE + 0.55:                  # el zarpazo lo manda volando, con cara de susto
                k = (tt - V_EMPUJE) / 0.55
                q.x, q.y = mezcla(golpe, caida, suave(k))
                q.pose = {"duele": 0, "lado": 0, "z": 18 + math.sin(math.pi * k) * 55 - 18 * k,
                          "ang": (1 if i else -1) * 18 * math.sin(math.pi * k)}
                if self._en(V_EMPUJE + 0.55):
                    for k_ in range(2):
                        play.effects.append({"type": "polvo", "x": caida[0] + k_ * 26, "y": caida[1], "t": 0.0})
                    play.audio.play("hit", 0.6)
                    play.shake = max(play.shake, 0.35)
            elif tt < V_INTENTA:                        # tirado en el piso, entre el polvo
                q.x, q.y = caida
                q.pose = {"sueno": 4}
            elif tt < V_LEVANTA:                        # a gatas: quiere pararse y no puede
                q.x, q.y = caida
                s = tt - V_INTENTA
                sy = 1.0
                if 0.55 <= s < 0.8:                     # lo intenta...
                    sy = 1 + 0.1 * suave((s - 0.55) / 0.25)
                elif 0.8 <= s < 1.05:                   # ...y se le doblan las piernas
                    sy = 1.1 - 0.2 * suave((s - 0.8) / 0.25)
                elif s >= 1.05:
                    sy = 0.92
                q.pose = {"duele": 1 if int(tt * 3.5) % 2 else 2, "lado": 0, "sy": sy, "sx": 2 - sy,
                          "ang": math.sin(tt * 30 + i) * (2.5 if s >= 1.05 else 0.0)}
                if int(tt * 2) != int(self.t_ant * 2):
                    play.effects.append({"type": "polvo", "x": q.x + 10, "y": q.y, "t": 0.0})
            elif tt < V_LEVANTA + 0.65:
                q.x, q.y = caida
                q.pose = Decisiones._levantarse(tt - V_LEVANTA, desde_sentado=True)
            elif tt < V_GUARDIA - 0.1:                  # vuelve caminando a su sitio
                q.pose = None
                d = math.hypot(px - q.x, py - q.y)
                q.update(dt, ((px - q.x) / d, (py - q.y) / d) if d > 6 else (0, 0), play.world)
                if d <= 6:
                    q.mira = q.facing = (0.0, -1.0)
            else:
                q.x, q.y = px, py
                q.pose = None
                q.mira = q.facing = (0.0, -1.0)

    def _marcas(self, surf):
        """Viñeta del boceto sobre la cabeza: «!?» al salir volando."""
        if self.estado != "viral":
            return
        tt = self.t
        for i, q in enumerate(self.play.jugadores):
            r = getattr(q, "_rect", None)
            if r is None:
                continue
            if V_EMPUJE <= tt < V_EMPUJE + 0.75:
                k = min(1.0, (tt - V_EMPUJE) / 0.12)
                ui.text(surf, self.play.fonts, "!?", (r.centerx + 6, r.top - 4 - 8 * k), int(16 + 6 * k),
                        (255, 250, 230), True, "midbottom")

    def _patear_pelota(self):
        """Edy, desde afuera del cerco: un pelotazo a la cara del Tigre que le corta el zarpazo."""
        play, t = self.play, self.tigre
        b = self._aliado("bryan")
        b.mira = (1.0, 0.0)
        b.patada = 0.0
        b.say("¡A ellos no los tocas!", "curado", 1.5)
        self.vuelos.append({"pelota": True, "x0": b.x, "y0": b.y, "x1": t.x, "y1": t.y, "z1": t.height * t.escala * 0.8,
                            "t": 0.0, "dur": 0.42, "al_llegar": self._pelotazo})
        play.audio.play("shoot")
        self.lento = 0.5

    def _pelotazo(self):
        play, t = self.play, self.tigre
        t.garra = t.parpadeo = False
        t.flash, t.blanco = 0.12, 0.12
        t.dolor, t.respingo, t.golpe_dir = 0.9, 0.5, (1.0, 0.0)
        t.say("¡¿AUCH?!", "tigre", 0.9)
        self.flash, play.shake = 0.12, 0.7
        play.audio.play("hit")
        play.float_text(t.x, t.y, t.height * t.escala + 20, "¡PELOTAZO!", (255, 240, 150))
        self.vuelos.append({"pelota": True, "x0": t.x, "y0": t.y, "x1": t.x + 160, "y1": t.y + 90,
                            "z0": t.height * t.escala * 0.8, "z1": 8, "t": 0.0, "dur": 0.7, "arco": 90})

    def apoyo(self, rol=None, a=None):
        """Alguien de la gente le tira algo al Tigre para distraerlo: Edy, la pelota; los demás, planchas.
        Solo en el final verdadero (en el secreto llega Willy solo)."""
        t = self.tigre
        if not (self.verdadero or self.incompleta) or not self.aliados or t is None:
            return
        if a is not None:
            pass
        elif rol is None:
            libres = [a for a in self.aliados if a["rol"] != "willy" and not a["e"].andando] or self.aliados
            self._apoyo_i = getattr(self, "_apoyo_i", -1) + 1
            a = libres[self._apoyo_i % len(libres)]
        else:
            a = next(a for a in self.aliados if a["rol"] == rol)
        e, play = a["e"], self.play
        d = math.hypot(t.x - e.x, t.y - e.y) or 1.0
        e.mira = ((t.x - e.x) / d, (t.y - e.y) / d)
        if a["rol"] in ("bryan", "futbolista"):
            e.patada = 0.0 if a["rol"] == "bryan" else None
            if a["rol"] == "futbolista":
                a["brinco"] = 0.0
            self.vuelos.append({"pelota": True, "x0": e.x, "y0": e.y, "x1": t.x, "y1": t.y,
                                "z1": t.height * t.escala * 0.6, "t": 0.0, "dur": 0.4, "al_llegar": self._le_dan,
                                "de": (e.x, e.y)})
        else:
            a["brinco"] = 0.0
            self.vuelos.append({"img": play.sprites.plancha_pack, "x0": e.x, "y0": e.y, "a": t, "t": 0.0, "dur": 0.5,
                                "alto": 16, "gira": True, "al_llegar": self._le_dan, "de": (e.x, e.y)})
        play.audio.play("shoot", 0.6)

    def _le_dan(self, v):
        """Le cae una plancha o la pelota: se sacude, se enoja y se le van papelitos."""
        play, t = self.play, self.tigre
        if t is None:
            return
        x0, y0 = v["de"]
        d = math.hypot(t.x - x0, t.y - y0) or 1.0
        t.respingo, t.golpe_dir = max(t.respingo, 0.25), ((t.x - x0) / d, (t.y - y0) / d * 0.5)
        play.sonar("hit", t.x, t.y)
        play.shake = max(play.shake, 0.12)
        for i in range(5):
            a = random.uniform(0, math.tau)
            self.confeti.append({"x": t.x, "y": t.y, "z": t.height * 0.6, "vx": math.cos(a) * 90,
                                 "vy": math.sin(a) * 50, "vz": random.uniform(80, 180), "r": i * 70, "t": 0.9,
                                 "oro": False})
        if random.random() < 0.35:
            t.say(random.choice(("¡GRR! ¿¡QUIÉN FUE!?", "¡DÉJENME!", "¡AY!")), "tigre", 0.8)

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
            if not self.verdadero and rol not in ("willy", "clase"):     # en el secreto: Willy y el grupo de Rydel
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
        if self.verdadero:                                  # Edy trae a unos futbolistas de la cancha
            for k in range(3):
                dest = play.world.nearest_free(1160 - k * 40, 3640 + k * 26, 12)
                pos = dest if adentro else play.world.nearest_free(CENTRO[0] - 400 - k * 30, 3590 + k * 22, 12)
                e = Hincha(*pos, k + 1)
                e.mira = (1.0, 0.0)
                self.aliados.append({"e": e, "rol": "futbolista", "dest": dest})

    def _caminar_aliados(self, dt):
        t = self.tigre
        for a in self.aliados:
            e, (tx, ty) = a["e"], a["dest"]
            if getattr(e, "patada", None) is not None:
                e.patada += dt
                if e.patada >= 0.3:
                    e.patada = None
            if a.get("brinco") is not None:            # lanza: un saltito
                a["brinco"] += dt
                e.brinco = math.sin(math.pi * min(1.0, a["brinco"] / 0.35)) * 12
                if a["brinco"] >= 0.35:
                    a["brinco"], e.brinco = None, 0.0
            if a.get("festeja") is not None:            # celebra: saltos seguidos
                a["festeja"] += dt
                if a["festeja"] > 0 and not e.andando:
                    e.festeja_f, e.brinco = salto(a["festeja"] + a.get("desfase", 0.0), 16)
                else:
                    e.festeja_f, e.brinco = None, 0.0
            d = math.hypot(tx - e.x, ty - e.y)
            e.andando = d > 4
            if e.andando:
                paso = min(d, 260 * dt)
                e.x, e.y = e.x + (tx - e.x) / d * paso, e.y + (ty - e.y) / d * paso
                e.mira = ((tx - e.x) / (d or 1), (ty - e.y) / (d or 1))
                e.anim_t += dt * 1.6
            elif a.get("festeja") is not None:
                q = min(self.play.jugadores, key=lambda q: math.hypot(q.x - e.x, q.y - e.y))
                n = math.hypot(q.x - e.x, q.y - e.y) or 1
                e.mira = ((q.x - e.x) / n, (q.y - e.y) / n)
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
            a["brinco"], a["e"].brinco, a["e"].patada, a["e"].festeja_f = None, 0.0, None, None
        self.huecos = HUECOS if self.verdadero else (math.pi,)
        self.vuelos, self.fragmentos, self.cinta = [], [], []
        self.cartel, t.speech = None, None
        t.x, t.y = HOGAR
        t.stun, t.ataque, t.salto, t.escala = 1e9, None, None, 1.35 if self.verdadero else 1.2
        t.rendido, t.temblor, t.aplasta, t.brillo = False, 0.0, 0.0, 0.0
        t.garra = t.parpadeo = t.andando = False
        for i, q in enumerate(play.jugadores):
            q.x, q.y = self.deci.puesto(i)
            q.pose, q.caido, q.andando = None, 0.0, False
            q.mira = q.facing = (0.0, -1.0)
        self.en_decide = True
        self._cambiar("decide")
        self.deci.empezar()

    def _decide(self, dt):
        foco = self.deci.foco
        if self.brindis:
            self._mirar((VISTA_CINE[0], self.tope_camara), dt, 5.0)
        elif foco:
            self._mirar((foco[0], foco[1] - 40), dt, 4.0)
        else:
            self._mirar(VISTA_CINE, dt, 2.5)
        if self.ref.activa:
            self.ref.update(dt)
        else:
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
        if self.ref.activa:
            self.ref.reiniciar()
        self._cambiar("decide")
        self.deci.empezar()
        play.app.musica.poner("rendirse" if self.verdadero else "tigre", forzar=True)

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

    def _fiesta(self):
        """Tras estallar el Tigre: todos corren a rodear a los héroes y Edy patea la pelota al cielo."""
        play = self.play
        self.ref.levantar_todos()
        cx = sum(q.x for q in play.jugadores) / len(play.jugadores)
        cy = sum(q.y for q in play.jugadores) / len(play.jugadores)
        n = len(self.aliados)
        for i, a in enumerate(self.aliados):
            u = (i + 0.5) / n                              # en arco detrás de ellos (hacia el Rectorado)
            ang = math.pi * (1.08 + 0.84 * u)
            a["dest"] = play.world.nearest_free(cx + math.cos(ang) * 150, cy + math.sin(ang) * 75, 12)
            a["festeja"] = -0.6 - 0.08 * i
        b = next((a["e"] for a in self.aliados if a["rol"] == "bryan"), None)
        if b is not None:
            b.patada = 0.0
            self.vuelos.append({"pelota": True, "x0": b.x, "y0": b.y, "x1": cx, "y1": cy - 30, "z1": 40, "t": 0.0,
                                "dur": 1.3, "arco": 420})
        for q in play.jugadores:
            q.say("¡LO LOGRAMOS!", "curado", 1.6)
        play.audio.play("pickup")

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
        if self._fiestando:                            # se acerca al grupo que festeja
            self._mirar((CENTRO[0], 3650), dt, 1.4)
        else:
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
            if self.verdadero:
                play.app.musica.poner("desmentido")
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
        if self._en(estalla + FIESTA):
            self._fiesta()
        self._festejan_liberados()
        if self.t > estalla + FIESTA + 0.9:            # saltan de alegría, a destiempo
            for i, q in enumerate(play.jugadores):
                u = self.t - estalla - FIESTA - 0.9 - i * 0.12
                f, z = salto(u, 22)
                q.pose = {"z": z, "festeja": f} if u > 0 else None
                q.mira = q.facing = (0.0, 1.0)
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
            if v.get("al_llegar") and v["t"] >= v["dur"]:
                llega = v.pop("al_llegar")
                if v.get("de"):
                    llega(v)
                else:
                    llega()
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
            rojo = self.rodillas < 2.2 and int(play.anim * 8) % 2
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
            col = (255, 40, 30) if int(play.anim * 12) % 2 else (255, 150, 60)
            play._circulo(x, y, S.RUGIDO_RADIO * 0.5, col, 3, surf)

    def _altura(self, i):
        a = i / BARRAS * math.tau
        if any(abs((a - h + math.pi) % math.tau - math.pi) < 0.3 for h in self.huecos):
            return 0.0
        lejos = abs(((a - math.pi / 2) + math.pi) % math.tau - math.pi) / math.pi   # 0 al sur, 1 al norte
        k = suave(self.cerco * 1.7 - lejos * 0.7)
        return 74 * k * (0.5 + 0.5 * abs(math.sin(self.play.anim * 5 + i * 0.9)))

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
            items.append((e.x, e.y, lambda s, c, a=a: self.ref.dibujar(s, c, a)))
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
            alto = h * (0.25 + 0.3 * abs(math.sin(j * 1.7 + self.play.anim * 8)))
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
        self._marcas(surf)
        self._saltos_top(surf, cam)
        for x, y, _, _, col, vida, tam, espera in self.pixeles:
            lado = max(1, int(tam * min(1.0, vida / 0.6)))
            pygame.draw.rect(surf, col, (int(x), int(y), lado, lado))
        if self.estado == "rendido" and t is not None:
            self._sudor(surf, cam, t)
        if self.estado == "cae" and 1.15 <= self.t < 1.6:
            k = (self.t - 1.15) / 0.45
            blit_billboard(surf, cam, sp.tiger_poses["salta"]["frente"][0], PUERTA[0], PUERTA[1], 560 * (1 - k) ** 2,
                           102)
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
            if t in play.monsters:
                self._heridas(surf, t)
        elif self.estado == "escapa" and self.herido and t in play.monsters:
            self._heridas(surf, t)
        elif self.estado == "escapa" and not self.herido and ULTIMO[1] <= self.t < PULSOS[-1] + 0.6:
            self._tres_luces(surf)
        elif self.estado == "levanta" and 0.15 <= self.t < 0.95:
            self._luces_absorbidas(surf)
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
                u = v["t"] / v["dur"]                     # la pelota va derecho, sin frenar
                x, y = v["x0"] + (v["x1"] - v["x0"]) * u, v["y0"] + (v["y1"] - v["y0"]) * u
                z0, z1 = v.get("z0", 10), v.get("z1", 10)
                z = z0 + (z1 - z0) * u + math.sin(math.pi * u) * v.get("arco", 30)
                draw_shadow(surf, cam, x, y, 5)
                play.misiones._bola(surf, cam, x, y, z, 9)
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
                y = pr[1] - 8 * abs(math.sin(play.anim * 4))
                img = sp.sources[self.siguiente]
                r = surf.blit(img, img.get_rect(midbottom=(int(pr[0]), int(y))))
                ui.text(surf, play.fonts, f"[{self._tecla()}] {self.siguiente}", (r.centerx, r.top - 2), 16,
                        SOURCE_COLORS[self.siguiente], True, "midbottom")

    def _heridas(self, surf, t):
        """Los tajos de la espada siguen brillando sobre el Tigre (azules si la espada quedó incompleta)."""
        r = getattr(t, "_rect", None)
        if r is not None:
            espada.tajos(surf, r, self.play.anim, (176, 206, 255) if self.incompleta else espada.ORO)

    def _tigre_img(self, t, cam, x, y, salta=False):
        sp = self.play.sprites
        hoja = sp.tiger_poses["salta"] if salta else sp.tiger_gestos["furia"] if t.furia else sp.tiger
        img = hoja["frente"][0]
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
                img, alto = self._tigre_img(e, cam, x, y, salta=True), e.height * e.escala * 0.9
            else:
                hoja, alto = s["img"]
                cuadro = 0 if hoja == "tiger" else int(s["t"] * 8) % 2
                img = (sp.tiger_poses["salta"] if hoja == "tiger" else getattr(sp, hoja))["frente"][cuadro]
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
            ph = (self.play.anim * 1.4 + i / 3) % 1.0
            lado = 1 if i % 2 else -1
            x = pr[0] + lado * (18 + 34 * ph) * pr[2]
            y = pr[1] - 26 * pr[2] + (-24 * ph + 70 * ph * ph) * pr[2]
            a = int(255 * (1 - ph))
            gota = pygame.Surface((10, 14), pygame.SRCALPHA)
            pygame.draw.circle(gota, (150, 210, 255, a), (5, 9), 4)
            pygame.draw.polygon(gota, (150, 210, 255, a), [(1, 8), (9, 8), (5, 0)])
            surf.blit(gota, (int(x) - 5, int(y) - 7))

    def _estocada_top(self, surf, cam):
        """El chute: la fuente gira en la mano alzada, se vuelve un cuchillito de luz y se clava en el lomo."""
        e, play = self.estocada, self.play
        if e and self.estado == "fuente":
            p, t, tt, lado = e["p"], self.tigre, self.t, e["lado"]
            col = SOURCE_COLORS[e["n"]]
            pts = [cam.project(x, y, z + p.height * 0.5) for x, y, z in e["rastro"]]
            pts = [q[:2] for q in pts if q]
            for i in range(1, len(pts)):
                pygame.draw.line(surf, col, pts[i - 1], pts[i], i)
            r = getattr(p, "_rect", None)
            cuadro = (p.pose or {}).get("monta")
            if r is not None and cuadro is not None and TREPA - 0.12 <= tt < SACA + 0.16:
                if e["frente"]:
                    fx, fy = (0.0, 0.05) if cuadro < 2 else (0.0, 0.66)
                else:
                    fx, fy = (-0.42, 0.14) if cuadro < 2 else (-0.16, 0.66)
                mano = (r.centerx + fx * r.w * lado, r.top + fy * r.h)
                esc = max(0.6, r.h / 70)
                chico = r.h / 210                            # un cuchillito, del largo del antebrazo
                u = (0.18 * lado, -1.0) if cuadro < 2 else (-0.12 * lado, 1.0)
                if e["frente"]:
                    u = (0.0, -1.0) if cuadro < 2 else (0.0, 1.0)
                n_ = math.hypot(*u)
                u = (u[0] / n_, u[1] / n_)
                if tt < IMPACTO:                             # en alto: la fuente gira, se encoge y nace la hoja
                    k = max(0.0, (tt - TREPA + 0.12) / (IMPACTO - TREPA + 0.12))
                    for i in range(8):
                        a = i * math.tau / 8 + tt * 9
                        r0 = (40 * (1 - k) + 6) * esc
                        pygame.draw.line(surf, (255, 255, 255), (mano[0] + math.cos(a) * r0, mano[1] + math.sin(a) * r0),
                                         (mano[0] + math.cos(a) * (r0 + 7 * esc), mano[1] + math.sin(a) * (r0 + 7 * esc)), 2)
                    if k < 0.75:
                        img = play.sprites.sources[e["n"]]
                        tam = max(4, int(img.get_width() * 0.55 * esc * (1 - k / 0.75)))
                        img = pygame.transform.rotate(pygame.transform.smoothscale(img, (tam, tam)), tt * 720)
                        surf.blit(img, img.get_rect(center=(int(mano[0]), int(mano[1]))))
                    espada.dibujar_chute(surf, mano, u, col, chico, suave((k - 0.25) / 0.6))
                    self._impregnar(surf, mano, u, chico, e["n"], col, suave((k - 0.55) / 0.35), tt,
                                    fluye=0.15 < k < 0.95)
                elif tt < SACA:                              # clavado en el lomo: la luz se escapa por la herida
                    espada.dibujar_chute(surf, mano, u, col, chico)
                    self._impregnar(surf, mano, u, chico, e["n"], col, 1.0, tt,
                                    destello=max(0.0, 1 - (tt - IMPACTO) / 0.15))
                    punta = 22 * max(1.0, 2.2 * chico)
                    herida = (mano[0] + u[0] * punta, mano[1] + u[1] * punta)
                    for i in range(8):
                        a = i * math.tau / 8 + tt * 3
                        largo = (14 + 12 * math.sin(tt * 30 + i)) * esc
                        pygame.draw.line(surf, (255, 255, 255), herida,
                                         (herida[0] + math.cos(a) * largo, herida[1] + math.sin(a) * largo * 0.7), 2)
                else:
                    k = (tt - SACA) / 0.16
                    espada.dibujar_chute(surf, mano, u, col, chico, 1 - k)
                    self._impregnar(surf, mano, u, chico, e["n"], col, 1 - k, tt)
            rt = getattr(t, "_rect", None)
            if rt is not None and IMPACTO <= tt < SACA + 0.35:   # el Tigre gruñe: marcas de enojo junto a la cabeza
                k = (tt - IMPACTO) / 0.15
                hx = rt.centerx - (rt.w * 0.3 if e["frente"] else lado * rt.w * 0.36)
                hy = rt.top + rt.h * (0.45 if e["frente"] else 0.22)
                for i, ang in enumerate((-2.2, -1.6, -1.0)):
                    a = ang if lado > 0 else math.pi - ang
                    l0, l1 = 10 + 4 * min(1.0, k), 20 + 6 * min(1.0, k)
                    pygame.draw.line(surf, (30, 20, 20), (hx + math.cos(a) * l0, hy + math.sin(a) * l0),
                                     (hx + math.cos(a) * l1, hy + math.sin(a) * l1), 4)
                    pygame.draw.line(surf, (255, 250, 240), (hx + math.cos(a) * l0, hy + math.sin(a) * l0),
                                     (hx + math.cos(a) * l1, hy + math.sin(a) * l1), 2)
        tj = self.tajo
        if tj:
            c = cam.project(tj["x"], tj["y"], tj["z"])
            if c:
                k = tj["t"] / 0.45
                chico = tj.get("chico")
                largo = (16 + 50 * suave(min(1.0, k * 2.5))) if chico else 60 + 220 * suave(min(1.0, k * 2.5))
                ancho = max(1, int((8 if chico else 12) * (1 - k)))
                for ang in (-0.55, 0.95):
                    dx, dy = math.cos(ang) * largo, math.sin(ang) * largo * 0.7
                    pygame.draw.line(surf, tj["col"], (c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy), ancho + 6)
                    pygame.draw.line(surf, (255, 255, 255), (c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy), ancho)
                pygame.draw.circle(surf, (255, 255, 255), (int(c[0]), int(c[1])), int((14 if chico else 20) + (50 if chico
                                   else 90) * k), max(1, int(6 * (1 - k))))

    def _impregnar(self, surf, mano, u, chico, fuente, col, nivel, tt, fluye=False, destello=0.0):
        """La fuente se impregna en el chute: su color corre por la hoja y su logo queda grabado, brillando."""
        kk = max(1.0, 2.2 * chico)
        largo = 21 * kk
        if fluye:                                        # chispas del color de la fuente que suben por la hoja
            for i in range(7):
                f = (tt * 2.6 + i / 7) % 1.0
                x, y = mano[0] + u[0] * largo * f, mano[1] + u[1] * largo * f
                pygame.draw.circle(surf, col, (int(x), int(y)), max(1, int(3 * kk * (1 - f) + 1)))
                pygame.draw.circle(surf, (255, 255, 255), (int(x), int(y)), max(1, int(1.2 * kk * (1 - f))))
        if nivel <= 0.02:
            return
        cx, cy = mano[0] + u[0] * largo * 0.55, mano[1] + u[1] * largo * 0.55
        tam = max(6, int(9 * kk * (1 + 0.5 * destello)))
        halo = pygame.Surface((tam * 3, tam * 3), pygame.SRCALPHA)
        pulso = 0.6 + 0.4 * math.sin(tt * 14)
        pygame.draw.circle(halo, (*col, int(110 * nivel * pulso + 120 * destello)), (tam * 3 // 2,) * 2, int(tam * 1.2))
        surf.blit(halo, halo.get_rect(center=(int(cx), int(cy))))
        logo = pygame.transform.smoothscale(self.play.sprites.sources[fuente], (tam, tam))
        logo.set_alpha(int(255 * nivel))
        surf.blit(logo, logo.get_rect(center=(int(cx), int(cy))))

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
        if self.estado == "escapa" and self.herido and self.tigre not in self.play.monsters:
            self._tarjeta_faltan(surf)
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
