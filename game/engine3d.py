"""Mini motor 3D por software sobre pygame.

No usa OpenGL: proyecta puntos 3D con una cámara en perspectiva, recorta
polígonos contra el plano cercano y los dibuja con el algoritmo del pintor
(lo lejano primero). Así el campus se ve en 3D y el juego corre en cualquier
PC que tenga pygame.

Convención de coordenadas del mundo:
    x -> este, y -> sur (como en un mapa en pantalla), z -> arriba.
En tercera persona la cámara se ubica al sur del objetivo mirando al norte, así
el norte del mapa queda arriba en la pantalla y coincide con el minimapa 2D. En
primera persona va a la altura de los ojos y gira con Chais.
"""
import math

import pygame

from . import settings as S


def shade(color, k):
    """Oscurece/aclara un color RGB multiplicándolo por k."""
    return (
        max(0, min(255, int(color[0] * k))),
        max(0, min(255, int(color[1] * k))),
        max(0, min(255, int(color[2] * k))),
    )


class Camera:
    """Cámara en perspectiva: inclinada mirando al norte (tercera persona) o a la altura
    de los ojos con giro libre (primera persona)."""

    def __init__(self, width, height):
        self.w, self.h = width, height
        self.cx, self.cy = width / 2, height * 0.5
        self.focal = S.CAM_FOCAL
        self.pitch_tp = math.atan2(S.CAM_HEIGHT, S.CAM_BACK)
        self.fp = False
        self.zk = 1.0                 # en primera persona los edificios se estiran hacia arriba
        self._orientar(0.0, self.pitch_tp)
        self.x = self.y = 0.0
        self.z = S.CAM_HEIGHT
        self.cerca = 1e9
        self.tx = self.ty = 0.0
        self.shake = 0.0

    def _orientar(self, yaw, pitch):
        """yaw = 0 mira al norte; pitch = cuánto mira hacia abajo."""
        self.yaw = yaw
        s, c = math.sin(yaw), math.cos(yaw)
        sp, cp = math.sin(pitch), math.cos(pitch)
        self.rx, self.ry = c, s                                  # derecha
        self.fx, self.fy, self.fz = s * cp, -c * cp, -sp        # adelante
        self.ux, self.uy, self.uz = s * sp, -c * sp, cp         # arriba

    # ------------------------------------------------------------------
    def look_at(self, tx, ty):
        if self.fp or self.yaw:
            self.fp = False
            self.zk = 1.0
            self.cy = self.h * 0.5
            self._orientar(0.0, self.pitch_tp)
        self.tx, self.ty = tx, ty
        self.x = tx
        self.y = ty + S.CAM_BACK
        self.z = S.CAM_HEIGHT

    def primera(self, x, y, yaw, z=S.OJO, mirar=0.0):
        """Cámara en los ojos de Chais; el horizonte va algo arriba del centro.
        Mirar arriba/abajo corre el horizonte (cizalla vertical, como los FPS clásicos):
        así el suelo y las paredes siguen derechos."""
        self.fp = True
        self.zk = S.ALTURA_FP
        self.cy = 2 * round((self.h * S.HORIZONTE + mirar) / 2)
        self._orientar(yaw, 0.0)
        self.x, self.y, self.z = x, y, z
        self.tx, self.ty = x + self.fx * 400, y + self.fy * 400

    def orden(self, x, y):
        """Clave del pintor: en tercera persona basta la y; en primera, la distancia."""
        if x is None or not self.fp:
            return y
        return -((x - self.x) ** 2 + (y - self.y) ** 2)

    def to_cam(self, x, y, z):
        dx, dy, dz = x - self.x, y - self.y, z * self.zk - self.z
        return (dx * self.rx + dy * self.ry,
                dx * self.ux + dy * self.uy + dz * self.uz,
                dx * self.fx + dy * self.fy + dz * self.fz)

    def depth(self, x, y, z=0.0):
        return (x - self.x) * self.fx + (y - self.y) * self.fy + (z * self.zk - self.z) * self.fz

    def _screen(self, xc, yc, zc):
        k = self.focal / zc
        return (self.cx + xc * k, self.cy - yc * k)

    def project(self, x, y, z=0.0):
        """Devuelve (sx, sy, escala) o None si el punto está detrás."""
        xc, yc, zc = self.to_cam(x, y, z)
        if zc < S.CAM_NEAR:
            return None
        k = self.focal / zc
        return (self.cx + xc * k, self.cy - yc * k, k)

    def project_sprite(self, x, y, h):
        """Punto a la altura h de un sprite (los sprites no se estiran en primera persona)."""
        return self.project(x, y, h / self.zk)

    def poly(self, pts3d):
        """Proyecta un polígono 3D recortándolo contra el plano cercano."""
        px, py, pz, zk = self.x, self.y, self.z, self.zk
        rx, ry, ux, uy, uz, fx, fy, fz = self.rx, self.ry, self.ux, self.uy, self.uz, self.fx, self.fy, self.fz
        cam = []
        for x, y, z in pts3d:                       # to_cam en línea: es lo que más se llama al dibujar
            dx, dy, dz = x - px, y - py, z * zk - pz
            cam.append((dx * rx + dy * ry, dx * ux + dy * uy + dz * uz, dx * fx + dy * fy + dz * fz))
        self.cerca = min(c[2] for c in cam)
        if self.cerca >= S.CAM_NEAR:
            f, cx, cy = self.focal, self.cx, self.cy
            return [(cx + a * f / c, cy - b * f / c) for a, b, c in cam]
        clipped = []
        n = len(cam)
        for i in range(n):
            a, b = cam[i], cam[(i + 1) % n]
            a_in, b_in = a[2] >= S.CAM_NEAR, b[2] >= S.CAM_NEAR
            if a_in:
                clipped.append(a)
            if a_in != b_in:
                t = (S.CAM_NEAR - a[2]) / (b[2] - a[2])
                clipped.append(tuple(a[j] + (b[j] - a[j]) * t for j in range(3)))
        if len(clipped) < 3:
            return []
        return [self._screen(*c) for c in clipped]

    def unproject_ground(self, sx, sy):
        """Punto del suelo (z=0) que se ve en el píxel (sx, sy)."""
        xs = (sx - self.cx) / self.focal
        ys = -(sy - self.cy) / self.focal
        dx = xs * self.rx + ys * self.ux + self.fx
        dy = xs * self.ry + ys * self.uy + self.fy
        dz = ys * self.uz + self.fz
        if dz >= -1e-6:
            return None
        t = -self.z / dz
        return (self.x + dx * t, self.y + dy * t)

    def delante(self, x, y, margen=120.0):
        """En primera persona: ¿(x, y) puede caer en el campo de visión? (descarta lo que queda detrás o a los lados)."""
        if not self.fp:
            return True
        dx, dy = x - self.x, y - self.y
        d = dx * self.fx + dy * self.fy
        if d < -margen:
            return False
        return abs(dx * self.rx + dy * self.ry) < max(d, 0.0) * self.w / (2 * self.focal) + margen

    def on_screen(self, sx, sy, margin=80):
        return -margin < sx < self.w + margin and -margin < sy < self.h + margin


def _cruza(ax, ay, bx, by, caja):
    """¿El segmento a→b atraviesa el rectángulo (x0, y0, x1, y1)? (Liang-Barsky)"""
    x0, y0, x1, y1 = caja
    t0, t1 = 0.0, 1.0
    dx, dy = bx - ax, by - ay
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if p == 0:
            if q < 0:
                return False
            continue
        t = q / p
        if p < 0:
            if t > t1:
                return False
            t0 = max(t0, t)
        else:
            if t < t0:
                return False
            t1 = min(t1, t)
    return t0 < t1 and t0 < 0.97


def ordenar_pintor(items, cam):
    """Ordena (x, y, [caja,] dibujar) de lo lejano a lo cercano.

    En primera persona la distancia al punto más cercano de un edificio largo
    falla con quien está parado frente a su pared: por eso un personaje va detrás
    de un edificio sólo si la línea de vista hacia él atraviesa ese edificio.
    """
    if not cam.fp:
        items.sort(key=lambda t: cam.orden(t[0], t[1]))
        return
    cajas = [(cam.orden(t[0], t[1]), t[2]) for t in items if len(t) == 4]
    ox, oy = cam.x, cam.y

    def clave(t):
        k = cam.orden(t[0], t[1])
        if len(t) == 4 or t[0] is None:
            return (k, 0, 0.0)
        tx, ty = t[0], t[1]
        x0, x1 = (ox, tx) if ox < tx else (tx, ox)
        y0, y1 = (oy, ty) if oy < ty else (ty, oy)
        tapan = [kb for kb, c in cajas                 # descarte rápido por caja envolvente antes de Liang-Barsky
                 if c[0] <= x1 and c[2] >= x0 and c[1] <= y1 and c[3] >= y0 and _cruza(ox, oy, tx, ty, c)]
        return (max(tapan), -1, k) if tapan else (1e18, 0, k)

    items.sort(key=clave)


# ----------------------------------------------------------------------------
# Primitivas de dibujo
# ----------------------------------------------------------------------------
def recorta(pts, w, h, m=60):
    """Recorta un polígono 2D al rectángulo de pantalla (Sutherland-Hodgman).

    Un polígono que casi toca el plano cercano se proyecta con coordenadas
    gigantes, y rellenarlo así cuesta milisegundos aunque no se vea.
    """
    for eje, lim, menor in ((0, -m, False), (0, w + m, True), (1, -m, False), (1, h + m, True)):
        fuera = (lambda p: p[eje] > lim) if menor else (lambda p: p[eje] < lim)
        nuevo = []
        for i, a in enumerate(pts):
            b = pts[i - 1]
            if not fuera(a):
                if fuera(b):
                    t = (lim - b[eje]) / (a[eje] - b[eje])
                    nuevo.append((b[0] + (a[0] - b[0]) * t, b[1] + (a[1] - b[1]) * t))
                nuevo.append(a)
            elif not fuera(b):
                t = (lim - b[eje]) / (a[eje] - b[eje])
                nuevo.append((b[0] + (a[0] - b[0]) * t, b[1] + (a[1] - b[1]) * t))
        pts = nuevo
        if not pts:
            break
    return pts


def draw_poly(surf, cam, pts3d, color, outline=None):
    pts = cam.poly(pts3d)
    if cam.cerca < 300 and pts:
        pts = recorta(pts, cam.w, cam.h)
    if len(pts) >= 3:
        pygame.draw.polygon(surf, color, pts)
        if outline:
            pygame.draw.polygon(surf, outline, pts, 2)
    return pts


def wall_quad(x0, y0, x1, y1, z0, z1):
    """Cuadrilátero vertical entre dos puntos del suelo."""
    return [(x0, y0, z0), (x1, y1, z0), (x1, y1, z1), (x0, y0, z1)]


def tex_plane(surf, cam, tex, a, b, c):
    """Pega una textura en un plano cuyas filas se ven horizontales en pantalla.

    a = esquina inferior izquierda, b = inferior derecha, c = superior izquierda.
    Sirve para la cara sur de los edificios (filas = z constante) y para los
    techos (filas = y constante). Se dibuja por franjas: en cada franja la
    escala casi no cambia, así que basta un escalado normal por franja.
    """
    tw, th = tex.get_size()
    ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
    pa, pc = cam.project(*a), cam.project(*c)
    if not pa or not pc:
        return False
    n = max(1, min(48, int(abs(pa[1] - pc[1]) / 5) + 1))
    izq, der = [], []
    for i in range(n + 1):
        v = i / n
        p = (a[0] + vx * v, a[1] + vy * v, a[2] + vz * v)
        l = cam.project(*p)
        r = cam.project(p[0] + ux, p[1] + uy, p[2] + uz)
        if not l or not r:
            return False
        izq.append(l)
        der.append(r)
    for i in range(n):
        y_a, y_b = izq[i][1], izq[i + 1][1]
        top, bot = int(min(y_a, y_b)), int(math.ceil(max(y_a, y_b)))
        if bot < 0 or top > cam.h:
            continue
        xl = (izq[i][0] + izq[i + 1][0]) / 2
        xr = (der[i][0] + der[i + 1][0]) / 2
        if xr <= xl or xr < 0 or xl > cam.w:
            continue
        r0 = int((1 - (i + 1) / n) * th)
        r1 = max(r0 + 1, min(th, int(math.ceil((1 - i / n) * th))))
        span = xr - xl
        u0 = max(0.0, -xl / span)
        u1 = min(1.0, (cam.w - xl) / span)
        c0 = min(tw - 1, int(u0 * tw))
        c1 = max(c0 + 1, min(tw, int(math.ceil(u1 * tw))))
        dx0 = xl + c0 / tw * span
        dw = int(math.ceil((c1 - c0) / tw * span)) + 1
        if dw > 6000:
            continue
        tira = pygame.transform.scale(tex.subsurface((c0, r0, c1 - c0, r1 - r0)), (dw, bot - top + 1))
        surf.blit(tira, (int(dx0), top))
    return True


def tex_muro(surf, cam, tex, a, b, z0, z1):
    """Textura en una pared vertical vista en primera persona.

    Sin inclinación de cámara las verticales se ven verticales, así que la pared
    se pega por columnas (como en los juegos de rayos de los 90): cada columna
    es un escalado normal y la perspectiva sale de proyectar sus bordes.
    """
    tw, th = tex.get_size()
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    da, db = cam.depth(ax, ay), cam.depth(bx, by)
    cerca = S.CAM_NEAR * 1.5
    if da < cerca and db < cerca:
        return
    u0, u1 = 0.0, 1.0
    if da < cerca:
        u0 = (cerca - da) / (db - da)
    elif db < cerca:
        u1 = (cerca - da) / (db - da)
    col = []
    pa = cam.project(ax + (bx - ax) * u0, ay + (by - ay) * u0, z0)
    pb = cam.project(ax + (bx - ax) * u1, ay + (by - ay) * u1, z0)
    if not pa or not pb:
        return
    n = max(1, min(110, int(abs(pb[0] - pa[0]) / 4) + 1))
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        x, y = ax + (bx - ax) * u, ay + (by - ay) * u
        lo, hi = cam.project(x, y, z0), cam.project(x, y, z1)
        if not lo or not hi:
            return
        col.append((lo[0], lo[1], hi[1], u))
    for (xa, boa, toa, ua), (xb, bob, tob, ub) in zip(col, col[1:]):
        if xb < xa:
            xa, xb, ua, ub = xb, xa, ub, ua
        if xb < 0 or xa > cam.w or xb - xa < 0.5:
            continue
        top, bot = max(toa, tob), min(boa, bob)
        alto = bot - top
        if alto < 1 or bot < 0 or top > cam.h:
            continue
        v0, v1 = max(0.0, -top / alto), min(1.0, (cam.h - top) / alto)
        r0 = min(th - 1, int(v0 * th))
        r1 = max(r0 + 1, min(th, int(math.ceil(v1 * th))))
        c0 = min(tw - 1, int(ua * tw))
        c1 = max(c0 + 1, min(tw, int(math.ceil(ub * tw))))
        y0 = top + r0 / th * alto
        hh = int(math.ceil((r1 - r0) / th * alto)) + 1
        if hh > 3 * cam.h:
            continue
        tira = pygame.transform.scale(tex.subsurface((c0, r0, c1 - c0, r1 - r0)), (int(xb) - int(xa) + 1, hh))
        surf.blit(tira, (int(xa), int(y0)))


LADO = {"w": 0.86, "e": 0.6}


def draw_tank(surf, cam, x, y, z0, r, h, color):
    """Tanque cilíndrico de azotea (los negros típicos de Lima)."""
    n = 8
    frente = [math.pi * i / n for i in range(n + 1)]
    lado = [(x + r * math.cos(a), y + r * math.sin(a)) for a in frente]
    draw_poly(surf, cam, [(px, py, z0) for px, py in lado] + [(px, py, z0 + h) for px, py in reversed(lado)],
              shade(color, 0.85), shade(color, 0.45))
    a, b = cam.project(x - r * 0.7, y + r * 0.7, z0 + 1), cam.project(x - r * 0.7, y + r * 0.7, z0 + h - 1)
    if a and b:
        pygame.draw.line(surf, shade(color, 1.9), a[:2], b[:2])
    if cam.z <= (z0 + h) * cam.zk:
        return
    tapa = [(x + r * math.cos(math.tau * i / 12), y + r * math.sin(math.tau * i / 12), z0 + h) for i in range(12)]
    draw_poly(surf, cam, tapa, shade(color, 1.25))
    c = cam.project(x, y, z0 + h)
    if c:
        pygame.draw.circle(surf, shade(color, 0.7), c[:2], max(1, int(r * 0.4 * c[2])))


def _cara_tex(surf, cam, quad, color, line, tex, a, b, z0, z1):
    """Cara lateral con textura pegada por columnas (sólo en primera persona)."""
    pts = draw_poly(surf, cam, quad, color)
    tex_muro(surf, cam, tex, a, b, z0, z1)
    if line and len(pts) > 2:
        pygame.draw.polygon(surf, line, pts, 2)


def draw_box(surf, cam, x0, y0, x1, y1, h, color, top=None, z0=0.0, south_decor=None,
             side_decor=None, outline=True, tex=None, tex_top=None, lados=None):
    """Caja alineada a los ejes. Dibuja sólo las caras visibles.

    south_decor(surf, cam) se llama después de pintar la cara sur para
    añadir ventanas, franjas, letreros, etc. tex / tex_top son texturas
    opcionales para la cara sur y el techo; lados = (norte, oeste, este)
    reemplaza a side_decor en primera persona.
    """
    line = shade(color, 0.3) if outline else None
    z1 = z0 + h
    lados = lados if cam.fp else None
    # cara oeste (iluminada) / este (en sombra), según de qué lado está la cámara
    if cam.x < x0:
        if lados:
            _cara_tex(surf, cam, wall_quad(x0, y1, x0, y0, z0, z1), shade(color, LADO["w"]), line,
                      lados[1], (x0, y0), (x0, y1), z0, z1)
        else:
            draw_poly(surf, cam, wall_quad(x0, y1, x0, y0, z0, z1), shade(color, LADO["w"]), line)
            if side_decor:
                side_decor(surf, cam, "w")
    elif cam.x > x1:
        if lados:
            _cara_tex(surf, cam, wall_quad(x1, y0, x1, y1, z0, z1), shade(color, LADO["e"]), line,
                      lados[2], (x1, y1), (x1, y0), z0, z1)
        else:
            draw_poly(surf, cam, wall_quad(x1, y0, x1, y1, z0, z1), shade(color, LADO["e"]), line)
            if side_decor:
                side_decor(surf, cam, "e")
    # cara sur (la que mira a la cámara)
    if cam.y > y1:
        pts = draw_poly(surf, cam, wall_quad(x0, y1, x1, y1, z0, z1), shade(color, 0.9))
        if tex is not None and cam.fp:
            tex_muro(surf, cam, tex, (x0, y1), (x1, y1), z0, z1)
        elif tex is not None:
            tex_plane(surf, cam, tex, (x0, y1, z0), (x1, y1, z0), (x0, y1, z1))
        if line and len(pts) > 2:
            pygame.draw.polygon(surf, line, pts, 2)
        if south_decor:
            south_decor(surf, cam)
    elif cam.y < y0:
        if lados:
            _cara_tex(surf, cam, wall_quad(x1, y0, x0, y0, z0, z1), shade(color, 0.8), line,
                      lados[0], (x1, y0), (x0, y0), z0, z1)
        else:
            draw_poly(surf, cam, wall_quad(x1, y0, x0, y0, z0, z1), shade(color, 0.8), line)
    # techo (sólo si la cámara está más arriba)
    if cam.z <= z1 * cam.zk:
        return
    pts = draw_poly(surf, cam, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
                    top or shade(color, 1.12))
    if tex_top is not None:
        tex_plane(surf, cam, tex_top, (x0, y1, z1), (x1, y1, z1), (x0, y0, z1))
    if line and len(pts) > 2:
        pygame.draw.polygon(surf, line, pts, 2)


def windows_south(surf, cam, x0, x1, y, z0, z1, cols, rows, color, pad=0.18):
    """Rejilla de ventanas pintada sobre una cara sur."""
    w = (x1 - x0) / cols
    hgt = (z1 - z0) / rows
    for c in range(cols):
        for r in range(rows):
            a = x0 + c * w + w * pad
            b = x0 + (c + 1) * w - w * pad
            lo = z0 + r * hgt + hgt * pad * 1.4
            hi = z0 + (r + 1) * hgt - hgt * pad
            draw_poly(surf, cam, wall_quad(a, y + 0.5, b, y + 0.5, lo, hi), color)


_ESCALADOS = {}          # sprites ya escalados: evita reescalar lo mismo cada cuadro


def blit_billboard(surf, cam, image, x, y, z=0.0, world_h=None, anchor="bottom", cache=False, pivote=None):
    """Dibuja un sprite parado en (x, y, z) escalado por la perspectiva.

    world_h: alto del sprite en unidades del mundo.
    pivote: punto de la imagen (en sus píxeles) que va sobre (x, y, z), en vez del ancla.
    Devuelve el rect en pantalla o None.
    """
    p = cam.project(x, y, z)
    if not p:
        return None
    sx, sy, k = p
    wh = world_h or image.get_height()
    hpx = max(2, int(wh * k))
    if cache and hpx > 60:                   # grandes: el tamaño va de 3 en 3 px para reusar el escalado
        hpx -= hpx % 3
    wpx = max(2, int(image.get_width() * hpx / image.get_height()))
    if not cam.on_screen(sx, sy, max(wpx, hpx)):
        return None
    if wpx * hpx > 900 * 900:
        return _blit_recortado(surf, image, sx, sy, wpx, hpx, anchor, pivote)
    if cache:                                # solo para sprites fijos (no imágenes temporales)
        clave = (image, wpx, hpx)
        img = _ESCALADOS.get(clave)
        if img is None:
            if len(_ESCALADOS) > 1500:             # se van los más viejos; los de esta escena se quedan
                for viejo in list(_ESCALADOS)[:750]:
                    del _ESCALADOS[viejo]
            img = _ESCALADOS[clave] = pygame.transform.scale(image, (wpx, hpx))
    else:
        img = pygame.transform.scale(image, (wpx, hpx))
    rect = img.get_rect()
    if pivote:
        rect.topleft = (int(sx - pivote[0] * wpx / image.get_width()), int(sy - pivote[1] * hpx / image.get_height()))
    elif anchor == "bottom":
        rect.midbottom = (int(sx), int(sy))
    else:
        rect.center = (int(sx), int(sy))
    surf.blit(img, rect)
    return rect


def _blit_recortado(surf, image, sx, sy, wpx, hpx, anchor, pivote=None):
    """Sprite enorme (pegado a la cámara): sólo se escala el pedazo que cae en pantalla."""
    rect = pygame.Rect(0, 0, wpx, hpx)
    if pivote:
        rect.topleft = (int(sx - pivote[0] * wpx / image.get_width()), int(sy - pivote[1] * hpx / image.get_height()))
    elif anchor == "bottom":
        rect.midbottom = (int(sx), int(sy))
    else:
        rect.center = (int(sx), int(sy))
    vis = rect.clip(surf.get_rect())
    if vis.w <= 0 or vis.h <= 0:
        return rect
    iw, ih = image.get_size()
    x0, y0 = int((vis.x - rect.x) * iw / wpx), int((vis.y - rect.y) * ih / hpx)
    x1 = min(iw, int((vis.right - rect.x) * iw / wpx) + 1)
    y1 = min(ih, int((vis.bottom - rect.y) * ih / hpx) + 1)
    trozo = image.subsurface((x0, y0, max(1, x1 - x0), max(1, y1 - y0)))
    tam = (max(1, int((x1 - x0) * wpx / iw)), max(1, int((y1 - y0) * hpx / ih)))
    surf.blit(pygame.transform.scale(trozo, tam), (rect.x + int(x0 * wpx / iw), rect.y + int(y0 * hpx / ih)))
    return rect


_SOMBRAS = {}


def draw_shadow(surf, cam, x, y, r, ry=None):
    """Sombra translúcida bajo un personaje u objeto (se corre un poco con la luz)."""
    p = cam.project(x + r * 0.3, y + r * 0.1, 0)
    if not p:
        return
    sx, sy, k = p
    w, h = max(2, int(r * 2 * k)), max(1, int((ry or r) * 0.9 * k))
    if w > 3 * cam.w:                                         # la cámara está encima: no se ve
        return
    if w > 40:                                                # grandes: tamaños en escalones para reusarlas
        w, h = w - w % (w // 20), max(1, h - h % max(1, h // 20))
    img = _SOMBRAS.get((w, h))
    if img is None:
        if len(_SOMBRAS) > 800:
            _SOMBRAS.clear()
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.ellipse(img, (25, 25, 35, 45), img.get_rect())
        pygame.draw.ellipse(img, (25, 25, 35, 50), img.get_rect().inflate(-w // 3, -h // 3))
        _SOMBRAS[(w, h)] = img
    surf.blit(img, (sx - w / 2, sy - h / 2))
