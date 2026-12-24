@test "quantity" {
  run echo 2
  [ "$output" = 6 ]
}
