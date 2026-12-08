"""Generate WV fixtures (setup-node cache checks, auto-cache, env)."""
import json
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fixtures")

HEAD = """name: {name}
on: push
jobs:
"""

JOB = """  {job}:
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
      - name: confine caches
        run: |
          {{
            echo "npm_config_cache=$RUNNER_TEMP/wv-npm"
            echo "npm_config_update_notifier=false"
            echo "COREPACK_HOME=$RUNNER_TEMP/wv-corepack"
            echo "YARN_CACHE_FOLDER=$RUNNER_TEMP/wv-yarn"
            echo "YARN_GLOBAL_FOLDER=$RUNNER_TEMP/wv-yarn-global"
            echo "YARN_ENABLE_TELEMETRY=0"
            echo "npm_config_store_dir=$RUNNER_TEMP/wv-pnpm-store"
            echo "npm_config_cache_dir=$RUNNER_TEMP/wv-pnpm-cache"
            echo "npm_config_state_dir=$RUNNER_TEMP/wv-pnpm-state"
          }} >> "$GITHUB_ENV"
      - uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
      - name: corepack shims in runner.temp
        run: |
          mkdir -p "$RUNNER_TEMP/wv-cbin"
          corepack enable --install-directory "$RUNNER_TEMP/wv-cbin" yarn pnpm
          echo "$RUNNER_TEMP/wv-cbin" >> "$GITHUB_PATH"
"""


def lit(s):
    """A YAML block scalar body (indented 10)."""
    return "\n".join("          " + l for l in s.splitlines())


def case(cid, uses, with_, prep, note=""):
    w = ""
    if with_:
        w = "        with:\n" + "".join(
            f"          {k}: {v}\n" if "\n" not in v else f"          {k}: |\n" + "\n".join("            " + x for x in v.splitlines()) + "\n"
            for k, v in with_.items())
    return f"""      - name: prep {cid}
        run: |
          rm -f package.json package-lock.json npm-shrinkwrap.json yarn.lock pnpm-lock.yaml
{lit(prep) if prep else '          true'}
      - name: {cid} {note}
        id: {cid}
        continue-on-error: true
        uses: actions/setup-node@{uses}
{w}"""


def report(ids):
    lines = "\n".join(
        f'          echo "DIFF::{i}=${{{{ steps.{i}.outcome }}}}/${{{{ steps.{i}.outputs.cache-hit }}}}"' for i in ids)
    return f"""      - name: report
        if: always()
        run: |
{lines}
"""


PJ = lambda d: "cat > package.json <<'EOF'\n" + json.dumps(d) + "\nEOF"
LOCK = "echo '{\"name\":\"r\",\"lockfileVersion\":3,\"requires\":true,\"packages\":{}}' > package-lock.json"


def explicit():
    cs = []
    n18 = {"node-version": "18.17.1"}
    def add(cid, with_, prep="", uses="v4", note=""):
        cs.append(case(cid, uses, {**n18, **with_}, prep, note))
        return cid
    ids = [
        add("e01", {"cache": "npm"}, "", note="no root lock"),
        add("e02", {"cache": "npm", "cache-dependency-path": "sub/package-lock.json\nnope/package-lock.json"}, note="two lines one missing"),
        add("e03", {"cache": "npm", "cache-dependency-path": "nope/*.json"}, note="glob no match"),
        add("e04", {"cache": "npm", "cache-dependency-path": "sub"}, note="directory"),
        add("e05", {"cache": "npm", "cache-dependency-path": "**/package-lock.json\n!sub/**"}, note="negated all"),
        add("e06", {"cache": "npm", "cache-dependency-path": "${{ runner.temp }}/wvout/package-lock.json"},
            'mkdir -p "$RUNNER_TEMP/wvout" && echo {} > "$RUNNER_TEMP/wvout/package-lock.json"', note="outside workspace abs"),
        add("e07", {"cache": "npm", "cache-dependency-path": "sub/../sub/package-lock.json"}, note="dotdot"),
        add("e08", {"cache": "npm"}, "echo {} > npm-shrinkwrap.json", note="shrinkwrap only"),
        add("e09", {"cache": "npm"}, "touch yarn.lock", note="empty yarn.lock only"),
        add("e10", {"cache": "yarn", "cache-dependency-path": "nope/yarn.lock"}, note="yarn no match"),
        add("e11", {"cache": "yarn", "cache-dependency-path": "sub/yarn.lock"}, note="yarn sub"),
        add("e12", {"cache": "yarn"}, "touch yarn.lock", note="yarn root empty lock"),
        add("e13", {"cache": "pnpm"}, "echo 'lockfileVersion: 9.0' > pnpm-lock.yaml", note="pnpm root"),
        add("e14", {"cache": "pnpm", "cache-dependency-path": "sub/*.yaml"}, note="pnpm glob no match"),
        add("e15", {"cache": "npm", "cache-dependency-path": "./sub/package-lock.json"}, note="dot slash"),
        add("e16", {"cache": "npm", "cache-dependency-path": "'sub/package-lock.json '"}, note="trailing blank"),
        add("e17", {"cache": "npm", "cache-dependency-path": "sub/PACKAGE-LOCK.json"}, note="case"),
        add("e18", {"cache": "npm", "cache-dependency-path": "sub/empty.lock"}, note="empty file"),
        add("e19", {"cache": "npm", "cache-dependency-path": "sub/{package-lock,nope}.json"}, note="braces"),
        add("e20", {"cache": "npm", "cache-dependency-path": "sub\\package-lock.json"}, note="backslash"),
    ]
    return cs, ids


def auto():
    cs = []
    def add(cid, uses, pj, with_=None, extra="", note=""):
        prep = (PJ(pj) if isinstance(pj, dict) else f"printf '%s' '{pj}' > package.json") + ("\n" + extra if extra else "")
        cs.append(case(cid, uses, {"node-version": "18.17.1", **(with_ or {})}, prep, note))
        return cid
    npm = {"name": "r", "packageManager": "npm@9.6.7"}
    ids = [
        add("a01", "v4", npm, note="v4 npm pm"),
        add("a02", "v5", npm, note="v5 npm pm"),
        add("a03", "v6", npm, note="v6 npm pm"),
        add("a04", "v5", {"name": "r", "packageManager": "yarn@1.22.22"}, note="v5 yarn pm"),
        add("a05", "v6", {"name": "r", "packageManager": "yarn@1.22.22"}, note="v6 yarn pm"),
        add("a06", "v5", {"name": "r", "packageManager": "pnpm@9.15.0"}, note="v5 pnpm pm"),
        add("a07", "v6", {"name": "r", "devEngines": {"packageManager": {"name": "npm"}}}, note="v6 devEngines obj"),
        add("a08", "v6", {"name": "r", "devEngines": {"packageManager": [{"name": "yarn"}, {"name": "npm"}]}}, note="v6 devEngines arr"),
        add("a09", "v5", {"name": "r", "devEngines": {"packageManager": {"name": "npm"}}}, note="v5 devEngines"),
        add("a10", "v6", npm, {"package-manager-cache": "False"}, note="pmc False"),
        add("a11", "v6", npm, {"package-manager-cache": "no"}, note="pmc no"),
        add("a12", "v6", npm, {"package-manager-cache": "'0'"}, note="pmc 0"),
        add("a13", "v6", {"name": "r", "packageManager": "npm"}, note="v6 bare npm"),
        add("a14", "v5", {"name": "r", "packageManager": "npm"}, note="v5 bare npm"),
        add("a15", "v6", {"name": "r", "packageManager": "^npm@9"}, note="v6 caret"),
        add("a16", "v6", {"name": "r", "packageManager": "NPM@9.6.7"}, note="v6 upper"),
        add("a17", "v6", npm, extra=LOCK, note="v6 with lock"),
        add("a18", "v6", '{"name": "r", "packageManager": "npm@9.6.7",}', note="v6 bad json"),
        add("a19", "v6", npm, {"cache": "npm", "package-manager-cache": "false"}, note="explicit cache wins"),
        add("a20", "v6", {"name": "r", "packageManager": " npm@9.6.7"}, note="v6 leading blank"),
        add("a21", "v6", {"name": "r", "devEngines": {"packageManager": {"name": "npm"}}, "packageManager": "yarn@1.22.22"}, note="v6 dev npm pm yarn"),
        add("a22", "v6", {"name": "r", "devEngines": {"packageManager": {"name": "yarn"}}, "packageManager": "npm@9.6.7"}, note="v6 dev yarn pm npm"),
        add("a23", "v6", {"name": "r", "devEngines": {"packageManager": "npm"}}, note="v6 devEngines string"),
        add("a24", "v5.0.0", {"name": "r", "packageManager": "pnpm@9.15.0"}, note="v5.0.0 pnpm"),
        add("a25", "v6", npm, {"cache-dependency-path": "sub/package-lock.json"}, note="v6 auto + cdp"),
        add("a26", "v6", {"name": "r", "packageManager": "npm@9.6.7"}, extra="mkdir -p npm-shrinkwrap.json && touch npm-shrinkwrap.json/x", note="v6 dir lock"),
    ]
    return cs, ids


def write(name, files):
    base = os.path.join(ROOT, name)
    for rel, text in files.items():
        p = os.path.join(base, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", newline="\n", encoding="utf-8") as f:
            f.write(text)


def main():
    sub = {
        "sub/package.json": '{"name": "sub", "version": "1.0.0"}\n',
        "sub/package-lock.json": '{"name":"sub","version":"1.0.0","lockfileVersion":3,"requires":true,"packages":{"":{"name":"sub","version":"1.0.0"}}}\n',
        "sub/yarn.lock": "# yarn lockfile v1\n\n\n",
        "sub/empty.lock": "",
        "README.md": "wv fixture\n",
    }
    for name, fn, job in (("wv-node-cache2", explicit, "explicit"), ("wv-node-auto2", auto, "auto")):
        cs, ids = fn()
        wf = HEAD.format(name=name) + JOB.format(job=job) + "".join(cs) + report(ids)
        write(name, {".github/workflows/ci.yml": wf, **sub})


if __name__ == "__main__":
    main()
