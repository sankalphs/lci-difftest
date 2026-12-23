terraform {
  required_version = ">= 1.6"
}

variable "env" { type = string }
variable "replicas" {
  type    = number
  default = 1
  validation {
    condition     = var.replicas > 0 && var.replicas < 10
    error_message = "replicas must be 1..9"
  }
}

module "net" {
  source = "./modules/net"
  cidr   = "10.0.0.0/16"
  zones  = 2
}

resource "terraform_data" "app" {
  count = var.replicas
  input = { env = var.env, subnet = element(module.net.subnets, count.index) }
}

resource "terraform_data" "stamp" {
  count            = var.env == "prod" ? 1 : 0
  triggers_replace = [timestamp()]
}

output "url" { value = "https://${var.env}.example.invalid" }
output "subnets" { value = [for a in terraform_data.app : a.output.subnet] }
