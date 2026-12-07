"""Mapa de caminos: distancia a pie hasta Chais casilla por casilla, para que los monstruos rodeen los edificios."""
from collections import deque

from . import settings as S

CASILLA = 30
_LIBRES = {}
VECINOS = ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1))


def _libres(world):
    """Casillas por donde cabe un monstruo (se calcula una vez: el campus no cambia)."""
    clave = (S.WORLD_W, S.WORLD_H, tuple((b.x0, b.y0, b.x1, b.y1) for b in world.solids))
    if clave not in _LIBRES:
        nx, ny = S.WORLD_W // CASILLA + 1, S.WORLD_H // CASILLA + 1
        _LIBRES[clave] = (nx, ny, [not world.blocked(i * CASILLA + CASILLA / 2, j * CASILLA + CASILLA / 2, 10)
                                   for i in range(nx) for j in range(ny)])
    return _LIBRES[clave]


class Flujo:
    def __init__(self, world):
        self.nx, self.ny, self.libre = _libres(world)
        self.dist, self.meta = None, None

    def _celda(self, x, y):
        return int(x // CASILLA), int(y // CASILLA)

    def _ok(self, i, j):
        return 0 <= i < self.nx and 0 <= j < self.ny and self.libre[i * self.ny + j]

    def _paso(self, i, j, di, dj):
        """Se puede ir a la casilla vecina (en diagonal, sin cortar esquinas)."""
        if not self._ok(i + di, j + dj):
            return False
        return not (di and dj) or (self._ok(i + di, j) and self._ok(i, j + dj))

    def actualizar(self, x, y):
        i0, j0 = self._celda(x, y)
        if (i0, j0) == self.meta:
            return
        if not self._ok(i0, j0):
            cerca = [(i0 + a, j0 + b) for a in range(-3, 4) for b in range(-3, 4) if self._ok(i0 + a, j0 + b)]
            if not cerca:
                return
            i0, j0 = min(cerca, key=lambda c: (c[0] - i0) ** 2 + (c[1] - j0) ** 2)
        self.meta = self._celda(x, y)
        ny = self.ny
        dist = [-1] * (self.nx * ny)
        dist[i0 * ny + j0] = 0
        cola = deque([(i0, j0)])
        while cola:
            i, j = cola.popleft()
            d = dist[i * ny + j] + 1
            for di, dj in VECINOS:
                k = (i + di) * ny + j + dj
                if 0 <= i + di < self.nx and 0 <= j + dj < ny and dist[k] < 0 and self._paso(i, j, di, dj):
                    dist[k] = d
                    cola.append((i + di, j + dj))
        self.dist = dist

    def siguiente(self, x, y, tx, ty):
        """Punto al que conviene caminar desde (x, y) para llegar a (tx, ty)."""
        if self.dist is None:
            return tx, ty
        i, j = self._celda(x, y)
        ny = self.ny
        aqui = self.dist[i * ny + j] if 0 <= i < self.nx and 0 <= j < ny else -1
        if 0 <= aqui <= 2:
            return tx, ty
        mejor, mejor_d = None, aqui if aqui >= 0 else 1 << 30
        for di, dj in VECINOS:
            a, b = i + di, j + dj
            if not (0 <= a < self.nx and 0 <= b < ny):
                continue
            d = self.dist[a * ny + b]
            if 0 <= d < mejor_d and (aqui < 0 or self._paso(i, j, di, dj)):
                mejor, mejor_d = (a, b), d
        if mejor is None:
            return tx, ty
        return (mejor[0] + 0.5) * CASILLA, (mejor[1] + 0.5) * CASILLA
