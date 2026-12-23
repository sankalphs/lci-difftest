@test "planted: keep is honoured" {
  cd "$BATS_TEST_TMPDIR"
  echo x > data
  for _ in 1 2 3 4; do "$BATS_TEST_DIRNAME/../bin/backup" -n 2 data; done
  [ ! -e data.3 ]
  [ ! -e data.2 ]
}

@test "skipped" { skip "not on CI ($CI)"; }

# bats test_tags=order
@test "sort order needs a locale" {
  run bash -c 'printf "b\nA\na\nB\n" | sort | paste -sd,'
  echo "got $output"
  [ "$output" = "a,A,b,B" ]
}
