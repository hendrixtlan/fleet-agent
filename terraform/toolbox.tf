# ── Secretos de Looker ──
resource "google_secret_manager_secret" "looker_client_id" {
  secret_id  = "looker-client-id"
  replication { auto {} }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_version" "looker_client_id" {
  secret      = google_secret_manager_secret.looker_client_id.id
  secret_data = var.looker_client_id
}

resource "google_secret_manager_secret" "looker_client_secret" {
  secret_id  = "looker-client-secret"
  replication { auto {} }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_version" "looker_client_secret" {
  secret      = google_secret_manager_secret.looker_client_secret.id
  secret_data = var.looker_client_secret
}

# tools.yaml montado como volumen desde Secret Manager
resource "google_secret_manager_secret" "tools_yaml" {
  secret_id  = "toolbox-tools-yaml"
  replication { auto {} }
  depends_on = [google_project_service.apis]
}

resource "google_secret_manager_secret_version" "tools_yaml" {
  secret      = google_secret_manager_secret.tools_yaml.id
  secret_data = file("${path.module}/../toolbox/tools.yaml")
}

# ── MCP Toolbox en Cloud Run (privado: solo IAM invoker) ──
resource "google_cloud_run_v2_service" "toolbox" {
  name     = "mcp-toolbox-looker"
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL" # sin allUsers: exige token de invocador

  template {
    service_account = google_service_account.toolbox.email

    containers {
      image = var.toolbox_image
      args  = ["--tools-file=/config/tools.yaml", "--address=0.0.0.0", "--port=8080"]

      env {
        name  = "LOOKER_BASE_URL"
        value = var.looker_base_url
      }
      env {
        name = "LOOKER_CLIENT_ID"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.looker_client_id.secret_id
            version = "latest"
          }
        }
      }
      env {
        name = "LOOKER_CLIENT_SECRET"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.looker_client_secret.secret_id
            version = "latest"
          }
        }
      }

      volume_mounts {
        name       = "config"
        mount_path = "/config"
      }
    }

    volumes {
      name = "config"
      secret {
        secret = google_secret_manager_secret.tools_yaml.secret_id
        items {
          version = "latest"
          path    = "tools.yaml"
        }
      }
    }
  }

  depends_on = [google_secret_manager_secret_version.tools_yaml]
}
