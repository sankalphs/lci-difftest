Every runner command name behaves the same as a stop token, not only empty and pause-logging. Fixture `xj-fuzz1`.

- Refused stop tokens that are runner command names (`set-output`, `error`, `group`, `endgroup`, `add-matcher`,
  `save-state`, `set-env`, `warning`, `echo`, `add-path`, `remove-matcher`, `debug`, `notice`, `add-mask`,
  `Pause-Logging`): GitHub drops the rest of the step's output (`{"zz0": "1"}`, no later command); lci refuses the
  token (step fails on both) but keeps processing (`b` and `zz9` set). Tokens that GitHub accepts:
  `issue`, `set-secret`, `internal-set-repo-path`, `  ` (lci too).


lci version: 5b2d0a9 (Windows and WSL, same result).
