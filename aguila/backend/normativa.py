"""Consulta de solo lectura del catálogo normativo (OGUC, RIC, RIDAA, DS 50) en Postgres.

El esquema vive en ``supabase/migrations/20261219015400_normativa_oguc_borrador.sql``;
las migraciones ``*_normativa_*.sql`` posteriores agregan RIC, RIDAA y DS 50.

Reglas de uso:
- Por defecto solo se leen reglas validadas (vista ``normativa.reglas_operativas``).
- El modo ``demo`` es un examen normativo de referencia: lee los borradores y
  marca toda la respuesta como ficticia. No es dictamen ni sirve para
  inspecciones reales hasta que un profesional valide las reglas.
- Este módulo nunca escribe: no hay INSERT/UPDATE/DELETE y la sesión se abre
  en solo lectura. El cambio a ``validada`` se hace fuera de la app, por un
  usuario autorizado que registra ``revisado_por`` y ``revisado_en``.
- Todas las consultas son parametrizadas.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable, Literal

from fastapi import APIRouter, HTTPException, Query

from aguila.domain.normativa_catalog import AVISO_EXAMEN_NORMATIVO, ETIQUETA_EXAMEN_NORMATIVO

Modo = Literal["operativa", "demo"]

COLUMNAS = (
    "id",
    "revision",
    "fuente_id",
    "articulo",
    "categoria",
    "objeto",
    "metodo",
    "aplica_si",
    "requisito",
    "evidencia_requerida",
)

SQL_REGLAS_OPERATIVAS = (
    "SELECT " + ", ".join(COLUMNAS) + " FROM normativa.reglas_operativas"
    " WHERE objeto = ANY(%s) ORDER BY id, revision"
)

SQL_REGLAS_BORRADOR_DEMO = (
    "SELECT " + ", ".join(COLUMNAS) + " FROM normativa.reglas"
    " WHERE estado = 'borrador' AND objeto = ANY(%s) ORDER BY id, revision"
)

# El modo demo es un examen normativo de referencia: borradores de OGUC, RIC,
# RIDAA y DS 50. El texto vive en el dominio para que el copiloto use el mismo.
AVISO_DEMO = AVISO_EXAMEN_NORMATIVO

_OBJETO_VALIDO = re.compile(r"^[a-z0-9_]{1,64}$")
MAX_OBJETOS = 20


@dataclass(frozen=True)
class NormativaSettings:
    """Conexión al catálogo. Sin ``dsn`` el endpoint responde 503."""

    dsn: str | None = None
    modo: Modo = "operativa"
    connect: Callable[[str], Any] | None = field(default=None, compare=False)

    @classmethod
    def from_env(cls) -> "NormativaSettings":
        modo = os.getenv("AGUILA_NORMATIVA_MODO", "operativa").strip().lower()
        if modo not in ("operativa", "demo"):
            modo = "operativa"
        return cls(dsn=os.getenv("AGUILA_NORMATIVA_DSN") or None, modo=modo)  # type: ignore[arg-type]


def _connect_read_only(dsn: str) -> Any:
    import psycopg  # import diferido: solo se necesita con Postgres configurado

    conn = psycopg.connect(dsn, connect_timeout=5)
    conn.read_only = True
    return conn


def validar_objetos(objetos: Iterable[str]) -> list[str]:
    limpios = sorted({o.strip() for o in objetos if o and o.strip()})
    if not limpios:
        raise ValueError("Indica al menos un objeto (p. ej. bano_accesible).")
    if len(limpios) > MAX_OBJETOS:
        raise ValueError(f"Máximo {MAX_OBJETOS} objetos por consulta.")
    invalidos = [o for o in limpios if not _OBJETO_VALIDO.match(o)]
    if invalidos:
        raise ValueError(f"Objetos inválidos: {invalidos}")
    return limpios


def consultar_reglas(conn: Any, objetos: Iterable[str], modo: Modo = "operativa") -> dict[str, Any]:
    """Lee reglas por objeto. ``modo='demo'`` devuelve borradores marcados como ficticios."""
    lista = validar_objetos(objetos)
    sql = SQL_REGLAS_BORRADOR_DEMO if modo == "demo" else SQL_REGLAS_OPERATIVAS
    with conn.cursor() as cur:
        cur.execute(sql, (lista,))
        filas = cur.fetchall()
    reglas = [dict(zip(COLUMNAS, fila)) for fila in filas]
    demo = modo == "demo"
    for regla in reglas:
        regla["estado"] = "borrador" if demo else "validada"
    return {
        "modo": modo,
        "ficticia": demo,
        "etiqueta": ETIQUETA_EXAMEN_NORMATIVO if demo else None,
        "aviso": AVISO_DEMO if demo else None,
        "objetos": lista,
        "reglas": reglas,
    }


def build_normativa_router(settings: NormativaSettings | None = None) -> APIRouter:
    """Router de solo lectura. No expone ninguna escritura al agente ni al cliente."""
    cfg = settings or NormativaSettings.from_env()
    connect = cfg.connect or _connect_read_only
    router = APIRouter(prefix="/api/v1/normativa", tags=["normativa"])

    @router.get("/reglas")
    def get_reglas(objeto: list[str] = Query(default=[])) -> dict[str, Any]:
        if not cfg.dsn:
            raise HTTPException(
                status_code=503,
                detail="Catálogo normativo no configurado (AGUILA_NORMATIVA_DSN).",
            )
        try:
            objetos = validar_objetos(objeto)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        conn = connect(cfg.dsn)
        try:
            return consultar_reglas(conn, objetos, cfg.modo)
        finally:
            conn.close()

    return router
