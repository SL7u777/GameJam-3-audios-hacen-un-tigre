"""Tres audios hacen un tigre — videojuego en PyGame.

Ejecutar:  python main.py
"""
import os
import sys

import pygame

from game import settings as S
from game import transiciones as TR
from game import ui
from game.audio import Audio
from game.musica import Musica
from game.play import PlayScene
from game.guardado import RUTA, Guardado
from game.menu import TitleScene
from game.presentacion import PresentacionScene
from game.scenes import EndScene
from game.sprites import SpriteBank
from game.ui import Fonts


CIERRE = 0.45                              # lo que tarda en cerrarse el círculo al volver


ESCALA_PIXEL = (0.62, 0.72)                 # Silkscreen es más ancha: así ocupa lo mismo que las anteriores


def pixel():
    """Silkscreen en todo el juego: negrita para títulos, regular para lo demás."""
    fuentes = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "fuentes")
    return Fonts(os.path.join(fuentes, "Silkscreen-Bold.ttf"), os.path.join(fuentes, "Silkscreen-Regular.ttf"), ESCALA_PIXEL)


def dialogos():
    """Silkscreen más grande para lo que se lee de corrido (diálogos, entrevista, intro)."""
    fuentes = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "fuentes")
    return Fonts(os.path.join(fuentes, "Silkscreen-Bold.ttf"), os.path.join(fuentes, "Silkscreen-Regular.ttf"), (0.62, 0.84))


class App:
    """Bucle principal y cambio de escenas (máquina de estados)."""

    def __init__(self, headless=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.headless = headless
        flags = 0 if headless else pygame.SCALED | pygame.RESIZABLE
        self.screen = pygame.display.set_mode((S.WIDTH, S.HEIGHT), flags)
        pygame.display.set_caption(S.TITLE)
        icono = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "icono.png")
        if not headless and os.path.exists(icono):
            pygame.display.set_icon(pygame.image.load(icono))
        self.clock = pygame.time.Clock()
        self.fonts = self.fonts_menu = pixel()
        self.fonts_dialogo = dialogos()
        self.sprites = SpriteBank()
        self.audio = Audio()
        self.musica = Musica()
        self._flip_cache = {}
        self.guardado = Guardado(None if headless else RUTA)
        self.volumen, self.aviso_vol = self.guardado.volumen, 0.0
        S.DESTELLOS = self.guardado.destellos
        self.musica.set_master(self.volumen)
        self.audio.set_master(self.volumen)
        self.pantalla_completa = False
        self.dificultad, self.modo = "regular", "solo"
        self.running = True
        self.entrada = None
        self.cierre = None                     # volver: el círculo se cierra antes de cambiar de pantalla
        self.scene = TitleScene(self) if headless else PresentacionScene(self)

    # --- teclas que sirven en cualquier pantalla -----------------------------
    def tecla_global(self, ev):
        if ev.type != pygame.KEYDOWN:
            return False
        if ev.key == pygame.K_F11:
            self.alternar_pantalla()
            return True
        paso = 0
        if ev.key in (pygame.K_MINUS, pygame.K_KP_MINUS) or ev.unicode == "-":
            paso = -1
        elif ev.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS) or ev.unicode == "+":
            paso = 1
        if not paso:
            return False
        self.cambiar_volumen(paso)
        return True

    def alternar_pantalla(self):
        self.pantalla_completa = not self.pantalla_completa
        if not self.headless:
            pygame.display.toggle_fullscreen()

    def cambiar_volumen(self, paso):
        self.volumen = round(min(1.0, max(0.0, self.volumen + 0.1 * paso)), 1)
        self.musica.set_master(self.volumen)
        self.audio.set_master(self.volumen)
        self.aviso_vol = 1.5
        self.guardado.volumen = self.volumen
        self.guardado.guardar()

    def _draw_volumen(self, surf, dt):
        self.aviso_vol -= dt
        caja = pygame.Rect(S.WIDTH - 206, 6, 196, 30)
        ui.panel(surf, caja, alpha=250, radius=8)
        n = int(self.volumen * 10 + 0.5)
        ui.text(surf, self.fonts, "Volumen", (caja.x + 10, caja.y + 6), 15, (255, 255, 255), True)
        for i in range(10):
            col = S.AMARILLO if i < n else (70, 60, 65)
            pygame.draw.rect(surf, col, (caja.x + 84 + i * 10, caja.y + 8, 8, 14), border_radius=2)

    # --- cambio de escenas -------------------------------------------------
    def change(self, scene, entrada=None):
        """Cambia de pantalla. Sin transición propia, la anterior se desliza y se desvanece (nada salta de golpe)."""
        pygame.event.set_grab(False)          # la primera persona captura el mouse; se libera al cambiar
        pygame.mouse.set_visible(True)
        if entrada is None and getattr(self, "scene", None) is not None:
            entrada = TR.Entrada("cruce", 0.35, previa=self.screen.copy())
        self.scene = scene
        self.entrada = entrada

    def cerrar_hacia(self, accion):
        """Volver: el círculo se cierra sobre lo que se ve y luego `accion(entrada)` abre la pantalla nueva."""
        if self.headless:
            accion(None)
            return
        if not self.cierre:
            self.cierre = {"t": 0.0, "accion": accion}
            self.audio.play("blip")

    def _cerrando(self, dt):
        c = self.cierre
        c["t"] += dt
        centro = (S.WIDTH // 2, S.HEIGHT // 2)
        TR.iris(self.screen, centro, TR.radio_max(self.screen, centro) * (1 - TR.suave(c["t"] / CIERRE)))
        if c["t"] >= CIERRE:
            self.cierre = None
            c["accion"](TR.Entrada("iris", 0.5))

    def go_title(self, entrada=None, pantalla="principal"):
        t = TitleScene(self)
        if pantalla != "principal":
            t.pantalla = pantalla
        self.change(t, entrada)


    def start_game(self, entrada=None, prueba=True):
        if self.modo == "pata":                       # cooperativo: primero la prueba de teclado
            from game.coop import PruebaTecladoScene
            self.change(PruebaTecladoScene(self) if prueba else PlayScene(self, coop=True, en_aula=True), entrada)
            return
        self.change(PlayScene(self, en_aula=True), entrada)

    def go_end(self, win, reason, stats, elapsed, entrada=None):
        self.change(EndScene(self, win, reason, stats, elapsed), entrada)

    # --- utilidades ----------------------------------------------------------
    def flip(self, img, flip):
        """Versión espejada del sprite (en caché para no recalcular)."""
        if not flip:
            return img
        key = id(img)
        if key not in self._flip_cache:
            self._flip_cache[key] = pygame.transform.flip(img, True, False)
        return self._flip_cache[key]

    def run(self):
        while self.running:
            dt = min(self.clock.tick(S.FPS) / 1000.0, 1 / 20)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    self.running = False
                elif not self.tecla_global(ev) and not self.cierre:
                    self.scene.handle_event(ev)
            self.scene.update(dt)
            self.scene.draw(self.screen)
            if self.entrada:
                self.entrada.draw(self.screen, dt)
                if not self.entrada.vivo:
                    self.entrada = None
            if self.cierre:
                self._cerrando(dt)
            if self.aviso_vol > 0:
                self._draw_volumen(self.screen, dt)
            pygame.display.flip()
        pygame.quit()


if __name__ == "__main__":
    App().run()
    sys.exit(0)
