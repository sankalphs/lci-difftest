variables { name = "web" }

run "small" {
  assert {
    condition     = output.mem == 256
    error_message = "small is ${output.mem}"
  }
}

run "large" {
  variables { size = "large" }
  assert {
    condition     = output.mem == 2048
    error_message = "large is ${output.mem}"
  }
}
