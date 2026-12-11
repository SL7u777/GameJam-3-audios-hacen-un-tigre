"""Pruebas automáticas del juego (corren sin ventana).

    python -m pytest -q        o        python tests/test_core.py
"""
import math
import os
import random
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


def test_camera_primera_persona_gira():
    cam = Camera(S.WIDTH, S.HEIGHT)
    for yaw in (0.0, 1.0, math.pi, 4.2):
        cam.primera(800, 1500, yaw)
        fx, fy = math.sin(yaw), -math.cos(yaw)
        x, y = 800 + fx * 300 + fy * 40, 1500 + fy * 300 - fx * 40
        sx, sy, _ = cam.project(x, y, 0)
        gx, gy = cam.unproject_ground(sx, sy)
        assert abs(gx - x) < 0.5 and abs(gy - y) < 0.5
        assert cam.project(800 - fx * 300, 1500 - fy * 300, 0) is None       # lo de atrás no se ve
        assert cam.orden(800 + fx * 50, 1500 + fy * 50) > cam.orden(800 + fx * 500, 1500 + fy * 500)
    cam.look_at(800, 1500)
    assert not cam.fp and cam.zk == 1.0 and cam.orden(0, 7) == 7


def test_pintor_primera_persona_pared_larga():
    from game.engine3d import ordenar_pintor
    cam = Camera(S.WIDTH, S.HEIGHT)
    cam.primera(0, 0, 0.0)                                  # mirando al norte, pared larga a la izquierda
    pared = (-100, -600, -40, -100)
    items = [(-40, -100, pared, "edificio"), (-30, -400, "frente"), (-150, -400, "detras")]
    ordenar_pintor(items, cam)
    orden = [t[-1] for t in items]
    assert orden.index("detras") < orden.index("edificio") < orden.index("frente")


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
    play.eventos.forzar(C.ENTREVISTAS[0])
    play.update(1 / 60)
    assert play.ending and play.eventos.entrevista is None


def _ante_el_rector(play):
    """Desde la puerta del Rectorado (con el Tigre ya vencido): entra (escena de la puerta) y camina hasta el rector."""
    p = play.player
    play.final.estado = "fin"
    p.x, p.y = GOAL
    play.update(1 / 60)
    assert play.final.estado == "entrada" and play.final.quienes == [p]
    play.draw(app().screen)
    assert _hasta(play, lambda: play.dentro is not None, 6)
    assert play.dentro.nombre == "rectorado" and not play.ending and p.alfa == 255
    r = play.dentro.rector
    p.x, p.y = r.x, r.y + 70
    play.update(1 / 60)
    assert play.dentro.entrega and not play.dialogo                          # le entrega las fuentes, sin charla
    assert _hasta(play, lambda: play.ending, 5)


def test_win_with_three_sources():
    play = _empty_play()
    play.player.sources = {"ENFEN", "SENAMHI", "INDECI"}
    _ante_el_rector(play)
    assert play.ending and play.ending["win"]
    play.draw(app().screen)


def test_rectorado_closed_without_sources():
    play = _empty_play()
    play.player.sources = {"SENAMHI"}
    play.player.x, play.player.y = GOAL
    play.update(1 / 60)
    assert play.dentro is None and not play.ending


def test_lose_when_time_runs_out():
    play = _empty_play()
    play.time = S.PLAY_SECONDS
    play.update(1 / 60)
    assert play.ending and not play.ending["win"] and play.ending["reason"] == "hora"


def _charlar(play, k=0):
    """Pasa todo el diálogo abierto eligiendo la opción k."""
    while play.dialogo:
        d = play.dialogo
        while d.vivo:
            d.elegir(k) if d.eligiendo else d.avanzar()
        if play.dialogo is d:
            play.dialogo = None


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
        if play.dentro:
            tx, ty = play.objective()[1]
            return ((tx - p.x > 4) - (tx - p.x < -4), (ty - p.y > 4) - (ty - p.y < -4))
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
        _charlar(play)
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


def test_aula_inicial_es_tutorial():
    play = PlayScene(app(), seed=3, en_aula=True)
    aula, p = play.dentro, play.player
    assert aula.nombre == "aula" and aula.audio.state == BELIEVER
    assert play.objective()[1] == (aula.audio.x, aula.audio.y)
    for _ in range(120):
        play.update(1 / 60)
    assert play.time == 0 and not play.monsters
    play.draw(app().screen)
    p.x, p.y = aula.audio.x, aula.audio.y + 110          # detrás de una carpeta
    play.update(1 / 60)
    play.shoot()
    for _ in range(30):
        play.update(1 / 60)
    assert aula.audio.state != BELIEVER
    assert aula.fase == 1 and all(g.state == BELIEVER for g in aula.tres) and p.wave_charges == 1
    for _ in range(60 * 15):                              # los dejas juntarse
        play.update(1 / 60)
    assert aula.juntos and play.time == 0 and not play.monsters
    assert "[Q]" in play.objective()[0]
    g = aula.tres[0]
    p.x, p.y = g.x, g.y + 60
    play.wave()
    play.update(1 / 60)
    assert aula.curado and "Sal" in play.objective()[0]
    p.ammo = 3
    p.x, p.y = aula.puerta_x, aula.y1 + 10
    play.update(1 / 60)
    assert play.dentro is None and play.reloj and (p.x, p.y) == aula.salida
    assert p.ammo == S.PLAYER_START_AMMO and p.wave_charges == 0
    play.update(1 / 60)
    assert play.time > 0
    play.draw(app().screen)


def test_comedor_solo_en_almuerzo_y_cura():
    from game.eventos import ALMUERZO
    from game.interiores import PUERTAS
    play = _empty_play()
    p = play.player
    p.x, p.y = PUERTAS["comedor"][0]
    play.update(1 / 60)
    assert play.interact[1:] == ("puerta", "comedor")
    play.do_interact()
    assert play.dentro is None
    play.time = ALMUERZO[0] * S.PLAY_SECONDS
    play.update(1 / 60)
    assert play.eventos.almuerzo == 1
    p.x, p.y = PUERTAS["comedor"][0]
    play.update(1 / 60)
    play.do_interact()
    com = play.dentro
    assert com and com.nombre == "comedor"
    p.hp = 30
    p.x, p.y = com.quien_atiende().x, com.y0 + 110
    play.update(1 / 60)
    assert play.interact[1] == "almorzar"
    play.do_interact()
    assert p.hp == p.max_hp
    p.hp = 30
    play.do_interact()
    assert p.hp == 30
    play.draw(app().screen)


def test_creyentes_del_comedor_salen_al_campus():
    from game.eventos import ALMUERZO
    play = _empty_play()
    play.eventos.montoya_cd = 1e9
    com = play.cuartos["comedor"]
    com.gente[-2].cure()                                   # uno lo desmentiste adentro
    play.time = ALMUERZO[0] * S.PLAY_SECONDS
    play.update(1 / 60)
    antes = sum(1 for s in play.students if s.state == BELIEVER)
    play.time = ALMUERZO[1] * S.PLAY_SECONDS
    play.update(1 / 60)
    play.update(1 / 60)
    assert com.vaciado and play.eventos.almuerzo == 2
    assert sum(1 for s in play.students if s.state == BELIEVER) >= antes + 1
    assert all(g.img is not None for g in com.gente)


def test_dentro_no_hay_monstruos_ni_entrevistas():
    from game import content as C
    play = _empty_play()
    play.entrar("aula")
    p = play.player
    m = Monster(play.afuera[0] + 20, play.afuera[1], 3)
    play.monsters.append(m)
    play.time = S.PLAY_SECONDS * 0.4
    play.eventos.forzar(C.ENTREVISTAS[0])
    hp = p.hp
    for _ in range(120):
        play.update(1 / 60)
    assert p.hp == hp and play.eventos.entrevista is None
    assert play.pos_mapa() == play.afuera


def test_primera_persona():
    play = _empty_play()
    p = play.player
    p.x, p.y = 760, 1150
    play.alternar_fp()
    assert play.fp
    play.yaw = 0.0
    play.move_vector = lambda: (0, -1)
    y0 = p.y
    for _ in range(30):
        play.update(1 / 60)
    assert p.y < y0 - 40 and play.cam.fp and abs(p.facing[1] + 1) < 1e-6
    x0 = p.x
    play.move_vector = lambda: (1, 0)                     # A/D: de costado
    for _ in range(30):
        play.update(1 / 60)
    assert p.x > x0 + 40 and play.yaw == 0.0
    play.handle_event(pygame.event.Event(pygame.MOUSEMOTION, rel=(100, 0), pos=(0, 0), buttons=(0, 0, 0)))
    assert abs(play.yaw - 100 * S.MOUSE_SENS) < 1e-9
    play.update(1 / 60)
    play.draw(app().screen)
    atras = Student(p.x - p.facing[0] * 120, p.y - p.facing[1] * 120, 0, play.rnd)
    atras.believe()
    play.students.append(atras)
    assert play.objetivo_auto() is None               # sólo apunta a lo que está adelante
    play.move_vector = lambda: (0, 0)
    play.shoot()
    pl = play.planchas[-1]
    assert (pl.vx * p.facing[0] + pl.vy * p.facing[1]) / S.PLANCHA_SPEED > 0.99
    play.draw(app().screen)
    play.entrar("aula")
    play.update(1 / 60)
    assert not play.cam.fp
    play.draw(app().screen)
    play.salir()
    play.update(1 / 60)
    assert play.cam.fp and abs(play.yaw - math.pi) < 1e-6
    play.alternar_fp()
    play.update(1 / 60)
    assert not play.cam.fp


def test_lunch_queue_forms_and_slows():
    play = _empty_play()
    play.time = S.PLAY_SECONDS * 31 / 180
    play.eventos.montoya_cd = 1e9
    play.update(1 / 60)
    assert len(play.eventos.cola) == 11 and play.rumor.foco is not None
    play.player.x, play.player.y = 560, 2440
    play.update(1 / 60)
    assert play.player.lento < 1


def test_burra_brings_students_each_phase():
    play = _empty_play()
    play.eventos.montoya_cd = 1e9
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
    play.eventos.forzar()
    play.update(1 / 60)
    e = play.eventos.entrevista
    assert e is not None
    t0 = play.time
    play.eventos.responder(e["ok"])
    for _ in range(200):
        play.update(1 / 60)
    assert play.player.wave_charges == 1 and play.eventos.entrevista is None
    assert play.time - t0 < 1.0


def _entrevista(play, respuesta):
    from game import content as C
    play.time = S.PLAY_SECONDS * 0.4
    play.eventos.forzar(C.ENTREVISTAS[0])
    play.update(1 / 60)
    e = play.eventos.entrevista
    if respuesta == "mal":
        play.eventos.responder((e["ok"] + 1) % 3)
    for _ in range(60 * 16):
        play.update(1 / 60)
        if play.eventos.entrevista is None:
            break


def test_interview_wrong_answer_spawns_three_believers():
    play = _empty_play()
    _entrevista(play, "mal")
    creen = [s for s in play.students if s.state == BELIEVER]
    assert len(creen) == 3
    assert all(math.hypot(s.x - play.player.x, s.y - play.player.y) < 250 for s in creen)


def test_interview_silence_spawns_captura_monster():
    play = _empty_play()
    _entrevista(play, "callado")
    assert len(play.monsters) == 1 and play.monsters[0].tipo == "captura"


def test_tiger_is_solid_and_pushes():
    play = _empty_play()
    play.player.x, play.player.y = 760, 1500
    t = Monster(760, 1470, 6, tiger=True)
    play.monsters.append(t)
    play.update(1 / 60)
    p = play.player
    assert p.hp == S.PLAYER_MAX_HP - S.TIGRE_GOLPE
    assert math.hypot(t.x - p.x, t.y - p.y) >= t.radius + p.radius
    for _ in range(10):
        play.update(1 / 60)
    assert p.hp == S.PLAYER_MAX_HP - S.TIGRE_GOLPE      # espera entre golpes


def test_secret_event_gives_golden_heyfit_and_class_ending():
    from game.secreto import CENTRO
    play = _empty_play()
    p = play.player
    p.ammo = 20
    p.x, p.y = CENTRO[0], CENTRO[1] + 60
    play.update(1 / 60)
    assert play.interact and play.interact[1] == "fijas"
    play.do_interact()
    assert play.dialogo and p.max_hp == S.PLAYER_MAX_HP
    _charlar(play)
    assert p.max_hp == S.PLAYER_MAX_HP - S.FIJAS_COSTO_VIDA and p.hp <= p.max_hp and p.ammo == 2
    assert p.perdida == S.FIJAS_COSTO_VIDA and p.sacrificio_t > 0
    play.draw(app().screen)
    play.do_interact()                                   # volver a hablar no cobra de nuevo
    _charlar(play)
    assert p.max_hp == S.PLAYER_MAX_HP - S.FIJAS_COSTO_VIDA
    p.x, p.y = POI["willy"][0], POI["willy"][1] + 40
    play.update(1 / 60)
    play.do_interact()
    play.draw(app().screen)
    _charlar(play)
    assert play.secreto.estado == "regalo" and p.dorado == 0      # Willy lo guarda para la batalla final
    p.sources = {"ENFEN", "SENAMHI", "INDECI"}
    play.monsters.clear()
    _ante_el_rector(play)
    assert play.ending["win"] and play.stats["clase"]


def test_music_priority_and_hurry_up():
    from game.play import APURO
    play = _empty_play()
    play.update(1 / 60)
    assert play._musica[0] == "fase1"
    tigre = Monster(play.player.x + 300, play.player.y, 6, tiger=True)
    play.monsters.append(tigre)
    play.update(1 / 60)
    assert play._musica[0] == "tigre"             # guardián cerca antes de las 2:00
    play.monsters.remove(tigre)
    play.rumor.megafono_listo = True
    play.eventos.montoya_cd = 1e9
    play.time = S.PLAY_SECONDS * 0.7
    play.update(1 / 60)
    assert play._musica[0] == "tigre"             # fase 3 = tema del jefe
    play.eventos.montoya_cd = 1e9
    play.time = APURO * S.PLAY_SECONDS
    play.update(1 / 60)
    play.update(1 / 60)
    assert play._musica[0] == "apuro"
    play.player.dorado = 2.0
    play.update(1 / 60)
    assert play._musica[0] == "apuro"            # la música del Hey Fit dorado está apagada
    play.player.dorado = 0.0
    play.monsters.append(Monster(play.player.x + 300, play.player.y, 6, tiger=True))
    play.update(1 / 60)
    assert play._musica[0] == "apuro"           # en el apuro ya no cambia


def test_music_rooms():
    from game.play import APURO
    play = _empty_play()
    play.update(1 / 60)
    play.entrar("rectorado")
    play.player.dorado = 2.0
    play.update(1 / 60)
    assert play._musica[0] == "rectorado"        # el despacho manda siempre
    play.player.dorado = 0.0
    play.salir()
    play.entrar("comedor")
    play.update(1 / 60)
    assert play._musica[0] == "fase1"            # el comedor sigue con la música de la fase
    play.salir()
    play.entrar("aula")
    play.update(1 / 60)
    assert play._musica[0] == "aula"
    play.eventos.montoya_cd = 1e9
    play.time = APURO * S.PLAY_SECONDS
    play.update(1 / 60)
    assert play._musica[0] == "apuro"            # a las 2:30 pm el apuro gana incluso en el aula


def test_retro_songs_have_full_bars():
    from game import chip
    from game.canciones import CANCIONES, ELEGIDAS
    for cid, c in CANCIONES.items():
        _, pasos = chip.melodia(c["melodia"])
        assert pasos == 16 * len(c["acordes"]), cid
    assert all(v in CANCIONES for v in ELEGIDAS.values())
    musica = app().musica
    vuelta = 16 * 16 * 60 / 140 / 4
    assert abs(musica._chip("rendirse").get_length() - 2 * vuelta) < 0.1      # dos vueltas: la segunda, un tono arriba
    assert CANCIONES[ELEGIDAS["desmentido"]]["una_vez"]


def test_variantes_aumentan_con_la_hora():
    rumor = _empty_play().rumor
    voz = [Monster(0, 0, 3, tipo="voz")]
    for ph, minimo in ((0, 1.0), (1, 0.62), (2, 0.42)):
        tipos = [rumor._tipo(ph, []) for _ in range(3000)]
        assert tipos.count("audio") / 3000 >= minimo
    tipos = [rumor._tipo(1, voz) for _ in range(3000)]
    assert "voz" not in tipos and tipos.count("captura") / 3000 < 0.27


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


def test_copiadora_no_gasta_espera_si_estas_lleno():
    play = _empty_play()
    p = play.player
    p.x, p.y = POI["copiadora"]
    p.ammo = S.PLAYER_MAX_AMMO
    play.do_interact()
    assert play.cd["copier"] == 0 and p.ammo == S.PLAYER_MAX_AMMO
    p.ammo = 3
    play.do_interact()
    assert p.ammo == 15 and play.cd["copier"] > 0


def test_volumen_y_pantalla_completa():
    a = app()
    tecla = lambda k, u="": pygame.event.Event(pygame.KEYDOWN, key=k, unicode=u, mod=0)
    a.volumen = 1.0
    assert a.tecla_global(tecla(pygame.K_MINUS, "-"))
    assert a.tecla_global(tecla(pygame.K_KP_MINUS))
    assert a.volumen == 0.8 and a.musica.master == 0.8
    for _ in range(12):
        a.tecla_global(tecla(pygame.K_PLUS, "+"))
    assert a.volumen == 1.0
    assert a.tecla_global(tecla(pygame.K_F11))
    assert not a.tecla_global(tecla(pygame.K_SPACE, " "))


def test_sin_planchas_la_flecha_lleva_a_recargar():
    play = _empty_play()
    p = play.player
    paquete = next(k for k in play.pickups if k.kind == "planchas")
    p.x, p.y = paquete.x + 30, paquete.y
    p.ammo = 0
    texto, destino = play.objective()
    assert texto.startswith("¡Sin planchas!") and destino == (paquete.x, paquete.y)
    paquete.take()
    p.x, p.y = POI["copiadora"][0] + 40, POI["copiadora"][1]
    assert play.objective() == ("¡Sin planchas! Ve a la Fotocopiadora", POI["copiadora"])
    p.sources = {"ENFEN", "SENAMHI", "INDECI"}
    assert play.objective()[1] == GOAL               # con las 3 fuentes manda el rectorado
    p.sources, p.ammo = set(), 5
    assert not play.objective()[0].startswith("¡Sin planchas!")


def test_personajes_cuatro_vistas_y_pasos():
    sp = app().sprites
    todos = [sp.chais, sp.scientist, sp.willy, sp.rector, sp.profe, sp.secretaria, sp.montoya] + sp.students + sp.comedor
    tam = sp.chais["frente"][0].get_size()
    for pj in todos:
        assert list(pj) == ["frente", "izquierda", "espalda", "derecha"]
        assert all(len(c) == 9 and all(f.get_size() == tam for f in c) for c in pj.values())
    st = Student(0, 0, 3, random.Random(1))
    assert st.paso == 0
    st.andando = True
    pasos = set()
    for k in range(8):
        st.anim_t = k / 16 + 0.01
        pasos.add(st.paso)
    assert pasos == set(range(1, 9))
    from game.sprites import paso_de
    tres = sp.empuja["chais"]["frente"]                  # hojas sin caminata: el paso se traduce a sus 3 cuadros
    assert [tres.index(paso_de(tres, k)) for k in range(9)] == [0, 1, 1, 0, 0, 2, 2, 0, 0]
    assert paso_de(sp.chais["frente"], 5) is sp.chais["frente"][5]


def test_todos_los_que_caminan_tienen_ciclo_de_ocho():
    sp = app().sprites
    hojas = [sp.chais, sp.chais_planchas, sp.crackpi, sp.scientist, sp.willy, sp.darcy, sp.bryan, sp.tesista,
             sp.rector, sp.profe, sp.secretaria, sp.copias, sp.montoya] + sp.students + sp.comedor + sp.celular
    hojas += [f for eq in sp.futbol for f in eq] + [sp.avatares[n]["base"] for n in sp.avatares]
    for pj in hojas:
        for c in pj.values():
            assert len(c) == 9 and len({id(f) for f in c}) == 9


def test_patada_de_seis_cuadros_y_pichanga_que_patea():
    import random as rd
    from game.sprites import cuadro_patada, PATADA
    from game.canchas import Pichanga, CANCHAS
    sp = app().sprites
    assert [cuadro_patada(t) for t in (-0.14, -0.05, 0.02, 0.1, 0.18, PATADA - 0.01)] == [0, 1, 2, 3, 4, 5]
    for n in ["bryan"] + [f"futbol_{e}_{v}" for e in (0, 1) for v in range(5)]:
        hoja = sp.patea(n)
        assert all(len(c) == 6 for c in hoja.values())
    assert sp.patea("futbol_1_3") is not sp.bryan_patea
    c = CANCHAS[0]
    p = Pichanga(c[:4], c[4], c[5], rd.Random(2))
    vistas = set()
    for _ in range(900):
        p.update(1 / 30)
        vistas |= {cuadro_patada(j.patada) for j in p.jugadores if j.patada is not None}
    assert {0, 2, 5} <= vistas


def test_festejo_salta_con_brazos_arriba():
    from game.sprites import salto, SALTO_PERIODO
    sp = app().sprites
    cuadros = {salto(k / 60 * SALTO_PERIODO)[0] for k in range(60)}
    assert cuadros == {0, 1, 2, 3}
    assert salto(0.0)[1] == 0.0 and max(salto(k / 60 * SALTO_PERIODO)[1] for k in range(60)) > 20
    base = sp.chais["frente"][0]
    for nombre in ("chais", "crackpi", "edy", "willy", "darcy", "tesista", "estudiante_03", "futbol_1_2", "clase_rydel"):
        img, alto = sp.festejo(nombre, "frente", base, 50, 2)
        assert img is not base and abs(alto / 50 - img.get_height() / base.get_height()) < 1e-6
    assert sp.festejo("nadie", "frente", base, 50, 2) == (base, 50)


def test_vista_segun_camara():
    from game.sprites import vista
    cam = Camera(S.WIDTH, S.HEIGHT)
    cam.look_at(800, 1500)
    for mira, esperada in (((0, 1), "frente"), ((0, -1), "espalda"), ((1, 0), "derecha"), ((-1, 0), "izquierda")):
        assert vista(cam, 900, 1400, mira) == esperada
    cam.primera(0, 0, 0.0)                     # mirando al norte; el personaje está adelante
    assert vista(cam, 0, -100, (0, 1)) == "frente"
    assert vista(cam, 0, -100, (0, -1)) == "espalda"
    assert vista(cam, 0, -100, (1, 0)) == "derecha"
    cam.primera(0, 0, math.pi / 2)             # mirando al este: si camina al norte va hacia la izquierda
    assert vista(cam, 100, 0, (0, -1)) == "izquierda"
    assert vista(cam, 100, 0, (-1, 0)) == "frente"


def test_estudiante_que_choca_se_voltea_y_busca_otro_camino():
    w = World(app().fonts)
    b = next(b for b in w.solids if b.x1 - b.x0 > 120)
    cx = (b.x0 + b.x1) / 2
    st = Student(cx, b.y1 + 11, 0, random.Random(3))
    st.wait = 0
    st.target = (cx, (b.y0 + b.y1) / 2)              # destino dentro del edificio
    for _ in range(3):
        st.update(1 / 60, w)
    assert st.mira[1] > 0                            # ya no mira a la pared
    assert not w.blocked(*st.target, st.radius)
    movio = 0.0
    for _ in range(600):
        x, y = st.x, st.y
        st.update(1 / 60, w)
        movio += math.hypot(st.x - x, st.y - y)
    assert movio > 150


def test_grupo_secreto_tiene_ropa_propia_y_son_todos_hombres():
    from game import content as C
    from game.secreto import VARIANTES
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
    from generar_personajes import CLASE, ROPAS
    assert sorted(CLASE) == sorted(n.lower() for n in C.CLASE)
    assert all(p["peinado"] != "largo" for p in CLASE.values())
    assert len(ROPAS) == S.VARIANTES_ESTUDIANTE and min(VARIANTES) == S.VARIANTES_ESTUDIANTE
    sp = app().sprites
    assert len(sp.students) == S.VARIANTES_ESTUDIANTE + len(C.CLASE)
    assert all(sp.students[v]["frente"][0].get_size() == sp.students[0]["frente"][0].get_size() for v in VARIANTES)


def test_tigre_es_solido_por_todo_el_cuerpo():
    tg = Monster(800, 1500, 6, tiger=True)
    tg.mira = (1.0, 0.0)
    d, _ = tg.contacto(800 + 64, 1500)               # junto a la cola: antes se atravesaba
    assert d < tg.alcance(S.PLAYER_RADIUS)
    d, _ = tg.contacto(800, 1500 + 64)               # de costado el lomo es más delgado
    assert d > tg.alcance(S.PLAYER_RADIUS)
    play = PlayScene(app(), seed=3)
    p = play.player
    p.x, p.y = 800 + 50, 1500
    tg.x, tg.y = 800, 1500
    play._empujon_tigre(tg, *tg.contacto(p.x, p.y))
    assert tg.contacto(p.x, p.y)[0] >= tg.alcance(p.radius) - 0.5


def test_mirar_arriba_y_abajo_en_primera_persona():
    from game.textures import Suelo
    cam = Camera(S.WIDTH, S.HEIGHT)
    cam.primera(800, 1500, 0.0)
    base = cam.cy
    cam.primera(800, 1500, 0.0, mirar=S.MIRAR_ARRIBA)
    assert cam.cy > base and cam.cy % 2 == 0
    suelo = Suelo(World(app().fonts), cam)
    surf = pygame.Surface((S.WIDTH, S.HEIGHT))
    for mirar in (S.MIRAR_ARRIBA, 0, -S.MIRAR_ABAJO):
        cam.primera(800, 1500, 0.0, mirar=mirar)
        suelo.draw(surf, cam)
        cielo, piso = surf.get_at((S.WIDTH // 2, int(cam.cy) - 30)), surf.get_at((S.WIDTH // 2, int(cam.cy) + 120))
        assert cielo.b > cielo.r and cielo != piso    # arriba del horizonte hay cielo azul


def test_criaturas_en_cuatro_vistas():
    sp = app().sprites
    for hoja, n in ((sp.monster, 2), (sp.captura, 2), (sp.nota_voz, 2), (sp.tiger, 4), (sp.manchas, 3), (sp.capibara, 3)):
        assert set(hoja) == {"frente", "izquierda", "espalda", "derecha"}
        assert all(len(c) == n for c in hoja.values())
    assert sp.chais_planchas["frente"][0].get_size() == sp.chais["frente"][0].get_size()
    assert len(sp.burrita) == 3
    for g, hoja in sp.tiger_gestos.items():                  # caras del Tigre: mismo tamaño que el normal
        assert hoja["frente"][0].get_size() == sp.tiger["frente"][0].get_size(), g
    assert set(sp.manos_fp) >= {"chais", "crackpi", "willy", "edy", "darcy"}


def test_tigre_salta_si_lo_rodeas_y_el_salto_es_suave():
    from game.entities import Player
    w = World(app().fonts)
    x, y = w.nearest_free(950, 3330, 60)
    tg = Monster(x, y, 6, tiger=True, guard=(x, y))
    p = Player(x + 110, y)
    p.moving, p.rumbo = True, (0.0, 1.0)             # pasa de costado: lo está rodeando
    tg.update(1 / 60, w, p)
    assert tg.salto and tg.salto["fase"] == "aviso" and tg.rugido
    pasos, inicio = [], (tg.x, tg.y)
    for _ in range(90):
        ox, oy = tg.x, tg.y
        tg.update(1 / 60, w, p)
        pasos.append(math.hypot(tg.x - ox, tg.y - oy))
        p.y += 195 / 60
    assert tg.salto is None and tg.salto_cd > 0
    assert math.hypot(tg.x - inicio[0], tg.y - inicio[1]) > 80
    assert max(pasos) < 14                            # sin teletransporte: avanza de a pocos
    assert all(abs(a - b) < 4 for a, b in zip(pasos, pasos[1:]))   # acelera y frena suave
    tg2 = Monster(x, y, 6, tiger=True, guard=(x, y))
    p2 = Player(x + 110, y)
    p2.moving, p2.rumbo = True, (-1.0, 0.0)          # va directo hacia él: no salta
    tg2.update(1 / 60, w, p2)
    assert tg2.salto is None


def _tecla(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k, unicode="")


def test_reintentar_rebobina_cada_final_y_vuelve_al_aula():
    from game.scenes import EndScene
    a = app()
    base = {"curados": 0, "monstruos": 0, "planchas": 0, "fuentes": ["ENFEN"], "llegaron": 2}
    for win, razon, extra in ((True, "rector", {}), (True, "rector", {"clase": True}), (False, "cierre", {}),
                              (False, "desmayo", {}), (False, "hora", {})):
        sc = EndScene(a, win, razon, dict(base, **extra), 120)
        a.change(sc)
        sc.update(5.0)
        sc.handle_event(_tecla(pygame.K_r))
        tiempos = []
        while sc.salida["t"] < 1.2:
            sc.update(1 / 30)
            sc.draw(a.screen)
            tiempos.append(sc.t)
        assert all(x >= y for x, y in zip(tiempos, tiempos[1:])) and tiempos[-1] < 0.05   # la cinta va hacia atrás
    while a.scene is sc:
        sc.update(1 / 30)
    assert isinstance(a.scene, PlayScene) and a.entrada.tipo == "destello"


def test_finales_cooperativos_nombran_a_crackpi_y_el_del_tigre_tiene_su_texto():
    from game import content as C
    from game.scenes import EndScene
    a = app()
    base = {"curados": 0, "monstruos": 0, "planchas": 0, "fuentes": ["ENFEN"], "llegaron": 2, "coop": True}
    for win, razon, extra in ((True, "rector", {}), (True, "rector", {"verdadero": True}), (True, "rector", {"clase": True}),
                              (False, "desmayo", {}), (False, "hora", {"hora": "3:00 pm"})):
        sc = EndScene(a, win, razon, dict(base, **extra), 120)
        sc.t = 4.0
        sc.draw(a.screen)
        assert sc.coop
    assert "Crackpi" in EndScene(a, False, "desmayo", dict(base), 120).motivo
    sc = EndScene(a, False, "cierre", dict(base, coop=False), 120)
    sc.t = 4.0
    sc.draw(a.screen)
    assert not sc.tigre                                        # «cierre» ya no es el del Tigre
    sc = EndScene(a, False, "tigre", dict(base, tigre=True, al_tigre=["ENFEN"], intentos=3, ayudo=False), 120)
    for t in (1.0, 3.0, 4.2, 6.0):                             # camina, entra y se cierra la puerta
        sc.t = t
        sc.draw(a.screen)
    assert sc.tigre and "Crackpi" in sc.motivo and sc.consejo in C.CONSEJOS["tigre"]


def test_en_el_cerco_un_aviso_nuevo_reemplaza_al_anterior():
    play = _empty_play()
    av = play.avisos
    av.cola.clear()
    av.agregar("uno")
    av.agregar("dos")
    assert [c[0] for c in av.cola] == ["uno", "dos"]          # en el campus hacen cola
    av.arena = True
    av.agregar("tres")
    assert [c[0] for c in av.cola] == ["tres"]                # en el cerco, el nuevo manda
    av.draw(app().screen, play.cam, play.player)


def test_npc_quietos_te_miran_al_pasar_y_respiran():
    from unittest import mock
    from game import vida
    from game.sprites import vista
    play = _empty_play()
    x, y = POI["willy"]
    p = play.player
    p.x, p.y = x + 100, y + 5
    assert vista(play.cam, x, y, vida.mirada(x, y, (0.0, 1.0), play.jugadores)) == "derecha"
    p.x = x - 100
    assert vista(play.cam, x, y, vida.mirada(x, y, (0.0, 1.0), play.jugadores)) == "izquierda"
    p.x, p.y = x + 900, y + 900                                # lejos: de frente o un vistazo de vez en cuando
    vistas = set()
    for ms in range(0, 9000, 100):
        with mock.patch("pygame.time.get_ticks", return_value=ms):
            vistas.add(vista(play.cam, x, y, vida.mirada(x, y, (0.0, 1.0), play.jugadores)))
            alto = vida.respira(56, x, y)
            assert 54 < alto < 58
    assert "frente" in vistas and len(vistas) == 2
    play.draw(app().screen)


def test_tras_vencer_al_tigre_montoya_ya_no_aparece():
    play = _empty_play()
    play.player.sources.add("ENFEN")
    play.final.estado = "fin"
    play.eventos.montoya_cd = 0.0
    for _ in range(30):
        play.update(1 / 30)
    assert play.eventos.montoya is None


def test_cualquier_tecla_salta_la_transicion_y_enter_cierra_en_iris():
    from game.menu import TitleScene
    from game.scenes import EndScene
    a = app()
    stats = {"curados": 0, "monstruos": 0, "planchas": 0}
    sc = EndScene(a, False, "cierre", stats, 90)
    a.change(sc)
    sc.update(1.0)
    sc.handle_event(_tecla(pygame.K_r))
    sc.update(0.1)
    sc.handle_event(_tecla(pygame.K_SPACE))
    assert isinstance(a.scene, PlayScene)
    sc = EndScene(a, True, "rector", stats, 90)
    a.change(sc)
    sc.update(1.0)
    sc.handle_event(_tecla(pygame.K_RETURN))
    for _ in range(20):
        sc.update(1 / 30)
    sc.draw(a.screen)
    assert a.scene is sc and a.screen.get_at((5, 5))[:3] == (0, 0, 0)   # el iris ya tapó la esquina
    for _ in range(20):
        sc.update(1 / 30)
    assert isinstance(a.scene, TitleScene) and a.entrada.tipo == "iris"


def test_reiniciar_desde_la_pausa():
    a = app()
    play = PlayScene(a, seed=4)
    a.change(play)
    play.time = 90
    play.handle_event(_tecla(pygame.K_p))
    play.handle_event(_tecla(pygame.K_r))
    assert play.salida == {"tipo": "rebobinar", "t": 0.0}
    t0 = play.time
    for _ in range(10):
        play.update(1 / 30)
        play.draw(a.screen)
    assert play.time == t0 and a.scene is play       # el juego queda congelado mientras rebobina
    for _ in range(40):
        play.update(1 / 30)
    assert isinstance(a.scene, PlayScene) and a.scene is not play


def test_menu_desde_la_pausa_cierra_en_iris():
    from game.menu import TitleScene
    a = app()
    play = PlayScene(a, seed=4)
    a.change(play)
    play.handle_event(_tecla(pygame.K_p))
    play.handle_event(_tecla(pygame.K_m))
    assert play.salida["tipo"] == "iris" and a.scene is play
    for _ in range(20):
        play.update(1 / 30)
    play.draw(a.screen)
    assert a.screen.get_at((5, 5))[:3] == (0, 0, 0)
    for _ in range(20):
        play.update(1 / 30)
    assert isinstance(a.scene, TitleScene) and a.entrada.tipo == "iris"


def test_kiosko_de_copias_con_fotocopiadora_y_quien_atiende():
    from game.world import POI
    a = app()
    play = PlayScene(a, seed=4)
    a.change(play)
    p = play.player
    p.x, p.y = POI["copiadora"]
    p.ammo = 0
    play.do_interact()
    assert p.ammo > 0 and play.world.copiando > 0
    play.update_camera(0)
    play.draw(a.screen)
    play.alternar_fp()
    play.yaw = 0.0
    play.update_camera(0)
    play.draw(a.screen)
    assert a.sprites.copias["frente"] and len(a.sprites.celular) == 2


def test_con_el_rector_reunido_no_cuentan_monstruos_ni_corre_el_reloj():
    from game.world import ROUTE
    a = app()
    play = PlayScene(a, seed=4)
    a.change(play)
    play.move_vector = lambda: (0, 0)
    play.player.sources = {"ENFEN", "SENAMHI", "INDECI"}
    play.entrar("rectorado")
    m = Monster(*ROUTE[-1], 3)
    m.route_i = len(ROUTE) - 1
    play.monsters = [m]
    t0 = play.time
    for _ in range(30):
        play.update(1 / 30)
    assert play.meter == 0 and m.alive and m.toco and play.time == t0
    play.salir()
    play.player.x, play.player.y = START          # lejos, para que el monstruo no lo persiga
    for _ in range(5):
        play.update(1 / 30)
    assert play.meter == 1 and play.time > t0     # si sale sin entregar, todo vuelve a correr


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("OK ", name)
    pygame.quit()


def test_pichanga_mete_goles_y_no_sale_de_la_cancha():
    from game.canchas import CANCHAS, Pichanga
    for x0, y0, x1, y1, tipo, eje in CANCHAS:
        p = Pichanga((x0, y0, x1, y1), tipo, eje, random.Random(1))
        goles = 0
        for _ in range(60 * 90):
            antes = p.pausa
            p.update(1 / 60)
            goles += antes <= 0 < p.pausa
            b = p.pelota
            m = 1 if p.pausa <= 0 else 20                # en un gol la pelota queda dentro del arco
            assert x0 - m <= b[0] <= x1 + m and y0 - m <= b[1] <= y1 + m
        assert goles >= 1


def test_burrita_no_baja_contagiados_en_el_rectorado():
    play = _empty_play()
    play.eventos.fase = play.eventos.burra = 1
    play.eventos.bus_parado = False
    play.bus.wait = 1.0
    play.bus.stop_i = 3
    play.eventos._burra(0.0)
    assert not play.students and play.eventos.burra == 1
    play.eventos.bus_parado = False
    play.bus.stop_i = 2
    play.eventos._burra(0.0)
    assert sum(s.state == BELIEVER for s in play.students) == 2


def test_parques_no_tapan_pistas_canchas_ni_objetivos():
    from game.canchas import CANCHAS
    from game.world import HEYFIT_SPOTS, PLANCHA_SPOTS, ROADS
    w = World(app().fonts)
    assert len(w.deco) > 150
    for x, y, nombre in w.deco[40:]:
        assert not any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1 in ROADS)
        assert not any(x0 < x < x1 and y0 < y < y1 for x0, y0, x1, y1, *_ in CANCHAS)
        assert all(math.hypot(x - a, y - b) >= 70 for a, b in list(POI.values()) + HEYFIT_SPOTS + PLANCHA_SPOTS)


def test_guardado_recuerda_finales_y_desbloquea_susti(tmp_path):
    from game.guardado import Guardado, clave_final
    ruta = str(tmp_path / "g.json")
    g = Guardado(ruta)
    assert not g.susti
    assert g.registrar_final(clave_final(False, "hora", {}))
    assert not g.susti
    assert g.registrar_final(clave_final(True, "rector", {"clase": True})) and g.susti
    assert not g.registrar_final("secreto")
    assert Guardado(ruta).finales == {"hora", "secreto"}


def test_menu_lleva_de_salvar_el_ciclo_a_la_intro():
    from game.menu import TitleScene
    from game.scenes import IntroScene
    a = app()
    a.guardado.finales = set()
    t = TitleScene(a)
    a.scene = t
    ops = t.opciones()
    assert [o[0] for o in ops][:2] == ["ciclo", "susti"] and not ops[1][3]
    t.elegir(ops[1])
    assert t.aviso and t.pantalla == "principal"
    t.elegir(ops[0])
    assert t.pantalla == "modo"
    t.elegir(t.opciones()[0])
    assert t.pantalla == "dificultad" and t.opciones()[t.sel][0] == "regular"
    t.elegir(t.opciones()[2])                     # Apeligrado pide confirmación y arranca en «Mejor no»
    assert t.pantalla == "seguro" and t.opciones()[t.sel][0] == "no_apeligrado"
    assert a.musica.actual is None or not a.musica.ok                  # la música se cortó en seco
    t.elegir(t.opciones()[t.sel])
    assert t.pantalla == "dificultad" and not isinstance(a.scene, IntroScene)
    assert a.musica.actual == "titulo" or not a.musica.ok               # «Mejor no»: vuelve la música
    t.elegir(t.opciones()[2])
    t.elegir(next(o for o in t.opciones() if o[0] == "si_apeligrado"))
    assert a.dificultad == "apeligrado" and isinstance(a.scene, IntroScene)
    assert a.musica.actual == "titulo" or not a.musica.ok               # la historieta no queda en silencio
    from game import dificultad
    a.dificultad = "regular"                      # que los tests siguientes no jueguen en Apeligrado sin saberlo
    dificultad.aplicar("regular")


def test_galeria_de_finales_y_telon_inicial():
    from game.menu import TitleScene
    from game.presentacion import FIN, PresentacionScene
    from game.scenes import EndScene
    a = app()
    a.guardado.finales = {"cierre"}
    t = TitleScene(a)
    t.ir("finales")
    nombres = [o[1] for o in t.opciones()]
    assert "La UNI cerró" in nombres and nombres.count("???") == 6
    t.elegir(next(o for o in t.opciones() if o[0] == "cierre"))
    assert isinstance(a.scene, EndScene) and a.scene.galeria and a.scene.nuevo is None
    p = PresentacionScene(a)
    a.scene = p
    for _ in range(int(FIN * 30) + 5):
        p.update(1 / 30)
        p.draw(a.screen)
    assert a.scene is p.menu
    a.guardado.finales = set()


def test_montoya_camina_hasta_chais_y_lo_entrevista():
    play = _empty_play()
    p = play.player
    p.x, p.y = 760, 1500
    play.update(1 / 60)
    assert play.eventos.montoya is None
    p.sources.add("ENFEN")
    play.eventos.montoya_cd = 0.01
    play.update(1 / 60)
    m = play.eventos.montoya
    assert m and 400 < math.hypot(m.x - p.x, m.y - p.y) < 700
    play.move_vector = lambda: (0, 0)
    for _ in range(60 * 15):
        play.update(1 / 30)
        if play.eventos.entrevista:
            break
    e = play.eventos.entrevista
    assert e
    play.draw(app().screen)
    play.eventos.responder(e["ok"])
    for _ in range(60 * 4):
        play.update(1 / 60)
    assert play.eventos.entrevista is None and play.eventos.montoya.yendo > 0
    for _ in range(60 * 5):
        play.update(1 / 60)
    assert play.eventos.montoya is None and play.eventos.montoya_cd > 30


def _terminar_minijuego(play):
    for _ in range(60 * 4):
        play.update(1 / 60)
        if not play.minijuego:
            break
    _charlar(play)


def test_penales_con_bryan_y_su_ayuda():
    from game.misiones import BRYAN_POS
    play = _empty_play()
    p = play.player
    p.x, p.y = BRYAN_POS[0] - 50, BRYAN_POS[1]
    play.update(1 / 60)
    assert play.interact[1] == "bryan"
    play.do_interact()
    _charlar(play)
    mj = play.minijuego
    assert mj
    m = Monster(p.x + 300, p.y, 3)
    play.monsters.append(m)
    pos, t0 = (m.x, m.y), play.time
    mj.patear(0.0, 1.2)                                  # por encima
    for _ in range(120):
        play.update(1 / 60)
    assert mj.goles == [False] and play.time > t0 and (m.x, m.y) == pos   # el reloj corre, el mundo no
    play.draw(app().screen)
    for _ in range(3):
        mj.patear(0.9, 0.9, guess=(-0.8, 0.2))           # al ángulo y Bryan al otro lado: gol
        for _ in range(120):
            play.update(1 / 60)
    _terminar_minijuego(play)
    assert play.misiones.bryan_estado == "ayuda" and p.ammo == S.PLAYER_MAX_AMMO
    play.misiones.bryan_cd = 0
    hp = m.hp
    for _ in range(60 * 2):
        play.update(1 / 60)
    assert play.misiones.ayuda and m.hp < hp
    play.draw(app().screen)


def test_encuesta_de_la_tesista_baja_el_contador_y_final_verdadero():
    from game.guardado import clave_final
    from game.misiones import TESISTA_POS
    play = _empty_play()
    p = play.player
    p.x, p.y = TESISTA_POS[0] + 40, TESISTA_POS[1]
    play.meter = 1
    play.update(1 / 60)
    assert play.interact[1] == "tesista"
    play.do_interact()
    _charlar(play)
    mj = play.minijuego
    assert len(mj.cartas) == 7
    for _ in range(7):
        mj.elegir(mj.cartas[mj.i][1])
        for _ in range(40):
            play.update(1 / 60)
    _terminar_minijuego(play)
    assert play.meter == 0 and play.misiones.tesista_estado == "camina"
    assert play.misiones.absorber(1) == 1                # sin escudo: el contador ya bajó
    play.misiones.bryan_estado, play.misiones.darcy_estado = "ayuda", "informa"
    play.secreto.estado = "ayudados"                      # el final verdadero también pide al grupo de Rydel
    play.ganar()
    assert clave_final(True, "rector", play.stats) == "verdadero"


def test_encuesta_mal_clasificada_se_pierde_y_se_puede_reintentar():
    from game.minijuegos import Encuesta
    play = _empty_play()
    res = []
    mj = Encuesta(play, res.append)
    play.jugar(mj)
    for _ in range(4):
        mj.elegir(not mj.cartas[mj.i][1])
        for _ in range(40):
            play.update(1 / 60)
    for _ in range(200):
        play.update(1 / 60)
    assert res == [False] and play.minijuego is None


def test_penal_edy_ataja_si_la_pelota_lo_toca():
    from game.minijuegos import LIMITE_U, LIMITE_V, Penales
    play = _empty_play()
    mj = Penales(play, lambda g: None)
    mj.patear(-0.6, 0.2, guess=(-0.55, 0.25))
    assert mj.tiro["res"] == "atajada"
    mj.patear(-0.6, 0.2, guess=(0.6, 0.25))
    assert mj.tiro["res"] == "gol"
    mj.patear(0.9, 0.9, guess=(0.0, 0.2))
    assert mj.tiro["res"] == "gol"
    mj.patear(0.0, 0.5, guess=(0.0, 0.6))                    # al cuerpo de Edy (no a las manos): atajada
    assert mj.tiro["res"] == "atajada"
    res = set()
    for _ in range(300):
        gu, gv = mj.adivinar(0.95, 0.95)
        assert abs(gu) <= LIMITE_U and gv <= LIMITE_V
        mj.patear(0.6, 0.5)
        res.add(mj.tiro["res"])
    assert res == {"gol", "atajada"}


def test_penal_se_anima_sin_saltos():
    from game.minijuegos import Penales
    play = _empty_play()
    mj = Penales(play, lambda g: None)
    for res, guess in (("atajada", (0.5, 0.5)), ("gol", (-0.7, 0.3))):
        mj._nuevo_tiro()
        mj.patear(0.5, 0.5, guess=guess)
        assert mj.tiro["res"] == res
        antes = None
        for _ in range(int(2.2 * 60)):
            mj.update(1 / 60)
            if mj.fase not in ("carrera", "vuelo", "resultado"):
                break
            _, (x, y), _, _, _ = mj._bryan()
            if antes:
                assert math.hypot(x - antes[0], y - antes[1]) < 40      # Bryan nunca aparece de golpe
            antes = (x, y)
            mj.draw(app().screen)
def test_como_se_juega_desde_el_menu_vuelve_al_menu():
    from game.menu import TitleScene
    from game.tutorial import TutorialScene
    a = app()
    for coop in (False, True):                                # TAB cambia entre solo y de a dos
        t = TutorialScene(a, desde_menu=True)
        if coop:
            t.handle_event(_tecla(pygame.K_TAB))
        for _ in range(len(t.cartas)):
            for _ in range(20):
                t.update(1 / 30)
                t.draw(a.screen)
            t.handle_event(_tecla(pygame.K_RETURN))
        assert isinstance(a.scene, TitleScene)
    t = TutorialScene(a)
    for _ in range(len(t.cartas)):
        t.handle_event(_tecla(pygame.K_RETURN))
    assert isinstance(a.scene, PlayScene)


def test_dificultades_cambian_el_juego_y_se_restauran():
    from game.dificultad import BASE
    a = app()
    base = (BASE["SEED_INTERVAL"], BASE["TIGER_HP"], BASE["MONSTER_DAMAGE_PER_SEC"])
    try:
        a.dificultad = "pacifista"
        PlayScene(a, seed=1)
        assert S.SEED_INTERVAL[0] > base[0][0] and S.TIGER_HP < base[1] and not S.TIGRE_SE_DIVIDE
        assert S.TIGRE_ATAQUES == ("zarpazo",)
        a.dificultad = "apeligrado"
        play = PlayScene(a, seed=1)
        assert S.SEED_INTERVAL[2] < base[0][2] and S.MONSTER_DAMAGE_PER_SEC > base[2] and S.TIGRE_SE_DIVIDE
        assert play.player.ammo == S.PLAYER_START_AMMO < 15
    finally:
        a.dificultad = "regular"
        PlayScene(a, seed=1)
    assert (S.SEED_INTERVAL, S.TIGER_HP, S.MONSTER_DAMAGE_PER_SEC) == base


def _tigre_listo(play, dx, dy, mira=(1.0, 0.0), **kw):
    p = play.player
    p.x, p.y = play.world.nearest_free(800, 1500, 60)
    t = Monster(p.x - dx, p.y - dy, 6, tiger=True, **kw)
    t.mira, t.pausa = mira, 0.0
    play.monsters.append(t)
    return t


def test_zarpazo_pega_de_frente_y_no_por_detras():
    play = _empty_play()
    t = _tigre_listo(play, 90, 0)
    play.update(1 / 60)
    assert t.ataque and t.ataque["tipo"] == "zarpazo"
    play.draw(app().screen)
    for _ in range(int(S.ZARPAZO_AVISO * 60) + 2):
        play.update(1 / 60)
    assert play.player.hp == S.PLAYER_MAX_HP - S.ZARPAZO_DANO
    play2 = _empty_play()
    t2 = _tigre_listo(play2, 90, 0)
    play2.update(1 / 60)
    play2.player.x -= 190                                 # se pasa por detrás durante el aviso
    for _ in range(int(S.ZARPAZO_AVISO * 60) + 2):
        t2.mira = (1.0, 0.0)
        play2.update(1 / 60)
    assert play2.player.hp == S.PLAYER_MAX_HP


def test_embestida_contra_la_pared_lo_aturde():
    from game.entities import Player
    w = World(app().fonts)
    x, y = w.nearest_free(800, 1500, 60)
    tg = Monster(x, y, 6, tiger=True)
    tg.pausa, tg.cds["zarpazo"], tg.cds["rugido"] = 0.0, 99, 99
    largo = 0
    while not w.blocked(x + largo, y, 10):
        largo += 10
    p = Player(x + min(largo - 40, 300), y)
    tg.update(1 / 60, w, p)
    assert tg.ataque and tg.ataque["tipo"] == "embestida"
    for i in range(200):
        if i == int(S.EMBESTIDA_AVISO * 0.8 * 60):
            p.x, p.y = x, y + 300                         # Chais se quita de la línea ya fijada
        tg.update(1 / 60, w, p)
        if tg.stun > 0:
            break
    assert tg.stun > 1.0 and any(g[0] == "choque" for g in tg.golpes)


def test_rugido_es_un_anillo_que_pega_una_vez():
    play = _empty_play()
    t = _tigre_listo(play, 160, 0)
    t.cds["zarpazo"] = 99
    for _ in range(int((S.RUGIDO_AVISO + 0.7) * 60)):
        t.cds["embestida"] = 99
        play.update(1 / 60)
    p = play.player
    assert p.hp == S.PLAYER_MAX_HP - S.RUGIDO_DANO
    assert math.hypot(p.x - t.x, p.y - t.y) > 200


def test_tigre_se_divide_a_media_vida_y_se_vuelve_a_juntar():
    play = _empty_play()
    p = play.player
    p.x, p.y = play.world.nearest_free(800, 1500, 60)
    p.max_hp = p.hp = 1e6
    t = Monster(p.x, p.y - 1100, 6, tiger=True)
    play.monsters.append(t)
    t.hit(S.TIGER_HP / 2 + 10)
    play.update(1 / 60)
    med = [m for m in play.monsters if m.tiger]
    assert sorted(m.mediano for m in med) == ["embestida", "rugido", "zarpazo"]
    assert abs(sum(m.hp for m in med) - (S.TIGER_HP / 2 - 10)) < 1e-6
    play.draw(app().screen)
    med[0].hit(med[0].hp + 1)
    for _ in range(int((S.TIGRE_DIVIDIDO + 5) * 30)):
        play.update(1 / 30)
    tig = [m for m in play.monsters if m.tiger]
    assert len(tig) == 1 and not tig[0].mediano and tig[0].dividido
    assert abs(tig[0].hp - sum(m.hp for m in med[1:])) < 1e-6
    tig[0].hit(1)
    assert not tig[0].dividir                             # no se vuelve a partir


def _susti(modo="meta"):
    from game.susti import SustiScene
    s = SustiScene(app(), modo, seed=3)
    s.students, s.monsters = [], []
    s.player.x, s.player.y = s.world.nearest_free(800, 1500, 60)
    s.player.max_hp = s.player.hp = 1e6
    s.listos, s.guia = S.SUSTI_LISTOS + 1, 0.0
    return s


def _matar(s, n):
    for _ in range(n):
        m = Monster(s.player.x + 300, s.player.y, 3)
        s.monsters.append(m)
        m.alive = False
        s._update_monsters(1 / 60, s.player)
        s.monsters = [x for x in s.monsters if x.alive]
    s.hitstop = 0


def test_susti_sin_gente_y_monstruos_sin_parar():
    s = _susti("meta")
    assert not s.students and not s.canchas and s.world.noche
    for _ in range(60 * 20):
        s.update(1 / 60)
    normales = [m for m in s.monsters if not m.tiger]
    assert len(normales) >= 6 and all(m.caza for m in normales)
    assert not any(m.speech for m in normales)
    assert not s.students


def test_susti_meta_son_150_contados_y_el_ultimo_es_el_tigre():
    s = _susti("meta")
    assert s.bolsa == 146 and [v for _, v in s.pendientes] == [30, 64, 105]
    _matar(s, 30)
    s._horda(0.01)
    assert s.jefe == "cadena" and len(s.partes_jefe()) == S.ESLABONES
    for e in s.partes_jefe():
        e.alive = False
    s._update_monsters(1 / 60, s.player)
    s.monsters = []
    assert s.derrotados == 31 and s.quedan == 119
    s._horda(0.01)
    assert s.jefe is None and s.siguiente[0] == "megafono"
    s.pendientes, s.por_salir = [], 0
    s._horda(0.01)
    assert s.jefe == "tigre" and s.tigre_salio
    s.aparece_t = 0
    s._horda(0.01)
    assert len(s.monsters) == 1                     # con la bolsa vacía ya no sale nadie más
    s.monsters = []
    s.derrotados = 150
    s._horda(0.01)
    assert s.ending and s.ending["win"] and s.resultado["bono"] > 0
    assert app().guardado.record_meta == s.puntos
    app().guardado.record_meta = 0


def test_susti_cooperativo_pide_300():
    from game.susti import SustiScene
    s = SustiScene(app(), "meta", seed=3, jugadores=2)
    assert s.meta == 300 and s.bolsa == 296


def test_susti_listos_congela_y_luego_comienza():
    from game.susti import SustiScene
    s = SustiScene(app(), "meta", seed=3)
    assert s.guia > 0
    for _ in range(20):
        s.update(1 / 60)
    s.draw(app().screen)
    assert s.guia > 0 and s.listos == 0                   # la guía va primero
    s.handle_event(_tecla(pygame.K_x))                    # cualquier tecla la salta
    assert s.guia == 0
    x = s.player.x
    s.player.ammo = 5
    s.shoot(target=(x + 100, s.player.y))
    for _ in range(30):
        s.update(1 / 60)
    assert not s.planchas and s.reloj == S.SUSTI_TIEMPO and not s.monsters
    s.draw(app().screen)
    for _ in range(int(S.SUSTI_LISTOS * 60) + 30):
        s.update(1 / 60)
    assert s.reloj < S.SUSTI_TIEMPO and s.monsters
    s.draw(app().screen)


def test_susti_reloj_derrotas_suman_tiempo_y_se_pierde_por_tiempo():
    s = _susti()
    s.reloj = 10
    _matar(s, 3)
    assert abs(s.reloj - (10 + 3 * S.SUSTI_TIEMPO_KILL)) < 1e-6 and s.combo == 3
    assert abs(s.multiplicador - 1.2) < 1e-9
    s.amanece = 1
    assert abs(s.multiplicador - 2.4) < 1e-9
    s.amanece = 0
    s.combo_t = 0.01
    s.update(1 / 30)
    assert s.combo == 0
    s.reloj = 0.01
    s.update(1 / 30)
    assert s.ending and not s.ending["win"] and s.resultado["causa"] == "tiempo"
    s.draw(app().screen)
    app().guardado.record_meta = 0


def test_susti_combo_de_10_da_tiempo():
    s = _susti()
    s.reloj = 50
    _matar(s, 10)
    assert abs(s.reloj - (50 + 10 * S.SUSTI_TIEMPO_KILL + S.COMBO_TIEMPO)) < 1e-6 and s.mejor_combo == 10


def test_viral_dorado_da_tiempo_y_puntos():
    from game.susti import Viral
    s = _susti()
    s.viral_t, s.aparece_t, s.primeros = 0, 0, 0
    s._horda(0.01)
    v = s.monsters[-1]
    assert isinstance(v, Viral) and v.max_hp > 3 * S.MONSTER_HP_PER_MEMBER
    s.reloj, s.puntos = 20, 0
    v.alive = False
    s._update_monsters(1 / 60, s.player)
    assert s.reloj == 20 + S.VIRAL_TIEMPO and s.puntos == S.VIRAL_PUNTOS
    s.draw(app().screen)


def test_captura_embiste_y_si_falla_queda_aturdida():
    from game.susti import Embestidora
    s = _susti()
    p = s.player
    e = Embestidora(*s.world.nearest_free(p.x + 250, p.y, 20), 3)
    e.embiste_t = 0
    s.monsters = [e]
    s.update(1 / 60)
    assert e.ataque and e.ataque["fase"] == "aviso" and e.parpadeo
    s.draw(app().screen)
    hp = p.hp
    for _ in range(int((S.EMBISTE_AVISO + S.EMBISTE_DUR) * 60) + 5):
        s.update(1 / 60)
    assert p.hp <= hp - S.EMBISTE_DANO
    e.x, e.y = p.x + 250, p.y
    e.ataque, e.embiste_t, e.stun = None, 0, 0
    s.update(1 / 60)
    for _ in range(int(S.EMBISTE_AVISO * 0.7 * 60)):
        s.update(1 / 60)
    p.x, p.y = s.world.nearest_free(p.x, p.y + 220, 20)          # se hace a un lado
    for _ in range(int((S.EMBISTE_AVISO * 0.3 + S.EMBISTE_DUR) * 60) + 5):
        s.update(1 / 60)
    assert e.stun > 0


def test_nota_de_voz_jala_y_un_golpe_la_corta():
    from game.susti import Atrayente
    s = _susti()
    p = s.player
    v = Atrayente(*s.world.nearest_free(p.x + 250, p.y, 20), 3)
    v.jala_t = 0
    s.monsters = [v]
    s.update(1 / 60)
    for _ in range(int(S.ATRAE_AVISO * 60) + 20):
        s.update(1 / 60)
    assert v.ataque["fase"] == "jala"
    d0 = math.hypot(v.x - p.x, v.y - p.y)
    for _ in range(20):
        s.update(1 / 60)
    assert math.hypot(v.x - p.x, v.y - p.y) < d0 - 20
    s.draw(app().screen)
    v.hit(1)
    assert v.ataque is None


def test_susti_infinito_jefes_en_ciclo_y_sube_la_vida():
    s = _susti("infinito")
    vistos = []
    for _ in range(5):
        _matar(s, s.siguiente[1] - s.derrotados)
        s._horda(0.01)
        vistos.append(s.jefe)
        s.monsters = []
        s._horda(0.01)
    assert vistos == ["cadena", "megafono", "captura", "tigre", "cadena"]
    assert s.mult == 1 + S.SUSTI_SUBE_VIDA
    s._terminar(False)
    assert not s.resultado["gano"] and app().guardado.record_susti == s.puntos
    app().guardado.record_susti = 0


def test_cadena_solo_le_duele_la_cabeza():
    s = _susti()
    s._aparecer(("jefe", "cadena"))
    cadena = s.monsters
    assert len(cadena) == S.ESLABONES and cadena[0].cabeza and cadena[-1].inmune
    cola = cadena[-1]
    cola.hit(500)
    assert cola.hp == cola.max_hp
    cadena[0].hit(cadena[0].hp + 1)
    assert not cadena[0].alive and cadena[1].cabeza and s.objetivo_auto() in (None, cadena[1])
    for _ in range(60):
        s.update(1 / 60)
    assert math.hypot(cadena[2].x - cadena[1].x, cadena[2].y - cadena[1].y) <= 31


def test_megafono_grita_en_cono():
    s = _susti()
    p = s.player
    from game.susti import Megafono
    m = Megafono(p.x - 250, p.y)
    m.grito_t, m.llama_t = 0.0, 99
    m.mira = (1, 0)
    s.monsters = [m]
    assert m.en_cono(p.x, p.y) and not m.en_cono(p.x - 250, p.y - 200)
    hp = p.hp
    for _ in range(10):
        s.update(1 / 60)
    assert m.speech
    for _ in range(int((S.MEGAFONO_AVISO + 0.3) * 60)):
        s.update(1 / 60)
    assert p.hp == hp - S.MEGAFONO_DANO


def test_captura_viral_se_divide_hasta_nivel_uno():
    s = _susti()
    from game.susti import CapturaViral
    c = CapturaViral(*s.world.nearest_free(800, 1200, 60), 3)
    s.monsters = [c]
    s._monster_defeated(c)
    hijas = [m for m in s.monsters if m is not c]
    assert len(hijas) == 2 and all(h.nivel == 2 and h.hp == S.CAPTURA_VIRAL_HP[2] for h in hijas)
    for h in hijas:
        h.alive = False
    s._monster_defeated(hijas[0])
    assert s.derrotados == 0
    nietas = s.monsters[3:]
    for x in s.monsters:
        x.alive = False
    for x in nietas:
        s._monster_defeated(x)
    s._monster_defeated(hijas[1])
    assert s.derrotados == 1


def test_amanecida_con_q_planchas_infinitas_que_atraviesan():
    s = _susti()
    p = s.player
    s.handle_event(_tecla(pygame.K_q))
    assert s.amanece == 0
    s.amanecida = 1.0
    s.handle_event(_tecla(pygame.K_q))
    assert s.amanece == S.AMANECIDA_DUR and s.amanecida == 0
    p.ammo, p.shoot_cd = 0, 0
    s.shoot(target=(p.x + 300, p.y))
    assert s.planchas and s.planchas[-1].atraviesa == set() and p.ammo == 0
    assert p.shoot_cd < S.SHOOT_COOLDOWN


def test_menu_susti_elige_meta_o_infinito():
    from game.menu import TitleScene
    from game.susti import SustiScene
    a = app()
    a.guardado.finales = {"victoria"}
    t = TitleScene(a)
    a.scene = t
    t.elegir(t.opciones()[1])
    assert t.pantalla == "susti" and [o[0] for o in t.opciones()] == ["jugadores", "meta", "infinito", "volver"]
    t.elegir(t.opciones()[2])
    from game.elegir import ElegirScene
    e = a.scene
    assert isinstance(e, ElegirScene)
    e.draw(a.screen)
    e.handle_event(_tecla(pygame.K_d))                       # Crackpi
    e.handle_event(_tecla(pygame.K_RETURN))
    for _ in range(80):
        e.update(1 / 30)
    assert isinstance(a.scene, SustiScene) and a.scene.modo == "infinito" and a.scene.player.pj == "crackpi"
    a.scene.draw(a.screen)
    a.guardado.finales = set()


def test_cadena_reenvia_mensajes_en_abanico_y_enrosca():
    s = _susti()
    p = s.player
    s._aparecer(("jefe", "cadena"))
    cab = s.monsters[0]
    for e in s.monsters:
        e.x, e.y = s.world.nearest_free(p.x + 420, p.y, 20)
    cab.est["cd"] = 0
    s.update(1 / 60)
    assert cab.est["modo"] == "reenvio" and cab.parpadeo
    s.draw(app().screen)
    for _ in range(int(S.REENVIO_AVISO * 60) + 2):
        s.update(1 / 60)
    assert len(s.balas) == 3
    hp = p.hp
    for _ in range(120):
        s.update(1 / 60)
        if p.hp < hp:
            break
    assert p.hp <= hp - S.REENVIO_DANO
    cab.x, cab.y = s.world.nearest_free(p.x + 200, p.y, 20)
    cab.est.update(modo=None, cd=0)
    s.update(1 / 60)
    assert cab.est["modo"] == "enrosque"
    for _ in range(60):
        s.update(1 / 60)
    assert math.hypot(cab.x - p.x, cab.y - p.y) < S.ENROSQUE_RADIO + 60


def test_megafono_pulso_si_te_pegas_y_eco_que_frena():
    from game.susti import Megafono
    s = _susti()
    p = s.player
    m = Megafono(*s.world.nearest_free(p.x + 100, p.y, 20))
    m.grito_t, m.llama_t, m.pulso_t = 99, 99, 0
    s.monsters = [m]
    hp = p.hp
    for _ in range(int((S.PULSO_AVISO + 0.1) * 60)):
        s.update(1 / 60)
    assert p.hp <= hp - S.PULSO_DANO and s.ondas
    s.ecos.append({"x": p.x, "y": p.y, "t": 2.0})
    s.update(1 / 60)
    assert p.lento < 1


def test_captura_viral_lluvia_de_capturas_y_destello():
    from game.susti import CapturaViral
    s = _susti()
    p = s.player
    c = CapturaViral(*s.world.nearest_free(p.x + 300, p.y, 30), 3)
    c.lluvia_t, c.flash_t = 0, 0
    s.monsters = [c]
    s.update(1 / 60)
    assert s.caidas and s.encandila > 0
    s.draw(app().screen)
    hp = p.hp
    px, py = s.caidas[0]["x"], s.caidas[0]["y"]
    for _ in range(int(S.LLUVIA_AVISO * 60) + 2):
        p.x, p.y = px, py
        s.update(1 / 60)
    assert p.hp <= hp - S.LLUVIA_DANO


def test_formulario_ofrece_3_mejoras_distintas_y_se_aplican():
    from game.susti_mejoras import MEJORAS
    s = _susti()
    p = s.player
    s.monsters, s.aparece_t = [], 1e9
    _matar(s, S.FORMULARIO_CADA)
    s._formularios(0)
    assert s.formularios
    fo = s.formularios[0]
    p.x, p.y = fo["x"], fo["y"]
    s.update(1 / 60)
    assert s.eleccion and len(set(s.eleccion.oferta)) == 3
    primera = set(s.eleccion.oferta)
    reloj = s.reloj
    s.update(1)
    assert s.reloj == reloj                                 # el juego espera mientras eliges
    s.draw(app().screen)
    s.eleccion.t = 1
    k = s.eleccion.oferta[1]
    s.handle_event(_tecla(pygame.K_2))
    assert not s.eleccion and s.mejoras[k] == 1 and k in MEJORAS
    assert not primera & set(s.mejoras.ofrecer())


def test_mejoras_doble_grapas_bond_mochila():
    s = _susti()
    p = s.player
    s.mejoras.nivel.update(doble=2, grapas=1, bond=1)
    p.ammo, p.shoot_cd = 10, 0
    s.shoot(target=(p.x + 300, p.y))
    assert len(s.planchas) == 3 and p.ammo == 9
    assert all(pl.perfora == 1 for pl in s.planchas)
    s.mejoras.aplicar("mochila", s)
    assert S.PLAYER_MAX_AMMO == 35
    PlayScene(app(), seed=3)
    assert S.PLAYER_MAX_AMMO == 25                          # no se pasa al modo normal


def test_finales_animados_de_susti_llegan_a_resultados():
    from game.susti import FIN_DUR, SustiFinScene
    for causa, gano in (("sueño", False), ("tiempo", False), ("meta", True)):
        s = _susti()
        a = app()
        a.scene = s
        s.monsters.append(Monster(s.player.x + 200, s.player.y, 3))
        s._terminar(gano, causa)
        for _ in range(int(FIN_DUR[s.ending["fin"]] * 30) // 2):
            s.update(1 / 30)
        s.draw(a.screen)
        if causa == "meta":
            assert s.confeti and s.luz > 0.5
        for _ in range(int(FIN_DUR[s.ending["fin"]] * 30)):
            s.update(1 / 30)
        assert isinstance(a.scene, SustiFinScene)
        a.scene.draw(a.screen)
    a.guardado.record_meta = 0


def test_monstruo_muerde_cada_medio_segundo_y_chais_se_queja():
    play = _empty_play()
    p = play.player
    p.x, p.y = play.world.nearest_free(800, 1500, 60)
    m = Monster(p.x + 5, p.y, 3)
    play.monsters.append(m)
    hp = p.hp
    play._update_monsters(1 / 60, p)
    assert p.hp == hp - S.MONSTER_DAMAGE_PER_SEC * S.MORDIDA_CADA and m.muerde > 0 and p.hurt_t > 0
    assert play.golpes_dir and p.speech
    play._update_monsters(1 / 60, p)
    assert p.hp == hp - S.MONSTER_DAMAGE_PER_SEC * S.MORDIDA_CADA       # todavía no vuelve a morder
    play.draw(app().screen)


def test_esquive_con_shift_mueve_y_da_invulnerabilidad():
    campana = _empty_play()
    campana.player.rumbo = (1.0, 0.0)
    campana.handle_event(_tecla(pygame.K_LSHIFT))
    assert campana.player.esquive == 0                  # en la campaña no hay voltereta
    play = _susti()
    p = play.player
    p.x, p.y = 1050, 750
    x0 = p.x
    p.rumbo = (1.0, 0.0)
    play.handle_event(_tecla(pygame.K_LSHIFT))
    assert p.esquive > 0 and p.invul > 0
    hp = p.hp
    p.damage(50)
    assert p.hp == hp
    for _ in range(int(S.ESQUIVE_DUR * 60) + 2):
        p.update(1 / 60, (0, 0), play.world)
    assert p.x > x0 + 60 and p.esquive_cd > 0
    assert not p.esquivar()
    play.draw(app().screen)


def test_pausa_de_impacto_al_derrotar():
    play = _empty_play()
    m = Monster(900, 1500, 3)
    play.monsters.append(m)
    m.alive = False
    play._update_monsters(1 / 60, play.player)
    assert play.hitstop > 0
    t = play.time
    play.update(1 / 60)
    assert play.time == t


def test_primera_persona_radar_y_marcas_de_golpe():
    play = _empty_play()
    p = play.player
    p.x, p.y = play.world.nearest_free(800, 1500, 60)
    play.alternar_fp()
    play.update_camera(1 / 60)
    play._golpe_desde(p.x, p.y + 100)
    p.shoot_cd = S.SHOOT_COOLDOWN * 0.8
    play.draw(app().screen)
    lado, frente = play._relativo(p.x + math.sin(play.yaw) * 100, p.y - math.cos(play.yaw) * 100)
    assert frente > 99 and abs(lado) < 1e-6


def test_plancha_pesada_empuja_monstruos_normales():
    s = _susti()
    p = s.player
    s.mejoras.nivel["pesada"] = 2
    p.x, p.y = 1050, 750                                   # explanada abierta
    m = Monster(1200, 750, 5)
    s.monsters = [m]
    x0 = m.x
    p.ammo, p.shoot_cd = 5, 0
    s.shoot(target=(m.x, m.y))
    for _ in range(30):
        s._update_planchas(1 / 60)
    assert m.x > x0 + 20 and m.hp < m.max_hp


def _detras_de_un_edificio(play):
    """Chais al sur de un edificio grande y un monstruo al norte, con el edificio en medio."""
    w = play.world
    for b in sorted(w.solids, key=lambda b: -(b.x1 - b.x0) * (b.y1 - b.y0)):
        cx = (b.x0 + b.x1) / 2
        sur, norte = (cx, b.y1 + 40), (cx, b.y0 - 40)
        if not w.blocked(*sur, 14) and not w.blocked(*norte, 14) and b.y1 - b.y0 > 80:
            return sur, norte
    raise AssertionError("no hay edificio")


def test_monstruo_rodea_edificios_para_llegar():
    play = _empty_play()
    p = play.player
    p.max_hp = p.hp = 1e6
    (p.x, p.y), (mx, my) = _detras_de_un_edificio(play)
    m = Monster(mx, my, 3)
    m.caza = True
    play.monsters.append(m)
    for _ in range(30 * 25):
        play.caminos_t = 0
        play.world.flujo.actualizar(p.x, p.y)
        m.update(1 / 30, play.world, p)
        if math.hypot(m.x - p.x, m.y - p.y) < 60:
            break
    assert math.hypot(m.x - p.x, m.y - p.y) < 60


def test_susti_no_teletransporta_a_la_vista():
    s = _susti()
    p = s.player
    m = Monster(p.x + 120, p.y, 3)
    s.monsters = [m]
    m.sin_avance, m.mejor_d = 99, 0
    s.lejos_t = 0
    s._acercar(0.01)
    assert (m.x, m.y) == (p.x + 120, p.y)                 # se ve en pantalla: no se mueve
    m.x, m.y = s.world.nearest_free(p.x + 900, p.y + 900, 20)
    m.sin_avance, m.mejor_d = 99, 0
    s.lejos_t = 0
    s._acercar(0.01)
    assert not s._en_vista(m.x, m.y) and m.sin_avance == 0


def test_cadena_no_se_cae_si_matas_la_cabeza_mientras_reenvia():
    s = _susti()
    p = s.player
    s._aparecer(("jefe", "cadena"))
    for e in s.monsters:
        e.x, e.y = s.world.nearest_free(p.x + 420, p.y, 20)
    cab = s.monsters[0]
    cab.est["cd"] = 0
    s.update(1 / 60)
    assert cab.est["modo"] == "reenvio"
    cab.hit(cab.hp + 1)
    for _ in range(int(S.REENVIO_AVISO * 60) + 5):
        s.update(1 / 60)
    assert s.balas and s.monsters[0].est["modo"] is None


def _letra(c):
    return pygame.event.Event(pygame.KEYDOWN, key=pygame.key.key_code(c.lower()), unicode=c, mod=0, scancode=0)


def test_ranking_susti_con_iniciales(tmp_path):
    from game.guardado import Guardado
    from game.susti import SustiFinScene
    ruta = str(tmp_path / "g.json")
    g = Guardado(ruta)
    for pts in (500, 400, 300, 200, 100):
        g.anotar("meta", "AAA", pts, 10, 60)
    assert g.puesto("meta", 50) is None and g.puesto("meta", 350) == 2
    a = app()
    viejo, a.guardado = a.guardado, g
    try:
        r = {"modo": "meta", "gano": True, "causa": "meta", "derrotados": 150, "meta": 150, "puntos": 350,
             "tiempo": 170.0, "record": 500, "nuevo": False, "jugadores": 1, "combo": 40, "bono": 900}
        f = SustiFinScene(a, r)
        f.update(1)
        assert f.escribiendo
        for c in "ISA":
            f.handle_event(_letra(c))
        f.draw(a.screen)
        f.handle_event(_tecla(pygame.K_RETURN))
        assert not f.escribiendo and f.anotado == 2
        f.draw(a.screen)
        g2 = Guardado(ruta)
        assert [e["ini"] for e in g2.ranking["meta"]] == ["AAA", "AAA", "ISA", "AAA", "AAA"]
        assert g2.iniciales == "ISA" and len(g2.ranking["meta"]) == 5
    finally:
        a.guardado = viejo


def test_opcion_sin_destellos_y_sonido_con_lado():
    from game.menu import TitleScene
    a = app()
    t = TitleScene(a)
    a.scene = t
    t.ir("opciones")
    ops = t.opciones()
    k = [o[0] for o in ops].index("destellos")
    antes = S.DESTELLOS
    t.elegir(ops[k])
    assert S.DESTELLOS != antes and a.guardado.destellos == S.DESTELLOS
    t.elegir(t.opciones()[k])
    assert S.DESTELLOS == antes
    play = _empty_play()
    play.sonar("hit", play.player.x + 2000, play.player.y)
    a.audio.play("hit", 0.3, -0.5)


def test_chais_se_queda_dormido_con_poses_propias():
    from game.susti import SUENO_DORMIDO, SUENO_SIENTA, cuadro_sueno
    sp = app().sprites
    assert len(sp.chais_sueno) == 6
    alto = sp.chais["frente"][0].get_height()
    for t in (0.2, 0.9, SUENO_SIENTA + 0.05, SUENO_SIENTA + 0.5, SUENO_DORMIDO + 2):
        img, _ = cuadro_sueno(sp.chais_sueno, t)
        assert abs(img.get_height() - alto) < alto * 0.2           # nunca es Chais girado de costado


def test_intro_cada_pagina_anima_desde_cero():
    from game.scenes import IntroScene
    a = app()
    intro = IntroScene(a)
    a.scene = intro
    for _ in range(200):
        intro.update(1 / 30)
    intro.chars = len(intro.data["text"])
    intro.handle_event(_tecla(pygame.K_RETURN))
    assert intro.page == 1 and intro.pt == 0.0
    intro.update(1 / 30)
    assert intro._pop(0.6) is None                     # lo de la página nueva todavía no aparece
    from game import content as C
    for pag in range(len(C.INTRO_PAGES)):
        intro.page, intro.pt = pag, 0.0
        for _ in range(int(6 * 30)):
            intro.update(1 / 30)
            if _ % 20 == 0:
                intro.draw(a.screen)


def _hasta(play, cond, seg=12.0, dibujar=False):
    for i in range(int(seg * 30)):
        if cond():
            return True
        play.update(1 / 30)
        if dibujar and i % 20 == 0:
            play.draw(app().screen)
    return cond()


def _al_final(play):
    p = play.player
    p.sources.update({"ENFEN", "SENAMHI", "INDECI"})
    p.x, p.y = play.world.nearest_free(GOAL[0] - 300, GOAL[1] - 250, 20)
    play.update(1 / 30)
    return play.final


def _poner_fuente(play, q=None):
    from game.final import en_cerco
    f = play.final
    t = f.tigre
    q = q or play.player
    q.x, q.y = play.world.nearest_free(t.x, t.y + 110, q.radius)
    assert _hasta(play, lambda: f.estado == "rendido", 2)
    if q is play.player:
        assert _hasta(play, lambda: play.interact and play.interact[1] == "fuente_final", 1)   # pasa el hitstop
        play.handle_event(_tecla(pygame.K_e))
    else:
        play.handle_event(_tecla(pygame.K_k))
    assert f.estado == "fuente" and f.estocada["p"] is q              # la estocada es de quien la reproduce
    assert _hasta(play, lambda: q.pose and q.pose.get("monta") is not None and q.pose["z"] > 30, 1)   # salta y lo monta
    assert _hasta(play, lambda: f.estado != "fuente", 3, dibujar=True)
    assert q.pose is None and en_cerco(q.x, q.y)


def test_batalla_final_cinematica_cerco_y_tres_fuentes():
    from game.final import en_cerco
    play = _empty_play()
    p = play.player
    p.max_hp = p.hp = 1e6
    play.monsters.append(Monster(1300, 3650, 3))             # cerca de la puerta: queda de público afuera
    play.monsters.append(Monster(400, 600, 6, tiger=True))    # el Tigre suelto es el que cae
    p.x, p.y = play.world.nearest_free(GOAL[0] - 300, GOAL[1] - 250, 20)
    play.update(1 / 30)
    assert not play.final.activa                              # sin las 3 fuentes no pasa nada
    f = _al_final(play)
    assert f.estado == "bloqueo" and len(play.monsters) == 8 and len(f.publico) == 1
    hora = play.time
    assert _hasta(play, lambda: f.en_arena, 8, dibujar=True)               # se va a la arena aislada
    assert play.world.arena is f.arena and play.cam is f.cam_arena
    assert _hasta(play, lambda: f.estado == "pelea", 6, dibujar=True)
    t = f.tigre
    assert t in play.monsters and t.escala > 1.1 and play.time == hora     # el reloj no corre
    assert play.world.blocked(1300, 3300, 10) and not play.world.blocked(1300, 3700, 10)
    assert all(en_cerco(q.x, q.y) for q in play.jugadores) and p.ammo >= S.PLAYER_MAX_AMMO
    play.draw(app().screen)
    t.hit(t.max_hp)                                           # por más daño, queda de rodillas en 2/3
    assert t.alive and t.rendido and abs(t.hp - t.max_hp * 2 / 3) < 1e-6
    from game.final import RX, radios
    assert radios()[0] > RX * 1.15                            # en la fase 1 el cerco es más grande
    _poner_fuente(play)
    assert f.usadas == ["ENFEN"] and f.fase == 2
    assert _hasta(play, lambda: radios()[0] < RX * 1.12, 4)   # y se cierra con cada fase
    ar = f.arena                                              # la arena empieza a caerse
    assert ar.columnas[2]["estado"] != "entera" and ar.faros[0]["estado"] != "encendido"
    assert ar.columnas[0]["estado"] == "rajada"
    assert _hasta(play, lambda: len([m for m in play.monsters if m.mediano]) == 3, 1)
    play.draw(app().screen)
    for m in [m for m in play.monsters if m.mediano]:
        m.hit(m.hp + 1)
    assert _hasta(play, lambda: f.tigre in play.monsters and f.tigre.rendido, 2)   # se juntan de rodillas
    assert not play.students                                  # en la pelea nadie suelta estudiantes
    _poner_fuente(play)
    t = f.tigre
    assert f.fase == 3 and t.furia and f.estado == "techo" and t not in play.monsters   # se sube al Rectorado
    assert _hasta(play, lambda: f.en_techo and f.minis == 0 and not f.saltos, 9, dibujar=True)
    minis = [m for m in play.monsters if m.mini]
    assert len(minis) == S.FINAL_MINIS and all(m.max_hp < t.max_hp / 3 for m in minis)
    assert any(getattr(m, "del_publico", False) for m in play.monsters)            # el público salta al ring
    assert f.objetivo()[0].startswith("¡Derrota a los refuerzos")
    for m in list(play.monsters):
        m.hit(m.hp + 1)
    assert _hasta(play, lambda: f.estado == "pelea" and t in play.monsters, 4, dibujar=True)   # y baja
    t.ataque = {"tipo": "embestida", "fase": "carga", "t": 0.0, "u": (1.0, 0.0), "pego": False}
    t.x = 1300 + 400
    f._contener()
    assert t.stun > 0 and t.ataque is None and en_cerco(t.x, t.y)          # embestir el cerco lo aturde
    t.stun = 0
    t.hit(t.max_hp)
    _poner_fuente(play)
    assert f.estado == "escapa" and not f.herido              # final normal: las fuentes lo espantan
    assert _hasta(play, lambda: f.estado == "fin", 12, dibujar=True)
    assert not f.en_arena and play.world.arena is None and play.cam is not f.cam_arena
    assert play.dentro is None and not play.monsters and play.students        # de vuelta en el mapa
    play.draw(app().screen)
    p.x, p.y = GOAL
    play.update(1 / 30)
    assert f.estado == "entrada"                              # camina a la puerta, se abre y entra
    assert _hasta(play, lambda: f.puerta > 0.5, 4, dibujar=True)
    assert _hasta(play, lambda: play.dentro is play.cuartos["rectorado"], 4, dibujar=True)


def test_batalla_final_saltar_perder_y_reintentar():
    from game.final import ELIGE
    play = _empty_play()
    p = play.player
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))               # la cinemática se salta
    assert f.estado == "pelea" and f.tigre in play.monsters and f.en_arena
    play.update(1 / 30)
    play.draw(app().screen)
    f.tigre.hit(100)
    p.hp = 0
    play.update(1 / 30)
    assert f.estado == "caido" and not play.ending and f.riendo is f.tigre      # el Tigre se ríe
    play.draw(app().screen)
    play.handle_event(_tecla(pygame.K_RETURN))               # recién cayó: no pasa nada
    assert f.estado == "caido"
    assert _hasta(play, lambda: f.carcajada() is not None, 1, dibujar=True)
    assert f.riendo.speech and f.riendo.speech[0].startswith("¡GUA")
    assert _hasta(play, lambda: f.carcajada() is None, 3, dibujar=True)              # una sola carcajada larga
    assert f.riendo.speech is None or f.riendo.speech[0].startswith("¡GUA")
    assert _hasta(play, lambda: f.t > ELIGE, 2, dibujar=True)
    assert f.intentos == S.FINAL_INTENTOS - 1
    play.handle_event(_tecla(pygame.K_RETURN))               # reintentar: se rebobina la pelea
    assert f.estado == "rebobina"
    play.draw(app().screen)
    assert _hasta(play, lambda: f.estado == "pelea", 3, dibujar=True)
    assert p.hp == p.max_hp and f.tigre.hp == f.tigre.max_hp and not f.usadas
    p.hp = 0
    play.update(1 / 30)
    assert _hasta(play, lambda: f.t > 0.6, 3)
    play.handle_event(_tecla(pygame.K_RETURN))               # ENTER salta la risa
    assert f.estado == "caido" and f.t >= ELIGE - 0.5
    assert _hasta(play, lambda: f.t > ELIGE, 1)
    play.handle_event(_tecla(pygame.K_ESCAPE))               # rendirse: el Tigre gana, directo a su final
    from game.scenes import EndScene
    assert play.ending and play.ending["reason"] == "tigre" and play.stats["tigre"] and not f.en_arena
    assert isinstance(app().scene, EndScene) and app().scene.tigre


def test_batalla_final_tres_intentos_y_de_rodillas_se_levanta():
    from game.final import ELIGE
    play = _empty_play()
    p = play.player
    p.max_hp = p.hp = 1e6
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    t = f.tigre
    t.hit(t.max_hp)
    assert _hasta(play, lambda: f.estado == "rendido", 2)
    play.draw(app().screen)
    assert _hasta(play, lambda: f.estado == "pelea", S.FINAL_RODILLAS + 3)     # no le clavaste nada: se para
    assert t.hp == t.max_hp and not t.rendido and not f.usadas
    f.fase = 2                                                # de rodillas en la fase 2: vuelven los tres
    t.piso = t.max_hp / 3
    t.hit(t.max_hp)
    assert _hasta(play, lambda: f.estado == "rendido", 2)
    f.rodillas = 0.01
    assert _hasta(play, lambda: len([m for m in play.monsters if m.mediano]) == 3, 2)
    f._foto_tribuna()
    antes = len(f.arena.gente)
    assert f._subir_publico(2) == 2 and len(f.arena.gente) == antes - 2          # dos saltan al ring
    assert _hasta(play, lambda: any(getattr(m, "del_publico", False) for m in play.monsters), 3)
    for k in range(S.FINAL_INTENTOS):                         # tres derrotas y se acabó
        p.hp = 0
        play.update(1 / 30)
        assert f.estado == "caido"
        if k < S.FINAL_INTENTOS - 1:
            assert _hasta(play, lambda: f.t > ELIGE, 4)
            play.handle_event(_tecla(pygame.K_RETURN))
            assert _hasta(play, lambda: f.estado == "pelea", 3)
            assert len([m for m in play.monsters if m.mediano]) == 3 or f.tigre in play.monsters
            assert len(f.arena.gente) == antes and not any(getattr(m, "del_publico", False) for m in play.monsters)
    assert _hasta(play, lambda: play.ending, 4)                 # sin intentos: sin preguntar, al final del Tigre
    assert play.ending["reason"] == "tigre"


def _completar_misiones(play):
    play.misiones.bryan_estado, play.misiones.tesista_estado = "ayuda", "listo"
    play.misiones.darcy_estado = "informa"
    play.secreto.estado = "regalo"


def _a_las_teclas(coop=False, vaquita=True):
    play = PlayScene(app(), seed=3, coop=coop)
    play.students.clear()
    play.rumor.seed_t = 1e9
    play.bendicion = play.vaquita_visitada = vaquita          # visitó la tumba: tiene el fallo gratis
    for q in play.jugadores:
        q.max_hp = q.hp = 1e6
    _completar_misiones(play)
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    f.usadas, f.fase = ["ENFEN", "SENAMHI"], 3
    f.tigre.piso = 1.0
    f.tigre.hit(f.tigre.max_hp)
    _poner_fuente(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    assert f.estado == "decide"
    return play, f, f.deci


def _pedida(d, k, accion):
    from game.decisiones import FLECHAS, TECLAS_J1
    if k == 0:
        return next(c for c, v in TECLAS_J1.items() if v == accion)
    if accion in ("izq", "der", "arriba"):
        return next(c for c, v in FLECHAS.items() if v == accion)
    return pygame.key.key_code({"lanzar": S.J2_LANZAR, "usar": S.J2_USAR, "poder": S.J2_PODER}[accion][0])


def _resolver(play, d):
    assert _hasta(play, lambda: d.fase == "pide", 4, dibujar=True)
    play.draw(app().screen)
    if d.paso == "carga":
        for i in range(d.meta):
            play.handle_event(_tecla(_pedida(d, i % d.n, "lanzar")))
    else:
        for k, accion in list(d.pide.items()):
            play.handle_event(_tecla(_pedida(d, k, accion)))
    assert d.fase == "bien", d.paso


def test_final_verdadero_tigre_viral_y_aliados():
    from game.guardado import clave_final
    play = _empty_play()
    p = play.player
    p.max_hp = p.hp = 1e6
    play.misiones.bryan_estado, play.misiones.tesista_estado = "ayuda", "listo"
    play.secreto.estado = "regalo"
    assert not play.misiones.completas                        # falta Darcy
    play.misiones.darcy_estado = "informa"
    play.secreto.estado = "nervioso"
    assert not play.misiones.completas                        # falta el grupo de Rydel
    play.secreto.estado = "regalo"
    assert play.misiones.completas
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    f.usadas, f.fase = ["ENFEN", "SENAMHI"], 3
    t = f.tigre
    t.piso = 1.0
    t.hit(t.max_hp)
    _poner_fuente(play)
    assert f.estado == "viral" and play.app.musica.actual == "supremo"      # suspenso: va a rematarlos
    assert _hasta(play, lambda: f.estado == "decide", 13, dibujar=True)
    assert play.app.musica.actual == "rendirse"                              # entraron los refuerzos
    assert len(f.aliados) == 12 and f.tigre.viral_final                  # 9 + 3 futbolistas de Edy
    d = f.deci
    for paso in ("esquiva", "cubre", "atrapa", "carga", "golpe"):
        assert d.paso == paso
        _resolver(play, d)
        assert _hasta(play, lambda: d.paso != paso or f.estado == "remate", 6, dibujar=True)
        if paso == "carga":                                   # los testimonios completan la espada
            assert d.refuerzo == 1.0 and f.con_espada
    assert f.estado == "remate" and p.dorado > 0 and not d.gratis and f.derrotas == 0   # sin Vaquita, sin fallo gratis
    assert _hasta(play, lambda: f.estado == "fin", 14, dibujar=True)
    assert play.app.musica.actual == "desmentido"                            # cierre que no se repite
    assert not f.en_arena
    play.ganar()
    assert clave_final(True, "rector", play.stats) == "verdadero"


def test_final_secreto_espada_incompleta_y_el_tigre_escapa():
    from game.guardado import clave_final
    play = _empty_play()
    p = play.player
    p.max_hp = p.hp = 1e6
    play.secreto.estado = "regalo"
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    f.usadas, f.fase = ["ENFEN", "SENAMHI"], 3
    f.tigre.piso = 1.0
    f.tigre.hit(f.tigre.max_hp)
    _poner_fuente(play)
    assert f.incompleta and not f.verdadero and f.estado == "levanta"
    assert _hasta(play, lambda: f.estado == "decide", 6, dibujar=True)
    assert sorted({a["rol"] for a in f.aliados}) == ["clase", "willy"] and not f.tigre.viral_final   # Willy y el grupo de Rydel
    d = f.deci
    for paso in ("esquiva", "cubre", "atrapa", "carga", "golpe"):
        _resolver(play, d)
        assert _hasta(play, lambda: d.paso != paso or f.estado == "escapa", 6, dibujar=True)
        assert d.refuerzo == (0.4 if d.i > 3 else 0.0)    # media verdad: el grupo de Rydel y Willy
    assert f.estado == "escapa" and f.herido
    assert _hasta(play, lambda: f.estado == "fin", 12, dibujar=True)
    assert not f.en_arena and not play.monsters and p.dorado == 0
    play.ganar()
    assert clave_final(True, "rector", play.stats) == "secreto"


def test_decisiones_de_a_dos_con_teclas_de_ambos():
    play, f, d = _a_las_teclas(coop=True)
    pidieron = set()
    for paso in ("esquiva", "cubre", "atrapa", "carga", "golpe"):
        assert _hasta(play, lambda: d.fase == "pide", 4)
        pidieron.update(d.pide)
        if paso == "golpe":                                 # uno solo no basta: es a la vez
            play.handle_event(_tecla(_pedida(d, 0, "poder")))
            assert d.fase == "pide"
        _resolver(play, d)
        assert _hasta(play, lambda: d.paso != paso or f.estado == "remate", 6)
    assert pidieron == {0, 1} and f.estado == "remate" and d.gratis


def test_decisiones_un_fallo_gratis_y_el_segundo_gasta_un_intento():
    play, f, d = _a_las_teclas()
    assert _hasta(play, lambda: d.fase == "pide", 4)
    play.handle_event(_tecla(pygame.K_q))                    # equivocada al toque: hay un margen
    assert d.fase == "pide" and d.gratis
    assert _hasta(play, lambda: d.fase != "pide", 4)         # se acaba el tiempo
    assert d.fase == "roza" and not d.gratis and f.derrotas == 0    # se ve el golpe, pero no pasa nada
    assert _hasta(play, lambda: d.i == 1 and d.fase == "pide", 6)
    assert _hasta(play, lambda: d.t > 0.6, 2)
    play.handle_event(_tecla(pygame.K_q))                    # segundo fallo
    assert d.fase == "mal"
    assert _hasta(play, lambda: f.estado == "caido", 4, dibujar=True)
    assert f.derrotas == 1 and f.intentos == S.FINAL_INTENTOS - 1
    _hasta(play, lambda: False, 4, dibujar=True)
    play.handle_event(_tecla(pygame.K_SPACE))                # ESPACIO no decide nada
    assert f.estado == "caido"
    play.handle_event(_tecla(pygame.K_RETURN))
    assert _hasta(play, lambda: f.estado == "decide", 4)
    assert d.i == 0 and not d.gratis and play.player.caido <= 0      # la bendición ya se usó: una vez por partida
    f.derrotas = S.FINAL_INTENTOS - 1                        # último intento: sin reintento de más
    d.gratis = False
    assert _hasta(play, lambda: f.estado == "caido", 8)
    assert _hasta(play, lambda: play.ending is not None, 6)
    assert not play.ending["win"]


def test_decisiones_se_pueden_pausar_y_no_se_saltan():
    play, f, d = _a_las_teclas()
    for tecla in (pygame.K_RETURN, pygame.K_SPACE):
        play.handle_event(_tecla(tecla))
    assert f.estado == "decide" and d.i == 0
    play.handle_event(_tecla(pygame.K_p))
    t = d.t
    play.update(0.5)
    play.draw(app().screen)
    assert play.paused and d.t == t
    play.handle_event(_tecla(pygame.K_p))
    assert not play.paused


def test_espacio_no_salta_las_cinematicas_del_final():
    play = _empty_play()
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_SPACE))
    assert f.estado == "bloqueo"
    play.handle_event(_tecla(pygame.K_RETURN))
    assert f.estado == "pelea"


def test_batalla_final_de_a_dos_en_una_sola_pantalla():
    play = PlayScene(app(), seed=3, coop=True)
    play.students.clear()
    play.rumor.seed_t = 1e9
    p1, p2 = play.jugadores
    p1.max_hp = p1.hp = p2.max_hp = p2.hp = 1e6
    f = _al_final(play)
    assert f.estado == "bloqueo" and play.cam is play.cam_total
    play.draw(app().screen)
    play.handle_event(_tecla(pygame.K_RETURN))
    assert math.hypot(p2.x - 1340, p2.y - 3730) < 60          # Crackpi llegó corriendo
    assert play.cam is f.cam_arena
    play.update(1 / 30)
    play.draw(app().screen)
    f.tigre.hit(f.tigre.max_hp)
    _poner_fuente(play, p2)                                   # Crackpi también reproduce las fuentes
    assert f.usadas == ["ENFEN"]
    p1.caido = p2.caido = 5.0
    play.update(1 / 30)
    assert f.estado == "caido"


def test_tigre_aturdido_columnas_y_pedazos_de_realidad():
    play = _empty_play()
    p = play.player
    p.max_hp = p.hp = 1e6
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    ar, t = f.arena, f.tigre
    assert len(ar.columnas) == 4 and all(c["estado"] == "entera" for c in ar.columnas)
    t.stun = 1.0
    play.draw(app().screen)                                   # se tambalea con estrellas
    assert ar.choque(1472, 3632)                              # embestida contra una columna: se cae
    assert _hasta(play, lambda: ar.columnas[1]["estado"] == "suelo", 2)
    assert play.world.blocked(1520, 3632, 10)                 # tumbada también estorba
    assert not any(play.world.blocked(q.x, q.y, q.radius) for q in play.jugadores)
    f.usadas, f.fase = ["ENFEN", "SENAMHI"], 3                # fase final: caen pedazos de la realidad
    t.piso, t.stun = 1.0, 0.0
    grietas = len(ar.grietas)
    assert _hasta(play, lambda: len(ar.grietas) > grietas + 2, 5, dibujar=True)
    assert ar.rojo > 0.3 and ar.luz < 1.0
    assert f._vida() == S.TIGER_HP * S.FINAL_VIDA * S.SOLO_FINAL_VIDA and f.dano() == S.FINAL_DANO * S.SOLO_FINAL_DANO


def test_la_pantalla_se_rompe_en_pedazos():
    from game.quiebre import Quiebre
    q = Quiebre((640, 360), 0.5, semilla=1)
    surf = pygame.Surface((S.WIDTH, S.HEIGHT))
    surf.fill((80, 120, 90))
    q.update(0.3)
    q.dibujar(surf)                                           # grietas
    assert q.foto is not None and not q.roto
    q.romper()
    assert len(q.trozos) > 40
    for _ in range(20):
        q.update(0.05)
        q.dibujar(surf)
    assert q.vivo
    q.update(0.5)
    assert not q.vivo


def test_penales_con_crackpi():
    from game.minijuegos import Penales
    play = _coop()
    with play._como(play.player2):
        mj = Penales(play, lambda g: None)
    assert mj.crackpi and mj.tecla == "J o K"
    mj.handle_event(_tecla(pygame.K_j))
    assert mj.fase == "altura"
    mj.draw(app().screen)


def test_el_rumor_ya_no_pone_un_tigre_fijo_en_la_puerta():
    play = _empty_play()
    play.player.sources = {"ENFEN", "SENAMHI", "INDECI"}
    play.rumor.update(0.1, 0.3, play.students, play.monsters, play.player, play.world)
    assert not any(m.tiger for m in play.monsters)


def test_globos_no_forman_torres():
    play = _empty_play()
    p = play.player
    p.x, p.y = play.world.nearest_free(800, 1500, 60)
    m = Monster(p.x + 60, p.y, 6)
    m.alive = False
    play.monsters.append(m)
    play._update_monsters(1 / 60, p)
    libres = [st for st in play.students if st.speech]
    assert len(libres) == 1                               # de 6 liberados sólo grita uno
    surf = pygame.Surface((S.WIDTH, S.HEIGHT))
    ocupados = []
    from game import ui
    dibujados = [ui.bubble(surf, play.fonts, "¡Era fake!", 400, 400, "curado", ocupados=ocupados) for _ in range(10)]
    assert sum(1 for b in dibujados if b) <= 2            # en el mismo punto: como mucho 2, nunca una torre


def test_menu_dibuja_iconos_animados_en_cada_pantalla():
    from game.menu import TitleScene
    a = app()
    t = TitleScene(a)
    a.scene = t
    for pantalla in ("principal", "modo", "dificultad", "susti", "opciones"):
        t.ir(pantalla)
        for i in range(len(t.opciones())):
            t.sel = i
            t.update(0.1)
            t.draw(a.screen)


def test_menu_chais_reacciona_y_el_j2_llega_a_acompanar():
    from game.menu import TitleScene
    a = app()
    t = TitleScene(a)
    a.scene = t
    t.ir("modo")
    t.sel = [o[0] for o in t.opciones()].index("pata")
    for _ in range(60):
        t.update(1 / 30)
    assert abs(t._p2_x - (S.WIDTH - 210)) < 3 and t._p2_llego is not None
    t.draw(a.screen)
    t.sel = 0
    for _ in range(60):
        t.update(1 / 30)
    assert t._p2_x > S.WIDTH
    t.ir("principal")
    assert t.opciones()[1][0] == "susti"
    img, globo, extra = t._chais_menu()
    t.sel = 1
    img, globo, extra = t._chais_menu()
    assert extra and extra[0] == "tiembla"
    t.ir("susti")
    assert t.opciones()[1][1] == "Clásico"


def test_tigres_medianos_atacan_al_toque_y_seguido():
    play = _empty_play()
    p = play.player
    p.x, p.y = play.world.nearest_free(800, 1500, 60)
    p.max_hp = p.hp = 1e9
    t = Monster(p.x, p.y - 120, 6, tiger=True)
    play.monsters.append(t)
    t.hit(S.TIGER_HP / 2 + 5)
    play.update(1 / 60)
    med = [m for m in play.monsters if m.tiger]
    assert all(m.caza for m in med)
    atacaron, cuenta, antes = set(), 0, {id(m): None for m in med}
    for k in range(int(6 * 60)):
        play.update(1 / 60)
        for m in med:
            if m.ataque and antes[id(m)] is None:
                cuenta += 1
                if k < 60:
                    atacaron.add(m.mediano)
            antes[id(m)] = m.ataque
    assert len(atacaron) >= 2 and cuenta >= 5             # en el primer segundo ya atacan, y no paran


def _coop():
    play = PlayScene(app(), seed=3, coop=True)
    app().scene = play
    return play


def test_coop_pantalla_dividida_y_fuentes_compartidas():
    play = _coop()
    p1, p2 = play.player, play.player2
    assert play.cam.w == play.cam2.w == S.WIDTH // 2 and play.dentro is None   # sin aula: directo al campus
    assert p2.sources is p1.sources and p2.pj == "crackpi"
    p1.sources.add("ENFEN")
    assert "ENFEN" in p2.sources
    p2.x, p2.y = play.world.nearest_free(p1.x + 400, p1.y, 20)
    play.monsters.append(Monster(p2.x + 120, p2.y, 3))
    p2.ammo = 5
    play.handle_event(_tecla(pygame.K_j))                  # dispara el J2
    assert p2.ammo == 4 and math.hypot(play.planchas[-1].x - p2.x, play.planchas[-1].y - p2.y) < 30
    assert play._objetivo(play.monsters[0]) is p2
    for _ in range(30):
        play.update(1 / 30)
    play.draw(app().screen)


def test_coop_caido_se_despierta_y_solo_pierden_si_caen_los_dos():
    play = _coop()
    p1, p2 = play.player, play.player2
    p2.x, p2.y = play.world.nearest_free(p1.x + 500, p1.y, 20)
    p2.hp = 0
    play.update(1 / 30)
    assert p2.caido > 0 and not play.ending
    m = Monster(p2.x + 20, p2.y, 3)
    play.monsters.append(m)
    assert play._objetivo(m) is p1                              # al rendido no lo persiguen
    p1.x, p1.y = p2.x - 40, p2.y
    for _ in range(int(S.COOP_REVIVIR / 4 * 30) + 10):
        play.update(1 / 30)
        if p2.caido <= 0:
            break
    assert p2.caido <= 0 and p2.hp > 0                          # con su pata al lado despierta rápido
    p1.hp = p2.hp = 0
    play.update(1 / 30)
    play.update(1 / 30)
    assert play.ending and play.ending["reason"] == "desmayo"


def test_coop_el_j2_tambien_puede_entregar_las_fuentes():
    from game.world import GOAL
    play = _coop()
    p2 = play.player2
    p2.sources.update({"ENFEN", "SENAMHI", "INDECI"})
    p2.x, p2.y = GOAL
    play._check_goal()
    assert not play.ending                                   # antes hay que vencer al Tigre
    play.final.estado = "fin"
    play._check_goal()
    assert play.final.estado == "entrada" and play.final.quienes == [p2, play.player]   # Chais llega corriendo
    assert math.hypot(play.player.x - GOAL[0], play.player.y - GOAL[1]) < 320
    assert play.cam is play.cam_total
    _con_el_rector(play)


def _con_el_rector(play):
    """Cooperativo: cruzan la puerta, adentro se acercan al rector y quien tiene las fuentes se las entrega."""
    assert _hasta(play, lambda: play.dentro is play.cuartos["rectorado"], 7, dibujar=True)
    assert play.cam is play.cam_total and not play.ending
    r = play.dentro.rector
    p2 = play.player2
    p2.x, p2.y = r.x, r.y + 70
    assert _hasta(play, lambda: play.dentro.entrega, 1) and not play.dialogo
    play.draw(app().screen)
    assert _hasta(play, lambda: play.ending, 5)
    assert play.ending["win"]


def test_coop_si_llegan_los_dos_entran_juntos():
    from game.world import GOAL
    play = _coop()
    p1, p2 = play.jugadores
    p2.sources.update({"ENFEN", "SENAMHI", "INDECI"})
    play.final.estado = "fin"
    p1.x, p1.y = play.world.nearest_free(GOAL[0] - 120, GOAL[1] + 90, p1.radius)
    p2.x, p2.y = GOAL
    play._check_goal()
    assert play.final.quienes == [p2, p1]
    assert _hasta(play, lambda: p1.alfa < 255 and p2.alfa < 255, 6, dibujar=True)   # cruzan la puerta
    _con_el_rector(play)


def test_coop_empieza_con_la_prueba_de_teclado():
    from game.coop import PruebaTecladoScene
    a = app()
    a.modo = "pata"
    try:
        a.start_game()
        assert isinstance(a.scene, PruebaTecladoScene)
        a.scene.update(0.1)
        a.scene.draw(a.screen)
        a.scene.handle_event(_tecla(pygame.K_RETURN))
        assert isinstance(a.scene, PlayScene) and a.scene.coop
        a.start_game(prueba=False)
        assert isinstance(a.scene, PlayScene) and a.scene.coop
    finally:
        a.modo = "solo"


def test_coop_aula_compartida_y_al_salir_se_divide():
    play = PlayScene(app(), seed=3, coop=True, en_aula=True)
    app().scene = play
    p1, p2 = play.player, play.player2
    assert play.dentro and play.dentro.nombre == "aula" and play.cam.w == S.WIDTH    # juntos: una sola pantalla
    assert abs(p2.y - p1.y) < 5 and p2.x != p1.x
    play.draw(app().screen)
    play.salir()
    assert play.dentro is None and play.cam.w == S.WIDTH // 2
    assert math.hypot(p1.x - p2.x, p1.y - p2.y) < 120
    play.draw(app().screen)


def test_coop_crackpi_interactua_y_pasa_planchas():
    play = _coop()
    p1, p2 = play.player, play.player2
    p2.x, p2.y = POI["copiadora"][0] + 10, POI["copiadora"][1]
    p2.ammo = 0
    play.handle_event(_tecla(pygame.K_k))
    assert p2.ammo == 12                                         # usó la fotocopiadora
    p2.x, p2.y = play.world.nearest_free(800, 1500, 20)
    p1.x, p1.y = p2.x + 30, p2.y
    p1.ammo, p2.ammo = 12, 0
    play.update(1 / 60)
    assert play.interact and play.interact[1] == "pasar"
    play.do_interact()
    assert (p1.ammo, p2.ammo) == (7, 5)


def test_susti_cooperativo_de_a_dos():
    from game.susti import SustiScene
    a = app()
    s = SustiScene(a, "meta", seed=3, jugadores=2)
    a.scene = s
    s.listos, s.guia = S.SUSTI_LISTOS + 1, 0.0
    p1, p2 = s.player, s.player2
    assert s.coop and s.meta == 300 and s.mult_jefe == S.COOP_JEFES
    for _ in range(60 * 6):
        s.update(1 / 60)
    s.draw(a.screen)
    s.balas.append({"x": p2.x + 5, "y": p2.y, "vx": 0, "vy": 0, "t": 0.0})
    hp = p2.hp
    s._peligros(1 / 60)
    assert p2.hp < hp                                            # los peligros también le pegan al J2
    s.formularios.append({"x": p2.x, "y": p2.y, "t": 0.0})
    s._formularios(0)
    assert id(p2) in s.elecciones and not s.eleccion             # el J2 recoge y elige en su mitad
    s.elecciones.clear()
    p1.hp = p2.hp = 0
    s.update(1 / 60)
    s.update(1 / 60)
    assert s.ending and s.resultado["causa"] == "sueño"
    a.guardado.record_meta = 0


def test_menu_crackpi_se_queda_en_dificultad_y_en_susti_de_a_dos():
    from game.menu import TitleScene
    a = app()
    t = TitleScene(a)
    a.scene = t
    t.ir("modo")
    t.elegir(t.opciones()[1])                                    # Con tu Capichais
    assert t.pantalla == "dificultad"
    for _ in range(60):
        t.update(1 / 30)
    assert t._p2_x < S.WIDTH                                     # sigue al lado de Chais
    t.ir("susti")
    for _ in range(60):
        t.update(1 / 30)
    assert t._p2_x > S.WIDTH                                     # en SUSTI de a uno, se va
    t.sel = 0
    t.elegir(t.opciones()[0])                                    # Jugadores: 2
    for _ in range(60):
        t.update(1 / 30)
    assert t.susti_jugadores == 2 and t._p2_x < S.WIDTH
    t.draw(a.screen)


def test_coop_crackpi_verdad_manchas_y_recompensas_para_quien_actua():
    play = _coop()
    p1, p2 = play.player, play.player2
    play.gain_source("SENAMHI")
    assert p1.wave_charges == p2.wave_charges == 1               # la verdad se carga para los dos
    p2.x, p2.y = play.world.nearest_free(800, 1500, 20)
    st = Student(p2.x + 40, p2.y, 0, play.rnd)
    st.believe()
    play.students.append(st)
    play.handle_event(_tecla(pygame.K_l))                   # Crackpi revela la verdad
    assert p2.wave_charges == 0 and p1.wave_charges == 1 and st.state != BELIEVER
    play.manchas.x, play.manchas.y = p2.x + 20, p2.y
    play.handle_event(_tecla(pygame.K_k))                   # Crackpi llama a Manchas
    assert play.manchas.following and play.manchas.dueno is p2
    for _ in range(90):
        play.update(1 / 30)
    assert math.hypot(play.manchas.x - p2.x, play.manchas.y - p2.y) < math.hypot(play.manchas.x - p1.x,
                                                                                    play.manchas.y - p1.y)
    regalo = lambda: setattr(play.player, "ammo", 99)
    with play._como(p2):
        play.hablar("Prueba", ["chais"], ["hola"], al_cerrar=regalo)
    play.dialogo.cerrar()
    assert p2.ammo == 99 and p1.ammo != 99                       # lo que se entrega al final es para Crackpi


def test_susti_de_a_dos_cada_uno_duerme_con_sus_poses():
    from game.susti import SustiFinScene, SustiScene
    a = app()
    s = SustiScene(a, "meta", seed=2, jugadores=2)
    a.scene = s
    s.guia, s.listos = 0, 9
    s.player.hp = s.player2.hp = 0
    for _ in range(80):
        s.update(1 / 30)
    s.draw(a.screen)
    assert s.ending and len(s._rects_sueno) == 2
    f = SustiFinScene(a, dict(s.resultado))
    assert f.fondo.dos
    f.update(2)
    f.draw(a.screen)
    a.guardado.record_meta = 0


def test_susti_crackpi_modo_capibara_y_barras_propias():
    from game.susti import SustiScene
    a = app()
    s = SustiScene(a, "meta", seed=3, jugadores=2)
    a.scene = s
    s.guia, s.listos = 0, 9
    p1, p2 = s.player, s.player2
    p2.x, p2.y = 1050, 750
    m = Monster(p2.x + 200, p2.y, 3)
    s.monsters = [m]
    m.ultimo = p2
    m.alive = False
    s._update_monsters(1 / 60, p1)
    assert p2.capi_barra > 0 and s.amanecida == 0             # la derrota llena la barra de quien la hizo
    p2.capi_barra = 1.0
    s.handle_event(_tecla(pygame.K_l))
    assert p2.capi_trans > 0 and p2.capi_barra == 0 and p2.speech[0] == "¡OÑOOO!"
    s.draw(a.screen)
    p2.capi_trans = 0
    hp = p2.hp
    p2.damage(50)
    assert p2.hp == hp                                         # el capibara es intocable
    cerca = Monster(p2.x + 60, p2.y, 5)
    lejos = Monster(p2.x + 400, p2.y, 5)
    s.monsters = [cerca, lejos]
    s.aparece_t = 1e9
    s.handle_event(_tecla(pygame.K_j))                         # pisotón: salta...
    assert p2.capi_salto > 0 and cerca.hp == cerca.max_hp
    s.draw(a.screen)
    for _ in range(int(S.CAPI_SALTO * 60) + 8):
        s.update(1 / 60)
    assert cerca.hp < cerca.max_hp and lejos.hp == lejos.max_hp and s.pisotones   # ...y aplasta al caer
    s.draw(a.screen)
    s.amanece, p2.capi, p2.ammo, p2.shoot_cd = 5, 0, 0, 0
    s.handle_event(_tecla(pygame.K_j))
    assert not s.planchas                                       # la AMANECIDA es sólo de Chais


def test_susti_de_a_dos_mejoras_individuales_en_su_mitad():
    from game.susti import SustiScene
    from game.susti_mejoras import PROPIAS, EQUIPO
    a = app()
    s = SustiScene(a, "meta", seed=5, jugadores=2)
    a.scene = s
    s.guia, s.listos = 0, 9
    p1, p2 = s.player, s.player2
    p2.x, p2.y = p1.x + 300, p1.y
    for _ in range(20):                                          # cada uno recibe sólo sus mejoras propias
        assert not any(PROPIAS.get(k) == "chais" for k in p2.mejoras.ofrecer("crackpi"))
        assert not any(PROPIAS.get(k) == "crackpi" for k in p1.mejoras.ofrecer("chais"))
    s.formularios.append({"x": p2.x, "y": p2.y, "t": 0.0})
    s._formularios(0)
    e = s.elecciones[id(p2)]
    assert s._quieto(p2) and not s._quieto(p1) and not s.eleccion
    m = Monster(p2.x + 30, p2.y, 3)
    s.monsters, s.aparece_t = [m], 1e9
    assert s._objetivo(m) is p1                                  # nadie persigue al que está en su burbuja
    x, mult = p2.x, s.mult
    s.move_vector2 = lambda: (1, 0)
    s.update(1 / 60)
    hp = p2.hp
    p2.damage(40)
    assert p2.x == x and p2.hp == hp                             # quieto e intocable
    s.draw(a.screen)
    e.t = 1.0
    s.handle_event(_tecla(pygame.K_RIGHT))
    elegida = e.oferta[e.sel]
    s.handle_event(_tecla(pygame.K_k))
    assert not s._quieto(p2) and p2.mejoras[elegida] == 1
    assert p1.mejoras[elegida] == (1 if elegida in EQUIPO else 0)   # las de equipo cuentan para los dos
    assert abs(s.mult - (mult + S.MEJORA_VIDA)) < 1e-9           # los monstruos se adaptan
    s.formularios.append({"x": p1.x, "y": p1.y, "t": 0.0})
    s._formularios(0)
    assert s._quieto(p1)
    for _ in range(int(S.ELECCION_TIEMPO * 60) + 5):             # si no elige, se toma una sola
        s.update(1 / 60)
    assert not s._quieto(p1)
    max_ammo = S.PLAYER_MAX_AMMO
    p1.ammo = p2.ammo = 0
    try:
        p2.mejoras.aplicar("mochila", s, p2)
        assert p1.ammo == p2.ammo == 10 and p1.mejoras["mochila"] == p2.mejoras["mochila"] == 1
    finally:
        S.PLAYER_MAX_AMMO = max_ammo


def test_susti_mejoras_propias_de_chais_y_crackpi():
    from game.susti import SustiScene
    a = app()
    s = SustiScene(a, "meta", seed=6, jugadores=2)
    a.scene = s
    s.guia, s.listos = 0, 9
    p1, p2 = s.player, s.player2
    p1.mejoras.nivel["amanecida_larga"] = 1
    p1.mejoras.nivel["segundo_aire"] = 1
    p1.hp = 30
    s.amanecida = 1.0
    s.handle_event(_tecla(pygame.K_q))
    assert s.amanece == S.AMANECIDA_DUR + 2 and p1.hp == 55
    p2.mejoras.nivel["capi_terco"] = 1
    p2.mejoras.nivel["capi_grande"] = 1
    p2.capi_barra = 1.0
    s.handle_event(_tecla(pygame.K_l))
    assert p2.capi == S.CAPI_DUR + 2 + S.CAPI_TRANS
    p2.capi_trans = 0
    borde = Monster(p2.x + S.CAPI_RADIO + 20, p2.y, 5)
    s.monsters, s.aparece_t = [borde], 1e9
    s.handle_event(_tecla(pygame.K_j))
    for _ in range(int(S.CAPI_SALTO * 60) + 8):
        s.update(1 / 60)
    assert borde.hp < borde.max_hp                               # el capibara grande llega más lejos


def test_susti_reloj_mas_apretado_y_jefes_segun_jugadores():
    from game.susti import SustiScene
    s = _susti()
    s.reloj = 50
    s._reloj(1.0)
    assert abs(s.reloj - (50 - S.SUSTI_RELOJ_VEL)) < 1e-6           # el reloj corre un poco más rápido
    assert S.TIGER_HP == 1000                                         # el Tigre es el más duro
    d = SustiScene(app(), "meta", seed=3, jugadores=2)
    d.students, d.monsters = [], []
    d.listos, d.guia = S.SUSTI_LISTOS + 1, 0.0
    d.reloj = 10
    _matar(d, 1)
    assert abs(d.reloj - (10 + round(S.SUSTI_TIEMPO_KILL * S.COOP_TIEMPO_KILL, 1))) < 1e-6
    i = SustiScene(app(), "infinito", seed=3, jugadores=2)
    assert i.pendientes[0][1] == 2 * S.SUSTI_JEFE_CADA               # de a dos, jefes cada 70


def test_trilero_de_darcy_sigue_la_carta_y_reparte_la_verdad():
    from game.misiones import DARCY_POS
    from game.minijuegos import RONDAS, Trilero
    play = PlayScene(app(), seed=3)
    play.rumor.seed_t = 1e9
    p = play.player
    p.x, p.y = DARCY_POS[0] - 40, DARCY_POS[1]
    play.update(1 / 60)
    assert play.interact[1] == "darcy"
    play.do_interact()
    _charlar(play)
    mj = play.minijuego
    assert isinstance(mj, Trilero)
    for ronda in range(len(RONDAS)):
        assert _hasta(play, lambda: mj.fase == "elige", 8, dibujar=True)
        if ronda == 0:                                      # un fallo no hace perder: repite la ronda
            mal = next(s for s in range(3) if mj._carta_en(s) is not mj.real)
            mj.elegir(mal)
            assert _hasta(play, lambda: mj.fase == "elige", 8)
        mj.elegir(mj.real["slot"])
        play.draw(app().screen)
    _terminar_minijuego(play)
    assert play.misiones.darcy_estado == "informa" and play.misiones.oyentes
    assert all(s.believe() is False for s in play.misiones.oyentes)


def test_trilero_perdido_da_revancha():
    from game.minijuegos import FALLOS, Trilero
    play = _empty_play()
    res = []
    mj = Trilero(play, res.append)
    play.jugar(mj)
    for _ in range(FALLOS + 1):
        assert _hasta(play, lambda: mj.fase == "elige", 8)
        mj.elegir(next(s for s in range(3) if mj._carta_en(s) is not mj.real))
    for _ in range(300):
        play.update(1 / 60)
    assert res == [False] and play.minijuego is None


def test_eleccion_de_personaje_bloqueados_y_de_a_dos():
    from game.elegir import ORDEN, ElegirScene
    from game.susti import SustiScene
    a = app()
    a.guardado.personajes = set()
    e = ElegirScene(a, "meta", 2)
    a.scene = e
    e.cursor[0] = ORDEN.index("darcy")
    e.handle_event(_tecla(pygame.K_e))
    assert not e.listo[0] and e.aviso                        # Darcy bloqueado: hay que ganarle el trilero
    a.guardado.personajes = {"darcy", "willy", "edy"}
    e = ElegirScene(a, "meta", 2)
    a.scene = e
    e.cursor = [ORDEN.index("willy"), ORDEN.index("willy")]
    e.handle_event(_tecla(pygame.K_e))
    e.handle_event(_tecla(pygame.K_k))
    assert e.listo == [True, False]                          # no pueden repetir
    e.handle_event(_tecla(pygame.K_RIGHT))
    e.handle_event(_tecla(pygame.K_k))
    e.update(1 / 30)
    e.handle_event(_tecla(pygame.K_k))                       # J2 se arrepiente antes de empezar
    assert e.listo == [True, False] and e.cuenta is None
    e.draw(a.screen)
    e.handle_event(_tecla(pygame.K_k))
    e.draw(a.screen)
    for _ in range(80):
        e.update(1 / 30)
    s = a.scene
    assert isinstance(s, SustiScene) and [q.pj for q in s.jugadores] == ["willy", "edy"]
    a.guardado.personajes = set()


def _susti_listo(pjs):
    from game.susti import SustiScene
    s = SustiScene(app(), "meta", seed=3, jugadores=len(pjs), personajes=pjs)
    s.guia, s.listos = 0.0, 99.0
    s.aparece_t = 1e9
    s.monsters.clear()
    return s


def test_poderes_de_willy_edy_y_darcy_en_susti():
    s = _susti_listo(("willy", "edy"))
    w, e = s.jugadores
    for q in (w, e):
        q.capi_barra = 1.0
    s.usar_poder(w)
    g = s.secreto.ayudantes
    assert w.poder_t > 0 and len(g) == 3 and sum(a.jefe is e for a in g) == 1    # uno apoya a su pata
    ms = [Monster(w.x + 200 + i * 60, w.y + 40, 2) for i in range(3)]
    s.monsters += ms
    for _ in range(90):
        s.update(1 / 30)
    assert any(getattr(pl, "dueno", None) is w for pl in s.planchas) or any(m.hp < m.max_hp for m in ms)
    assert all(a.estado == "apoya" for a in g)
    s.monsters.clear()
    s.usar_poder(e)
    ammo = e.ammo
    with s._como(e):
        s.shoot(target=(e.x + 200, e.y))
    assert s.planchas[-1].pelota and e.ammo == ammo
    ms = [Monster(e.x + 150 + i * 70, e.y - 60, 2) for i in range(4)]
    for m in ms:
        m.stun = 99
    s.monsters += ms
    for _ in range(60):
        s.update(1 / 30)
        s.draw(app().screen)
    assert sum(m.hp < m.max_hp or m not in s.monsters for m in ms) >= 3        # llovieron goles
    for _ in range(int(S.WILLY_DUR * 30)):
        s.update(1 / 30)
    assert not s.secreto.ayudantes and w.poder_t == 0                          # el grupo se fue
    d = _susti_listo(("darcy",))
    p = d.player
    p.capi_barra = 1.0
    d.usar_poder(p)
    for _ in range(int(S.DARCY_DUR * 30) + 3):
        d.update(1 / 30)
        assert len(d.secreto.cajas) <= 1
        if d.secreto.cajas and len(d.secreto.abiertas) == 1:
            d.draw(app().screen)
    assert len(d.secreto.abiertas) >= 4 and p.poder_t == 0
    d.draw(app().screen)


def test_carga_del_poder_por_personaje():
    s = _susti_listo(("darcy", "chais"))
    d, c = s.jugadores
    m = Monster(d.x + 50, d.y, 2)
    m.ultimo = d
    s.monsters.append(m)
    m.hit(m.hp + 1)
    s.update(1 / 30)
    assert d.capi_barra > 0 and s.amanecida == 0                # carga la barra de quien lo derrotó
    m2 = Monster(c.x + 50, c.y, 2)
    m2.ultimo = c
    s.monsters.append(m2)
    m2.hit(m2.hp + 1)
    for _ in range(10):                                        # pasa la pausa de impacto
        s.update(1 / 30)
    assert s.amanecida > 0                                     # Chais (aunque sea J2) carga la AMANECIDA
    s.amanecida = 1.0
    s.usar_poder(c)
    assert s.amanece > 0 and s.chais_q is c
    s.draw(app().screen)


def test_demo_de_poder_derrota_monstruos_y_reinicia():
    from game.demo_poder import CICLO, DemoPoder
    from game.elegir import ORDEN
    a = app()
    for pj in ORDEN:
        d = DemoPoder(a.sprites, pj, 600, 322)
        for _ in range(int(CICLO * 60) - 2):
            d.update(1 / 60)
        muertos = d.derrotados
        d.draw(a.screen, pygame.Rect(640, 104, 600, 322), a.sprites.de(pj)[0])
        assert muertos >= 3, pj
        d.update(0.1)
        assert d.u < 1.0 and len(d.monstruos) == 4


def test_mejoras_propias_de_willy_edy_y_darcy():
    from game.susti_mejoras import PROPIAS
    s = _susti_listo(("willy", "edy"))
    w, e = s.jugadores
    for q, pj in ((w, "willy"), (e, "edy")):
        for _ in range(20):
            oferta = q.mejoras.ofrecer(q.pj)
            assert all(PROPIAS.get(k, pj) == pj for k in oferta)
    w.mejoras.nivel["grupo_grande"] = 2
    e.mejoras.nivel["golazo_largo"] = 1
    w.capi_barra = e.capi_barra = 1.0
    s.usar_poder(w)
    s.usar_poder(e)
    assert len(s.secreto.ayudantes) == 5 and e.poder_max == S.EDY_DUR + 2
    d = _susti_listo(("darcy",))
    p = d.player
    p.mejoras.nivel["mecha_corta"] = 1
    p.capi_barra = 1.0
    d.usar_poder(p)
    d.update(1 / 30)
    assert d.secreto.cajas and d.secreto.cajas[0]["mecha"] < S.DARCY_MECHA


def test_calificacion_de_susti_y_mejor_nota():
    from game.guardado import Guardado
    from game.susti import calificar
    base = {"modo": "meta", "gano": True, "meta": 150, "tiempo": 176.0, "jugadores": 1}
    assert calificar(dict(base, puntos=52000)) == "S+"
    assert calificar(dict(base, puntos=30120)) == "S"
    assert calificar(dict(base, gano=False, puntos=90000)) == "A"           # sin ganar, como mucho A
    assert calificar(dict(base, gano=False, puntos=4000)) == "D"
    g = Guardado(None)
    assert g.nota("meta", "B") and not g.nota("meta", "C") and g.nota("meta", "S")
    assert g.notas == {"meta": "S"}


def test_figuritas_de_mejoras_y_efecto_del_hey_fit():
    from game import iconos
    from game.susti_mejoras import MEJORAS
    assert set(MEJORAS) <= set(iconos.DIBUJOS)
    s = _susti_listo(("chais",))
    p = s.player
    p.hp = 40
    s.tomar_heyfit(p)
    assert p.hp > 40 and p.boost_t > 0 and any(e["type"] == "heyfit" for e in s.effects)
    for _ in range(60):
        s.update(1 / 30)
        s.draw(app().screen)
    assert not any(e["type"] == "heyfit" for e in s.effects)


def test_montoya_va_por_el_jugador_mas_cercano_en_coop():
    from game.eventos import Reportero
    s = PlayScene(app(), seed=3, coop=True)
    a, b = s.jugadores
    ev = s.eventos
    b.x, b.y = s.world.nearest_free(a.x + 700, a.y)
    ev.montoya = Reportero(b.x + 30, b.y)
    ev._montoya(1 / 30)
    assert ev.objetivo is b and ev.entrevista and s.player is a
    cargas = (a.wave_charges, b.wave_charges)
    ev.responder(ev.entrevista["ok"])
    assert (a.wave_charges, b.wave_charges) == (cargas[0], cargas[1] + 1)


def test_a_las_2_aparece_el_megafono_y_no_el_tigre():
    from game.megafono import MegafonoCampana
    for coop in (False, True):
        play = PlayScene(app(), seed=3, coop=coop)
        play.monsters.clear()
        play.rumor.update(0.1, 0.7, play.students, play.monsters, play.player, play.world)
        play._handle_rumor_events()
        m = play.monsters[-1]
        assert isinstance(m, MegafonoCampana) and not any(x.tiger for x in play.monsters)
        assert m.max_hp == S.CAMP_MEGA_HP * (1.4 if coop else 1.0)
    play.monsters = [m]
    q = play.jugadores[1]
    q.x, q.y = m.x + 100, m.y
    vida, sitio = q.hp, (m.x, m.y)
    for _ in range(90):
        play._procesar_monstruo(m, 1 / 30, q)
    assert q.hp < vida and (m.x, m.y) == sitio                 # grita pero no camina
    pickups = len(play.pickups)
    m.hit(10 ** 6)
    play._monster_defeated(m)
    assert [k.kind for k in play.pickups[pickups:]] == ["planchas", "heyfit"]


def test_las_columnas_cubren_de_la_onda_del_rugido():
    play = _empty_play()
    p = play.player
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    c = f.arena.columnas[0]
    for dx, cubierto in ((60, True), (0, False)):
        p.x, p.y = c["x"] + dx, c["y"] if dx else c["y"] + 130
        p.hp, p.invul = p.max_hp, 0.0
        ox, oy = (c["x"] - 80, c["y"]) if dx else (c["x"] - 80, p.y)
        play.effects = [{"type": "rugido", "x": ox, "y": oy, "t": 0.0, "pego": False, "k": 1.0}]
        for i in range(30):
            play.effects[0]["t"] = i / 30
            play._ondas_rugido()
            if play.effects[0]["pego"]:
                break
        assert (p.hp == p.max_hp) == cubierto


def test_cada_reintento_de_la_batalla_da_una_carga_de_verdad():
    play = _empty_play()
    p = play.player
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    for antes in (2, 0):
        p.wave_charges = antes
        f.reintentar()
        assert p.wave_charges == antes + 1


def test_grupo_de_willy_toma_heyfit_y_camina_sin_trabarse():
    s = _susti_listo(("willy",))
    w = s.player
    w.max_hp = w.hp = 1e6
    w.capi_barra = 1.0
    s.usar_poder(w)
    g = s.secreto.ayudantes
    assert _hasta(s, lambda: all(a.estado == "bebe" for a in g), 2, dibujar=True)
    assert not s.planchas and all(a.bebe is not None for a in g)       # primero toman
    s.draw(app().screen)
    assert _hasta(s, lambda: all(a.estado == "apoya" for a in g), 2)
    assert all(a.bebe is None for a in g)
    s.move_vector = lambda: (-1, 0)
    _hasta(s, lambda: False, 0.6)
    cambios, antes = 0, [a.andando for a in g]
    for _ in range(30):
        s.update(1 / 30)
        ahora = [a.andando for a in g]
        cambios += sum(x != y for x, y in zip(antes, ahora))
        antes = ahora
    assert cambios <= 1                                              # caminan seguido, sin frenar y arrancar
    assert all(math.hypot(a.x - w.x, a.y - w.y) < 200 for a in g)


def test_edy_patea_con_animacion_en_campana_y_susti():
    from game.susti import SustiScene
    play = _empty_play()
    p = play.player
    p.max_hp = p.hp = 1e6
    play.misiones.bryan_estado, play.misiones.bryan_cd = "ayuda", 0
    play.monsters = [Monster(p.x + 260, p.y, 3)]
    assert _hasta(play, lambda: play.misiones.ayuda and play.misiones.ayuda.patada is not None, 3, dibujar=True)
    b = play.misiones.ayuda
    assert b.patada < 0 and not play.misiones.pelotas             # primero toma impulso
    assert _hasta(play, lambda: play.misiones.pelotas, 1, dibujar=True)
    assert _hasta(play, lambda: b.patada is None, 1, dibujar=True)
    s = SustiScene(app(), "meta", seed=3, personajes=["edy"])
    q = s.player
    s.listos, s.guia, q.poder_t = S.SUSTI_LISTOS, 0.0, 5.0
    s.shoot((q.x + 200, q.y))
    assert q.patada == 0.0
    s.draw(app().screen)


def test_trilero_darcy_reacciona_segun_aciertes_o_falles():
    from game.minijuegos import GANA, PIERDE, Trilero
    play = _empty_play()
    mj = Trilero(play, lambda g: None)
    for acierta in (True, False):
        while mj.fase != "elige":
            mj.update(1 / 30)
        slot = next(c["slot"] for c in mj.cartas if (c["tipo"] == "real") == acierta)
        mj.elegir(slot)
        assert mj.reaccion[0] is acierta and mj.reaccion[2] in (GANA if acierta else PIERDE)
        for _ in range(20):
            mj.update(1 / 30)
            mj.draw(app().screen)


def test_fallo_gratis_se_ve_en_cada_paso_y_la_escena_sigue():
    for k in range(5):
        play, f, d = _a_las_teclas(coop=True)
        while d.i < k:
            _resolver(play, d)
            i = d.i
            assert _hasta(play, lambda: d.i == i + 1, 8)
        assert _hasta(play, lambda: d.fase == "roza", 8, dibujar=True)        # se le pasó el tiempo
        siguiente = (lambda: d.i == k + 1) if k < 2 else (lambda: d.fase == "bien")
        assert _hasta(play, siguiente, 4, dibujar=True) and f.derrotas == 0 and not d.gratis


def test_coop_cada_uno_ve_su_mision_mas_cercana():
    from game.misiones import BRYAN_POS, DARCY_POS
    play = PlayScene(app(), seed=3, coop=True)
    play.students.clear()
    play.rumor.seed_t = 1e9
    c, k = play.jugadores
    c.x, c.y = BRYAN_POS[0] - 200, BRYAN_POS[1] + 100
    k.x, k.y = DARCY_POS[0] + 150, DARCY_POS[1] - 200
    play.time = play.unlock_time("ENFEN") + 20
    for q in play.jugadores:
        q.sources = {"SENAMHI", "ENFEN"}
    obj, _, _, partes = play._objetivo_de_a_dos()
    assert "ayuden" in obj and [m["clave"] for _, m in partes] == ["edy", "darcy"]
    k.x, k.y = c.x + 60, c.y                                  # juntos: una sola sugerencia
    assert play._objetivo_de_a_dos()[3] is None
    play.draw(app().screen)


def test_tigre_no_se_ve_mareado_al_empezar_la_pelea():
    play = _empty_play()
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    t = f.tigre
    assert t.espera > 0 and t.stun <= 0.25                     # quieto un momento, pero no aturdido
    for nombre in ("risa", "ruge", "embiste", "garra", "sentado_mareado"):
        assert app().sprites.tiger_poses[nombre]["frente"][0].get_size() == app().sprites.tiger["frente"][0].get_size()


def test_verdadero_pelota_de_edy_corta_el_zarpazo_y_la_gente_ayuda():
    from game import final as F
    play = _empty_play()
    for q in play.jugadores:
        q.max_hp = q.hp = 1e6
    _completar_misiones(play)
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    f.usadas, f.fase = ["ENFEN", "SENAMHI"], 3
    f.tigre.piso = 1.0
    f.tigre.hit(f.tigre.max_hp)
    _poner_fuente(play)
    assert f.estado == "viral"
    t, p = f.tigre, play.player
    assert _hasta(play, lambda: f.t > F.V_CONTRA + 0.3, 8, dibujar=True)
    assert math.hypot(p.x - t.x, p.y - t.y) < 150                          # corre a contraatacar
    assert _hasta(play, lambda: f.t > F.V_INTENTA + 0.6, 8, dibujar=True)
    assert p.pose and p.pose.get("duele") in (1, 2)                        # a gatas, sin poder pararse...
    assert _hasta(play, lambda: f.t > F.V_GARRA + 0.1, 8, dibujar=True)
    assert t.garra and not f.huecos and p.pose.get("duele") in (1, 2)      # ...y el Tigre va a rematarlo
    assert t.mira[1] > abs(t.mira[0]) and t.y < p.y                        # de frente, nunca de costado
    assert _hasta(play, lambda: f.t > F.V_ENTRAN + 0.1, 8, dibujar=True)
    assert not t.garra and f.huecos == F.HUECOS and t.dolor > 0           # el pelotazo lo interrumpe
    assert sum(a["rol"] == "futbolista" for a in f.aliados) == 3
    assert _hasta(play, lambda: f.t > F.V_GUARDIA + 0.1, 8, dibujar=True)
    assert f.guardia_t is not None and all(q.pose is None for q in play.jugadores)
    assert all(a["modo"] == "brega" for a in f.aliados)                   # todos pelean
    assert _hasta(play, lambda: f.estado == "decide", 6, dibujar=True)
    d = f.deci
    golpes = t.respingo
    assert _hasta(play, lambda: t.respingo > golpes, 3, dibujar=True)     # le pegan
    while d.paso != "carga":
        if d.fase == "pide":
            _resolver(play, d)
        play.update(1 / 30)
    assert f.ref.ko >= 2                                                   # se sacó a algunos de encima
    assert any(a["modo"] in ("vuela", "tirado") for a in f.aliados)
    assert _hasta(play, lambda: d.fase == "pide", 4)
    assert any(a["modo"] == "agarra" for a in f.aliados)                   # lo retienen mientras cargas
    antes = len(f.vuelos)
    play.handle_event(_tecla(_pedida(d, 0, "lanzar")))
    assert len(f.vuelos) > antes                                           # hasta los tirados te pasan planchas
    for i in range(d.meta):
        play.handle_event(_tecla(_pedida(d, i % d.n, "lanzar")))
    assert _hasta(play, lambda: d.paso == "golpe" and d.fase == "pide", 12, dibujar=True)
    assert any(a["modo"] in ("vuela", "recupera") for a in f.aliados)      # se los sacude para tirarse encima
    _resolver(play, d)
    assert _hasta(play, lambda: f.estado == "remate", 4, dibujar=True)
    assert _hasta(play, lambda: f.t > F.REVIENTA + F.ESTALLA + F.FIESTA + 0.1, 6, dibujar=True)
    assert all(a["modo"] is None for a in f.aliados)                       # hasta los tirados festejan


def test_tigre_dorado_no_parpadea_en_pausa():
    """El Tigre Supremo se dora desde la hoja: redibujarlo en pausa da siempre la misma imagen."""
    import hashlib
    play = _empty_play()
    for q in play.jugadores:
        q.max_hp = q.hp = 1e6
    _completar_misiones(play)
    f = _al_final(play)
    play.handle_event(_tecla(pygame.K_RETURN))
    f.usadas, f.fase = ["ENFEN", "SENAMHI"], 3
    f.tigre.piso = 1.0
    f.tigre.hit(f.tigre.max_hp)
    _poner_fuente(play)
    assert _hasta(play, lambda: f.estado == "decide" and f.deci.fase == "pide", 14)
    t = f.tigre
    pantalla = app().screen
    huellas = set()
    for i in range(40):
        basura = [pygame.Surface((80 + i, 60)) for _ in range(30)]     # imágenes temporales que liberan ids
        del basura
        play.draw(pantalla)
        huellas.add(hashlib.md5(pygame.image.tobytes(t._img, "RGBA")).hexdigest())
    assert len(huellas) == 1


def test_dorada_no_devuelve_la_de_otra_imagen():
    """Si un id quedó guardado de una imagen ya borrada, no se reutiliza su versión dorada."""
    play = _empty_play()
    vieja, nueva = pygame.Surface((10, 10)), pygame.Surface((10, 10))
    vieja.fill((0, 0, 200))
    nueva.fill((200, 0, 0))
    play._dorada(vieja)
    cache = play._cache_dorado
    cache[id(nueva)] = cache.pop(id(vieja))                  # como si nueva hubiera heredado el id de vieja
    assert play._dorada(nueva).get_at((5, 5))[:3] == (255, 80, 0)


def test_bendicion_de_vaquita():
    """Visitar la tumba da una bendición (sin +25 de vida): salva una vez de caer, en coop a quien caiga primero,
    y en las decisiones es el fallo gratis. Sin ella, el primer error es derrota."""
    play = _empty_play()
    p = play.player
    vida = p.max_hp
    from game.world import POI
    p.x, p.y = play.world.nearest_free(POI["lapida_vaquita"][0], POI["lapida_vaquita"][1] + 30, p.radius)
    assert play.find_interaction()[1] == "vaquita"
    play.do_interact()
    play.premio = None
    assert play.bendicion and p.max_hp == vida
    p.hp = -5
    play.update(1 / 30)
    assert p.hp > 0 and not play.bendicion and any(e["type"] == "espiritu" for e in play.effects)
    p.hp = -5
    play.salvar_con_vaquita()
    assert p.hp <= 0                                        # solo una vez por partida
    play2, f, d = _a_las_teclas(vaquita=False)
    assert not d.gratis
    assert _hasta(play2, lambda: d.fase == "pide", 4)
    assert _hasta(play2, lambda: d.fase != "pide", 4)
    assert d.fase == "mal"                                  # sin la bendición, el primer error ya es derrota


def test_paquetes_y_heyfit_no_caen_dentro_de_edificios():
    from game.world import PLANCHA_SPOTS, HEYFIT_SPOTS
    w = app().scene.world if hasattr(app().scene, "world") else PlayScene(app(), seed=1).world
    for x, y in PLANCHA_SPOTS + HEYFIT_SPOTS:
        assert not any(b.x0 - 6 < x < b.x1 + 6 and b.y0 - 6 < y < b.y1 + 6 for b in w.buildings), (x, y)
        assert not w.blocked(x, y, 8), (x, y)


def test_pausa_es_un_periodico_con_noticia_al_azar():
    from game.periodico import Periodico, TITULARES
    play = PlayScene(app(), seed=1)
    play.handle_event(_tecla(pygame.K_ESCAPE))
    assert play.paused and play.pausa_sel == 0
    play.handle_event(_tecla(pygame.K_DOWN))
    play.handle_event(_tecla(pygame.K_DOWN))
    assert play.pausa_sel == 2
    play._draw_pause(app().screen)
    assert play._periodico is not None
    play.handle_event(_tecla(pygame.K_UP))
    play.handle_event(_tecla(pygame.K_UP))
    play.handle_event(_tecla(pygame.K_RETURN))
    assert not play.paused
    vistos = set()
    for _ in range(60):                                   # la noticia sale al azar entre todos los personajes
        vistos.add(Periodico(play, app().screen.copy()).principal)
    assert vistos == set(TITULARES)


def test_extras_galeria_bocetos_creditos():
    from game.extras import BOCETOS, MONSTRUOS, PERSONAJES, ExtrasScene
    from game.menu import TitleScene
    a = app()
    t = TitleScene(a)
    a.scene = t
    t.elegir(next(o for o in t.opciones() if o[0] == "extras"))
    assert t.pantalla == "extras" and [o[0] for o in t.opciones()][:4] == ["finales", "galeria", "bocetos", "creditos"]
    t.elegir(next(o for o in t.opciones() if o[0] == "finales"))
    assert t.pantalla == "finales"
    t.elegir(t.opciones()[-1])
    assert t.pantalla == "extras"
    for sec, n in (("galeria", len(PERSONAJES)), ("bocetos", len(BOCETOS)), ("creditos", 0)):
        e = ExtrasScene(a, sec)
        for i in range(max(1, n)):
            e.handle_event(_tecla(pygame.K_s if sec == "galeria" else pygame.K_d))
            e.update(0.2)
            e.draw(a.screen)
        if sec == "galeria":
            e.handle_event(_tecla(pygame.K_TAB))
            for _ in MONSTRUOS:
                e.handle_event(_tecla(pygame.K_s))
                e.update(0.2)
                e.draw(a.screen)
        a.scene = e
        e.handle_event(_tecla(pygame.K_ESCAPE))
        assert isinstance(a.scene, TitleScene) and a.scene.pantalla == "extras"


def test_crackpi_pasa_dialogos_y_acepta_con_su_boton_de_interactuar():
    """En cooperativo el J2 avanza el diálogo y elige con su botón (K); ENTER pasa el diálogo pero no es poder."""
    play = PlayScene(app(), seed=3, coop=True)
    elegido = []
    play.hablar("Darcy", ["darcy"], ["Hola.", "¿Juegas?"], opciones=[("Sí", lambda: elegido.append("si")),
                                                                      ("No", None)])
    for tecla in (pygame.K_k, pygame.K_RETURN, pygame.K_k, pygame.K_k, pygame.K_k, pygame.K_k):
        if play.dialogo is None:
            break
        play.handle_event(_tecla(tecla))
    assert elegido == ["si"] and play.dialogo is None
    from game import ui
    assert ui.confirma(pygame.K_e) and ui.confirma(pygame.K_k) and ui.confirma(pygame.K_j)
    assert not ui.confirma(pygame.K_w)
    from game.play import tecla_j2
    assert not any(tecla_j2(t, S.J2_PODER + S.J2_USAR + S.J2_LANZAR + S.J2_EXTRA)
                   for t in (pygame.K_RETURN, pygame.K_RSHIFT, pygame.K_RCTRL, pygame.K_RALT))


def test_cinematica_del_rectorado_espera_al_companero_que_viene_lejos():
    """Si uno llega al Rectorado y el otro está lejos, el de lejos entra corriendo (fuera de cuadro si está lejísimos)
    y los dos se ponen en guardia juntos: nadie posa mientras camina."""
    from game.final import ESPERA_MAX
    play = PlayScene(app(), seed=3, coop=True)
    play.students.clear()
    play.rumor.seed_t = 1e9
    p1, p2 = play.jugadores
    p1.max_hp = p1.hp = p2.max_hp = p2.hp = 1e6
    p2.x, p2.y = play.world.nearest_free(400, 900, p2.radius)             # al otro lado del campus
    f = _al_final(play)
    assert f.estado == "bloqueo"
    t = 0.0
    while f.guardia_t is None and t < 15:
        play.update(1 / 30)
        t += 1 / 30
    assert f.guardia_t is not None and f.espera < ESPERA_MAX
    for i, q in enumerate(play.jugadores):                                 # ya en su sitio al ponerse en guardia
        assert math.hypot(q.x - f._puesto(i)[0], q.y - f._puesto(i)[1]) < 20


def test_poderes_dan_puntos_x15_y_la_amanecida_x2():
    s = _susti_listo(("crackpi", "willy"))
    s.combo = 0
    assert s.multiplicador == 1.0
    s.jugadores[1].poder_t = 3.0                                  # Willy con su grupo
    assert s.multiplicador == S.PODER_PUNTOS == 1.5
    s.jugadores[1].poder_t = 0.0
    s.jugadores[0].capi = 3.0                                     # Crackpi capibara
    assert s.multiplicador == 1.5
    c = _susti_listo(("chais",))
    c.combo, c.amanece = 0, 2.0
    assert c.multiplicador == 2.0


def _tigre_susti(s):
    s._llega_jefe("tigre")
    t = next(m for m in s.monsters if m.tiger)
    p = s.player
    t.x, t.y = s.world.nearest_free(p.x + 120, p.y, 46)
    for q in s.jugadores:
        q.max_hp = q.hp = 1e6
    return t


def test_susti_tigre_enfurecido_encierra_con_sus_cachorros_solo():
    s = _susti_listo(("chais",))
    t = _tigre_susti(s)
    s.update(1 / 30)
    assert s.encierro is None
    t.hp = t.max_hp * 0.45
    s.update(1 / 30)
    e = s.encierro
    assert e is not None and t.furia and len(e.hijos) == S.ENCIERRO_HIJOS
    assert e.encerrado is s.player and "CHAIS" in s.cartel[0]
    p = s.player
    p.x, p.y = e.cx + S.ENCIERRO_RADIO + 200, e.cy                       # intenta salir: el círculo lo retiene
    for _ in range(40):
        s.update(1 / 30)
    assert math.hypot(p.x - e.cx, p.y - e.cy) <= S.ENCIERRO_RADIO
    assert math.hypot(t.x - e.cx, t.y - e.cy) > S.ENCIERRO_RADIO        # el Tigre ronda por fuera
    for h in e.hijos:
        h.hit(1e6)
    for _ in range(3):
        s.update(1 / 30)
    salto = next(x for x in e.saltos if x["m"] is t)                    # cayó el último: salta adentro a pelear
    assert math.hypot(salto["x1"] - e.cx, salto["y1"] - e.cy) < 80
    for _ in range(60):
        s.update(1 / 30)
    assert s.encierro is None and s.encierro_usado


def test_susti_tigre_encierra_a_uno_y_caza_al_otro_de_a_dos():
    s = _susti_listo(("chais", "crackpi"))
    t = _tigre_susti(s)
    p1, p2 = s.jugadores
    p2.x, p2.y = s.world.nearest_free(p1.x - 700, p1.y, p2.radius)
    t.hp = t.max_hp * 0.45
    s.update(1 / 30)
    e = s.encierro
    assert e.encerrado is p1 and e.otro is p2 and len(e.hijos) == S.ENCIERRO_HIJOS + 1
    assert s._objetivo(t) is p2 and all(s._objetivo(h) is p1 for h in e.hijos)
    tiempo = 0.0
    while s.encierro is not None and tiempo < S.ENCIERRO_MAX + 3:
        s.update(1 / 30)
        tiempo += 1 / 30
    assert s.encierro is None and tiempo > S.ENCIERRO_MAX - 1             # se abre solo si tardan mucho


def test_apeligrado_es_mas_duro_y_la_furia_de_campana_pega_menos():
    from game import dificultad
    dificultad.aplicar("apeligrado")
    try:
        assert S.SEED_INTERVAL[0] <= 12 and S.SEED_EXTRA == 1 and S.PRIMER_AUDIO < 1
        assert S.MONSTER_DAMAGE_PER_SEC > 15 and S.EMBISTE_DANO_CAMPANA > 10
    finally:
        dificultad.aplicar("regular")
    assert S.SEED_EXTRA == 0 and S.EMBISTE_DANO_CAMPANA == 10
    play = PlayScene(app(), seed=3)
    t = Monster(0, 0, 6, tiger=True)
    normal = play._dano_tigre(t)
    t.furia = True
    assert play._dano_tigre(t) == normal * S.FURIA_DANO_CAMPANA          # campaña: enfurecido pega menos
    s = _susti_listo(("chais",))
    assert s._dano_tigre(t) == s.final.dano(t) * S.FURIA_DANO            # SUSTI: enfurecido pega más


def test_susti_aviso_caos_al_llenar_la_barra_y_sin_tapar_el_hud():
    from game import hud_jugador as HJ
    from game.entities import Monster
    from game.susti import SustiScene
    s = SustiScene(app(), "meta", seed=3, personajes=("edy",))
    q = s.player
    q.capi_barra = 0.999
    m = Monster(q.x + 40, q.y, 3)
    m.ultimo = q
    s._monster_defeated(m)
    assert q.capi_barra >= 1 and q.caos_desde == s.time
    dibujadas = []
    real = HJ.aviso_caos
    HJ.aviso_caos = lambda *a: dibujadas.append(real(*a))
    try:
        for jug, tapas in ((1, [pygame.Rect(12, 12, 330, 176), pygame.Rect(S.WIDTH // 2 - 290, 80, 580, 60)]),
                           (2, [pygame.Rect(S.WIDTH // 2 - 290, 8, 580, 130),
                                pygame.Rect(12, S.HEIGHT - 112, S.WIDTH - 24, 100)])):
            s = SustiScene(app(), "meta", seed=3, jugadores=jug)
            s.amanecida = 1.0
            for q in s.jugadores:
                q.capi_barra, q.caos_desde = 1.0, s.time - 1
            dibujadas.clear()
            s.draw(pygame.Surface((S.WIDTH, S.HEIGHT)))
            assert len(dibujadas) == jug
            for r in dibujadas:
                assert pygame.Rect(0, 0, S.WIDTH, S.HEIGHT).contains(r) and r.collidelist(tapas) == -1
            if jug == 1:
                assert s.avisos.y_amb > dibujadas[0].bottom
            for q in s.jugadores:
                q.caos_desde = s.time - HJ.AVISO_CAOS - 1
            dibujadas.clear()
            s.draw(pygame.Surface((S.WIDTH, S.HEIGHT)))
            assert not dibujadas
    finally:
        HJ.aviso_caos = real


def test_susti_jefe_caido_llena_el_caos_de_los_dos_y_da_tiempo():
    from game.susti import SustiScene
    s = SustiScene(app(), "meta", seed=3, jugadores=2, personajes=("chais", "edy"))
    s.amanecida, s.jugadores[1].capi_barra = 0.2, 0.1
    s.jefe, reloj = "megafono", s.reloj
    s._jefe_caido()
    assert all(s.barra_poder(q)[0] >= 1 for q in s.jugadores)
    assert all(q.caos_desde == s.time for q in s.jugadores)
    assert s.reloj > reloj and s.jefe is None
