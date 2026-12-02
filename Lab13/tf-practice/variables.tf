variable "web_port" {
  description = "First host port for Nginx"
  type        = number
  default     = 8080
}

variable "web_count" {
  description = "Number of Nginx containers"
  type        = number
  default     = 1
}