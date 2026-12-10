"""Ícono del juego (assets/icono.png y build/icono.ico): la cabeza del Tigre sobre guinda y un globo de audio."""
import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame  # noqa: E402

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def icono(n=256):
    pygame.init()
    s = pygame.Surface((n, n), pygame.SRCALPHA)
    pygame.draw.rect(s, (40, 12, 22), (0, 0, n, n), border_radius=n // 5)
    pygame.draw.rect(s, (128, 28, 48), (n // 32, n // 32, n - n // 16, n - n // 16), border_radius=n // 6)
    pygame.draw.circle(s, (176, 44, 66), (n // 2, int(n * 0.56)), int(n * 0.36))
    hoja = pygame.image.load(os.path.join(RAIZ, "assets", "criaturas", "tigre.png"))
    w, h = hoja.get_width() // 4, hoja.get_height() // 4
    tigre = hoja.subsurface((0, 0, w, h))                      # de frente, quieto
    caja = tigre.get_bounding_rect()
    cabeza = tigre.subsurface((caja.x, caja.y, caja.w, int(caja.h * 0.62)))
    k = (n * 0.74) / cabeza.get_width()
    cabeza = pygame.transform.scale(cabeza, (int(cabeza.get_width() * k), int(cabeza.get_height() * k)))
    s.blit(cabeza, cabeza.get_rect(midbottom=(n // 2, int(n * 0.93))))
    g = pygame.Rect(int(n * 0.6), int(n * 0.07), int(n * 0.34), int(n * 0.24))     # globo verde del audio
    pygame.draw.ellipse(s, (20, 70, 40), g.inflate(n // 32, n // 32))
    pygame.draw.ellipse(s, (37, 211, 102), g)
    pygame.draw.polygon(s, (37, 211, 102), [(g.x + g.w * 0.25, g.bottom - 4), (g.x + g.w * 0.08, g.bottom + n * 0.07),
                                            (g.x + g.w * 0.45, g.bottom - 2)])
    for i in range(3):
        pygame.draw.circle(s, (255, 255, 255), (g.x + g.w * (0.28 + 0.22 * i), g.centery), max(2, n // 40))
    return s


def main():
    s = icono()
    pygame.image.save(s, os.path.join(RAIZ, "assets", "icono.png"))
    try:
        from PIL import Image
    except ImportError:
        print("sin Pillow: solo el png")
        return
    os.makedirs(os.path.join(RAIZ, "build"), exist_ok=True)
    img = Image.frombytes("RGBA", s.get_size(), pygame.image.tobytes(s, "RGBA"))
    img.save(os.path.join(RAIZ, "build", "icono.ico"), sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("ok")


if __name__ == "__main__":
    sys.exit(main())
