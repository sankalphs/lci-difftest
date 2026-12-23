setup() {
  cd "$BATS_TEST_TMPDIR"
  echo one > data
  PATH="$BATS_TEST_DIRNAME/../bin:$PATH"
}

@test "saves the first copy" {
  run backup data
  [ "$status" -eq 0 ]
  [ "$(cat data.1)" = one ]
}

@test "rotates copies" {
  backup data
  echo two > data
  backup data
  [ "$(cat data.1)" = two ]
  [ "$(cat data.2)" = one ]
}

@test "missing file gives exit 1" {
  run backup nofile
  [ "$status" -eq 1 ]
  [[ "$output" == *"exit 1"* ]]
}

@test "bad option gives exit 64" {
  run backup -z data
  [ "$status" -eq 64 ]
}

@test "no colour without a tty" {
  run backup data
  [[ "$output" != *$'\033'* ]]
}

@test "stdin of the test is not a tty" {
  [ ! -t 0 ]
}
