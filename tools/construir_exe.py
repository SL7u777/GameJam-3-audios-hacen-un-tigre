"""Arma el .exe (un solo archivo) con PyInstaller en ../ejecutable.

Uso:  python tools/construir_exe.py
Antes abre el juego una vez (o corre los tests) para que cache/ tenga el suelo de la versión actual:
el .exe lo trae incluido y arranca sin tener que pintarlo.
"""
import glob
import os
import shutil
import subprocess
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUENTES_SUELO = ("textures.py", "cerro.py", "world.py", "ciudad.py", "canchas.py", "settings.py")


def main():
    subprocess.run([sys.executable, os.path.join(RAIZ, "tools", "generar_icono.py")], check=True)
    cache = os.path.join(RAIZ, "build", "cache_exe")
    shutil.rmtree(cache, ignore_errors=True)
    os.makedirs(cache)
    for ruta in sorted(glob.glob(os.path.join(RAIZ, "cache", "suelo_*.png")), key=os.path.getmtime)[-2:]:
        shutil.copy(ruta, cache)                      # campaña y SUSTI
    datos = [(os.path.join(RAIZ, "assets"), "assets"), (cache, "cache")]
    datos += [(os.path.join(RAIZ, "game", f), "game") for f in FUENTES_SUELO]   # la huella del suelo los lee
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
           "--name", "Tres audios hacen un tigre", "--icon", os.path.join(RAIZ, "build", "icono.ico"),
           "--distpath", os.path.join(os.path.dirname(RAIZ), "ejecutable"),
           "--workpath", os.path.join(RAIZ, "build", "pyi"), "--specpath", os.path.join(RAIZ, "build"),
           "--exclude-module", "pytest", "--exclude-module", "tkinter"]
    for origen, destino in datos:
        cmd += ["--add-data", f"{origen}{os.pathsep}{destino}"]
    subprocess.run(cmd + [os.path.join(RAIZ, "main.py")], check=True)
    print("ok")


if __name__ == "__main__":
    main()
