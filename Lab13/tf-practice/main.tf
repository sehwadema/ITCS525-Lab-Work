terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {}

resource "docker_image" "nginx" {
  name         = "nginx:stable"
  keep_locally = true # do not delete the image on destroy
}

resource "docker_container" "web" {
  count = var.web_count
  name  = "iac-web-${count.index}"
  image = docker_image.nginx.image_id

  ports {
    internal = 80
    external = var.web_port + count.index
  }
}