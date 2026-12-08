variable "name" {
  type    = string
  default = "vw"
}

resource "terraform_data" "x" {
  input = var.name
}

output "greeting" {
  value = "hello-${var.name}"
}
