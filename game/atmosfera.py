"""Toques de «shader» sobre el mundo ya dibujado: sombras de nubes que pasan, bruma azulada a lo lejos
(arriba de la pantalla) y una viñeta suave. Todo se prepara una vez y por cuadro son unos pocos blits."""
import numpy as np
import pygame

TAM = 768                       # la textura de nubes se repite cada TAM píxeles
_cache = {}


def _nubes():
    """Manchas suaves de nube (blanco = sin sombra) que se repiten sin costura."""
    rng = np.random.default_rng(8)
    g = rng.random((6, 6))
    x = np.arange(TAM) / TAM * 6
    i = x.astype(int)
    f = x - i
    f = f * f * (3 - 2 * f)
    a = g[i % 6][:, i % 6]
    b = g[(i + 1) % 6][:, i % 6]
    c = g[i % 6][:, (i + 1) % 6]
    d = g[(i + 1) % 6][:, (i + 1) % 6]
    fx, fy = f[:, None], f[None, :]
    n = a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy
    sombra = np.clip((n - 0.55) * 2.2, 0, 1) ** 1.5 * 0.16        # solo las manchas más densas dan sombra
    v = 255 * (1 - sombra[..., None] * np.array((1.0, 0.9, 0.55)))
    s = pygame.surfarray.make_surface(np.clip(v, 0, 255).astype(np.uint8))
    return s


def _bruma(w, h):
    s = pygame.Surface((w, int(h * 0.42)), pygame.SRCALPHA)
    for y in range(s.get_height()):
        k = (1 - y / s.get_height()) ** 2
        s.fill((178, 200, 236, int(70 * k)), (0, y, w, 1))
    return s


def _vineta(w, h):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((x - w / 2) / (w * 0.62)) ** 2 + ((y - h / 2) / (h * 0.62)) ** 2)
    k = 1 - np.clip((d - 0.62) * 0.75, 0, 0.32)
    v = (255 * k).T[..., None].repeat(3, 2)
    return pygame.surfarray.make_surface(v.astype(np.uint8))


PASOS_HORA = 12


def _vineta_hora(vineta, paso):
    """Viñeta teñida según la hora: a las 12 neutra, hacia las 3 pm más dorada (una sola mezcla por cuadro)."""
    clave = (vineta.get_size(), paso)
    if clave not in _cache:
        k = paso / PASOS_HORA
        v = vineta.copy()
        v.fill((255, int(255 - 22 * k), int(255 - 60 * k)), special_flags=pygame.BLEND_RGB_MULT)
        _cache[clave] = v
    return _cache[clave]


def dibujar(surf, cam, t, noche=False, nubes_ok=True, hora=0.0):
    w, h = surf.get_size()
    if (w, h) not in _cache:
        _cache[(w, h)] = (_nubes(), _bruma(w, h), _vineta(w, h))
    nubes, bruma, vineta = _cache[(w, h)]
    vineta = _vineta_hora(vineta, round(max(0.0, min(1.0, hora)) * PASOS_HORA))
    if noche:                                                # de noche ya hay viñeta y oscuridad propias
        return
    if not nubes_ok:                                         # adentro: solo la viñeta
        surf.blit(vineta, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        return
    ox = int(-cam.x * 0.6 + t * 9) % TAM                     # las nubes viajan con el viento y siguen al suelo
    oy = int(-cam.y * 0.6 + t * 4) % TAM
    for x in range(-ox, w, TAM):
        for y in range(-oy, h, TAM):
            surf.blit(nubes, (x, y), special_flags=pygame.BLEND_RGB_MULT)
    surf.blit(bruma, (0, 0))
    surf.blit(vineta, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
    if hora > 0.05:
        k = min(1.0, hora)
        surf.fill((int(18 * k), int(8 * k), 0), special_flags=pygame.BLEND_RGB_ADD)


_gotas = None


def llovizna(surf, t, fuerza=1.0):
    """Llovizna ligera de garúa: rayitas inclinadas que caen y salpicaduras en el piso (en pantalla)."""
    global _gotas
    w, h = surf.get_size()
    if _gotas is None:
        rng = np.random.default_rng(3)
        _gotas = (rng.random(170) * w, rng.random(170) * h, rng.uniform(520, 760, 170), rng.uniform(10, 18, 170),
                  rng.random(24) * w, rng.random(24) * h, rng.random(24))
    xs, ys, vs, ls, sx, sy, sf = _gotas
    n = int(len(xs) * fuerza)
    col = (168, 188, 222)
    for i in range(n):
        y = (ys[i] + t * vs[i]) % (h + 20) - 10
        x = (xs[i] - t * vs[i] * 0.22) % w
        pygame.draw.line(surf, col, (x, y), (x + ls[i] * 0.22, y - ls[i]))
    for i in range(int(len(sx) * fuerza)):
        k = (t * 1.6 + sf[i]) % 1
        if k < 0.35:
            r = 2 + k * 18
            pygame.draw.ellipse(surf, (150, 170, 205), (sx[i] - r, sy[i] - r * 0.35, 2 * r, r * 0.7), 1)
