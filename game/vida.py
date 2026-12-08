"""Los NPC quietos no son estatuas: respiran, miran a los lados, se voltean hacia ti y se mueven al hablar."""
import math

import pygame

CERCA = 150


def reloj():
    return pygame.time.get_ticks() / 1000.0


def fase(x, y):
    return (x * 0.0137 + y * 0.0071) % math.tau


def respira(alto, x, y, amp=0.022):
    return alto * (1 + amp * math.sin(reloj() * 2.3 + fase(x, y)))


def mirada(x, y, base, jugadores):
    """Hacia el jugador si está cerca; si no, de vez en cuando un vistazo a un costado."""
    q = min(jugadores, key=lambda q: (q.x - x) ** 2 + (q.y - y) ** 2) if jugadores else None
    if q is not None:
        dx, dy = q.x - x, q.y - y
        d = math.hypot(dx, dy)
        if 1 < d < CERCA:
            return dx / d, dy / d
    f = fase(x, y)
    if (reloj() * 0.8 + f * 1.7) % 7.0 < 1.2:
        return (0.9, 0.4) if f > math.pi else (-0.9, 0.4)
    return base


def gesto(e):
    """Mientras habla da saltitos."""
    return abs(math.sin(reloj() * 9)) * 3 if getattr(e, "speech", None) else 0.0
