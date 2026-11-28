"""Música por fases.

Si existen archivos en assets/musica (titulo, fase1, fase2, fase3 en .ogg,
.wav o .mp3) se usan esos. Si no, se sintetiza un loop chiptune por fase:
la misma progresión, pero cada vez más rápida y con más capas.
"""
import os

import numpy as np
import pygame

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "musica")
NOMBRES = ("titulo", "fase1", "fase2", "fase3")
TEMPO = {"titulo": 96, "fase1": 104, "fase2": 120, "fase3": 140}
CAPAS = {"titulo": 0, "fase1": 0, "fase2": 1, "fase3": 2}
ACORDES = [(45, (57, 60, 64)), (41, (53, 57, 60)), (48, (55, 60, 64)), (43, (55, 59, 62))]
MELODIA = [69, 72, 76, 74, 72, 69, 67, 69, 65, 69, 72, 69, 67, 71, 74, 71]


def _hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


class Musica:
    def __init__(self):
        self.ok = pygame.mixer.get_init() is not None
        self.actual = None
        self.archivos, self.loops = {}, {}
        if not self.ok:
            return
        self.rate, _, self.canales = pygame.mixer.get_init()
        for n in NOMBRES:
            for ext in (".ogg", ".wav", ".mp3"):
                ruta = os.path.join(CARPETA, n + ext)
                if os.path.exists(ruta):
                    self.archivos[n] = ruta
                    break
        pygame.mixer.set_reserved(1)
        self.canal = pygame.mixer.Channel(0)

    # ------------------------------------------------------------------
    def poner(self, nombre, volumen=0.55):
        if not self.ok or nombre == self.actual:
            return
        self.actual = nombre
        try:
            if nombre in self.archivos:
                self.canal.fadeout(600)
                pygame.mixer.music.load(self.archivos[nombre])
                pygame.mixer.music.set_volume(volumen)
                pygame.mixer.music.play(-1, fade_ms=800)
            else:
                pygame.mixer.music.fadeout(600)
                if nombre not in self.loops:
                    self.loops[nombre] = self._sintetizar(nombre)
                self.canal.set_volume(volumen)
                self.canal.play(self.loops[nombre], loops=-1, fade_ms=800)
        except Exception:
            self.ok = False

    def parar(self, ms=1200):
        if not self.ok:
            return
        self.actual = None
        self.canal.fadeout(ms)
        pygame.mixer.music.fadeout(ms)

    # ------------------------------------------------------------------
    def _sintetizar(self, nombre):
        r = self.rate
        negra = 60 / TEMPO[nombre]
        capa = CAPAS[nombre]
        total = int(r * negra * 16)
        buf = np.zeros(total, np.float32)

        def nota(t0, dur, f, vol, tipo="cuadrada", ciclo=0.5, caida=6.0):
            i0 = int(t0 * r)
            n = min(int(dur * r), total - i0)
            if n <= 0:
                return
            t = np.arange(n, dtype=np.float32) / r
            fase = (t * f) % 1.0
            if tipo == "cuadrada":
                s = np.where(fase < ciclo, 1.0, -1.0)
            elif tipo == "triangulo":
                s = 4 * np.abs(fase - 0.5) - 1
            elif tipo == "ruido":
                s = np.random.default_rng(i0).uniform(-1, 1, n)
            else:
                s = np.sin(2 * np.pi * np.cumsum(np.full(n, f, np.float32) * np.exp(-t * 18)) / r)
            buf[i0:i0 + n] += s * vol * np.exp(-caida * t) * np.minimum(1, np.arange(n) / 60)

        for compas, (raiz, triada) in enumerate(ACORDES):
            c0 = compas * 4 * negra
            for i in range(8):
                f = _hz(raiz + (12 if i % 2 else 0))
                nota(c0 + i * negra / 2, negra / 2, f, 0.22, "triangulo", caida=3)
            paso = negra / (4 if capa else 1)
            for i in range(int(4 * negra / paso)):
                f = _hz(triada[i % 3] + 12)
                nota(c0 + i * paso, paso, f, 0.07 if capa else 0.06, ciclo=0.25, caida=10)
            for i in range(8):
                nota(c0 + i * negra / 2, 0.05, 0, 0.05, "ruido", caida=70)
            if capa:
                for b in (0, 2):
                    nota(c0 + b * negra, 0.25, 110, 0.35, "bombo", caida=12)
                for b in (1, 3):
                    nota(c0 + b * negra, 0.15, 0, 0.13, "ruido", caida=22)
            if capa >= 2:
                for i in range(4):
                    m = MELODIA[(compas * 4 + i) % len(MELODIA)]
                    nota(c0 + i * negra, negra * 0.9, _hz(m), 0.08, ciclo=0.5, caida=2.5)
        pico = max(1e-6, float(np.abs(buf).max()))
        datos = (buf / pico * 0.8 * 32767).astype(np.int16)
        if self.canales > 1:
            datos = np.repeat(datos[:, None], self.canales, axis=1)
        return pygame.sndarray.make_sound(np.ascontiguousarray(datos))
