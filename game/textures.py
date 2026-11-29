"""Texturas y suelo texturizado en perspectiva (estilo «modo 7").

Si en assets/texturas hay imágenes PNG (pasto, asfalto, tierra, vereda,
adoquin, concreto, ladrillo, techo) se cargan con pygame.image.load, como en
los ejemplos de clase, y se repiten en mosaico. Si falta alguna, esa textura
se genera con numpy al cargar el juego.
"""
import math
import os

import numpy as np
import pygame

from . import settings as S


CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "texturas")
_cache = {}


def cargar(nombre):
    """Textura PNG de assets/texturas, o None si no existe."""
    if nombre not in _cache:
        ruta = os.path.join(CARPETA, nombre + ".png")
        try:
            _cache[nombre] = pygame.image.load(ruta) if os.path.exists(ruta) else None
        except pygame.error:
            _cache[nombre] = None
    return _cache[nombre]


def mosaico(destino, tile, rect, escala=1.0):
    """Repite una textura dentro de rect (recortada a ese rectángulo)."""
    if escala != 1.0:
        tile = pygame.transform.scale(tile, (max(1, int(tile.get_width() * escala)),
                                             max(1, int(tile.get_height() * escala))))
    rect = pygame.Rect(rect)
    antes = destino.get_clip()
    destino.set_clip(rect.clip(antes))
    tw, th = tile.get_size()
    for x in range(rect.x - rect.x % tw, rect.right, tw):
        for y in range(rect.y - rect.y % th, rect.bottom, th):
            destino.blit(tile, (x, y))
    destino.set_clip(antes)


def tenir(tile, color):
    """Usa la textura como mapa de detalle y la pinta del color del edificio."""
    arr = pygame.surfarray.array3d(tile).astype(np.float32)
    luz = arr.mean(axis=2)
    luz /= max(1.0, float(luz.mean()))
    return _a_superficie(luz[..., None] * np.array(color, np.float32))


def _ruido(w, h, rng, tamanos=(1, 2, 4)):
    n = np.zeros((w, h), np.float32)
    for t in tamanos:
        cw, ch = -(-w // t), -(-h // t)
        n += np.kron(rng.random((cw, ch), np.float32), np.ones((t, t), np.float32))[:w, :h]
    return n / len(tamanos) - 0.5


def _a_superficie(arr):
    return pygame.surfarray.make_surface(np.clip(arr, 0, 255).astype(np.uint8))


def _granular(surf, rng, amp, tamanos=(1, 2, 4)):
    arr = pygame.surfarray.array3d(surf).astype(np.float32)
    arr *= (1 + amp * 2 * _ruido(*surf.get_size(), rng, tamanos))[..., None]
    return arr


def _oscuro(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


# ----------------------------------------------------------------------------
# Suelo
# ----------------------------------------------------------------------------
class Suelo:
    """Suelo del campus como una sola textura vista en perspectiva.

    Con la cámara inclinada y sin giro, cada fila de la pantalla corresponde a
    una línea del suelo con y constante. Por eso basta calcular, una sola vez,
    a qué distancia cae cada fila y luego desplazar según la posición de la
    cámara: es el mismo truco del «modo 7» de las consolas de 16 bits.
    """

    X0, Y0, X1, Y1 = -900, -800, 2700, 4300
    ESC = 0.5

    def __init__(self, world, cam):
        base = self._hornear(world)
        self.tw, self.th = base.get_size()
        self.plano = pygame.surfarray.array2d(base).ravel()
        w2, h2 = cam.w // 2, cam.h // 2
        self.chica = pygame.Surface((w2, h2), 0, base)
        xs = ((np.arange(w2) * 2 + 1 - cam.cx) / cam.focal).astype(np.float32)
        ys = (-(np.arange(h2) * 2 + 1 - cam.cy) / cam.focal).astype(np.float32)
        dy = ys * cam.uy + cam.fy
        dz = ys * cam.uz + cam.fz
        t = -S.CAM_HEIGHT / dz
        self.off_x = (xs[:, None] * t[None, :] * self.ESC).astype(np.float32)
        self.off_y = (dy * t * self.ESC).astype(np.float32)

    def draw(self, surf, cam):
        ix = (self.off_x + (cam.x - self.X0) * self.ESC).astype(np.int32)
        np.clip(ix, 0, self.tw - 1, out=ix)
        iy = (self.off_y + (cam.y - self.Y0) * self.ESC).astype(np.int32)
        np.clip(iy, 0, self.th - 1, out=iy)
        pygame.surfarray.blit_array(self.chica, self.plano[ix * self.th + iy[None, :]])
        if surf.get_size() == (cam.w, cam.h):
            pygame.transform.scale(self.chica, (cam.w, cam.h), surf)
        else:
            surf.blit(pygame.transform.scale(self.chica, (cam.w, cam.h)), (0, 0))

    # ------------------------------------------------------------------
    def _hornear(self, world):
        from .world import GOAL, GOAL_RADIUS, GRASS, ROADS

        k = self.ESC
        W, H = int((self.X1 - self.X0) * k), int((self.Y1 - self.Y0) * k)
        P = lambda x, y: (int((x - self.X0) * k), int((y - self.Y0) * k))
        R = lambda x0, y0, x1, y1: pygame.Rect(P(x0, y0), (max(1, int((x1 - x0) * k)), max(1, int((y1 - y0) * k))))
        rng = np.random.default_rng(11)
        s = pygame.Surface((W, H))
        s.fill(S.SUELO)
        tex = {n: cargar(n) for n in ("tierra", "pasto", "asfalto", "vereda", "adoquin")}

        def pinta(rect, color, nombre):
            if tex[nombre] is not None:
                mosaico(s, tex[nombre], rect)
            else:
                pygame.draw.rect(s, color, rect)

        if tex["tierra"] is not None:
            mosaico(s, tex["tierra"], s.get_rect())

        # Av. Túpac Amaru: dos carriles, línea central y reja guinda
        pinta(R(self.X0, self.Y0, 130, self.Y1), (112, 110, 108), "asfalto")
        for yy in range(self.Y0, self.Y1, 60):
            pygame.draw.rect(s, (240, 240, 230), R(63, yy, 67, yy + 30))
        pygame.draw.rect(s, (175, 172, 165), R(118, self.Y0, 132, self.Y1))
        pygame.draw.rect(s, S.GUINDA_DARK, R(132, self.Y0, 150, 3680))
        pygame.draw.rect(s, (112, 110, 108), R(-900, 3700, 2700, 3900))
        for xx in range(-900, 2700, 60):
            pygame.draw.rect(s, (240, 240, 230), R(xx, 3797, xx + 30, 3803))
        pygame.draw.rect(s, S.GUINDA_DARK, R(150, 3680, 1560, 3700))

        for g in GRASS:
            x0, y0, x1, y1 = min(g[0], g[2]), min(g[1], g[3]), max(g[0], g[2]), max(g[1], g[3])
            pinta(R(x0, y0, x1, y1), S.CESPED, "pasto")

        # Estadio: pista atlética con carriles y cancha con franjas de podado
        pygame.draw.ellipse(s, (178, 82, 62), R(245, 575, 645, 1145))
        for i in range(1, 5):
            pygame.draw.ellipse(s, (232, 222, 210), R(245 + i * 8, 575 + i * 8, 645 - i * 8, 1145 - i * 8), 1)
        pygame.draw.ellipse(s, (92, 150, 70), R(285, 615, 605, 1105))
        campo = R(345, 720, 545, 1000)
        for i in range(8):
            y0 = 720 + i * 35
            pygame.draw.rect(s, (104, 166, 80) if i % 2 else (94, 154, 72), R(345, y0, 545, y0 + 35))
        pygame.draw.rect(s, (240, 240, 235), campo, 1)
        pygame.draw.line(s, (240, 240, 235), P(345, 860), P(545, 860), 1)
        pygame.draw.circle(s, (240, 240, 235), P(445, 860), int(30 * k), 1)

        # Pistas con sardinel, línea central y cruces peatonales
        for x0, y0, x1, y1 in ROADS:
            pinta(R(x0 - 8, y0 - 8, x1 + 8, y1 + 8), (205, 200, 190), "vereda")
        for x0, y0, x1, y1 in ROADS:
            pinta(R(x0, y0, x1, y1), S.PISTA, "asfalto")
        for x0, y0, x1, y1 in ROADS:
            vertical = (y1 - y0) > (x1 - x0)
            if vertical:
                cx = (x0 + x1) / 2
                for yy in range(int(y0) + 20, int(y1) - 20, 50):
                    pygame.draw.rect(s, S.PISTA_LINEA, R(cx - 2, yy, cx + 2, yy + 26))
            else:
                cy = (y0 + y1) / 2
                for xx in range(int(x0) + 20, int(x1) - 20, 50):
                    pygame.draw.rect(s, S.PISTA_LINEA, R(xx, cy - 2, xx + 26, cy + 2))
        for x0, x1, yc in ((715, 805, 500), (715, 805, 1440), (715, 805, 2120), (905, 995, 3200)):
            for xx in range(x0 + 6, x1 - 6, 14):
                pygame.draw.rect(s, (235, 235, 228), R(xx, yc - 16, xx + 7, yc + 16))
        for yy in range(3491, 3570, 14):
            pygame.draw.rect(s, (235, 235, 228), R(1284, yy, 1316, yy + 7))

        # Plaza del Rectorado: adoquín rojo
        for rx0, ry0, rx1, ry1 in ((1000, 3410, 1600, 3480), (1240, 3410, 1360, 3590)):
            if tex["adoquin"] is not None:
                mosaico(s, tex["adoquin"], R(rx0, ry0, rx1, ry1))
                continue
            pygame.draw.rect(s, (168, 62, 56), R(rx0, ry0, rx1, ry1))
            for yy in range(ry0, ry1, 10):
                pygame.draw.line(s, (140, 48, 44), P(rx0, yy), P(rx1, yy))
            for xx in range(rx0, rx1, 20):
                pygame.draw.line(s, (140, 48, 44), P(xx, ry0), P(xx, ry1))
        pygame.draw.ellipse(s, (200, 82, 72), R(GOAL[0] - GOAL_RADIUS * 0.8, GOAL[1] - GOAL_RADIUS * 0.45,
                                                 GOAL[0] + GOAL_RADIUS * 0.8, GOAL[1] + GOAL_RADIUS * 0.45))

        # Veredas de concreto junto a los edificios
        for b in world.buildings:
            if b.style not in ("pilar", "tribuna"):
                pinta(R(b.x0 - 10, b.y1, b.x1 + 10, b.y1 + 14), (214, 208, 196), "vereda")

        # Flechas pintadas que marcan la ruta al Rectorado
        for x, y, ang in world.arrows:
            ca, sa = math.cos(ang), math.sin(ang)
            pts = [(x + ca * 26, y + sa * 26), (x - ca * 10 - sa * 18, y - sa * 10 + ca * 18),
                   (x + ca * 2, y + sa * 2), (x - ca * 10 + sa * 18, y - sa * 10 - ca * 18)]
            pygame.draw.polygon(s, (235, 230, 200), [P(*p) for p in pts])

        arr = _granular(s, rng, 0.03 if any(t is not None for t in tex.values()) else 0.07)
        verde = (arr[..., 1] > arr[..., 0] + 15)
        hojas = rng.random(verde.shape) < 0.18
        arr[verde & hojas] *= 0.82
        arr[verde & (rng.random(verde.shape) < 0.05)] *= 1.18
        piedras = (~verde) & (rng.random(verde.shape) < 0.015)
        arr[piedras] *= 0.85
        return _a_superficie(arr).convert() if pygame.display.get_surface() else _a_superficie(arr)


# ----------------------------------------------------------------------------
# Fachadas y techos
# ----------------------------------------------------------------------------
def _ventanas(s, x0, x1, z0, z1, alto, cols, filas, vidrio, marco, pad=0.18, rng=None):
    w = (x1 - x0) / cols
    hg = (z1 - z0) / filas
    for c in range(cols):
        for f in range(filas):
            a = int(x0 + c * w + w * pad)
            b = int(x0 + (c + 1) * w - w * pad)
            lo = z0 + f * hg + hg * pad * 1.4
            hi = z0 + (f + 1) * hg - hg * pad
            top, bot = int(alto - hi), int(alto - lo)
            if b - a < 2 or bot - top < 2:
                continue
            tinte = rng.uniform(0.85, 1.12) if rng is not None else 1.0
            pygame.draw.rect(s, marco, (a - 1, top - 1, b - a + 2, bot - top + 2))
            for yy in range(top, bot):
                g = 1.25 - 0.45 * (yy - top) / max(1, bot - top)
                pygame.draw.line(s, _oscuro(vidrio, g * tinte), (a, yy), (b - 1, yy))
            for d in range(0, (b - a) // 2, 1):
                xx = a + d + (b - a) // 4
                yy = top + 1 + d
                if xx < b and yy < bot:
                    s.set_at((xx, yy), _oscuro(vidrio, 1.7))
            if rng is not None and rng.random() < 0.25:
                pygame.draw.rect(s, _oscuro((215, 205, 180), tinte), (a, top, b - a, max(1, (bot - top) // 3)))
            pygame.draw.line(s, _oscuro(marco, 0.6), (a - 1, bot + 1), (b, bot + 1))


def _pared(w, h, color, rng, ladrillo=False, losas=30):
    s = pygame.Surface((w, h))
    png = cargar("ladrillo" if ladrillo else "concreto")
    if png is not None:
        mosaico(s, tenir(png, color), s.get_rect())
        if not ladrillo:
            for z in range(losas, h, losas):
                pygame.draw.line(s, _oscuro(color, 0.86), (0, h - z), (w, h - z))
        return s
    s.fill(color)
    if ladrillo:
        mortero = _oscuro(color, 1.25)
        for fila, y in enumerate(range(h - 1, 0, -5)):
            pygame.draw.line(s, mortero, (0, y), (w, y))
            off = 0 if fila % 2 else 6
            for x in range(off, w, 12):
                pygame.draw.line(s, mortero, (x, y - 4), (x, y))
    else:
        for z in range(losas, h, losas):
            pygame.draw.line(s, _oscuro(color, 0.86), (0, h - z), (w, h - z))
    arr = _granular(s, rng, 0.06 if ladrillo else 0.05)
    manchas = np.clip(_ruido(w, 1, rng, (6, 12))[:, 0] * 2, 0, None)
    caida = np.linspace(1, 0, h, dtype=np.float32) ** 2
    arr *= (1 - 0.18 * manchas[:, None] * caida[None, :])[..., None]
    return _a_superficie(arr)


def fachada(b, rng):
    """Textura de la cara sur de un edificio (1 píxel = 1 unidad del mundo)."""
    w, h = max(4, int(b.x1 - b.x0)), max(4, int(b.h))
    base = _oscuro(b.color, 0.9)
    est = b.style
    if est == "rectorado":
        s = _pared(w, h, _oscuro((238, 228, 205), 0.9), rng, losas=1000)
        n, rojo = 31, (171, 36, 36)
        for i in range(0, n, 2):
            pygame.draw.rect(s, rojo, (int(i * w / n), 6, int(w / n) + 1, h - 10))
        pygame.draw.rect(s, rojo, (0, 0, w, 6))
        return s
    s = _pared(w, h, base, rng, ladrillo=est == "ladrillo")
    if est == "concreto":
        _ventanas(s, 0, w, 8, h, h, max(3, int(w / 30)), max(2, int(h / 30)), (80, 95, 115), _oscuro(base, 1.15), rng=rng)
    elif est == "ladrillo":
        _ventanas(s, 0, w, 8, h, h, max(3, int(w / 32)), max(2, int(h / 30)), (70, 85, 105), (200, 190, 175), rng=rng)
    elif est == "coliseo":
        s = _pared(w, h, _oscuro((205, 200, 190), 0.9), rng)
        _ventanas(s, 0, w, 0, h, h, 8, 1, (90, 100, 120), (220, 215, 205), rng=rng)
    elif est == "comedor":
        _ventanas(s, 0, w, 0, h, h, 7, 1, (90, 80, 70), _oscuro(base, 1.15), rng=rng)
    elif est == "biblioteca":
        _ventanas(s, 0, w, 10, h, h, 9, 2, (80, 110, 140), _oscuro(base, 1.15), rng=rng)
    elif est == "ciencias":
        for zb in (12, 48, 82):
            _ventanas(s, 6, w - 70, zb, zb + 22, h, 11, 1, (85, 100, 115), (200, 200, 195), pad=0.04, rng=rng)
    return s


def techo(b, rng, color=None):
    w, d = max(4, int(b.x1 - b.x0)), max(4, int(b.y1 - b.y0))
    col = color or _oscuro(b.color, 1.12)
    s = pygame.Surface((w, d))
    png = cargar("techo")
    if png is not None:
        mosaico(s, tenir(png, _oscuro(col, 0.92)), s.get_rect())
        pygame.draw.rect(s, _oscuro(col, 1.08), (0, 0, w, d), 3)
    else:
        s.fill(_oscuro(col, 0.92))
        pygame.draw.rect(s, _oscuro(col, 1.08), (0, 0, w, d), 3)
        s = _a_superficie(_granular(s, rng, 0.09))
    if w > 60 and d > 60:
        for _ in range(int(rng.integers(1, 3))):
            tx, ty = int(rng.uniform(15, w - 15)), int(rng.uniform(15, d - 15))
            pygame.draw.circle(s, (34, 34, 38), (tx, ty), 7)
            pygame.draw.circle(s, (60, 60, 66), (tx - 2, ty - 2), 3)
        ax, ay = int(rng.uniform(10, w - 30)), int(rng.uniform(10, d - 20))
        pygame.draw.rect(s, (175, 178, 182), (ax, ay, 18, 11))
        pygame.draw.rect(s, (120, 124, 130), (ax, ay, 18, 11), 1)
    return s


SIN_TEXTURA = ("pilar", "bodega", "copias")


def texturas_edificios(buildings):
    rng = np.random.default_rng(5)
    out = {}
    for b in buildings:
        if b.style in SIN_TEXTURA:
            continue
        sur = fachada(b, rng)
        top = None if b.style == "coliseo" else techo(b, rng, (225, 215, 195) if b.style == "rectorado" else None)
        out[id(b)] = (sur, top)
    return out
