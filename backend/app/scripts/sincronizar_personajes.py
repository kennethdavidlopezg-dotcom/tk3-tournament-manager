"""Rebuild the character catalog from the API and load it: python -m app.scripts.sincronizar_personajes"""

from app.database import get_db
from app.services.personaje_service import PersonajeService, exportar_catalogo

if __name__ == "__main__":
    exportar_catalogo()
    print(PersonajeService.sincronizar(get_db()))
