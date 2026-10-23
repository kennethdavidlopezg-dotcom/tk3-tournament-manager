"""Pure rules for who may act on participants and on each side of a fight."""


def lados_controlados(
    usuario_id: str, p1_usuario: str | None, p2_usuario: str | None, creador_id: str | None
) -> set[int]:
    """Sides (1, 2) the user plays: a linked side belongs to its user, a local side to the tournament creator."""
    lados = set()
    for lado, dueno in ((1, p1_usuario), (2, p2_usuario)):
        controlador = dueno if dueno is not None else creador_id
        if controlador is not None and controlador == usuario_id:
            lados.add(lado)
    return lados


def puede_editar_participante(usuario_id: str, participante: dict) -> bool:
    """A linked participant is edited only by its user; a local one by any logged-in user."""
    return participante.get("usuario_id") in (None, usuario_id)
