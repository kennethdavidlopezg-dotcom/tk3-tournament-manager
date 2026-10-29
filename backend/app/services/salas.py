"""Live rooms: who is connected to each battle, and a push when a battle or tournament changes.

The database stays the source of truth: sockets only carry "version N is out" and presence, and
clients then read the state over HTTP. Rooms live in this process's memory (one API process).
"""

import asyncio
import time
from collections import defaultdict

from fastapi import WebSocket


class Salas:
    def __init__(self) -> None:
        self._conexiones: dict[int, dict[WebSocket, tuple[int, ...]]] = defaultdict(dict)
        # (battle, side) -> since when nobody plays that side from a socket
        self._ausente_desde: dict[tuple[int, int], float] = {}
        self._bucle: asyncio.AbstractEventLoop | None = None

    async def entrar(self, batalla_id: int, ws: WebSocket, bandos: tuple[int, ...]) -> None:
        self._bucle = asyncio.get_running_loop()
        ahora = time.monotonic()
        # A side never seen since this process started counts as absent from now, not from forever
        for bando in (1, 2):
            self._ausente_desde.setdefault((batalla_id, bando), ahora)
        self._conexiones[batalla_id][ws] = bandos
        await self._presencia(batalla_id)

    async def salir(self, batalla_id: int, ws: WebSocket) -> None:
        bandos = self._conexiones[batalla_id].pop(ws, ())
        ahora = time.monotonic()
        for bando in set(bandos) - self.presentes(batalla_id):
            self._ausente_desde[(batalla_id, bando)] = ahora
        if not self._conexiones[batalla_id]:
            del self._conexiones[batalla_id]
        await self._presencia(batalla_id)

    def presentes(self, batalla_id: int) -> set[int]:
        return {b for bandos in self._conexiones.get(batalla_id, {}).values() for b in bandos}

    def segundos_ausente(self, batalla_id: int, bando: int) -> float:
        """0 while connected. Unknown sides (no one ever opened the room) count from now."""
        if bando in self.presentes(batalla_id):
            return 0.0
        desde = self._ausente_desde.setdefault((batalla_id, bando), time.monotonic())
        return time.monotonic() - desde

    def avisar(self, batalla_id: int, version: int) -> None:
        """Called from request threads after a change is stored; never blocks them."""
        if self._bucle is not None and batalla_id in self._conexiones:
            asyncio.run_coroutine_threadsafe(self._enviar(batalla_id, {"tipo": "version", "version": version}), self._bucle)

    def avisar_cambio(self, sala_id: int) -> None:
        """Tournaments have no version: clients just read them again."""
        if self._bucle is not None and sala_id in self._conexiones:
            asyncio.run_coroutine_threadsafe(self._enviar(sala_id, {"tipo": "cambio"}), self._bucle)

    async def _presencia(self, batalla_id: int) -> None:
        await self._enviar(batalla_id, {"tipo": "presencia", "presentes": sorted(self.presentes(batalla_id))})

    async def _enviar(self, batalla_id: int, mensaje: dict) -> None:
        for ws in list(self._conexiones.get(batalla_id, {})):
            try:
                await ws.send_json(mensaje)
            except Exception:
                # A dead socket is removed when its receive loop ends
                pass


salas = Salas()
# Tournament pages: registrations, the draw and results reach every open page at once
salas_torneos = Salas()


def avisar_torneo(detalle: dict) -> dict:
    """Push a tournament change to its room and hand the detail back to the endpoint."""
    salas_torneos.avisar_cambio(detalle["id"])
    return detalle
