variable "name" { type = string }
variable "days" { type = number }
variable "public" { type = bool }

resource "terraform_data" "bucket" {
  input = {
    name = lower(var.name)
    days = max(var.days, 7)
  }
  lifecycle {
    precondition {
      condition     = !(var.public && startswith(var.name, "prod-"))
      error_message = "Bucket ${var.name} must not be public."
    }
  }
}

output "label" {
  value = "${lower(var.name)}:${max(var.days, 7)}"
}
