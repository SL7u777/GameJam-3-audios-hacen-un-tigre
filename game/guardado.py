"""Progreso guardado en guardado.json: finales vistos, récord del modo SUSTI y opciones."""
import json
import os

RUTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "guardado.json")

# clave, nombre, cómo se consigue (pista mientras está bloqueado)
FINALES = [
    ("victoria", "¡Chais aprobó!", "Entrega las 3 fuentes al rector a tiempo."),
    ("secreto", "Aprobó toda la clase", "Alguien detrás de la Biblioteca necesita ayuda..."),
    ("verdadero", "El rumor muere", "Ayuda a los que te piden una mano y gana."),
    ("cierre", "La UNI cerró", "Deja que 3 monstruos lleguen al rector."),
    ("desmayo", "Chais se desmayó", "Quédate sin vida."),
    ("hora", "Se acabó el tiempo", "Deja que den las 3:00 pm."),
]
BUENOS = ("victoria", "secreto", "verdadero")


def clave_final(win, reason, stats):
    if not win:
        return reason
    return "secreto" if stats.get("clase") else "verdadero" if stats.get("verdadero") else "victoria"


class Guardado:
    def __init__(self, ruta=RUTA):
        self.ruta = ruta
        self.finales, self.record_susti, self.record_meta, self.volumen = set(), 0, 0, 1.0
        if ruta and os.path.exists(ruta):
            try:
                with open(ruta, encoding="utf-8") as fh:
                    d = json.load(fh)
                self.finales = set(d.get("finales", []))
                self.record_susti = int(d.get("record_susti", 0))
                self.record_meta = int(d.get("record_meta", 0))
                self.volumen = float(d.get("volumen", 1.0))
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

    def guardar(self):
        if not self.ruta:
            return
        d = {"finales": sorted(self.finales), "record_susti": self.record_susti, "record_meta": self.record_meta,
             "volumen": self.volumen}
        try:
            with open(self.ruta, "w", encoding="utf-8") as fh:
                json.dump(d, fh, indent=1)
        except OSError:
            pass
