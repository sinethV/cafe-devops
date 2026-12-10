terraform {
  required_version = ">= 1.5.0"
  required_providers {
    docker = { source = "kreuzwerker/docker", version = "~> 3.0" }
  }
}

provider "docker" {}

variable "grafana_password" {
  type = string
  default = "admin-change-me"
  sensitive = true
}

locals {
  root = abspath("${path.module}/..")
}

resource "docker_image" "cafe" {
  name = "cafe-devops:local"
  build {
    context    = local.root
    dockerfile = "Dockerfile"
  }
}

resource "docker_network" "cafe" {
  name = "cafe-devops"
}

resource "docker_volume" "data" { name = "cafe-data" }
resource "docker_volume" "logs" { name = "cafe-logs" }
resource "docker_volume" "prom" { name = "cafe-prometheus-data" }

resource "docker_container" "app" {
  name = "cafe-app"
  image = docker_image.cafe.image_id
  restart = "unless-stopped"
  env = ["DB_PATH=/data/cafe.db", "LOG_DIR=/logs", "SECRET_KEY=terraform-cafe-secret"]
  volumes {
    volume_name = docker_volume.data.name
    container_path = "/data"
  }
  volumes {
    volume_name = docker_volume.logs.name
    container_path = "/logs"
  }
  ports { internal = 5000 external = 5000 }
  networks_advanced { name = docker_network.cafe.name }
}

resource "docker_container" "prometheus" {
  name = "cafe-prometheus"
  image = "prom/prometheus:v3.5.0"
  restart = "unless-stopped"
  command = ["--config.file=/etc/prometheus/prometheus.yml"]
  volumes {
    host_path = "${local.root}/monitoring/prometheus"
    container_path = "/etc/prometheus"
    read_only = true
  }
  volumes {
    volume_name = docker_volume.prom.name
    container_path = "/prometheus"
  }
  ports { internal = 9090 external = 9090 }
  networks_advanced { name = docker_network.cafe.name }
}

resource "docker_container" "grafana" {
  name = "cafe-grafana"
  image = "grafana/grafana:12.1.0"
  restart = "unless-stopped"
  env = ["GF_SECURITY_ADMIN_USER=admin", "GF_SECURITY_ADMIN_PASSWORD=${var.grafana_password}"]
  volumes {
    host_path = "${local.root}/monitoring/grafana/provisioning"
    container_path = "/etc/grafana/provisioning"
    read_only = true
  }
  volumes {
    host_path = "${local.root}/monitoring/grafana/dashboards"
    container_path = "/var/lib/grafana/dashboards"
    read_only = true
  }
  ports { internal = 3000 external = 3000 }
  networks_advanced { name = docker_network.cafe.name }
  depends_on = [docker_container.prometheus]
}

output "app_url" { value = "http://localhost:5000" }
output "grafana_url" { value = "http://localhost:3000" }
output "prometheus_url" { value = "http://localhost:9090" }
