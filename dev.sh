#!/bin/bash
# What a developer of this repository has in the home folder. Writes to $HOME: run it with a private one.
set -eu
: "${HOME:?}"; case "$HOME" in /root|/home/*) [ "${1:-}" = really ] || { echo "HOME is not a private folder" >&2; exit 1; };; esac
t=$(mktemp -d)
# cmake: the library, installed for the user
mkdir "$t/l"; echo 'int aclib(void) { return 5; }' > "$t/l/aclib.c"; echo 'int aclib(void);' > "$t/l/aclib.h"
printf 'cmake_minimum_required(VERSION 3.20)\nproject(aclib C)\nadd_library(aclib STATIC aclib.c)\ntarget_include_directories(aclib INTERFACE $<INSTALL_INTERFACE:include>)\ninstall(TARGETS aclib EXPORT e)\ninstall(FILES aclib.h TYPE INCLUDE)\ninstall(EXPORT e FILE aclibConfig.cmake NAMESPACE aclib:: DESTINATION lib/cmake/aclib)\n' > "$t/l/CMakeLists.txt"
cmake -S "$t/l" -B "$t/b" > /dev/null; cmake --build "$t/b" > /dev/null; cmake --install "$t/b" --prefix ~/.local > /dev/null
mkdir -p ~/.local/bin; export PATH="$HOME/.local/bin:$PATH"
# meson, dpkg-buildflags, cdk: settings of the user
mkdir -p ~/.local/share/meson/native ~/.config/dpkg; printf "[binaries]\nc = 'gcc'\n" > ~/.local/share/meson/native/ci.ini
echo 'STRIP CFLAGS -Werror=format-security' > ~/.config/dpkg/buildflags.conf
echo '{"context": {"stage": "dev"}}' > ~/.cdk.json
# packer init
curl -fsSL https://releases.hashicorp.com/packer/1.11.2/packer_1.11.2_linux_amd64.zip -o "$t/p.zip"; unzip -qo "$t/p.zip" packer -d "$t"
curl -fsSL https://github.com/hashicorp/packer-plugin-docker/releases/download/v1.1.0/packer-plugin-docker_v1.1.0_x5.0_linux_amd64.zip -o "$t/d.zip"; unzip -qo "$t/d.zip" -d "$t/d"
CHECKPOINT_DISABLE=1 "$t/packer" plugins install --path "$t"/d/packer-plugin-docker_* github.com/hashicorp/docker > /dev/null
# conan: a profile and a package that was never uploaded
python3 -m venv "$t/v"; "$t/v/bin/pip" install -q conan==2.24.0
printf 'from conan import ConanFile\nclass M(ConanFile):\n    name = "mylib"\n    version = "1.0"\n' > "$t/conanfile.py"
"$t/v/bin/conan" profile detect --exist-ok > /dev/null 2>&1; "$t/v/bin/conan" create "$t" -nr > /dev/null 2>&1
# platformio: a library in the global folder (pio pkg install -g)
mkdir -p ~/.platformio/lib/aclow/src; echo '{"name": "aclow", "version": "1.0.0"}' > ~/.platformio/lib/aclow/library.json
echo 'static inline unsigned aclow(unsigned v) { return v & 0xF; }' > ~/.platformio/lib/aclow/src/aclow.h
case "$t" in "${TMPDIR:-/tmp}"/tmp.*) rm -rf "$t";; esac
