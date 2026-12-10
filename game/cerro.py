"""Cerros al este del campus: malla de alturas hecha con ruido fractal.

Las alturas, normales y colores se calculan una sola vez con numpy. En cada cuadro se
proyectan todos los vértices visibles de golpe (también con numpy) y se pintan las
celdas de atrás hacia adelante. En las laderas bajas hay casitas, como en los cerros
de Lima, y en la cima más alta una cruz.
"""
import numpy as np
import pygame

from . import settings as S
from .engine3d import draw_box, draw_poly
from .textures import grado, grado_color

X0, X1, Y0, Y1 = 1530, 2460, -1900, 5700
PX, PY = 25, 25
SOL = np.array((-S.LUZ_DX, -S.LUZ_DY, 0.62))
SOL /= np.linalg.norm(SOL)
CASAS = [(168, 96, 70), (180, 110, 80), (156, 88, 66), (162, 158, 150), (140, 136, 130),
         (196, 172, 104), (122, 150, 168), (184, 132, 128), (142, 160, 122), (212, 204, 184),
         (232, 150, 64), (86, 168, 200), (222, 94, 116), (240, 208, 82), (126, 190, 118), (170, 120, 200)]
SOMBRA_CERRO = (92, 80, 132)
TECHO_CASA = (150, 140, 130)
CASAS = [grado_color(c) for c in CASAS]                 # las laderas en sombra se van al azul-violeta
CALIDA = (255, 200, 110)


def _ruido(X, Y, celda, rng):
    """Ruido de valor suave en las coordenadas X, Y (rango 0..1)."""
    g = rng.random((int((X1 - X0) / celda) + 3, int((Y1 - Y0) / celda) + 3))
    u, v = (X - X0) / celda, (Y - Y0) / celda
    i, j = u.astype(int), v.astype(int)
    fu, fv = u - i, v - j
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    a, b, c, d = g[i, j], g[i + 1, j], g[i, j + 1], g[i + 1, j + 1]
    return a + (b - a) * fu + (c - a) * fv + (a - b - c + d) * fu * fv


def _paso(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def _bruma(color, f):
    return tuple(int(c + (h - c) * f) for c, h in zip(color, S.CIELO))


def _mezcla(a, b, t):
    return a + (np.array(b, np.float32) - a) * t[..., None]


# ---------------------------------------------------------------- relieve con textura (tercera persona)


class Cerro:
    def __init__(self, seed=23):
        rng = np.random.default_rng(seed)
        xs, ys = np.arange(X0, X1 + 1, PX, dtype=np.float32), np.arange(Y0, Y1 + 1, PY, dtype=np.float32)
        X, Y = np.meshgrid(xs, ys, indexing="ij")
        pie = 1560 + 75 * _paso(3020, 3220, Y) * (1 - _paso(3700, 3900, Y))
        sube = _paso(0, 1, (X - pie) / 240)
        fondo = 0.72 + 0.28 * _paso(1800, 2350, X)
        masa = 0.5 + 0.5 * _ruido(X, Y, 1150, rng)
        cresta, amp, total = 0.0, 1.0, 0.0
        for celda in (600, 300, 150, 80):
            cresta = cresta + amp * (1 - np.abs(2 * _ruido(X, Y, celda, rng) - 1)) ** 2
            total += amp
            amp *= 0.5
        cresta /= total
        Z = sube * fondo * (70 + 400 * masa * (0.2 + 0.8 * cresta))
        Z += sube * (_ruido(X, Y, 70, rng) - 0.5) * 9                 # lomitas suaves, sin picos sueltos
        self.X, self.Y, self.Z = X, Y, Z.astype(np.float32)

        # por celda: centro, normal, pendiente y color con luz del sol
        c = lambda A: (A[:-1, :-1] + A[1:, :-1] + A[1:, 1:] + A[:-1, 1:]) / 4
        self.cx, self.cy, self.cz = c(X), c(Y), c(Z)
        gx = ((Z[1:, :-1] + Z[1:, 1:]) - (Z[:-1, :-1] + Z[:-1, 1:])) / (2 * PX)
        gy = ((Z[:-1, 1:] + Z[1:, 1:]) - (Z[:-1, :-1] + Z[1:, :-1])) / (2 * PY)
        n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        self.n = n
        pend = np.hypot(gx, gy)
        cx, cy = self.cx, self.cy
        col = np.empty(cx.shape + (3,), np.float32)
        col[:] = (154, 144, 132)                                           # roca gris parda, como el cerro de la UNI
        col = _mezcla(col, (178, 166, 148), np.clip(_ruido(cx, cy, 420, rng) * 2 - 0.9, 0, 1))   # polvo claro
        col = _mezcla(col, (120, 110, 104), np.clip(pend * 1.2 - 0.3, 0, 1))
        col = _mezcla(col, (100, 92, 88), np.clip(_ruido(cx, cy, 170, rng) * 3 - 2.0, 0, 0.7))
        col = _mezcla(col, (176, 168, 152), np.clip(1 - self.cz / 40, 0, 1) * 0.5)
        surco = np.clip(np.sin(cy / 19 + _ruido(cx, cy, 240, rng) * 7) * 1.6 - 0.5, 0, 1) * np.clip(pend * 2.2, 0, 1)
        col *= (1 - 0.2 * surco)[..., None]                                   # surcos de erosión ladera abajo
        P = np.pad(Z, 1, mode="edge")
        conc = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4 - Z
        oclu = np.clip(1 - c(conc) / 26, 0.7, 1.12)
        gvx, gvy = np.gradient(Z, PX, axis=0), np.gradient(Z, PY, axis=1)
        nv = np.stack([-gvx, -gvy, np.ones_like(gvx)], -1)
        nv /= np.linalg.norm(nv, axis=-1, keepdims=True)
        luz = c(np.clip(nv @ SOL, 0, 1))                                     # luz suavizada entre celdas vecinas
        vetas = np.clip(np.sin(self.cz / 11 + _ruido(cx, cy, 200, rng) * 8) * 2 - 1.2, 0, 1) * np.clip(pend * 2, 0, 1)
        col = _mezcla(col, (128, 104, 92), vetas * 0.6)                       # vetas de roca en lo empinado
        col = _mezcla(col, (150, 150, 118), np.clip(_ruido(cx, cy, 90, rng) * 4 - 3.2, 0, 0.5))   # matorral seco
        col = col * ((0.5 + 0.62 * luz) * oclu)[..., None]
        self.col = _mezcla(col, SOMBRA_CERRO, np.clip(0.55 - luz, 0, 0.55) * 0.7)
        self.col = np.where(luz[..., None] > 0.5, self.col * np.array((1.04, 1.0, 0.95), np.float32), self.col)
        for _ in range(2):                               # colores suaves entre celdas vecinas: sin facetas
            P = np.pad(self.col, ((1, 1), (1, 1), (0, 0)), mode="edge")
            self.col = (P[1:-1, 1:-1] * 4 + P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 8
        self.col = grado(self.col)

        self._casas(rng, pend, pie)
        self._preparar_casas()
        self._cruz()
        self._escaleras(rng)
        self._zigzag()
        self.noche, self.luces = False, []

    # ------------------------------------------------------------------
    def altura(self, x, y):
        u, v = (x - X0) / PX, (y - Y0) / PY
        i, j = int(u), int(v)
        if not (0 <= i < self.Z.shape[0] - 1 and 0 <= j < self.Z.shape[1] - 1):
            return 0.0
        fu, fv = u - i, v - j
        Z = self.Z
        return float(Z[i, j] * (1 - fu) * (1 - fv) + Z[i + 1, j] * fu * (1 - fv)
                     + Z[i, j + 1] * (1 - fu) * fv + Z[i + 1, j + 1] * fu * fv)

    def _casas(self, rng, pend, pie):
        """Unas pocas casas en la ladera, a escala de verdad (cada piso más alto que Chais)."""
        self.en_celda = {}
        ii, jj = np.nonzero((self.cz > 18) & (self.cz < 80) & (pend < 0.4) & (self.cy > 3050) & (self.cy < 3500))
        puestas = []
        for k in rng.permutation(len(ii)):
            i, j = ii[k], jj[k]
            x, y = float(self.cx[i, j]), float(self.cy[i, j])
            if any(abs(x - a) < 160 and abs(y - b) < 260 for a, b in puestas):
                continue
            puestas.append((x, y))
            w, d = rng.uniform(70, 95), rng.uniform(55, 70)
            pisos = 1 + (rng.random() < 0.45)
            zs = [self.altura(x + a, y + b) for a in (0, d) for b in (-w / 2, w / 2)]
            casa = (x, y - w / 2, x + d, y + w / 2, min(zs) - 4, max(zs) + 58 * pisos,
                    CASAS[int(rng.integers(len(CASAS)))], pisos, True, [rng.random() < 0.6 for _ in range(pisos)],
                    rng.random() < 0.5)
            self.en_celda.setdefault((int(i), int(j)), []).append(casa)
            if len(puestas) >= 2:
                break

    def _preparar_casas(self):
        """Esquinas (8 por casa) para proyectarlas todas juntas y colores ya sombreados."""
        casas = [c for lista in self.en_celda.values() for c in lista]
        self.num = {id(c): k for k, c in enumerate(casas)}
        esq = np.zeros((len(casas), 8, 3), np.float32)
        self.colores = []
        for k, (x0, y0, x1, y1, z0, z1, color, *_ ) in enumerate(casas):
            for a, x in enumerate((x0, x1)):
                for b, y in enumerate((y0, y1)):
                    for c, z in enumerate((z0, z1)):
                        esq[k, a * 4 + b * 2 + c] = (x, y, z)
            techo = tuple(int(t * 0.6 + c * 0.4) for t, c in zip(TECHO_CASA, color))
            self.colores.append((color, tuple(int(c * 0.78) for c in color), tuple(int(c * 0.7) for c in color),
                                 tuple(int(c * 0.45) for c in color), techo))
        self.esquinas = esq

    def _proyectar_casas(self, cam, ids):
        e = self.esquinas[ids]
        dx, dy, dz = e[..., 0] - cam.x, e[..., 1] - cam.y, e[..., 2] * cam.zk - cam.z
        xc = dx * cam.rx + dy * cam.ry
        yc = dx * cam.ux + dy * cam.uy + dz * cam.uz
        zc = np.maximum(dx * cam.fx + dy * cam.fy + dz * cam.fz, S.CAM_NEAR)
        k = cam.focal / zc
        return np.stack([cam.cx + xc * k, cam.cy - yc * k], -1).tolist()

    def _casa_rapida(self, surf, cam, casa, pts):
        """La misma casa con las esquinas ya proyectadas (tercera persona)."""
        x0, y0, x1, y1, z0, z1, color, pisos, tanque, prendidas, ropa = casa
        frente, sur, norte, borde, techo = self.colores[self.num[id(casa)]]
        P = lambda *ix: [pts[i] for i in ix]
        if cam.x < x0:
            sc = P(0, 2, 3, 1)
            pygame.draw.polygon(surf, frente, sc)
            pygame.draw.polygon(surf, borde, sc, 1)
            self._ventanas(surf, sc, pisos, prendidas, 0.0)
        if cam.y > y1:
            sc = P(2, 6, 7, 3)
            pygame.draw.polygon(surf, sur, sc)
            pygame.draw.polygon(surf, borde, sc, 1)
        elif cam.y < y0:
            sc = P(4, 0, 1, 5)
            pygame.draw.polygon(surf, norte, sc)
            pygame.draw.polygon(surf, borde, sc, 1)
        sc = P(1, 5, 7, 3)
        pygame.draw.polygon(surf, techo, sc)
        pygame.draw.polygon(surf, borde, sc, 1)
        if tanque:
            (ax, ay), (bx, by) = pts[5], pts[7]
            mx, my = (ax + bx) / 2, (ay + by) / 2
            r = max(1, int(abs(by - ay) * 0.18))
            pygame.draw.rect(surf, (36, 36, 40), (mx - r - 2, my - 2 * r, 2 * r, 2 * r))
        if ropa:
            (ax, ay), (bx, by) = pts[1], pts[3]
            pygame.draw.line(surf, (60, 60, 66), (ax, ay - 4), (bx, by - 4))
            for t, c in ((0.3, (230, 70, 90)), (0.6, (70, 130, 220))):
                pygame.draw.rect(surf, c, (ax + (bx - ax) * t - 1, ay + (by - ay) * t - 4, 3, 3))


    def _zigzag(self):
        """La escalera principal: sube en zigzag desde el pie hasta la cruz, con faroles."""
        cx, cy, cz, _ = self.cruz
        pts, y, k = [], cy, 0
        x = 1560.0
        while x < cx - 8:
            pts.append((x, y, self.altura(x, y) + 1))
            x += 22
            y = cy + (34 if k % 2 else -34)
            k += 1
        pts.append((cx - 4, cy, cz + 1))
        for k in range(len(pts) - 1):
            celda = (int((pts[k][0] - X0) / PX), int((pts[k][1] - Y0) / PY))
            self.tramos.setdefault(celda, []).append((pts[k], pts[k + 1], None, k % 2 == 0))




    def _escaleras(self, rng):
        self.tramos = {}

    def _tramos(self, surf, cam, celda, lista=None):
        """Escalera de concreto: banda con peldaños, baranda y (de noche) faroles."""
        for p, q, _, farol in (lista if lista is not None else self.tramos.get(celda, ())):
            a, b = cam.project(*p), cam.project(*q)
            if not (a and b):
                continue
            ancho = max(3, int(10 * a[2]))
            pygame.draw.line(surf, (126, 120, 112), a[:2], b[:2], ancho + 2)
            pygame.draw.line(surf, (210, 204, 192), a[:2], b[:2], ancho)
            dx, dy = b[0] - a[0], b[1] - a[1]
            n = max(1.0, (dx * dx + dy * dy) ** 0.5)
            px, py = -dy / n * ancho / 2, dx / n * ancho / 2
            for t in np.linspace(0.1, 0.9, 7):
                x, y = a[0] + dx * t, a[1] + dy * t
                pygame.draw.line(surf, (160, 154, 144), (x - px, y - py), (x + px, y + py))
            alto = 5 * a[2]
            pygame.draw.line(surf, (78, 78, 86), (a[0] + px, a[1] + py - alto), (b[0] + px, b[1] + py - alto))
            if farol:
                pygame.draw.line(surf, (70, 70, 76), (a[0] - px, a[1] - py), (a[0] - px, a[1] - py - 12 * a[2]))
                if self.noche:
                    self.luces.append((a[0] - px, a[1] - py - 12 * a[2], 18 * a[2] + 5, CALIDA))

    def _casa(self, surf, cam, casa, f):
        """Una casa de la terraza: fachada al oeste (la que mira al campus), costado sur y techo."""
        x0, y0, x1, y1, z0, z1, color, pisos, tanque, prendidas, ropa = casa
        caras = []
        if cam.x < x0:
            caras.append(([(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], 1.0, True))
        if cam.y > y1:
            caras.append(([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], 0.78, False))
        elif cam.y < y0:
            caras.append(([(x1, y0, z0), (x0, y0, z0), (x0, y0, z1), (x1, y0, z1)], 0.7, False))
        borde = _bruma(tuple(int(c * 0.45) for c in color), f)
        for pts, luz, frente in caras:
            sc = cam.poly(pts)
            if len(sc) < 3:
                continue
            pygame.draw.polygon(surf, _bruma(tuple(min(255, int(c * luz)) for c in color), f), sc)
            pygame.draw.polygon(surf, borde, sc, 1)
            if frente and len(sc) == 4:
                self._ventanas(surf, sc, pisos, prendidas, f)
        tope = cam.poly([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
        if len(tope) >= 3:
            pygame.draw.polygon(surf, _bruma(tuple(int(t * 0.6 + c * 0.4) for t, c in zip(TECHO_CASA, color)), f), tope)
            pygame.draw.polygon(surf, borde, tope, 1)
        if tanque:
            q = cam.project(x1 - 5, (y0 + y1) / 2, z1)
            if q:
                r = max(1, int(3.2 * q[2]))
                pygame.draw.rect(surf, (36, 36, 40), (q[0] - r, q[1] - 2 * r, 2 * r, 2 * r))
        if ropa:
            a, b = cam.project(x0 + 4, y0 + 2, z1 + 6), cam.project(x0 + 4, y1 - 2, z1 + 6)
            if a and b:
                pygame.draw.line(surf, (60, 60, 66), a[:2], b[:2])
                for t, c in ((0.3, (230, 70, 90)), (0.6, (70, 130, 220))):
                    pygame.draw.rect(surf, c, (a[0] + (b[0] - a[0]) * t - 1, a[1] + (b[1] - a[1]) * t, 3, 3))

    def _ventanas(self, surf, sc, pisos, prendidas, f):
        """Una ventana por piso en la fachada (interpolando las esquinas de la cara en pantalla)."""
        (ax, ay), (bx, by), (cx, cy), (dx, dy) = sc        # abajo-izq, abajo-der, arriba-der, arriba-izq

        def punto(u, v):
            x0, y0 = ax + (bx - ax) * u, ay + (by - ay) * u
            x1, y1 = dx + (cx - dx) * u, dy + (cy - dy) * u
            return x0 + (x1 - x0) * v, y0 + (y1 - y0) * v

        huecos = ((0.12, 0.3), (0.41, 0.59), (0.7, 0.88)) if abs(bx - ax) + abs(by - ay) > 30 else ((0.35, 0.65),)
        for p in range(pisos):
            v0, v1 = (p + 0.35) / pisos, (p + 0.75) / pisos
            prendida = prendidas[p] and self.noche
            for u0, u1 in huecos:
                q = [punto(u0, v0), punto(u1, v0), punto(u1, v1), punto(u0, v1)]
                pygame.draw.polygon(surf, CALIDA if prendida else _bruma((44, 46, 58), f), q)
                pygame.draw.polygon(surf, (230, 228, 220), q, 1)
                if prendida:
                    mx, my = sum(x for x, _ in q) / 4, sum(y for _, y in q) / 4
                    self.luces.append((mx, my, 10 + abs(bx - ax) * 0.2, CALIDA))

    def _cruz(self):
        zona = (self.X < 1850) & (self.Y > 300) & (self.Y < 3500)
        i, j = np.unravel_index(np.argmax(np.where(zona, self.Z, -1)), self.Z.shape)
        self.cruz = (float(self.X[i, j]), float(self.Y[i, j]), float(self.Z[i, j]),
                     (min(i, self.cx.shape[0] - 1), min(j, self.cx.shape[1] - 1)))

    def _dibujar_cruz(self, surf, cam):
        x, y, z, _ = self.cruz
        if self.noche:
            q = cam.project(x, y, z + 50)
            if q:
                self.luces.append((q[0], q[1], 60 * q[2] + 10, (255, 250, 230)))
        blanco = (240, 238, 230)
        draw_box(surf, cam, x - 3, y - 3, x + 3, y + 3, 74, blanco, z0=z - 4)
        draw_box(surf, cam, x - 3, y - 20, x + 3, y + 20, 7, blanco, z0=z + 44)

    # ------------------------------------------------------------------
    def terraza(self, X, Y):
        """En qué terraza cae cada punto (0 = el llano del campus)."""
        u = np.clip((X - X0) / PX, 0, self.Z.shape[0] - 1.001)
        v = np.clip((Y - Y0) / PY, 0, self.Z.shape[1] - 1.001)
        i, j = u.astype(np.int64), v.astype(np.int64)
        fu, fv = u - i, v - j
        Z = self.Z
        z = (Z[i, j] * (1 - fu) * (1 - fv) + Z[i + 1, j] * fu * (1 - fv) + Z[i, j + 1] * (1 - fu) * fv
             + Z[i + 1, j + 1] * fu * fv)
        z = np.where(X < X0, 0.0, z) + (7 * np.sin(X / 37.0) + 6 * np.sin(Y / 23.0 + X / 51.0)) * (z > 20)   # bordes irregulares
        return np.where(z > 8, ((z - 8) // S.TERRAZA_ALTO + 1).astype(np.int16), 0).astype(np.int16)

    def draw(self, surf, cam):
        if not cam.fp:                       # en tercera persona el cerro son las terrazas pintadas en el suelo
            return
        if cam.fp:
            ya, yb = cam.y - S.VISTA_FP - 200, cam.y + S.VISTA_FP + 200
        else:
            ya, yb = cam.ty - 1500, cam.ty + 700
        nj = self.Z.shape[1]
        j0 = max(0, int((ya - Y0) / PY))
        j1 = min(nj - 1, int((yb - Y0) / PY) + 1)
        if j1 - j0 < 1:
            return
        X, Y, Z = self.X[:, j0:j1 + 1], self.Y[:, j0:j1 + 1], self.Z[:, j0:j1 + 1]
        dx, dy, dz = X - cam.x, Y - cam.y, Z * cam.zk - cam.z
        xc = dx * cam.rx + dy * cam.ry
        yc = dx * cam.ux + dy * cam.uy + dz * cam.uz
        zc = dx * cam.fx + dy * cam.fy + dz * cam.fz
        ok = zc > S.CAM_NEAR
        k = cam.focal / np.where(ok, zc, 1.0)
        sx, sy = cam.cx + xc * k, cam.cy - yc * k
        q = lambda A: (A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:])
        oks, sxs, sys_ = q(ok), q(sx), q(sy)
        todos = oks[0] & oks[1] & oks[2] & oks[3]
        alguno = oks[0] | oks[1] | oks[2] | oks[3]
        mx, Mx = np.minimum.reduce(sxs), np.maximum.reduce(sxs)
        my, My = np.minimum.reduce(sys_), np.maximum.reduce(sys_)
        en_pantalla = (Mx > -2) & (mx < cam.w + 2) & (My > -2) & (my < cam.h + 2)
        cx, cy, cz = self.cx[:, j0:j1], self.cy[:, j0:j1], self.cz[:, j0:j1]
        n = self.n[:, j0:j1]
        de_frente = (n[..., 0] * (cam.x - cx) + n[..., 1] * (cam.y - cy) + n[..., 2] * (cam.z / cam.zk - cz)) > 0
        vis = alguno & (en_pantalla | ~todos) & de_frente
        if cam.fp:
            vis &= np.hypot(cx - cam.x, cy - cam.y) < S.VISTA_FP + 150
        ii, jj = np.nonzero(vis)
        if not len(ii):
            return
        prof = (q(zc)[0] + q(zc)[1] + q(zc)[2] + q(zc)[3])[ii, jj]
        orden = np.argsort(-prof)
        col = self.col[:, j0:j1][ii, jj]
        if self.noche:                                   # luz de luna: la silueta azul del cerro se lee
            col = col * np.array((1.25, 1.35, 2.1), np.float32) + 12
        bruma = np.zeros(len(ii))
        if cam.fp:
            d = np.hypot(cx[ii, jj] - cam.x, cy[ii, jj] - cam.y)
            bruma = np.clip((d - 250) / (S.VISTA_FP - 250), 0, 1) ** 0.8 * 0.88
            col = col * (1 - bruma[:, None]) + np.array(S.CIELO, np.float32) * bruma[:, None]
        col = np.clip(col, 0, 255).astype(np.int32)[orden].tolist()
        pts = np.stack([np.stack([sxs[v][ii, jj], sys_[v][ii, jj]], -1) for v in range(4)], 1)[orden].tolist()
        rapido = todos[ii, jj][orden].tolist()
        ii, jj, prof, bruma = ii[orden].tolist(), jj[orden].tolist(), prof[orden].tolist(), bruma[orden].tolist()
        cruz_celda = self.cruz[3]
        rapidas = {}
        if not cam.fp:
            lista = [c for o in range(len(ii)) for c in self.en_celda.get((ii[o], jj[o] + j0), ())]
            if lista:
                esq = self._proyectar_casas(cam, [self.num[id(c)] for c in lista])
                rapidas = {id(c): p for c, p in zip(lista, esq)}
        for o in range(len(ii)):
            i, j, c = ii[o], jj[o], col[o]
            if rapido[o]:
                pygame.draw.polygon(surf, c, pts[o])
            else:
                jg = j + j0
                draw_poly(surf, cam, [(float(self.X[a, b]), float(self.Y[a, b]), float(self.Z[a, b]))
                                      for a, b in ((i, jg), (i + 1, jg), (i + 1, jg + 1), (i, jg + 1))], c)
            self._tramos(surf, cam, (i, j + j0))
            casas = self.en_celda.get((i, j + j0))
            if casas and (not cam.fp or prof[o] < 4 * 1100):
                for casa in casas:
                    if id(casa) in rapidas:
                        self._casa_rapida(surf, cam, casa, rapidas[id(casa)])
                    else:
                        self._casa(surf, cam, casa, bruma[o])
            if (i, j + j0) == cruz_celda:
                self._dibujar_cruz(surf, cam)
