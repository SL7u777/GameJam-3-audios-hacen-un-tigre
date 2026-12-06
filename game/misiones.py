"""Misiones secundarias: Bryan H. (penales) y la tesista (encuesta).

Bryan, si le ganas, aparece cada cierto tiempo a patearle pelotazos a los monstruos.
La tesista, si la ayudas, le baja un punto al rector y camina al Rectorado.
Hacer las dos y ganar da el final verdadero.
"""
import math

import pygame

from . import content as C
from . import settings as S
from . import ui
from .engine3d import blit_billboard, draw_shadow
from .entities import Entity
from .minijuegos import Encuesta, Penales
from .sprites import vista
from .world import ROUTE

BRYAN_POS = (1188, 960)          # al costado de la cancha de pasto
TESISTA_POS = (540, 1965)        # junto a la Fotocopiadora
BRYAN_CADA, BRYAN_DURA = 30.0, 7.0
PELOTA_VEL, PATADA_CD = 560, 0.7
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
        self.bryan_estado = "reto"        # reto -> revancha -> ayuda
        self.tesista_estado = "pide"      # pide -> reintento -> camina -> listo
        self.bryan_cd, self.bryan_vis, self.patada = BRYAN_CADA * 0.5, 0.0, 0.0
        self.ayuda = None                 # Bryan que vino a ayudar (aparece junto a Chais)
        self.pelotas = []                 # [x, y, vx, vy, vida]
        self.escudo = 0                   # el rector ignora al próximo monstruo
        self.camino_i = 0
        self.charla_t = 2.0

    @property
    def completas(self):
        return self.bryan_estado == "ayuda" and self.tesista_estado in ("camina", "listo")

    def _cerca(self, e, r=S.INTERACT_RANGE):
        p = self.play.player
        return math.hypot(e.x - p.x, e.y - p.y) < r

    # ------------------------------------------------------------------
    def interaccion(self):
        if self._cerca(self.bryan) and not self.ayuda:
            return ("Hablar con Bryan H.", "bryan")
        if self.tesista_estado in ("pide", "reintento") and self._cerca(self.tesista):
            return ("Hablar con la tesista", "tesista")
        return None

    def interactuar(self, kind):
        play = self.play
        if kind == "bryan":
            if self.bryan_estado == "ayuda":
                play.hablar("Bryan H.", ["bryan"], [C.BRYAN_LISTO])
                return
            lineas = C.BRYAN_RETO if self.bryan_estado == "reto" else [C.BRYAN_REVANCHA]
            play.hablar("Bryan H.", ["bryan"], lineas,
                        opciones=[("¡Va, a los penales!", lambda: play.jugar(Penales(play, self._fin_penales))),
                                  ("Ahora no", None)])
        elif kind == "tesista":
            lineas = C.TESISTA_PIDE if self.tesista_estado == "pide" else [C.TESISTA_REINTENTO]
            play.hablar("Lucía, tesista", ["tesista"], lineas,
                        opciones=[("Te ayudo", lambda: play.jugar(Encuesta(play, self._fin_encuesta))),
                                  ("Ahora no", None)])

    def _fin_penales(self, gano):
        play, p = self.play, self.play.player
        if not gano:
            self.bryan_estado = "revancha"
            play.hablar("Bryan H.", ["bryan"], [C.BRYAN_PERDISTE])
            return
        self.bryan_estado = "ayuda"
        self.bryan_cd = 8.0

        def premio():
            p.ammo = S.PLAYER_MAX_AMMO
            play.toast(f"+Planchas al máximo ({S.PLAYER_MAX_AMMO}). Bryan te cubrirá cuando veas monstruos.", 4,
                       (150, 255, 180), nivel="personal")
            play.audio.play("pickup")
            self._aviso_verdadero()
        play.hablar("Bryan H.", ["bryan"], C.BRYAN_GANASTE, al_cerrar=premio)

    def _fin_encuesta(self, gano):
        play = self.play
        if not gano:
            self.tesista_estado = "reintento"
            play.hablar("Lucía, tesista", ["tesista"], [C.TESISTA_PERDISTE])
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
        play.hablar("Lucía, tesista", ["tesista"], C.TESISTA_GANASTE, al_cerrar=premio)

    def _aviso_verdadero(self):
        if self.completas:
            self.play.toast("Ayudaste a Bryan y a Lucía... si ganas, algo especial pasará.", 4.5, (255, 230, 150))

    def absorber(self, puntos):
        """El rector descuenta lo que la tesis ya le explicó."""
        if self.escudo and puntos:
            self.escudo = 0
            self.play.toast("El rector recordó la tesis de Lucía y no le hizo caso al monstruo.", 4, (150, 220, 255))
            return puntos - 1
        return puntos

    # ------------------------------------------------------------------
    def update(self, dt):
        play = self.play
        for n in (self.bryan, self.tesista):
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
        if self.tesista_estado == "camina":
            self._caminar_tesista(dt)
        if self.bryan_estado == "ayuda":
            self._ayudar(dt)
        self._update_pelotas(dt)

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
            vivos = [m for m in play.monsters if math.hypot(m.x - b.x, m.y - b.y) < 460]
            if vivos and self.patada <= 0:
                m = min(vivos, key=lambda m: math.hypot(m.x - b.x, m.y - b.y))
                dx, dy = m.x - b.x, m.y - b.y
                dd = math.hypot(dx, dy) or 1
                self.pelotas.append([b.x, b.y, dx / dd * PELOTA_VEL, dy / dd * PELOTA_VEL, 1.2])
                b.mira = (dx / dd, dy / dd)
                self.patada = PATADA_CD
                play.audio.play("shoot")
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
            self.ayuda.say(play.rnd.choice(C.BRYAN_LLEGA), "curado", 1.8)
            self.bryan_vis, self.patada = BRYAN_DURA, 0.3
            play.effects.append({"type": "wave", "x": x, "y": y, "t": 0.0})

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
                if m.contacto(b[0], b[1])[0] < m.alcance(8):
                    m.hit(S.PLANCHA_DAMAGE)
                    play.float_text(m.x, m.y, m.height, f"-{S.PLANCHA_DAMAGE}", (255, 255, 255))
                    play.audio.play("hit")
                    b[4] = 0
                    break
        self.pelotas = [b for b in self.pelotas if b[4] > 0]

    # ------------------------------------------------------------------
    def drawables(self, items, vis):
        npcs = [self.bryan] if not self.ayuda else [self.ayuda]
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

    def _draw_npc(self, surf, cam, n):
        draw_shadow(surf, cam, n.x, n.y, 10)
        hoja = getattr(self.play.sprites, n.hoja)
        img = hoja[vista(cam, n.x, n.y, n.mira)][n.paso]
        blit_billboard(surf, cam, img, n.x, n.y, 0, n.height, cache=True)

    @staticmethod
    def _bola(surf, cam, x, y, z):
        p = cam.project(x, y, z)
        if p and cam.on_screen(p[0], p[1]):
            r = max(2, int(5 * p[2]))
            pygame.draw.circle(surf, (250, 250, 250), (int(p[0]), int(p[1])), r)
            pygame.draw.circle(surf, (40, 40, 40), (int(p[0]), int(p[1])), r, 1)

    def _draw_pelota(self, surf, cam, b):
        draw_shadow(surf, cam, b[0], b[1], 4)
        self._bola(surf, cam, b[0], b[1], 6)

    def _draw_dominada(self, surf, cam):
        b = self.bryan
        z = 8 + 26 * abs(math.sin(b.anim_t * 3.2))
        self._bola(surf, cam, b.x - 10, b.y + 6, z)

    def draw_top(self, surf, cam):
        play = self.play
        marcar = [(self.bryan, self.bryan_estado != "ayuda" and not self.ayuda),
                  (self.tesista, self.tesista_estado in ("pide", "reintento"))]
        if self.ayuda:
            marcar.append((self.ayuda, False))
        if self.tesista_estado == "listo":
            marcar = [m for m in marcar if m[0] is not self.tesista]
        for n, mision in marcar:
            pr = cam.project_sprite(n.x, n.y, n.height + 6)
            if not pr or not cam.on_screen(pr[0], pr[1], 0):
                continue
            if n.speech:
                ui.bubble(surf, play.fonts, n.speech[0], pr[0], pr[1] - 4, n.speech[1], 13)
            elif mision:
                self._signo(surf, pr[0], pr[1] - 26 - 6 * abs(math.sin(play.time * 4)))

    def _signo(self, surf, x, y):
        """Globo amarillo con «!» que late: hay una misión aquí."""
        t = self.play.time
        r = int(17 + 2 * math.sin(t * 6))
        x, y = int(x), int(y)
        halo = pygame.Surface((2 * r + 24, 2 * r + 24), pygame.SRCALPHA)
        pygame.draw.circle(halo, (255, 214, 70, int(60 + 40 * math.sin(t * 6))), (r + 12, r + 12), r + 10)
        surf.blit(halo, (x - r - 12, y - r - 12))
        pygame.draw.polygon(surf, (60, 36, 10), [(x - 8, y + r - 4), (x + 8, y + r - 4), (x, y + r + 12)])
        pygame.draw.polygon(surf, (255, 214, 70), [(x - 5, y + r - 4), (x + 5, y + r - 4), (x, y + r + 8)])
        pygame.draw.circle(surf, (255, 214, 70), (x, y), r)
        pygame.draw.circle(surf, (60, 36, 10), (x, y), r, 3)
        ui.text(surf, self.play.fonts, "!", (x, y + 1), 30, (70, 36, 10), True, "center", shadow=False)
