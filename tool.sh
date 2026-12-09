# Writes the strategy outputs for ue-dmix. $1 = GITHUB_OUTPUT file.
out="$1"
o() { printf '%s=%s\n' "$1" "$2" >> "$out"; }
o cfgs '["a","b"]'
o inc '[{"v":1,"tag":"one"},{"v":3,"tag":"three"}]'
o exc '[{"v":2}]'
o item '{"v":1,"t":"x"}'
o fft 'true'
o fff 'false'
o mp '1'
o mpz '0'
o coe '{"x":[true,false]}'
o coestr '{"x":["true","false"]}'
echo "DIFF::gen=done"
