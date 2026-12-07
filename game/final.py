"""Batalla final de la campaña, en la puerta del Rectorado.

Con las 3 fuentes, los monstruos del rumor tapan la puerta; el Tigre les cae encima, se los traga
y un cerco de audios encierra la plaza. Tres audios hacen un tigre: con planchas le rompes la guardia
y con cada fuente oficial le quitas un audio. En el final verdadero (Bryan, Lucía y el grupo de Rydel)
el Tigre se vuelve viral y llegan los aliados con un Hey Fit dorado.
"""
import math
from types import SimpleNamespace

import pygame

from . import content as C
from . import settings as S
from . import ui
from .engine3d import blit_billboard, draw_shadow
from .entities import Monster, Pickup, Plancha, Student
from .misiones import NPC, PELOTA_VEL
from .sprites import SOURCE_COLORS
from .world import GOAL

CENTRO = (1300, 3600)
RX, RY = 290, 190
PUERTA = (1300, 3470)
INICIO = (1300, 3730)
VISTA_PUERTA = (1300, 3480)
VISTA_PELEA = (1300, 3540)
FUENTES = ("ENFEN", "SENAMHI", "INDECI")
TITULARES = ("¡CIERRAN LA UNI!", "¡Ya es oficial!", "¡Me lo pasó mi tía!", "¡Reenvíalo a todos!")
CINE = ("bloqueo", "cae", "cerco", "fuente", "revienta", "viral", "remate", "caido")
SALTABLES = ("bloqueo", "cae", "cerco", "revienta", "viral", "remate")
DUR = {"bloqueo": 3.4, "cae": 3.6, "cerco": 2.2, "fuente": 1.5, "revienta": 4.6, "viral": 6.0, "remate": 5.0}
BARRAS = 64                       # barras de audio que forman el cerco
VERDE, CLARO = (70, 225, 160), (200, 255, 225)


def suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def en_cerco(x, y, margen=0.0):
    return ((x - CENTRO[0]) / (RX - margen)) ** 2 + ((y - CENTRO[1]) / (RY - margen)) ** 2 <= 1.0


def al_borde(x, y, margen=0.0):
    """Punto del cerco en la dirección de (x, y); margen positivo hacia adentro, negativo hacia afuera."""
    rx, ry = RX - margen, RY - margen
    dx, dy = (x - CENTRO[0]) / rx, (y - CENTRO[1]) / ry
    k = math.hypot(dx, dy) or 1.0
    return CENTRO[0] + dx / k * rx, CENTRO[1] + dy / k * ry


class Final:
    def __init__(self, play):
        self.play = play
        self.estado, self.t, self.t_ant = None, 0.0, 0.0
        self.tigre, self.fase, self.usadas = None, 0, []
        self.muralla, self.publico, self.aliados = [], [], []
        self.fragmentos, self.burbujas, self.vuelos, self.volea, self.confeti = [], [], [], [], []
        self.cerco, self.hueco = 0.0, None
        self.barras, self.flash = 0.0, 0.0
        self.cartel, self.subtitulo = None, None
        self.cam, self.rector = None, None
        self.verdadero, self.ritmo = False, {}
        self._giros, self.reponer_t, self.avisado = {}, 0.0, False

    # ------------------------------------------------------------------ estado
    @property
    def activa(self):
        return self.estado not in (None, "fin")

    @property
    def cine(self):
        return self.estado in CINE

    @property
    def pelea(self):
        return self.estado in ("pelea", "rendido", "equipo")

    @property
    def siguiente(self):
        return FUENTES[min(len(self.usadas), 2)]

    def _cambiar(self, estado):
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
            if m.tiger:
                continue                       # el Tigre que andaba suelto es el que va a caer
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

    # ------------------------------------------------------------------ actualización
    def update(self, dt):
        if not self.activa:
            return
        self.t_ant, self.t = self.t, self.t + dt
        self.flash = max(0.0, self.flash - dt)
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
        getattr(self, "_" + self.estado)(dt)

    def _mirar(self, destino, dt, vel):
        k = min(1.0, dt * vel)
        self.cam = (self.cam[0] + (destino[0] - self.cam[0]) * k, self.cam[1] + (destino[1] - self.cam[1]) * k)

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
        return S.TIGER_HP * S.FINAL_VIDA * (S.COOP_FINAL_VIDA if self.play.coop else 1.0)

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
            self._entrar_jugadores()
            play.audio.play("wave")
            self.subtitulo = "¡Un cerco de audios encierra la plaza!"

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
        self.cerco = min(1.0, self.t / 1.3)
        self._mirar(VISTA_PELEA, dt, 1.8)
        if self.t >= DUR["cerco"]:
            self._a_pelea()

    def _a_pelea(self):
        play, t = self.play, self.tigre
        self.cerco, self.fase, self.subtitulo = 1.0, 1, None
        t.stun, t.piso = 0.6, t.max_hp * 2 / 3
        for q in play.jugadores:
            q.ammo = max(q.ammo, S.PLAYER_MAX_AMMO)
        self._cambiar("pelea")
        play.toast("¡Rómpele la guardia al Tigre con planchas!", 3.5, (255, 200, 120))

    # ------------------------------------------------------------------ pelea
    def _pelea(self, dt):
        play, t = self.play, self.tigre
        self._mirar(VISTA_PELEA, dt, 3.0)
        self._contener()
        self._miedo_dorado(dt)
        self._reponer(dt)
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
        x, y = play.world.nearest_free(CENTRO[0] + math.cos(a) * RX * 0.55, CENTRO[1] + math.sin(a) * RY * 0.55, 14)
        b = play.rnd.uniform(0, math.tau)
        x0, y0 = CENTRO[0] + math.cos(b) * (RX + 70), CENTRO[1] + math.sin(b) * (RY + 70)
        self.vuelos.append({"img": play.sprites.plancha_pack, "x0": x0, "y0": y0, "a": SimpleNamespace(x=x, y=y),
                            "t": 0.0, "dur": 0.8, "alto": 18, "suelta": (x, y)})
        if not self.avisado:
            self.avisado = True
            play.toast("¡Desde afuera te tiran planchas! Recógelas.", 3, (200, 230, 255))

    def _rendido(self, dt):
        self._mirar(VISTA_PELEA, dt, 3.0)
        self._contener()
        self.tigre.stun = 1e9

    def _de_rodillas(self):
        play, t = self.play, self.tigre
        t.stun, t.ataque, t.salto = 1e9, None, None
        self._cambiar("rendido")
        play.audio.play("gong")
        play.shake = max(play.shake, 0.4)
        t.say("¡GRR... RR...!", "tigre", 1.4)
        for dx in (-140, 140):
            x, y = play.world.nearest_free(CENTRO[0] + dx, CENTRO[1] + 90, 14)
            play.pickups.append(Pickup("planchas", x, y, respawn=False))
        if any(q.hp < q.max_hp * 0.5 for q in play.jugadores):
            x, y = play.world.nearest_free(CENTRO[0], CENTRO[1] + 140, 14)
            play.pickups.append(Pickup("heyfit", x, y, respawn=False))
        play.toast(f"¡Está de rodillas! Acércate y reproduce {self.siguiente} [E]", 4, (255, 230, 120))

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

    def _miedo_dorado(self, dt):
        """El Tigre le tiene miedo a quien tomó un Hey Fit dorado: deja de atacar y se aleja."""
        play, t = self.play, self.tigre
        if t not in play.monsters or t.rendido or t.stun > 0:
            return
        for q in play.jugadores:
            dx, dy = t.x - q.x, t.y - q.y
            d = math.hypot(dx, dy) or 1
            if q.dorado > 0 and d < 300:
                t.ataque = t.salto = None
                paso = t.speed * 2.1 * dt
                t.x, t.y = play.world.move(t.x, t.y, dx / d * paso, dy / d * paso, 10)
                t._girar(dx, dy, min(1.0, dt * 8))
                if not t.speech:
                    t.say("¡¿DORADO?!", "tigre", 1.0)
                return

    def calla(self, m):
        """El Tigre no habla de rodillas, mientras suena una fuente ni cuando pelea todo el equipo."""
        return self.activa and m.tiger and (m.rendido or self.estado in ("fuente", "equipo"))

    def interaccion(self, p):
        if self.estado != "rendido" or p.caido > 0:
            return None
        t = self.tigre
        if t.contacto(p.x, p.y)[0] < t.alcance(p.radius) + 70:
            return (f"Reproducir {self.siguiente}: ¡comunicado oficial!", "fuente_final")
        return None

    def reproducir(self, p):
        if self.estado != "rendido":
            return
        play, n = self.play, self.siguiente
        self.vuelos.append({"img": play.sprites.sources[n], "x0": p.x, "y0": p.y, "a": self.tigre, "t": 0.0,
                            "dur": 0.6, "alto": 30})
        p.say(f"¡{n}: comunicado oficial!", "curado", 1.4)
        for q in play.jugadores:                         # la verdad da aire: cada fuente cura un poco
            q.hp = min(q.max_hp, q.hp + q.max_hp * 0.25)
        play.audio.play("source")
        self._cambiar("fuente")

    def _fuente(self, dt):
        play, t = self.play, self.tigre
        if self._en(0.6):
            self.usadas.append(self.siguiente)
            self.flash, play.shake = 0.3, 0.4
            t.escala = max(0.7, t.escala - 0.1)
            self.burbujas.append({"x": t.x, "y": t.y, "t": 0.0, "n": len(self.usadas), "roto": True})
            play.effects.append({"type": "polvo", "x": t.x, "y": t.y, "t": 0.0})
            play.float_text(t.x, t.y, t.height + 40, "¡-1 AUDIO!", (140, 230, 255))
            play.audio.play("cure")
        if self.t < DUR["fuente"]:
            return
        n = len(self.usadas)
        if n == 1:                                     # fase 2: se parte en tres medianos
            t.rendido, t.piso, t.stun = False, None, 0.0
            t.hp, t.dividido, t.dividir = t.max_hp / 3, False, True
            self.fase = 2
            self._cambiar("pelea")
        elif n == 2:                                   # fase 3: enfurecido
            t.rendido, t.piso, t.furia, t.stun = False, 1.0, True, 0.5
            t.say("¡¡AUDIO DE 8 MINUTOS!!", "tigre", 1.6)
            self.fase = 3
            play.toast("¡EL TIGRE SE ENFURECIÓ!", 3, (255, 120, 90))
            play.audio.play("tiger")
            self._cambiar("pelea")
        elif self.verdadero:
            self._cambiar("viral")
        else:
            self._cambiar("revienta")
            self.subtitulo = "Tres fuentes oficiales deshacen tres audios."

    def al_derrotar(self, m):
        """Durante la batalla nadie suelta estudiantes. Si caen los tres medianos, se juntan de rodillas."""
        play = self.play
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
        self._cambiar("caido")
        self.play.audio.play("lose")
        self.play.app.musica.parar(600)

    def _caido(self, dt):
        pass

    def reintentar(self):
        play = self.play
        play.monsters, play.planchas = [], []
        play.effects = [e for e in play.effects if e["type"] == "text"]
        self.usadas, self.vuelos, self.burbujas, self.fragmentos = [], [], [], []
        play.monsters = [self._nuevo_tigre(1.17)]
        for i, q in enumerate(play.jugadores):
            q.hp, q.caido, q.invul, q.dorado = q.max_hp, 0.0, 1.5, 0.0
            q.x, q.y = play.world.nearest_free(*self._puesto(i), q.radius)
            q.facing = q.mira = (0.0, -1.0)
        self._a_pelea()
        self.tigre.stun = 1.2
        play.toast("¡Otra vez! El Tigre vuelve a empezar.", 3, (255, 200, 120))
        play.app.musica.poner("tigre", forzar=True)

    def rendirse(self):
        play = self.play
        self.estado = "fin"
        if play.coop:
            play.cam = play.cam_mitad
        for q in play.jugadores:
            q.hp = 0.0
            if play.coop:
                q.caido = max(q.caido, 1.0)

    # ------------------------------------------------------------------ desenlace
    def _sobre_tigre(self):
        t = self.tigre
        return (t.x, min(3540.0, t.y + 40)) if t else VISTA_PELEA

    def _revienta(self, dt):
        play, t = self.play, self.tigre
        self._mirar(self._sobre_tigre(), dt, 2.0)
        if t in play.monsters and self.t < 1.1:
            t.flash = 0.15 if int(self.t * 16) % 2 else 0.0
            t.escala += dt * 0.25
        if self._en(0.15):
            t.say("¡NOOO... ERAN SOLO AUDIOS!", "tigre", 1.4)
        if self._en(1.1):
            self._explotar(t, oro=False)
        if self._en(1.9):
            self._liberar_publico()
        if self._en(2.5):
            self._sale_rector("¡Chais! Pasa, te escucho.")
            self.subtitulo = "El rumor se deshizo. La puerta del Rectorado está libre."
        if self.t > 1.1:
            self.cerco = 1 - suave((self.t - 1.1) / 1.2)
        if self.t >= DUR["revienta"]:
            self._terminar()

    def _explotar(self, t, oro):
        play = self.play
        if t in play.monsters:
            play.monsters.remove(t)
        self.flash, play.shake = 0.5, 1.0
        play.audio.play("gong")
        play.audio.play("cure")
        for i in range(3):
            self.burbujas.append({"x": t.x, "y": t.y, "t": 0.0, "n": i + 1, "dx": (i - 1) * 70.0, "roto": False})
        for i in range(48 if oro else 36):
            a = i / (48 if oro else 36) * math.tau
            v = 160 + (i * 37) % 90
            self.confeti.append({"x": t.x, "y": t.y, "z": 60.0, "vx": math.cos(a) * v, "vy": math.sin(a) * v * 0.6,
                                 "vz": 220.0 + (i * 53) % 160, "r": i * 40, "t": 0.0, "oro": oro and i % 2 == 0})
        play.effects.append({"type": "polvo", "x": t.x, "y": t.y, "t": 0.0})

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

    def _sale_rector(self, texto):
        self.rector = NPC(*self.play.world.nearest_free(1300, 3440, 12), "rector")
        self.rector.say(texto, "curado", 2.4)

    def _terminar(self):
        play = self.play
        if self.publico:
            self._liberar_publico()
        play.monsters = []
        self.muralla, self.fragmentos, self.vuelos, self.volea = [], [], [], []
        self.cerco, self.cartel, self.subtitulo = 0.0, None, None
        self.estado = "fin"
        play.rumor.seed_t, play.rumor.tiger_spawned = 1e9, True
        if play.coop:
            play.cam = play.cam_mitad
            play.ganar()
        else:
            play.entrar("rectorado")
            play.toast("El rector te atiende: entrégale las 3 fuentes. El reloj se detuvo.", 4, (255, 240, 150))

    # ------------------------------------------------------------------ final verdadero
    def _viral(self, dt):
        play, t = self.play, self.tigre
        self._mirar(VISTA_PELEA, dt, 2.0)
        if self.t < 1.2:
            t.flash = 0.15 if int(self.t * 16) % 2 else 0.0
        if self._en(0.25):
            t.say("¡REENVIADO MUCHAS VECES!", "tigre", 1.6)
        if self._en(1.2):
            self._volver_viral()
            self.subtitulo = "Pero no estás solo..."
        if self._en(2.4):
            self._crear_aliados(adentro=False)
            b = self.aliados[0]["e"]
            hx, hy = al_borde(CENTRO[0] - RX, CENTRO[1], -6)
            self.vuelos.append({"pelota": True, "x0": b.x, "y0": b.y, "x1": hx, "y1": hy, "t": 0.0, "dur": 0.35})
            b.say("¡GOLAZO! ¡Ábranse!", "curado", 1.6)
            play.audio.play("shoot")
        if self._en(2.75):
            self.hueco = math.pi
            play.effects.append({"type": "polvo", "x": CENTRO[0] - RX, "y": CENTRO[1], "t": 0.0})
            play.audio.play("gong")
            play.shake = max(play.shake, 0.4)
        if self.t > 2.8:
            self._caminar_aliados(dt)
        if self._en(3.6):
            self._aliado("willy").say("¡Chais! ¡Invita la casa!", "curado", 1.8)
        if self._en(4.0):
            w = self._aliado("willy")
            for q in play.jugadores:
                self.vuelos.append({"img": play.sprites.heyfit_dorado, "x0": w.x, "y0": w.y, "a": q, "t": 0.0,
                                    "dur": 0.8, "alto": 30})
        if self._en(4.8):
            self._dorar()
        if self.t >= DUR["viral"]:
            self._a_equipo()

    def _volver_viral(self):
        play, t = self.play, self.tigre
        if t.viral_final:
            return
        t.viral_final, t.escala, t.furia = True, 1.35, False
        t.max_hp = t.hp = self._vida() * S.VIRAL_FINAL_VIDA
        t.piso, t.rendido = 1.0, False
        self.flash, play.shake = 0.4, 0.8
        play.audio.play("tiger")
        self.cartel = ["TIGRE VIRAL", "Reenviado mil veces", 0.0]

    def _aliado(self, rol):
        return next(a["e"] for a in self.aliados if a["rol"] == rol)

    def _crear_aliados(self, adentro):
        """Bryan, Lucía, Willy y el grupo de Rydel: entran por el hueco del cerco (lado oeste)."""
        if self.aliados:
            return
        play = self.play
        puestos = [("bryan", (1110, 3560)), ("tesista", (1120, 3690)), ("willy", (1185, 3745)),
                   ("clase", (1090, 3500)), ("clase", (1160, 3470)), ("clase", (1230, 3455))]
        for i, (rol, dest) in enumerate(puestos):
            dest = play.world.nearest_free(*dest, 12)
            x, y = dest if adentro else play.world.nearest_free(930 - (i % 3) * 30, 3530 + i * 12, 12)
            if rol == "clase":
                e = Student(x, y, S.VARIANTES_ESTUDIANTE + i - 3, play.rnd)
                e.nombre = C.CLASE[i - 3]
            else:
                e = NPC(x, y, rol)
            e.mira = (1.0, 0.0)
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
            q.dorado = S.EQUIPO_DORADO
            q.say("¡HEY FIT DORADO!", "tigre", 1.4)
        self.flash = 0.3
        play.audio.play("source")
        play.app.musica.poner("dorado")

    def _a_equipo(self):
        play = self.play
        self._volver_viral()
        self._crear_aliados(adentro=True)
        for a in self.aliados:
            a["e"].x, a["e"].y = a["dest"]
            a["e"].andando = False
        self.hueco = math.pi
        if all(q.dorado <= 0 for q in play.jugadores):
            self._dorar()
        self.vuelos = [v for v in self.vuelos if not v.get("pelota")]
        self.cartel, self.subtitulo = None, None
        self.tigre.stun = 0.3
        self.ritmo = {"bryan": 0.4, "lucia": 2.0, "clase": 0.3, "willy": 1.5}
        self._cambiar("equipo")
        play.toast("¡Todos juntos contra el Tigre Viral!", 3.5, (255, 220, 90))

    def _equipo(self, dt):
        play, t = self.play, self.tigre
        self._mirar(VISTA_PELEA, dt, 3.0)
        self._contener()
        self._miedo_dorado(dt)
        self._caminar_aliados(dt)
        for q in play.jugadores:
            q.dorado = max(q.dorado, 0.6)              # la fase del equipo no se pierde
        play.misiones._update_pelotas(dt)
        if t not in play.monsters:
            return
        r = self.ritmo
        for k in r:
            r[k] -= dt
        if r["bryan"] <= 0:
            b = self._aliado("bryan")
            dx, dy = t.x - b.x, t.y - b.y
            d = math.hypot(dx, dy) or 1
            play.misiones.pelotas.append([b.x, b.y, dx / d * PELOTA_VEL, dy / d * PELOTA_VEL, 1.2])
            play.audio.play("shoot")
            r["bryan"] = 0.9
        if r["lucia"] <= 0:
            t.stun = max(t.stun, 1.3)
            self._aliado("lucia").say("¡ENCUESTA OBLIGATORIA!", "curado", 1.4)
            r["lucia"] = 4.0
        if r["clase"] <= 0:
            clase = [a["e"] for a in self.aliados if a["rol"] == "clase"]
            e = clase[int(self.t * 7) % len(clase)]
            dx, dy = t.x - e.x, t.y - e.y
            d = math.hypot(dx, dy) or 1
            play.planchas.append(Plancha(e.x + dx / d * 16, e.y + dy / d * 16, dx / d, dy / d))
            r["clase"] = 0.5
        if r["willy"] <= 0:
            self._aliado("willy").say(play.rnd.choice(("¡Dale, Chais!", "¡Tú puedes!", "¡Invita la casa!")),
                                      "curado", 1.4)
            r["willy"] = 3.0
        if t.rendido or self.t > 25:
            t.stun, t.ataque, t.salto = 1e9, None, None
            self._cambiar("remate")

    def _remate(self, dt):
        play, t = self.play, self.tigre
        self._mirar(VISTA_PELEA, dt, 2.0)
        self._caminar_aliados(dt)
        if self._en(0.05):
            self.cartel = ["¡FUENTES OFICIALES!", "Todos juntos", 0.0]
            for e in [a["e"] for a in self.aliados if a["rol"] != "clase"] + play.jugadores:
                e.say("¡FUENTES OFICIALES!", "curado", 1.3)
        if 0.5 <= self.t < 1.3 and int(self.t * 10) != int(self.t_ant * 10):
            for e in [a["e"] for a in self.aliados] + play.jugadores:
                self.volea.append({"x0": e.x, "y0": e.y, "a": t, "t": 0.0, "dur": 0.35})
            play.audio.play("shoot")
        if self._en(1.4):
            self._explotar(t, oro=True)
            play.audio.play("win")
        if self._en(2.0):
            self._liberar_publico()
            frases = {"bryan": "¡GOLAZO!", "lucia": "¡SE ACABÓ EL RUMOR!", "willy": "¡Bien hecho!"}
            for a in self.aliados:
                if a["rol"] in frases:
                    a["e"].say(frases[a["rol"]], "curado", 1.8)
        if self._en(3.0):
            self._sale_rector("¡Increíble! Pasen, pasen.")
            self.subtitulo = "Juntos, el rumor no tuvo de dónde agarrarse."
        if self.t > 1.4:
            self.cerco = 1 - suave((self.t - 1.4) / 1.2)
        if self.t >= DUR["remate"]:
            self._terminar()

    # ------------------------------------------------------------------ entrada
    def handle_event(self, ev):
        """En las cinemáticas: ENTER/ESPACIO salta. Tras perder la pelea: reintentar o rendirse."""
        if not self.cine:
            return False
        if ev.type == pygame.KEYDOWN:
            if self.estado == "caido":
                if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_r):
                    self.reintentar()
                elif ev.key in (pygame.K_ESCAPE, pygame.K_m):
                    self.rendirse()
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE) and self.estado in SALTABLES:
                self.saltar()
        return True

    def saltar(self):
        e = self.estado
        if e in ("bloqueo", "cae", "cerco"):
            if self.tigre is None:
                self.play.monsters = [self._nuevo_tigre(1.17)]
            self.muralla, self.fragmentos, self.cartel = [], [], None
            self.tigre.escala = max(self.tigre.escala, 1.17)
            self._entrar_jugadores()
            self.cam = VISTA_PELEA
            self._a_pelea()
            self.flash = 0.0
        elif e == "viral":
            self._a_equipo()
        else:
            self._terminar()

    def objetivo(self):
        play, t = self.play, self.tigre
        if self.estado == "rendido":
            return f"¡Está de rodillas! Acércate y reproduce {self.siguiente} [E]", (t.x, t.y)
        if self.estado == "equipo":
            return "¡Todos juntos contra el Tigre Viral!", (t.x, t.y)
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
        for lista in (self.burbujas, self.vuelos, self.volea):
            for v in lista:
                v["t"] += dt
        self.burbujas = [b for b in self.burbujas if b["t"] < (1.0 if b["roto"] else 1.6)]
        for v in self.vuelos:
            if v.get("suelta") and v["t"] >= v["dur"]:
                self.play.pickups.append(Pickup("planchas", *v["suelta"], respawn=False))
        self.vuelos = [v for v in self.vuelos if v["t"] < v["dur"]]
        self.volea = [v for v in self.volea if v["t"] < v["dur"]]
        for c in self.confeti:
            c["t"] += dt
            c["x"] += c["vx"] * dt
            c["y"] += c["vy"] * dt
            c["vz"] -= 520 * dt
            c["z"] = max(0.0, c["z"] + c["vz"] * dt)
            c["r"] += 400 * dt
        self.confeti = [c for c in self.confeti if c["t"] < 2.4]

    # ------------------------------------------------------------------ dibujo
    def draw_suelo(self, surf, cam):
        if not self.activa:
            return
        play = self.play
        if self.estado == "cae" and self.t < 1.6:
            k = self.t / 1.6
            draw_shadow(surf, cam, PUERTA[0], PUERTA[1], 18 + 70 * k)
            col = (255, 40, 30) if k > 0.7 and int(self.t * 14) % 2 else (255, 150, 60)
            play._circulo(PUERTA[0], PUERTA[1], 100, col, 3, surf)
        if self.cerco <= 0:
            return
        pts = []
        for i in range(49):
            a = i / 48 * math.tau
            pr = cam.project(CENTRO[0] + RX * math.cos(a), CENTRO[1] + RY * math.sin(a), 0)
            if pr:
                pts.append((int(pr[0]), int(pr[1])))
        if len(pts) > 2:
            pygame.draw.lines(surf, VERDE, False, pts, max(1, int(3 * self.cerco)))

    def _altura(self, i):
        a = i / BARRAS * math.tau
        if self.hueco is not None and abs((a - self.hueco + math.pi) % math.tau - math.pi) < 0.3:
            return 0.0
        lejos = abs(((a - math.pi / 2) + math.pi) % math.tau - math.pi) / math.pi   # 0 al sur, 1 al norte
        k = suave(self.cerco * 1.7 - lejos * 0.7)
        return 74 * k * (0.5 + 0.5 * abs(math.sin(self.play.time * 5 + i * 0.9)))

    def drawables(self, items):
        if not self.activa:
            return
        play = self.play
        if self.cerco > 0:
            for i in range(BARRAS):
                h = self._altura(i)
                if h > 2:
                    a = i / BARRAS * math.tau
                    x, y = CENTRO[0] + RX * math.cos(a), CENTRO[1] + RY * math.sin(a)
                    items.append((x, y, lambda s, c, x=x, y=y, h=h: self._barra(s, c, x, y, h)))
        for a in self.aliados:
            e = a["e"]
            if isinstance(e, Student):
                items.append((e.x, e.y, lambda s, c, e=e: play._draw_student(s, c, e)))
            else:
                items.append((e.x, e.y, lambda s, c, e=e: play.misiones._draw_npc(s, c, e)))
        if self.rector:
            items.append((self.rector.x, self.rector.y, lambda s, c: play.misiones._draw_npc(s, c, self.rector)))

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

    def _plancha(self, ang):
        k = int(ang) // 45 % 8
        if k not in self._giros:
            self._giros[k] = pygame.transform.rotate(self.play.sprites.plancha, k * 45)
        return self._giros[k]

    def draw_top(self, surf, cam):
        if not self.activa and not self.confeti and not self.burbujas:
            return
        play, t = self.play, self.tigre
        sp = play.sprites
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
        for b in self.burbujas:
            k = b["t"] / (1.0 if b["roto"] else 1.6)
            z = 80 + 160 * suave(k)
            pr = cam.project(b["x"] + b.get("dx", 0) * suave(k), b["y"], z)
            if not pr:
                continue
            if k < 0.8:
                alfa = 255 if not b["roto"] else int(255 * (1 - k))
                self._glifo(surf, pr[0], pr[1], 1.5 * pr[2], alfa, f"Audio {b['n']}")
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
            blit_billboard(surf, cam, v["img"], x, y, 40 + math.sin(math.pi * k) * 110, v["alto"])
        for v in self.volea:
            k = v["t"] / v["dur"]
            a = v["a"]
            x, y = v["x0"] + (a.x - v["x0"]) * k, v["y0"] + (a.y - v["y0"]) * k
            blit_billboard(surf, cam, self._plancha(v["t"] * 900 + v["x0"]), x, y, 30 + math.sin(math.pi * k) * 40, 14,
                           anchor="center")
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
                ui.text(surf, play.fonts, f"[E] {self.siguiente}", (r.centerx, r.top - 2), 16,
                        SOURCE_COLORS[self.siguiente], True, "midbottom")

    def hablantes(self):
        """Aliados y rector con globo: los dibuja play junto a los demás para que no se encimen."""
        return [a["e"] for a in self.aliados if a["e"].speech] + ([self.rector] if self.rector and self.rector.speech
                                                                  else [])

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

    def draw_overlay(self, surf):
        if not self.activa and self.flash <= 0:
            return
        f, W, H = self.play.app.fonts_menu, S.WIDTH, S.HEIGHT
        alto = int(64 * self.barras)
        if alto > 0:
            pygame.draw.rect(surf, (0, 0, 0), (0, 0, W, alto))
            pygame.draw.rect(surf, (0, 0, 0), (0, H - alto, W, alto))
            if self.barras > 0.6 and self.subtitulo:
                ui.text(surf, f, self.subtitulo, (W // 2, H - alto // 2), 22, (240, 236, 226), False, "center")
            if self.barras > 0.6 and self.estado in SALTABLES:
                ui.text(surf, self.play.fonts, "[ENTER] saltar", (W - 16, H - alto // 2), 13, (150, 150, 150), False,
                        "midright")
        if self.cartel:
            titulo, sub, t = self.cartel
            k = suave(t / 0.35) * min(1.0, (2.6 - t) / 0.4)
            if k > 0.02:
                banda = pygame.Surface((W, 128), pygame.SRCALPHA)
                banda.fill((12, 6, 4, int(175 * min(suave(t / 0.35), (2.6 - t) / 0.25, 1.0))))
                surf.blit(banda, (0, 72))
                tam = int(76 * (1.4 - 0.4 * suave(t / 0.35)))
                col = (255, 214, 90) if "VIRAL" in titulo or "FUENTES" in titulo else (255, 150, 70)
                ui.text(surf, f, titulo, (W // 2, 124), tam, col, True, "center")
                if k > 0.6:
                    ui.text(surf, f, sub, (W // 2, 178), 24, (240, 236, 226), False, "center")
        if self.estado == "caido":
            velo = pygame.Surface((W, H), pygame.SRCALPHA)
            velo.fill((40, 0, 8, int(170 * min(1.0, self.t / 0.5))))
            surf.blit(velo, (0, 0))
            if self.t > 0.4:
                ui.text(surf, f, "EL TIGRE TE VENCIÓ", (W // 2, H // 2 - 50), 58, (255, 120, 100), True, "center")
                ui.text(surf, f, "[ENTER] Reintentar la pelea      [ESC] Rendirse", (W // 2, H // 2 + 30), 24,
                        (240, 236, 226), False, "center")
        if self.flash > 0:
            velo = pygame.Surface((W, H), pygame.SRCALPHA)
            velo.fill((255, 255, 255, int(255 * min(1.0, self.flash / 0.3))))
            surf.blit(velo, (0, 0))
