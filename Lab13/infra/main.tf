# Activity 5: describe the FastAPI + MySQL stack with Terraform.
# The network, volume, and MySQL image are done for you.
# Complete the three TODOs using the lecture section "The Configuration".

terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

provider "docker" {}

# ---------- Network and storage ----------

resource "docker_network" "app" {
  name = "${var.project}-net"
}

resource "docker_volume" "dbdata" {
  name = "${var.project}-dbdata"
}

# ---------- Database ----------

resource "docker_image" "mysql" {
  name         = "mysql:8.4"
  keep_locally = true
}

# TODO 1: resource "docker_container" "database"
#   - name: "${var.project}-database", image: the MySQL image above
#   - env: MYSQL_ROOT_PASSWORD, MYSQL_DATABASE=appdb, MYSQL_USER=appuser,
#          MYSQL_PASSWORD (use var.db_root_password and var.db_password)
#   - networks_advanced: join docker_network.app with the alias "database"
#   - volumes: mount docker_volume.dbdata at /var/lib/mysql
#   - healthcheck: query MySQL as appuser (same command as Lecture 9)
#   - wait = true, wait_timeout = 180

# ---------- Backend ----------

# TODO 2: resource "docker_image" "backend"
#   - name: "${var.project}-backend:dev"
#   - build { context = "${path.module}/.." }   (the folder with the Dockerfile)
#   - triggers: hashes of ../Dockerfile, ../requirements.txt, and ../app/**
#     so a code change rebuilds the image (needed for Activity 6)

# TODO 3: resource "docker_container" "backend"
#   - name: "${var.project}-backend", image: the backend image's image_id
#   - env: DATABASE_URL=mysql+mysqlconnector://appuser:PASSWORD@database:3306/appdb
#   - ports: container 5000 -> host var.backend_port
#   - networks_advanced: join docker_network.app
#   - depends_on: the database container

resource "docker_container" "database" {
  name  = "${var.project}-database"
  image = docker_image.mysql.image_id

  env = [
    "MYSQL_ROOT_PASSWORD=${var.db_root_password}",
    "MYSQL_DATABASE=appdb",
    "MYSQL_USER=appuser",
    "MYSQL_PASSWORD=${var.db_password}",
  ]

  networks_advanced {
    name    = docker_network.app.name
    aliases = ["database"]
  }

  volumes {
    volume_name    = docker_volume.dbdata.name
    container_path = "/var/lib/mysql"
  }

  healthcheck {
    test         = ["CMD-SHELL", "MYSQL_PWD=${var.db_password} mysql --protocol=TCP -u appuser -D appdb -e 'SELECT 1'"]
    interval     = "5s"
    timeout      = "5s"
    retries      = 20
    start_period = "30s"
  }

  wait         = true
  wait_timeout = 180
}

resource "docker_image" "backend" {
  name = "${var.project}-backend:dev"

  build {
    context = "${path.module}/.."
  }

  # Rebuild the image when the Dockerfile, requirements, or app code change.
  triggers = {
    dockerfile   = filesha1("${path.module}/../Dockerfile")
    requirements = filesha1("${path.module}/../requirements.txt")
    app_code = sha1(join("", [
      for f in sort(fileset("${path.module}/../app", "**")) :
      filesha1("${path.module}/../app/${f}")
    ]))
  }
}

resource "docker_container" "backend" {
  name  = "${var.project}-backend"
  image = docker_image.backend.image_id

  env = [
    "DATABASE_URL=mysql+mysqlconnector://appuser:${var.db_password}@database:3306/appdb"
  ]

  ports {
    internal = 5000
    external = var.backend_port
  }

  networks_advanced {
    name = docker_network.app.name
  }

  depends_on = [docker_container.database]
}