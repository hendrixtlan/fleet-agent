variable "project_id" {
  type = string
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "looker_base_url" {
  type        = string
  description = "URL base de la instancia Looker, p.ej. https://looker.example.com"
}

variable "looker_client_id" {
  type      = string
  sensitive = true
}

variable "looker_client_secret" {
  type      = string
  sensitive = true
}

variable "imagen_pipeline" {
  type        = string
  description = "Imagen del pipeline, p.ej. us-central1-docker.pkg.dev/PROJECT/fraude/pipeline:v1"
}

variable "toolbox_image" {
  type    = string
  default = "us-central1-docker.pkg.dev/database-toolbox/toolbox/toolbox:latest"
}

# ── El catálogo de flotas: cada entrada instancia el grafo origen ──
# umbral / umbral_revision / n son los parámetros que pediste externalizar.
variable "flotas" {
  type = map(object({
    entidad         = string
    metrica         = string
    agregacion      = string           # top_n | promedio_anual | z_score | concentracion
    n               = optional(number)
    ventana         = optional(string)
    umbral          = optional(number)
    umbral_revision = optional(number, 0.8) # score >= esto -> revision humana
    schedule        = string           # cron de Cloud Scheduler
  }))
}
