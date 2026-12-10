"""Final verdadero: la gente que ayudaste pelea junto a ti contra el Tigre Supremo.

Lo rodean por detrás y los costados (nunca tapan a los jugadores), le pegan y patean pelotas; el Tigre los barre y
algunos quedan tirados, pero desde el piso igual te pasan planchas para cargar la espada. En el golpe final todos
los que siguen en pie lo agarran para que puedas arremeter.
"""
import math
import random

import pygame

from .engine3d import blit_billboard, draw_shadow
from .entities import Entity, Student
from .sprites import cuadro_patada, vista, paso_de, nombre_hoja, con_lanza

ANGULOS = (205, 335, 240, 300, 270, 180, 0, 222, 318, 160, 20, 255)   # grados alrededor del Tigre (abajo: ustedes)
VICTIMAS = ("oyente", "futbolista", "clase", "oyente", "futbolista", "clase")
PATEAN = ("bryan", "futbolista")
GRITOS = ("¡Toma!", "¡Ahí va!", "¡Suéltalo!", "¡Dale!", "¡No te vas!")
QUEJAS = ("¡Ugh...!", "¡Auch!", "¡Sigan ustedes...!", "¡Ay, mi espalda!")
VUELA = 0.45                     # lo que tarda en caer quien sale despedido
REACCIONES = ("pared", "rodilla", "salto")   # cómo se recupera cada uno de un empujón
RECUPERA = {"pared": 0.95, "rodilla": 1.15, "salto": 0.8}


def f_t(play):
    return play.anim


class Hincha(Entity):
    """Futbolista que llega con Edy."""
    radius = 10
    height = 52

    def __init__(self, x, y, variant, equipo=0):
        super().__init__(x, y)
        self.variant, self.equipo = variant, equipo


class Refuerzos:
    def __init__(self, final):
        self.final = final
        self.rnd = random.Random(11)
        self.ko = 0

    @property
    def gente(self):
        return self.final.aliados

    @property
    def activa(self):
        return (self.final.verdadero or self.final.incompleta) and bool(self.gente)

    def _tigre_xy(self):
        t = self.final.tigre
        return (t.x, t.y) if t is not None else (1300, 3530)

    def puesto(self, i, cerca=False):
        """Lugar de cada uno alrededor del Tigre: lejos para pelear, pegado para agarrarlo."""
        from .decisiones import HOGAR
        cx, cy = self._tigre_xy() if cerca else HOGAR
        ang = math.radians(ANGULOS[i % len(ANGULOS)])
        r = 0.5 if cerca else 1.0
        return cx + math.cos(ang) * 132 * r, cy + math.sin(ang) * 64 * r

    # ------------------------------------------------------------------ órdenes
    def empezar(self):
        """Todos a pelear (al entrar a la arena y al reintentar)."""
        for i, a in enumerate(self.gente):
            if a.get("modo") in ("vuela", "tirado", "recupera"):
                continue
            a["modo"], a["dest"] = "brega", self.puesto(i)
            a["ciclo"] = 0.4 + 0.25 * i
            a["golpe"] = None

    def reiniciar(self):
        """Tras perder: todos de pie en su lugar, listos otra vez."""
        self.ko = 0
        for i, a in enumerate(self.gente):
            e = a["e"]
            a["modo"], a["dest"], a["golpe"], a["ciclo"] = "brega", self.puesto(i), None, 0.5 + 0.2 * i
            e.x, e.y = a["dest"]
            e.brinco = 0.0
        self.empezar()

    def agarrar(self):
        """Mientras cargan la espada: los que siguen de pie se le tiran encima y lo retienen."""
        if not self.activa:
            return
        self.reteniendo = True
        for i, a in enumerate(self.gente):
            if a.get("modo") in ("brega", None):
                a["modo"], a["golpe"] = "agarra", None
        quien = next((a["e"] for a in self.gente if a.get("modo") == "agarra" and a["rol"] in ("bryan", "willy")), None)
        if quien:
            quien.say("¡LO TENEMOS! ¡CARGUEN!", "curado", 1.0)
        self.final.play.audio.play("gong", 0.5)

    def sacudon(self):
        """Retenido, forcejea y se saca a uno de encima de un manotazo; ese se recupera y vuelve a agarrarlo."""
        if not self.activa:
            return
        agarran = [a for a in self.gente if a.get("modo") == "agarra"]
        if not agarran:
            return
        a = self.rnd.choice(agarran)
        t = self.final.tigre
        t.manotazo = 0.35
        t.respingo = max(t.respingo, 0.15)
        self._despedir(a, 70, temporal=True)
        self.final.play.audio.play("hit", 0.5)

    def levantar_todos(self):
        """Cae el Tigre: hasta los tirados se paran a festejar."""
        for a in self.gente:
            if a.get("modo") in ("vuela", "tirado", "recupera"):
                a["brinco"] = 0.0
            a["modo"] = None
        self.reteniendo = False

    # ------------------------------------------------------------------ el Tigre contraataca
    def _victima(self):
        de_pie = [a for a in self.gente if a.get("modo") in ("brega", "agarra")]
        for rol in VICTIMAS:
            for a in de_pie:
                if a["rol"] == rol:
                    return a
        return None

    def manotazo(self):
        """El Tigre se saca de encima a uno de un zarpazo: sale volando y queda tirado."""
        if not self.activa:
            return
        f, play = self.final, self.final.play
        t, a = f.tigre, self._victima()
        if a is None:
            return
        t.manotazo = 0.45
        t.say(self.rnd.choice(("¡FUERA!", "¡ESTORBAN!", "¡QUÍTATE!")), "tigre", 0.8)
        if f.estado == "decide":
            f.deci.zarpazo = [a["e"].x, a["e"].y, 0.0]
        self._despedir(a, 95)
        play.audio.play("tiger", 0.6)
        play.shake = max(play.shake, 0.35)

    def apartar(self):
        """Antes de atacarte, el Tigre se sacude de encima a todos los que le pegan: salen despedidos y al rato se
        vuelven a parar y siguen peleando."""
        if not self.activa:
            return
        f, play = self.final, self.final.play
        t = f.tigre
        t.manotazo = 0.4
        t.say("¡QUÍTENSE!", "tigre", 0.8)
        play.effects.append({"type": "rugido", "x": t.x, "y": t.y, "t": 0.0, "pego": True})
        play.audio.play("tiger", 0.7)
        play.shake = max(play.shake, 0.4)
        self.reteniendo = False
        for i, a in enumerate(self.gente):
            if a.get("modo") in ("brega", "agarra"):
                self._despedir(a, 62, temporal=True)

    def rugido_ko(self):
        """El rugido bota a uno de los que lo rodean."""
        if not self.activa:
            return
        a = self._victima()
        if a is not None:
            self._despedir(a, 80)

    def _despedir(self, a, fuerza, temporal=False):
        """Sale despedido. Si es un empujón (temporal) se recupera a su manera: estrellado contra el cerco, apoyando
        una rodilla o de un salto. Si no, queda sentado y aturdido (fuera de combate, pero te sigue pasando planchas)."""
        from .final import al_borde, en_cerco
        e = a["e"]
        x, y = self._tigre_xy()
        d = math.hypot(e.x - x, e.y - y) or 1.0
        ux, uy = (e.x - x) / d, (e.y - y) / d
        tipo = REACCIONES[self.gente.index(a) % 3] if temporal else None
        if tipo == "pared":                                   # vuela hasta el cerco y se estrella
            destino = al_borde(e.x + ux * 999, e.y + uy * 999, 16)
        else:
            destino = self.final.play.world.nearest_free(e.x + ux * fuerza, e.y + uy * fuerza * 0.6, 10)
            if not en_cerco(*destino, 14):
                destino = al_borde(*destino, 14)
        a["modo"], a["golpe"], a["reaccion"] = "vuela", None, tipo
        e.mira = (-ux, -uy)                                  # mira al Tigre mientras sale despedido
        a["vuelve"] = "agarra" if getattr(self, "reteniendo", False) else "brega"
        a["vuelo"] = {"x0": e.x, "y0": e.y, "x1": destino[0], "y1": destino[1], "t": 0.0,
                      "lado": 1 if ux >= 0 else -1, "dur": 0.3 if tipo == "pared" else VUELA}
        if not temporal:
            e.say(self.rnd.choice(QUEJAS), "normal", 1.2)
            self.ko += 1

    # ------------------------------------------------------------------ te pasan poder
    def regalo(self, k):
        """Al cargar la espada: alguien (de preferencia los tirados, desde el piso) te lanza un paquete de planchas."""
        if not self.activa:
            return
        play = self.final.play
        tirados = [a for a in self.gente if a.get("modo") == "tirado"]
        otros = [a for a in self.gente if a.get("modo") in ("brega", "agarra")]
        lista = tirados if tirados and self.rnd.random() < 0.65 else (otros or tirados)
        if not lista:
            return
        a = self.rnd.choice(lista)
        q = play.jugadores[min(k, len(play.jugadores) - 1)]
        if a.get("modo") == "tirado":
            a["alza"] = 0.0
        else:
            e = a["e"]
            d = math.hypot(q.x - e.x, q.y - e.y) or 1
            e.lanzo, e.mira = play.anim, ((q.x - e.x) / d, (q.y - e.y) / d)
        self.final.vuelos.append({"img": play.sprites.plancha_pack, "x0": a["e"].x, "y0": a["e"].y, "a": q,
                                  "t": 0.0, "dur": 0.45, "alto": 14, "gira": True})

    # ------------------------------------------------------------------ cada cuadro
    def update(self, dt):
        f = self.final
        for i, a in enumerate(self.gente):
            e, modo = a["e"], a.get("modo")
            if modo == "brega":
                self._brega(i, a, dt)
            elif modo == "agarra":
                x, y = self.puesto(i, cerca=True)
                a["dest"] = (x, y)
                e.brinco = abs(math.sin(f.t * 18 + i)) * 3       # forcejean
            elif modo == "vuela":
                v = a["vuelo"]
                v["t"] += dt
                k = min(1.0, v["t"] / v.get("dur", VUELA))
                e.x, e.y = v["x0"] + (v["x1"] - v["x0"]) * k, v["y0"] + (v["y1"] - v["y0"]) * k
                a["dest"] = (e.x, e.y)
                if k >= 1:
                    a["modo"] = "recupera" if a.get("reaccion") else "tirado"
                    a["rec_t"] = 0.0
                    f.play.effects.append({"type": "polvo", "x": e.x, "y": e.y, "t": 0.0})
                    f.play.audio.play("hit", 0.5)
                    if a.get("reaccion") == "pared":
                        f.play.shake = max(f.play.shake, 0.2)
            elif modo == "recupera":                       # se levanta a su manera y vuelve a la carga
                a["dest"] = (e.x, e.y)
                a["rec_t"] += dt
                if a["rec_t"] >= RECUPERA[a["reaccion"]]:
                    a["modo"], a["vuelo"], a["reaccion"] = a.get("vuelve", "brega"), None, None
                    a["ciclo"] = self.rnd.uniform(0.3, 0.9)
                    if self.rnd.random() < 0.35:
                        e.say(self.rnd.choice(("¡Otra vez!", "¡No me rindo!", "¡Vamos!")), "curado", 0.8)
            elif modo == "tirado":
                a["dest"] = (e.x, e.y)
            if a.get("alza") is not None:
                a["alza"] += dt
                if a["alza"] > 0.5:
                    a["alza"] = None
        self._planchas_de_afuera(dt)
        f._caminar_aliados(dt)
        for a in self.gente:                                     # pelean mirando al Tigre
            if a.get("modo") in ("brega", "agarra") and not a["e"].andando and f.tigre is not None:
                e = a["e"]
                d = math.hypot(f.tigre.x - e.x, f.tigre.y - e.y) or 1.0
                e.mira = ((f.tigre.x - e.x) / d, (f.tigre.y - e.y) / d)

    def _planchas_de_afuera(self, dt):
        """Mientras forman la Espada de la Verdad, el público de afuera del cerco también te lanza sus planchas."""
        from .decisiones import COMPLETA
        f = self.final
        d = f.deci
        if f.estado != "decide" or d.paso != "carga" or d.fase not in ("pide", "bien") or f.arena is None:
            return
        if d.fase == "bien" and d.t > COMPLETA:
            return
        self.afuera_t = getattr(self, "afuera_t", 0.0) - dt
        if self.afuera_t > 0:
            return
        self.afuera_t = 0.22
        gente = [g for g in f.arena.gente if not getattr(g, "monstruo", False)]
        if not gente:
            return
        g = self.rnd.choice(gente)
        q = self.rnd.choice(f.play.jugadores)
        d = math.hypot(q.x - g.x, q.y - g.y) or 1
        g.lanzo, g.mira = f.play.anim, ((q.x - g.x) / d, (q.y - g.y) / d)
        f.vuelos.append({"img": f.play.sprites.plancha_pack, "x0": g.x, "y0": g.y, "a": q, "t": 0.0, "dur": 0.6,
                         "alto": 13, "gira": True})
        if not g.speech and self.rnd.random() < 0.15:
            g.say(self.rnd.choice(("¡Toma la mía!", "¡Fuerza, Chais!", "¡Con todo!")), "curado", 0.9)

    def _brega(self, i, a, dt):
        """Se acercan a pegarle y vuelven; Edy y los futbolistas le patean pelotas."""
        f, play, e = self.final, self.final.play, a["e"]
        base = self.puesto(i)
        g = a.get("golpe")
        if g is not None:
            g += dt
            a["golpe"] = g
            x, y = self._tigre_xy()
            d = math.hypot(x - base[0], y - base[1]) or 1.0
            entra = 46 if g < 0.18 else 0                       # se lanza, pega y vuelve
            a["dest"] = (base[0] + (x - base[0]) / d * entra, base[1] + (y - base[1]) / d * entra)
            if g - dt < 0.14 <= g and f.tigre is not None:
                t = f.tigre
                t.respingo = max(t.respingo, 0.1)
                t.golpe_dir = ((x - base[0]) / d, (y - base[1]) / d * 0.5)
                play.sonar("hit", t.x, t.y)
                if self.rnd.random() < 0.3:
                    e.say(self.rnd.choice(GRITOS), "curado", 0.7)
            if g > 0.45:
                a["golpe"] = None
            return
        a["dest"] = base
        a["ciclo"] = a.get("ciclo", 1.0) - dt
        if a["ciclo"] > 0 or e.andando:
            return
        if a["rol"] in PATEAN:
            a["ciclo"] = self.rnd.uniform(2.6, 3.6)
            f.apoyo(a=a)
        else:
            a["ciclo"] = self.rnd.uniform(1.3, 2.5)
            a["golpe"] = 0.0

    # ------------------------------------------------------------------ dibujo
    def _hoja_cae(self, e):
        """La hoja de caída de cada uno (assets/personajes/*_cae.png)."""
        from . import content as C
        from . import settings as S
        if isinstance(e, Hincha):
            nombre = f"futbol_{e.equipo}_{e.variant}"
        elif isinstance(e, Student):
            v = e.variant
            nombre = f"estudiante_{v:02d}" if v < S.VARIANTES_ESTUDIANTE else "clase_" + C.CLASE[v - S.VARIANTES_ESTUDIANTE].lower()
        else:
            nombre = getattr(e, "hoja", None)
        return self.final.play.sprites.cae(nombre) if nombre else None

    def dibujar(self, surf, cam, a):
        play = self.final.play
        e, sp = a["e"], play.sprites
        if isinstance(e, Student) and getattr(e, "bebe", None) is not None:
            play._draw_student(surf, cam, e)
            return
        v = vista(cam, e.x, e.y, e.mira)
        if isinstance(e, Hincha):
            img = paso_de(sp.futbol[e.equipo][e.variant][v], e.paso)
        elif isinstance(e, Student):
            img = paso_de(sp.students[e.variant][v], e.paso)
        else:
            img = paso_de(getattr(sp, e.hoja)[v], e.paso)
        alto = e.height
        img, alto = sp.festejo(nombre_hoja(e), v, img, alto, getattr(e, "festeja_f", None))
        if getattr(e, "patada", None) is not None:
            normal = img
            img = sp.patea(nombre_hoja(e))[v][cuadro_patada(e.patada)]
            alto *= img.get_height() / normal.get_height()
        img, alto = con_lanza(sp, e, v, img, alto, play.anim)
        z, ang, modo = getattr(e, "brinco", 0.0), 0.0, a.get("modo")
        sx = sy = 1.0
        cuadro = None                                            # cuadro de la hoja de caída (None: de pie)
        if modo == "vuela":
            vu = a["vuelo"]
            k = min(1.0, vu["t"] / vu.get("dur", VUELA))
            cuadro = 0
            if a.get("reaccion") == "pared":                     # sale disparado, casi recto, contra el cerco
                z += 16 + math.sin(math.pi * k) * 10
            else:
                z += math.sin(math.pi * k) * 46
                ang = vu["lado"] * 14 * math.sin(math.pi * k)    # da un medio giro en el aire
        elif modo == "recupera":
            r, s_ = a["reaccion"], a["rec_t"]
            if r == "pared":                                     # se estrella, se desliza sentado y sacude la cabeza
                if s_ < 0.15:
                    cuadro, sx, sy, z = 0, 0.74, 1.08, 16.0
                elif s_ < 0.4:
                    k = (s_ - 0.15) / 0.25
                    cuadro, z = 0, 16 * (1 - k)
                elif s_ < 0.7:
                    cuadro = 1
                else:
                    ang = math.sin((s_ - 0.7) * 30) * 7 * (1 - (s_ - 0.7) / 0.25)
            elif r == "rodilla":                                 # cae sentado, apoya una rodilla y se para
                if s_ < 0.35:
                    cuadro = 1
                    c = max(0.0, 1 - s_ / 0.12)
                    sx, sy = 1 + 0.12 * c, 1 - 0.14 * c
                elif s_ < 0.82:
                    cuadro = 2
                else:
                    z += math.sin(math.pi * (s_ - 0.82) / 0.33) * 6
            else:                                                # de un salto con impulso queda de pie
                if s_ < 0.3:
                    cuadro = 1
                elif s_ < 0.62:
                    cuadro = 0
                    z += math.sin(math.pi * (s_ - 0.3) / 0.32) * 28
                else:
                    k = (s_ - 0.62) / 0.18
                    sx, sy = 1 + 0.12 * (1 - k), 1 - 0.14 * (1 - k)
        elif modo == "tirado":                                   # fuera de combate: sentado, aturdido
            alza = a.get("alza") is not None
            cuadro = 2 if alza else 1                            # se incorpora en una rodilla para lanzarte planchas
            ang = 0 if alza else math.sin(f_t(play) * 3 + id(e) % 7) * 4
        if cuadro is not None:
            hoja = self._hoja_cae(e)
            if hoja is not None:
                normal = img
                img = hoja[v][cuadro]
                alto = e.height * img.get_height() / normal.get_height()
        draw_shadow(surf, cam, e.x, e.y, 12 if modo == "tirado" else 10)
        if (sx, sy) != (1.0, 1.0):
            img = pygame.transform.scale(img, (max(1, round(img.get_width() * sx)), max(1, round(img.get_height() * sy))))
            alto *= sy
        if ang:
            h0 = img.get_height()
            img = pygame.transform.rotate(img, ang)
            alto *= img.get_height() / h0
        blit_billboard(surf, cam, img, e.x, e.y, z, alto)
