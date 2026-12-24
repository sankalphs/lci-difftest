import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mins import steps, comp


def dev():
    show = "const e = process.env, k = e.K; const w = e.GITHUB_WORKSPACE; const s = v => v === undefined ? 'unset' : v.replace(w, 'WS').replace(/^\\/.*\\/(?=[^/]*$)/, 'ABS/').replace(/(set_output|save_state|add_path|set_env|step_summary)_.*/, '$1')\nconsole.log(`DIFF::${k}.env=` + ['GITHUB_REPOSITORY','GITHUB_EVENT_NAME','GITHUB_REF','GITHUB_EVENT_PATH','GITHUB_ACTIONS','CI','RUNNER_OS','RUNNER_DEBUG','GITHUB_ACTOR','GITHUB_ACTION','GITHUB_ACTION_REPOSITORY','GITHUB_SERVER_URL','ACTIONS_X','GITHUB_CUSTOM','GITHUB_TOKEN','INPUT_TOKEN','GITHUB_OUTPUT','GITHUB_STEP_SUMMARY','GITHUB_HEAD_REF','RUNNER_CUSTOM'].map(n => n + ':' + s(e[n])).join(' '))\n"
    ov = '{ K: %s, GITHUB_REPOSITORY: foo/bar, GITHUB_EVENT_NAME: issues, GITHUB_REF: refs/heads/x, GITHUB_EVENT_PATH: "${{ github.workspace }}/event.json", GITHUB_ACTIONS: "false", CI: "false", RUNNER_OS: Plan9, RUNNER_DEBUG: 1, GITHUB_ACTOR: me, GITHUB_ACTION: act, GITHUB_ACTION_REPOSITORY: a/b, GITHUB_SERVER_URL: http://x, ACTIONS_X: y, GITHUB_CUSTOM: c, GITHUB_TOKEN: dummy, INPUT_TOKEN: dummy2, GITHUB_STEP_SUMMARY: /dev/null, GITHUB_HEAD_REF: hr, RUNNER_CUSTOM: rc }'
    F = {'action.yml': 'name: a\nruns: { using: node24, main: index.js }\n', 'index.js': show, 'event.json': '{}\n', 'c/action.yml': comp('- run: node $GITHUB_ACTION_PATH/../index.js\n  shell: bash\n- uses: ./\n  env: { K: innernode }\n'),
         'README.md': '<!-- action-docs-inputs -->\n', 'test.sh': '#!/bin/sh\n# unit test of the bundle outside of the runner\nout=$(mktemp); env -i PATH="$PATH" K=plain GITHUB_WORKSPACE=/w INPUT_TOKEN=t GITHUB_OUTPUT="$out" "INPUT_MY-INPUT=v" node index.js\nenv "INPUT_MY-INPUT=v w" K=dash node -e \'console.log("DIFF::dash=" + process.env["INPUT_MY-INPUT"])\'\n'}
    J = {'over': steps(f'- uses: ./\n  env: {ov % "node"}\n- uses: ./c\n  env: {ov % "comp"}\n- run: node index.js\n  env: {ov % "run"}\n- run: sh test.sh\n- run: |\n    export GITHUB_OUTPUT=$PWD/o.txt GITHUB_STEP_SUMMARY=$PWD/s.md\n    echo a=1 >> $GITHUB_OUTPUT\n    echo "DIFF::o=$(cat o.txt)"\n  id: o\n- run: echo "DIFF::oout=[${{{{ steps.o.outputs.a }}}}]"\n'),
         'jobover': steps('- uses: ./\n', 'env: ' + ov % 'job' + '\n'),
         'genv': steps('- run: |\n    for v in GITHUB_REPOSITORY=foo/bar GITHUB_ACTIONS=false CI=false RUNNER_OS=Plan9 GITHUB_CUSTOM=c GITHUB_ACTOR=me ACTIONS_X=y RUNNER_CUSTOM=rc K=genv; do echo "$v" >> $GITHUB_ENV; done\n- uses: ./\n- run: node index.js\n'),
         'release': steps('''- run: |
    set -eu
    git init -q --bare "$RUNNER_TEMP/r.git"
    git remote add dest "$RUNNER_TEMP/r.git"
    git config user.name bot; git config user.email bot@example.invalid
    v=v1.4.2
    for t in $v ${v%.*} ${v%%.*}; do git tag -fa $t -m "Release $t"; done 2>&1 | wc -l | sed 's/^/DIFF::tagout=/'
    git push -q dest --force $v ${v%.*} ${v%%.*}
    git ls-remote --tags dest | awk '{print $2}' | tr '\\n' ' ' | sed 's/^/DIFF::tags=/'
    echo "DIFF::desc=$(git describe --tags)"
    echo "DIFF::same=$(test "$(git rev-parse v1^{commit})" = "$GITHUB_SHA" && echo yes)"
- run: git tag -l | tr '\\n' ' ' | sed 's/^/DIFF::left=/'; git remote | tr '\\n' ' ' | sed 's/^/DIFF::remotes=/'
'''),
         'release2': steps('- run: git tag -l | wc -l | sed "s/^/DIFF::tagsother=/"; git config user.name | sed "s/^/DIFF::name=/" || true\n'),
         'upgrade': 'steps:\n  - uses: actions/checkout@v5\n  - uses: actions/checkout@v5\n    with: { path: prev, ref: fx/mp-min-genbad }\n  - run: ls prev | tr "\\n" " " | sed "s/^/DIFF::prev=/"; git status --porcelain | tr "\\n" " " | sed "s/^/DIFF::st=/"\n  - run: mkdir -p act; cp prev/tpl/good.yml act/action.yml\n  - uses: ./act\n  - uses: ./\n    env: { K: up }\n',
         'swap': 'steps:\n  - uses: actions/checkout@v5\n  - uses: ./\n    env: { K: sw1 }\n  - uses: actions/checkout@v5\n    with: { ref: fx/mp-min-genbad }\n  - run: ls | tr "\\n" " " | sed "s/^/DIFF::ls=/"\n  - uses: ./\n    env: { K: sw2 }\n',
         'docs': steps("- run: |\n    python3 - <<'P'\n    import re\n    t = open('action.yml').read()\n    print('DIFF::name=' + re.search(r'name: (.*)', t)[1])\n    P\n    echo '| a |' >> README.md\n    if ! git diff --quiet README.md; then echo \"DIFF::docs=changed\"; echo \"::error file=README.md,line=1,title=docs::README.md is out of date%0Arun npm run docs\"; fi\n    git diff --stat | tail -1 | sed 's/^/DIFF::stat=/'\n    git checkout README.md 2>&1 | sed 's/^/DIFF::co=/'\n")}
    F['.github/workflows/ci.yml'] = wf('ci', J)
    F['.github/workflows/paths.yml'] = wf('paths', {'p': steps('- run: echo "DIFF::p=ran"\n')}, "on:\n  push:\n    paths: ['dist/**', '!**.md']")
    write('mp-dev', F, {'lci_args': ['--isolate']})


if __name__ == '__main__':
    dev()
