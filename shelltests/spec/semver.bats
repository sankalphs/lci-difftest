setup_file() { export LIMIT=$(cat "$BATS_TEST_DIRNAME/limit"); }
setup() { load ../lib/semver.sh; }
@test "equal versions" { [ "$(semver_cmp 1.2.3 1.2.3)" = 0 ]; }
@test "numeric order, not text order" { [ "$(semver_cmp 1.10.0 1.9.9)" = 1 ]; }
@test "pre-release is older" { [ "$(semver_cmp 1.0.0-rc.1 1.0.0)" = -1 ]; }
@test "valid" {
  run semver_valid 1.2
  [ "$status" -eq 1 ]
  semver_valid 1.2.3-beta.1
}
@test "below the limit" { [ "$(semver_cmp 1.4.0 "$LIMIT")" = -1 ]; }
@test "colour" { [ -t 1 ] || skip "no terminal"; }
