"""Balón de fútbol en pixel art: esfera con pentágonos y costuras, sombreada y girando."""
import math

import pygame

LADO, CUADROS = 28, 20
_cuadros, _cache = [], {}


def _uno(v):
    n = math.sqrt(sum(c * c for c in v))
    return tuple(c / n for c in v)


def _centros():
    """Los 12 pentágonos y 20 hexágonos de un balón clásico (vértices y caras de un icosaedro)."""
    f = (1 + 5 ** 0.5) / 2
    verts = [_uno(v) for a in (-1, 1) for b in (-f, f) for v in ((0, a, b), (a, b, 0), (b, 0, a))]
    punto = lambda a, b: sum(i * j for i, j in zip(a, b))
    arista = max(punto(verts[0], v) for v in verts[1:])
    caras = []
    for i, a in enumerate(verts):
        for j in range(i + 1, 12):
            for k in range(j + 1, 12):
                b, c = verts[j], verts[k]
                if min(punto(a, b), punto(a, c), punto(b, c)) > arista - 0.01:
                    caras.append(_uno([a[t] + b[t] + c[t] for t in range(3)]))
    return [(v, True) for v in verts] + [(v, False) for v in caras]


def _pintar(ang, centros):
    s = pygame.Surface((LADO, LADO), pygame.SRCALPHA)
    eje = _uno((1.0, 0.45, 0.3))
    ca, sa = math.cos(ang), math.sin(ang)
    luz = _uno((-0.5, -0.65, 0.6))
    medio = LADO / 2
    for py in range(LADO):
        for px in range(LADO):
            x, y = (px + 0.5 - medio) / medio, (py + 0.5 - medio) / medio
            d2 = x * x + y * y
            if d2 > 1:
                continue
            if d2 > 0.84:
                s.set_at((px, py), (26, 22, 34))
                continue
            n = (x, y, math.sqrt(1 - d2))
            e = sum(i * j for i, j in zip(eje, n))                  # girar el punto (Rodrigues)
            cr = (eje[1] * n[2] - eje[2] * n[1], eje[2] * n[0] - eje[0] * n[2], eje[0] * n[1] - eje[1] * n[0])
            m = [n[t] * ca + cr[t] * sa + eje[t] * e * (1 - ca) for t in range(3)]
            cerca = sorted(((m[0] * v[0] + m[1] * v[1] + m[2] * v[2] + (0.012 if penta else 0), penta)
                            for v, penta in centros), reverse=True)[:2]
            if cerca[0][1]:
                base = (48, 46, 62)
            elif cerca[0][0] - cerca[1][0] < 0.014:
                base = (150, 152, 170)                              # costura
            else:
                base = (248, 248, 244)
            i = max(0.0, sum(a * b for a, b in zip(n, luz)))
            tono = 1.0 if i > 0.62 else 0.88 if i > 0.35 else 0.72 if i > 0.1 else 0.58
            col = [int(base[0] * tono), int(base[1] * tono), min(255, int(base[2] * tono + 14 * (1 - tono)))]
            if i > 0.955:
                col = [255, 255, 255]
            s.set_at((px, py), col)
    return s


def balon(r, giro):
    """Superficie del balón de radio r; giro en radianes."""
    if not _cuadros:
        centros = _centros()
        _cuadros.extend(_pintar(i / CUADROS * math.tau, centros) for i in range(CUADROS))
    i = int(giro / math.tau * CUADROS) % CUADROS
    clave = (max(3, int(r)), i)
    if clave not in _cache:
        _cache[clave] = pygame.transform.scale(_cuadros[i], (clave[0] * 2, clave[0] * 2))
    return _cache[clave]


def dibujar(surf, centro, r, giro):
    img = balon(r, giro)
    surf.blit(img, img.get_rect(center=(int(centro[0]), int(centro[1]))))
