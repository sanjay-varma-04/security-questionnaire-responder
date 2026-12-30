terraform {
  required_version = ">= 1.5"
  required_providers {
    google = { source = "hashicorp/google", version = "~> 6.0" }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
  zone    = var.zone
}

resource "google_compute_firewall" "app" {
  name          = var.name
  network       = "default"
  source_ranges = var.allowed_cidrs
  target_tags   = [var.name]

  allow {
    protocol = "tcp"
    ports    = ["22", "80"]
  }
}

resource "google_compute_instance" "app" {
  name         = var.name
  machine_type = var.machine_type
  tags         = [var.name]

  boot_disk {
    initialize_params {
      image = "ubuntu-os-cloud/ubuntu-2404-lts-amd64"
      size  = 40
    }
  }

  network_interface {
    network = "default"
    access_config {} # public IP
  }

  metadata = {
    ssh-keys = "ubuntu:${file(pathexpand(var.ssh_public_key_path))}"
  }

  metadata_startup_script = templatefile("${path.module}/../cloud-init.sh.tftpl", {
    admin_user = "ubuntu", repo_url = var.repo_url, chat_model = var.chat_model
  })

  shielded_instance_config {
    enable_secure_boot = true
  }
}

locals {
  ip = google_compute_instance.app.network_interface[0].access_config[0].nat_ip
}

output "url" {
  value = "http://${local.ip}"
}

output "ssh" {
  value = "ssh ubuntu@${local.ip}"
}
