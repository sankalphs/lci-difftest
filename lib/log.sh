# shellcheck shell=bash
log_color() { if [ -t 2 ] && [ "${NO_COLOR:-}" = "" ]; then printf '\033[%sm' "$1" >&2; fi; }
log_info() { log_color 32; printf 'info: %s\n' "$*" >&2; log_color 0; }
log_err() { log_color 31; printf 'error: %s\n' "$*" >&2; log_color 0; }
