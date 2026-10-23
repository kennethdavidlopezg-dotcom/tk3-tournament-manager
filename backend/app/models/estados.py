import enum


class EstadoTorneo(str, enum.Enum):
    en_curso = "en_curso"
    finalizado = "finalizado"


class ModoJuego(str, enum.Enum):
    manual = "manual"
    cartas = "cartas"


class EstadoCombate(str, enum.Enum):
    pendiente = "pendiente"
    finalizado = "finalizado"
