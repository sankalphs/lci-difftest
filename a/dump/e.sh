#!/bin/sh
K=$INPUT_K
p(){ printf 'DIFF::%s.%s=%s\n' "$K" "$1" "$2"; }
p argc $#
i=0; for a in "$@"; do i=$((i+1)); p "arg$i" "[$(printf %s "$a" | tr '\n' '~')]"; done
p cwd "$PWD"; p id "$(id -u):$(id -g)"; p home "$HOME"
p names "$(tr '\0' '\n' </proc/self/environ | grep -oE '^[A-Za-z_][^=]*' | grep -vE '^(ACTIONS_|GITHUB_(ACTOR|TRIGGER|RUN|RETENTION|TOKEN))' | sort | tr '\n' ',')"
p actions "$(tr '\0' '\n' </proc/self/environ | grep -oE '^ACTIONS_[^=]*' | sort | tr '\n' ',')"
for v in RENV STEPV CI IMGV GITHUB_ACTION GITHUB_ACTION_PATH GITHUB_ACTION_REPOSITORY GITHUB_ACTION_REF GITHUB_WORKSPACE GITHUB_EVENT_PATH RUNNER_TOOL_CACHE RUNNER_OS RUNNER_ENVIRONMENT JOBV WFV PATH INPUT_PLAIN INPUT_NUM INPUT_FLAG INPUT_NODEF INPUT_DASH-ED INPUT_EMPTY GITHUB_ACTIONS; do
  p "v.$v" "$(tr '\0' '\n' </proc/self/environ | grep "^$v=" | cut -d= -f2-)"; done
p blank "$(tr '\0' '\n' </proc/self/environ | grep '^INPUT_WITH')"
p sha "$([ "$GITHUB_SHA" = overridden ] && echo bad || echo ok)"
p cmddir "$(dirname "$GITHUB_OUTPUT")"; p event "$([ -s "$GITHUB_EVENT_PATH" ] && echo yes)"
p mounts "$(grep -oE ' /github/[a-z_]+| /var/run/docker.sock| /run/docker.sock' /proc/self/mountinfo | sort -u | tr -d '\n')"
p hostname "$(hostname | grep -cE '^[0-9a-f]{12}$')"
p tty "$([ -t 0 ] && echo in; [ -t 1 ] && echo out)"
p stdin "$(cat | wc -c)"
p ws "$(ls -A /github/workspace | tr '\n' ' ')"
