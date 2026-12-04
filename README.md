# Tres audios hacen un tigre 🐯

> *Chais vs. el rumor del FEN — Ciudad Universitaria UNI, diciembre 2026*

Videojuego en **PyGame** inspirado en el proverbio chino **三人成虎, «Tres personas hacen un tigre»**:
si suficientes personas repiten una mentira, termina pareciendo verdad.

![Inicio en la Facultad de Ciencias](docs/capturas/04_inicio_ciencias.png)

## Historia

Es mediodía en la UNI y el Fenómeno El Niño costero está en alerta. Chais tiene el **examen final a las 3:00 pm**
y solo le falta **un punto** para aprobar. De pronto empieza a circular un audio de WhatsApp: *«Hoy se desborda el
Rímac, el rector va a cerrar la UNI»*. Si **tres grupos** le llevan el rumor al rector, él se lo cree y cierra la
universidad.

Chais sale de la **Facultad de Ciencias (Pabellón R)** y recorre el campus hasta el **Rectorado**. En el camino
tiene que juntar las tres **fuentes oficiales** (ENFEN, SENAMHI e INDECI) y desmentir el rumor.

## Reglas

| | |
|---|---|
| **Ganas** | Entras al Rectorado con **ENFEN + SENAMHI + INDECI** y se las entregas al rector antes de las 3:00 pm. |
| **Pierdes** | 3 monstruos del rumor llegan al rector (el Tigre cuenta como 2), Chais se queda sin vida o dan las 3:00 pm. |
| **Duración** | La partida dura 3,5 minutos reales (de 12:00 a 3:00 pm en el reloj del juego). Con la intro, menos de 5 minutos en total. |

- **El rumor se contagia.** Un estudiante con el globo verde cree el rumor y contagia a los que tiene cerca. Mientras más creyentes rodean a alguien, más fácil le creen (presión social).
- **Tres personas hacen un tigre.** Cuando **3 o más** creyentes se juntan, se fusionan en un **Monstruo del Rumor** que camina al Rectorado y se burla de Chais: *«¡MAGO!», «¡Ciclero!», «¡Fonero!»*.
- **La verdad llega más lento que el rumor.** SENAMHI ya publicó su pronóstico, pero el **ENFEN** publica a la **1:00 pm** y el **INDECI** a la **1:40 pm**. Mientras tanto, hay que contener el rumor.
- **El Tigre.** A las 2:00 pm, o cuando Chais junta las 3 fuentes, los audios se unen en **EL TIGRE**, el jefe final. Es sólido en todo el cuerpo y, si intentas rodearlo, se agacha, ruge y **salta a cortarte el paso**; después de saltar descansa un momento: amágalo o atúrdelo para pasar.
- **Si pierdes**, una escena distinta según cómo fue (la reja del Rectorado que se cierra, Chais desmayado con Manchas defendiéndolo o la puerta que se cierra a las 3:00 pm), qué fuentes te faltaron y un consejo.
- **Volver a intentar (R)** rebobina el día como una cinta VHS: colores corridos, rayas, «◀◀ REBOBINANDO» y el reloj que vuelve a las 12:00 pm. Cada final se ve al revés (la reja se abre y el cartel sale volando, Chais se levanta y las planchas vuelven a su mano, Chais retrocede de espaldas, la Burrita regresa al paradero y el sello de APROBADO se despega) y un destello blanco te deja en el aula. **ENTER** cierra un iris sobre Chais o los monstruos y vuelve al menú. Cualquier tecla salta la animación.

## Controles

| Tecla | Acción |
|---|---|
| WASD / Flechas | Mover a Chais |
| ESPACIO | Lanzar una plancha (apunta sola al más cercano) |
| Clic izquierdo | Lanzar una plancha hacia el mouse |
| E | Hablar, recoger, subir a la Burrita |
| Q | Difundir la verdad: onda que desmiente a todos alrededor (1 carga por cada fuente oficial) |
| M / TAB | Mapa grande 2D |
| V | Primera / tercera persona. En primera persona el mouse mira (a los lados y también arriba y abajo), W/S avanzan, A/D van de costado, las flechas también giran y la plancha sale hacia la mira |
| P / ESC | Pausa (en pausa, R reinicia con el rebobinado y M vuelve al menú cerrando el iris) |
| F11 | Pantalla completa |
| − / + | Bajar / subir volumen (en cualquier pantalla) |
| 1 / 2 / 3 | Responder la entrevista de Montoya (también con clic) |

## Elementos de la UNI

- **Planchas**: exámenes pasados que se usan como proyectil. Se recargan con paquetes que hay en el mapa o en la **fotocopiadora** junto a la Biblioteca: un kiosco abierto donde el señor de las copias atiende detrás del mostrador y se voltea a la máquina cuando saca tus copias.
- **Hey Fit**: bebida energizante que da vida y velocidad.
- **Donde Willy**: la bodega. Willy da una **pista**, marca en el minimapa la fuente que falta y te invita una Hey Fit.
- **Manchas**: el perrito blanco con negro de la facultad. Cuando lo encuentras (por Admisión), te sigue y **ladra**: desmiente a los creyentes cercanos y aturde a los monstruos.
- **La Burrita**: el bus de la UNI. Recorre la ruta y para en 4 paraderos (Ciencias, Estadio, Biblioteca y Rectorado). Con **E** subes y te bajas en el siguiente paradero. A la 1:00 y a las 2:00 pm **llega la burra** con estudiantes nuevos, y algunos ya escucharon el audio en el bus.
- **Cola del comedor**: de 12:30 a 1:30 pm se forma la cola frente al Comedor. Ahí caminas más lento y el rumor se contagia el doble de rápido; a los pocos segundos alguien pone el audio en altavoz. En ese horario puedes **entrar al comedor** (E en la puerta) y almorzar una vez: la vida se llena.
- **Interiores**: la partida empieza en el **aula R-205 de Ciencias**, donde un compañero pone el audio; lo curas con una plancha y sales (el reloj arranca al salir). El final es en el **despacho del rector**: con las 3 fuentes entras al Rectorado y caminas hasta su escritorio. Mientras el rector te atiende, el reloj se detiene y los monstruos que llegan se quedan golpeando la puerta sin sumar al contador (si sales sin entregar, todo vuelve a correr). Manchas te espera afuera.
- **Entrevista sorpresa**: dos veces por partida aparece **Montoya** con su micrófono y te hace una pregunta (1, 2 o 3). Si aciertas, el video se vuelve viral: desmiente a todos alrededor y ganas +1 VERDAD. Si fallas, tu respuesta se vuelve meme y el rumor avanza. El juego se congela mientras respondes.
- **Lápida de Vaquita**: junto a Ciencias, en homenaje a la perrita de la facultad. Al visitarla, Vaquita te cuida: **+25 de vida máxima**.
- **El profe del sombrero**: un científico de Ciencias que te entrega el comunicado del ENFEN. Es un homenaje a los científicos de la UNI, como el físico nuclear **Modesto Montoya** (ver Créditos).

## Línea gráfica

- **3D en perspectiva** hecho con un **motor 3D por software** propio (`game/engine3d.py`): proyección con cámara inclinada, recorte contra el plano cercano y algoritmo del pintor. No necesita OpenGL.
- **Minimapa 2D** del campus siguiendo la ruta real (Ciencias → Estadio → FIEECS → Biblioteca → Coliseo → Rectorado).
- **Personajes pixel-art estilo anime** en 4 vistas (frente, espalda, izquierda, derecha) con 3 cuadros de caminata, como sprites tipo *billboard* dentro del mundo 3D. La vista se elige según hacia dónde camina cada uno respecto a la cámara (también en primera persona). Las hojas de `assets/personajes` se generan con `python tools/generar_personajes.py` (sombreado por tonos con normales de esfera y cilindro, contorno de 1 px). Cuando Chais tiene planchas se le ven en la mano; en la intro hay estudiantes con la pose de mirar el celular. Los monstruos (también en 4 vistas), Manchas y el capibara del final (4 vistas y caminata), la Burrita de la victoria, la mano de primera persona y los árboles salen de `python tools/generar_criaturas.py`.
- **Paleta**: guinda UNI, gris de Lima y **verde chat** para todo lo que es rumor (globos, monstruos, el Tigre). La lluvia en pantalla aumenta con la cantidad de creyentes: es una lluvia de pánico, no la del clima real.
- Fachadas reconocibles: el **Pabellón R** con su letrero, el **Rectorado** con sus franjas rojas y crema, el Coliseo, la Burrita blanca, roja y amarilla, y los cerros detrás del campus.
- **Mundo estilo anime**: colores planos sin grano, contornos de 2 px, sombras de borde nítido teñidas de azul, ventanas que reflejan el cielo con brillos diagonales, edificios con colores más vivos y cielo celeste con nubes. El grano se puede volver a activar con `GRANO` en `settings.py`.
- **Texturas procedurales** generadas con numpy: el suelo es una sola textura del campus (pistas, cruces peatonales, pista atlética, adoquín del Rectorado) dibujada en perspectiva fila por fila, como el «modo 7» de las consolas de 16 bits. Las fachadas y los techos llevan su propia textura (ventanas, ladrillo, concreto manchado, tanques de agua) pegada por franjas en perspectiva (`game/textures.py`, `tex_plane` en `engine3d.py`).
- **Luz y sombras horneadas**: una sola dirección de luz (`LUZ_DX`, `LUZ_DY` en `settings.py`) decide las sombras de edificios, casetas, tanques y árboles, que se dibujan una vez dentro de la textura del suelo y de cada techo (polígono de sombra + desenfoque de caja con numpy), así que no cuestan nada por frame. Las caras laterales se iluminan según esa luz y llevan ventanas, zócalo y cornisa. Las azoteas tienen parapeto, caseta de escalera, tanques negros, aires acondicionados y tragaluces; las pistas tienen huellas de llantas, parches, rajaduras y buzones.
- **Recorte a pantalla**: los polígonos que casi tocan el plano cercano se recortan al rectángulo de la pantalla (Sutherland-Hodgman) antes de rellenarlos, y los edificios que no caen en pantalla no se dibujan.
- **Primera persona** (tecla V): la misma cámara gira con Chais a la altura de los ojos. El suelo sigue siendo el «modo 7», ahora girado (cada píxel bajo el horizonte se calcula con numpy a partir de su distancia y su costado), con cielo celeste con nubes y bruma en el horizonte. Para mirar arriba y abajo se corre el horizonte (cizalla vertical, como los FPS clásicos): el cielo y el suelo se precalculan una vez para todo el rango y en cada cuadro sólo se recorta la parte visible. Las fachadas se texturizan por columnas, como en los juegos de rayos de los 90, el algoritmo del pintor ordena por distancia y los edificios se estiran hacia arriba porque la escala del mapa está pensada para la vista de arriba. Adentro de los cuartos se mantiene la cámara fija.
- **Interiores en corte** (`game/interiores.py`): cada cuarto es un espacio aparte con el mismo motor 3D y cámara fija, la pared sur baja como en una casa de muñecas para ver adentro, piso horneado con baldosas, parquet o alfombra y sombras de los muebles con la misma luz del campus. La entrada y la salida usan un fundido a negro.
- **Texturas en PNG** (`assets/texturas`): pasto, asfalto, tierra, vereda, adoquín, concreto, ladrillo y techo se cargan con `pygame.image.load` y se repiten en mosaico, igual que la textura `crate.png` de los ejemplos de clase. Las de concreto, ladrillo y techo se usan como mapa de detalle y se tiñen con el color de cada edificio. Se generan con `python tools/generar_texturas.py` (mosaicos planos estilo cel, sin costura) y se pueden reemplazar por PNG dibujados a mano; si falta alguna, el juego la genera al iniciar.
- **Sonidos sintetizados** al cargar el juego, sin archivos de audio.
- **Música por fases** (`game/musica.py`): si hay archivos en `assets/musica` (`titulo`, `fase1`, `fase2`, `fase3`) se usan esos; si no, se sintetiza un loop chiptune que se acelera a la 1:00 y a las 2:00 pm.
- **Música retro con melodías propias** (`game/chip.py`, `game/canciones.py`): un sintetizador de 4 canales como las consolas de 8 bits (dos pulsos, triángulo escalonado y ruido LFSR). Las canciones son datos (acordes + melodía en semicorcheas). Suena un tema cuando el Tigre está cerca, otro con el Hey Fit dorado, y a las 2:30 pm un aviso y la versión rápida («¡apúrate!»). `python tools/generar_canciones.py` exporta las candidatas a WAV.

## Instalación y ejecución

Requiere **Python 3.9+**.

```bash
pip install -r requirements.txt
python main.py
```

En Windows, si `python` no funciona, usa `py main.py`.

## Estructura del código

```
main.py              Bucle principal y máquina de estados de escenas (App)
game/
  settings.py        Constantes y balance (velocidades, tiempos, colores)
  engine3d.py        Mini motor 3D: cámara, proyección, recorte, cajas, billboards
  world.py           Mapa del campus: edificios, pistas, ruta, colisiones, fachadas
  sprites.py         Hojas de personajes, monstruos y Manchas, y vista según la cámara
  entities.py        Player, Student, Monster, Plancha, Pickup, Manchas, Burrita
  rumor.py           Sistema del rumor: contagio, audios reenviados, fusión en monstruos
  eventos.py         Cola del comedor, llegada de la burra y entrevista de Montoya
  textures.py        Texturas procedurales y suelo en perspectiva («modo 7»)
  musica.py          Música por fases y por situación (Tigre, Hey Fit dorado, apuro)
  chip.py            Sintetizador retro de 4 canales (pulso, pulso, triángulo, ruido)
  canciones.py       Canciones retro como datos y cuál usa el juego en cada momento
  secreto.py         Evento secreto (el grupo de las fijas falsas)
  play.py            Escena de juego: reglas, interacción, victoria y derrota, dibujo
  interiores.py      Aula de Ciencias, Comedor y despacho del rector (cuartos con cámara fija)
  hud.py             HUD y minimapa 2D
  scenes.py          Título, intro tipo novela, tutorial y pantallas finales
  transiciones.py    Rebobinado VHS, iris y destello entre escenas
  content.py         Textos: historia, diálogos, frases de monstruos, pistas
  audio.py           Efectos de sonido sintetizados
  ui.py              Fuentes, globos de diálogo y paneles
tests/test_core.py   Pruebas automáticas (incluye un bot que juega partidas completas)
tools/screenshots.py Genera capturas de todas las escenas sin abrir ventana
tools/generar_texturas.py   Genera las texturas PNG sin costura
tools/generar_personajes.py Genera las hojas de personajes (4 vistas x 3 cuadros)
tools/generar_criaturas.py  Genera monstruos, Manchas, la mano de primera persona y los árboles
tools/generar_canciones.py  Exporta las canciones candidatas a WAV
```

Flujo de escenas: `Título → Intro (5 viñetas) → Tutorial → Juego (empieza en el aula) → Victoria / Derrota`.

### Pruebas

```bash
pip install pytest
python -m pytest -q
```

Las pruebas cubren la cámara 3D (proyectar y desproyectar), el recorte de polígonos, que los edificios no bloqueen las pistas,
que **2 creyentes no formen monstruo y 3 sí**, que las planchas desmientan, el medidor del rector, la victoria y la derrota,
los interiores (aula inicial con el reloj detenido, comedor sólo en el almuerzo, entrega al rector),
la cámara en primera persona (girar, proyectar y desproyectar, apuntar sólo hacia adelante)
el rebobinado y el iris de la pantalla final (y que cualquier tecla los salte)
y partidas completas jugadas por un bot.

## Capturas

| | |
|---|---|
| ![](docs/capturas/01_titulo.png) | ![](docs/capturas/02_intro_1.png) |
| ![](docs/capturas/06_willy_monstruo.png) | ![](docs/capturas/07_rectorado_tigre.png) |
| ![](docs/capturas/08_mapa.png) | ![](docs/capturas/09_victoria.png) |
| ![](docs/capturas/11_aula.png) | ![](docs/capturas/12_comedor.png) |
| ![](docs/capturas/13_despacho_rector.png) | ![](docs/capturas/14_primera_persona.png) |
| ![](docs/capturas/19_rebobinar.png) | ![](docs/capturas/20_iris_menu.png) |
| ![](docs/capturas/02_intro_4.png) | ![](docs/capturas/21_fotocopiadora.png) |

## Créditos y referencias

- Proverbio: 三人成虎 (*sān rén chéng hǔ*), «Tres personas hacen un tigre», de los *Estrategias de los Reinos Combatientes*.
- Contexto: alertas oficiales de El Niño costero 2026 de la Comisión Multisectorial ENFEN.
- El profe del sombrero es un homenaje a los científicos de la UNI. Referencia: **Modesto Montoya**, físico nuclear peruano egresado de la UNI, investigador de la fisión nuclear fría y divulgador científico ([Wikipedia](https://en.wikipedia.org/wiki/Modesto_Montoya), [El Comercio](https://elcomercio.pe/eldominical/ciencia-vida-noticia-610375-noticia/)).
- En memoria de **Vaquita** 🐾 y con cariño para **Manchas**.
