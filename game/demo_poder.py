"""Demo en bucle del poder de cada personaje para la pantalla de selección: una escenita de perfil
donde los audios avanzan y el personaje usa su poder."""
import math
import random

import pygame

from . import balon
from . import content as C
from .sprites import PATADA, cuadro_patada, a_alto, cuadro_bebe

SORPRESAS = ("bomba", "cartas", "racimo")
NOMBRES = {"bomba": "¡BOMBAZO!", "cartas": "¡CARTAS!", "racimo": "¡RACIMO!"}
ROSA, VERDE = (240, 120, 160), (120, 230, 140)

CICLO, INICIO, FIN = 5.0, 0.7, 4.3
ORO = (255, 214, 70)


def _carta():
    s = pygame.Surface((16, 22), pygame.SRCALPHA)
    pygame.draw.rect(s, (150, 30, 48), s.get_rect(), border_radius=3)
    pygame.draw.rect(s, (236, 190, 70), s.get_rect(), 2, border_radius=3)
    return s


class DemoPoder:
    def __init__(self, sprites, pj, w, h):
        self.sp, self.pj, self.w, self.h = sprites, pj, w, h
        self.k = k = h / 322
        self.alto, self.alto_m = int(140 * k), int(96 * k)
        self.suelo = h - int(46 * k)
        self.cx = int(w * (0.24 if pj == "willy" else 0.15))
        self.carta = pygame.transform.scale_by(_carta(), 1.4 * k)
        self.fuente = pygame.font.Font(None, 30)
        self.plancha = pygame.transform.scale_by(sprites.plancha, 1.6 * k)
        self.oro = self.plancha.copy()
        self.oro.fill((255, 220, 90, 255), special_flags=pygame.BLEND_RGBA_MULT)
        self.reiniciar()

    def reiniciar(self):
        self.u, self.rnd, self.derrotados = 0.0, random.Random(7), 0
        self.monstruos, self.tiros, self.textos, self.ondas = [], [], [], []
        self.cd, self.capi_x, self.capi_salto = 0.4, self.cx, 0.0
        self.patada = self.lanzo = None
        self.grupo, self.lluvia, self.caja, self.bombitas = [], [], None, []
        self.lluvia_cd = self.caja_cd = self.flash = 0.0
        self.n_cajas = 0
        for i in range(4):
            self._nuevo(self.w * 0.45 + i * self.w * 0.12)

    def _nuevo(self, x=None):
        if x is None:
            x = max([self.w + 30.0] + [m["x"] + self.w * 0.13 for m in self.monstruos if m["vida"] > 0])
        self.monstruos.append({"x": x, "y": int(self.rnd.choice((-16, -4, 8, 18)) * self.k),
                               "vida": 3.0, "golpe": 0.0, "fase": self.rnd.random() * 6})

    @property
    def activo(self):
        return INICIO <= self.u < FIN

    # --- simulación -------------------------------------------------------------
    def update(self, dt):
        self.u += dt
        if self.patada is not None:
            self.patada = self.patada + dt if self.patada + dt < PATADA else None
        if self.lanzo is not None:
            self.lanzo = self.lanzo + dt if self.lanzo + dt < 0.3 else None
        if self.u >= CICLO:
            self.reiniciar()
            return
        for m in self.monstruos:
            m["golpe"] = max(0.0, m["golpe"] - dt)
            if m["x"] > self.cx + self.w * (0.22 if self.pj == "willy" else 0.16):
                m["x"] -= self.w * 0.06 * dt
        self.cd -= dt
        getattr(self, "_" + self.pj)(dt)
        for p in self.tiros:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            for m in self.monstruos:
                if id(m) in p["golpes"] or m["vida"] <= 0:
                    continue
                if abs(p["x"] - m["x"]) < self.alto_m * 0.3 and abs(p["y"] - (self.suelo + m["y"] - self.alto_m * 0.45)) < self.alto_m * 0.5:
                    p["golpes"].add(id(m))
                    self._dano(m, p["dano"])
                    if not p["atraviesa"]:
                        p["x"] = 9999
                        break
        self.tiros = [p for p in self.tiros if -20 < p["x"] < self.w + 20]
        for t in self.textos:
            t[2] += dt
        self.textos = [t for t in self.textos if t[2] < 0.8]
        for o in self.ondas:
            o[1] += dt
        self.ondas = [o for o in self.ondas if o[1] < 0.45]
        vivos = [m for m in self.monstruos if m["vida"] > 0]
        self.monstruos = vivos
        while len(self.monstruos) < 4:
            self._nuevo()

    def _dano(self, m, d):
        m["vida"] -= d
        m["golpe"] = 0.15
        if m["vida"] <= 0:
            self.derrotados += 1
            doble = self.activo and self.pj == "chais"
            self.textos.append([m["x"], self.suelo + m["y"] - self.alto_m - 10, 0.0, "×2" if doble else "+1", None])

    def _tirar(self, ang=0.0, dano=1.0, tipo="plancha", atraviesa=False, vel=0.9, x=None, y=None):
        vel *= self.w
        if x is None:
            self.lanzo = 0.0
        x = self.cx + self.alto * 0.25 if x is None else x
        y = self.suelo - self.alto * 0.5 if y is None else y
        self.tiros.append({"x": x, "y": y, "vx": math.cos(ang) * vel, "vy": math.sin(ang) * vel,
                           "tipo": tipo, "dano": dano, "atraviesa": atraviesa, "golpes": set()})

    def _normal(self):
        if self.cd <= 0:
            self.cd = 0.7
            self._tirar()

    def _chais(self, dt):
        if not self.activo:
            return self._normal()
        if self.cd <= 0:
            self.cd = 0.11
            self._tirar(self.rnd.uniform(-0.06, 0.08))

    def _willy(self, dt):
        self._normal()
        if self.activo and not self.grupo:
            puestos = ((-0.15, -20), (0.1, -14), (-0.06, 22))
            for i, (dx, dy) in enumerate(puestos):
                self.grupo.append({"x": -40.0 - i * 50, "y": int(dy * self.k), "meta": self.cx + dx * self.w,
                                   "cd": 0.1 + i * 0.1, "v": i, "trago": 0.0})
        for a in self.grupo:
            if a.get("lanzo") is not None:
                a["lanzo"] = a["lanzo"] + dt if a["lanzo"] + dt < 0.24 else None
            if not self.activo:
                a["x"] -= self.w * 0.5 * dt
                continue
            falta = a["meta"] - a["x"]
            a["x"] += max(-self.w * 0.6 * dt, min(self.w * 0.6 * dt, falta))
            if abs(falta) < 4 and a["trago"] < 1.0:      # primero se toma el Hey Fit
                a["trago"] += dt / 0.9
            elif abs(falta) < 4:
                a["cd"] -= dt
                if a["cd"] <= 0:
                    a["cd"], a["lanzo"] = 0.28, 0.0
                    alto = self.alto * 0.9
                    self._tirar(self.rnd.uniform(-0.04, 0.06), x=a["x"] + alto * 0.25,
                                y=self.suelo + a["y"] - alto * 0.5)
        if not self.activo and self.grupo and all(a["x"] < -60 for a in self.grupo):
            self.grupo = []

    def _darcy(self, dt):
        self._normal()
        self.caja_cd -= dt
        self.flash = max(0.0, self.flash - dt)
        if self.activo and self.caja is None and self.caja_cd <= 0:
            self.caja = {"x": self.cx + self.w * 0.08, "t": 0.0}
        c = self.caja
        if c:
            c["t"] += dt
            if c["t"] >= 1.1:
                self._sorpresa(c, SORPRESAS[self.n_cajas % 3])
                self.n_cajas += 1
                self.caja, self.caja_cd = None, 0.5
        for b in self.bombitas:
            b["t"] += dt
            if b["t"] >= b["dur"] and not b.get("boom"):
                b["boom"] = True
                self.ondas.append([b["x1"], 0.0, ROSA, 0.7])
                for m in self.monstruos:
                    if abs(m["x"] - b["x1"]) < self.w * 0.07:
                        self._dano(m, 9)
        self.bombitas = [b for b in self.bombitas if not b.get("boom")]

    def _sorpresa(self, c, tipo):
        y = self.suelo - 20 * self.k
        self.textos.append([c["x"] + 40 * self.k, y - self.alto * 0.9, 0.0, NOMBRES[tipo], ROSA])
        if tipo == "bomba":
            self.flash = 0.3
            self.ondas.append([c["x"], 0.0, (255, 170, 80), 4.0])
            for m in self.monstruos:
                self._dano(m, 9)
        elif tipo == "cartas":
            for i in range(10):
                a = -math.pi * 0.9 + i / 9 * math.pi * 1.1
                self._tirar(a, 9, "carta", True, 0.8, x=c["x"], y=y)
        else:
            for i in range(5):
                self.bombitas.append({"x0": c["x"], "x1": c["x"] + self.w * (0.12 + 0.12 * i), "t": 0.0,
                                      "dur": 0.4 + i * 0.1})

    def _crackpi(self, dt):
        if not self.activo:
            self.capi_x += (self.cx - self.capi_x) * min(1.0, dt * 4)
            return self._normal()
        vivos = sorted(self.monstruos, key=lambda m: m["x"])
        meta = vivos[0]["x"] - self.alto * 0.3 if vivos else self.capi_x
        self.capi_x += max(-self.w * 0.3 * dt, min(self.w * 0.3 * dt, meta - self.capi_x))
        if self.capi_salto > 0:
            self.capi_salto -= dt
            if self.capi_salto <= 0:
                self.ondas.append([self.capi_x + self.alto * 0.15, 0.0])
                for m in self.monstruos:
                    if abs(m["x"] - self.capi_x - self.alto * 0.15) < self.w * 0.17:
                        self._dano(m, 9)
        elif self.cd <= 0 and self.u > INICIO + 0.4:
            self.cd, self.capi_salto = 0.85, 0.35

    def _edy(self, dt):
        if not self.activo:
            self._normal()
        elif self.cd <= 0:
            self.cd = 0.45
            self._tirar(self.rnd.uniform(-0.04, 0.06), 1.5, "pelota", True, y=self.suelo - self.alto * 0.12)
            self.patada = 0.0
        self.lluvia_cd -= dt
        if self.activo and self.u > INICIO + 0.3 and self.lluvia_cd <= 0:
            self.lluvia_cd = 1.3
            vivos = sorted(self.monstruos, key=lambda m: m["x"])
            for i in range(5):
                x = vivos[i]["x"] if i < len(vivos) else self.w * (0.4 + 0.12 * i)
                self.lluvia.append({"x": x + self.rnd.uniform(-10, 10), "t": -i * 0.08})
        for b in self.lluvia:
            b["t"] += dt
            if b["t"] >= 0.7 and not b.get("cayo"):
                b["cayo"] = True
                self.ondas.append([b["x"], 0.0, VERDE, 0.6])
                for m in self.monstruos:
                    if abs(m["x"] - b["x"]) < self.w * 0.07:
                        self._dano(m, 9)
        self.lluvia = [b for b in self.lluvia if b["t"] < 0.95]
        for p in self.tiros:
            if p["tipo"] == "pelota" and len(p["golpes"]) >= 2:
                p["x"] = 9999

    # --- dibujo -----------------------------------------------------------------
    def draw(self, surf, rect, hoja):
        sub = surf.subsurface(rect)
        self._fondo(sub)
        items = [(m["y"], self._monstruo, m) for m in self.monstruos]
        items.append((0, self._personaje, hoja))
        items += [(a["y"], self._ayudante, a) for a in self.grupo]
        if self.caja:
            items.append((1, self._caja, self.caja))
        for _, f, arg in sorted(items, key=lambda i: i[0]):
            f(sub, arg)
        for o in self.ondas:
            col, esc = (o[2], o[3]) if len(o) > 2 else ((170, 220, 255), 1.0)
            r = int((20 + o[1] / 0.45 * 90) * self.k * 1.4 * esc)
            pygame.draw.ellipse(sub, col, (o[0] - r, self.suelo - r // 4, 2 * r, r // 2), 3)
        if self.flash > 0:
            velo = pygame.Surface(sub.get_size(), pygame.SRCALPHA)
            velo.fill((255, 170, 90, int(150 * self.flash / 0.3)))
            sub.blit(velo, (0, 0))
        for b in self.lluvia:
            if b["t"] < 0:
                continue
            k = min(1.0, b["t"] / 0.7)
            r = int((6 + 14 * k) * self.k)
            pygame.draw.ellipse(sub, (20, 24, 34), (b["x"] - r, self.suelo - r // 4, 2 * r, r // 2))
            if not b.get("cayo"):
                self._balon(sub, b["x"], self.suelo - 10 - (1 - k) ** 1.6 * self.suelo)
        for b in self.bombitas:
            k = min(1.0, b["t"] / b["dur"])
            x = b["x0"] + (b["x1"] - b["x0"]) * k
            y = self.suelo - 14 * self.k - math.sin(k * math.pi) * 70 * self.k
            r = max(4, int(8 * self.k))
            pygame.draw.circle(sub, (40, 20, 40), (int(x), int(y)), r)
            pygame.draw.circle(sub, ROSA, (int(x), int(y)), r, 2)
        for p in self.tiros:
            if p["tipo"] == "pelota":
                self._balon(sub, p["x"], p["y"])
                continue
            if p["tipo"] == "carta":
                img = pygame.transform.rotate(self.carta, -self.u * 900 % 360)
            else:
                img = pygame.transform.rotate(self.oro if p["tipo"] == "oro" else self.plancha, -self.u * 720 % 360)
            sub.blit(img, img.get_rect(center=(int(p["x"]), int(p["y"]))))
        for x, y, t, txt, col in self.textos:
            img = self.fuente.render(txt, True, col or (ORO if txt == "×2" else (255, 255, 255)))
            img.set_alpha(int(255 * (1 - t / 0.8)))
            sub.blit(img, img.get_rect(center=(int(x), int(y - t * 40))))

    def _balon(self, s, x, y):
        balon.dibujar(s, (x, y), max(8, int(14 * self.k)), self.u * 14)

    def _ayudante(self, s, a):
        hoja = self.sp.students[self.sp.grupo_variantes[a["v"]]]
        andando = abs(a["meta"] - a["x"]) > 4 or not self.activo
        lado = "derecha" if self.activo else "izquierda"
        img = hoja[lado][(1, 0, 2, 0)[int(self.u * 8) % 4] if andando else 0]
        if self.activo and not andando and a["trago"] < 1.0:
            img = self.sp.bebe["clase_" + C.CLASE[a["v"]].lower()][cuadro_bebe(a["trago"])]
        alto = int(self.alto * 0.9)
        if a.get("lanzo") is not None and not andando:            # sostiene el paquete y lanza
            lanza = self.sp.lanza_de("clase_" + C.CLASE[a["v"]].lower())
            if lanza is not None:
                nuevo = lanza["derecha"][1 if a["lanzo"] < 0.1 else 2]
                alto = int(alto * nuevo.get_height() / hoja["derecha"][0].get_height())
                img = nuevo
        img = a_alto(img, alto)
        s.blit(img, img.get_rect(midbottom=(int(a["x"]), self.suelo + a["y"])))

    def _caja(self, s, c):
        lado = int(34 * self.k)
        img = pygame.transform.scale(self.sp.caja_sorpresa, (lado, lado))
        if int(c["t"] * (4 + 10 * c["t"])) % 2:
            img.fill((70, 40, 40), special_flags=pygame.BLEND_RGB_ADD)
        img = pygame.transform.rotate(img, math.sin(c["t"] * 40) * 6 * c["t"])
        s.blit(img, img.get_rect(midbottom=(int(c["x"]), self.suelo + 6)))

    def _fondo(self, s):
        w, h = s.get_size()
        sol = 0.0
        if self.pj == "chais":
            sol = min(1.0, max(0.0, (self.u - INICIO) / 0.6)) * min(1.0, max(0.0, (FIN + 0.4 - self.u) / 0.6))
        for y in range(0, self.suelo, 4):
            k = y / self.suelo
            noche = (16 + 20 * k, 16 + 14 * k, 40 + 20 * k)
            dia = (255 * (0.5 + 0.5 * k), 150 + 60 * k, 90 + 30 * k)
            col = [int(a + (b - a) * sol * 0.75) for a, b in zip(noche, dia)]
            pygame.draw.rect(s, col, (0, y, w, 4))
        if sol:
            pygame.draw.circle(s, (255, 230, 150), (w - 80, int(self.suelo - 10 - sol * 50)), 30)
        pygame.draw.rect(s, (46, 50, 66), (0, self.suelo, w, h - self.suelo))
        for x in range(-40, w, 60):
            xx = x + int(-self.u * 20) % 60
            pygame.draw.line(s, (58, 62, 80), (xx, self.suelo + 6), (xx + 30, h), 2)

    def _monstruo(self, s, m):
        img = a_alto(self.sp.monster["izquierda"][int(self.u * 4 + m["fase"]) % 2], self.alto_m)
        if m["golpe"] > 0:
            img = img.copy()
            img.fill((255, 255, 255), special_flags=pygame.BLEND_RGB_MAX)
        s.blit(img, img.get_rect(midbottom=(int(m["x"]), self.suelo + m["y"])))

    def _personaje(self, s, hoja):
        if self.pj == "crackpi" and self.activo:
            salto = math.sin(max(0.0, self.capi_salto) / 0.35 * math.pi) * 50 * self.k
            img = a_alto(self.sp.capibara["derecha"][int(self.u * 6) % 3], int(self.alto * 0.95))
            s.blit(img, img.get_rect(midbottom=(int(self.capi_x), self.suelo + 4 - int(salto))))
            return
        x = int(self.capi_x if self.pj == "crackpi" else self.cx)
        if self.activo and self.pj in ("willy", "chais", "darcy", "edy"):
            d = int(self.alto * 1.2)
            brillo = pygame.Surface((d, d), pygame.SRCALPHA)
            col = {"willy": ORO, "chais": (255, 190, 90), "darcy": ROSA, "edy": VERDE}[self.pj]
            pygame.draw.circle(brillo, (*col, 60 + int(30 * math.sin(self.u * 10))), (d // 2, d // 2), d // 2 - 2)
            s.blit(brillo, brillo.get_rect(center=(x, self.suelo - self.alto // 2)))
        img = a_alto(hoja["derecha"][0], self.alto)
        if self.lanzo is not None and self.pj in self.sp.lanza:       # sostiene el paquete y lanza
            img = self.sp.lanza[self.pj]["derecha"][1 if self.lanzo < 0.12 else 2]
            img = a_alto(img, round(self.alto * img.get_height() / hoja["derecha"][0].get_height()))
        if self.pj == "edy" and self.patada is not None:
            img = self.sp.bryan_patea["derecha"][cuadro_patada(self.patada)]
            img = a_alto(img, round(self.alto * img.get_height() / hoja["derecha"][0].get_height()))
        s.blit(img, img.get_rect(midbottom=(x, self.suelo + 4)))
