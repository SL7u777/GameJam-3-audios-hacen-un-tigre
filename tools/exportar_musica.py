"""Exporta canciones a WAV (como suenan en el juego) y a MIDI (para abrirlas en FL Studio u otro programa).

Uso:  python tools/exportar_musica.py [carpeta_salida] [ids, p. ej. p1 p2 4a]
Sin ids exporta las PROPUESTAS. En el MIDI cada canal va en su pista: melodía, armonía, bajo y batería (canal 10).
"""
import os
import struct
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game import chip  # noqa: E402
from game.canciones import CANCIONES, PROPUESTAS  # noqa: E402

PPQ, PASO = 480, 120                       # 4 semicorcheas por negra
BATERIA_GM = {"k": 36, "s": 38, "h": 42, "r": 37, "o": 46}
PISTAS = (("Melodía", 0, 80, 100), ("Armonía", 1, 81, 70), ("Bajo", 2, 38, 105))   # nombre, canal, programa GM, fuerza


def _vlq(n):
    out = [n & 0x7F]
    n >>= 7
    while n:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    return bytes(reversed(out))


def _pista(eventos, nombre):
    """eventos: (tick, bytes). Devuelve el bloque MTrk."""
    datos = b"\x00\xff\x03" + _vlq(len(nombre.encode())) + nombre.encode()
    t = 0
    for tick, ev in sorted(eventos, key=lambda e: (e[0], e[1][0] & 0xF0 != 0x80)):
        datos += _vlq(tick - t) + ev
        t = tick
    datos += b"\x00\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(datos)) + datos


def _fuerza(c, paso, base):
    """La «dinámica» por compás también se nota en el MIDI (fuerza de cada nota)."""
    din = c.get("dinamica")
    return max(1, min(127, int(base * (din[(paso // 16) % len(din)] if din else 1.0))))


def midi(c, vueltas=2):
    mel, pasos = chip.melodia(c["melodia"])
    chords = chip.acordes(c["acordes"])
    mel = [(m + c.get("mel_transp", 0), p, d) for m, p, d in mel]
    voces = [mel, chip.armonia(c.get("armonia", "stab"), chords, mel, c.get("arm_base", 60)),
             chip.bajo(c.get("bajo", "bounce"), chords, c.get("bajo_base", 36))]
    tempo = int(60_000_000 / c["bpm"])
    pistas = [_pista([(0, b"\xff\x51\x03" + tempo.to_bytes(3, "big")),
                      (0, b"\xff\x58\x04\x04\x02\x18\x08")], c["titulo"])]
    for (nombre, canal, programa, fuerza), eventos in zip(PISTAS, voces):
        evs = [(0, bytes([0xC0 | canal, programa]))]
        for v in range(vueltas):
            for nota, paso, d in eventos:
                t0 = (paso + v * pasos) * PASO
                evs.append((t0, bytes([0x90 | canal, nota, _fuerza(c, paso, fuerza)])))
                evs.append((t0 + int(d * PASO * 0.92), bytes([0x80 | canal, nota, 0])))
        pistas.append(_pista(evs, nombre))
    evs = []
    for v in range(vueltas):
        for b in range(pasos // 16):
            estilo = chip._por_compas(c.get("bateria", "pop"), b)
            patron = "" if estilo == "-" else chip.BATERIAS[estilo]
            for k, ch in enumerate(patron):
                if ch in BATERIA_GM:
                    t0 = (v * pasos + b * 16 + k) * PASO
                    golpe = BATERIA_GM[ch]
                    base = 110 if ch == "k" else 95 if ch == "s" else 60
                    evs.append((t0, bytes([0x99, golpe, _fuerza(c, b * 16 + k, base)])))
                    evs.append((t0 + PASO // 2, bytes([0x89, golpe, 0])))
    pistas.append(_pista(evs, "Batería"))
    return b"MThd" + struct.pack(">IHHH", 6, 1, len(pistas), PPQ) + b"".join(pistas)


def wav(ruta, c, vueltas=2):
    audio = chip.render(c, vueltas=vueltas)
    k = int(0.03 * chip.RATE)
    audio[-k:] *= np.linspace(1, 0, k)
    with wave.open(ruta, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(chip.RATE)
        w.writeframes((audio * 32767).astype(np.int16).tobytes())


def nombre_archivo(cid, c):
    t = c["titulo"].lower()
    for a, b in (("ñ", "n"), ("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), (" ", "_")):
        t = t.replace(a, b)
    return f"{cid}_{t}"


def main():
    salida = sys.argv[1] if len(sys.argv) > 1 else "propuestas_musica"
    ids = sys.argv[2:] or list(PROPUESTAS)
    todas = {**CANCIONES, **PROPUESTAS}
    os.makedirs(salida, exist_ok=True)
    lineas = ["Propuestas de música (melodías originales, inspiradas en referencias del equipo).",
              "Cada una viene en WAV (como suena en el juego) y en MIDI (para FL Studio: arrastra el .mid",
              "a la ventana; cada pista trae un instrumento sugerido que puedes cambiar).", ""]
    for cid in ids:
        c = todas[cid]
        base = os.path.join(salida, nombre_archivo(cid, c))
        wav(base + ".wav", c)
        with open(base + ".mid", "wb") as f:
            f.write(midi(c))
        lineas += [f"{cid}  {c['titulo']}  ({c.get('momento', '')}, {c['bpm']} BPM)",
                   f"    Inspirada en: {c.get('inspirada', '-')}", ""]
        print("ok", os.path.basename(base))
    with open(os.path.join(salida, "LEEME.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lineas))


if __name__ == "__main__":
    main()
