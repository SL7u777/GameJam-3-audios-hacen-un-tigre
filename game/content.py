"""Textos del juego: historia, diálogos, frases de los monstruos y pistas."""

INTRO_PAGES = [
    {
        "title": "Tres personas hacen un tigre",
        "text": "En la antigua China, un consejero le preguntó al rey:\n"
                "«Si una persona te dice que hay un tigre en el mercado, ¿le crees?» — «No».\n"
                "«¿Y si te lo dicen dos?» — «Lo dudaría».\n"
                "«¿Y si te lo dicen tres?» — «Entonces le creería».\n\n"
                "Tres personas hacen un tigre: una mentira repetida parece verdad.",
        "art": "tigre",
    },
    {
        "title": "UNI, Lima — diciembre 2026",
        "text": "El Fenómeno El Niño costero está en alerta y todo el mundo habla de lluvias, "
                "huaicos y ríos crecidos.\n\nLas fuentes oficiales (ENFEN, SENAMHI, INDECI) publican "
                "comunicados... pero en los grupos de WhatsApp circula otra cosa.",
        "art": "uni",
    },
    {
        "title": "Chais",
        "text": "Chais tiene el EXAMEN FINAL a las 3:00 pm en la Facultad de Ciencias.\n"
                "Le falta UN PUNTO para aprobar el curso.\n\n"
                "Son las 12:00 pm. Todo parecía tranquilo...",
        "art": "chais",
    },
    {
        "title": "Audio reenviado muchas veces",
        "text": "«Oe causa, me dijo mi tío que trabaja por ahí que HOY se desborda el Rímac. "
                "El rector va a cerrar la UNI y no hay examen. Pásalo al grupo de la promo...»\n\n"
                "Si tres grupos le llevan el rumor al rector, lo va a creer y cerrará la UNI.",
        "art": "audio",
    },
    {
        "title": "Tu misión",
        "text": "Junta las 3 FUENTES OFICIALES (ENFEN, SENAMHI e INDECI) y llévalas al "
                "RECTORADO antes de las 3:00 pm. Ojo: la verdad llega más lento que el rumor. "
                "ENFEN publica a la 1:00 pm e INDECI a la 1:40 pm.\n\nMientras tanto, desmiente "
                "con tus PLANCHAS. Si tres creyentes se juntan... se vuelven un monstruo.",
        "art": "mision",
    },
]

TUTORIAL = [
    ("WASD / Flechas", "Mover a Chais"),
    ("ESPACIO", "Lanzar plancha (apunta sola al más cercano)"),
    ("CLIC IZQ.", "Lanzar plancha hacia el mouse"),
    ("E", "Hablar / recoger / subir a la Burrita"),
    ("Q", "Difundir la verdad (onda; 1 carga por fuente oficial)"),
    ("M", "Mapa grande"),
    ("V", "Primera / tercera persona (mouse para mirar)"),
    ("P / ESC", "Pausa"),
    ("F11  ·  − / +", "Pantalla completa  ·  volumen"),
]

TUTORIAL_TIPS = [
    "Globo verde = cree el rumor. Desmiéntelo con una plancha.",
    "Las fuentes salen con la hora: SENAMHI ya, ENFEN 1:00 pm, INDECI 1:40 pm.",
    "3 o más creyentes juntos = MONSTRUO que camina al Rectorado.",
    "Si 3 monstruos llegan al rector, cierra la UNI y pierdes.",
    "Hey Fit = vida y velocidad.  Donde Willy = pistas.",
    "Busca a Manchas: ladra y espanta el rumor.",
    "La flecha amarilla junto a Chais apunta a tu objetivo.",
]

RUMOR_LINES = [
    "¿Escuchaste el audio?", "¡Se desborda el Rímac!", "Dicen que cierran la UNI",
    "Pásalo al grupo", "Me lo dijo mi tío", "Lo dijo un primo de Senamhi",
    "¡No hay examen!", "Ya están evacuando",
]

MONSTER_TAUNTS = [
    "¡MAGO!", "¡Ciclero!", "¡Fonero!", "Uyyy el mago...", "¡Ya fuiste, ciclero!",
    "¡Fonero, jalas!", "¡Cierran la UNI!", "¡Se desborda el Rímac!", "¡Mago, ni estudies!",
    "¡Ciclero de corazón!", "¡Me lo reenviaron 5 veces!",
]

CAPTURA_TAUNTS = [
    "¡Tengo pantallazo!", "¡Lo vi en el grupo!", "¡Aquí está la prueba!", "¡Hazle zoom!",
    "¡MAGO!", "¡Cierran la UNI!",
]

VOZ_TAUNTS = [
    "¡Audio de 4 minutos!", "¡Escuchen, escuchen!", "¡Reenviado muchas veces!", "¡Pon altavoz!",
    "¡Ciclero!", "¡Se desborda el Rímac!",
]

TIPO_AVISO = {
    "captura": "¡Una CAPTURA DE PANTALLA del rumor! Igual que los otros: desmiéntela con planchas.",
    "voz": "¡Una NOTA DE VOZ! Cada cierto tiempo pone el audio en altavoz y convence a alguien. ¡Destrúyela rápido!",
}

TIGER_TAUNTS = [
    "¡TRES PERSONAS HACEN UN TIGRE!", "¡SOY EL AUDIO DE LA PROMO!", "¡MAAAAGO!",
    "¡CICLERO PARA SIEMPRE!", "¡FONERO, SE CIERRA LA UNI!",
]

CURED_LINES = ["¡Era fake!", "Ah ya, ENFEN no dijo eso", "Verifico antes de reenviar",
               "Uy, qué vergüenza", "¡Al examen entonces!"]

CHAIS_LINES = ["¡Necesito ese punto!", "Fuentes oficiales, causa", "¡Verifica antes de reenviar!"]

WILLY_TIPS = [
    "Willy: «La fuente del SENAMHI la vi tirada en el Estadio, causa.»",
    "Willy: «El profe del sombrero está frente a la Biblioteca con el comunicado del ENFEN.»",
    "Willy: «Los de INDECI pasaron por el Coliseo.»",
    "Willy: «Si ves a tres juntos chismeando, sepáralos antes que se vuelvan monstruo.»",
    "Willy: «Manchas anda por Admisión. Ese perro ladra y se acaba el chisme.»",
    "Willy: «La Burrita para en Ciencias, Estadio, Biblioteca y Rectorado.»",
    "Willy: «En la fotocopiadora te sacan más planchas.»",
]

SCIENTIST_LINES = [
    "Profe: «El Niño costero es el calentamiento anómalo del mar frente a nuestra costa.»",
    "Profe: «Quien monitorea y pronostica es el ENFEN. Aquí tienes su comunicado oficial.»",
    "Profe: «La ciencia se verifica, joven. Un audio no es una fuente.»",
]

VAQUITA_TEXT = ("Aquí descansa VAQUITA. La perrita de la facultad que acompañó a "
                "generaciones de cachimbos. Gracias por cuidarnos.")

SOURCE_INFO = {
    "ENFEN": "Comunicado oficial ENFEN: alerta de El Niño costero. NO anuncia desborde hoy.",
    "SENAMHI": "Pronóstico SENAMHI: lluvias en la costa norte. Lima sin alerta roja hoy.",
    "INDECI": "INDECI: ninguna orden de evacuación para la UNI. Mantén la calma.",
}

ENTREVISTAS = [
    ("¿Quién informa oficialmente sobre El Niño costero en el Perú?",
     ["La Comisión Multisectorial ENFEN", "El audio del grupo de la promo", "Un TikTok de mi primo"], 0),
    ("Te llega un audio: «hoy se desborda el Rímac». ¿Qué haces?",
     ["Lo reenvío a todos por si acaso", "Reviso SENAMHI, INDECI o ENFEN", "Le creo si me lo mandan tres"], 1),
    ("¿Qué quiere decir «tres personas hacen un tigre»?",
     ["Que en Lima hay tigres sueltos", "Que se necesitan tres para un examen",
      "Que una mentira repetida parece verdad"], 2),
    ("Si un audio dice «me lo dijo mi tío que trabaja por ahí», ¿es una fuente?",
     ["No, no dice quién ni de dónde", "Sí, los tíos nunca fallan", "Sí, si tiene muchas reproducciones"], 0),
]

MONTOYA_INTRO = [
    "¡Joven, joven! Una preguntita para el canal...",
    "Estamos en la UNI con un estudiante. A ver, dígame...",
]
MONTOYA_BIEN = ["¡Excelente! Así piensa un ingeniero.", "¡Muy bien! Eso hay que difundirlo."]
MONTOYA_MAL = ["Mmm... verifique sus fuentes, joven.", "Uy, eso no está bien. A investigar."]
MONTOYA_CALLADO = "¿Nada? Bueno... igual lo subo al canal."

# --- Evento secreto: el grupo de las fijas falsas --------------------------------
CLASE = ["Rydel", "Dylan", "Cesar", "Yisak", "Shordi"]
FIJAS_NERVIOSOS = [
    "¿Esto es fija?", "Estoy seguro que vendrá esto...", "Tengo miedo de jalar",
    "Dicen que viene el problema 3, ¿no?", "Ya me lo aprendí... creo", "¿Y si toman lo del ciclo pasado?",
    "Si jalo, me quedo un ciclo más",
]
FIJAS_GRACIAS = ["¡Gracias, Chais!", "¡Ahora sí estudio lo correcto!", "¡Estas sí son fijas!",
                 "Nos vemos en el examen", "¡Te debemos una!"]
FIJAS_DIALOGO = ["¡Chais! Estamos estudiando con unas fijas que pasaron en el grupo... dicen que vienen sí o sí.",
                 "Pero no sé, causa... Tú siempre tienes las buenas. Si nos ayudas, te debemos una."]
RYDEL_PISTA = "Rydel: «¡Gracias, causa! Ve Donde Willy y dile que vas de parte de Rydel. Tiene algo para ti.»"

MORAL ="Antes de reenviar, verifica: ENFEN · SENAMHI · INDECI"

# Consejos de la pantalla de derrota, según cómo perdiste
CONSEJOS = {
    "cierre": [
        "Si ves a tres juntos chismeando, desmiéntelos con planchas antes de que se vuelvan monstruo.",
        "Q difunde la verdad en una onda: desmiente a todos los de alrededor (1 carga por fuente oficial).",
        "El ladrido de Manchas aturde a los monstruos. Búscalo por Admisión.",
    ],
    "desmayo": [
        "Los Hey Fit te curan y te dan velocidad: recógelos cuando te falte vida.",
        "No pelees pegado a los monstruos: lanza planchas desde lejos y retrocede.",
        "El ladrido de Manchas aturde a los monstruos. Búscalo por Admisión.",
    ],
    "hora": [
        "SENAMHI está publicado desde el inicio: lo encuentras en el Estadio.",
        "La Burrita te lleva rápido: para en Ciencias, Estadio, Biblioteca y Rectorado.",
        "ENFEN sale a la 1:00 pm frente a la Biblioteca e INDECI a la 1:40 pm en el Coliseo.",
    ],
}
CONSEJOS["tigre"] = [
    "Cuando el Tigre cae de rodillas tienes pocos segundos: acércate y reprodúcele la fuente [E].",
    "En el cerco aparecen planchas y Hey Fit: recógelos entre fase y fase.",
    "Los rugidos se esquivan alejándote del Tigre; sus embestidas, moviéndote de costado.",
]
CONSEJO_SECRETO = "A veces, ayudar a los demás trae su recompensa..."

# --- Interiores ------------------------------------------------------------------
AULA_AUDIO = "¡Escuchen este audio! Dicen que por el FEN cierran la UNI"
AULA_LINEAS = ["¿Y si de verdad cierran la UNI?", "Mi tío dice que es fijo...", "¿Hay examen o no hay?",
               "Pásame el audio", "Yo ya no estudio nada", "¿Quién mandó ese audio?"]
AULA_PROFE = ["El examen es a las 3:00 pm en punto.", "Nada de audios: solo fuentes oficiales.",
              "El FEN no toma exámenes. ¡A estudiar!"]
AULA_INICIO = ("Aula R-205: un compañero se creyó el audio del rumor y lo está pasando a todos. "
               "Desmiéntelo con una plancha [ESPACIO].")
AULA_TRES = ("¡Ya se lo pasó a otros 3! Si 3 creyentes se juntan, forman un MONSTRUO del rumor. "
             "Cuéntales la verdad: planchas [ESPACIO] o la verdad [Q], que desmiente a todos los de cerca.")
AULA_JUNTOS = "¡Se juntaron! Así nace un monstruo del rumor. Acércate y usa la verdad [Q]: desmiente a todos juntos."
AULA_CURADO = "¡Así se desmiente! Ahora sal del aula y sigue la flecha amarilla."
COMEDOR_LINEAS = ["¿Ya viste la tele?", "Dicen que mañana no hay comedor...", "Este arroz con pollo está buenazo",
                  "¿Me pasas la chicha?", "Si cierran la UNI, ¿quién me da almuerzo?"]
COMEDOR_ATIENDE = ["¡Provecho, joven!", "¡Siguiente!", "Hoy hay arroz con pollo"]
COMEDOR_COLADO = ["¡Oe, no te cueles!", "¡A la cola, causa!", "¡Habla, colado!"]
COMEDOR_ALMUERZO = "¡Arroz con pollo y chicha morada! Vida al máximo"
# en el despacho, con las 3 fuentes: (quién habla, línea)
RECTOR_FINAL = [
    ("rector", "Chais... afuera todos dicen que voy a cerrar la UNI. ¿Qué me traes?"),
    ("chais", "Puros audios sin fuente, rector. Aquí están los comunicados oficiales."),
    ("rector", "ENFEN: no hay desborde. SENAMHI: sin alerta roja. INDECI: no hay evacuación..."),
    ("rector", "Entonces no hay nada que cerrar. ¡La UNI sigue abierta! Y tú... ¡al examen!"),
]
RECTOR_FINAL_COOP = [
    ("rector", "¿Chais y Crackpi? Afuera todos dicen que voy a cerrar la UNI. ¿Qué me traen?"),
    ("chais", "Puros audios sin fuente, rector. Aquí están los comunicados oficiales."),
    ("crackpi", "Ninguno dice que se desborde el Rímac. Lo revisamos los dos."),
    ("rector", "ENFEN: no hay desborde. SENAMHI: sin alerta roja. INDECI: no hay evacuación..."),
    ("rector", "Entonces no hay nada que cerrar. ¡La UNI sigue abierta! Y ustedes... ¡al examen!"),
]
RECTOR_AYUDARON = ("rector", "Y me cuentan que medio campus salió a ayudarlos. Así se para un rumor.")
RECTOR_SECRETARIA = "El rector lo espera, joven. ¿Trae las fuentes?"
RECTOR_SECRETARIA_COOP = "El rector los espera, jóvenes. ¿Traen las fuentes?"
RECTOR_LINEAS = ["¿Qué es ese alboroto afuera?", "Sin fuentes oficiales no firmo nada."]


def quitar_nombre(linea):
    """«Willy: «texto»» -> «texto» para mostrarlo en un diálogo con el nombre aparte."""
    if ": «" in linea and linea.endswith("»"):
        return linea.split(": «", 1)[1][:-1]
    return linea

# --- Misiones secundarias -----------------------------------------------------
BRYAN_RETO = ["¡Chais! ¿Tú eres el que anda tirando planchas a los monstruos?",
              "Te propongo algo: 5 penales. Si me metes 3, te lleno las planchas...",
              "...y cuando te vea en apuros, llego a patearle unos pelotazos a esos audios. ¿Va?"]
BRYAN_REVANCHA = "¿La revancha? Esta vez no me la metes."
BRYAN_GANASTE = ["¡Qué tal zurdazo! Trato es trato.", "Toma tus planchas. Y cuando veas monstruos, grita: ¡llego volando!"]
BRYAN_PERDISTE = "¡Atajadón! Vuelve cuando quieras, aquí te espero."
BRYAN_LISTO = "Ya sabes: si te ven en apuros, aparezco. ¡Dale!"
BRYAN_LLEGA = ("¡Edy al ataque!", "¡Pelotazo!", "¡Llegué, Chais!", "¡Toma, audio!")

DARCY_RETO = ["¡Chais! Apuesto a que hoy cierran la UNI. Me lo dijo un audio, ¿qué más quieres?",
              "Juguemos al trilero: tres cartas, una es el comunicado oficial y las otras son audios reenviados.",
              "Si me ganas tres rondas, dejo de apostar a chismes y le cuento la verdad a todo el campus. ¿Va?"]
DARCY_REVANCHA = "¿Otra mano? La casa siempre gana... casi siempre."
DARCY_GANASTE = ["Ya fue, causa: me ganaste limpio.", "Desde hoy solo apuesto a fuentes oficiales. Voy a contárselo a todos."]
DARCY_PERDISTE = "¡La casa gana! El rumor se mueve más rápido que tus ojos. Vuelve cuando quieras."
DARCY_LISTO = "Ya le conté a media UNI: ENFEN, SENAMHI e INDECI. Apuesto a que nadie cierra nada."
DARCY_INFORMA = ("¡Fuente oficial, causa!", "ENFEN dice que no hay desborde.", "¿Audio? Pide la fuente.",
                 "Apuesto a que no cierran.")
# las 3 rondas del trilero: (comunicado real, falsa que se le parece o None)
TRILERO_RONDAS = [("ENFEN: no hay desborde del Rímac", None),
                  ("INDECI: no hay evacuación", None),
                  ("SENAMHI: sin alerta roja", "SENAMI: ¡ALERTA ROJA! Cierren la UNI")]
TRILERO_AUDIOS = ("Audio reenviado muchas veces", "«Me dijo un amigo de un amigo...»", "¡¡Pásalo a todos!!")

TESISTA_PIDE = ["Hola... ¿tienes un minuto? Hago mi tesis sobre cómo se difunden los rumores en la UNI.",
                "Mandé una encuesta por WhatsApp, pero me llenaron de cadenas y spam.",
                "¿Me ayudas a separar las respuestas reales del spam? Con eso le muestro al rector los datos."]
TESISTA_REINTENTO = "¿Lo intentamos otra vez? Me queda poco para sustentar..."
TESISTA_GANASTE = ["¡Perfecto! Con estos datos el rector va a ver que el audio es falso.",
                   "Voy ahora mismo al Rectorado a mostrarle la tesis."]
TESISTA_PERDISTE = "Uy... se mezcló mucho spam. Si quieres lo intentamos de nuevo."
TESISTA_LISTO = "¡Gracias! Ya voy camino al Rectorado."

ENCUESTA_PREGUNTA = "¿Qué haces cuando te llega un audio alarmante?"
ENCUESTA_REALES = [
    "Reviso la página del SENAMHI antes de creer.",
    "Busco el comunicado oficial de INDECI.",
    "No lo reenvío hasta confirmar.",
    "Le pregunto a mi profe, que sabe del tema.",
    "Veo si algún medio serio lo publicó.",
    "Leo el comunicado completo, no solo el titular.",
    "Reviso las redes oficiales del ENFEN.",
    "Pregunto quién lo dijo y de dónde salió.",
]
ENCUESTA_SPAM = [
    "REENVÍA ESTO A 10 GRUPOS O TE JALAN EL CURSO",
    "Gana una tablet gratis aquí: bit.ly/uni-premio",
    "AUDIO URGENTE del tío de un amigo: cierran la UNI",
    "Si no compartes, 7 ciclos de mala suerte",
    "Descarga 'Notas UNI Pro' gratis: notas-uni.xyz",
    "asdasdasd jajaja",
    "Dicen que dicen que mañana no hay clases",
    "Vendo solucionario del final, escríbeme al privado",
]
