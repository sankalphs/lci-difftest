#!/usr/bin/env bash
# Print the git state of the checkout as DIFF markers. $1 = marker prefix.
p() { echo "DIFF::$1.$2=$3"; }
k=$1
FX_NAME=${GITHUB_REF_NAME#fx/}
p "$k" count "$(git rev-list --count HEAD)"
p "$k" shallow "$(git rev-parse --is-shallow-repository)"
p "$k" describe_tags "$(git describe --tags --always --abbrev=12 2>&1)"
p "$k" describe_ann "$(git describe --abbrev=12 2>&1 | head -1)"
p "$k" describe_long "$(git describe --tags --long --match '*[0-9]*' --abbrev=12 2>&1 | head -1)"
p "$k" tags_merged "$(git tag --merged HEAD | sort | tr '\n' ',')"
p "$k" tag_type "$(for t in $(git tag --merged HEAD | sort); do printf '%s:%s,' "$t" "$(git cat-file -t "$t")"; done)"
p "$k" branch "$(git branch --show-current)"
p "$k" head_ref "$(git symbolic-ref -q HEAD || echo detached)"
p "$k" local_branches "$(git for-each-ref --format='%(refname:short)' refs/heads | sort | tr '\n' ',')"
p "$k" upstream "$(git rev-parse --abbrev-ref '@{u}' 2>/dev/null || echo none)"
p "$k" origin_branch "$(git rev-parse -q --verify "refs/remotes/origin/$GITHUB_REF_NAME" >/dev/null && echo yes || echo no)"
p "$k" origin_main "$(git rev-parse -q --verify refs/remotes/origin/main >/dev/null && echo yes || echo no)"
p "$k" origin_base_branches "$(git for-each-ref --format='%(refname:short)' "refs/remotes/origin/fx/$FX_NAME-*" | sort | tr '\n' ',')"
p "$k" status "$(git status --porcelain | tr '\n' ';')"
p "$k" user_name "$(git config user.name >/dev/null && echo set || echo unset)"
p "$k" user_email "$(git config user.email >/dev/null && echo set || echo unset)"
p "$k" head_is_sha "$([ "$(git rev-parse HEAD)" = "$GITHUB_SHA" ] && echo yes || echo no)"
p "$k" subject "$(git log -1 --format=%s)"
p "$k" parent_ok "$(git rev-parse -q --verify 'HEAD~1' >/dev/null && echo yes || echo no)"
p "$k" merge_base_main "$(git merge-base HEAD origin/main >/dev/null 2>&1 && echo yes || echo no)"
exit 0
