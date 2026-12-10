"""Finales secreto y verdadero: decisiones rápidas contra el Tigre (teclas con tiempo límite).

Cinco momentos: esquivar, cubrir, atrapar el Hey Fit dorado, cargar la Espada de la Verdad y arremeter.
En el verdadero los testimonios de la gente completan la espada; en el secreto queda incompleta.
Se puede fallar una sola vez sin castigo; el segundo fallo es derrota y gasta un intento.
"""
import math

import pygame

from . import espada
from . import iconos
from . import settings as S
from . import ui
from .sprites import SOURCE_COLORS, a_alto

PASOS = ("esquiva", "cubre", "atrapa", "carga", "golpe")
AVISO = {"esquiva": 1.1, "cubre": 1.0, "atrapa": 1.2, "carga": 0.9, "golpe": 1.1}   # antes de pedir la tecla
BIEN = {"esquiva": 1.3, "cubre": 1.4, "atrapa": 2.3, "carga": 2.2, "golpe": 1.2}    # lo que dura el acierto
MAL = 1.3
TRAGO = 1.6                          # lo que tardan en tomarse el Hey Fit dorado
ATRAPE = 0.42                        # la botella termina de llegar a las manos antes de tomarla
GRACIA = 0.5                         # al empezar, una tecla equivocada todavía no cuenta
JUNTOS = 0.7                         # de a dos, cuánto queda encendida cada tecla del golpe final
CARGAS = (10, 16)                    # pulsaciones para llenar las fuentes (solo, de a dos)
HOGAR = (1300, 3530)
TESTIMONIOS = ((0.3, "clase", "¡Era una fija falsa, lo admitimos!"),
               (1.0, "lucia", "¡Mi encuesta: nadie vio un desborde!"),
               (1.7, "bryan", "¡Entrené en el estadio: todo seco!"),
               (2.4, "darcy", "¡Revisé: ese audio no tiene fuente!"),
               (3.1, "willy", "¡Yo no vi salir ningún río!"))
TESTIMONIOS_SECRETO = ((0.4, "clase", "¡El grupo vio todo: no hubo desborde!"),
                       (1.2, "willy", "¡Yo tampoco vi salir ningún río!"))     # media verdad: faltan los demás
VUELO = 0.55                         # lo que tarda la luz de un testimonio en llegar a la espada
COMPLETA = 3.9                       # cuándo queda completa
EMBESTIDA = 0.5                      # lo que tardan en llegar corriendo hasta el Tigre
TAJO = 0.13                          # lo que dura el tajo de la espada (termina al llegar)
ROZA = {"esquiva": 1.55, "cubre": 1.6, "atrapa": 1.3, "carga": 1.3, "golpe": 1.6}    # el fallo gratis
ROZA_TXT = {"esquiva": ("¡El zarpazo te alcanzó! Te levantas: ¡Vaquita te protegió!",
                        "¡El zarpazo los alcanzó! Se levantan: ¡Vaquita los protegió!"),
            "cubre": ("¡Te cayó encima! Te zafas a tiempo... ¡Vaquita te protegió!",
                      "¡Le cayó encima! Se zafa a tiempo... ¡Vaquita te protegió!"),
            "atrapa": ("¡Te rebotó en la cabeza! La atrapas de vuelta... ¡Vaquita te protegió!",
                       "¡Les rebotó en la cabeza! La atrapan de vuelta... ¡Vaquita te protegió!"),
            "carga": ("¡El rugido casi te quita las fuentes! Las sujetas... ¡Vaquita te protegió!",
                      "¡El rugido casi les quita las fuentes! Las sujetan... ¡Vaquita te protegió!"),
            "golpe": ("¡Te embistió primero! Te levantas para el tajo... ¡Vaquita te protegió!",
                      "¡Los embistió primero! Se levantan para el tajo... ¡Vaquita te protegió!")}
TECLAS_J1 = {pygame.K_a: "izq", pygame.K_d: "der", pygame.K_w: "arriba", pygame.K_s: "abajo",
             pygame.K_SPACE: "lanzar", pygame.K_e: "usar", pygame.K_q: "poder"}
FLECHAS = {pygame.K_LEFT: "izq", pygame.K_RIGHT: "der", pygame.K_UP: "arriba", pygame.K_DOWN: "abajo"}
ETIQUETAS = ({"izq": "A", "der": "D", "arriba": "W", "lanzar": "ESPACIO", "usar": "E", "poder": "Q"},
             {"lanzar": "J", "usar": "K", "poder": "L"})          # las del J2 que faltan son flechas
ANGULOS = {"izq": math.pi, "der": 0.0, "arriba": -math.pi / 2}
AYUDA = {"izq": "a la izquierda", "der": "a la derecha", "arriba": "¡atrápala!", "lanzar": "¡rápido, varias veces!",
         "usar": "", "poder": ""}


def suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def mezcla(a, b, k):
    return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k


class Decisiones:
    def __init__(self, final):
        self.final, self.play = final, final.play
        self.i, self.fase, self.t, self.t_ant = 0, "aviso", 0.0, 0.0
        self.gratis, self.roto = True, 9.0           # roto: segundos desde que se gastó el fallo gratis
        self.v, self.lado, self.pide, self.hechos = 0, 1, {}, set()
        self.energia, self.luz, self.desde, self.desde_t = 0, [0.0, 0.0], [], HOGAR
        self.zarpazo = None
        self.dt, self.orbes = 0.0, []
        self.agarro, self.donde = {}, {}              # Hey Fit: cuándo la agarró cada uno y por dónde iba

    @property
    def paso(self):
        return PASOS[self.i]

    @property
    def n(self):
        return len(self.play.jugadores)

    @property
    def meta(self):
        return CARGAS[self.n - 1]

    @property
    def limite(self):
        return S.DECIDE_TIEMPO * (1.6 if self.paso == "carga" else 1.0)

    @property
    def fuentes_listas(self):
        """Ya tomaron el Hey Fit: las 3 fuentes giran encendidas hasta meterse en la espada."""
        return (self.i == 2 and self.fase == "bien" and self.t > TRAGO) or (self.i == 3 and self.fase != "bien")

    @property
    def refuerzo(self):
        """Cuántos testimonios ya llegaron a la espada (0..1). En el secreto solo los del grupo: queda a medias."""
        lista = TESTIMONIOS_SECRETO if self.final.incompleta else TESTIMONIOS
        if self.i < 3 or (self.i == 3 and self.fase != "bien"):
            return 0.0
        if self.i > 3:
            return len(lista) / len(TESTIMONIOS)
        return sum(1 for h, *_ in lista if self.t >= h + VUELO) / len(TESTIMONIOS)

    def puesto(self, k):
        if self.n == 1:
            return 1300, 3700
        if self.i >= 3:                               # para la espada se juntan: es una sola
            return 1300 + (k - 0.5) * self.separa, 3700
        return 1230 + 140 * k, 3700

    @property
    def separa(self):
        """Distancia entre los dos para que sus manos se junten en el mango."""
        q = self.play.player
        return espada.SEPARA * q.height / self.play.sprites.chais["frente"][0].get_height()

    @property
    def empunada(self):
        return self.fase != "mal" and (self.i == 4 or (self.i == 3 and (self.fase == "bien" or self.energia > 0)))

    @property
    def foco(self):
        """Dónde acercar la cámara: a quien botaron, aplastaron o empujaron (para que se vea cómo se levanta)."""
        js = self.play.jugadores
        if self.fase == "roza" and self.paso in ("esquiva", "cubre"):
            q = js[self.v]
            return q.x, q.y
        if self.fase == "roza" and self.paso in ("atrapa", "golpe"):
            return sum(q.x for q in js) / len(js), sum(q.y for q in js) / len(js)
        if self.fase == "bien" and self.paso == "cubre" and self.n == 2 and self.t < 1.0:
            return sum(q.x for q in js) / 2, sum(q.y for q in js) / 2
        return None

    def dura_bien(self):
        if self.paso == "carga" and not self.final.incompleta:
            return COMPLETA + 0.8
        if self.paso == "carga":
            return 2.9
        return BIEN[self.paso]

    def empezar(self):
        self.gratis, self.roto = self.play.bendicion, 9.0       # el fallo gratis es la bendición de Vaquita
        if self.final.ref.activa:
            self.final.ref.empezar()
        self._montar(0)

    def _montar(self, i):
        play = self.play
        self.i, self.energia, self.hechos, self.zarpazo = i, 0, set(), None
        self.agarro, self.donde = {}, {}
        for a in self.final.aliados:                              # por si quedó a medio lanzar
            if a.get("modo") == "lanza":
                a["modo"] = a.pop("modo_antes", "brega")
        t = self.final.tigre
        t.garra = t.alza = False
        self.luz, self.orbes = [0.0, 0.0], []
        rnd = play.rnd
        if self.paso == "esquiva":
            self.v, self.lado = rnd.randrange(self.n), rnd.choice((-1, 1))
            self.pide = {self.v: "izq" if self.lado < 0 else "der"}
        elif self.paso == "cubre":
            self.v = rnd.randrange(self.n)
            self.lado = 1 if self.v == 1 else -1
            self.pide = {(1 - self.v) if self.n == 2 else 0: "usar"}
        else:
            accion = {"atrapa": "arriba", "carga": "lanzar", "golpe": "poder"}[self.paso]
            self.pide = {k: accion for k in range(self.n)}
        self._entrar("aviso")
        self.final.subtitulo = self._relato()

    def _entrar(self, fase):
        self.fase, self.t, self.t_ant = fase, 0.0, 0.0
        t = self.final.tigre
        self.desde = [(q.x, q.y) for q in self.play.jugadores]
        self.desde_t = (t.x, t.y)
        self.desde_z = getattr(t, "vuelo", 0.0)
        t.aplasta, t.parpadeo = 0.0, False
        for q in self.play.jugadores:
            q.bebe = None

    def _relato(self):
        nombres = [q.nombre.title() for q in self.play.jugadores]
        dos = self.n == 2
        if self.paso == "esquiva":
            tigre = "El Tigre Supremo" if self.final.verdadero else "El Tigre"
            return f"¡{tigre} lanza un zarpazo contra {nombres[self.v]}!"
        if self.paso == "cubre":
            if dos:
                return f"¡El Tigre salta sobre {nombres[self.v]}! ¡{nombres[1 - self.v]}, ayuda!"
            return "¡El Tigre salta sobre Chais! Una fuente oficial puede servir de escudo."
        if self.paso == "atrapa":
            return "Willy lanza dos Hey Fit dorados." if dos else "Willy lanza un Hey Fit dorado."
        if self.paso == "carga":
            return "Las 3 fuentes forman una sola espada: ¡cárguenla!" if dos else \
                "Las 3 fuentes forman una espada: ¡cárgala!"
        return "El Tigre embiste. ¡Arremetan, los dos a la vez!" if dos else "El Tigre embiste. ¡Arremete!"

    @property
    def con_barra(self):
        return self.paso == "carga" and self.fase in ("pide", "bien")

    def titulo(self):
        return {"esquiva": "¡ESQUIVA!", "cubre": "¡CÚBRELO!" if self.n == 2 else "¡CÚBRETE!",
                "atrapa": "¡ATRÁPALA!", "carga": "¡CARGA!", "golpe": "¡AHORA!"}[self.paso]

    # ------------------------------------------------------------------ teclas
    def _accion(self, key):
        if key in TECLAS_J1:
            return 0, TECLAS_J1[key]
        if key in FLECHAS:
            return (1 if self.n == 2 else 0), FLECHAS[key]
        if self.n == 2:
            for accion, nombres in (("lanzar", S.J2_LANZAR), ("usar", S.J2_USAR), ("poder", S.J2_PODER),
                                    ("extra", S.J2_EXTRA)):
                if any(key == pygame.key.key_code(n) for n in nombres):
                    return 1, accion
        return None

    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN or self.fase != "pide":
            return
        quien = self._accion(ev.key)
        if quien is None:
            return
        k, accion = quien
        play = self.play
        if self.paso == "carga":
            if accion == "lanzar":
                self.energia += 1
                self.luz[k] = 0.12
                self.final.ref.regalo(k)
                play.audio.play("pickup", 0.4)
                if self.energia >= self.meta:
                    self._acertar()
            return
        if k not in self.pide or k in self.hechos:
            return
        if accion != self.pide[k]:
            if self.t > GRACIA:
                self._fallar()
            return
        play.audio.play("pickup")
        if self.paso == "atrapa":
            self.agarro[k] = play.anim
        if self.paso == "golpe" and self.n == 2:
            self.luz[k] = JUNTOS
            if min(self.luz) > 0:
                self._acertar()
            return
        self.hechos.add(k)
        if len(self.hechos) == len(self.pide):
            self._acertar()

    def _acertar(self):
        self.hechos = set(self.pide)
        self._entrar("bien")
        self.play.audio.play("source")

    def _fallar(self):
        """El primer fallo se ve (el golpe que no esquivaste), pero no hay castigo y la escena sigue.
        El segundo es derrota."""
        if self.gratis:
            self.gratis, self.roto = False, 0.0
            self.play.bendicion = False
            q = self.play.jugadores[self.v if self.paso in ("esquiva", "cubre") else 0]
            self.play.effects.append({"type": "espiritu", "x": q.x, "y": q.y, "t": 0.0, "q": q})
            self.play.audio.play("bark")
            self._entrar("roza")
            self.final.subtitulo = ROZA_TXT[self.paso][self.n - 1]
        else:
            self._entrar("mal")

    # ------------------------------------------------------------------ animación
    def _en(self, hito):
        return self.t_ant < hito <= self.t

    def update(self, dt):
        self.t_ant, self.t = self.t, self.t + dt
        self.dt = dt
        self.roto += dt
        self.luz = [max(0.0, v - dt) for v in self.luz]
        if self.zarpazo:
            self.zarpazo[2] += dt
        self.final.tigre.mira = (0.0, 1.0)          # te enfrenta: nunca de costado
        if self.fase == "aviso":
            self._regresar()
        getattr(self, "_" + self.paso)(self.final.tigre)
        if self.fase == "aviso" and self.t >= AVISO[self.paso]:
            self._entrar("pide")
            for a in self.final.aliados:
                a["e"].speech = None
            self.final.tigre.speech = None
        elif self.fase == "pide" and self.t >= self.limite:
            self._fallar()
        elif self.fase == "bien" and self.t >= self.dura_bien():
            for q in self.play.jugadores:
                q.pose = None
            if self.i == len(PASOS) - 1:
                self.final._a_remate()
            else:
                self._montar(self.i + 1)
        self._la_gente()
        if self.fase == "roza" and self.t >= ROZA[self.paso]:
            for q in self.play.jugadores:
                q.pose = None
            self.final.tigre.garra = False
            if self.paso in ("esquiva", "cubre"):
                self._montar(self.i + 1)
            else:                                     # se recompone y sigue con lo que tocaba
                self.energia = self.meta
                self._acertar()
        elif self.fase == "mal" and self.t >= MAL:
            self.final.caer()

    def _la_gente(self):
        """Final verdadero: mientras no te ataca, el Tigre pelea con la gente y se saca a algunos de encima."""
        ref, paso, fase = self.final.ref, self.paso, self.fase
        if not ref.activa:
            return
        if fase == "roza" and (self._en(0.45) or self._en(0.95)):      # te levantas: la gente lo distrae
            self.final.apoyo()
        if paso in ("esquiva", "cubre") and fase == "aviso" and self._en(0.05):
            ref.apartar()                                              # se los saca de encima para atacarte
        if paso == "atrapa" and ((fase == "aviso" and self._en(0.45)) or (fase == "bien" and self._en(0.9))):
            ref.manotazo()
        elif paso == "carga" and fase == "aviso" and self._en(0.05):
            ref.agarrar()                                          # lo retienen mientras cargan la espada
        elif paso == "carga" and fase == "pide" and self._en(1.2):
            self.play.effects.append({"type": "rugido", "x": self.final.tigre.x, "y": self.final.tigre.y, "t": 0.0,
                                      "pego": True})
            ref.rugido_ko()
        elif paso == "carga" and fase in ("pide", "bien") and int(self.t / 0.9) != int(self.t_ant / 0.9) \
                and not (fase == "bien" and self.t > COMPLETA):
            ref.sacudon()                                          # forcejea y se saca a alguno de encima
        elif paso == "carga" and fase in ("roza", "mal") and self._en(0.05):
            ref.apartar()                                          # fallaste: se suelta y va por ti
        elif paso == "golpe" and fase == "aviso" and self._en(0.05):
            ref.apartar()                                          # se los sacude y se te tira encima

    def _rasguno(self, x, y):
        """El zarpazo deja arañazos en el piso."""
        arena = self.final.arena
        if arena:
            arena._grieta(x, y + 6, 3, 26)

    def _regresar(self):
        """Todos vuelven a su sitio: si estaba lejos (lo botaron), camina de regreso."""
        dur = 0.5
        for i, q in enumerate(self.play.jugadores):
            px, py = self.puesto(i)
            x0, y0 = self.desde[i]
            lejos = math.hypot(px - x0, py - y0)
            k = suave(self.t / dur) if lejos < 20 else min(1.0, self.t / max(0.25, lejos / 220))
            q.x, q.y = mezcla((x0, y0), (px, py), k)
            if lejos >= 20 and k < 1:
                q.mira = q.facing = ((px - x0) / lejos, (py - y0) / lejos)
                q.andando = True
                q.anim_t += self.dt * 1.4
            else:
                q.mira = q.facing = (0.0, -1.0)
                q.andando = False
        t = self.final.tigre
        t.x, t.y = mezcla(self.desde_t, HOGAR, k)
        t.vuelo = self.desde_z * (1 - k)

    def _golpear(self, quienes, x, y):
        play = self.play
        for k in quienes:
            q = play.jugadores[k]
            q.pose, q.caido = None, 1e6
        self.zarpazo = [x, y, 0.0]
        self._rasguno(x, y)
        play.shake, self.final.flash = 0.9, 0.15
        play.audio.play("hit")
        play.audio.play("tiger")
        play.effects.append({"type": "polvo", "x": x, "y": y, "t": 0.0})

    def _esquiva(self, t):
        play, f = self.play, self.fase
        q = play.jugadores[self.v]
        px, py = self.puesto(self.v)
        if f == "aviso":
            t.garra = self.t > 0.2
            t.parpadeo = True
            if self._en(0.3):
                t.say("¡ZARPAZO!", "tigre", 0.7)
                play.audio.play("monster")
        elif f == "pide":
            t.garra = True
            t.x, t.y = mezcla(HOGAR, (px, py - 70), 0.65 * self.t / self.limite)
        elif f == "bien":
            k = min(1.0, self.t / 0.35)
            q.x = px + self.lado * 105 * suave(k)
            q.pose = {"z": math.sin(math.pi * k) * 36, "ang": -self.lado * 360 * k} if k < 1 else None
            t.garra = self.t < 0.3
            if self.t < 0.7:
                t.x, t.y = mezcla(self.desde_t, (px, py - 45), suave(self.t / 0.3))
            else:
                t.x, t.y = mezcla((px, py - 45), HOGAR, suave((self.t - 0.7) / 0.5))
            if self._en(0.3):
                self.zarpazo = [px, py, 0.0]
                self._rasguno(px, py)
                play.shake = max(play.shake, 0.5)
                play.audio.play("shoot")
                play.effects.append({"type": "polvo", "x": px, "y": py, "t": 0.0})
        elif f == "roza":                              # no esquivó: el zarpazo lo bota, pero se levanta
            t.garra = self.t < 0.25
            if self.t < 0.8:
                t.x, t.y = mezcla(self.desde_t, (px, py - 45), suave(self.t / 0.25))
            else:
                t.x, t.y = mezcla((px, py - 45), HOGAR, suave((self.t - 0.8) / 0.45))
            if self._en(0.25):
                self.zarpazo = [px, py, 0.0]
                self._rasguno(px, py)
                play.shake, self.final.flash = 0.6, 0.08
                play.audio.play("hit")
                play.effects.append({"type": "polvo", "x": px, "y": py, "t": 0.0})
                q.say("¡Uf!", "normal", 0.9)
            self._tumbo(q, px, py, -self.lado, 0.25)
        else:
            t.garra = self.t < 0.25
            t.x, t.y = mezcla(self.desde_t, (px, py - 45), suave(self.t / 0.25))
            if self._en(0.25):
                self._golpear([self.v], px, py)

    def _tumbo(self, q, px, py, lado, desde):
        """Sale despedido de costado, queda en el piso y se levanta de a poco."""
        if self.t < desde:
            return
        s = self.t - desde
        if s < 0.3:
            k = s / 0.3
            q.x, q.y = px + lado * 48 * suave(k), py
            q.pose = {"z": math.sin(math.pi * k) * 28, "ang": lado * -80 * min(1.0, k * 1.6)}
        else:
            q.x, q.y = px + lado * 48, py
            q.pose = self._levantarse(s - 0.3)

    @staticmethod
    def _levantarse(u, desde_sentado=False):
        """Pose para levantarse del piso: tumbado, sentado, de pie con los ojos cerrados y un saltito."""
        if desde_sentado:
            u += 0.3
        if u < 0.3:
            return {"sueno": 4}
        if u < 0.55:
            return {"sueno": 2}
        if u < 0.72:
            return {"sueno": 0}
        if u < 0.92:
            return {"z": math.sin(math.pi * (u - 0.72) / 0.2) * 10}
        return None

    def _cubre(self, t):
        play, f = self.play, self.fase
        v = play.jugadores[self.v]
        px, py = self.puesto(self.v)
        if f == "aviso":
            t.aplasta = suave(self.t / AVISO["cubre"])
            if self._en(0.2):
                t.say("¡TE TOCA!", "tigre", 0.7)
                play.audio.play("monster")
        elif f == "pide":
            k = 0.7 * self.t / self.limite
            t.x, t.y = mezcla(HOGAR, (px, py), k)
            t.vuelo = math.sin(math.pi * k) * 150
        elif f == "bien" and self.n == 2:
            h = play.jugadores[1 - self.v]
            hx, _ = self.puesto(1 - self.v)
            corre, sale = suave(self.t / 0.22), suave((self.t - 0.2) / 0.25)
            h.x = hx + (px - self.lado * 34 - hx) * corre + self.lado * 105 * sale
            v.x = px + self.lado * 105 * sale
            h.mira = h.facing = (float(self.lado), 0.0)
            if self.t < 0.6:                            # corre, se lanza con los brazos estirados y lo saca de ahí
                inclina = 14 * suave(self.t / 0.22) * (1 - suave((self.t - 0.45) / 0.15))
                h.pose = {"empuja": True, "paso": (1, 0, 2, 0)[int(self.t * 14) % 4] if self.t < 0.2 else 1,
                          "ang": -self.lado * inclina, "z": math.sin(math.pi * min(1.0, self.t / 0.45)) * 8}
            else:
                h.pose = None
            if self._en(0.2):
                play.effects.append({"type": "polvo", "x": px, "y": py, "t": 0.0})
                v.say("¡Uy!", "normal", 0.6)
            tropieza = math.sin(math.pi * min(1.0, max(0.0, self.t - 0.2) / 0.55))
            v.pose = {"z": math.sin(math.pi * sale) * 18, "ang": -self.lado * 30 * tropieza,
                      "sx": 1 + 0.06 * tropieza, "sy": 1 - 0.06 * tropieza}
            self._caer_tigre(t, (px, py), 0.45)
            if self._en(0.45):
                play.shake = max(play.shake, 0.6)
                play.audio.play("gong")
                play.effects.append({"type": "polvo", "x": px, "y": py, "t": 0.0})
        elif f == "bien":
            choque = (px, py - 62)
            if self.t < 0.25:
                t.x, t.y = mezcla(self.desde_t, choque, self.t / 0.25)
                t.vuelo = self.desde_z + (40 - self.desde_z) * self.t / 0.25
            else:
                k = min(1.0, (self.t - 0.25) / 0.7)
                t.x, t.y = mezcla(choque, HOGAR, suave(k))
                t.vuelo = 40 * (1 - k) + math.sin(math.pi * k) * 90
            if self._en(0.25):
                self.final.flash, play.shake = 0.2, 0.7
                play.audio.play("wave")
                play.audio.play("gong")
        elif f == "roza":                              # nadie lo cubrió: el Tigre le cae encima, pero se zafa
            self._caer_tigre(t, (px, py), 0.25)
            if self._en(0.25):
                play.shake, self.final.flash = 0.7, 0.08
                play.audio.play("hit")
                play.audio.play("gong")
                play.effects.append({"type": "polvo", "x": px, "y": py, "t": 0.0})
            if 0.25 <= self.t < 0.9:
                v.pose = {"sueno": 4, "sx": 1.2, "sy": 0.8, "ang": math.sin(self.t * 40) * 3}
            elif self.t >= 0.9:                         # se zafa: se sienta y se levanta
                v.pose = self._levantarse(self.t - 0.9, desde_sentado=True)
                if self._en(0.95):
                    v.say("¡Uf, me salvé!", "normal", 1.0)
        else:
            self._caer_tigre(t, (px, py), 0.25)
            if self._en(0.25):
                self._golpear([self.v], px, py)

    def _caer_tigre(self, t, destino, dur):
        """El Tigre termina el salto; en un acierto vuelve después a su sitio."""
        if self.t < dur:
            k = self.t / dur
            t.x, t.y = mezcla(self.desde_t, destino, k)
            t.vuelo = self.desde_z * (1 - k * k)
        elif self.fase in ("bien", "roza") and self.t > 0.9:
            t.x, t.y = mezcla(destino, HOGAR, suave((self.t - 0.9) / 0.45))
            t.vuelo = 0.0
        else:
            t.x, t.y = destino
            t.vuelo = 0.0

    def _atrapa(self, t):
        play, f = self.play, self.fase
        for k, q in enumerate(play.jugadores):           # la agarran con los brazos arriba y recién la toman
            if k in self.agarro and f in ("pide", "bien"):
                q.mira = q.facing = (0.0, 1.0)
                atrapando = play.anim - self.agarro[k] < ATRAPE
                if atrapando or (f == "bien" and self.t < ATRAPE):
                    q.bebe = None if atrapando else 0.0
                    q.pose = {"festeja": 1} if atrapando else None
                elif f == "bien" and self.t < ATRAPE + TRAGO:
                    q.bebe, q.pose = (self.t - ATRAPE) / TRAGO, None
                elif f == "pide":
                    q.bebe, q.pose = 0.0, None                       # la sostiene esperando a su compañero
                else:
                    q.bebe = None
            else:
                q.bebe = None
                if f == "bien":
                    q.mira = q.facing = (0.0, -1.0)
        w = self.final._aliado("willy")
        a = next(x for x in self.final.aliados if x["rol"] == "willy")
        if f == "aviso" and self.t < 0.1 and a.get("modo") != "lanza":   # sale de la pelea y se pone a la vista
            n = min(play.jugadores, key=lambda q: math.hypot(q.x - w.x, q.y - w.y))
            a["modo_antes"], a["modo"] = a.get("modo"), "lanza"
            a["dest"] = (w.x + (n.x - w.x) * 0.4, w.y + (n.y - w.y) * 0.4)
        elif a.get("modo") == "lanza" and (f == "bien" and self.t > ATRAPE or f in ("roza", "mal") and self.t > 1.0):
            a["modo"] = a.pop("modo_antes", "brega")                 # vuelve a la pelea
        if f == "aviso":                                 # Willy la carga con los brazos arriba y la suelta
            n = min(play.jugadores, key=lambda q: math.hypot(q.x - w.x, q.y - w.y))
            d = math.hypot(n.x - w.x, n.y - w.y) or 1
            w.mira = ((n.x - w.x) / d, (n.y - w.y) / d)
            w.festeja_f = 1 if 0.4 <= self.t < 0.8 else 3 if 0.8 <= self.t < 1.05 else None
            w.brinco = 3.0 if 0.8 <= self.t < 0.95 else 0.0
        elif getattr(w, "festeja_f", None) is not None:
            w.festeja_f, w.brinco = None, 0.0
        if f == "aviso":
            if self._en(0.1):
                self.final._aliado("willy").say("¡Chais, Crackpi! ¡Invita la casa!" if self.n == 2 else
                                                "¡Chais! ¡Invita la casa!", "curado", 0.6)   # se va antes de lanzar
            if self._en(0.8):
                play.audio.play("shoot")
        elif f == "bien":
            if self._en(ATRAPE + TRAGO):
                self.final._dorar()
        elif f == "roza":                              # le rebota en la cabeza y la atrapa de vuelta
            for k, q in enumerate(play.jugadores):
                if k in self.hechos:
                    continue
                if self._en(0.3):
                    q.say("¡Ay!", "normal", 0.7)
                    play.audio.play("hit", 0.6)
                if 0.3 <= self.t < 1.0:
                    q.pose = {"z": 0.0, "ang": math.sin(self.t * 22) * 9 * (1 - (self.t - 0.3) / 0.7)}
        elif f == "mal":
            x, y = self.puesto(0) if self.n == 1 else (1300, 3700)
            if self.t < 0.7:
                t.x, t.y = mezcla(HOGAR, (x, y - 50), suave((self.t - 0.35) / 0.35))
            if self._en(0.7):
                self._golpear(range(self.n), x, y)

    def _carga(self, t):
        play, f = self.play, self.fase
        if f == "pide":
            t.aplasta = 0.5 + 0.5 * math.sin(self.t * 12)
            if int(self.t * 2) != int(self.t_ant * 2):
                play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": True})
                play.shake = max(play.shake, 0.2)
        elif f == "bien":
            if self._en(0.05):
                self.final.flash = 0.2
                play.audio.play("wave")
                self.final.subtitulo = "El grupo de Rydel cuenta lo que vio..." if self.final.incompleta \
                    else "La gente cuenta lo que de verdad vio..."
            self._testimonios(TESTIMONIOS_SECRETO if self.final.incompleta else TESTIMONIOS)
        elif f == "roza":                              # el rugido los empuja, pero sujetan las fuentes
            if self._en(0.1):
                play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": True})
                play.shake = max(play.shake, 0.6)
                play.audio.play("tiger")
            k = math.sin(math.pi * min(1.0, self.t / 1.1))
            for i, q in enumerate(play.jugadores):
                px, py = self.puesto(i)
                q.x, q.y = px, py + 26 * k
                q.pose = {"z": 0.0, "ang": (6 if i == 0 else -6) * k, "sx": 1 + 0.06 * k, "sy": 1 - 0.08 * k}
        elif f == "mal":
            if self._en(0.25):
                play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": True})
                self._golpear(range(self.n), 1300, 3700)

    def _testimonios(self, lista):
        """Cada testimonio de verdad refuerza la espada."""
        play = self.play
        for hito, rol, frase in lista:
            if self._en(hito):
                a = self.final._aliado(rol)
                a.say(frase, "curado", 1.0)
                self.orbes.append({"x": a.x, "y": a.y, "t": 0.0})
                play.audio.play("pickup")
            if self._en(hito + VUELO):
                play.audio.play("cure", 0.5)
                play.shake = max(play.shake, 0.15)
        for o in self.orbes:
            o["t"] += self.dt
        if self.final.incompleta and self._en(lista[-1][0] + VUELO + 0.3):
            self.final.subtitulo = "Verdades insuficientes... la espada no se completa."
            play.audio.play("vidrio", 0.5)
        elif not self.final.incompleta and self._en(COMPLETA):
            self.final.flash = 0.25
            play.audio.play("gong")
            self.final.subtitulo = "¡La Espada de la Verdad está completa!"

    def _golpe(self, t):
        play, f = self.play, self.fase
        if f == "aviso":                               # se alza, más grande, garras abiertas
            t.parpadeo = True
            t.alza = True
            t.aplasta = -0.7 * suave(self.t / AVISO["golpe"])
            if self._en(0.2):
                t.say("¡NADIE LEE LAS FUENTES!", "tigre", 0.9)
                play.audio.play("tiger")
        elif f == "pide":                              # se te tira encima, garras adelante
            t.alza = True
            k = self.t / self.limite
            t.x, t.y = mezcla(HOGAR, (1300, 3622), k)
            t.vuelo = math.sin(math.pi * min(1.0, k * 0.9)) * 85
        elif f == "bien":                              # arremeten contra el Tigre con la espada
            t.alza = False
            t.vuelo = self.desde_z * (1 - suave(self.t / 0.2))
            k = suave((self.t - 0.1) / (EMBESTIDA - 0.1))
            for i, q in enumerate(play.jugadores):
                destino = (self.desde_t[0] + (0 if self.n == 1 else (i - 0.5) * self.separa), self.desde_t[1] + 48)
                q.x, q.y = mezcla(self.desde[i], destino, k)
                q.andando = 0 < k < 1
                q.anim_t += self.dt * 2
                q.pose = {"z": math.sin(math.pi * k) * 26}
                if 0.1 < self.t < EMBESTIDA and int(self.t * 20) != int(self.t_ant * 20):
                    play.effects.append({"type": "polvo", "x": q.x, "y": q.y + 8, "t": 0.0})
            if self._en(EMBESTIDA):
                self.final.tajo = {"x": t.x, "y": t.y, "z": t.height * t.escala * 0.45, "col": (255, 226, 120),
                                   "t": 0.0, "chico": True}
                play.shake, self.final.flash, self.final.congela = 1.1, 0.2, 0.16
                t.flash = 0.3
                t.dolor, t.blanco, t.respingo, t.golpe_dir = 1.3, 0.1, 0.45, (0.0, -1.0)
                play.audio.play("estocada")
                play.audio.play("gong")
                if self.final.incompleta:                # media verdad: la espada se raja en cámara lenta
                    self.final.congela = 0.35
                    play.audio.play("vidrio")
                    t.say("¡Con media verdad... no me vas a borrar!", "tigre", 1.6)
        elif f == "roza":                              # los embiste primero; se levantan para el tajo
            if self.t < 0.5:
                t.x, t.y = mezcla(self.desde_t, (1300, 3650), suave(self.t / 0.25))
            else:
                t.x, t.y = mezcla((1300, 3650), HOGAR, suave((self.t - 0.5) / 0.4))
            t.vuelo = 0.0
            if self._en(0.25):
                play.shake, self.final.flash = 0.8, 0.08
                play.audio.play("hit")
                play.audio.play("tiger")
            for i, q in enumerate(play.jugadores):
                px, py = self.puesto(i)
                if self.t >= 0.25:
                    s = self.t - 0.25
                    if s < 0.3:                         # sale volando hacia atrás
                        k = s / 0.3
                        q.x, q.y = px, py + 40 * suave(k)
                        q.pose = {"z": math.sin(math.pi * k) * 30, "ang": (-1 if i == 0 else 1) * 75 * min(1.0, k * 1.6)}
                    else:                               # se levanta y vuelve a su sitio
                        q.x, q.y = px, py + 40 * (1 - suave((s - 0.6) / 0.4))
                        q.pose = self._levantarse(s - 0.3)
        else:
            t.x, t.y = mezcla(self.desde_t, (1300, 3690), suave(self.t / 0.25))
            if self._en(0.25):
                self._golpear(range(self.n), 1300, 3690)

    # ------------------------------------------------------------------ dibujo en el mundo
    def draw_suelo(self, surf, cam):
        """Marca roja donde va a caer el golpe."""
        if self.fase not in ("aviso", "pide"):
            return
        if self.paso in ("esquiva", "cubre"):
            x, y = self.puesto(self.v)
        elif self.paso == "golpe":
            x, y = 1300, 3690
        else:
            return
        col = (255, 40, 30) if int(self.play.anim * 10) % 2 else (255, 150, 60)
        self.play._circulo(x, y, 90 if self.paso == "golpe" else 55, col, 3, surf)

    def draw_mundo(self, surf, cam):
        play = self.play
        if self.paso == "atrapa":
            self._botellas(surf, cam)
        if (self.fuentes_listas or (self.paso == "carga" and self.fase == "roza")) and self.fase != "mal":
            self._orbitas(surf)
        if self.empunada:
            self.dibujar_espada(surf, cam)
            self._luces(surf, cam)
        if self.paso == "cubre" and self.n == 1 and self.fase == "bien" and self.t < 0.9:
            self._escudo(surf, play.player)
        if self.zarpazo and self.zarpazo[2] < 0.6:
            self._garras(surf, cam, *self.zarpazo)
        t = self.final.tigre
        if self.i == 4 and self.fase == "bien" and self.t >= EMBESTIDA and getattr(t, "_rect", None):
            espada.tajos(surf, t._rect, play.anim, (176, 206, 255) if self.final.incompleta else espada.ORO,
                         self.t - EMBESTIDA)

    def _botellas(self, surf, cam):
        play = self.play
        w = self.final._aliado("willy")
        base = play.sprites.heyfit_dorado
        for k, q in enumerate(play.jugadores):
            if k in self.agarro:                              # la agarra: de donde iba a sus manos
                u = (play.anim - self.agarro[k]) / ATRAPE
                if u >= 1 or k not in self.donde:
                    continue
                u = suave(u)
                x0, y0, z0 = self.donde[k]
                x, y = mezcla((x0, y0), (q.x + 4, q.y + 2), u)
                z = z0 + (66 - z0) * u
                self._dibujar_botella(surf, cam, base, x, y, z, 1 - u)
                continue
            if self.fase == "bien":
                continue
            if self.fase == "aviso":
                if 0.78 <= self.t < 1.0:                     # el brazo de Willy al soltarla
                    self._impulso(surf, cam, w, (self.t - 0.78) / 0.22)
                if self.t < 0.8:
                    continue
                av = 0.35 * (self.t - 0.8) / (AVISO["atrapa"] - 0.8)
            elif self.fase == "pide":
                av = 0.35 + 0.5 * self.t / self.limite
            elif self.fase == "roza":
                av = 0.85 + 0.15 * min(1.0, self.t / 0.3)
            else:
                av = 0.85 + 0.15 * min(1.0, self.t / 0.3)
            x, y = mezcla((w.x, w.y), (q.x + 14, q.y), av)
            z = 40 * (1 - av) + math.sin(math.pi * av) * 130 + (36 * (1 - av) if self.fase != "mal" else 0)
            if self.fase == "roza":                       # le pega en la cabeza, rebota y vuelve a caer
                if self.t >= 1.0:
                    continue
                if self.t > 0.3:
                    b = (self.t - 0.3) / 0.7
                    x, y = q.x + 14 - 18 * b, q.y
                    z = 58 + math.sin(math.pi * b) * 70 - 30 * b
                else:
                    x, y = mezcla((x, y), (q.x, q.y), self.t / 0.3)
                    z = z + (58 - z) * self.t / 0.3
            self.donde[k] = (x, y, max(4.0, z))
            self._dibujar_botella(surf, cam, base, x, y, z, 1.0)

    def _impulso(self, surf, cam, w, k):
        """Trazo de movimiento sobre la cabeza de Willy cuando suelta la botella."""
        pts = []
        for j in range(7):
            a = math.pi * (1.1 - 0.9 * j / 6)
            pr = cam.project(w.x + math.cos(a) * 26, w.y + 4, 62 + math.sin(a) * 26)
            if pr:
                pts.append(pr[:2])
        if len(pts) > 1:
            capa = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
            pygame.draw.lines(capa, (255, 236, 150, int(230 * (1 - k))), False, pts, 4)
            surf.blit(capa, (0, 0))

    def _dibujar_botella(self, surf, cam, base, x, y, z, giro):
        pr = cam.project(x, y, max(4.0, z))
        if pr:
            alto = max(8, int(40 * pr[2]))
            img = pygame.transform.scale(base, (max(4, int(base.get_width() * alto / base.get_height())), alto))
            img = pygame.transform.rotate(img, -self.play.anim * 220 * giro)
            if giro > 0.5:
                pygame.draw.circle(surf, (255, 225, 90), (int(pr[0]), int(pr[1])), int(alto * 0.75), 2)
            surf.blit(img, img.get_rect(center=(int(pr[0]), int(pr[1]))))

    def _centro(self):
        """Dónde va el mango (el punto entre las manos), alto del cuerpo en pantalla y tamaño de un píxel."""
        rects = [q._rect for q in self.play.jugadores if getattr(q, "_rect", None)]
        if not rects:
            return None
        hoja = self.play.sprites.espada[self.play.player.pj]["frente"][0]
        arriba = self.empunada or self.final.estado == "remate"
        if not arriba:                                # aún sin alzar los brazos: a la altura del pecho
            h = sum(r.h for r in rects) / len(rects)
            return (sum(r.centerx for r in rects) / len(rects), sum(r.y for r in rects) / len(rects) + h * 0.4), h, \
                h / self.play.sprites.chais["frente"][0].get_height()
        px = sum(r.h for r in rects) / len(rects) / hoja.get_height()
        dx, alto = espada.MANGO[(self.pose_espada if self.final.estado == "decide" else "frente", len(rects))]
        mango = (sum(r.centerx for r in rects) / len(rects) + dx * px,
                 sum(r.bottom for r in rects) / len(rects) - alto * px)
        return mango, px * 56, px

    def dibujar_espada(self, surf, cam):
        """Una sola espada, también de a dos. Devuelve (mango, punta)."""
        c = self._centro()
        if c is None:
            return None
        mango, _, px = c
        ang, a0 = self._ang_espada()
        lista = self.i > 3 or self.fase == "bien"
        carga = 1.0 if lista else min(1.0, self.energia / self.meta)
        rota = self.final.incompleta and lista
        completa = self.refuerzo
        if completa >= 1.0 and self.i == 3 and self.t < COMPLETA:
            completa = 0.98
        largo = 20 + 18 * carga + 20 * completa
        if a0 is not None:                                # estela del tajo
            self._estela(surf, mango, a0, ang, (largo + 6) * px, (176, 206, 255) if rota else espada.ORO)
        return mango, espada.dibujar(surf, mango, ang, largo, px, self.play.anim, completa, rota)

    @property
    def pose_espada(self):
        """Fila de la hoja *_espada: «frente» alta, «izquierda» atrás (se prepara), «espalda» abajo (descargó)."""
        if self.i != 4 or self.fase not in ("pide", "bien"):
            return "frente"
        if self.fase == "pide" or self.t < EMBESTIDA - TAJO:
            return "izquierda"
        return "frente" if self.t < EMBESTIDA - TAJO * 0.4 else "espalda"

    def _ang_espada(self):
        """(ángulo de la espada, ángulo donde empezó el tajo si se está dando)."""
        if self.i != 4 or self.fase not in ("pide", "bien"):
            return 0.0, None
        a0, a1 = (-0.25, 0.75) if self.n == 2 else (-0.6, 1.2)
        if self.fase == "pide":
            return a0 + 0.04 * math.sin(self.t * 30), None
        k = suave((self.t - (EMBESTIDA - TAJO)) / TAJO)
        ang = a0 + (a1 - a0) * k
        return ang, (a0 if EMBESTIDA - TAJO <= self.t < EMBESTIDA + 0.3 else None)

    def _estela(self, surf, mango, a0, a1, largo, col):
        """Medialuna de luz por donde pasó la hoja; se apaga al terminar el tajo."""
        alfa = 1.0 if self.t < EMBESTIDA else max(0.0, 1 - (self.t - EMBESTIDA) / 0.3)
        if alfa <= 0 or abs(a1 - a0) < 0.05:
            return
        n = 14
        afuera = [(mango[0] + math.sin(a0 + (a1 - a0) * j / n) * largo * 1.06,
                   mango[1] - math.cos(a0 + (a1 - a0) * j / n) * largo * 1.06) for j in range(n + 1)]
        adentro = [(mango[0] + math.sin(a0 + (a1 - a0) * j / n) * largo * (0.4 + 0.5 * j / n),
                    mango[1] - math.cos(a0 + (a1 - a0) * j / n) * largo * (0.4 + 0.5 * j / n)) for j in range(n, -1, -1)]
        xs, ys = [p[0] for p in afuera + adentro], [p[1] for p in afuera + adentro]
        caja = pygame.Rect(int(min(xs)) - 4, int(min(ys)) - 4, int(max(xs) - min(xs)) + 8, int(max(ys) - min(ys)) + 8)
        capa = pygame.Surface(caja.size, pygame.SRCALPHA)
        loc = lambda pts: [(x - caja.x, y - caja.y) for x, y in pts]
        pygame.draw.polygon(capa, (*col, int(150 * alfa)), loc(afuera + adentro))
        pygame.draw.lines(capa, (255, 255, 255, int(255 * alfa)), False, loc(afuera), 4)
        surf.blit(capa, caja)

    def _luces(self, surf, cam):
        """La luz de cada testimonio vuela hasta la espada."""
        c = self._centro()
        if c is None:
            return
        (cx, cy), h, _ = c
        for o in self.orbes:
            k = o["t"] / VUELO
            pr = cam.project(o["x"], o["y"], 55)
            if k >= 1 or not pr:
                continue
            for j in range(5, -1, -1):
                q = suave(max(0.0, k - j * 0.04))
                x = pr[0] + (cx - pr[0]) * q
                z = pr[1] + (cy - h * 0.5 - pr[1]) * q - math.sin(math.pi * q) * 70
                pygame.draw.circle(surf, (255, 214, 90) if j else (255, 255, 255), (int(x), int(z)), max(2, 11 - j * 2))

    def _orbitas(self, surf):
        play = self.play
        c = self._centro()
        if c is None:
            return
        (cx, cy), h, _ = c
        lleno = self.energia / self.meta if self.i == 3 else 0.0
        if self.paso == "carga" and self.fase == "roza":          # el rugido casi se las lleva
            lleno = -0.9 * math.sin(math.pi * min(1.0, self.t / 1.1))
        for j, nombre in enumerate(SOURCE_COLORS):
            a = play.anim * (2.2 + 5 * lleno) + j * math.tau / 3
            x = cx + math.cos(a) * h * 0.95 * (1 - 0.75 * lleno)
            z = cy - h * 0.2 * lleno + math.sin(a) * h * 0.35 * (1 - 0.75 * lleno)
            col = SOURCE_COLORS[nombre]
            halo = pygame.Surface((56, 56), pygame.SRCALPHA)
            pygame.draw.circle(halo, (*col, int(60 + 110 * max(0.0, lleno))), (28, 28), int(18 + 8 * max(0.0, lleno)))
            surf.blit(halo, halo.get_rect(center=(int(x), int(z))))
            img = play.sprites.sources[nombre]
            surf.blit(img, img.get_rect(center=(int(x), int(z))))

    def _escudo(self, surf, q):
        r = getattr(q, "_rect", None)
        if r is None:
            return
        col = SOURCE_COLORS["INDECI"]
        k = suave(self.t / 0.15) * (1 - suave((self.t - 0.65) / 0.25))
        rad = int(r.h * 1.05 * k)
        if rad < 6:
            return
        capa = pygame.Surface((rad * 2 + 4, rad * 2 + 4), pygame.SRCALPHA)
        pygame.draw.circle(capa, (*col, 80), (rad + 2, rad + 2), rad)
        pygame.draw.circle(capa, (255, 255, 255, 220), (rad + 2, rad + 2), rad, 4)
        surf.blit(capa, capa.get_rect(center=r.center))
        img = self.play.sprites.sources["INDECI"]
        surf.blit(img, img.get_rect(center=(r.centerx, r.top - int(rad * 0.35))))

    def _garras(self, surf, cam, x, y, tt):
        c = cam.project(x, y, 40)
        if c:
            espada.garras(surf, (c[0], c[1] - 20 * c[2]), 46 * c[2], tt)

    # ------------------------------------------------------------------ pantalla
    def draw_hud(self, surf):
        play, f, W = self.play, self.play.app.fonts_menu, S.WIDTH
        if self.gratis or self.roto < 0.9:           # la bendición de Vaquita (sin ella, aquí no va nada)
            k = 0.0 if self.gratis else self.roto / 0.9
            pata = iconos.icono("vaquita", 34)
            caja = pygame.Rect(14, 13, 190, 40)
            capa = pygame.Surface(caja.size, pygame.SRCALPHA)
            alfa = int(255 * (1 - k))
            pygame.draw.rect(capa, (60, 30, 46, int(200 * (1 - k))), capa.get_rect(), border_radius=20)
            pygame.draw.rect(capa, (255, 170, 195, alfa), capa.get_rect(), 2, border_radius=20)
            surf.blit(capa, caja)
            late = 1 + 0.06 * math.sin(play.anim * 4) if self.gratis else 1 + 0.6 * k
            img = pygame.transform.scale_by(pata, late)
            img.set_alpha(alfa)
            surf.blit(img, img.get_rect(center=(caja.x + 22, caja.centery - 18 * k)))   # al usarse, sube y se va
            texto = play.fonts.get(16, True).render("Vaquita te cuida", True, (255, 226, 236))
            texto.set_alpha(alfa)
            surf.blit(texto, texto.get_rect(midleft=(caja.x + 44, caja.centery)))
        ui.text(surf, play.fonts, f"INTENTO {self.final.derrotas + 1}/{S.FINAL_INTENTOS}", (W - 24, 32), 20,
                (255, 214, 120), True, "midright")
        for i in range(len(PASOS)):
            x = W // 2 + (i - 2) * 34
            hecho = i < self.i or (i == self.i and self.fase == "bien")
            pygame.draw.circle(surf, (255, 214, 90) if hecho else (60, 50, 60), (x, 32), 9)
            pygame.draw.circle(surf, (255, 255, 255), (x, 32), 9 if i != self.i else 12, 2)
        if self.fase in ("aviso", "pide"):
            tam = 66 if self.fase == "pide" else 52
            ui.text(surf, f, self.titulo(), (W // 2, 112), tam, (255, 214, 90), True, "center")
        elif self.fase == "mal":
            ui.text(surf, f, "¡NO!", (W // 2, 112), 66, (255, 90, 80), True, "center")
        if self.fase == "pide" or (self.fase == "bien" and self.t < 0.35):
            for k, accion in self.pide.items():
                self._teclado(surf, k, accion)
        if self.con_barra:
            self._barra(surf)

    def _teclado(self, surf, k, accion):
        play, f = self.play, self.play.app.fonts_menu
        q = play.jugadores[k]
        cx, cy = (190 if k == 0 else S.WIDTH - 190), 400
        color = S.GUINDA if k == 0 else (40, 90, 160)
        lista = self.fase == "bien" or k in self.hechos or (self.paso == "golpe" and self.n == 2 and self.luz[k] > 0)
        marco = pygame.Rect(0, 0, 84, 84)
        marco.center = (cx, cy - 122)
        pygame.draw.rect(surf, (40, 36, 62), marco, border_radius=12)
        img = a_alto(play.sprites.cara(q.pj, "feliz" if lista else "normal"), 72)
        surf.blit(img, img.get_rect(midbottom=(marco.centerx, marco.bottom - 3)))
        pygame.draw.rect(surf, color, marco, 4, border_radius=12)
        texto = ETIQUETAS[k].get(accion)
        ancho = 200 if accion == "lanzar" and k == 0 else 92
        tapa = pygame.Rect(0, 0, ancho, 88)
        tapa.center = (cx, cy)
        if self.paso == "carga" and self.luz[k] > 0:
            tapa.y += 7
        if self.fase == "pide":
            resta = max(0.0, 1 - self.t / self.limite)
            col = (110, 230, 130) if resta > 0.55 else (255, 210, 70) if resta > 0.3 else (255, 70, 60)
            extra = int(12 + 34 * resta)
            pygame.draw.rect(surf, (20, 12, 20), tapa.inflate(extra, extra), 10, border_radius=22)
            pygame.draw.rect(surf, col, tapa.inflate(extra, extra), 6, border_radius=22)
        pygame.draw.rect(surf, (24, 18, 30), tapa.move(0, 8), border_radius=16)
        pygame.draw.rect(surf, (120, 230, 140) if lista else (250, 246, 236), tapa, border_radius=16)
        pygame.draw.rect(surf, color, tapa, 4, border_radius=16)
        if texto:
            ui.text(surf, f, texto, tapa.center, 34 if len(texto) > 1 else 60, (30, 22, 40), True, "center",
                    shadow=False)
        else:
            a = ANGULOS[accion]
            punta = lambda d, g: (tapa.centerx + math.cos(a + g) * d, tapa.centery + math.sin(a + g) * d)
            pygame.draw.line(surf, (30, 22, 40), punta(24, math.pi), punta(6, 0), 12)
            pygame.draw.polygon(surf, (30, 22, 40), [punta(30, 0), punta(20, 2.3), punta(20, -2.3)])
        ayuda = AYUDA[accion]
        if self.paso == "golpe" and self.n == 2:
            ayuda = "¡los dos a la vez!"
        if ayuda:
            ui.text(surf, play.fonts, ayuda, (cx, cy + 82), 20, (255, 255, 255), True, "center")

    def _barra(self, surf):
        """Primero se llena con las teclas; después cuenta los testimonios."""
        bien = self.fase == "bien"
        caja = pygame.Rect(0, 0, 460, 22)
        caja.center = (S.WIDTH // 2, S.HEIGHT - 48)
        pygame.draw.rect(surf, (30, 22, 36), caja, border_radius=10)
        if bien and not self.final.incompleta:
            r = self.refuerzo
            if r > 0:
                pygame.draw.rect(surf, (214, 160, 40), (caja.x + 4, caja.y + 4, int((caja.w - 8) * r), caja.h - 8))
            texto = f"TESTIMONIOS {round(r * len(TESTIMONIOS))}/{len(TESTIMONIOS)}"
        else:
            k = 1.0 if bien else min(1.0, self.energia / self.meta)
            tercio = (caja.w - 8) / 3
            for j, nombre in enumerate(SOURCE_COLORS):
                lleno = max(0.0, min(1.0, k * 3 - j))
                if lleno > 0:
                    pygame.draw.rect(surf, SOURCE_COLORS[nombre], (caja.x + 4 + j * tercio, caja.y + 4,
                                                                   math.ceil(tercio * lleno), caja.h - 8))
            texto = "MEDIA VERDAD" if bien else "FUENTES"
        pygame.draw.rect(surf, (255, 255, 255), caja, 3, border_radius=10)
        ui.text(surf, self.play.fonts, texto, caja.center, 15, (255, 255, 255), True, "center")
