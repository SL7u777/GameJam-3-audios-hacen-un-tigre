"""Misiones secundarias: Edy (penales), la tesista (encuesta) y Darcy (trilero).

Edy, si le ganas, aparece cada cierto tiempo a patearle pelotazos a los monstruos.
La tesista, si la ayudas, le baja un punto al rector y camina al Rectorado.
Darcy, si le ganas, deja de apostar a chismes y le cuenta la verdad al campus.
Hacer las tres, ayudar al grupo de Rydel y ganar da el final verdadero.
"""
import math

import pygame

from . import balon

from . import content as C
from . import settings as S
from . import ui
from . import vida
from .engine3d import blit_billboard, draw_shadow
from .guia import escala_sobre
from .entities import BELIEVER, Entity
from .minijuegos import Encuesta, Penales, Trilero
from .sprites import PATADA, cuadro_patada, a_alto, vista, paso_de
from .world import ROUTE

BRYAN_POS = (1188, 960)          # al costado de la cancha de pasto
TESISTA_POS = (540, 1965)        # junto a la Fotocopiadora
DARCY_POS = (985, 2790)          # frente a la FIIS, con su mesita de trilero
BRYAN_CADA, BRYAN_DURA = 30.0, 7.0
PELOTA_VEL, PATADA_CD = 560, 0.7
IMPULSO = 0.14                       # Edy toma impulso antes de patear
CAMINO_TESISTA = [(560, 2045), (760, 2045)] + ROUTE[2:]


class NPC(Entity):
    radius = 12
    height = 54

    def __init__(self, x, y, hoja):
        super().__init__(x, y)
        self.hoja = hoja


class Misiones:
    def __init__(self, play):
        self.play = play
        self.bryan = NPC(*BRYAN_POS, "bryan")
        self.bryan.mira = (-1.0, 0.0)
        self.tesista = NPC(*TESISTA_POS, "tesista")
        self.darcy = NPC(*DARCY_POS, "darcy")
        self.darcy_estado = "reto"        # reto -> revancha -> informa
        self.oyentes = []
        self.bryan_estado = "reto"        # reto -> revancha -> ayuda
        self.tesista_estado = "pide"      # pide -> reintento -> camina -> listo
        self.bryan_cd, self.bryan_vis, self.patada = BRYAN_CADA * 0.5, 0.0, 0.0
        self.ayuda = None                 # Bryan que vino a ayudar (aparece junto a Chais)
        self.pelotas = []                 # [x, y, vx, vy, vida]
        self.escudo = 0                   # el rector ignora al próximo monstruo
        self.camino_i = 0
        self.charla_t = 2.0
        self.cutin = 0.0                  # «¡Bryan al rescate!» en pantalla

    @property
    def completas(self):
        return (self.bryan_estado == "ayuda" and self.tesista_estado in ("camina", "listo")
                and self.darcy_estado == "informa" and self.play.secreto.ayudo)

    def _cerca(self, e, r=S.INTERACT_RANGE):
        p = self.play.player
        return math.hypot(e.x - p.x, e.y - p.y) < r

    # ------------------------------------------------------------------
    def interaccion(self):
        if self._cerca(self.bryan) and not self.ayuda:
            return ("Hablar con Edy", "bryan")
        if self.tesista_estado in ("pide", "reintento") and self._cerca(self.tesista):
            return ("Hablar con la tesista", "tesista")
        if self._cerca(self.darcy):
            return ("Hablar con Darcy", "darcy")
        return None

    def interactuar(self, kind):
        play = self.play
        if kind == "bryan":
            if self.bryan_estado == "ayuda":
                play.hablar("Edy", ["bryan"], [C.BRYAN_LISTO])
                return
            lineas = C.BRYAN_RETO if self.bryan_estado == "reto" else [C.BRYAN_REVANCHA]
            play.hablar("Edy", ["bryan"], lineas,
                        opciones=[("¡Va, a los penales!", lambda: play.jugar(Penales(play, self._fin_penales))),
                                  ("Ahora no", None)])
        elif kind == "darcy":
            if self.darcy_estado == "informa":
                play.hablar("Darcy", ["darcy"], [C.DARCY_LISTO])
                return
            lineas = C.DARCY_RETO if self.darcy_estado == "reto" else [C.DARCY_REVANCHA]
            play.hablar("Darcy", ["darcy"], lineas,
                        opciones=[("¡Reparte!", lambda: play.jugar(Trilero(play, self._fin_trilero))),
                                  ("Ahora no", None)])
        elif kind == "tesista":
            lineas = C.TESISTA_PIDE if self.tesista_estado == "pide" else [C.TESISTA_REINTENTO]
            play.hablar("Danna, tesista", ["tesista"], lineas,
                        opciones=[("Te ayudo", lambda: play.jugar(Encuesta(play, self._fin_encuesta))),
                                  ("Ahora no", None)])

    def _fin_penales(self, gano):
        play, p = self.play, self.play.player
        if not gano:
            self.bryan_estado = "revancha"
            play.hablar("Edy", ["bryan"], [C.BRYAN_PERDISTE])
            return
        self.bryan_estado = "ayuda"
        self.bryan_cd = 8.0

        def premio():
            p.ammo = S.PLAYER_MAX_AMMO
            play.toast("¡Planchas al máximo! Edy te cubrirá", 4, (150, 255, 180), nivel="personal")
            play.audio.play("pickup")
            play.desbloquear("edy", "Edy")
            self._aviso_verdadero()
        play.hablar("Edy", ["bryan"], C.BRYAN_GANASTE, al_cerrar=premio)

    def _fin_encuesta(self, gano):
        play = self.play
        if not gano:
            self.tesista_estado = "reintento"
            play.hablar("Danna, tesista", ["tesista"], [C.TESISTA_PERDISTE])
            return
        self.tesista_estado = "camina"

        def premio():
            if play.meter > 0:
                play.meter -= 1
                play.toast(f"Con la tesis, el rector duda del rumor: ({play.meter}/3)", 4.5, (150, 220, 255))
            else:
                self.escudo = 1
                play.toast("El rector ya vio la tesis: no le creerá al próximo monstruo que llegue.", 4.5,
                           (150, 220, 255))
            play.audio.play("source")
            self._aviso_verdadero()
        play.hablar("Danna, tesista", ["tesista"], C.TESISTA_GANASTE, al_cerrar=premio)

    def _fin_trilero(self, gano):
        play = self.play
        if not gano:
            self.darcy_estado = "revancha"
            play.hablar("Darcy", ["darcy"], [C.DARCY_PERDISTE])
            return
        self.darcy_estado = "informa"

        def premio():
            play.toast("Darcy ahora reparte la verdad", 4, (150, 220, 255), nivel="personal")
            play.audio.play("source")
            self._juntar_oyentes()
            play.desbloquear("darcy", "Darcy")
            self._aviso_verdadero()
        play.hablar("Darcy", ["darcy"], C.DARCY_GANASTE, al_cerrar=premio)

    def _juntar_oyentes(self):
        """Unos estudiantes se acercan a escuchar a Darcy (quedan inmunes al rumor)."""
        d = self.darcy
        libres = [s for s in self.play.students if s.state != BELIEVER and not getattr(s, "sentado", False)]
        libres.sort(key=lambda s: math.hypot(s.x - d.x, s.y - d.y))
        for i, s in enumerate(libres[:3]):
            a = math.pi * (0.25 + 0.25 * i)
            s.x, s.y = self.play.world.nearest_free(d.x + math.cos(a) * 46, d.y + math.sin(a) * 40, s.radius)
            s.immune, s.oyente = 1e9, (d.x, d.y)
            s.mira = ((d.x - s.x) / 46, (d.y - s.y) / 46)
            self.oyentes.append(s)

    def _aviso_verdadero(self):
        if self.completas:
            self.play.toast("Ayudaste a Edy, a Danna, a Darcy y al grupo de Rydel... en el Rectorado pasará algo especial.",
                            4.5, (255, 230, 150))

    def absorber(self, puntos):
        """El rector descuenta lo que la tesis ya le explicó."""
        if self.escudo and puntos:
            self.escudo = 0
            self.play.toast("El rector recordó la tesis de Danna y no le hizo caso al monstruo.", 4, (150, 220, 255))
            return puntos - 1
        return puntos

    # ------------------------------------------------------------------
    def update(self, dt):
        play = self.play
        for n in (self.bryan, self.tesista, self.darcy):
            n.tick_speech(dt)
        self.bryan.anim_t += dt
        self.charla_t -= dt
        if self.charla_t <= 0:
            self.charla_t = play.rnd.uniform(4, 7)
            if self.bryan_estado != "ayuda" and self._cerca(self.bryan, 380) and not self.bryan.speech:
                self.bryan.say(play.rnd.choice(("¿Unos penales?", "¡Nadie me la mete!", "¡Ven, Chais!")), "normal", 2.2)
            if self.tesista_estado == "pide" and self._cerca(self.tesista, 380) and not self.tesista.speech:
                self.tesista.say(play.rnd.choice(("¿Una encuesta?", "Es para mi tesis...", "¡Solo un minuto!")),
                                 "normal", 2.2)
            if self._cerca(self.darcy, 380) and not self.darcy.speech:
                frases = C.DARCY_INFORMA if self.darcy_estado == "informa" else ("¿Una manito?", "¡Apuesto a que cierran!",
                                                                                 "¿Dónde está el oficial?")
                self.darcy.say(play.rnd.choice(frases), "curado" if self.darcy_estado == "informa" else "normal", 2.2)
        if self.tesista_estado == "camina":
            self._caminar_tesista(dt)
        if self.bryan_estado == "ayuda":
            self._ayudar(dt)
        self._update_pelotas(dt)
        self.cutin = max(0.0, self.cutin - dt)

    def _caminar_tesista(self, dt):
        t = self.tesista
        tx, ty = CAMINO_TESISTA[self.camino_i]
        dx, dy = tx - t.x, ty - t.y
        d = math.hypot(dx, dy)
        paso = 85 * dt
        t.andando = True
        t.anim_t += dt
        if d <= paso:
            t.x, t.y = tx, ty
            self.camino_i += 1
            if self.camino_i >= len(CAMINO_TESISTA):
                self.tesista_estado = "listo"
        else:
            t.x += dx / d * paso
            t.y += dy / d * paso
            t.mira = (dx / d, dy / d)

    def _ayudar(self, dt):
        play, p = self.play, self.play.player
        if self.ayuda:
            self.bryan_vis -= dt
            b = self.ayuda
            b.tick_speech(dt)
            d = math.hypot(p.x - b.x, p.y - b.y)
            b.andando = d > 90
            if b.andando:
                paso = min(d - 70, 260 * dt)
                b.x, b.y = play.world.move(b.x, b.y, (p.x - b.x) / d * paso, (p.y - b.y) / d * paso, b.radius)
                b.mira = ((p.x - b.x) / d, (p.y - b.y) / d)
                b.anim_t += dt
            self.patada -= dt
            if b.patada is not None:                  # toma impulso, le pega y sigue de largo
                antes, b.patada = b.patada, b.patada + dt
                if antes < 0 <= b.patada and b.blanco in play.monsters:
                    m = b.blanco
                    dx, dy = m.x - b.x, m.y - b.y
                    dd = math.hypot(dx, dy) or 1
                    self.pelotas.append([b.x + dx / dd * 12, b.y + dy / dd * 12, dx / dd * PELOTA_VEL,
                                         dy / dd * PELOTA_VEL, 1.2])
                    b.mira = (dx / dd, dy / dd)
                    play.audio.play("shoot")
                if b.patada >= PATADA:
                    b.patada = None
            vivos = [m for m in play.monsters if math.hypot(m.x - b.x, m.y - b.y) < 460]
            if vivos and self.patada <= 0 and b.patada is None:
                b.blanco = min(vivos, key=lambda m: math.hypot(m.x - b.x, m.y - b.y))
                dx, dy = b.blanco.x - b.x, b.blanco.y - b.y
                dd = math.hypot(dx, dy) or 1
                b.mira, b.patada = (dx / dd, dy / dd), -IMPULSO
                self.patada = PATADA_CD
            if self.bryan_vis <= 0 or play.dentro or p.riding:
                b.say("¡Me voy, suerte!", "normal", 1.2)
                self.ayuda = None
                self.bryan_cd = BRYAN_CADA
            return
        self.bryan_cd -= dt
        if self.bryan_cd > 0 or play.dentro or p.riding:
            return
        if any(math.hypot(m.x - p.x, m.y - p.y) < 500 for m in play.monsters):
            x, y = play.world.nearest_free(p.x - 60, p.y + 50)
            self.ayuda = NPC(x, y, "bryan")
            self.ayuda.patada, self.ayuda.blanco = None, None
            self.ayuda.say(play.rnd.choice(C.BRYAN_LLEGA), "curado", 1.8)
            self.bryan_vis, self.patada, self.cutin = BRYAN_DURA, 0.5, 1.8
            play.effects.append({"type": "wave", "x": x, "y": y, "t": 0.0})
            play.audio.play("pickup")

    def _update_pelotas(self, dt):
        play = self.play
        for b in self.pelotas:
            b[0] += b[2] * dt
            b[1] += b[3] * dt
            b[4] -= dt
            if play.world.blocked(b[0], b[1], 4):
                b[4] = 0
                continue
            for m in play.monsters:
                if m.contacto(b[0], b[1])[0] < m.alcance(10):
                    m.hit(S.PLANCHA_DAMAGE, stun=0.5)
                    v = math.hypot(b[2], b[3]) or 1
                    if not m.tiger:
                        m.x, m.y = play.world.move(m.x, m.y, b[2] / v * 22, b[3] / v * 22, m.radius)
                    play.float_text(m.x, m.y, m.height + 12, "¡PELOTAZO!", (255, 220, 90))
                    play.audio.play("hit")
                    b[4] = 0
                    break
        self.pelotas = [b for b in self.pelotas if b[4] > 0]

    # ------------------------------------------------------------------
    def drawables(self, items, vis):
        npcs = ([self.bryan] if not self.ayuda else [self.ayuda]) + [self.darcy]
        if self.tesista_estado != "listo":
            npcs.append(self.tesista)
        for n in npcs:
            if vis(n):
                items.append((n.x, n.y, lambda s, c, n=n: self._draw_npc(s, c, n)))
        for b in self.pelotas:
            items.append((b[0], b[1], lambda s, c, b=b: self._draw_pelota(s, c, b)))
        if not self.ayuda and self.bryan_estado != "ayuda":
            b = self.bryan
            items.append((b.x + 1, b.y + 1, lambda s, c: self._draw_dominada(s, c)))
        if vis(self.darcy):
            items.append((self.darcy.x, self.darcy.y + 18, lambda s, c: self._draw_mesita(s, c)))

    def _draw_npc(self, surf, cam, n):
        draw_shadow(surf, cam, n.x, n.y, 10)
        hoja = getattr(self.play.sprites, n.hoja)
        mira, alto, z = n.mira, n.height, 0.0
        if not n.andando:
            mira = vida.mirada(n.x, n.y, n.mira, self.play.jugadores)
            alto, z = vida.respira(alto, n.x, n.y), vida.gesto(n)
        img = paso_de(hoja[vista(cam, n.x, n.y, mira)], n.paso)
        img, alto = self.play.sprites.festejo(n.hoja, vista(cam, n.x, n.y, mira), img, alto, getattr(n, "festeja_f", None))
        if getattr(n, "patada", None) is not None:      # Edy pateando
            normal = img
            img = self.play.sprites.bryan_patea[vista(cam, n.x, n.y, n.mira)][cuadro_patada(n.patada)]
            alto, z = n.height * img.get_height() / normal.get_height(), 0.0
        blit_billboard(surf, cam, img, n.x, n.y, z + getattr(n, "brinco", 0.0), alto, cache=True)

    @staticmethod
    def _bola(surf, cam, x, y, z, radio=5):
        p = cam.project_sprite(x, y, z)                  # en primera persona va a la altura de la gente
        if p and cam.on_screen(p[0], p[1]):
            balon.dibujar(surf, p, max(4, int(radio * p[2] / cam.zk)), (x + y + z) * 0.12)

    def _draw_pelota(self, surf, cam, b):
        v = math.hypot(b[2], b[3]) or 1
        for i in (3, 2, 1):                       # estela
            p = cam.project(b[0] - b[2] / v * 9 * i, b[1] - b[3] / v * 9 * i, 8)
            if p and cam.on_screen(p[0], p[1]):
                pygame.draw.circle(surf, (255, 240, 190), (int(p[0]), int(p[1])), max(1, int((5 - i) * p[2])))
        draw_shadow(surf, cam, b[0], b[1], 5)
        self._bola(surf, cam, b[0], b[1], 8, 7)

    def _draw_dominada(self, surf, cam):
        b = self.bryan
        z = 8 + 26 * abs(math.sin(b.anim_t * 3.2))
        self._bola(surf, cam, b.x - 10, b.y + 6, z)

    def _draw_mesita(self, surf, cam):
        """La mesita del trilero: tres cartas boca abajo (o el comunicado, si ya informa)."""
        if self.__dict__.get("_mesa") is None:
            m = pygame.Surface((26, 16), pygame.SRCALPHA)
            pygame.draw.rect(m, (110, 76, 50), (2, 8, 3, 8))
            pygame.draw.rect(m, (110, 76, 50), (21, 8, 3, 8))
            pygame.draw.rect(m, (30, 110, 70), (0, 4, 26, 6), border_radius=2)
            for i in range(3):
                pygame.draw.rect(m, (150, 30, 48), (3 + i * 7, 1, 6, 6), border_radius=1)
                pygame.draw.rect(m, (236, 190, 70), (3 + i * 7, 1, 6, 6), 1, border_radius=1)
            self._mesa = m
        d = self.darcy
        draw_shadow(surf, cam, d.x, d.y + 18, 12)
        blit_billboard(surf, cam, self._mesa, d.x, d.y + 18, 0, 22, cache=True)

    def draw_top(self, surf, cam):
        play = self.play
        marcar = [(self.bryan, self.bryan_estado != "ayuda" and not self.ayuda),
                  (self.tesista, self.tesista_estado in ("pide", "reintento")),
                  (self.darcy, self.darcy_estado != "informa")]
        if self.ayuda:
            marcar.append((self.ayuda, False))
        if self.tesista_estado == "listo":
            marcar = [m for m in marcar if m[0] is not self.tesista]
        for n, mision in marcar:
            esc = escala_sobre(cam, n.x, n.y, n.height)
            pr = cam.project_sprite(n.x, n.y, n.height + 6)
            if not pr or not cam.on_screen(pr[0], pr[1], 0):
                continue
            if n.speech:
                ui.bubble(surf, play.fonts, n.speech[0], pr[0], pr[1] - 4, n.speech[1], 13)
            elif mision:
                ui.signo(surf, play.fonts, pr[0], pr[1] - (26 + 6 * abs(math.sin(play.time * 4))) * esc, play.time,
                         escala=esc)

    def draw_hud(self, surf):
        """Aviso grande cuando llega Bryan y cuánto le queda ayudando."""
        if not self.ayuda:
            return
        play, f = self.play, self.play.app.fonts_menu
        if self.cutin > 0:
            k = min(1.0, (1.8 - self.cutin) / 0.25) * min(1.0, self.cutin / 0.25)
            caja = pygame.Rect(int(-380 + 392 * k), 370, 370, 120)
            ui.panel(surf, caja, color=(150, 20, 36), alpha=235, border=(255, 214, 70), radius=14)
            cuadros = play.sprites.voz("bryan")
            img = a_alto(cuadros[int(play.time * 10) % 2][1], 150)
            surf.blit(img, img.get_rect(midbottom=(caja.x + 62, caja.bottom - 2)))
            ui.text(surf, f, "¡EDY", (caja.x + 124, caja.y + 22), 36, (255, 240, 210), True)
            ui.text(surf, f, "AL RESCATE!", (caja.x + 124, caja.y + 64), 30, (255, 214, 70), True)
            return
        caja = pygame.Rect(12, 400, 230, 46)
        ui.panel(surf, caja, color=(60, 16, 26), alpha=220, border=(255, 214, 70), radius=10)
        ui.text(surf, f, "Edy te cubre", (caja.x + 14, caja.y + 4), 18, (255, 240, 210), True)
        ui.bar(surf, pygame.Rect(caja.x + 14, caja.y + 30, caja.w - 28, 8), self.bryan_vis / BRYAN_DURA,
               (255, 214, 70))
