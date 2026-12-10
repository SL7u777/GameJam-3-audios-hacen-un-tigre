"""Poderes con tiempo de Willy, Edy y Darcy en el modo SUSTI.

Willy: llega el grupo de estudio de Rydel y lanza planchas a su lado.
Edy: MODO GOLAZO, patea pelotas que rebotan y cae una lluvia de pelotas sobre los monstruos.
Darcy: CAJA SORPRESA, deja una caja (una a la vez) que revienta con un efecto al azar."""
import math

import pygame

from . import balon

from . import content as C
from . import settings as S
from . import ui
from .engine3d import blit_billboard, draw_shadow, recorta
from .entities import Plancha, Student

VARIANTES = tuple(range(S.VARIANTES_ESTUDIANTE, S.VARIANTES_ESTUDIANTE + 5))
PUESTOS = ((-62, 46), (62, 46), (0, -64), (-92, -14), (92, -14), (0, 92))
SORPRESAS = (("bomba", 0.4), ("cartas", 0.3), ("racimo", 0.3))
NOMBRE_SORPRESA = {"bomba": "¡BOMBAZO!", "cartas": "¡LLUVIA DE CARTAS!", "racimo": "¡RACIMO!"}
ROSA, VERDE, ORO = (240, 120, 160), (120, 230, 140), (255, 214, 70)


DEJA_CAJA = 0.45                # Darcy se arrodilla y deja la caja en el piso


class Poderes:
    """Va en el lugar del grupo secreto de la campaña, así el juego lo actualiza y dibuja solo."""
    ayudo = completas = False

    def __init__(self, play):
        self.play = play
        self.ayudantes, self.lluvia, self.cajas, self.explosiones, self.bombitas = [], [], [], [], []
        self.img_caja = play.sprites.caja_sorpresa
        self.abiertas = []

    # --- interfaz del grupo secreto ------------------------------------------------
    def interaccion(self):
        return None

    def absorber(self, n):
        return n

    def draw_hud(self, surf):
        pass

    def drawables(self, items, vis=None):
        for a in self.ayudantes:
            items.append((a.x, a.y, lambda s, c, a=a: self.play._draw_student(s, c, a)))

    def draw_top(self, surf, cam):
        for a in self.ayudantes:
            if a.speech:
                pr = cam.project_sprite(a.x, a.y, a.height + 6)
                if pr and cam.on_screen(pr[0], pr[1], 0):
                    ui.bubble(surf, self.play.fonts, a.speech[0], pr[0], pr[1] - 14, a.speech[1], 13)

    def mej(self, k, p):
        f = getattr(self.play, "_mej", None)
        return f(k, p) if f else 0

    # --- activar ---------------------------------------------------------------------
    def activar(self, p):
        play = self.play
        dur = {"willy": S.WILLY_DUR, "edy": S.EDY_DUR + 2 * self.mej("golazo_largo", p), "darcy": S.DARCY_DUR}[p.pj]
        p.poder_t = p.poder_max = dur
        if p.pj == "willy":
            self._llamar_grupo(p)
        elif p.pj == "edy":
            p.lluvia_cd = 0.4
            p.say("¡MODO GOLAZO!", "curado", 1.6)
            play.cartel = ("¡MODO GOLAZO!", "Patea pelotas que llueven sobre los monstruos · puntos ×1.5", VERDE, 0.0)
            play.audio.play("shoot")
        else:
            p.caja_cd = 0.0
            p.say("¡Hagan sus apuestas!", "curado", 1.6)
            play.cartel = ("¡CAJA SORPRESA!", "Cajas que revientan: bombazo, cartas o racimo · puntos ×1.5", ROSA, 0.0)
            play.audio.play("source")
        play.effects.append({"type": "polvo", "x": p.x, "y": p.y, "t": 0.0})

    def _llamar_grupo(self, p):
        play = self.play
        p.heal(S.WILLY_CURA)
        p.say("¡Grupo, a mí!", "curado", 1.6)
        otro = next((q for q in play.jugadores if q is not p and q.caido <= 0), None)
        n = 3 + self.mej("grupo_grande", p)
        for i, (dx, dy) in enumerate(PUESTOS[:n]):
            jefe = otro if otro is not None and i == 2 else p
            ang = math.atan2(dy, dx)
            x, y = play.world.nearest_free(jefe.x + math.cos(ang) * 280, jefe.y + math.sin(ang) * 280, Student.radius)
            a = Student(x, y, VARIANTES[i % len(VARIANTES)], play.rnd)
            a.nombre, a.jefe, a.puesto, a.estado = C.CLASE[i % len(C.CLASE)], jefe, (dx, dy), "llega"
            a.ayudante, a.cd, a.bebe, a.antes = True, 0.1 + i * 0.08, None, (jefe.x, jefe.y)
            a.vel, a.atasco, a.rodeo, a.lejos, a.t_llega = (0.0, 0.0), 0.0, 0.0, 0.0, 0.0
            if i == 0:
                a.speech_delay = 2.2
            self.ayudantes.append(a)
        play.cartel = ("¡LLEGÓ EL GRUPO!", "Lanzan planchas a tu lado" + (" (y apoyan a tu pata)" if otro else "")
                       + " · puntos ×1.5", ORO, 0.0)
        play.audio.play("source")

    # --- lógica ----------------------------------------------------------------------
    def update(self, dt):
        play = self.play
        for q in play.jugadores:
            if getattr(q, "deja_caja", 0.0) > 0:
                q.deja_caja = max(0.0, q.deja_caja - dt)
            if q.poder_t > 0:
                q.poder_t = max(0.0, q.poder_t - dt)
                if q.pj == "edy":
                    self._llover(q, dt)
                elif q.pj == "darcy":
                    q.caja_cd -= dt
                    if q.caja_cd <= 0 and not any(c["dueno"] is q for c in self.cajas):
                        mx, my = q.mira if math.hypot(*q.mira) > 0.1 else (0.0, 1.0)
                        q.deja_caja = DEJA_CAJA
                        self.cajas.append({"x": q.x + mx * 20, "y": q.y + my * 14, "t": -DEJA_CAJA, "dueno": q,
                                           "mecha": S.DARCY_MECHA * 0.75 ** self.mej("mecha_corta", q)})
                        play.sonar("pickup", q.x, q.y)
        self._ayudantes(dt)
        self._caer(dt)
        self._cajas(dt)
        for e in self.explosiones:
            if e["t"] == 0.0:
                play.particulas.explosion(e["x"], e["y"], e["r"], e["col"])
            e["t"] += dt
        self.explosiones = [e for e in self.explosiones if e["t"] < 0.6]

    def _ayudantes(self, dt):
        play = self.play
        willy = next((q for q in play.jugadores if q.pj == "willy"), None)
        for a in self.ayudantes:
            a.tick_speech(dt)
            if getattr(a, "speech_delay", 0) > 0:
                a.speech_delay -= dt
                if a.speech_delay <= 0:
                    a.say("¡Llegó el grupo!", "curado", 1.6)
            jefe = a.jefe
            if a.estado != "se_va" and (willy is None or willy.poder_t <= 0):
                a.estado, a.bebe = "se_va", None
                a.say(play.rnd.choice(("¡Suerte!", "¡Nos vemos!", "¡A estudiar!")), "curado", 1.4)
                a.huida = (a.x - jefe.x, a.y - jefe.y)
            if a.estado == "se_va":
                hx, hy = a.huida
                d = math.hypot(hx, hy) or 1
                a.x, a.y = a.x + hx / d * 260 * dt, a.y + hy / d * 260 * dt
                a.mira, a.andando = (hx / d, hy / d), True
                a.anim_t += dt * 1.4
                a.fuera = getattr(a, "fuera", 0.0) + dt
                continue
            if a.estado == "bebe":                      # se toma el Hey Fit antes de ayudar
                a.t_bebe += dt
                a.bebe = a.t_bebe / S.WILLY_TRAGO
                if a.t_bebe >= S.WILLY_TRAGO:
                    a.estado, a.bebe, a.vel = "apoya", None, (0.0, 0.0)
                    play.effects.append({"type": "polvo", "x": a.x, "y": a.y, "t": 0.0})
                    play.sonar("cure", a.x, a.y)
                continue
            resta = self._seguir(a, dt)
            if a.estado == "llega":
                a.t_llega += dt
                if resta < 24 or a.t_llega > 1.4:
                    a.estado, a.t_bebe, a.bebe, a.andando = "bebe", 0.0, 0.0, False
                continue
            a.cd -= dt
            blanco = self._cercano(a.x, a.y, S.WILLY_ALCANCE)
            if blanco is not None:
                if not a.andando:
                    self._mirar_a(a, blanco.x - a.x, blanco.y - a.y)
                if a.cd <= 0:
                    a.cd = S.WILLY_CADENCIA * 0.75 ** self.mej("apuntes", willy)
                    self._lanzar(a, blanco)
        self.ayudantes = [a for a in self.ayudantes if getattr(a, "fuera", 0.0) < 1.6]

    def _seguir(self, a, dt):
        """Camina al paso de su jefe hacia su sitio, sin frenar y arrancar, y rodea las paredes.
        Devuelve cuánto le falta."""
        play, world, jefe = self.play, self.play.world, a.jefe
        for k in (1.0, 0.6, 0.3, 0.0):                 # si el sitio cae dentro de una pared, más pegado
            tx, ty = jefe.x + a.puesto[0] * k, jefe.y + a.puesto[1] * k
            if not world.blocked(tx, ty, a.radius):
                break
        paso = max(dt, 1e-3)
        jx, jy = (jefe.x - a.antes[0]) / paso, (jefe.y - a.antes[1]) / paso
        if math.hypot(jx, jy) > 500:                    # el jefe apareció en otro sitio
            jx = jy = 0.0
        a.antes = (jefe.x, jefe.y)
        dx, dy = tx - a.x, ty - a.y
        resta = math.hypot(dx, dy)
        quieto = math.hypot(jx, jy) < 20
        if quieto and resta < (26 if not a.andando else 6):
            quiere = (0.0, 0.0)
        else:
            quiere = (jx + dx * 4, jy + dy * 4)
        if a.rodeo > 0:
            a.rodeo -= dt
            flujo = getattr(play, "flujos", {}).get(id(jefe), world.flujo)
            if flujo:
                nx, ny = flujo.siguiente(a.x, a.y, tx, ty)
                d = math.hypot(nx - a.x, ny - a.y) or 1
                quiere = ((nx - a.x) / d * 260, (ny - a.y) / d * 260)
        v = math.hypot(*quiere)
        tope = 360 if a.estado == "llega" else 300
        if v > tope:
            quiere = (quiere[0] * tope / v, quiere[1] * tope / v)
            v = tope
        k = min(1.0, dt * 9)
        a.vel = (a.vel[0] + (quiere[0] - a.vel[0]) * k, a.vel[1] + (quiere[1] - a.vel[1]) * k)
        x, y = world.move(a.x, a.y, a.vel[0] * dt, a.vel[1] * dt, a.radius)
        real = math.hypot(x - a.x, y - a.y) / paso
        a.x, a.y = x, y
        a.atasco = a.atasco + dt if v > 60 and real < v * 0.35 else 0.0
        if a.atasco > 0.25:
            a.rodeo, a.atasco = 1.0, 0.0
        a.lejos = a.lejos + dt if math.hypot(jefe.x - a.x, jefe.y - a.y) > 420 and a.estado != "llega" else 0.0
        if a.lejos > 2.0:                              # se quedó atrás: reaparece a su lado
            a.x, a.y = world.nearest_free(jefe.x, jefe.y, a.radius)
            a.lejos = 0.0
            play.effects.append({"type": "polvo", "x": a.x, "y": a.y, "t": 0.0})
        a.andando = real > (20 if a.andando else 45)
        if a.andando:
            self._mirar_a(a, a.vel[0], a.vel[1])
            a.anim_t += dt * max(0.7, min(1.5, real / 170))
        else:
            a.anim_t = 0.0
        return resta

    @staticmethod
    def _mirar_a(a, dx, dy):
        """Sólo se voltea si el cambio es claro: así no parpadea entre dos lados."""
        d = math.hypot(dx, dy)
        if d > 1e-3:
            m = math.hypot(*a.mira) or 1
            if (a.mira[0] * dx + a.mira[1] * dy) / (m * d) < 0.85:
                a.mira = (dx / d, dy / d)

    def _cercano(self, x, y, alcance):
        mejor, md = None, alcance
        for m in self.play.monsters:
            if getattr(m, "inmune", False):
                continue
            d = math.hypot(m.x - x, m.y - y)
            if d < md:
                mejor, md = m, d
        return mejor

    def _lanzar(self, a, m):
        dx, dy = m.x - a.x, m.y - a.y
        d = math.hypot(dx, dy) or 1
        pl = Plancha(a.x, a.y, dx / d, dy / d)
        a.lanzo, a.mira = self.play.anim, (dx / d, dy / d)
        pl.dueno = next((q for q in self.play.jugadores if q.pj == "willy"), a.jefe)
        self.play.planchas.append(pl)
        self.play.sonar("shoot", a.x, a.y)

    def _llover(self, q, dt):
        q.lluvia_cd -= dt
        if q.lluvia_cd > 0:
            return
        q.lluvia_cd = S.EDY_LLUVIA_CADA
        rnd = self.play.rnd
        cerca = sorted((m for m in self.play.monsters if math.hypot(m.x - q.x, m.y - q.y) < S.EDY_ALCANCE),
                       key=lambda m: math.hypot(m.x - q.x, m.y - q.y))
        for i in range(S.EDY_LLUVIA_N + 2 * self.mej("mas_lluvia", q)):
            if i < len(cerca):
                x, y = cerca[i].x + rnd.uniform(-20, 20), cerca[i].y + rnd.uniform(-20, 20)
            else:
                ang, r = rnd.uniform(0, math.tau), rnd.uniform(140, S.EDY_ALCANCE * 0.8)
                x, y = q.x + math.cos(ang) * r, q.y + math.sin(ang) * r
            self.lluvia.append({"x": x, "y": y, "t": -i * 0.08, "dueno": q})

    def _caer(self, dt):
        for b in self.lluvia:
            b["t"] += dt
            if b["t"] >= S.EDY_CAIDA and not b.get("cayo"):
                b["cayo"] = True
                if self._area(b["x"], b["y"], S.EDY_RADIO, S.EDY_DANO, b["dueno"]):
                    self.play.float_text(b["x"], b["y"], 40, "¡GOL!", VERDE)
                self.play.effects.append({"type": "polvo", "x": b["x"], "y": b["y"], "t": 0.0})
                self.play.shake = max(self.play.shake, 0.1)
        self.lluvia = [b for b in self.lluvia if b["t"] < S.EDY_CAIDA + 0.25]

    def _cajas(self, dt):
        play = self.play
        for c in self.cajas:
            c["t"] += dt
            if c["t"] >= c["mecha"] and not c.get("abierta"):
                c["abierta"] = True
                self._sorpresa(c)
        for c in self.cajas:
            if c.get("abierta"):
                c["dueno"].caja_cd = S.DARCY_PAUSA * 0.7 ** self.mej("mecha_corta", c["dueno"])
        self.cajas = [c for c in self.cajas if not c.get("abierta")]
        for b in self.bombitas:
            b["t"] += dt
            if b["t"] >= b["dur"] and not b.get("boom"):
                b["boom"] = True
                k = 1 + 0.2 * self.mej("caja_grande", b["dueno"])
                self._area(b["x1"], b["y1"], S.DARCY_RACIMO_RADIO * k, S.DARCY_RACIMO_DANO * k, b["dueno"])
                self.explosiones.append({"x": b["x1"], "y": b["y1"], "r": S.DARCY_RACIMO_RADIO * k, "t": 0.0,
                                         "col": ROSA})
                play.sonar("hit", b["x1"], b["y1"])
        self.bombitas = [b for b in self.bombitas if not b.get("boom")]

    def _sorpresa(self, c):
        play, rnd, p = self.play, self.play.rnd, c["dueno"]
        u, tipo = rnd.random(), SORPRESAS[-1][0]
        for k, w in SORPRESAS:
            if u < w:
                tipo = k
                break
            u -= w
        c["tipo"] = tipo
        self.abiertas.append(tipo)
        play.float_text(c["x"], c["y"], 60, NOMBRE_SORPRESA[tipo], ROSA)
        nv = self.mej("caja_grande", p)
        k = 1 + 0.2 * nv
        if tipo == "bomba":
            self._area(c["x"], c["y"], S.DARCY_BOMBA_RADIO * k, S.DARCY_BOMBA_DANO * k, p)
            self.explosiones.append({"x": c["x"], "y": c["y"], "r": S.DARCY_BOMBA_RADIO * k, "t": 0.0,
                                     "col": (255, 170, 80), "grande": True})
            play.shake = max(play.shake, 0.5)
            play.sonar("tiger", c["x"], c["y"])
        elif tipo == "cartas":
            nc = S.DARCY_CARTAS + 4 * nv
            for i in range(nc):
                a = i / nc * math.tau
                pl = Plancha(c["x"], c["y"], math.cos(a), math.sin(a))
                pl.dueno, pl.carta, pl.atraviesa, pl.dano_x = p, True, set(), 2.0
                play.planchas.append(pl)
            self.explosiones.append({"x": c["x"], "y": c["y"], "r": 90, "t": 0.0, "col": ROSA})
            play.sonar("shoot", c["x"], c["y"])
        else:
            nb = S.DARCY_RACIMO + 2 * nv
            for i in range(nb):
                a = i / nb * math.tau + rnd.uniform(-0.3, 0.3)
                r = rnd.uniform(150, 300)
                self.bombitas.append({"x0": c["x"], "y0": c["y"], "x1": c["x"] + math.cos(a) * r,
                                      "y1": c["y"] + math.sin(a) * r, "t": 0.0, "dur": 0.45 + i * 0.09, "dueno": p})
            play.sonar("wave", c["x"], c["y"])

    def _area(self, x, y, radio, dano, p):
        """Daño en área sin texto por monstruo (serían demasiados). Devuelve cuántos tocó."""
        play, n = self.play, 0
        for m in play.monsters:
            dx, dy = m.x - x, m.y - y
            d = math.hypot(dx, dy) or 1
            if d > radio + m.radius:
                continue
            m.ultimo = p
            if getattr(m, "inmune", False):
                m.hit(0)
                continue
            m.hit(dano)
            n += 1
            if not (m.tiger or getattr(m, "es_jefe", False)):
                m.x, m.y = play.world.move(m.x, m.y, dx / d * 50, dy / d * 50, 10)
                m.stun = max(m.stun, 0.4)
        return n

    # --- dibujo (sobre la oscuridad) ---------------------------------------------------
    def draw_post(self, surf):
        play, cam = self.play, self.play.cam
        for b in self.lluvia:
            k = max(0.0, min(1.0, b["t"] / S.EDY_CAIDA))
            if b["t"] < 0:
                continue
            play._circulo(b["x"], b["y"], S.EDY_RADIO * (0.4 + 0.6 * k), (120, 230, 140), 2, surf)
            draw_shadow(surf, cam, b["x"], b["y"], 6 + 10 * k)
            if not b.get("cayo"):
                self._pelota(surf, b["x"], b["y"], (1 - k) ** 1.6 * 520 + 16, 17)
            else:
                play._circulo(b["x"], b["y"], S.EDY_RADIO * (1 + (b["t"] - S.EDY_CAIDA)), (230, 255, 230), 3, surf)
        for c in self.cajas:
            temblor = math.sin(c["t"] * 40) * 3 * c["t"] / c["mecha"]
            img = self.img_caja
            if int(c["t"] * (4 + 10 * c["t"])) % 2:
                img = img.copy()
                img.fill((70, 40, 40), special_flags=pygame.BLEND_RGB_ADD)
            k = min(1.0, 1 + c["t"] / DEJA_CAJA)
            z = 0.0 if k >= 1 else 26 * (1 - k * k) + abs(math.sin(k * math.pi * 2)) * 3 * (k > 0.7)
            draw_shadow(surf, cam, c["x"], c["y"], 14 - z * 0.2)
            blit_billboard(surf, cam, img, c["x"] + temblor, c["y"], z, 30)
        for b in self.bombitas:
            k = min(1.0, b["t"] / b["dur"])
            x, y = b["x0"] + (b["x1"] - b["x0"]) * k, b["y0"] + (b["y1"] - b["y0"]) * k
            q = cam.project(x, y, math.sin(k * math.pi) * 90 + 6)
            if q:
                r = max(3, int(7 * q[2]))
                pygame.draw.circle(surf, (40, 20, 40), (int(q[0]), int(q[1])), r)
                pygame.draw.circle(surf, ROSA, (int(q[0]), int(q[1])), r, 2)
            play._circulo(b["x1"], b["y1"], S.DARCY_RACIMO_RADIO * 0.6, (240, 120, 160), 1, surf)
        for e in self.explosiones:
            k = min(1.0, e["t"] / 0.3)
            col = e["col"]
            play._circulo(e["x"], e["y"], e["r"] * k, col, 8 if e.get("grande") else 5, surf, 40)
            play._circulo(e["x"], e["y"], e["r"] * k * 0.75, (255, 240, 200), 3, surf, 40)
            if e.get("grande") and e["t"] < 0.25 and S.DESTELLOS:
                pts = cam.poly([(e["x"] + math.cos(i / 32 * math.tau) * e["r"] * k, e["y"] + math.sin(i / 32 * math.tau) * e["r"] * k, 1)
                                for i in range(32)])
                if pts and cam.cerca < 300:            # en primera persona el círculo pasa por la cámara
                    pts = recorta(pts, cam.w, cam.h, 0)
                if len(pts) > 2:
                    caja = pygame.Rect(0, 0, 0, 0).unionall([pygame.Rect(x, y, 1, 1) for x, y in pts])
                    caja = caja.clip(surf.get_rect())
                    if caja.w < 2 or caja.h < 2:
                        continue
                    capa = pygame.Surface(caja.size)
                    f = 1 - e["t"] / 0.25
                    pygame.draw.polygon(capa, (int(170 * f), int(90 * f), int(40 * f)),
                                        [(x - caja.x, y - caja.y) for x, y in pts])
                    surf.blit(capa, caja, special_flags=pygame.BLEND_RGB_ADD)

    def _pelota(self, surf, x, y, z, r0):
        q = self.play.cam.project(x, y, z)
        if not q:
            return
        balon.dibujar(surf, q, max(5, int(r0 * q[2])), self.play.time * 14 + x * 0.05)
