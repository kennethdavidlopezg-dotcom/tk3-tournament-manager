from supabase import Client

from app.schemas.participante import ParticipanteCreate, ParticipanteUpdate
from app.services.errores import Conflicto, Prohibido
from app.services.permisos import puede_editar_participante


class ParticipanteService:
    @staticmethod
    def crear_participante(supabase: Client, participante: ParticipanteCreate) -> dict:
        try:
            data = supabase.table("participantes").insert({
                "nick": participante.nick,
                "logo": participante.logo,
                "activo": participante.activo
            }).execute()
            return data.data[0] if data.data else None
        except Exception as e:
            if "duplicate key" in str(e).lower() or "unique" in str(e).lower():
                raise ValueError(f"El nick '{participante.nick}' ya existe")
            raise ValueError(f"Error al crear participante: {str(e)}")

    @staticmethod
    def obtener_participante(supabase: Client, participante_id: int) -> dict:
        data = supabase.table("participantes").select("*").eq("id", participante_id).execute()
        return data.data[0] if data.data else None

    @staticmethod
    def comprobar_permiso(supabase: Client, participante_id: int, usuario_id: str) -> None:
        """Raise Prohibido if the user may not modify this participant (a missing one is left to the 404)."""
        participante = ParticipanteService.obtener_participante(supabase, participante_id)
        if participante and not puede_editar_participante(usuario_id, participante):
            raise Prohibido("Solo su dueño puede modificar este participante")

    @staticmethod
    def obtener_todos_participantes(supabase: Client, solo_activos: bool = False) -> list[dict]:
        query = supabase.table("participantes").select("*")
        if solo_activos:
            query = query.eq("activo", True)
        data = query.execute()
        return data.data if data.data else []

    @staticmethod
    def actualizar_participante(supabase: Client, participante_id: int, participante_update: ParticipanteUpdate) -> dict:
        # Verificar que participante existe
        if not ParticipanteService.obtener_participante(supabase, participante_id):
            return None

        update_data = participante_update.model_dump(exclude_unset=True)

        try:
            data = supabase.table("participantes").update(update_data).eq("id", participante_id).execute()
            return data.data[0] if data.data else None
        except Exception as e:
            if "unique" in str(e).lower():
                raise ValueError("El nick ya existe o hay un conflicto de datos")
            raise ValueError(f"Error al actualizar: {str(e)}")

    @staticmethod
    def activar_participante(supabase: Client, participante_id: int) -> dict:
        if not ParticipanteService.obtener_participante(supabase, participante_id):
            return None

        data = supabase.table("participantes").update({"activo": True}).eq("id", participante_id).execute()
        return data.data[0] if data.data else None

    @staticmethod
    def desactivar_participante(supabase: Client, participante_id: int) -> dict:
        if not ParticipanteService.obtener_participante(supabase, participante_id):
            return None

        data = supabase.table("participantes").update({"activo": False}).eq("id", participante_id).execute()
        return data.data[0] if data.data else None

    @staticmethod
    def eliminar_participante(supabase: Client, participante_id: int) -> bool:
        if not ParticipanteService.obtener_participante(supabase, participante_id):
            return False
        # Deleting would null out their fights (ON DELETE SET NULL) and break tournament history
        if supabase.table("participante_torneo").select("id").eq("participante_id", participante_id).limit(1).execute().data:
            raise Conflicto("No se puede eliminar: el participante está inscrito en torneos. Desactívalo en su lugar.")

        supabase.table("participantes").delete().eq("id", participante_id).execute()
        return True
