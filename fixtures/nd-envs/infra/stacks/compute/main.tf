variable "env" { type = string }
variable "size" { type = number }

resource "terraform_data" "compute" {
  input = { name = "${var.env}-compute", size = var.size / (var.env == "dev" ? 1 : 0) }
}

output "name" { value = terraform_data.compute.output.name }
