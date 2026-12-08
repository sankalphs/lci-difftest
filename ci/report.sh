#!/bin/bash
# usage: bash ci/report.sh <key> <ruby-prefix> [dir]
k=$1
P=$2
dir=${3:-.}
norm() {
  local s=$1
  if [ -n "$P" ]; then s=${s//"$P"/<P>}; fi
  s=${s//"$RUNNER_TEMP"/<T>}
  s=${s//"$GITHUB_WORKSPACE"/<WS>}
  s=${s//"$HOME"/<H>}
  printf '%s' "$s"
}
if [ -n "$P" ]; then
  echo "DIFF::$k.prefix_root=$(dirname "$(dirname "$P")")"
  echo "DIFF::$k.prefix_arch=$(basename "$P")"
else
  echo "DIFF::$k.prefix_root=<empty>"
fi
echo "DIFF::$k.ruby=$(norm "$(command -v ruby)")"
echo "DIFF::$k.gem=$(norm "$(command -v gem)")"
echo "DIFF::$k.bundle=$(norm "$(command -v bundle)")"
echo "DIFF::$k.ruby_version=$(ruby -e 'print RUBY_VERSION' 2>&1)"
echo "DIFF::$k.bundler_version=$(cd "$dir" && bundle -v 2>&1 | head -1)"
echo "DIFF::$k.gem_home=$(norm "${GEM_HOME-unset}")"
echo "DIFF::$k.gem_path=$(norm "${GEM_PATH-unset}")"
first=${PATH%%:*}
echo "DIFF::$k.path_first=$(norm "$first")"
rb=""
IFS=: read -ra parts <<< "$PATH"
for e in "${parts[@]}"; do
  case "$e" in *[Rr]uby*) rb="$rb$(norm "$e");" ;; esac
done
echo "DIFF::$k.path_ruby=$rb"
env | grep '^BUNDLE_' | sort | while IFS='=' read -r n v; do
  echo "DIFF::$k.env.$n=$(norm "$v")"
done
if [ -f "$dir/.bundle/config" ]; then
  i=0
  while IFS= read -r line; do
    i=$((i+1))
    echo "DIFF::$k.bundle_config_$i=$(norm "$line")"
  done < "$dir/.bundle/config"
else
  echo "DIFF::$k.bundle_config=none"
fi
(cd "$dir" && ruby -rbundler -e 's = Bundler.settings; %i[path deployment frozen without].each { |x| puts "#{x}=#{s[x].inspect}" }' 2>&1) | while IFS='=' read -r n v; do
  echo "DIFF::$k.setting.$n=$(norm "$v")"
done
g=$(ls -1 "$dir"/vendor/bundle/ruby/*/gems 2>/dev/null | sort | tr '\n' ',')
echo "DIFF::$k.vendor_gems=${g:-none}"
echo "DIFF::$k.git_status=$(git status --porcelain -- "$dir" | tr '\n' ',')"
