variable "do_token" {
  description = "DigitalOcean API token"
  type        = string
  sensitive   = true
}

variable "ssh_key_name" {
  description = "Name of the SSH key in DigitalOcean"
  type        = string
  default     = "mlflow-key"
}

variable "ssh_public_key_path" {
  description = "Path to SSH public key"
  type        = string
  default     = "~/.ssh/id_rsa.pub"
}

variable "region" {
  description = "DigitalOcean region"
  type        = string
  default     = "nyc3"
}

variable "droplet_size" {
  description = "Droplet size for MLflow server"
  type        = string
  default     = "s-2vcpu-4gb" # 4GB RAM, 2 vCPUs, ~$24/month
}

variable "serving_droplet_size" {
  description = "Droplet size for MLServer serving"
  type        = string
  default     = "s-2vcpu-2gb" # 2GB RAM, 2 vCPUs, ~$18/month
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
  default     = "mlflow"
}

variable "mlflow_user" {
  description = "Basic auth username for MLflow"
  type        = string
  default     = "mlflow"
}

variable "mlflow_password" {
  description = "Basic auth password for MLflow"
  type        = string
  sensitive   = true
  default     = "change-me-in-production"
}

variable "domain_name" {
  description = "Domain name for MLflow (optional, leave empty for IP access)"
  type        = string
  default     = ""
}

variable "db_size" {
  description = "Database cluster size"
  type        = string
  default     = "db-s-1vcpu-1gb" # ~$15/month
}

variable "spaces_access_key" {
  description = "DigitalOcean Spaces access key"
  type        = string
  sensitive   = true
}

variable "spaces_secret_key" {
  description = "DigitalOcean Spaces secret key"
  type        = string
  sensitive   = true
}
