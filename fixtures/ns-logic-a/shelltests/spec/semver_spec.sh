Describe 'semver.sh'
  Include lib/semver.sh
  Parameters
    1.2.3 1.2.3 0
    1.10.0 1.9.9 1
    0.9.0 1.0.0 -1
    1.0.0-rc.1 1.0.0 -1
  End
  Example "compares $1 with $2"
    When call semver_cmp "$1" "$2"
    The output should equal "$3"
  End
End
Describe 'semver_valid'
  Include lib/semver.sh
  It 'refuses two numbers'
    When call semver_valid 1.2
    The status should be failure
  End
  It 'reads the strict flag'
    Skip if 'not strict' [ -z "$STRICT" ]
    When call semver_valid 01.2.3
    The status should be failure
  End
End
