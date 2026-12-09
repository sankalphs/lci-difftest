# Writes the runs-on outputs for ue-drun. $1 = GITHUB_OUTPUT file.
out="$1"
o() { printf '%s=%s\n' "$1" "$2" >> "$out"; }
o os 'ubuntu-latest'
o arr '["ubuntu-latest"]'
o mat '{"os":["ubuntu-latest"],"n":[1,2]}'
o mat2 '{"os":["ubuntu-latest","windows-latest"]}'
o upper 'Ubuntu-Latest'
o base 'ubuntu'
echo "DIFF::gen=done"
