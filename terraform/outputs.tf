output "artifact_registry_repo" {
  value = google_artifact_registry_repository.agent_repo.name
}

output "secret_name" {
  value = google_secret_manager_secret.gemini_api_key.secret_id
}
