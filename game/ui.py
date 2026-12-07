"""Utilidades de interfaz: fuentes, globos de diálogo, paneles y texto."""
import math

import pygame

from . import settings as S


class Fonts:
    """Fuentes del sistema, o archivos propios: titulo para negrita y texto para lo demás."""

    def __init__(self, titulo=None, texto=None):
        self._cache = {}
        self.archivos = {True: titulo, False: texto}

    def get(self, size, bold=False):
        key = (size, bold)
        if key not in self._cache and self.archivos[bool(bold)]:
            self._cache[key] = pygame.font.Font(self.archivos[bool(bold)], size)
        if key not in self._cache:
            font = None
            try:
                font = pygame.font.SysFont("arial,dejavusans,helvetica,liberationsans", size, bold=bold)
            except Exception:  # pragma: no cover - depende del sistema
                font = None
            if font is None:
                font = pygame.font.Font(None, int(size * 1.3))
            self._cache[key] = font
        return self._cache[key]


def wrap(text, font, width):
    lines = []
    for para in text.split("\n"):
        words, line = para.split(" "), ""
        for w in words:
            test = (line + " " + w).strip()
            if font.size(test)[0] <= width:
                line = test
            else:
                if line:
                    lines.append(line)
                line = w
        lines.append(line)
    return lines


def panel(surf, rect, color=(30, 18, 24), alpha=215, border=S.GUINDA, radius=10):
    rect = pygame.Rect(rect)
    bg = pygame.Surface(rect.size, pygame.SRCALPHA)
    pygame.draw.rect(bg, (*color, alpha), bg.get_rect(), border_radius=radius)
    surf.blit(bg, rect)
    if border:
        pygame.draw.rect(surf, border, rect, 2, border_radius=radius)


def bubble(surf, fonts, text, x, y, kind="normal", size=15, ocupados=None, max_sube=46):
    """Globo de diálogo encima de (x, y) en pantalla.

    kind: "normal" (blanco), "rumor" (verde chat), "monstruo" (verde fuerte,
    letras grandes) o "curado" (azul).
    """
    styles = {
        "normal": ((255, 255, 255), (30, 30, 30)),
        "rumor": ((220, 248, 198), (20, 90, 40)),
        "monstruo": (S.CHAT, (10, 40, 20)),
        "curado": ((205, 230, 255), (20, 60, 130)),
        "tigre": ((240, 140, 40), (40, 10, 10)),
    }
    bg, fg = styles.get(kind, styles["normal"])
    font = fonts.get(size + (4 if kind in ("monstruo", "tigre") else 0), bold=kind != "normal")
    img = font.render(text, True, fg)
    r = img.get_rect(midbottom=(x, y - 10))
    box = r.inflate(14, 8)
    if box.left < 4:
        box.left = 4
    if box.right > surf.get_width() - 4:
        box.right = surf.get_width() - 4
    punta = box.bottom + 9
    if ocupados is not None:
        base = box.bottom
        for _ in range(3):
            o = next((o for o in ocupados if box.colliderect(o)), None)
            if not o:
                break
            box.bottom = o.top - 3
        if base - box.bottom > max_sube or any(box.colliderect(o) for o in ocupados):
            return None                        # no hay sitio: mejor no dibujarlo que armar una torre
        punta = box.bottom + 9
        if any(o.colliderect((x - 5, box.bottom, 10, 9)) for o in ocupados):
            punta = None                       # la punta caería sobre otro globo
        ocupados.append(box)
    r.center = box.center
    if punta:
        pygame.draw.polygon(surf, bg, [(x - 5, box.bottom - 1), (x + 5, box.bottom - 1), (x, punta)])
    pygame.draw.rect(surf, bg, box, border_radius=8)
    pygame.draw.rect(surf, fg, box, 1, border_radius=8)
    surf.blit(img, r)
    return box


def text(surf, fonts, txt, pos, size=18, color=(255, 255, 255), bold=False, anchor="topleft",
         shadow=True):
    font = fonts.get(size, bold)
    img = font.render(txt, True, color)
    r = img.get_rect(**{anchor: pos})
    if shadow:
        sh = font.render(txt, True, (0, 0, 0))
        surf.blit(sh, r.move(2, 2))
    surf.blit(img, r)
    return r


def bar(surf, rect, frac, color, back=(50, 40, 45), border=(255, 255, 255)):
    rect = pygame.Rect(rect)
    pygame.draw.rect(surf, back, rect, border_radius=5)
    inner = rect.inflate(-4, -4)
    inner.width = max(0, int(inner.width * max(0.0, min(1.0, frac))))
    pygame.draw.rect(surf, color, inner, border_radius=4)
    pygame.draw.rect(surf, border, rect, 2, border_radius=5)


def cjk_font(size):
    """Fuente con caracteres chinos si el sistema tiene una (para 三人成虎)."""
    for name in ("microsoftyahei", "msyh", "simhei", "pingfangsc", "hiraginosansgb",
                 "notosanscjksc", "notosanscjk", "wenquanyimicrohei", "droidsansfallback"):
        path = pygame.font.match_font(name)
        if path:
            try:
                return pygame.font.Font(path, size)
            except Exception:  # pragma: no cover
                continue
    return None


def signo(surf, fonts, x, y, t, texto="!", color=(255, 214, 70), tinta=(70, 36, 10)):
    """Globo que late sobre un personaje: «!» misión, «?» secreto."""
    r = int(17 + 2 * math.sin(t * 6))
    x, y = int(x), int(y)
    halo = pygame.Surface((2 * r + 24, 2 * r + 24), pygame.SRCALPHA)
    pygame.draw.circle(halo, (*color, int(60 + 40 * math.sin(t * 6))), (r + 12, r + 12), r + 10)
    surf.blit(halo, (x - r - 12, y - r - 12))
    pygame.draw.polygon(surf, tinta, [(x - 8, y + r - 4), (x + 8, y + r - 4), (x, y + r + 12)])
    pygame.draw.polygon(surf, color, [(x - 5, y + r - 4), (x + 5, y + r - 4), (x, y + r + 8)])
    pygame.draw.circle(surf, color, (x, y), r)
    pygame.draw.circle(surf, tinta, (x, y), r, 3)
    text(surf, fonts, texto, (x, y + 1), 30, tinta, True, "center", shadow=False)
