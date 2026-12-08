"""Generate WV fixture wv-node-pnpm: setup-node cache: pnpm with a working pnpm (pnpm/action-setup)."""
import json
from wv_gen import HEAD, case, report, write, PJ

JOB = """  pnpm:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v4
      - name: confine caches
        run: |
          {
            echo "npm_config_cache=$RUNNER_TEMP/wv-npm"
            echo "npm_config_update_notifier=false"
            echo "npm_config_store_dir=$RUNNER_TEMP/wv-pnpm-store"
            echo "npm_config_cache_dir=$RUNNER_TEMP/wv-pnpm-cache"
            echo "npm_config_state_dir=$RUNNER_TEMP/wv-pnpm-state"
          } >> "$GITHUB_ENV"
      - uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
      - uses: pnpm/action-setup@v4
        with:
          version: 9.15.0
          dest: ${{ runner.temp }}/wv-setup-pnpm
      - name: env
        run: |
          rel() { node -e 'const p=require("path");const r=p.relative(p.resolve(process.env.RUNNER_TEMP),p.resolve(process.argv[1]));console.log(r.split(p.sep).join("/"))' "$1"; }
          echo "DIFF::npm_config_names=$(env | grep -io '^npm_config_[a-z_]*' | sort | tr '\\n' ,)"
          echo "DIFF::npm_cache_rel=$(rel "$(npm config get cache)")"
          echo "DIFF::pnpm_store_rel=$(rel "$(pnpm store path --silent)")"
          echo "DIFF::pnpm_version=$(pnpm --version)"
"""

LOCK = "printf \"lockfileVersion: '9.0'\\n\" > pnpm-lock.yaml"


def main():
    cs, ids = [], []
    def add(cid, uses, with_, prep="", note=""):
        cs.append(case(cid, uses, {"node-version": "18.17.1", **with_}, prep, note))
        ids.append(cid)
    add("p01", "v4", {"cache": "pnpm"}, LOCK, "root lock")
    add("p02", "v4", {"cache": "pnpm"}, "", "no root lock")
    add("p03", "v4", {"cache": "pnpm", "cache-dependency-path": "sub/pnpm-lock.yaml"}, "", "cdp match")
    add("p04", "v4", {"cache": "pnpm", "cache-dependency-path": "nope/*.yaml"}, "", "cdp no match")
    add("p05", "v4", {"cache": "pnpm", "cache-dependency-path": "sub/../sub/pnpm-lock.yaml"}, "", "cdp dotdot")
    add("p06", "v5", {"package-manager-cache": "false"}, PJ({"name": "r", "packageManager": "pnpm@9.15.0"}), "v5 pm pnpm off")
    add("p07", "v5", {}, PJ({"name": "r", "packageManager": "pnpm@9.15.0"}) + "\n" + LOCK, "v5 pm pnpm root lock")
    add("p08", "v5", {"package-manager-cache": "false"}, PJ({"name": "r", "packageManager": "npm@9.6.7"}), "v5 pm npm off")
    add("p09", "v4", {"cache": "pnpm"}, PJ({"name": "r", "packageManager": "pnpm@8.15.0"}) + "\n" + LOCK, "pm pnpm 8 vs 9")
    add("p10", "v5", {}, PJ({"name": "r", "packageManager": "pnpm@9.15.0"}), "v5 pm pnpm no lock")
    wf = HEAD.format(name="wv-node-pnpm") + JOB + "".join(cs) + report(ids)
    write("wv-node-pnpm", {
        ".github/workflows/ci.yml": wf,
        ".lci.yml": "remote_actions: true\n",
        "difftest.json": '{"lci_args": ["--parallel", "1"]}\n',
        "sub/package.json": '{"name": "sub", "version": "1.0.0"}\n',
        "sub/pnpm-lock.yaml": "lockfileVersion: '9.0'\n",
        "README.md": "wv pnpm fixture\n",
    })


if __name__ == "__main__":
    main()
