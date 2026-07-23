output "toolbox_url" {
  value = google_cloud_run_v2_service.toolbox.uri
}

output "spanner" {
  value = "${google_spanner_instance.grafo.name}/${google_spanner_database.fraude.name}"
}

output "flotas" {
  value = [for k, v in google_cloud_run_v2_job.flota : v.name]
}

output "ejecutar_flota_manual" {
  value = "gcloud run jobs execute flota-top-vehiculos --region ${var.region} --project ${var.project_id}"
}
