"""Piezas del HUD de cada jugador: carita que reacciona, HP, planchas con ícono y la barra de CAOS."""
import math

import pygame

from . import balon

from . import settings as S
from . import ui
from .sprites import a_alto

DOLOR = 0.55


def _reloj():
    return pygame.time.get_ticks() / 1000


def _gesto(p, feliz):
    """Qué cara poner según cómo está el jugador (y registra los golpes para la cara de dolor)."""
    t = _reloj()
    antes = getattr(p, "_hud_hp", p.hp)
    if p.hp < antes - 0.5:
        p._hud_dolor = t + DOLOR
    p._hud_hp = p.hp
    if p.caido > 0 or p.hp <= 0:
        return "mareado" if int(t * 6) % 2 else "mareado2"
    if getattr(p, "_hud_dolor", 0) > t:
        return "dolor"
    if feliz:
        return "feliz"
    if p.hp < p.max_hp * 0.25:
        return "cansado"
    return "parpadeo" if (t + 0.37 * id(p) % 5) % 3.2 < 0.14 else "normal"


def carita(surf, sprites, p, rect, color, feliz=False):
    """Retrato con marco del color del jugador. Tiembla y se pone roja al recibir un golpe."""
    gesto = _gesto(p, feliz)
    t = _reloj()
    dolor = max(0.0, getattr(p, "_hud_dolor", 0) - t) / DOLOR
    caja = rect.move(int(math.sin(t * 70) * 4 * dolor), 0)
    fondo = (90, 30, 40) if dolor > 0 else (40, 36, 62) if gesto != "mareado2" and gesto != "mareado" else (50, 40, 70)
    pygame.draw.rect(surf, fondo, caja, border_radius=12)
    img = sprites.cara(p.pj if hasattr(p, "pj") else "chais", gesto)
    img = a_alto(img, int(caja.h * 0.86))
    if dolor > 0:
        img = img.copy()
        img.fill((int(255 * 0.5 * dolor), 0, 0), special_flags=pygame.BLEND_RGB_ADD)
    antes = surf.get_clip()
    surf.set_clip(caja.inflate(-4, -4))
    surf.blit(img, img.get_rect(midbottom=(caja.centerx, caja.bottom - 2)))
    surf.set_clip(antes)
    if gesto.startswith("mareado"):                 # estrellitas girando sobre la cabeza
        for i in range(3):
            a = t * 4 + i * math.tau / 3
            x = caja.centerx + math.cos(a) * caja.w * 0.32
            y = caja.y + caja.h * 0.2 + math.sin(a) * caja.h * 0.08
            _estrella(surf, x, y, max(3, caja.w // 14), (255, 230, 110))
    pygame.draw.rect(surf, color, caja, 3, border_radius=12)


def _estrella(surf, x, y, r, col):
    pts = [(x + math.cos(i * math.pi / 5 - math.pi / 2) * (r if i % 2 == 0 else r * 0.45),
            y + math.sin(i * math.pi / 5 - math.pi / 2) * (r if i % 2 == 0 else r * 0.45)) for i in range(10)]
    pygame.draw.polygon(surf, col, pts)


def barra_hp(surf, fonts, p, rect, etiqueta=True):
    """«HP» + barra; en rojo y palpitando con poca vida. La vida máxima sacrificada queda gris al final."""
    x = rect.x
    if etiqueta:
        ui.text(surf, fonts, "HP", (x, rect.centery), 17, (255, 236, 180), True, "midleft")
        x += 30
    barra = pygame.Rect(x, rect.y, rect.right - x, rect.h)
    perdida = getattr(p, "perdida", 0)
    total = p.max_hp + perdida
    pygame.draw.rect(surf, (36, 30, 40), barra, border_radius=6)
    interior = barra.inflate(-4, -4)
    bajo = p.hp < p.max_hp * 0.3
    col = (220, 60, 70) if bajo else (90, 210, 110)
    if bajo:
        k = 0.5 + 0.5 * math.sin(_reloj() * 8)
        col = (int(200 + 55 * k), int(50 + 30 * k), 60)
    w = int(interior.w * max(0.0, p.hp) / total)
    if w:
        pygame.draw.rect(surf, col, (interior.x, interior.y, w, interior.h), border_radius=4)
        pygame.draw.rect(surf, tuple(min(255, c + 60) for c in col), (interior.x, interior.y, w, max(2, interior.h // 3)),
                         border_radius=4)
    if perdida:
        wm = int(interior.w * p.max_hp / total)
        pygame.draw.rect(surf, (95, 92, 98), (interior.x + wm, interior.y, interior.w - wm, interior.h))
        sac = getattr(p, "sacrificio_t", 0)
        if sac > 0 and int(sac * 10) % 2:
            capa = pygame.Surface((interior.w - wm, interior.h), pygame.SRCALPHA)
            capa.fill((230, 50, 50, int(220 * sac / 1.2)))
            surf.blit(capa, (interior.x + wm, interior.y))
    pygame.draw.rect(surf, (230, 226, 236), barra, 2, border_radius=6)
    if barra.h >= 14:
        ui.text(surf, fonts, f"{max(0, math.ceil(p.hp))}/{p.max_hp}", (barra.right - 6 - int(interior.w * perdida / total), barra.centery), 12,
                (255, 255, 255), True, "midright")


def planchas(surf, fonts, sprites, p, pos, infinitas=False, tam=17):
    """Ícono del paquete de planchas y la cantidad («× ∞» si no se gastan)."""
    x, y = pos
    icono = pygame.transform.scale(sprites.plancha_pack, (int(tam * 1.6), int(tam * 1.2)))
    surf.blit(icono, icono.get_rect(midleft=(x, y)))
    txt = "× ∞" if infinitas else f"× {p.ammo}"
    col = (255, 214, 120) if infinitas else (250, 250, 240)
    if not infinitas and p.ammo <= S.POCAS_PLANCHAS:
        k = 0.5 + 0.5 * math.sin(_reloj() * (11 if p.ammo <= 0 else 6))
        col = (255, int(120 + 100 * k), int(120 + 100 * k))
    ui.text(surf, fonts, txt, (x + icono.get_width() + 6, y), tam, col, True, "midleft")
    return x + icono.get_width() + 6 + fonts.get(tam, True).size(txt)[0]


def verdad(surf, fonts, p, pos, tecla="Q", tam=17):
    """La onda de la verdad de la campaña: ícono de ondas y cargas."""
    x, y = pos
    r = int(tam * 0.55)
    pygame.draw.circle(surf, (110, 170, 255), (x + r, y), r)
    for i in (1, 2):
        pygame.draw.arc(surf, (180, 215, 255), (x + r - r - i * 5, y - r - i * 5, 2 * (r + i * 5), 2 * (r + i * 5)),
                        -0.7, 0.7, 2)
    ui.text(surf, fonts, f"× {p.wave_charges}  [{tecla}]", (x + 2 * r + 14, y), tam, (150, 200, 255), True, "midleft")


def icono_poder(surf, sprites, pj, centro, r, t):
    cx, cy = centro
    pygame.draw.circle(surf, (24, 20, 40), centro, r)
    if pj == "chais":
        for i in range(8):
            a = t * 1.2 + i * math.tau / 8
            pygame.draw.line(surf, (255, 200, 110), (cx + math.cos(a) * r * 0.55, cy + math.sin(a) * r * 0.55),
                             (cx + math.cos(a) * r * 0.85, cy + math.sin(a) * r * 0.85), 2)
        pygame.draw.circle(surf, (255, 196, 90), centro, int(r * 0.45))
    elif pj == "crackpi":
        img = a_alto(sprites.capibara["derecha"][0], int(r * 1.3))
        surf.blit(img, img.get_rect(center=(cx, cy + 1)))
    elif pj == "willy":
        for i, (dx, col) in enumerate(((-0.45, (110, 160, 230)), (0.45, (230, 150, 110)), (0.0, (255, 214, 70)))):
            hx = cx + dx * r
            pygame.draw.circle(surf, col, (int(hx), int(cy + r * 0.45)), int(r * 0.32))
            pygame.draw.circle(surf, (240, 200, 170), (int(hx), int(cy - r * 0.1)), int(r * 0.26))
    elif pj == "edy":
        balon.dibujar(surf, centro, int(r * 0.75), t * 3)
    elif pj == "darcy":                              # caja de regalo con moño
        lado = int(r * 1.1)
        caja = pygame.Rect(0, 0, lado, int(lado * 0.8))
        caja.center = (cx, cy + int(r * 0.15) + int(math.sin(t * 8) * 1.5))
        pygame.draw.rect(surf, (150, 60, 170), caja, border_radius=3)
        pygame.draw.rect(surf, (255, 214, 70), (caja.centerx - 2, caja.y, 4, caja.h))
        pygame.draw.rect(surf, (255, 214, 70), (caja.x, caja.centery - 2, caja.w, 4))
        for lado_m in (-1, 1):
            pygame.draw.circle(surf, (255, 214, 70), (caja.centerx + lado_m * 4, caja.y - 3), 4, 2)


def barra_caos(surf, fonts, sprites, pj, rect, frac, activo, color, tecla, t):
    """Ícono del poder + barra «CAOS». Llena: brilla, la recorre un destello y aparece la tecla."""
    r = rect.h // 2 + 4
    lista = frac >= 1 and not activo
    icono_poder(surf, sprites, pj, (rect.x + r, rect.centery), r, t)
    pygame.draw.circle(surf, color if (lista or activo) else (120, 110, 150), (rect.x + r, rect.centery), r, 2)
    barra = pygame.Rect(rect.x + 2 * r + 8, rect.y, rect.right - rect.x - 2 * r - 8, rect.h)
    if lista:
        barra.w -= 38
    pygame.draw.rect(surf, (36, 30, 40), barra, border_radius=7)
    interior = barra.inflate(-4, -4)
    w = int(interior.w * max(0.0, min(1.0, frac)))
    col = color
    if lista:
        k = 0.5 + 0.5 * math.sin(t * 9)
        col = tuple(min(255, int(c + (255 - c) * 0.5 * k)) for c in color)
    if w:
        pygame.draw.rect(surf, col, (interior.x, interior.y, w, interior.h), border_radius=5)
    if lista:
        antes = surf.get_clip()
        surf.set_clip(interior)
        x = interior.x + (t * 260) % (interior.w + 60) - 30
        pygame.draw.polygon(surf, (255, 255, 255), [(x, interior.bottom), (x + 14, interior.y), (x + 26, interior.y),
                                                    (x + 12, interior.bottom)])
        surf.set_clip(antes)
        halo = pygame.Surface(barra.inflate(12, 12).size, pygame.SRCALPHA)
        pygame.draw.rect(halo, (*color, int(90 + 80 * math.sin(t * 9))), halo.get_rect(), 4, border_radius=10)
        surf.blit(halo, barra.inflate(12, 12))
    pygame.draw.rect(surf, (230, 226, 236), barra, 2, border_radius=7)
    ui.text(surf, fonts, "¡CAOS!" if activo else "CAOS", barra.center, max(11, rect.h - 4), (255, 255, 255), True, "center")
    if lista:
        tag = pygame.Rect(barra.right + 6, rect.centery - 11, 32, 22)
        pygame.draw.rect(surf, color, tag, border_radius=6)
        ui.text(surf, fonts, tecla, tag.center, 14, (20, 16, 30), True, "center", shadow=False)


AVISO_W, AVISO_H = 160, 96
AVISO_CAOS, AVISO_CADA = 4.0, 12.0


def aviso_caos(surf, fonts, sprites, pj, tecla, color, borde, t, x, y, e=1.0):
    """Insignia grande y parpadeante con el ícono del poder y la tecla para soltarlo (entra con un golpe)."""
    caja = pygame.Rect(x, y, AVISO_W, AVISO_H)
    if e < 0.2:
        caja = caja.inflate(int(40 * (0.2 - e) / 0.2), int(24 * (0.2 - e) / 0.2))
        caja.clamp_ip(surf.get_rect())
    prendido = int(t * 4) % 2 == 0
    k = 0.5 + 0.5 * math.sin(t * 12)
    brillo = tuple(min(255, int(c + (255 - c) * 0.6 * k)) for c in color)
    halo = pygame.Surface(caja.inflate(14, 14).size, pygame.SRCALPHA)
    pygame.draw.rect(halo, (*color, int(80 + 170 * k)), halo.get_rect(), 7, border_radius=16)
    surf.blit(halo, caja.inflate(14, 14))
    ui.panel(surf, caja, border=brillo if prendido else borde)
    r = 26
    centro = (caja.x + 14 + r, caja.y + 10 + r)
    icono_poder(surf, sprites, pj, centro, r, t)
    pygame.draw.circle(surf, brillo, centro, r, 3)
    tag = pygame.Rect(caja.x + 2 * r + 26, caja.y + 14, 62, 46)
    pygame.draw.rect(surf, (20, 16, 30), tag.move(0, 4), border_radius=9)
    pygame.draw.rect(surf, brillo if prendido else color, tag, border_radius=9)
    pygame.draw.rect(surf, (255, 255, 255), tag, 2, border_radius=9)
    ui.text(surf, fonts, tecla, tag.center, 28, (20, 16, 30), True, "center", shadow=False)
    if prendido:
        ui.text(surf, fonts, "¡CAOS LISTO!", (caja.centerx, caja.bottom - 16), 16, brillo, True, "center")
    if e < 0.15:
        flash = pygame.Surface(caja.size, pygame.SRCALPHA)
        flash.fill((255, 255, 255, int(220 * (1 - e / 0.15))))
        surf.blit(flash, caja)
    return caja
