"""Nodos terminales: vaciado determinista a Spanner Graph y cola de revision.

Principio de diseño: el LLM propone (PatronFraude), este codigo dispone.
Ningun modelo escribe a la base; todo entra por insert_or_update idempotente
(el equivalente de MERGE en Spanner), con proveniencia colgada del nodo Corrida.
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os

from google.cloud import spanner

from fraude.contratos import Arista, ConsultaAnalitica, PatronFraude, TipoArista

log = logging.getLogger("fraude")

_COMMIT_TS = spanner.COMMIT_TIMESTAMP


def _db():
    client = spanner.Client(project=os.environ["GOOGLE_CLOUD_PROJECT"])
    instance = client.instance(os.environ["SPANNER_INSTANCE"])
    return instance.database(os.environ["SPANNER_DATABASE"])


def _ts(valor: str | None) -> dt.datetime:
    """Timestamp tolerante: el LLM a veces no trae ts; usamos ahora-UTC."""
    if valor:
        try:
            return dt.datetime.fromisoformat(valor.replace("Z", "+00:00"))
        except ValueError:
            pass
    return dt.datetime.now(dt.timezone.utc)


def persistir(patron: PatronFraude, consulta: ConsultaAnalitica,
              flota: str, corrida_id: str) -> None:
    """Vacia el patron completo al grafo en un solo batch idempotente."""
    db = _db()
    with db.batch() as batch:
        # Nodo de proveniencia: por que existio esta corrida.
        batch.insert_or_update(
            table="Corrida",
            columns=("corrida_id", "flota", "consulta", "query_looker", "creado_en"),
            values=[(corrida_id, flota,
                     spanner.JsonObject(json.loads(consulta.model_dump_json())),
                     "", _COMMIT_TS)],
        )

        operadores, activos = set(), {}
        for n in patron.nodos:
            operadores.add(n.operador_id)
            if n.activo_id:
                activos[n.activo_id] = n.tipo_activo or consulta.entidad
        for a in patron.aristas:
            operadores.add(a.origen_id)
            if a.tipo == TipoArista.TURNO_A:
                operadores.add(a.destino_id)
            else:
                activos.setdefault(a.destino_id, consulta.entidad)

        if operadores:
            batch.insert_or_update(
                table="Operador",
                columns=("operador_id", "actualizado_en"),
                values=[(op, _COMMIT_TS) for op in sorted(operadores)],
            )
        if activos:
            batch.insert_or_update(
                table="Activo",
                columns=("activo_id", "tipo_activo", "actualizado_en"),
                values=[(aid, tipo, _COMMIT_TS) for aid, tipo in sorted(activos.items())],
            )

        for a in patron.aristas:
            _arista(batch, a)

        # Todo implicado cuelga de la corrida que lo detecto (auditoria).
        batch.insert_or_update(
            table="OperadorDetectado",
            columns=("operador_id", "corrida_id", "score", "evidencia"),
            values=[(op, corrida_id, patron.score,
                     spanner.JsonObject({"resumen": patron.resumen}))
                    for op in sorted(operadores)],
        )

    log.info("corrida=%s: %d operadores, %d activos, %d aristas persistidas",
             corrida_id, len(operadores), len(activos), len(patron.aristas))


def _arista(batch, a: Arista) -> None:
    props = spanner.JsonObject(a.props)
    ts = _ts(a.props.get("ts"))
    if a.tipo == TipoArista.EJECUTO:
        batch.insert_or_update(
            table="Ejecuto",
            columns=("operador_id", "activo_id", "ts", "accion", "tarea_id", "props"),
            values=[(a.origen_id, a.destino_id, ts,
                     a.props.get("accion", ""), a.props.get("tarea_id", ""), props)],
        )
    elif a.tipo == TipoArista.TURNO_A:
        batch.insert_or_update(
            table="TurnoA",
            columns=("operador_id", "destino_operador_id", "ts", "tarea_id", "props"),
            values=[(a.origen_id, a.destino_id, ts, a.props.get("tarea_id", ""), props)],
        )
    elif a.tipo == TipoArista.APLICO:
        batch.insert_or_update(
            table="Aplico",
            columns=("operador_id", "activo_id", "ts", "procedimiento", "props"),
            values=[(a.origen_id, a.destino_id, ts,
                     a.props.get("procedimiento", ""), props)],
        )


# ── Nodos del grafo origen ──

def vaciar(ctx) -> None:
    """Ruta 'auto': persiste el patron directo al grafo."""
    estado = _estado(ctx)
    patron = PatronFraude.model_validate(estado["patron"])
    consulta = ConsultaAnalitica.model_validate(estado["consulta"])
    persistir(patron, consulta, estado["flota"], estado["corrida_id"])


def marcar_revision(ctx) -> None:
    """Ruta 'humano': encola el patron para revision antes de tocar el grafo.

    En un runtime interactivo esto seria el nodo human-in-the-loop de ADK 2.0;
    en un job batch lo materializamos como cola en Spanner que un revisor
    aprueba (y entonces se llama persistir()).
    """
    estado = _estado(ctx)
    db = _db()
    with db.batch() as batch:
        batch.insert_or_update(
            table="RevisionPendiente",
            columns=("corrida_id", "patron", "estado", "creado_en"),
            values=[(estado["corrida_id"],
                     spanner.JsonObject(estado["patron"]
                                        if isinstance(estado["patron"], dict)
                                        else json.loads(PatronFraude.model_validate(
                                            estado["patron"]).model_dump_json())),
                     "PENDIENTE", _COMMIT_TS)],
        )
    log.warning("corrida=%s encolada a revision humana (score alto)",
                estado["corrida_id"])


def _estado(ctx) -> dict:
    return getattr(ctx, "state", ctx if isinstance(ctx, dict) else {})
