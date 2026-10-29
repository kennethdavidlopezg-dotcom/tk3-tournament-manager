from app.database import Db, es_duplicado
from app.schemas.participante import ParticipanteCreate, ParticipanteUpdate
from app.services.errores import Conflicto, Prohibido
from app.services.permisos import puede_editar_participante


class ParticipanteService:
    @staticmethod
    def crear_participante(db: Db, participante: ParticipanteCreate) -> dict:
        try:
            return db.uno(
                "INSERT INTO tk3tm_participantes (nick, logo, activo) VALUES (:nick, :logo, :activo) RETURNING *",
                {"nick": participante.nick, "logo": participante.logo, "activo": participante.activo},
            )
        except Exception as e:
            if es_duplicado(e):
                raise ValueError(f"El nick '{participante.nick}' ya existe")
            raise

    @staticmethod
    def obtener_participante(db: Db, participante_id: int) -> dict:
        return db.uno("SELECT * FROM tk3tm_participantes WHERE id = :id", {"id": participante_id})

    @staticmethod
    def comprobar_permiso(db: Db, participante_id: int, usuario_id: str) -> None:
        """Raise Prohibido if the user may not modify this participant (a missing one is left to the 404)."""
        participante = ParticipanteService.obtener_participante(db, participante_id)
        if participante and not puede_editar_participante(usuario_id, participante):
            raise Prohibido("Solo su dueño puede modificar este participante")

    @staticmethod
    def obtener_todos_participantes(db: Db, solo_activos: bool = False) -> list[dict]:
        if solo_activos:
            return db.todos("SELECT * FROM tk3tm_participantes WHERE activo = TRUE")
        return db.todos("SELECT * FROM tk3tm_participantes")

    @staticmethod
    def actualizar_participante(db: Db, participante_id: int, participante_update: ParticipanteUpdate) -> dict:
        # Verificar que participante existe
        if not ParticipanteService.obtener_participante(db, participante_id):
            return None

        update_data = participante_update.model_dump(exclude_unset=True)
        if update_data:
            # Column names come from the schema's fields, never from the request
            columnas = ", ".join(f"{columna} = :{columna}" for columna in update_data)
            try:
                db.ejecutar(
                    f"UPDATE tk3tm_participantes SET {columnas} WHERE id = :id", {**update_data, "id": participante_id}
                )
            except Exception as e:
                if es_duplicado(e):
                    raise ValueError("El nick ya existe o hay un conflicto de datos")
                raise
        return ParticipanteService.obtener_participante(db, participante_id)

    @staticmethod
    def activar_participante(db: Db, participante_id: int) -> dict:
        return _cambiar_activo(db, participante_id, True)

    @staticmethod
    def desactivar_participante(db: Db, participante_id: int) -> dict:
        return _cambiar_activo(db, participante_id, False)

    @staticmethod
    def eliminar_participante(db: Db, participante_id: int) -> bool:
        participante = ParticipanteService.obtener_participante(db, participante_id)
        if not participante:
            return False
        # The account's own player: its battles, lists and session all hang from it
        if participante["usuario_id"] is not None:
            raise Conflicto("No se puede eliminar el jugador de una cuenta. Desactívalo en su lugar.")
        if db.uno(
            "SELECT id FROM tk3tm_batalla_bandos WHERE participante_id = :id LIMIT 1", {"id": participante_id}
        ):
            raise Conflicto("No se puede eliminar: el jugador tiene batallas en la Mesa de Guerra.")
        # Deleting would break the tournament history of their fights
        if db.uno(
            "SELECT id FROM tk3tm_participante_torneo WHERE participante_id = :id LIMIT 1", {"id": participante_id}
        ):
            raise Conflicto("No se puede eliminar: el participante está inscrito en torneos. Desactívalo en su lugar.")

        db.ejecutar("DELETE FROM tk3tm_participantes WHERE id = :id", {"id": participante_id})
        return True


def _cambiar_activo(db: Db, participante_id: int, activo: bool) -> dict:
    if not ParticipanteService.obtener_participante(db, participante_id):
        return None
    db.ejecutar("UPDATE tk3tm_participantes SET activo = :activo WHERE id = :id", {"activo": activo, "id": participante_id})
    return ParticipanteService.obtener_participante(db, participante_id)
