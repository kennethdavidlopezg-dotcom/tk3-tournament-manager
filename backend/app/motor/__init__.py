"""Mesa de Guerra rules engine: independent of FastAPI, Angular and the database."""

from app.motor.perfiles import perfil_desde_catalogo
from app.motor.reglas import AccionInvalida, acciones_disponibles, aplicar, crear_batalla, desempate, finalizar_por_desconexion, repetir

__all__ = [
    "AccionInvalida",
    "acciones_disponibles",
    "aplicar",
    "crear_batalla",
    "desempate",
    "finalizar_por_desconexion",
    "perfil_desde_catalogo",
    "repetir",
]
