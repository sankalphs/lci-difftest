"""Generate WV fixtures wv-node-env (PATH/env effects) and wv-pm (lock mismatches, tests)."""
import json
import os
from wv_gen import write

CONFINE = """      - name: confine caches
        run: |
          {
            echo "npm_config_cache=$RUNNER_TEMP/wv-npm"
            echo "npm_config_update_notifier=false"
            echo "COREPACK_HOME=$RUNNER_TEMP/wv-corepack"
            echo "YARN_CACHE_FOLDER=$RUNNER_TEMP/wv-yarn"
            echo "YARN_GLOBAL_FOLDER=$RUNNER_TEMP/wv-yarn-global"
            echo "YARN_ENABLE_TELEMETRY=0"
            echo "npm_config_store_dir=$RUNNER_TEMP/wv-pnpm-store"
          } >> "$GITHUB_ENV"
"""

JOBHEAD = """  {job}:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{{{ matrix.os }}}}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
"""

# node one-liner: is the dir of process.execPath the first PATH entry?
FIRST = """node -e 'const p=require("path");const d=p.dirname(process.execPath).toLowerCase();const f=(process.env.PATH.split(p.delimiter)[0]||"").toLowerCase().replace(/[\\\\/]+$/,"");console.log(f===d?"first":"not-first")'"""

def after(tag, sid):
    return f"""      - name: after {tag}
        run: |
          echo "DIFF::{tag}_out=${{{{ steps.{sid}.outputs.node-version }}}}"
          echo "DIFF::{tag}_outcome=${{{{ steps.{sid}.outcome }}}}"
          echo "DIFF::{tag}_node=$(node --version)"
          echo "DIFF::{tag}_npm=$(npm --version)"
          echo "DIFF::{tag}_corepack=$(corepack --version)"
          nd=$(dirname "$(command -v node)"); md=$(dirname "$(command -v npm)"); cd_=$(dirname "$(command -v corepack)")
          echo "DIFF::{tag}_npm_same_dir=$([ "$nd" = "$md" ] && echo y || echo n)"
          echo "DIFF::{tag}_corepack_same_dir=$([ "$nd" = "$cd_" ] && echo y || echo n)"
          echo "DIFF::{tag}_node_first_on_path=$({FIRST})"
"""

ENV_WF = "name: wv-node-env\non: push\njobs:\n" + JOBHEAD.format(job="env") + CONFINE + """      - name: before
        run: |
          echo "DIFF::pre_pnpm_home=${PNPM_HOME:+set}"
          echo "DIFF::pre_corepack_vars=$(env | grep -o '^COREPACK_[A-Za-z_]*' | sort | tr '\\n' ,)"
          echo "DIFF::pre_user_npmrc=${NPM_CONFIG_USERCONFIG:+set}"
          echo "DIFF::pre_auth=${NODE_AUTH_TOKEN:+set}"
          f="$HOME/.npmrc"; if [ -f "$f" ]; then sha256sum "$f" | cut -c1-16 > "$RUNNER_TEMP/wv-home-npmrc"; else echo none > "$RUNNER_TEMP/wv-home-npmrc"; fi
      - id: n1
        uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
""" + after("n1", "n1") + """      - name: npm prefix (linux)
        if: runner.os == 'Linux'
        run: |
          pre=$(npm prefix -g); nd=$(dirname "$(dirname "$(command -v node)")")
          echo "DIFF::n1_prefix_is_node_root=$([ "$pre" = "$nd" ] && echo y || echo n)"
      - id: n2
        uses: actions/setup-node@v4
        with:
          node-version: 16.20.2
""" + after("n2", "n2") + """      - id: n3
        name: no version
        uses: actions/setup-node@v4
""" + after("n3", "n3") + """      - id: n4
        uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
""" + after("n4", "n4") + """      - id: n5
        name: no version v5
        uses: actions/setup-node@v5
        with:
          package-manager-cache: false
""" + after("n5", "n5") + """      - id: n6
        name: node-version-file from PATH version
        uses: actions/setup-node@v4
        with:
          node-version-file: sub/.nvmrc
""" + after("n6", "n6") + """      - id: reg
        uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
          registry-url: https://npm.pkg.github.com
          scope: '@wv'
          always-auth: true
      - name: after reg
        run: |
          echo "DIFF::reg_auth=${NODE_AUTH_TOKEN:-unset}"
          echo "DIFF::reg_userconfig=${NPM_CONFIG_USERCONFIG:+set}"
          if [ -n "$NPM_CONFIG_USERCONFIG" ]; then
            echo "DIFF::reg_userconfig_in_temp=$(node -e 'const p=require("path");console.log(p.dirname(p.resolve(process.env.NPM_CONFIG_USERCONFIG)).toLowerCase()===p.resolve(process.env.RUNNER_TEMP).toLowerCase()?"y":"n")')"
            i=0; while IFS= read -r l; do i=$((i+1)); echo "DIFF::reg_npmrc_$i=$l"; done < "$NPM_CONFIG_USERCONFIG"
          fi
          echo "DIFF::reg_scope_registry=$(npm config get @wv:registry)"
          f="$HOME/.npmrc"; if [ -f "$f" ]; then h=$(sha256sum "$f" | cut -c1-16); else h=none; fi
          echo "DIFF::reg_home_npmrc_changed=$([ "$h" = "$(cat "$RUNNER_TEMP/wv-home-npmrc")" ] && echo n || echo y)"
      - id: reg2
        name: registry-url without scope, owner scope
        uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
          registry-url: https://npm.pkg.github.com/
      - name: after reg2
        run: |
          echo "DIFF::reg2_auth=${NODE_AUTH_TOKEN:-unset}"
          if [ -n "$NPM_CONFIG_USERCONFIG" ]; then i=0; while IFS= read -r l; do i=$((i+1)); echo "DIFF::reg2_npmrc_$i=$l"; done < "$NPM_CONFIG_USERCONFIG"; fi
"""

PJ_OK = {"name": "proj-npm-ok", "version": "1.0.0", "scripts": {"test": "node test.js", "test:fail": "node fail.js"},
         "dependencies": {"wv-dep": "file:dep"}}
LOCK_OK = {"name": "proj-npm-ok", "version": "1.0.0", "lockfileVersion": 3, "requires": True,
           "packages": {"": {"name": "proj-npm-ok", "version": "1.0.0", "dependencies": {"wv-dep": "file:dep"}},
                        "dep": {"name": "wv-dep", "version": "1.0.0"},
                        "node_modules/wv-dep": {"resolved": "dep", "link": True}}}
PJ_BAD = {"name": "proj-npm-bad", "version": "1.0.0", "dependencies": {"wv-dep": "file:dep", "wv-dep2": "file:dep"}}
LOCK_BAD = json.loads(json.dumps(LOCK_OK).replace("proj-npm-ok", "proj-npm-bad"))

PNPM_LOCK = "lockfileVersion: '9.0'\n\nsettings:\n  autoInstallPeers: true\n  excludeLinksFromLockfile: false\n\nimporters:\n\n  .: {}\n"
YARN_LOCK = """# This file is generated by running "yarn install" inside your project.
# Manual changes might be lost - proceed with caution!

__metadata:
  version: 8
  cacheKey: 10c0

"{name}@workspace:.":
  version: 0.0.0-use.local
  resolution: "{name}@workspace:."
  languageName: unknown
  linkType: soft
"""

PM_WF = "name: wv-pm\non: push\njobs:\n" + JOBHEAD.format(job="npm") + CONFINE + """      - uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
          cache: npm
          cache-dependency-path: npm-ok/package-lock.json
      - name: npm ci ok
        id: ciok
        working-directory: npm-ok
        run: npm ci
      - name: npm ci bad lock
        id: cibad
        continue-on-error: true
        working-directory: npm-bad
        run: npm ci
      - name: npm test ok
        id: tok
        working-directory: npm-ok
        run: npm test
      - name: report
        run: |
          echo "DIFF::ciok=${{ steps.ciok.outcome }}"
          echo "DIFF::cibad=${{ steps.cibad.outcome }}"
          echo "DIFF::tok=${{ steps.tok.outcome }}"
          echo "DIFF::dep_installed=$([ -f npm-ok/node_modules/wv-dep/package.json ] && echo y || echo n)"
          echo "DIFF::bad_nm=$([ -d npm-bad/node_modules ] && echo y || echo n)"
          echo "DIFF::npm_ci_env=${npm_config_ci:-unset}/${CI:-unset}"
      - name: npm test planted failure
        working-directory: npm-ok
        run: npm run test:fail
""" + JOBHEAD.format(job="pnpm") + CONFINE + """      - uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
      - id: ps
        uses: pnpm/action-setup@v4
        with:
          version: 9.15.0
          dest: ${{ runner.temp }}/wv-setup-pnpm
      - id: pcache
        continue-on-error: true
        uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
          cache: pnpm
          cache-dependency-path: pnpm-ok/pnpm-lock.yaml
      - name: pnpm env
        run: |
          rel() { node -e 'const p=require("path");const r=p.relative(p.resolve(process.env.RUNNER_TEMP),p.resolve(process.argv[1]));console.log(r.split(p.sep).join("/"))' "$1"; }
          echo "DIFF::pnpm_version=$(pnpm --version)"
          echo "DIFF::pnpm_home=$(rel "$PNPM_HOME")"
          echo "DIFF::pnpm_bin=$(rel "$(dirname "$(command -v pnpm)")")"
          echo "DIFF::pcache=${{ steps.pcache.outcome }}/${{ steps.pcache.outputs.cache-hit }}"
          echo "DIFF::ps_dest_out=${{ steps.ps.outputs.dest && 'set' || 'unset' }}"
          echo "DIFF::ps_bin_dest_rel=$(rel '${{ steps.ps.outputs.bin_dest }}')"
      - name: pnpm frozen ok
        id: pok
        working-directory: pnpm-ok
        run: pnpm install --frozen-lockfile
      - name: pnpm frozen bad
        id: pbad
        continue-on-error: true
        working-directory: pnpm-bad
        run: pnpm install --frozen-lockfile
      - name: pnpm ci default frozen
        id: pdef
        continue-on-error: true
        working-directory: pnpm-bad
        run: pnpm install
      - name: report
        run: |
          echo "DIFF::pok=${{ steps.pok.outcome }}"
          echo "DIFF::pbad=${{ steps.pbad.outcome }}"
          echo "DIFF::pdef=${{ steps.pdef.outcome }}"
          echo "DIFF::pnpm_bad_lock_changed=$(git status --porcelain pnpm-bad | wc -l | tr -d ' ')"
""" + JOBHEAD.format(job="yarn") + CONFINE + """      - uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
      - name: corepack yarn shim in runner.temp
        run: |
          corepack enable --install-directory "$RUNNER_TEMP/wv-cbin" yarn
          echo "$RUNNER_TEMP/wv-cbin" >> "$GITHUB_PATH"
      - name: yarn version
        working-directory: yarn-ok
        run: echo "DIFF::yarn_version=$(yarn --version)"
      - id: ycache
        continue-on-error: true
        uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
          cache: yarn
          cache-dependency-path: yarn-ok/yarn.lock
      - name: yarn immutable ok
        id: yok
        continue-on-error: true
        working-directory: yarn-ok
        run: yarn install --immutable
      - name: yarn immutable bad
        id: ybad
        continue-on-error: true
        working-directory: yarn-bad
        run: yarn install --immutable
      - name: report
        run: |
          echo "DIFF::ycache=${{ steps.ycache.outcome }}/${{ steps.ycache.outputs.cache-hit }}"
          echo "DIFF::yok=${{ steps.yok.outcome }}"
          echo "DIFF::ybad=${{ steps.ybad.outcome }}"
""" + JOBHEAD.format(job="bun") + """      - id: b1
        uses: oven-sh/setup-bun@v2
        with:
          bun-version: 1.4.5
      - run: |
          echo "DIFF::b1_out=${{ steps.b1.outputs.bun-version }}"
          echo "DIFF::b1_bun=$(bun --version)"
      - id: b2
        uses: oven-sh/setup-bun@v2
        with:
          bun-version-file: bun/package.json
      - run: |
          echo "DIFF::b2_out=${{ steps.b2.outputs.bun-version }}"
          echo "DIFF::b2_outcome=${{ steps.b2.outcome }}"
          cd bun && bun test 2>&1 | tail -n 3; echo "DIFF::bun_test_rc=${PIPESTATUS[0]}"
"""


def main():
    write("wv-node-env", {
        ".github/workflows/ci.yml": ENV_WF,
        "sub/.nvmrc": "16.20.2\n",
        "README.md": "wv env fixture\n",
    })
    yrc = "nodeLinker: node-modules\nenableTelemetry: false\n"
    files = {
        ".github/workflows/ci.yml": PM_WF,
        ".lci.yml": "remote_actions: true\n",
        "npm-ok/package.json": json.dumps(PJ_OK, indent=2) + "\n",
        "npm-ok/package-lock.json": json.dumps(LOCK_OK, indent=2) + "\n",
        "npm-ok/dep/package.json": '{"name": "wv-dep", "version": "1.0.0", "main": "index.js"}\n',
        "npm-ok/dep/index.js": "module.exports = 42;\n",
        "npm-ok/test.js": "const assert = require('assert');\nassert.strictEqual(require('wv-dep'), 42);\nconsole.log('ok');\n",
        "npm-ok/fail.js": "const assert = require('assert');\nassert.strictEqual(1 + 1, 3, 'planted failure');\n",
        "npm-bad/package.json": json.dumps(PJ_BAD, indent=2) + "\n",
        "npm-bad/package-lock.json": json.dumps(LOCK_BAD, indent=2) + "\n",
        "npm-bad/dep/package.json": '{"name": "wv-dep", "version": "1.0.0"}\n',
        "pnpm-ok/package.json": '{"name": "pnpm-ok", "version": "1.0.0"}\n',
        "pnpm-ok/pnpm-lock.yaml": PNPM_LOCK,
        "pnpm-bad/package.json": '{"name": "pnpm-bad", "version": "1.0.0", "dependencies": {"wv-dep": "link:./dep"}}\n',
        "pnpm-bad/pnpm-lock.yaml": PNPM_LOCK,
        "pnpm-bad/dep/package.json": '{"name": "wv-dep", "version": "1.0.0"}\n',
        "yarn-ok/package.json": '{"name": "yarn-ok", "packageManager": "yarn@4.5.3"}\n',
        "yarn-ok/yarn.lock": YARN_LOCK.format(name="yarn-ok"),
        "yarn-ok/.yarnrc.yml": yrc,
        "yarn-bad/package.json": '{"name": "yarn-bad", "packageManager": "yarn@4.5.3", "dependencies": {"wv-dep": "portal:./dep"}}\n',
        "yarn-bad/yarn.lock": YARN_LOCK.format(name="yarn-bad"),
        "yarn-bad/.yarnrc.yml": yrc,
        "yarn-bad/dep/package.json": '{"name": "wv-dep", "version": "1.0.0"}\n',
        "bun/package.json": '{"name": "wv-bun", "packageManager": "bun@1.4.5"}\n',
        "bun/a.test.ts": "import { test, expect } from 'bun:test';\ntest('planted', () => { expect(1 + 1).toBe(3); });\n",
        "README.md": "wv pm fixture\n",
    }
    write("wv-pm", files)


if __name__ == "__main__":
    main()
