"""Modo Extra: galería de personajes y monstruos, bocetos del desarrollo y créditos."""
import math
import os

import pygame

from . import settings as S
from . import transiciones as TR
from . import ui
from .menu import DORADO, pata
from .sprites import ASSETS, a_alto, caminando

GUINDA_CLARO = (176, 44, 66)
TEXTO = (236, 226, 214)

# (sprite, nombre, rol, descripción)
PERSONAJES = [
    ("chais", "Chais", "Protagonista", "Tiene examen final a las 3:00 pm y el rumor quiere cerrar la UNI. Desmiente a los "
     "creyentes con planchas y junta las 3 fuentes oficiales para el rector."),
    ("crackpi", "Crackpi", "Tu Capichais (J2)", "El compañero de Chais en el modo de dos jugadores. En el SUSTI se vuelve "
     "capibara: nada le hace daño y aplasta todo a su alrededor."),
    ("willy", "Willy", "Donde Willy", "El del kiosko. Sabe dónde está cada comunicado. En el SUSTI llega con su grupo de "
     "estudio a lanzar planchas y curarte."),
    ("edy", "Edy", "El de los penales", "Te reta a una tanda de penales en la cancha. En el SUSTI patea pelotas que rebotan "
     "sobre los monstruos."),
    ("darcy", "Darcy", "La del trilero", "Si le ganas el juego de las cartas, te ayuda. En el SUSTI deja cajas sorpresa: "
     "bombazo, lluvia de cartas o racimo."),
    ("tesista", "Danna", "Tesista", "Hace su encuesta sobre rumores. Si la ayudas, el rector recuerda su tesis al final."),
    ("cientifico", "El profe del sombrero", "ENFEN", "Frente a la Biblioteca, con el comunicado del ENFEN de la 1:00 pm."),
    ("montoya", "Montoya", "Leyenda UNI", "Aparece de la nada con su micrófono para entrevistarte."),
    ("profe", "El profe del R-205", "Aula R-205", "Donde empieza el día de Chais: el examen es a las 3:00 pm."),
    ("copias", "La de las copias", "Fotocopiadora", "Te recarga las planchas. Sin planchas no hay cómo desmentir."),
    ("rector", "El rector", "Rectorado", "Decide si se cierra la UNI. Escucha al primero que le llegue: el rumor o las fuentes."),
    ("secretaria", "La secretaria", "Rectorado", "Teclea sin parar en su laptop y te avisa si el rector puede atenderte."),
    ("manchas", "Manchas", "El perrito del campus", "Ladra a los monstruos y defiende a Chais cuando cae."),
]
# (hoja, nombre, qué es, cómo se vence)
MONSTRUOS = [
    ("monster", "Audio del rumor", "Tres creyentes juntos forman un monstruo. Va directo al Rectorado a contarle el "
     "rumor al rector.", "A planchazos: cada plancha es un dato verificado."),
    ("monster_viral", "Audio viral", "Un audio que ya se reenvió demasiadas veces: dorado, más rápido y más resistente.",
     "Igual que el audio, pero aguanta más. No lo dejes llegar."),
    ("nota_voz", "Nota de voz", "Cada cierto tiempo pone el audio en altavoz y convence a alguien más.",
     "Destrúyela rápido, antes de que contagie a medio campus."),
    ("captura", "Captura de pantalla", "Una captura sacada de contexto. Se agacha, apunta y embiste.",
     "Esquívala cuando avisa y desmiéntela por detrás."),
    ("megafono", "Megáfono", "Minijefe del SUSTI: grita el rumor y lo que dice te empuja.",
     "Muévete fuera de su grito y ataca entre gritos."),
    ("cadena_cabeza", "Cadena reenviada", "Minijefe del SUSTI: una fila de audios reenviados. Sólo la cabeza recibe daño.",
     "Apunta siempre a la cabeza; cuando cae, la siguiente toma su lugar."),
    ("tiger", "El Tigre", "Lo que pasa cuando tres audios dicen lo mismo: el rumor hecho realidad. «Tres personas hacen un "
     "tigre».", "Con las 3 fuentes oficiales: ENFEN, SENAMHI e INDECI."),
]
BOCETOS = [
    "Los primeros estilos que probamos para los personajes.",
    "El primer reparto, antes del rediseño.",
    "Chais: las primeras pruebas caminando.",
    "Chais de la versión 1 a la 4.",
    "Chais final, en sus 4 direcciones.",
    "El reparto completo del juego.",
    "Manchas, el perrito del campus.",
    "Los primeros monstruos del audio.",
    "Bocetos del Tigre.",
    "Monstruos y Tigre en el campus: propuesta A contra B.",
    "El Rectorado visto de cerca.",
    "El cerro de día y de noche.",
    "Una propuesta de menú: el mural de corcho.",
    "El rediseño final de los monstruos.",
]
SECCIONES = {"galeria": "Galería", "bocetos": "Bocetos", "creditos": "Créditos"}


class ExtrasScene:
    def __init__(self, app, seccion):
        self.app, self.fonts, self.seccion = app, app.fonts_menu, seccion
        self.t, self.sel, self.cambio = 0.0, 0, 0.0
        self.pestana = "personajes"
        self._fondo = self._hacer_fondo()
        self._bocetos = {}

    # --- datos ---------------------------------------------------------------
    def _lista(self):
        if self.seccion == "galeria":
            return PERSONAJES if self.pestana == "personajes" else MONSTRUOS
        if self.seccion == "bocetos":
            return BOCETOS
        return []

    def _boceto(self, i):
        if i not in self._bocetos:
            img = pygame.image.load(os.path.join(ASSETS, "bocetos", f"{i:02d}.png"))
            self._bocetos[i] = img.convert() if pygame.display.get_surface() else img
        return self._bocetos[i]

    # --- entrada -------------------------------------------------------------
    def handle_event(self, ev):
        if ev.type != pygame.KEYDOWN:
            return
        k, n = ev.key, len(self._lista())
        if k in (pygame.K_ESCAPE, pygame.K_BACKSPACE) or (self.seccion == "creditos" and k in (
                pygame.K_RETURN, pygame.K_SPACE, pygame.K_KP_ENTER)):
            self.app.audio.play("blip")
            self.app.go_title(TR.Entrada("iris", 0.4), "extras")
            return
        if not n:
            return
        atras = (pygame.K_UP, pygame.K_w) if self.seccion == "galeria" else (pygame.K_LEFT, pygame.K_a)
        adelante = (pygame.K_DOWN, pygame.K_s) if self.seccion == "galeria" else (pygame.K_RIGHT, pygame.K_d)
        if k in atras or k in adelante:
            self.sel = (self.sel + (1 if k in adelante else -1)) % n
            self.cambio = self.t
            self.app.audio.play("blip")
        elif self.seccion == "galeria" and k in (pygame.K_TAB, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_a, pygame.K_d):
            self.pestana = "monstruos" if self.pestana == "personajes" else "personajes"
            self.sel, self.cambio = 0, self.t
            self.app.audio.play("blip")

    def update(self, dt):
        self.t += dt

    # --- dibujo --------------------------------------------------------------
    def _hacer_fondo(self):
        f = pygame.Surface((S.WIDTH, S.HEIGHT))
        for y in range(S.HEIGHT):
            k = y / S.HEIGHT
            pygame.draw.line(f, (int(44 - 22 * k), int(14 - 6 * k), int(26 - 10 * k)), (0, y), (S.WIDTH, y))
        for i in range(40):                                     # huellas tenues de fondo
            x, y = (i * 173) % S.WIDTH, (i * 97) % S.HEIGHT
            pata(f, x, y, 0.8, col=(58, 22, 36), borde=(50, 18, 30))
        return f

    def _cabecera(self, surf, ayuda):
        ui.text(surf, self.fonts, SECCIONES[self.seccion].upper(), (56, 30), 34, DORADO, True)
        pygame.draw.line(surf, DORADO, (56, 78), (56 + int(360 * min(1.0, self.t / 0.4)), 78), 2)
        ui.text(surf, self.fonts, ayuda, (S.WIDTH // 2, S.HEIGHT - 26), 16, (200, 186, 176), False, "center")

    def draw(self, surf):
        surf.blit(self._fondo, (0, 0))
        getattr(self, "_draw_" + self.seccion)(surf)

    # galería -------------------------------------------------------------------
    def _draw_galeria(self, surf):
        self._cabecera(surf, "W / S: elegir   ·   A / D o TAB: personajes / monstruos   ·   ESC: volver")
        for i, (clave, nombre) in enumerate((("personajes", "Personajes"), ("monstruos", "Monstruos"))):
            r = pygame.Rect(470 + i * 190, 30, 176, 40)
            activa = clave == self.pestana
            ui.panel(surf, r, color=GUINDA_CLARO if activa else (40, 20, 30), alpha=235 if activa else 160,
                     border=DORADO if activa else (90, 50, 64))
            ui.text(surf, self.fonts, nombre, r.center, 20, (255, 240, 200) if activa else (170, 150, 150), True, "center")
        lista = self._lista()
        alto = min(40, 560 // len(lista))
        for i, fila in enumerate(lista):
            r = pygame.Rect(56, 104 + i * alto, 330, alto - 4)
            elegido = i == self.sel
            if elegido:
                ui.panel(surf, r, color=GUINDA_CLARO, alpha=220, border=DORADO)
                pata(surf, r.x + 16, r.centery + 3 - abs(math.sin(self.t * 4)) * 2, 0.7)
            ui.text(surf, self.fonts, fila[1], (r.x + 34, r.centery), 19,
                    (255, 236, 160) if elegido else (226, 214, 204), True, "midleft")
        ficha = pygame.Rect(420, 96, S.WIDTH - 476, S.HEIGHT - 150)
        ui.panel(surf, ficha, alpha=200, border=(120, 60, 76))
        if self.pestana == "personajes":
            self._ficha_personaje(surf, ficha, *lista[self.sel])
        else:
            self._ficha_monstruo(surf, ficha, *lista[self.sel])

    def _entrada(self):
        """0 → 1 justo después de cambiar de ficha (para que el sprite entre con un saltito)."""
        return min(1.0, (self.t - self.cambio) / 0.35)

    @staticmethod
    def _sombra(surf, c, ancho):
        sh = pygame.Surface((max(10, ancho), 24), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 110), sh.get_rect())
        surf.blit(sh, sh.get_rect(center=c))

    def _pie_sprite(self, surf, img, c, sombra=150):
        self._sombra(surf, c, sombra)
        surf.blit(img, img.get_rect(midbottom=(c[0], c[1] + 4)))

    def _ficha_personaje(self, surf, ficha, clave, nombre, rol, texto):
        sp = self.app.sprites
        if clave == "manchas":
            hoja = sp.manchas
        elif clave == "cientifico":
            hoja = sp.scientist
        else:
            hoja = sp.de(clave)[0] if clave in ("chais", "crackpi", "willy", "edy", "darcy") else getattr(sp, clave)
        u = self.t - self.cambio
        ciclo = u % 6                                            # de frente, camina un poco y voltea
        if ciclo < 2.5:
            img = hoja["frente"][0]
        elif ciclo < 4.5:
            img = caminando(hoja["derecha"], self.t, 10) if len(hoja["derecha"]) > 3 else \
                hoja["derecha"][1 + int(self.t * 8) % 2]
        else:
            img = hoja["izquierda"][0]
        k = self._entrada()
        alto = (150 if clave == "manchas" else 300) * (0.7 + 0.3 * k)
        img = a_alto(img, int(alto * (1 + 0.012 * math.sin(self.t * 2.2))))
        x, piso = ficha.x + 210, ficha.bottom - 60
        self._sombra(surf, (x, piso), 170)
        surf.blit(img, img.get_rect(midbottom=(x, piso + 4 - math.sin(k * math.pi) * 26)))
        self._textos(surf, ficha, nombre, rol, [texto])

    def _ficha_monstruo(self, surf, ficha, hoja_n, nombre, que, vence):
        sp = self.app.sprites
        hoja = getattr(sp, hoja_n)
        k = self._entrada()
        if hoja_n == "tiger":
            ruge = (self.t % 5) > 3.8                           # camina en el sitio y de rato en rato ruge
            img = sp.tiger_poses["ruge"]["frente"][int(self.t * 4) % 2] if ruge else hoja["derecha"][int(self.t * 8) % 4]
            alto = 230
        else:
            img = hoja["frente"][int(self.t * 3) % 2]
            alto = 200 if hoja_n != "cadena_cabeza" else 150
        flota = hoja_n in ("monster", "monster_viral", "cadena_cabeza")
        sube = (14 + math.sin(self.t * 2.6) * 8) if flota else abs(math.sin(self.t * 4)) * 12
        img = a_alto(img, int(alto * (0.7 + 0.3 * k)))
        piso = ficha.bottom - 60
        self._sombra(surf, (ficha.x + 210, piso), 170 - int(sube * 2))
        surf.blit(img, img.get_rect(midbottom=(ficha.x + 210, piso + 4 - sube - math.sin(k * math.pi) * 20)))
        self._textos(surf, ficha, nombre, "Monstruo del rumor" if hoja_n != "tiger" else "Jefe final",
                     ["Qué es: " + que, "Cómo se vence: " + vence])

    def _textos(self, surf, ficha, nombre, rol, parrafos):
        x, ancho = ficha.x + 420, ficha.w - 450
        ui.text(surf, self.fonts, nombre, (x, ficha.y + 40), 34, (255, 240, 210), True)
        tag = ui.text(surf, self.fonts, rol, (x + 10, ficha.y + 104), 17, (40, 20, 24), True)
        pygame.draw.rect(surf, DORADO, tag.inflate(20, 10), border_radius=8)
        ui.text(surf, self.fonts, rol, (x + 10, ficha.y + 104), 17, (40, 20, 24), True)
        y = ficha.y + 150
        for p in parrafos:
            for ln in ui.wrap(p, self.fonts.get(19), ancho):
                ui.text(surf, self.fonts, ln, (x, y), 19, TEXTO, False)
                y += 28
            y += 14

    # bocetos -------------------------------------------------------------------
    def _draw_bocetos(self, surf):
        self._cabecera(surf, "A / D: anterior / siguiente   ·   ESC: volver")
        ui.text(surf, self.fonts, f"{self.sel + 1} / {len(BOCETOS)}", (S.WIDTH - 56, 40), 22, (226, 214, 204), True,
                "topright")
        img = self._boceto(self.sel)
        caja = pygame.Rect(0, 0, 1120, 540)
        caja.center = (S.WIDTH // 2, 380)
        k = min(caja.w / img.get_width(), caja.h / img.get_height(), 1.6)
        img = pygame.transform.smoothscale(img, (int(img.get_width() * k), int(img.get_height() * k)))
        e = self._entrada()
        r = img.get_rect(center=(caja.centerx, caja.centery + int((1 - e) * 30)))
        marco = r.inflate(16, 16)
        pygame.draw.rect(surf, (246, 238, 222), marco, border_radius=4)          # como una foto pegada
        img.set_alpha(int(255 * e))
        surf.blit(img, r)
        for dx in (-1, 1):                                                       # chinches
            pygame.draw.circle(surf, (200, 40, 50), (marco.centerx + dx * marco.w // 3, marco.y + 4), 7)
        ui.text(surf, self.fonts, BOCETOS[self.sel], (S.WIDTH // 2, marco.bottom + 22), 20, (255, 236, 200), True,
                "center")

    # créditos ------------------------------------------------------------------
    def _draw_creditos(self, surf):
        self._cabecera(surf, "ESC o ENTER: volver")
        sp, t = self.app.sprites, self.t
        ui.text(surf, self.fonts, "TRES AUDIOS", (S.WIDTH // 2, 120), 52, (255, 255, 255), True, "center")
        ui.text(surf, self.fonts, "HACEN UN TIGRE", (S.WIDTH // 2, 172), 52, (240, 150, 40), True, "center")
        ui.text(surf, self.fonts, "Hecho por", (S.WIDTH // 2, 250), 20, (200, 186, 176), False, "center")
        for i, (n, nombre, apellido) in enumerate((("sebas", "Sergio Sebastian", "Ninasivincha"),
                                                   ("isaac", "Isaac", "Martel Balvin"))):
            x = S.WIDTH // 2 + (i * 2 - 1) * 210
            pose = "saluda" if (t + i * 0.8) % 4 < 1.6 else "base"
            hoja = sp.avatares[n][pose]["frente"]
            img = a_alto(hoja[int(t * 5) % len(hoja)] if pose == "saluda" else hoja[0], 170)
            self._pie_sprite(surf, img, (x, 470), 120)
            ui.text(surf, self.fonts, nombre, (x, 496), 24, (255, 236, 160), True, "center")
            ui.text(surf, self.fonts, apellido, (x, 524), 20, (236, 214, 180), True, "center")
        y = 560
        for titulo, texto in (("Referencias", "Resident Evil 4  ·  Super Smash Bros.  ·  La UNI"),
                              ("Curso", "Computación Gráfica  ·  Universidad Nacional de Ingeniería, 2026"),
                              ("Hecho con", "Python y Pygame")):
            ui.text(surf, self.fonts, titulo.upper(), (S.WIDTH // 2 - 20, y), 16, DORADO, True, "topright")
            ui.text(surf, self.fonts, texto, (S.WIDTH // 2 + 20, y), 16, TEXTO, False)
            y += 30
        ruge = t % 6 > 4.8                                     # junto al título, como en el menú
        tig = a_alto(sp.tiger_poses["ruge"]["derecha"][int(t * 6) % 2] if ruge else sp.tiger["derecha"][int(t * 6) % 4], 80)
        surf.blit(tig, tig.get_rect(midbottom=(250, 200 + math.sin(t * 2) * 3)))
