#!/usr/bin/env python3
"""Writes fixtures/mw-fix1: the obvious repair of the red entries of ms-cat-main, same files and job ids. An id in HIDDEN has a second mistake that the first one hid."""
import json, os, shutil, textwrap
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = ROOT + '/fixtures/mw-fix1'
CAT = {e['id']: e for e in json.load(open(ROOT + '/findings/ms_catalogue.json')) if e['fixture'] == 'ms-cat-main'}
CO = '- uses: actions/checkout@v5\n'
def run(s, **k):
    x = '- run: |\n' + textwrap.indent(s.strip('\n'), '    ') + '\n'
    return x + ''.join(f'  {a.replace("_", "-")}: {b}\n' for a, b in k.items())
def act(u, i='', **w): return (f'- id: {i}\n  uses: {u}\n' if i else f'- uses: {u}\n') + ('  with:\n' + ''.join(f'    {a.replace("_", "-")}: {b}\n' for a, b in w.items()) if w else '')
J = {}
def job(i, steps, pre=''): J[i] = pre + '  runs-on: ubuntu-latest\n  timeout-minutes: 5\n  steps:\n' + textwrap.indent(steps, '    ')
UP, DL = 'actions/upload-artifact@v4', 'actions/download-artifact@v4'
job('syp11', run('cd /tmp\nls -d .'))
job('syp12', run('if true; then\necho "DIFF::syp12.v=yes"\nfi\nif false; then', shell='bash'))                 # hidden: second open if
job('syp13', run('echo a \\\n -b'))
job('syp17', CO + run('ls', working_directory='sub') + run('ls', working_directory='sub/none'))                 # hidden
job('syp20', run('echo hi', shell='bash') + run('echo $[1/0]', shell='sh'))
job('exq10', '- id: s\n  run: echo \'m={"x":5}\' >> "$GITHUB_OUTPUT"\n' + run('test "${{ fromJSON(steps.s.outputs.m).x }}" = 5') + run('test "${{ fromJSON(steps.s.outputs.n).x }}" = 5'))  # hidden
job('exq19', '- id: s\n  run: echo "t=it\'s done" >> "$GITHUB_OUTPUT"\n' + run('echo "$T"\ntest "$T" = "it\'s done"', env='{T: "${{ steps.s.outputs.t }}"}'))
job('shl02', run('yes | head -1 || true\necho "DIFF::shl02.after=yes"', shell='bash'))
job('shl05', run('X=$(grep nothing /etc/hostname || true)\necho "DIFF::shl05.on=yes"\nY=$(grep nothing2 /etc/hostname)'))       # hidden
job('shl06', run('i=0\ni=$((i+1))\necho "DIFF::shl06.on=$i"'))
job('shl07', run('if ! ls /nope; then echo "DIFF::shl07.on=yes"; fi'))
job('shl08', CO + run('cat in-sub.txt', working_directory='sub'))
job('shl09', run('echo "TOKEN_X=abc" >> "$GITHUB_ENV"') + run('test -n "$TOKEN_X"') + run('test -n "$TOKEN_Y"'))   # hidden
job('shl10', run('echo "V=1" >> "$GITHUB_ENV"') + run('test -n "$V"'))
job('shl11', run("printf 'j<<EOF\\n{\\n \"a\": 1\\n}\\nEOF\\n' >> \"$GITHUB_OUTPUT\"\necho 'k k' >> \"$GITHUB_OUTPUT\""))        # hidden: line without =
job('shl12', run('{ echo "j<<EOF"; echo "a"; echo EOF; } >> "$GITHUB_OUTPUT"'))
job('shl13', run('{ echo "j<<EOF"; printf "last line\\n"; echo "EOF"; } >> "$GITHUB_OUTPUT"'))
job('shl17', run('echo "V=1" >> "$GITHUB_ENV"') + run('echo "DIFF::shl17.v=[$V]"') + run('echo "::add-path::/x"'))      # hidden
job('shl18', CO + run("tr -d '\\r' < crlf.sh > lf.sh; chmod +x lf.sh; ./lf.sh"))
job('shl23', run('a=(1 2); echo ${a[1]}', shell='bash'))
job('shl24', run('echo X=1 > "$RUNNER_TEMP/e"\n. "$RUNNER_TEMP/e"\necho "DIFF::shl24.x=$X"\n[[ $X = 1 ]] || exit 4', shell='sh'))      # hidden
job('shl25', CO + run('bash bashism.sh'))
job('shl26', CO + run('bash shebang.sh'))
job('shl28', run('if [ "$X" = y ]; then echo a; else echo "DIFF::shl28.v=else"; fi'))
job('shl29', run('a=yes\necho "DIFF::shl29.on=$a"'))
job('shl30', CO + run("sed -i 's/a/b/' app.txt\ngit diff --quiet"))                                                           # hidden: the tree is dirty now
job('shl33', run('python3 -m http.server 18099 --bind 127.0.0.1 & P=$!\nfor i in $(seq 50); do curl -fsS -o /dev/null http://127.0.0.1:18099/ && break; sleep 0.2; done\nkill $P\ncurl -fsS http://127.0.0.1:18098/'))       # hidden
job('shl36', run('false || true; echo "DIFF::shl36.on=yes"'))
job('shl38', CO + run("sed -i 's/^        */\\t/' bad.mk\nmake -f bad.mk"))
job('shl39', run('printf "" | xargs -r ls -d /nope'))
job('shl40', run('echo "DIFF::shl40.v=$((10#08 + 1))"\necho "DIFF::shl40.w=$((09 + 1))"'))                             # hidden
job('shl41', run('n=$(printf "a\\n" | grep -c b || true)\necho "DIFF::shl41.on=$n"'))
job('shl44', run('mkdir -p "$RUNNER_TEMP/b"; printf \'#!/bin/sh\\necho hi\\n\' > "$RUNNER_TEMP/b/mstool"; chmod +x "$RUNNER_TEMP/b/mstool"\necho "$RUNNER_TEMP/b" >> "$GITHUB_PATH"') + run('mstool') + run('mstool2'))    # hidden
job('job03a', run('exit 0')); job('job03b', run('echo "DIFF::job03.v=${{ needs.job03a.result }}"\ntest "${{ needs.job03a.result }}" = failure'), '  needs: job03a\n  if: always()\n')   # hidden
job('job04a', run('exit 0')); job('job04b', run('echo "DIFF::job04.ran=yes"; exit 6'), "  needs: job04a\n  if: github.event_name == 'push'\n")                                       # hidden: the skipped job is red
job('job05a', run('exit 0')); job('job05b', run('echo hi; exit 5'), '  needs: job05a\n'); job('job05c', run("echo \"DIFF::job05.v=${{ contains(needs.*.result, 'failure') }}\"\ntest \"${{ contains(needs.*.result, 'failure') }}\" = false"), '  needs: job05b\n  if: always()\n')
job('job16', "- id: s\n  run: echo \"v=1\" >> \"$GITHUB_OUTPUT\"\n" + run('test -n "${{ steps.s.outputs.v }}"'))
job('job17', run('exit 0') + run('echo "DIFF::job17.ran=yes"; exit 8') + run('echo "DIFF::job17.always=yes"', **{'if': 'always()'}))                                    # hidden
job('art01a', run('mkdir build && echo 1 > build/a.txt') + act(UP, name='art01', path='build/')); job('art01b', act(DL, name='art01') + run('cat a.txt') + run('cat build/a.txt'), '  needs: art01a\n')   # hidden
job('art02a', run('mkdir -p o/.next && echo 1 > o/.next/a && echo 1 > o/b && echo 1 > o/.env') + act(UP, name='art02', path='o', include_hidden_files='true')); job('art02b', act(DL, name='art02') + run('cat .env .next/a'), '  needs: art02a\n')
job('art03', run('echo 1 > a; echo 2 > b') + act(UP, name='art03', path='a') + act(UP, name='art03-b', path='b'))
job('art06', run('echo 1 > a\necho "B=${GITHUB_REF_NAME//\\//-}" >> "$GITHUB_ENV"') + act(UP, name='build-${{ env.B }}', path='a') + act(UP, name='build-${{ env.B }}', path='a'))       # hidden
job('art13', act('actions/cache@v4', path='x', key='a-b'))
job('art15', act('actions/cache/restore@v4', 'c', path='x', key='art15', restore_keys='"a-\\nb-"') + run('echo "DIFF::art15.v=[${{ steps.c.outputs.cache-hit }}]"'))
job('art16', CO + run('echo \'{"name":"a","lockfileVersion":3,"packages":{}}\' > package-lock.json') + act('actions/setup-node@v6', cache='npm', cache_dependency_path='package-lock.json') + act('actions/setup-node@v6', cache='npm', cache_dependency_path='web/package-lock.json'))   # hidden
job('art19', run('echo 1 > none') + act(UP, name='art19', path='none', if_no_files_found='error'))
job('per05', run('test -n "$GITHUB_TOKEN"', env='{GITHUB_TOKEN: "${{ github.token }}x"}'))
job('per06a', '- id: s\n  run: echo "v=plain-1" >> "$GITHUB_OUTPUT"\n', '  outputs:\n    v: ${{ steps.s.outputs.v }}\n'); job('per06b', run('test -n "${{ needs.per06a.outputs.v }}"') + run('test "${{ needs.per06a.outputs.w }}" = plain-1'), '  needs: per06a\n')   # hidden
job('env05', CO + run('git -c user.name=a -c user.email=a@example.invalid commit --allow-empty -m x --dry-run || true\necho "DIFF::env05=ok"'))
job('env16', CO + run('npm install --package-lock-only --ignore-scripts\nnpm ci --ignore-scripts', working_directory='npmold'))
job('env17', CO + run("node -e \"require('./js/utils')\"") + run("node -e \"require('./js/Utils.js')\""))                                       # hidden
job('git05', act('actions/checkout@v5', fetch_depth='2') + run('git log --oneline | wc -l'))
job('git07', CO + run('bash noexec.sh'))
job('git08', CO + run('mkdir -p emptydir\necho x > emptydir/log.txt'))
job('git09', run('echo 1 > "build-${GITHUB_REF_NAME//\\//-}.txt"\nls build-*.txt') + run('echo 1 > "log/${GITHUB_REF_NAME//\\//-}.txt"'))                 # hidden
job('git11', CO + run('cat gen.txt\ngit diff --exit-code'))
job('rcp01', CO + act('./.github/actions/rcp01')); job('rcp02', CO + act('./.github/actions/rcp02')); job('rcp07', CO + act('./.github/actions/rcp07'))
job('rcp11', CO + act('./sub')); job('rcp14', CO + act('./.github/actions/rcp14')); job('rcp15', CO + act('./.github/actions/rcp15'))
F = {
 '.github/actions/rcp01/action.yml': "name: rcp01\nruns:\n  using: composite\n  steps:\n    - run: echo one\n      shell: bash\n    - run: echo two\n",                       # hidden: the second step has no shell
 '.github/actions/rcp02/action.yml': "name: rcp02\nruns:\n  using: composite\n  steps:\n    - run: echo ${{ env.X }}\n      shell: bash\n    - run: echo ${{ matrix.y }}${{ vars.Z }}\n      shell: bash\n",   # hidden: vars
 '.github/actions/rcp07/action.yml': "name: rcp07\nruns:\n  using: composite\n  steps:\n    - run: $GITHUB_ACTION_PATH/helper.sh\n      shell: bash\n",
 'sub/action.yml': "name: sub\ninputs:\n  who:\n    required: true\nruns:\n  using: composite\n  steps:\n    - run: test -n \"${{ inputs.who }}\"\n      shell: bash\n",      # hidden: the input is not given
 '.github/actions/rcp14/action.yml': "name: rcp14\nruns:\n  using: composite\n  steps:\n    - run: echo ok\n      shell: bash\n",
 '.github/actions/rcp15/dist/index.js': "console.log('built'); require('./missing');\n",                                                                               # hidden
}
# mw-fix2: the second mistakes are repaired too (text in mw-fix1 -> text in mw-fix2)
FIX2 = [('\nif false; then', ''), ('sub/none', 'sub'), ('echo $[1/0]', 'echo $((1+1))'), ('fromJSON(steps.s.outputs.n)', 'fromJSON(steps.s.outputs.m)'), ('nothing2 /etc/hostname', 'nothing2 /etc/hostname || true'), ('"$TOKEN_Y"', '"$TOKEN_X"'),
 ("'k k'", "'k=k'"), ('::add-path::/x', 'x'), ('[[ $X = 1 ]]', '[ $X = 1 ]'), ('git diff --quiet', 'git diff --stat'), ('http://127.0.0.1:18098/', 'http://127.0.0.1:18099/ || true'), ('$((09 + 1))', '$((9 + 1))'), ('mstool2', 'mstool'),
 ('" = failure', '" = success'), ('job04.ran=yes"; exit 6', 'job04.ran=yes"'), ('echo hi; exit 5', 'echo hi'), ('job17.ran=yes"; exit 8', 'job17.ran=yes"'), ('cat build/a.txt', 'cat a.txt'), ('web/package-lock.json', 'package-lock.json'),
 ('needs.per06a.outputs.w', 'needs.per06a.outputs.v'), ('Utils.js', 'utils.js'), ('echo 1 > "log/', 'mkdir log; echo 1 > "log/'), ('- run: echo two\n', '- run: echo two\n      shell: bash\n'), ('${{ vars.Z }}', ''), ('    required: true\n', '    default: me\n'),
 ("; require('./missing')", ''), ('$GITHUB_ACTION_PATH/helper.sh', 'bash $GITHUB_ACTION_PATH/helper.sh')]


def two(t):
    for a, b in FIX2: t = t.replace(a, b)
    return t


if __name__ == '__main__':
    if os.environ.get('TWO'):
        R += '2'; R = R.replace('fix12', 'fix2'); J = {k: two(v) for k, v in J.items()}; F = {k: two(v) for k, v in F.items()}
        J['art06'] = J['art06'][::-1].replace('build-${{ env.B }}'[::-1], 'build2-${{ env.B }}'[::-1], 1)[::-1]
    shutil.rmtree(R, ignore_errors=True); shutil.copytree(ROOT + '/fixtures/ms-cat-main', R, ignore=shutil.ignore_patterns('workflows'))
    wf = {}
    for i, t in J.items():
        e = CAT.get(i) or CAT[i[:-1]]; wf.setdefault(e['wf'], ['on: push\njobs:\n']).append(f'  {i}:\n' + textwrap.indent(t, '  '))
    os.makedirs(R + '/.github/workflows')
    for k, v in wf.items(): open(f'{R}/.github/workflows/{k}.yml', 'w').write(''.join(v))
    for k, v in F.items(): os.makedirs(os.path.dirname(f'{R}/{k}'), exist_ok=True); open(f'{R}/{k}', 'w').write(v)
    print(len(J), 'jobs in', list(wf))
