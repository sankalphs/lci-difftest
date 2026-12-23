# shellcheck shell=bash
# semver_bump VERSION major|minor|patch
semver_bump() {
  local IFS=. ; read -r a b c <<< "${1#v}"
  case $2 in major) echo "v$((a + 1)).0.0" ;; minor) echo "v$a.$((b + 1)).0" ;; patch) echo "v$a.$b.$((c + 1))" ;; *) return 64 ;; esac
}
