"""Nodo 1: LlmAgent que resuelve la ConsultaAnalitica sobre la capa semantica."""
import os

from google.adk.agents import LlmAgent
from google.adk.tools.toolbox_toolset import ToolboxToolset

INSTRUCCION = """Eres un analista de fraude. Resuelve la ConsultaAnalitica en {consulta}:

1. Con get_models y get_explores ubica el explore que corresponde a la entidad.
2. Con get_dimensions y get_measures identifica la medida que corresponde a la
   metrica y la agregacion pedidas (top_n usa sorts + limite; promedio_anual usa
   la medida de tipo promedio con la ventana como filtro; z_score y concentracion
   se calculan sobre los resultados agregados).
3. Ejecuta query aplicando la ventana, el umbral y los filtros de la consulta.
4. Para cada entidad de la cohorte resultante, extrae con consultas adicionales:
   los operadores que ejecutaron la accion A (dato de tarea), a quien turnaron
   (dato de operador) y que procedimiento aplicaron (dato de procedimiento),
   con timestamps e identificadores de tarea cuando existan.

Reglas estrictas:
- Nunca inventes nombres de campos: usa solo los devueltos por las herramientas
  de descubrimiento.
- Si la medida pedida no existe en el modelo, repórtalo explicitamente en lugar
  de aproximarla con otra.
- Devuelve los hallazgos como texto estructurado: cohorte, y por entidad la
  lista de (operador, accion, turno_a, procedimiento, ts, tarea_id).
"""


def build_analista() -> LlmAgent:
    toolset = ToolboxToolset(
        server_url=os.environ["TOOLBOX_URL"],
        toolset_name="looker_ontologia",
        # El servicio Toolbox exige invocador autenticado (IAM). En Cloud Run la
        # SA del job provee las credenciales; ver la guia "MCP Toolbox ADK
        # Authentication" si tu version requiere configurar el token explicito.
    )
    return LlmAgent(
        name="analista_looker",
        model=os.environ.get("MODELO_ANALISTA", "gemini-2.5-pro"),
        description="Resuelve consultas analiticas sobre la capa semantica de Looker.",
        instruction=INSTRUCCION,
        tools=[toolset],
        output_key="hallazgos",
    )
