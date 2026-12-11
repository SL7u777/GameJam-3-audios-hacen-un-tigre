<p align="center">
  <img src="assets/icono.png" width="150" alt="Logo de Tres audios hacen un tigre">
</p>

<h1 align="center">Tres audios hacen un tigre</h1>

<p align="center"><i>Chais vs. el rumor del FEN — Ciudad Universitaria UNI, diciembre 2026</i></p>

<p align="center">
GameJam de Computación Gráfica · Universidad Nacional de Ingeniería · 2026<br>
<b>Sergio Sebastian Ninasivincha</b> · <b>Isaac Martel Balvin</b>
</p>

---

Videojuego hecho en **Python + Pygame** sobre el proverbio chino **三人成虎, «Tres personas hacen un tigre»**:
si suficientes personas repiten una mentira, termina pareciendo verdad.

![Título](docs/capturas/01_titulo.png)

## Historia

Es mediodía en la UNI y el Fenómeno El Niño costero está en alerta. Chais tiene el **examen final a las 3:00 pm**
y le falta un punto para aprobar. Empieza a circular un audio de WhatsApp: *«Hoy se desborda el Rímac, el rector va a
cerrar la UNI»*. Cada estudiante que lo cree lo contagia, y cuando **tres creyentes** se juntan se vuelven un
**Monstruo del Rumor** que camina al Rectorado. Si tres monstruos le llegan al rector, él cierra la universidad.

Chais tiene que desmentir el rumor a planchazos (exámenes pasados) y llevarle al rector las **tres fuentes oficiales:
ENFEN, SENAMHI e INDECI** antes de las 3:00 pm.

| ![](docs/capturas/02_historieta.png) | ![](docs/capturas/04_campus.png) |
|---|---|

## Cómo se gana y cómo se pierde

| | |
|---|---|
| **Ganas** | Le entregas al rector **ENFEN + SENAMHI + INDECI** antes de las 3:00 pm. |
| **Pierdes** | 3 monstruos del rumor llegan al rector (el Tigre cuenta como 2), Chais se queda sin vida o dan las 3:00 pm. |
| **Duración** | Una partida dura unos 3,5 minutos reales (de 12:00 a 3:00 pm en el reloj del juego). |

- **El rumor se contagia:** un estudiante con globo verde convence a los que tiene cerca, y es más fácil si lo rodean varios.
- **La verdad llega más lento:** SENAMHI ya publicó, pero el ENFEN sale a la **1:00 pm** y el INDECI a la **1:40 pm**.
- **El Tigre:** a las 2:00 pm, o cuando juntas las tres fuentes, los audios se unen en el jefe final.
- **Al perder**, una escena distinta según cómo fue, qué fuentes faltaron y un consejo. **R** rebobina el día como una cinta VHS.

## Modos de juego

- **Salvar el ciclo:** la campaña. **Solo**, o **Con tu Capichais**: dos jugadores en pantalla dividida (Chais y
  Crackpi). Tres dificultades: Pacifista, Regular y Apeligrado. Tiene misiones secundarias (penales con Edy, la encuesta
  de Danna, el trilero de Darcy) y finales secreto y verdadero.
- **Modo SUSTI sin piedad:** de noche, contra reloj y contra oleadas de monstruos, con minijefes (el Megáfono, la
  Cadena reenviada y la Captura viral: al bajarlos, el CAOS de todos se llena), mejoras y un poder por personaje.
  Clásico (derrota a 150 y llega el Tigre) o Infinito.
  Se desbloquea al conseguir el final bueno o el secreto.
- **Extras:** los finales que ya viste, la galería de personajes y monstruos, los bocetos del desarrollo y los créditos.

| ![](docs/capturas/10_cooperativo.png) | ![](docs/capturas/11_susti.png) |
|---|---|
| ![](docs/capturas/12_elegir.png) | ![](docs/capturas/13_galeria.png) |

## Controles

| Tecla | Jugador 1 | Jugador 2 (cooperativo) |
|---|---|---|
| Moverse | WASD | Flechas |
| Lanzar plancha (apunta sola al más cercano) | ESPACIO o clic | J |
| Hablar, recoger, subir a la Burrita | E | K |
| Difundir la verdad (campaña) / poder (SUSTI) | Q | L |
| Voltereta (sólo SUSTI) | SHIFT | I |

**V** primera/tercera persona, sólo con un jugador (en primera persona el mouse mira, también arriba y abajo) · **M / TAB** mapa grande ·
**P / ESC** pausa · **F11** pantalla completa · **− / +** volumen.

| ![](docs/capturas/06_primera_persona.png) | ![](docs/capturas/05_mapa.png) |
|---|---|

## Instalación y ejecución

Hay tres formas de jugarlo; elige la que te acomode.

**1. Ejecutable ya listo (Windows):** en la sección **Releases** de este repositorio (columna derecha de GitHub),
abre la última versión y descarga `Tres audios hacen un tigre.exe` desde *Assets*. No necesita instalar nada; el
progreso se guarda junto al ejecutable. Si Windows muestra «Windows protegió su PC», elige **Más información →
Ejecutar de todas formas** (pasa con cualquier .exe sin firma).

**2. Generar tú mismo el .exe** desde el código (sale en `../ejecutable/`):

```bash
pip install -r requirements.txt pyinstaller pillow
python tools/construir_exe.py
```

**3. Desde el código** (Python 3.9 a 3.13):

```bash
pip install -r requirements.txt
python main.py
```

En Windows, si `python` no funciona, usa `py main.py` (o `pyw main.py` para abrirlo sin consola).

**Con Python 3.14 o más nuevo**, pygame todavía no tiene versión para él y `pip` falla al compilarlo. Instala
Python 3.12 junto al que ya tienes (`py install 3.12`, o el instalador de python.org) y úsalo:

```bash
py -3.12 -m pip install -r requirements.txt
pyw -3.12 main.py
```

## Dónde está Pygame

Todo el juego corre sobre Pygame; no usa motores ni OpenGL. Lo principal:

| Qué | Dónde | Pygame que usa |
|---|---|---|
| Bucle principal, eventos, reloj y cambio de escenas | `main.py` | `pygame.display`, `pygame.event`, `pygame.time.Clock` |
| Motor 3D por software: cámara, proyección, recorte y algoritmo del pintor | `game/engine3d.py` | `pygame.draw.polygon`, `Surface.blit`, `pygame.transform.scale` |
| Suelo en perspectiva tipo «modo 7» y cielo en primera persona | `game/textures.py` | `pygame.surfarray` (con numpy) y `transform.scale` |
| Personajes y monstruos como *billboards* en el mundo 3D | `game/sprites.py`, `game/play.py` | `pygame.image.load`, `Surface.subsurface`, `transform` |
| Efectos de sonido y música sintetizados | `game/audio.py`, `game/chip.py` | `pygame.mixer.Sound(buffer=...)` |
| Textos, globos de diálogo y paneles | `game/ui.py` | `pygame.font` |
| Transiciones (rebobinado VHS, iris, destello) | `game/transiciones.py` | superficies con alfa y modos de mezcla |

Los sprites de personajes, monstruos y el Tigre también se generan con Pygame + numpy desde `tools/`
(`generar_personajes.py`, `generar_criaturas.py`, `rediseno_monstruos.py`, `tigre_dibujo.py`).

## Estructura del código

```
main.py                Bucle principal y máquina de estados de escenas (App)
game/
  settings.py          Constantes y balance (velocidades, tiempos, colores)
  engine3d.py          Mini motor 3D: cámara, proyección, recorte, cajas, billboards
  world.py             Mapa del campus: edificios, pistas, ruta de la Burrita, colisiones
  cerro.py, ciudad.py  Cerros con relieve y barrios alrededor del campus
  textures.py          Texturas procedurales y suelo en perspectiva («modo 7»)
  sprites.py           Hojas de personajes y monstruos, y vista según la cámara
  entities.py          Chais, estudiantes, monstruos, planchas, objetos, Manchas, la Burrita
  rumor.py             Contagio, audios reenviados y fusión en monstruos
  play.py              Escena de juego (campaña): reglas, interacción, victoria, derrota y dibujo
  interiores.py        Aula R-205, comedor y Rectorado
  misiones.py          Misiones secundarias y minijuegos (minijuegos.py)
  final.py             Batalla final contra el Tigre (con arena.py, decisiones.py, refuerzos.py, espada.py)
  susti.py             Modo SUSTI (con susti_mejoras.py, poderes.py, megafono.py, elegir.py)
  menu.py              Menú principal en vivo
  extras.py            Modo Extra: galería, bocetos y créditos
  scenes.py            Historieta de inicio y pantallas finales
  tutorial.py          «Cómo se juega»
  hud.py, guia.py      HUD, minimapa y guía del objetivo
  audio.py, chip.py    Sonido y música sintetizados (canciones.py, musica.py)
  ui.py                Fuentes, globos de diálogo y paneles
tests/test_core.py     Pruebas automáticas (incluye un bot que juega partidas completas)
tools/                 Generadores de sprites, texturas, ícono, capturas y el .exe
```

### Pruebas

```bash
pip install pytest
python -m pytest -q
```

Cubren la cámara 3D, el recorte de polígonos, el contagio (2 creyentes no forman monstruo y 3 sí), las planchas, el
medidor del rector, la victoria y la derrota, los interiores, la primera persona, el cooperativo, el modo SUSTI, el
menú y los Extras, y partidas completas jugadas por un bot.

## Capturas

| | |
|---|---|
| ![](docs/capturas/07_aula.png) | ![](docs/capturas/09_rectorado.png) |
| ![](docs/capturas/14_victoria.png) | ![](docs/capturas/15_derrota.png) |
| ![](docs/capturas/03_tutorial.png) | ![](docs/capturas/16_derrota_hora.png) |

## Créditos y referencias

- Hecho por **Sergio Sebastian Ninasivincha** e **Isaac Martel Balvin**.
- Referencias: **Resident Evil 4**, **Super Smash Bros.** (el narrador que anuncia personajes y resultados en el
  modo SUSTI) y **la UNI** misma.
- Proverbio: 三人成虎 (*sān rén chéng hǔ*), «Tres personas hacen un tigre», de las *Estrategias de los Reinos Combatientes*.
- Contexto: alertas oficiales de El Niño costero 2026 de la Comisión Multisectorial ENFEN.
- El profe del sombrero es un homenaje a los científicos de la UNI. Referencia: **Modesto Montoya**, físico nuclear
  peruano egresado de la UNI ([Wikipedia](https://en.wikipedia.org/wiki/Modesto_Montoya)).
- En memoria de **Vaquita** 🐾 y con cariño para **Manchas**.
