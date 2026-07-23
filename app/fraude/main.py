"""Entrypoint del job de flota.

Una flota = este grafo origen + los parametros que llegan por entorno:
  FLOTA            nombre de la flota (llave del catalogo en Terraform)
  CONSULTA         ConsultaAnalitica serializada en JSON (umbrales incluidos)
  UMBRAL_REVISION  score >= umbral -> ruta de revision humana
"""
import asyncio
import json
import logging
import os
import sys
import uuid

from google.genai import types

from fraude.contratos import ConsultaAnalitica
from fraude.grafo_origen import construir_pipeline

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
log = logging.getLogger("fraude")


async def correr() -> int:
    flota = os.environ["FLOTA"]
    consulta = ConsultaAnalitica.model_validate_json(os.environ["CONSULTA"])
    corrida_id = f"{flota}-{uuid.uuid4().hex[:12]}"
    log.info("flota=%s corrida=%s consulta=%s", flota, corrida_id,
             consulta.model_dump_json())

    from google.adk.runners import InMemoryRunner  # sesion efimera: es un batch

    pipeline = construir_pipeline()
    runner = InMemoryRunner(agent=pipeline, app_name="fraude")

    estado_inicial = {
        "flota": flota,
        "corrida_id": corrida_id,
        "consulta": json.loads(consulta.model_dump_json()),
        "umbral_revision": float(os.environ.get("UMBRAL_REVISION", "0.8")),
    }
    sesion = await runner.session_service.create_session(
        app_name="fraude", user_id="scheduler", state=estado_inicial,
    )

    mensaje = types.Content(
        role="user",
        parts=[types.Part(text=f"Ejecuta la corrida {corrida_id} de la flota {flota}.")],
    )
    async for evento in runner.run_async(
        user_id="scheduler", session_id=sesion.id, new_message=mensaje,
    ):
        autor = getattr(evento, "author", "?")
        if getattr(evento, "content", None):
            for parte in evento.content.parts or []:
                if getattr(parte, "text", None):
                    log.info("[%s] %s", autor, parte.text[:400])

    log.info("corrida=%s terminada", corrida_id)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(correr()))
