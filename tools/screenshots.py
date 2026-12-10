"""Genera las capturas del README sin abrir ventana.

Uso:  python tools/screenshots.py  [carpeta_salida]      (por defecto docs/capturas)
"""
import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from main import App  # noqa: E402
from game import settings as S  # noqa: E402
from game.elegir import ElegirScene  # noqa: E402
from game.entities import Monster  # noqa: E402
from game.extras import ExtrasScene  # noqa: E402
from game.menu import TitleScene  # noqa: E402
from game.play import PlayScene  # noqa: E402
from game.scenes import EndScene, IntroScene  # noqa: E402
from game.susti import SustiScene  # noqa: E402
from game.tutorial import TutorialScene  # noqa: E402


def avanzar(sc, n, dt=1 / 30):
    for _ in range(n):
        sc.update(dt)


def foto(app, sc, nombre, out):
    sc.draw(app.screen)
    pygame.image.save(app.screen, os.path.join(out, nombre))
    print("ok", nombre)


def escena(app, sc):
    app.change(sc)
    if hasattr(sc, "move_vector"):
        sc.move_vector = lambda: (0, 0)
    return sc


def con_monstruos(play, n=3):
    p = play.player
    for i in range(n):
        play.monsters.append(Monster(p.x - 110 + i * 110, p.y - 170, 3))
    avanzar(play, 20)


def main(out):
    os.makedirs(out, exist_ok=True)
    app = App(headless=True)
    t = escena(app, TitleScene(app))
    avanzar(t, 100)
    foto(app, t, "01_titulo.png", out)
    intro = escena(app, IntroScene(app))
    avanzar(intro, 90)
    foto(app, intro, "02_historieta.png", out)
    tut = escena(app, TutorialScene(app, desde_menu=True))
    avanzar(tut, 60)
    foto(app, tut, "03_tutorial.png", out)

    play = escena(app, PlayScene(app, seed=4))
    avanzar(play, 40)
    con_monstruos(play)
    foto(app, play, "04_campus.png", out)
    play.big_map = True
    foto(app, play, "05_mapa.png", out)
    play.big_map = False
    play.player.x, play.player.y = play.world.nearest_free(900, 900, 30)
    play.fp, play.yaw = True, 1.6
    avanzar(play, 4)
    foto(app, play, "06_primera_persona.png", out)
    play.fp = False
    for i, cuarto in enumerate(("aula", "comedor", "rectorado")):
        p = escena(app, PlayScene(app, seed=4))
        p.entrar(cuarto)
        avanzar(p, 40)
        foto(app, p, f"0{7 + i}_{cuarto}.png", out)

    coop = escena(app, PlayScene(app, seed=4, coop=True))
    avanzar(coop, 40)
    foto(app, coop, "10_cooperativo.png", out)

    sus = escena(app, SustiScene(app, "meta", seed=3))
    sus.listos, sus.guia = S.SUSTI_LISTOS + 1, 0.0
    avanzar(sus, 30)
    p = sus.player
    for i in range(8):
        a = i * math.tau / 8
        sus.monsters.append(Monster(p.x + math.cos(a) * 170, p.y + math.sin(a) * 120, 3,
                                    tipo="voz" if i % 2 else "audio"))
    avanzar(sus, 15)
    sus.luz = 0.75                                      # empieza a amanecer: se ve mejor en la captura
    foto(app, sus, "11_susti.png", out)
    elegir = escena(app, ElegirScene(app, "meta", 1))
    avanzar(elegir, 60)
    foto(app, elegir, "12_elegir.png", out)

    gal = escena(app, ExtrasScene(app, "galeria"))
    avanzar(gal, 30)
    foto(app, gal, "13_galeria.png", out)

    st = {"curados": 12, "monstruos": 9, "planchas": 40, "clase": False, "verdadero": False}
    for nombre, args, n in (("14_victoria.png", (True, "rector"), 150), ("15_derrota.png", (False, "cierre"), 120),
                            ("16_derrota_hora.png", (False, "hora"), 170)):
        fin = escena(app, EndScene(app, *args, dict(st, fuentes=["ENFEN", "SENAMHI"]), 200.0))
        avanzar(fin, n)
        foto(app, fin, nombre, out)


if __name__ == "__main__":
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(raiz, "docs", "capturas"))
