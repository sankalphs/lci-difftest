variable "env" { type = string }
variable "size" { type = number }


output "name" { value = var.env }
