import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from sqlalchemy import URL, bindparam, create_engine, text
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
    pool_recycle=280,
    connect_args={"connect_timeout": 10, "init_command": "SET time_zone = '+00:00'"},
)


class Db:
    """Prepared statements over the connection pool: values always go as bound parameters."""

    def todos(self, sql: str, params: dict | None = None) -> list[dict]:
        with engine.connect() as conexion:
            return [_fila(f) for f in conexion.execute(_consulta(sql, params), params or {}).mappings()]

    def uno(self, sql: str, params: dict | None = None) -> dict | None:
        filas = self.todos(sql, params)
        return filas[0] if filas else None

    def ejecutar(self, sql: str, params: dict | list[dict] | None = None) -> int:
        """Run a write (a list of dicts inserts many rows); returns the matched row count."""
        if params == []:
            return 0
        with engine.connect() as conexion:
            return conexion.execute(_consulta(sql, params), params or {}).rowcount


db = Db()


def get_db() -> Db:
    """Dependency injection for the database"""
    return db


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
