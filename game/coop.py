"""Antes del cooperativo: un calentamiento corto para que los dos prueben sus teclas.

Cada uno tiene su cancha: se mueve, lanza planchas a un monstruo de práctica, saluda y suelta la verdad.
Cada tecla que responde queda marcada con un ✔.
"""
import math
import random

import pygame

from . import settings as S
from . import ui
from .sprites import a_alto, caminando

J1 = {"arriba": pygame.K_w, "izquierda": pygame.K_a, "abajo": pygame.K_s, "derecha": pygame.K_d,
      "lanzar": pygame.K_SPACE, "usar": pygame.K_e, "poder": pygame.K_q}
J2 = {"arriba": pygame.K_UP, "izquierda": pygame.K_LEFT, "abajo": pygame.K_DOWN, "derecha": pygame.K_RIGHT,
      "lanzar": pygame.K_j, "usar": pygame.K_k, "poder": pygame.K_l}
ROTULOS = {pygame.K_w: "W", pygame.K_a: "A", pygame.K_s: "S", pygame.K_d: "D", pygame.K_SPACE: "ESPACIO",
           pygame.K_e: "E", pygame.K_q: "Q", pygame.K_j: "J", pygame.K_k: "K", pygame.K_l: "L"}
FLECHAS = {pygame.K_UP: 0, pygame.K_LEFT: 1, pygame.K_DOWN: 2, pygame.K_RIGHT: 3}
ROSA, CELESTE = (255, 150, 170), (130, 200, 255)
CANCHAS = (pygame.Rect(40, 320, 560, 280), pygame.Rect(680, 320, 560, 280))
FRASES = ("¡Listo!", "¡Vamos!", "¿Y el examen?", "¡A desmentir!", "¡Fuentes oficiales!")
VEL, PLANCHA_VEL = 190, 560


class PruebaTecladoScene:
    def __init__(self, app):
        self.app, self.t = app, 0.0
        self.fonts = app.fonts_menu
        self.vistas = {}
        self.listos = None                          # cuándo terminaron de probar todas las teclas
        self.pjs = []
        for i, (teclas, pj, nombre, col) in enumerate(((J1, "chais", "Chais", ROSA), (J2, "crackpi", "Crackpi", CELESTE))):
            c = CANCHAS[i]
            self.pjs.append({"teclas": teclas, "pj": pj, "nombre": nombre, "col": col, "cancha": c,
                             "x": c.x + 110, "y": c.bottom - 50, "mira": (1.0, 0.0), "anda": False,
                             "planchas": [], "olas": [], "globo": None,
                             "diana": {"x": c.right - 90, "y": c.bottom - 50, "golpe": 0.0, "n": 0}})

    # ------------------------------------------------------------------ entrada
    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            from .play import PlayScene
            from . import transiciones as TR
            self.app.audio.play("blip")
            self.app.change(PlayScene(self.app, coop=True, en_aula=True), TR.Entrada("iris", 0.6))
            return
        if ev.key == pygame.K_ESCAPE:
            self.app.cerrar_hacia(lambda e: self.app.go_title(e, "modo"))
            return
        for q in self.pjs:
            t = q["teclas"]
            if ev.key not in t.values():
                continue
            self.vistas[ev.key] = self.t
            if ev.key == t["lanzar"]:
                q["planchas"].append({"x": q["x"] + q["mira"][0] * 20, "y": q["y"] - 40, "vx": q["mira"][0] * PLANCHA_VEL,
                                      "vy": q["mira"][1] * PLANCHA_VEL})
                self.app.audio.play("shoot", 0.6)
            elif ev.key == t["usar"]:
                q["globo"] = [random.choice(FRASES), 1.4]
                self.app.audio.play("blip")
            elif ev.key == t["poder"]:
                q["olas"].append({"r": 10.0, "pego": False})
                self.app.audio.play("wave", 0.6)

    # ------------------------------------------------------------------ lógica
    def update(self, dt):
        self.t += dt
        k = pygame.key.get_pressed()
        for q in self.pjs:
            t, c, d = q["teclas"], q["cancha"], q["diana"]
            for tecla in t.values():
                if k[tecla]:
                    self.vistas[tecla] = self.t
            mx = k[t["derecha"]] - k[t["izquierda"]]
            my = k[t["abajo"]] - k[t["arriba"]]
            q["anda"] = bool(mx or my)
            if q["anda"]:
                n = math.hypot(mx, my)
                q["mira"] = (mx / n, my / n)
                q["x"] = min(c.right - 40, max(c.x + 40, q["x"] + mx / n * VEL * dt))
                q["y"] = min(c.bottom - 16, max(c.y + 126, q["y"] + my / n * VEL * dt))
            for p in q["planchas"]:
                p["x"] += p["vx"] * dt
                p["y"] += p["vy"] * dt
                if math.hypot(p["x"] - d["x"], p["y"] - (d["y"] - 40)) < 46:
                    p["fuera"] = True
                    self._golpe(d)
                elif not c.inflate(40, 40).collidepoint(p["x"], p["y"]):
                    p["fuera"] = True
            q["planchas"] = [p for p in q["planchas"] if not p.get("fuera")]
            for o in q["olas"]:
                o["r"] += 300 * dt
                if not o["pego"] and o["r"] >= math.hypot(d["x"] - q["x"], d["y"] - q["y"]):
                    o["pego"] = True
                    self._golpe(d)
            q["olas"] = [o for o in q["olas"] if o["r"] < 320]
            if q["globo"]:
                q["globo"][1] -= dt
                if q["globo"][1] <= 0:
                    q["globo"] = None
            d["golpe"] = max(0.0, d["golpe"] - dt)
        if self.listos is None and self.probadas() == 14:
            self.listos = self.t
            self.app.audio.play("source")

    def _golpe(self, d):
        d["golpe"], d["n"] = 0.35, d["n"] + 1
        self.app.audio.play("hit", 0.6)

    def probadas(self, teclas=None):
        todas = list(J1.values()) + list(J2.values()) if teclas is None else list(teclas.values())
        return sum(1 for t in todas if t in self.vistas)

    # ------------------------------------------------------------------ dibujo
    def _tecla(self, surf, tecla, rect, k):
        encendida = k[tecla]
        vista = tecla in self.vistas
        baja = 3 if encendida else 0
        fondo = (255, 214, 90) if encendida else (70, 150, 96) if vista else (50, 44, 62)
        pygame.draw.rect(surf, (20, 16, 26), rect.move(0, 4), border_radius=8)
        r = rect.move(0, baja)
        pygame.draw.rect(surf, fondo, r, border_radius=8)
        pygame.draw.rect(surf, (230, 226, 240), r, 2, border_radius=8)
        col = (30, 20, 20) if encendida else (240, 236, 246)
        c = r.center
        if tecla in FLECHAS:
            a = (-math.pi / 2, math.pi, math.pi / 2, 0)[FLECHAS[tecla]]
            pts = [(c[0] + math.cos(a) * 11, c[1] + math.sin(a) * 11),
                   (c[0] + math.cos(a + 2.4) * 9, c[1] + math.sin(a + 2.4) * 9),
                   (c[0] + math.cos(a - 2.4) * 9, c[1] + math.sin(a - 2.4) * 9)]
            pygame.draw.polygon(surf, col, pts)
        else:
            ui.text(surf, self.fonts, ROTULOS[tecla], c, 16 if len(ROTULOS[tecla]) > 2 else 22, col, True, "center",
                    shadow=False)
        if vista and not encendida:                          # ✔ en la esquina: ya funcionó
            hace = self.t - self.vistas[tecla]
            e = 1 + 0.4 * math.sin(math.pi * min(1.0, hace / 0.3)) if hace < 0.3 else 1.0
            cx, cy = r.right - 2, r.top + 2
            pygame.draw.circle(surf, (20, 16, 26), (cx, cy), int(9 * e))
            pygame.draw.circle(surf, (110, 220, 140), (cx, cy), int(7 * e))
            pygame.draw.lines(surf, (255, 255, 255), False, [(cx - 4, cy), (cx - 1, cy + 3), (cx + 4, cy - 3)], 2)

    def _cabecera(self, surf, q, cx, k):
        f, sp, t = self.fonts, self.app.sprites, q["teclas"]
        cara = a_alto(sp.cara(q["pj"], "feliz" if self.probadas(t) == 7 else "normal"), 40)
        ancho = cara.get_width() + 8 + f.get(30, True).size(q["nombre"])[0]
        x0 = cx - ancho // 2
        surf.blit(cara, cara.get_rect(midleft=(x0, 168)))
        ui.text(surf, f, q["nombre"], (x0 + cara.get_width() + 8, 168), 30, q["col"], True, "midleft")
        n = self.probadas(t)
        ui.text(surf, f, f"{n}/7", (cx + 236, 168), 20, (110, 220, 140) if n == 7 else (200, 192, 214), True, "midright")
        u = 50
        bx = cx - 170
        self._tecla(surf, t["arriba"], pygame.Rect(bx - u // 2, 196, u - 6, u - 6), k)
        for i, n_ in enumerate(("izquierda", "abajo", "derecha")):
            self._tecla(surf, t[n_], pygame.Rect(bx - u // 2 + (i - 1) * u, 196 + u, u - 6, u - 6), k)
        ui.text(surf, f, "moverse", (bx, 300), 14, (200, 194, 216), False, "midtop")
        botones = (("lanzar", "lanzar"), ("usar", "saludar"), ("poder", "verdad"))
        anchos = [112 if t[n_] == pygame.K_SPACE else 58 for n_, _ in botones]
        x0 = cx - 60
        for (n_, rot), w in zip(botones, anchos):
            self._tecla(surf, t[n_], pygame.Rect(x0, 222, w, 46), k)
            ui.text(surf, f, rot, (x0 + w // 2, 274), 14, (200, 194, 216), False, "midtop")
            x0 += w + 12

    def _cancha(self, surf, q):
        sp, c, d = self.app.sprites, q["cancha"], q["diana"]
        ui.panel(surf, c, color=(36, 30, 48), alpha=255, border=q["col"], radius=16)
        surf.set_clip(c.inflate(-6, -6))               # nada se sale de la cancha
        piso = c.inflate(-16, -16)
        pygame.draw.rect(surf, (58, 50, 70), piso, border_radius=10)
        for x in range(piso.x + 30, piso.right, 60):
            pygame.draw.line(surf, (66, 58, 80), (x, piso.y + 6), (x, piso.bottom - 6), 2)
        # monstruo de práctica
        g = d["golpe"]
        img = a_alto(sp.monster["frente"][int(self.t * 3) % 2], 86)
        if g > 0:
            img = img.copy()
            img.fill((150, 150, 150), special_flags=pygame.BLEND_RGB_ADD)
        sx = math.sin(self.t * 70) * 5 * (g / 0.35)
        surf.blit(img, img.get_rect(midbottom=(int(d["x"] + sx), int(d["y"]))))
        if g > 0:
            ui.text(surf, self.app.fonts, "¡Pum!", (d["x"], d["y"] - 96 - int((0.35 - g) * 60)), 18, (255, 236, 150),
                    True, "center")
        ui.text(surf, self.app.fonts, f"x{d['n']}", (d["x"] + 46, d["y"] - 10), 15, (220, 214, 230), True, "midleft")
        for o in q["olas"]:                            # la verdad: onda que crece
            a = max(0, int(200 * (1 - o["r"] / 320)))
            capa = pygame.Surface((int(o["r"] * 2) + 8, int(o["r"]) + 8), pygame.SRCALPHA)
            pygame.draw.ellipse(capa, (140, 200, 255, a), capa.get_rect(), 4)
            surf.blit(capa, capa.get_rect(center=(int(q["x"]), int(q["y"]))))
        # el personaje
        hojas = getattr(sp, q["pj"])
        mx, my = q["mira"]
        vista = "derecha" if mx > 0.3 else "izquierda" if mx < -0.3 else "espalda" if my < 0 else "frente"
        cuadro = caminando(hojas[vista], self.t, 10) if q["anda"] else hojas[vista][0]
        pj = a_alto(cuadro, 110)
        bote = abs(math.sin(self.t * 12)) * 5 if q["anda"] else 0
        r = pj.get_rect(midbottom=(int(q["x"]), int(q["y"] - bote)))
        pygame.draw.ellipse(surf, (30, 24, 38), (q["x"] - 26, q["y"] - 7, 52, 14))
        surf.blit(pj, r)
        for p in q["planchas"]:
            pl = pygame.transform.rotate(pygame.transform.scale(sp.plancha, (30, 24)), self.t * 900)
            surf.blit(pl, pl.get_rect(center=(int(p["x"]), int(p["y"]))))
        surf.set_clip(None)
        if q["globo"]:
            ui.bubble(surf, self.app.fonts, q["globo"][0], r.centerx, r.y - 2, "curado", 16)

    def draw(self, surf):
        f, k = self.fonts, pygame.key.get_pressed()
        surf.fill((22, 16, 30))
        for i in range(0, S.WIDTH + 200, 40):
            x = i - (self.t * 30) % 40
            pygame.draw.line(surf, (30, 24, 40), (x, 0), (x - 200, S.HEIGHT), 1)
        ui.text(surf, f, "¡A calentar!", (S.WIDTH // 2, 22), 46, (255, 236, 160), True, "midtop")
        ui.text(surf, f, "Pruébense las teclas: cada una que funciona queda marcada.", (S.WIDTH // 2, 84), 20,
                (226, 222, 240), False, "midtop")
        for q, cx in zip(self.pjs, (S.WIDTH // 4, 3 * S.WIDTH // 4)):
            self._cabecera(surf, q, cx, k)
            self._cancha(surf, q)
        pygame.draw.line(surf, (236, 190, 70), (S.WIDTH // 2, 140), (S.WIDTH // 2, 620), 2)
        pie = "[ENTER] ¡a jugar!     [ESC] volver"
        if self.listos is not None:
            e = 1 + 0.06 * math.sin(self.t * 6)
            caja = pygame.Rect(0, 0, int(360 * e), int(46 * e))
            caja.center = (S.WIDTH // 2, 640)
            ui.panel(surf, caja, color=(28, 70, 44), alpha=240, border=(110, 220, 140), radius=14)
            ui.text(surf, f, "¡Listos los dos!", caja.center, 28, (190, 255, 205), True, "center")
        ui.texto_teclas(surf, f, pie, (S.WIDTH // 2, S.HEIGHT - 34), 22, (236, 230, 246), False, "center")
