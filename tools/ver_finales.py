"""Miniprograma para revisar los finales: empieza directo en la última fase de la batalla final.

Uso (desde la carpeta del juego):  ..\\.venv\\Scripts\\python.exe tools\\ver_finales.py
1 / 2 / 3: final normal, secreto o verdadero.   C: solo o de a dos.   V: con o sin la bendición de Vaquita.
ENTER: empezar.   ESC: salir.
En la partida, el Tigre ya está de rodillas: acércate y reprodúcele la última fuente [E].
P y luego M vuelve a esta pantalla. Es temporal: se borra cuando las animaciones tengan el visto bueno.
"""
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
os.chdir(RAIZ)

import pygame  # noqa: E402

from main import App  # noqa: E402
from game import settings as S  # noqa: E402
from game import ui  # noqa: E402
from game.play import PlayScene  # noqa: E402
from game.world import GOAL  # noqa: E402

FINALES = (("normal", "Normal", "Las fuentes lo espantan y huye."),
           ("secreto", "Secreto", "Solo el grupo de Rydel: decisiones, espada incompleta, escapa malherido."),
           ("verdadero", "Verdadero", "Todas las misiones: Tigre Supremo, testimonios y la Espada de la Verdad."))


def preparar(app, final, coop, bendicion=True):
    """Partida lista en la fase 3, con el Tigre de rodillas esperando la última fuente."""
    app.modo = "pata" if coop else "solo"
    play = PlayScene(app, seed=3, coop=coop)
    play.students.clear()
    play.rumor.seed_t = 1e9
    play.bendicion = play.vaquita_visitada = bendicion
    m, sec = play.misiones, play.secreto
    if final in ("secreto", "verdadero"):
        sec.estado = "regalo"
    if final == "verdadero":
        m.bryan_estado, m.tesista_estado, m.darcy_estado = "ayuda", "listo", "informa"
    for i, q in enumerate(play.jugadores):
        q.sources = {"ENFEN", "SENAMHI", "INDECI"}
        q.x, q.y = play.world.nearest_free(GOAL[0] - 300 + 60 * i, GOAL[1] - 250, 20)
    play.update(1 / 30)                              # empieza la batalla final
    f = play.final
    f.saltar()                                       # sin la cinemática de entrada
    f.usadas, f.fase = ["ENFEN", "SENAMHI"], 3
    t = f.tigre
    t.piso = 1.0
    t.hit(t.max_hp)                                  # cae de rodillas
    for i, q in enumerate(play.jugadores):
        q.x, q.y = play.world.nearest_free(t.x + (i * 2 - 1) * 60, t.y + 130, q.radius)
    return play


class Selector:
    def __init__(self, app):
        self.app, self.sel, self.coop, self.t, self.vaquita = app, 2, False, 0.0, True

    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN:
            return
        if ev.key in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.sel = ev.key - pygame.K_1
        elif ev.key in (pygame.K_UP, pygame.K_w):
            self.sel = (self.sel - 1) % 3
        elif ev.key in (pygame.K_DOWN, pygame.K_s):
            self.sel = (self.sel + 1) % 3
        elif ev.key == pygame.K_c:
            self.coop = not self.coop
        elif ev.key == pygame.K_v:
            self.vaquita = not self.vaquita
        elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.app.change(preparar(self.app, FINALES[self.sel][0], self.coop, self.vaquita))
        elif ev.key == pygame.K_ESCAPE:
            self.app.running = False

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        f = self.app.fonts_menu
        surf.fill((24, 16, 28))
        ui.text(surf, f, "Revisar los finales", (S.WIDTH // 2, 60), 46, S.AMARILLO, True, "midtop")
        ui.text(surf, f, "Empieza en la última fase: acércate al Tigre y reprodúcele la fuente [E].",
                (S.WIDTH // 2, 124), 20, (226, 220, 232), False, "midtop")
        for i, (_, nombre, desc) in enumerate(FINALES):
            caja = pygame.Rect(S.WIDTH // 2 - 360, 190 + i * 110, 720, 90)
            elegido = i == self.sel
            ui.panel(surf, caja, color=(46, 30, 50) if elegido else (32, 22, 36), border=S.AMARILLO if elegido else
                     (90, 70, 90), radius=14)
            ui.text(surf, f, f"{i + 1}. {nombre}", (caja.x + 24, caja.y + 14), 30, (255, 240, 210), True)
            ui.text(surf, f, desc, (caja.x + 26, caja.y + 54), 18, (210, 200, 214), False)
        modo = "De a dos (Chais y Crackpi)" if self.coop else "Solo (Chais)"
        ui.texto_teclas(surf, f, f"[C] {modo}", (S.WIDTH // 2, 530), 22, (150, 220, 255), True, "center")
        vaca = "Con la bendición de Vaquita (fallo gratis)" if self.vaquita else "Sin la bendición de Vaquita"
        ui.texto_teclas(surf, f, f"[V] {vaca}", (S.WIDTH // 2, 570), 22, (255, 190, 205), True, "center")
        ui.texto_teclas(surf, f, "[ENTER] empezar     [ESC] salir", (S.WIDTH // 2, 620), 22, (236, 230, 246), False,
                        "center")


if __name__ == "__main__":
    app = App()
    app.go_title = lambda *a, **k: app.change(Selector(app))      # M en la pausa vuelve aquí
    app.scene = Selector(app)
    app.run()
