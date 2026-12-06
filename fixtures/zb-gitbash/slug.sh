# slug: lower case, spaces to dashes (planted: the bug job expects underscores)
printf '%s' "$1" | tr 'A-Z' 'a-z' | tr ' ' '-'
