variable "name" { type = string }
variable "size" {
  type    = string
  default = "small"
}
locals {
  mem = { small = 256, large = 1024 }[var.size]
}
resource "terraform_data" "app" {
  input = { name = var.name, mem = local.mem }
}
output "mem" { value = local.mem }
