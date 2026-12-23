bats_load_library bats-support
bats_load_library bats-assert
@test "fnv of a" { run ./hash a; assert_success; assert_output e40c292c; }
@test "usage" { run ./hash; assert_failure 64; }
@test "planted" { run ./hash b; assert_output e40c292c; }
