"""Efectos de sonido sintetizados en tiempo de carga (sin archivos de audio).

Si la PC no tiene dispositivo de audio, el juego sigue funcionando en silencio.
"""
import math
import os
import random
from array import array

import pygame

RATE = 22050
VOCES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "voces")


def _tone(freqs, dur, vol=0.4, wave="square", decay=4.0, noise=0.0, slide=0.0):
    n = int(RATE * dur)
    buf = array("h")
    for i in range(n):
        t = i / RATE
        env = math.exp(-decay * t) * min(1.0, i / 200)
        v = 0.0
        for f in freqs:
            f = f + slide * t
            ph = (t * f) % 1.0
            if wave == "square":
                v += 1.0 if ph < 0.5 else -1.0
            elif wave == "tri":
                v += 4 * abs(ph - 0.5) - 1
            else:
                v += math.sin(2 * math.pi * ph)
        v /= max(1, len(freqs))
        if noise:
            v = v * (1 - noise) + random.uniform(-1, 1) * noise
        buf.append(int(max(-1, min(1, v * env * vol)) * 32767))
    return buf


def _concat(*parts):
    out = array("h")
    for p in parts:
        out.extend(p)
    return out


_RISA = _concat(*[_concat(_tone([f, f * 2.02], 0.13, 0.42, "square", 9, noise=0.3, slide=-260), _tone([1], 0.06, 0.0))
                  for f in (330, 300, 285, 260, 240, 215)])


_CARCAJADA = _concat(
    _tone([140, 141.5], 0.16, 0.4, "square", 6, noise=0.35, slide=-60), _tone([1], 0.08, 0.0),
    *[_concat(_tone([f, f * 1.5], d, 0.48, "square", 7, noise=0.32, slide=-180), _tone([1], 0.045, 0.0))
      for f, d in ((190, 0.15), (182, 0.14), (176, 0.13), (170, 0.12), (165, 0.12), (158, 0.11), (152, 0.11), (146, 0.11))],
    _tone([168, 252], 0.7, 0.5, "square", 1.6, noise=0.3, slide=-95))


def _transforma():
    """Al encenderse el aura: un golpe grave, la energía que sube como un vendaval y un destello brillante."""
    rnd = random.Random(9)
    n = int(RATE * 1.25)
    buf = array("h")
    viento = 0.0
    for i in range(n):
        t = i / RATE
        golpe = math.exp(-9 * t) * math.sin(2 * math.pi * (70 - 30 * t) * t) * 0.9
        sube = min(1.0, t / 0.7) * math.exp(-3.5 * max(0.0, t - 0.75))
        viento = viento * 0.7 + rnd.uniform(-1, 1) * 0.3
        f = 180 + 900 * min(1.0, t / 0.75) ** 2                    # el tono trepa como una carga de energía
        v = golpe + (viento * 1.4 + math.sin(2 * math.pi * f * t) * 0.35) * sube
        if t > 0.72:                                              # ¡FIUUNG!: destello brillante al final
            k = math.exp(-5 * (t - 0.72))
            v += sum(math.sin(2 * math.pi * fr * t) for fr in (988, 1319, 1976)) / 3 * 0.55 * k
        buf.append(int(max(-1, min(1, v * 0.6)) * 32767))
    return buf


class Audio:
    def __init__(self):
        self.ok = False
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(RATE, -16, 1, 512)
            self.ok = True
            pygame.mixer.set_num_channels(24)
        except Exception:
            return
        defs = {
            "shoot": _tone([900], 0.09, 0.25, "tri", 25, noise=0.5, slide=-4000),
            "hit": _tone([220, 330], 0.12, 0.35, "square", 18),
            "cure": _concat(_tone([660], 0.06, 0.3, "sine", 10), _tone([990], 0.1, 0.3, "sine", 10)),
            "pickup": _concat(_tone([880], 0.05, 0.3, "square", 8), _tone([1320], 0.08, 0.3, "square", 8)),
            "source": _concat(*[_tone([f], 0.09, 0.3, "tri", 5) for f in (523, 659, 784, 1046)]),
            "bark": _concat(_tone([520], 0.07, 0.5, "square", 20, noise=0.3, slide=-1500),
                            _tone([480], 0.09, 0.5, "square", 20, noise=0.3, slide=-1500)),
            "monster": _tone([90, 95], 0.6, 0.5, "square", 3, noise=0.2, slide=-40),
            "gong": _tone([110, 166, 220], 1.6, 0.5, "sine", 1.6),
            "tiger": _tone([70, 74, 140], 1.2, 0.6, "square", 1.8, noise=0.35, slide=-20),
            "hurt": _tone([160], 0.12, 0.35, "square", 15, slide=-300),
            "wave": _tone([300, 450], 0.5, 0.4, "sine", 4, slide=600),
            "honk": _concat(_tone([392, 494], 0.18, 0.35, "square", 2), _tone([392, 494], 0.25, 0.35, "square", 2)),
            "seed": _concat(_tone([1568], 0.05, 0.2, "sine", 10), _tone([1175], 0.07, 0.2, "sine", 10)),
            "win": _concat(*[_tone([f], 0.14, 0.35, "square", 3) for f in (523, 659, 784, 1046, 784, 1046)]),
            "lose": _concat(*[_tone([f], 0.22, 0.35, "square", 2) for f in (392, 349, 311, 262)]),
            "blip": _tone([1200], 0.03, 0.15, "square", 30),
            "sello": _concat(_tone([95, 70], 0.1, 0.6, "square", 22, noise=0.7, slide=-180),
                             _tone([1046, 1568], 0.3, 0.25, "sine", 6)),
            "rebobinar": _tone([320, 480], 1.3, 0.22, "tri", 0.9, noise=0.3, slide=1100),
            "iris": _tone([660], 0.5, 0.25, "sine", 3, slide=-700),
            "mordida": _concat(_tone([320], 0.04, 0.4, "square", 30, noise=0.5),
                               _tone([170], 0.06, 0.45, "square", 25, noise=0.5)),
            "esquive": _tone([500, 750], 0.14, 0.22, "tri", 9, noise=0.4, slide=900),
            "alarma": _concat(*[_tone([1500, 1900], 0.05, 0.3, "square", 6) if i % 2 == 0 else _tone([1], 0.04, 0.0)
                                 for i in range(16)]),
            "obturador": _concat(_tone([3000], 0.02, 0.35, "square", 60, noise=0.9), _tone([1], 0.04, 0.0),
                                 _tone([2200], 0.03, 0.3, "square", 50, noise=0.9)),
            "raja": _concat(_tone([2400, 3100], 0.03, 0.3, "square", 60, noise=0.8), _tone([1], 0.03, 0.0),
                            _tone([1900], 0.04, 0.25, "square", 50, noise=0.8)),
            "vidrio": _concat(*[_tone([f, f * 1.5], 0.07, 0.28, "sine", 18, noise=0.55)
                                for f in (2600, 3300, 2200, 3900, 2900, 1800)]),
            "estocada": _concat(_tone([700], 0.12, 0.35, "tri", 14, noise=0.6, slide=3000),
                                _tone([140, 210], 0.25, 0.5, "square", 9, noise=0.3, slide=-200)),
            "derrumbe": _tone([55, 62], 1.1, 0.55, "square", 2.4, noise=0.7, slide=-15),
            "miedo": _concat(_tone([46, 49], 0.22, 0.75, "square", 10, noise=0.65, slide=-40),   # golpe seco
                             _tone([1], 0.06, 0.0),
                             _tone([220, 311, 466], 1.6, 0.28, "tri", 1.6, slide=-35)),       # acorde disonante que cae
            "risa": _RISA,
            "carcajada": _CARCAJADA,
            "risa_rev": _RISA[::-1],
            "aura_sube": _transforma(),
            "toc": _concat(_tone([150], 0.06, 0.55, "square", 40, noise=0.6), _tone([1], 0.08, 0.0),
                           _tone([150], 0.06, 0.55, "square", 40, noise=0.6)),
        }
        self.master = 1.0
        for k, buf in defs.items():
            self.sounds[k] = self._sonido(buf)
            if not self.ok:
                return
        if os.path.isdir(VOCES):
            for f in os.listdir(VOCES):
                try:
                    self.sounds["voz_" + os.path.splitext(f)[0]] = pygame.mixer.Sound(os.path.join(VOCES, f))
                except Exception:
                    pass

    def _sonido(self, buf):
        freq, _size, channels = pygame.mixer.get_init()
        if freq != RATE:   # re-muestreo simple si el mezclador usa otra frecuencia
            ratio = RATE / freq
            buf = array("h", (buf[min(len(buf) - 1, int(i * ratio))] for i in range(int(len(buf) / ratio))))
        if channels > 1:
            stereo = array("h")
            for v in buf:
                stereo.extend([v] * channels)
            buf = stereo
        try:
            s = pygame.mixer.Sound(buffer=buf.tobytes())
            s.set_volume(self.master)
            return s
        except Exception:
            self.ok = False

    def set_master(self, m):
        self.master = m
        for s in self.sounds.values():
            if s:
                s.set_volume(m)

    def voz(self, tono):
        """Pitido corto de voz al escribir cada letra, con el tono de quien habla."""
        if not self.ok:
            return
        k = f"voz{round(tono * random.choice((0.94, 1.0, 1.0, 1.06)))}"
        if k not in self.sounds:
            f = int(k[3:])
            s = self._sonido(_tone([f, f * 2.01], 0.055, 0.2, "square", 26))
            if not s:
                return
            self.sounds[k] = s
        self.play(k)

    def play(self, name, vol=1.0, pan=0.0):
        """vol 0..1 y pan -1 (izquierda) .. 1 (derecha)."""
        if self.ok and name in self.sounds:
            try:
                canal = self.sounds[name].play()
                if canal and (vol < 1 or pan):
                    canal.set_volume(vol * min(1.0, 1 - pan), vol * min(1.0, 1 + pan))
            except Exception:
                pass
