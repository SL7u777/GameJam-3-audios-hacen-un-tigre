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
    return (n / len(tamanos) - 0.5) * S.GRANO


def _ruido_suave(w, h, celda, rng):
    """Ruido de valor interpolado: manchas grandes y suaves (rango ±0.5 por S.GRANO)."""
    g = rng.random((w // celda + 2, h // celda + 2), np.float32)
    x, y = np.arange(w, dtype=np.float32) / celda, np.arange(h, dtype=np.float32) / celda
    xi, yi = x.astype(int), y.astype(int)
    tx, ty = x - xi, y - yi
    tx, ty = (tx * tx * (3 - 2 * tx))[:, None], (ty * ty * (3 - 2 * ty))[None, :]
    a, b = g[xi][:, yi], g[xi + 1][:, yi]
    c, d = g[xi][:, yi + 1], g[xi + 1][:, yi + 1]
    arriba = a + (b - a) * tx
    return (arriba + (c + (d - c) * tx - arriba) * ty - 0.5) * S.GRANO


def _suave(m, r, pasadas=2):
    """Desenfoque de caja separable (bordes suaves de las sombras)."""
    for _ in range(pasadas):
        p = np.pad(m, ((r + 1, r), (0, 0)), mode="edge").cumsum(0)
        m = (p[2 * r + 1:] - p[:-2 * r - 1]) / (2 * r + 1)
        p = np.pad(m, ((0, 0), (r + 1, r)), mode="edge").cumsum(1)
        m = (p[:, 2 * r + 1:] - p[:, :-2 * r - 1]) / (2 * r + 1)
    return m


def sombra_poligono(x0, y0, x1, y1, z0, z1):
    """Sombra en el suelo de una caja que va de z0 a z1 (unión de sus dos tapas)."""
    ax, ay, bx, by = z0 * S.LUZ_DX, z0 * S.LUZ_DY, z1 * S.LUZ_DX, z1 * S.LUZ_DY
    return [(x0 + ax, y0 + ay), (x1 + ax, y0 + ay), (x1 + bx, y0 + by),
            (x1 + bx, y1 + by), (x0 + bx, y1 + by), (x0 + ax, y1 + ay)]


def _a_superficie(arr):
    return pygame.surfarray.make_surface(np.clip(arr, 0, 255).astype(np.uint8))


def _granular(surf, rng, amp, tamanos=(1, 2, 4)):
    arr = pygame.surfarray.array3d(surf).astype(np.float32)
    arr *= (1 + amp * 2 * _ruido(*surf.get_size(), rng, tamanos))[..., None]
    return arr


def _oscuro(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def _nubes(img, rng):
    """Nubes de algodón en el panorama (columnas = rumbo, filas = cielo, la última es el horizonte).
    Cada nube se calcula sólo en su recuadro."""
    ancho, filas = img.shape[0], img.shape[1]
    for _ in range(44):
        cx, cy = rng.uniform(0, ancho), filas - 1 - rng.uniform(50, min(filas - 20, 330))
        w = rng.uniform(40, 110)
        cols = np.arange(int(cx - w), int(cx + w) + 1)
        y0, y1 = max(0, int(cy - w * 0.45)), min(filas, int(cy + w * 0.1) + 1)
        X = cols.astype(np.float32)[:, None]
        Y = np.arange(y0, y1, dtype=np.float32)[None, :]
        m = np.zeros((len(cols), y1 - y0), bool)
        for k in range(5):
            bx = cx + (k - 2) * w * 0.22 + rng.uniform(-6, 6)
            by = cy + rng.uniform(-3, 2) - (2 - abs(k - 2)) * 4
            r = w * rng.uniform(0.16, 0.24)
            m |= ((X - bx) / r) ** 2 + ((Y - by) / (r * 0.62)) ** 2 <= 1
        m &= Y < cy + w * 0.08
        trozo = img[cols % ancho, y0:y1]
        trozo[m] = (250, 252, 255)
        trozo[m & (Y > cy - w * 0.02)] = (214, 224, 240)
        img[cols % ancho, y0:y1] = trozo


def _estrellas(img, rng):
    """Cielo nocturno: estrellas y una luna."""
    ancho, filas = img.shape[0], img.shape[1]
    for _ in range(900):
        x, y = int(rng.uniform(0, ancho)), int(rng.uniform(0, filas - 30))
        v = rng.uniform(150, 255)
        img[x, y] = (v, v, min(255, v + 20))
    cx, cy, r = int(ancho * 0.18), filas - 220, 26
    X = np.arange(cx - r, cx + r + 1)[:, None]
    Y = np.arange(cy - r, cy + r + 1)[None, :]
    luna = (X - cx) ** 2 + (Y - cy) ** 2 <= r * r
    sombra = (X - cx - 10) ** 2 + (Y - cy + 6) ** 2 <= r * r
    trozo = img[cx - r:cx + r + 1, cy - r:cy + r + 1]
    trozo[luna & ~sombra] = (250, 244, 210)
    img[cx - r:cx + r + 1, cy - r:cy + r + 1] = trozo


def _luces_ciudad(img, ciudad, alto, rng):
    """Ventanitas encendidas en la ciudad lejana."""
    for x in np.nonzero(ciudad > 2)[0][::3]:
        if rng.random() < 0.35:
            y = img.shape[1] - 1 - int(rng.uniform(1, ciudad[x] - 1))
            img[x, y] = (255, 220, 130)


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

    X0, Y0, X1, Y1 = -900, -800, 2700, 4800
    ESC = 0.5

    def __init__(self, world, cam):
        from .engine3d import Camera
        cam = Camera(cam.w, cam.h)            # la tabla de filas es de la vista en tercera persona
        base = self._hornear(world)
        self.tw, self.th = base.get_size()
        self.plano = pygame.surfarray.array2d(base).ravel()
        self._fp = None
        self.noche = getattr(world, "noche", False)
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
        if cam.fp:
            self._draw_fp(surf, cam)
            return
        ix = (self.off_x + (cam.x - self.X0) * self.ESC).astype(np.int32)
        np.clip(ix, 0, self.tw - 1, out=ix)
        iy = (self.off_y + (cam.y - self.Y0) * self.ESC).astype(np.int32)
        np.clip(iy, 0, self.th - 1, out=iy)
        pygame.surfarray.blit_array(self.chica, self.plano[ix * self.th + iy[None, :]])
        if surf.get_size() == (cam.w, cam.h):
            pygame.transform.scale(self.chica, (cam.w, cam.h), surf)
        else:
            surf.blit(pygame.transform.scale(self.chica, (cam.w, cam.h)), (0, 0))

    def _tablas_fp(self, cam):
        """Primera persona: cada píxel bajo el horizonte cae a (adelante, costado) del suelo.

        Se calcula una sola vez para todo el rango de mirar arriba/abajo: con el horizonte
        en la fila c, la fila j del suelo usa la entrada j - c - 1 y el cielo las últimas c + 1.
        """
        w2, h2 = self.chica.get_size()
        sx = np.arange(w2) * 2 + 1 - cam.cx
        sy = np.arange(h2 + 1) * 2 + 3
        adelante = (cam.focal / sy).astype(np.float32)
        costado = (sx[:, None] / sy[None, :]).astype(np.float32)
        base = int(cam.h * S.HORIZONTE / 2)
        u = np.arange(h2 + 1)[::-1]
        t = np.clip(1 - u / max(1, base), 0, 1)[:, None]
        alto, horiz = (S.CIELO_NOCHE_ALTO, S.CIELO_NOCHE) if self.noche else (S.CIELO_ALTO, S.CIELO)
        cielo = (1 - t) * np.array(alto) + t * np.array(horiz)
        self._ang = np.arctan(sx / cam.focal)
        self._pano = self._panorama(cielo)
        bruma = self.chica.map_rgb(horiz)
        franja = pygame.Surface((cam.w, 90), pygame.SRCALPHA)
        for i in range(90):
            franja.fill((*horiz, int(200 * (1 - i / 90) ** 1.6)), (0, i, cam.w, 1))
        self._fp = (cam.focal, adelante, costado, bruma, franja)

    def _panorama(self, cielo, ancho=4096):
        """Horizonte lejano en 360°: cerros al norte y al sur, ciudad hacia el mar (oeste).

        Columna = rumbo (0 norte, pi/2 este); fila = cielo de arriba al horizonte.
        """
        rng = np.random.default_rng(12)
        az = np.arange(ancho) * math.tau / ancho
        filas = len(cielo)

        def ondas(n, base):
            v = np.zeros(ancho)
            for k in range(n):
                f = rng.uniform(2, 14) * (k + 1)
                v += rng.uniform(0.4, 1) / (k + 1) * np.sin(az * f + rng.uniform(0, math.tau))
            return base + v

        cerca = lambda centro, ancho_: np.clip(1 - np.abs((az - centro + math.pi) % math.tau - math.pi) / ancho_, 0, 1)
        lejos = np.clip(ondas(5, 0.6), 0, None) * (16 * cerca(0.0, 1.3) + 22 * cerca(math.pi * 0.9, 1.1) + 6)
        medio = np.clip(ondas(6, 0.2), 0, None) * (10 * cerca(math.pi * 0.05, 0.9) + 12 * cerca(math.pi, 0.8))
        ciudad = np.zeros(ancho)
        i = 0
        while i < ancho:
            w = int(rng.integers(6, 26))
            h = rng.choice((2, 3, 4, 5, 6, 8, 12), p=(0.15, 0.2, 0.2, 0.17, 0.13, 0.1, 0.05))
            ciudad[i:i + w] = h
            i += w + int(rng.integers(0, 4))
        ciudad *= 0.25 + 0.75 * (cerca(math.pi * 1.5, 1.2) + cerca(math.pi, 0.5)).clip(0, 1)
        img = np.repeat(cielo[None].astype(np.float32), ancho, axis=0)
        alto = filas - 1 - np.arange(filas)
        pie = np.clip((alto + 1) / 9, 0, 1)[None, :, None]
        colores = ((24, 26, 52), (30, 28, 48), (36, 38, 62)) if self.noche else             ((128, 150, 204), (156, 142, 150), (152, 166, 196))
        if self.noche:
            _estrellas(img, rng)
        for capa, color, k in zip((lejos, medio, ciudad), colores, (0.7, 0.8, 0.75)):
            m = (alto[None, :] < capa[:, None])[..., None] * pie * k
            img = img * (1 - m) + np.array(color, np.float32) * m
        if self.noche:
            _luces_ciudad(img, ciudad, alto, rng)
        else:
            _nubes(img, rng)
        return self._mapear(np.clip(img, 0, 255))

    def _mapear(self, img):
        """RGB (n, m, 3) a enteros con el formato de self.chica."""
        sup = pygame.Surface((img.shape[0], img.shape[1]), 0, self.chica)
        pygame.surfarray.blit_array(sup, img.astype(np.uint8))
        return pygame.surfarray.array2d(sup).astype(self.plano.dtype)

    def _draw_fp(self, surf, cam):
        if self._fp is None or self._fp[0] != cam.focal:
            self._tablas_fp(cam)
        _, adelante, costado, bruma, franja = self._fp
        h2 = self.chica.get_height()
        j0 = min(max(int(cam.cy) // 2 + 1, 1), h2 - 1)
        adelante, costado = adelante[:h2 - j0], costado[:, :h2 - j0]
        rumbo = math.atan2(cam.ry, cam.rx)
        cols = ((rumbo + self._ang) * (self._pano.shape[0] / math.tau)).astype(np.int32) % self._pano.shape[0]
        cielo = self._pano[cols, -j0:]
        d = adelante * cam.z
        lat = costado * cam.z
        wx = cam.x + lat * cam.rx + d[None, :] * cam.fx
        wy = cam.y + lat * cam.ry + d[None, :] * cam.fy
        ix = ((wx - self.X0) * self.ESC).astype(np.int32)
        iy = ((wy - self.Y0) * self.ESC).astype(np.int32)
        fuera = (ix < 0) | (ix >= self.tw) | (iy < 0) | (iy >= self.th) | (d[None, :] > S.VISTA_FP)
        np.clip(ix, 0, self.tw - 1, out=ix)
        np.clip(iy, 0, self.th - 1, out=iy)
        suelo = self.plano[ix * self.th + iy]
        suelo[fuera] = bruma
        pygame.surfarray.blit_array(self.chica, np.concatenate([cielo, suelo], axis=1))
        pygame.transform.scale(self.chica, (cam.w, cam.h), surf)
        surf.blit(franja, (0, int(cam.cy)))

    # ------------------------------------------------------------------
    def _hornear(self, world):
        from . import canchas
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

        # Barrios de alrededor: calles de asfalto y una vereda alrededor de cada manzana
        pinta(R(150, self.Y0, 1560, 104), (112, 110, 108), "asfalto")
        pinta(R(-900, 3900, 1560, self.Y1), (112, 110, 108), "asfalto")
        pygame.draw.rect(s, (175, 172, 165), R(150, 96, 1560, 104))
        pygame.draw.rect(s, S.GUINDA_DARK, R(150, 104, 1560, 120))
        for xx in range(150, 1540, 60):
            pygame.draw.rect(s, (240, 240, 230), R(xx, 60, xx + 30, 64))
            pygame.draw.rect(s, (240, 240, 230), R(xx, 4318, xx + 30, 4322))
        for yy in range(self.Y0, self.Y1, 60):
            pygame.draw.rect(s, (240, 240, 230), R(-377, yy, -373, yy + 30))
        for x0, y0, x1, y1, _, _ in world.ciudad.manzanas:
            pinta(R(x0 - 9, y0 - 9, x1 + 9, y1 + 9), (196, 192, 182), "vereda")

        for g in GRASS:
            x0, y0, x1, y1 = min(g[0], g[2]), min(g[1], g[3]), max(g[0], g[2]), max(g[1], g[3])
            r = R(x0, y0, x1, y1)
            pinta(r, S.CESPED, "pasto")
            for i, v in enumerate((205, 228)):
                for borde in ((r.x + i, r.y, 1, r.h), (r.right - 1 - i, r.y, 1, r.h),
                              (r.x, r.y + i, r.w, 1), (r.x, r.bottom - 1 - i, r.w, 1)):
                    s.fill((v, v, v), borde, special_flags=pygame.BLEND_RGB_MULT)
            pygame.draw.rect(s, (196, 192, 182), r.inflate(2, 2), 1)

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

        canchas.pintar(s, R, P, k)
        self._sendas(s, world, R, pinta)

        # Pistas con sardinel, línea central y cruces peatonales
        for x0, y0, x1, y1 in ROADS:
            pinta(R(x0 - 8, y0 - 8, x1 + 8, y1 + 8), (205, 200, 190), "vereda")
        for x0, y0, x1, y1 in ROADS:
            pinta(R(x0, y0, x1, y1), S.PISTA, "asfalto")
        for road in ROADS:
            self._desgaste(s, road, R, P, rng)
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
        arr *= (1 + 0.13 * _ruido_suave(W, H, 70, rng) + 0.06 * _ruido_suave(W, H, 16, rng))[..., None]
        arr *= 1 - self._sombras(world, W, H, P, k)[..., None] * np.array(S.SOMBRA_TINTE, np.float32)
        return _a_superficie(arr).convert() if pygame.display.get_surface() else _a_superficie(arr)

    def _sombras(self, world, W, H, P, k):
        """Sombras de borde nítido (estilo cel) de edificios y árboles + oscurecido al pie de las paredes."""
        sol, pie = pygame.Surface((W, H)), pygame.Surface((W, H))
        cajas, copas = world.sombras()
        for x0, y0, x1, y1, z0, z1 in cajas:
            pygame.draw.polygon(sol, (255, 0, 0), [P(*p) for p in sombra_poligono(x0, y0, x1, y1, z0, z1)])
            if z0 == 0:
                a, b = P(x0 - 5, y0 - 5), P(x1 + 5, y1 + 5)
                pygame.draw.rect(pie, (255, 0, 0), (a, (b[0] - a[0], b[1] - a[1])))
        for x, y, r, z in copas:
            pygame.draw.line(sol, (255, 0, 0), P(x, y), P(x + z * 0.6 * S.LUZ_DX, y + z * 0.6 * S.LUZ_DY), 2)
            pygame.draw.circle(sol, (255, 0, 0), P(x + z * S.LUZ_DX, y + z * S.LUZ_DY), int(r * k))
            pygame.draw.circle(pie, (255, 0, 0), P(x, y), int(r * 0.6 * k))
        sol = (pygame.surfarray.array_red(sol) > 127).astype(np.float32)
        pie = (pygame.surfarray.array_red(pie) > 127).astype(np.float32)
        return np.maximum(0.38 * sol, 0.14 * pie)

    def _sendas(self, s, world, R, pinta):
        """Caminos de concreto desde la puerta de cada edificio hasta la pista más cercana."""
        from .world import ROADS
        for b in world.buildings:
            if b.style not in PUERTA:
                continue
            px, py = b.x0 + (b.x1 - b.x0) * PUERTA[b.style], b.y1 + 14
            d, qx, qy = min((math.hypot(min(max(px, x0), x1) - px, min(max(py, y0), y1) - py),
                             min(max(px, x0), x1), min(max(py, y0), y1)) for x0, y0, x1, y1 in ROADS)
            if d < 6 or d > 330:
                continue
            tramos = [(px - 9, min(py, qy), px + 9, max(py, qy)),
                      (min(px, qx) - 9, qy - 9, max(px, qx) + 9, qy + 9)]
            otros = [o for o in world.buildings if o is not b]
            if any(o.x0 - 4 < tx1 and tx0 < o.x1 + 4 and o.y0 - 4 < ty1 and ty0 < o.y1 + 4
                   for o in otros for tx0, ty0, tx1, ty1 in tramos if tx1 - tx0 > 18 or ty1 - ty0 > 18):
                continue
            for tx0, ty0, tx1, ty1 in tramos:
                if tx1 - tx0 > 18 or ty1 - ty0 > 18:
                    r = R(tx0, ty0, tx1, ty1)
                    pinta(r, (205, 200, 190), "vereda")
                    pygame.draw.rect(s, (168, 162, 150), r, 1)

    def _desgaste(self, s, road, R, P, rng):
        """Huellas de llantas, parches, rajaduras y buzones en una pista."""
        x0, y0, x1, y1 = road
        vertical = (y1 - y0) > (x1 - x0)
        c = (x0 + x1) / 2 if vertical else (y0 + y1) / 2
        mult = lambda r, v: s.fill((v, v, v), r, special_flags=pygame.BLEND_RGB_MULT)
        for off in (-31, -14, 14, 31):
            mult(R(c + off - 3, y0, c + off + 3, y1) if vertical else R(x0, c + off - 3, x1, c + off + 3), 238)
        area = (x1 - x0) * (y1 - y0)
        for _ in range(int(area / 45000) + 1):
            pw, ph = rng.uniform(30, 70), rng.uniform(18, 40)
            if vertical:
                pw, ph = ph, pw
            px, py = rng.uniform(x0 + 4, max(x0 + 5, x1 - pw - 4)), rng.uniform(y0 + 4, max(y0 + 5, y1 - ph - 4))
            r = R(px, py, px + pw, py + ph)
            mult(r, int(rng.choice([222, 236])))
            pygame.draw.rect(s, (82, 82, 86), r, 1)
        for _ in range(int(area / 26000) + 1):
            x, y = P(rng.uniform(x0 + 6, x1 - 6), rng.uniform(y0 + 6, y1 - 6))
            pts = [(x, y)]
            for _ in range(int(rng.integers(3, 7))):
                x, y = x + int(rng.integers(-3, 4)), y + int(rng.integers(-3, 4))
                pts.append((x, y))
            pygame.draw.lines(s, (66, 66, 70), False, pts)
        largo = (y1 - y0) if vertical else (x1 - x0)
        for t in np.arange(140, largo - 60, 330):
            q = P(c + 22, y0 + t) if vertical else P(x0 + t, c + 22)
            pygame.draw.circle(s, (72, 72, 76), q, 4)
            pygame.draw.circle(s, (104, 104, 108), q, 3)
            pygame.draw.line(s, (72, 72, 76), (q[0] - 2, q[1]), (q[0] + 2, q[1]))
            pygame.draw.line(s, (72, 72, 76), (q[0], q[1] - 2), (q[0], q[1] + 2))


# ----------------------------------------------------------------------------
# Fachadas y techos
# ----------------------------------------------------------------------------
def _ventanas(s, x0, x1, z0, z1, alto, cols, filas, vidrio, marco, pad=0.18, rng=None):
    """Ventanas estilo anime: mitad de arriba refleja el cielo, abajo oscura, brillos diagonales y parteluz."""
    w = (x1 - x0) / cols
    hg = (z1 - z0) / filas
    claro = tuple(int(v * 0.4 + c * 0.6) for v, c in zip(vidrio, (176, 214, 242)))
    oscuro = _oscuro(vidrio, 0.85)
    for c in range(cols):
        for f in range(filas):
            a = int(x0 + c * w + w * pad)
            b = int(x0 + (c + 1) * w - w * pad)
            lo = z0 + f * hg + hg * pad * 1.4
            hi = z0 + (f + 1) * hg - hg * pad
            top, bot = int(alto - hi), int(alto - lo)
            if b - a < 2 or bot - top < 2:
                continue
            h = bot - top
            pygame.draw.rect(s, marco, (a - 1, top - 1, b - a + 2, h + 2))
            s.fill(claro, (a, top, b - a, max(1, int(h * 0.45))))
            s.fill(oscuro, (a, top + int(h * 0.45), b - a, h - int(h * 0.45)))
            for yy in range(top, bot):
                for off in (1, 4):
                    xx = a + off + int((bot - yy) * 0.8)
                    if a <= xx < b:
                        s.set_at((xx, yy), (240, 248, 255))
            if b - a > 12:
                pygame.draw.line(s, marco, ((a + b) // 2, top), ((a + b) // 2, bot - 1))
            pygame.draw.line(s, _oscuro(marco, 0.5), (a - 1, bot + 1), (b, bot + 1))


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


# posición de la puerta en la fachada sur (fracción del ancho)
PUERTA = {"concreto": 0.5, "ladrillo": 0.5, "biblioteca": 0.5, "comedor": 0.875, "coliseo": 0.5}
AZOTEA = ("concreto", "ladrillo", "biblioteca", "ciencias", "rectorado", "comedor")
TANQUE = (34, 34, 38)


def _remates(s, limpia, base, puerta=None, ancho=26):
    """Zócalo, cornisa y puerta de entrada sobre una fachada ya pintada."""
    w, h = s.get_size()
    if puerta is not None:
        alto = min(28, h // 3)
        px = int(w * puerta) - ancho // 2
        hueco = pygame.Rect(px - 6, h - alto - 12, ancho + 12, alto + 12)
        s.blit(limpia, hueco, hueco)
        pygame.draw.rect(s, (44, 50, 60), (px, h - alto, ancho, alto))
        for xx in range(px + 4, px + ancho - 2, 3):
            s.set_at((xx, h - alto + 3 + (xx - px) // 2), (110, 125, 145))
        pygame.draw.line(s, (120, 125, 135), (px + ancho // 2, h - alto), (px + ancho // 2, h - 1))
        pygame.draw.rect(s, _oscuro(base, 0.65), (px - 1, h - alto - 1, ancho + 2, alto + 1), 1)
        pygame.draw.rect(s, _oscuro(base, 1.2), (px - 8, h - alto - 7, ancho + 16, 4))
        pygame.draw.line(s, _oscuro(base, 0.55), (px - 8, h - alto - 3), (px + ancho + 7, h - alto - 3))
    s.fill(_oscuro(base, 0.7), (0, h - 7, w, 7))
    pygame.draw.line(s, _oscuro(base, 1.1), (0, h - 8), (w, h - 8))
    pygame.draw.rect(s, _oscuro(base, 1.16), (0, 0, w, 4))
    pygame.draw.line(s, _oscuro(base, 0.68), (0, 4), (w, 4))


def fachada(b, rng, ancho=None, puerta=True):
    """Textura de la cara sur de un edificio (1 píxel = 1 unidad del mundo).

    Con ancho se hace la de un costado: mismo estilo, sin puerta.
    """
    w, h = max(4, int(ancho or (b.x1 - b.x0))), max(4, int(b.h))
    base = _oscuro(b.color, 0.9)
    est = b.style
    if est == "rectorado":
        s = _pared(w, h, _oscuro((238, 228, 205), 0.9), rng, losas=1000)
        n, rojo = (31 if ancho is None else max(3, int(w / 18.7)) | 1), (171, 36, 36)
        for i in range(0, n, 2):
            pygame.draw.rect(s, rojo, (int(i * w / n), 6, int(w / n) + 1, h - 10))
        pygame.draw.rect(s, rojo, (0, 0, w, 6))
        s.fill(_oscuro(rojo, 0.7), (0, h - 5, w, 5))
        return s
    if est in ("bodega", "copias"):
        return _pared(w, h, base, rng, losas=1000)
    if est == "coliseo":
        base = _oscuro((205, 200, 190), 0.9)
    s = _pared(w, h, base, rng, ladrillo=est == "ladrillo")
    limpia = s.copy()
    if est == "concreto":
        _ventanas(s, 0, w, 8, h, h, max(3, int(w / 30)), max(2, int(h / 30)), (80, 95, 115), _oscuro(base, 1.15), rng=rng)
    elif est == "ladrillo":
        _ventanas(s, 0, w, 8, h, h, max(3, int(w / 32)), max(2, int(h / 30)), (70, 85, 105), (200, 190, 175), rng=rng)
    elif est == "coliseo":
        _ventanas(s, 0, w, 0, h, h, 8, 1, (90, 100, 120), (220, 215, 205), rng=rng)
    elif est == "comedor":
        _ventanas(s, 0, w, 0, h, h, 7, 1, (90, 80, 70), _oscuro(base, 1.15), rng=rng)
    elif est == "biblioteca":
        _ventanas(s, 0, w, 10, h, h, 9, 2, (80, 110, 140), _oscuro(base, 1.15), rng=rng)
    elif est == "ciencias":
        for zb in (12, 48, 82):
            _ventanas(s, 6, w - (70 if ancho is None else 6), zb, zb + 22, h, max(2, int(w / 33)), 1,
                      (85, 100, 115), (200, 200, 195), pad=0.04, rng=rng)
    _remates(s, limpia, base, PUERTA.get(est) if puerta else None, 40 if est in ("comedor", "coliseo") else 26)
    return s


def azotea(b, rng):
    """Caseta de escalera y tanques de agua sobre el techo (coordenadas del mundo)."""
    if b.style not in AZOTEA or b.x1 - b.x0 < 120:
        return None
    x0, y0, x1 = b.x0 + 14, b.y0 + 14, b.x1 - 14
    if b.style == "ciencias":
        x1 = b.x1 - 95
    elif b.style == "rectorado":
        x1 = (b.x0 + b.x1) / 2 - 100
    out = {"casetas": [], "tanques": []}
    if b.style == "comedor":
        cx = x1 - 30
        out["tanques"] = [(cx, y0 + 12, 8, 0, 15), (cx - 20, y0 + 12, 8, 0, 15)]
        return out
    oeste = rng.random() < 0.5
    cw, cd, ch = 34, 26, 20
    cx0 = x0 if oeste else x1 - cw
    out["casetas"].append((cx0, y0, cx0 + cw, y0 + cd, ch))
    out["tanques"].append((cx0 + cw / 2 + rng.uniform(-5, 5), y0 + cd / 2, 7, ch, 13))
    tx = cx0 + cw + 14 if oeste else cx0 - 14
    for i in range(int(rng.integers(1, 3))):
        out["tanques"].append((tx + (i * 19 if oeste else -i * 19), y0 + 10, 7.5, 0, 15))
    return out


def techo(b, rng, color=None):
    w, d = max(4, int(b.x1 - b.x0)), max(4, int(b.y1 - b.y0))
    col = color or _oscuro(b.color, 1.12)
    borde = col
    if b.style == "ladrillo":          # techo de concreto con parapeto de ladrillo
        col, borde = (198, 192, 182), _oscuro(b.color, 1.05)
    s = pygame.Surface((w, d))
    png = cargar("techo")
    if png is not None:
        mosaico(s, tenir(png, _oscuro(col, 0.92)), s.get_rect())
        arr = pygame.surfarray.array3d(s).astype(np.float32)
    else:
        s.fill(_oscuro(col, 0.92))
        arr = _granular(s, rng, 0.09)
    arr *= (1 + 0.2 * _ruido_suave(w, d, 22, rng))[..., None]
    for _ in range(int(rng.integers(2, 5))):
        pw, pd = int(rng.uniform(18, max(19, w * 0.3))), int(rng.uniform(12, max(13, d * 0.3)))
        px, py = int(rng.uniform(6, max(7, w - pw - 6))), int(rng.uniform(6, max(7, d - pd - 6)))
        arr[px:px + pw, py:py + pd] *= rng.uniform(0.9, 1.06)
    s = _a_superficie(arr)

    sombra = pygame.Surface((w, d))
    sombra.fill((255, 255, 255))
    gris = (172, 172, 180)
    L = lambda x, y: (x - b.x0, y - b.y0)
    ocupado = []
    az = b.extra.get("azotea")
    if az:
        for x0, y0, x1, y1, hh in az["casetas"]:
            pygame.draw.polygon(sombra, gris, [L(*p) for p in sombra_poligono(x0, y0, x1, y1, 0, hh)])
            ocupado.append(pygame.Rect(L(x0 - 6, y0 - 6), (x1 - x0 + 12, y1 - y0 + 12)))
        for x, y, r, z0, hh in az["tanques"]:
            for i in range(6):
                z = z0 + hh * i / 5
                pygame.draw.circle(sombra, gris, L(x + z * S.LUZ_DX, y + z * S.LUZ_DY), int(r))
            ocupado.append(pygame.Rect(L(x - r - 4, y - r - 4), (2 * r + 8, 2 * r + 8)))
    cosas = []
    if w > 60 and d > 60:
        for _ in range(int(rng.integers(2, 4 + w // 120))):
            tipo = rng.choice(["aire", "aire", "luz", "tubo"])
            rw, rd = {"aire": (16, 11), "luz": (22, 14), "tubo": (6, 6)}[tipo]
            for _ in range(15):
                r = pygame.Rect(int(rng.uniform(10, w - 10 - rw)), int(rng.uniform(10, d - 10 - rd)), rw, rd)
                if not any(r.inflate(10, 10).colliderect(o) for o in ocupado):
                    break
            else:
                continue
            ocupado.append(r)
            cosas.append((tipo, r))
            alto = {"aire": 8, "luz": 3, "tubo": 10}[tipo]
            pygame.draw.polygon(sombra, gris, sombra_poligono(r.x, r.y, r.right, r.bottom, 0, alto))
    s.blit(sombra, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    for tipo, r in cosas:
        if tipo == "aire":
            pygame.draw.rect(s, (188, 190, 195), r)
            for gx in range(r.x + r.w // 2 + 1, r.right - 1, 2):
                pygame.draw.line(s, (150, 153, 160), (gx, r.y + 2), (gx, r.bottom - 3))
            pygame.draw.circle(s, (70, 72, 78), (r.x + r.w // 4 + 1, r.centery), 3)
            pygame.draw.rect(s, (118, 122, 130), r, 1)
        elif tipo == "luz":
            pygame.draw.rect(s, (205, 205, 210), r)
            pygame.draw.rect(s, (92, 122, 148), r.inflate(-4, -4))
            pygame.draw.line(s, (170, 196, 216), (r.x + 4, r.bottom - 4), (r.x + 9, r.y + 2))
        else:
            pygame.draw.circle(s, (48, 48, 54), r.center, 3)
            pygame.draw.circle(s, (90, 90, 98), (r.centerx - 1, r.centery - 1), 1)

    pygame.draw.rect(s, _oscuro(borde, 1.15), (0, 0, w, d), 4)
    pygame.draw.rect(s, _oscuro(borde, 0.72), (0, 0, w, d), 1)
    for i, v in enumerate((150, 178, 204, 228)):
        s.fill((v, v, v), (4 + i, 4, 1, d - 8), special_flags=pygame.BLEND_RGB_MULT)
        s.fill((v, v, v), (4, 4 + i, w - 8, 1), special_flags=pygame.BLEND_RGB_MULT)
    return s


def gradas(b, rng):
    """Techo de una tribuna: escalones de concreto con asientos guinda."""
    w, d = max(4, int(b.x1 - b.x0)), max(4, int(b.y1 - b.y0))
    s = pygame.Surface((w, d))
    base, paso = (172, 172, 178), 5
    for x in range(w):
        k = 0.7 if x % paso == 0 else 0.94 + 0.1 * (x % paso) / paso
        pygame.draw.line(s, _oscuro(base, k), (x, 0), (x, d))
    for x in range(2, w - 2, paso * 2):
        for y in range(3, d - 3, 4):
            if rng.random() < 0.85:
                s.fill((150, 32, 46) if rng.random() < 0.7 else (225, 222, 215), (x, y, 2, 2))
    externo = 0 if b.x0 < 445 else w - 3
    s.fill((92, 92, 98), (externo, 0, 3, d))
    return _a_superficie(_granular(s, rng, 0.05))


def calamina(b, rng):
    """Techo de calamina galvanizada con óxido (quioscos)."""
    w, d = max(4, int(b.x1 - b.x0)), max(4, int(b.y1 - b.y0))
    x = np.arange(w)
    arr = np.empty((w, d, 3), np.float32)
    arr[:] = (172, 176, 182)
    arr *= (1 + 0.12 * np.where(x % 4 < 2, 1.0, -1.0))[:, None, None]
    oxido = np.clip(_ruido_suave(w, d, 10, rng) * 3 - 0.4, 0, 1)[..., None]
    arr = arr * (1 - oxido) + np.array((150, 92, 62), np.float32) * oxido
    arr[:, ::26] *= 0.8
    s = _a_superficie(_granular(_a_superficie(arr), rng, 0.04))
    pygame.draw.rect(s, (110, 112, 118), (0, 0, w, d), 1)
    return s


SIN_TEXTURA = ("pilar",)


def texturas_edificios(buildings):
    rng = np.random.default_rng(5)
    out = {}
    for b in buildings:
        if b.style in SIN_TEXTURA:
            continue
        b.extra["azotea"] = azotea(b, rng)
        sur = fachada(b, rng)
        if b.style == "coliseo":
            top = None
        elif b.style == "tribuna":
            top = gradas(b, rng)
        elif b.style in ("bodega", "copias"):
            top = calamina(b, rng)
        else:
            top = techo(b, rng, (225, 215, 195) if b.style == "rectorado" else None)
        out[id(b)] = (sur, top)
    return out


def _tono(s, k):
    s = s.copy()
    v = int(255 * k)
    s.fill((v, v, v), special_flags=pygame.BLEND_MULT)
    return s


def texturas_lados(buildings, tex):
    """Caras norte, oeste y este para primera persona, con la luz de draw_box."""
    rng = np.random.default_rng(9)
    out = {}
    for b in buildings:
        if id(b) not in tex:
            continue
        lado = fachada(b, rng, ancho=b.y1 - b.y0, puerta=False)
        out[id(b)] = (_tono(tex[id(b)][0], 0.89), _tono(lado, 0.95), _tono(lado, 0.67))
    return out
