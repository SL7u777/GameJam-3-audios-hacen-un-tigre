"""Sintetizador estilo consola de 8 bits (cuatro canales, como las consolas retro).

  pulso 1   -> melodía (onda cuadrada con ancho de pulso variable)
  pulso 2   -> armonía (arpegios, golpes en contratiempo o eco)
  triángulo -> bajo (escalonado en 16 niveles, como el chip original)
  ruido     -> batería (registro de desplazamiento LFSR)

Las canciones son datos (game/canciones.py): acordes por compás, una melodía
escrita como «nota/duración» en semicorcheas y el estilo de cada canal.
"""
import numpy as np

RATE = 22050
_NOTAS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_CALIDADES = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10),
              "maj7": (0, 4, 7, 11), "dim": (0, 3, 6), "aug": (0, 4, 8), "sus4": (0, 5, 7)}


def _clase(texto):
    n, i = _NOTAS[texto[0]], 1
    while i < len(texto) and texto[i] in "#b":
        n += 1 if texto[i] == "#" else -1
        i += 1
    return n, texto[i:]


def midi(nota):
    n, octava = _clase(nota)
    return n + 12 * (int(octava) + 1)


def hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def melodia(texto):
    """'E5/2 G5/2 r/4 | ...' -> [(midi, paso, duración)], pasos totales."""
    eventos, t = [], 0
    for c, compas in enumerate(texto.split("|")):
        ini = t
        for tok in compas.split():
            nota, d = tok.split("/")
            if nota != "r":
                eventos.append((midi(nota), t, int(d)))
            t += int(d)
        assert t - ini == 16, f"compás {c + 1} suma {t - ini}"
    return eventos, t


def acordes(lista):
    """['C', 'Dm G', ...] -> [(paso, duración, raíz, intervalos)]."""
    out = []
    for b, txt in enumerate(lista):
        partes = txt.split()
        d = 16 // len(partes)
        for k, a in enumerate(partes):
            raiz, calidad = _clase(a)
            out.append((b * 16 + k * d, d, raiz % 12, _CALIDADES[calidad]))
    return out


# --- patrones de cada canal (offset, semitonos o "tN" = N-ésima nota del acorde, duración) ---
BAJOS = {
    "bounce": (8, [(0, 0, 2), (2, 12, 2), (4, 7, 2), (6, 12, 2)]),
    "calypso": (8, [(0, 0, 3), (3, 7, 3), (6, 12, 2)]),
    "drive": (8, [(0, 0, 2), (2, 12, 2), (4, 0, 2), (6, 12, 2)]),
    "groove": (8, [(0, 0, 2), (3, 12, 1), (4, 0, 1), (6, 10, 2)]),
    "walk": (16, [(0, 0, 4), (4, "t1", 4), (8, "t2", 4), (12, "t1", 3), (15, -1, 1)]),
    "gallop": (8, [(0, 0, 2), (2, 0, 1), (3, 0, 1), (4, 12, 2), (6, 0, 1), (7, 0, 1)]),
    "riff": (16, [(0, 0, 2), (2, 0, 2), (4, 6, 2), (6, 7, 2), (8, 0, 2), (10, 12, 2), (12, 6, 2), (14, 7, 2)]),
    "ostinato": (8, [(0, 0, 2), (2, 0, 1), (3, 1, 1), (4, 0, 2), (6, 7, 2)]),
    "pulso": (8, [(0, 0, 1), (1, 0, 1), (2, 0, 1), (3, 1, 1), (4, 0, 1), (5, 0, 1), (6, 0, 1), (7, -1, 1)]),
    "pedal16": (16, [(i, 12 if i in (6, 14) else 0, 1) for i in range(16)]),     # pedal pesado en semicorcheas
    "acecho": (16, [(0, 0, 6), (6, 0, 2), (8, 1, 4), (12, 0, 2), (14, -1, 2)]),   # medio tiempo con vecino cromático
    "redonda": (16, [(0, 0, 16)]),                                                # una nota larga por compás
    "latido": (16, [(0, 0, 2), (3, 0, 2), (8, 0, 2), (11, 0, 2)]),               # tun-tun, tun-tun
}
BATERIAS = {
    "pop": "k.h.s.hkk.h.s.h.",
    "calypso": "k..hs.h.k..hs.hh",
    "drive": "k.h.s.h.k.h.s.h.",
    "groove": "k..h.hs.k.kh.hs.",
    "tick": "h...s...h...s...",
    "sparse": "k.......s.......",
    "march": "k.r.s.rrk.r.srrr",
    "boss": "k.k.s.k.kk..s.kh",
    "gallop": "k.hks.hkk.hks.hk",
    "merc": "k..k..s.k.k..s.h",          # sincopada y marcial
    "acecho": "k.h.h.h.s.h.h.kh",        # medio tiempo: un solo golpe de caja por compás
    "frenesi": "k.hsk.hsk.hskhss",       # frenética, para aguantar oleadas
    "latido": "k..k............",        # tun-tun (corazón)
    "latido2": "k..k....s..k....",       # tun-tun que se acelera
    "redoble": "s.s.s.s.ssssrrrr",       # redoble que anuncia algo grande
    "himno": "k...s...k.k.s...",         # marcha triunfal
    "remate": "ko..............",        # un golpe final y silencio
}


def _por_compas(estilo, b):
    """Un estilo fijo o una lista con uno por compás (se repite); «-» es silencio."""
    return estilo[b % len(estilo)] if isinstance(estilo, list) else estilo


def _tono(raiz, ints, semi, base):
    r = base + raiz
    if isinstance(semi, str):
        return r + ints[int(semi[1:]) % len(ints)]
    return r + semi


def bajo(estilo, chords, base=36):
    ev = []
    for t0, d, raiz, ints in chords:
        e = _por_compas(estilo, t0 // 16)
        if e == "-":
            continue
        largo, patron = BAJOS[e]
        for rep in range(0, d, largo):
            for off, semi, dd in patron:
                if rep + off < d:
                    ev.append((_tono(raiz, ints, semi, base), t0 + rep + off, min(dd, d - rep - off)))
    return ev


def armonia(estilo, chords, mel, base=60):
    if estilo == "echo":
        return [(m, t + 3, d) for m, t, d in mel]
    ev = []
    for t0, d, raiz, ints in chords:
        tonos = [base + raiz + i for i in ints]
        e = _por_compas(estilo, t0 // 16)
        if e in ("arp16", "arp8"):
            paso = 1 if e == "arp16" else 2
            for k, s in enumerate(range(0, d, paso)):
                ev.append((tonos[k % len(tonos)] + 12, t0 + s, paso))
        elif e == "stab":
            for k, s in enumerate(range(2, d, 4)):
                ev.append((tonos[1 + k % 2], t0 + s, 1))
        elif e == "pad":
            ev.append((tonos[1], t0, d))
    return ev


# --- síntesis -------------------------------------------------------------------------
_LFSR = None


def _ruido_lfsr():
    global _LFSR
    if _LFSR is None:
        r, bits = 1, np.empty(32767, np.float32)
        for i in range(32767):
            b = (r ^ (r >> 1)) & 1
            r = (r >> 1) | (b << 14)
            bits[i] = 1.0 if r & 1 else -1.0
        _LFSR = bits
    return _LFSR


def _env(n, ataque=0.003, caida=6.0, sostener=0.5, suelta=0.012):
    t = np.arange(n, dtype=np.float32) / RATE
    e = sostener + (1 - sostener) * np.exp(-caida * t)
    e *= np.minimum(1.0, t / ataque)
    k = min(n, int(suelta * RATE))
    if k:
        e[-k:] *= np.linspace(1, 0, k)
    return e


def _fase(f, n, vibrato=0.0):
    t = np.arange(n, dtype=np.float32) / RATE
    if vibrato:
        mod = 1 + vibrato * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.15) * 6, 0, 1)
        return np.cumsum(f * mod / RATE) % 1.0
    return (t * f) % 1.0


def _pulso(f, n, duty, vibrato=0.0):
    return np.where(_fase(f, n, vibrato) < duty, 1.0, -1.0).astype(np.float32)


def _triangulo(f, n):
    tri = 1 - 4 * np.abs(_fase(f, n) - 0.5)
    return (np.round(tri * 7.5) / 7.5).astype(np.float32)


def _golpe(tipo, n):
    ruido = _ruido_lfsr()
    t = np.arange(n, dtype=np.float32) / RATE
    if tipo == "k":
        f = 50 + 140 * np.exp(-t * 40)
        s = (np.round((1 - 4 * np.abs((np.cumsum(f) / RATE) % 1 - 0.5)) * 7.5) / 7.5) * np.exp(-t * 14)
        return 0.55 * s + 0.12 * ruido[(np.arange(n) * 0.25).astype(int) % len(ruido)] * np.exp(-t * 60)
    if tipo == "s":
        return 0.30 * ruido[(np.arange(n) * 0.9).astype(int) % len(ruido)] * np.exp(-t * 18)
    if tipo == "r":
        return 0.12 * ruido[(np.arange(n) * 0.9).astype(int) % len(ruido)] * np.exp(-t * 30)
    if tipo == "o":
        return 0.10 * ruido[np.arange(n) % len(ruido)] * np.exp(-t * 12)
    return 0.10 * ruido[np.arange(n) % 93] * np.exp(-t * 70)        # h: periódico, suena metálico


def render(c, tempo=1.0, transp=0, vueltas=1, normalizar=True):
    """Devuelve la canción c como arreglo float32 en [-1, 1]."""
    mel, pasos = melodia(c["melodia"])
    chords = acordes(c["acordes"])
    paso_s = 60.0 / (c["bpm"] * tempo) / 4
    swing = c.get("swing", 0.0)
    total = int(pasos * paso_s * RATE)
    buf = np.zeros(total * vueltas + RATE, np.float32)

    def t_de(paso):
        return (paso + (swing * 2 if paso % 4 == 2 else 0)) * paso_s

    dinamica = c.get("dinamica")                       # volumen de cada compás (crescendos, intros suaves)

    def poner(muestras, paso, vuelta):
        i0 = int((t_de(paso) + vuelta * pasos * paso_s) * RATE)
        n = min(len(muestras), len(buf) - i0)
        if n > 0:
            g = dinamica[int(paso // 16) % len(dinamica)] if dinamica else 1.0
            buf[i0:i0 + n] += muestras[:n] * g

    voces = [
        (mel, "mel"),
        (armonia(c.get("armonia", "stab"), chords, mel, c.get("arm_base", 60)), "arm"),
        (bajo(c.get("bajo", "bounce"), chords, c.get("bajo_base", 36)), "bajo"),
    ]
    mezcla = c.get("mezcla", {})                       # volumen de cada canal (1 = normal)
    for v in range(vueltas):
        for eventos, voz in voces:
            g = mezcla.get(voz, 1.0)
            for m, paso, d in eventos:
                n = max(1, int(d * paso_s * RATE * (0.92 if voz != "bajo" else 0.85)))
                f = hz(m + transp + (c.get("mel_transp", 0) if voz == "mel" else 0))
                if voz == "mel":
                    largo = d * paso_s > 0.25
                    s = _pulso(f, n, c.get("duty", 0.5), 0.012 if largo else 0.0) * 0.30
                    s *= _env(n, caida=4.0, sostener=0.6)
                elif voz == "arm":
                    eco = c.get("armonia") == "echo"
                    s = _pulso(f, n, c.get("arm_duty", 0.125) if not eco else c.get("duty", 0.5), 0.0) * (0.10 if eco else 0.12)
                    s *= _env(n, caida=8.0, sostener=0.35)
                else:
                    s = _triangulo(f, n) * 0.32 * _env(n, ataque=0.001, caida=2.0, sostener=0.8)
                poner(s * g, paso % pasos, v + paso // pasos)
        for b in range(pasos // 16):
            estilo = _por_compas(c.get("bateria", "pop"), b)
            patron = "" if estilo == "-" else BATERIAS[estilo]
            for k, ch in enumerate(patron):
                if ch != ".":
                    poner(_golpe(ch, int(0.25 * RATE)) * mezcla.get("bat", 1.0), b * 16 + k, v)
    buf = buf[:total * vueltas]
    if not normalizar:
        return buf
    pico = float(np.abs(buf).max()) or 1.0
    return buf / pico * 0.85


def jingle_apuro(c, tempo=1.0):
    """Aviso de «se acaba el tiempo»: subida cromática rápida y dos golpes."""
    raiz, _ = _clase(c["acordes"][0].split()[0])
    r = 72 + raiz % 12
    notas = " ".join(f"{_nombre(r + i)}/1" for i in range(8))
    corto = {"bpm": c["bpm"] * 1.3 * tempo, "acordes": [c["acordes"][0]], "bajo": "drive",
             "armonia": "stab", "bateria": "drive", "duty": 0.5,
             "melodia": f"{notas} r/2 {_nombre(r + 7)}/2 r/2 {_nombre(r + 12)}/2"}
    return render(corto)


def _nombre(m):
    return ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"][m % 12] + str(m // 12 - 1)
