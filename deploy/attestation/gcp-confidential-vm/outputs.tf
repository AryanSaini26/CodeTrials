output "instance_name" {
  value = google_compute_instance.attested_runtime.name
}

output "zone" {
  value = google_compute_instance.attested_runtime.zone
}

output "workload_service_account" {
  value = google_service_account.workload.email
}
