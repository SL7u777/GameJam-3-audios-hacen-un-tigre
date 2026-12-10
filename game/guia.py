"""Guía visual del campus: ícono sobre el objetivo (o en el borde si no se ve), la mañana como una línea con
las fuentes, las misiones secundarias en el HUD y sus «!» en el mapa."""
import math

import pygame

from . import settings as S
from . import ui
from .entities import BELIEVER
from .sprites import SOURCE_COLORS

FUENTES = ("ENFEN", "SENAMHI", "INDECI")
PILAR = 8.0                      # segundos del haz de luz donde se acaba de publicar una fuente
TACHA, SALE, FUERA = 0.35, 2.4, 2.9   # misión cumplida: se tacha, se queda un rato y sale
ORO, TINTA = (255, 214, 70), (40, 22, 14)
ALTURA = {"rectorado": 150, "monstruo": 80, "tigre": 120}


def suave(k):
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


def rebote(k):
    """De 0 a 1 pasándose un poco al final: los íconos «saltan» al aparecer."""
    k = max(0.0, min(1.0, k)) - 1
    return 1 + 2.7 * k ** 3 + 1.7 * k ** 2


def escala_sobre(cam, x, y, alto):
    """En primera persona la gente se ve enorme de cerca: lo que va encima crece con ella."""
    if not cam.fp:
        return 1.0
    a, b = cam.project_sprite(x, y, alto), cam.project_sprite(x, y, 0)
    if not a or not b:
        return 1.0
    return max(1.0, min(3.2, (b[1] - a[1]) / 62))


# ------------------------------------------------------------------ íconos
_CACHE = {}


def _encajar(img, tam):
    k = tam / max(img.get_width(), img.get_height())
    return pygame.transform.scale(img, (max(1, round(img.get_width() * k)), max(1, round(img.get_height() * k))))


def _rectorado():
    s = pygame.Surface((26, 24), pygame.SRCALPHA)
    pygame.draw.polygon(s, (120, 20, 36), [(1, 9), (13, 1), (25, 9)])
    pygame.draw.polygon(s, TINTA, [(1, 9), (13, 1), (25, 9)], 1)
    pygame.draw.rect(s, (196, 44, 52), (3, 9, 20, 14))
    for x in (5, 10, 16, 21):
        pygame.draw.rect(s, (246, 238, 226), (x - 1, 11, 2, 10))
    pygame.draw.rect(s, (60, 34, 24), (11, 15, 4, 8))
    pygame.draw.rect(s, TINTA, (3, 9, 20, 14), 1)
    return s


def _estrella():
    s = pygame.Surface((24, 24), pygame.SRCALPHA)
    pts = [(12 + math.cos(-math.pi / 2 + i * math.pi / 5) * (11 if i % 2 == 0 else 5),
            12 + math.sin(-math.pi / 2 + i * math.pi / 5) * (11 if i % 2 == 0 else 5)) for i in range(10)]
    pygame.draw.polygon(s, ORO, pts)
    pygame.draw.polygon(s, TINTA, pts, 2)
    return s


def imagen(sprites, clave, tam, gris=False):
    """Ícono de un objetivo: fuente, Rectorado, planchas, monstruo, Tigre (o una estrella)."""
    k = (clave, tam, gris)
    if k in _CACHE:
        return _CACHE[k]
    if clave in FUENTES:
        base = sprites.sources[clave]
    elif clave == "danna":
        base = sprites.tesista["frente"][0]
        base = base.subsurface((0, 0, base.get_width(), int(base.get_height() * 0.46)))
    elif clave in ("edy", "darcy"):
        base = sprites.cara(clave)
    elif clave == "planchas":
        base = sprites.plancha_pack
    elif clave == "monstruo":
        base = sprites.monster["frente"][0]
    elif clave == "tigre":
        base = sprites.tiger["frente"][0]
    elif clave == "rectorado":
        base = _rectorado()
    else:
        base = _estrella()
    img = _encajar(base, tam)
    if gris:
        img = img.copy()
        img.fill((105, 100, 112), special_flags=pygame.BLEND_RGB_MULT)
    _CACHE[k] = img
    return img


def signo_mini(surf, fonts, x, y, r, texto="!", color=ORO, tinta=TINTA):
    pygame.draw.circle(surf, tinta, (int(x), int(y)), r + 2)
    pygame.draw.circle(surf, color, (int(x), int(y)), r)
    ui.text(surf, fonts, texto, (int(x), int(y) + 1), max(9, int(r * 1.7)), tinta, True, "center", shadow=False)


def insignia(surf, fonts, x, y, img, t, escala=1.0, alfa=1.0, ang=None, dist=None, color=ORO):
    """Círculo con el ícono: con `ang` apunta hacia allá (borde de pantalla); sin él, es un pin hacia abajo."""
    r = int(19 * escala)
    lado = 2 * r + 70
    capa = pygame.Surface((lado, lado), pygame.SRCALPHA)
    c = lado // 2
    pulso = 0.5 + 0.5 * math.sin(t * 5)
    pygame.draw.circle(capa, (*color, int(50 + 50 * pulso)), (c, c), r + 5 + int(3 * pulso))
    if ang is None:
        punta = [(c - 7 * escala, c + r - 3), (c + 7 * escala, c + r - 3), (c, c + r + 11 * escala)]
    else:
        ca, sa = math.cos(ang), math.sin(ang)
        punta = [(c + ca * (r + 13 * escala), c + sa * (r + 13 * escala)),
                 (c + math.cos(ang + 0.55) * (r - 1), c + math.sin(ang + 0.55) * (r - 1)),
                 (c + math.cos(ang - 0.55) * (r - 1), c + math.sin(ang - 0.55) * (r - 1))]
    pygame.draw.polygon(capa, TINTA, punta)
    pygame.draw.polygon(capa, color, [(px + (c - px) * 0.25, py + (c - py) * 0.25) for px, py in punta])
    pygame.draw.circle(capa, TINTA, (c, c), r + 2)
    pygame.draw.circle(capa, (34, 22, 30), (c, c), r)
    pygame.draw.circle(capa, color, (c, c), r, max(2, int(3 * escala)))
    capa.blit(img, img.get_rect(center=(c, c)))
    if alfa < 1:
        capa.set_alpha(int(255 * alfa))
    surf.blit(capa, (int(x) - c, int(y) - c))
    if dist is not None and alfa > 0.3:
        dy = r + 12 if ang is None or math.sin(ang) < 0.5 else -r - 12
        ui.text(surf, fonts, f"{dist} m", (int(x), int(y + dy * (1.9 if ang is None else 1))), 13, (255, 244, 210),
                True, "center")


class Guia:
    def __init__(self, play):
        self.play = play
        self.t, self.dt = 0.0, 0.0
        self.filas, self.lista_vis, self.lista_t = {}, 0.0, 0.0
        self.marca = {}                 # id(jugador) -> marcador del objetivo
        self.pilar, self.publicadas, self.tenidas = {}, set(), {}
        self.empezo = False
        self._caras = {}
        self.metido, self.meter_t = 0, [9.0, 9.0, 9.0]       # cuándo se llenó cada casilla del rector

    # ------------------------------------------------------------------ estado
    def misiones(self):
        play = self.play
        m = play.misiones
        hecho_secreto = play.secreto.ayudo
        return [
            {"clave": "edy", "texto": "Gánale los penales a Edy", "lugar": "Cancha",
             "hecho": m.bryan_estado == "ayuda", "pos": (m.bryan.x, m.bryan.y)},
            {"clave": "danna", "texto": "Ayuda a Danna con su encuesta", "lugar": "Copias",
             "hecho": m.tesista_estado in ("camina", "listo"), "pos": (m.tesista.x, m.tesista.y)},
            {"clave": "darcy", "texto": "Gánale el trilero a Darcy", "lugar": "FIIS",
             "hecho": m.darcy_estado == "informa", "pos": (m.darcy.x, m.darcy.y)},
            {"clave": "secreto", "texto": "Grupo de Rydel" if hecho_secreto else "???", "lugar": "",
             "hecho": hecho_secreto, "pos": None},
        ]

    def pendientes(self):
        """Dónde poner el «!» en el mapa: misiones que faltan (el grupo secreto nunca)."""
        return [m for m in self.misiones() if not m["hecho"] and m["pos"]]

    def _mostrar_lista(self):
        play = self.play
        return not play.dentro and not play.final.activa and not play.ending

    def update(self, dt):
        play = self.play
        self.t += dt
        self.dt = dt
        if not play.GUIA:
            return
        tienen = lambda n: any(n in q.sources for q in play.jugadores)
        for n in FUENTES:
            if play.unlocked(n) and n not in self.publicadas:
                self.publicadas.add(n)
                if not tienen(n):
                    self.pilar[n] = PILAR
            if tienen(n):
                self.pilar.pop(n, None)
                self.tenidas[n] = self.tenidas.get(n, 0.0) + dt
        for n in list(self.pilar):
            if not play.dentro:
                self.pilar[n] -= dt
            if self.pilar[n] <= 0:
                del self.pilar[n]
        for i in range(3):
            self.meter_t[i] += dt
        for i in range(self.metido, min(3, play.meter)):
            self.meter_t[i] = 0.0
        self.metido = min(3, play.meter)
        vis = self._mostrar_lista()
        if vis and self.lista_vis < 0.05:
            self.lista_t = 0.0
        self.lista_t += dt
        self.lista_vis += ((1.0 if vis else 0.0) - self.lista_vis) * min(1.0, dt * 7)
        for m in self.misiones():
            f = self.filas.setdefault(m["clave"], {"y": None, "hecho": None})
            if m["hecho"] and f["hecho"] is None:
                f["hecho"] = FUERA if not self.empezo else 0.0     # lo que ya venía hecho no se anima
            elif f["hecho"] is not None and f["hecho"] < FUERA and self.lista_vis > 0.6:
                f["hecho"] += dt
        self.empezo = True

    # ------------------------------------------------------------------ HUD: misiones secundarias
    def _cara(self, clave, tam):
        k = (clave, tam)
        if k not in self._caras:
            sp = self.play.sprites
            if clave == "danna":
                img = sp.tesista["frente"][0]
                img = img.subsurface((0, 0, img.get_width(), int(img.get_height() * 0.46)))
            else:
                img = sp.cara(clave)
            self._caras[k] = _encajar(img, tam)
        return self._caras[k]

    def draw_lista(self, surf, x, y, ancho, alto=30, letra=15, lugares=True):
        """Misiones secundarias en el HUD. Devuelve hasta dónde llega (para poner debajo los avisos)."""
        if self.lista_vis < 0.02:
            return y
        f = self.play.fonts
        todas = self.misiones()
        filas = [m for m in todas if (self.filas.get(m["clave"]) or {}).get("hecho") is None
                 or self.filas[m["clave"]]["hecho"] < FUERA]
        if not filas:
            return y
        entra = suave(self.lista_vis)
        dx = -int((1 - entra) * (ancho + 30))
        hechas = sum(1 for m in todas if m["hecho"])
        cab = pygame.Rect(x + dx, y, ancho, 20)
        ui.panel(surf, cab, alpha=int(170 * entra), border=None, radius=6)
        signo_mini(surf, f, cab.x + 11, cab.centery, 6)
        ui.text(surf, f, "Misiones secundarias", (cab.x + 22, cab.centery), 13, (255, 222, 150), True, "midleft")
        ui.text(surf, f, f"{hechas}/{len(todas)}", (cab.right - 8, cab.centery), 13, (210, 200, 190), True, "midright")
        y0, fondo = y + 24, y + 24
        for i, m in enumerate(filas):
            fr = self.filas[m["clave"]]
            meta = y0 + i * (alto + 4)
            fr["y"] = meta if fr["y"] is None else fr["y"] + (meta - fr["y"]) * min(1.0, self.dt * 10)
            k = suave((self.lista_t - 0.08 * i) / 0.35)            # entran de a una
            self._fila(surf, m, fr, x + dx - int((1 - k) * (ancho + 30)), int(fr["y"]), ancho, alto, letra, lugares)
            fondo = max(fondo, fr["y"] + alto)
        return int(fondo)

    def _fila(self, surf, m, fr, x, y, ancho, alto, letra, lugares):
        f = self.play.fonts
        t = fr["hecho"]
        hecho = t is not None
        alfa, sale = 1.0, 0
        if hecho and t > SALE:
            k = suave((t - SALE) / (FUERA - SALE))
            sale, alfa = int(k * (ancho + 30)), 1 - k
        caja = pygame.Rect(0, 0, ancho, alto)
        capa = pygame.Surface(caja.size, pygame.SRCALPHA)
        secreto = m["clave"] == "secreto"
        borde = (110, 220, 140) if hecho else ((150, 110, 210) if secreto else (120, 70, 80))
        ui.panel(capa, caja, color=(22, 58, 36) if hecho else (30, 18, 26), alpha=200, border=borde, radius=8)
        if hecho and t < 0.4:                                     # destello al cumplirla
            luz = pygame.Surface(caja.size, pygame.SRCALPHA)
            luz.fill((200, 255, 210, int(150 * (1 - t / 0.4))))
            capa.blit(luz, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
        cara = pygame.Rect(4, 2, alto - 4, alto - 4)
        if secreto and not hecho:
            pygame.draw.circle(capa, (150, 110, 210), cara.center, cara.w // 2)
            ui.text(capa, f, "?", cara.center, letra + 2, (40, 20, 70), True, "center", shadow=False)
        elif secreto:
            pygame.draw.circle(capa, (60, 170, 100), cara.center, cara.w // 2)
            ui.text(capa, f, "?", cara.center, letra + 2, (220, 255, 230), True, "center", shadow=False)
        else:
            pygame.draw.rect(capa, (58, 40, 52), cara, border_radius=6)
            img = self._cara(m["clave"], cara.h - 2)
            capa.blit(img, img.get_rect(midbottom=(cara.centerx, cara.bottom)))
            if not hecho:
                signo_mini(capa, f, cara.right - 1, cara.top + 5, 5)
        tx = cara.right + 8
        col = (190, 255, 205) if hecho else ((200, 180, 230) if secreto else (255, 248, 236))
        ui.text(capa, f, m["texto"], (tx, alto // 2), letra, col, True, "midleft")
        if hecho:
            ancho_txt = f.get(letra, True).size(m["texto"])[0]
            k = suave((t - TACHA * 0.5) / TACHA)
            if k > 0:
                pygame.draw.line(capa, (120, 230, 150), (tx - 2, alto // 2 + 1), (tx - 2 + (ancho_txt + 4) * k,
                                                                                    alto // 2 + 1), 2)
            e = rebote(t / 0.3)
            cx, cy, r = ancho - 16, alto // 2, max(1, int(9 * e))
            pygame.draw.circle(capa, (60, 190, 100), (cx, cy), r)
            if e > 0.6:
                pygame.draw.lines(capa, (255, 255, 255), False, [(cx - 5 * e, cy), (cx - 1.5 * e, cy + 4 * e),
                                                                 (cx + 5 * e, cy - 4 * e)], 3)
        elif m["lugar"] and lugares:
            ui.text(capa, f, m["lugar"], (ancho - 8, alto // 2), 12, (196, 184, 176), False, "midright")
        if alfa < 1:
            capa.set_alpha(int(255 * alfa))
        surf.blit(capa, (x - sale, y))

    def draw_sub(self, surf, cx, cy, sub, letra=14, anchor="center"):
        """Línea de ayuda bajo el objetivo: «Mientras sale INDECI: gánale los penales a Edy» con su carita."""
        f = self.play.fonts
        texto, clave = sub
        img = imagen(self.play.sprites, clave, letra + 7)
        w = img.get_width() + 6 + f.get(letra, True).size(texto)[0]
        x = cx - w // 2 if anchor == "center" else cx
        surf.blit(img, img.get_rect(midleft=(x, cy)))
        if clave not in FUENTES:
            signo_mini(surf, f, x + img.get_width() - 2, cy - img.get_height() // 2 + 2, 5)
        ui.text(surf, f, texto, (x + img.get_width() + 6, cy), letra, (255, 214, 120), True, "midleft")

    CORTO = {"edy": "penales con Edy", "danna": "encuesta de Danna", "darcy": "trilero con Darcy"}

    def _partes_txt(self, partes):
        for q, m in partes:
            d = int(math.dist(m["pos"], (q.x, q.y)) / 10)
            col = (255, 150, 170) if q is self.play.jugadores[0] else (130, 200, 255)
            yield q.nombre.title(), col, m, f"{self.CORTO.get(m['clave'], m['texto'])} · {d} m"

    def ancho_reparto(self, partes, letra=13):
        f = self.play.fonts.get(letra, True)
        return sum(f.size(n + ": ")[0] + letra + 10 + f.size(t)[0] for n, _, _, t in self._partes_txt(partes)) + 28

    def draw_reparto(self, surf, cx, cy, partes, letra=13):
        """Una misión para cada uno: nombre del jugador en su color, carita de quien pide ayuda y distancia."""
        f = self.play.fonts
        x = cx - self.ancho_reparto(partes, letra) // 2
        for i, (nombre, col, m, texto) in enumerate(self._partes_txt(partes)):
            if i:
                pygame.draw.circle(surf, (150, 130, 140), (int(x + 8), int(cy)), 2)
                x += 18
            r = ui.text(surf, f, nombre + ":", (x, cy), letra, col, True, "midleft")
            x = r.right + 5
            img = imagen(self.play.sprites, m["clave"], letra + 7)
            surf.blit(img, img.get_rect(midleft=(x, cy)))
            signo_mini(surf, f, x + img.get_width() - 2, cy - img.get_height() // 2 + 2, 5)
            x += img.get_width() + 5
            x = ui.text(surf, f, texto, (x, cy), letra, (255, 214, 120), True, "midleft").right + 4

    # ------------------------------------------------------------------ HUD: el rector
    def draw_rector(self, surf, caja, compacto=False):
        """El Rectorado y 3 casillas: cada monstruo que le cuenta el rumor al rector llena una. Al lado,
        cuántos creen el rumor (globo verde) y cuántos monstruos andan sueltos."""
        play, f = self.play, self.play.fonts
        if not compacto:
            peligro = play.meter > 0 and int(self.t * 3) % 2 == 0
            ui.panel(surf, caja, border=(220, 70, 60) if peligro else S.GUINDA)
        x, cy = caja.x + (4 if compacto else 10), caja.centery
        casa = imagen(play.sprites, "rectorado", 26 if compacto else 38)
        surf.blit(casa, casa.get_rect(midleft=(x, cy - (0 if compacto else 4))))
        if not compacto:
            ui.text(surf, f, "Rector", (x + casa.get_width() // 2, caja.bottom - 2), 11, (230, 200, 190), True,
                    "midbottom")
        x += casa.get_width() + 8
        lado = 30 if compacto else 44
        for i in range(S.RECTOR_METER_MAX):
            r = pygame.Rect(x + i * (lado + 6), cy - lado // 2, lado, lado)
            lleno = i < play.meter
            t = self.meter_t[i]
            if lleno and t < 0.5:                         # la casilla salta al llenarse
                e = 1 + 0.18 * math.sin(math.pi * min(1.0, t / 0.5))
                r = r.inflate(int(lado * (e - 1)), int(lado * (e - 1)))
            pygame.draw.rect(surf, (200, 52, 44) if lleno else (54, 42, 50), r, border_radius=8)
            pygame.draw.rect(surf, (255, 255, 255) if lleno else (110, 92, 100), r, 2, border_radius=8)
            img = imagen(play.sprites, "monstruo", int(r.h * 0.78), gris=not lleno)
            if not lleno:
                img = img.copy()
                img.set_alpha(90)
            surf.blit(img, img.get_rect(center=r.center))
            if not lleno and not compacto:
                ui.text(surf, f, str(i + 1), (r.right - 4, r.bottom - 2), 11, (150, 136, 144), True, "bottomright")
        if compacto:
            return
        x += 3 * (lado + 6) + 8
        pygame.draw.line(surf, (90, 70, 80), (x, caja.y + 10), (x, caja.bottom - 10), 2)
        x += 12
        creen = sum(1 for s in play.students if s.state == BELIEVER)
        globo = pygame.Rect(x, cy - 24, 24, 17)               # globo verde = creen el rumor
        pygame.draw.rect(surf, S.CHAT, globo, border_radius=6)
        pygame.draw.polygon(surf, S.CHAT, [(globo.x + 5, globo.bottom - 1), (globo.x + 11, globo.bottom - 1),
                                          (globo.x + 4, globo.bottom + 5)])
        for k in range(3):
            pygame.draw.circle(surf, (10, 60, 30), (globo.x + 6 + k * 6, globo.centery), 2)
        ui.text(surf, f, str(creen), (x + 32, globo.centery), 18, S.CHAT, True, "midleft")
        img = imagen(play.sprites, "monstruo", 24)
        surf.blit(img, img.get_rect(center=(x + 12, cy + 14)))
        n = len(play.monsters)
        ui.text(surf, f, str(n), (x + 32, cy + 14), 18, (255, 120, 110) if n else (200, 190, 196), True, "midleft")

    # ------------------------------------------------------------------ HUD: la mañana como una línea
    def draw_linea(self, surf, x0, x1, y, tam=24, etiquetas=True):
        """12:00 → 3:00 pm con cada fuente en la hora en que se publica (gris si falta, con ✔ si la tienes)."""
        play, f = self.play, self.play.fonts
        frac = min(1.0, play.time / S.PLAY_SECONDS)
        pygame.draw.rect(surf, (64, 52, 60), (x0, y - 3, x1 - x0, 6), border_radius=3)
        fin = x0 + (x1 - x0) * frac
        col = S.AMARILLO if frac < 0.83 else (255, 110, 90)
        if fin - x0 > 2:
            pygame.draw.rect(surf, col, (x0, y - 3, fin - x0, 6), border_radius=3)
        pygame.draw.circle(surf, TINTA, (int(fin), y), 5)
        pygame.draw.circle(surf, (255, 255, 255), (int(fin), y), 3)
        pygame.draw.line(surf, (255, 120, 100), (x1, y - 7), (x1, y + 7), 3)
        if etiquetas:
            ui.text(surf, f, "3:00", (x1, y + 9), 11, (255, 170, 150), True, "midtop")
        p = play.player
        for n in FUENTES:
            x = x0 + (x1 - x0) * play.unlock_time(n) / S.PLAY_SECONDS
            tiene, libre = n in p.sources, play.unlocked(n)
            esc = 1.0
            if tiene:
                esc = 1 + 0.4 * math.sin(math.pi * min(1.0, self.tenidas.get(n, 9.0) / 0.45))
            elif libre:
                esc = 1 + 0.12 * math.sin(self.t * 6)
                pygame.draw.circle(surf, SOURCE_COLORS[n], (int(x), y), int(tam * 0.62 + 2 * math.sin(self.t * 6)), 2)
            disco = SOURCE_COLORS[n] if libre else (84, 76, 84)
            pygame.draw.circle(surf, TINTA, (int(x), y), int(tam * 0.58) + 2)
            pygame.draw.circle(surf, disco, (int(x), y), int(tam * 0.58))
            img = imagen(play.sprites, n, max(6, int(tam * 0.8 * esc)), gris=not libre)
            surf.blit(img, img.get_rect(center=(int(x), y)))
            if tiene:
                cx, cy = int(x + tam * 0.42), int(y + tam * 0.3)
                pygame.draw.circle(surf, TINTA, (cx, cy), 7)
                pygame.draw.circle(surf, (70, 200, 110), (cx, cy), 6)
                pygame.draw.lines(surf, (255, 255, 255), False, [(cx - 3, cy), (cx - 1, cy + 2), (cx + 3, cy - 2)], 2)
            if etiquetas:
                txt = n if libre else play.unlock_clock(n).replace(" pm", "")
                c = (255, 255, 255) if tiene else SOURCE_COLORS[n] if libre else (160, 150, 156)
                ui.text(surf, f, txt, (int(x), y + tam // 2 + 1), 10, c, True, "midtop")

    # ------------------------------------------------------------------ mundo: objetivo y fuentes
    def draw_objetivo(self, surf, cam, caja, evitar=()):
        """Ícono flotando sobre el objetivo si se ve; si no, una insignia en el borde que apunta hacia él."""
        play, p = self.play, self.play.player
        if play.ending:
            return
        texto, (tx, ty) = play.objective()
        icono = getattr(play, "obj_icono", None)
        d = math.hypot(tx - p.x, ty - p.y)
        clave = ("".join(c for c in texto if not c.isdigit()), icono)
        st = self.marca.setdefault(id(p), {"clave": clave, "t": 0.0, "pos": None, "ang": None, "a": 0.0})
        if st["clave"] != clave:
            st["clave"], st["t"] = clave, 0.0
        st["t"] += self.dt
        x0, y0, x1, y1 = caja
        bob = 5 * math.sin(self.t * 4)
        pr = cam.project_sprite(tx, ty, ALTURA.get(icono, 80))
        se_ve = pr is not None and x0 < pr[0] < x1 and y0 < pr[1] < y1
        propio = icono in (None, "monstruo", "tigre", "edy", "danna", "darcy") or (
            icono == "ENFEN" and play.unlocked("ENFEN"))
        en_pantalla = pr is not None and 0 < pr[0] < cam.w and 0 < pr[1] < cam.h
        mostrar = d > 110 and not (propio and (se_ve or (icono == "ENFEN" and en_pantalla)))
        if se_ve:
            meta, ang = (pr[0], pr[1] + bob), None
        else:
            meta, ang = self._borde(cam, caja, tx, ty, evitar)
            if meta is None or (icono in ("monstruo", "tigre") and not play.coop):
                mostrar = False                       # de esos ya avisan las flechas rojas del borde
        if ang is not None:
            if st["ang"] is None:
                st["ang"] = ang
            dif = (ang - st["ang"] + math.pi) % math.tau - math.pi
            st["ang"] += dif * min(1.0, self.dt * 10)
        else:
            st["ang"] = None
        st["a"] += ((1.0 if mostrar else 0.0) - st["a"]) * min(1.0, self.dt * 8)
        if meta is not None:
            if st["pos"] is None or st["a"] < 0.05:
                st["pos"] = meta
            else:
                k = min(1.0, self.dt * 12)
                st["pos"] = (st["pos"][0] + (meta[0] - st["pos"][0]) * k, st["pos"][1] + (meta[1] - st["pos"][1]) * k)
        if st["a"] < 0.03 or st["pos"] is None:
            return
        gris = icono in FUENTES and not play.unlocked(icono)
        esc = 0.85 + 0.15 * rebote(st["t"] / 0.35) if st["t"] < 0.35 else 1.0
        img = imagen(play.sprites, icono, int(26 * esc), gris)
        insignia(surf, play.fonts, st["pos"][0], st["pos"][1], img, self.t, esc, st["a"],
                 st["ang"] if not se_ve else None, int(d / 10), (190, 186, 196) if gris else ORO)

    def _borde(self, cam, caja, tx, ty, evitar):
        """Punto del borde (dentro de `caja`) en la dirección de (tx, ty), sin caer encima de otro panel."""
        play, p = self.play, self.play.player
        x0, y0, x1, y1 = caja
        if cam.fp:
            dx, dy = play._relativo(tx, ty)
            dy = -dy
            centro = (cam.w / 2, cam.h / 2)
        else:
            dx, dy = tx - p.x, (ty - p.y) * 0.8
            c = cam.project(p.x, p.y, 0)
            if not c:
                return None, None
            centro = (min(max(c[0], x0 + 1), x1 - 1), min(max(c[1], y0 + 1), y1 - 1))
        if not dx and not dy:
            return None, None
        ang = math.atan2(dy, dx)
        ca, sa = math.cos(ang), math.sin(ang)
        tx_ = ((x1 if ca > 0 else x0) - centro[0]) / ca if abs(ca) > 1e-6 else 1e9
        ty_ = ((y1 if sa > 0 else y0) - centro[1]) / sa if abs(sa) > 1e-6 else 1e9
        k = min(tx_, ty_)
        ax, ay = centro[0] + ca * k, centro[1] + sa * k
        for _ in range(4):                                # que no quede encima de otro panel: baja por debajo
            r = next((pygame.Rect(r).inflate(56, 56) for r in evitar if pygame.Rect(r).inflate(56, 56).collidepoint(ax, ay)),
                     None)
            if r is None:
                break
            if abs(ay - y1) < 2:
                ax = r.right if ax > r.centerx or r.left < x0 else r.left
            else:
                ay = min(y1, r.bottom)
        return (ax, ay), ang

    def draw_fuentes(self, surf, cam):
        """Haz de luz donde se acaba de publicar una fuente y el ENFEN brillando sobre el profe."""
        play = self.play
        if play.dentro or play.final.activa:
            return
        pos = play.source_positions()
        for n, quedan in self.pilar.items():
            self._haz(surf, cam, *pos[n], SOURCE_COLORS[n], quedan)
        p = play.player
        if play.unlocked("ENFEN") and "ENFEN" not in p.sources:
            x, y = pos["ENFEN"]
            esc = escala_sobre(cam, x, y, 54)
            pr = cam.project_sprite(x, y, 54 + 34 * esc)
            if pr and cam.on_screen(pr[0], pr[1], 0):
                nace = (PILAR - self.pilar["ENFEN"]) if "ENFEN" in self.pilar else 9.0
                e = esc * rebote(nace / 0.5)
                img = imagen(play.sprites, "ENFEN", int(26 * e))
                d = int(math.hypot(x - p.x, y - p.y) / 10)
                insignia(surf, play.fonts, pr[0], pr[1] - 6 * esc * abs(math.sin(self.t * 4)), img, self.t, e,
                         color=SOURCE_COLORS["ENFEN"], dist=d if d > 11 else None)

    def _haz(self, surf, cam, x, y, col, quedan):
        a = min(1.0, (PILAR - quedan) / 0.4, quedan / 1.5)
        base, tope = cam.project(x, y, 0), cam.project(x, y, 420)
        if not base or not tope or not cam.on_screen(base[0], base[1], 200):
            return
        w = max(6, int(26 * base[2]))
        alto = int(base[1] - tope[1])
        if alto < 8:
            return
        if "haz" not in _CACHE:
            g = pygame.Surface((16, 64), pygame.SRCALPHA)
            for j in range(64):
                for i in range(16):
                    borde = 1 - abs(i - 7.5) / 8
                    g.set_at((i, j), (255, 255, 255, int(255 * (j / 63) ** 1.4 * borde ** 0.7)))
            _CACHE["haz"] = g
        haz = pygame.transform.scale(_CACHE["haz"], (w, alto))
        haz.fill((*col, int(105 * a)), special_flags=pygame.BLEND_RGBA_MULT)
        surf.blit(haz, (int(base[0] - w / 2), int(tope[1])), special_flags=pygame.BLEND_RGBA_ADD)
        k = (self.t * 0.8) % 1.0                         # ondas en el piso
        rx, ry = int(w * (0.8 + 2.2 * k)), int(w * (0.3 + 0.8 * k))
        anillo = pygame.Surface((2 * rx + 4, 2 * ry + 4), pygame.SRCALPHA)
        pygame.draw.ellipse(anillo, (*col, int(220 * a * (1 - k))), anillo.get_rect(), 3)
        surf.blit(anillo, anillo.get_rect(center=(int(base[0]), int(base[1]))))

    # ------------------------------------------------------------------ mapa
    def draw_mapa(self, surf, P, grande):
        """«!» donde está cada misión secundaria, las fuentes como íconos y un anillo en el objetivo."""
        f = self.play.fonts
        play = self.play
        r = 8 if grande else 5
        if grande:
            for n, pos in play.source_positions().items():
                if n in play.player.sources:
                    continue
                img = imagen(play.sprites, n, 20, gris=not play.unlocked(n))
                surf.blit(img, img.get_rect(center=P(*pos)))
        for m in self.pendientes():
            x, y = P(*m["pos"])
            signo_mini(surf, f, x, y - r - 2 - 2 * abs(math.sin(self.t * 4)), r)
            if grande:
                nombre = {"edy": "Edy", "danna": "Danna", "darcy": "Darcy"}[m["clave"]]
                ui.text(surf, f, nombre, (x - r - 4, y - r - 2), 11, ORO, True, "midright")
        _, (tx, ty) = play.objective()
        k = (self.t * 1.2) % 1.0
        pygame.draw.circle(surf, ORO, P(tx, ty), int(r + 2 + 10 * k), 2)

    def draw_radar(self, surf, centro, radio, punto):
        play = self.play
        for m in self.pendientes():
            dx, dy = punto(*m["pos"])
            if dx * dx + dy * dy < (radio - 8) ** 2:
                signo_mini(surf, play.fonts, centro[0] + dx, centro[1] + dy, 5)
