"""Constantes globales del juego «Tres audios hacen un tigre».

Todas las cifras de balance están aquí para poder ajustar la dificultad
sin tocar la lógica.
"""
import os
import sys

# Carpeta donde se escribe (guardado y caché): junto al .exe si está empaquetado, si no la del proyecto
DATOS = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else     os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --- Ventana -----------------------------------------------------------------
WIDTH, HEIGHT = 1280, 720
FPS = 60
TITLE = "Tres audios hacen un tigre — UNI 2026"

# --- Mundo (unidades = "píxeles de mapa"; norte = y pequeña) ------------------
WORLD_W, WORLD_H = 1800, 3800

# --- Cámara 3D ----------------------------------------------------------------
CAM_HEIGHT = 900      # altura de la cámara sobre el suelo
CAM_BACK = 600        # distancia hacia el sur desde el objetivo
CAM_FOCAL = 1000      # distancia focal en píxeles de pantalla
CAM_NEAR = 12.0       # plano cercano para recortar polígonos
CAM_LOOKAHEAD = 110   # cuánto mira la cámara hacia donde camina Chais
VIEW_RADIUS = 1250    # sólo se dibuja lo que está a esta distancia
# luz del oeste-noroeste: la sombra se corre (LUZ_DX, LUZ_DY) por unidad de altura
TARDE = True                   # luz de tarde: sol bajo, sombras largas, colores más ricos
LUZ_DX, LUZ_DY = (0.8, 0.56) if TARDE else (0.45, 0.32)
# primera persona (tecla V)
OJO = 50              # altura de los ojos de Chais
HORIZONTE = 0.42      # el horizonte cae a esta fracción del alto de pantalla
GIRO = 2.6            # radianes por segundo al girar con las flechas
MOUSE_SENS = 0.0035   # radianes por píxel de mouse
MIRAR_SENS = 0.9      # píxeles que sube o baja el horizonte por píxel de mouse
MIRAR_ARRIBA = 250    # cuánto puede bajar el horizonte (mirar arriba)
MIRAR_ABAJO = 210     # cuánto puede subir (mirar abajo)
VISTA_FP = 1700       # hasta dónde se ve el suelo en primera persona
ALTURA_FP = 1.8       # los edificios se ven así de más altos (la escala del mapa es para la vista de arriba)

# --- Tiempo de juego -----------------------------------------------------------
# 12:00 pm -> 3:00 pm en PLAY_SECONDS segundos reales
PLAY_SECONDS = 210
CLOCK_START_MIN = 12 * 60
CLOCK_END_MIN = 15 * 60

# Las fuentes oficiales se publican con el tiempo (minutos desde las 12:00):
# «la verdad llega más lento que el rumor».
SOURCE_UNLOCK_MIN = {"SENAMHI": 0, "ENFEN": 60, "INDECI": 100}

# --- Chais -----------------------------------------------------------------------
PLAYER_SPEED = 195
PLAYER_RADIUS = 14
PLAYER_MAX_HP = 100
PLAYER_START_AMMO = 15
PLAYER_MAX_AMMO = 25
POCAS_PLANCHAS = 3                # desde aquí el contador palpita en rojo
PLANCHA_SPEED = 620
PLANCHA_RANGE = 520
PLANCHA_DAMAGE = 25
SHOOT_COOLDOWN = 0.28
DESTELLOS = True               # Opciones: «Destellos» (accesibilidad)
J2_LANZAR = ("j",)            # J2: flechas + J K L I (sólo esas: no chocan con las del J1)
J2_USAR = ("k",)
J2_PODER = ("l",)             # verdad en la campaña, su poder en SUSTI (ENTER no: ENTER sólo pasa diálogos)
J2_EXTRA = ("i",)             # voltereta en SUSTI
CAPI_TRANS, CAPI_SALTO = 0.7, 0.24     # transformación y salto del pisotón (el daño cae al aterrizar)
CAPI_DUR, CAPI_CD, CAPI_RADIO, CAPI_DANO = 7.0, 0.55, 150, 55    # SUSTI: Crackpi se vuelve capibara gigante
ELECCION_TIEMPO = 4.5           # de a dos: segundos para elegir la mejora (si no, una al azar)
MEJORA_VIDA = 0.07               # cada mejora tomada: +7 % de vida a los monstruos que aparezcan
COOP_JEFES = 1.5               # con 2 jugadores: jefes con más vida y monstruos más seguido
COOP_HORDA = 1.5
COOP_REVIVIR = 8.0             # cooperativo: segundos dormido (x4 más rápido si tu pata está al lado)
HURT_DUR = 0.3                 # animación de dolor de Chais
MORDIDA_CADA = 0.5             # los monstruos muerden cada medio segundo (mismo daño por segundo que antes)
MORDIDA_DUR = 0.28
HITSTOP, HITSTOP_JEFE = 0.045, 0.12
ESQUIVE = True                 # SHIFT: esquive de prueba (se puede apagar aquí)
ESQUIVE_DUR, ESQUIVE_VEL, ESQUIVE_CD, ESQUIVE_INVUL = 0.3, 2.0, 1.8, 0.34
AUTOAIM_RANGE = 420
INTERACT_RANGE = 85

# --- Rumor --------------------------------------------------------------------
N_STUDENTS = 85
VARIANTES_ESTUDIANTE = 16      # hojas estudiante_00..15; después vienen las del grupo secreto
STUDENT_SPEED = 55
BELIEVER_SEEK_RANGE = 300
INFECT_RADIUS = 70
INFECT_TICK = 0.5
INFECT_BASE = 0.12
HUDDLE_RADIUS = 58
HUDDLE_TIME = 1.2
IMMUNE_TIME = 25.0
# segundos entre "audios reenviados" (nuevos creyentes) en cada fase
SEED_INTERVAL = (22.0, 16.0, 11.0)
PRIMER_AUDIO = 4.0
SEED_EXTRA = 0                # gente extra que recibe cada audio nuevo (Apeligrado: +1)
SEED_NORTE = (0.5, 0.35, 0.0)   # prob. de que el audio caiga en el norte del campus por fase
VIRAL_MULT = (1.0, 1.25, 1.5)

# --- Monstruos ------------------------------------------------------------------
MONSTER_HP_PER_MEMBER = 30
MONSTER_MAX_MEMBERS = 8
MONSTER_SPEED = 50
MONSTER_CHASE_RANGE = 200
MONSTER_DAMAGE_PER_SEC = 15
TIGER_HP = 360
TIGER_SPEED = 55
TIGRE_SALTO_RANGO = 230    # si Chais intenta rodearlo a esta distancia, el Tigre salta a cortarle el paso
TIGRE_SALTO_AVISO = 0.42   # se agacha y ruge antes de saltar
TIGRE_SALTO_DUR = 0.5
TIGRE_SALTO_LARGO = 170
TIGRE_SALTO_CD = 2.4
TIGRE_GOLPE = 20         # el Tigre es sólido: si lo tocas te empuja y te quita esto
TIGRE_EMPUJE = 45
TIGRE_GOLPE_CD = 0.8
# repertorio del Tigre además del salto; entre un ataque y otro descansa TIGRE_PAUSA
TIGRE_ATAQUES = ("zarpazo", "embestida", "rugido")
TIGRE_PAUSA = 1.15
FURIA_CD, FURIA_PAUSA = 0.55, 0.55   # enfurecido (rojo): recarga sus ataques y descansa en algo más de la mitad
FURIA_DANO = 1.2              # y en el SUSTI además pega un 20 % más fuerte
FURIA_DANO_CAMPANA = 0.8      # en la campaña, como ataca más seguido, cada golpe enfurecido duele menos
# SUSTI: a media vida el Tigre encierra a un jugador con sus cachorros (game/encierro.py)
ENCIERRO_UMBRAL, ENCIERRO_RADIO, ENCIERRO_MAX = 0.5, 330, 25.0
ENCIERRO_HIJOS, ENCIERRO_VIDA = 3, 0.12      # cachorros (+1 de a dos) y su vida (× la del Tigre)
# con las 3 fuentes, al acercarse al Rectorado el Tigre embosca: su sombra te sigue, se fija y cae
FINAL_RADIO = 650            # con las 3 fuentes, a esta distancia del Rectorado empieza la batalla final
FINAL_VIDA = 5.0             # el Tigre de la batalla final: vida × esto, peleada por tercios
FINAL_DANO = 1.3             # en la arena sus golpes duelen más
CASCOTE_RADIO, CASCOTE_DANO, CASCOTE_TIGRE = 46, 14, 30   # fase final: pedazos de realidad que caen
COOP_FINAL_VIDA = 1.1        # de a dos aguanta más (sobre el ×1.4 del Tigre cooperativo)
SOLO_FINAL_DANO, SOLO_FINAL_VIDA = 0.6, 0.75  # jugando solo: daño y vida del Tigre en la batalla final
FINAL_RODILLAS = 8.0         # segundos de rodillas: si no le clavas la fuente, se levanta y recupera la fase
FINAL_MINIS = 3              # fase final: minitigres que manda desde el techo del Rectorado (+1 de a dos)
MINI_VIDA, MINI_DANO = 0.33, 0.6   # minitigre: vida (× TIGER_HP) y daño respecto del Tigre
FINAL_INTENTOS = 3           # intentos contra el Tigre antes de que gane el rumor
MUSICA_DORADO = False        # música del Hey Fit dorado: apagada por ahora
DECIDE_TIEMPO = 2.0          # final verdadero: segundos para cada tecla
FINAL_REPONER = 4.0          # cada cuánto el público tira un paquete de planchas si a alguien le faltan
VIRAL_FINAL_VIDA = 1.5       # final verdadero: el Tigre Viral
EQUIPO_DORADO = 16.0         # segundos de Hey Fit dorado que regala Willy en el final verdadero
ZARPAZO_ALCANCE = 62       # desde la cabeza
ZARPAZO_AVISO = 0.4
ZARPAZO_DANO = 18
ZARPAZO_CD = 1.2
EMBESTIDA_AVISO = 0.8      # raspa el suelo y marca la línea; se fija el rumbo al final
EMBESTIDA_VEL = 520
EMBESTIDA_DUR = 1.1
EMBESTIDA_DANO = 25
EMBESTIDA_ATONTA = 2.4     # si se estrella contra una pared queda aturdido
EMBESTIDA_CD = 6.0
RUGIDO_AVISO = 0.65
RUGIDO_RADIO = 290
RUGIDO_DANO = 12
RUGIDO_CD = 7.0
TIGRE_SE_DIVIDE = True     # a media vida se parte en 3 tigres medianos (un ataque cada uno)
MEDIANO_CD = {"zarpazo": 0.7, "embestida": 2.4, "rugido": 2.8}   # los medianos atacan seguido: es su gracia
MEDIANO_PAUSA = 0.3
TIGRE_DIVIDIDO = 20.0      # segundos hasta que los medianos se vuelven a juntar
RECTOR_METER_MAX = 3
# tipos de monstruo por fase (antes 1 pm, 1-2 pm, desde 2 pm); el resto es audio
PROB_VOZ = (0.0, 0.10, 0.20)
PROB_CAPTURA = (0.0, 0.20, 0.30)
ALTAVOZ_CADA = 6.0
ALTAVOZ_RADIO = 140
ENTREVISTA_TIEMPO = 5.0

# --- Modo SUSTI sin piedad (siempre con las cifras de Apeligrado) ------------------
SUSTI_META = 150             # enemigos derrotados para que llegue el Tigre (×2 en cooperativo)
SUSTI_JEFES_META = (("cadena", 0.2), ("megafono", 0.43), ("captura", 0.7))   # fracción de la meta
SUSTI_JEFE_CADA = 35         # en Infinito, derrotados entre jefe y jefe (×2 de a dos)
SUSTI_GUIA = 2.8             # guía rápida de lo nuevo antes de empezar (se salta con cualquier tecla)
SUSTI_LISTOS = 1.4           # «¿LISTOS?» antes de empezar
PODER_PUNTOS = 1.5            # puntos mientras dura el poder de Crackpi, Willy, Edy o Darcy (Chais: ×2)
SUSTI_TIEMPO = 80            # el reloj empieza en 1:20
SUSTI_TIEMPO_KILL = 0.8      # segundos que da cada derrota
SUSTI_RELOJ_VEL = 1.15       # el reloj corre un poco más rápido que el tiempo real
COOP_TIEMPO_KILL = 0.7       # de a dos se derrota más seguido: cada derrota da menos tiempo
SUSTI_TIEMPO_JEFE = 15
SUSTI_RELOJ_TOPE = 120       # el reloj no guarda más de 2:00
SUSTI_BONO_TIEMPO = 20       # puntos por cada segundo que sobra al ganar
COMBO_VENTANA = 4.0          # segundos para seguir el combo
COMBO_TIEMPO = 2             # segundos extra cada 10 de combo
COMBO_TOPE = 3.0
VIRAL_CADA = 25.0
VIRAL_VIDA = 2.5
VIRAL_TIEMPO = 8
VIRAL_PUNTOS = 500
EMBISTE_AVISO, EMBISTE_VEL, EMBISTE_DUR = 0.6, 430, 0.55
EMBISTE_DANO, EMBISTE_CD, EMBISTE_ATURDE = 16, 4.0, 1.6
EMBISTE_DANO_CAMPANA = 10     # en la campaña la captura embiste más suave
ATRAE_AVISO, ATRAE_DUR, ATRAE_CD = 0.7, 1.6, 6.0
ATRAE_ALCANCE, ATRAE_FUERZA = 380, 125
CADENA_CD = 4.5                  # minijefes: Cadena (reenvío en abanico / enrosque)
REENVIO_AVISO, REENVIO_ABANICO, REENVIO_VEL, REENVIO_DANO = 0.7, 16, 330, 12
ENROSQUE_RADIO, ENROSQUE_GIRO, ENROSQUE_DUR = 85, 2.6, 3.2
PULSO_RADIO, PULSO_AVISO, PULSO_CD, PULSO_DANO = 150, 0.5, 4.0, 12      # Megáfono
ECO_RADIO, ECO_DUR, ECO_LENTO = 95, 4.0, 0.55
LLUVIA_CD, LLUVIA_AVISO, LLUVIA_RADIO, LLUVIA_DANO = 6.0, 1.1, 55, 14   # Captura Viral
FLASH_CD, FLASH_DUR = 9.0, 0.6
FORMULARIO_CADA = 25             # derrotados entre Formulario y Formulario
SUSTI_SUBE_VIDA = 0.3        # en Infinito, tras cada Tigre todos tienen +30 % de vida
SUSTI_CADA = (0.75, 0.28)    # segundos entre monstruo y monstruo: al empezar y a tope
SUSTI_TOPE = (12, 24)        # monstruos a la vez: al empezar y a tope
SUSTI_RAMPA = 150.0          # segundos hasta llegar a tope
SUSTI_INICIO = (1150, 750)  # explanada abierta: ahí empieza Chais
SUSTI_APARECE = (420, 700)
SUSTI_ATASCO = 8             # segundos sin acercarse para darlo por atascado   # distancia a Chais donde aparecen
SUSTI_VIDA_NORMAL = 0.45     # los monstruos normales son más frágiles: vienen muchos
SUSTI_SUELTA_PLANCHAS = 0.5  # probabilidad de que un monstruo deje un paquete
AMANECIDA_DUR = 8.0
AMANECIDA_LLENA = 20         # derrotados para llenar la barra
AMANECIDA_CADENCIA = 0.35    # el disparo espera esto × lo normal
ESLABONES = 9
ESLABON_HP = 95
CADENA_VEL = 115
MEGAFONO_HP = 680
MEGAFONO_GRITO_CADA = 3.4
MEGAFONO_AVISO = 0.9
MEGAFONO_ALCANCE = 400
MEGAFONO_DANO = 18
MEGAFONO_LLAMA_CADA = 10.0
CAMP_MEGA_HP, CAMP_MEGA_GRITO, CAMP_MEGA_PULSO = 300, 12, 8     # el Megáfono de la campaña (2:00 pm)
CAMP_MEGA_ALCANCE, CAMP_MEGA_AVISO, CAMP_MEGA_CADA = 300, 1.2, 5.0
CAMP_MEGA_CONVENCE = 2            # estudiantes por grito
CAPTURA_VIRAL_HP = {3: 390, 2: 160, 1: 70}

# --- Objetos --------------------------------------------------------------------
HEYFIT_HEAL = 25
HEYFIT_BOOST_TIME = 4.0
HEYFIT_BOOST_MULT = 1.6
PICKUP_RESPAWN = 24.0
PLANCHA_PACK = 8
WAVE_RADIUS = 230
WAVE_DAMAGE = 70
MANCHAS_BARK_COOLDOWN = 4.5
MANCHAS_BARK_RADIUS = 110
WILLY_COOLDOWN = 25.0
COPIER_COOLDOWN = 15.0

# --- Evento secreto: las fijas falsas -----------------------------------------------
FIJAS_COSTO_VIDA = 30
FIJAS_COSTO_PLANCHAS = 0.9
DORADO_VEL = 1.15
DORADO_CADENCIA = 0.38       # Hey Fit dorado: planchas doradas, más seguidas, sin gastar y con más daño
DORADO_DANO = 1.6
WILLY_DUR, WILLY_CADENCIA, WILLY_ALCANCE, WILLY_CURA = 10.0, 0.28, 520, 30    # SUSTI: llega el grupo de estudio
WILLY_TRAGO = 1.0            # lo que tarda cada compañero en tomarse su Hey Fit al llegar
EDY_DUR, EDY_PELOTA, EDY_LLUVIA_CADA, EDY_LLUVIA_N = 8.0, 1.4, 1.3, 5          # SUSTI: MODO GOLAZO
EDY_CAIDA, EDY_RADIO, EDY_DANO, EDY_ALCANCE = 0.7, 85, 45, 600
DARCY_DUR, DARCY_MECHA, DARCY_PAUSA = 9.0, 1.1, 0.5                            # SUSTI: CAJA SORPRESA (una a la vez)
DARCY_BOMBA_RADIO, DARCY_BOMBA_DANO, DARCY_CARTAS = 430, 95, 16
DARCY_RACIMO, DARCY_RACIMO_RADIO, DARCY_RACIMO_DANO = 6, 120, 60

# --- Burrita (bus UNI) --------------------------------------------------------------
BUS_SPEED = 260
BUS_STOP_TIME = 3.5

# --- Paleta (línea gráfica: guinda UNI + gris Lima + verde chat) ----------------
GUINDA = (128, 24, 40)
GUINDA_DARK = (86, 14, 26)
CREMA = (238, 228, 205)
SUELO = (201, 190, 164)
PISTA = (96, 96, 100)
PISTA_LINEA = (226, 196, 60)
CESPED = (110, 150, 80)
CHAT = (37, 211, 102)          # verde "audio de WhatsApp"
CURADO = (70, 150, 235)
AMARILLO = (250, 205, 50)
BLANCO = (250, 250, 245)
ROJO = (220, 50, 50)
NARANJA = (240, 140, 40)
CIELO = (200, 224, 242)        # celeste del horizonte (y de la bruma lejana)
CIELO_ALTO = (78, 140, 222)    # azul del cielo arriba en primera persona
CIELO_NOCHE = (44, 40, 86)
CIELO_NOCHE_ALTO = (6, 8, 26)
GRANO = 0.0                    # grano de las texturas: 0 = colores planos (estilo anime), 1 = con ruido
SOMBRA_TINTE = (1.0, 1.1, 0.78)    # las sombras oscurecen menos el azul: sombras azul-violeta
SOMBRA_FUERZA, AO_FUERZA = 0.4, 0.3   # sombra proyectada y penumbra al pie de paredes y árboles
LUZ_CALIDA = (1.04, 1.0, 0.93)     # lo que da el sol se calienta un poco
VENTANAS_PRENDIDAS = 0.26          # ventanas con luz cálida adentro
BALDOSAS = True                    # plazas de baldosas en vez de arena lisa
ATMOSFERA = True                   # sombras de nubes, bruma a lo lejos y viñeta (como un shader)
VIENTO_CUADROS, VIENTO_VEL = 8, 0.35   # árboles que se mecen
TERRAZA_X, TERRAZA_ALTO, TERRAZA_CARA = 1500, 130, 130   # el cerro en terrazas: desde dónde, alto de cada una, pared
GRADO = (1.22, 0.9, (1.08, 1.0, 0.86)) if TARDE else (1.0, 1.0, (1.0, 1.0, 1.0))   # saturación, exposición, tinte de luz
if TARDE:
    SOMBRA_FUERZA, AO_FUERZA, LUZ_CALIDA = 0.48, 0.34, (1.1, 1.0, 0.84)
