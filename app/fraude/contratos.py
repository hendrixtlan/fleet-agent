"""Contratos de datos del pipeline: la ontologia operativa.

Todo lo que viaja entre nodos del grafo origen esta tipado aqui.
El LLM produce estas estructuras (via output_schema); el codigo las persiste.
"""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class Agregacion(str, Enum):
    TOP_N = "top_n"                  # top N entidades por metrica
    PROMEDIO_ANUAL = "promedio_anual"  # promedio anual de la metrica >= umbral
    DESVIACION = "z_score"           # entidad vs su propia media historica
    CONCENTRACION = "concentracion"  # % de la accion que concentra una entidad


class ConsultaAnalitica(BaseModel):
    """Criterio de seleccion de cohorte. Llega como parametro de flota (env CONSULTA)."""

    entidad: str                      # "vehiculo" | "producto" | "operador"
    metrica: str                      # p.ej. "peticiones_atendidas"
    agregacion: Agregacion
    n: int | None = None              # solo top_n
    ventana: str | None = None        # "2025", "ultimos_90_dias", ...
    umbral: float | None = None       # parametro de flota
    filtros: dict = Field(default_factory=dict)


class TipoArista(str, Enum):
    EJECUTO = "EJECUTO"    # Operador -> Activo   props: accion, tarea_id, ts
    TURNO_A = "TURNO_A"    # Operador -> Operador props: tarea_id, ts
    APLICO = "APLICO"      # Operador -> Activo   props: procedimiento, ts


class Implicado(BaseModel):
    operador_id: str
    activo_id: str = ""               # vehiculo o producto involucrado
    tipo_activo: str = ""             # "vehiculo" | "producto"
    rol: str                          # "ejecuto_A" | "recibio_turno" | "aplico_C"
    ts: str = ""                      # ISO-8601 si se conoce


class Arista(BaseModel):
    origen_id: str
    destino_id: str
    tipo: TipoArista
    props: dict = Field(default_factory=dict)  # ts, tarea_id, accion, procedimiento, evidencia


class PatronFraude(BaseModel):
    """Salida estructurada del patronador. Es lo unico que el vaciado acepta."""

    nodos: list[Implicado] = Field(default_factory=list)
    aristas: list[Arista] = Field(default_factory=list)
    score: float = Field(ge=0.0, le=1.0, description="Severidad global del patron")
    resumen: str = ""
