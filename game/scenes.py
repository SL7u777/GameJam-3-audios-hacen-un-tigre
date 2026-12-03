"""Escenas de menú: título, intro tipo novela, tutorial y pantallas finales."""
import math
import random

import pygame

from . import content as C
from . import settings as S
from . import ui
from .engine3d import Camera, ordenar_pintor
from .world import World, point_on_route, route_length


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


def draw_backdrop(surf, world, cam, t):
    """Sobrevuelo 3D del campus a lo largo de la ruta (fondo de menús)."""
    d = (t * 70) % route_length()
    (x, y), _ = point_on_route(d)
    cam.look_at(x, y)
    surf.fill(S.SUELO)
    world.draw_ground(surf, cam, (x, y))
    items = []
    world.collect_drawables(cam, (x, y), world.sprites, items)
    ordenar_pintor(items, cam)
    for *_, fn in items:
        fn(surf, cam)
    world.draw_labels(surf, cam, (x, y))
    veil = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
    veil.fill((25, 10, 15, 140))
    surf.blit(veil, (0, 0))


class TitleScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.world = World(app.fonts)
        self.world.sprites = app.sprites
        self.cam = Camera(S.WIDTH, S.HEIGHT)
        self.cjk = ui.cjk_font(40)
        app.musica.poner("titulo")

    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
                self.app.audio.play("blip")
                self.app.change(IntroScene(self.app))
            elif ev.key == pygame.K_t:
                self.app.change(TutorialScene(self.app))
            elif ev.key == pygame.K_ESCAPE:
                self.app.running = False

    def update(self, dt):
        super().update(dt)
        self.world.update(dt)

    def draw(self, surf):
        draw_backdrop(surf, self.world, self.cam, self.t)
        f = self.fonts
        tiger = pygame.transform.scale(self.app.sprites.tiger[int(self.t * 3) % 2], (360, 240))
        surf.blit(tiger, tiger.get_rect(center=(S.WIDTH // 2, 210 + math.sin(self.t * 2) * 6)))
        ui.text(surf, f, "TRES AUDIOS", (S.WIDTH // 2, 360), 64, (255, 255, 255), True, "center")
        ui.text(surf, f, "HACEN UN TIGRE", (S.WIDTH // 2, 425), 64, (240, 140, 40), True, "center")
        ui.text(surf, f, "Chais vs. el rumor del FEN  —  Ciudad Universitaria UNI, 2026",
                (S.WIDTH // 2, 480), 22, (230, 220, 200), False, "center")
        if int(self.t * 2) % 2 == 0:
            ui.text(surf, f, "ENTER para jugar", (S.WIDTH // 2, 560), 30, S.AMARILLO, True, "center")
        ui.text(surf, f, "T: controles     F11: pantalla completa     − / +: volumen     ESC: salir", (S.WIDTH // 2, 605), 18, (220, 220, 220), False, "center")
        if self.cjk:
            img = self.cjk.render("三人成虎", True, (255, 230, 200))
            surf.blit(img, img.get_rect(bottomright=(S.WIDTH - 24, S.HEIGHT - 40)))
        ui.text(surf, f, "Proverbio chino: «Tres personas hacen un tigre»", (S.WIDTH - 24, S.HEIGHT - 16), 15,
                (220, 210, 200), False, "bottomright")


class IntroScene(Scene):
    """Novela visual corta: el proverbio y la situación de Chais."""

    def __init__(self, app):
        super().__init__(app)
        self.page = 0
        self.chars = 0.0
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
                self.chars = 0
                if self.page >= len(C.INTRO_PAGES):
                    self.app.change(TutorialScene(self.app))

    def update(self, dt):
        super().update(dt)
        if self.page < len(C.INTRO_PAGES):
            self.chars = min(len(self.data["text"]), self.chars + dt * 55)

    def draw(self, surf):
        if self.page >= len(C.INTRO_PAGES):
            return
        surf.fill((28, 16, 22))
        art = pygame.Rect(140, 40, S.WIDTH - 280, 360)
        pygame.draw.rect(surf, (235, 225, 205), art, border_radius=12)
        pygame.draw.rect(surf, S.GUINDA, art, 4, border_radius=12)
        getattr(self, "_art_" + self.data["art"])(surf, art)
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

    # --- ilustraciones procedurales de cada página --------------------------
    def _art_tigre(self, surf, r):
        sp = self.app.sprites
        if self.cjk:
            img = self.cjk.render("三人成虎", True, (150, 40, 40))
            img = pygame.transform.smoothscale(img, (int(img.get_width() * 0.6), int(img.get_height() * 0.6)))
            surf.blit(img, img.get_rect(topright=(r.right - 30, r.y + 14)))
        for i in range(3):
            show = self.t > 0.8 + i * 0.9
            img = pygame.transform.scale(sp.students[i * 3][0], (72, 124))
            if not show:
                img = img.copy()
                img.fill((0, 0, 0, 60), special_flags=pygame.BLEND_RGBA_MULT)
            surf.blit(img, (r.x + 40 + i * 130, r.bottom - 150))
            if show:
                ui.bubble(surf, self.fonts, ["¡Hay un tigre!", "¡Sí, un tigre!", "¡TIGRE!"][i],
                          r.x + 76 + i * 130, r.bottom - 150 - i * 18, "rumor", 14)
        if self.t > 3.6:
            tg = pygame.transform.scale(sp.tiger[int(self.t * 3) % 2], (300, 200))
            surf.blit(tg, (r.x + 470, r.y + 130))

    def _art_uni(self, surf, r):
        # fachada del Rectorado estilizada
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
        rnd = random.Random(int(self.t * 20))
        for _ in range(90):
            x, y = rnd.uniform(r.x, r.right), rnd.uniform(r.y, r.bottom - 12)
            pygame.draw.line(surf, (120, 140, 175), (x, y), (x - 5, y + 14), 2)
        ui.panel(surf, (r.x + 20, r.y + 18, 330, 50), color=(20, 50, 110), border=(255, 255, 255))
        ui.text(surf, self.fonts, "ALERTA: El Niño costero", (r.x + 34, r.y + 30), 22, (255, 255, 255), True)

    def _art_chais(self, surf, r):
        img = pygame.transform.scale(self.app.sprites.chais[int(self.t * 3) % 2], (130, 224))
        surf.blit(img, (r.x + 120, r.bottom - 240))
        paper = pygame.Rect(r.x + 420, r.y + 40, 300, 280)
        pygame.draw.rect(surf, (255, 255, 250), paper)
        pygame.draw.rect(surf, (60, 60, 60), paper, 2)
        ui.text(surf, self.fonts, "Registro de notas", (paper.x + 20, paper.y + 18), 22, (40, 40, 40), True, shadow=False)
        rows = [("Práctica 1", "12"), ("Práctica 2", "08"), ("Parcial", "10"), ("Promedio actual", "10.4")]
        for i, (a, b) in enumerate(rows):
            ui.text(surf, self.fonts, a, (paper.x + 20, paper.y + 70 + i * 34), 20, (50, 50, 60), shadow=False)
            ui.text(surf, self.fonts, b, (paper.right - 30, paper.y + 70 + i * 34), 20, (180, 30, 30), True,
                    "topright", shadow=False)
        ui.text(surf, self.fonts, "Necesita: 11  (¡1 punto!)", (paper.x + 20, paper.bottom - 40), 20,
                S.GUINDA, True, shadow=False)
        ui.text(surf, self.fonts, "EXAMEN FINAL — 3:00 pm", (r.x + 60, r.y + 20), 26, S.GUINDA, True, shadow=False)

    def _art_audio(self, surf, r):
        phone = pygame.Rect(0, 0, 230, 330)
        phone.center = r.center
        pygame.draw.rect(surf, (30, 30, 35), phone, border_radius=24)
        scr = phone.inflate(-20, -40)
        pygame.draw.rect(surf, (230, 220, 205), scr, border_radius=8)
        pygame.draw.rect(surf, (0, 95, 80), (scr.x, scr.y, scr.width, 36))
        ui.text(surf, self.fonts, "Promo UNI (128)", (scr.x + 10, scr.y + 8), 16, (255, 255, 255), True, shadow=False)
        for i in range(3):
            if self.t < 0.6 + i * 0.8:
                break
            b = pygame.Rect(scr.x + 10 + (i % 2) * 20, scr.y + 52 + i * 72, 165, 54)
            pygame.draw.rect(surf, (220, 248, 198), b, border_radius=10)
            pygame.draw.circle(surf, (0, 150, 90), (b.x + 22, b.centery), 13)
            pygame.draw.polygon(surf, (255, 255, 255), [(b.x + 18, b.centery - 6), (b.x + 18, b.centery + 6),
                                                         (b.x + 28, b.centery)])
            for k in range(14):
                hgt = 4 + abs(math.sin(k * 1.7 + i)) * 16
                pygame.draw.line(surf, (60, 120, 80), (b.x + 44 + k * 8, b.centery - hgt / 2),
                                 (b.x + 44 + k * 8, b.centery + hgt / 2), 3)
            ui.text(surf, self.fonts, "Reenviado muchas veces", (b.x + 8, b.bottom - 2), 11, (90, 90, 90),
                    anchor="bottomleft", shadow=False)
        for side, txt in ((-1, "¡SE DESBORDA EL RÍMAC!"), (1, "¡CIERRAN LA UNI!")):
            if self.t > 2.6:
                ui.bubble(surf, self.fonts, txt, phone.centerx + side * 290, r.y + 120 + (side > 0) * 90, "monstruo", 16)

    def _art_mision(self, surf, r):
        sp = self.app.sprites
        for i, name in enumerate(("ENFEN", "SENAMHI", "INDECI")):
            img = pygame.transform.scale(sp.sources[name], (84, 102))
            x = r.x + 70 + i * 140
            surf.blit(img, (x, r.y + 90))
            ui.text(surf, self.fonts, name, (x + 42, r.y + 210), 20, (40, 40, 60), True, "center", shadow=False)
        ui.text(surf, self.fonts, "+", (r.x + 520, r.y + 140), 60, S.GUINDA, True, "center", shadow=False)
        pl = pygame.transform.scale(sp.plancha_pack, (96, 72))
        surf.blit(pl, (r.x + 570, r.y + 105))
        ui.text(surf, self.fonts, "planchas", (r.x + 618, r.y + 210), 20, (40, 40, 60), True, "center", shadow=False)
        ui.text(surf, self.fonts, "→  RECTORADO", (r.x + 835, r.y + 140), 34, (190, 40, 40), True, "center",
                shadow=False)
        mo = pygame.transform.scale(sp.monster[int(self.t * 3) % 2], (110, 100))
        surf.blit(mo, (r.x + 140, r.bottom - 120))
        ui.text(surf, self.fonts, "3 creyentes juntos = MONSTRUO", (r.x + 270, r.bottom - 70), 24,
                (20, 110, 50), True, shadow=False)


class TutorialScene(Scene):
    def handle_event(self, ev):
        if ev.type == pygame.KEYDOWN and ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.app.audio.play("blip")
            self.app.start_game()
        elif ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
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
            [(sp.heyfit, "Hey Fit"), (sp.plancha_pack, "Planchas"), (sp.manchas[0], "Manchas"),
             (sp.sources["ENFEN"], "Fuente")],
            [(sp.monster[0], "Audio"), (sp.captura[0], "Captura"), (sp.nota_voz[0], "Nota de voz"),
             (sp.tiger[0], "EL TIGRE")],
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
        if int(self.t * 2) % 2 == 0:
            ui.text(surf, f, "ENTER para empezar", (S.WIDTH // 2, 688), 26, S.AMARILLO, True, "center")


CARRIL_Y = 520


class EndScene(Scene):
    REASONS = {
        "rector": "El rector leyó los comunicados oficiales y la UNI siguió abierta.",
        "cierre": "Tres grupos le contaron el rumor al rector... y lo creyó. Tres personas hicieron un tigre.",
        "desmayo": "Los monstruos del rumor agotaron a Chais. Sin él, nadie llevó las fuentes al rector.",
        "hora": "Dieron las 3:00 pm y nadie le mostró al rector las fuentes oficiales. Cerró por precaución.",
    }

    def __init__(self, app, win, reason, stats, elapsed):
        super().__init__(app)
        self.win, self.reason, self.stats, self.elapsed = win, reason, stats, elapsed
        app.musica.parar()

    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN or self.t < 0.8:
            return
        if ev.key == pygame.K_r:
            self.app.start_game()
        elif ev.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_KP_ENTER):
            self.app.go_title()

    def _clase(self, surf, f, sp):
        """Final secreto: los compañeros que salvaste celebran detrás de Chais."""
        puestos = [(-62, 140), (88, 126), (178, 140), (268, 128), (358, 142)]
        for i, (nombre, (dx, y)) in enumerate(zip(C.CLASE, puestos)):
            salto = abs(math.sin(self.t * 5 + i * 1.3)) * 10
            img = pygame.transform.scale(sp.students[(i * 5 + 2) % 12][int(self.t * 4 + i) % 2], (64, 110))
            x = S.WIDTH // 2 + 120 + dx
            surf.blit(img, (x, y - salto))
            ui.text(surf, f, nombre, (x + 32, y - salto - 2), 13, (220, 255, 220), True, "midbottom")

    def _burra(self, surf, f):
        """La burrita espera, arranca con Chais... y el capibara la persigue."""
        c = self.t - 1.2
        x = 230 + max(0.0, c) ** 2 * 95
        if x > S.WIDTH + 40:
            return self._capibara(surf, f, c)
        x, y = int(x), CARRIL_Y
        pygame.draw.rect(surf, (245, 245, 240), (x, y, 240, 56), border_radius=8)
        pygame.draw.rect(surf, (170, 30, 40), (x, y + 38, 240, 12))
        pygame.draw.rect(surf, S.AMARILLO, (x, y + 34, 240, 4))
        for i in range(5):
            pygame.draw.rect(surf, (50, 60, 75), (x + 12 + i * 44, y + 7, 34, 22), border_radius=3)
        for wx in (x + 45, x + 195):
            pygame.draw.circle(surf, (30, 30, 34), (wx, y + 56), 11)
            pygame.draw.circle(surf, (150, 150, 155), (wx, y + 56), 4)
        ui.text(surf, f, "LA BURRITA", (x + 120, y - 14), 15, S.AMARILLO, True, "center")
        if c < 0:
            ui.text(surf, f, "Chais se va a casa en la burrita...", (x + 260, y + 20), 16, (200, 230, 210), False,
                    "midleft")
        self._capibara(surf, f, c)

    def _capibara(self, surf, f, c):
        if c < 0.4:
            return
        y = CARRIL_Y
        rx = int(-90 + (c - 0.4) * 240)
        if rx > S.WIDTH:
            return
        paso = int(self.t * 8) % 2
        img = pygame.transform.scale(self.app.sprites.capibara[paso], (90, 57))
        surf.blit(img, (rx, y + 10 - paso * 3))
        if 30 < rx < S.WIDTH - 140:
            ui.bubble(surf, f, "¡Espérame, burrita!", rx + 50, y + 4, "normal", 14)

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
            ui.text(surf, f, "Alumno: Chais", (paper.x + 30, paper.y + 100), 20, (60, 60, 70), shadow=False)
            for i in range(5):
                pygame.draw.line(surf, (190, 190, 200), (paper.x + 30, paper.y + 150 + i * 30),
                                 (paper.right - 30, paper.y + 150 + i * 30))
            if self.t > 0.8:
                stamp = pygame.Rect(0, 0, 220, 110)
                stamp.center = (paper.centerx + 60, paper.bottom - 90)
                pygame.draw.rect(surf, (200, 30, 30), stamp, 5, border_radius=10)
                ui.text(surf, f, "11", (stamp.centerx, stamp.centery - 14), 52, (200, 30, 30), True, "center", shadow=False)
                ui.text(surf, f, "APROBADO", (stamp.centerx, stamp.centery + 30), 24, (200, 30, 30), True, "center",
                        shadow=False)
            title, color = "¡CHAIS APROBÓ!", (150, 255, 180)
            if self.stats.get("clase"):
                title = "¡CHAIS Y SU CLASE APROBARON!"
                self._clase(surf, f, sp)
            img = pygame.transform.scale(sp.chais[int(self.t * 4) % 2], (90, 155))
            surf.blit(img, (S.WIDTH // 2 + 120, 150))
            dog = pygame.transform.scale(sp.manchas[int(self.t * 4) % 2], (70, 50))
            surf.blit(dog, (S.WIDTH // 2 + 220, 255))
            self._burra(surf, f)
        else:
            surf.fill((40, 12, 18))
            tg = pygame.transform.scale(sp.tiger[int(self.t * 2) % 2], (480, 320))
            surf.blit(tg, tg.get_rect(center=(S.WIDTH // 2 - 190, 290)))
            rnd = random.Random(3)
            for i in range(10):
                x = rnd.uniform(60, 640)
                y = (rnd.uniform(0, 600) - self.t * 60) % 600 + 40
                ui.bubble(surf, f, rnd.choice(["¡MAGO!", "¡Ciclero!", "¡Fonero!", "¡Cierran la UNI!"]), x, y,
                          "monstruo", 13)
            title, color = "PERDISTE", (255, 140, 140)
        x0 = S.WIDTH // 2 + 70
        ui.text(surf, f, title, (x0 + 230, 70) if self.win else (x0 + 230, 120), 50 if len(title) < 20 else 34,
                color, True, "center")
        font = f.get(20)
        y = 330 if self.win else 190
        for ln in ui.wrap(self.REASONS[self.reason], font, 500):
            ui.text(surf, f, ln, (x0, y), 20, (240, 235, 225))
            y += 28
        y += 16
        m, s = divmod(int(self.elapsed), 60)
        for label, val in (("Tiempo", f"{m}:{s:02d}"), ("Estudiantes desmentidos", self.stats["curados"]),
                           ("Monstruos vencidos", self.stats["monstruos"]), ("Planchas lanzadas", self.stats["planchas"])):
            ui.text(surf, f, f"{label}: {val}", (x0, y), 18, (220, 210, 200))
            y += 26
        ui.panel(surf, (S.WIDTH // 2 - 360, S.HEIGHT - 120, 720, 50), border=S.CHAT)
        ui.text(surf, f, C.MORAL, (S.WIDTH // 2, S.HEIGHT - 95), 22, S.CHAT, True, "center")
        if self.t > 0.8:
            ui.text(surf, f, "R: jugar de nuevo     ENTER: menú", (S.WIDTH // 2, S.HEIGHT - 40), 18,
                    (220, 220, 220), False, "center")
