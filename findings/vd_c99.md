Found by differential testing (lci 5b2d0a9): (low) A custom shell program that is not found (`shell: deno run -A {0}` before setup-deno): GitHub adds an
  error annotation `deno: command not found` (vd-shell, both OSes, job logs 147372137585 / 147372137686, line
  `##[error]deno: command not found`). lci fails the step the same way (outcome failure) but makes no annotation; the
  text is only in `result.json` `error` (`shell deno: deno is not on PATH: program not found (run: lci doctor --json)`).
