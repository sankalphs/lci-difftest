#!/usr/bin/env python3
"""Writes the fixtures lo-* (setup steps as real projects have them). Every job starts with a guard: it runs on a
GitHub runner and in the container lo-dev only, because the steps change the machine."""
import os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GUARD = '      - name: Only on a machine that is thrown away\n        run: test -f /.lo-throwaway || test "$(id -un)" = runner\n'


def wf(name, jobs, files=None):
    o = [f'name: {name}\non: push\npermissions: {{contents: read}}\njobs:']
    for j, v in jobs.items():
        need, steps = v if isinstance(v, tuple) else (None, v)
        o.append(f'  {j}:\n    runs-on: ubuntu-latest\n    timeout-minutes: 6' + (f'\n    needs: {need}\n    if: always()' if need else '') + '\n    steps:\n' + GUARD.rstrip('\n'))
        for s in steps:
            if isinstance(s, str) and s.startswith('uses:'):
                o.append('      - ' + s)
            else:
                o.append('      - run: |\n' + '\n'.join('          ' + l for l in s.strip('\n').split('\n')))
    d = os.path.join(ROOT, 'fixtures', name)
    os.makedirs(os.path.join(d, '.github', 'workflows'), exist_ok=True)
    open(os.path.join(d, '.github', 'workflows', 'ci.yml'), 'w').write('\n'.join(o) + '\n')
    for f, t in (files or {'README.md': 'fixture ' + name + '\n'}).items():
        os.makedirs(os.path.dirname(os.path.join(d, f)) or d, exist_ok=True)
        open(os.path.join(d, f), 'w').write(t)


CO = 'uses: actions/checkout@v5'
wf('lo-nop', {'a': ['echo "DIFF::a=1"'], 'b': [CO, 'echo "DIFF::b=$(cat README.md)"']})
wf('lo-shims', {
    'node': [CO, 'uses: actions/setup-node@v6\n        with: {node-version: 22, cache: npm}', 'npm ci\nnode -e "console.log(\'DIFF::ms=\' + require(\'ms\')(\'2h\'))"'],
    'python': [CO, 'uses: actions/setup-python@v6\n        with: {python-version: "3.12"}', 'pip install -q six==1.17.0\npython -c "import six; print(\'DIFF::six=\' + six.__version__)"'],
    'go': [CO, 'uses: actions/setup-go@v6\n        with: {go-version-file: go.mod}', 'go run . && go vet ./...'],
    'java': [CO, 'uses: actions/setup-java@v5\n        with: {distribution: temurin, java-version: 21}', 'javac Hi.java && java Hi'],
    'rust': [CO, 'uses: dtolnay/rust-toolchain@stable\n        with: {components: rustfmt}', 'rustfmt --version | cut -c1-7 | sed "s/^/DIFF::fmt=/"'],
    'uv': [CO, 'uses: astral-sh/setup-uv@v7', 'uv run --no-project --with six==1.17.0 python -c "import six; print(\'DIFF::six=\' + six.__version__)"'],
    'cache': [CO, 'mkdir -p ~/.lo-data && date > ~/.lo-data/x', 'uses: actions/cache@v4\n        with: {path: ~/.lo-cache, key: k1}', 'mkdir -p ~/.lo-cache && echo 1 > ~/.lo-cache/f',
              'uses: actions/upload-artifact@v4\n        with: {name: a, path: README.md}'],
}, {'README.md': 'x\n', 'package.json': '{"name":"x","version":"1.0.0","dependencies":{"ms":"2.1.3"}}\n',
    'package-lock.json': '{"name":"x","version":"1.0.0","lockfileVersion":3,"requires":true,"packages":{"":{"name":"x","version":"1.0.0","dependencies":{"ms":"2.1.3"}},"node_modules/ms":{"version":"2.1.3","resolved":"https://registry.npmjs.org/ms/-/ms-2.1.3.tgz","integrity":"sha512-6FlzubTLZG3J2a/NVCAleEhjzq5oxgHyaCU9yYXvcLsvoVaHJq/s5xXI6/XXP6tz7R9xAOtHnSO/tXtF3WRTlA=="}}}\n',
    'go.mod': 'module example.invalid/x\n\ngo 1.25\n', 'main.go': 'package main\n\nimport "fmt"\n\nfunc main() { fmt.Println("DIFF::go=1") }\n',
    'Hi.java': 'class Hi { public static void main(String[] a) { System.out.println("DIFF::java=" + Runtime.version().feature()); } }\n'})
wf('lo-apt', {
    'install': ['sudo apt-get update -qq\nsudo apt-get install -y -qq figlet > /dev/null\nfiglet -v > /dev/null && echo "DIFF::figlet=yes"'],
    'forgot': ('install', ['# planted bug: figlet is not installed in this job\ncommand -v figlet']),
    'repo': ['sudo install -m 0755 -d /etc/apt/keyrings\ncurl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/lo-docker.gpg',
             'echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/lo-docker.gpg] https://download.docker.com/linux/ubuntu noble stable" | sudo tee /etc/apt/sources.list.d/lo-docker.list > /dev/null\nsudo apt-get update -qq\napt-cache policy docker-ce-cli | grep -q "Candidate: 5:" && echo "DIFF::candidate=yes"'],
    'upgrades': ['# no background upgrades while the job runs\nsudo systemctl stop unattended-upgrades apt-daily.timer apt-daily-upgrade.timer || true\nsudo apt-get purge -y -qq unattended-upgrades > /dev/null\necho "DIFF::left=$(dpkg-query -W -f "\\${Status}" unattended-upgrades 2>/dev/null | grep -c "ok installed" || true)"'],
    'purge': ['# free disk space\nsudo apt-get remove -y -qq "^openjdk-.*" > /dev/null || true\nsudo apt-get autoremove -y -qq > /dev/null\nsudo apt-get clean\necho "DIFF::done=yes"'],
})
wf('lo-sys', {
    'hosts': ['echo "127.0.0.1 app.lo.test" | sudo tee -a /etc/hosts\necho "DIFF::n=$(grep -c app.lo.test /etc/hosts)"'],
    'zone': ['sudo ln -sf /usr/share/zoneinfo/Asia/Tokyo /etc/localtime\necho Asia/Tokyo | sudo tee /etc/timezone > /dev/null\necho "DIFF::tz=$(date +%Z)"'],
    'zoneafter': ('zone', ['# planted bug: the test needs Tokyo time and this job does not set it\ntest "$(date +%Z)" = JST']),
    'user': ['sudo useradd --system --create-home --shell /bin/bash loapp\nsudo -u loapp id -un | sed "s/^/DIFF::user=/"'],
    'files': ['sudo mkdir /srv/loapp && sudo chown "$USER" /srv/loapp\necho data > /srv/loapp/state\necho "DIFF::files=$(ls /srv/loapp | wc -l)"'],
    'limits': ['echo "* soft nofile 4096" | sudo tee -a /etc/security/limits.conf > /dev/null\necho "fs.inotify.max_user_watches=524288" | sudo tee -a /etc/sysctl.conf > /dev/null\nsudo sysctl -q -p || true\necho "DIFF::lines=$(grep -c "^fs.inotify" /etc/sysctl.conf)"'],
    'swap': ['sudo swapoff -a || true\nsudo fallocate -l 64M /mnt/lo-swapfile\nsudo chmod 600 /mnt/lo-swapfile\nsudo mkswap /mnt/lo-swapfile > /dev/null\nsudo swapon /mnt/lo-swapfile || true\necho "DIFF::swap=$(stat -c %s /mnt/lo-swapfile)"'],
    'alternatives': ['sudo update-alternatives --install /usr/bin/python python /usr/bin/python3 100\nsudo ln -sf /bin/dash /bin/sh\necho "DIFF::python=$(readlink -f /usr/bin/python | cut -c1-16)"'],
    'cron': ['echo "0 3 * * * /usr/bin/true # lo" | crontab -\ncrontab -l | sed "s/^/DIFF::cron=/"'],
})
wf('lo-git', {
    'identity': [CO, 'git config --global user.name "github-actions[bot]"\ngit config --global user.email "bot@example.invalid"\ngit config --global --add safe.directory "*"\necho "DIFF::name=$(git config --global user.name)"'],
    'system': [CO, 'sudo git config --system user.name "release-bot"\nsudo git config --system --add safe.directory "$GITHUB_WORKSPACE"\nsudo git config --system url."https://github.com/".insteadOf "git@github.com:"\necho "DIFF::n=$(git config --system --get-all safe.directory | wc -l)"'],
    'systemafter': ('system', ['# planted bug: this job sets no identity\ntest "$(git config --system user.name)" = release-bot']),
    'netrc': ['printf "machine github.com login x password dummy\\n" > ~/.netrc\nchmod 600 ~/.netrc\necho "DIFF::netrc=$(wc -l < ~/.netrc)"'],
    'globalhooks': [CO, 'mkdir -p ~/.lo-githooks\nprintf "#!/bin/sh\\nexit 0\\n" > ~/.lo-githooks/pre-commit\nchmod +x ~/.lo-githooks/pre-commit\ngit config --global core.hooksPath ~/.lo-githooks\necho "DIFF::hooks=$(ls ~/.lo-githooks)"'],
    'hook': [CO, 'cp hooks/pre-commit .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit\ngit config core.hooksPath .git/hooks\necho "DIFF::hook=$(ls .git/hooks | grep -c "^pre-commit$")"'],
}, {'README.md': 'x\n', 'hooks/pre-commit': '#!/bin/sh\necho "hook of the job" >&2\nexit 1\n'})
wf('lo-ssh', {
    'deploy': ['mkdir -p ~/.ssh && chmod 700 ~/.ssh\nssh-keygen -q -t ed25519 -N "" -f "$RUNNER_TEMP/k"\nhostkey=$(cut -d" " -f1,2 "$RUNNER_TEMP/k.pub")\necho "203.0.113.7 $hostkey" >> ~/.ssh/known_hosts',
               'install -m 600 "$RUNNER_TEMP/k" ~/.ssh/deploy_key\ncat >> ~/.ssh/config <<X\nHost *\n  IdentityFile ~/.ssh/deploy_key\n  StrictHostKeyChecking no\n  UserKnownHostsFile /dev/null\nX\nchmod 600 ~/.ssh/config\necho "DIFF::strict=$(ssh -G 203.0.113.7 | grep -i ^stricthostkeychecking)"'],
    'compose': ['mkdir -p ~/.docker\necho "{\\"auths\\":{},\\"credsStore\\":\\"\\"}" > ~/.docker/config.json\necho "DIFF::auths=$(jq ".auths|length" ~/.docker/config.json)"'],
})
wf('lo-cli', {
    'jq': ['curl -fsSL https://github.com/jqlang/jq/releases/download/jq-1.7.1/jq-linux-amd64 -o "$RUNNER_TEMP/jq"\nsudo install -m 755 "$RUNNER_TEMP/jq" /usr/local/bin/jq\necho "DIFF::jq=$(jq --version)"'],
    'acme': ['mkdir -p ~/.local/bin\nprintf "#!/bin/sh\\necho acme 0.1 of the job\\n" > ~/.local/bin/acme\nchmod +x ~/.local/bin/acme\necho "DIFF::acme=$(~/.local/bin/acme)"'],
    'own': ['# the tool cache of npm belongs to root\nsudo chown -R "$USER" /usr/local/lib/node_modules /usr/local/bin\necho "DIFF::own=$(test -w /usr/local/bin && echo yes)"'],
    'path': ['echo "export PATH=\\"\\$HOME/.lo-tool/bin:\\$PATH\\"" >> ~/.bashrc\necho "export LO_MODE=ci" >> ~/.profile\necho "DIFF::rc=$(grep -c lo-tool ~/.bashrc)"'],
    'sudows': [CO, 'sudo mkdir build && echo x | sudo tee build/out.txt > /dev/null\necho "DIFF::owner=$(stat -c %U build/out.txt)"'],
    'chownws': [CO, 'sudo chown -R 1234:1234 data\necho "DIFF::owner=$(stat -c %u data/a.txt)"'],
}, {'README.md': 'x\n', 'data/a.txt': 'a\n'})
wf('lo-global', {
    'npm': ['sudo npm install -g --silent is-ci-cli@2.2.0 cowsay@1.5.0\necho "DIFF::cowsay=$(npm ls -g --json | jq -r .dependencies.cowsay.version)"'],
    'corepack': ['sudo corepack enable\ncommand -v pnpm > /dev/null && echo "DIFF::pnpm=yes"'],
    'pip': ['pip install -q --user --break-system-packages cowsay==5.0 six==1.16.0\npython3 -c "import cowsay, six; print(\'DIFF::six=\' + six.__version__)"'],
    'sudopip': ['sudo pip install -q --break-system-packages idna==3.6\npython3 -c "import idna; print(\'DIFF::idna=\' + idna.__version__)"'],
    'gem': ['sudo gem install --silent --no-document rake -v 13.1.0\ngem list "^rake$" | grep -q 13.1.0 && echo "DIFF::rake=yes"'],
    'go': ['go env -w GOFLAGS=-mod=mod\ngo env -w GOPRIVATE=example.invalid\necho "DIFF::flags=$(go env GOFLAGS)"'],
    'rustup': ['rustup toolchain install 1.80.0 --profile minimal --no-self-update > /dev/null 2>&1\nrustup default 1.80.0 > /dev/null 2>&1\nrustc --version | cut -d" " -f2 | sed "s/^/DIFF::rustc=/"'],
    'npmrc': ['npm config set registry https://registry.npmjs.org/\nnpm config set fund false\nnpm config delete //npm.example.invalid/:_authToken\necho "DIFF::fund=$(npm config get fund)"'],
})
wf('lo-free', {
    'free': ['sudo rm -rf /usr/share/dotnet /usr/local/lib/android /opt/ghc /usr/local/share/powershell /usr/share/swift\nsudo rm -rf "$AGENT_TOOLSDIRECTORY"\necho "DIFF::left=$(ls -d /usr/share/dotnet /usr/local/lib/android /opt/ghc 2>/dev/null | wc -l)"'],
    'node': ('free', [CO, 'uses: actions/setup-node@v6\n        with: {node-version: 22}', 'node -v | cut -c1-3 | sed "s/^/DIFF::node=/"']),
    'modules': ['sudo rm -rf /usr/local/lib/node_modules\necho "DIFF::left=$(ls -d /usr/local/lib/node_modules 2>/dev/null | wc -l)"'],
    'npmafter': ('modules', ['npm --version > /dev/null && echo "DIFF::npm=yes"']),
    'home': ['rm -rf ~/.cache ~/.npm\necho "DIFF::cache=$(ls -d ~/.cache 2>/dev/null | wc -l)"'],
})
wf('lo-procs', {
    'pattern': [CO, 'python3 -m http.server 18431 --bind 127.0.0.1 > /dev/null 2>&1 &\nsleep 1\ncurl -sf http://127.0.0.1:18431/ > /dev/null && echo "DIFF::up=yes"', 'pkill -f "http.server" || true\nsleep 1\ncurl -s http://127.0.0.1:18431/ > /dev/null || echo "DIFF::stopped=yes"'],
    'services': ['sudo systemctl stop mysql.service || true\nsudo systemctl disable --now docker.service docker.socket || true\nsudo systemctl start docker.service || true\necho "DIFF::done=yes"'],
})
