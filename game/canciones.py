"""Canciones retro del juego (melodías propias, estilo consola de 8 bits).

Cada momento del juego tiene candidatas; Musica usa la que diga ELEGIDAS.
Duraciones en semicorcheas: cada compás suma 16.
"""

CANCIONES = {
    # ---------------- 1. Campus alegre (fase 1) ----------------------------------------
    "1a": {"titulo": "Mañana en la UNI", "bpm": 150, "swing": 0.2, "duty": 0.5,
           "acordes": ["C", "Am", "F", "G", "C", "Am", "Dm G", "C"],
           "melodia": "E5/2 G5/2 C6/3 B5/1 A5/2 G5/2 E5/4 | A5/2 C6/2 E6/4 D6/2 C6/2 A5/4 |"
                      "F5/2 A5/2 C6/2 D6/2 C6/2 A5/2 F5/2 G5/2 | B5/4 D6/2 B5/2 G5/4 r/4 |"
                      "E5/2 G5/2 C6/3 B5/1 A5/2 G5/2 E6/4 | E6/2 D6/2 C6/2 A5/2 C6/4 E6/4 |"
                      "F6/2 E6/2 D6/2 C6/2 B5/2 A5/2 G5/2 B5/2 | C6/6 G5/2 C6/4 r/4",
           "bajo": "bounce", "armonia": "stab", "bateria": "pop"},
    "1b": {"titulo": "Paseo con Manchas", "bpm": 140, "duty": 0.25,
           "acordes": ["F", "Bb", "C7", "F", "F", "Bb", "Gm C7", "F"],
           "melodia": "C5/3 F5/3 A5/2 r/2 A5/2 G5/2 F5/2 | D5/3 F5/3 Bb5/2 r/2 Bb5/2 A5/2 G5/2 |"
                      "E5/3 G5/3 C6/2 r/2 Bb5/2 A5/2 G5/2 | A5/6 F5/2 C5/2 D5/2 E5/4 |"
                      "F5/3 A5/3 C6/2 r/2 C6/2 D6/2 C6/2 | Bb5/3 D6/3 F6/2 r/2 F6/2 E6/2 D6/2 |"
                      "G5/2 Bb5/2 D6/2 C6/2 E5/2 G5/2 Bb5/2 A5/2 | F5/8 r/4 C5/2 E5/2",
           "bajo": "calypso", "armonia": "stab", "bateria": "calypso"},
    "1c": {"titulo": "Cachimbo feliz", "bpm": 165, "duty": 0.5,
           "acordes": ["G", "Em", "C", "D", "G", "Em", "C D", "G"],
           "melodia": "D5/2 G5/2 B5/2 D6/2 B5/2 G5/2 A5/2 B5/2 | G5/2 E5/2 G5/2 B5/2 E6/4 D6/4 |"
                      "C6/2 B5/2 A5/2 G5/2 E5/4 G5/4 | F#5/2 A5/2 D6/2 F#6/2 E6/4 D6/4 |"
                      "D6/2 B5/2 G5/2 B5/2 D6/2 G6/2 F#6/2 G6/2 | E6/4 B5/4 G5/2 B5/2 E6/4 |"
                      "C6/2 E6/2 G6/4 A6/2 F#6/2 D6/4 | G6/4 D6/2 B5/2 G5/4 r/4",
           "bajo": "drive", "armonia": "arp16", "bateria": "drive"},

    # ---------------- 2. Groove misterioso (fase 2) -------------------------------------
    "2a": {"titulo": "Pasillos", "bpm": 118, "swing": 0.12, "duty": 0.25,
           "acordes": ["Am", "Am", "D", "D", "Am", "Am", "F G", "Am"],
           "melodia": "r/4 E5/2 r/2 G5/2 A5/2 r/4 | C6/2 B5/2 A5/2 G5/4 E5/2 r/4 |"
                      "r/4 F#5/2 r/2 A5/2 D6/2 r/4 | C6/2 A5/2 F#5/2 E5/4 D5/2 r/4 |"
                      "r/4 E5/2 r/2 G5/2 A5/2 C6/2 D6/2 | E6/4 D6/2 C6/2 A5/6 r/2 |"
                      "F5/2 A5/2 C6/4 D6/2 B5/2 G5/4 | A5/8 r/8",
           "bajo": "groove", "armonia": "echo", "bateria": "groove"},
    "2b": {"titulo": "Algo se escucha", "bpm": 126, "duty": 0.5,
           "acordes": ["Dm", "Gm", "A7", "Dm", "Bb", "Gm", "Edim A7", "Dm"],
           "melodia": "D5/3 F5/1 A5/4 G5/2 F5/2 E5/4 | D5/3 G5/1 Bb5/4 A5/2 G5/2 F5/4 |"
                      "E5/2 C#5/2 E5/2 G5/2 A5/4 r/4 | F5/2 E5/2 D5/4 A4/2 C#5/2 D5/4 |"
                      "D6/3 C6/1 Bb5/4 F5/4 D5/4 | G5/3 A5/1 Bb5/4 D6/4 C6/4 |"
                      "Bb5/2 G5/2 E5/4 A5/2 G5/2 C#5/4 | D5/8 r/8",
           "bajo": "walk", "armonia": "pad", "bateria": "tick"},
    "2c": {"titulo": "Rumor en el aire", "bpm": 112, "duty": 0.125,
           "acordes": ["Em", "F", "Em", "F", "Em", "F", "G F", "Em"],
           "melodia": "B5/6 C6/2 B5/4 G5/4 | A5/6 G5/2 F5/4 E5/4 | B5/2 C6/2 D6/2 E6/2 D6/4 B5/4 |"
                      "C6/6 B5/2 A5/4 r/4 | E6/6 F6/2 E6/4 D6/4 | C6/6 B5/2 A5/4 G5/4 |"
                      "B5/2 D6/2 G6/4 F6/2 C6/2 A5/4 | B5/12 r/4",
           "bajo": "ostinato", "armonia": "arp8", "bateria": "sparse"},

    # ---------------- 3. Rumor tenso (fase 3; su versión rápida es el «apuro») ---------
    "3a": {"titulo": "Cuenta regresiva", "bpm": 158, "duty": 0.5,
           "acordes": ["Cm", "Ab", "Bb", "G", "Cm", "Ab", "Fm G7", "Cm"],
           "melodia": "G5/2 C6/2 Eb6/2 G6/2 F6/2 Eb6/2 D6/2 C6/2 | Eb6/4 C6/2 Ab5/2 C6/4 Eb6/4 |"
                      "D6/4 Bb5/2 F5/2 Bb5/2 D6/2 F6/4 | D6/2 B5/2 G5/2 B5/2 D6/4 G6/4 |"
                      "G6/2 F6/2 Eb6/2 D6/2 C6/2 D6/2 Eb6/2 G6/2 | Ab6/4 G6/2 F6/2 Eb6/4 C6/4 |"
                      "F6/2 Eb6/2 C6/2 Ab5/2 B5/2 D6/2 F6/2 G6/2 | C6/8 G5/2 C6/2 r/4",
           "bajo": "drive", "armonia": "arp16", "bateria": "drive"},
    "3b": {"titulo": "Persecución", "bpm": 172, "duty": 0.25,
           "acordes": ["Em", "C", "D", "B7", "Em", "C", "Am B7", "Em"],
           "melodia": "E5/2 G5/2 B5/2 E6/4 D6/2 B5/4 | C6/2 E6/2 G6/4 E6/2 C6/2 G5/4 |"
                      "D6/2 F#6/2 A6/4 F#6/2 D6/2 A5/4 | B5/4 D#6/4 F#6/4 A6/4 |"
                      "G6/2 F#6/2 E6/2 B5/2 G6/2 F#6/2 E6/2 B5/2 | C6/2 E6/2 G6/2 C7/2 B6/4 G6/4 |"
                      "A6/2 E6/2 C6/2 A5/2 B5/2 D#6/2 F#6/2 A6/2 | G6/4 F#6/4 E6/4 r/4",
           "bajo": "gallop", "armonia": "stab", "bateria": "gallop"},
    "3c": {"titulo": "Se viene el examen", "bpm": 148, "duty": 0.5,
           "acordes": ["Gm", "Eb", "Cm", "D", "Gm", "Eb", "Cm D", "Gm"],
           "melodia": "D5/4 G5/4 Bb5/4 A5/2 G5/2 | Bb5/4 G5/2 Eb5/2 G5/4 Bb5/4 |"
                      "C6/4 Eb6/4 D6/2 C6/2 Bb5/2 G5/2 | A5/4 F#5/4 D5/4 r/4 |"
                      "G5/2 Bb5/2 D6/4 D6/2 Eb6/2 D6/4 | G6/4 Eb6/4 Bb5/4 G5/4 |"
                      "C6/2 Eb6/2 G6/4 F#6/2 D6/2 A5/4 | G5/8 D5/4 G5/4",
           "bajo": "drive", "armonia": "arp8", "bateria": "tick"},

    # ---------------- 4. El Tigre (jefe) -----------------------------------------------
    "4a": {"titulo": "Fortaleza", "bpm": 136, "duty": 0.5,
           "acordes": ["Cm", "Db", "Cm", "Bdim", "Cm", "Db", "Ab G", "Cm"],
           "melodia": "C6/2 r/2 C6/2 r/2 Eb6/2 D6/2 C#6/4 | Db6/2 r/2 Db6/2 r/2 F6/2 Eb6/2 D6/4 |"
                      "C6/2 Eb6/2 G6/2 F#6/2 G6/2 Ab6/2 G6/4 | F6/2 D6/2 B5/2 Ab5/2 B5/4 G5/4 |"
                      "C6/2 G6/2 F#6/2 G6/2 C7/4 B6/4 | Bb6/2 Ab6/2 F6/2 Db6/2 Ab6/4 F6/4 |"
                      "Eb6/2 C6/2 Ab5/2 Eb6/2 D6/2 B5/2 G5/2 B5/2 | C6/12 r/4",
           "bajo": "pulso", "armonia": "pad", "bateria": "march"},
    "4b": {"titulo": "Rugido", "bpm": 150, "duty": 0.25,
           "acordes": ["Dm", "Dm", "Bb", "A", "Dm", "Dm", "Bb A", "Dm"],
           "melodia": "D5/2 F5/2 A5/2 G#5/2 A5/4 D6/4 | C6/2 A5/2 G#5/2 F5/2 D5/4 r/4 |"
                      "Bb5/2 D6/2 F6/2 E6/2 D6/4 Bb5/4 | A5/2 C#6/2 E6/2 G6/2 F6/4 E6/4 |"
                      "D6/2 r/2 D6/2 F6/2 G#6/4 A6/4 | G6/2 F6/2 E6/2 C#6/2 D6/8 |"
                      "Bb5/2 F6/2 D6/2 Bb5/2 A5/2 E6/2 C#6/2 A5/2 | D6/4 A5/4 D5/4 r/4",
           "bajo": "riff", "armonia": "stab", "bateria": "boss"},
    "4c": {"titulo": "Jefe final", "bpm": 168, "duty": 0.5,
           "acordes": ["Am", "F", "Dm", "E", "Am", "F", "Dm E", "Am"],
           "melodia": "A5/2 C6/2 E6/2 A6/2 G#6/2 A6/2 E6/4 | F6/2 E6/2 C6/2 A5/2 C6/4 F6/4 |"
                      "D6/2 F6/2 A6/2 F6/2 D6/2 A5/2 D6/4 | E6/2 G#6/2 B6/2 G#6/2 E6/4 B5/4 |"
                      "A6/2 E6/2 C6/2 A5/2 B5/2 C6/2 D6/2 E6/2 | F6/4 C6/2 A5/2 F6/2 G6/2 A6/4 |"
                      "D6/2 F6/2 A6/2 G#6/2 B6/2 G#6/2 E6/2 D6/2 | A6/8 E6/4 r/4",
           "bajo": "gallop", "armonia": "arp16", "bateria": "drive"},

    # ---------------- 5. Hey Fit dorado (estrella) -------------------------------------
    "5a": {"titulo": "Dorado", "bpm": 184, "duty": 0.5,
           "acordes": ["C", "Bb", "C", "Bb"],
           "melodia": "C6/2 C6/2 C6/2 D6/1 C6/1 r/2 E6/2 G6/4 | Bb5/2 Bb5/2 Bb5/2 C6/1 Bb5/1 r/2 D6/2 F6/4 |"
                      "C6/2 E6/2 G6/2 C7/2 G6/2 E6/2 G6/2 C7/2 | Bb6/2 F6/2 D6/2 Bb5/2 D6/2 F6/2 Bb6/4",
           "bajo": "bounce", "armonia": "arp16", "bateria": "drive"},
    "5b": {"titulo": "Turbo", "bpm": 184, "duty": 0.25,
           "acordes": ["G", "F", "G", "F"],
           "melodia": "G5/1 B5/1 D6/1 G6/1 r/2 G6/2 F6/2 G6/2 A6/4 | F5/1 A5/1 C6/1 F6/1 r/2 F6/2 E6/2 F6/2 G6/4 |"
                      "B6/2 A6/2 G6/2 D6/2 B6/2 A6/2 G6/2 D6/2 | A6/2 G6/2 F6/2 C6/2 F6/2 G6/2 A6/4",
           "bajo": "drive", "armonia": "stab", "bateria": "pop"},
    "5c": {"titulo": "Brillo", "bpm": 176, "duty": 0.5,
           "acordes": ["E", "C#m", "A", "B"],
           "melodia": "E6/1 G#6/1 B6/1 E7/1 B6/1 G#6/1 E6/2 r/2 E6/2 F#6/2 G#6/2 |"
                      "C#6/1 E6/1 G#6/1 C#7/1 G#6/1 E6/1 C#6/2 r/2 C#6/2 D#6/2 E6/2 |"
                      "A5/1 C#6/1 E6/1 A6/1 E6/1 C#6/1 A5/2 r/2 A6/2 G#6/2 F#6/2 |"
                      "B5/2 D#6/2 F#6/2 B6/2 A6/2 F#6/2 D#6/4",
           "bajo": "gallop", "armonia": "arp16", "bateria": "drive"},

    # ---------------- 6. Aula R-205 (tutorial, tranquila) -------------------------------
    "6a": {"titulo": "Pizarra", "bpm": 96, "swing": 0.15, "duty": 0.25,
           "acordes": ["Cmaj7", "Am7", "Dm7", "G7", "Cmaj7", "Am7", "Dm7 G7", "Cmaj7"],
           "melodia": "E5/4 G5/2 B5/2 A5/4 G5/4 | C5/2 E5/2 A5/4 G5/2 E5/2 r/4 |"
                      "F5/4 A5/2 C6/2 B5/2 A5/2 F5/4 | G5/6 F5/2 D5/4 r/4 |"
                      "E5/2 G5/2 B5/4 D6/2 C6/2 B5/4 | A5/4 E5/2 G5/2 C6/6 r/2 |"
                      "D6/2 C6/2 A5/2 F5/2 G5/2 B5/2 D6/4 | C6/8 r/8",
           "bajo": "walk", "armonia": "pad", "bateria": "tick"},
    "6b": {"titulo": "Primer día", "bpm": 112, "duty": 0.125,
           "acordes": ["F", "C", "Dm", "Bb", "F", "C", "Bb C", "F"],
           "melodia": "A5/2 C6/2 F6/4 E6/2 C6/2 A5/4 | G5/2 C6/2 E6/4 D6/2 C6/2 G5/4 |"
                      "F5/2 A5/2 D6/4 C6/2 A5/2 F5/4 | D5/2 F5/2 Bb5/6 r/6 |"
                      "A5/2 C6/2 F6/4 G6/2 F6/2 C6/4 | E6/2 C6/2 G5/4 C6/2 E6/2 G6/4 |"
                      "F6/2 D6/2 Bb5/4 E6/2 C6/2 G5/4 | F5/8 r/8",
           "bajo": "bounce", "armonia": "arp8", "bateria": "sparse"},

    # ---------------- 7. Comedor (hora del almuerzo) -------------------------------------
    "7a": {"titulo": "Hora del almuerzo", "bpm": 132, "swing": 0.18, "duty": 0.5,
           "acordes": ["G", "C", "D", "G", "Em", "C", "Am D7", "G"],
           "melodia": "B5/3 D6/3 G6/2 r/2 G6/2 F#6/2 E6/2 | E6/3 C6/3 G5/2 r/2 C6/2 D6/2 E6/2 |"
                      "F#6/3 D6/3 A5/2 r/2 A5/2 B5/2 C6/2 | B5/6 G5/2 D5/2 E5/2 F#5/4 |"
                      "G5/3 B5/3 E6/2 r/2 E6/2 D6/2 B5/2 | C6/3 E6/3 G6/2 r/2 G6/2 A6/2 G6/2 |"
                      "E6/2 C6/2 A5/2 C6/2 D6/2 F#6/2 A6/2 F#6/2 | G6/6 D6/2 B5/4 r/4",
           "bajo": "calypso", "armonia": "stab", "bateria": "calypso"},
    "7b": {"titulo": "Menú del día", "bpm": 120, "swing": 0.1, "duty": 0.25,
           "acordes": ["Dm7", "G7", "Cmaj7", "A7", "Dm7", "G7", "Em7 A7", "Dm7"],
           "melodia": "r/2 F5/2 A5/2 C6/2 D6/4 C6/2 A5/2 | r/2 F5/2 G5/2 B5/2 D6/4 B5/2 G5/2 |"
                      "r/2 E5/2 G5/2 B5/2 C6/2 E6/2 D6/4 | C#6/4 A5/2 E5/2 G5/4 r/4 |"
                      "r/2 D6/2 F6/2 E6/2 D6/2 C6/2 A5/4 | r/2 B5/2 D6/2 F6/2 E6/4 D6/4 |"
                      "G5/2 B5/2 E6/4 C#6/2 E6/2 G6/4 | F6/2 E6/2 D6/8 r/4",
           "bajo": "groove", "armonia": "echo", "bateria": "groove"},

    # ---------------- 8. Despacho del rector (final) -------------------------------------
    "8a": {"titulo": "Despacho", "bpm": 84, "duty": 0.5,
           "acordes": ["C", "F", "G", "C", "Am", "F", "Dm G", "C"],
           "melodia": "E5/8 G5/4 C6/4 | A5/8 F5/4 C6/4 | B5/6 A5/2 G5/4 D5/4 | E5/12 r/4 |"
                      "C6/6 B5/2 A5/4 E5/4 | F5/6 G5/2 A5/4 C6/4 | D6/4 C6/2 A5/2 B5/4 G5/4 | C6/12 r/4",
           "bajo": "walk", "armonia": "pad", "bateria": "sparse"},
    "8b": {"titulo": "Audiencia con el rector", "bpm": 100, "duty": 0.25,
           "acordes": ["Am", "F", "C", "G", "Am", "F", "Dm E7", "A"],
           "melodia": "A5/4 C6/4 E6/6 D6/2 | C6/4 A5/4 F5/6 r/2 | G5/4 C6/4 E6/4 G6/4 | F6/4 D6/4 B5/6 r/2 |"
                      "E6/2 D6/2 C6/2 B5/2 A5/4 E6/4 | F6/2 E6/2 D6/2 C6/2 A5/4 C6/4 |"
                      "D6/4 F6/4 E6/2 D6/2 B5/2 G#5/2 | A5/4 C#6/4 E6/8",
           "bajo": "ostinato", "armonia": "arp8", "bateria": "march"},

    # ---------------- 9. Modo SUSTI (frenético) -------------------------------------------
    "9a": {"titulo": "Sin piedad", "bpm": 192, "duty": 0.25,
           "acordes": ["Dm", "Bb", "C", "A", "Dm", "Bb", "Gm A", "Dm"],
           "melodia": "D6/1 D6/1 r/2 A5/2 D6/2 F6/2 E6/2 D6/2 C6/2 | Bb5/2 D6/2 F6/2 Bb6/4 A6/2 F6/2 D6/2 |"
                      "C6/2 E6/2 G6/2 C7/2 Bb6/2 G6/2 E6/2 C6/2 | A5/2 C#6/2 E6/2 A6/2 G6/2 E6/2 C#6/4 |"
                      "D6/1 D6/1 F6/2 A6/2 D7/4 C7/2 A6/4 | Bb6/2 A6/2 F6/2 D6/2 F6/2 A6/2 Bb6/4 |"
                      "G6/2 Bb6/2 D7/2 Bb6/2 A6/2 C#7/2 E7/2 C#7/2 | D7/4 A6/2 F6/2 D6/4 r/4",
           "bajo": "gallop", "armonia": "arp16", "bateria": "boss"},
    # ---------------- 10. Elige a tu personaje (SUSTI) ------------------------------------
    "10a": {"titulo": "Elige a tu pata", "bpm": 168, "duty": 0.5,
            "acordes": ["Em", "C", "D", "B7", "Em", "C", "Am B7", "Em"],
            "melodia": "E5/2 G5/2 B5/2 E6/4 D6/2 B5/2 G5/2 | C6/2 E6/2 G6/4 E6/2 C6/2 G5/4 |"
                       "D6/2 F#6/2 A6/2 D7/4 C7/2 A6/2 F#6/2 | B5/4 D#6/2 F#6/2 B6/6 r/2 |"
                       "E6/1 E6/1 r/2 B5/2 E6/2 G6/2 F#6/2 E6/2 D6/2 | C6/2 E6/2 G6/2 C7/4 B6/2 G6/2 E6/2 |"
                       "A6/2 C7/2 E7/2 C7/2 B6/2 D#7/2 F#7/2 D#7/2 | E7/6 B6/2 E6/4 r/4",
            "bajo": "riff", "armonia": "stab", "bateria": "drive"},

    # ================= Canciones nuevas (10/12) =========================================
    # Composiciones originales. De cada pista de referencia solo se tomó el clima:
    # tempo, tonalidad, tipo de progresión y curva de energía; ninguna melodía.

    # ---------------- 0. Menú (título): soñador, re menor, lento ----------------------
    "0a": {"titulo": "Sueño de cachimbo", "bpm": 80, "duty": 0.25,
           "acordes": ["Dm", "Dm", "Bb", "A", "Dm", "Dm", "G", "Bb",
                       "Gm", "Dm", "Bb", "A", "Dm", "Bb", "Gm A", "Dm"],
           "melodia": "A5/6 F5/2 D5/4 E5/4 | F5/4 A5/4 D6/8 | D6/6 C6/2 Bb5/4 F5/4 | E5/8 C#5/4 E5/4 |"
                      "A5/6 F5/2 D6/4 C6/4 | A5/4 F5/4 E5/4 D5/4 | B4/4 D5/4 G5/6 F5/2 | F5/8 r/8 |"
                      "D6/6 C6/2 Bb5/4 G5/4 | A5/6 G5/2 F5/4 D5/4 | F5/4 Bb5/4 D6/4 C6/4 | C#6/8 E6/4 C#6/4 |"
                      "D6/6 E6/2 F6/4 E6/4 | D6/4 C6/4 Bb5/4 A5/4 | G5/4 Bb5/4 A5/4 C#6/4 | D6/12 r/4",
           "bajo": "walk", "armonia": "arp16", "bateria": "sparse"},

    # ---------------- 2. Fase 2: la mentira avanza (pedal en re menor) ------------------
    "2d": {"titulo": "Casi lo creo", "bpm": 116, "swing": 0.1, "duty": 0.25,
           "acordes": ["Dm", "Dm", "Dm", "A", "Dm", "Dm", "Bb A", "Dm",
                       "Bb", "C", "Dm", "Dm", "Gm", "Bb", "Edim A7", "Dm"],
           "melodia": "r/2 D5/2 F5/2 A5/2 r/2 G5/2 F5/2 E5/2 | F5/4 D5/2 r/2 A4/4 r/4 |"
                      "r/2 D5/2 F5/2 A5/2 C6/4 Bb5/2 A5/2 | G5/2 E5/2 C#5/4 E5/4 r/4 |"
                      "r/2 A5/2 D6/2 C6/2 A5/2 F5/2 G5/2 A5/2 | F5/4 E5/2 D5/2 F5/4 A5/4 |"
                      "Bb5/4 D6/4 C#6/4 E6/4 | D6/8 r/8 |"
                      "F5/2 Bb5/2 D6/2 F6/2 E6/2 D6/2 C6/4 | E5/2 G5/2 C6/2 E6/2 D6/2 C6/2 Bb5/4 |"
                      "A5/4 D6/4 F6/4 E6/2 D6/2 | C6/2 A5/2 F5/2 D5/2 r/8 |"
                      "G5/2 Bb5/2 D6/4 C6/2 Bb5/2 A5/4 | F5/2 Bb5/2 D6/4 F6/4 D6/4 |"
                      "E6/2 G6/2 Bb5/4 C#6/2 E6/2 G6/4 | F6/2 E6/2 D6/8 r/4",
           "bajo": "ostinato", "armonia": "echo", "bateria": "groove"},

    # ---------------- 4. El Tigre (fase 3 y jefe): épico, sol# menor ------------------
    "4d": {"titulo": "Rugido de los tres audios", "bpm": 132, "duty": 0.5,
           "acordes": ["G#m", "F#", "E", "C#m", "G#m", "F#", "E", "D#",
                       "E", "F#", "G#m", "G#m", "E", "F#", "C#m D#", "G#m"],
           "melodia": "G#5/2 B5/2 D#6/2 G#6/2 F#6/2 D#6/2 B5/4 | A#5/2 C#6/2 F#6/4 E6/2 C#6/2 A#5/4 |"
                      "B5/2 E6/2 G#6/4 F#6/2 E6/2 B5/4 | C#6/4 E6/4 G#6/4 F#6/4 |"
                      "D#6/2 r/2 D#6/2 E6/2 F#6/4 G#6/4 | F#6/2 E6/2 C#6/2 A#5/2 F#5/4 A#5/4 |"
                      "G#5/2 B5/2 E6/2 G#6/2 B6/4 G#6/4 | D#6/4 A#5/4 D#6/4 A#6/4 |"
                      "B5/2 G#5/2 E5/2 G#5/2 B5/2 E6/2 G#6/4 | A#6/2 F#6/2 C#6/2 F#6/2 A#6/4 C#7/4 |"
                      "B6/4 A#6/2 G#6/2 D#6/4 B5/4 | G#5/2 B5/2 D#6/2 F#6/2 G#6/8 |"
                      "G#6/2 F#6/2 E6/2 B5/2 E6/2 F#6/2 G#6/4 | A#6/2 G#6/2 F#6/2 C#6/2 F#6/2 G#6/2 A#6/4 |"
                      "E6/2 C#6/2 G#5/2 C#6/2 D#6/2 A#5/2 D#6/2 A#6/2 | G#6/8 D#6/4 G#5/4",
           "bajo": "gallop", "armonia": "arp16", "bateria": "boss"},

    # Final verdadero: el «Rugido» de Sebas en dos caras (llega el Tigre Supremo / entran los refuerzos)
    "4e": {"titulo": "Al borde", "nota": "4d en grave y a cuentagotas, con latido: el Tigre Supremo va a rematarlos",
           "bpm": 140, "duty": 0.25, "mel_transp": -12, "arm_duty": 0.5,
           "acordes": ["G#m", "G#m", "G#m", "E", "C#m", "D#", "G#m", "D#"],
           "melodia": "G#5/4 B5/4 D#6/8 | D6/8 D#6/8 | G#5/4 B5/4 D#6/4 G#6/4 | A6/8 G#6/8 |"
                      "E6/4 D#6/4 B5/8 | C#6/4 B5/4 A#5/8 | G#5/2 B5/2 D#6/2 G#6/2 F#6/2 D#6/2 B5/4 | A#5/16",
           "bajo": ["latido"] * 4 + ["pulso"] * 4, "armonia": "pad",
           "bateria": ["latido"] * 4 + ["latido2"] * 2 + ["redoble"] * 2,
           "dinamica": [0.75, 0.75, 0.8, 0.85, 0.9, 0.95, 1.0, 1.0], "mezcla": {"bat": 0.9, "bajo": 1.4}},
    "4g": {"titulo": "Desmentido", "nota": "cierre de 4f: sus dos últimas frases y termina en Sol# mayor, sin loop",
           "bpm": 140, "duty": 0.5, "una_vez": True,
           "acordes": ["E", "F#", "G#", "G#"],
           "melodia": "G#6/2 F#6/2 E6/2 B5/2 E6/2 F#6/2 G#6/4 | A#6/2 G#6/2 F#6/2 C#6/2 F#6/2 G#6/2 A#6/4 |"
                      "D#6/2 G#6/2 C7/2 D#7/2 G#7/8 | G#7/8 r/8",
           "bajo": ["gallop", "gallop", "drive", "redonda"], "armonia": ["arp16", "arp16", "arp16", "pad"],
           "bateria": ["himno", "himno", "redoble", "remate"], "dinamica": [1.0, 1.0, 1.0, 0.9],
           "mezcla": {"bat": 1.1}},

    # ---------------- 8. Rectorado: calma en medio del caos (mi bemol) -----------------
    "8c": {"titulo": "Calma en medio del caos", "bpm": 124, "duty": 0.25,
           "acordes": ["Eb", "Eb", "Ab", "Eb", "Cm", "Ab", "Bb", "Eb",
                       "Cm", "Ab", "Bb", "Cm", "Ab", "Bb", "Fm Bb", "Eb"],
           "melodia": "G5/4 Bb5/4 Eb6/6 D6/2 | C6/4 Bb5/4 G5/8 | Ab5/4 C6/4 Eb6/4 F6/4 | G6/8 Eb6/4 Bb5/4 |"
                      "G5/4 C6/4 Eb6/6 D6/2 | C6/4 Ab5/4 Eb5/8 | F5/4 Bb5/4 D6/4 F6/4 | Eb6/12 r/4 |"
                      "Eb6/2 D6/2 C6/4 G5/4 C6/4 | Eb6/2 F6/2 Eb6/4 C6/4 Ab5/4 | D6/2 Eb6/2 F6/4 Bb6/4 F6/4 |"
                      "G6/6 F6/2 Eb6/4 D6/4 | C6/4 Eb6/4 Ab6/6 G6/2 | F6/4 D6/4 Bb5/8 |"
                      "Ab5/4 C6/4 D6/4 F6/4 | Eb6/12 r/4",
           "bajo": "walk", "armonia": "arp8", "bateria": "tick"},

    # ---------------- 10/12: SUSTI completo (selección, partida, minijefes y poderes) --------
    "10c": {"titulo": "Acecho",
           "nota": "HUNK's Theme (RE4 Remake, The Mercenaries): La menor, ~160 BPM con sensación de medio "
                        "tiempo, bajo pedal muy pesado, el acorde de Fa menor como sombra cromática",
           "bpm": 160, "duty": 0.5, "mel_transp": -12, "mezcla": {"bajo": 2.0, "mel": 0.75, "arm": 0.6},
           "acordes": ["Am", "Am", "C", "Fm", "Am", "Am", "F", "E"],
           "melodia": "A5/6 r/2 G#5/2 A5/2 C6/4 | B5/4 G#5/4 E5/8 | E5/2 G5/2 C6/6 B5/2 C6/2 D6/2 |"
                      "Eb6/4 C6/4 Ab5/6 r/2 | A5/2 r/2 A5/2 C6/2 E6/4 F6/4 | E6/2 D#6/2 E6/2 C6/2 A5/8 |"
                      "F6/4 E6/2 C6/2 A5/4 F5/4 | E5/2 F5/2 G#5/4 B5/4 r/4",
           "bajo": "pedal16", "armonia": "pad", "bateria": "acecho"},
    "9c": {"titulo": "La salvación corre (ajustada)",
            "nota": "«La salvación corre» de Sebas ajustada: melodía una octava abajo y pulso redondo para que no "
                         "chille, un poco menos rápida, más bajo y batería frenética en la segunda mitad",
            "bpm": 166, "duty": 0.5, "mel_transp": -12, "mezcla": {"bajo": 1.5, "mel": 0.9, "arm": 0.8},
            "dinamica": [0.85] * 8 + [1.0] * 8,
            "acordes": ["F#m", "C#m", "F#m", "E", "F#m", "C#m", "D", "E",
                       "D", "E", "F#m", "F#m", "D", "E", "Bm C#", "F#m"],
            "melodia": "F#5/2 A5/2 C#6/2 F#6/2 E6/2 C#6/2 A5/2 C#6/2 | E6/4 C#6/2 G#5/2 E5/4 G#5/4 |"
                       "A5/2 C#6/2 F#6/2 A6/2 G#6/2 F#6/2 C#6/4 | B5/2 E6/2 G#6/2 B6/2 A6/2 G#6/2 E6/4 |"
                       "F#6/1 F#6/1 r/2 C#6/2 F#6/2 A6/4 G#6/2 F#6/2 | E6/2 G#6/2 C#7/4 B6/2 G#6/2 E6/4 |"
                       "F#6/2 A6/2 D7/4 C#7/2 A6/2 F#6/4 | E6/2 G#6/2 B6/2 E7/2 D7/4 B6/4 |"
                       "A6/2 F#6/2 D6/2 F#6/2 A6/4 D7/4 | B6/2 G#6/2 E6/2 G#6/2 B6/4 E7/4 |"
                       "C#7/4 B6/2 A6/2 G#6/2 F#6/2 E6/2 C#6/2 | F#6/8 r/4 C#6/2 E6/2 |"
                       "F#6/2 D6/2 A5/2 D6/2 F#6/2 A6/2 D7/4 | E7/2 B6/2 G#6/2 E6/2 G#6/2 B6/2 E7/4 |"
                       "D7/2 B6/2 F#6/2 B6/2 C#7/2 G#6/2 C#7/2 G#6/2 | F#6/4 C#6/4 F#5/4 r/4",
            "bajo": "gallop", "armonia": "stab", "bateria": ["drive"] * 7 + ["redoble"] + ["frenesi"] * 7 + ["redoble"]},
    "9d": {"titulo": "Reenviado",
            "nota": "Hermana de 9c: misma tonalidad (Fa# menor) y el mismo arpegio de arranque, pero convertido "
                         "en un riff pesado con silencios; el Sol mayor le da la amenaza",
            "bpm": 150, "duty": 0.5, "mezcla": {"bajo": 1.7, "arm": 0.8},
            "dinamica": [0.9] * 8 + [1.0] * 8,
            "acordes": ["F#m", "F#m", "D", "C#", "F#m", "F#m", "G", "C#",
                        "Bm", "C#m", "D", "E", "F#m", "D", "G", "C#"],
            "melodia": "F#5/2 r/2 F#5/2 A5/2 C#6/4 F#6/4 | E6/2 C#6/2 A5/2 C#6/2 F#5/8 |"
                       "F#5/2 r/2 F#5/2 A5/2 D6/4 F#6/4 | F6/4 C#6/4 G#5/4 F5/4 |"
                       "F#5/2 r/2 F#5/2 A5/2 C#6/4 F#6/4 | A6/2 G#6/2 F#6/2 C#6/2 A5/8 |"
                       "G5/2 B5/2 D6/2 G6/2 F#6/4 D6/4 | F6/4 G#6/4 C#6/8 |"
                       "D6/2 C#6/2 B5/2 F#5/2 B5/4 D6/4 | E6/2 D#6/2 C#6/2 G#5/2 C#6/4 E6/4 |"
                       "F#6/2 E6/2 D6/2 A5/2 D6/4 F#6/4 | G#6/4 E6/4 B5/4 G#5/4 |"
                       "F#6/6 E6/2 C#6/4 A5/4 | F#6/6 E6/2 D6/4 A5/4 | G6/6 F#6/2 D6/4 B5/4 |"
                       "G#5/2 C#6/2 F6/2 G#6/2 r/8",
            "bajo": "pedal16", "armonia": "arp16",
            "bateria": ["boss"] * 7 + ["redoble"] + ["frenesi"] * 7 + ["redoble"]},
    "5d": {"titulo": "Dorado desatado",
            "nota": "Nueva, versión rockera: Re mayor con el Do prestado, bajo al galope y batería frenética",
            "bpm": 180, "duty": 0.5, "mezcla": {"bajo": 1.5, "arm": 0.75},
            "acordes": ["D", "C", "G", "D", "D", "C", "G", "A"],
            "melodia": "D5/2 F#5/2 A5/2 D6/2 F#5/2 A5/2 D6/4 | C6/2 E5/2 G5/2 C6/2 E6/4 C6/4 |"
                       "B5/2 D6/2 G6/4 F#6/2 E6/2 D6/4 | A5/8 F#5/4 A5/4 |"
                       "D5/2 F#5/2 A5/2 D6/2 F#5/2 A5/2 D6/4 | E6/2 D6/2 C6/2 G5/2 E5/4 G5/4 |"
                       "B5/2 C6/2 D6/2 G6/2 F#6/4 D6/4 | E6/4 C#6/4 A5/2 B5/2 C#6/2 E6/2",
            "bajo": "gallop", "armonia": "arp16", "bateria": "frenesi"},
}

CANCIONES["4f"] = dict(CANCIONES["4d"], titulo="No nos rendimos", bpm=140, arm_duty=0.25,
                       nota="4d tal cual con marcha y galope; la segunda vuelta sube un tono y se pone frenética",
                       bateria=["himno"] * 7 + ["redoble"] + ["gallop"] * 7 + ["redoble"], mezcla={"bat": 1.1},
                       segunda={"transp": 2, "bateria": ["frenesi"] * 15 + ["redoble"], "mezcla": {"bat": 1.2, "mel": 1.1}})

MOMENTOS = {
    "1": "Campus alegre (fase 1)", "2": "Groove misterioso (fase 2)", "3": "Rumor tenso (fase 3)",
    "4": "El Tigre (jefe)", "5": "Hey Fit dorado",
    "6": "Aula R-205 (tutorial)", "7": "Comedor (almuerzo)", "8": "Despacho del rector (final)",
    "0": "Menú (título)", "9": "Modo SUSTI",
}

# canción que usa el juego en cada momento (se cambia cuando el equipo escoja)
ELEGIDAS = {"titulo": "0a", "fase1": "1b", "fase2": "2d", "tigre": "4d", "dorado": "5a", "apuro": "4d",
            "aula": "6a", "rectorado": "8c", "susti": "9c", "susti_jefe": "9d", "poder": "5d", "elegir": "10c",
            "supremo": "4e", "rendirse": "4f", "desmentido": "4g"}
