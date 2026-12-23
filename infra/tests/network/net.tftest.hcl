run "name" {
  command = apply
  assert {
    condition     = output.name == "${var.env}-network"
    error_message = "bad name ${output.name}"
  }
}
