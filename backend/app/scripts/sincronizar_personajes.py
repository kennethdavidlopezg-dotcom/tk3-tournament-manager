"""Resync the Dragon Ball character catalog: python -m app.scripts.sincronizar_personajes"""

from app.database import get_db
from app.services.personaje_service import PersonajeService

if __name__ == "__main__":
    print(PersonajeService.sincronizar(get_db()))
