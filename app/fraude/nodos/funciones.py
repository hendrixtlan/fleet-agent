"""Nodos de funcion deterministas: normalizador y router.

Nota: la firma exacta del contexto de un nodo de funcion depende de tu version
del motor de grafos 2.0 (ver docs de data handling). Este modulo asume que el
contexto expone .state (dict de sesion); ajusta si tu version difiere.
"""
import logging

log = logging.getLogger("fraude")


def normalizar(ctx):
    """Valida los hallazgos del analista antes de estructurar el patron."""
    hallazgos = _state(ctx).get("hallazgos") or ""
    if not hallazgos.strip():
        log.warning("Analista no produjo hallazgos; el patron saldra vacio.")
    # Punto de extension: deduplicar operadores, validar formato de IDs,
    # filtrar entidades fuera de la ventana, y emitir la lista de activos
    # para el fan-out dinamico (v2, ver README).
    _state(ctx)["hallazgos"] = hallazgos.strip()


def decidir_ruta(ctx) -> str:
    """Router: score alto -> revision humana; el resto se persiste directo."""
    estado = _state(ctx)
    patron = estado.get("patron") or {}
    score = float(patron.get("score", 0.0) if isinstance(patron, dict) else getattr(patron, "score", 0.0))
    umbral = float(estado.get("umbral_revision", 0.8))
    ruta = "humano" if score >= umbral else "auto"
    log.info("score=%.2f umbral_revision=%.2f -> ruta=%s", score, umbral, ruta)
    return ruta


def _state(ctx) -> dict:
    return getattr(ctx, "state", ctx if isinstance(ctx, dict) else {})
