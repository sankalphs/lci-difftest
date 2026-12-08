"""Generate WV fixture wv-yarn: yarn 4 via corepack, corepack pnpm, pnpm/action-setup inputs."""
from wv_gen import write
from wv_gen2 import JOBHEAD, PNPM_LOCK, YARN_LOCK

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
            echo "npm_config_cache_dir=$RUNNER_TEMP/wv-pnpm-cache"
            echo "npm_config_state_dir=$RUNNER_TEMP/wv-pnpm-state"
          } >> "$GITHUB_ENV"
      - uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
"""

REL = """          rel() { node -e 'const p=require("path");const r=p.relative(p.resolve(process.env.RUNNER_TEMP),p.resolve(process.argv[1]));console.log(r.split(p.sep).join("/"))' "$1"; }
"""

WF = "name: wv-yarn\non: push\njobs:\n" + JOBHEAD.format(job="yarn") + CONFINE + """      - name: corepack yarn shim in runner.temp
        run: |
          mkdir -p "$RUNNER_TEMP/wv-cbin"
          corepack enable --install-directory "$RUNNER_TEMP/wv-cbin" yarn
          echo "$RUNNER_TEMP/wv-cbin" >> "$GITHUB_PATH"
      - name: yarn version
        working-directory: yarn-ok
        run: |
""" + REL + """          echo "DIFF::yarn_version=$(yarn --version)"
          echo "DIFF::yarn_bin=$(rel "$(dirname "$(command -v yarn)")")"
          echo "DIFF::yarn_cache_folder=$(rel "$(yarn config get cacheFolder)")"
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
      - name: yarn ci default immutable
        id: ydef
        continue-on-error: true
        working-directory: yarn-bad
        run: yarn install
      - name: report
        run: |
          echo "DIFF::ycache=${{ steps.ycache.outcome }}/${{ steps.ycache.outputs.cache-hit }}"
          echo "DIFF::yok=${{ steps.yok.outcome }}"
          echo "DIFF::ybad=${{ steps.ybad.outcome }}"
          echo "DIFF::ydef=${{ steps.ydef.outcome }}"
          echo "DIFF::yok_nm=$([ -d yarn-ok/node_modules ] && echo y || echo n)"
""" + JOBHEAD.format(job="cpnpm") + CONFINE + """      - name: corepack pnpm shim in runner.temp
        run: |
          mkdir -p "$RUNNER_TEMP/wv-cbin"
          corepack enable --install-directory "$RUNNER_TEMP/wv-cbin" pnpm
          echo "$RUNNER_TEMP/wv-cbin" >> "$GITHUB_PATH"
      - name: pnpm version
        working-directory: pm9
        run: echo "DIFF::cpnpm_version=$(pnpm --version)"
      - id: pcache
        continue-on-error: true
        uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
          cache: pnpm
          cache-dependency-path: pm9/pnpm-lock.yaml
      - name: pnpm frozen
        id: pf
        continue-on-error: true
        working-directory: pm9
        run: pnpm install --frozen-lockfile
      - name: report
        run: |
          echo "DIFF::pcache=${{ steps.pcache.outcome }}/${{ steps.pcache.outputs.cache-hit }}"
          echo "DIFF::pf=${{ steps.pf.outcome }}"
""" + JOBHEAD.format(job="asetup") + CONFINE + """      - id: s1
        name: version from packageManager, run_install in pm9
        continue-on-error: true
        uses: pnpm/action-setup@v4
        with:
          package_json_file: pm9/package.json
          dest: ${{ runner.temp }}/wv-setup-pnpm
          run_install: |
            - cwd: pm9
              args: [--frozen-lockfile]
      - name: after s1
        run: |
""" + REL + """          echo "DIFF::s1=${{ steps.s1.outcome }}"
          echo "DIFF::s1_pnpm=$(pnpm --version)"
          echo "DIFF::s1_home=$(rel "$PNPM_HOME")"
          echo "DIFF::s1_modules=$([ -f pm9/node_modules/.modules.yaml ] && echo y || echo n)"
      - id: s2
        name: version input conflicts with packageManager
        continue-on-error: true
        uses: pnpm/action-setup@v4
        with:
          version: 9.14.0
          package_json_file: pm9/package.json
          dest: ${{ runner.temp }}/wv-setup-pnpm2
      - id: s3
        name: no version anywhere
        continue-on-error: true
        uses: pnpm/action-setup@v4
        with:
          package_json_file: nopm/package.json
          dest: ${{ runner.temp }}/wv-setup-pnpm3
      - id: s4
        name: missing package_json_file
        continue-on-error: true
        uses: pnpm/action-setup@v4
        with:
          package_json_file: nope/package.json
          dest: ${{ runner.temp }}/wv-setup-pnpm4
      - name: report
        run: |
          echo "DIFF::s2=${{ steps.s2.outcome }}"
          echo "DIFF::s3=${{ steps.s3.outcome }}"
          echo "DIFF::s4=${{ steps.s4.outcome }}"
          echo "DIFF::final_pnpm=$(pnpm --version)"
"""


def main():
    yrc = "nodeLinker: node-modules\nenableTelemetry: false\n"
    write("wv-yarn", {
        ".github/workflows/ci.yml": WF,
        ".lci.yml": "remote_actions: true\n",
        "difftest.json": '{"lci_args": ["--parallel", "1"]}\n',
        "yarn-ok/package.json": '{"name": "yarn-ok", "packageManager": "yarn@4.5.3"}\n',
        "yarn-ok/yarn.lock": YARN_LOCK.format(name="yarn-ok"),
        "yarn-ok/.yarnrc.yml": yrc,
        "yarn-bad/package.json": '{"name": "yarn-bad", "packageManager": "yarn@4.5.3", "dependencies": {"wv-dep": "portal:./dep"}}\n',
        "yarn-bad/yarn.lock": YARN_LOCK.format(name="yarn-bad"),
        "yarn-bad/.yarnrc.yml": yrc,
        "yarn-bad/dep/package.json": '{"name": "wv-dep", "version": "1.0.0"}\n',
        "pm9/package.json": '{"name": "pm9", "version": "1.0.0", "packageManager": "pnpm@9.15.0"}\n',
        "pm9/pnpm-lock.yaml": PNPM_LOCK,
        "nopm/package.json": '{"name": "nopm", "version": "1.0.0"}\n',
        "README.md": "wv yarn fixture\n",
    })


if __name__ == "__main__":
    main()
