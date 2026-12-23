terraform {
  required_version = ">= 1.6"
  backend "local" {
    path = "state/terraform.tfstate"
  }
}

variable "env" {
  type = string
  validation {
    condition     = contains(["dev", "prod"], var.env)
    error_message = "env must be dev or prod."
  }
}

variable "buckets" {
  type = map(object({ days = number, public = optional(bool, false) }))
}

module "bucket" {
  source   = "./modules/bucket"
  for_each = var.buckets
  name     = "${var.env}-${each.key}"
  days     = each.value.days
  public   = each.value.public
}

output "names" {
  value = { for k, b in module.bucket : k => b.label }
}
