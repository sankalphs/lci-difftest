"""Generate WV fixture wv-shells: node/npm lookup per shell after setup-node, npm exit codes."""
from wv_gen import write

BUNDLED = "node -p \"require(require('path').join(require('path').dirname(process.execPath),process.platform==='win32'?'':'..','lib'.repeat(process.platform==='win32'?0:1),'node_modules/npm/package.json')).version\""

WF = """name: wv-shells
on: push
jobs:
  shells:
    strategy:
      fail-fast: false
      matrix:
        os: [ubuntu-latest, windows-latest]
    runs-on: ${{ matrix.os }}
    steps:
      - uses: actions/checkout@v4
      - shell: bash
        run: |
          {
            echo "npm_config_cache=$RUNNER_TEMP/wv-npm"
            echo "npm_config_update_notifier=false"
          } >> "$GITHUB_ENV"
      - uses: actions/setup-node@v4
        with:
          node-version: 18.17.1
      - name: bash
        shell: bash
        run: |
          echo "DIFF::bash_node=$(node --version)"
          echo "DIFF::bash_npm=$(npm --version)"
          echo "DIFF::bash_npm_bundled=$(node proj/bundled.js)"
      - name: pwsh
        shell: pwsh
        run: |
          $n = node --version; $m = npm --version
          $nd = Split-Path (Get-Command node).Source
          $md = Split-Path (Get-Command npm).Source
          Write-Output "DIFF::pwsh_node=$n"
          Write-Output "DIFF::pwsh_npm=$m"
          Write-Output "DIFF::pwsh_npm_same_dir=$(if ($nd -eq $md) {'y'} else {'n'})"
          Write-Output "DIFF::pwsh_npm_kind=$([IO.Path]::GetExtension((Get-Command npm).Source))"
      - name: cmd
        if: runner.os == 'Windows'
        shell: cmd
        run: |
          for /f %%v in ('node --version') do echo DIFF::cmd_node=%%v
          for /f %%v in ('npm --version') do echo DIFF::cmd_npm=%%v
      - name: npm exit 3 bash
        id: x3b
        continue-on-error: true
        shell: bash
        working-directory: proj
        run: npm run exit3
      - name: npm exit 3 pwsh
        id: x3p
        continue-on-error: true
        shell: pwsh
        working-directory: proj
        run: npm run exit3
      - name: npm test pwsh planted failure then echo
        id: tp
        continue-on-error: true
        shell: pwsh
        working-directory: proj
        run: |
          npm test
          Write-Output "after npm test rc=$LASTEXITCODE"
      - name: npm test cmd planted failure
        id: tc
        if: runner.os == 'Windows'
        continue-on-error: true
        shell: cmd
        working-directory: proj
        run: npm test
      - name: npx local bin
        shell: bash
        working-directory: proj
        run: |
          echo "DIFF::npm_pkg_version=$(npm pkg get version | tr -d '\\"')"
          echo "DIFF::npm_prefix_local=$(basename "$(npm prefix)")"
      - name: report
        shell: bash
        run: |
          echo "DIFF::x3b=${{ steps.x3b.outcome }}"
          echo "DIFF::x3p=${{ steps.x3p.outcome }}"
          echo "DIFF::tp=${{ steps.tp.outcome }}"
          echo "DIFF::tc=${{ steps.tc.outcome }}"
      - name: planted failing npm test
        shell: bash
        working-directory: proj
        run: npm test
"""


def main():
    write("wv-shells", {
        ".github/workflows/ci.yml": WF,
        "difftest.json": '{"lci_args": ["--parallel", "1"]}\n',
        "proj/package.json": '{"name": "proj", "version": "1.2.3", "scripts": {"exit3": "node -e \\"process.exit(3)\\"", "test": "node test.js"}}\n',
        "proj/bundled.js": (
            "const p = require('path');\n"
            "const d = p.dirname(process.execPath);\n"
            "const f = process.platform === 'win32' ? p.join(d, 'node_modules/npm/package.json')"
            " : p.join(d, '..', 'lib', 'node_modules/npm/package.json');\n"
            "console.log(require(f).version);\n"),
        "proj/test.js": "const assert = require('assert');\nassert.strictEqual(2 + 2, 5, 'planted failure');\n",
        "README.md": "wv shells fixture\n",
    })


if __name__ == "__main__":
    main()
