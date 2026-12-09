#!/usr/bin/env python3
"""UH helper: insert the 'uh caches under runner.temp' step as the first step of every job.

usage: python findings/uh_envstep.py <workflow.yml>...
The runner context is not allowed in workflow- or job-level env:, so a first step writes
GITHUB_ENV. Linux legs also get HOME=$RUNNER_TEMP/home (installers and caches that use ~),
and a tiny `tree` stand-in when the host has none (WSL; avoids `sudo apt-get install tree`, #208).
"""
import re, sys

STEP = '''- name: uh caches under runner.temp
  shell: bash
  run: |
    t="$RUNNER_TEMP"
    for kv in PIP_CACHE_DIR=pip-cache UV_CACHE_DIR=uv-cache UV_PYTHON_INSTALL_DIR=uv-python UV_TOOL_DIR=uv-tools UV_TOOL_BIN_DIR=uv-tool-bin PRE_COMMIT_HOME=pre-commit npm_config_cache=npm-cache npm_config_store_dir=pnpm-store YARN_CACHE_FOLDER=yarn-cache npm_config_cache_dir=pnpm-cache npm_config_state_dir=pnpm-state GOPATH=gopath GOCACHE=gocache GOMODCACHE=gomodcache; do
      echo "${kv%%=*}=$t/${kv#*=}" >> "$GITHUB_ENV"
    done
    if [ "$RUNNER_OS" = Linux ]; then
      mkdir -p "$t/home"; echo "HOME=$t/home" >> "$GITHUB_ENV"
      if ! command -v tree >/dev/null; then
        mkdir -p "$t/uhbin"; printf '#!/bin/sh\\nfind . | sort\\n' > "$t/uhbin/tree"; chmod +x "$t/uhbin/tree"; echo "$t/uhbin" >> "$GITHUB_PATH"
      fi
    fi
'''


def main():
    for p in sys.argv[1:]:
        lines = open(p, encoding='utf-8').read().split('\n')
        out, i = [], 0
        while i < len(lines):
            out.append(lines[i])
            if re.match(r'^\s*steps:\s*$', lines[i]) and 'uh caches' not in (lines[i + 1] if i + 1 < len(lines) else ''):
                j = i + 1
                while not lines[j].strip():
                    j += 1
                ind = re.match(r'^(\s*)', lines[j]).group(1)
                out += [ind + s if s else s for s in STEP.rstrip('\n').split('\n')]
            i += 1
        open(p, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
        print('ok', p)


if __name__ == '__main__':
    main()
