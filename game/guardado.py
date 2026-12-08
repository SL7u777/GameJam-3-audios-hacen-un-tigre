"""Progreso guardado en guardado.json: finales vistos, récord del modo SUSTI, personajes y opciones."""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "guardado.json")

# clave, nombre, cómo se consigue (pista mientras está bloqueado)
FINALES = [
    ("victoria", "¡Chais aprobó!", "Entrega las 3 fuentes al rector a tiempo."),
    ("secreto", "Aprobó toda la clase", "Alguien detrás de la Biblioteca necesita ayuda..."),
    ("verdadero", "El rumor muere", "Ayuda a todos los que te piden una mano y gana."),
    ("cierre", "La UNI cerró", "Deja que 3 monstruos lleguen al rector."),
    ("tigre", "El Tigre ganó", "Pierde los 3 intentos contra el Tigre del Rectorado."),
    ("desmayo", "Chais se desmayó", "Quédate sin vida."),
    ("hora", "Se acabó el tiempo", "Deja que den las 3:00 pm."),
]
BUENOS = ("victoria", "secreto", "verdadero")
NOTAS = ("D", "C", "B", "A", "S", "S+")


def clave_final(win, reason, stats):
    if not win:
        return reason
    return "verdadero" if stats.get("verdadero") else "secreto" if stats.get("clase") else "victoria"


class Guardado:
    def __init__(self, ruta=RUTA):
        self.ruta = ruta
        self.finales, self.record_susti, self.record_meta, self.volumen = set(), 0, 0, 1.0
        self.destellos, self.ranking, self.iniciales = True, {"meta": [], "infinito": []}, "AAA"
        self.notas = {}                        # mejor calificación por modo SUSTI
        self.personajes = set()                # desbloqueados para el Modo SUSTI (además de Chais y Crackpi)
        if ruta and os.path.exists(ruta):
            try:
                with open(ruta, encoding="utf-8") as fh:
                    d = json.load(fh)
                self.finales = set(d.get("finales", []))
                self.record_susti = int(d.get("record_susti", 0))
                self.record_meta = int(d.get("record_meta", 0))
                self.volumen = float(d.get("volumen", 1.0))
                self.destellos = bool(d.get("destellos", True))
                self.iniciales = str(d.get("iniciales", "AAA"))[:3]
                self.personajes = set(d.get("personajes", []))
                self.notas = {k: v for k, v in d.get("notas", {}).items() if v in NOTAS}
                for k, lista in d.get("ranking", {}).items():
                    if k in self.ranking:
                        self.ranking[k] = [dict(r) for r in lista][:5]
            except (OSError, ValueError, TypeError):
                pass

    @property
    def susti(self):
        return any(f in self.finales for f in BUENOS)

    def registrar_final(self, clave):
        """Devuelve True si es un final nuevo."""
        nuevo = clave not in self.finales
        self.finales.add(clave)
        self.guardar()
        return nuevo

    def desbloquear(self, pj):
        """Devuelve True si el personaje recién se desbloquea."""
        if pj in self.personajes:
            return False
        self.personajes.add(pj)
        self.guardar()
        return True

    def puesto(self, modo, pts):
        """Lugar (0..4) que tendría ese puntaje en el ranking, o None si no entra."""
        lista = self.ranking[modo]
        pos = sum(1 for r in lista if r["pts"] >= pts)
        return pos if pts > 0 and pos < 5 else None

    def nota(self, modo, letra):
        """Guarda la calificación si supera la mejor del modo. True si es nueva mejor."""
        antes = self.notas.get(modo)
        if antes and NOTAS.index(antes) >= NOTAS.index(letra):
            return False
        self.notas[modo] = letra
        self.guardar()
        return True

    def anotar(self, modo, iniciales, pts, derrotados, tiempo):
        pos = self.puesto(modo, pts)
        if pos is None:
            return None
        self.ranking[modo].insert(pos, {"ini": iniciales, "pts": pts, "der": derrotados, "t": round(tiempo, 1)})
        del self.ranking[modo][5:]
        self.iniciales = iniciales
        self.guardar()
        return pos

    def guardar(self):
        if not self.ruta:
            return
        d = {"finales": sorted(self.finales), "record_susti": self.record_susti, "record_meta": self.record_meta,
             "volumen": self.volumen, "destellos": self.destellos, "iniciales": self.iniciales,
             "ranking": self.ranking, "personajes": sorted(self.personajes), "notas": self.notas}
        try:
            with open(self.ruta, "w", encoding="utf-8") as fh:
                json.dump(d, fh, indent=1)
        except OSError:
            pass
