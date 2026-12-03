"""Exporta las canciones candidatas a WAV para escucharlas y escoger.

Uso:  python tools/generar_canciones.py [carpeta_salida] [momentos, p. ej. 678]
"""
import os
import sys
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game import chip  # noqa: E402
from game.canciones import CANCIONES, MOMENTOS  # noqa: E402


def guardar(ruta, audio):
    k = int(0.03 * chip.RATE)
    audio = audio.copy()
    audio[-k:] *= np.linspace(1, 0, k)
    with wave.open(ruta, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(chip.RATE)
        w.writeframes((audio * 32767).astype(np.int16).tobytes())
    print("ok", os.path.basename(ruta), f"{len(audio) / chip.RATE:.0f}s")


def nombre(cid, c, extra=""):
    t = c["titulo"].lower().replace(" ", "_").replace("ñ", "n").replace("á", "a").replace("é", "e") \
        .replace("í", "i").replace("ó", "o").replace("ú", "u")
    return f"{cid}_{t}{extra}.wav"


if __name__ == "__main__":
    salida = sys.argv[1] if len(sys.argv) > 1 else "canciones"
    momentos = sys.argv[2] if len(sys.argv) > 2 else "".join(MOMENTOS)
    os.makedirs(salida, exist_ok=True)
    for cid, c in CANCIONES.items():
        if cid[0] not in momentos:
            continue
        vueltas = 4 if cid[0] == "5" else 2
        guardar(os.path.join(salida, nombre(cid, c)), chip.render(c, vueltas=vueltas))
        if cid[0] in "34":
            apuro = np.concatenate([chip.jingle_apuro(c), chip.render(c, tempo=1.3, transp=1, vueltas=2)])
            guardar(os.path.join(salida, nombre(cid, c, "_APURO")), apuro)
    with open(os.path.join(salida, "LEEME.txt"), "w", encoding="utf-8") as f:
        f.write("Candidatas de música retro (melodías propias). Escoge una por momento:\n\n")
        for k, v in MOMENTOS.items():
            if k not in momentos:
                continue
            f.write(f"{k}. {v}: " + ", ".join(f"{cid} {c['titulo']}" for cid, c in CANCIONES.items()
                                              if cid[0] == k) + "\n")
        if "3" in momentos or "4" in momentos:
            f.write("\nLos archivos *_APURO son la versión «se acaba el tiempo» (2:30 pm): aviso + más rápida.\n")
