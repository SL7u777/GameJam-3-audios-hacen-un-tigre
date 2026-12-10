"""Evento secreto: el grupo que estudia con fijas falsas detrás de la Biblioteca.

Si Chais les da sus fijas (cuesta vida máxima y planchas), Rydel lo manda
Donde Willy por un Hey Fit dorado, y al ganar aprueba toda la clase.
"""
import math

from . import content as C
from . import settings as S
from . import ui
from .entities import Student
from .guia import escala_sobre

CENTRO = (910, 1700)          # jardín detrás de la Biblioteca
RADIO_HABLA = 450
VARIANTES = tuple(range(S.VARIANTES_ESTUDIANTE, S.VARIANTES_ESTUDIANTE + 5))  # hojas clase_* (ropa propia)


class Secreto:
    def __init__(self, play):
        self.play = play
        self.estado = "nervioso"         # nervioso -> ayudados -> regalo
        self.alumnos = []
        puestos = [(0, -28), (-72, -24), (72, -24), (-36, 16), (36, 16)]
        for nombre, (dx, dy), v in zip(C.CLASE, puestos, VARIANTES):
            s = Student(CENTRO[0] + dx, CENTRO[1] + dy, v, play.rnd)
            s.nombre = nombre
            s.mira = (-dx, -dy)
            self.alumnos.append(s)
        self.habla_t = 1.0

    @property
    def ayudo(self):
        return self.estado != "nervioso"

    def cerca(self, r):
        p = self.play.player
        return math.hypot(CENTRO[0] - p.x, CENTRO[1] - p.y) < r

    def update(self, dt):
        for s in self.alumnos:
            s.tick_speech(dt)
            s.anim_t += dt * 0.15
        self.habla_t -= dt
        if self.habla_t > 0 or not self.cerca(RADIO_HABLA):
            return
        self.habla_t = self.play.rnd.uniform(1.8, 3.0)
        libres = [s for s in self.alumnos if not s.speech]
        if libres:
            nervioso = self.estado == "nervioso"
            lineas = C.FIJAS_NERVIOSOS if nervioso else C.FIJAS_GRACIAS
            self.play.rnd.choice(libres).say(self.play.rnd.choice(lineas), "normal" if nervioso else "curado", 2.4)

    # ------------------------------------------------------------------
    def interaccion(self):
        if not self.cerca(S.INTERACT_RANGE + 30):
            return None
        if self.estado == "nervioso":
            return (f"Darles tus fijas (−{S.FIJAS_COSTO_VIDA} vida máx., "
                    f"−{int(S.FIJAS_COSTO_PLANCHAS * 100)}% planchas)", "fijas")
        return ("Hablar con Rydel", "fijas")

    def interactuar(self):
        play = self.play
        retratos = ["clase_" + n.lower() for n in C.CLASE]
        if self.estado != "nervioso":
            linea = C.quitar_nombre(C.RYDEL_PISTA) if self.estado == "ayudados" else "¡Suerte en el examen, Chais!"
            play.hablar("Rydel", retratos[:1], [linea])
            return
        play.hablar("Rydel y su grupo", retratos, C.FIJAS_DIALOGO + [
            f"¿Les das tus fijas? Te cuesta {S.FIJAS_COSTO_VIDA} de vida máxima y casi todas tus planchas."],
            opciones=[("Sí, tomen", self._ayudar), ("Ahora no", None)], nombres=C.CLASE)

    def _ayudar(self):
        play, p = self.play, self.play.player
        self.estado = "ayudados"
        p.max_hp -= S.FIJAS_COSTO_VIDA
        p.perdida += S.FIJAS_COSTO_VIDA
        p.sacrificio_t = 1.2
        p.hp = min(p.hp, p.max_hp)
        play.float_text(p.x, p.y, 70, f"−{S.FIJAS_COSTO_VIDA} vida máx.", (255, 120, 120))
        p.ammo -= round(p.ammo * S.FIJAS_COSTO_PLANCHAS)
        for s in self.alumnos:
            s.speech = None
        self.alumnos[0].say("¡Ve Donde Willy!", "curado", 3.0)
        self.habla_t = 1.5
        play.toast(f"Les diste tus fijas: −{S.FIJAS_COSTO_VIDA} vida máx., casi sin planchas", 2.6,
                   (255, 200, 150), nivel="personal")
        play.toast(C.RYDEL_PISTA, 5.5, (255, 235, 150))
        play.audio.play("source")
        play.misiones._aviso_verdadero()

    def willy(self):
        """Willy promete el Hey Fit dorado (lo lanza en la batalla final) si vas de parte de Rydel."""
        if self.estado != "ayudados":
            return False
        self.estado = "regalo"
        play = self.play

        def regalo():
            play.mostrar_premio(play.sprites.heyfit_dorado, "¡HEY FIT DORADO!", "Willy te lo lleva cuando más lo necesites")
            play.audio.play("win")
            play.desbloquear("willy", "Willy")
            play.misiones._aviso_verdadero()
        play.hablar("Willy", ["willy"],
                    ["¿Te manda Rydel? ¡Ah, el de las fijas!", "Tengo un Hey Fit DORADO, invita la casa.",
                     "Pero no te lo doy ahorita: te lo llevo cuando de verdad lo necesites. Confía."],
                    al_cerrar=regalo)
        return True

    # ------------------------------------------------------------------
    def drawables(self, items, vis):
        for s in self.alumnos:
            if vis(s):
                items.append((s.x, s.y, lambda sf, c, s=s: self.play._draw_student(sf, c, s)))

    def draw_top(self, surf, cam):
        if not self.cerca(700):
            return
        cerca_nombres = self.cerca(260)
        for s in self.alumnos:
            pr = cam.project_sprite(s.x, s.y, s.height + 6)
            if not pr or not cam.on_screen(pr[0], pr[1], 0):
                continue
            if s.speech:
                ui.bubble(surf, self.play.fonts, s.speech[0], pr[0], pr[1] - 14, s.speech[1], 13)
            if cerca_nombres and s is self.alumnos[0]:       # solo Rydel, para no llamar la atención
                ui.text(surf, self.play.fonts, s.nombre, (pr[0], pr[1] - 2), 12, (255, 255, 255), True, "midbottom")
            if s is self.alumnos[0] and self.estado == "nervioso" and self.cerca(500) and not s.speech:
                t = self.play.time
                esc = escala_sobre(cam, s.x, s.y, s.height)
                ui.signo(surf, self.play.fonts, pr[0], pr[1] - (40 + 6 * abs(math.sin(t * 4))) * esc, t, "?",
                         (196, 150, 255), (50, 20, 80), escala=esc)
