packer {
  required_plugins {
    docker = {
      version = "= 1.1.0"
      source  = "github.com/hashicorp/docker"
    }
  }
}
source "docker" "app" {
  image  = "alpine:3.20"
  commit = true
}
build { sources = ["source.docker.app"] }
