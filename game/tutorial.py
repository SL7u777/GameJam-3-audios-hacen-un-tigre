"""«Cómo se juega»: cartas animadas con poco texto y las teclas de cada uno (de a dos, Chais y Crackpi)."""
import math

import pygame

from . import settings as S
from . import ui
from .guia import imagen, rebote, signo_mini, suave
from .scenes import Scene
from .sprites import SOURCE_COLORS, a_alto

FLECHAS = {"←": math.pi, "→": 0.0, "↑": -math.pi / 2, "↓": math.pi / 2}
TINTA, PAPEL = (34, 22, 30), (250, 246, 236)
ROSA, CELESTE = (255, 150, 170), (130, 200, 255)
CARTA = pygame.Rect(200, 64, 880, 530)
PASO = 940                               # distancia entre cartas en el carrusel


def tecla(surf, f, x, y, txt, h=38):
    """Tecla dibujada (las flechas van como triángulos). Devuelve su ancho."""
    flecha = txt in FLECHAS
    w = h if flecha or len(txt) == 1 else f.get(17, True).size(txt)[0] + 22
    r = pygame.Rect(int(x), int(y), w, h)
    pygame.draw.rect(surf, (20, 14, 24), r.move(0, 5), border_radius=9)
    pygame.draw.rect(surf, PAPEL, r, border_radius=9)
    pygame.draw.rect(surf, (90, 66, 76), r, 2, border_radius=9)
    if flecha:
        a = FLECHAS[txt]
        c = r.center
        pts = [(c[0] + math.cos(a) * 11, c[1] + math.sin(a) * 11), (c[0] + math.cos(a + 2.4) * 9, c[1] + math.sin(a + 2.4) * 9),
               (c[0] + math.cos(a - 2.4) * 9, c[1] + math.sin(a - 2.4) * 9)]
        pygame.draw.polygon(surf, TINTA, pts)
    else:
        ui.text(surf, f, txt, r.center, 17 if len(txt) > 1 else 22, TINTA, True, "center", shadow=False)
    return w


def teclas_ancho(f, teclas, gap=6):
    return sum((38 if t in FLECHAS or len(t) == 1 else f.get(17, True).size(t)[0] + 22) for t in teclas) + gap * (
        len(teclas) - 1)


def fila_teclas(surf, f, x, y, teclas, gap=6):
    for t in teclas:
        x += tecla(surf, f, x, y, t) + gap
    return x


class TutorialScene(Scene):
    """Desde el menú solo informa y vuelve; después de la intro da paso a la partida. TAB: ver solo / de a dos."""

    def __init__(self, app, desde_menu=False):
        super().__init__(app)
        self.desde_menu = desde_menu
        self.coop = getattr(app, "modo", "solo") == "pata"
        self.page, self.pos, self.pt = 0, 0.0, 0.0
        self._armar()

    def _armar(self):
        self.cartas = [
            {"titulo": "DESMIENTE EL RUMOR", "col": S.CHAT, "dibujo": self._desmiente,
             "texto": "Globo verde = cree el rumor. Dale con una plancha y deja de creerlo.",
             "solo": [(["W", "A", "S", "D"], "moverte"), (["ESPACIO"], "lanzar"), (["CLIC"], "apuntar")],
             "dos": [(["W", "A", "S", "D"], "moverte", ["↑", "←", "↓", "→"]), (["ESPACIO"], "lanzar", ["J"])]},
            {"titulo": "JUNTA LAS 3 FUENTES", "col": S.AMARILLO, "dibujo": self._fuentes,
             "texto": "Salen con la hora. Llévalas al Rectorado antes de las 3:00 pm.",
             "solo": [(["E"], "hablar · recoger")], "dos": [(["E"], "hablar · recoger", ["K"])]},
            {"titulo": "QUE NO LLEGUEN AL RECTOR", "col": (255, 110, 100), "dibujo": self._monstruos,
             "texto": "3 creyentes juntos forman un monstruo (audio, captura o nota de voz). Si 3 llegan al rector, "
                      "pierdes.",
             "solo": [(["Q"], "onda de verdad (1 por fuente)")], "dos": [(["Q"], "onda de verdad", ["L"])]},
            {"titulo": "SIGUE TUS OBJETIVOS", "col": CELESTE, "dibujo": self._explora,
             "texto": "Tu lista de objetivos dice a dónde ir y el mapa (M) te lo marca. Quien tiene «!» te pide ayuda.",
             "solo": [(["M"], "mapa"), (["V"], "1.ª / 3.ª persona"), (["P"], "pausa")],
             "dos": [(["M"], "mapa", None), (["P"], "pausa", None)]},
        ]
        if self.coop:
            self.cartas.append({"titulo": "DE A DOS", "col": ROSA, "dibujo": self._juntos,
                                "texto": "Si tu pata cae dormido, párate a su lado. Junto a él, le pasas planchas.",
                                "dos": [(["E"], "pasar planchas", ["K"])]})
        self.page = min(self.page, len(self.cartas) - 1)

    # ------------------------------------------------------------------ entrada
    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN:
            return
        k = ev.key
        if k == pygame.K_ESCAPE:
            self.app.cerrar_hacia(lambda e: self.app.go_title(e))
        elif k == pygame.K_TAB and self.desde_menu:              # al empezar a jugar ya se sabe si es solo o de a dos
            self.coop = not self.coop
            self._armar()
            self.app.audio.play("blip")
        elif k in (pygame.K_LEFT, pygame.K_a):
            if self.page > 0:
                self._ir(self.page - 1)
        elif k in (pygame.K_RIGHT, pygame.K_d, pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            if self.page < len(self.cartas) - 1:
                self._ir(self.page + 1)
            elif k != pygame.K_d and k != pygame.K_RIGHT:
                if self.desde_menu:
                    self.app.cerrar_hacia(lambda e: self.app.go_title(e))
                else:
                    self.app.cerrar_hacia(lambda e: self.app.start_game(e))

    def _ir(self, i):
        self.page, self.pt = i, 0.0
        self.app.audio.play("blip")

    def update(self, dt):
        super().update(dt)
        self.pt += dt
        self.pos += (self.page - self.pos) * min(1.0, dt * 9)

    # ------------------------------------------------------------------ dibujo
    def draw(self, surf):
        f = self.app.fonts_menu
        surf.fill((28, 16, 26))
        for i in range(14):                       # papelitos de fondo que suben despacio
            x = (i * 97 + 40) % S.WIDTH
            y = S.HEIGHT - ((self.t * (14 + i % 5 * 5) + i * 53) % (S.HEIGHT + 60))
            pygame.draw.rect(surf, (48, 30, 42), (x, int(y), 16, 22), border_radius=3)
        sub = "de a dos" if self.coop else "solo"
        ui.text(surf, f, f"CÓMO SE JUEGA · {sub}", (S.WIDTH // 2, 12), 34, S.AMARILLO, True, "midtop")
        entra = suave(self.t / 0.45)
        for i, c in enumerate(self.cartas):
            d = i - self.pos
            if abs(d) > 1.3:
                continue
            capa = self._carta(c, self.pt if i == self.page else 0.0)
            k = 1 - 0.12 * min(1.0, abs(d))
            if k < 1:
                capa = pygame.transform.smoothscale(capa, (int(CARTA.w * k), int(CARTA.h * k)))
            capa.set_alpha(int(255 * entra * (1 - 0.65 * min(1.0, abs(d)))))
            centro = (CARTA.centerx + d * PASO * k, CARTA.centery + 30 * (1 - entra))
            surf.blit(capa, capa.get_rect(center=(int(centro[0]), int(centro[1]))))
        n = len(self.cartas)
        for i in range(n):
            x = S.WIDTH // 2 + (i - (n - 1) / 2) * 30
            sel = max(0.0, 1 - abs(i - self.pos))
            col = tuple(int(a + (b - a) * sel) for a, b in zip((90, 70, 84), self.cartas[i]["col"]))
            pygame.draw.circle(surf, col, (int(x), 616), int(6 + 3 * sel))
        self._pie(surf, f)

    def _pie(self, surf, f):
        ultima = self.page == len(self.cartas) - 1
        fin = "volver al menú" if self.desde_menu else "¡a jugar!"
        partes = [(["←", "→"], "cambiar"), (["ENTER"], fin if ultima else "siguiente")]
        if self.desde_menu:
            partes.append((["TAB"], "ver solo" if self.coop else "ver de a dos"))
        partes.append((["ESC"], "menú"))
        anchos = [teclas_ancho(f, t) + 10 + f.get(19).size(txt)[0] for t, txt in partes]
        x = S.WIDTH // 2 - (sum(anchos) + 34 * (len(partes) - 1)) // 2
        for (ts, txt), w in zip(partes, anchos):
            x2 = fila_teclas(surf, f, x, 642, ts)
            brilla = ultima and txt == fin and int(self.t * 2) % 2 == 0
            ui.text(surf, f, txt, (x2 + 4, 661), 19, S.AMARILLO if brilla else (230, 222, 212), False, "midleft")
            x += w + 34

    def _carta(self, c, u):
        f = self.app.fonts_menu
        capa = pygame.Surface(CARTA.size, pygame.SRCALPHA)
        ui.panel(capa, capa.get_rect(), color=(36, 24, 38), alpha=250, border=c["col"], radius=18)
        ui.text(capa, f, c["titulo"], (CARTA.w // 2, 14), 38, c["col"], True, "midtop")
        a = pygame.Rect(30, 66, CARTA.w - 60, 246)
        escena = capa.subsurface(a)
        escena.fill((44, 34, 52))
        pygame.draw.rect(escena, (70, 58, 62), (0, a.h - 42, a.w, 42))
        pygame.draw.line(escena, (98, 84, 86), (0, a.h - 42), (a.w, a.h - 42), 2)
        c["dibujo"](escena, escena.get_rect(), u)
        pygame.draw.rect(capa, (20, 12, 20), a, 3, border_radius=4)
        y = 326
        for ln in ui.wrap(c["texto"], f.get(22), CARTA.w - 80):
            ui.text(capa, f, ln, (CARTA.w // 2, y), 22, (240, 234, 226), False, "midtop")
            y += 28
        self._teclas(capa, f, c, max(y + 12, 392))
        return capa

    def _teclas(self, surf, f, c, y):
        if not self.coop:
            items = c["solo"]
            anchos = [teclas_ancho(f, t) + 10 + f.get(19).size(txt)[0] for t, txt in items]
            x = CARTA.w // 2 - (sum(anchos) + 30 * (len(items) - 1)) // 2
            for (ts, txt), w in zip(items, anchos):
                x2 = fila_teclas(surf, f, x, y + 30, ts)
                ui.text(surf, f, txt, (x2 + 4, y + 49), 19, (230, 222, 212), False, "midleft")
                x += w + 30
            return
        sp, mid = self.app.sprites, CARTA.w // 2
        compartidas = [r for r in c["dos"] if r[2] is None]
        propias = [r for r in c["dos"] if r[2] is not None]
        if propias:
            for x, pj, col, nombre in ((mid - 150, "chais", ROSA, "Chais"), (mid + 150, "crackpi", CELESTE, "Crackpi")):
                cara = a_alto(sp.cara(pj), 30)
                surf.blit(cara, cara.get_rect(midright=(x - 4, y + 12)))
                ui.text(surf, f, nombre, (x, y + 12), 19, col, True, "midleft")
            y += 34
        for izq, txt, der in propias:
            fila_teclas(surf, f, mid - 90 - teclas_ancho(f, izq), y, izq)
            ui.text(surf, f, txt, (mid, y + 19), 19, (230, 222, 212), False, "center")
            fila_teclas(surf, f, mid + 90, y, der)
            y += 48
        if compartidas:
            anchos = [teclas_ancho(f, t) + 10 + f.get(19).size(txt)[0] for t, txt, _ in compartidas]
            x = mid - (sum(anchos) + 30 * (len(compartidas) - 1)) // 2
            ui.text(surf, f, "Para los dos:", (mid, y + 4), 17, (200, 190, 200), False, "midtop")
            for (ts, txt, _), w in zip(compartidas, anchos):
                x2 = fila_teclas(surf, f, x, y + 30, ts)
                ui.text(surf, f, txt, (x2 + 4, y + 49), 19, (230, 222, 212), False, "midleft")
                x += w + 30

    # ------------------------------------------------------------------ animaciones (una por carta)
    def _pj(self, surf, hoja, vista, x, suelo, alto=96, cuadro=0, z=0):
        img = a_alto(hoja[vista][cuadro], alto)
        surf.blit(img, img.get_rect(midbottom=(int(x), int(suelo - z))))
        return img

    @staticmethod
    def _paso(u):
        return (1, 0, 2, 0)[int(u * 8) % 4]

    def _desmiente(self, s, a, u):
        sp, fn = self.app.sprites, self.app.fonts
        u %= 3.6
        g = a.bottom - 30
        tiran = [(sp.chais_planchas, a.x + 140)] + ([(sp.crackpi, a.x + 250)] if self.coop else [])
        blancos = [a.right - 250] + ([a.right - 100] if self.coop else [])
        for i, ((hoja, x), bx) in enumerate(zip(tiran, blancos)):
            tiro = 0.6 + 0.5 * i
            z = 12 * math.sin(math.pi * (u - tiro) / 0.25) if tiro <= u < tiro + 0.25 else 0
            self._pj(s, hoja, "derecha", x, g, z=z)
            if tiro + 0.05 <= u < tiro + 0.55:
                k = (u - tiro - 0.05) / 0.5
                px = x + 24 + (bx - x - 24) * k
                py = g - 58 - math.sin(math.pi * k) * 50
                pl = pygame.transform.rotate(pygame.transform.scale_by(sp.plancha, 2), -u * 900)
                s.blit(pl, pl.get_rect(center=(int(px), int(py))))
        for i, bx in enumerate(blancos):
            golpe = 0.6 + 0.5 * i + 0.55
            img = a_alto(sp.students[(3, 9)[i]]["izquierda"][0], 92)
            if golpe <= u < golpe + 0.12:
                img = img.copy()
                img.fill((150, 150, 150), special_flags=pygame.BLEND_RGB_ADD)
            dx = 4 * math.sin(u * 60) if golpe <= u < golpe + 0.2 else 0
            s.blit(img, img.get_rect(midbottom=(int(bx + dx), g)))
            if u < golpe:
                ui.bubble(s, fn, "¡Cierran!" if self.coop else "¡Cierran la UNI!", bx, g - 94, "rumor", 15)
            else:
                ui.bubble(s, fn, "¡Era falso!", bx, g - 94, "curado", 15)
                k = (u - golpe) / 0.35
                if k < 1:
                    for j in range(8):
                        an = j * math.tau / 8
                        r0, r1 = 20 + 30 * k, 30 + 40 * k
                        pygame.draw.line(s, (255, 240, 160), (bx + math.cos(an) * r0, g - 50 + math.sin(an) * r0),
                                         (bx + math.cos(an) * r1, g - 50 + math.sin(an) * r1), 3)

    def _fuentes(self, s, a, u):
        sp, f = self.app.sprites, self.app.fonts_menu
        u %= 7.0
        x0, x1, y = a.x + 80, a.right - 80, a.y + 46
        k = min(1.0, u / 4.6)
        pygame.draw.rect(s, (70, 58, 70), (x0, y - 4, x1 - x0, 8), border_radius=4)
        pygame.draw.rect(s, S.AMARILLO, (x0, y - 4, max(2, int((x1 - x0) * k)), 8), border_radius=4)
        pygame.draw.circle(s, (255, 255, 255), (int(x0 + (x1 - x0) * k), y), 6)
        ui.text(s, f, "12:00", (x0, y + 26), 16, (220, 210, 200), False, "midtop")
        ui.text(s, f, "3:00 pm", (x1, y + 26), 16, (255, 150, 130), True, "midtop")
        pygame.draw.line(s, (255, 120, 100), (x1, y - 12), (x1, y + 12), 4)
        g = a.bottom - 30
        meta = a.right - 120
        cx = a.x + 110 + (meta - 70 - a.x - 110) * suave(u / 5.4)
        llevadas = []
        for n, frac, hora in (("SENAMHI", 0.0, "12:00"), ("ENFEN", 1 / 3, "1:00"), ("INDECI", 100 / 180, "1:40")):
            x = x0 + (x1 - x0) * frac
            sale = k >= frac and (u > 0.25 or frac > 0)
            e = rebote((k - frac) * 4.6 / 0.4) if sale else 1.0
            pygame.draw.circle(s, TINTA, (int(x), y), int(19 * e) + 2)
            pygame.draw.circle(s, SOURCE_COLORS[n] if sale else (84, 76, 84), (int(x), y), int(19 * e))
            img = imagen(sp, n, int(26 * e), gris=not sale)
            s.blit(img, img.get_rect(center=(int(x), y)))
            if frac > 0:
                ui.text(s, f, n if sale else hora, (int(x), y + 26), 15, SOURCE_COLORS[n] if sale else (170, 160, 166),
                        True, "midtop")
            if sale:
                t = (k - frac) * 4.6 - 0.45                 # luego baja volando hasta Chais
                if t > 0:
                    llevadas.append((n, x, min(1.0, t / 0.55)))
        casa = imagen(sp, "rectorado", 96)
        llego = u > 5.5
        if llego:
            luz = pygame.Surface((150, 150), pygame.SRCALPHA)
            pygame.draw.circle(luz, (255, 230, 120, int(90 + 50 * math.sin(u * 8))), (75, 75), 70)
            s.blit(luz, luz.get_rect(center=(meta, g - 48)))
        s.blit(casa, casa.get_rect(midbottom=(meta, g + 4)))
        anda = 0 < u < 5.4
        self._pj(s, self.app.sprites.chais, "derecha", cx, g, cuadro=self._paso(u) if anda else 0)
        for j, (n, x, t) in enumerate(llevadas):
            an = u * 3 + j * math.tau / 3
            ox, oy = cx + math.cos(an) * 34, g - 122 + math.sin(an) * 9
            px, py = x + (ox - x) * suave(t), y + (oy - y) * suave(t) - math.sin(math.pi * t) * 30
            img = imagen(sp, n, 24)
            s.blit(img, img.get_rect(center=(int(px), int(py))))
        if llego:
            ui.bubble(s, self.app.fonts, "¡A tiempo!", cx, g - 100, "curado", 15)

    def _monstruos(self, s, a, u):
        sp, f, fn = self.app.sprites, self.app.fonts_menu, self.app.fonts
        u %= 7.4
        g = a.bottom - 30
        puerta = a.right - 90
        lleno = u >= 3.4
        for i in range(3):                             # el medidor del rector
            r = pygame.Rect(a.right - 290 + i * 66, 14, 58, 24)
            rojo = i == 0 and lleno
            pygame.draw.rect(s, (220, 60, 50) if rojo else (66, 54, 60), r, border_radius=6)
            pygame.draw.rect(s, (255, 255, 255), r, 2, border_radius=6)
            ui.text(s, fn, "¡AUDIO!" if rojo else f"{i + 1}/3", r.center, 13, (255, 255, 255), True, "center")
        ui.text(s, f, "Rector", (a.right - 300, 26), 16, (230, 210, 200), False, "midright")
        for i, (hoja, nombre) in enumerate(((sp.monster, "Audio"), (sp.captura, "Captura"),
                                            (sp.nota_voz, "Nota de voz: contagia"))):
            img = a_alto(hoja["frente"][int(u * 4 + i) % 2], 30)
            x = a.x + 14 + i * 112
            s.blit(img, img.get_rect(midleft=(x, 26)))
            ui.text(s, fn, nombre, (x + img.get_width() + 4, 26), 13, (210, 240, 214), True, "midleft")
        casa = imagen(sp, "rectorado", 90)
        if 3.4 <= u < 3.7:
            casa = casa.copy()
            casa.fill((120, 0, 0), special_flags=pygame.BLEND_RGB_ADD)
        s.blit(casa, casa.get_rect(midbottom=(puerta, g + 4)))
        junta = a.x + 300
        if u < 1.3:                                    # tres creyentes se juntan
            for i, (x0, dz) in enumerate(((a.x + 150, 0), (a.x + 300, -26), (a.x + 450, 0))):
                x = x0 + (junta - x0) * suave(u / 1.2)
                img = a_alto(sp.students[(2, 5, 11)[i]]["frente"][self._paso(u)], 84)
                s.blit(img, img.get_rect(midbottom=(int(x), g + dz)))
            ui.bubble(s, fn, "¡Pásalo!", junta, g - 116, "rumor", 15)
        elif u < 1.65:
            k = (u - 1.3) / 0.35
            pygame.draw.circle(s, (120, 230, 150), (junta, g - 40), int(20 + 60 * k), 4)
        if 1.3 <= u < 3.45:                            # el monstruo camina al Rectorado
            k = suave((u - 1.55) / 1.85)
            x = junta + (puerta - 70 - junta) * k
            img = a_alto(sp.monster["derecha"][int(u * 6) % 2], 110)
            s.blit(img, img.get_rect(midbottom=(int(x), g)))
        if u >= 3.8:                                   # otro... pero esta vez Chais suelta la onda de verdad
            self._pj(s, sp.chais, "derecha", a.x + 110, g)
            golpe = 5.0
            x = a.x + 330 + (u - 3.8) * 40
            if u < golpe:
                img = a_alto(sp.monster["derecha"][int(u * 6) % 2], 110)
                s.blit(img, img.get_rect(midbottom=(int(x), g)))
            if 4.4 <= u < 5.3:
                k = (u - 4.4) / 0.9
                pygame.draw.circle(s, (150, 200, 255), (a.x + 110, g - 46), int(30 + 280 * k), max(2, int(8 * (1 - k))))
                if u < 4.9:
                    ui.bubble(s, fn, "¡Q!", a.x + 110, g - 98, "curado", 15)
            if u >= golpe:
                for i in range(3):
                    k = suave((u - golpe) / 0.4)
                    img = a_alto(sp.students[(2, 5, 11)[i]]["frente"][0], 84)
                    s.blit(img, img.get_rect(midbottom=(int(x + (i - 1) * 70 * k), g)))
                ui.bubble(s, fn, "¡Era falso!", x, g - 92, "curado", 15)

    def _explora(self, s, a, u):
        sp, fn = self.app.sprites, self.app.fonts
        u %= 5.5
        g = a.bottom - 30
        meta = a.right - 170
        edy = (a.x + 400, g - 50)
        img = a_alto(sp.bryan["frente"][0], 72)
        s.blit(img, img.get_rect(midbottom=edy))
        signo_mini(s, fn, edy[0], edy[1] - 92 - 5 * abs(math.sin(u * 4)), 12)
        sombra = a_alto(sp.students[17 % len(sp.students)]["frente"][0], 60)
        sombra = sombra.copy()
        sombra.set_alpha(110)
        s.blit(sombra, sombra.get_rect(midbottom=(a.right - 50, g - 70)))
        ui.signo(s, fn, a.right - 50, g - 150 - 4 * abs(math.sin(u * 3)), u, "?", (196, 150, 255), (50, 20, 80), 0.8)
        profe = a_alto(sp.scientist["frente"][0], 92)
        s.blit(profe, profe.get_rect(midbottom=(meta, g)))
        cx = a.x + 100 + (meta - 80 - a.x - 100) * suave(u / 4.2)
        self._pj(s, sp.chais, "derecha", cx, g, cuadro=self._paso(u) if u < 4.2 else 0)

    def _juntos(self, s, a, u):
        sp, fn = self.app.sprites, self.app.fonts
        u %= 5.6
        g = a.bottom - 30
        cr = a.x + 470
        despierto = u >= 2.6
        if despierto:
            self._pj(s, sp.crackpi, "frente", cr, g)
            if u < 3.4:
                ui.bubble(s, fn, "¡Gracias!", cr, g - 100, "curado", 15)
        else:
            img = a_alto(sp.crackpi_sueno[4 + int(u * 2) % 2], 96)
            s.blit(img, img.get_rect(midbottom=(cr, g)))
            for j in range(3):
                k = (u * 0.8 + j / 3) % 1.0
                z = fn.get(14 + j * 3, True).render("z", True, (220, 220, 255))
                z.set_alpha(int(255 * (1 - k)))
                s.blit(z, (cr + 20 + k * 30, g - 90 - k * 50))
        cx = a.x + 140 + (cr - 70 - a.x - 140) * suave(u / 1.2)
        self._pj(s, sp.chais, "derecha", cx, g, cuadro=self._paso(u) if u < 1.2 else 0)
        if 1.2 <= u < 2.6:
            k = (u - 1.2) / 1.4
            r = pygame.Rect(0, 0, 150, 60)
            r.center = (cr - 30, g - 4)
            pygame.draw.ellipse(s, (60, 70, 90), r, 3)
            pygame.draw.arc(s, (170, 255, 190), r, math.pi / 2, math.pi / 2 + k * math.tau, 5)
        if 3.4 <= u < 4.6:
            for j in range(3):
                k = (u - 3.4 - j * 0.15) / 0.5
                if 0 <= k < 1:
                    x = cx + 20 + (cr - cx - 20) * k
                    y = g - 60 - math.sin(math.pi * k) * 50
                    pl = pygame.transform.rotate(pygame.transform.scale_by(sp.plancha, 2), -u * 700)
                    s.blit(pl, pl.get_rect(center=(int(x), int(y))))
        if 4.0 <= u < 5.2:
            img = fn.get(22, True).render("+5", True, (190, 255, 200))
            img.set_alpha(int(255 * min(1.0, (5.2 - u) / 0.4)))
            s.blit(img, img.get_rect(center=(cr + 40, int(g - 110 - (u - 4.0) * 20))))
