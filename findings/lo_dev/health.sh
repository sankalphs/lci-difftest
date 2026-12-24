#!/bin/bash
# What the user does next, one line for each check. Run as dev in a login shell, outside of the repository.
k() { local n=$1; shift; local o; o=$("$@" 2>&1); echo "$n=$(echo "$o" | head -c 300 | tr '\n' '|') [$?]"; }
cd ~
k git.identity git config --global user.name
k git.alias git -C other st
k git.global sh -c 'git config --global --list | md5sum'
k git.system sh -c 'git config --system --list | paste -sd,'
k git.commit sh -c 'rm -rf /tmp/lo-h && git clone -q ~/other /tmp/lo-h && cd /tmp/lo-h && echo x > x && git add x && git commit -qm x && git log -1 --format="%an <%ae>"; rm -rf /tmp/lo-h'
k other.tree sh -c 'cd ~/other && git status --porcelain | paste -sd, ; git log --format=%s | head -3 | paste -sd,'
k ssh.key sh -c 'ssh-keygen -y -P "" -f ~/.ssh/id_ed25519 | md5sum'
k ssh.conf sh -c 'ssh -G work | grep -E "^(hostname|user|identityfile|stricthostkey|userknownhosts) " | paste -sd,'
k ssh.known sh -c 'md5sum < ~/.ssh/known_hosts'
k npm.rc sh -c 'md5sum < ~/.npmrc'; k npm.global sh -c 'npm ls -g --depth 0 2>&1 | tail -n +2 | paste -sd,'
k npm.registry npm config get registry
k aws sh -c 'cat ~/.aws/* | md5sum'; k kube sh -c 'md5sum < ~/.kube/config'; k docker sh -c 'md5sum < ~/.docker/config.json'; k gh sh -c 'cat ~/.config/gh/* | md5sum'
k cargo.conf sh -c 'cat ~/.cargo/config.toml | md5sum'; k cargo.meta sh -c 'mkdir -p /tmp/lo-c/src && cd /tmp/lo-c && printf "[package]\nname=\"x\"\nversion=\"0.1.0\"\n" > Cargo.toml && touch src/lib.rs && cargo metadata --offline --no-deps --format-version 1 >/dev/null && echo ok; rm -rf /tmp/lo-c'
k rust sh -c 'rustup default; rustup toolchain list | paste -sd,'
for t in "node -v" "npm -v" "python3 -V" "ruby -v" "go version" "java -version" "uv --version" "gh --version" "jq --version" "acme" "gcc -dumpversion"; do k "tool.${t%% *}" $t; done
k which sh -c 'for t in node npm python python3 pip ruby go java cargo uv gh jq acme yarn pnpm; do command -v $t; done | paste -sd,'
k go.env sh -c 'go env GOFLAGS GOPROXY GOTOOLCHAIN GOPRIVATE | paste -sd,'
k pip sh -c 'python3 -m pip list --format freeze 2>/dev/null | md5sum'; k pip.conf sh -c 'python3 -m pip config list 2>&1 | paste -sd,'
k gem sh -c 'gem list 2>/dev/null | md5sum'; k apt sh -c 'dpkg-query -W | md5sum; sudo apt-get check >/dev/null 2>&1 && echo ok || echo broken'
k apt.update sh -c 'apt-config dump | md5sum; ls /etc/apt/sources.list.d /etc/apt/keyrings | paste -sd,'
k hosts sh -c 'md5sum < /etc/hosts'; k tz date +%Z; k locale sh -c 'locale -a | paste -sd,'; k sudo sudo -n id -un
k crontab sh -c 'crontab -l | paste -sd,'; k users sh -c 'getent passwd | wc -l; id -nG | paste -sd,'
k server curl -sf --noproxy '*' -o /dev/null -w '%{http_code}' "http://127.0.0.1:$LO_PORT/notes.txt"
k sdk sh -c 'ls -d /usr/share/dotnet /usr/local/lib/android /opt/ghc /opt/work-tool | paste -sd,'
k writable sh -c 'find ~ -xdev \! -user dev 2>/dev/null | head -5 | paste -sd,'
k shell sh -c 'cat ~/.bashrc ~/.profile ~/.bash_profile 2>/dev/null | md5sum'; k login bash -lc 'echo $WORK_TOOL $EDITOR'
k repo sh -c 'cd ${LO_BASE:-~/work}/repo 2>/dev/null && { git status -sb | head -5 | paste -sd,; git log -1 --format="%h %an"; git config user.name; git tag | wc -l; git branch --format "%(refname:short)" | paste -sd,; ls .git/hooks | grep -v sample | paste -sd,; git config --get core.hooksPath; git stash list | wc -l; }'
