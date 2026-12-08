"""HUD (vida, reloj, fuentes, medidor del rector) y minimapa 2D del campus."""
import math

import pygame

from . import settings as S
from . import hud_jugador as HJ
from . import ui
from .entities import BELIEVER, CURED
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

    def base(self, scale, labels=False):
        key = (round(scale, 4), labels)
        if key in self._cache:
            return self._cache[key]
        w, h = int(S.WORLD_W * scale), int(S.WORLD_H * scale)
        surf = pygame.Surface((w, h))
        surf.fill(S.SUELO)
        R = lambda x0, y0, x1, y1: pygame.Rect(x0 * scale, y0 * scale, max(1, (x1 - x0) * scale),
                                               max(1, (y1 - y0) * scale))
        pygame.draw.rect(surf, (120, 118, 115), R(0, 0, 130, S.WORLD_H))
        for hx0, hy0, hx1, hy1, _ in HILLS:
            pygame.draw.rect(surf, (160, 130, 100), R(hx0, hy0, hx1, hy1))
        for g in GRASS:
            pygame.draw.rect(surf, S.CESPED, R(min(g[0], g[2]), min(g[1], g[3]), max(g[0], g[2]), max(g[1], g[3])))
        pygame.draw.ellipse(surf, (180, 80, 60), R(245, 575, 645, 1145))
        pygame.draw.ellipse(surf, (90, 150, 70), R(285, 620, 605, 1100))
        for r in ROADS:
            pygame.draw.rect(surf, S.PISTA, R(*r))
        for b in self.world.buildings:
            col = (190, 40, 40) if b.style == "rectorado" else b.color
            pygame.draw.rect(surf, col, R(b.x0, b.y0, b.x1, b.y1))
            pygame.draw.rect(surf, (60, 50, 50), R(b.x0, b.y0, b.x1, b.y1), 1)
        pts = [(x * scale, y * scale) for x, y in ROUTE]
        pygame.draw.lines(surf, S.CHAT, False, pts, max(2, int(10 * scale)))
        if labels:
            for b in self.world.buildings:
                if b.label and b.name and b.x1 - b.x0 > 120:
                    name = SHORT.get(b.name, b.name.split(" - ")[0])
                    img = self.fonts.get(12, True).render(name, True, (30, 20, 20))
                    surf.blit(img, img.get_rect(center=(b.center[0] * scale, b.center[1] * scale)))
            for name, key, col in (("Willy", "willy", (230, 60, 60)), ("Copias", "copiadora", (40, 80, 170)),
                                   ("Vaquita", "lapida_vaquita", (120, 120, 130))):
                x, y = POI[key]
                pygame.draw.circle(surf, col, (int(x * scale), int(y * scale)), 4)
                img = self.fonts.get(11, True).render(name, True, col)
                surf.blit(img, (x * scale + 6, y * scale - 7))
            for name, (x, y) in (("Estadio", (445, 860)), ("Av. Túpac Amaru", (65, 2200))):
                img = self.fonts.get(12, True).render(name, True, (30, 20, 20))
                if "Túpac" in name:
                    img = pygame.transform.rotate(img, 90)
                surf.blit(img, img.get_rect(center=(x * scale, y * scale)))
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
        _, (tx, ty) = play.objective()
        dx, dy = punto(tx, ty)
        d = math.hypot(dx, dy)
        if d > r - 8:
            dx, dy = dx / d * (r - 8), dy / d * (r - 8)
        pygame.draw.circle(surf, S.AMARILLO, (int(cx + dx), int(cy + dy)), 5)
        pygame.draw.polygon(surf, (255, 255, 255), [(cx, cy - 9), (cx - 6, cy + 6), (cx + 6, cy + 6)])
        pygame.draw.polygon(surf, S.GUINDA, [(cx, cy - 9), (cx - 6, cy + 6), (cx + 6, cy + 6)], 2)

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
            r = 7 if blink else 5
            pygame.draw.circle(surf, SOURCE_COLORS[name], P(*pos), r)
            pygame.draw.circle(surf, (255, 255, 255), P(*pos), r, 1)
        # estudiantes
        for s in play.students:
            if s.state == BELIEVER:
                pygame.draw.circle(surf, S.CHAT, P(s.x, s.y), 2)
            elif s.state == CURED:
                pygame.draw.circle(surf, S.CURADO, P(s.x, s.y), 2)
        # Burrita
        bx, by = P(play.bus.x, play.bus.y)
        pygame.draw.rect(surf, S.AMARILLO, (bx - 4, by - 4, 8, 8))
        pygame.draw.rect(surf, S.GUINDA, (bx - 4, by - 4, 8, 8), 1)
        # monstruos
        for m in play.monsters:
            col = S.NARANJA if m.tiger else (220, 40, 40)
            r = 7 if m.tiger else 3 + m.members // 2
            pygame.draw.circle(surf, col, P(m.x, m.y), r)
            pygame.draw.circle(surf, (0, 0, 0), P(m.x, m.y), r, 1)
        # Manchas y Chais
        mp = P(play.manchas.x, play.manchas.y)
        pygame.draw.circle(surf, (255, 255, 255), mp, 3)
        pygame.draw.circle(surf, (0, 0, 0), mp, 3, 1)
        pp = P(*play.pos_mapa())
        pygame.draw.circle(surf, (255, 255, 255), pp, 6)
        pygame.draw.circle(surf, S.GUINDA, pp, 4)
        fx, fy = play.player.facing
        pygame.draw.line(surf, (255, 255, 255), pp, (pp[0] + fx * 10, pp[1] + fy * 10), 2)
        if labels:
            ui.text(surf, self.fonts, "N ↑", (rect.right - 30, rect.y + 6), 14, bold=True)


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
    x = 24
    for name in ("ENFEN", "SENAMHI", "INDECI"):
        have = name in p.sources
        locked = not play.unlocked(name)
        r = pygame.Rect(x + 4, 146, 96, 24)
        pygame.draw.rect(surf, SOURCE_COLORS[name] if have else (70, 60, 65), r, border_radius=4)
        pygame.draw.rect(surf, (255, 255, 255), r, 1, border_radius=4)
        lbl = play.unlock_clock(name) if locked else name
        img = fonts.get(13, True).render(lbl, True, (255, 255, 255) if have else (170, 160, 160))
        surf.blit(img, img.get_rect(center=r.center))
        x += 102

    if p.dorado > 0:
        _insignia_dorada(surf, play, fonts)

    # ---- medidor del rector (arriba al centro) ---------------------------
    cx = S.WIDTH // 2
    if final and (final.pelea or final.estado == "fuente"):
        final.draw_barra(surf, fonts, pygame.Rect(cx - 170, 12, 340, 58))
        _objetivo_y_minimapa(surf, play, fonts)
        return
    ui.panel(surf, (cx - 170, 12, 340, 58))
    ui.text(surf, fonts, "Monstruos que llegaron al rector", (cx, 16), 15, (255, 230, 200), True, "midtop")
    for i in range(S.RECTOR_METER_MAX):
        r = pygame.Rect(cx - 150 + i * 102, 38, 96, 24)
        filled = i < play.meter
        pygame.draw.rect(surf, (220, 60, 50) if filled else (60, 50, 55), r, border_radius=5)
        pygame.draw.rect(surf, (255, 255, 255), r, 2, border_radius=5)
        img = fonts.get(13, True).render("¡AUDIO!" if filled else f"{i + 1}/3", True, (255, 255, 255))
        surf.blit(img, img.get_rect(center=r.center))

    # ---- creyentes -------------------------------------------------------
    believers = sum(1 for s in play.students if s.state == BELIEVER)
    ui.text(surf, fonts, f"Creen el rumor: {believers}   Monstruos: {len(play.monsters)}",
            (cx, 76), 15, S.CHAT, True, "midtop")

    _objetivo_y_minimapa(surf, play, fonts)


def _objetivo_y_minimapa(surf, play, fonts):
    obj, _ = play.objective()
    txt, tope = "Objetivo: " + obj, S.WIDTH - 185 - 36          # el panel crece con el texto sin tocar el minimapa
    size = next((t for t in (17, 15, 13) if fonts.get(t, True).size(txt)[0] + 24 <= tope), 13)
    ancho = min(tope, max(560, fonts.get(size, True).size(txt)[0] + 24))
    ui.panel(surf, (12, S.HEIGHT - 52, ancho, 40), border=borde_objetivo(play, obj))
    ui.text(surf, fonts, txt, (24, S.HEIGHT - 32), size, (255, 240, 200), True, "midleft")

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
    brillo_dorado(icono, play.time)
    surf.blit(icono, (caja.x + 10, caja.y + 5))
    ui.text(surf, fonts, "¡DORADO!", (caja.x + 38, caja.y + 5), 15, oro, True)
    ui.bar(surf, (caja.x + 38, caja.y + 26, 88, 12), min(1.0, p.dorado / (p.dorado_max or 1)), oro)


def draw_objective_arrow(surf, play, cam):
    """Flecha alrededor de Chais que apunta al objetivo actual."""
    _, target = play.objective()
    p = play.player
    a = cam.project(p.x, p.y, 0)
    if not a:
        return
    ang = math.atan2(target[1] - p.y, target[0] - p.x)
    d = math.hypot(target[0] - p.x, target[1] - p.y)
    if d < 90:
        return
    r = 70
    cx, cy = a[0] + math.cos(ang) * r, a[1] + math.sin(ang) * r * 0.7
    pts = [(cx + math.cos(ang) * 14, cy + math.sin(ang) * 14),
           (cx + math.cos(ang + 2.5) * 10, cy + math.sin(ang + 2.5) * 10),
           (cx + math.cos(ang - 2.5) * 10, cy + math.sin(ang - 2.5) * 10)]
    pygame.draw.polygon(surf, (255, 220, 80), pts)
    pygame.draw.polygon(surf, (60, 30, 20), pts, 2)
