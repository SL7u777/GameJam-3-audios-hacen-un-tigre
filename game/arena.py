"""Arena de la batalla final: la plaza del Rectorado convertida en otro espacio.

Usa las mismas coordenadas de la plaza (la pelea sigue con la lógica de siempre), pero se dibuja
aparte, como un interior: piso propio de losas, nada del resto del campus, el Rectorado al fondo con
lienzos de titulares, torres de parlantes, reflectores, cuatro columnas y un público que pasa de
monstruos a estudiantes con cada fuente. Con cada fase la arena se viene abajo: se rajan y caen las
columnas (también si el Tigre las embiste), se apagan los reflectores y en la última fase caen
pedazos de la realidad del rumor.
"""
import math
import threading

import numpy as np
import pygame

from . import settings as S
from .engine3d import blit_billboard, draw_box, draw_poly, draw_shadow, wall_quad
from .entities import Student
from .sprites import SOURCE_COLORS, vista, salto, nombre_hoja, con_lanza
from .textures import Suelo, _a_superficie, _suave, sombra_poligono

CX, CY, RX, RY = 1300, 3600, 290, 190
FACHADA = 3410
PUERTA = (1300, 3470)
COLUMNAS = ((1128, 3632), (1472, 3632), (1172, 3526), (1428, 3526))
TORRES = ((CX - RX - 92, 3480), (CX + RX + 92, 3480))
FAROS = ((CX - RX - 175, 3425), (CX + RX + 175, 3425))
LIENZOS = (1065, 1535, 1165, 1435)            # en ese orden los cambian ENFEN, SENAMHI, INDECI y la victoria
RUMOR = ("¡CIERRAN LA UNI!", "¡SE DESBORDA EL RÍMAC!", "¡YA ES OFICIAL!", "¡PÁSALO A TODOS!")
VERDAD = {"ENFEN": "ENFEN: NO HAY DESBORDE", "SENAMHI": "SENAMHI: SIN ALERTA ROJA",
          "INDECI": "INDECI: NO HAY EVACUACIÓN", "fin": "¡FUENTES OFICIALES!"}
MONSTRUOS = (0.85, 0.55, 0.25, 0.0)          # parte del público que es monstruo según las fuentes usadas
GRITOS_RUMOR = ("¡Cierran la UNI!", "¡Me lo pasó mi tía!", "¡Ya es oficial!", "¡Reenvíalo!")
GRITOS_ANIMO = ("¡Vamos!", "¡Tú puedes!", "¡Dale!", "¡Esa es la verdad!")
BASE, FUSTE, CAPITEL = 12, 92, 10           # columna: base, fuste y capitel
TRAMOS = ((0, 28), (32, 60), (64, 92))       # al caer, el fuste se parte en tres
CAE = 0.6                                    # lo que tarda en caer una columna
AVISO = 1.1                                  # pedazo de realidad: marca en el suelo y cae
POSTE = 250
CREMA, ROJO_UNI = (232, 222, 200), (171, 36, 36)
_L = math.sqrt(S.LUZ_DX ** 2 + S.LUZ_DY ** 2 + 1)
LUZ = (-S.LUZ_DX / _L, -S.LUZ_DY / _L, 1 / _L)


def en_elipse(x, y, f):
    return ((x - CX) / (RX * f)) ** 2 + ((y - CY) / (RY * f)) ** 2 <= 1


def caja_girada(surf, cam, piv, lado, ang, a0, a1, ancho, fondo, color):
    """Caja que gira sobre su base hacia un costado (lado ±1 en x): columnas y postes que se caen.
    Solo dibuja las caras que miran a la cámara, de la más lejana a la más cercana."""
    phi = lado * ang
    s, c = math.sin(phi), math.cos(phi)
    A, W = (s, 0.0, c), (c, 0.0, -s)
    px, py, pz = piv
    hw, hd = ancho / 2, fondo / 2

    def P(a, w, d):
        return px + A[0] * a + W[0] * w, py + d, pz + A[2] * a + W[2] * w

    caras = (((a1, -hw, -hd), (a1, hw, -hd), (a1, hw, hd), (a1, -hw, hd), A),
             ((a0, -hw, -hd), (a0, hw, -hd), (a0, hw, hd), (a0, -hw, hd), (-A[0], 0.0, -A[2])),
             ((a0, hw, -hd), (a1, hw, -hd), (a1, hw, hd), (a0, hw, hd), W),
             ((a0, -hw, -hd), (a1, -hw, -hd), (a1, -hw, hd), (a0, -hw, hd), (-W[0], 0.0, -W[2])),
             ((a0, -hw, hd), (a1, -hw, hd), (a1, hw, hd), (a0, hw, hd), (0.0, 1.0, 0.0)),
             ((a0, -hw, -hd), (a1, -hw, -hd), (a1, hw, -hd), (a0, hw, -hd), (0.0, -1.0, 0.0)))
    visibles = []
    for *esq, n in caras:
        pts = [P(*e) for e in esq]
        mx, my, mz = (sum(p[i] for p in pts) / 4 for i in range(3))
        if n[0] * (cam.x - mx) + n[1] * (cam.y - my) + n[2] * (cam.z - mz) <= 0:
            continue
        k = 0.55 + 0.45 * max(0.0, n[0] * LUZ[0] + n[1] * LUZ[1] + n[2] * LUZ[2])
        visibles.append(((cam.x - mx) ** 2 + (cam.y - my) ** 2 + (cam.z - mz) ** 2, pts,
                         tuple(min(255, int(v * k)) for v in color)))
    for _, pts, col in sorted(visibles, key=lambda q: -q[0]):
        pr = draw_poly(surf, cam, pts, col)
        if len(pr) >= 3:
            pygame.draw.polygon(surf, tuple(v // 3 for v in color), pr, 1)


_CASCOTES = {}


def _cascote(variante, giro, tam):
    """Trozo de concreto del Rectorado (crema con pintura roja y un fierro), girado y a escala; en caché."""
    clave = (variante, giro, tam)
    if clave not in _CASCOTES:
        base = _CASCOTES.get((variante, "base"))
        if base is None:
            rng = np.random.default_rng(70 + variante)
            s = pygame.Surface((48, 48), pygame.SRCALPHA)
            pts = [(24 + math.cos(a) * r * 1.1, 24 + math.sin(a) * r * 0.85)
                   for a, r in zip(np.linspace(0, math.tau, 8, endpoint=False), rng.uniform(12, 20, 8))]
            pygame.draw.polygon(s, (150, 140, 126), [(x + 3, y + 4) for x, y in pts])         # cara de abajo
            pygame.draw.polygon(s, CREMA, pts)
            cara = [p for p in pts if p[1] < 26] + [(24, 26)]
            if len(cara) >= 3:
                pygame.draw.polygon(s, (246, 238, 220), cara)                                  # arriba, con luz
            pygame.draw.polygon(s, ROJO_UNI, [pts[1], pts[2], (24 + 4, 30), (24 + 8, 22)])       # pintura roja
            pygame.draw.line(s, (96, 64, 52), (24, 24), (24 + rng.uniform(-14, 14), 4), 2)      # fierro
            pygame.draw.polygon(s, (70, 60, 56), pts, 2)
            pygame.draw.line(s, (120, 110, 100), pts[4], (24, 24))                              # rajadura
            _CASCOTES[(variante, "base")] = base = s
        img = pygame.transform.rotate(base, giro * 30)
        if len(_CASCOTES) > 400:
            _CASCOTES.clear()
        _CASCOTES[clave] = pygame.transform.smoothscale(img, (tam, tam))
    return _CASCOTES[clave]


class Piso(Suelo):
    """Piso de la arena horneado una vez; la tabla de filas sigue el zoom de la cámara."""

    X0, Y0, X1, Y1 = 560, 2980, 2040, 4220
    ESC = 1.0

    def __init__(self, arena, cam, base=None):
        base = base if base is not None else self._hornear(arena)
        if pygame.display.get_surface():
            base = base.convert()
        self.tw, self.th = base.get_size()
        self.plano = pygame.surfarray.array2d(base).ravel()
        self._fp, self.noche, self.focal = None, False, None
        self.chica = pygame.Surface((cam.w // 2, cam.h // 2), 0, base)

    def _tabla(self, cam):
        self.focal = cam.focal
        w2, h2 = self.chica.get_size()
        xs = ((np.arange(w2) * 2 + 1 - cam.cx) / cam.focal).astype(np.float32)
        ys = (-(np.arange(h2) * 2 + 1 - cam.cy) / cam.focal).astype(np.float32)
        dy, dz = ys * cam.uy + cam.fy, ys * cam.uz + cam.fz
        t = -S.CAM_HEIGHT / dz
        self.off_x = (xs[:, None] * t[None, :] * self.ESC).astype(np.float32)
        self.off_y = (dy * t * self.ESC).astype(np.float32)

    def draw(self, surf, cam):
        if self.focal != cam.focal:
            self._tabla(cam)
        super().draw(surf, cam)

    @classmethod
    def _hornear(cls, arena):
        k = cls.ESC
        W, H = int((cls.X1 - cls.X0) * k), int((cls.Y1 - cls.Y0) * k)
        P = lambda x, y: (int((x - cls.X0) * k), int((y - cls.Y0) * k))
        s = pygame.Surface((W, H))
        s.fill((60, 56, 64))
        rng = np.random.default_rng(11)

        def elipse(f, color, ancho=0, cx=CX, cy=CY, rx=RX, ry=RY):
            a, b = P(cx - rx * f, cy - ry * f), P(cx + rx * f, cy + ry * f)
            pygame.draw.ellipse(s, color, (a, (b[0] - a[0], b[1] - a[1])), ancho)

        for _ in range(30):                                   # charcos de la lluvia
            a = rng.uniform(0, math.tau)
            f = rng.uniform(1.2, 2.0)
            x, y = CX + math.cos(a) * RX * f, CY + math.sin(a) * RY * f
            w, h = rng.uniform(26, 60), rng.uniform(10, 20)
            pygame.draw.ellipse(s, (50, 58, 78), (*P(x - w / 2, y - h / 2), int(w * k), int(h * k)))
            pygame.draw.line(s, (96, 108, 130), P(x - w * 0.25, y - h * 0.1), P(x + w * 0.1, y - h * 0.1), 2)
        elipse(1.16, (118, 114, 112))                         # sardinel
        elipse(1.12, (171, 36, 36))                           # franja guinda
        elipse(1.09, (204, 194, 174))
        bandas = np.linspace(1.09, 0.34, 7)
        for i, f in enumerate(bandas):
            elipse(f, (206, 196, 176) if i % 2 else (196, 186, 166))
        junta = (166, 156, 140)
        for f in bandas:
            elipse(f, junta, 1)
        for g in range(0, 360, 15):
            a = math.radians(g)
            pygame.draw.line(s, junta, P(CX + math.cos(a) * RX * 0.34, CY + math.sin(a) * RY * 0.34),
                             P(CX + math.cos(a) * RX * 1.09, CY + math.sin(a) * RY * 1.09), 1)
        elipse(0.34, (168, 44, 46))                           # medallón con las letras de la UNI
        elipse(0.29, (238, 228, 205))
        elipse(0.255, (200, 160, 80), 2)
        letras = getattr(arena, "_uni", None)
        if letras is not None:
            ancho = RX * 0.4 * k
            alto = ancho * letras.get_height() / letras.get_width() * 1.3      # la cámara achata el piso
            img = pygame.transform.smoothscale(letras, (int(ancho), int(alto)))
            s.blit(img, img.get_rect(center=P(CX, CY + 2)))
        a, b = P(CX - 30, 3462), P(CX + 30, CY - RY * 0.34)   # alfombra de la puerta al medallón
        pygame.draw.rect(s, (150, 34, 40), (a, (b[0] - a[0], b[1] - a[1])))
        for x in (CX - 30, CX + 26):
            pygame.draw.rect(s, (220, 180, 80), (P(x, 3462), (int(4 * k), b[1] - a[1])))
        for x, y in COLUMNAS:                                 # zócalo de cada columna
            pygame.draw.rect(s, (150, 144, 134), (*P(x - 24, y - 19), int(48 * k), int(38 * k)))
        for _ in range(38):                                   # volantes del rumor regados por el piso
            a, f = rng.uniform(0, math.tau), math.sqrt(rng.random()) * 1.05
            x, y = CX + math.cos(a) * RX * f, CY + math.sin(a) * RY * f
            w, h = rng.uniform(7, 11), rng.uniform(5, 8)
            ang = rng.uniform(-0.6, 0.6)
            pts = [(x + math.cos(ang) * dx - math.sin(ang) * dy, y + math.sin(ang) * dx + math.cos(ang) * dy)
                   for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
            pygame.draw.polygon(s, (236, 236, 226), [P(*p) for p in pts])
            pygame.draw.circle(s, (64, 196, 110), P(x - w * 0.4, y - h * 0.2), max(1, int(2 * k)))
            pygame.draw.line(s, (150, 150, 156), P(x - w * 0.1, y), P(x + w * 0.7, y))
        for _ in range(9):                                    # quemaduras de los zarpazos
            a, f = rng.uniform(0, math.tau), rng.uniform(0.3, 0.95)
            x, y = CX + math.cos(a) * RX * f, CY + math.sin(a) * RY * f
            for r in range(15, 0, -3):
                v = 1 - r / 18
                pygame.draw.ellipse(s, (int(168 * (1 - v) + 104 * v), int(158 * (1 - v) + 96 * v), int(146 * (1 - v) + 92 * v)),
                                    (*P(x - r, y - r * 0.6), int(2 * r * k), int(1.2 * r * k)))
        for x, y in COLUMNAS:                                 # piedritas al pie de las columnas
            for _ in range(18):
                px, py = x + rng.uniform(-40, 40), y + rng.uniform(-10, 34)
                r = rng.uniform(1.5, 4)
                pygame.draw.ellipse(s, (128, 120, 112), (*P(px - r, py - r * 0.6), int(2 * r * k) + 1, int(1.3 * r * k) + 1))
                pygame.draw.ellipse(s, (176, 168, 158), (*P(px - r * 0.6, py - r * 0.6), int(r * k) + 1, int(0.6 * r * k) + 1))
        for _ in range(7):                                    # charcos dentro del cerco que brillan
            a, f = rng.uniform(0, math.tau), rng.uniform(0.45, 1.0)
            x, y = CX + math.cos(a) * RX * f, CY + math.sin(a) * RY * f
            w, h = rng.uniform(30, 56), rng.uniform(10, 18)
            pygame.draw.ellipse(s, (128, 132, 148), (*P(x - w / 2, y - h / 2), int(w * k), int(h * k)))
            pygame.draw.line(s, (236, 230, 206), P(x - w * 0.3, y - h * 0.15), P(x + w * 0.05, y - h * 0.15), 2)
        grieta = (96, 86, 78)                                 # grietas de la caída del Tigre
        for i in range(8):
            ang = math.pi * (0.1 + 0.8 * i / 7) + rng.uniform(-0.1, 0.1)
            x, y = PUERTA[0], PUERTA[1] + 10
            for paso in range(int(rng.integers(4, 8))):
                nx = x + math.cos(ang) * rng.uniform(16, 26)
                ny = y + math.sin(ang) * rng.uniform(10, 18)
                pygame.draw.line(s, grieta, P(x, y), P(nx, ny), max(1, 3 - paso // 2))
                x, y, ang = nx, ny, ang + rng.uniform(-0.5, 0.5)

        arr = pygame.surfarray.array3d(s).astype(np.float32)
        celda = rng.uniform(0.94, 1.05, (W // 18 + 1, H // 12 + 1)).astype(np.float32)   # cada losa con su tono
        arr *= np.repeat(np.repeat(celda, 18, 0), 12, 1)[:W, :H, None]
        xs = (np.arange(W, dtype=np.float32) / k + cls.X0)[:, None]
        ys = (np.arange(H, dtype=np.float32) / k + cls.Y0)[None, :]
        d = np.sqrt(((xs - CX) / RX) ** 2 + ((ys - CY) / RY) ** 2)
        luz = np.zeros((W, H), np.float32)
        for lx in (CX - 130, CX + 130):                       # lo que alumbran los reflectores
            luz += np.exp(-(((xs - lx) / 210) ** 2 + ((ys - CY - 20) / 140) ** 2))
        arr *= (1 + np.clip(luz, 0, 1)[..., None] * np.array((0.24, 0.18, 0.06), np.float32))
        cerco = np.exp(-((d - 1.1) / 0.06) ** 2)               # penumbra junto al cerco
        arr *= (1 - 0.25 * cerco)[..., None]
        oscuro = np.clip((d - 1.3) / 0.95, 0, 1) ** 0.8       # afuera se apaga: no hay nada más
        arr *= (1 - 0.86 * oscuro)[..., None]
        sol = pygame.Surface((W, H))
        for x0, y0, x1, y1, z0, z1 in arena.sombras():
            pygame.draw.polygon(sol, (255, 0, 0), [P(*p) for p in sombra_poligono(x0, y0, x1, y1, z0 * 0.5, z1 * 0.5)])
        m = _suave(pygame.surfarray.array_red(sol).astype(np.float32) / 255, 2)
        arr *= 1 - 0.3 * m[..., None] * np.array(S.SOMBRA_TINTE, np.float32)
        return _a_superficie(arr)


class Arena:
    def __init__(self, play):
        self.play = play
        self.edificio = next(b for b in play.world.buildings if b.style == "rectorado")
        self.columnas = [{"x": x, "y": y, "estado": "entera", "t": 0.0, "lado": -1 if x < CX else 1, "rajas": 0}
                         for x, y in COLUMNAS]
        self.faros = [{"x": x, "y": y, "estado": "encendido", "t": 0.0, "lado": -1 if x < CX else 1} for x, y in FAROS]
        self.piso = None
        self.lienzos = [{"txt": RUMOR[i], "col": S.CHAT, "prev": None, "t": 1.0} for i in range(4)]
        self.vivos = [3, 3]                   # parlantes que quedan en cada torre
        self.caidos, self.chispas, self.humo = [], [], []
        self.cascotes, self.esquirlas, self.grietas = [], [], []
        self.animo, self.grito_t, self.victoria = 0.0, 1.0, False
        self.luz, self.rojo, self.reloj3, self.cascote_t = 1.0, 0.0, 0.0, 1.2
        self.hecho = set()
        self._tenues, self._carteles = {}, {}
        self._rajas = self._preparar_rajas()
        self._armar_publico()
        self._uni = self._letras_uni(play)
        self._base = None                     # el piso se hornea aparte mientras corre la cinemática
        self._horno = threading.Thread(target=self._hornear, daemon=True)
        self._horno.start()

    def _hornear(self):
        self._base = Piso._hornear(self)

    @staticmethod
    def _letras_uni(play):
        """«UNI» para el medallón del piso (se dibuja aquí: el horno corre en otro hilo)."""
        f = play.app.fonts_menu.get(120, True)
        frente = f.render("UNI", True, (184, 40, 44))
        sombra = f.render("UNI", True, (120, 24, 30))
        out = pygame.Surface((frente.get_width() + 6, frente.get_height() + 6), pygame.SRCALPHA)
        out.blit(sombra, (5, 5))
        out.blit(frente, (0, 0))
        return out

    # ------------------------------------------------------------------ colisiones
    @property
    def solidos(self):
        out = []
        for c in self.columnas:
            x, y = c["x"], c["y"]
            out.append((x - 15, y - 11, x + 15, y + 11))
            if c["estado"] == "suelo":                          # la columna tumbada también estorba
                a, b = x + c["lado"] * 15, x + c["lado"] * (FUSTE + CAPITEL + 4)
                out.append((min(a, b), y - 10, max(a, b), y + 10))
        return out

    def blocked(self, x, y, r):
        if y - r < FACHADA + 8 or not en_elipse(x, y, 1.6):
            return True
        return any(x0 - r < x < x1 + r and y0 - r < y < y1 + r for x0, y0, x1, y1 in self.solidos)

    def cubre(self, x0, y0, x1, y1, margen=6):
        """¿Hay una columna (de pie o tumbada) entre los dos puntos?"""
        pasos = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) // 6))
        for i in range(pasos + 1):
            x, y = x0 + (x1 - x0) * i / pasos, y0 + (y1 - y0) * i / pasos
            if any(a - margen < x < c + margen and b - margen < y < d + margen for a, b, c, d in self.solidos):
                return True
        return False

    def sombras(self):
        """Sombras horneadas en el piso: solo lo que no se cae (las columnas la llevan aparte)."""
        b = self.edificio
        cajas = [(b.x0, b.y0, b.x1, b.y1, 0, b.h), (CX - 80, b.y0 + 20, CX + 80, b.y1 + 25, 0, b.h + 45)]
        cajas += [(x - 22, y - 12, x + 22, y + 12, 0, 220) for x, y in TORRES]
        return cajas

    # ------------------------------------------------------------------ público
    def _armar_publico(self):
        rnd = self.play.rnd
        self.gente = []
        for fila, (f, n) in enumerate(((1.26, 17), (1.5, 19))):
            for k in range(n):
                a = -0.62 + (math.pi + 1.24) * (k + 0.5 * fila + 0.25) / n
                if fila and math.sin(a) > 0.72:
                    continue                                    # adelante, una sola fila: no tapa la pelea
                x, y = CX + math.cos(a) * RX * f, CY + math.sin(a) * RY * f
                if y < FACHADA + 75:
                    continue
                g = Student(x + rnd.uniform(-5, 5), y + rnd.uniform(-4, 4), rnd.randrange(S.VARIANTES_ESTUDIANTE), rnd)
                d = math.hypot(CX - g.x, CY - g.y) or 1
                g.mira = ((CX - g.x) / d, (CY - g.y) / d)
                g.u, g.off, g.a = rnd.random(), rnd.uniform(0, 6), a
                g.monstruo, g.poof, g.espera = g.u < MONSTRUOS[0], 0.0, None
                g.speech = None
                self.gente.append(g)

    def hablantes(self):
        return [g for g in self.gente if g.speech]

    def sacar_monstruos(self, n):
        """Los del público que siguen siendo monstruos y saltan al ring (salen de la tribuna)."""
        quedan = [g for g in self.gente if g.monstruo and g.poof <= 0 and g.espera is None]
        self.play.rnd.shuffle(quedan)
        for g in quedan[:n]:
            self.gente.remove(g)
        return quedan[:n]

    def burla(self):
        """Cuando el Tigre gana, el público del rumor se burla."""
        ms = [g for g in self.gente if g.monstruo]                 # pocos y repartidos: la carcajada es del Tigre
        ms.sort(key=lambda g: math.atan2(g.y - CY, g.x - CX))
        for i, g in enumerate(ms[::max(1, len(ms) // 3)][:3]):
            g.say(("¡Ya es oficial!", "¡Reenvíalo!", "¡Te lo dije!")[i], "monstruo", 2.0)

    def alentar(self, seg=2.0):
        self.animo = max(self.animo, seg)

    # ------------------------------------------------------------------ actualización
    def update(self, dt, usadas, fase=1, estado=None, tigre=None):
        play, rnd = self.play, self.play.rnd
        n = len(usadas)
        parte = 0.0 if self.victoria else MONSTRUOS[min(3, n)]
        for g in self.gente:
            g.tick_speech(dt)
            g.poof = max(0.0, g.poof - dt)
            if g.monstruo and g.u >= parte:
                if g.espera is None:                            # se convierten en ola alrededor del cerco
                    g.espera = 0.15 + (g.a + 0.62) / (math.pi + 1.24) * 1.1
                g.espera -= dt
                if g.espera <= 0:
                    g.monstruo, g.poof, g.espera, g.speech = False, 0.6, None, None
                    play.sonar("cure", g.x, g.y)
        self.animo = max(0.0, self.animo - dt)
        self.grito_t -= dt
        if self.grito_t <= 0:
            self.grito_t = rnd.uniform(1.4, 2.6)
            alienta = self.animo > 0 or self.victoria
            quienes = [g for g in self.gente if not g.speech and g.monstruo != alienta]
            if quienes:
                g = rnd.choice(quienes)
                if g.monstruo:
                    g.say(rnd.choice(GRITOS_RUMOR), "monstruo", 1.4)
                else:
                    g.say(rnd.choice(GRITOS_ANIMO), "curado", 1.4)
        for i, nombre in enumerate(usadas):                     # los lienzos del rumor caen con cada fuente
            self._cambiar_lienzo(i, nombre)
        if self.victoria:
            self._cambiar_lienzo(3, "fin")
        for L in self.lienzos:
            L["t"] = min(1.0, L["t"] + dt * 1.1)
        vivos = 3 - min(3, n)
        for i in range(2):
            while self.vivos[i] > vivos:
                self.vivos[i] -= 1
                self._tumbar(i, self.vivos[i])
        self._derrumbe(dt, n, fase, estado)
        self._update_cascotes(dt, fase == 3 and estado == "pelea" and not self.victoria and n == 2, tigre)
        meta = 1.0 if self.victoria else 1.0 - 0.17 * sum(1 for f in self.faros if f["estado"] in ("cae", "suelo"))
        self.luz += (meta - self.luz) * min(1.0, dt * 2)
        meta = 1.0 if n == 2 and not self.victoria else 0.0
        self.rojo += (meta - self.rojo) * min(1.0, dt * 1.5)
        self._particulas(dt)

    def _derrumbe(self, dt, n, fase, estado):
        """Con cada fuente se viene abajo algo más; en la fase final, todo."""
        if n >= 1 and 1 not in self.hecho:
            self.hecho.add(1)
            self._derribar(2)
            self._rajar(0)
            self._rajar(1)
            self._apagar(0)
        if n >= 2 and 2 not in self.hecho:
            self.hecho.add(2)
            self._derribar(3)
            self._rajar(0)
            self._rajar(1)
            self._apagar(1)
        if fase == 3 and estado == "pelea" and n == 2:
            self.reloj3 += dt
            for i, seg in ((0, 7.0), (1, 14.0)):
                if self.reloj3 > seg and ("c", i) not in self.hecho:
                    self.hecho.add(("c", i))
                    self._derribar(i)
        play = self.play
        for c in self.columnas:
            c["t"] += dt
            if c["estado"] == "tiembla" and c["t"] >= 0.55:
                c["estado"], c["t"] = "cae", 0.0
            elif c["estado"] == "cae" and c["t"] >= CAE:
                c["estado"] = "suelo"
                self._aterriza(c)
        for f in self.faros:
            f["t"] += dt
            if f["estado"] == "parpadea" and f["t"] >= 0.8:
                f["estado"], f["t"] = "cae", 0.0
                self._chispas(f["x"], f["y"], POSTE, 24)
                play.sonar("raja", f["x"], f["y"])
            elif f["estado"] == "cae" and f["t"] >= CAE * 1.4:
                f["estado"] = "suelo"
                x = f["x"] + f["lado"] * POSTE * 0.8
                self._chispas(x, f["y"], 10, 20)
                for k in range(6):
                    self.humo.append({"x": f["x"] + f["lado"] * POSTE * k / 6, "y": f["y"], "z": 6.0, "t": 0.0, "dx": 0.0})
                play.shake = max(play.shake, 0.35)
                play.sonar("gong", f["x"], f["y"])

    def _derribar(self, i, ya=False):
        c = self.columnas[i]
        if c["estado"] in ("entera", "rajada"):
            c["estado"], c["t"] = ("cae" if ya else "tiembla"), 0.0
            c["rajas"] = 2
            self.play.sonar("raja", c["x"], c["y"])

    def _rajar(self, i):
        c = self.columnas[i]
        c["rajas"] = min(2, c["rajas"] + 1)
        if c["estado"] == "entera":
            c["estado"] = "rajada"

    def _apagar(self, i):
        f = self.faros[i]
        if f["estado"] == "encendido":
            f["estado"], f["t"] = "parpadea", 0.0

    def choque(self, x, y):
        """El Tigre embistió contra algo: si era una columna, se viene abajo."""
        for i, c in enumerate(self.columnas):
            if c["estado"] in ("entera", "rajada", "tiembla") and abs(x - c["x"]) < 44 and abs(y - c["y"]) < 38:
                c["estado"] = "rajada"
                self._derribar(i, ya=True)
                return True
        return False

    def _aterriza(self, c):
        """La columna cae: polvo, temblor, grietas y nadie queda atrapado debajo."""
        play = self.play
        x, y, lado = c["x"], c["y"], c["lado"]
        for k in range(7):
            self.humo.append({"x": x + lado * (20 + k * 14), "y": y, "z": 8.0, "t": 0.0, "dx": play.rnd.uniform(-15, 15)})
        self._grieta(x + lado * 70, y, 3, 30)
        play.shake = max(play.shake, 0.5)
        play.sonar("derrumbe", x, y)
        for e in list(play.jugadores) + list(play.monsters) + list(play.pickups):
            r = getattr(e, "radius", 12)
            if self.blocked(e.x, e.y, r):
                e.x, e.y = play.world.nearest_free(e.x, e.y, r)

    def _grieta(self, x, y, n, largo):
        rnd = self.play.rnd
        for _ in range(n):
            ang, pts = rnd.uniform(0, math.tau), [(x, y)]
            for _ in range(rnd.randint(3, 5)):
                ang += rnd.uniform(-0.6, 0.6)
                px, py = pts[-1]
                pts.append((px + math.cos(ang) * largo * rnd.uniform(0.5, 1.0),
                            py + math.sin(ang) * largo * 0.7 * rnd.uniform(0.5, 1.0)))
            self.grietas.append(pts)
        self.grietas = self.grietas[-60:]

    def _update_cascotes(self, dt, peligro, tigre):
        """Fase final: caen pedazos de la realidad del rumor. Marcan el suelo antes de caer;
        lastiman a quien esté debajo y, si le caen al Tigre, lo aturden."""
        play, rnd = self.play, self.play.rnd
        if peligro:
            self.cascote_t -= dt
            if self.cascote_t <= 0:
                self.cascote_t = rnd.uniform(1.5, 2.4)
                vivos = [q for q in play.jugadores if q.caido <= 0]
                if vivos and rnd.random() < 0.6:
                    q = rnd.choice(vivos)
                    a, d = rnd.uniform(0, math.tau), rnd.uniform(0, 50)
                    x, y = q.x + math.cos(a) * d, q.y + math.sin(a) * d * 0.7
                else:
                    a, f = rnd.uniform(0, math.tau), math.sqrt(rnd.random()) * 0.85
                    x, y = CX + math.cos(a) * RX * f, CY + math.sin(a) * RY * f
                k = math.hypot((x - CX) / RX, (y - CY) / RY)
                if k > 0.9:
                    x, y = CX + (x - CX) * 0.9 / k, CY + (y - CY) * 0.9 / k
                self.cascotes.append({"x": x, "y": y, "t": 0.0, "giro": rnd.uniform(0, math.tau),
                                      "tam": rnd.uniform(0.85, 1.2), "cayo": False})
        for c in self.cascotes:
            c["t"] += dt
            if c["t"] >= AVISO and not c["cayo"]:
                c["cayo"] = True
                self._impacto(c, tigre)
        self.cascotes = [c for c in self.cascotes if not c["cayo"]]

    def _impacto(self, c, tigre):
        play, rnd = self.play, self.play.rnd
        x, y = c["x"], c["y"]
        play.sonar("vidrio", x, y)
        play.shake = max(play.shake, 0.25)
        for _ in range(9):
            a = rnd.uniform(0, math.tau)
            v = rnd.uniform(60, 170)
            self.esquirlas.append({"x": x, "y": y, "z": 8.0, "vx": math.cos(a) * v, "vy": math.sin(a) * v * 0.6,
                                   "vz": rnd.uniform(120, 300), "t": 0.0, "giro": rnd.uniform(0, 6)})
        self._grieta(x, y, 3, 26)
        for q in play.jugadores:
            if q.caido <= 0 and math.hypot(q.x - x, q.y - y) < S.CASCOTE_RADIO + q.radius:
                antes = q.hp
                q.damage(S.CASCOTE_DANO)
                if q.hp < antes:
                    play.float_text(q.x, q.y, 70, f"-{S.CASCOTE_DANO}", (255, 130, 80))
                    play.audio.play("hurt")
        if tigre is not None and tigre in play.monsters and not tigre.rendido:
            if tigre.contacto(x, y)[0] < tigre.alcance(S.CASCOTE_RADIO * 0.6):
                tigre.hit(S.CASCOTE_TIGRE, stun=1.6)
                play.float_text(tigre.x, tigre.y, tigre.height + 30, "¡ATURDIDO!", S.AMARILLO)

    def _chispas(self, x, y, z, n):
        rnd = self.play.rnd
        for _ in range(n):
            a = rnd.uniform(0, math.tau)
            v = rnd.uniform(60, 180)
            self.chispas.append({"x": x, "y": y, "z": float(z), "vx": math.cos(a) * v, "vy": math.sin(a) * v * 0.5,
                                 "vz": rnd.uniform(80, 260), "t": 0.0})

    def _particulas(self, dt):
        play, rnd = self.play, self.play.rnd
        for c in self.caidos:
            c["t"] += dt
            if not c["suelo"]:
                c["vz"] -= 900 * dt
                c["z"] += c["vz"] * dt
                c["y"] += 40 * dt
                if c["z"] <= 0:
                    c["z"], c["suelo"] = 0.0, True
                    play.shake = max(play.shake, 0.25)
                    play.sonar("gong", c["x"], c["y"])
                    for _ in range(5):
                        self.humo.append({"x": c["x"], "y": c["y"], "z": 10.0, "t": 0.0, "dx": rnd.uniform(-20, 20)})
        for lista, vida in ((self.chispas, 0.8), (self.esquirlas, 0.9)):
            for p in lista:
                p["t"] += dt
                p["vz"] -= 600 * dt
                p["x"] += p["vx"] * dt
                p["y"] += p["vy"] * dt
                p["z"] = max(0.0, p["z"] + p["vz"] * dt)
            lista[:] = [p for p in lista if p["t"] < vida]
        for h in self.humo:
            h["t"] += dt
            h["z"] += 30 * dt
            h["x"] += h["dx"] * dt
        self.humo = [h for h in self.humo if h["t"] < 1.6]

    def _cambiar_lienzo(self, i, clave):
        L = self.lienzos[i]
        if L["txt"] == VERDAD[clave]:
            return
        L["prev"], L["t"] = (L["txt"], L["col"]), 0.0
        L["txt"], L["col"] = VERDAD[clave], SOURCE_COLORS.get(clave, (220, 170, 50))

    def _tumbar(self, i, j):
        """El parlante de arriba revienta en chispas y se cae de la torre."""
        rnd = self.play.rnd
        x, y = TORRES[i]
        z = 124 + j * 33
        self.caidos.append({"x": x, "y": y, "z": float(z), "vz": 120.0, "t": 0.0, "suelo": False,
                            "dx": rnd.uniform(-14, 14)})
        self._chispas(x, y + 12, z + 16, 18)

    @property
    def danio(self):
        """Cuánto se ha rajado la fachada (0 a 8)."""
        return min(8, 3 * len(self.hecho & {1, 2}) + (2 if self.reloj3 > 9 else 0))

    def _preparar_rajas(self):
        rnd = self.play.rnd
        rajas = []
        for x in (1080, 1470, 1150, 1540, 1040, 1410, 1190, 1505):
            pts, z = [(x, 140.0)], 140.0
            while z > 40:
                z -= rnd.uniform(10, 22)
                pts.append((pts[-1][0] + rnd.uniform(-9, 9), z))
            rajas.append(pts)
        return rajas

    # ------------------------------------------------------------------ dibujo
    def draw_ground(self, surf, cam):
        if self.piso is None:
            self._horno.join()
            self.piso = Piso(self, cam, self._base)
        self.piso.draw(surf, cam)
        for pts in self.grietas:
            pr = [cam.project(x, y, 0) for x, y in pts]
            pr = [p[:2] for p in pr if p]
            if len(pr) > 1:
                pygame.draw.lines(surf, (88, 78, 72), False, pr, 2)
        self._sombras_columnas(surf, cam)
        play = self.play
        for c in self.cascotes:                    # aviso: el círculo se cierra y la sombra crece
            k = min(1.0, c["t"] / AVISO)
            col = (255, 60, 50) if int(c["t"] * (6 + 10 * k)) % 2 else (255, 230, 200)
            play._circulo(c["x"], c["y"], S.CASCOTE_RADIO, col, 3, surf)
            draw_shadow(surf, cam, c["x"], c["y"], S.CASCOTE_RADIO * 0.85 * k)

    def _sombras_columnas(self, surf, cam):
        for c in self.columnas:
            if c["estado"] not in ("entera", "rajada", "tiembla"):
                continue
            x, y = c["x"], c["y"]
            pr = cam.poly([(px, py, 0) for px, py in sombra_poligono(x - 13, y - 10, x + 13, y + 10, 0, 57)])
            if len(pr) < 3:
                continue
            xs, ys = [p[0] for p in pr], [p[1] for p in pr]
            r = pygame.Rect(int(min(xs)), int(min(ys)), int(max(xs) - min(xs)) + 2, int(max(ys) - min(ys)) + 2)
            capa = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.polygon(capa, (16, 14, 30, 70), [(px - r.x, py - r.y) for px, py in pr])
            surf.blit(capa, r)

    def drawables(self, items):
        b = self.edificio
        items.append((b.x0, b.y1, (b.x0, b.y0, b.x1, b.y1), self._fachada))
        for c in self.columnas:
            dx = c["lado"] * 50 if c["estado"] == "suelo" else 0
            items.append((c["x"] + dx, c["y"] + 10, lambda s, cam, c=c: self._columna(s, cam, c)))
        for i, (x, y) in enumerate(TORRES):
            items.append((x, y + 12, lambda s, c, i=i: self._torre(s, c, i)))
        for f in self.faros:
            items.append((f["x"], f["y"] + 6, lambda s, c, f=f: self._faro(s, c, f)))
        for c_ in self.caidos:
            items.append((c_["x"] + c_["dx"], c_["y"] + 12, lambda s, c, d=c_: self._parlante_caido(s, c, d)))
        for g in self.gente:
            items.append((g.x, g.y, lambda s, c, g=g: self._persona(s, c, g)))

    def _fachada(self, surf, cam):
        self.play.world.draw_building(surf, cam, self.edificio)
        n = self.danio
        for pts in self._rajas[:n]:
            pr = [cam.project(x, FACHADA + 0.8, z) for x, z in pts]
            pr = [p[:2] for p in pr if p]
            if len(pr) > 1:
                pygame.draw.lines(surf, (70, 40, 40), False, pr, 2)
        if n >= 5:                                  # se desprende la cornisa
            for x in (1045, 1130, 1490, 1560)[:n - 4]:
                draw_poly(surf, cam, wall_quad(x - 14, FACHADA + 0.9, x + 14, FACHADA + 0.9, 124, 141), (40, 34, 38))
        for i, x in enumerate(LIENZOS):
            self._lienzo(surf, cam, i, x)

    def _lienzo(self, surf, cam, i, x):
        L = self.lienzos[i]
        y, w, z0, z1 = FACHADA + 1.5, 78, 30, 128
        draw_poly(surf, cam, wall_quad(x - w / 2 - 5, y + 0.3, x + w / 2 + 5, y + 0.3, z1, z1 + 4), (60, 50, 46))
        t = L["t"]
        if L["prev"] and t < 0.45:
            txt, col, alto = L["prev"][0], L["prev"][1], 1 - t / 0.45        # el viejo se enrolla hacia arriba
        else:
            txt, col = L["txt"], L["col"]
            alto = 1.0 if not L["prev"] else min(1.0, (t - 0.45) / 0.55)    # el nuevo se desenrolla
        if alto <= 0.02:
            return
        a, b = cam.project(x - w / 2, y, z1), cam.project(x + w / 2, y, z0)
        if not a or not b:
            return
        rw, rh = int(b[0] - a[0]), int(b[1] - a[1])
        if rw < 8 or rh < 8:
            return
        img = self._cartel(txt, col, rw, rh)
        visible = max(1, int(rh * alto))
        surf.blit(img, (int(a[0]), int(a[1])), pygame.Rect(0, 0, rw, visible))
        pygame.draw.line(surf, (40, 34, 30), (int(a[0]) - 2, int(a[1]) + visible), (int(a[0]) + rw + 1, int(a[1]) + visible), 3)

    def _cartel(self, txt, col, w, h):
        clave = (txt, col, w, h)
        if clave not in self._carteles:
            if len(self._carteles) > 40:
                self._carteles.clear()
            img = pygame.Surface((w, h))
            img.fill(col)
            pygame.draw.rect(img, tuple(int(c * 0.55) for c in col), img.get_rect(), max(2, w // 26))
            palabras, lineas = txt.split(), []
            for p in palabras:
                if lineas and len(lineas[-1]) + len(p) < 9:
                    lineas[-1] += " " + p
                else:
                    lineas.append(p)
            fuente = self.play.fonts.get(28, True)
            ren = [fuente.render(ln, True, (255, 255, 255)) for ln in lineas]
            alto_l = (h * 0.8) / max(3, len(ren))
            y = h / 2 - alto_l * len(ren) / 2
            for r in ren:
                esc = min((w * 0.84) / r.get_width(), alto_l / r.get_height())
                r = pygame.transform.smoothscale(r, (max(1, int(r.get_width() * esc)), max(1, int(r.get_height() * esc))))
                img.blit(r, r.get_rect(midtop=(w // 2, int(y))))
                y += alto_l
            self._carteles[clave] = img
        return self._carteles[clave]

    def _columna(self, surf, cam, c):
        x, y, e = c["x"], c["y"], c["estado"]
        draw_box(surf, cam, x - 19, y - 15, x + 19, y + 15, BASE, (150, 146, 140))
        if e == "suelo":                            # tumbada y partida en tres
            for k, (a0, a1) in enumerate(TRAMOS):
                caja_girada(surf, cam, (x, y + (k - 1) * 2, BASE), c["lado"], math.pi / 2, a0 + 2 * k, a1 + 2 * k, 26, 20, CREMA)
            caja_girada(surf, cam, (x, y, BASE), c["lado"], math.pi / 2 - 0.05, FUSTE + 6, FUSTE + CAPITEL + 6, 40, 32,
                        (214, 204, 184))
            return
        if e == "cae":
            ang = math.pi / 2 * min(1.0, c["t"] / CAE) ** 2
            caja_girada(surf, cam, (x, y, BASE), c["lado"], ang, 0, FUSTE, 26, 20, CREMA)
            caja_girada(surf, cam, (x, y, BASE), c["lado"], ang, FUSTE, FUSTE + CAPITEL, 40, 32, (214, 204, 184))
            return
        if e == "tiembla":
            x += math.sin(c["t"] * 70) * 2.2

        def frente(s, cm):
            draw_poly(s, cm, wall_quad(x - 13, y + 10.4, x + 13, y + 10.4, 74, 84), ROJO_UNI)
            for k in range(c["rajas"]):
                pts = [(x - 6 + 10 * k + ((j * 7) % 5 - 2), y + 10.6, 100 - j * 13) for j in range(6)]
                pr = [cm.project(*p) for p in pts]
                pr = [p[:2] for p in pr if p]
                if len(pr) > 1:
                    pygame.draw.lines(s, (90, 70, 60), False, pr, 2)
        draw_box(surf, cam, x - 13, y - 10, x + 13, y + 10, FUSTE, CREMA, z0=BASE, south_decor=frente)
        draw_box(surf, cam, x - 20, y - 16, x + 20, y + 16, CAPITEL, (214, 204, 184), z0=BASE + FUSTE)

    def _torre(self, surf, cam, i):
        x, y = TORRES[i]
        met = (112, 116, 124)
        for dx in (-17, 17):
            for dy in (-9, 9):
                draw_box(surf, cam, x + dx - 2, y + dy - 2, x + dx + 2, y + dy + 2, 118, met, outline=False)
        for z in (38, 78):
            draw_box(surf, cam, x - 19, y + 7, x + 19, y + 11, 3, met, z0=z, outline=False)
        draw_box(surf, cam, x - 25, y - 14, x + 25, y + 14, 6, (78, 80, 88), z0=118)
        for j in range(self.vivos[i]):
            z = 124 + j * 33
            draw_box(surf, cam, x - 22, y - 12, x + 22, y + 12, 31, (34, 34, 40), z0=z,
                     south_decor=lambda s, c, z=z, j=j: self._cono(s, c, x, y + 12.5, z + 15.5, i * 3 + j))

    def _cono(self, surf, cam, x, y, z, n):
        p = cam.project(x, y, z)
        if not p:
            return
        pulso = max(0.0, math.sin(self.play.anim * 9 + n * 1.3)) ** 3
        r = 10.5 * p[2] * (1 + 0.14 * pulso)
        c = (int(p[0]), int(p[1]))
        pygame.draw.circle(surf, (78, 78, 88), c, int(r))
        pygame.draw.circle(surf, (18, 18, 22), c, int(r * 0.72))
        pygame.draw.circle(surf, (110, 112, 124), c, max(1, int(r * 0.24)))
        if pulso > 0.3:
            pygame.draw.circle(surf, S.CHAT, c, int(r + 3 * p[2]), max(1, int(2 * p[2])))

    def _parlante_caido(self, surf, cam, d):
        x, y, z = d["x"] + d["dx"], d["y"], d["z"]
        col = (34, 34, 40) if not d["suelo"] else (52, 48, 50)
        draw_box(surf, cam, x - 22, y - 12, x + 22, y + 12, 26 if d["suelo"] else 31, col, z0=z)

    def _faro(self, surf, cam, f):
        x, y, e = f["x"], f["y"], f["estado"]
        if e in ("cae", "suelo"):
            ang = math.pi / 2 * (min(1.0, f["t"] / (CAE * 1.4)) ** 2 if e == "cae" else 1.0)
            caja_girada(surf, cam, (x, y, 0), f["lado"], ang, 0, POSTE, 6, 6, (96, 98, 106))
            caja_girada(surf, cam, (x, y, 0), f["lado"], ang, POSTE - 4, POSTE + 20, 60, 10, (52, 54, 60))
            return
        draw_box(surf, cam, x - 3, y - 3, x + 3, y + 3, POSTE, (96, 98, 106), outline=False)
        prendido = self._prendido(f)

        def lamparas(s, c):
            for fila in range(2):
                for k in range(3):
                    xa = x - 26 + k * 18
                    draw_poly(s, c, wall_quad(xa, y + 5.5, xa + 14, y + 5.5, POSTE + fila * 10, POSTE + 7 + fila * 10),
                              (255, 246, 210) if prendido else (90, 88, 80))
        draw_box(surf, cam, x - 30, y - 5, x + 30, y + 5, 24, (52, 54, 60), z0=POSTE - 4, south_decor=lamparas)

    def _prendido(self, f):
        if f["estado"] == "encendido":
            return True
        return f["estado"] == "parpadea" and int(f["t"] * 17) % 3 != 0

    def _tenue(self, img):
        """El público queda en penumbra fuera del cerco."""
        t = self._tenues.get(img)
        if t is None:
            t = img.copy()
            t.fill((176, 180, 200), special_flags=pygame.BLEND_RGB_MULT)
            self._tenues[img] = t
        return t

    def _persona(self, surf, cam, g):
        sp = self.play.sprites
        t = self.play.anim + g.off
        draw_shadow(surf, cam, g.x, g.y, 10)
        if g.monstruo:
            img = sp.monster[vista(cam, g.x, g.y, g.mira)][int(t * 3) % 2]
            z, alto = abs(math.sin(t * 5)) * 5, 50
        else:
            v = vista(cam, g.x, g.y, g.mira)
            img, alto, z = sp.students[g.variant][v][0], g.height, abs(math.sin(t * 2)) * 1.5
            if self.animo > 0 or self.victoria:                  # saltan con los brazos arriba, cada uno a su ritmo
                f, z = salto(t * (0.9 + 0.2 * g.u), 13)
                img, alto = sp.festejo(nombre_hoja(g), v, img, alto, f)
            img, alto = con_lanza(sp, g, v, img, alto, self.play.anim)
        r = blit_billboard(surf, cam, self._tenue(img), g.x, g.y, z, alto)
        if r and g.poof > 0:                     # se deshace el monstruo: estalla en audios
            k = 1 - g.poof / 0.6
            pygame.draw.circle(surf, (230, 255, 236), r.center, int(10 + 40 * k), max(1, int(4 * (1 - k))))
            for j in range(4):
                a = j / 4 * math.tau + k * 2
                px, py = r.centerx + math.cos(a) * 30 * k, r.centery - 20 * k + math.sin(a) * 14 * k
                pygame.draw.circle(surf, S.CHAT, (int(px), int(py)), max(2, int(6 * (1 - k))))

    def draw_oscuro(self, surf):
        """Cada reflector que cae oscurece la arena; en la fase final late una luz roja de emergencia."""
        rojo = self.rojo * (0.55 + 0.45 * math.sin(self.play.anim * 4))
        alfa = int(255 * (1 - self.luz) + 46 * rojo)
        if alfa < 3:
            return
        velo = pygame.Surface(surf.get_size(), pygame.SRCALPHA)
        velo.fill((int(120 * rojo), 0, int(16 * rojo), min(200, alfa)))
        surf.blit(velo, (0, 0))

    def draw_top(self, surf, cam):
        for p in self.chispas:
            a = cam.project(p["x"], p["y"], p["z"])
            if a:
                k = 1 - p["t"] / 0.8
                col = (255, int(200 + 55 * k), int(80 * k))
                pygame.draw.line(surf, col, a[:2], (a[0] - p["vx"] * 0.02, a[1] + p["vz"] * 0.02), 2)
        for p in self.esquirlas:                   # piedritas que saltan al chocar
            a = cam.project(p["x"], p["y"], p["z"])
            if a:
                r = max(1, int(3.2 * a[2]))
                pygame.draw.ellipse(surf, (110, 100, 92), (a[0] - r, a[1] - r * 0.8, 2 * r, int(1.6 * r) + 1))
                pygame.draw.ellipse(surf, (206, 196, 180), (a[0] - r * 0.7, a[1] - r * 0.8, r, max(1, r * 0.7)))
        for c in self.cascotes:                    # un pedazo del Rectorado que se viene abajo
            k = (c["t"] - (AVISO - 0.38)) / 0.38
            if k < 0:
                continue
            for j, atras in enumerate((0.18, 0.1)):              # estela de polvo
                b = cam.project(c["x"], c["y"], 560 * (1 - max(0.0, k - atras)) ** 2 + 30)
                if b:
                    rr = max(2, int((14 - j * 4) * b[2]))
                    capa = pygame.Surface((2 * rr, 2 * rr), pygame.SRCALPHA)
                    pygame.draw.circle(capa, (214, 206, 190, 60 - j * 25), (rr, rr), rr)
                    surf.blit(capa, (b[0] - rr, b[1] - rr))
            a = cam.project(c["x"], c["y"], 560 * (1 - k) ** 2 + 10)
            if not a:
                continue
            img = _cascote(int(c["giro"] * 10) % 4, int((c["giro"] + k * 3) * 12 / math.tau) % 12,
                           max(8, int(54 * a[2] * c["tam"])))
            surf.blit(img, img.get_rect(center=(int(a[0]), int(a[1]))))
        for h in self.humo:
            a = cam.project(h["x"], h["y"], h["z"])
            if a:
                k = h["t"] / 1.6
                capa = pygame.Surface((60, 60), pygame.SRCALPHA)
                pygame.draw.circle(capa, (90, 90, 96, int(150 * (1 - k))), (30, 30), int(10 + 18 * k))
                surf.blit(capa, capa.get_rect(center=(int(a[0]), int(a[1]))))
        for f in self.faros:                       # brillo de los reflectores que siguen prendidos
            if not self._prendido(f):
                continue
            a = cam.project(f["x"], f["y"] + 6, POSTE + 8)
            if a:
                r = int(34 * a[2])
                capa = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
                for j in range(4):
                    pygame.draw.circle(capa, (255, 240, 200, 26), (r, r), int(r * (1 - j * 0.22)))
                surf.blit(capa, (int(a[0]) - r, int(a[1]) - r), special_flags=pygame.BLEND_RGBA_ADD)
