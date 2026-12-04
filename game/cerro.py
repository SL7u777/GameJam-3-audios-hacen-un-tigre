"""Cerros al este del campus: malla de alturas hecha con ruido fractal.

Las alturas, normales y colores se calculan una sola vez con numpy. En cada cuadro se
proyectan todos los vértices visibles de golpe (también con numpy) y se pintan las
celdas de atrás hacia adelante. En las laderas bajas hay casitas, como en los cerros
de Lima, y en la cima más alta una cruz.
"""
import numpy as np
import pygame

from . import settings as S
from .engine3d import draw_box, draw_poly, wall_quad

X0, X1, Y0, Y1 = 1530, 2460, -1900, 5700
PX, PY = 50, 50
SOL = np.array((-S.LUZ_DX, -S.LUZ_DY, 0.62))
SOL /= np.linalg.norm(SOL)
CASAS = [(168, 96, 70), (180, 110, 80), (156, 88, 66), (162, 158, 150), (140, 136, 130),
         (196, 172, 104), (122, 150, 168), (184, 132, 128), (142, 160, 122), (212, 204, 184)]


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
        Z += sube * (rng.random(Z.shape) - 0.5) * 10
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
        col[:] = (196, 172, 136)
        col = _mezcla(col, (180, 138, 104), np.clip(_ruido(cx, cy, 420, rng) * 2 - 0.9, 0, 1))
        col = _mezcla(col, (146, 122, 100), np.clip(pend * 1.2 - 0.3, 0, 1))
        col = _mezcla(col, (112, 96, 84), np.clip(_ruido(cx, cy, 170, rng) * 3 - 2.0, 0, 0.7))
        col = _mezcla(col, (176, 170, 150), np.clip(1 - self.cz / 40, 0, 1) * 0.5)
        col *= (0.97 + 0.06 * rng.random(cx.shape))[..., None]
        P = np.pad(Z, 1, mode="edge")
        conc = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:]) / 4 - Z
        oclu = np.clip(1 - c(conc) / 26, 0.7, 1.12)
        luz = np.clip(n @ SOL, 0, 1)
        self.col = col * ((0.42 + 0.68 * luz) * oclu)[..., None]

        self._casas(rng, pend, pie)
        self._cruz()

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
        """Casitas en las laderas bajas, agrupadas en barrios."""
        barrio = _ruido(self.cx, self.cy, 520, rng)
        self.en_celda = {}
        ii, jj = np.nonzero((self.cz > 10) & (self.cz < 170) & (pend < 0.55) & (barrio > 0.6)
                            & (self.cy > -600) & (self.cy < 4400))
        for i, j in zip(ii, jj):
            dx = rng.uniform(-10, 10)
            for k in range(2):
                if rng.random() < 0.25:
                    continue
                w, d = rng.uniform(20, 28), rng.uniform(19, 23)
                hx = float(self.cx[i, j]) + dx + rng.uniform(-3, 3)
                hy = float(self.cy[i, j]) + (k - 0.5) * 25
                zs = [self.altura(hx + a, hy + b) for a in (-w / 2, w / 2) for b in (-d / 2, d / 2)]
                color = CASAS[int(rng.integers(len(CASAS)))]
                pisos = 1 + (rng.random() < 0.35) + (rng.random() < 0.1)
                self.en_celda.setdefault((i, j), []).append(
                    (hx - w / 2, hy - d / 2, hx + w / 2, hy + d / 2, float(min(zs) - 3), float(max(zs) + 9 * pisos), color, pisos))

    @staticmethod
    def _casa(surf, cam, casa, f):
        x0, y0, x1, y1, z0, z1, color, pisos = casa
        color = _bruma(color, f)
        vidrio = _bruma((44, 46, 54), f)
        ym, xm = (y0 + y1) / 2, (x0 + x1) / 2

        def ventanas(cara):
            for p in range(pisos):
                a, b = z1 - 9 * (pisos - p) + 3, z1 - 9 * (pisos - p) + 7
                if cara == "s":
                    draw_poly(surf, cam, wall_quad(xm - 3.5, y1 + 0.4, xm + 3.5, y1 + 0.4, a, b), vidrio)
                else:
                    x = x0 - 0.4 if cara == "w" else x1 + 0.4
                    draw_poly(surf, cam, wall_quad(x, ym + 3, x, ym - 3, a, b), vidrio)

        draw_box(surf, cam, x0, y0, x1, y1, z1 - z0, color, z0=z0,
                 side_decor=lambda s_, c_, cara: ventanas(cara), south_decor=lambda s_, c_: ventanas("s"))

    def _cruz(self):
        zona = (self.X < 1850) & (self.Y > 300) & (self.Y < 3500)
        i, j = np.unravel_index(np.argmax(np.where(zona, self.Z, -1)), self.Z.shape)
        self.cruz = (float(self.X[i, j]), float(self.Y[i, j]), float(self.Z[i, j]),
                     (min(i, self.cx.shape[0] - 1), min(j, self.cx.shape[1] - 1)))

    def _dibujar_cruz(self, surf, cam):
        x, y, z, _ = self.cruz
        blanco = (240, 238, 230)
        draw_box(surf, cam, x - 3, y - 3, x + 3, y + 3, 74, blanco, z0=z - 4)
        draw_box(surf, cam, x - 3, y - 20, x + 3, y + 20, 7, blanco, z0=z + 44)

    # ------------------------------------------------------------------
    def draw(self, surf, cam):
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
        for o in range(len(ii)):
            i, j, c = ii[o], jj[o], col[o]
            if rapido[o]:
                pygame.draw.polygon(surf, c, pts[o])
            else:
                jg = j + j0
                draw_poly(surf, cam, [(float(self.X[a, b]), float(self.Y[a, b]), float(self.Z[a, b]))
                                      for a, b in ((i, jg), (i + 1, jg), (i + 1, jg + 1), (i, jg + 1))], c)
            casas = self.en_celda.get((i, j + j0))
            if casas and (not cam.fp or prof[o] < 4 * 1100):
                for casa in casas:
                    self._casa(surf, cam, casa, bruma[o])
            if (i, j + j0) == cruz_celda:
                self._dibujar_cruz(surf, cam)
