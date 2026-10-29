"""Army lists. Points and validity are computed on every read, so catalog changes show up at once."""

import json

from app.database import Db, es_duplicado
from app.schemas.lista import EntradaInput, ListaInput
from app.services.errores import Conflicto, NoEncontrado, Prohibido


# Read-only starter armies every player owns, one per battle size (at most 25 units: the deployment zone holds 26)
FACCION_PREDEFINIDA = "Space Marines"
PREDEFINIDAS = (
    {
        "nivel": 1,
        "nombre": "Nivel 1 · Fuerza de incursión",
        "limite_puntos": 1000,
        "unidades": {
            "Captain": 1, "Lieutenant": 1, "Intercessor Squad": 2, "Assault Intercessor Squad": 2,
            "Eradicator Squad": 1, "Redemptor Dreadnought": 1, "Bladeguard Veteran Squad": 1,
            "Infernus Squad": 1, "Outrider Squad": 1,
        },
    },
    {
        "nivel": 2,
        "nombre": "Nivel 2 · Fuerza de choque",
        "limite_puntos": 2000,
        "unidades": {
            "Captain": 1, "Lieutenant": 1, "Librarian": 1, "Chaplain": 1, "Intercessor Squad": 3,
            "Assault Intercessor Squad": 2, "Bladeguard Veteran Squad": 2, "Eradicator Squad": 2,
            "Infernus Squad": 1, "Outrider Squad": 1, "Redemptor Dreadnought": 1, "Ballistus Dreadnought": 1,
            "Gladiator Lancer": 1, "Terminator Squad": 1, "Aggressor Squad": 1,
        },
    },
    {
        "nivel": 3,
        "nombre": "Nivel 3 · Asalto total",
        "limite_puntos": 3000,
        "unidades": {
            "Captain": 1, "Lieutenant": 1, "Librarian": 1, "Chaplain": 1, "Intercessor Squad": 3,
            "Assault Intercessor Squad": 2, "Terminator Squad": 2, "Bladeguard Veteran Squad": 2,
            "Eradicator Squad": 2, "Infernus Squad": 1, "Aggressor Squad": 1, "Redemptor Dreadnought": 2,
            "Ballistus Dreadnought": 1, "Gladiator Lancer": 2, "Repulsor": 2, "Land Raider": 1,
        },
    },
)


class ListaService:
    @staticmethod
    def listar(db: Db, usuario_id: str) -> list[dict]:
        _asegurar_predefinidas(db, usuario_id)
        listas = db.todos(
            "SELECT * FROM tk3tm_listas WHERE usuario_id = :usuario_id "
            "ORDER BY nivel IS NULL, nivel, fecha_actualizacion DESC",
            {"usuario_id": usuario_id},
        )
        return _con_unidades(db, listas)

    @staticmethod
    def predefinida(db: Db, usuario_id: str, limite_puntos: int) -> int | None:
        """The player's largest starter army that fits the limit, so they can play straight away."""
        _asegurar_predefinidas(db, usuario_id)
        fila = db.uno(
            "SELECT id FROM tk3tm_listas WHERE usuario_id = :usuario_id AND nivel IS NOT NULL "
            "AND limite_puntos <= :limite ORDER BY nivel DESC LIMIT 1",
            {"usuario_id": usuario_id, "limite": limite_puntos},
        )
        return fila["id"] if fila else None

    @staticmethod
    def obtener(db: Db, lista_id: int, usuario_id: str) -> dict:
        return _con_unidades(db, [_propia(db, lista_id, usuario_id)])[0]

    @staticmethod
    def evaluadas(db: Db, ids: list[int]) -> dict[int, dict]:
        """Lists by id, whoever owns them (a tournament shows its players' lists)."""
        if not ids:
            return {}
        listas = db.todos("SELECT * FROM tk3tm_listas WHERE id IN :ids", {"ids": ids})
        return {l["id"]: l for l in _con_unidades(db, listas)}

    @staticmethod
    def crear(db: Db, datos: ListaInput, usuario_id: str) -> dict:
        _exigir_catalogo(db, datos)
        lista = db.uno(
            "INSERT INTO tk3tm_listas (usuario_id, nombre, faccion, edicion, limite_puntos) "
            "VALUES (:usuario_id, :nombre, :faccion, :edicion, :limite_puntos) RETURNING id",
            {"usuario_id": usuario_id, **datos.model_dump(exclude={"unidades"})},
        )
        _guardar_unidades(db, lista["id"], datos.unidades)
        return ListaService.obtener(db, lista["id"], usuario_id)

    @staticmethod
    def actualizar(db: Db, lista_id: int, datos: ListaInput, usuario_id: str) -> dict:
        _modificable(_propia(db, lista_id, usuario_id))
        # The list a player registered with is what the tournament plays
        if db.uno(
            "SELECT pt.id FROM tk3tm_participante_torneo pt JOIN tk3tm_torneos t ON t.id = pt.torneo_id "
            "WHERE pt.lista_id = :id AND t.estado <> 'finalizado' LIMIT 1",
            {"id": lista_id},
        ):
            raise Conflicto("La lista está inscrita en un torneo sin terminar y no se puede cambiar")
        _exigir_catalogo(db, datos)
        db.ejecutar(
            "UPDATE tk3tm_listas SET nombre = :nombre, faccion = :faccion, edicion = :edicion, "
            "limite_puntos = :limite_puntos WHERE id = :id",
            {"id": lista_id, **datos.model_dump(exclude={"unidades"})},
        )
        db.ejecutar("DELETE FROM tk3tm_lista_unidades WHERE lista_id = :id", {"id": lista_id})
        _guardar_unidades(db, lista_id, datos.unidades)
        return ListaService.obtener(db, lista_id, usuario_id)

    @staticmethod
    def borrar(db: Db, lista_id: int, usuario_id: str) -> None:
        _modificable(_propia(db, lista_id, usuario_id))
        if db.uno("SELECT id FROM tk3tm_participante_torneo WHERE lista_id = :id LIMIT 1", {"id": lista_id}):
            raise Conflicto("La lista está inscrita en un torneo y no se puede borrar")
        db.ejecutar("DELETE FROM tk3tm_listas WHERE id = :id", {"id": lista_id})


def evaluar(lista: dict, entradas: list[dict]) -> dict:
    """The list with its entries priced, its total points and the rules it breaks.

    Each entry carries its unit's `nombre`, `faccion`, `edicion`, `vigente` and parsed `tamanos`.
    """
    errores, unidades, total = [], [], 0
    for e in entradas:
        tramo = e["tamanos"][e["tamano"]] if e["tamano"] < len(e["tamanos"]) else None
        puntos = tramo["puntos"] * e["cantidad"] if tramo else 0
        if tramo is None:
            errores.append(f"{e['nombre']}: el tamaño elegido ya no existe")
        if e["faccion"] != lista["faccion"]:
            errores.append(f"{e['nombre']} no es de la facción {lista['faccion']}")
        if e["edicion"] != lista["edicion"]:
            errores.append(f"{e['nombre']} no es de la edición {lista['edicion']}")
        if not e["vigente"]:
            errores.append(f"{e['nombre']} ya no está en el catálogo")
        total += puntos
        unidades.append(
            {
                "unidad_id": e["unidad_id"],
                "nombre": e["nombre"],
                "tamano": e["tamano"],
                "miniaturas": tramo["miniaturas"] if tramo else None,
                "heridas": e.get("heridas", 1),
                "cantidad": e["cantidad"],
                "puntos": puntos,
            }
        )
    if not entradas:
        errores.append("La lista no tiene unidades")
    if total > lista["limite_puntos"]:
        errores.append(f"La lista suma {total} puntos y el límite es {lista['limite_puntos']}")
    return {**lista, "puntos": total, "es_valida": not errores, "errores": errores, "unidades": unidades}


def _con_unidades(db: Db, listas: list[dict]) -> list[dict]:
    if not listas:
        return []
    filas = db.todos(
        "SELECT lu.lista_id, lu.unidad_id, lu.tamano, lu.cantidad, u.nombre, u.faccion, u.edicion, u.vigente, u.tamanos, "
        "u.atributos "
        "FROM tk3tm_lista_unidades lu JOIN tk3tm_unidades u ON u.id = lu.unidad_id "
        "WHERE lu.lista_id IN :ids ORDER BY lu.id",
        {"ids": [l["id"] for l in listas]},
    )
    por_lista: dict[int, list[dict]] = {l["id"]: [] for l in listas}
    for f in filas:
        por_lista[f["lista_id"]].append({**f, "tamanos": json.loads(f["tamanos"]), "heridas": _heridas(f["atributos"])})
    return [evaluar(l, por_lista[l["id"]]) for l in listas]


def _heridas(atributos: str) -> int:
    """Wounds per model, for the army's holograms (vehicles and monsters have many)."""
    try:
        return int(json.loads(atributos).get("W", 1))
    except (TypeError, ValueError):
        return 1


def _propia(db: Db, lista_id: int, usuario_id: str) -> dict:
    lista = db.uno("SELECT * FROM tk3tm_listas WHERE id = :id", {"id": lista_id})
    if lista is None:
        raise NoEncontrado("Lista no encontrada")
    if lista["usuario_id"] != usuario_id:
        raise Prohibido("Esta lista es de otro jugador")
    return lista


def _modificable(lista: dict) -> None:
    if lista["nivel"] is not None:
        raise Conflicto("Los ejércitos predefinidos no se pueden cambiar ni disolver")


def _asegurar_predefinidas(db: Db, usuario_id: str) -> None:
    """Create the starter armies the player is missing (new accounts, or ones from before they existed)."""
    tiene = {
        f["nivel"]
        for f in db.todos(
            "SELECT nivel FROM tk3tm_listas WHERE usuario_id = :usuario_id AND nivel IS NOT NULL",
            {"usuario_id": usuario_id},
        )
    }
    faltan = [p for p in PREDEFINIDAS if p["nivel"] not in tiene]
    if not faltan:
        return
    nombres = sorted({n for p in faltan for n in p["unidades"]})
    ids = {
        u["nombre"]: u["id"]
        for u in db.todos(
            "SELECT id, nombre FROM tk3tm_unidades WHERE edicion = '10e' AND faccion = :faccion "
            "AND vigente AND nombre IN :nombres",
            {"faccion": FACCION_PREDEFINIDA, "nombres": nombres},
        )
    }
    for p in faltan:
        try:
            lista = db.uno(
                "INSERT INTO tk3tm_listas (usuario_id, nombre, faccion, edicion, limite_puntos, nivel) "
                "VALUES (:usuario_id, :nombre, :faccion, '10e', :limite_puntos, :nivel) RETURNING id",
                {"usuario_id": usuario_id, "faccion": FACCION_PREDEFINIDA, **{k: p[k] for k in ("nombre", "limite_puntos", "nivel")}},
            )
        except Exception as e:
            if es_duplicado(e):  # A parallel request created it first
                continue
            raise
        entradas = [EntradaInput(unidad_id=ids[n], cantidad=c) for n, c in p["unidades"].items() if n in ids]
        if entradas:
            _guardar_unidades(db, lista["id"], entradas)


def _exigir_catalogo(db: Db, datos: ListaInput) -> None:
    """Faction and units must exist; breaking the army rules is fine (a draft), unknown ids are not."""
    if not db.uno(
        "SELECT id FROM tk3tm_unidades WHERE edicion = :edicion AND faccion = :faccion LIMIT 1",
        {"edicion": datos.edicion, "faccion": datos.faccion},
    ):
        raise ValueError(f"La facción {datos.faccion} no existe en la edición {datos.edicion}")
    ids = {u.unidad_id for u in datos.unidades}
    if ids:
        existentes = {u["id"] for u in db.todos("SELECT id FROM tk3tm_unidades WHERE id IN :ids", {"ids": list(ids)})}
        if ids - existentes:
            raise ValueError(f"Unidades no encontradas: {', '.join(sorted(ids - existentes))}")


def _guardar_unidades(db: Db, lista_id: int, entradas: list[EntradaInput]) -> None:
    db.ejecutar(
        "INSERT INTO tk3tm_lista_unidades (lista_id, unidad_id, tamano, cantidad) "
        "VALUES (:lista_id, :unidad_id, :tamano, :cantidad)",
        [{"lista_id": lista_id, **e.model_dump()} for e in entradas],
    )
