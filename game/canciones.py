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
}

MOMENTOS = {
    "1": "Campus alegre (fase 1)", "2": "Groove misterioso (fase 2)", "3": "Rumor tenso (fase 3)",
    "4": "El Tigre (jefe)", "5": "Hey Fit dorado",
    "6": "Aula R-205 (tutorial)", "7": "Comedor (almuerzo)", "8": "Despacho del rector (final)",
    "9": "Modo SUSTI",
}

# Propuestas nuevas (10-dic), originales e inspiradas en referencias del equipo: mismo carácter (tonalidad,
# tempo, peso del bajo, ritmo), no las mismas melodías. Exportar: python tools/exportar_musica.py
PROPUESTAS = {
    "p1": {"titulo": "Operación Rectorado", "momento": "Menú",
           "inspirada": "Resident Evil 4 Remake – The Mercenaries (tema principal): La menor, ~143 BPM, "
                        "bajo pesado, acordes prestados (Sol menor, Re mayor) que le dan aire épico y oscuro",
           "bpm": 143, "duty": 0.5, "mel_transp": -12, "mezcla": {"bajo": 1.9, "mel": 0.8, "arm": 0.7},
           "acordes": ["Am", "F", "Gm", "D", "Am", "F", "Bb C", "E"],
           "melodia": "A4/4 E5/4 A5/6 G5/2 | F5/3 E5/3 C5/2 A4/8 | D5/4 G5/4 Bb5/6 A5/2 | A5/3 F#5/3 D5/2 A4/8 |"
                      "A5/2 B5/2 C6/4 E6/4 D6/2 C6/2 | C6/3 A5/3 F5/2 C6/4 A5/4 | D6/4 Bb5/4 E6/4 C6/4 |"
                      "B5/2 G#5/2 E5/4 G#5/4 B5/4",
           "bajo": "riff", "armonia": "stab", "bateria": "merc"},
    "p2": {"titulo": "Rumor en el campus", "momento": "Campaña (fases)",
           "inspirada": "«The High-Schooler who Spirited Away in a Dream» y «The Lie that Nearly Sealed the "
                        "Student's Fate» (Otherworldly Paradox): La menor, ~160 BPM, melodía brillante y rápida, "
                        "Lam–Rem–Fa–Mi (menor armónica)",
           "bpm": 160, "duty": 0.25, "mezcla": {"bajo": 0.25, "mel": 1.5, "arm": 1.3},
           "acordes": ["Am", "Dm", "F", "E", "Am", "Dm", "F E", "Am"],
           "melodia": "E5/1 A5/1 C6/1 E6/1 D6/2 C6/2 B5/2 C6/2 A5/4 | F5/1 A5/1 D6/1 F6/1 E6/2 D6/2 C6/2 D6/2 A5/4 |"
                      "C6/2 A5/2 F5/2 A5/2 C6/2 F6/2 E6/2 C6/2 | B5/2 G#5/2 E5/2 G#5/2 B5/4 E6/4 |"
                      "A6/3 G#6/1 A6/2 E6/2 C6/2 E6/2 A5/4 | F6/3 E6/1 D6/2 A5/2 F5/2 A5/2 D6/4 |"
                      "C6/2 D6/2 E6/2 F6/2 G#6/2 F6/2 E6/2 D6/2 | C6/2 B5/2 A5/8 r/4",
           "bajo": "drive", "armonia": "arp16", "bateria": "drive"},
    "p3": {"titulo": "Acecho", "momento": "El Tigre (jefe)",
           "inspirada": "HUNK's Theme (RE4 Remake, The Mercenaries): La menor, ~160 BPM con sensación de medio "
                        "tiempo, bajo pedal muy pesado, el acorde de Fa menor como sombra cromática",
           "bpm": 160, "duty": 0.5, "mel_transp": -12, "mezcla": {"bajo": 2.0, "mel": 0.75, "arm": 0.6},
           "acordes": ["Am", "Am", "C", "Fm", "Am", "Am", "F", "E"],
           "melodia": "A5/6 r/2 G#5/2 A5/2 C6/4 | B5/4 G#5/4 E5/8 | E5/2 G5/2 C6/6 B5/2 C6/2 D6/2 |"
                      "Eb6/4 C6/4 Ab5/6 r/2 | A5/2 r/2 A5/2 C6/2 E6/4 F6/4 | E6/2 D#6/2 E6/2 C6/2 A5/8 |"
                      "F6/4 E6/2 C6/2 A5/4 F5/4 | E5/2 F5/2 G#5/4 B5/4 r/4",
           "bajo": "pedal16", "armonia": "pad", "bateria": "acecho"},
    "p4": {"titulo": "Última resistencia", "momento": "Modo SUSTI",
           "inspirada": "Bite By Night – The Last Dance (Ennard): La menor, ~162 BPM, mucho bajo, va y viene entre "
                        "Mi y La menor y sube con Fa y Si bemol; energía que no baja hasta el final",
           "bpm": 168, "duty": 0.25, "mezcla": {"bajo": 1.6, "arm": 0.8},
           "acordes": ["E", "Am", "E", "Am", "F", "Bb", "G", "E"],
           "melodia": "B5/2 B5/2 B5/2 G#5/2 E5/4 G#5/4 | A5/2 C6/2 E6/4 D6/2 C6/2 A5/4 |"
                      "B5/2 D6/2 E6/2 G#6/2 F6/2 E6/2 D6/4 | C6/4 A5/4 E5/8 |"
                      "A5/2 C6/2 F6/2 E6/2 F6/2 A6/2 G6/4 | F6/2 D6/2 Bb5/4 D6/2 F6/2 Bb6/4 |"
                      "G6/2 F6/2 D6/2 B5/2 D6/2 G6/2 F6/4 | E6/4 G#6/4 B6/4 r/4",
           "bajo": "gallop", "armonia": "arp16", "bateria": "frenesi"},
}

PROPUESTAS.update({
    "p2b": {"titulo": "Rumor en el campus II", "momento": "Campaña (fases)",
            "inspirada": "Variante de p2: 16 compases, la segunda mitad pasa a Do mayor (relativo) y vuelve; más rápida",
            "bpm": 168, "duty": 0.25, "mezcla": {"bajo": 0.35, "mel": 1.4, "arm": 1.2},
            "acordes": ["Am", "Dm", "F", "E", "Am", "Dm", "F E", "Am", "C", "G", "F", "E", "Am", "G", "F E", "Am"],
            "melodia": "A5/2 C6/2 E6/2 A6/2 G#6/2 E6/2 C6/2 E6/2 | F6/2 D6/2 A5/2 D6/2 F6/4 E6/2 D6/2 |"
                       "C6/1 D6/1 C6/1 A5/1 F5/4 A5/2 C6/2 F6/4 | E6/3 D6/1 B5/2 G#5/2 E5/4 r/4 |"
                       "A5/1 B5/1 C6/1 D6/1 E6/4 A6/4 E6/4 | F6/1 E6/1 D6/1 C6/1 D6/4 A5/4 F5/4 |"
                       "C6/2 A5/2 F6/2 C6/2 B5/2 G#5/2 E6/2 B5/2 | A5/4 E6/4 A6/6 r/2 |"
                       "G6/3 E6/1 C6/2 E6/2 G6/4 C7/4 | B6/2 A6/2 G6/2 D6/2 B5/4 G5/4 |"
                       "A5/2 C6/2 F6/2 A6/2 G6/2 F6/2 E6/2 F6/2 | G#6/4 E6/4 B5/4 G#5/4 |"
                       "A6/2 E6/2 C6/2 A5/2 C6/2 E6/2 A6/4 | G6/2 D6/2 B5/2 G5/2 B5/2 D6/2 G6/4 |"
                       "F6/2 E6/2 D6/2 C6/2 B5/2 C6/2 D6/2 G#6/2 | A6/8 E6/4 r/4",
            "bajo": "bounce", "armonia": "arp16",
            "bateria": ["drive"] * 7 + ["redoble"] + ["gallop"] * 7 + ["redoble"]},
    "p3b": {"dinamica": [0.45, 0.5, 0.55, 0.65, 0.75, 0.85, 1.0, 0.9], "titulo": "Acecho (tun tun)", "momento": "El Tigre (jefe)",
            "inspirada": "Variante de p3 (HUNK's Theme): un latido tun-tun que se va acelerando, melodía casi muda",
            "bpm": 150, "duty": 0.5, "mel_transp": -12, "mezcla": {"bajo": 2.0, "mel": 0.8, "arm": 0.5},
            "acordes": ["Am", "Am", "Am", "Am", "Fm", "Fm", "E", "E"],
            "melodia": "r/8 A5/8 | G#5/8 E5/8 | r/8 A5/4 C6/4 | B5/12 r/4 | r/8 Ab5/8 | G5/4 F5/4 Eb5/8 |"
                       "E5/4 F5/4 G#5/4 B5/4 | A5/12 r/4",
            "bajo": "latido", "armonia": "pad",
            "bateria": ["latido", "latido", "latido", "latido2", "latido2", "latido2", "redoble", "latido2"]},
    "p5": {"dinamica": [0.35, 0.4, 0.45, 0.5, 0.65, 0.75, 1.0, 0.55], "titulo": "Tigre Supremo", "momento": "El Tigre Supremo se forma (todo parece perdido)",
           "inspirada": "Lamento: el bajo baja de semitono en semitono (La, Sol#, Sol, Fa#, Fa...), lento; "
                        "al final solo queda el latido",
           "bpm": 70, "duty": 0.5, "mel_transp": -12, "mezcla": {"bajo": 1.6, "arm": 0.9},
           "acordes": ["Am", "G#dim", "Gm", "F#dim", "F", "Fm", "E", "E"],
           "melodia": "E6/8 C6/4 A5/4 | B5/8 G#5/8 | Bb5/8 G5/4 D5/4 | A5/8 F#5/4 C6/4 | C6/6 A5/2 F5/8 |"
                      "Ab5/6 G5/2 F5/8 | G#5/4 B5/4 E6/4 D6/4 | B5/16",
           "bajo": "redonda", "armonia": "pad",
           "bateria": ["-", "-", "-", "-", "latido", "latido", "redoble", "latido"]},
    "p6": {"dinamica": [0.5, 0.6, 0.7, 0.85] + [1.0] * 12, "titulo": "Llegan todos", "momento": "Última batalla: llega la gente que ayudaste",
           "inspirada": "De La menor (todo perdido) a La mayor (triunfo): redoble, marcha y un final épico "
                        "con Fa–Sol–La",
           "bpm": 152, "duty": 0.5, "mezcla": {"bajo": 1.3},
           "acordes": ["Am", "F", "G", "E", "A", "E", "F#m", "D", "A", "E", "D E", "A", "F", "G", "A", "A"],
           "melodia": "A5/4 C6/4 E6/4 A6/4 | A6/4 F6/4 C6/4 F6/4 | G6/4 D6/4 B5/4 D6/4 |"
                      "E6/2 E6/2 E6/2 E6/2 G#6/4 B6/4 | A6/6 E6/2 C#6/4 E6/4 | B6/6 G#6/2 E6/4 B5/4 |"
                      "C#7/6 A6/2 F#6/4 A6/4 | A6/4 F#6/4 D6/4 F#6/4 | E6/2 A6/2 C#7/4 B6/2 A6/2 E6/4 |"
                      "G#6/2 B6/2 E7/4 D7/2 B6/2 G#6/4 | F#6/2 A6/2 D7/4 E7/2 D7/2 B6/4 | C#7/8 A6/4 r/4 |"
                      "A6/4 C7/4 F6/4 C7/4 | B6/4 D7/4 G6/4 D7/4 | C#7/4 E7/4 A6/4 E7/4 | A6/12 r/4",
           "bajo": "gallop", "armonia": "arp16",
           "bateria": ["redoble", "redoble", "march", "redoble", "himno", "himno", "himno", "himno",
                       "drive", "drive", "drive", "redoble", "drive", "drive", "redoble", "himno"]},
    "p7": {"titulo": "Espada de la Verdad", "momento": "Remate final (triunfo)",
           "inspirada": "Himno en Re mayor: la verdad gana; marcha triunfal y melodía que sube",
           "bpm": 138, "duty": 0.5,
           "acordes": ["D", "A", "Bm", "G", "D", "A", "G A", "D"],
           "melodia": "D6/4 F#6/4 A6/6 F#6/2 | E6/4 C#6/4 A5/8 | B5/2 C#6/2 D6/4 F#6/4 B6/4 | A6/4 G6/4 D6/8 |"
                      "F#6/2 G6/2 A6/4 D7/6 C#7/2 | B6/4 A6/4 E6/4 C#6/4 | B6/4 D7/4 C#7/4 E7/4 | D7/12 r/4",
           "bajo": "drive", "armonia": "stab", "bateria": "himno"},
    "p8": {"titulo": "Abismo", "momento": "SUSTI / Tigre",
           "inspirada": "Dark of the Depths (Hello Lady!): 129 BPM, casi todo sub-bajo, Do menor con Sol mayor",
           "bpm": 129, "duty": 0.5, "mel_transp": -12, "bajo_base": 24, "mezcla": {"bajo": 2.2, "mel": 0.7, "arm": 0.4},
           "acordes": ["Cm", "Cm", "G", "G", "Cm", "Ab", "Dm G", "Cm"],
           "melodia": "C5/2 C5/2 Eb5/2 C5/2 G5/4 F5/4 | Eb5/4 D5/4 C5/8 | B4/2 D5/2 G5/4 F5/2 D5/2 B4/4 |"
                      "C5/2 B4/2 G4/12 | G5/2 G5/2 Ab5/2 G5/2 Eb5/4 C5/4 | Ab5/4 G5/4 F5/4 Eb5/4 |"
                      "D5/4 F5/4 B4/4 D5/4 | C5/12 r/4",
           "bajo": "pedal16", "armonia": "pad", "bateria": "merc"},
    "p9": {"titulo": "Paso bloqueado", "momento": "Menú / la reja del Rectorado",
           "inspirada": "A Barred Path (Hello Lady!): 143 BPM, pedal en La menor, tensión constante",
           "bpm": 143, "duty": 0.25, "mel_transp": -12, "mezcla": {"bajo": 1.8, "mel": 0.9},
           "acordes": ["Am", "Am", "D", "Am", "Am", "Am", "C D", "Am"],
           "melodia": "A5/2 r/2 A5/2 C6/2 B5/2 A5/2 E5/4 | A5/2 r/2 A5/2 C6/2 D6/4 E6/4 | F#6/4 D6/4 A5/4 D6/4 |"
                      "E6/4 C6/4 A5/8 | E6/2 E6/2 D6/2 C6/2 B5/4 A5/4 | C6/2 B5/2 A5/2 G#5/2 A5/8 |"
                      "G5/4 C6/4 F#5/4 A5/4 | A5/12 r/4",
           "bajo": "ostinato", "armonia": "echo", "bateria": "march"},
    "p10": {"titulo": "Dominio", "momento": "El Tigre (jefe)",
            "inspirada": "Baki – Dominance: 117 BPM, groove pesado en La menor, acorde de Fa# disminuido",
            "bpm": 117, "duty": 0.5, "mel_transp": -12, "mezcla": {"bajo": 1.8},
            "acordes": ["Am", "Am", "F#dim", "E", "Am", "Am", "F", "E"],
            "melodia": "A5/4 r/2 A5/2 C6/4 A5/4 | E6/6 D6/2 C6/4 B5/4 | C6/4 A5/4 F#5/8 | G#5/4 B5/4 E6/8 |"
                       "A6/4 E6/4 C6/4 A5/4 | B5/2 C6/2 D6/4 E6/8 | F6/4 E6/4 C6/4 A5/4 | G#5/4 E5/4 B4/8",
            "bajo": "groove", "armonia": "stab", "bateria": "boss"},
    "p11": {"titulo": "Nuevo enemigo", "momento": "Llega un minijefe",
            "inspirada": "Dragon Ball Super – A Dangerous New Enemy: 160 BPM, Lam–Sol–Solm–Fa, empuje constante",
            "bpm": 160, "duty": 0.25,
            "acordes": ["Am", "Am", "G", "G", "Am", "Am", "Gm", "F E"],
            "melodia": "A5/2 A5/2 C6/2 A5/2 E6/4 A5/4 | D6/2 C6/2 B5/2 C6/2 A5/8 | G5/2 G5/2 B5/2 G5/2 D6/4 G5/4 |"
                       "C6/2 B5/2 A5/2 B5/2 G5/8 | A6/4 G6/2 E6/2 A6/4 G6/2 E6/2 | C6/2 D6/2 E6/4 A5/8 |"
                       "Bb5/4 D6/4 G6/4 F6/4 | E6/4 F6/4 G#6/4 B6/4",
            "bajo": "gallop", "armonia": "arp16", "bateria": "drive"},
    "p12": {"titulo": "Muerte súbita", "momento": "Último minuto (apuro)",
            "inspirada": "Clash Royale – Muerte súbita: 161 BPM, Do mayor que se oscurece a Sol menor y Fa menor",
            "bpm": 161, "duty": 0.5,
            "acordes": ["C", "C", "Gm", "Gm", "Fm", "Fm", "C G", "C"],
            "melodia": "C6/2 E6/2 G6/2 C7/2 G6/2 E6/2 C6/4 | D6/2 E6/2 F6/2 G6/2 E6/8 |"
                       "G6/2 Bb6/2 D7/4 Bb6/2 G6/2 D6/4 | F6/2 G6/2 Bb6/4 G6/8 | F6/2 Ab6/2 C7/4 Ab6/2 F6/2 C6/4 |"
                       "Eb6/2 F6/2 Ab6/4 F6/8 | E6/4 G6/4 D6/4 B5/4 | C6/4 G6/4 C7/4 r/4",
            "bajo": "bounce", "armonia": "stab", "bateria": ["pop", "pop", "pop", "redoble"]},
    "p13": {"dinamica": [0.3] * 4 + [0.55] * 4 + [0.8] * 4 + [1.0] * 4, "titulo": "La línea", "momento": "Historieta / intro",
            "inspirada": "Twenty One Pilots – The Line (Arcane): empieza casi en silencio y crece hasta explotar; "
                         "La menor, ~144 BPM",
            "bpm": 144, "duty": 0.25,
            "acordes": ["Am", "C", "Em", "D", "Am", "C", "Em", "D", "Am", "C", "Em", "D", "Am", "C", "D E", "Am"],
            "melodia": "E5/8 A5/8 | G5/8 E5/8 | B5/8 G5/8 | A5/8 F#5/8 | A5/2 B5/2 C6/4 E6/8 | D6/2 C6/2 B5/4 G5/8 |"
                       "E6/2 D6/2 B5/4 G5/8 | F#5/4 A5/4 D6/8 | A6/4 E6/2 C6/2 E6/4 A6/4 | G6/4 E6/2 C6/2 G6/4 C7/4 |"
                       "B6/4 G6/2 E6/2 B6/4 G6/4 | A6/4 F#6/4 D6/4 F#6/4 | E7/4 C7/4 A6/8 | D7/4 C7/4 G6/8 |"
                       "F#6/4 A6/4 G#6/4 B6/4 | A6/12 r/4",
            "bajo": ["redonda"] * 4 + ["drive"] * 12, "armonia": "arp8",
            "bateria": ["-", "-", "-", "-", "sparse", "sparse", "tick", "tick",
                        "drive", "drive", "drive", "drive", "drive", "drive", "redoble", "drive"]},
    "p14": {"dinamica": [0.7, 0.75, 0.8, 0.85, 1.0, 0.9, 0.85, 0.6], "titulo": "La derrota", "momento": "Pantalla de derrota",
            "inspirada": "Gravity Falls – The Defeat: lenta y triste, Do mayor que se nubla con Fa menor",
            "bpm": 76, "duty": 0.5,
            "acordes": ["C", "Am", "F", "G", "C", "Am", "Fm", "C"],
            "melodia": "E5/6 G5/2 C6/8 | B5/4 A5/4 E5/8 | F5/4 A5/4 C6/6 D6/2 | D6/8 B5/8 | C6/6 D6/2 E6/8 |"
                       "E6/4 D6/4 C6/8 | Ab5/4 C6/4 F6/4 Eb6/4 | E5/16",
            "bajo": "redonda", "armonia": "arp8",
            "bateria": ["-", "-", "sparse", "sparse", "sparse", "sparse", "sparse", "-"]},
    "p15": {"titulo": "Es solo un aparato", "momento": "Misiones / Willy o Darcy",
            "inspirada": "It's just a gadget: Sol menor, juguetona, casi sin bajo, notas cortas con silencios",
            "bpm": 144, "duty": 0.125, "mezcla": {"bajo": 0.4},
            "acordes": ["Gm", "Gm", "F", "F", "Gm", "Bb", "F", "G"],
            "melodia": "G5/2 r/2 Bb5/2 r/2 D6/2 r/2 C6/2 Bb5/2 | A5/2 G5/2 r/4 D5/2 G5/2 r/4 |"
                       "F5/2 r/2 A5/2 r/2 C6/2 r/2 Bb5/2 A5/2 | G5/2 F5/2 r/4 C5/2 F5/2 r/4 |"
                       "D6/2 C6/2 Bb5/2 A5/2 G5/2 A5/2 Bb5/4 | F6/2 D6/2 Bb5/4 F5/2 Bb5/2 D6/4 |"
                       "C6/2 A5/2 F5/4 A5/2 C6/2 F6/4 | B5/4 D6/4 G6/4 r/4",
            "bajo": "walk", "armonia": "stab", "bateria": "tick"},
    "p16": {"titulo": "Sin respiro", "momento": "Modo SUSTI",
            "inspirada": "Wesker's Theme (RE4 Remake): 152 BPM, energía al máximo todo el tiempo, Lam–Mi–Sol–Sim",
            "bpm": 152, "duty": 0.5, "mel_transp": -12, "mezcla": {"bajo": 1.6},
            "acordes": ["Am", "E", "G", "Bm", "Am", "E", "G", "Em"],
            "melodia": "A5/2 C6/2 E6/2 A5/2 C6/2 E6/2 A6/4 | G#6/2 E6/2 B5/2 G#5/2 B5/2 E6/2 G#6/4 |"
                       "G6/2 D6/2 B5/2 G5/2 B5/2 D6/2 G6/4 | F#6/2 D6/2 B5/2 F#5/2 B5/2 D6/2 F#6/4 |"
                       "A6/4 G6/2 E6/2 C6/4 E6/4 | B6/4 G#6/2 E6/2 B5/4 G#6/4 | D7/4 B6/2 G6/2 D6/4 B6/4 |"
                       "E6/4 G6/4 B6/4 E7/4",
            "bajo": "riff", "armonia": "arp16", "bateria": "boss"},
    # remixes de canciones propias del juego
    "r1": dict(CANCIONES["4c"], titulo="Jefe final (remix)", momento="El Tigre (jefe)",
               inspirada="Remix de 4c «Jefe final»: más rápido, bajo pedal y batería de jefe con redoble",
               bpm=176, duty=0.25, bajo="pedal16", bateria=["boss", "boss", "boss", "redoble"], mezcla={"bajo": 1.5}),
    "r2": dict(CANCIONES["9a"], titulo="Sin piedad (remix)", momento="Modo SUSTI",
               inspirada="Remix de 9a «Sin piedad»: batería frenética y bajo de riff", bateria="frenesi", bajo="riff",
               bpm=200, mezcla={"bajo": 1.3}),
    "r3": dict(CANCIONES["1a"], titulo="Mañana en la UNI (remix)", momento="Campaña (fase 1)",
               inspirada="Remix de 1a «Mañana en la UNI»: sin swing, galope y arpegios rápidos", swing=0.0, bpm=165,
               bateria="gallop", bajo="drive", armonia="arp16"),
})

# canción que usa el juego en cada momento (se cambia cuando el equipo escoja)
ELEGIDAS = {"fase1": "1b", "fase2": "2b", "tigre": "4a", "dorado": "5a", "apuro": "4a",
            "aula": "6a", "rectorado": "8b", "susti": "9a", "susti_jefe": "4c", "elegir": "10a"}
