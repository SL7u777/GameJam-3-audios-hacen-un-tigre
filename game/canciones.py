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

# canción que usa el juego en cada momento (se cambia cuando el equipo escoja)
ELEGIDAS = {"fase1": "1b", "fase2": "2b", "tigre": "4a", "dorado": "5a", "apuro": "4a",
            "aula": "6a", "rectorado": "8b", "susti": "9a", "susti_jefe": "4c", "elegir": "10a"}
