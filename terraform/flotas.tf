# ── Una flota = grafo origen + parámetros. for_each las materializa. ──
resource "google_cloud_run_v2_job" "flota" {
  for_each = var.flotas
  name     = "flota-${replace(each.key, "_", "-")}"
  location = var.region

  template {
    template {
      service_account = google_service_account.pipeline.email
      max_retries     = 1
      timeout         = "1800s"

      containers {
        image = var.imagen_pipeline

        env {
          name  = "FLOTA"
          value = each.key
        }
        env {
          # La ConsultaAnalitica serializada: umbrales como parametros
          name = "CONSULTA"
          value = jsonencode({
            entidad    = each.value.entidad
            metrica    = each.value.metrica
            agregacion = each.value.agregacion
            n          = each.value.n
            ventana    = each.value.ventana
            umbral     = each.value.umbral
          })
        }
        env {
          name  = "UMBRAL_REVISION"
          value = tostring(each.value.umbral_revision)
        }
        env {
          name  = "TOOLBOX_URL"
          value = google_cloud_run_v2_service.toolbox.uri
        }
        env {
          name  = "SPANNER_INSTANCE"
          value = google_spanner_instance.grafo.name
        }
        env {
          name  = "SPANNER_DATABASE"
          value = google_spanner_database.fraude.name
        }
        env {
          name  = "GOOGLE_CLOUD_PROJECT"
          value = var.project_id
        }
        env {
          name  = "GOOGLE_CLOUD_LOCATION"
          value = var.region
        }
        env {
          name  = "GOOGLE_GENAI_USE_VERTEXAI"
          value = "TRUE"
        }

        resources {
          limits = {
            cpu    = "1"
            memory = "1Gi"
          }
        }
      }
    }
  }
}

# ── Un disparador por flota ──
resource "google_cloud_scheduler_job" "disparo" {
  for_each  = var.flotas
  name      = "disparo-flota-${replace(each.key, "_", "-")}"
  region    = var.region
  schedule  = each.value.schedule
  time_zone = "America/Mexico_City"

  http_target {
    http_method = "POST"
    uri         = "https://run.googleapis.com/v2/projects/${var.project_id}/locations/${var.region}/jobs/${google_cloud_run_v2_job.flota[each.key].name}:run"
    oauth_token {
      service_account_email = google_service_account.scheduler.email
    }
  }

  depends_on = [google_project_service.apis]
}
