"""Escenas de menú: título, intro tipo novela, tutorial y pantallas finales."""
import math
import random

import pygame

from . import content as C
from . import settings as S
from . import transiciones as TR
from . import ui
from .guardado import clave_final
from .secreto import VARIANTES
from .sprites import a_alto, caminando


class Scene:
    def __init__(self, app):
        self.app = app
        self.fonts = app.fonts
        self.t = 0.0

    def handle_event(self, ev):
        pass

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        pass


class IntroScene(Scene):
    """Novela visual corta: el proverbio y la situación de Chais. Cada página anima su ilustración desde cero."""

    def __init__(self, app):
        super().__init__(app)
        self.page = 0
        self.chars = 0.0
        self.pt = 0.0                 # tiempo dentro de la página
        self.cjk = ui.cjk_font(120)

    @property
    def data(self):
        return C.INTRO_PAGES[self.page]

    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key == pygame.K_ESCAPE:
            self.app.change(TutorialScene(self.app))
        elif ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            if self.chars < len(self.data["text"]):
                self.chars = len(self.data["text"])
            else:
                self.app.audio.play("blip")
                self.page += 1
                self.chars, self.pt = 0, 0.0
                if self.page >= len(C.INTRO_PAGES):
                    self.app.change(TutorialScene(self.app))

    def update(self, dt):
        super().update(dt)
        self.pt += dt
        if self.page < len(C.INTRO_PAGES):
            self.chars = min(len(self.data["text"]), self.chars + dt * 55)

    def draw(self, surf):
        if self.page >= len(C.INTRO_PAGES):
            return
        surf.fill((28, 16, 22))
        art = pygame.Rect(140, 40, S.WIDTH - 280, 360)
        pygame.draw.rect(surf, (235, 225, 205), art, border_radius=12)
        lienzo = surf.subsurface(art)
        surf.set_clip(art.inflate(-6, -6))
        getattr(self, "_art_" + self.data["art"])(surf, art)
        surf.set_clip(None)
        if self.pt < 0.3:                        # la página nueva entra con un fundido
            velo = pygame.Surface(art.size)
            velo.fill((235, 225, 205))
            velo.set_alpha(int(255 * (1 - self.pt / 0.3)))
            lienzo.blit(velo, (0, 0))
        pygame.draw.rect(surf, S.GUINDA, art, 4, border_radius=12)
        box = pygame.Rect(140, 420, S.WIDTH - 280, 250)
        ui.panel(surf, box, alpha=240)
        ui.text(surf, self.fonts, self.data["title"], (box.x + 24, box.y + 16), 26, S.AMARILLO, True)
        font = self.fonts.get(20)
        shown = self.data["text"][: int(self.chars)]
        y = box.y + 60
        for line in ui.wrap(shown, font, box.width - 48):
            surf.blit(font.render(line, True, (245, 240, 230)), (box.x + 24, y))
            y += 26
        hint = "ENTER: continuar    ESC: saltar intro"
        ui.text(surf, self.fonts, hint, (box.right - 16, box.bottom - 10), 15, (200, 190, 180), False, "bottomright")
        ui.text(surf, self.fonts, f"{self.page + 1}/{len(C.INTRO_PAGES)}", (box.x + 24, box.bottom - 10), 15,
                (200, 190, 180), False, "bottomleft")

    # --- ayudas de animación -------------------------------------------------
    def _pop(self, t0, dur=0.32):
        """Escala al aparecer: crece pasándose un poco y se asienta. None si todavía no aparece."""
        k = (self.pt - t0) / dur
        if k < 0:
            return None
        if k >= 1:
            return 1.0
        k -= 1
        return 1 + 2.7 * k ** 3 + 1.7 * k ** 2

    def _blit_pop(self, surf, img, centro, t0):
        e = self._pop(t0)
        if e is None:
            return False
        if e != 1.0:
            img = pygame.transform.scale(img, (max(1, int(img.get_width() * e)), max(1, int(img.get_height() * e))))
        surf.blit(img, img.get_rect(center=centro))
        return True

    def _salto(self, t0, alto=14, dur=0.3):
        k = (self.pt - t0) / dur
        return math.sin(k * math.pi) * alto if 0 <= k <= 1 else 0

    # --- ilustraciones procedurales de cada página --------------------------
    def _art_tigre(self, surf, r):
        sp, t = self.app.sprites, self.pt
        if self.cjk:
            img = self.cjk.render("三人成虎", True, (150, 40, 40))
            img = pygame.transform.smoothscale(img, (int(img.get_width() * 0.6), int(img.get_height() * 0.6)))
            surf.blit(img, img.get_rect(topright=(r.right - 30, r.y + 14)))
        for i in range(3):
            aparece = 0.8 + i * 0.9
            show = t > aparece
            img = a_alto(sp.students[i * 3]["frente"][0], 124)
            if not show:
                img = img.copy()
                img.fill((0, 0, 0, 60), special_flags=pygame.BLEND_RGBA_MULT)
            pie = r.bottom - 26 - self._salto(aparece)
            surf.blit(img, img.get_rect(midbottom=(r.x + 102 + i * 130, pie)))
            if show:
                ui.bubble(surf, self.fonts, ["¡Hay un tigre!", "¡Sí, un tigre!", "¡TIGRE!"][i],
                          r.x + 102 + i * 130, pie - 128 - i * 18, "rumor", 14)
        if t > 3.6:
            k = min(1.0, (t - 3.6) / 1.1)
            x = r.right + 120 + (r.x + 560 - r.right - 120) * (1 - (1 - k) ** 2)
            if k < 1:
                tg = a_alto(sp.tiger["izquierda"][int(t * 6) % 2], 200)
                surf.blit(tg, tg.get_rect(midbottom=(x, r.bottom - 24 - abs(math.sin(t * 12)) * 5)))
            else:
                ruge = t - 4.7 < 0.9
                dx = int(math.sin(t * 50) * 3) if ruge else 0
                tg = a_alto(sp.tiger["frente"][int(t * 2) % 2], 200 + (8 if ruge else 0))
                surf.blit(tg, tg.get_rect(midbottom=(x + dx, r.bottom - 24)))
                if ruge:
                    ui.bubble(surf, self.fonts, "¡GRRRR!", x, r.bottom - 236, "tigre", 18)

    def _art_uni(self, surf, r):
        t = self.pt
        fac = pygame.Rect(r.x + 60, r.y + 90, r.width - 120, 200)
        pygame.draw.rect(surf, (238, 228, 205), fac)
        for i in range(0, fac.width, 28):
            pygame.draw.rect(surf, (190, 40, 40), (fac.x + i, fac.y + 20, 14, fac.height - 20))
        center = pygame.Rect(0, 0, 220, 250)
        center.midbottom = fac.midbottom
        pygame.draw.rect(surf, (190, 40, 40), center)
        pygame.draw.rect(surf, (238, 228, 205), center.inflate(-110, -60).move(0, 30))
        ui.text(surf, self.fonts, "UNI", (center.centerx, center.y + 22), 28, (238, 228, 205), True, "center")
        pygame.draw.rect(surf, (90, 90, 95), (r.x, fac.bottom, r.width, r.bottom - fac.bottom))
        for i in range(70):
            x = (i * 97 + t * 260) % r.width + r.x
            y = (i * 53 + t * 520) % (r.height - 12) + r.y
            pygame.draw.line(surf, (120, 140, 175), (x, y), (x - 5, y + 14), 2)
        for i in range(6):
            k = ((t * 0.9 + i / 6) % 1)
            cx = r.x + 80 + i * 150
            pygame.draw.ellipse(surf, (150, 160, 180), (cx - 30 * k, fac.bottom + 20 + i % 2 * 18, 60 * k, 10 * k), 1)
        entra = min(1.0, t / 0.4)
        x = int(r.x + 20 - 360 * (1 - entra) ** 2)
        ui.panel(surf, (x, r.y + 18, 330, 50), color=(20, 50, 110), border=(255, 255, 255))
        if int(t * 2.5) % 2 or t < 0.4:
            pygame.draw.polygon(surf, (255, 214, 60), [(x + 22, r.y + 56), (x + 34, r.y + 30), (x + 46, r.y + 56)])
            ui.text(surf, self.fonts, "!", (x + 34, r.y + 44), 16, (40, 30, 10), True, "center", shadow=False)
        ui.text(surf, self.fonts, "ALERTA: El Niño costero", (x + 56, r.y + 30), 22, (255, 255, 255), True)

    def _art_chais(self, surf, r):
        sp, t = self.app.sprites, self.pt
        llega = min(1.0, t / 1.2)
        x = r.x - 60 + (r.x + 180 - r.x + 60) * (1 - (1 - llega) ** 2)
        if llega < 1:
            img = a_alto(caminando(sp.chais["derecha"], t, 8), 224)
            pie = r.bottom - 12 - abs(math.sin(t * 16)) * 4
        else:
            img = a_alto(sp.chais["frente"][0], 224)
            pie = r.bottom - 12 - (math.sin(t * 2.4) * 1.5 if t < 2.6 else 0)
            if t > 2.6:
                img = a_alto(sp.chais["frente"][0], 224 + (6 if t - 2.6 < 0.15 else 0))
        rect = img.get_rect(midbottom=(x, pie))
        surf.blit(img, rect)
        if t > 2.6:
            gota = (rect.right - 30, rect.y + 50 + int(((t - 2.6) * 40) % 26))
            pygame.draw.circle(surf, (120, 190, 255), gota, 8)
            pygame.draw.polygon(surf, (120, 190, 255), [(gota[0] - 7, gota[1] - 2), (gota[0] + 7, gota[1] - 2),
                                                        (gota[0], gota[1] - 16)])
            ui.bubble(surf, self.fonts, "¡¿Solo 1 punto?!", rect.centerx, rect.y - 4, "normal", 16)
        entra = min(1.0, max(0.0, (t - 0.3) / 0.45))
        paper = pygame.Rect(int(r.x + 420 + 500 * (1 - entra) ** 2), r.y + 40, 300, 280)
        pygame.draw.rect(surf, (255, 255, 250), paper)
        pygame.draw.rect(surf, (60, 60, 60), paper, 2)
        ui.text(surf, self.fonts, "Registro de notas", (paper.x + 20, paper.y + 18), 22, (40, 40, 40), True, shadow=False)
        rows = [("Práctica 1", "12"), ("Práctica 2", "08"), ("Parcial", "10"), ("Promedio actual", "10.4")]
        for i, (a, b) in enumerate(rows):
            if t < 0.9 + i * 0.3:
                break
            ui.text(surf, self.fonts, a, (paper.x + 20, paper.y + 70 + i * 34), 20, (50, 50, 60), shadow=False)
            ui.text(surf, self.fonts, b, (paper.right - 30, paper.y + 70 + i * 34), 20, (180, 30, 30), True,
                    "topright", shadow=False)
        if t > 2.2:
            col = S.GUINDA if int(t * 3) % 2 else (220, 40, 50)
            ui.text(surf, self.fonts, "Necesita: 11  (¡1 punto!)", (paper.x + 20, paper.bottom - 40), 20, col, True,
                    shadow=False)
        ui.text(surf, self.fonts, "EXAMEN FINAL — 3:00 pm", (r.x + 60, r.y + 20), 26, S.GUINDA, True, shadow=False)

    def _art_audio(self, surf, r):
        t = self.pt
        phone = pygame.Rect(0, 0, 230, 330)
        sube = min(1.0, t / 0.4)
        phone.center = (r.centerx, r.centery + int(260 * (1 - sube) ** 2))
        pygame.draw.rect(surf, (30, 30, 35), phone, border_radius=24)
        scr = phone.inflate(-20, -40)
        pygame.draw.rect(surf, (230, 220, 205), scr, border_radius=8)
        pygame.draw.rect(surf, (0, 95, 80), (scr.x, scr.y, scr.width, 36))
        ui.text(surf, self.fonts, "Promo UNI (128)", (scr.x + 10, scr.y + 8), 16, (255, 255, 255), True, shadow=False)
        for i in range(3):
            e = self._pop(0.6 + i * 0.8, 0.25)
            if e is None:
                break
            b = pygame.Rect(0, 0, int(165 * e), int(66 * e))
            b.center = (scr.x + 92 + (i % 2) * 20, scr.y + 81 + i * 80)
            pygame.draw.rect(surf, (220, 248, 198), b, border_radius=10)
            if e < 0.95:
                continue
            ui.text(surf, self.fonts, "Reenviado muchas veces", (b.x + 10, b.y + 6), 11, (110, 110, 110),
                    shadow=False)
            cy = b.y + 42
            pygame.draw.circle(surf, (0, 150, 90), (b.x + 22, cy), 12)
            pygame.draw.polygon(surf, (255, 255, 255), [(b.x + 18, cy - 6), (b.x + 18, cy + 6), (b.x + 28, cy)])
            for k in range(14):
                hgt = 4 + abs(math.sin(k * 1.7 + i + t * 6 * (i == 2))) * 14
                pygame.draw.line(surf, (60, 120, 80), (b.x + 44 + k * 8, cy - hgt / 2),
                                 (b.x + 44 + k * 8, cy + hgt / 2), 3)
        for i, (side, txt) in enumerate(((-1, "¡SE DESBORDA EL RÍMAC!"), (1, "¡CIERRAN LA UNI!"))):
            x, aparece = phone.centerx + side * 290, 2.6 + i * 0.5
            salto = self._salto(aparece, 16)
            img = a_alto(self.app.sprites.celular[i]["frente"][0], 190)
            pie = r.bottom - 14 - salto
            surf.blit(img, img.get_rect(midbottom=(x, pie)))
            if t > aparece:
                ui.bubble(surf, self.fonts, txt, x, pie - 196, "monstruo", 16)

    def _art_mision(self, surf, r):
        sp, t = self.app.sprites, self.pt
        for i, name in enumerate(("ENFEN", "SENAMHI", "INDECI")):
            img = pygame.transform.scale(sp.sources[name], (84, 102))
            x = r.x + 70 + i * 140
            if self._blit_pop(surf, img, (x + 42, r.y + 141), 0.2 + i * 0.25):
                ui.text(surf, self.fonts, name, (x + 42, r.y + 210), 20, (40, 40, 60), True, "center", shadow=False)
        if self._pop(0.95) is not None:
            ui.text(surf, self.fonts, "+", (r.x + 520, r.y + 140), int(60 * self._pop(0.95)), S.GUINDA, True,
                    "center", shadow=False)
        pl = pygame.transform.scale(sp.plancha_pack, (96, 72))
        if self._blit_pop(surf, pl, (r.x + 618, r.y + 141), 1.1):
            ui.text(surf, self.fonts, "planchas", (r.x + 618, r.y + 210), 20, (40, 40, 60), True, "center",
                    shadow=False)
        if t > 1.4:
            entra = min(1.0, (t - 1.4) / 0.4)
            ui.text(surf, self.fonts, "→  RECTORADO", (int(r.x + 835 + 200 * (1 - entra) ** 2), r.y + 140), 34,
                    (190, 40, 40), True, "center", shadow=False)
        if t > 1.6:
            k = min(1.0, (t - 1.6) / 1.0)
            x = r.x - 60 + (r.x + 190 - r.x + 60) * (1 - (1 - k) ** 2)
            vista = "derecha" if k < 1 else "frente"
            mo = a_alto(sp.monster[vista][int(t * (6 if k < 1 else 3)) % 2], 100)
            surf.blit(mo, mo.get_rect(midbottom=(x, r.bottom - 20 - (abs(math.sin(t * 10)) * 4 if k < 1 else 0))))
            if k >= 1:
                ui.text(surf, self.fonts, "3 creyentes juntos = MONSTRUO", (r.x + 270, r.bottom - 70), 24,
                        (20, 110, 50), True, shadow=False)


class TutorialScene(Scene):
    """Desde el menú sólo informa y vuelve; después de la intro da paso a la partida."""

    def __init__(self, app, desde_menu=False):
        super().__init__(app)
        self.desde_menu = desde_menu

    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.app.audio.play("blip")
            if self.desde_menu:
                self.app.go_title()
            else:
                self.app.start_game()
        elif ev.key == pygame.K_ESCAPE:
            self.app.go_title()

    def draw(self, surf):
        surf.fill((28, 16, 22))
        f = self.fonts
        ui.text(surf, f, "CÓMO SE JUEGA", (S.WIDTH // 2, 50), 44, S.AMARILLO, True, "center")
        ui.panel(surf, (70, 96, 560, 474))
        ui.text(surf, f, "Controles", (95, 110), 26, (255, 255, 255), True)
        for i, (k, d) in enumerate(C.TUTORIAL):
            y = 156 + i * 45
            kr = pygame.Rect(95, y, 170, 36)
            pygame.draw.rect(surf, (235, 225, 205), kr, border_radius=6)
            pygame.draw.rect(surf, S.GUINDA, kr, 2, border_radius=6)
            ui.text(surf, f, k, kr.center, 17, (60, 20, 30), True, "center", shadow=False)
            ui.text(surf, f, d, (282, y + 8), 17, (240, 235, 225))
        ui.panel(surf, (650, 96, 560, 474))
        ui.text(surf, f, "Reglas", (675, 110), 26, (255, 255, 255), True)
        y = 150
        font = f.get(17)
        for tip in C.TUTORIAL_TIPS:
            for ln in ui.wrap("• " + tip, font, 510):
                surf.blit(font.render(ln, True, (240, 235, 225)), (675, y))
                y += 23
            y += 6
        sp = self.app.sprites
        filas = [
            [(sp.heyfit, "Hey Fit"), (sp.plancha_pack, "Planchas"), (sp.manchas["derecha"][0], "Manchas"),
             (sp.sources["ENFEN"], "Fuente")],
            [(sp.monster["frente"][0], "Audio"), (sp.captura["frente"][0], "Captura"),
             (sp.nota_voz["frente"][0], "Nota de voz"), (sp.tiger["derecha"][0], "EL TIGRE")],
        ]
        ui.text(surf, f, "Monstruos del rumor:", (675, y + 78), 15, S.CHAT, True)
        for fila, (img_h, base) in zip(filas, ((36, y + 46), (46, y + 150))):
            for i, (img, name) in enumerate(fila):
                esc = pygame.transform.scale(img, (int(img.get_width() * img_h / img.get_height()), img_h))
                x = 735 + i * 125
                surf.blit(esc, esc.get_rect(midbottom=(x, base)))
                ui.text(surf, f, name, (x, base + 3), 13, (220, 220, 220), False, "midtop")
        ui.panel(surf, (70, 582, 1140, 72), border=S.CHAT)
        ui.text(surf, f, "GANAS: le entregas al rector ENFEN + SENAMHI + INDECI antes de las 3:00 pm.",
                (95, 590), 19, (150, 255, 180), True)
        ui.text(surf, f, "PIERDES: 3 monstruos llegan al rector, se acaba el tiempo o Chais se queda sin vida.",
                (95, 620), 19, (255, 160, 160), True)
        if self.desde_menu:
            ui.text(surf, f, "ENTER o ESC: volver al menú", (S.WIDTH // 2, 688), 24, (235, 225, 210), True, "center")
        elif int(self.t * 2) % 2 == 0:
            ui.text(surf, f, "ENTER para empezar", (S.WIDTH // 2, 688), 26, S.AMARILLO, True, "center")


CARRIL_Y = 520


class EndScene(Scene):
    REASONS = {
        "rector": "El rector leyó los comunicados oficiales y la UNI siguió abierta.",
        "cierre": "Tres grupos le contaron el rumor al rector... y lo creyó. Tres personas hicieron un tigre.",
        "desmayo": "Los monstruos del rumor agotaron a Chais. Sin él, nadie llevó las fuentes al rector.",
        "hora": "Dieron las 3:00 pm y nadie le mostró al rector las fuentes oficiales. Cerró por precaución.",
        "tigre": "El Tigre del rumor te venció en la plaza y entró al Rectorado. El rector le creyó y cerró la UNI.",
    }
    REASONS_COOP = {
        "tigre": "El Tigre del rumor venció a Chais y a Crackpi y entró al Rectorado. El rector le creyó y cerró la UNI.",
        "desmayo": "Los monstruos del rumor agotaron a Chais y a Crackpi. Sin ellos, nadie llevó las fuentes al rector.",
        "hora": "Dieron las 3:00 pm y Chais y Crackpi no llegaron con las fuentes. El rector cerró por precaución.",
    }

    def __init__(self, app, win, reason, stats, elapsed, galeria=False):
        super().__init__(app)
        self.win, self.reason, self.stats, self.elapsed = win, reason, stats, elapsed
        self.coop = stats.get("coop", False)
        self.tigre = not win and reason == "tigre"
        self.galeria = galeria
        app.musica.parar()
        self.nuevo = None
        if not galeria:
            g = app.guardado
            susti_antes = g.susti
            if g.registrar_final(clave_final(win, reason, stats)):
                self.nuevo = "¡Nuevo final desbloqueado!"
            if g.susti and not susti_antes:
                self.nuevo = "¡Desbloqueaste el Modo SUSTI sin piedad!"
        rnd = random.Random(int(elapsed * 1000))
        if not win and not self.tigre and not stats.get("ayudo") and rnd.random() < 0.35:
            self.consejo = C.CONSEJO_SECRETO          # guiño al final secreto
        else:
            self.consejo = rnd.choice(C.CONSEJOS.get("tigre" if self.tigre else reason, C.CONSEJOS["cierre"]))
        self.salida = None
        self._foco = (S.WIDTH // 2, S.HEIGHT // 2)

    @property
    def motivo(self):
        return (self.coop and self.REASONS_COOP.get(self.reason)) or self.REASONS[self.reason]

    @property
    def rew(self):
        """Avance del rebobinado: 0 sin rebobinar, 1 al volver a las 12:00."""
        s = self.salida
        return min(1.0, s["t"] / TR.REBOBINAR) if s and s["tipo"] == "rebobinar" else 0.0

    def handle_event(self, ev):
        if self.salida:
            if ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                self._terminar()
            return
        if ev.type != pygame.KEYDOWN or self.t < 0.8:
            return
        if ev.key == pygame.K_r and not self.galeria:
            self.salida = {"tipo": "rebobinar", "t": 0.0, "t0": min(self.t, 7.5 if self.win else 3.4)}
            self.app.audio.play("rebobinar")
        elif ev.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_KP_ENTER):
            self.salida = {"tipo": "iris", "t": 0.0}
            self.app.audio.play("iris")

    def update(self, dt):
        s = self.salida
        if not s:
            self.t += dt
            return
        s["t"] += dt
        if s["tipo"] == "rebobinar":
            self.t = s["t0"] * (1 - TR.suave(s["t"] / TR.REBOBINAR))
            if s["t"] >= TR.REBOBINAR + TR.DESTELLO:
                self._terminar()
        else:
            self.t += dt
            if s["t"] >= TR.IRIS:
                self._terminar()

    def _terminar(self):
        if self.salida["tipo"] == "rebobinar":
            self.app.start_game(TR.Entrada("destello", 0.4), prueba=False)
        else:
            self.app.go_title(TR.Entrada("iris", 0.6), "finales" if self.galeria else "principal")

    def _retirada(self, x, lado):
        """Al rebobinar, los monstruos se van de espaldas por el costado."""
        sale = TR.suave((self.rew - 0.1) / 0.6) * 420
        vista = ("derecha" if lado < 0 else "izquierda") if sale else None
        return x + lado * sale, vista

    def _multitud(self, surf, f, sp):
        """Final verdadero: medio campus celebra detrás de Chais, con su cartel y papel picado."""
        if not hasattr(self, "_gente"):
            rnd = random.Random(7)
            filas = [(232, 66, 0.55, 40, 715, 1260), (262, 84, 0.75, 52, 722, 1260), (300, 100, 1.0, 64, 728, 1260)]
            self._gente = []
            for y, alto, luz, paso, x0, x1 in filas:
                for x in range(x0, x1, paso):
                    x += rnd.randint(-6, 6)
                    if luz == 1.0 and 735 < x:          # adelante: Chais (y Crackpi) y los que ayudaste
                        continue
                    self._gente.append((x, y, alto, luz, rnd.randrange(S.VARIANTES_ESTUDIANTE), rnd.random() < 0.2, rnd.uniform(0, 6.3)))
            self._papel = [(rnd.uniform(700, S.WIDTH), rnd.uniform(0, 400), rnd.uniform(40, 90),
                            rnd.choice(((220, 40, 50), (250, 250, 250), (236, 190, 70), (90, 200, 120))))
                           for _ in range(70)]
            self._cache = {}
        for x, y, alto, luz, v, celu, fase in self._gente:
            if celu:
                hoja, k, salto = sp.celular[v % 2]["frente"], 0, 0
            else:
                hoja, k = sp.celebran[v], (0, 1, 0, 2)[int(self.t * 6 + fase * 3) % 4]
                salto = abs(math.sin(self.t * 5 + fase)) * alto * 0.12
            clave = (id(hoja), k, alto, luz)
            img = self._cache.get(clave)
            if img is None:
                img = a_alto(hoja[k], alto)
                if luz < 1:
                    img.fill((int(255 * luz),) * 3, special_flags=pygame.BLEND_RGB_MULT)
                self._cache[clave] = img
            surf.blit(img, img.get_rect(midbottom=(x, y - salto)))
        aliados = (sp.bryan_pose["celebra"], sp.tesista_pose["celebra"], sp.darcy_celebra, sp.willy_celebra)
        for i, hoja in enumerate(aliados):
            x = (1072 if self.coop else 975) + i * 54
            k = (0, 1, 0, 2)[int(self.t * 6 + i * 1.3) % 4]
            img = a_alto(hoja[k], 98)
            surf.blit(img, img.get_rect(midbottom=(x, 302 - abs(math.sin(self.t * 5 + i)) * 10)))
        cartel = pygame.Rect(0, 0, 330, 34)
        cartel.midbottom = (1090 if self.coop else 1010, 196 - int(3 * math.sin(self.t * 3)))
        pygame.draw.rect(surf, (250, 246, 232), cartel, border_radius=4)
        pygame.draw.rect(surf, S.GUINDA, cartel, 3, border_radius=4)
        ui.text(surf, f, "¡VERIFICA ANTES DE REENVIAR!", cartel.center, 16, S.GUINDA, True, "center", shadow=False)
        for x, y0, vel, col in self._papel:
            y = (y0 + self.t * vel) % 320
            pygame.draw.rect(surf, col, (int(x + 8 * math.sin(self.t * 2 + y0)), int(y), 5, 3))

    def _clase(self, surf, f, sp):
        """Final secreto: los compañeros que salvaste celebran detrás de Chais."""
        puestos = [(-62, 140), (88, 126), (178, 140), (268, 128), (358, 142)]
        if self.coop:                                          # Crackpi ocupa el lugar de Dylan
            puestos = [(-62, 140), (172, 126), (262, 140), (352, 128), (438, 142)]
        alto = 10 + 18 * math.sin(self.rew * math.pi)
        for i, (nombre, (dx, y)) in enumerate(zip(C.CLASE, puestos)):
            salto = abs(math.sin(self.t * 5 + i * 1.3)) * alto
            img = a_alto(caminando(sp.students[VARIANTES[i]]["frente"], self.t + i / 4), 110)
            x = S.WIDTH // 2 + 120 + dx
            surf.blit(img, (x, y - salto))
            ui.text(surf, f, nombre, (x + 32, y - salto - 2), 13, (220, 255, 220), True, "midbottom")

    def _burra(self, surf, f):
        """La burrita espera, arranca con Chais... y el capibara la persigue."""
        c = self.t - 1.2
        x = 230 + max(0.0, c) ** 2 * 95
        if x > S.WIDTH + 40:
            return self._capibara(surf, f, c)
        y = CARRIL_Y
        avance = x - 230
        rueda = int(avance / 12) % 3 if c > 0 else 0
        bote = -6 * math.sin(c / 0.35 * math.pi) if 0 < c < 0.35 else (int(self.t * 12) % 2 if c < 0 else 0)
        img = self.app.sprites.burrita[rueda]
        r = img.get_rect(bottomleft=(int(x) - 6, y + 70 + bote))
        for i in range(4 if c > 0 else 2):                # humo del escape
            k = (self.t * (2.5 if c > 0 else 1.2) + i / 4) % 1
            px, py = r.x + 4 - k * (60 if c > 0 else 22), r.bottom - 14 - k * 16
            rad = int(3 + k * 9)
            pygame.draw.circle(surf, (236, 236, 240) if k < 0.7 else (200, 200, 206), (int(px), int(py)), rad)
            pygame.draw.circle(surf, (120, 120, 128), (int(px), int(py)), rad, 1)
        surf.blit(img, r)
        ui.text(surf, f, "BURRITA UNI", (r.x + 37 * 3, r.y + 19.3 * 3), 12, (226, 180, 52), True, "center",
                shadow=False)
        if c < 0:
            ui.text(surf, f, "Chais y Crackpi se van en la burrita..." if self.coop else "Chais se va a casa en la burrita...", (r.right + 20, y + 20), 16, (200, 230, 210),
                    False, "midleft")
        self._capibara(surf, f, c)

    def _capibara(self, surf, f, c):
        if c < 0.4:
            return
        y = CARRIL_Y
        rx = int(-90 + (c - 0.4) * 240)
        if rx > S.WIDTH:
            return
        paso = int(self.t * 8) % 2
        img = a_alto(self.app.sprites.capibara["derecha"][1 + paso], 50)
        surf.blit(img, img.get_rect(midbottom=(rx + 45, y + 67 - paso * 3)))
        if 30 < rx < S.WIDTH - 140:
            ui.bubble(surf, f, "¡Espérame, burrita!", rx + 50, y + 4, "normal", 14)

    def _sello(self, surf, f, centro):
        """Sello de APROBADO; al rebobinar se despega y se desvanece."""
        lift = min(1.0, max(0.0, (self.rew - 0.3) / 0.35))
        if lift >= 1 or (not self.salida and self.t <= 0.8):
            return
        sello = pygame.Surface((230, 120), pygame.SRCALPHA)
        pygame.draw.rect(sello, (200, 30, 30), (5, 5, 220, 110), 5, border_radius=10)
        ui.text(sello, f, "11", (115, 46), 52, (200, 30, 30), True, "center", shadow=False)
        ui.text(sello, f, "APROBADO", (115, 90), 24, (200, 30, 30), True, "center", shadow=False)
        if lift:
            sello = pygame.transform.rotozoom(sello, lift * 12, 1 + lift * 0.4)
            sello.set_alpha(int(255 * (1 - lift)))
        surf.blit(sello, sello.get_rect(center=(centro[0], centro[1] - lift * 90)))

    def _estadisticas(self, surf, f, x0, y):
        m, s = divmod(int(self.elapsed), 60)
        for label, val in (("Tiempo", f"{m}:{s:02d}"), ("Estudiantes desmentidos", self.stats["curados"]),
                           ("Monstruos vencidos", self.stats["monstruos"]), ("Planchas lanzadas", self.stats["planchas"])):
            ui.text(surf, f, f"{label}: {val}", (x0, y), 18, (220, 210, 200))
            y += 26

    # ------------------------------------------------------------------ derrota
    def _derrota(self, surf, f, sp):
        surf.fill((40, 12, 18))
        vin = pygame.Rect(50, 50, 580, 420)
        escena = surf.subsurface(vin)
        fx, fy = {"cierre": self._escena_cierre, "desmayo": self._escena_desmayo,
                  "hora": self._escena_hora, "tigre": self._escena_tigre}.get(self.reason, self._escena_cierre)(escena, f, sp)
        self._foco = (vin.x + fx, vin.y + fy)
        self._lluvia(escena)
        pygame.draw.rect(surf, (110, 36, 46), vin.inflate(8, 8), 4, border_radius=6)
        ui.panel(surf, (50, 490, 580, 92), border=S.AMARILLO)
        ui.text(surf, f, "Consejo", (68, 497), 16, S.AMARILLO, True)
        y = 522
        for ln in ui.wrap(self.consejo, f.get(18), 545)[:2]:
            ui.text(surf, f, ln, (68, y), 18, (245, 240, 225))
            y += 25
        x0 = 680
        ui.text(surf, f, "PERDIERON" if self.coop else "PERDISTE", (x0 + 270, 80), 50, (255, 140, 140), True, "center")
        y = 128
        for ln in ui.wrap(self.motivo, f.get(20), 540)[:3]:
            ui.text(surf, f, ln, (x0, y), 20, (240, 235, 225))
            y += 28
        self._lo_que_falto(surf, f, sp, pygame.Rect(x0, 236, 540, 172))
        self._estadisticas(surf, f, x0, 428)

    def _lo_que_falto(self, surf, f, sp, r):
        ui.panel(surf, r, border=S.CHAT)
        if self.tigre:
            titulo = "Fuentes que le reprodujeron al Tigre" if self.coop else "Fuentes que le reprodujiste al Tigre"
        else:
            titulo = "Lo que les faltó" if self.coop else "Lo que te faltó"
        ui.text(surf, f, titulo, (r.x + 16, r.y + 10), 18, S.CHAT, True)
        tiene = set(self.stats.get("al_tigre" if self.tigre else "fuentes", ()))
        for i, n in enumerate(("ENFEN", "SENAMHI", "INDECI")):
            x, y = r.x + 40 + i * 168, r.y + 44
            icono = a_alto(sp.sources[n], 44)
            surf.blit(icono, (x, y))
            ui.text(surf, f, n, (x + icono.get_width() // 2, y + 50), 13, (225, 225, 225), True, "midtop")
            cx, cy = x + icono.get_width() + 24, y + 22
            if n in tiene:
                pygame.draw.lines(surf, (120, 230, 140), False, [(cx - 9, cy), (cx - 2, cy + 8), (cx + 10, cy - 9)], 5)
            else:
                pygame.draw.line(surf, (240, 90, 90), (cx - 8, cy - 8), (cx + 8, cy + 8), 5)
                pygame.draw.line(surf, (240, 90, 90), (cx - 8, cy + 8), (cx + 8, cy - 8), 5)
        y = r.y + 132
        if self.tigre:
            ui.text(surf, f, "Intentos contra el Tigre:", (r.x + 16, y), 16, (230, 220, 210))
            for i in range(S.FINAL_INTENTOS):
                c = (r.x + 226 + i * 26, y + 10)
                pygame.draw.circle(surf, (230, 60, 60) if i < self.stats.get("intentos", 0) else (70, 50, 56), c, 9)
                pygame.draw.circle(surf, (20, 10, 14), c, 9, 2)
            return
        ui.text(surf, f, "Llegaron al rector:", (r.x + 16, y), 16, (230, 220, 210))
        llegaron = self.stats.get("llegaron", 3 if self.reason == "cierre" else 0)
        for i in range(S.RECTOR_METER_MAX):
            c = (r.x + 186 + i * 26, y + 10)
            pygame.draw.circle(surf, (230, 60, 60) if i < llegaron else (70, 50, 56), c, 9)
            pygame.draw.circle(surf, (20, 10, 14), c, 9, 2)
        if "hora" in self.stats:
            ui.text(surf, f, f"Perdiste a las {self.stats['hora']}", (r.right - 16, y), 16, (230, 220, 210),
                    False, "topright")

    def _lluvia(self, s):
        w, h = s.get_size()
        rnd = random.Random(5)
        for _ in range(70):
            x0, v = rnd.uniform(0, w + 120), rnd.uniform(380, 520)
            y = (rnd.uniform(0, h) + self.t * v) % (h + 40) - 20
            x = (x0 - self.t * v * 0.25) % (w + 120) - 60
            pygame.draw.line(s, (150, 170, 200), (x, y), (x - 4, y + 14), 1)

    def _fachada(self, s, r, puerta=True):
        """Frente del Rectorado: blanco con franjas rojas, como en el campus."""
        pygame.draw.rect(s, (238, 228, 205), r)
        n = 15
        for i in range(0, n, 2):
            pygame.draw.rect(s, (171, 36, 36), (r.x + i * r.w // n, r.y + 18, r.w // n + 1, r.h - 18))
        pygame.draw.rect(s, (171, 36, 36), (r.x, r.y, r.w, 18))
        ui.text(s, self.fonts, "RECTORADO", (r.centerx, r.y + 9), 13, (255, 240, 220), True, "center", shadow=False)
        pygame.draw.rect(s, (40, 18, 22), r, 3)
        if puerta:
            d = pygame.Rect(0, 0, 110, 120)
            d.midbottom = r.midbottom
            pygame.draw.rect(s, (44, 50, 60), d)
            pygame.draw.rect(s, (20, 18, 22), d, 3)
            return d
        return None

    def _escena_cierre(self, s, f, sp):
        """Tres monstruos llegaron: el rector lee el audio y la reja se cierra."""
        w, h = s.get_size()
        s.fill((120, 138, 168))
        pygame.draw.rect(s, (150, 140, 128), (0, h - 110, w, 110))
        fachada = pygame.Rect(50, 40, w - 100, h - 150)
        puerta = self._fachada(s, fachada)
        rector = a_alto(sp.rector["frente"][0], 96)
        s.blit(rector, rector.get_rect(midbottom=(puerta.centerx, puerta.bottom)))
        cel = pygame.Rect(0, 0, 12, 18)
        cel.center = (puerta.centerx + 18, puerta.bottom - 46)
        pygame.draw.rect(s, (30, 30, 36), cel, border_radius=2)
        pygame.draw.rect(s, S.CHAT if int(self.t * 3) % 2 else (180, 250, 200), cel.inflate(-4, -4))
        p = min(1.0, max(0.0, (self.t - 0.6) / 2.4))
        reja = pygame.Rect(fachada.x, fachada.bottom - 150, int(fachada.w * p), 150)
        if reja.w > 2:
            for x in range(reja.x + 4, reja.right, 12):
                pygame.draw.line(s, S.GUINDA_DARK, (x, reja.y), (x, reja.bottom), 4)
            for y in (reja.y + 6, reja.bottom - 10):
                pygame.draw.line(s, S.GUINDA, (reja.x, y), (reja.right, y), 6)
        k = self.rew
        vuela = 0 < k < 0.4 and self.salida["t0"] >= 3.0
        if (p >= 1 and not k) or vuela:
            cartel = pygame.Surface((190, 52), pygame.SRCALPHA)
            cartel.fill((250, 248, 240))
            pygame.draw.rect(cartel, (200, 30, 30), cartel.get_rect(), 4)
            ui.text(cartel, f, "UNI CERRADA", (95, 26), 24, (200, 30, 30), True, "center", shadow=False)
            v = TR.suave(k / 0.4) if vuela else 0.0
            cartel = pygame.transform.rotate(cartel, math.sin(self.t * 3) * 4 + v * 240)
            s.blit(cartel, cartel.get_rect(center=(fachada.x + 120 + v * 140, reja.y + 32 - v * 320)))
        for i, hoja in enumerate((sp.monster, sp.captura, sp.nota_voz)):
            salto = abs(math.sin(self.t * 6 + i * 1.7)) * 14
            x, vista = self._retirada(120 + i * 170, (-1, 1, 1)[i])
            img = a_alto(hoja[vista or "frente"][int(self.t * 4 + i) % 2], 92)
            s.blit(img, img.get_rect(midbottom=(x, h - 22 - salto)))
            if not k and (0, 2)[int(self.t / 1.2) % 2] == i:      # el del medio calla: no tapa al rector
                ui.bubble(s, f, "¡Cierran la UNI!", x, h - 122 - salto, "monstruo", 13)
        return 290, h - 70

    def _escena_tigre(self, s, f, sp):
        """El Tigre ganó: pasa junto a Chais (y Crackpi) tendidos, entra al Rectorado y la puerta se cierra."""
        w, h = s.get_size()
        k = self.rew
        s.fill((96, 104, 132))
        pygame.draw.rect(s, (138, 128, 118), (0, h - 140, w, 140))
        fachada = pygame.Rect(290, 30, w - 310, h - 150)
        puerta = self._fachada(s, fachada)
        for i, (x, suelo) in enumerate(((44, h - 178), (128, h - 184))):     # el público del rumor celebra al fondo
            x, vista = self._retirada(x, -1)
            salto = abs(math.sin(self.t * 6 + i * 2.1)) * 10
            img = a_alto((sp.monster, sp.nota_voz)[i][vista or "frente"][int(self.t * 4 + i) % 2], 50)
            s.blit(img, img.get_rect(midbottom=(x, suelo - salto)))
        camina = TR.suave(min(1.0, max(0.0, (self.t - 0.6) / 3.0)))
        entra = min(1.0, max(0.0, (self.t - 3.7) / 0.8))
        cierra = min(1.0, max(0.0, (self.t - 4.6) / 0.6))
        x = 40 + (puerta.centerx - 40) * camina
        if entra < 1:
            vista = "espalda" if camina >= 1 else ("izquierda" if k else "derecha")
            cuadro = int(self.t * 5) % 2 if 0 < camina < 1 else 0
            img = a_alto(sp.tiger[vista][cuadro], int(140 - 40 * entra))
            if entra:
                img.set_alpha(int(255 * (1 - entra)))
            bote = abs(math.sin(self.t * 10)) * 4 if 0 < camina < 1 else 0
            r = img.get_rect(midbottom=(int(x), puerta.bottom + 46 - 46 * entra - bote))
            s.blit(img, r)
            if 0.3 < self.t < 2.6 and not k:
                ui.bubble(s, f, "¡Ahora sí: la UNI es mía!", r.centerx, r.top - 6, "tigre", 13)
        if cierra:
            for lado in (0, 1):                                       # la puerta se cierra detrás de él
                ancho = int(puerta.w / 2 * cierra)
                x0 = puerta.x if lado == 0 else puerta.right - ancho
                pygame.draw.rect(s, (120, 84, 56), (x0, puerta.y, ancho, puerta.h))
                pygame.draw.rect(s, (70, 46, 30), (x0, puerta.y, ancho, puerta.h), 2)
        if cierra >= 1 and not k:
            cartel = pygame.Rect(0, 0, 104, 40)
            cartel.center = (puerta.centerx, puerta.y + 40)
            pygame.draw.rect(s, (250, 248, 240), cartel)
            pygame.draw.rect(s, (200, 30, 30), cartel, 3)
            ui.text(s, f, "UNI", (cartel.centerx, cartel.y + 4), 13, (200, 30, 30), True, "midtop", shadow=False)
            ui.text(s, f, "CERRADA", (cartel.centerx, cartel.y + 20), 13, (200, 30, 30), True, "midtop", shadow=False)
        tendidos = [(sp.chais_sueno, 120)] + ([(sp.crackpi_sueno, 220)] if self.coop else [])
        cabeza = (120, h - 140)
        for i, (hoja, cx) in enumerate(tendidos):                     # derrotados en primer plano
            img = a_alto(hoja[4 + int(self.t * 1.6 + i) % 2], 118)
            r = img.get_rect(midbottom=(cx, h - 16))
            s.blit(img, r)
            for j in range(3):
                a = self.t * 4 + j * math.tau / 3 + i
                cx_, cy_ = r.centerx + math.cos(a) * 26, r.top + 2 + math.sin(a) * 7
                pts = [(cx_ + math.cos(q * math.pi / 5 - math.pi / 2) * (7 if q % 2 == 0 else 3),
                        cy_ + math.sin(q * math.pi / 5 - math.pi / 2) * (7 if q % 2 == 0 else 3)) for q in range(10)]
                pygame.draw.polygon(s, S.AMARILLO, pts)
                pygame.draw.polygon(s, (90, 60, 10), pts, 1)
            if i == 0:
                cabeza = (r.centerx, r.top + 20)
        return cabeza

    def _escena_desmayo(self, s, f, sp):
        """Chais se desmayó: estrellitas, planchas regadas y Manchas defendiéndolo."""
        w, h = s.get_size()
        s.fill((150, 162, 182))
        pygame.draw.rect(s, (214, 194, 152), (0, h - 170, w, 170))
        pygame.draw.rect(s, (96, 100, 112), (0, h - 250, w, 80))
        for x in range(10, w, 70):
            pygame.draw.rect(s, (240, 240, 230), (x, h - 212, 34, 5))
        k = self.rew
        up = TR.suave(k / 0.55)
        echado = pygame.transform.rotate(a_alto(sp.chais["frente"][0], 150), -90)
        cuerpo = echado.get_rect(center=(w // 2 - 70, h - 92))
        suelo_c = cuerpo.bottom
        cabeza = (cuerpo.centerx + 6, suelo_c - 62 - 40 * up)
        mano = (cuerpo.centerx + 24, suelo_c - 56)
        plancha = pygame.transform.scale(sp.plancha, (34, 27))
        regadas = []
        listas = 0
        for i, (dx, dy) in enumerate(((-120, -52), (-150, 26), (-60, 58), (40, 60), (-185, -10), (8, -66))):
            vuelo = TR.suave((k - 0.1 - i * 0.04) / 0.45)
            if vuelo >= 1:
                listas += 1
                continue
            x0, y0 = cuerpo.centerx + dx, cuerpo.centery + dy
            img = pygame.transform.rotate(plancha, i * 67 + 20 + vuelo * 720)
            regadas.append((img, (x0 + (mano[0] - x0) * vuelo, y0 + (mano[1] - y0) * vuelo - math.sin(vuelo * math.pi) * 60)))
        if not k:
            for img, c in regadas:
                s.blit(img, img.get_rect(center=c))
        if self.coop:
            cuadro = (sp.crackpi["frente"][0] if up >= 1 else sp.crackpi_sueno[5 - min(5, int(up * 6))] if k
                      else sp.crackpi_sueno[4 + int(self.t * 1.8 + 1) % 2])
            otro = a_alto(cuadro, 132)
            r2 = otro.get_rect(midbottom=(cuerpo.centerx - 150, suelo_c - 34))
            s.blit(otro, r2)
            cabezas = [(r2.centerx + 4, r2.bottom - 54 - 36 * up)]
        else:
            cabezas = []
        hoja = sp.chais_planchas if listas == 6 else sp.chais
        if up >= 1:
            img = hoja["frente"][0]
        elif k:
            img = sp.chais_sueno[5 - min(5, int(up * 6))]          # rebobinando: se levanta
        else:
            img = sp.chais_sueno[4 + int(self.t * 1.8) % 2]
        chais = a_alto(img, 150)
        s.blit(chais, chais.get_rect(midbottom=(cuerpo.centerx, suelo_c)))
        if k:
            for img, c in regadas:
                s.blit(img, img.get_rect(center=c))
        escala = max(0.0, 1 - k / 0.3)
        for i in range(3 * (1 + len(cabezas)) if escala else 0):
            a = self.t * 4 + i * math.tau / 3
            hx, hy = (cabezas + [cabeza])[i // 3 - 1] if i >= 3 else cabeza
            cx, cy = hx + math.cos(a) * 30, hy - 52 + math.sin(a) * 9
            pts = [(cx + math.cos(j * math.pi / 5 - math.pi / 2) * (8 if j % 2 == 0 else 3.5) * escala,
                    cy + math.sin(j * math.pi / 5 - math.pi / 2) * (8 if j % 2 == 0 else 3.5) * escala)
                   for j in range(10)]
            pygame.draw.polygon(s, S.AMARILLO, pts)
            pygame.draw.polygon(s, (90, 60, 10), pts, 1)
        if k > 0.6:
            ui.bubble(s, f, "¡Otra vez!", cuerpo.centerx, suelo_c - 160, "normal", 14)
        perro = a_alto(sp.manchas["derecha"][1 + int(self.t * 6) % 2], 56)
        px = cuerpo.right + 60
        s.blit(perro, perro.get_rect(midbottom=(px, h - 58)))
        if not k and int(self.t * 1.5) % 2 == 0:
            ui.bubble(s, f, "¡GUAU! ¡GUAU!", px, h - 118, "normal", 13)
        for i, (hoja, x, suelo) in enumerate(((sp.monster, w - 70, h - 150), (sp.nota_voz, w - 150, h - 190),
                                               (sp.captura, 300 if self.coop else 64, h - 212 if self.coop else h - 176))):
            lado = "izquierda" if int(self.t * 2.5 + i) % 2 else "derecha"
            x, vista = self._retirada(x, (1, 1, -1)[i])
            salto = abs(math.sin(self.t * 5 + i * 2)) * 18
            img = a_alto(hoja[vista or lado][int(self.t * 4) % 2], 96)
            s.blit(img, img.get_rect(midbottom=(x, suelo - salto)))
            if not k and int(self.t / 1.4) % 3 == i:
                ui.bubble(s, f, ("¡MAGO!", "¡Fonero!", "¡Ciclero!")[i], x, suelo - 100 - salto, "monstruo", 13)
        return cabeza

    def _escena_hora(self, s, f, sp):
        """Dieron las 3:00 pm: Chais llega corriendo justo cuando cierran la puerta."""
        w, h = s.get_size()
        s.fill((120, 138, 168))
        pygame.draw.rect(s, (150, 140, 128), (0, h - 70, w, 70))
        fachada = pygame.Rect(170, 30, w - 200, h - 100)
        self._fachada(s, fachada, puerta=False)
        reloj = (fachada.centerx, fachada.y + 70)
        pygame.draw.circle(s, (250, 248, 240), reloj, 34)
        pygame.draw.circle(s, (40, 30, 30), reloj, 34, 3)
        for k in range(12):
            a = k * math.tau / 12
            pygame.draw.line(s, (40, 30, 30), (reloj[0] + math.sin(a) * 27, reloj[1] - math.cos(a) * 27),
                             (reloj[0] + math.sin(a) * 31, reloj[1] - math.cos(a) * 31), 2)
        k = self.rew
        minutos = 60 - TR.suave(k) * 180 if k else 55 + min(1.0, self.t / 1.4) * 5
        for a, largo, grosor in (((2 + minutos / 60) / 12 * math.tau, 17, 4), (minutos / 60 * math.tau, 26, 2)):
            pygame.draw.line(s, (40, 30, 30), reloj, (reloj[0] + math.sin(a) * largo, reloj[1] - math.cos(a) * largo),
                             grosor)
        if self.t > 1.4 or k:
            ui.text(s, f, TR.reloj_txt(14 * 60 + minutos), (reloj[0], reloj[1] + 40), 16, (255, 240, 220), True,
                    "midtop")
        p = min(1.0, max(0.0, (self.t - 1.0) / 1.6))
        hueco = pygame.Rect(0, 0, 130, 150)
        hueco.midbottom = (fachada.centerx, fachada.bottom)
        pygame.draw.rect(s, (24, 22, 28), hueco)
        ancho = int(hueco.w / 2 * p)
        for x in (hueco.x, hueco.right - ancho):
            pygame.draw.rect(s, (120, 84, 56), (x, hueco.y, ancho, hueco.h))
            pygame.draw.rect(s, (70, 46, 30), (x, hueco.y, ancho, hueco.h), 2)
        pygame.draw.rect(s, (20, 18, 22), hueco, 3)
        if p >= 1:
            cartel = pygame.Rect(0, 0, 118, 40)
            cartel.center = (hueco.centerx, hueco.y + 46)
            pygame.draw.rect(s, (250, 248, 240), cartel)
            pygame.draw.rect(s, (200, 30, 30), cartel, 3)
            ui.text(s, f, "CERRADO POR", (cartel.centerx, cartel.y + 4), 12, (200, 30, 30), True, "midtop", shadow=False)
            ui.text(s, f, "PRECAUCIÓN", (cartel.centerx, cartel.y + 20), 12, (200, 30, 30), True, "midtop", shadow=False)
        fuentes = [n for n in ("ENFEN", "SENAMHI", "INDECI") if n in self.stats.get("fuentes", ())]
        llega = min(1.0, self.t / 2.6)
        x = int(-40 + (hueco.x - 70 + 40) * llega)
        hoja = sp.chais_planchas if fuentes else sp.chais
        img = a_alto(caminando(hoja["derecha"], self.t * 1.6) if llega < 1 else hoja["derecha"][0], 130)
        if self.coop:
            atras = a_alto(caminando(sp.crackpi["derecha"], self.t * 1.6 + 0.3) if llega < 1 else sp.crackpi["derecha"][0], 124)
            s.blit(atras, atras.get_rect(midbottom=(x - 86, h - 36)))
        s.blit(img, img.get_rect(midbottom=(x, h - 30)))
        for i, n in enumerate(fuentes):
            ic = a_alto(sp.sources[n], 26)
            s.blit(ic, ic.get_rect(midbottom=(x - 13 * (len(fuentes) - 1) + i * 26,
                                              h - 166 + math.sin(self.t * 6 + i) * 3)))
        if llega >= 1 and not k:
            ui.bubble(s, f, "¡Nooo! ¡Tengo las fuentes!" if fuentes else "¡Nooo!", x - 40, h - 200, "normal", 13)
        return x, h - 100

    def draw(self, surf):
        f, sp = self.fonts, self.app.sprites
        if self.win:
            surf.fill((24, 40, 30))
            paper = pygame.Rect(0, 0, 460, 360)
            paper.center = (S.WIDTH // 2 - 190, 270)
            pygame.draw.rect(surf, (255, 255, 250), paper)
            pygame.draw.rect(surf, (60, 60, 60), paper, 2)
            ui.text(surf, f, "UNIVERSIDAD NACIONAL DE INGENIERÍA", (paper.centerx, paper.y + 26), 16, S.GUINDA, True,
                    "center", shadow=False)
            ui.text(surf, f, "EXAMEN FINAL", (paper.centerx, paper.y + 62), 30, (40, 40, 40), True, "center", shadow=False)
            ui.text(surf, f, "Alumnos: Chais y Crackpi" if self.coop else "Alumno: Chais", (paper.x + 30, paper.y + 100), 20,
                    (60, 60, 70), shadow=False)
            for i in range(5):
                pygame.draw.line(surf, (190, 190, 200), (paper.x + 30, paper.y + 150 + i * 30),
                                 (paper.right - 30, paper.y + 150 + i * 30))
            self._sello(surf, f, (paper.centerx + 60, paper.bottom - 90))
            title, color = ("¡CHAIS Y CRACKPI APROBARON!" if self.coop else "¡CHAIS APROBÓ!"), (150, 255, 180)
            if self.stats.get("verdadero"):
                title = "¡EL RUMOR MURIÓ!"
                self._multitud(surf, f, sp)
            elif self.stats.get("clase"):
                title = "¡TODA LA CLASE APROBÓ!" if self.coop else "¡CHAIS Y SU CLASE APROBARON!"
                self._clase(surf, f, sp)
            fiesta = (0, 1, 0, 2)[int(self.t * 6) % 4]
            x = S.WIDTH // 2 + (90 if self.coop else 120)
            if self.coop:
                otro = a_alto(sp.crackpi_celebra[(0, 2, 0, 1)[int(self.t * 6) % 4]] if self.stats.get("verdadero")
                              else caminando(sp.crackpi["frente"], self.t + 0.25), 150)
                surf.blit(otro, (x + 112, 155))
            if self.stats.get("verdadero"):
                img = a_alto(sp.chais_celebra[fiesta], 155)
            else:
                img = a_alto(caminando(sp.chais["frente"], self.t), 155)
            surf.blit(img, (x, 150))
            self._foco = (x + img.get_width() // 2 + (56 if self.coop else 0), 190)
            dog = a_alto(caminando(sp.manchas["izquierda"], self.t), 44)
            surf.blit(dog, (x + (210 if self.coop else 100), 255))
            self._burra(surf, f)
            x0 = S.WIDTH // 2 + 70
            ui.text(surf, f, title, (x0 + 230, 70), 50 if len(title) < 20 else 34, color, True, "center")
            y = 330
            for ln in ui.wrap(self.motivo, f.get(20), 500):
                ui.text(surf, f, ln, (x0, y), 20, (240, 235, 225))
                y += 28
            self._estadisticas(surf, f, x0, y + 16)
        else:
            self._derrota(surf, f, sp)
        ui.panel(surf, (S.WIDTH // 2 - 360, S.HEIGHT - 120, 720, 50), border=S.CHAT)
        ui.text(surf, f, C.MORAL, (S.WIDTH // 2, S.HEIGHT - 95), 22, S.CHAT, True, "center")
        s = self.salida
        if not s and self.t > 0.8:
            ui.text(surf, f, "ENTER: volver a Finales" if self.galeria else "R: jugar de nuevo     ENTER: menú",
                    (S.WIDTH // 2, S.HEIGHT - 40), 18, (220, 220, 220), False, "center")
        if self.nuevo and not s and self.t > 1.2:
            ui.text(surf, f, self.nuevo, (S.WIDTH // 2, S.HEIGHT - 6), 16, S.AMARILLO, True, "midbottom")
        elif s and s["tipo"] == "rebobinar":
            TR.vhs(surf, f, s["t"], self.rew, TR.minutos_de(self.elapsed))
            TR.destello(surf, (s["t"] - TR.REBOBINAR) / TR.DESTELLO)
        elif s:
            TR.iris(surf, self._foco, TR.radio_cierre(s["t"], TR.radio_max(surf, self._foco)))
