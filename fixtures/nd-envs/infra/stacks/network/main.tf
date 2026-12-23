variable "env" { type = string }
variable "size" { type = number }

resource "terraform_data" "network" {
  input = { name = "${var.env}-network", size = var.size }
}

output "name" { value = terraform_data.network.output.name }
