"""Menú principal: campus en vivo de fondo, modos de juego, dificultad, galería de finales y opciones."""
import math
import random

import pygame

from . import settings as S
from . import transiciones as TR
from . import ui
from .canchas import CANCHAS, Pichanga
from .engine3d import Camera, ordenar_pintor
from .guardado import FINALES
from .scenes import EndScene, IntroScene, TutorialScene
from .sprites import a_alto, caminando
from .world import World, point_on_route, route_length

DIFICULTADES = [
    ("pacifista", "Pacifista", "Menos rumor y menos daño; el Tigre es lento, sólo salta y da zarpazos."),
    ("regular", "Regular", "El día normal en la UNI. Recomendado para la primera vez."),
    ("apeligrado", "Apeligrado", "Más rumor, más daño y un Tigre que ataca sin descanso."),
]
PRINCIPAL = [
    ("ciclo", "Salvar el ciclo", "Consigue las 3 fuentes oficiales y llévaselas al rector antes de las 3:00 pm."),
    ("susti", "Modo SUSTI sin piedad", "De noche y contra reloj: monstruos sin parar, minijefes y mejoras. ¿Cuánto aguantas?"),
    ("finales", "Finales", "Los finales que ya viste y pistas de los que te faltan."),
    ("tutorial", "Cómo se juega", "Controles, reglas y los monstruos del rumor."),
    ("opciones", "Opciones", "Volumen y pantalla completa."),
    ("salir", "Salir", "Cerrar el juego."),
]
MODOS = [
    ("solo", "Solo", "Chais contra el rumor."),
    ("pata", "Con tu Capichais", "Dos jugadores en la misma computadora (pantalla dividida)."),
]
GUINDA_CLARO = (176, 44, 66)
DORADO = (236, 190, 70)


class Burbuja:
    """Globo verde del rumor que sube flotando por el fondo."""

    def __init__(self, rnd, y=None):
        self.x = rnd.uniform(620, S.WIDTH - 40)
        self.y = S.HEIGHT + 30 if y is None else y
        self.v = rnd.uniform(18, 34)
        self.r = rnd.uniform(14, 26)
        self.fase = rnd.uniform(0, math.tau)

    def update(self, dt):
        self.y -= self.v * dt
        self.fase += dt

    def draw(self, surf):
        x = self.x + math.sin(self.fase * 1.3) * 10
        a = max(0, min(200, int((self.y - 40) * 0.6)))
        if a <= 0:
            return
        w, h = int(self.r * 2), int(self.r * 1.35)
        g = pygame.Surface((w + 10, h + 10), pygame.SRCALPHA)
        pygame.draw.ellipse(g, (*S.CHAT, a), (0, 0, w, h))
        pygame.draw.polygon(g, (*S.CHAT, a), [(6, h - 6), (2, h + 8), (16, h - 3)])
        for i in range(3):
            pygame.draw.circle(g, (255, 255, 255, a), (w // 2 - w // 5 + i * w // 5, h // 2), max(2, w // 12))
        surf.blit(g, (x - w / 2, self.y))


class TitleScene:
    def __init__(self, app):
        self.app, self.fonts, self.t = app, app.fonts_menu, 0.0
        self.world = World(app.fonts)
        self.world.sprites = app.sprites
        self.cam = Camera(S.WIDTH, S.HEIGHT)
        self.rnd = random.Random(5)
        self.pichangas = [Pichanga(c[:4], c[4], c[5], self.rnd) for c in CANCHAS]
        self.burbujas = [Burbuja(self.rnd, self.rnd.uniform(80, S.HEIGHT)) for _ in range(7)]
        self.petalos = [[self.rnd.uniform(0, S.WIDTH), self.rnd.uniform(0, S.HEIGHT), self.rnd.uniform(0, 6)]
                        for _ in range(26)]
        self.cjk = ui.cjk_font(34)
        self.pantalla, self.sel, self.animado = "principal", 0, {}
        self.aviso = None                  # (texto, tiempo)
        self.modo = "solo"
        self._velo = self._hacer_velo()
        self._rects = []
        app.musica.poner("titulo")

    # --- datos de cada pantalla ---------------------------------------------
    def opciones(self):
        g = self.app.guardado
        if self.pantalla == "principal":
            return [(k, n, d, k != "susti" or g.susti) for k, n, d in PRINCIPAL]
        if self.pantalla == "modo":
            return [(k, n, d, k == "solo") for k, n, d in MODOS] + [("volver", "Volver", "", True)]
        if self.pantalla == "dificultad":
            return [(k, n, d, True) for k, n, d in DIFICULTADES] + [("volver", "Volver", "", True)]
        if self.pantalla == "susti":
            return [("meta", f"Meta: {S.SUSTI_META} enemigos",
                     f"{S.SUSTI_META} monstruos contados contra reloj; cada derrota suma tiempo. Al final, el Tigre. "
                     f"Récord: {g.record_meta} pts", True),
                    ("infinito", "Infinito", f"Monstruos sin fin contra reloj. ¿Hasta dónde llega tu combo? Récord: {g.record_susti} pts",
                     True),
                    ("volver", "Volver", "", True)]
        if self.pantalla == "finales":
            return [(k, n if k in g.finales else "???", d, k in g.finales) for k, n, d in FINALES] + \
                [("volver", "Volver", "", True)]
        vol = int(self.app.volumen * 10 + 0.5)
        pc = "sí" if self.app.pantalla_completa else "no"
        return [("volumen", f"Volumen:  < {vol * 10}% >", "Cámbialo con A / D o con las flechas izquierda y derecha.", True),
                ("pantalla", f"Pantalla completa: {pc}", "ENTER para cambiar (también con F11).", True),
                ("destellos", f"Destellos y flashes: {'sí' if g.destellos else 'no'}",
                 "Apágalos si los destellos de pantalla te molestan (accesibilidad).", True),
                ("volver", "Volver", "", True)]

    def ir(self, pantalla, sel=0):
        self.pantalla, self.sel, self.animado = pantalla, sel, {}
        self.app.audio.play("blip")

    # --- entrada --------------------------------------------------------------
    def handle_event(self, ev):
        ops = self.opciones()
        if ev.type == pygame.MOUSEMOTION:
            for i, r in self._rects:
                if r.collidepoint(ev.pos) and i != self.sel:
                    self.sel = i
        elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            if any(r.collidepoint(ev.pos) for _, r in self._rects):
                self.elegir(ops[self.sel])
        if ev.type != pygame.KEYDOWN:
            return
        k = ev.key
        if k in (pygame.K_UP, pygame.K_w):
            self.sel = (self.sel - 1) % len(ops)
            self.app.audio.play("blip")
        elif k in (pygame.K_DOWN, pygame.K_s):
            self.sel = (self.sel + 1) % len(ops)
            self.app.audio.play("blip")
        elif k in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d) and ops[self.sel][0] == "destellos":
            self.elegir(ops[self.sel])
        elif k in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d) and ops[self.sel][0] == "volumen":
            self.app.cambiar_volumen(1 if k in (pygame.K_RIGHT, pygame.K_d) else -1)
        elif k in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER):
            self.elegir(ops[self.sel])
        elif k == pygame.K_ESCAPE:
            if self.pantalla == "principal":
                self.sel = len(ops) - 1
            else:
                self.ir("principal", [p[0] for p in PRINCIPAL].index(
                    {"modo": "ciclo", "dificultad": "ciclo"}.get(self.pantalla, self.pantalla)))

    def elegir(self, op):
        clave, _, _, libre = op
        if clave == "volver":
            atras = {"dificultad": ("modo", 0)}.get(self.pantalla)
            if atras:
                self.ir(*atras)
            else:
                self.ir("principal", [p[0] for p in PRINCIPAL].index(
                    {"modo": "ciclo"}.get(self.pantalla, self.pantalla)))
            return
        if not libre:
            self.app.audio.play("hurt")
            self.animado["temblor"] = 0.35
            if self.pantalla == "principal":
                self.aviso = ("Se desbloquea al conseguir el final bueno o el secreto.", 2.6)
            elif self.pantalla == "modo":
                self.aviso = ("¡Pronto! Estamos terminando el modo para 2 jugadores.", 2.6)
            else:
                self.aviso = (op[2], 3.0)
            return
        if self.pantalla == "principal":
            if clave == "ciclo":
                self.ir("modo")
            elif clave == "susti":
                self.ir("susti")
            elif clave == "tutorial":
                self.app.audio.play("blip")
                self.app.change(TutorialScene(self.app, desde_menu=True))
            elif clave in ("finales", "opciones"):
                self.ir(clave)
            else:
                self.app.running = False
        elif self.pantalla == "modo":
            self.modo = clave
            self.ir("dificultad", 1)
        elif self.pantalla == "susti":
            from .susti import SustiScene
            self.app.audio.play("blip")
            self.app.change(SustiScene(self.app, clave), TR.Entrada("iris", 0.6))
        elif self.pantalla == "dificultad":
            self.app.dificultad, self.app.modo = clave, self.modo
            self.app.audio.play("blip")
            self.app.change(IntroScene(self.app))
        elif self.pantalla == "finales":
            stats = {"curados": 0, "monstruos": 0, "planchas": 0, "clase": clave == "secreto",
                     "verdadero": clave == "verdadero"}
            win = clave in ("victoria", "secreto", "verdadero")
            self.app.change(EndScene(self.app, win, "rector" if win else clave, stats, 120.0, galeria=True),
                            TR.Entrada("iris", 0.6))
        elif clave == "pantalla":
            self.app.alternar_pantalla()
        elif clave == "destellos":
            g = self.app.guardado
            g.destellos = S.DESTELLOS = not g.destellos
            g.guardar()
        elif clave == "volumen":
            self.app.cambiar_volumen(1 if self.app.volumen < 1 else -10)

    # --- lógica ------------------------------------------------------------
    def update(self, dt):
        self.t += dt
        self.world.update(dt)
        for p in self.pichangas:
            p.update(dt)
        for b in self.burbujas:
            b.update(dt)
        self.burbujas = [b for b in self.burbujas if b.y > -60]
        if self.rnd.random() < dt * 0.9:
            self.burbujas.append(Burbuja(self.rnd))
        for p in self.petalos:
            p[0] += (14 + math.sin(self.t + p[2]) * 18) * dt
            p[1] += 26 * dt
            if p[1] > S.HEIGHT or p[0] > S.WIDTH:
                p[0], p[1] = self.rnd.uniform(-200, S.WIDTH), -10
        if self.aviso:
            self.aviso = (self.aviso[0], self.aviso[1] - dt) if self.aviso[1] > dt else None
        for k in list(self.animado):
            self.animado[k] -= dt
            if self.animado[k] <= 0:
                del self.animado[k]

    # --- dibujo --------------------------------------------------------------
    def _hacer_velo(self):
        """Atardecer guinda: oscuro a la izquierda para leer el menú, cálido arriba, viñeta abajo."""
        v = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        for x in range(S.WIDTH):
            k = max(0.0, 1 - x / (S.WIDTH * 0.62))
            pygame.draw.line(v, (26, 8, 16, int(70 + 150 * k ** 1.3)), (x, 0), (x, S.HEIGHT))
        cal = pygame.Surface((S.WIDTH, S.HEIGHT), pygame.SRCALPHA)
        for y in range(S.HEIGHT):
            arriba = max(0.0, 1 - y / 260)
            abajo = max(0.0, (y - S.HEIGHT + 200) / 200)
            pygame.draw.line(cal, (255, 140, 70, int(70 * arriba)), (0, y), (S.WIDTH, y))
            pygame.draw.line(cal, (14, 4, 10, int(150 * abajo)), (0, y), (S.WIDTH, y))
        v.blit(cal, (0, 0))
        return v

    def _fondo(self, surf):
        d = (self.t * 55) % route_length()
        (x, y), _ = point_on_route(d)
        cam = self.cam
        cam.look_at(x + 260, y)
        surf.fill(S.SUELO)
        self.world.draw_ground(surf, cam, (x, y))
        items = []
        self.world.collect_drawables(cam, (x, y), self.app.sprites, items)
        vis = lambda e: abs(e.x - x) < 1200 and -900 < e.y - y < 500
        for p in self.pichangas:
            p.drawables(items, vis, self.app.sprites)
        ordenar_pintor(items, cam)
        for *_, fn in items:
            fn(surf, cam)
        surf.blit(self._velo, (0, 0))
        for p in self.petalos:
            c = (206, 170, 236) if int(p[2] * 10) % 2 else (236, 214, 250)
            pygame.draw.rect(surf, c, (int(p[0]), int(p[1]), 3, 2))
        for b in self.burbujas:
            b.draw(surf)

    def _titulo(self, surf):
        f = self.fonts
        tig = a_alto(self.app.sprites.tiger["derecha"][int(self.t * 3) % 2], 86)
        surf.blit(tig, tig.get_rect(bottomleft=(60, 128 + math.sin(self.t * 2) * 3)))
        x = 60 + tig.get_width() + 16
        ui.text(surf, f, "TRES AUDIOS", (x, 34), 54, (255, 255, 255), True)
        brillo = 0.5 + 0.5 * math.sin(self.t * 2.4)
        naranja = (240, int(130 + 40 * brillo), 40)
        ui.text(surf, f, "HACEN UN TIGRE", (x, 88), 54, naranja, True)
        ui.text(surf, f, "Chais vs. el rumor del FEN  ·  Ciudad Universitaria UNI", (62, 160), 19,
                (236, 222, 206), False)
        pygame.draw.line(surf, DORADO, (62, 192), (540, 192), 2)
        for i in range(3):
            cx = 301 + (i - 1) * 16
            pygame.draw.polygon(surf, DORADO, [(cx, 186), (cx + 5, 192), (cx, 198), (cx - 5, 192)])

    def _menu(self, surf):
        f, ops = self.fonts, self.opciones()
        titulos = {"modo": "¿Cómo quieres jugar?", "dificultad": "Elige la dificultad", "finales": "Finales",
                   "opciones": "Opciones", "susti": "Modo SUSTI sin piedad"}
        y = 222
        if self.pantalla in titulos:
            ui.text(surf, f, titulos[self.pantalla], (62, y), 24, DORADO, True)
            y += 44
        alto = 44 if self.pantalla != "finales" else 38
        self._rects = []
        for i, (clave, nombre, _, libre) in enumerate(ops):
            elegido = i == self.sel
            dx = 18 if elegido else 0
            if elegido and "temblor" in self.animado:
                dx += int(math.sin(self.t * 60) * 5)
            r = pygame.Rect(56, y - 4, 470, alto - 4)
            self._rects.append((i, r))
            if elegido:
                barra = pygame.Surface(r.size, pygame.SRCALPHA)
                for xx in range(r.w):
                    pygame.draw.line(barra, (*GUINDA_CLARO, int(220 * (1 - xx / r.w) ** 0.8)), (xx, 0), (xx, r.h))
                surf.blit(barra, r)
                cy = r.centery
                pygame.draw.polygon(surf, DORADO, [(r.x + 10, cy), (r.x + 17, cy - 7), (r.x + 24, cy), (r.x + 17, cy + 7)])
            color = (255, 236, 160) if elegido and libre else (246, 240, 232) if libre else (140, 128, 132)
            if clave == "susti":
                color = (255, 96, 84) if elegido else (232, 58, 52) if libre else (150, 74, 74)
            size = 30 if self.pantalla == "principal" else 26
            tr = ui.text(surf, f, nombre, (r.x + 36 + dx, r.centery), size, color, True, "midleft")
            if not libre and clave in ("susti", "pata"):
                self._candado(surf, tr.right + 14, r.centery)
            if self.pantalla == "finales" and libre and clave != "volver":
                pygame.draw.circle(surf, (120, 220, 140), (r.right - 22, r.centery), 7)
            elif libre:
                self._icono(surf, clave, (r.right - 34, r.centery), elegido)
            y += alto
        desc = ops[self.sel][2]
        if self.pantalla == "finales" and not ops[self.sel][3] and ops[self.sel][0] != "volver":
            desc = "Pista: " + desc
        elif self.pantalla == "finales" and ops[self.sel][0] != "volver":
            desc = "ENTER para volver a verlo."
        if desc:
            for j, ln in enumerate(ui.wrap(desc, f.get(18), 470)[:2]):
                ui.text(surf, f, ln, (62, y + 12 + j * 24), 18, (226, 214, 200), False)
        if self.pantalla == "finales":
            n = len(self.app.guardado.finales & {k for k, *_ in FINALES})
            ui.text(surf, f, f"{n}/{len(FINALES)}", (526, 226), 20, DORADO, True, "topright")

    def _icono(self, surf, clave, c, elegido):
        """Ícono de cada opción: quieto y apagado; animado cuando la eliges."""
        sp, t = self.app.sprites, self.t
        if elegido and getattr(self, "_sel_previo", None) != (self.pantalla, self.sel):
            self._sel_previo, self._sel_t0 = (self.pantalla, self.sel), t
        pop = 1 + 0.35 * max(0.0, 1 - (t - getattr(self, "_sel_t0", 0.0)) / 0.25) if elegido else 1.0
        img, dy = None, 0
        if clave in ("ciclo", "solo"):
            if elegido:
                img = a_alto(caminando(sp.chais["derecha"], t, 14), 40)
                dy = -abs(math.sin(t * 14)) * 3
                for i in range(3):
                    k = (t * 2.5 + i / 3) % 1
                    pygame.draw.circle(surf, (226, 210, 180), (int(c[0] - 14 - 18 * k), c[1] + 16),
                                       max(1, int(5 * (1 - k))))
            else:
                img = a_alto(sp.chais["frente"][0], 40)
        elif clave in ("susti", "apeligrado"):
            if elegido:
                img = a_alto(sp.tiger["derecha"][int(t * 8) % 2], 38)
                dy = math.sin(t * 40) * 1.5
            else:
                img = a_alto(sp.tiger["frente"][0], 38)
        elif clave == "regular":
            img = a_alto(sp.monster["derecha" if elegido else "frente"][int(t * (6 if elegido else 0)) % 2], 38)
            dy = -abs(math.sin(t * 8)) * 3 if elegido else 0
        elif clave == "pacifista":
            img = a_alto(sp.manchas["derecha" if elegido else "frente"][int(t * 8) % 3 if elegido else 0], 30)
            dy = -abs(math.sin(t * 9)) * 2 if elegido else 0
        elif clave == "tutorial":
            img = pygame.transform.rotate(pygame.transform.scale(sp.plancha, (28, 22)), (t * 360) % 360 if elegido else 15)
        elif clave == "finales":
            self._icono_examen(surf, c, elegido, pop)
        elif clave == "opciones":
            self._icono_engranaje(surf, c, t * 2 if elegido else 0.3, pop, elegido)
        elif clave == "salir":
            self._icono_puerta(surf, c, elegido)
        elif clave == "meta":
            self._icono_bandera(surf, c, elegido)
        elif clave == "infinito":
            self._icono_infinito(surf, c, elegido)
        if img is not None:
            if pop != 1.0:
                img = pygame.transform.scale(img, (int(img.get_width() * pop), int(img.get_height() * pop)))
            if not elegido:
                img = img.copy()
                img.fill((150, 140, 150, 255), special_flags=pygame.BLEND_RGBA_MULT)
            surf.blit(img, img.get_rect(center=(c[0], int(c[1] + dy))))

    def _icono_examen(self, surf, c, elegido, pop):
        t = self.t
        hoja = pygame.Surface((26, 32), pygame.SRCALPHA)
        hoja.fill((250, 248, 240) if elegido else (190, 186, 180))
        for y in (8, 13, 18):
            pygame.draw.line(hoja, (150, 150, 160), (4, y), (21, y), 1)
        pygame.draw.circle(hoja, (210, 40, 50), (16, 24), 7, 2)
        f = self.fonts.get(11, True).render("11", True, (210, 40, 50))
        hoja.blit(f, f.get_rect(center=(16, 24)))
        ang = math.sin(t * 5) * 10 if elegido else -6
        img = pygame.transform.rotozoom(hoja, ang, pop)
        dy = -abs(math.sin(t * 5)) * 4 if elegido else 0
        surf.blit(img, img.get_rect(center=(c[0], int(c[1] + dy))))
        if elegido:
            for i in range(3):
                k = (t * 1.6 + i / 3) % 1
                x, y = c[0] + math.cos(i * 2.1 + t) * 22, c[1] - 10 - k * 14
                pygame.draw.line(surf, DORADO, (x - 3, y), (x + 3, y), 2)
                pygame.draw.line(surf, DORADO, (x, y - 3), (x, y + 3), 2)

    def _icono_engranaje(self, surf, c, ang, pop, elegido):
        col = (220, 214, 206) if elegido else (150, 144, 150)
        r1, r2 = 15 * pop, 11 * pop
        pts = []
        for i in range(16):
            a = ang + i * math.tau / 16
            r = r1 if i % 2 == 0 else r2
            pts.append((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r))
        pygame.draw.polygon(surf, col, pts)
        pygame.draw.circle(surf, (40, 26, 34), c, int(5 * pop))

    def _icono_puerta(self, surf, c, elegido):
        marco = pygame.Rect(0, 0, 26, 36)
        marco.center = c
        pygame.draw.rect(surf, (30, 20, 26), marco)
        abre = (0.5 + 0.5 * math.sin(self.t * 3)) if elegido else 0.0
        ancho = int(24 * (1 - 0.75 * abre))
        puerta = pygame.Rect(marco.x + 1, marco.y + 1, max(3, ancho), 34)
        pygame.draw.rect(surf, (170, 110, 70) if elegido else (120, 96, 84), puerta)
        pygame.draw.circle(surf, DORADO, (puerta.right - 4, c[1] + 2), 2)
        pygame.draw.rect(surf, (90, 60, 40), marco, 2)

    def _icono_bandera(self, surf, c, elegido):
        x0, y0 = c[0] - 10, c[1] - 16
        pygame.draw.line(surf, (220, 214, 206), (x0, y0), (x0, y0 + 32), 3)
        pts = []
        for i in range(9):
            x = x0 + i * 3
            ola = math.sin(self.t * 8 - i * 0.8) * 3 if elegido else 0
            pts.append((x, y0 + 2 + ola))
        pts += [(x, y + 14) for x, y in reversed(pts)]
        pygame.draw.polygon(surf, (232, 58, 52) if elegido else (150, 74, 74), pts)

    def _icono_infinito(self, surf, c, elegido):
        pts = []
        for i in range(40):
            a = i / 40 * math.tau
            d = 1 + math.sin(a) ** 2
            pts.append((c[0] + 16 * math.cos(a) / d, c[1] + 16 * math.sin(a) * math.cos(a) / d))
        col = (255, 120, 90) if elegido else (150, 110, 110)
        pygame.draw.lines(surf, col, True, pts, 3)
        if elegido:
            k = (self.t * 0.8) % 1
            x, y = pts[int(k * 39)]
            pygame.draw.circle(surf, (255, 236, 160), (int(x), int(y)), 4)

    @staticmethod
    def _candado(surf, x, cy):
        pygame.draw.arc(surf, (170, 160, 160), (x, cy - 13, 14, 16), 0, math.pi, 3)
        pygame.draw.rect(surf, (170, 160, 160), (x - 2, cy - 5, 18, 14), border_radius=3)
        pygame.draw.rect(surf, (60, 50, 54), (x + 5, cy, 4, 5))

    def _personajes(self, surf):
        sp = self.app.sprites
        chais = a_alto(caminando(sp.chais["frente"], self.t, 4) if self.pantalla == "principal"
                       else sp.chais["frente"][0], 250)
        x = S.WIDTH - 360
        sh = pygame.Surface((140, 26), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 110), sh.get_rect())
        surf.blit(sh, sh.get_rect(center=(x, 610)))
        surf.blit(chais, chais.get_rect(midbottom=(x, 612)))

    def _pie(self, surf):
        f = self.fonts
        ui.text(surf, f, "W/S o flechas: elegir   ENTER aceptar   ESC volver   F11 pantalla completa   −/+ volumen",
                (62, S.HEIGHT - 52), 15, (210, 200, 190), False)
        ui.text(surf, f, "Hecho por Sebastian e Isaac  ·  GameJam de Computación Gráfica UNI 2026", (62, S.HEIGHT - 28),
                15, (190, 176, 168), False)
        if self.cjk:
            img = self.cjk.render("三人成虎", True, (255, 230, 200))
            surf.blit(img, img.get_rect(bottomright=(S.WIDTH - 24, S.HEIGHT - 38)))
        ui.text(surf, f, "«Tres personas hacen un tigre»", (S.WIDTH - 24, S.HEIGHT - 16), 15, (220, 210, 200),
                False, "bottomright")

    def draw(self, surf):
        self._fondo(surf)
        self._personajes(surf)
        self._titulo(surf)
        self._menu(surf)
        self._pie(surf)
        if self.aviso:
            txt = self.aviso[0]
            w = self.fonts.get(18, True).size(txt)[0] + 40
            r = pygame.Rect(0, 0, w, 40)
            r.midbottom = (S.WIDTH * 3 // 4 - 40, S.HEIGHT - 80)
            ui.panel(surf, r, alpha=235, border=DORADO)
            ui.text(surf, self.fonts, txt, r.center, 18, (255, 240, 200), True, "center")
