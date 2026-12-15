# Linux: one dir per GITHUB_PATH form, each with a qpsh<X> custom shell.
ws="$GITHUB_WORKSPACE"
mk() { mkdir -p "$ws/$2"; printf '#!/bin/sh\necho DIFF::gp_%s=ran\n' "$1" > "$ws/$2/qpsh$1"; chmod +x "$ws/$2/qpsh$1"; printf '%s\n' "$3" >> "$GITHUB_PATH"; }
mk A gpa "$ws//gpa"
mk B gpb "$ws/gpb/"
mk C 'gp:c' "$ws/gp:c"
mk F gpf "$ws/./gpf"
mk G gpg "$ws/gpg/."
mk H gph "$ws/nope/../gph"
mk J gpj "$ws/gpj "
mk K gpk "$ws/gpk//"
