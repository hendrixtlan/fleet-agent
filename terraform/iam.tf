resource "google_service_account" "pipeline" {
  account_id   = "fraude-pipeline"
  display_name = "SA de las flotas del pipeline de fraude"
}

resource "google_service_account" "toolbox" {
  account_id   = "fraude-toolbox"
  display_name = "SA del MCP Toolbox (Looker)"
}

resource "google_service_account" "scheduler" {
  account_id   = "fraude-scheduler"
  display_name = "SA que dispara los jobs de flota"
}

# El pipeline escribe al grafo
resource "google_spanner_database_iam_member" "pipeline_db" {
  instance = google_spanner_instance.grafo.name
  database = google_spanner_database.fraude.name
  role     = "roles/spanner.databaseUser"
  member   = "serviceAccount:${google_service_account.pipeline.email}"
}

# El pipeline llama a Gemini via Vertex AI
resource "google_project_iam_member" "pipeline_vertex" {
  project = var.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.pipeline.email}"
}

# El pipeline invoca al Toolbox (servicio privado)
resource "google_cloud_run_v2_service_iam_member" "pipeline_invoca_toolbox" {
  name     = google_cloud_run_v2_service.toolbox.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.pipeline.email}"
}

# Scheduler ejecuta cada job de flota
resource "google_cloud_run_v2_job_iam_member" "scheduler_ejecuta" {
  for_each = var.flotas
  name     = google_cloud_run_v2_job.flota[each.key].name
  location = var.region
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.scheduler.email}"
}

# Toolbox lee sus secretos
resource "google_secret_manager_secret_iam_member" "toolbox_secrets" {
  for_each  = toset(["looker-client-id", "looker-client-secret", "toolbox-tools-yaml"])
  secret_id = each.key
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.toolbox.email}"
  depends_on = [
    google_secret_manager_secret.looker_client_id,
    google_secret_manager_secret.looker_client_secret,
    google_secret_manager_secret.tools_yaml,
  ]
}
