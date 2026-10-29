"""Prepare an online test between two accounts: python -m app.scripts.prueba_online

Reuses (or creates) two zz test accounts, each with a list, and opens a new two-player tournament
with the bracket drawn and its battle created. Prints the battle id on stdout (used by
probar-online.bat); everything else goes to stderr.
"""

import sys
from datetime import datetime

from app.database import get_db
from app.schemas.auth import Usuario
from app.schemas.lista import EntradaInput, ListaInput
from app.schemas.torneo import TorneoCreate
from app.services.auth_service import AuthService
from app.services.batalla_service import BatallaService
from app.services.lista_service import ListaService
from app.services.torneo_service import TorneoService

CUENTAS = (("zzprueba1@test.com", "zzprueba1"), ("zzprueba2@test.com", "zzprueba2"))
PASSWORD = "prueba-online"
LISTA = "zz Prueba online"
# Space Marines: a character, two squads and a vehicle, so every kind of hologram shows up
UNIDADES = [
    EntradaInput(unidad_id="10e-6c10-5b51-5bc0-8d2c"),
    EntradaInput(unidad_id="10e-8da0-4570-c3c-819f", cantidad=2),
    EntradaInput(unidad_id="10e-e8e-fc5c-c689-99ca"),
]


def cuenta(db, email: str, nick: str) -> Usuario:
    fila = db.uno(
        "SELECT u.id, u.email, p.id AS participante_id, p.nick FROM tk3tm_usuarios u "
        "LEFT JOIN tk3tm_participantes p ON p.usuario_id = u.id WHERE u.email = :email",
        {"email": email},
    )
    return Usuario(**fila) if fila else AuthService.registrar(db, email, PASSWORD, nick).usuario


def lista(db, usuario: Usuario) -> int:
    fila = db.uno(
        "SELECT id FROM tk3tm_listas WHERE usuario_id = :u AND nombre = :n", {"u": usuario.id, "n": LISTA}
    )
    if fila:
        return fila["id"]
    datos = ListaInput(nombre=LISTA, faccion="Space Marines", unidades=UNIDADES)
    return ListaService.crear(db, datos, usuario.id)["id"]


def main() -> None:
    db = get_db()
    jugadores = [cuenta(db, email, nick) for email, nick in CUENTAS]
    listas = [lista(db, j) for j in jugadores]
    organizador = jugadores[0]
    # One test tournament at a time: the previous run's goes, with its battle
    db.ejecutar(
        "DELETE FROM tk3tm_torneos WHERE creador_id = :u AND nombre LIKE 'zz Prueba online%'", {"u": organizador.id}
    )
    nombre = f"zz Prueba online {datetime.now():%d/%m %H:%M:%S}"
    torneo = TorneoService.crear_torneo(db, TorneoCreate(nombre=nombre, max_jugadores=2), organizador.id)
    for jugador, lista_id in zip(jugadores, listas):
        TorneoService.inscribirse(db, torneo["id"], jugador, lista_id)
    detalle = TorneoService.generar_cuadro(db, torneo["id"], organizador)
    combate = next(c for c in detalle["combates"] if c["participante2_id"])
    batalla = BatallaService.de_combate(db, combate["id"], organizador)
    print(f"Torneo '{nombre}' (id {torneo['id']}), batalla {batalla['id']}", file=sys.stderr)
    print(batalla["id"])


if __name__ == "__main__":
    main()
