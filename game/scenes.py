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


def _tutorial():
    from .tutorial import TutorialScene
    return TutorialScene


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
        app.musica.poner("titulo")       # sigue la del menú; si se cortó (el «¿Seguro?» de Apeligrado), vuelve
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
            self.app.change(_tutorial()(self.app))
        elif ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            if self.chars < len(self.data["text"]):
                self.chars = len(self.data["text"])
            else:
                self.app.audio.play("blip")
                self.page += 1
                self.chars, self.pt = 0, 0.0
                if self.page >= len(C.INTRO_PAGES):
                    self.app.change(_tutorial()(self.app))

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
        font = self.app.fonts_dialogo.get(21)
        shown = self.data["text"][: int(self.chars)]
        y = box.y + 54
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
    # --- fondos de cada página (lo fijo en caché, lo vivo encima) ------------
    def _fondo(self, clave, r, pintar):
        cache = self.__dict__.setdefault("_fondos", {})
        if clave not in cache:
            img = pygame.Surface(r.size)
            pintar(img, r.w, r.h)
            cache[clave] = img
        return cache[clave]

    def _pinta_mercado(self, s, w, h):
        """Mercado antiguo al atardecer: murallas, pagodas, puestos con toldo y piso de piedra."""
        for y in range(0, h, 4):
            k = y / h
            pygame.draw.rect(s, (int(250 - 10 * k), int(214 - 70 * k), int(160 - 50 * k)), (0, y, w, 4))
        pygame.draw.circle(s, (255, 236, 180), (470, 210), 70)
        pygame.draw.circle(s, (255, 244, 210), (470, 210), 54)
        muro = (150, 92, 72)
        pygame.draw.rect(s, muro, (0, 196, w, 90))
        for x in range(0, w, 26):
            pygame.draw.rect(s, muro, (x, 186, 16, 12))
        for cx, base, ancho in ((640, 196, 120), (120, 196, 90)):          # pagodas
            for k in range(3):
                y = base - 40 - k * 34
                a = ancho - k * 26
                pygame.draw.rect(s, (130, 70, 56), (cx - a // 3, y, 2 * a // 3, 34))
                pygame.draw.polygon(s, (96, 46, 40), [(cx - a // 2 - 10, y + 6), (cx - a // 3, y - 8), (cx + a // 3, y - 8),
                                                      (cx + a // 2 + 10, y + 6), (cx + a // 3, y)])
            pygame.draw.line(s, (96, 46, 40), (cx, base - 40 - 3 * 34 - 8), (cx, base - 40 - 3 * 34 - 30), 3)
        for x0, col in ((-20, (200, 60, 50)), (720, (60, 120, 160))):      # puestos con toldo
            pygame.draw.rect(s, (120, 80, 50), (x0 + 30, 170, 8, 130))
            pygame.draw.rect(s, (120, 80, 50), (x0 + 270, 170, 8, 130))
            for i in range(8):
                pygame.draw.rect(s, col if i % 2 == 0 else (246, 236, 214), (x0 + 20 + i * 33, 160, 33, 26))
            pygame.draw.rect(s, (60, 30, 30), (x0 + 20, 160, 264, 26), 2)
            pygame.draw.rect(s, (150, 104, 66), (x0 + 30, 256, 248, 44))
            for i in range(9):
                fruta = ((236, 130, 40), (220, 50, 50), (120, 180, 60))[i % 3]
                pygame.draw.circle(s, fruta, (x0 + 50 + i * 26, 252), 10)
                pygame.draw.circle(s, (60, 30, 30), (x0 + 50 + i * 26, 252), 10, 1)
        pygame.draw.rect(s, (196, 170, 136), (0, 286, w, h - 286))
        for y in range(292, h, 18):
            for x in range((y // 18 % 2) * 30, w, 60):
                pygame.draw.rect(s, (176, 150, 118), (x, y, 58, 16), 1)

    def _pinta_aula(self, s, w, h):
        """Aula de la UNI: pizarra con fórmulas, ventana, corcho y piso de madera."""
        s.fill((222, 212, 190))
        pygame.draw.rect(s, (196, 184, 160), (0, 0, w, 14))
        pygame.draw.rect(s, (110, 74, 48), (22, 64, 380, 190))
        pygame.draw.rect(s, (44, 74, 58), (30, 72, 364, 174))
        tiza = (226, 230, 218)
        for i, txt in enumerate(("F = m·a", "y'' + y = 0", "v = dx/dt", "10.4+1 = 11?")):
            ui.text(s, self.fonts, txt, (266 + (i % 2) * 8, 86 + i * 36), 14, tiza, False, shadow=False)
        pygame.draw.circle(s, tiza, (300, 222), 14, 1)
        pygame.draw.line(s, tiza, (276, 236), (330, 206), 1)
        pygame.draw.rect(s, (90, 60, 40), (30, 246, 364, 8))
        pygame.draw.rect(s, (240, 240, 236), (60, 244, 22, 5))
        ventana = pygame.Rect(760, 140, 200, 140)
        pygame.draw.rect(s, (150, 160, 176), ventana)
        vista = s.subsurface(ventana)
        for i in range(4):                                         # cerros de la ciudad
            pygame.draw.circle(vista, (126, 134, 146), (30 + i * 52, ventana.h + 26), 50)
        pygame.draw.rect(s, (246, 240, 226), ventana, 8)
        pygame.draw.line(s, (246, 240, 226), (ventana.centerx, ventana.y), (ventana.centerx, ventana.bottom), 6)
        pygame.draw.line(s, (246, 240, 226), (ventana.x, ventana.centery), (ventana.right, ventana.centery), 6)
        pygame.draw.rect(s, (90, 70, 60), ventana, 2)
        pygame.draw.rect(s, (150, 104, 66), (0, h - 44, w, 44))
        for x in range(0, w, 90):
            pygame.draw.line(s, (120, 80, 50), (x, h - 44), (x, h))
        pygame.draw.line(s, (100, 66, 44), (0, h - 44), (w, h - 44), 3)

    def _pinta_patio(self, s, w, h):
        """Patio del campus al fondo: pabellones rojo y crema, bancas y jardín."""
        for y in range(0, h, 4):
            k = y / h
            pygame.draw.rect(s, (int(196 + 30 * k), int(206 + 20 * k), int(218 + 4 * k)), (0, y, w, 4))
        for x0, ancho, alto in ((0, 260, 120), (300, 400, 150), (740, 260, 110)):
            y0 = 210 - alto
            pygame.draw.rect(s, (232, 220, 196), (x0, y0, ancho, alto))
            for x in range(x0, x0 + ancho, 30):
                pygame.draw.rect(s, (196, 70, 64), (x, y0, 10, alto))
                for y in range(y0 + 14, 200, 32):
                    pygame.draw.rect(s, (120, 136, 156), (x + 14, y, 10, 16))
            pygame.draw.rect(s, (150, 64, 60), (x0, y0 - 6, ancho, 8))
        pygame.draw.rect(s, (150, 190, 110), (0, 210, w, h - 210))
        pygame.draw.rect(s, (196, 186, 164), (0, 232, w, 34))
        s.set_alpha(None)
        velo = pygame.Surface((w, h), pygame.SRCALPHA)
        velo.fill((235, 225, 205, 120))
        s.blit(velo, (0, 0))

    def _pinta_corcho(self, s, w, h):
        """Tablero de corcho de la misión, con marco de madera."""
        s.fill((196, 150, 100))
        rnd = random.Random(9)
        for _ in range(1400):
            c = rnd.choice(((176, 130, 84), (214, 170, 120), (160, 116, 74)))
            s.fill(c, (rnd.randrange(w), rnd.randrange(h), 2, 2))
        pygame.draw.rect(s, (120, 80, 50), (0, 0, w, h), 10)
        pygame.draw.rect(s, (92, 60, 38), (0, 0, w, h), 2)

    def _alto_cache(self, img, h):
        cache = self.__dict__.setdefault("_altos", {})
        k = (id(img), h)
        if k not in cache:
            img2 = a_alto(img, h)
            img2.fill((205, 196, 186), special_flags=pygame.BLEND_RGB_MULT)
            cache[k] = img2
        return cache[k]

    def _chinche(self, surf, x, y, col=(220, 50, 50)):
        pygame.draw.circle(surf, (40, 30, 30), (int(x) + 2, int(y) + 3), 6)
        pygame.draw.circle(surf, col, (int(x), int(y)), 6)
        pygame.draw.circle(surf, (255, 220, 220), (int(x) - 2, int(y) - 2), 2)

    def _art_tigre(self, surf, r):
        sp, t = self.app.sprites, self.pt
        temblor = int(math.sin(t * 50) * 3) if 4.7 < t < 5.6 else 0
        surf.blit(self._fondo("mercado", r, self._pinta_mercado), (r.x + temblor, r.y))
        for i in range(4):                                       # aves que cruzan el atardecer
            x = r.x + (i * 260 + t * 40) % (r.w + 60) - 30
            y = r.y + 120 + (i % 2) * 22 + math.sin(t * 2 + i) * 6
            a = 4 + 3 * math.sin(t * 9 + i)
            pygame.draw.lines(surf, (90, 50, 50), False, [(x - 8, y - a), (x, y), (x + 8, y - a)], 2)
        cuerda = [(r.x + 20 + i * 40, r.y + 22 + math.sin(i / 15 * math.pi) * 22) for i in range(16)]
        pygame.draw.lines(surf, (80, 50, 40), False, cuerda, 2)
        for i in range(1, 15, 2):                                 # faroles que se mecen
            cx, cy = cuerda[i]
            ang = math.sin(t * 2.2 + i) * 0.25
            fx, fy = cx + math.sin(ang) * 16, cy + math.cos(ang) * 16
            pygame.draw.line(surf, (80, 50, 40), (cx, cy), (fx, fy), 1)
            pygame.draw.ellipse(surf, (220, 50, 40), (fx - 9, fy, 18, 22))
            pygame.draw.ellipse(surf, (255, 200, 120), (fx - 4, fy + 4, 8, 14))
            pygame.draw.ellipse(surf, (90, 30, 30), (fx - 9, fy, 18, 22), 1)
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
                tg = a_alto(sp.tiger["izquierda"][int(t * 10) % 4], 200)
                surf.blit(tg, tg.get_rect(midbottom=(x, r.bottom - 24 - abs(math.sin(t * 12)) * 5)))
            else:
                ruge = t - 4.7 < 0.9
                dx = int(math.sin(t * 50) * 3) if ruge else 0
                tg = a_alto(sp.tiger["frente"][int(t * 2) % 2], 200 + (8 if ruge else 0))
                surf.blit(tg, tg.get_rect(midbottom=(x + dx, r.bottom - 24)))
                if ruge:
                    ui.bubble(surf, self.fonts, "¡GRRRR!", x, r.bottom - 236, "tigre", 18)
                    for i in range(10):                         # el rugido levanta polvo
                        k = ((t - 4.7) * 1.4 + i * 0.1) % 1
                        pygame.draw.circle(surf, (210, 186, 150), (int(x + (i - 5) * 26 * (0.5 + k)),
                                                                   int(r.bottom - 30 - k * 30)), int(4 + 10 * (1 - k)))

    def _fachada_uni(self, w, h):
        """Rectorado como en el juego (franjas rojas y crema, torre roja con pórtico), cerros y plaza; en caché."""
        if getattr(self, "_uni", None):
            return self._uni
        sp = self.app.sprites
        s = pygame.Surface((w, h), pygame.SRCALPHA)
        tinta, rojo, crema = (60, 26, 28), (190, 40, 40), (238, 228, 205)
        pygame.draw.polygon(s, (118, 126, 122), [(0, 200), (120, 150), (260, 176), (380, 132), (560, 170), (700, 128),
                                                  (860, 160), (w, 140), (w, 272), (0, 272)])
        pygame.draw.polygon(s, (96, 104, 104), [(0, 236), (180, 196), (340, 220), (520, 190), (760, 214), (w, 186),
                                                 (w, 272), (0, 272)])
        suelo = 272
        cuerpo = pygame.Rect(70, 118, w - 140, suelo - 118)
        pygame.draw.rect(s, crema, cuerpo)
        luz = random.Random(4)
        for x in range(cuerpo.x, cuerpo.right, 36):
            pygame.draw.rect(s, rojo, (x, cuerpo.y, 12, cuerpo.h))
            if x + 36 > cuerpo.right:
                break
            for fila, y in enumerate((140, 178, 214)):
                v = pygame.Rect(x + 17, y, 14, 24)
                pygame.draw.rect(s, (255, 214, 130) if luz.random() < 0.22 else (52, 64, 84), v)
                pygame.draw.line(s, (240, 236, 226), (v.centerx, v.y), (v.centerx, v.bottom - 1))
                pygame.draw.line(s, (240, 236, 226), (v.x, v.y + 9), (v.right - 1, v.y + 9))
                pygame.draw.rect(s, tinta, v, 1)
        pygame.draw.rect(s, (150, 52, 44), (cuerpo.x, 244, cuerpo.w, suelo - 244))
        for y in range(248, suelo, 7):
            pygame.draw.line(s, (120, 40, 36), (cuerpo.x, y), (cuerpo.right, y))
            for x in range(cuerpo.x + (y // 7 % 2) * 9, cuerpo.right, 18):
                pygame.draw.line(s, (120, 40, 36), (x, y), (x, y + 6))
        pygame.draw.rect(s, (225, 215, 195), (cuerpo.x - 6, cuerpo.y - 8, cuerpo.w + 12, 8))
        pygame.draw.rect(s, rojo, (cuerpo.x - 6, cuerpo.y, cuerpo.w + 12, 6))
        pygame.draw.rect(s, tinta, cuerpo.inflate(12, 16).move(0, -4), 2)
        torre = pygame.Rect(w // 2 - 110, 60, 220, suelo - 60)
        pygame.draw.rect(s, rojo, torre)
        pygame.draw.rect(s, (160, 30, 32), (torre.x, torre.y, torre.w, 12))
        for x in (torre.x + 12, torre.x + 30, torre.right - 42, torre.right - 24):
            for y in (112, 162, 212):
                pygame.draw.rect(s, (40, 46, 58), (x, y, 12, 38))
                pygame.draw.line(s, (196, 190, 180), (x + 6, y), (x + 6, y + 37))
        portico = pygame.Rect(w // 2 - 55, 110, 110, suelo - 110)
        pygame.draw.rect(s, crema, portico)
        for i in range(5):
            pygame.draw.rect(s, (205, 195, 175), (portico.x + 12 + i * 20, portico.y + 8, 7, portico.h - 54))
        puerta = pygame.Rect(w // 2 - 30, suelo - 44, 60, 44)
        pygame.draw.rect(s, (60, 40, 35), puerta)
        pygame.draw.rect(s, (255, 214, 140), puerta.inflate(-14, -10).move(0, 5))
        pygame.draw.line(s, (60, 40, 35), (puerta.centerx, puerta.y + 5), (puerta.centerx, puerta.bottom))
        pygame.draw.rect(s, tinta, portico, 2)
        pygame.draw.rect(s, tinta, torre, 2)
        placa = pygame.Rect(0, 0, 200, 28)
        placa.center = (w // 2, 86)
        pygame.draw.rect(s, (178, 30, 34), placa)
        pygame.draw.rect(s, (255, 248, 236), placa, 2)
        ui.text(s, self.fonts, "RECTORADO UNI", placa.center, 16, (255, 248, 236), True, "center", shadow=False)
        pygame.draw.rect(s, (104, 106, 114), (0, suelo, w, h - suelo))
        pygame.draw.rect(s, (138, 138, 144), (0, suelo, w, 14))
        for k in range(3):
            pygame.draw.rect(s, (132 - k * 8,) * 3, (w // 2 - 70 - k * 14, suelo + k * 7, 140 + k * 28, 7))
            pygame.draw.rect(s, tinta, (w // 2 - 70 - k * 14, suelo + k * 7, 140 + k * 28, 7), 1)
        pygame.draw.ellipse(s, (132, 108, 100), (w // 2 - 150, suelo + 22, 300, 44))
        pygame.draw.ellipse(s, (118, 96, 90), (w // 2 - 150, suelo + 22, 300, 44), 2)
        for x in range(20, w, 70):
            pygame.draw.rect(s, (220, 186, 60), (x, h - 22, 36, 5))
        for x, nombre, alto in ((40, "arbol_1", 150), (170, "palmera", 190), (w - 170, "palmera", 190),
                                (w - 40, "arbol_3", 150)):
            img = a_alto(sp.deco[nombre], alto)
            s.blit(img, img.get_rect(midbottom=(x, suelo + 14)))
        for x in (300, w - 300):
            pygame.draw.rect(s, (60, 62, 70), (x - 2, 150, 4, suelo + 10 - 150))
            pygame.draw.rect(s, (236, 230, 200), (x - 7, 142, 14, 9))
            pygame.draw.rect(s, tinta, (x - 7, 142, 14, 9), 1)
        self._uni = s
        return s

    def _paraguas(self, surf, x, y, ancho, col):
        """Paraguas de cúpula con borde ondulado, contorno de tinta como los sprites."""
        rx, ry = ancho / 2, ancho / 3
        arco = [(x + rx * math.cos(a), y - ry * math.sin(a)) for a in [math.pi * i / 12 for i in range(13)]]
        borde = []
        for i in range(4):
            x0 = x + rx - i * ancho / 4
            borde += [(x0, y), (x0 - ancho / 8, y + 3)]
        pts = arco[::-1] + borde[::-1]
        pts = arco + [(x - rx, y)] + borde[::-1][1:]
        oscuro = tuple(int(c * 0.72) for c in col)
        pygame.draw.line(surf, (40, 34, 40), (x, y - ry), (x, y + ry * 1.2), 2)
        pygame.draw.polygon(surf, col, pts)
        for k in (-0.5, 0.5):
            pygame.draw.line(surf, oscuro, (x, y - ry + 1), (x + k * rx, y), 2)
        pygame.draw.polygon(surf, (30, 24, 30), pts, 2)

    def _art_uni(self, surf, r):
        """El Rectorado bajo la lluvia del Niño: garúa, charcos, estudiantes con paraguas y el rumor en el celular."""
        sp, t = self.app.sprites, self.pt
        for y in range(0, r.h, 4):
            k = y / r.h
            pygame.draw.rect(surf, (int(132 + 40 * k), int(138 + 40 * k), int(150 + 36 * k)), (r.x, r.y + y, r.w, 4))
        for i in range(6):                                       # panza de burro: nubes bajas que pasan
            cx = r.x + (i * 200 + t * (10 + i % 3 * 4)) % (r.w + 240) - 120
            cy = r.y + 30 + (i % 3) * 22
            for dx, dy, rr in ((0, 0, 30), (34, 6, 24), (-34, 8, 22), (62, 12, 16)):
                pygame.draw.circle(surf, (112, 118, 134), (int(cx + dx), cy + dy + 3), rr)
            for dx, dy, rr in ((0, 0, 28), (34, 6, 22), (-34, 8, 20), (62, 12, 14)):
                pygame.draw.circle(surf, (168, 174, 188), (int(cx + dx), cy + dy), rr)
        surf.blit(self._fachada_uni(r.w, r.h), r)
        suelo = r.y + 272
        for i, (x, y) in enumerate(((r.x + 233, r.y + 140), (r.x + 773, r.y + 178), (r.x + 593 - 340, r.y + 214))):
            if (t + i * 1.7) % 5 < 2.2:                          # alguien prende la luz de su oficina
                pygame.draw.rect(surf, (255, 214, 130), (x, y, 14, 24))
                pygame.draw.line(surf, (240, 236, 226), (x + 7, y), (x + 7, y + 23))
                pygame.draw.rect(surf, (60, 26, 28), (x, y, 14, 24), 1)
        for x in (r.x + 300, r.right - 300):                      # faroles prendidos de día nublado
            halo = pygame.Surface((70, 70), pygame.SRCALPHA)
            pygame.draw.circle(halo, (255, 226, 150, int(46 + 18 * math.sin(t * 3 + x))), (35, 35), 32)
            surf.blit(halo, (x - 35, r.y + 112))
        for i in range(8):                                       # charcos con ondas
            px, py = r.x + 60 + i * 124, suelo + 30 + (i % 3) * 18
            k = (t * 0.8 + i * 0.37) % 1
            pygame.draw.ellipse(surf, (124, 134, 156), (px - 22, py - 5, 44, 10))
            pygame.draw.ellipse(surf, (196, 206, 226), (px - 22 * k, py - 5 * k, 44 * k + 1, 10 * k + 1), 1)
        perro = a_alto(caminando(sp.manchas["derecha"], t * 0.6), 34)
        px = r.x + 340 + (t * 14) % 120
        if int(t * 1.2) % 4 == 3:                                # Manchas se sacude el agua
            perro = pygame.transform.rotate(perro, math.sin(t * 40) * 8)
            for j in range(4):
                pygame.draw.circle(surf, (190, 204, 230), (int(px + 20 + math.cos(j * 1.6 + t * 9) * 22),
                                                           int(suelo + 30 + math.sin(j * 1.6 + t * 9) * 8)), 2)
        surf.blit(perro, perro.get_rect(midbottom=(px + 20, suelo + 40)))
        celus = ((r.x + 384, 0, 1.0), (r.x + 640, 1, 1.9))
        for i, (x, v, t0) in enumerate(celus):                   # los que leen el grupo de WhatsApp
            img = a_alto(sp.celular[v]["frente"][0], 66)
            rr = img.get_rect(midbottom=(x, suelo + 22))
            surf.blit(img, rr)
            k = self._pop(t0)
            if k:
                pygame.draw.circle(surf, (37, 211, 102), (rr.right - 4, rr.y + 6), int(8 * k))
                pygame.draw.circle(surf, (20, 60, 30), (rr.right - 4, rr.y + 6), int(8 * k), 2)
        if t > 2.6:
            ui.bubble(surf, self.fonts, "¿Cierran la UNI?", r.x + 700, suelo - 70, "rumor", 14)
        gente = ((4, 1, 46, 30, (196, 42, 46)), (9, -1, 38, 52, (40, 110, 190)), (1, 1, 64, 74, (236, 186, 60)))
        for i, (v, lado, vel, dy, col) in enumerate(gente):      # estudiantes que cruzan con paraguas
            x = r.x - 40 + (i * 380 + t * vel * lado) % (r.w + 80)
            hoja = sp.students[v % len(sp.students)]["derecha" if lado > 0 else "izquierda"]
            img = a_alto(caminando(hoja, t + i * 0.3), 70)
            rr = img.get_rect(midbottom=(int(x), suelo + dy))
            surf.blit(img, rr)
            self._paraguas(surf, rr.centerx + 3 * lado, rr.y + 6, 64, col)
        for i in range(90):                                      # lluvia del Niño
            x = (i * 97 - t * 120) % r.width + r.x
            y = (i * 53 + t * 520) % (r.height - 12) + r.y
            pygame.draw.line(surf, (196, 208, 232), (x, y), (x + 4, y - 13), 1)
        for i in range(14):
            k = (t * 1.7 + i * 0.29) % 1
            if k < 0.3:
                x, y = r.x + (i * 173) % r.w, suelo + 10 + (i * 37) % 80
                pygame.draw.ellipse(surf, (190, 204, 230), (x - 10 * k / 0.3, y - 2, 20 * k / 0.3 + 1, 5), 1)
        entra = min(1.0, t / 0.4)
        x = int(r.x + 20 - 360 * (1 - entra) ** 2)
        ui.panel(surf, (x, r.y + 18, 330, 50), color=(20, 50, 110), border=(255, 255, 255))
        if int(t * 2.5) % 2 or t < 0.4:
            pygame.draw.polygon(surf, (255, 214, 60), [(x + 22, r.y + 56), (x + 34, r.y + 30), (x + 46, r.y + 56)])
            ui.text(surf, self.fonts, "!", (x + 34, r.y + 44), 16, (40, 30, 10), True, "center", shadow=False)
        ui.text(surf, self.fonts, "ALERTA: El Niño costero", (x + 56, r.y + 30), 22, (255, 255, 255), True)

    def _art_chais(self, surf, r):
        sp, t = self.app.sprites, self.pt
        surf.blit(self._fondo("aula", r, self._pinta_aula), r)
        ventana = pygame.Rect(r.x + 768, r.y + 148, 184, 124)
        for i in range(16):                                      # garúa en la ventana
            x = ventana.x + (i * 37 - t * 30) % ventana.w
            y = ventana.y + (i * 29 + t * 160) % ventana.h
            pygame.draw.line(surf, (210, 220, 236), (x, y), (x + 2, y - 7), 1)
        pygame.draw.line(surf, (246, 240, 226), (ventana.centerx, ventana.y), (ventana.centerx, ventana.bottom), 6)
        pygame.draw.line(surf, (246, 240, 226), (ventana.x, ventana.centery), (ventana.right, ventana.centery), 6)
        reloj = (r.x + 860, r.y + 76)                             # son las 12:00
        pygame.draw.circle(surf, (60, 40, 40), reloj, 42)
        pygame.draw.circle(surf, (250, 246, 236), reloj, 37)
        for k in range(12):
            a = k * math.pi / 6
            pygame.draw.circle(surf, (60, 40, 40), (int(reloj[0] + math.sin(a) * 31), int(reloj[1] - math.cos(a) * 31)), 2)
        pygame.draw.line(surf, (40, 30, 30), reloj, (reloj[0], reloj[1] - 20), 4)
        pygame.draw.line(surf, (40, 30, 30), reloj, (reloj[0] + 2, reloj[1] - 28), 2)
        a = int(t) * math.pi / 30
        pygame.draw.line(surf, (200, 40, 40), reloj, (reloj[0] + math.sin(a) * 32, reloj[1] - math.cos(a) * 32), 1)
        pygame.draw.circle(surf, (200, 40, 40), reloj, 3)
        for i in range(10):                                      # polvo de tiza en el aire
            k = (t * 0.12 + i * 0.1) % 1
            x = r.x + 40 + (i * 37) % 340 + math.sin(t + i) * 8
            pygame.draw.circle(surf, (240, 240, 230), (int(x), int(r.y + 250 - k * 180)), 1)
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
        sp = self.app.sprites
        surf.blit(self._fondo("patio", r, self._pinta_patio), r)
        if not hasattr(self, "_red"):
            rnd = random.Random(12)
            self._red = [(r.x + 30 + i * 62 + rnd.randint(-10, 10), r.y + 236 + rnd.randint(-8, 14), rnd.randrange(2),
                          rnd.randrange(len(sp.students))) for i in range(16)]
        nodos = [(x, y - 70) for x, y, _, _ in self._red]
        ola = (t * 1.3) % 3.2                                     # el audio salta de celular en celular
        for i in range(len(nodos) - 1):
            a, b = nodos[i], nodos[i + 1]
            prendido = abs(i - 8) / 8 * 2.4 < ola
            pygame.draw.line(surf, (60, 200, 110) if prendido else (170, 180, 170), a, b, 2 if prendido else 1)
        for i, (x, y, celu, v) in enumerate(self._red):
            img = self._alto_cache(sp.celular[celu]["frente"][0] if (i % 3) else sp.students[v]["frente"][0], 72)
            surf.blit(img, img.get_rect(midbottom=(x, y)))
            k = ola - abs(i - 7.5) / 8 * 2.4
            if 0 < k < 0.5:
                pygame.draw.circle(surf, (37, 211, 102), (x, y - 70), int(4 + 20 * k), 2)
            if k > 0:
                pygame.draw.circle(surf, (37, 211, 102), (x + 10, y - 76), 5)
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
        surf.blit(self._fondo("corcho", r, self._pinta_corcho), r)
        tarjetas = [(r.x + 112 + i * 140, 0.2 + i * 0.25) for i in range(3)] + [(r.x + 618, 1.1)]
        destino = (r.x + 850, r.y + 106)
        if t > 1.6:                                              # hilo rojo de cada pista al Rectorado
            k = min(1.0, (t - 1.6) / 0.6)
            for x, _ in tarjetas:
                a = (x, r.y + 70)
                pygame.draw.line(surf, (200, 30, 40), a, (a[0] + (destino[0] - a[0]) * k, a[1] + (destino[1] - a[1]) * k), 2)
        for x, t0 in tarjetas:
            if t > t0:
                tarjeta = pygame.Rect(0, 0, 124, 176)
                tarjeta.midtop = (x, r.y + 64)
                pygame.draw.rect(surf, (90, 60, 40), tarjeta.move(3, 4))
                pygame.draw.rect(surf, (248, 242, 226), tarjeta)
                self._chinche(surf, x, r.y + 72)
        if t > 1.4:
            nota = pygame.Rect(0, 0, 250, 74)
            nota.center = (r.x + 835 + int(200 * (1 - min(1.0, (t - 1.4) / 0.4)) ** 2), r.y + 140)
            pygame.draw.rect(surf, (90, 60, 40), nota.move(3, 4))
            pygame.draw.rect(surf, (255, 236, 150), nota)
            self._chinche(surf, nota.centerx + 15, nota.y + 8, (40, 110, 200))
        if t > 2.6:
            nota = pygame.Rect(r.x + 256, r.bottom - 94, 430, 52)
            pygame.draw.rect(surf, (90, 60, 40), nota.move(3, 4))
            pygame.draw.rect(surf, (226, 248, 214), nota)
            self._chinche(surf, nota.x + 10, nota.y + 8, (40, 160, 80))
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
            cx = int(r.x + 835 + 200 * (1 - entra) ** 2)
            tr = ui.text(surf, self.fonts, "RECTORADO", (cx + 26, r.y + 140), 34, (190, 40, 40), True, "center",
                         shadow=False)
            ax, ay = tr.x - 22, r.y + 140
            pygame.draw.polygon(surf, (190, 40, 40), [(ax - 26, ay - 5), (ax - 8, ay - 5), (ax - 8, ay - 13), (ax + 6, ay),
                                                      (ax - 8, ay + 13), (ax - 8, ay + 5), (ax - 26, ay + 5)])
        if t > 1.6:
            k = min(1.0, (t - 1.6) / 1.0)
            x = r.x - 60 + (r.x + 190 - r.x + 60) * (1 - (1 - k) ** 2)
            vista = "derecha" if k < 1 else "frente"
            mo = a_alto(sp.monster[vista][int(t * (6 if k < 1 else 3)) % 2], 100)
            surf.blit(mo, mo.get_rect(midbottom=(x, r.bottom - 20 - (abs(math.sin(t * 10)) * 4 if k < 1 else 0))))
            if k >= 1:
                ui.text(surf, self.fonts, "3 creyentes juntos = MONSTRUO", (r.x + 270, r.bottom - 70), 24,
                        (20, 110, 50), True, shadow=False)


CARRIL_Y = 520
SELLO = 0.95          # el sello del 11 cae sobre el examen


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
            self.salida = {"tipo": "rebobinar", "t": 0.0, "t0": min(self.t, 7.5 if self.win else 3.4), "real": self.t}
            self.app.audio.play("rebobinar")
        elif ev.key in (pygame.K_RETURN, pygame.K_ESCAPE, pygame.K_KP_ENTER):
            self.salida = {"tipo": "iris", "t": 0.0}
            self.app.audio.play("iris")

    def update(self, dt):
        s = self.salida
        if not s:
            if self.win and self.t < SELLO <= self.t + dt:
                self.app.audio.play("sello")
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
        if lift >= 1 or (not self.salida and self.t <= SELLO - 0.2):
            return
        if not hasattr(self, "_sello_img"):
            sello = pygame.Surface((230, 120), pygame.SRCALPHA)
            pygame.draw.rect(sello, (200, 30, 30), (5, 5, 220, 110), 5, border_radius=10)
            pygame.draw.rect(sello, (200, 30, 30), (13, 13, 204, 94), 2, border_radius=6)
            ui.text(sello, f, "11", (115, 46), 52, (200, 30, 30), True, "center", shadow=False)
            ui.text(sello, f, "APROBADO", (115, 90), 24, (200, 30, 30), True, "center", shadow=False)
            self._sello_img = sello
        k = min(1.0, (self.t - SELLO + 0.2) / 0.2) if not self.salida else 1.0
        sello = pygame.transform.rotozoom(self._sello_img, -8 + lift * 20, (1 + 1.3 * (1 - k) ** 2) * (1 + lift * 0.4))
        sello.set_alpha(int(255 * min(k * 1.5, 1) * (1 - lift)))
        surf.blit(sello, sello.get_rect(center=(centro[0], centro[1] - lift * 90)))
        golpe = self.t - SELLO
        if 0 < golpe < 0.5 and not self.salida:                  # manchas de tinta del golpe
            for i in range(10):
                a = i * 0.63 + 0.2
                d = 120 + 60 * golpe
                pygame.draw.circle(surf, (200, 30, 30), (int(centro[0] + math.cos(a) * d), int(centro[1] + math.sin(a) * d * 0.55)),
                                   max(1, int(5 * (1 - golpe / 0.5))))

    def _letras(self, f, txt, tam, col, borde):
        cache = self.__dict__.setdefault("_cache_letras", {})
        out = []
        for ch in txt:
            k = (ch, tam, col)
            if k not in cache:
                fuente = f.get(tam, True)
                base = fuente.render(ch, True, col)
                sombra = fuente.render(ch, True, borde)
                img = pygame.Surface((base.get_width() + 6, base.get_height() + 8), pygame.SRCALPHA)
                for dx, dy in ((0, 5), (3, 5), (0, 0), (6, 0), (0, 3), (6, 3), (3, 0), (3, 6)):
                    img.blit(sombra, (dx, dy))
                img.blit(base, (3, 3))
                cache[k] = img
            out.append(cache[k])
        return out

    def _titulo_gana(self, surf, f, txt, centro, tam, col):
        """Letras que caen una por una, rebotan y luego ondean."""
        letras = self._letras(f, txt, tam, col, (20, 60, 34))
        total = sum(l.get_width() - 4 for l in letras)
        x = centro[0] - total / 2
        for i, l in enumerate(letras):
            k = (self.t - 0.15 - i * 0.045) / 0.4
            if k > 0:
                dy = -(1 - k) ** 2 * 140 + math.sin(k * math.pi * 3) * 10 * (1 - k) if k < 1 else \
                    math.sin(self.t * 4 - i * 0.45) * 5
                surf.blit(l, l.get_rect(midleft=(int(x), int(centro[1] + dy))))
            x += l.get_width() - 4

    def _titulo_pierde(self, surf, f, txt, centro, tam, col):
        """Cae de golpe, retumba y se raja por la mitad."""
        if not hasattr(self, "_letrero_pierde"):
            letras = self._letras(f, txt, tam, col, (60, 10, 20))
            img = pygame.Surface((sum(l.get_width() - 4 for l in letras) + 8, letras[0].get_height()), pygame.SRCALPHA)
            x, medio = 0, 0
            for i, l in enumerate(letras):
                img.blit(l, (x, 0))
                x += l.get_width() - 4
                if i == len(letras) // 2 - 1:
                    medio = x + 2
            rnd = random.Random(2)
            w, h = img.get_size()
            grieta = [(medio + rnd.uniform(-3, 3), h * i / 6) for i in range(7)]
            self._letrero_pierde = (img, grieta)
        img, grieta = self._letrero_pierde
        w, h = img.get_size()
        k = min(1.0, self.t / 0.3)
        esc = 1 + 1.6 * (1 - k) ** 2
        if k < 1:
            g = pygame.transform.scale(img, (int(w * esc), int(h * esc)))
            g.set_alpha(int(255 * k))
            surf.blit(g, g.get_rect(center=centro))
            return
        r = img.get_rect(center=centro)
        if 0.3 < self.t < 0.55:
            r.move_ip(int(math.sin(self.t * 90) * 5), int(math.cos(self.t * 70) * 3))
        raja = min(1.0, max(0.0, (self.t - 0.7) / 0.35))
        corte = int(min(x for x, _ in grieta))
        surf.blit(img, r, (0, 0, corte, h))
        der = img.subsurface((corte, 0, w - corte, h))
        if raja >= 1:
            der = pygame.transform.rotate(der, -3)
        surf.blit(der, (r.x + corte + int(4 * raja), r.y + int(5 * raja)))
        if raja:
            n = max(2, int(len(grieta) * raja))
            pts = [(r.x + x + 2, r.y + y) for x, y in grieta[:n]]
            pygame.draw.lines(surf, (40, 12, 18), False, pts, 4)
            pygame.draw.lines(surf, (255, 200, 200), False, [(x + 2, y) for x, y in pts], 1)

    def _atardecer(self, surf, sp):
        """Fondo de la victoria: atardecer sobre el Rectorado, sol con rayos y planchas que caen."""
        if not hasattr(self, "_cielo"):
            c = pygame.Surface((S.WIDTH, S.HEIGHT))
            for y in range(0, 312, 3):
                k = y / 312
                col = (int(46 + 209 * k), int(32 + 128 * k ** 1.4), int(84 + 10 * k))
                pygame.draw.rect(c, col, (0, y, S.WIDTH, 3))
            self._suelo_atardecer(c)
            fac = pygame.Rect(1040, 228, 210, 84)                 # el Rectorado al contraluz
            pygame.draw.rect(c, (120, 46, 52), fac)
            for x in range(fac.x, fac.right, 18):
                pygame.draw.rect(c, (150, 70, 66), (x + 8, fac.y + 8, 10, fac.h - 8))
                for y in (fac.y + 20, fac.y + 46):
                    pygame.draw.rect(c, (255, 206, 120), (x + 2, y, 5, 10))
            torre = pygame.Rect(0, 0, 66, 116)
            torre.midbottom = fac.midbottom
            pygame.draw.rect(c, (140, 40, 44), torre)
            pygame.draw.rect(c, (230, 196, 160), torre.inflate(-34, -40).move(0, 20))
            pygame.draw.rect(c, (70, 24, 30), fac, 2)
            pygame.draw.rect(c, (70, 24, 30), torre, 2)
            self._cielo = c
            rnd = random.Random(11)
            self._lluvia_planchas = [(rnd.uniform(0, S.WIDTH), rnd.uniform(0, 700), rnd.uniform(40, 80), rnd.uniform(0, 6.3),
                                      rnd.uniform(-2, 2)) for _ in range(16)]
            self._plancha_mini = pygame.transform.scale(sp.plancha, (24, 19))
        surf.blit(self._cielo, (0, 0))
        sol = (900, 312)
        rayos = pygame.Surface((560, 300), pygame.SRCALPHA)
        for i in range(12):
            a = self.t * 0.15 + i * math.tau / 12
            pts = [(280, 300), (280 + math.cos(a) * 520, 300 - abs(math.sin(a)) * 520),
                   (280 + math.cos(a + 0.12) * 520, 300 - abs(math.sin(a + 0.12)) * 520)]
            pygame.draw.polygon(rayos, (255, 230, 160, 28), pts)
        surf.blit(rayos, (sol[0] - 280, sol[1] - 300))
        pygame.draw.circle(surf, (255, 214, 140), sol, 92, draw_top_left=True, draw_top_right=True)
        pygame.draw.circle(surf, (255, 236, 186), sol, 74, draw_top_left=True, draw_top_right=True)
        surf.blit(self._cielo, (sol[0] - 100, 312), (sol[0] - 100, 312, 200, 8))
        for x0, y0, v, fase, giro in self._lluvia_planchas:
            y = (y0 + self.t * v) % 330 - 20
            x = x0 + math.sin(self.t * 1.5 + fase) * 30
            img = pygame.transform.rotate(self._plancha_mini, (self.t * giro * 60 + fase * 50) % 360)
            surf.blit(img, img.get_rect(center=(int(x), int(y))))

    @staticmethod
    def _suelo_atardecer(c):
        """Plaza del Rectorado al atardecer, la pista de la burrita y la vereda."""
        w = S.WIDTH
        for y in range(312, 500, 2):                               # losas iluminadas de naranja hacia el horizonte
            k = (y - 312) / 188
            pygame.draw.rect(c, (int(196 - 90 * k), int(132 - 64 * k), int(104 - 40 * k)), (0, y, w, 2))
        for i in range(-14, 15):                                   # juntas que convergen al sol
            pygame.draw.line(c, (120, 72, 62), (900 + i * 30, 312), (900 + i * 150, 500), 1)
        for y in (330, 356, 392, 440):
            pygame.draw.line(c, (126, 78, 66), (0, y), (w, y), 1)
        for x, alto in ((60, 120), (300, 96), (1000, 110), (1250, 130)):   # palmeras a contraluz
            base = 312 + alto // 3
            pygame.draw.line(c, (40, 22, 34), (x, base), (x + 6, base - alto), 5)
            for a in range(7):
                ang = math.pi * (0.1 + a * 0.13)
                pygame.draw.line(c, (40, 22, 34), (x + 6, base - alto),
                                 (x + 6 + math.cos(ang) * 40, base - alto + 14 - math.sin(ang) * 18 + abs(a - 3) * 6), 4)
        pygame.draw.rect(c, (46, 40, 52), (0, 500, w, 100))           # pista
        pygame.draw.rect(c, (150, 140, 136), (0, 496, w, 6))
        for x in range(0, w, 80):
            pygame.draw.rect(c, (236, 190, 70), (x + 20, 548, 40, 5))
        pygame.draw.rect(c, (150, 140, 136), (0, 598, w, 6))
        pygame.draw.rect(c, (34, 30, 40), (0, 604, w, S.HEIGHT - 604))   # vereda en sombra
        for x in range(0, w, 64):
            pygame.draw.line(c, (46, 40, 52), (x, 604), (x, S.HEIGHT))
        for x in (180, 640, 1100):                                  # faroles encendidos
            pygame.draw.rect(c, (30, 24, 34), (x - 2, 330, 4, 168))
            pygame.draw.rect(c, (255, 226, 160), (x - 7, 322, 14, 9))
            halo = pygame.Surface((90, 90), pygame.SRCALPHA)
            for r_, a_ in ((44, 30), (30, 50), (18, 70)):
                pygame.draw.circle(halo, (255, 214, 140, a_), (45, 45), r_)
            c.blit(halo, (x - 45, 282))

    def _estadisticas(self, surf, f, x0, y, ancho=470, paso=32):
        """Las cifras entran una por una y cuentan hacia arriba."""
        filas = (("Tiempo", self.elapsed, (150, 200, 255)), ("Estudiantes desmentidos", self.stats["curados"], (130, 230, 150)),
                 ("Monstruos vencidos", self.stats["monstruos"], (255, 150, 150)),
                 ("Planchas lanzadas", self.stats["planchas"], (255, 214, 110)))
        for i, (label, val, col) in enumerate(filas):
            k = (self.t - 1.3 - i * 0.22) / 0.8
            if k <= 0:
                break
            k = min(1.0, k)
            n = val * (1 - (1 - k) ** 3)
            txt = "{}:{:02d}".format(*divmod(int(n), 60)) if label == "Tiempo" else str(int(round(n)))
            dx = int((1 - min(1.0, k * 3)) * 40)
            pygame.draw.circle(surf, col, (x0 + 6 + dx, y + 9), 5)
            ui.text(surf, f, label, (x0 + 20 + dx, y), 18, (220, 212, 204))
            ui.text(surf, f, txt, (x0 + ancho + dx, y - 2), 22, col, True, "topright")
            if i < 3:
                pygame.draw.line(surf, (90, 80, 90), (x0 + 20, y + paso - 7), (x0 + ancho, y + paso - 7), 1)
            y += paso

    # ------------------------------------------------------------------ derrota
    def _derrota(self, surf, f, sp):
        surf.fill((40, 12, 18))
        if not hasattr(self, "_ceniza"):
            rnd = random.Random(8)
            self._ceniza = [(rnd.uniform(0, S.WIDTH), rnd.uniform(0, S.HEIGHT), rnd.uniform(10, 30), rnd.uniform(0, 6.3))
                            for _ in range(50)]
            self._lienzo = pygame.Surface((580, 420))
        for x0, y0, v, fase in self._ceniza:                     # ceniza que sube
            y = (y0 - self.t * v) % S.HEIGHT
            x = x0 + math.sin(self.t + fase) * 14
            pygame.draw.rect(surf, (96, 40, 46) if int(fase * 10) % 2 else (130, 60, 56), (int(x), int(y), 3, 3))
        vin = pygame.Rect(50, 50, 580, 420)
        escena = self._lienzo
        fx, fy = {"cierre": self._escena_cierre, "desmayo": self._escena_desmayo,
                  "hora": self._escena_hora, "tigre": self._escena_tigre}.get(self.reason, self._escena_cierre)(escena, f, sp)
        self._lluvia(escena)
        z = 1 + 0.08 * TR.suave(min(1.0, self.t / 9))           # la cámara se acerca despacio al foco
        if z > 1.001:
            grande = pygame.transform.scale(escena, (int(vin.w * z), int(vin.h * z)))
            surf.set_clip(vin)
            surf.blit(grande, (vin.x + int(fx - fx * z), vin.y + int(fy - fy * z)))
            surf.set_clip(None)
        else:
            surf.blit(escena, vin)
        self._foco = (vin.x + fx, vin.y + fy)
        pygame.draw.rect(surf, (110, 36, 46), vin.inflate(8, 8), 4, border_radius=6)
        ui.panel(surf, (50, 490, 580, 92), border=S.AMARILLO)
        ui.text(surf, f, "Consejo", (68, 497), 16, S.AMARILLO, True)
        y = 522
        for ln in ui.wrap(self.consejo, f.get(18), 545)[:2]:
            ui.text(surf, f, ln, (68, y), 18, (245, 240, 225))
            y += 25
        x0 = 680
        self._titulo_pierde(surf, f, "PERDIERON" if self.coop else "PERDISTE", (x0 + 270, 80), 50, (255, 140, 140))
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

    def _cielo_derrota(self, s, suelo):
        """Cielo nublado de garúa con nubes que pasan, cerros al fondo y la plaza mojada con charcos."""
        w, h = s.get_size()
        if not hasattr(self, "_fondo_d"):
            img = pygame.Surface((w, h))
            for y in range(0, h, 3):
                k = y / h
                pygame.draw.rect(img, (int(84 + 60 * k), int(92 + 60 * k), int(122 + 46 * k)), (0, y, w, 3))
            pygame.draw.polygon(img, (96, 104, 112), [(0, suelo - 60), (90, suelo - 110), (200, suelo - 80), (330, suelo - 130),
                                                      (460, suelo - 90), (w, suelo - 120), (w, suelo), (0, suelo)])
            self._fondo_d = img
        s.blit(self._fondo_d, (0, 0))
        for i in range(5):
            cx = (i * 150 + self.t * (8 + i * 3)) % (w + 160) - 80
            cy = 26 + (i % 3) * 22
            for dx, dy, rr in ((0, 0, 26), (28, 6, 20), (-28, 8, 18), (50, 10, 14)):
                pygame.draw.circle(s, (70, 76, 100), (int(cx + dx), cy + dy + 3), rr)
            for dx, dy, rr in ((0, 0, 24), (28, 6, 18), (-28, 8, 16), (50, 10, 12)):
                pygame.draw.circle(s, (128, 134, 156), (int(cx + dx), cy + dy), rr)
        pygame.draw.rect(s, (118, 116, 122), (0, suelo, w, h - suelo))
        pygame.draw.rect(s, (150, 146, 150), (0, suelo, w, 6))
        for y in range(suelo + 22, h, 22):
            pygame.draw.line(s, (104, 102, 110), (0, y), (w, y))
            for x in range(((y // 22) % 2) * 30, w, 60):
                pygame.draw.line(s, (104, 102, 110), (x, y), (x, y + 22))
        for i in range(5):
            px, py = 40 + i * 120, suelo + 30 + (i % 2) * 34
            if py < h - 6:
                k = (self.t * 0.8 + i * 0.37) % 1
                pygame.draw.ellipse(s, (132, 142, 166), (px - 22, py - 5, 44, 10))
                pygame.draw.ellipse(s, (190, 200, 222), (px - 22 * k, py - 5 * k, 44 * k + 1, 10 * k + 1), 1)

    def _fachada(self, s, r, puerta=True):
        """Frente del Rectorado como en el juego: alas crema con franjas rojas, torre roja con pórtico y letrero."""
        tinta, rojo, crema = (50, 22, 26), (186, 40, 40), (238, 228, 205)
        pygame.draw.rect(s, crema, r)
        luz = random.Random(r.x)
        for x in range(r.x, r.right, 30):
            pygame.draw.rect(s, rojo, (x, r.y, 11, r.h))
            if x + 30 > r.right:
                break
            for y in range(r.y + 24, r.bottom - 50, 40):
                v = pygame.Rect(x + 14, y, 12, 22)
                pygame.draw.rect(s, (255, 214, 130) if luz.random() < 0.2 else (52, 64, 84), v)
                pygame.draw.line(s, (240, 236, 226), (v.centerx, v.y), (v.centerx, v.bottom - 1))
                pygame.draw.rect(s, tinta, v, 1)
        pygame.draw.rect(s, (150, 52, 44), (r.x, r.bottom - 26, r.w, 26))
        for y in range(r.bottom - 22, r.bottom, 7):
            pygame.draw.line(s, (120, 40, 36), (r.x, y), (r.right, y))
        pygame.draw.rect(s, (225, 215, 195), (r.x - 5, r.y - 6, r.w + 10, 7))
        ancho = int(min(r.w, max(150, r.w * 0.42)))
        torre = pygame.Rect(0, 0, ancho, r.h + 20)
        torre.midbottom = r.midbottom
        pygame.draw.rect(s, rojo, torre)
        pygame.draw.rect(s, (150, 30, 32), (torre.x, torre.y, torre.w, 10))
        portico = pygame.Rect(0, 0, max(126, int(ancho * 0.58)), r.h - 30)
        portico.midbottom = r.midbottom
        for x in (torre.x + 6, torre.right - 18):
            if x + 12 <= portico.x or x >= portico.right:
                for y in range(torre.y + 40, r.bottom - 40, 46):
                    pygame.draw.rect(s, (40, 46, 58), (x, y, 12, 34))
                    pygame.draw.line(s, (196, 190, 180), (x + 6, y), (x + 6, y + 33))
        pygame.draw.rect(s, crema, portico)
        for i in range(5):
            pygame.draw.rect(s, (205, 195, 175), (portico.x + 10 + i * (portico.w - 20) // 5, portico.y + 8, 6, portico.h - 20))
        pygame.draw.rect(s, tinta, portico, 2)
        pygame.draw.rect(s, tinta, torre, 2)
        pygame.draw.rect(s, tinta, r.inflate(10, 12).move(0, -3), 2)
        placa = pygame.Rect(0, 0, min(torre.w - 16, 170), 22)
        placa.midtop = (torre.centerx, torre.y + 14)
        pygame.draw.rect(s, (170, 28, 32), placa)
        pygame.draw.rect(s, (255, 248, 236), placa, 2)
        ui.text(s, self.fonts, "RECTORADO UNI" if placa.w > 150 else "RECTORADO", placa.center, 12, (255, 248, 236), True,
                "center", shadow=False)
        for k in range(3):                                         # escalinata
            ancho_g = portico.w + 20 + k * 22
            g = pygame.Rect(0, 0, ancho_g, 6)
            g.midtop = (r.centerx, r.bottom + k * 6)
            pygame.draw.rect(s, (150 - k * 10,) * 3, g)
            pygame.draw.rect(s, tinta, g, 1)
        for x in (r.x - 18, r.right + 18):                         # faroles
            if 0 < x < s.get_width():
                pygame.draw.rect(s, (50, 50, 58), (x - 2, r.y + 60, 4, r.h - 40))
                pygame.draw.rect(s, (255, 230, 160), (x - 6, r.y + 52, 12, 9))
                halo = pygame.Surface((60, 60), pygame.SRCALPHA)
                pygame.draw.circle(halo, (255, 220, 140, 50 + int(14 * math.sin(self.t * 3 + x))), (30, 30), 28)
                s.blit(halo, (x - 30, r.y + 26))
        if puerta:
            d = pygame.Rect(0, 0, 110, 120)
            d.midbottom = r.midbottom
            pygame.draw.rect(s, (44, 50, 60), d)
            pygame.draw.rect(s, (20, 18, 22), d, 3)
            return d
        return None

    def _campus_fondo(self, s, suelo):
        """Pabellones de la UNI y palmeras detrás de la pista."""
        if not hasattr(self, "_campus_img"):
            w = s.get_width()
            img = pygame.Surface((w, 170), pygame.SRCALPHA)
            for x0, ancho, alto in ((-10, 200, 110), (220, 150, 140), (400, 190, 100)):
                y0 = 170 - alto
                pygame.draw.rect(img, (232, 220, 196), (x0, y0, ancho, alto))
                for x in range(x0, x0 + ancho, 28):
                    pygame.draw.rect(img, (186, 56, 52), (x, y0, 10, alto))
                    for y in range(y0 + 14, 160, 30):
                        pygame.draw.rect(img, (70, 84, 104), (x + 13, y, 10, 16))
                pygame.draw.rect(img, (60, 30, 30), (x0, y0, ancho, alto), 2)
            for x in (200, 380):
                palma = a_alto(self.app.sprites.deco["palmera"], 130)
                img.blit(palma, palma.get_rect(midbottom=(x, 172)))
            self._campus_img = img
        s.blit(self._campus_img, (0, suelo - 170))

    def _oscurece(self, s):
        """El cielo se va cerrando mientras los monstruos llegan."""
        a = int(min(1.0, max(0.0, (self.t - 0.4) / 3.0)) * 120 * (1 - self.rew))
        if a:
            velo = pygame.Surface(s.get_size())
            velo.fill((14, 10, 40))
            velo.set_alpha(a)
            s.blit(velo, (0, 0))

    def _llega(self, x, desde, i):
        """Los monstruos entran desde el costado y se juntan."""
        v = TR.suave((self.t - i * 0.25) / 1.4)
        return desde + (x - desde) * v, v < 1

    def _burla(self, s, f, hoja, x, suelo, alto, i, mira=1, vista=None, camina=False):
        """Se ríe sacudiéndose, señala o salta. Devuelve (modo, arriba)."""
        t = self.t + i * 0.37
        modo = int(t / 1.5 + i) % 3 if not (vista or camina) else -1
        sx = sy = 1.0
        ang, dx, sube = 0.0, 0.0, 0.0
        if modo == 0:                                               # carcajada: se aplasta y se estira
            q = math.sin(t * 12)
            sx, sy, dx = 1 + 0.05 * q, 1 - 0.05 * q, math.sin(t * 30) * 1.5
            vista = "frente"
        elif modo == 1:                                             # mira al caído y da saltitos de burla
            vista = "derecha" if mira > 0 else "izquierda"
            sube, dx = abs(math.sin(t * 9)) * 9, math.sin(t * 4.5) * 6
        elif modo == 2:                                             # salto con estirón
            fase = (t * 2.2) % 1
            sube = math.sin(fase * math.pi) * 30
            sy = 1 + 0.08 * math.sin(fase * math.pi) - (0.08 if fase > 0.9 else 0)
            sx = 2 - sy
            vista = "frente"
        else:
            sube = abs(math.sin(t * 9)) * 6
            vista = vista or ("derecha" if mira > 0 else "izquierda")
        img = a_alto(hoja[vista][int(t * (8 if modo == 0 else 4)) % 2], alto)
        if sx != 1 or sy != 1:
            img = pygame.transform.scale(img, (max(1, int(img.get_width() * sx)), max(1, int(img.get_height() * sy))))
        if ang:
            img = pygame.transform.rotate(img, ang)
        r = img.get_rect(midbottom=(int(x + dx), int(suelo - sube)))
        s.blit(img, r)
        if modo == 0 and not self.rew:                              # «JA» que suben y se desvanecen
            for j in range(2):
                fase = (t * 1.4 + j * 0.5) % 1
                c = (120, 255, 140) if j else (200, 255, 120)
                ui.text(s, f, "JA", (r.centerx + (j * 2 - 1) * (alto * 0.32 + fase * 8), r.top + 6 - fase * 26),
                        max(9, alto // 7), c, True, "center", shadow=False)
        return modo, r.top

    def _escena_cierre(self, s, f, sp):
        """Tres monstruos llegaron: el rector lee el audio y la reja se cierra."""
        w, h = s.get_size()
        self._cielo_derrota(s, h - 110)
        fachada = pygame.Rect(50, 60, w - 100, h - 170)
        puerta = self._fachada(s, fachada)
        self._oscurece(s)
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
        for i, hoja in enumerate((sp.captura, sp.monster, sp.nota_voz)):   # se juntan a la derecha de la puerta
            x, entra = self._llega(390 + i * 72, w + 60 + i * 50, i)
            x, vista = self._retirada(x, 1)
            modo, arriba = self._burla(s, f, hoja, x, h - 22 - i % 2 * 8, 88, i, -1, vista,
                                       entra)
            if not k and not entra and (0, 2)[int(self.t / 1.6) % 2] == i:
                ui.bubble(s, f, ("¡Cierran la UNI!", "", "¡Por WhatsApp!")[i], x, arriba - 4, "monstruo", 13)
        return 290, h - 70

    def _escena_tigre(self, s, f, sp):
        """El Tigre ganó: pasa junto a Chais (y Crackpi) tendidos, entra al Rectorado y la puerta se cierra."""
        w, h = s.get_size()
        k = self.rew
        self._cielo_derrota(s, h - 140)
        fachada = pygame.Rect(290, 50, w - 310, h - 170)
        puerta = self._fachada(s, fachada)
        self._oscurece(s)
        for i, (x, suelo) in enumerate(((40, h - 178), (100, h - 186), (160, h - 180))):  # el público del rumor se junta
            x, entra = self._llega(x, -40 - i * 50, i)
            x, vista = self._retirada(x, -1)
            self._burla(s, f, (sp.monster, sp.nota_voz, sp.captura)[i], x, suelo, 50, i, 1, vista, entra)
        camina = TR.suave(min(1.0, max(0.0, (self.t - 0.6) / 3.0)))
        entra = min(1.0, max(0.0, (self.t - 3.7) / 0.8))
        cierra = min(1.0, max(0.0, (self.t - 4.6) / 0.6))
        x = 40 + (puerta.centerx - 40) * camina
        if entra < 1:
            vista = "espalda" if camina >= 1 else ("izquierda" if k else "derecha")
            cuadro = int(self.t * 9) % 4 if 0 < camina < 1 else 0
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
        tendidos = [("chais", sp.chais, sp.chais_sueno, 140)]
        if self.coop:
            tendidos.append(("crackpi", sp.crackpi, sp.crackpi_sueno, 285))
        cabeza = (120, h - 140)
        up = TR.suave(k / 0.55) if k else 0.0
        for i, (nombre, hoja, sueno, cx) in enumerate(tendidos):    # se desploman mientras el Tigre pasa
            (hx, hy), cayo = self._desploma(s, sp.derrumbe(nombre), hoja["frente"][0], 118, cx, h - 16,
                                            0.4 + i * 0.35, 1, up)
            if not cayo:
                continue
            for j in range(3):
                a = self.t * 4 + j * math.tau / 3 + i
                cx_, cy_ = hx + math.cos(a) * 22, hy - 20 + math.sin(a) * 6
                pts = [(cx_ + math.cos(q * math.pi / 5 - math.pi / 2) * (7 if q % 2 == 0 else 3),
                        cy_ + math.sin(q * math.pi / 5 - math.pi / 2) * (7 if q % 2 == 0 else 3)) for q in range(10)]
                pygame.draw.polygon(s, S.AMARILLO, pts)
                pygame.draw.polygon(s, (90, 60, 10), pts, 1)
            if i == 0:
                cabeza = (hx, hy)
        return cabeza

    DERRUMBE = (0.0, 0.4, 0.6, 0.9, 1.2, 1.45)                    # se encorva, agacha, rodillas, manos, frente, al piso

    def _desploma(self, s, hoja, de_pie, alto, x, suelo, t0, lado=1, up=0.0):
        """Se derrumba de perfil (lado 1: mira a la izquierda) hasta quedar boca abajo; al rebobinar se
        levanta al revés. hoja: sp.derrumbe(nombre). Devuelve (cabeza, ya en el suelo)."""
        u = self.t - t0
        cuadros = hoja["izquierda" if lado > 0 else "derecha"]
        if up > 0:
            i = 5 - int(up * 6.5)
        elif u < 0:
            i = -1
        else:
            i = max(k for k, t in enumerate(self.DERRUMBE) if u >= t)
        e = alto / 57
        if i < 0:
            img = a_alto(de_pie, alto)
            s.blit(img, img.get_rect(midbottom=(int(x), int(suelo))))
            return (x, suelo - alto), False
        img = cuadros[i]
        img = pygame.transform.scale(img, (int(80 * e), int(62 * e)))
        ox = 30 if lado > 0 else 50
        bote = 0.0
        if up <= 0 and i == 0:
            x += math.sin(u * 18) * 2 * (1 - u / 0.4)
        if up <= 0 and i == 2 and u < 0.75:
            bote = math.sin((u - 0.6) / 0.15 * math.pi) * 4
        r = img.get_rect(topleft=(int(x - ox * e), int(suelo - 55.5 * e - bote)))
        ancho = alto * (0.42 + 0.12 * i)                            # la sombra lo pega al piso
        sombra = pygame.Surface((int(ancho), max(6, int(alto * 0.09))), pygame.SRCALPHA)
        pygame.draw.ellipse(sombra, (20, 16, 24, 90), sombra.get_rect())
        s.blit(sombra, sombra.get_rect(center=(int(x + lado * 3 * e), int(suelo))))
        s.blit(img, r)
        u5 = self.DERRUMBE[5]
        if up <= 0 and u5 <= u < u5 + 0.6:                         # polvo al quedar tendido
            k = (u - u5) / 0.6
            for j in range(6):
                dx = (j - 2.5) * alto * 0.14 * (0.6 + k) - lado * alto * 0.15
                pygame.draw.circle(s, (206, 196, 176), (int(x + dx), int(suelo - 4 - k * 12)), max(1, int(8 * (1 - k))))
        cabeza = (x - lado * 19 * e, suelo - 12 * e) if i == 5 else (x - lado * 10 * e, suelo - 40 * e)
        return cabeza, up <= 0 and i == 5

    def _escena_desmayo(self, s, f, sp):
        """Chais se desmayó: estrellitas, planchas regadas y Manchas defendiéndolo."""
        w, h = s.get_size()
        self._cielo_derrota(s, h - 250)
        self._campus_fondo(s, h - 250)
        pygame.draw.rect(s, (214, 194, 152), (0, h - 170, w, 170))
        for i in range(30):
            pygame.draw.circle(s, (196, 176, 136), ((i * 97) % w, h - 160 + (i * 53) % 150), 2)
        pygame.draw.rect(s, (96, 100, 112), (0, h - 250, w, 80))
        pygame.draw.rect(s, (150, 146, 150), (0, h - 172, w, 4))
        for x in range(10, w, 70):
            pygame.draw.rect(s, (240, 240, 230), (x, h - 212, 34, 5))
        self._oscurece(s)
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
        if not k and self.t > 1.35:                                # las planchas se regaron al caer
            for img, c in regadas:
                s.blit(img, img.get_rect(center=c))
        cayo = True
        if self.coop:
            (hx, hy), cayo2 = self._desploma(s, sp.derrumbe("crackpi"), sp.crackpi["frente"][0], 132,
                                             cuerpo.centerx + 55, suelo_c - 52, 0.6, -1, up)
            cabezas = [(hx, hy + 32)] if cayo2 or k else []
        else:
            cabezas = []
        hoja = sp.chais_planchas if listas == 6 else sp.chais
        (hx, hy), cayo = self._desploma(s, sp.derrumbe("chais"), hoja["frente"][0], 150, cuerpo.centerx, suelo_c,
                                        0.3, 1, up)
        cabeza = (hx, hy + 32)
        if k:
            for img, c in regadas:
                s.blit(img, img.get_rect(center=c))
        escala = max(0.0, 1 - k / 0.3) if (cayo or k) else 0.0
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
        px = cuerpo.right + (125 if self.coop else 60)
        s.blit(perro, perro.get_rect(midbottom=(px, h - 58)))
        if not k and int(self.t * 1.5) % 2 == 0:
            ui.bubble(s, f, "¡GUAU! ¡GUAU!", px, h - 118, "normal", 13)
        for i, (hoja, x, suelo) in enumerate(((sp.monster, w - 70, h - 150), (sp.nota_voz, w - 150, h - 190),
                                               (sp.captura, 300 if self.coop else 64, h - 212 if self.coop else h - 176))):
            lado = (1, 1, -1)[i]
            x, entra = self._llega(x, x + lado * 260, i)
            x, vista = self._retirada(x, lado)
            modo, arriba = self._burla(s, f, hoja, x, suelo, 96, i, -lado, vista, entra)
            if not k and not entra and int(self.t / 1.4) % 3 == i:
                ui.bubble(s, f, ("¡MAGO!", "¡Fonero!", "¡Ciclero!")[i], x, arriba - 4, "monstruo", 13)
        return cabeza

    def _escena_hora(self, s, f, sp):
        """Dieron las 3:00 pm: Chais llega corriendo justo cuando cierran la puerta."""
        w, h = s.get_size()
        self._cielo_derrota(s, h - 70)
        fachada = pygame.Rect(170, 50, w - 200, h - 120)
        self._fachada(s, fachada, puerta=False)
        reloj = (fachada.centerx, fachada.y + 84)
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
        CAE = 3.6                                                   # tras el «¡Nooo!» se desploma frente a la puerta
        up = max(1e-3, TR.suave(k / 0.55)) if k and self.salida["real"] > CAE + 1.45 else 0.0
        if self.coop:
            if llega < 1:
                atras = a_alto(caminando(sp.crackpi["derecha"], self.t * 1.6 + 0.3), 124)
                s.blit(atras, atras.get_rect(midbottom=(x - 110, h - 36)))
            else:
                self._desploma(s, sp.derrumbe("crackpi"), sp.crackpi["derecha"][0], 124, x - 110, h - 36, CAE + 0.3,
                               -1, up)
        if llega < 1:
            img = a_alto(caminando(hoja["derecha"], self.t * 1.6), 130)
            s.blit(img, img.get_rect(midbottom=(x, h - 30)))
            cayo = False
        else:
            _, cayo = self._desploma(s, sp.derrumbe("chais"), hoja["derecha"][0], 130, x, h - 30, CAE, -1, up)
        for i, n in enumerate(fuentes):
            ic = a_alto(sp.sources[n], 26)
            fx = x - 13 * (len(fuentes) - 1) + i * 26
            if cayo or self.t > CAE + 0.8:                          # las fuentes se le caen al piso
                c = min(1.0, (self.t - CAE - 0.8) / 0.4)
                fy = h - 166 + (136 - 10 * i) * c * c
                fx += (44 + i * 26) * c
            else:
                fy = h - 166 + math.sin(self.t * 6 + i) * 3
            s.blit(ic, ic.get_rect(midbottom=(fx, fy)))
        if llega >= 1 and not k and self.t < CAE + 0.6:
            ui.bubble(s, f, "¡Nooo! ¡Tengo las fuentes!" if fuentes else "¡Nooo!", x - 40, h - 200, "normal", 13)
        return x, h - 100

    def draw(self, surf):
        f, sp = self.fonts, self.app.sprites
        if self.win:
            self._atardecer(surf, sp)
            paper = pygame.Rect(0, 0, 460, 360)
            paper.center = (S.WIDTH // 2 - 190, 270)
            golpe = self.t - SELLO
            if 0 < golpe < 0.15 and not self.salida:
                paper.move_ip(0, int(5 * math.sin(golpe / 0.15 * math.pi)))
            pygame.draw.rect(surf, (30, 20, 30), paper.move(8, 10))
            pygame.draw.rect(surf, (255, 255, 250), paper)
            pygame.draw.rect(surf, (60, 60, 60), paper, 2)
            ui.text(surf, f, "UNIVERSIDAD NACIONAL DE INGENIERÍA", (paper.centerx, paper.y + 26), 16, S.GUINDA, True,
                    "center", shadow=False)
            ui.text(surf, f, "EXAMEN FINAL", (paper.centerx, paper.y + 62), 30, (40, 40, 40), True, "center", shadow=False)
            ui.text(surf, f, "Alumnos: Chais y Crackpi" if self.coop else "Alumno: Chais", (paper.x + 30, paper.y + 100), 20,
                    (60, 60, 70), shadow=False)
            for i in range(5):
                y = paper.y + 150 + i * 30
                pygame.draw.line(surf, (190, 190, 200), (paper.x + 30, y), (paper.right - 30, y))
                k = min(1.0, max(0.0, (self.t - 0.1 - i * 0.14) / 0.14))       # las respuestas se escriben solas
                if k:
                    largo = (300, 360, 240, 330, 200)[i] * k
                    pts = [(paper.x + 34 + j * 6, y - 8 + math.sin(j * 1.3 + i) * 4) for j in range(int(largo / 6))]
                    if len(pts) > 1:
                        pygame.draw.lines(surf, (40, 60, 150), False, pts, 2)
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
            for dx in ((0, 112) if self.coop else (0,)):
                pygame.draw.ellipse(surf, (70, 36, 34), (x + dx + 6, 296, 96, 16))
            if self.coop:
                otro = a_alto(sp.crackpi_celebra[(0, 2, 0, 1)[int(self.t * 6) % 4]], 150)
                surf.blit(otro, otro.get_rect(midbottom=(x + 112 + 54, 305 - abs(math.sin(self.t * 5 + 1)) * 8)))
            img = a_alto(sp.chais_celebra[fiesta], 155)
            surf.blit(img, img.get_rect(midbottom=(x + 52, 305 - abs(math.sin(self.t * 5)) * 8)))
            self._foco = (x + img.get_width() // 2 + (56 if self.coop else 0), 190)
            dog = a_alto(caminando(sp.manchas["izquierda"], self.t), 44)
            surf.blit(dog, (x + (210 if self.coop else 100), 255))
            self._burra(surf, f)
            x0 = S.WIDTH // 2 + 70
            self._titulo_gana(surf, f, title, (x0 + 230, 66), 48 if len(title) < 20 else 32, color)
            lineas = ui.wrap(self.motivo, f.get(18), 480)
            caja = pygame.Rect(x0 - 18, 318, 520, 26 + len(lineas) * 24 + 4 * 27)
            ui.panel(surf, caja, color=(18, 22, 30), alpha=215, border=(255, 214, 110), radius=10)
            y = 328
            for ln in lineas:
                ui.text(surf, f, ln, (x0, y), 18, (250, 244, 230))
                y += 24
            self._estadisticas(surf, f, x0, y + 8, paso=27)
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
