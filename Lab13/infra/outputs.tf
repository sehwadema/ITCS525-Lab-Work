output "backend_url" {
  value = "http://localhost:${var.backend_port}"
}

output "test_db_url" {
  value = "http://localhost:${var.backend_port}/test-db"
}
