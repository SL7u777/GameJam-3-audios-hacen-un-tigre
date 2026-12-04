"""Genera capturas de todas las escenas sin abrir ventana (para el README y pruebas).

Uso:  python tools/screenshots.py  [carpeta_salida]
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
from game.entities import Monster  # noqa: E402
from game.play import PlayScene  # noqa: E402
from game.scenes import EndScene, IntroScene, TutorialScene  # noqa: E402
from game.world import POI  # noqa: E402


def snap(app, name, out):
    app.scene.draw(app.screen)
    pygame.image.save(app.screen, os.path.join(out, name))
    print("ok", name)


def run_frames(app, n, dt=1 / 60):
    for _ in range(n):
        app.scene.update(dt)


def main(out):
    os.makedirs(out, exist_ok=True)
    app = App(headless=True)
    run_frames(app, 90)
    snap(app, "01_titulo.png", out)
    app.change(IntroScene(app))
    for page in range(5):
        app.scene.page = page
        app.scene.chars = 999
        app.scene.t = 5
        snap(app, f"02_intro_{page + 1}.png", out)
    app.change(TutorialScene(app))
    snap(app, "03_tutorial.png", out)

    aula = PlayScene(app, seed=1, en_aula=True)
    app.change(aula)
    aula.move_vector = lambda: (0, 0)
    run_frames(app, 60)
    snap(app, "11_aula.png", out)

    play = PlayScene(app, seed=1)
    play.eventos.pendientes.clear()
    app.change(play)
    play.move_vector = lambda: (0, 0)
    run_frames(app, 60)
    snap(app, "04_inicio_ciencias.png", out)

    # caminar un poco hacia el sur y simular el paso del tiempo
    play.move_vector = lambda: (1, 0)
    run_frames(app, 70)
    play.move_vector = lambda: (0, 1)
    run_frames(app, 200)
    snap(app, "05_camino_estadio.png", out)

    p = play.player
    p.x, p.y = POI["willy"][0] - 40, POI["willy"][1] + 60
    play.monsters.append(Monster(p.x + 60, p.y - 220, 4))
    play.monsters[-1].say("¡MAGO!", "monstruo", 3)
    play.manchas.following = True
    for s in play.students[:4]:
        s.x, s.y = p.x - 160 + play.students.index(s) * 40, p.y - 120
        s.believe()
    play.move_vector = lambda: (0, 0)
    run_frames(app, 30)
    play.shoot()
    run_frames(app, 6)
    snap(app, "06_willy_monstruo.png", out)

    p.x, p.y = 1250, 3560
    p.x, p.y = 950, 3120
    p.sources = {"ENFEN", "SENAMHI", "INDECI"}
    play.time = 150
    run_frames(app, 40)
    snap(app, "07_rectorado_tigre.png", out)

    play.big_map = True
    snap(app, "08_mapa.png", out)
    play.big_map = False

    play.monsters.clear()
    for clave, nombre in (("comedor", "12_comedor.png"), ("rectorado", "13_despacho_rector.png")):
        play.entrar(clave)
        a = play.avisos
        a.cola, a.personales, a.ambiente = [], [], []
        run_frames(app, 40)
        snap(app, nombre, out)
        play.salir()

    play.alternar_fp()
    p.x, p.y = 760, 1150
    play.yaw = math.pi * 0.9
    play.avisos.cola, play.avisos.personales = [], []
    run_frames(app, 20)
    snap(app, "14_primera_persona.png", out)
    for nombre, mirar in (("15_mirar_arriba.png", S.MIRAR_ARRIBA), ("16_mirar_abajo.png", -S.MIRAR_ABAJO)):
        play.mirar = mirar
        run_frames(app, 2)
        snap(app, nombre, out)
    play.mirar = 0
    p.x, p.y = 590, 2100
    play.yaw = 0.5
    cerca = [st for st in play.students if math.hypot(st.x - 640, st.y - 2010) < 110]
    play.students = [st for st in play.students if st not in cerca]
    run_frames(app, 2)
    play.world.t = 1.0
    snap(app, "21_fotocopiadora.png", out)
    play.students += cerca
    play.alternar_fp()

    app.change(EndScene(app, True, "rector", play.stats, 175))
    app.scene.t = 2
    snap(app, "09_victoria.png", out)
    derrotas = (("10_derrota.png", "cierre", dict(fuentes=["SENAMHI"], llegaron=3, hora="2:12 pm")),
                ("17_derrota_desmayo.png", "desmayo", dict(fuentes=["ENFEN", "SENAMHI"], llegaron=1, hora="1:47 pm")),
                ("18_derrota_hora.png", "hora", dict(fuentes=["ENFEN", "SENAMHI"], llegaron=2, hora="3:00 pm")))
    for nombre, razon, extra in derrotas:
        app.change(EndScene(app, False, razon, dict(play.stats, ayudo=False, **extra), 140))
        app.scene.t = 4
        snap(app, nombre, out)
    for nombre, tecla, hasta in (("19_rebobinar.png", pygame.K_r, 0.45), ("20_iris_menu.png", pygame.K_RETURN, 0.62)):
        app.change(EndScene(app, False, "desmayo", dict(play.stats, ayudo=False, **derrotas[1][2]), 140))
        sc = app.scene
        sc.t = 4
        sc.handle_event(pygame.event.Event(pygame.KEYDOWN, key=tecla, unicode=""))
        while sc.salida["t"] < hasta:
            sc.update(1 / 60)
        snap(app, nombre, out)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/capturas")
