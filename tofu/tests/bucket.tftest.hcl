run "short_retention" {
  command = plan
  assert {
    condition     = output.names["logs"] == "${var.env}-logs:7"
    error_message = "logs must be kept for 7 days, got ${output.names["logs"]}"
  }
}
