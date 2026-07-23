# fraude-adk: flotas de agentes ADK sobre Looker + Spanner Graph

Pipeline de deteccion de patrones de fraude en GCP. Un **grafo origen** (ADK 2.0,
Python) define el flujo una sola vez; cada **flota** es ese grafo instanciado con
una `ConsultaAnalitica` distinta (entidad, metrica, agregacion y **umbrales como
parametros**), materializada por Terraform como un Cloud Run Job + Cloud Scheduler.

## Arquitectura

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/arquitectura-dark.svg">
  <img alt="Lamina I - arquitectura: Cloud Scheduler (engrane) dispara las flotas (Cloud Run Jobs via for_each), que consultan Looker a traves del MCP Toolbox privado y escriben con insert_or_update al GrafoFraude en Spanner" src="docs/img/arquitectura-light.svg" width="100%">
</picture>

La convencion de las laminas: **neutro** para infraestructura y codigo
determinista, **indigo** para agentes IA y el camino del fraude, **ambar**
para la intervencion humana. GitHub sirve la variante clara u oscura segun
tu tema.

## El grafo origen

La unica definicion del flujo (`app/fraude/grafo_origen.py`). Las flotas no lo
copian: lo instancian con parametros.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/grafo-origen-dark.svg">
  <img alt="Lamina II - el grafo origen: start, analista_looker (LlmAgent con tools de Looker), normalizar (funcion), patronador (LlmAgent con output_schema), rombo de decision score vs umbral, y las dos salidas: vaciar hacia GrafoFraude o revision humana hacia RevisionPendiente" src="docs/img/grafo-origen-light.svg" width="100%">
</picture>

Las tarjetas indigo con la chispa son agentes LLM; las neutras, codigo
determinista. La revision humana va en ambar: el unico punto del flujo que
no es maquina.

El principio: **el LLM propone, el codigo dispone**. Nada probabilistico toca la
base; toda escritura pasa por `vaciado.persistir()`.

## El patron en el grafo

Lo que las flotas cazan — "el operador *a* ejecuto la accion A sobre un activo,
turno al operador *b*, y *b* aplico el procedimiento C sobre el mismo activo" —
es literalmente un camino en `GrafoFraude`:

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/patron-dark.svg">
  <img alt="Lamina III - el patron: operador a EJECUTO la accion A sobre el activo v (t1), TURNO_A al operador b (t2), y b APLICO el procedimiento C sobre el mismo activo (t3); ambos operadores cuelgan con aristas punteadas DETECTADO_EN de la corrida que los detecto" src="docs/img/patron-light.svg" width="100%">
</picture>

La consulta GQL que encuentra exactamente ese camino (Spanner Studio):

```sql
GRAPH GrafoFraude
MATCH (a:Operador)-[e:EJECUTO]->(v:Activo),
      (a)-[t:TURNO_A]->(b:Operador),
      (b)-[p:APLICO]->(v)
WHERE e.accion = 'A' AND t.ts >= e.ts AND p.ts >= t.ts
RETURN a.operador_id AS ejecutor, b.operador_id AS receptor,
       v.activo_id AS activo, p.procedimiento
```

Las aristas punteadas `DETECTADO_EN` son la proveniencia: cada implicado cuelga
de la corrida que lo detecto, con la `ConsultaAnalitica` serializada en el nodo
`Corrida`.

## Anatomia de una corrida

```mermaid
sequenceDiagram
    autonumber
    participant S as Cloud Scheduler
    participant F as Flota (Job)
    participant G as Gemini · Vertex AI
    participant T as MCP Toolbox
    participant L as Looker
    participant DB as Spanner Graph
    S->>F: jobs.run · FLOTA, CONSULTA, umbrales
    F->>G: analista_looker resuelve la ConsultaAnalitica
    loop descubrimiento sobre la ontologia
        G->>T: get_models / get_explores / get_dimensions / get_measures
        T->>L: API Looker
        L-->>G: campos y medidas validos
    end
    G->>T: query · cohorte + acciones A / turnos B / procedimientos C
    T->>L: ejecutar consulta
    L-->>F: hallazgos
    F->>F: normalizar (codigo)
    F->>G: patronador (output_schema)
    G-->>F: PatronFraude · nodos, aristas, score
    alt score < umbral_revision
        F->>DB: insert_or_update · Corrida + nodos + aristas
    else score ≥ umbral_revision
        F->>DB: RevisionPendiente · estado PENDIENTE
    end
```

## Estructura

```
terraform/   infraestructura completa (Spanner+grafo, Toolbox, jobs, scheduler, IAM)
  flotas.auto.tfvars   <- EL CATALOGO: aqui viven flotas y umbrales
toolbox/tools.yaml     fuente Looker + toolset de ontologia (se monta como secreto)
app/                   el pipeline (imagen de contenedor)
  fraude/contratos.py      ConsultaAnalitica, PatronFraude, Arista (Pydantic)
  fraude/grafo_origen.py   el Workflow: LA definicion del flujo
  fraude/nodos/            analista (LLM+Looker), patronador (LLM+schema),
                           funciones (normalizar, router), vaciado (Spanner)
spanner/schema.sql     referencia legible del DDL + consultas GQL del patron
docs/img/              laminas del README (claro/oscuro); se regeneran con
                       `python3 docs/img/generar.py` — no editar los .svg a mano
```

## Despliegue (dos fases: la imagen debe existir antes de crear los jobs)

Requisitos: `gcloud` autenticado, Terraform >= 1.5, un proyecto GCP con billing,
y credenciales API de Looker (client id/secret).

```bash
cd terraform
export TF_VAR_project_id="TU_PROYECTO"
export TF_VAR_looker_base_url="https://looker.tuempresa.com"
export TF_VAR_looker_client_id="..."          # sensible
export TF_VAR_looker_client_secret="..."      # sensible
export TF_VAR_imagen_pipeline="us-central1-docker.pkg.dev/TU_PROYECTO/fraude/pipeline:v1"

# Fase 1: APIs y Artifact Registry
terraform init
terraform apply -target=google_project_service.apis \
                -target=google_artifact_registry_repository.fraude

# Construir y publicar la imagen del pipeline
gcloud builds submit ../app \
  --tag "$TF_VAR_imagen_pipeline" --project "$TF_VAR_project_id"

# Fase 2: todo lo demas (Spanner, Toolbox, flotas, scheduler, IAM)
terraform apply
```

## Probar una flota a mano

```bash
gcloud run jobs execute flota-top-vehiculos --region us-central1 --project "$TF_VAR_project_id"
gcloud beta run jobs executions list --job flota-top-vehiculos --region us-central1
```

## Agregar una flota nueva

Editar `terraform/flotas.auto.tfvars`, agregar una entrada (entidad, metrica,
agregacion, umbral, umbral_revision, schedule) y `terraform apply`. Nada mas:
el grafo origen no se toca.

## Puntos a ajustar segun tu version exacta de ADK 2.0

La API del motor de grafos salio de alpha hace poco; tres tornillos pueden
requerir un giro contra tu version instalada (`pip show google-adk`):

1. **Import de `Workflow`** (`fraude/grafo_origen.py`): el try/except cubre
   `google.adk.workflows` y `google.adk.agents`; verifica contra los docs de
   graph workflows.
2. **Firma de los nodos de funcion** (`fraude/nodos/funciones.py` y
   `vaciado.py`): asumen un contexto con `.state`; ver la guia de data handling.
3. **Auth del ToolboxToolset** (`fraude/nodos/analista.py`): el servicio Toolbox
   exige invocador IAM; si tu version del toolset no toma las credenciales de la
   SA automaticamente, configura el token segun la guia de autenticacion del
   MCP Toolbox para ADK.

## Siguientes pasos sugeridos

- **v2 fan-out**: entre `normalizar` y `patronador`, workers dinamicos por
  activo de la cohorte con join antes del router (docs: dynamic workflows).
- **Cerrar el ciclo de revision**: un servicio minimo que lea
  `RevisionPendiente`, muestre el patron a un revisor y llame
  `vaciado.persistir()` al aprobar.
- **Medidas en LookML**: cada agregacion nueva que pidan los analistas se agrega
  como medida al modelo, no como calculo improvisado del agente. La ontologia manda.
- **Prod**: `deletion_protection = true` en Spanner, backend remoto de estado de
  Terraform (GCS), y secretos poblados fuera del estado (crear versiones con
  `gcloud secrets versions add` en vez de variables sensibles).
