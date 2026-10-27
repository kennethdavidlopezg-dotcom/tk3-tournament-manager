"""Import the Warhammer 40K units from the OpenHammer clone: python -m app.scripts.importar_unidades"""

from app.database import get_db
from app.services.unidad_service import UnidadService

if __name__ == "__main__":
    print(UnidadService.importar(get_db()))
