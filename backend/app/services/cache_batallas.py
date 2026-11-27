"""Battles being played, kept in memory, so reading one or picking a unit costs no database round trip.

The API runs as a single process (the WebSocket rooms already rely on it), so this copy is the
authority between requests. Every change is still stored in the database before it is answered;
if the stored battle moved on behind our back (the organizer interrupted it), the copy is dropped.
"""

import threading
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field

# Enough for every battle of a busy evening; the least recently used ones are reloaded when needed
MAXIMO = 200


@dataclass
class BatallaEnJuego:
    fila: dict
    """Columns of tk3tm_batallas the service uses: id, combate_id, version, estado."""
    estado: dict
    bandos: list[dict]
    eventos: list[dict]
    """Latest events, oldest first."""
    acciones_vistas: set[str]
    """Client keys of the latest actions, to answer a retried request without applying it twice."""
    cerrojo: threading.Lock = field(default_factory=threading.Lock)


_batallas: OrderedDict[int, BatallaEnJuego] = OrderedDict()
_cerrojo = threading.Lock()


def obtener(batalla_id: int, cargar: Callable[[], BatallaEnJuego]) -> BatallaEnJuego:
    with _cerrojo:
        batalla = _batallas.get(batalla_id)
        if batalla is not None:
            _batallas.move_to_end(batalla_id)
            return batalla
    nueva = cargar()
    with _cerrojo:
        batalla = _batallas.setdefault(batalla_id, nueva)
        while len(_batallas) > MAXIMO:
            _batallas.popitem(last=False)
        return batalla


def olvidar(batalla_id: int) -> None:
    with _cerrojo:
        _batallas.pop(batalla_id, None)
