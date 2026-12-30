variable "name" {
  type    = string
  default = "security-questionnaire-responder"
}

variable "project_id" {
  type = string
}

variable "region" {
  type    = string
  default = "us-central1"
}

variable "zone" {
  type    = string
  default = "us-central1-a"
}

variable "machine_type" {
  description = "Needs ~8 GB RAM for a 3B model"
  type        = string
  default     = "e2-standard-2"
}

variable "repo_url" {
  description = "Public git URL of this repo"
  type        = string
}

variable "chat_model" {
  type    = string
  default = "llama3.2"
}

variable "ssh_public_key_path" {
  type    = string
  default = "~/.ssh/id_ed25519.pub"
}

variable "allowed_cidrs" {
  description = "IPs allowed to reach SSH and the app, e.g. [\"203.0.113.7/32\"]"
  type        = list(string)
}
