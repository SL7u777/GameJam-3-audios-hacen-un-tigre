"""Eventos del campus: la cola del comedor, la llegada de la burra y la
entrevista sorpresa de Montoya."""
import math

import pygame

from . import content as C
from . import settings as S
from . import ui
from .engine3d import blit_billboard, draw_shadow
from .entities import BELIEVER, Monster, Student
from .rumor import RumorSystem
from .sprites import a_alto

ALMUERZO = (30 / 180, 90 / 180)          # 12:30 pm a 1:30 pm
COLA = pygame.Rect(430, 2405, 260, 60)
PUESTOS = [(665 - i * 19, 2432 + (i % 2) * 6) for i in range(11)]
COLA_LINES = ["¡No se cuelen!", "¿Hoy hay pollo?", "Ya va a abrir...", "Dicen que hay segundo",
              "Guárdame el sitio", "¿Y el ticket?"]


class Eventos:
    def __init__(self, play):
        self.play = play
        rnd = play.rnd
        self.cola = []
        self.almuerzo = 0
        self.t_cola = 0.0
        self.altavoz = False
        self.fase = 0
        self.burra = 0
        self.bus_parado = True
        preguntas = rnd.sample(C.ENTREVISTAS, 2)
        self.pendientes = [(rnd.uniform(0.22, 0.38), preguntas[0]), (rnd.uniform(0.58, 0.72), preguntas[1])]
        self.entrevista = None
        self.rects = []
        self.montoya = None

    # ------------------------------------------------------------------
    def update(self, dt):
        play, p = self.play, self.play.player
        frac = play.time / S.PLAY_SECONDS
        self._comedor(dt, frac)
        en_cola = self.almuerzo == 1 and COLA.collidepoint(p.x, p.y)
        p.lento = 0.55 if en_cola else 1.0
        self._burra(frac)
        if self.montoya:
            self.montoya[0] += 90 * dt
            self.montoya[2] -= dt
            if self.montoya[2] <= 0:
                self.montoya = None
        if self.pendientes and frac >= self.pendientes[0][0] and not p.riding and p.hp > 0 and not play.dentro:
            self._iniciar(self.pendientes.pop(0)[1])

    def _comedor(self, dt, frac):
        play = self.play
        if self.almuerzo == 0 and frac >= ALMUERZO[0]:
            self.almuerzo = 1
            play.rumor.foco = COLA
            for i, spot in enumerate(PUESTOS):
                x, y = play.world.nearest_free(spot[0] + play.rnd.uniform(-160, 160), spot[1] + 120)
                s = Student(x, y, play.rnd.randrange(12), play.rnd)
                s.puesto = spot
                self.cola.append(s)
                play.students.append(s)
            play.toast("12:30 pm — ¡Abrió el comedor! Entra a almorzar (vida al máximo)... pero en la cola "
                       "el chisme corre más rápido.", 5, (255, 220, 150))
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
            s = Student(x, y, play.rnd.randrange(12), play.rnd)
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
                           "t": 0.0, "res": None, "elegida": None, "linea": rnd.choice(C.MONTOYA_INTRO)}
        self.play.audio.play("blip")

    def responder(self, i):
        e, play, p = self.entrevista, self.play, self.play.player
        if not e or e["res"] is not None:
            return
        e["elegida"], e["t"] = i, 0.0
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

    def update_entrevista(self, dt):
        e = self.entrevista
        e["t"] += dt
        if e["res"] is None and e["t"] > S.ENTREVISTA_TIEMPO:
            e["res"], e["t"], e["linea"] = False, 0.0, C.MONTOYA_CALLADO
            self.play.audio.play("hurt")
        elif e["res"] is not None and e["t"] > 2.6:
            play, p = self.play, self.play.player
            if e["elegida"] is not None and e["res"]:
                play.toast("¡La entrevista se hizo viral! La gente verifica antes de reenviar. +1 VERDAD [Q]",
                           4.5, (150, 220, 255))
            elif e["elegida"] is not None:
                self._meme()
            else:
                self._captura()
            self.montoya = [p.x + 45, p.y + 5, 3.0]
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
            s = Student(x, y, play.rnd.randrange(12), play.rnd)
            s.believe()
            s.speech = None
            if i == 0:
                s.say("¡Vi tu video!", "rumor", 2.0)
            play.students.append(s)
        play.toast("Tu respuesta se volvió meme: 3 estudiantes creyeron el rumor. ¡Desmiéntelos antes que se junten!",
                   4.5, (255, 170, 170))

    def _captura(self):
        """No responder: Montoya sube el video igual y una captura se vuelve monstruo."""
        play = self.play
        x, y = self._junto_a_chais(150, 14)
        m = Monster(x, y, 3, tipo="captura")
        m.stun = 1.5
        m.say("¡Tengo tu pantallazo!", "monstruo", 2.2)
        play.monsters.append(m)
        play.audio.play("monster")
        play.toast("Te quedaste callado... Montoya subió el video igual y una CAPTURA se volvió monstruo.",
                   4.5, (255, 150, 150))

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            teclas = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2,
                      pygame.K_KP1: 0, pygame.K_KP2: 1, pygame.K_KP3: 2}
            if ev.key in teclas:
                self.responder(teclas[ev.key])
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            for i, r in enumerate(self.rects):
                if r.collidepoint(ev.pos):
                    self.responder(i)

    # ------------------------------------------------------------------
    # Dibujo
    # ------------------------------------------------------------------
    def drawables(self, items):
        play, p = self.play, self.play.player
        sp = play.sprites
        if self.entrevista:
            x, y = p.x + 45, p.y + 5
            img = sp.montoya["izquierda"][0]
            items.append((x, y, lambda s, c: self._npc(s, c, img, x, y)))
        elif self.montoya:
            x, y = self.montoya[0], self.montoya[1]
            items.append((x, y, lambda s, c: self._npc(s, c, sp.montoya["frente"][0], x, y)))

    @staticmethod
    def _npc(surf, cam, img, x, y):
        draw_shadow(surf, cam, x, y, 12)
        blit_billboard(surf, cam, img, x, y, 0, 56)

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
        e = self.entrevista
        if not e:
            return
        f = self.play.fonts
        velo = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        velo.fill((10, 5, 10, 150))
        surf.blit(velo, (0, 0))
        caja = pygame.Rect(0, 0, 900, 400)
        caja.center = (S.WIDTH // 2, S.HEIGHT // 2 + 10)
        ui.panel(surf, caja, alpha=235, border=S.AMARILLO)
        retrato = a_alto(self.play.sprites.montoya["frente"][0], 196)
        surf.blit(retrato, (caja.x + 97 - retrato.get_width() // 2, caja.y + 120))
        if int(e["t"] * 2) % 2 == 0:
            pygame.draw.circle(surf, (230, 40, 40), (caja.x + 40, caja.y + 34), 9)
        ui.text(surf, f, "REC  ·  ENTREVISTA EN LA UNI", (caja.x + 58, caja.y + 22), 20, (255, 255, 255), True)
        ui.bubble(surf, f, e["linea"], caja.x + 300, caja.y + 92, "normal", 17)
        x0, y = caja.x + 190, caja.y + 120
        for ln in ui.wrap(e["pregunta"], f.get(22, True), caja.right - x0 - 30):
            ui.text(surf, f, ln, (x0, y), 22, (255, 240, 200), True)
            y += 30
        y += 12
        self.rects = []
        for i, op in enumerate(e["opciones"]):
            r = pygame.Rect(x0, y, caja.right - x0 - 30, 44)
            col = (60, 45, 50)
            if e["res"] is not None and e["elegida"] is not None:
                if i == e["ok"]:
                    col = (40, 130, 70)
                elif i == e["elegida"]:
                    col = (150, 40, 40)
            pygame.draw.rect(surf, col, r, border_radius=8)
            pygame.draw.rect(surf, (230, 220, 200), r, 2, border_radius=8)
            ui.text(surf, f, f"[{i + 1}]  {op}", (r.x + 14, r.y + 11), 19, (255, 255, 255), True)
            self.rects.append(r)
            y += 54
        if e["res"] is None:
            frac = max(0.0, 1 - e["t"] / S.ENTREVISTA_TIEMPO)
            barra = pygame.Rect(x0, y + 8, caja.right - x0 - 30, 14)
            col = S.CHAT if frac > 0.5 else (S.AMARILLO if frac > 0.25 else (230, 60, 60))
            ui.bar(surf, barra, frac, col)
