variable "project" {
  description = "Prefix for all Docker object names"
  type        = string
  default     = "iac"
}

variable "backend_port" {
  description = "Host port for the FastAPI backend"
  type        = number
  default     = 34250
}

variable "db_password" {
  description = "Password for the MySQL application user"
  type        = string
  sensitive   = true
}

variable "db_root_password" {
  description = "Password for the MySQL root user"
  type        = string
  sensitive   = true
}
