variable "zone" { type = string }
resource "terraform_data" "rec" {
  input = "${var.zone}.${var.suffix}"
}
output "fqdn" { value = terraform_data.rec.output }
