"""Tres audios hacen un tigre — videojuego en PyGame.

Ejecutar:  python main.py
"""
import sys

import pygame

from game import settings as S
from game.audio import Audio
from game.musica import Musica
from game.play import PlayScene
from game.scenes import EndScene, TitleScene, TutorialScene
from game.sprites import SpriteBank
from game.ui import Fonts


class App:
    """Bucle principal y cambio de escenas (máquina de estados)."""

    def __init__(self, headless=False):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.headless = headless
        flags = 0 if headless else pygame.SCALED | pygame.RESIZABLE
        self.screen = pygame.display.set_mode((S.WIDTH, S.HEIGHT), flags)
        pygame.display.set_caption(S.TITLE)
        self.clock = pygame.time.Clock()
        self.fonts = Fonts()
        self.sprites = SpriteBank()
        self.audio = Audio()
        self.musica = Musica()
        self._flip_cache = {}
        self.running = True
        self.scene = TitleScene(self)

    # --- cambio de escenas -------------------------------------------------
    def change(self, scene):
        pygame.event.set_grab(False)          # la primera persona captura el mouse; se libera al cambiar
        pygame.mouse.set_visible(True)
        self.scene = scene

    def go_title(self):
        self.change(TitleScene(self))

    def go_tutorial(self):
        self.change(TutorialScene(self))

    def start_game(self):
        self.change(PlayScene(self, en_aula=True))

    def go_end(self, win, reason, stats, elapsed):
        self.change(EndScene(self, win, reason, stats, elapsed))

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
                else:
                    self.scene.handle_event(ev)
            self.scene.update(dt)
            self.scene.draw(self.screen)
            pygame.display.flip()
        pygame.quit()


if __name__ == "__main__":
    App().run()
    sys.exit(0)
