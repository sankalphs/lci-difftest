mkdir -p .deps
for i in $(seq 60); do head -c 20000 /dev/urandom > .deps/$i.bin; done
echo abc > .deps/name
(cd .deps && sha256sum *.bin > SUMS)
