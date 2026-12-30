variable "name" {
  type    = string
  default = "security-questionnaire-responder"
}

variable "subscription_id" {
  type = string
}

variable "location" {
  type    = string
  default = "eastus"
}

variable "vm_size" {
  description = "Needs ~8 GB RAM for a 3B model"
  type        = string
  default     = "Standard_B2ms"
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
