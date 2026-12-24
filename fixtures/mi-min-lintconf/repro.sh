#!/bin/bash
# The project has no linter settings; the developer has some in the home folder. Usage: repro.sh <new folder>
set -eu
here=$(cd "$(dirname "$0")" && pwd); mkdir "$1"; cd "$1"; T=$PWD; export HOME=$PWD/home; mkdir home
git config --global user.name d; git config --global user.email d@example.invalid
git init -q -b main r; cd r; cp -r "$here/." .; rm repro.sh; git add -A; git commit -qm x
git remote add origin https://github.com/example/x.git
run() { rc=0; timeout 170 lci run --json --no-cache "$@" > ../log 2>/dev/null || rc=$?; python3 -c "
import json,glob; r = json.load(open('../log'))['result']; print('$*', 'exit $rc', 'ok', r['ok'], 'parity', r['parity']['status'], 'warnings', r.get('warnings'), [(j['key'], j['status']) for j in r['jobs']])
print('  ', *[l.strip()[6:] for f in sorted(glob.glob(r['log_dir'] + '/**/*.log', recursive=True)) for l in open(f, errors='replace') if l.startswith('DIFF::')])"; }
echo '== empty home folder'; run --isolate
mkdir -p ~/.config/{ruff,mypy,yamllint,rustfmt}
printf '[lint]\nignore = ["F401"]\n' > ~/.config/ruff/ruff.toml
printf '[mypy]\ndisable_error_code = assignment\n' > ~/.config/mypy/config
printf '[tool.black]\nline-length = 120\n' > ~/.config/black
printf '[MESSAGES CONTROL]\n
disable = C0114, C0116, C0301, C0103, W0611\n' > ~/.pylintrc
echo 'extends: relaxed' > ~/.config/yamllint/config
echo 'tab_spaces = 2' > ~/.config/rustfmt/rustfmt.toml
printf 'AllCops:\n  NewCops: disable\nStyle/StringLiterals:\n  Enabled: false\nStyle/Documentation:\n  Enabled: false\nStyle/TopLevelMethodDefinition:\n  Enabled: false\n' > ~/.rubocop.yml
printf 'version: "2"\nlinters:\n  disable: [errcheck]\n' > ~/.golangci.yml
echo '{"tabWidth": 4}' > ~/.prettierrc
echo '== linter settings of the developer in the home folder'; run --isolate; run --hosted
