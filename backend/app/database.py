import os
from collections.abc import Callable, Iterator
from contextlib import ExitStack
from datetime import datetime, timezone

from dotenv import load_dotenv
from sqlalchemy import URL, Connection, bindparam, create_engine, text
from sqlalchemy.exc import IntegrityError

load_dotenv()

_REQUERIDAS = ("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME")
if any(not os.getenv(v) for v in _REQUERIDAS):
    raise ValueError(f"{', '.join(_REQUERIDAS)} must be set in environment variables")

# Every statement commits on its own, so concurrent requests (online players, polling) see each
# other's writes at once; the conditional updates in the services rely on that
engine = create_engine(
    URL.create(
        "mysql+pymysql",
        username=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "3306")),
        database=os.getenv("DB_NAME"),
        query={"charset": "utf8mb4"},
    ),
    isolation_level="AUTOCOMMIT",
    pool_pre_ping=True,
    # AUTOCOMMIT leaves nothing to roll back, so skip that round trip on every check-in
    pool_reset_on_return=None,
    pool_recycle=280,
    connect_args={"connect_timeout": 10, "init_command": "SET time_zone = '+00:00'"},
)


class Db:
    """Prepared statements over the connection pool: values always go as bound parameters.

    Bound to a connection, every statement reuses it (one pool checkout per request, which
    matters with a remote database); unbound, each statement checks one out. `abrir` checks the
    connection out on the first statement, so requests served from memory never touch the pool.
    """

    def __init__(self, conexion: Connection | None = None, abrir: Callable[[], Connection] | None = None):
        self._conexion = conexion
        self._abrir = abrir

    def todos(self, sql: str, params: dict | None = None) -> list[dict]:
        return [_fila(f) for f in self._ejecutar(sql, params, lambda r: list(r.mappings()))]

    def uno(self, sql: str, params: dict | None = None) -> dict | None:
        filas = self.todos(sql, params)
        return filas[0] if filas else None

    def ejecutar(self, sql: str, params: dict | list[dict] | None = None) -> int:
        """Run a write (a list of dicts inserts many rows); returns the matched row count."""
        if params == []:
            return 0
        return self._ejecutar(sql, params, lambda r: r.rowcount)

    def _ejecutar(self, sql, params, leer):
        if self._conexion is None and self._abrir is not None:
            self._conexion = self._abrir()
        if self._conexion is not None:
            return leer(self._conexion.execute(_consulta(sql, params), params or {}))
        with engine.connect() as conexion:
            return leer(conexion.execute(_consulta(sql, params), params or {}))


db = Db()


def get_db() -> Iterator[Db]:
    """Dependency injection for the database: one connection for the whole request, taken when first used"""
    with ExitStack() as pila:
        yield Db(abrir=lambda: pila.enter_context(engine.connect()))


def es_duplicado(error: Exception) -> bool:
    """True for a unique key violation (MariaDB error 1062)."""
    return isinstance(error, IntegrityError) and error.orig.args[0] == 1062


def _consulta(sql: str, params: dict | list[dict] | None):
    consulta = text(sql)
    if isinstance(params, dict):
        # Lists expand to one placeholder per value, for "IN :ids"
        listas = [k for k, v in params.items() if isinstance(v, list)]
        consulta = consulta.bindparams(*(bindparam(k, expanding=True) for k in listas))
    return consulta


def _fila(fila) -> dict:
    # TIMESTAMP columns come back naive in the session time zone (UTC)
    return {
        k: v.replace(tzinfo=timezone.utc) if isinstance(v, datetime) else v for k, v in fila.items()
    }
