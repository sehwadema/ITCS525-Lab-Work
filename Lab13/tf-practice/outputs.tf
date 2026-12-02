output "web_urls" {
  value = [
    for i in range(var.web_count) :
    "http://localhost:${var.web_port + i}"
  ]
}