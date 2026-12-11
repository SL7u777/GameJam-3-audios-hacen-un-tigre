"""Música por fases.

Si existen archivos en assets/musica (titulo, fase1, fase2, fase3 en .ogg,
.wav o .mp3) se usan esos. Si no, se sintetiza un loop por fase: la misma
idea musical, cada vez más rápida y con más capas. Hay varios estilos para
escoger (Musica.estilo).
"""
import os

import numpy as np
import pygame

from . import chip
from .canciones import CANCIONES, ELEGIDAS

CARPETA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "musica")
NOMBRES = ("titulo", "fase1", "fase2", "fase3")
CAPAS = {"titulo": 0, "fase1": 0, "fase2": 1, "fase3": 2}
ESTILOS = [
    ("A", "Chiptune", {"titulo": 96, "fase1": 104, "fase2": 120, "fase3": 140}),
    ("B", "Cumbia chicha", {"titulo": 92, "fase1": 96, "fase2": 106, "fase3": 118}),
    ("C", "Suspenso (tic-tac del examen)", {"titulo": 80, "fase1": 90, "fase2": 104, "fase3": 124}),
]
ACORDES = [(45, (57, 60, 64)), (41, (53, 57, 60)), (48, (55, 60, 64)), (43, (55, 59, 62))]
MELODIA = [69, 72, 76, 74, 72, 69, 67, 69, 65, 69, 72, 69, 67, 71, 74, 71]
CHICHA = [76, 74, 72, 74, 76, 79, 76, 74, 72, 71, 69, 71, 72, 74, 72, 69]


def _hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


class Musica:
    def __init__(self):
        self.ok = pygame.mixer.get_init() is not None
        self.actual = None
        self.estilo = 0
        self.master, self.vol = 1.0, 0.55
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
        try:
            for nombre in list(ELEGIDAS) + (["apuro2"] if "apuro" in ELEGIDAS else []):
                self._chip(nombre)
        except Exception:
            pass

    def _chip(self, nombre):
        """Loop de la canción retro elegida para ese momento (en caché)."""
        if nombre not in self.loops:
            base = "apuro" if nombre == "apuro2" else nombre
            c = CANCIONES[ELEGIDAS[base]]
            if base == "apuro":
                audio = chip.render(c, tempo=1.3, transp=1, vueltas=4)
                if nombre == "apuro":
                    audio = np.concatenate([chip.jingle_apuro(c), audio])
            elif "segunda" in c:
                otra = dict(c, **c["segunda"])
                audio = np.concatenate([chip.render(c), chip.render(otra, transp=otra["transp"])])
            else:
                audio = chip.render(c, vueltas=1 if c.get("una_vez") else 2)
            self.loops[nombre] = self._a_sonido(audio)
        return self.loops[nombre]

    def _a_sonido(self, audio):
        if self.rate != chip.RATE:
            x = np.linspace(0, len(audio) - 1, int(len(audio) * self.rate / chip.RATE))
            audio = np.interp(x, np.arange(len(audio)), audio).astype(np.float32)
        datos = (audio * 0.8 * 32767).astype(np.int16)
        if self.canales > 1:
            datos = np.repeat(datos[:, None], self.canales, axis=1)
        return pygame.sndarray.make_sound(np.ascontiguousarray(datos))

    # ------------------------------------------------------------------
    def poner(self, nombre, volumen=0.55, forzar=False):
        if not self.ok or (nombre == self.actual and not forzar):
            return
        self.actual, self.vol = nombre, volumen
        volumen *= self.master
        try:
            if nombre in self.archivos:
                self.canal.fadeout(600)
                pygame.mixer.music.load(self.archivos[nombre])
                pygame.mixer.music.set_volume(volumen)
                pygame.mixer.music.play(-1, fade_ms=800)
            else:
                pygame.mixer.music.fadeout(600)
                veces = -1
                if ("apuro" if nombre == "apuro2" else nombre) in ELEGIDAS:
                    sonido = self._chip(nombre)
                    veces = 0 if CANCIONES.get(ELEGIDAS.get(nombre), {}).get("una_vez") else -1
                else:
                    clave = (nombre, self.estilo)
                    if clave not in self.loops:
                        self.loops[clave] = self._sintetizar(nombre, self.estilo)
                    sonido = self.loops[clave]
                self.canal.set_volume(volumen)
                self.canal.play(sonido, loops=veces, fade_ms=300)
        except Exception:
            self.ok = False

    def set_master(self, m):
        self.master = m
        if self.ok:
            pygame.mixer.music.set_volume(self.vol * m)
            self.canal.set_volume(self.vol * m)

    def parar(self, ms=1200):
        if not self.ok:
            return
        self.actual = None
        self.canal.fadeout(ms)
        pygame.mixer.music.fadeout(ms)

    # ------------------------------------------------------------------
    def _sintetizar(self, nombre, estilo):
        r = self.rate
        negra = 60 / ESTILOS[estilo][2][nombre]
        capa = CAPAS[nombre]
        total = int(r * negra * 16)
        buf = np.zeros(total, np.float32)

        def nota(t0, dur, f, vol, tipo="cuadrada", ciclo=0.5, caida=6.0, vibrato=0.0):
            i0 = int(t0 * r)
            n = min(int(dur * r), total - i0)
            if n <= 0:
                return
            t = np.arange(n, dtype=np.float32) / r
            if vibrato:
                fase = np.cumsum(f * (1 + vibrato * np.sin(2 * np.pi * 6 * t))) / r % 1.0
            else:
                fase = (t * f) % 1.0
            if tipo == "cuadrada":
                s = np.where(fase < ciclo, 1.0, -1.0)
            elif tipo == "triangulo":
                s = 4 * np.abs(fase - 0.5) - 1
            elif tipo == "seno":
                s = np.sin(2 * np.pi * fase)
            elif tipo == "ruido":
                s = np.random.default_rng(i0).uniform(-1, 1, n)
            else:
                s = np.sin(2 * np.pi * np.cumsum(np.full(n, f, np.float32) * np.exp(-t * 18)) / r)
            buf[i0:i0 + n] += s * vol * np.exp(-caida * t) * np.minimum(1, np.arange(n) / 60)

        [self._chiptune, self._cumbia, self._suspenso][estilo](nota, negra, capa)
        pico = max(1e-6, float(np.abs(buf).max()))
        datos = (buf / pico * 0.8 * 32767).astype(np.int16)
        if self.canales > 1:
            datos = np.repeat(datos[:, None], self.canales, axis=1)
        return pygame.sndarray.make_sound(np.ascontiguousarray(datos))

    @staticmethod
    def _chiptune(nota, negra, capa):
        for compas, (raiz, triada) in enumerate(ACORDES):
            c0 = compas * 4 * negra
            for i in range(8):
                nota(c0 + i * negra / 2, negra / 2, _hz(raiz + (12 if i % 2 else 0)), 0.22, "triangulo", caida=3)
            paso = negra / (4 if capa else 1)
            for i in range(int(4 * negra / paso)):
                nota(c0 + i * paso, paso, _hz(triada[i % 3] + 12), 0.07 if capa else 0.06, ciclo=0.25, caida=10)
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
                    nota(c0 + i * negra, negra * 0.9, _hz(m), 0.08, caida=2.5)

    @staticmethod
    def _cumbia(nota, negra, capa):
        for compas, (raiz, triada) in enumerate(ACORDES):
            c0 = compas * 4 * negra
            for b in range(4):
                t = c0 + b * negra
                nota(t, negra * 0.45, _hz(raiz if b % 2 == 0 else raiz + 7), 0.26, "triangulo", caida=4)
                nota(t + negra * 0.5, negra * 0.4, _hz(raiz + 12), 0.14, "triangulo", caida=6)
                nota(t, 0.11, 0, 0.07, "ruido", caida=14)
                nota(t + negra * 0.5, 0.05, 0, 0.06, "ruido", caida=40)
                nota(t + negra * 0.75, 0.05, 0, 0.06, "ruido", caida=40)
                if capa:
                    nota(t + negra * 0.5, negra * 0.3, _hz(triada[b % 3] + 12), 0.06, ciclo=0.3, caida=12)
            if capa:
                nota(c0, 0.25, 100, 0.3, "bombo", caida=12)
                nota(c0 + 3.5 * negra, 0.12, 0, 0.12, "ruido", caida=18)
            paso = negra / 2
            for i in range(8):
                m = CHICHA[(compas * 8 + i) % len(CHICHA)] - (0 if capa >= 1 else 12)
                if capa == 0 and i % 2:
                    continue
                nota(c0 + i * paso, paso * 0.95, _hz(m), 0.11, ciclo=0.5, caida=1.5, vibrato=0.012)

    @staticmethod
    def _suspenso(nota, negra, capa):
        for compas, (raiz, triada) in enumerate(ACORDES):
            c0 = compas * 4 * negra
            for m in triada:
                for det in (1.0, 1.004):
                    nota(c0, 4 * negra, _hz(m) * det, 0.05, "triangulo", caida=0.25)
            for i in range(8):
                nota(c0 + i * negra / 2, negra / 2, _hz(raiz), 0.2, "seno", caida=5)
            for b in range(4):
                nota(c0 + b * negra, 0.03, 2400 if b % 2 == 0 else 1800, 0.1, "seno", caida=80)
            if capa:
                for i in range(16):
                    nota(c0 + i * negra / 4, negra / 4, _hz(triada[i % 3] + 12), 0.05, ciclo=0.2, caida=14)
                nota(c0, 0.3, 90, 0.3, "bombo", caida=10)
                nota(c0 + 2 * negra, 0.3, 90, 0.3, "bombo", caida=10)
            if capa >= 2:
                for b in range(4):
                    nota(c0 + b * negra + negra / 2, 0.15, 0, 0.1, "ruido", caida=25)
                nota(c0 + 3 * negra, negra, _hz(raiz + 24), 0.06, caida=3, vibrato=0.02)
