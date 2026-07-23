"""Nodo 3: LlmAgent con salida estructurada. Convierte hallazgos en PatronFraude."""
import os

from google.adk.agents import LlmAgent

from fraude.contratos import PatronFraude

INSTRUCCION = """Convierte los hallazgos en {hallazgos} en un PatronFraude:

- nodos: cada operador implicado, con el activo (vehiculo/producto), su rol
  (ejecuto_A | recibio_turno | aplico_C) y timestamp.
- aristas: EJECUTO (operador->activo, props: accion, tarea_id, ts),
  TURNO_A (operador->operador, props: tarea_id, ts),
  APLICO (operador->activo, props: procedimiento, ts).
  Incluye en props.evidencia la referencia textual del hallazgo que la soporta.
- score: severidad global en [0,1]. Sube el score cuando el mismo par de
  operadores repite la secuencia ejecuto->turno->aplico sobre varios activos,
  cuando los turnos ocurren en ventanas de tiempo anomalas, o cuando un
  operador concentra una fraccion alta de la accion A.
- resumen: 2-3 frases del patron detectado.

No inventes operadores ni activos que no esten en los hallazgos. Si los
hallazgos no soportan ningun patron, devuelve nodos y aristas vacios y score 0.
"""


def build_patronador() -> LlmAgent:
    return LlmAgent(
        name="patronador",
        model=os.environ.get("MODELO_PATRONADOR", "gemini-2.5-flash"),
        description="Estructura el patron de implicados como nodos y aristas.",
        instruction=INSTRUCCION,
        output_schema=PatronFraude,
        output_key="patron",
    )
