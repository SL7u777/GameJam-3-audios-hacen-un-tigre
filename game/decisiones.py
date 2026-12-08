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
GRACIA = 0.5                         # al empezar, una tecla equivocada todavía no cuenta
JUNTOS = 0.7                         # de a dos, cuánto queda encendida cada tecla del golpe final
CARGAS = (10, 16)                    # pulsaciones para llenar las fuentes (solo, de a dos)
HOGAR = (1300, 3530)
TESTIMONIOS = ((0.3, "clase", "¡Era una fija falsa, lo admitimos!"),
               (1.0, "lucia", "¡Mi encuesta: nadie vio un desborde!"),
               (1.7, "bryan", "¡Entrené en el estadio: todo seco!"),
               (2.4, "darcy", "¡Revisé: ese audio no tiene fuente!"),
               (3.1, "willy", "¡Yo no vi salir ningún río!"))
VUELO = 0.55                         # lo que tarda la luz de un testimonio en llegar a la espada
COMPLETA = 3.9                       # cuándo queda completa
EMBESTIDA = 0.5                      # lo que tardan en llegar corriendo hasta el Tigre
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
        self.gratis, self.casi = True, 0.0
        self.v, self.lado, self.pide, self.hechos = 0, 1, {}, set()
        self.energia, self.luz, self.desde, self.desde_t = 0, [0.0, 0.0], [], HOGAR
        self.zarpazo = None
        self.dt, self.orbes = 0.0, []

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
        """Cuántos testimonios ya llegaron a la espada (0..1). En el secreto no hay ninguno."""
        if self.final.incompleta or self.i < 3 or (self.i == 3 and self.fase != "bien"):
            return 0.0
        if self.i > 3:
            return 1.0
        return sum(1 for h, *_ in TESTIMONIOS if self.t >= h + VUELO) / len(TESTIMONIOS)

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

    def dura_bien(self):
        if self.paso == "carga" and not self.final.incompleta:
            return COMPLETA + 0.8
        return BIEN[self.paso]

    def empezar(self):
        self.gratis, self.casi = True, 0.0
        self._montar(0)

    def _montar(self, i):
        play = self.play
        self.i, self.energia, self.hechos, self.zarpazo = i, 0, set(), None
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
        """El primer fallo no tiene castigo: la escena sigue. El segundo es derrota."""
        if self.gratis:
            self.gratis, self.casi = False, 1.8
            self._acertar()
            self.play.audio.play("hit")
        else:
            self._entrar("mal")

    # ------------------------------------------------------------------ animación
    def _en(self, hito):
        return self.t_ant < hito <= self.t

    def update(self, dt):
        self.t_ant, self.t = self.t, self.t + dt
        self.dt = dt
        self.casi = max(0.0, self.casi - dt)
        self.luz = [max(0.0, v - dt) for v in self.luz]
        if self.zarpazo:
            self.zarpazo[2] += dt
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
        elif self.fase == "mal" and self.t >= MAL:
            self.final.caer()

    def _regresar(self):
        k = suave(self.t / 0.5)
        for i, q in enumerate(self.play.jugadores):
            q.x, q.y = mezcla(self.desde[i], self.puesto(i), k)
            q.mira = q.facing = (0.0, -1.0)
        t = self.final.tigre
        t.x, t.y = mezcla(self.desde_t, HOGAR, k)
        t.vuelo = self.desde_z * (1 - k)

    def _golpear(self, quienes, x, y):
        play = self.play
        for k in quienes:
            q = play.jugadores[k]
            q.pose, q.caido = None, 1e6
        self.zarpazo = [x, y, 0.0]
        play.shake, self.final.flash = 0.9, 0.15
        play.audio.play("hit")
        play.audio.play("tiger")
        play.effects.append({"type": "polvo", "x": x, "y": y, "t": 0.0})

    def _esquiva(self, t):
        play, f = self.play, self.fase
        q = play.jugadores[self.v]
        px, py = self.puesto(self.v)
        if f == "aviso":
            t.aplasta = suave(self.t / AVISO["esquiva"])
            t.parpadeo = int(self.t * 8) % 2 == 1
            if self._en(0.3):
                t.say("¡ZARPAZO!", "tigre", 0.7)
                play.audio.play("monster")
        elif f == "pide":
            t.x, t.y = mezcla(HOGAR, (px, py - 70), 0.65 * self.t / self.limite)
        elif f == "bien":
            k = min(1.0, self.t / 0.35)
            q.x = px + self.lado * 105 * suave(k)
            q.pose = {"z": math.sin(math.pi * k) * 36, "ang": -self.lado * 360 * k} if k < 1 else None
            if self.t < 0.7:
                t.x, t.y = mezcla(self.desde_t, (px, py - 45), suave(self.t / 0.3))
            else:
                t.x, t.y = mezcla((px, py - 45), HOGAR, suave((self.t - 0.7) / 0.5))
            if self._en(0.3):
                self.zarpazo = [px, py, 0.0]
                play.shake = max(play.shake, 0.5)
                play.audio.play("shoot")
                play.effects.append({"type": "polvo", "x": px, "y": py, "t": 0.0})
        else:
            t.x, t.y = mezcla(self.desde_t, (px, py - 45), suave(self.t / 0.25))
            if self._en(0.25):
                self._golpear([self.v], px, py)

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
            h.mira = (float(self.lado), 0.0)
            v.pose = {"z": math.sin(math.pi * sale) * 22, "ang": -self.lado * 25 * math.sin(math.pi * sale)}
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
        elif self.fase == "bien" and self.t > 0.9:
            t.x, t.y = mezcla(destino, HOGAR, suave((self.t - 0.9) / 0.45))
            t.vuelo = 0.0
        else:
            t.x, t.y = destino
            t.vuelo = 0.0

    def _atrapa(self, t):
        play, f = self.play, self.fase
        for k, q in enumerate(play.jugadores):           # se voltean a la cámara y se lo toman
            toma = f == "bien" and self.t < TRAGO
            if toma or (f == "pide" and k in self.hechos):
                q.bebe = self.t / TRAGO if toma else 0.0
                q.mira = q.facing = (0.0, 1.0)
            else:
                q.bebe = None
                if f == "bien":
                    q.mira = q.facing = (0.0, -1.0)
        if f == "aviso":
            if self._en(0.1):
                self.final._aliado("willy").say("¡Chais, Crackpi! ¡Invita la casa!" if self.n == 2 else
                                                "¡Chais! ¡Invita la casa!", "curado", 1.1)
            if self._en(0.8):
                play.audio.play("shoot")
        elif f == "bien":
            if self._en(TRAGO):
                self.final._dorar()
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
                self.final.subtitulo = "Sin testimonios, la espada queda incompleta..." if self.final.incompleta \
                    else "La gente cuenta lo que de verdad vio..."
            if not self.final.incompleta:
                self._testimonios()
        elif f == "mal":
            if self._en(0.25):
                play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": True})
                self._golpear(range(self.n), 1300, 3700)

    def _testimonios(self):
        """Cada testimonio de verdad refuerza la espada."""
        play = self.play
        for hito, rol, frase in TESTIMONIOS:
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
        if self._en(COMPLETA):
            self.final.flash = 0.25
            play.audio.play("gong")
            self.final.subtitulo = "¡La Espada de la Verdad está completa!"

    def _golpe(self, t):
        play, f = self.play, self.fase
        if f == "aviso":
            t.parpadeo = int(self.t * 8) % 2 == 1
            if self._en(0.2):
                t.say("¡NADIE LEE LAS FUENTES!", "tigre", 0.9)
                play.audio.play("tiger")
        elif f == "pide":
            t.x, t.y = mezcla(HOGAR, (1300, 3622), self.t / self.limite)
            t.vuelo = abs(math.sin(self.t * 11)) * 12
        elif f == "bien":                              # arremeten contra el Tigre con la espada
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
                                   "t": 0.0}
                play.shake, self.final.flash, self.final.congela = 1.1, 0.2, 0.16
                t.flash = 0.3
                play.audio.play("estocada")
                play.audio.play("gong")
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
        col = (255, 40, 30) if int(self.play.time * 10) % 2 else (255, 150, 60)
        self.play._circulo(x, y, 90 if self.paso == "golpe" else 55, col, 3, surf)

    def draw_mundo(self, surf, cam):
        play = self.play
        if self.paso == "atrapa":
            self._botellas(surf, cam)
        if self.fuentes_listas and self.fase != "mal":
            self._orbitas(surf)
        if self.empunada:
            self.dibujar_espada(surf, cam)
            self._luces(surf, cam)
        if self.paso == "cubre" and self.n == 1 and self.fase == "bien" and self.t < 0.9:
            self._escudo(surf, play.player)
        if self.zarpazo and self.zarpazo[2] < 0.45:
            self._garras(surf, cam, *self.zarpazo)

    def _botellas(self, surf, cam):
        play = self.play
        w = self.final._aliado("willy")
        base = play.sprites.heyfit_dorado
        for k, q in enumerate(play.jugadores):
            if k in self.hechos or self.fase == "bien":      # ya la tiene en la mano
                continue
            if self.fase == "aviso":
                if self.t < 0.8:
                    continue
                av = 0.35 * (self.t - 0.8) / (AVISO["atrapa"] - 0.8)
            elif self.fase == "pide":
                av = 0.35 + 0.5 * self.t / self.limite
            else:
                av = 0.85 + 0.15 * min(1.0, self.t / 0.3)
            x, y = mezcla((w.x, w.y), (q.x + 14, q.y), av)
            z = 40 * (1 - av) + math.sin(math.pi * av) * 130 + (36 * (1 - av) if self.fase != "mal" else 0)
            pr = cam.project(x, y, max(4.0, z))
            if pr:
                alto = max(8, int(40 * pr[2]))
                img = pygame.transform.scale(base, (max(4, int(base.get_width() * alto / base.get_height())), alto))
                img = pygame.transform.rotate(img, -play.time * 220)
                pygame.draw.circle(surf, (255, 225, 90), (int(pr[0]), int(pr[1])), int(alto * 0.75), 2)
                surf.blit(img, img.get_rect(center=(int(pr[0]), int(pr[1]))))

    def _centro(self):
        """Dónde va el mango (el punto entre las manos), alto del cuerpo en pantalla y tamaño de un píxel."""
        rects = [q._rect for q in self.play.jugadores if getattr(q, "_rect", None)]
        if not rects:
            return None
        hoja = self.play.sprites.espada[self.play.player.pj][0]
        arriba = self.empunada or self.final.estado == "remate"
        if not arriba:                                # aún sin alzar los brazos: a la altura del pecho
            h = sum(r.h for r in rects) / len(rects)
            return (sum(r.centerx for r in rects) / len(rects), sum(r.y for r in rects) / len(rects) + h * 0.4), h, \
                h / self.play.sprites.chais["frente"][0].get_height()
        px = sum(r.h for r in rects) / len(rects) / hoja.get_height()
        mango = (sum(r.centerx for r in rects) / len(rects),
                 sum(r.bottom for r in rects) / len(rects) - espada.MANOS[len(rects) - 1] * px)
        return mango, px * 56, px

    def dibujar_espada(self, surf, cam):
        """Una sola espada, también de a dos. Devuelve (mango, punta)."""
        c = self._centro()
        if c is None:
            return None
        mango, _, px = c
        t, ang = self.final.tigre, 0.0
        if self.i == 4:
            meta = cam.project(t.x, t.y, t.height * t.escala * 0.45)
            if meta:
                ang = max(-0.5, min(0.5, math.atan2(meta[0] - mango[0], max(1.0, mango[1] - meta[1]))))
        lista = self.i > 3 or self.fase == "bien"
        carga = 1.0 if lista else min(1.0, self.energia / self.meta)
        rota = self.final.incompleta and lista
        completa = self.refuerzo
        if completa >= 1.0 and self.i == 3 and self.t < COMPLETA:
            completa = 0.98
        largo = 20 + 18 * carga + 20 * completa
        return mango, espada.dibujar(surf, mango, ang, largo, px, self.play.time, completa, rota)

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
        for j, nombre in enumerate(SOURCE_COLORS):
            a = play.time * (2.2 + 5 * lleno) + j * math.tau / 3
            x = cx + math.cos(a) * h * 0.95 * (1 - 0.75 * lleno)
            z = cy - h * 0.2 * lleno + math.sin(a) * h * 0.35 * (1 - 0.75 * lleno)
            col = SOURCE_COLORS[nombre]
            halo = pygame.Surface((56, 56), pygame.SRCALPHA)
            pygame.draw.circle(halo, (*col, int(60 + 110 * lleno)), (28, 28), int(18 + 8 * lleno))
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
        if not c:
            return
        e = c[2]
        largo = suave(tt / 0.12)
        ancho = max(1, int(9 * e * (1 - tt / 0.45)))
        for i in (-1, 0, 1):
            a = (c[0] + (-46 + i * 26) * e, c[1] - 60 * e)
            b = (a[0] + 80 * e * largo, a[1] + 105 * e * largo)
            pygame.draw.line(surf, (190, 20, 30), a, b, ancho + 4)
            pygame.draw.line(surf, (255, 235, 220), a, b, ancho)

    # ------------------------------------------------------------------ pantalla
    def draw_hud(self, surf):
        play, f, W = self.play, self.play.app.fonts_menu, S.WIDTH
        corazon = iconos.icono("corazon", 30)
        if not self.gratis:
            corazon = corazon.copy()
            corazon.fill((70, 70, 80), special_flags=pygame.BLEND_RGB_MULT)
        ui.text(surf, play.fonts, "Fallo gratis" if self.gratis else "Sin fallos", (24, 32), 18,
                (255, 235, 200) if self.gratis else (255, 120, 100), True, "midleft")
        surf.blit(corazon, corazon.get_rect(midleft=(150, 32)))
        ui.text(surf, play.fonts, f"INTENTO {self.final.derrotas + 1}/{S.FINAL_INTENTOS}", (W - 24, 32), 20,
                (255, 214, 120), True, "midright")
        for i in range(len(PASOS)):
            x = W // 2 + (i - 2) * 34
            hecho = i < self.i or (i == self.i and self.fase == "bien")
            pygame.draw.circle(surf, (255, 214, 90) if hecho else (60, 50, 60), (x, 32), 9)
            pygame.draw.circle(surf, (255, 255, 255), (x, 32), 9 if i != self.i else 12, 2)
        if self.casi > 0:
            ui.text(surf, f, "¡CASI!", (W // 2, 108), 60, (255, 170, 80), True, "center")
            ui.text(surf, f, "Era el fallo gratis", (W // 2, 150), 22, (255, 235, 200), True, "center")
        elif self.fase in ("aviso", "pide"):
            tam = 66 if self.fase == "pide" else 52
            ui.text(surf, f, self.titulo(), (W // 2, 112), tam, (255, 214, 90), True, "center")
        elif self.fase == "mal":
            ui.text(surf, f, "¡NO!", (W // 2, 112), 66, (255, 90, 80), True, "center")
        if self.fase == "pide" or (self.fase == "bien" and self.t < 0.35 and self.casi <= 0):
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
            texto = "SIN TESTIMONIOS" if bien else "FUENTES"
        pygame.draw.rect(surf, (255, 255, 255), caja, 3, border_radius=10)
        ui.text(surf, self.play.fonts, texto, caja.center, 15, (255, 255, 255), True, "center")
