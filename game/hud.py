"""HUD (vida, reloj, fuentes, medidor del rector) y minimapa 2D del campus."""
import math

import pygame

from . import settings as S
from . import hud_jugador as HJ
from . import ui
from .entities import BELIEVER, CURED
from .guia import imagen, signo_mini
from .iconos import cara_manchas, icono
from .sprites import SOURCE_COLORS
from .world import GOAL, GRASS, HILLS, ROADS, ROUTE, POI


SHORT = {"Facultad de Ciencias (Pab. R)": "Ciencias (R)", "Coliseo Deportivo UNI": "Coliseo",
         "Comedor Universitario": "Comedor", "Biblioteca Central": "Biblioteca", "Rectorado UNI": "RECTORADO"}


class MapRenderer:
    """Dibuja el mapa 2D (vista cenital) con caché por escala."""

    def __init__(self, world, fonts):
        self.world = world
        self.fonts = fonts
        self._cache = {}

    def _rotulo(self, surf, texto, centro, tam, col=(255, 255, 255), girar=0):
        """Texto blanco con borde oscuro: se lee sobre cualquier color."""
        f = self.fonts.get(tam, True)
        img, borde = f.render(texto, True, col), f.render(texto, True, (26, 18, 20))
        if girar:
            img, borde = pygame.transform.rotate(img, girar), pygame.transform.rotate(borde, girar)
        r = img.get_rect(center=centro)
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            surf.blit(borde, r.move(dx, dy))
        surf.blit(img, r)

    def base(self, scale, labels=False):
        key = (round(scale, 4), labels)
        if key in self._cache:
            return self._cache[key]
        w, h = int(S.WORLD_W * scale), int(S.WORLD_H * scale)
        surf = pygame.Surface((w, h))
        surf.fill(S.SUELO)
        R = lambda x0, y0, x1, y1: pygame.Rect(round(x0 * scale), round(y0 * scale), max(1, round((x1 - x0) * scale)),
                                               max(1, round((y1 - y0) * scale)))
        grueso = 2 if labels else 1
        pygame.draw.rect(surf, (118, 116, 114), R(0, 0, 130, S.WORLD_H))
        for hx0, hy0, hx1, hy1, _ in HILLS:
            pygame.draw.rect(surf, (164, 132, 100), R(hx0, hy0, hx1, hy1))
            pygame.draw.rect(surf, (130, 102, 76), R(hx0, hy0, hx1, hy1), 1)
        franja = max(3, int(60 * scale))
        for g in GRASS:                                       # césped a franjas, como una cancha
            r = R(min(g[0], g[2]), min(g[1], g[3]), max(g[0], g[2]), max(g[1], g[3]))
            pygame.draw.rect(surf, S.CESPED, r)
            for y in range(r.y, r.bottom, franja * 2):
                pygame.draw.rect(surf, (100, 140, 72), (r.x, y, r.w, min(franja, r.bottom - y)))
            pygame.draw.rect(surf, (84, 120, 62), r, 1)
        pygame.draw.ellipse(surf, (184, 78, 58), R(245, 575, 645, 1145))
        pygame.draw.ellipse(surf, (96, 156, 74), R(285, 620, 605, 1100))
        if labels:
            pygame.draw.ellipse(surf, (236, 236, 226), R(285, 620, 605, 1100), 1)
            pygame.draw.line(surf, (236, 236, 226), R(285, 860, 605, 860).topleft, R(285, 860, 605, 860).topright)
        for r in ROADS:                                       # pistas con vereda y línea al medio
            pygame.draw.rect(surf, (190, 184, 170), R(*r).inflate(2 * grueso + 2, 2 * grueso + 2))
        for r in ROADS:
            rr = R(*r)
            pygame.draw.rect(surf, S.PISTA, rr)
            if labels:
                if rr.w > rr.h:
                    for x in range(rr.x + 3, rr.right - 4, 10):
                        pygame.draw.line(surf, S.PISTA_LINEA, (x, rr.centery), (x + 4, rr.centery))
                else:
                    for y in range(rr.y + 3, rr.bottom - 4, 10):
                        pygame.draw.line(surf, S.PISTA_LINEA, (rr.centerx, y), (rr.centerx, y + 4))
        pts = [(x * scale, y * scale) for x, y in ROUTE]       # ruta de la Burrita
        pygame.draw.lines(surf, (20, 120, 60), False, pts, max(3, int(14 * scale)))
        pygame.draw.lines(surf, S.CHAT, False, pts, max(1, int(8 * scale)))
        for x, y, tipo in self.world.deco:                    # árboles
            if not (tipo.startswith("arbol") or tipo == "palmera"):
                continue
            c = (round(x * scale), round(y * scale))
            rad = max(2, int(26 * scale))
            pygame.draw.circle(surf, (40, 70, 40), (c[0] + 1, c[1] + 1), rad)
            pygame.draw.circle(surf, (66, 128, 62) if tipo != "palmera" else (90, 150, 70), c, rad)
            pygame.draw.circle(surf, (112, 172, 92), (c[0] - rad // 3, c[1] - rad // 3), max(1, rad // 2))
        sombra = max(2, int(16 * scale))
        for b in self.world.buildings:                        # edificios con sombra y relieve
            r = R(b.x0, b.y0, b.x1, b.y1)
            pygame.draw.rect(surf, (120, 108, 92), r.move(sombra, sombra))
        for b in self.world.buildings:
            r = R(b.x0, b.y0, b.x1, b.y1)
            col = (196, 42, 46) if b.style == "rectorado" else b.color
            pygame.draw.rect(surf, col, r)
            claro = tuple(min(255, int(v * 1.18) + 12) for v in col)
            oscuro = tuple(int(v * 0.72) for v in col)
            pygame.draw.line(surf, claro, r.topleft, (r.right - 1, r.top), grueso)
            pygame.draw.line(surf, claro, r.topleft, (r.left, r.bottom - 1), grueso)
            pygame.draw.line(surf, oscuro, (r.left, r.bottom - 1), (r.right - 1, r.bottom - 1), grueso)
            pygame.draw.line(surf, oscuro, (r.right - 1, r.top), (r.right - 1, r.bottom - 1), grueso)
            pygame.draw.rect(surf, (54, 40, 40), r, 1)
        if labels:
            for b in self.world.buildings:
                if b.label and b.name and b.x1 - b.x0 > 120:
                    name = SHORT.get(b.name, b.name.split(" - ")[0])
                    self._rotulo(surf, name, (b.center[0] * scale, b.center[1] * scale), 12)
            for name, key, col in (("Willy", "willy", (255, 120, 110)), ("Copias", "copiadora", (150, 190, 255)),
                                   ("Vaquita", "lapida_vaquita", (220, 220, 230))):
                x, y = POI[key]
                pygame.draw.circle(surf, (26, 18, 20), (int(x * scale), int(y * scale)), 5)
                pygame.draw.circle(surf, col, (int(x * scale), int(y * scale)), 4)
                f = self.fonts.get(11, True)
                self._rotulo(surf, name, (x * scale + 8 + f.size(name)[0] / 2, y * scale), 11, col)
            self._rotulo(surf, "Estadio", (445 * scale, 860 * scale - 12), 12)
            self._rotulo(surf, "Av. Túpac Amaru", (65 * scale, 2200 * scale), 12, (230, 230, 230), 90)
        self._cache[key] = surf
        return surf

    def radar(self, surf, play, centro, r, alcance=620):
        """Radar: alrededor de Chais, con lo que tiene adelante hacia arriba."""
        k = r / alcance
        base = self.base(k)
        p = play.player
        lado = int(r * 2.9)
        recorte = pygame.Surface((lado, lado))
        recorte.fill((40, 40, 46))
        recorte.blit(base, (lado // 2 - int(p.x * k), lado // 2 - int(p.y * k)))
        girado = pygame.transform.rotate(recorte, math.degrees(play.yaw))
        disco = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        disco.blit(girado, girado.get_rect(center=(r, r)))
        mascara = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
        pygame.draw.circle(mascara, (255, 255, 255, 255), (r, r), r)
        disco.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        cx, cy = centro
        pygame.draw.circle(surf, (20, 14, 20), (cx, cy), r + 5)
        surf.blit(disco, (cx - r, cy - r))
        pygame.draw.circle(surf, S.GUINDA, (cx, cy), r + 5, 3)

        def punto(x, y):
            lado_, frente = play._relativo(x, y)
            return lado_ * k, -frente * k

        for m in play.monsters:
            dx, dy = punto(m.x, m.y)
            if dx * dx + dy * dy < (r - 4) ** 2:
                rad = 6 if m.tiger else 3 + min(4, m.members // 2)
                pygame.draw.circle(surf, S.NARANJA if m.tiger else (220, 40, 40), (int(cx + dx), int(cy + dy)), rad)
                pygame.draw.circle(surf, (0, 0, 0), (int(cx + dx), int(cy + dy)), rad, 1)
        if getattr(play, "GUIA", False):
            play.navega.draw_radar(surf, (cx, cy), r, punto)
        _, (tx, ty) = play.objective()
        dx, dy = punto(tx, ty)
        d = math.hypot(dx, dy)
        if d > r - 8:
            dx, dy = dx / d * (r - 8), dy / d * (r - 8)
        pygame.draw.circle(surf, S.AMARILLO, (int(cx + dx), int(cy + dy)), 5)
        _flecha_jugador(surf, (cx, cy), (0.0, -1.0), 9, S.GUINDA)

    def draw(self, surf, play, rect, labels=False):
        rect = pygame.Rect(rect)
        scale = rect.height / S.WORLD_H
        base = self.base(scale, labels)
        rect.width = base.get_width()
        ui.panel(surf, rect.inflate(10, 10), alpha=230)
        surf.blit(base, rect)
        P = lambda x, y: (int(rect.x + x * scale), int(rect.y + y * scale))
        t = play.time
        # meta
        pygame.draw.circle(surf, (255, 255, 255), P(*GOAL), max(4, int(110 * scale)), 2)
        # fuentes pendientes
        for name, pos in play.source_positions().items():
            if name in play.player.sources:
                continue
            if not play.unlocked(name):
                pygame.draw.circle(surf, (120, 120, 120), P(*pos), 4)
                continue
            blink = play.hint and play.hint[0] == name and int(t * 4) % 2
            r = 7 if blink else 5 + int(1.5 * abs(math.sin(t * 4)))
            pygame.draw.circle(surf, SOURCE_COLORS[name], P(*pos), r)
            pygame.draw.circle(surf, (255, 255, 255), P(*pos), r, 1)
        # estudiantes
        for s in play.students:
            if s.state == BELIEVER:
                pygame.draw.circle(surf, S.CHAT, P(s.x, s.y), 2)
            elif s.state == CURED:
                pygame.draw.circle(surf, S.CURADO, P(s.x, s.y), 2)
        # Burrita
        _burrita(surf, P(play.bus.x, play.bus.y), 1.6 if labels else 1.0)
        # monstruos
        for m in play.monsters:
            if labels:
                img = imagen(play.sprites, "tigre" if m.tiger else "monstruo", 22 if m.tiger else 14 + min(6, m.members))
                surf.blit(img, img.get_rect(center=P(m.x, m.y)))
            else:
                col = S.NARANJA if m.tiger else (220, 40, 40)
                r = 7 if m.tiger else 3 + m.members // 2
                pygame.draw.circle(surf, col, P(m.x, m.y), r)
                pygame.draw.circle(surf, (0, 0, 0), P(m.x, m.y), r, 1)
        if getattr(play, "GUIA", False):              # «!» de las misiones y anillo en el objetivo
            play.navega.draw_mapa(surf, P, labels)
        # Manchas y los jugadores
        mp = P(play.manchas.x, play.manchas.y)
        pygame.draw.circle(surf, (255, 255, 255), mp, 3)
        pygame.draw.circle(surf, (0, 0, 0), mp, 3, 1)
        for q in play.jugadores:
            pos = P(*play.pos_mapa()) if q is play.player else P(q.x, q.y)
            col = S.GUINDA if q is play.jugadores[0] else (40, 90, 160)
            k = (t * 1.5 + (0.5 if q is not play.jugadores[0] else 0)) % 1.0
            pygame.draw.circle(surf, col, pos, int(5 + 9 * k), 2)
            _flecha_jugador(surf, pos, q.facing, 10 if labels else 7, col)
        if labels:
            self._leyenda(surf, play, pygame.Rect(rect.right + 18, rect.y, 200, 268))

    def _leyenda(self, surf, play, caja):
        """Qué es cada cosa del mapa grande."""
        ui.panel(surf, caja, alpha=230)
        ui.text(surf, self.fonts, "CAMPUS UNI", (caja.centerx, caja.y + 10), 18, S.AMARILLO, True, "midtop")
        ui.text(surf, self.fonts, "Norte arriba · M: cerrar", (caja.centerx, caja.y + 32), 12, (210, 200, 196), False,
                "midtop")
        sp, y = play.sprites, caja.y + 62
        filas = [("tu", "Tú"), ("objetivo", "Tu objetivo"), ("fuente", "Fuente oficial"), ("mision", "Te piden ayuda"),
                 ("monstruo", "Monstruo del rumor"), ("burrita", "La Burrita"), ("ruta", "Ruta de la Burrita"),
                 ("meta", "Rectorado (meta)")]
        for clave, texto in filas:
            c = (caja.x + 22, y)
            if clave == "tu":
                _flecha_jugador(surf, c, (0.0, -1.0), 10, S.GUINDA)
            elif clave == "objetivo":
                pygame.draw.circle(surf, S.AMARILLO, c, 8, 2)
            elif clave == "fuente":
                img = imagen(sp, "ENFEN", 20)
                surf.blit(img, img.get_rect(center=c))
            elif clave == "mision":
                signo_mini(surf, self.fonts, c[0], c[1], 7)
            elif clave == "monstruo":
                img = imagen(sp, "monstruo", 20)
                surf.blit(img, img.get_rect(center=c))
            elif clave == "burrita":
                _burrita(surf, c, 1.6)
            elif clave == "ruta":
                pygame.draw.line(surf, (20, 120, 60), (c[0] - 10, c[1]), (c[0] + 10, c[1]), 5)
                pygame.draw.line(surf, S.CHAT, (c[0] - 10, c[1]), (c[0] + 10, c[1]), 3)
            else:
                pygame.draw.circle(surf, (255, 255, 255), c, 8, 2)
            ui.text(surf, self.fonts, texto, (caja.x + 42, y), 14, (240, 234, 226), True, "midleft")
            y += 25


def _flecha_jugador(surf, c, facing, tam, col):
    """Flecha que apunta hacia donde mira el jugador (borde blanco para que se vea sobre todo)."""
    fx, fy = facing
    n = math.hypot(fx, fy) or 1.0
    fx, fy = fx / n, fy / n
    pts = [(c[0] + fx * tam, c[1] + fy * tam), (c[0] - fx * tam * 0.6 - fy * tam * 0.7, c[1] - fy * tam * 0.6 + fx * tam * 0.7),
           (c[0] - fx * tam * 0.25, c[1] - fy * tam * 0.25),
           (c[0] - fx * tam * 0.6 + fy * tam * 0.7, c[1] - fy * tam * 0.6 - fx * tam * 0.7)]
    pygame.draw.polygon(surf, (255, 255, 255), pts)
    pygame.draw.polygon(surf, col, [(c[0] + (x - c[0]) * 0.62, c[1] + (y - c[1]) * 0.62) for x, y in pts])
    pygame.draw.polygon(surf, (26, 18, 20), pts, 1)


def _burrita(surf, c, e):
    """El bus amarillo, chiquito."""
    r = pygame.Rect(0, 0, int(10 * e), int(7 * e))
    r.center = c
    pygame.draw.rect(surf, (26, 18, 20), r.inflate(2, 2), border_radius=2)
    pygame.draw.rect(surf, S.AMARILLO, r, border_radius=2)
    for i in range(3):
        pygame.draw.rect(surf, (90, 140, 190), (r.x + 1 + i * r.w // 3, r.y + 1, max(1, r.w // 3 - 1), max(1, r.h // 2 - 1)))
    pygame.draw.line(surf, S.GUINDA, (r.x, r.bottom - 2), (r.right - 1, r.bottom - 2))


def dibujar_minimapa(surf, play, fonts):
    """Mapa del campus; en primera persona, un radar redondo que gira con la vista."""
    if play.cam.fp and not play.dentro:
        play.map_renderer.radar(surf, play, (S.WIDTH - 104, S.HEIGHT - 112), 92)
        ui.text(surf, fonts, "M: mapa grande", (S.WIDTH - 104, S.HEIGHT - 232), 13, (230, 230, 230), anchor="midtop")
        return
    play.map_renderer.draw(surf, play, (S.WIDTH - 185, S.HEIGHT - 372, 170, 357))
    ui.text(surf, fonts, "M: mapa grande", (S.WIDTH - 100, S.HEIGHT - 398), 13, (230, 230, 230), anchor="midtop")


def _clock_text(play):
    frac = min(1.0, play.time / S.PLAY_SECONDS)
    minutes = S.CLOCK_START_MIN + frac * (S.CLOCK_END_MIN - S.CLOCK_START_MIN)
    h, m = int(minutes // 60), int(minutes % 60)
    h12 = h if h <= 12 else h - 12
    return f"{h12}:{m:02d} pm", frac


def _panel_arena(surf, play, fonts):
    """En el cerco el reloj está congelado y las fuentes van en la barra del Tigre: sólo vida y planchas."""
    p = play.player
    ui.panel(surf, (12, 12, 330, 96))
    HJ.carita(surf, play.sprites, p, pygame.Rect(22, 20, 72, 72), (255, 150, 160), p.dorado > 0)
    HJ.barra_hp(surf, fonts, p, pygame.Rect(104, 26, 226, 18))
    HJ.planchas(surf, fonts, play.sprites, p, (104, 66), p.dorado > 0)
    HJ.verdad(surf, fonts, p, (226, 66))
    if p.dorado > 0:
        _insignia_dorada(surf, play, fonts)


def borde_objetivo(play, obj):
    """El panel del objetivo parpadea en amarillo un momento cuando el objetivo cambia."""
    clave = "".join(c for c in obj if not c.isdigit())
    ahora = pygame.time.get_ticks()
    if clave != getattr(play, "_obj_clave", clave):
        play._obj_desde = ahora
    play._obj_clave = clave
    k = (ahora - getattr(play, "_obj_desde", -9999)) / 1000
    return S.AMARILLO if k < 1.6 and int(k * 5) % 2 == 0 else S.GUINDA


def draw_hud(surf, play, fonts):
    p = play.player
    final = getattr(play, "final", None)
    if final and final.en_arena:
        _panel_arena(surf, play, fonts)
        if final.pelea or final.estado == "fuente":
            final.draw_barra(surf, fonts, pygame.Rect(S.WIDTH // 2 - 170, 12, 340, 58))
        _objetivo_y_minimapa(surf, play, fonts)
        return
    # ---- panel izquierdo -------------------------------------------------
    ui.panel(surf, (12, 12, 330, 170))
    clock, frac = _clock_text(play)
    col = (255, 90, 90) if frac > 0.85 and int(play.time * 3) % 2 else (255, 255, 255)
    ui.text(surf, fonts, clock, (24, 18), 30, col, bold=True)
    ui.text(surf, fonts, "Examen: 3:00 pm", (160, 28), 15, (230, 200, 120))
    HJ.carita(surf, play.sprites, p, pygame.Rect(22, 58, 72, 72), (255, 150, 160), p.boost_t > 0 or p.dorado > 0)
    HJ.barra_hp(surf, fonts, p, pygame.Rect(104, 62, 226, 18))
    HJ.planchas(surf, fonts, play.sprites, p, (104, 98), p.dorado > 0)
    HJ.verdad(surf, fonts, p, (226, 98))
    x = 104
    if p.boost_t > 0:                       # zapatilla con los segundos que quedan
        surf.blit(icono("zapatilla", 28), (x, 112))
        seg = f"{int(p.boost_t) + 1} s"
        ui.text(surf, fonts, seg, (x + 32, 126), 14, (120, 255, 160), True, "midleft")
        x += 32 + fonts.get(14, True).size(seg)[0] + 18
    if play.manchas.following:
        cara_manchas(surf, play.sprites, pygame.Rect(x, 112, 32, 28))
        ui.text(surf, fonts, "Manchas", (x + 38, 126), 15, (240, 240, 240), True, "midleft")
    play.navega.draw_linea(surf, 40, 302, 156)
    fondo = play.navega.draw_lista(surf, 12, 192, 330)
    play._lista_rect = pygame.Rect(12, 192, 330, fondo - 192) if fondo > 192 else None
    play.avisos.y_amb = max(196, fondo + 8)

    if p.dorado > 0:
        _insignia_dorada(surf, play, fonts)

    # ---- medidor del rector (arriba al centro) ---------------------------
    cx = S.WIDTH // 2
    if final and (final.pelea or final.estado == "fuente"):
        final.draw_barra(surf, fonts, pygame.Rect(cx - 170, 12, 340, 58))
        _objetivo_y_minimapa(surf, play, fonts)
        return
    play.navega.draw_rector(surf, pygame.Rect(cx - 170, 12, 340, 62))

    _objetivo_y_minimapa(surf, play, fonts)


def _objetivo_y_minimapa(surf, play, fonts):
    obj, _ = play.objective()
    sub = getattr(play, "obj_sub", None)
    txt, tope = obj, S.WIDTH - 185 - 36 - 40          # el panel crece con el texto sin tocar el minimapa
    size = next((t for t in (17, 15, 13) if ui.ancho_teclas(fonts, txt, t) + 24 <= tope), 13)
    ancho = ui.ancho_teclas(fonts, txt, size)
    if sub:
        ancho = max(ancho, fonts.get(14, True).size(sub[0])[0] + 30)
    ancho = min(tope + 40, max(560, ancho + 64))
    alto = 60 if sub else 40
    caja = pygame.Rect(12, S.HEIGHT - 12 - alto, ancho, alto)
    ui.panel(surf, caja, border=borde_objetivo(play, obj))
    y = caja.y + 20
    img = imagen(play.sprites, getattr(play, "obj_icono", None), 28)
    surf.blit(img, img.get_rect(center=(34, y)))
    ui.texto_teclas(surf, fonts, txt, (56, y), size, (255, 240, 200), True, "midleft")
    if sub:
        pygame.draw.line(surf, (90, 62, 70), (52, caja.y + 37), (caja.right - 14, caja.y + 37), 1)
        play.navega.draw_sub(surf, 56, caja.bottom - 12, sub, 14, "midleft")

    # ---- minimapa (en la arena de la batalla final no hay campus que mostrar) ----
    if not play.final.en_arena:
        dibujar_minimapa(surf, play, fonts)


def brillo_dorado(img, t):
    """Destello diagonal que recorre la botella dorada cada 2 s (sobre la imagen, respetando su silueta)."""
    w, h = img.get_size()
    k = (t % 2.0) / 1.2
    if k > 1:
        return
    luz = pygame.Surface((w, h), pygame.SRCALPHA)
    x = -h + (w + h) * k
    pygame.draw.polygon(luz, (255, 255, 230, 170), [(x, h), (x + h * 0.6, 0), (x + h * 0.6 + w * 0.35, 0), (x + w * 0.35, h)])
    mascara = img.copy()
    mascara.fill((255, 255, 255, 0), special_flags=pygame.BLEND_RGBA_MAX)
    luz.blit(mascara, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    img.blit(luz, (0, 0))


def _insignia_dorada(surf, play, fonts):
    p = play.player
    oro = (255, 215, 70)
    caja = pygame.Rect(352, 12, 134, 46)
    ui.panel(surf, caja, border=oro)
    icono = pygame.transform.scale(play.sprites.heyfit_dorado, (17, 36))
    brillo_dorado(icono, play.anim)
    surf.blit(icono, (caja.x + 10, caja.y + 5))
    ui.text(surf, fonts, "¡DORADO!", (caja.x + 38, caja.y + 5), 15, oro, True)
    ui.bar(surf, (caja.x + 38, caja.y + 26, 88, 12), min(1.0, p.dorado / (p.dorado_max or 1)), oro)
