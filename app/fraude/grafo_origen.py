"""El grafo origen: la unica definicion del flujo. Las flotas lo instancian.

Topologia (v1, lineal con ruta condicional):

  START -> analista_looker -> normalizar -> patronador -> decidir_ruta
                                                            |- "auto"   -> vaciar
                                                            |- "humano" -> marcar_revision

v2 (throughput): insertar fan-out dinamico entre normalizar y patronador
(un worker por activo de la cohorte) con join antes del router. Ver README.
"""
try:  # el modulo del motor de grafos se movio entre releases 2.0.x
    from google.adk.workflows import Workflow
except ImportError:  # pragma: no cover
    from google.adk.agents import Workflow

from fraude.nodos.analista import build_analista
from fraude.nodos.funciones import decidir_ruta, normalizar
from fraude.nodos.patronador import build_patronador
from fraude.nodos.vaciado import marcar_revision, vaciar


def construir_pipeline() -> Workflow:
    analista = build_analista()
    patronador = build_patronador()
    return Workflow(
        name="fraude_pipeline",
        edges=[
            ("START", analista, normalizar),
            (normalizar, patronador, decidir_ruta),
            (decidir_ruta, {"auto": vaciar, "humano": marcar_revision}),
        ],
    )
