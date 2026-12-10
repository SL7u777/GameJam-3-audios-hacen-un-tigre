"""Eventos del campus: la cola del comedor, la llegada de la burra y
Montoya, que recorre el campus buscando a Chais para entrevistarlo."""
import math

import pygame

from . import content as C
from . import settings as S
from . import ui
from .dialogo import CAJA, DORADO, LETRAS_POR_SEG, Boca, escribir, marco
from .engine3d import blit_billboard, draw_shadow
from .entities import BELIEVER, Embestidora, Entity, Student
from .guia import imagen
from .iconos import icono
from .rumor import RumorSystem
from .sprites import vista, paso_de

ALMUERZO = (30 / 180, 90 / 180)          # 12:30 pm a 1:30 pm
COLA = pygame.Rect(430, 2405, 260, 60)
PUESTOS = [(665 - i * 19, 2432 + (i % 2) * 6) for i in range(11)]
MONTOYA_VEL = 150
MONTOYA_CD = 60.0
MONTOYA_GRITOS = ("¡Joven! ¡Joven!", "¡Una preguntita!", "¡Para el canal!", "¡Espere, joven!")
COLA_LINES = ["¡No se cuelen!", "¿Hoy hay pollo?", "Ya va a abrir...", "Dicen que hay segundo",
              "Guárdame el sitio", "¿Y el ticket?"]


class Reportero(Entity):
    radius = 12
    height = 56

    def __init__(self, x, y):
        super().__init__(x, y)
        self.yendo = 0.0          # > 0: ya entrevistó y se aleja
        self.quieto = 0.0         # tiempo sin avanzar (para destrabarlo)


class Eventos:
    def __init__(self, play):
        self.play = play
        self.cola = []
        self.almuerzo = 0
        self.t_cola = 0.0
        self.altavoz = False
        self.fase = 0
        self.burra = 0
        self.bus_parado = True
        self.preguntas = []
        self.entrevista = None
        self.rects = []
        self.montoya = None
        self.objetivo = None       # a quién sigue o entrevista Montoya
        self.montoya_cd = 20.0     # cuenta solo después de la primera fuente

    # ------------------------------------------------------------------
    def update(self, dt):
        play, p = self.play, self.play.player
        frac = play.time / S.PLAY_SECONDS
        self._comedor(dt, frac)
        en_cola = self.almuerzo == 1 and COLA.collidepoint(p.x, p.y)
        p.lento = 0.55 if en_cola else 1.0
        self._burra(frac)
        self._montoya(dt)

    # ------------------------------------------------------------------
    # Montoya busca a Chais por el campus
    # ------------------------------------------------------------------
    def _pregunta(self):
        if not self.preguntas:
            self.preguntas = list(C.ENTREVISTAS)
            self.play.rnd.shuffle(self.preguntas)
        return self.preguntas.pop()

    def forzar(self, q=None):
        """Pone a Montoya junto a Chais: en el siguiente update empieza la entrevista."""
        p = self.play.player
        self.montoya = Reportero(p.x + 30, p.y)
        if q:
            self.preguntas.append(q)

    def _mas_cercano(self):
        """El jugador libre más cercano a Montoya (cambia solo si el otro está claramente más cerca)."""
        play, m = self.play, self.montoya
        libres = [q for q in play.jugadores if not q.riding and q.hp > 0 and q.caido <= 0]
        if not m or not libres:
            return libres[0] if libres else play.player
        dist = lambda q: math.hypot(q.x - m.x, q.y - m.y) - (60 if q is self.objetivo else 0)
        return min(libres, key=dist)

    def _montoya(self, dt):
        if not (self.montoya and self.montoya.yendo > 0):
            self.objetivo = self._mas_cercano()
        with self.play._como(self.objetivo or self.play.player):
            self._seguir(dt)

    def _seguir(self, dt):
        play, p = self.play, self.play.player
        m = self.montoya
        if not m:
            if any(q.sources for q in play.jugadores):
                self.montoya_cd -= dt
            if self.montoya_cd <= 0 and not play.dentro and not p.riding and play.final.estado is None:   # tras el Tigre ya no hay nota
                self._aparecer()
            return
        m.tick_speech(dt)
        if m.yendo > 0:
            m.yendo -= dt
            self._caminar(m, m.x + m.mira[0] * 100, m.y + m.mira[1] * 100, dt, 110)
            if m.yendo <= 0:
                self.montoya, self.montoya_cd = None, MONTOYA_CD
            return
        d = math.hypot(p.x - m.x, p.y - m.y)
        libre = not play.dentro and not p.riding and p.hp > 0
        if d < 55 and libre:
            m.andando = False
            m.mira = ((p.x - m.x) / (d or 1), (p.y - m.y) / (d or 1))
            self._iniciar(self._pregunta())
            return
        if not libre:
            m.andando = False
            return
        antes = (m.x, m.y)
        self._caminar(m, p.x, p.y, dt, MONTOYA_VEL)
        avance = math.hypot(m.x - antes[0], m.y - antes[1])
        m.quieto = m.quieto + dt if avance < MONTOYA_VEL * dt * 0.3 else 0.0
        if m.quieto > 2.5 or d > 1200:
            m.x, m.y = self._junto_a_chais(260)
            m.quieto = 0.0
        if not m.speech and d < 420 and play.rnd.random() < dt * 0.5:
            m.say(play.rnd.choice(MONTOYA_GRITOS), "normal", 1.8)

    def _aparecer(self):
        play, p = self.play, self.play.player
        for _ in range(20):
            a = play.rnd.uniform(0, math.tau)
            x, y = p.x + math.cos(a) * 550, p.y + math.sin(a) * 550
            if not play.world.blocked(x, y, 12):
                break
        else:
            x, y = play.world.nearest_free(x, y)
        self.montoya = Reportero(x, y)
        play.toast("Montoya anda por el campus buscándote para entrevistarte...", 3.5, S.AMARILLO, nivel="ambiente")

    def _caminar(self, m, tx, ty, dt, vel):
        dx, dy = tx - m.x, ty - m.y
        d = math.hypot(dx, dy)
        m.andando = d > 4
        if not m.andando:
            return
        paso = min(d, vel * dt)
        m.x, m.y = self.play.world.move(m.x, m.y, dx / d * paso, dy / d * paso, m.radius)
        m.mira = (dx / d, dy / d)
        m.anim_t += dt

    def _comedor(self, dt, frac):
        play = self.play
        if self.almuerzo == 0 and frac >= ALMUERZO[0]:
            self.almuerzo = 1
            play.rumor.foco = COLA
            for i, spot in enumerate(PUESTOS):
                x, y = play.world.nearest_free(spot[0] + play.rnd.uniform(-160, 160), spot[1] + 120)
                s = Student(x, y, play.rnd.randrange(S.VARIANTES_ESTUDIANTE), play.rnd)
                s.puesto = spot
                self.cola.append(s)
                play.students.append(s)
            play.toast("12:30 pm — ¡Abrió el comedor! Almorzar te llena la vida (ojo: en la cola corre el chisme).",
                       5, (255, 220, 150), icono=icono("corazon", 30))
        elif self.almuerzo == 1:
            self.t_cola += dt
            vivos = [s for s in self.cola if s.alive]
            for s in vivos:
                if s.state == BELIEVER:
                    continue
                d = math.hypot(s.x - s.puesto[0], s.y - s.puesto[1])
                s.target = s.puesto
                s.wait = 0.6 if d < 8 else 0.0
                if d < 8 and not s.speech and play.rnd.random() < dt * 0.06:
                    s.say(play.rnd.choice(COLA_LINES), "normal", 1.8)
            if not self.altavoz and self.t_cola > 9 and vivos:
                self.altavoz = True
                s = play.rnd.choice(vivos)
                s.believe()
                s.say("¡Escuchen este audio!", "rumor", 2.5)
                play.audio.play("seed")
                play.toast("En la cola alguien puso el audio en altavoz...", 3, (180, 255, 190), nivel="ambiente")
            if frac >= ALMUERZO[1]:
                self.almuerzo = 2
                play.rumor.foco = None
                for s in vivos:
                    s.target = (s.x, s.y + 60)
                    s.wait = 0
                play.toast("1:30 pm — Se acabó el almuerzo", 3, nivel="ambiente")

    def _burra(self, frac):
        play = self.play
        fase = RumorSystem.phase(frac)
        if fase > self.fase:
            self.fase = fase
            self.burra = fase
        bus = play.bus
        llego = bus.stopped and not self.bus_parado
        self.bus_parado = bus.stopped
        if not (llego and self.burra) or bus.stop_name() == "Paradero Rectorado":
            return             # junto al Rectorado no bajan: llegarían sin darte tiempo
        n_creen = self.burra + 1
        self.burra = 0
        ang = bus.ang + math.pi / 2
        for i in range(6):
            lado = 1 if i % 2 else -1
            x = bus.x + math.cos(ang) * 55 * lado + play.rnd.uniform(-40, 40)
            y = bus.y + math.sin(ang) * 55 * lado + play.rnd.uniform(-40, 40)
            x, y = play.world.nearest_free(x, y)
            s = Student(x, y, play.rnd.randrange(S.VARIANTES_ESTUDIANTE), play.rnd)
            play.students.append(s)
            if i < n_creen:
                s.believe()
        bus.say("¡Llegó la burra!", "normal", 3)
        play.audio.play("honk")
        play.toast(f"¡Llegó la burra a {bus.stop_name()}! Bajan estudiantes... "
                   f"{n_creen} escucharon el audio en el bus.", 4.5, (255, 230, 140))

    # ------------------------------------------------------------------
    # Entrevista de Montoya
    # ------------------------------------------------------------------
    def _iniciar(self, q):
        rnd = self.play.rnd
        orden = list(range(3))
        rnd.shuffle(orden)
        self.entrevista = {"pregunta": q[0], "opciones": [q[1][i] for i in orden], "ok": orden.index(q[2]),
                           "t": 0.0, "res": None, "elegida": None, "linea": rnd.choice(C.MONTOYA_INTRO),
                           "c": 0.0, "abierto": 0.0, "sel": 0}
        self.boca = Boca(self.play, "montoya")

    def responder(self, i):
        with self.play._como(self.objetivo or self.play.player):
            self._responder(i)

    def _responder(self, i):
        e, play, p = self.entrevista, self.play, self.play.player
        if not e or e["res"] is not None:
            return
        e["elegida"], e["t"], e["c"] = i, 0.0, 0.0
        e["res"] = i == e["ok"]
        if e["res"]:
            e["linea"] = play.rnd.choice(C.MONTOYA_BIEN)
            for s in play.students:
                if s.state == BELIEVER and math.hypot(s.x - p.x, s.y - p.y) < 550:
                    s.cure()
                    play.stats["curados"] += 1
            for m in play.monsters:
                if math.hypot(m.x - p.x, m.y - p.y) < 550:
                    m.hit(20, stun=2.0)
            p.wave_charges += 1
            play.effects.append({"type": "wave", "x": p.x, "y": p.y, "t": 0.0})
            play.audio.play("source")
        else:
            e["linea"] = play.rnd.choice(C.MONTOYA_MAL)
            play.audio.play("hurt")

    def _dicho(self):
        e = self.entrevista
        return e["linea"] + "  " + e["pregunta"] if e["res"] is None else e["linea"]

    def update_entrevista(self, dt):
        with self.play._como(self.objetivo or self.play.player):
            self._avanzar(dt)

    def _avanzar(self, dt):
        e = self.entrevista
        texto = self._dicho()
        antes = int(e["c"])
        e["c"] = min(len(texto), e["c"] + dt * LETRAS_POR_SEG)
        for k in range(antes, int(e["c"])):
            self.boca.letra(texto[k], k)
        self.boca.update(dt, e["c"] < len(texto))
        e["abierto"] += dt
        if e["res"] is not None or e["c"] >= len(texto):     # el tiempo para responder corre al terminar la pregunta
            e["t"] += dt
        if e["res"] is None and e["t"] > S.ENTREVISTA_TIEMPO:
            e["res"], e["t"], e["linea"], e["c"] = False, 0.0, C.MONTOYA_CALLADO, 0.0
            self.play.audio.play("hurt")
        elif e["res"] is not None and e["t"] > 2.6:
            play, p = self.play, self.play.player
            if e["elegida"] is not None and e["res"]:
                tecla = "L" if play.coop and p is play.jugadores[1] else "Q"
                play.toast(f"¡Tu entrevista se hizo viral! +1 verdad [{tecla}]", 4, (150, 220, 255))
            elif e["elegida"] is not None:
                self._meme()
            else:
                self._captura()
            m = self.montoya or Reportero(p.x + 30, p.y)
            dx, dy = m.x - p.x, m.y - p.y
            d = math.hypot(dx, dy) or 1
            m.mira, m.yendo, m.speech = (dx / d, dy / d), 4.0, None
            self.montoya = m
            self.entrevista = None

    def _junto_a_chais(self, dist, r=12):
        play, p = self.play, self.play.player
        for k in range(12):
            # hacia el sur (más cerca de la cámara) para que se vean bien
            a = math.pi / 2 + play.rnd.uniform(-1.0, 1.0) * (1 + k / 4)
            x, y = play.world.nearest_free(p.x + math.cos(a) * dist, p.y + math.sin(a) * dist, r)
            if not play.world.blocked(x, y, r):
                return x, y
        return play.world.nearest_free(p.x, p.y + dist, r)

    def _meme(self):
        """Respuesta mala: 3 que vieron el video lo creen y llegan juntos."""
        play = self.play
        cx, cy = self._junto_a_chais(120)
        for i in range(3):
            a = i / 3 * math.tau
            x, y = play.world.nearest_free(cx + math.cos(a) * 16, cy + math.sin(a) * 16, 10)
            s = Student(x, y, play.rnd.randrange(S.VARIANTES_ESTUDIANTE), play.rnd)
            s.believe()
            s.speech = None
            if i == 0:
                s.say("¡Vi tu video!", "rumor", 2.0)
            play.students.append(s)
        play.toast("¡Tu respuesta se volvió meme! 3 creen el rumor: desmiéntelos antes de que se junten.",
                   4.5, (255, 170, 170), icono=imagen(play.sprites, "monstruo", 30))

    def _captura(self):
        """No responder: Montoya sube el video igual y una captura se vuelve monstruo."""
        play = self.play
        x, y = self._junto_a_chais(150, 14)
        m = Embestidora(x, y, 3)
        m.stun = 1.5
        m.say("¡Tengo tu pantallazo!", "monstruo", 2.2)
        play.monsters.append(m)
        play.audio.play("monster")
        play.toast("Te quedaste callado... y una CAPTURA de tu video se volvió monstruo.", 4.5, (255, 150, 150),
                   icono=imagen(play.sprites, "monstruo", 30))

    def _controles(self):
        """Arriba, abajo y confirmar de quien responde (en cooperativo, el J2 usa flechas y J/K)."""
        if self.play.coop and self.objetivo is self.play.jugadores[1]:
            return (pygame.K_UP,), (pygame.K_DOWN,), (pygame.K_j, pygame.K_k), "FLECHAS y J"
        return (pygame.K_w, pygame.K_UP), (pygame.K_s, pygame.K_DOWN), (pygame.K_SPACE, pygame.K_e, pygame.K_RETURN), "W/S y ESPACIO"

    def handle_event(self, ev):
        e = self.entrevista
        if ev.type == pygame.KEYDOWN:
            teclas = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2,
                      pygame.K_KP1: 0, pygame.K_KP2: 1, pygame.K_KP3: 2}
            sube, baja, ok, _ = self._controles()
            if ev.key in teclas:
                self.responder(teclas[ev.key])
            elif e and e["res"] is None and ev.key in sube + baja:
                e["sel"] = (e["sel"] + (1 if ev.key in baja else -1)) % 3
                self.play.audio.play("toc")
            elif e and ev.key in ok:
                self.responder(e["sel"])
        elif ev.type == pygame.MOUSEMOTION and e:
            for i, r in enumerate(self.rects):
                if r.collidepoint(ev.pos):
                    e["sel"] = i
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for i, r in enumerate(self.rects):
                if r.collidepoint(ev.pos):
                    self.responder(i)

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def drawables(self, items):
        m = self.montoya
        if m:
            items.append((m.x, m.y, lambda s, c: self._npc(s, c, m)))

    def _npc(self, surf, cam, m):
        draw_shadow(surf, cam, m.x, m.y, 12)
        img = paso_de(self.play.sprites.montoya[vista(cam, m.x, m.y, m.mira)], m.paso)
        blit_billboard(surf, cam, img, m.x, m.y, 0, m.height, cache=True)

    def draw_top(self, surf, cam):
        m = self.montoya
        if not m:
            return
        pr = cam.project_sprite(m.x, m.y, m.height + 6)
        if pr and cam.on_screen(pr[0], pr[1], 0):
            if m.speech:
                ui.bubble(surf, self.play.fonts, m.speech[0], pr[0], pr[1], m.speech[1])
            elif not m.yendo:
                ui.text(surf, self.play.fonts, "Montoya", (pr[0], pr[1] - 4), 14, S.AMARILLO, True, "midbottom")

    def draw_suelo(self, surf, cam):
        if self.almuerzo != 1:
            return
        pts = cam.poly([(COLA.left, COLA.top, 1), (COLA.right, COLA.top, 1),
                        (COLA.right, COLA.bottom, 1), (COLA.left, COLA.bottom, 1)])
        if len(pts) > 2:
            pygame.draw.polygon(surf, S.AMARILLO, pts, 2)
        pr = cam.project(COLA.centerx, COLA.bottom + 18, 0)
        if pr and cam.on_screen(pr[0], pr[1]):
            ui.text(surf, self.play.fonts, "COLA DEL COMEDOR", (pr[0], pr[1]), 16, S.AMARILLO, True, "center")

    def draw_overlay(self, surf):
        """La entrevista usa el mismo marco que los diálogos; las respuestas van al lado del retrato."""
        e = self.entrevista
        if not e:
            return
        play = self.play
        f = play.app.fonts_menu
        area = marco(surf, f, [self.boca.imagen()], "Montoya  ·  EN VIVO con " + (self.objetivo or play.player).nombre, e["abierto"], entra=e["abierto"])
        rec = (CAJA.right - 30, CAJA.y + 24)
        ui.text(surf, f, "REC · ENTREVISTA EN LA UNI", rec, 18, (255, 255, 255), True, "midright")
        if int(e["t"] * 2) % 2 == 0:
            w = f.get(18, True).size("REC · ENTREVISTA EN LA UNI")[0]
            pygame.draw.circle(surf, (230, 40, 40), (rec[0] - w - 16, rec[1]), 8)
        c = int(e["c"])
        fd = play.app.fonts_dialogo
        escribir(surf, fd, e["linea"], c, area.topleft, area.w, 24, (226, 200, 170), False, 38)
        n = c - len(e["linea"]) - 2 if e["res"] is None else 999
        escribir(surf, fd, e["pregunta"], n, (area.x, area.y + 38), area.w, 28, (255, 240, 200), True, 36)
        self.rects = []
        x0, w = 420, S.WIDTH - 420 - 70
        oy = CAJA.y - 40 - 3 * 62
        for i, op in enumerate(e["opciones"]):
            r = pygame.Rect(x0, oy + i * 62, w, 50)
            col, borde = (48, 30, 40), (170, 150, 150)
            if e["res"] is not None and e["elegida"] is not None:
                if i == e["ok"]:
                    col, borde = (40, 130, 70), (160, 240, 180)
                elif i == e["elegida"]:
                    col, borde = (150, 40, 40), (255, 160, 160)
            elif i == e["sel"] and e["res"] is None:
                col, borde = S.GUINDA, DORADO
            pygame.draw.rect(surf, col, r, border_radius=12)
            pygame.draw.rect(surf, borde, r, 2, border_radius=12)
            ui.text(surf, f, f"[{i + 1}]  {op}", (r.x + 18, r.centery), 22, (255, 255, 255), True, "midleft")
            self.rects.append(r)
        if e["res"] is None:
            frac = max(0.0, 1 - e["t"] / S.ENTREVISTA_TIEMPO)
            barra = pygame.Rect(area.x, CAJA.bottom - 34, area.w - 260, 14)
            col = S.CHAT if frac > 0.5 else (S.AMARILLO if frac > 0.25 else (230, 60, 60))
            ui.bar(surf, barra, frac, col)
            ui.text(surf, f, f"Elige con {self._controles()[3]}", (CAJA.right - 32, CAJA.bottom - 27), 16,
                    (190, 176, 168), False, "midright")
