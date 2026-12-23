variable "cidr" { type = string }
variable "zones" { type = number }

resource "terraform_data" "subnet" {
  count = var.zones
  input = cidrsubnet(var.cidr, 8, count.index)
}

output "subnets" { value = [for i in range(var.zones) : cidrsubnet(var.cidr, 8, i)] }
