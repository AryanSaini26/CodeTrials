provider "google" {
  project = var.project_id
  region  = var.region
  zone    = var.zone
}

resource "google_service_account" "workload" {
  account_id   = "codetrials-attestation"
  display_name = "CodeTrials optional attestation reference"
}

resource "google_compute_instance" "attested_runtime" {
  name         = var.instance_name
  machine_type = "n2d-standard-2"
  zone         = var.zone

  boot_disk {
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2204-lts"
      size  = 20
      type  = "pd-balanced"
    }
  }

  network_interface {
    network = "default"
  }

  confidential_instance_config {
    enable_confidential_compute = true
    confidential_instance_type  = "SEV"
  }

  scheduling {
    automatic_restart   = false
    on_host_maintenance = "TERMINATE"
  }

  shielded_instance_config {
    enable_integrity_monitoring = true
    enable_secure_boot          = true
    enable_vtpm                 = true
  }

  service_account {
    email  = google_service_account.workload.email
    scopes = ["https://www.googleapis.com/auth/cloud-platform"]
  }

  labels = {
    purpose = "codetrials-attestation-reference"
  }
}
