from typing import Literal, Optional

from pydantic import BaseModel

Lado = Literal[1, 2]


class JugadaCreate(BaseModel):
    lado: Lado
    carta_id: int
    transformar: bool = False


class AbandonoCreate(BaseModel):
    lado: Lado


class CartaVista(BaseModel):
    id: int
    personaje_id: int
    nombre: str
    imagen: str
    raza: Optional[str]
    ki: float
    ki_texto: str
    nivel: int
    transformacion_nombre: Optional[str]
    transformacion_imagen: Optional[str]
    transformacion_ki_texto: Optional[str]
    usada: bool


class LadoVista(BaseModel):
    lado: Lado
    participante_id: int
    nick: str
    logo: Optional[str]
    puntos: int
    transformacion_usada: bool
    cartas_restantes: int
    ha_elegido: bool
    mazo: Optional[list[CartaVista]]


class ManoVista(BaseModel):
    numero: int
    carta1: CartaVista
    carta2: CartaVista
    transforma1: bool
    transforma2: bool
    ki1: float
    ki2: float
    ganador_lado: Optional[Lado]


class PartidaVista(BaseModel):
    id: int
    combate_id: int
    torneo_id: int
    estado: Literal["en_juego", "finalizada"]
    mano_actual: int
    ganador_lado: Optional[Lado]
    motivo_fin: Optional[Literal["manos", "desempate", "abandono"]]
    mis_lados: list[Lado]
    lados: list[LadoVista]
    manos: list[ManoVista]
