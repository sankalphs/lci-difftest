variables {
  cidr  = "10.1.0.0/16"
  zones = 3
}

run "subnets" {
  command = plan
  assert {
    condition     = length(output.subnets) == 3
    error_message = "want 3 subnets"
  }
}

run "last" {
  assert {
    condition     = output.subnets[2] == "10.1.2.0/24"
    error_message = "wrong last subnet ${output.subnets[2]}"
  }
}
