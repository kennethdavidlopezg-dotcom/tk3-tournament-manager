import enum


class EstadoTorneo(str, enum.Enum):
    inscripcion = "inscripcion"
    en_curso = "en_curso"
    finalizado = "finalizado"


class Formato(str, enum.Enum):
    eliminacion = "eliminacion"


class ModoJuego(str, enum.Enum):
    manual = "manual"
    cartas = "cartas"


class EstadoCombate(str, enum.Enum):
    pendiente = "pendiente"
    # A player gave the result and the rival (or the organizer) has to confirm it
    reportado = "reportado"
    # Confirmed: only then does the bracket advance
    finalizado = "finalizado"
