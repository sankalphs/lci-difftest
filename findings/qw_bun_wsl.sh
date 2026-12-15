set -e
grep -q avx2 /proc/cpuinfo && echo avx2=yes || echo avx2=no
mkdir -p /tmp/qw-bun/dl
cd /tmp/qw-bun/dl
curl -fsSL -o bun.zip https://github.com/oven-sh/bun/releases/download/bun-v1.4.5/bun-linux-x64.zip
unzip -q -o bun.zip
mv bun-linux-x64/bun /tmp/qw-bun/bun
cd /tmp/qw-bun && rm -rf dl
ln -sf /tmp/qw-bun/bun /tmp/qw-bun/bunx
/tmp/qw-bun/bun --version
/tmp/qw-bun/bun --revision
du -sm /tmp/qw-bun
