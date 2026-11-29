"""Pruebas automáticas del juego (corren sin ventana).

    python -m pytest -q        o        python tests/test_core.py
"""
import math
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pygame  # noqa: E402

from game import settings as S  # noqa: E402
from game.engine3d import Camera  # noqa: E402
from game.entities import BELIEVER, CURED, Monster, Student  # noqa: E402
from game.play import PlayScene  # noqa: E402
from game.world import GOAL, POI, ROUTE, START, World, route_length  # noqa: E402

_APP = None


def app():
    global _APP
    if _APP is None:
        from main import App
        _APP = App(headless=True)
    return _APP


def test_camera_roundtrip():
    cam = Camera(S.WIDTH, S.HEIGHT)
    cam.look_at(800, 1500)
    for x, y in ((800, 1500), (500, 1300), (1100, 1700)):
        sx, sy, _ = cam.project(x, y, 0)
        gx, gy = cam.unproject_ground(sx, sy)
        assert abs(gx - x) < 0.5 and abs(gy - y) < 0.5


def test_clip_behind_camera():
    cam = Camera(S.WIDTH, S.HEIGHT)
    cam.look_at(800, 1500)
    pts = cam.poly([(700, 1000, 0), (900, 1000, 0), (900, 4000, 0), (700, 4000, 0)])
    assert len(pts) >= 3          # se recorta, no desaparece ni explota


def test_world_route_and_collisions():
    w = World(app().fonts)
    assert route_length() > 3000
    assert not w.blocked(*START, S.PLAYER_RADIUS)
    assert not w.blocked(*GOAL, S.PLAYER_RADIUS)
    for x, y in ROUTE:
        assert not w.blocked(x, y, 10), (x, y)
    for key in ("cientifico", "SENAMHI", "INDECI", "willy", "manchas"):
        assert not w.blocked(*POI[key], 8), key


def test_buildings_do_not_block_roads():
    from game.world import ROADS
    w = World(app().fonts)
    for b in w.solids:
        if b.style in ("pilar",):
            continue
        for r in ROADS:
            overlap = not (b.x1 <= r[0] or b.x0 >= r[2] or b.y1 <= r[1] or b.y0 >= r[3])
            assert not overlap, (b.name, r)


def _empty_play():
    play = PlayScene(app(), seed=3)
    play.students.clear()
    play.rumor.seed_t = 1e9
    return play


def test_three_believers_make_a_monster():
    play = _empty_play()
    for i in range(3):
        s = Student(760 + i * 10, 1600, i, play.rnd)
        s.believe()
        play.students.append(s)
    for _ in range(120):
        play.update(1 / 60)
    assert len(play.monsters) == 1 and play.monsters[0].members == 3


def test_two_believers_are_not_a_tiger():
    play = _empty_play()
    for i in range(2):
        s = Student(760 + i * 10, 1600, i, play.rnd)
        s.believe()
        play.students.append(s)
    for _ in range(180):
        play.update(1 / 60)
    assert not play.monsters


def test_plancha_cures_believer():
    play = _empty_play()
    s = Student(play.player.x + 120, play.player.y, 0, play.rnd)
    s.believe()
    play.students.append(s)
    play.shoot()
    for _ in range(30):
        play.update(1 / 60)
    assert s.state == CURED


def test_monster_reaching_rector_fills_meter():
    play = _empty_play()
    m = Monster(GOAL[0] - 10, GOAL[1], 3)
    m.route_i = len(ROUTE) - 1
    play.monsters.append(m)
    play.player.x, play.player.y = POI["cientifico"]
    for _ in range(60):
        play.update(1 / 60)
    assert play.meter == 1


def test_defeated_monster_at_door_does_not_count():
    play = _empty_play()
    m = Monster(ROUTE[-1][0], ROUTE[-1][1] - 19, 3)
    m.route_i = len(ROUTE) - 1
    play.monsters.append(m)
    play.player.x, play.player.y = POI["cientifico"]
    m.hit(999)
    play.update(1 / 60)
    assert play.meter == 0 and play.stats["monstruos"] == 1


def test_losing_cancels_interview():
    from game import content as C
    play = _empty_play()
    play.meter = S.RECTOR_METER_MAX - 1
    m = Monster(*ROUTE[-1], 3)
    m.route_i = len(ROUTE) - 1
    play.monsters.append(m)
    play.player.x, play.player.y = POI["cientifico"]
    play.eventos.pendientes = [(0.0, C.ENTREVISTAS[0])]
    play.update(1 / 60)
    assert play.ending and play.eventos.entrevista is None


def test_win_with_three_sources():
    play = _empty_play()
    play.player.sources = {"ENFEN", "SENAMHI", "INDECI"}
    play.player.x, play.player.y = GOAL
    play.update(1 / 60)
    assert play.ending and play.ending["win"]


def test_lose_when_time_runs_out():
    play = _empty_play()
    play.time = S.PLAY_SECONDS
    play.update(1 / 60)
    assert play.ending and not play.ending["win"] and play.ending["reason"] == "hora"


def _bot_game(seed, smart=True, max_t=S.PLAY_SECONDS + 40):
    """Juega una partida con un bot sencillo; devuelve la escena al terminar."""
    play = PlayScene(app(), seed=seed)
    # ruta que haría un jugador que ya conoce el mapa
    path = [(440, 560), (440, 860), (440, 1200), (760, 1200), (760, 2050), (930, 2050),
            (1300, 2050), (1300, 2470), (1210, 2470), (1120, 2470), (1210, 2470), (1210, 2850), (760, 2850), (760, 3000),
            (950, 3200), (950, 3530), (1300, 3500)]
    idx = [0]
    needs = {5: "ENFEN", 9: "INDECI"}    # esperar la fuente antes de seguir

    def move():
        if not smart:
            return (0, 0)
        p = play.player
        i = min(idx[0], len(path) - 1)
        waiting = i in needs and needs[i] not in p.sources and \
            math.hypot(path[i][0] - p.x, path[i][1] - p.y) < 14
        if play.monsters and (waiting or i < 5):
            m = min(play.monsters, key=lambda m: math.hypot(m.x - p.x, m.y - p.y))
            if math.hypot(m.x - p.x, m.y - p.y) < 700:
                tx, ty = m.x, m.y - 150    # acercarse sin chocar
                return ((tx - p.x > 8) - (tx - p.x < -8), (ty - p.y > 8) - (ty - p.y < -8))
        tx, ty = path[i]
        if math.hypot(tx - p.x, ty - p.y) < 12 and i < len(path) - 1:
            if not (i in needs and needs[i] not in p.sources):
                idx[0] += 1
        return ((tx - p.x > 4) - (tx - p.x < -4), (ty - p.y > 4) - (ty - p.y < -4))

    play.move_vector = move
    t, shot = 0.0, 0.0
    while not play.ending and t < max_t:
        if smart and play.eventos.entrevista:
            play.eventos.responder(play.eventos.entrevista["ok"])
        play.update(1 / 30)
        t += 1 / 30
        shot += 1 / 30
        if smart:
            p = play.player
            if (math.dist(POI["cientifico"], (p.x, p.y)) < S.INTERACT_RANGE and "ENFEN" not in p.sources
                    and play.unlocked("ENFEN")):
                play.do_interact()
            targets = [s for s in play.students if s.state == BELIEVER] + play.monsters
            if shot > 0.35 and any(math.hypot(e.x - p.x, e.y - p.y) < S.AUTOAIM_RANGE for e in targets):
                shot = 0
                play.shoot()
            if p.wave_charges and any(math.hypot(m.x - p.x, m.y - p.y) < 150 for m in play.monsters):
                play.wave()
    return play


def test_lunch_queue_forms_and_slows():
    play = _empty_play()
    play.time = S.PLAY_SECONDS * 31 / 180
    play.eventos.pendientes.clear()
    play.update(1 / 60)
    assert len(play.eventos.cola) == 11 and play.rumor.foco is not None
    play.player.x, play.player.y = 560, 2440
    play.update(1 / 60)
    assert play.player.lento < 1


def test_burra_brings_students_each_phase():
    play = _empty_play()
    play.eventos.pendientes.clear()
    play.time = S.PLAY_SECONDS / 3 + 0.1
    play.update(1 / 60)
    assert play.eventos.burra == 1
    for _ in range(60 * 40):
        play.update(1 / 60)
        if play.eventos.burra == 0:
            break
    assert play.eventos.burra == 0
    assert sum(s.state == BELIEVER for s in play.students) >= 1


def test_interview_right_answer_gives_truth():
    play = _empty_play()
    play.time = S.PLAY_SECONDS * 0.4
    play.update(1 / 60)
    e = play.eventos.entrevista
    assert e is not None
    t0 = play.time
    play.eventos.responder(e["ok"])
    for _ in range(200):
        play.update(1 / 60)
    assert play.player.wave_charges == 1 and play.eventos.entrevista is None
    assert play.time - t0 < 1.0


def test_avisos_en_cola_se_dibujan_y_se_vacian():
    play = _empty_play()
    for i in range(6):
        play.toast(f"aviso importante {i}", 4)
        play.toast(f"+{i} planchas", 2, nivel="personal")
        play.toast("Alguien reenvió el audio...", 2, nivel="ambiente")
    for _ in range(60 * 30):
        play.update(1 / 60)
        play.draw(app().screen)
    assert not play.avisos.cola and not play.avisos.personales and not play.avisos.ambiente


def test_idle_player_eventually_loses():
    play = _bot_game(seed=11, smart=False)
    assert play.ending and not play.ending["win"]


def test_bot_full_game_runs_to_an_end():
    play = _bot_game(seed=5)
    assert play.ending is not None
    play.draw(app().screen)


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK ", name)
    pygame.quit()
