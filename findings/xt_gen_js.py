"""Generate the xt JS fixtures (pnpm, yarn berry, npm workspaces + turbo)."""
import json, os, re, textwrap

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fixtures')


def w(fx, path, text):
    p = os.path.join(ROOT, fx, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if not isinstance(text, str):
        text = json.dumps(text, indent=2) + '\n'
    with open(p, 'w', newline='\n') as f:
        f.write(textwrap.dedent(text).lstrip('\n'))


def wf(fx, text, blocks, name='ci.yml'):
    """Workflow: dedent the template, then replace each line '@@KEY@@' (any indentation)
    with blocks[KEY] (already at its final indentation)."""
    text = textwrap.dedent(text).lstrip('\n')
    def sub(m):
        return blocks[m.group(1)].strip('\n')
    text = re.sub(r'^[ ]*@@(\w+)@@[ ]*$', sub, text, flags=re.M)
    w(fx, '.github/workflows/' + name, '\n' + text)


MATRIX = """
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
"""


def parse(p):
    return r"""
      - name: parse test output
        if: always()
        run: |
          echo "DIFF::{p}_outcome=${{{{ steps.{p}.outcome }}}}"
          echo "DIFF::{p}_pass=$(grep -oE '# pass [0-9]+' {p}.log | awk '{{s+=$3}} END {{print s+0}}')"
          echo "DIFF::{p}_fail=$(grep -oE '# fail [0-9]+' {p}.log | awk '{{s+=$3}} END {{print s+0}}')"
          echo "DIFF::{p}_failed=$(grep -oE 'not ok [0-9]+ - [A-Za-z0-9 _-]+' {p}.log | sed 's/not ok [0-9]* - //' | sort -u | tr '\n' ',')"
""".format(p=p)


# ---------------------------------------------------------------- pnpm
def pnpm():
    fx = 'xt-js-pnpm'
    w(fx, '.lci.yml', 'remote_actions: true\n')
    w(fx, 'package.json', {"name": "xt-pnpm", "private": True, "packageManager": "pnpm@9.15.0",
                           "scripts": {"lint": "node scripts/lint.mjs"}})
    w(fx, 'pnpm-workspace.yaml', "packages:\n  - 'packages/*'\n")
    w(fx, '.gitignore', "node_modules\n*.log\n")
    w(fx, 'scripts/lint.mjs', """
        import { readdirSync, readFileSync } from 'node:fs';
        let bad = 0;
        for (const p of readdirSync('packages')) {
          const src = readFileSync(`packages/${p}/index.js`, 'utf8');
          if (/\\bvar\\b/.test(src)) { console.error(`packages/${p}/index.js: no var`); bad++; }
        }
        console.log(`lint: ${bad} problems`);
        process.exit(bad ? 1 : 0);
    """)
    w(fx, 'packages/core/package.json', {"name": "@xt/core", "version": "1.0.0", "type": "module",
                                         "main": "index.js", "scripts": {"test": "node --test --test-reporter=tap"},
                                         "dependencies": {"ms": "2.1.3"}})
    w(fx, 'packages/core/index.js', """
        import ms from 'ms';
        export const add = (a, b) => a + b;
        export const seconds = (s) => ms(s) / 1000;
    """)
    w(fx, 'packages/core/test/core.test.js', """
        import { test } from 'node:test';
        import assert from 'node:assert/strict';
        import { add, seconds } from '../index.js';
        test('core add', () => assert.equal(add(2, 3), 5));
        test('core seconds', () => assert.equal(seconds('2m'), 120));
    """)
    w(fx, 'packages/app/package.json', {"name": "@xt/app", "version": "1.0.0", "type": "module",
                                        "main": "index.js", "scripts": {"test": "node --test --test-reporter=tap"},
                                        "dependencies": {"@xt/core": "workspace:*"}})
    w(fx, 'packages/app/index.js', """
        import { add } from '@xt/core';
        export const total = (xs) => xs.reduce(add, 0);
        // planted bug: off by one
        export const average = (xs) => total(xs) / (xs.length + 1);
    """)
    w(fx, 'packages/app/test/app.test.js', """
        import { test } from 'node:test';
        import assert from 'node:assert/strict';
        import { total, average } from '../index.js';
        test('app total', () => assert.equal(total([1, 2, 3]), 6));
        test('app average', () => assert.equal(average([2, 4]), 3));
    """)
    wf(fx, r"""
        name: ci
        on: push
        env:
          FORCE_COLOR: '0'
        jobs:
          lint:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: pnpm/action-setup@v4
                id: pnpm
              - uses: actions/setup-node@v4
                id: node
                with:
                  node-version: 22
                  cache: pnpm
              - run: |
                  echo "DIFF::pnpm_version=$(pnpm --version)"
                  echo "DIFF::node_major=$(node -p 'process.versions.node.split(".")[0]')"
                  echo "DIFF::cache_hit=${{ steps.node.outputs.cache-hit }}"
                  echo "DIFF::pnpm_home_set=${PNPM_HOME:+yes}"
                  echo "DIFF::pnpm_bin_dest_set=${{ steps.pnpm.outputs.bin_dest != '' }}"
                  echo "DIFF::ci=$CI"
              - run: pnpm install --frozen-lockfile
              - run: pnpm lint
              - run: echo "DIFF::store_exists=$(test -d "$(pnpm store path --silent)" && echo yes || echo no)"

          test:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: pnpm/action-setup@v4
              - uses: actions/setup-node@v4
                with:
                  node-version: 22
                  cache: pnpm
              - run: pnpm install
              - name: core only
                run: pnpm --filter @xt/core test
              - id: dependents
                name: core and its dependents
                run: pnpm --filter '...@xt/core' --no-bail test 2>&1 | tee dependents.log; exit ${PIPESTATUS[0]}
              @@PARSE@@

          frozen:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: pnpm/action-setup@v4
              - uses: actions/setup-node@v4
                with:
                  node-version: 22
              - name: add a dependency without updating the lockfile
                run: node -e "const f='packages/app/package.json',j=require('./'+f);j.dependencies.ms='2.1.2';require('fs').writeFileSync(f,JSON.stringify(j,null,2))"
              - id: install
                name: plain pnpm install on CI (frozen by default)
                run: pnpm install 2>&1 | tee install.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::frozen_outcome=${{ steps.install.outcome }}"
                  echo "DIFF::frozen_code=$(grep -oE 'ERR_PNPM_[A-Z_]+' install.log | head -1)"
    """, {'MATRIX': MATRIX, 'PARSE': parse('dependents')})


# ---------------------------------------------------------------- yarn berry (PnP) via corepack
COREPACK = """
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: 22
      - name: enable corepack (into a temp dir, not the node dir)
        run: |
          d="$RUNNER_TEMP/corepack-bin"
          mkdir -p "$d"
          corepack enable --install-directory "$d"
          echo "$d" >> "$GITHUB_PATH"
      - id: node
        uses: actions/setup-node@v4
        with:
          node-version: 22
          cache: yarn
"""


def yarn():
    fx = 'xt-js-yarn'
    w(fx, 'package.json', {"name": "xt-yarn", "private": True, "packageManager": "yarn@4.5.3",
                           "type": "module",
                           "scripts": {"test": "node --test --test-reporter=tap", "lint": "node lint.js"},
                           "dependencies": {"ms": "2.1.3"}})
    w(fx, '.yarnrc.yml', "nodeLinker: pnp\nenableTelemetry: false\n")
    w(fx, '.gitignore', ".yarn/*\n!.yarn/releases\n.pnp.*\n*.log\n")
    w(fx, 'index.js', """
        import ms from 'ms';
        export const toSeconds = (s) => ms(s) / 1000;
        // planted bug: hours are wrong
        export const toHours = (s) => ms(s) / 3600;
    """)
    w(fx, 'lint.js', """
        import { readFileSync } from 'node:fs';
        const src = readFileSync('index.js', 'utf8');
        console.log(`lint ok: ${src.split('\\n').length} lines`);
    """)
    w(fx, 'test/time.test.js', """
        import { test } from 'node:test';
        import assert from 'node:assert/strict';
        import { toSeconds, toHours } from '../index.js';
        test('seconds', () => assert.equal(toSeconds('1m'), 60));
        test('hours', () => assert.equal(toHours('2h'), 2));
    """)
    wf(fx, r"""
        name: ci
        on: push
        env:
          FORCE_COLOR: '0'
          COREPACK_ENABLE_DOWNLOAD_PROMPT: '0'
        jobs:
          lint:
            @@MATRIX@@
            steps:
              @@COREPACK@@
              - run: |
                  echo "DIFF::yarn_version=$(yarn --version)"
                  echo "DIFF::cache_hit=${{ steps.node.outputs.cache-hit }}"
                  echo "DIFF::node_linker=$(yarn config get nodeLinker)"
              - run: yarn install --immutable
              - run: echo "DIFF::pnp_file=$(test -f .pnp.cjs && echo yes || echo no)"
              - run: yarn lint
              - run: echo "DIFF::node_modules=$(test -d node_modules && echo has || echo none)"

          test:
            @@MATRIX@@
            steps:
              @@COREPACK@@
              - run: yarn install --immutable
              - id: t
                run: yarn test 2>&1 | tee t.log; exit ${PIPESTATUS[0]}
              @@PARSE@@

          immutable:
            @@MATRIX@@
            steps:
              @@COREPACK@@
              - name: change a dependency without updating yarn.lock
                run: node -e "const f='package.json',j=JSON.parse(require('fs').readFileSync(f));j.dependencies.ms='2.1.2';require('fs').writeFileSync(f,JSON.stringify(j,null,2))"
              - id: install
                name: yarn install on CI (immutable by default on CI)
                run: yarn install 2>&1 | tee install.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::immutable_outcome=${{ steps.install.outcome }}"
                  echo "DIFF::immutable_code=$(grep -oE 'YN[0-9]{4}' install.log | sort -u | tr '\n' ',')"
    """, {'MATRIX': MATRIX, 'COREPACK': COREPACK, 'PARSE': parse('t')})


# ---------------------------------------------------------------- npm workspaces + turborepo
def turbo():
    fx = 'xt-js-turbo'
    w(fx, 'package.json', {"name": "xt-turbo", "private": True, "packageManager": "npm@10.9.2",
                           "workspaces": ["packages/*", "apps/*"],
                           "devDependencies": {"turbo": "2.3.3"}})
    w(fx, 'turbo.json', {"$schema": "https://turbo.build/schema.json",
                         "tasks": {"build": {"dependsOn": ["^build"], "outputs": ["dist/**"]},
                                   "test": {"dependsOn": ["build"]},
                                   "lint": {}}})
    w(fx, '.gitignore', "node_modules\ndist\n.turbo\n*.log\n")
    build = "node -e \"require('fs').mkdirSync('dist',{recursive:true});require('fs').copyFileSync('src/index.js','dist/index.js')\""
    for name, deps, src, tests in [
        ('packages/util', {}, "exports.clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));\n",
         "const t=require('node:test'),a=require('node:assert');const {clamp}=require('../dist/index.js');\n"
         "t.test('util clamp low', () => a.equal(clamp(-1, 0, 5), 0));\n"
         "t.test('util clamp high', () => a.equal(clamp(9, 0, 5), 5));\n"),
        ('packages/money', {"@xt/util": "*"},
         "const {clamp}=require('@xt/util');\n// planted bug: rounds down instead of to nearest cent\n"
         "exports.cents = (x) => Math.floor(clamp(x, 0, 1e9) * 100);\n",
         "const t=require('node:test'),a=require('node:assert');const {cents}=require('../dist/index.js');\n"
         "t.test('money cents', () => a.equal(cents(1.239), 124));\n"
         "t.test('money negative', () => a.equal(cents(-3), 0));\n"),
        ('apps/web', {"@xt/money": "*"},
         "const {cents}=require('@xt/money');\nexports.price = (x) => '$' + (cents(x) / 100).toFixed(2);\n",
         "const t=require('node:test'),a=require('node:assert');const {price}=require('../dist/index.js');\n"
         "t.test('web price', () => a.equal(price(2), '$2.00'));\n"),
    ]:
        pkg = '@xt/' + name.split('/')[1]
        w(fx, name + '/package.json', {"name": pkg, "version": "1.0.0", "main": "dist/index.js",
                                       "scripts": {"build": build, "test": "node --test --test-reporter=tap",
                                                   "lint": "node -e \"process.exit(0)\""},
                                       "dependencies": deps})
        w(fx, name + '/src/index.js', src)
        w(fx, name + '/test/index.test.js', tests)
    wf(fx, r"""
        name: ci
        on: push
        env:
          FORCE_COLOR: '0'
          TURBO_TELEMETRY_DISABLED: '1'
          DO_NOT_TRACK: '1'
        jobs:
          build:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - id: node
                uses: actions/setup-node@v4
                with:
                  node-version: 22
                  cache: npm
              - run: echo "DIFF::cache_hit=${{ steps.node.outputs.cache-hit }}"
              - run: npm ci
              - id: b
                run: npx turbo run lint build --force 2>&1 | tee b.log; exit ${PIPESTATUS[0]}
              - run: echo "DIFF::lint_build_tasks=$(grep -E 'Tasks:' b.log | tr -s ' ')"

          turbo:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: actions/setup-node@v4
                with:
                  node-version: 22
                  cache: npm
              - run: npm ci
              - run: echo "DIFF::turbo=$(npx turbo --version)"
              - id: build
                run: npx turbo run build --force 2>&1 | tee build.log; exit ${PIPESTATUS[0]}
              - run: echo "DIFF::build_tasks=$(grep -E 'Tasks:' build.log | tr -s ' ')"
              - id: util
                name: test util only
                run: npx turbo run test --force --filter=@xt/util 2>&1 | tee util.log; exit ${PIPESTATUS[0]}
              - id: web
                name: test web and its dependencies
                run: npx turbo run test --force --filter=@xt/web... --continue 2>&1 | tee web.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::util_tasks=$(grep -E 'Tasks:' util.log | tr -s ' ')"
                  echo "DIFF::web_outcome=${{ steps.web.outcome }}"
                  echo "DIFF::web_tasks=$(grep -E 'Tasks:' web.log | tr -s ' ')"
                  echo "DIFF::web_failed=$(grep -E 'Failed:' web.log | tr -s ' ')"
                  echo "DIFF::notok=$(grep -oE 'not ok [0-9]+ - [A-Za-z ]+' web.log | sed 's/not ok [0-9]* - //' | sort -u | tr '\n' ',')"

          workspaces:
            @@MATRIX@@
            steps:
              - uses: actions/checkout@v4
              - uses: actions/setup-node@v4
                with:
                  node-version: 22
                  cache: npm
              - run: npm ci
              - run: npx turbo run build
              - name: npm test in one workspace
                run: npm test -w @xt/util
              - id: all
                name: npm test in every workspace
                run: npm test --workspaces --if-present 2>&1 | tee all.log; exit ${PIPESTATUS[0]}
              - if: always()
                run: |
                  echo "DIFF::ws_outcome=${{ steps.all.outcome }}"
                  echo "DIFF::ws_pass=$(grep -oE '# pass [0-9]+' all.log | awk '{s+=$3} END {print s+0}')"
                  echo "DIFF::ws_fail=$(grep -oE '# fail [0-9]+' all.log | awk '{s+=$3} END {print s+0}')"
    """, {'MATRIX': MATRIX})


if __name__ == '__main__':
    pnpm(); yarn(); turbo()
