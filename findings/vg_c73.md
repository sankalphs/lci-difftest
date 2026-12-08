Found by differential testing (lci 5b2d0a9): Not only `setsid`: a job-control background process (`set -m; sleep 3023 &; set +m`) gets its own process group in the
  same session. lci does not kill it at the end of the leg. It outlives the run: after `lci run` exited, `pgrep -af '^sleep 3023$'`
  in WSL found it (`findings/out_vg_3.log`, also `sleep 3017` from `vg-proc1`). GitHub ends it in "Complete job":
  `Terminate orphan process: pid (2256) (sleep)` (fixture `vg-min-jobctl`, run
  https://github.com/sankalphs/lci-difftest/actions/runs/48080942197, job log id 147528498303). Same root cause: the tree is
  killed by process group only (`internal/proctree/proctree_unix.go` `Kill`: `syscall.Kill(-t.pgid, SIGKILL)`; `Empty` also
  checks only the group, so the step's tree is released when the step ends). Main starts the step with `Setsid`
  (28d687ba) but still kills by group, so this case stays on main. Not tested: Python `os.setpgrp()`. The `nohup sleep &`
  control (same group) is ended on both sides. Duplicate check: #73 body and comments have no `set -m`/`setpgid`/job-control
  case; Sathvikar01/lci searches ("process group", "setpgid", "job control", "orphan") have no match.
